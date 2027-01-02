#!/usr/bin/env python3
"""
Builds the JSON the website reads, from the weekly picks files.

Usage:  python scripts/build_site_data.py

Reads   lists.yml, then picks/<list>/*.json and design/*.json
Writes  site/data/latest.json    this week's picks for every edition
        site/data/archive.json   every past week, newest first

The page only needs to fetch these two files. One-off lists (like
picks/dub) are left out.

Design Shelf picks live in design/ rather than picks/, so the Spotify
workflow never sees them. Each design pick looks like this (all but
"title" optional):
  {"title": "...", "by": "author, studio or editor", "kind": "book",
   "tags": ["posters", "type"], "note": "...", "instagram": ["@handle"],
   "shop": "Magma", "price": "£25", "link": "https://...", "art": "https://..."}
kind is "book", "magazine" or "designer". For any design pick without
"art", this script reads the shop page and saves its cover image (and, for
Shopify shops, up to four more pictures) into archive.json. Earlier
results are reused, so only new picks cost a request.

Each pick can carry extra fields for the site. All optional:
  "tags":   ["ambient", "jazz"]
  "note":   "One or two honest sentences."
  "source": "The Quietus"
  "source_url": "https://thequietus.com/..."  # exact article; the page links it as "Source: ..."
  "link":   "https://...bandcamp.com/..."   # listen link when not on Spotify
  "art":    "https://...jpg"                # cover image, if you want to set it by hand

Cover art: for any pick without an "art" field, this script looks the album
up on Spotify (the same search add_tracks.py uses) and writes the cover URL,
plus the album link if the pick had none, into archive.json. Results from
earlier runs are reused, so only new picks cost an API call. This needs
SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in the environment. Without them,
or if Spotify is down, the script skips this step and the site falls back to
looking covers up in the browser.
"""

import base64
import difflib
import gzip
import html
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import add_tracks as sp  # noqa: E402  (reuses its Spotify search and matching)

PICKS = ROOT / "picks"
DESIGN = ROOT / "design"
OUT = ROOT / "site" / "data"

# Every list (edition) comes from lists.yml: its name, colour and playlist
# go into the site data, so a new list there gets its own tab on the page.
sys.path.insert(0, str(ROOT / "scripts"))
import lists as list_config  # noqa: E402

EDITIONS, FOLDERS, MUSIC = {}, {}, []
for _l in list_config.all_lists():
    EDITIONS[_l["id"]] = {"name": _l["name"], "type": _l["type"], "colour": _l.get("colour", ""),
                          "playlist": _l.get("playlist_url", "")}
    if _l.get("sections"):   # The Weekly Dig's sides, with what each one is for
        EDITIONS[_l["id"]]["sections"] = [{"name": x["name"], "about": " ".join(str(x.get("about", "")).split())}
                                          for x in _l["sections"]]
    if _l["type"] == "dig":   # how a dig-type list presents itself, and its features' names
        EDITIONS[_l["id"]]["site"] = _l.get("site") or {}
        EDITIONS[_l["id"]]["features"] = {f["key"]: f["name"] for f in list_config.features(_l)}
    FOLDERS[_l["id"]] = ROOT / list_config.folder(_l)
    if _l["type"] in ("music", "dig"):   # lists whose covers come from Spotify
        MUSIC.append(_l["id"])

FIELDS = ["artist", "title", "kind", "tags", "note", "source", "source_url", "spotify_url", "link", "art",
          "by", "instagram", "shop", "price", "format", "record_by", "images", "pictures_from",
          # The Weekly Dig's extra details
          "section", "album", "label", "country", "year", "reissue", "genre", "bpm", "energy",
          "based_on", "listen_for", "sample_note", "bandcamp_url", "youtube_url",
          # Sleeve Notes
          "steal", "credits", "alt", "inks"]
# Issue-level details a list can carry (The Weekly Dig's editorial features)
WEEK_FIELDS = ["volume", "intro", "small_print", "features", "sources_checked", "weekly_playlist_url", "playlist_url"]
MAX_IMAGES = 5
MAX_SPOTIFY_FAILURES = 3  # give up on Spotify for this run after this many errors in a row


def clean(item):
    out = {k: item[k] for k in FIELDS if item.get(k)}
    if item.get("spotify") is False:   # not there, so don't match another recording
        out["spotify"] = False
    if isinstance(out.get("tags"), str):
        out["tags"] = [t.strip() for t in out["tags"].split(",") if t.strip()]
    return out


def load_weeks(edition):
    weeks = []
    for path in sorted(FOLDERS[edition].glob("*.json")):
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            print(f"Skipping {path}: {e}", file=sys.stderr)
            continue
        date = data.get("date") or path.stem
        items = [clean(i) for i in data.get("items", []) if i.get("artist") or i.get("title")]
        if items:
            week = {"date": date, "items": items}
            week.update({k: data[k] for k in WEEK_FIELDS if data.get(k)})
            weeks.append(week)
    weeks.sort(key=lambda w: w["date"], reverse=True)
    return weeks


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def spotify_token():
    """Public-catalogue token (client credentials), or None if no keys are set."""
    cid = os.environ.get("SPOTIFY_CLIENT_ID", "").strip()
    secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "").strip()
    if not cid or not secret:
        return None
    basic = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    data = sp.http(
        "POST",
        "https://accounts.spotify.com/api/token",
        data={"grant_type": "client_credentials"},
        headers={"Authorization": f"Basic {basic}"},
        form=True,
        tries=2,
    )
    return data["access_token"]


