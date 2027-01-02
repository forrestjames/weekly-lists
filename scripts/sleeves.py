#!/usr/bin/env python3
"""
Covers for Sleeve Notes: finds them, saves them so they can be looked at, and
reads the main colours off them.

  python3 scripts/sleeves.py "Artist" "Title"
  python3 scripts/sleeves.py https://open.spotify.com/album/...

Saves each different cover it finds in .weekly/covers/ and prints the file, the
image address ("art") and the Spotify link. A record often has several versions,
and a reissue can have a different cover, so look before choosing.
The search needs SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET. A link doesn't.
"""

import gzip
import io
import json
import re
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

OUT = ROOT / ".weekly" / "covers"
MAX_VERSIONS = 5


def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (weekly-lists)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read(8_000_000)
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data   # some sites zip pictures unasked


def lab(rgb):
    lin = [((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in rgb]
    r, g, b = lin
    f = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116  # noqa: E731
    x, y, z = (f(v) for v in ((.4124 * r + .3576 * g + .1805 * b) / .95047,
                              .2126 * r + .7152 * g + .0722 * b,
                              (.0193 * r + .1192 * g + .9505 * b) / 1.08883))
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def inks(image, most=5):
    """The main colours on a cover, biggest first, as [["#rrggbb", width], ...].
    Strong colours count for more than greys, so a few red dots still show up."""
    from PIL import Image
    side = 200
    im = Image.open(io.BytesIO(image)).convert("RGB").resize((side, side), Image.Resampling.NEAREST)
    raw = im.tobytes()
    bins = defaultdict(list)
    for i in range(0, len(raw), 3):
        c = (raw[i], raw[i + 1], raw[i + 2])
        bins[tuple(v // 20 for v in c)].append(c)
    left = []   # (share of the cover, colour, the colour in Lab)
    for px in bins.values():
        mid = tuple(sorted(p[k] for p in px)[len(px) // 2] for k in range(3))
        left.append((len(px) / side ** 2, mid, lab(mid)))
    dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a[2], b[2])) ** .5  # noqa: E731
    chroma = lambda a: (a[2][1] ** 2 + a[2][2] ** 2) ** .5  # noqa: E731

    def score(a):
        near = sum(b[0] * (1 - dist(a, b) / 20) for b in left if dist(a, b) < 20)
        return near * (1 + (chroma(a) / 12 if chroma(a) > 25 else 0))

    found = []
    while left and len(found) < most:
        best = max(left, key=score)
        near = [b for b in left if dist(best, b) < 30]
        share = sum(b[0] for b in near)
        if share > (.0025 if chroma(best) > 40 else .05):   # small greys are only soft edges
            found.append((share, max(near)[1]))
        left = [b for b in left if b not in near]
    found.sort(reverse=True)
    return [["#%02x%02x%02x" % c, max(1, round(s ** .5 * 10))] for s, c in found]


def by_link(url):
    """One album from its Spotify link, through Spotify's public embed service."""
    m = re.search(r"open\.spotify\.com/(?:intl-\w+/)?album/(\w+)", url)
    if not m:
        raise SystemExit("That isn't a Spotify album link")
    url = f"https://open.spotify.com/album/{m.group(1)}"
    data = json.loads(download("https://open.spotify.com/oembed?" + urllib.parse.urlencode({"url": url})))
    image = data["thumbnail_url"].rsplit("/", 1)[1]
    big = image.replace("ab67616d00001e02", "ab67616d0000b273")   # 300px to 640px
    return [(data.get("title", ""), url, f"https://i.scdn.co/image/{big}")]


def by_name(artist, title):
    import add_tracks as sp
    import build_site_data as site
    out = []
    try:
        token = site.spotify_token()
        if token:
            q = urllib.parse.urlencode({"q": f"album:{title} artist:{artist}", "type": "album", "limit": MAX_VERSIONS})
            for a in ((sp.http("GET", f"{sp.API}/search?{q}", token, tries=2) or {}).get("albums") or {}).get("items") or []:
                if a and a.get("images") and site.same_title(title, a.get("name", "")):
                    who = ", ".join(x.get("name", "") for x in a.get("artists", []))
                    out.append((f"{who}, {a['name']} (this version: {a.get('release_date', 'unknown')})",
                                f"https://open.spotify.com/album/{a['id']}", a["images"][0]["url"]))
    except sp.SpotifyError as e:
        print(f"Spotify search failed: {e}")
    if not out:
        art = site.other_cover({"artist": artist, "title": title, "kind": "album"})
        if art:
            out.append((f"{artist}, {title} (not from Spotify)", "", art))
    return out


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    found = by_link(argv[0]) if argv[0].startswith("http") else by_name(argv[0], argv[1] if len(argv) > 1 else "")
    OUT.mkdir(parents=True, exist_ok=True)
    seen = set()
    for name, link, art in found:
        if art in seen:
            continue
        seen.add(art)
        try:
            image = download(art)
        except OSError as e:
            print(f"{name}: the cover didn't download ({e})")
            continue
        path = OUT / (re.sub(r"\W+", "-", art.rsplit("/", 1)[1])[-40:] + ".jpg")
        path.write_bytes(image)
        print(f"{name}\n  look at: {path.relative_to(ROOT)}\n  art: {art}\n  spotify_url: {link or '(none)'}")
    if not seen:
        print("NOT FOUND")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