def resolve_on_spotify(token, item):
    """Returns (spotify_url, cover_url) for a pick, or None if Spotify has no match."""
    if item.get("spotify") is False:
        return None
    kind = "album" if (item.get("kind") or "album").lower() == "album" else "track"
    sid = sp.id_from_url(item.get("spotify_url"), kind)
    if sid:
        obj = sp.http("GET", f"{sp.API}/{kind}s/{sid}", token, tries=2)
    else:
        obj = sp.search(token, item.get("artist", ""), item.get("title", ""), kind)
    if not obj:
        return None
    images = obj.get("images") or (obj.get("album") or {}).get("images") or []
    cover = images[0].get("url", "") if images else ""
    sid = obj.get("id") or sid
    url = (obj.get("external_urls") or {}).get("spotify") or (f"https://open.spotify.com/{kind}/{sid}" if sid else "")
    return url, cover


def itunes_cover(artist, title, kind):
    """Apple's public search: a 600px cover when artist and title both match."""
    q = urllib.parse.urlencode({"term": f"{artist} {title}", "entity": "song" if kind == "track" else "album", "limit": 8})
    data = json.loads(fetch(f"https://itunes.apple.com/search?{q}"))
    for r in data.get("results", []):
        name = r.get("trackName") if kind == "track" else r.get("collectionName")
        if same_title(title, name or "") and words(artist) & words(r.get("artistName", "")):
            art = r.get("artworkUrl100", "")
            return art.replace("100x100bb", "600x600bb") if art else ""
    return ""


def bandcamp_api_cover(artist, title, kind):
    """Bandcamp's search box API (JSON), which its own site uses."""
    body = json.dumps({"search_text": f"{artist} {title}", "search_filter": "t" if kind == "track" else "a",
                       "full_page": False, "fan_id": None}).encode()
    req = urllib.request.Request("https://bandcamp.com/api/bcsearch_public_api/1/autocomplete_elastic", data=body,
                                 headers={"User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as res:
        data = json.loads(res.read().decode("utf-8", "replace"))
    for r in ((data.get("auto") or {}).get("results") or [])[:10]:
        if same_title(title, r.get("name", "")) and (words(artist) & words(r.get("band_name", "")) or "various" in artist.lower()):
            img = r.get("img") or ""
            if not img:
                return ""
            img = re.sub(r"/img/(\d+)_", r"/img/a\1_", img)   # album and track covers carry an "a" before the number
            return re.sub(r"_\d+(\.\w+)?$", "_16.jpg", img)   # _16 is the 700px cover
    return ""


def bandcamp_cover(artist, title):
    """Bandcamp's own search, for records that only live there."""
    q = urllib.parse.urlencode({"q": f"{artist} {title}"})
    page = fetch(f"https://bandcamp.com/search?{q}")
    for block in re.findall(r'<li class="searchresult.*?</li>', page, re.S)[:8]:
        head = re.search(r'class="heading">\s*<a[^>]*>\s*([^<]+)', block)
        by = re.search(r'class="subhead">\s*(?:by|from)\s+([^<]+)', block)
        img = re.search(r'<img src="([^"]+)"', block)
        if head and img and same_title(title, head.group(1).strip()) and (not by or words(artist) & words(by.group(1))):
            return re.sub(r"_\d+\.jpg", "_10.jpg", img.group(1))   # _10 is the full-size cover
    return ""


def deezer_cover(artist, title, kind):
    """Deezer's public catalogue: often has records Spotify and Apple lack."""
    q = urllib.parse.urlencode({"q": f'artist:"{artist}" {"track" if kind == "track" else "album"}:"{title}"'})
    data = json.loads(fetch(f"https://api.deezer.com/search/{'track' if kind == 'track' else 'album'}?{q}"))
    for r in data.get("data", [])[:8]:
        name = r.get("title", "")
        who = (r.get("artist") or {}).get("name", "")
        alb = r.get("album") or r
        if same_title(title, name) and words(artist) & words(who):
            return alb.get("cover_xl") or alb.get("cover_big") or ""
    return ""


def musicbrainz_cover(artist, title):
    """MusicBrainz plus the Cover Art Archive: good for older and reissued records."""
    q = urllib.parse.urlencode({"query": f'releasegroup:"{title}" AND artist:"{artist}"', "fmt": "json", "limit": 5})
    import time
    for attempt in range(3):   # MusicBrainz allows about one request a second
        time.sleep(1.2)
        try:
            data = json.loads(fetch(f"https://musicbrainz.org/ws/2/release-group/?{q}"))
            break
        except urllib.error.HTTPError as e:
            if e.code != 503 or attempt == 2:
                raise
    for rg in data.get("release-groups", []):
        who = " ".join(a.get("name", "") for a in rg.get("artist-credit", []) if isinstance(a, dict))
        if same_title(title, rg.get("title", "")) and (words(artist) & words(who) or "various" in artist.lower()):
            return f"https://coverartarchive.org/release-group/{rg['id']}/front-500"
    return ""


def other_cover(it):
    """A cover for a record Spotify doesn't have, or has without art."""
    pages = [u for u in (it.get("bandcamp_url"), it.get("link")) if u and "spotify.com" not in u]
    for page in dict.fromkeys(pages):
        try:
            imgs = good(page_images(page)[:1])
            if imgs:
                return imgs[0]
        except Exception:  # noqa: BLE001
            continue
    kind = "track" if (it.get("kind") or "").lower() == "track" else "album"
    artist, title = it.get("artist", ""), it.get("title", "")
    album = it.get("album") if kind == "track" and it.get("album") else ""
    tries = [("apple", lambda: itunes_cover(artist, title, kind)),
             ("deezer", lambda: deezer_cover(artist, title, kind)),
             ("bandcamp", lambda: bandcamp_api_cover(artist, title, kind) or bandcamp_cover(artist, title))]
    if album:   # a track's album cover is just as good
        tries += [("apple album", lambda: itunes_cover(artist, album, "album")),
                  ("deezer album", lambda: deezer_cover(artist, album, "album"))]
    if album:
        tries.append(("bandcamp album", lambda: bandcamp_api_cover(artist, album, "album")))
    tries.append(("musicbrainz", lambda: musicbrainz_cover(artist, album or title)))
    why = []
    for name, fn in tries:
        try:
            u = fn()
            if u and image_ok(u):
                return u
            why.append(f"{name}: {'no match' if not u else 'bad image ' + u}")
        except Exception as e:  # noqa: BLE001
            why.append(f"{name}: {e}")
    print(f"  Cover search for {artist} - {title}: " + "; ".join(why), file=sys.stderr)
    return ""


def add_art(archive, previous):
    """Fills in "art" (and a missing "spotify_url") on every pick that lacks them."""
    known = {}
    for ed in (previous or {}).get("editions", {}).values():
        for week in ed.get("weeks", []):
            for it in week.get("items", []):
                if it.get("art"):
                    known[(it.get("artist"), it.get("title"))] = it

    todo = []
    for key in MUSIC:
        for week in archive[key]["weeks"]:
            # The Weekly Dig's Record of the Week and Vinyl Wishlist get covers too
            f = week.get("features") or {}
            extra = [f["record_of_week"]] if isinstance(f.get("record_of_week"), dict) else []
            extra += [x for x in f.get("vinyl_wishlist") or [] if isinstance(x, dict)]
            for x in extra:
                x.setdefault("kind", "album")
            for it in week["items"] + extra:
                if it.get("art"):
                    continue
                old = known.get((it.get("artist"), it.get("title")))
                if old:
                    it["art"] = old["art"]
                    if not it.get("spotify_url") and old.get("spotify_url"):
                        it["spotify_url"] = old["spotify_url"]
                else:
                    todo.append(it)
    if not todo:
        return

    try:
        token = spotify_token()
    except sp.SpotifyError as e:
        print(f"Spotify token failed ({e}); trying the other cover sources only.", file=sys.stderr)
        token = None
    if not token:
        filled = 0
        for it in todo:
            cover = other_cover(it)
            if cover:
                it["art"], filled = cover, filled + 1
        print(f"No Spotify; covers from other sources for {filled} of {len(todo)} pick(s).")
        return

    found, failures, cache = 0, 0, {}
    for it in todo:
        key = (it.get("artist"), it.get("title"))
        if key not in cache:
            if failures >= MAX_SPOTIFY_FAILURES:
                break
            try:
                cache[key] = resolve_on_spotify(token, it)
                failures = 0
            except sp.SpotifyError as e:
                failures += 1
                print(f"Spotify lookup failed for {key[0]} - {key[1]}: {e}", file=sys.stderr)
                continue
        hit = cache[key]
        if not hit or not hit[1]:
            cover = other_cover(it)
            if cover:
                it["art"] = cover
                found += 1
            else:
                print(f"No cover anywhere for: {key[0]} - {key[1]}")
            if not hit:
                continue
        url, cover = hit
        if url and not it.get("spotify_url"):
            it["spotify_url"] = url
        if cover:
            it["art"] = cover
            found += 1
    if failures >= MAX_SPOTIFY_FAILURES:
        print("Spotify kept failing; stopped early. The next run will try the rest.", file=sys.stderr)
    print(f"Cover art: {found} pick(s) filled in, {len(todo)} needed it.")


UA = "Mozilla/5.0 (weekly-lists site builder; +https://github.com/forrestjames/weekly-lists)"


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return unzipped(res.read()).decode("utf-8", "replace")


def unzipped(data):
    """Some shops (The Bureau Belfast) send everything gzipped, asked for or not. Browsers
    unpack that by themselves; Python doesn't, and then good pictures look broken."""
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def absolute(u, base):
    u = html.unescape((u or "").strip())
    if u.startswith("//"):
        u = "https:" + u
    u = urllib.parse.urljoin(base, u) if u else ""
    return "https://" + u[7:] if u.startswith("http://") else u   # the site is https, so http pictures wouldn't show


# Design shops that run on Shopify. Each has a product search at
# /search/suggest.json and every product's photos at <product URL>.json, so a
# pick whose page has moved or sold out can still be found by title.
SHOPIFY_SHOPS = ["magma-shop.com", "magculture.com", "draw-down.com", "www.counter-print.co.uk", "www.perimeterbooks.com"]
IMG_EXT = re.compile(r"\.(jpe?g|png|webp|gif)(\?|$)", re.I)
SKIP_IMG = re.compile(r"logo|icon|sprite|favicon|avatar|placeholder|blank|pixel|badge|payment|flag|spacer|space-|arrow|button|"
                      r"menu|close|loader|inactive|\.svg", re.I)
STOP = {"a", "an", "the", "of", "on", "in", "and", "to", "for", "by", "de", "la", "le", "du", "des", "no", "vol", "issue"}
MIN_SIDE = 180  # pictures smaller than this on their short side are icons, not covers


def simplify(s):
    s = html.unescape(s or "").lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return " ".join(s.split())


def words(s):
    return {w for w in simplify(s).split() if w not in STOP}


def same_title(a, b):
    """True when two product titles name the same thing.

    Every word of one title's main part (before any colon) has to appear in
    the other, so "A Book on Zines" never matches its sister "A Book on Books"."""
    if not simplify(a) or not simplify(b):
        return False
    ma, mb = words(re.split(r"[:–—]| - ", a)[0]), words(re.split(r"[:–—]| - ", b)[0])
    wa, wb = words(a), words(b)
    if not ma or not mb:
        return False
    if (ma <= wb and len(mb - wa) <= 1) or (mb <= wa and len(ma - wb) <= 1):
        return True
    # "Bruno Munari: Fantasy" is the book "Fantasy": compare the part after the colon too.
    # Shops also write "Author – Title", so the same goes for a dash.
    split = lambda t: re.split(r"[:–—]| - ", t, maxsplit=1)  # noqa: E731
    sa = words(split(a)[1]) if len(split(a)) > 1 else set()
    sb = words(split(b)[1]) if len(split(b)) > 1 else set()
    return bool(sa and sa == mb) or bool(sb and sb == ma)


SITE = "https://forrestjames.github.io/"
BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1"
_states = {}


def image_state(url):
    """Asks for a picture the way a phone showing the site does. Returns
    "ok": a real, reasonably large picture;
    "dead": gone, not a picture, an icon, or refused to our site;
    "unsure": no clear answer (timeout, rate limit, or the shop blocks GitHub's machines)."""
    if url not in _states:
        _states[url] = _image_state(url)
    return _states[url]


def _image_state(url):
    import io
    import time
    from PIL import Image

    def get(headers):
        req = urllib.request.Request(urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]"), headers=headers)
        with urllib.request.urlopen(req, timeout=20) as res:
            return res.headers, unzipped(res.read(20_000_000))

    as_page = {"User-Agent": BROWSER, "Accept": "image/avif,image/webp,image/*,*/*;q=0.8", "Referer": SITE}
    for attempt in range(3):
        if attempt:
            time.sleep(2 * attempt)
        try:
            headers, data = get(as_page)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return "dead"
            if e.code in (401, 403):
                try:   # fine on its own but not from our page: the shop blocks other sites
                    get({"User-Agent": BROWSER})
                    return "dead"
                except Exception:  # noqa: BLE001
                    return "unsure"
            continue
        except Exception:  # noqa: BLE001
            continue
        if headers.get("Cross-Origin-Resource-Policy", "").strip().lower() in ("same-origin", "same-site"):
            return "dead"
        if "html" in headers.get("Content-Type", ""):
            return "unsure"   # a "prove you're human" page, or a missing picture's page
        try:
            w, h = Image.open(io.BytesIO(data)).size
        except Exception:  # noqa: BLE001
            return "dead"
        return "ok" if min(w, h) >= MIN_SIDE else "dead"
    return "unsure"


def image_ok(url):
    """Downloads a picture and checks it is a real, reasonably large image."""
    return image_state(url) == "ok"


def good(imgs):
    """Keeps the pictures that are real and big enough, cover first."""
    out = []
    for u in imgs:
        if u not in out and image_ok(u):
            out.append(u)
    return out[:MAX_IMAGES]


def shopify_product_images(url):
    parts = urllib.parse.urlsplit(url)
    data = json.loads(fetch(urllib.parse.urlunsplit((parts.scheme or "https", parts.netloc, parts.path.rstrip("/") + ".json", "", ""))))
    imgs = [absolute(i.get("src"), url) for i in (data.get("product") or {}).get("images", [])]
    return [i for i in imgs if i][:MAX_IMAGES]


def page_images(url):
    """The page's main picture (og:image, then twitter:image), followed by the
    other big pictures on the page, so a product gets a small gallery. Stops
    reading at "related products" style sections, so other products don't
    sneak in."""
    page = fetch(url)
    found = []
    for pat in (r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]*content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image',
                r'<meta[^>]+name=["\']twitter:image["\'][^>]*content=["\']([^"\']+)',
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*name=["\']twitter:image'):
        m = re.search(pat, page, re.I)
        if m and not SKIP_IMG.search(m.group(1)):
            found.append(absolute(m.group(1), url))
            break
    body = page.split("</head>", 1)[-1]
    cut = re.search(r"related products|you may also like|you might also like|recommended for you|recently viewed|"
                    r"more from this|customers also|similar items|<footer", body, re.I)
    body = body[:cut.start()] if cut else body
    for tag in sorted(re.findall(r"<img\b[^>]*>", body, re.I), key=lambda t: ".png" in t.lower()):  # photos before UI pngs
        srcs = re.findall(r'(?:data-zoom-image|data-large|data-src|src|data-srcset|srcset)=["\']([^"\']+)', tag, re.I)
        for src in srcs:
            src = src.split(",")[-1].strip().split(" ")[0]   # largest srcset entry
            if IMG_EXT.search(src) and not SKIP_IMG.search(src + tag):
                u = absolute(src, url)
                base = re.sub(r"[?_].*$", "", u.rsplit("/", 1)[-1])
                if u not in found and not any(base and base in f for f in found):
                    found.append(u)
                break
        if len(found) >= MAX_IMAGES:
            break
    return found


def gallery(it):
    """Extra pictures for a shop pick that already has its main one: inside
    spreads, other angles, more of a designer's work. Cover first."""
    link = it.get("link", "")
    cands = [it["art"]] if it.get("art") else []
    cands += [u for u in it.get("images") or [] if u not in cands]
    pages = []
    if link and "/products/" in link:
        try:
            cands += shopify_product_images(link)
        except Exception:  # noqa: BLE001
            pass
    if link:
        pages.append(link)
    pages += it.get("pictures_from") or []
    for page in pages:
        if len(cands) >= MAX_IMAGES * 2:
            break
        try:
            cands += page_images(page)
        except Exception:  # noqa: BLE001
            continue
    seen, out = set(), []
    for u in cands:
        key = re.sub(r"(\?.*|_\d+x\d*|-\d+x\d+)(?=\.\w+$)|\?.*$", "", u)
        if key not in seen:
            seen.add(key)
            out.append(u)
    return good(out)


def shopify_search(host, title):
    """Finds a product by title on a Shopify shop. Returns (url, images) or None."""
    q = urllib.parse.quote(title[:80])
    data = json.loads(fetch(f"https://{host}/search/suggest.json?q={q}&resources[type]=product&resources[limit]=6"))
    for prod in ((data.get("resources") or {}).get("results") or {}).get("products", []):
        if same_title(prod.get("title"), title):
            url = absolute(prod.get("url", "").split("?")[0], f"https://{host}/")
            try:
                imgs = shopify_product_images(url)
            except Exception:  # noqa: BLE001
                img = prod.get("image") or (prod.get("featured_image") or {}).get("url")
                imgs = [absolute(img, url)] if img else []
            if imgs:
                return url, imgs
    return None


def book_query(title, by):
    t = re.split(r"[:(]", title)[0].strip()
    author = re.sub(r"\(.*?\)", "", by or "").split(" and ")[0].split(",")[0].strip()
    if author.lower().startswith(("studio", "designer", "type collective")):
        author = ""
    return t, author


def open_library(title, by):
    t, author = book_query(title, by)
    q = {"title": t, "limit": 5, **({"author": author} if author else {})}
    for attempt in range(3):
        try:
            data = json.loads(fetch("https://openlibrary.org/search.json?" + urllib.parse.urlencode(q)))
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 2:
                raise
            import time
            time.sleep(5 * (attempt + 1))
    for doc in data.get("docs", []):
        if doc.get("cover_i") and same_title(doc.get("title"), t):
            return [f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-L.jpg"]
    return []


def google_books(title, by):
    t, author = book_query(title, by)
    gq = f'intitle:"{t}"' + (f' inauthor:"{author}"' if author else "")
    data = json.loads(fetch("https://www.googleapis.com/books/v1/volumes?" + urllib.parse.urlencode({"q": gq, "maxResults": 5})))
    for vol in data.get("items", []):
        info = vol.get("volumeInfo", {})
        links = info.get("imageLinks") or {}
        img = links.get("extraLarge") or links.get("large") or links.get("medium") or links.get("thumbnail")
        if img and same_title(info.get("title"), t):
            return [img.replace("http://", "https://").replace("&edge=curl", "").replace("zoom=1", "zoom=3")]
    return []


def wayback(link):
    """Pictures from the last archived copy of a shop page that has gone."""
    data = json.loads(fetch("https://archive.org/wayback/available?" + urllib.parse.urlencode({"url": link})))
    snap = ((data.get("archived_snapshots") or {}).get("closest") or {}).get("url")
    if not snap:
        return []
    imgs = page_images(snap)
    # Archived image addresses point back into archive.org; strip that so the shop's CDN serves them.
    imgs = [re.sub(r"^https?://web\.archive\.org/web/\d+(im_)?/", "", u) for u in imgs]
    return ["https://" + u[7:] if u.startswith("http://") else u for u in imgs]


def web_search(title, by):
    """Last resort: search the web for the title and take the picture from a
    result page whose own title matches."""
    q = f'{title} {re.sub(r"[(].*?[)]", "", by or "")}'.strip()
    urls = []
    try:   # DuckDuckGo's plain HTML results
        page = fetch("https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": q}))
        for href in re.findall(r'class="result__a"[^>]*href="([^"]+)"', page):
            m = re.search(r"uddg=([^&]+)", href)
            urls.append(urllib.parse.unquote(m.group(1)) if m else html.unescape(href))
    except Exception as e:  # noqa: BLE001
        print(f"  duckduckgo: {e}", file=sys.stderr)
    try:   # then Bing
        page = fetch("https://www.bing.com/search?" + urllib.parse.urlencode({"q": q}))
        urls += [html.unescape(u) for u in re.findall(r'<li class="b_algo".*?<a[^>]+href="(https?://[^"]+)"', page, re.S)]
    except Exception as e:  # noqa: BLE001
        print(f"  bing: {e}", file=sys.stderr)
    urls = [u for u in dict.fromkeys(urls) if u.startswith("http")
            and not re.search(r"instagram|facebook|twitter|x\.com|pinterest|youtube|amazon|duckduckgo|bing\.com", u)]
    print(f"  web search for {q!r}: {len(urls)} result(s) {urls[:3]}", file=sys.stderr)
    for u in urls[:8]:
        try:
            body = fetch(u)
        except Exception:  # noqa: BLE001
            continue
        m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]*content=["\']([^"\']+)', body, re.I) or \
            re.search(r"<title[^>]*>([^<]+)", body, re.I)
        if m:
            print(f"    {u} -> {m.group(1)[:80]!r}", file=sys.stderr)
        if m and same_title(m.group(1), title):
            imgs = good(page_images(u))
            if imgs:
                return imgs
    return []


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", simplify(s).replace("ö", "o")).strip("-")


def find_pictures(it):
    """Every way we know to get a picture for a design pick, in order. Each
    candidate is downloaded and checked, so icons and broken links never win.

    Returns (images, better_link). better_link is set when the pick's own link
    is dead and the same product turned up elsewhere in the same shop."""
    link, title, by = it.get("link", ""), it.get("title", ""), it.get("by", "")
    host = urllib.parse.urlsplit(link).netloc if link else ""
    designer = it.get("kind") == "designer"
    tried = []

    def attempt(name, fn):
        try:
            res = fn()
        except Exception as e:  # noqa: BLE001
            tried.append(f"{name}: {e}")
            return None
        if not res:
            tried.append(f"{name}: nothing")
        return res

    def checked(name, fn):
        imgs = attempt(name, fn)
        imgs = good(imgs) if imgs else []
        if not imgs and name not in " ".join(tried):
            tried.append(f"{name}: too small or broken")
        return imgs

    # 1. The pick's own page.
    if link:
        if "/products/" in link:
            imgs = checked("product json", lambda: shopify_product_images(link))
            if imgs:
                return imgs, None
        imgs = checked("page", lambda: page_images(link))
        if imgs:
            return imgs, None
    # 1b. Any extra pages the pick names for pictures (a review, a poster archive).
    for extra in it.get("pictures_from") or []:
        imgs = checked(extra, lambda extra=extra: page_images(extra))
        if imgs:
            return imgs, None
    if not designer:
        # 2. Search the same shop by title (products get moved or renamed), then the other shops.
        shops = ([host] if host in SHOPIFY_SHOPS else []) + [h for h in SHOPIFY_SHOPS if h != host]
        for h in shops:
            hit = attempt(f"search {h}", lambda h=h: shopify_search(h, title))
            if hit:
                url, imgs = hit
                imgs = good(imgs)
                if imgs:
                    return imgs, (url if h == host else None)
        # 3. The last archived copy of the pick's own page.
        if link:
            imgs = checked("wayback", lambda: wayback(link))
            if imgs:
                return imgs, None
        # 4. Book cover databases.
        for name, fn in (("open library", open_library), ("google books", google_books)):
            imgs = checked(name, lambda fn=fn: fn(title, by))
            if imgs:
                return imgs, None
    else:
        # Designers: their own home page, then their Typographic Posters archive page.
        name = re.split(r",| m23", title)[0]
        home = f"https://{host}/" if host else ""
        for url in dict.fromkeys(filter(None, (home, f"https://www.typographicposters.com/{slug(title)}",
                                               f"https://www.typographicposters.com/{slug(name)}"))):
            imgs = checked(url, lambda url=url: page_images(url))
            if imgs:
                return imgs, None
    # 5. Search the web.
    imgs = attempt("web search", lambda: web_search(title + (" posters" if designer else ""), "" if designer else by))
    if imgs:
        return imgs, None
    print(f"  No picture for {title}. Tried: " + "; ".join(tried), file=sys.stderr)
    return [], None


def add_gallery(it):
    """Gives a pick its extra pictures. Returns 1 if it gained any."""
    it["images_checked"] = True
    before = len(it.get("images") or [])
    try:
        pics = gallery(it)
    except Exception as e:  # noqa: BLE001
        print(f"  Gallery failed for {it.get('title')}: {e}", file=sys.stderr)
        return 0
    if len(pics) > max(1, before):
        it["images"] = pics
        return 1
    return 0


def add_design_art(archive, previous, key="design"):
    """Fills in "art" (and "images") on design picks that lack them.

    Picks that still have no picture are tried again on every build, so a
    picture turns up as soon as any source has one."""
    if key not in archive:
        return
    known = {}
    for week in ((previous or {}).get("editions", {}).get(key) or {}).get("weeks", []):
        for it in week.get("items", []):
            if it.get("art"):
                known[(it.get("title"), it.get("by"))] = it
    found = tried = 0
    missing = []
    galleries = 0
    for week in archive[key]["weeks"]:
        for it in week["items"]:
            # A pick with one picture gets a small gallery, once (saved as images_checked).
            old = known.get((it.get("title"), it.get("by")))
            if old and old.get("images_checked"):
                it["images_checked"] = True
                if old.get("images") and len(old["images"]) > len(it.get("images") or []):
                    it["images"] = old["images"]
            if it.get("art"):
                if old and old.get("art") == it["art"] and old.get("art_checked"):
                    it["art_checked"] = True
                    if not it.get("images_checked"):
                        galleries += add_gallery(it)
                    continue
                if image_ok(it["art"]):   # a picture set in the picks file: check it once
                    it["art_checked"] = True
                    galleries += add_gallery(it)
                    continue
                print(f"  Picture given for {it.get('title')} is broken or too small; trying its others, then searching.")
                it.pop("art")
                spare = good(it.get("images") or [])
                if spare:
                    it["art"], it["images"], it["art_checked"] = spare[0], spare, True
                    found, tried = found + 1, tried + 1
                    continue
            old = known.get((it.get("title"), it.get("by")))
            if old and old.get("art_checked") is None and not image_ok(old["art"]):
                print(f"  Saved picture for {it.get('title')} failed the size check; looking again.")
                old = None
            if old:
                it["art_checked"] = True
                for k in ("art", "images", "link"):
                    if old.get(k) and (k != "link" or old.get("link_fixed")):
                        it[k] = old[k]
                https = lambda u: "https://" + u[7:] if u.startswith("http://") else u  # noqa: E731
                it["art"] = https(it["art"])
                if it.get("images"):
                    it["images"] = [https(u) for u in it["images"]]
                if old.get("link_fixed"):
                    it["link_fixed"] = True
                continue
            tried += 1
            pics, better = find_pictures(it)
            if pics:
                it["art"], it["art_checked"] = pics[0], True
                if len(pics) > 1:
                    it["images"] = pics
                if len(pics) < 3:
                    galleries += add_gallery(it)
                if better and better != it.get("link"):
                    print(f"  Link moved for {it['title']}: {better}")
                    it["link"], it["link_fixed"] = better, True
                found += 1
            else:
                missing.append(it.get("title"))
    if tried:
        print(f"{EDITIONS[key]['name']} pictures: {found} of {tried} new pick(s) filled in.")
    if galleries:
        print(f"{EDITIONS[key]['name']}: {galleries} pick(s) got extra pictures.")
    if missing:
        print(f"::warning title={EDITIONS[key]['name']} picks without a picture::" + " | ".join(missing))


def no_gaps(archive):
    """The last word on pictures for the Design wall: nothing goes on the site without one.

    Every main picture is asked for again on every build, because shops take pages down. A dead
    one is swapped for the pick's next working picture, or a new one is looked for. A pick that
    still has none is left off the site. It stays in its picks file, and every build tries again."""
    from concurrent.futures import ThreadPoolExecutor
    keys = [k for k, meta in EDITIONS.items() if meta["type"] in ("design", "art")]
    arts = {it["art"] for k in keys for w in archive[k]["weeks"] for it in w["items"] if it.get("art")}
    with ThreadPoolExecutor(12) as pool:
        states = dict(zip(arts, pool.map(image_state, arts)))
    unsure = sorted(u for u, st in states.items() if st == "unsure")
    print(f"Design wall: {len(arts)} main pictures checked, {sum(st == 'dead' for st in states.values())} dead, {len(unsure)} without a clear answer.")
    for u in unsure:
        print(f"  no clear answer: {u}", file=sys.stderr)
    held = []
    for k in keys:
        for week in archive[k]["weeks"]:
            keep = []
            for it in week["items"]:
                if it.get("art") and states.get(it["art"]) == "dead":
                    print(f"  Dead picture for {it.get('title')}: {it.pop('art')}")
                    pics = good(it.get("images") or [])
                    if not pics:
                        pics = new_sleeve(it) if EDITIONS[k]["type"] == "art" else find_pictures(it)[0]
                    if pics:
                        it["art"] = pics[0]
                        it.pop("inks", None)   # the colours are read off the picture
                        if it.get("images"):
                            it["images"] = pics
                if it.get("art"):
                    keep.append(it)
                else:
                    held.append(f"{EDITIONS[k]['name']} {week['date']}: {it.get('title')}")
            week["items"] = keep
        archive[k]["weeks"] = [w for w in archive[k]["weeks"] if w["items"]]
    if held:
        print("::warning title=Left off the site until they have a picture::" + " | ".join(held))


def new_sleeve(it):
    """Sleeve Notes: the same album's cover again, from its own Spotify link."""
    import sleeves
    try:
        return good([sleeves.by_link(it.get("spotify_url", ""))[0][2]])
    except (Exception, SystemExit):  # noqa: BLE001
        return []


def write_learning():
    """learning.yml (the Music Learning tab) becomes site/data/learning.json."""
    src = ROOT / "learning.yml"
    if not src.exists():
        return
    import yaml
    data = yaml.safe_load(src.read_text()) or {}
    write(OUT / "learning.json", {"projects": data.get("projects", [])})
    print(f"Music Learning: {len(data.get('projects', []))} project(s).")


def add_inks(archive, previous, key):
    """Sleeve Notes: the main colours on each cover, read off the picture once."""
    import sleeves
    known = {}
    for week in ((previous or {}).get("editions", {}).get(key) or {}).get("weeks", []):
        known.update({it["art"]: it["inks"] for it in week["items"] if it.get("art") and it.get("inks")})
    for week in archive[key]["weeks"]:
        for it in week["items"]:
            if it.get("inks") or not it.get("art"):
                continue
            try:
                it["inks"] = known.get(it["art"]) or sleeves.inks(sleeves.download(it["art"]))
            except Exception as e:  # noqa: BLE001  the page works without them, and the next run tries again
                print(f"No colours for {it.get('title')}: {e}", file=sys.stderr)


def write_feed(latest, updated):
    """feed.xml: one entry per list per week, so any reader can follow the lists."""
    from xml.sax.saxutils import escape
    base = "https://forrestjames.github.io/weekly-lists/"
    entries = []
    for key, ed in latest.items():
        d = ed.get("date")
        if not d:
            continue
        names = ", ".join(str(i.get("title") or i.get("track") or "") for i in ed.get("items", [])[:5] if isinstance(i, dict))
        title = f"{ed.get('name') or key}: {d}"
        entries.append((d, f"<item><title>{escape(title)}</title><link>{base}#s={key}</link>"
                           f"<guid isPermaLink=\"false\">{key}-{d}</guid><pubDate>{_rfc822(d)}</pubDate>"
                           f"<description>{escape(names)}</description></item>"))
    entries.sort(reverse=True)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Weekly Lists</title>'
           f"<link>{base}</link><description>New picks from the weekly lists</description>"
           + "".join(e for _, e in entries) + "</channel></rss>")
    (ROOT / "site" / "feed.xml").write_text(xml, encoding="utf-8")


def _rfc822(d):
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%a, %d %b %Y 08:00:00 +0000")
    except ValueError:
        return d


def main():
    write_learning()
    latest, archive = {}, {}
    for key, meta in EDITIONS.items():
        weeks = load_weeks(key)
        archive[key] = {**meta, "weeks": weeks}

    archive_path = OUT / "archive.json"
    try:
        previous_archive = json.loads(archive_path.read_text()) if archive_path.exists() else {}
    except json.JSONDecodeError:
        previous_archive = {}
    add_art(archive, previous_archive)
    for key, meta in EDITIONS.items():
        if meta["type"] == "design":   # Design Shelf and any other shop-style list
            add_design_art(archive, previous_archive, key)
    no_gaps(archive)
    for key, meta in EDITIONS.items():
        if meta["type"] == "art":    # Sleeve Notes
            add_inks(archive, previous_archive, key)

    for key, meta in EDITIONS.items():
        weeks = archive[key]["weeks"]
        latest[key] = {**meta, **(weeks[0] if weeks else {"date": None, "items": []})}

    # Only bump "updated" when the picks themselves change, so the
    # Action doesn't commit a new timestamp on every run.
    latest_path = OUT / "latest.json"
    previous = json.loads(latest_path.read_text()) if latest_path.exists() else {}
    updated = previous.get("updated")
    if previous.get("editions") != latest or not updated:
        updated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    write(latest_path, {"updated": updated, "editions": latest})
    write(OUT / "archive.json", {"updated": updated, "editions": archive})
    write_feed(latest, updated)
    for key in EDITIONS:
        print(f"{key}: {len(archive[key]['weeks'])} week(s), latest {latest[key]['date']}")


if __name__ == "__main__":
    main()
