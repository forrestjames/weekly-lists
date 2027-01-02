#!/usr/bin/env python3
"""
Adds a week's picks to the right Spotify playlist.

Usage:  python add_tracks.py picks/rob/2026-10-05.json [more files...]

Each picks file looks like:
{
  "list": "rob",                 # a list id from lists.yml
  "date": "2026-10-05",
  "items": [
    {"artist": "Lusine", "title": "Melting Days", "kind": "album",
     "spotify_url": "https://open.spotify.com/album/..."},   # url optional
    {"artist": "Audrey Powne", "title": "Bodies of Water", "kind": "track"}
  ]
}

Each list's playlist is set in lists.yml, either as a secret holding the
playlist id (playlist_secret) or by name (playlist_name, created the first
time). A one-off list can name its own playlist instead:
  {"list": "dub", "playlist_name": "10 Essential Dub Albums", "items": [...]}
The playlist is created the first time and reused after that.

Albums go in whole. Tracks go in as single tracks. Order is kept, so
singles land where they were placed in the list. Anything already in the
playlist is skipped, so re-running is harmless. Anything Spotify doesn't
have is reported and skipped.

Needs these environment variables (set as GitHub secrets):
  SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REFRESH_TOKEN,
  ROB_PLAYLIST_ID, JUNO_PLAYLIST_ID
"""

import base64
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.spotify.com/v1"
ADD_CHUNK = 10  # small batches, to stay inside Spotify's current limits

PLAYLIST_ENV = {"rob": "ROB_PLAYLIST_ID", "juno": "JUNO_PLAYLIST_ID"}


class SpotifyError(Exception):
    pass


_LISTS = None
_WEEKLY_PLAYLISTS = True


def configured_lists():
    """Music lists from lists.yml, by id. Empty if PyYAML or the file is missing."""
    global _LISTS, _WEEKLY_PLAYLISTS
    if _LISTS is None:
        _LISTS = {}
        try:
            import yaml
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists.yml")
            with open(path) as f:
                data = yaml.safe_load(f) or {}
            _WEEKLY_PLAYLISTS = bool(data.get("weekly_playlists", True))
            for item in data.get("lists", []):
                if item.get("type", "music") in ("music", "dig") and item.get("id"):
                    _LISTS[str(item["id"]).lower()] = item
        except (ImportError, OSError):
            pass
    return _LISTS


def env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SpotifyError(f"Missing {name}. Add it under the repo's Actions secrets.")
    return value


def http(method, url, token=None, data=None, headers=None, form=False, tries=5):
    headers = dict(headers or {})
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    for attempt in range(tries):
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                wait = int(e.headers.get("Retry-After", 2 ** attempt))
                time.sleep(min(wait, 30))
                continue
            raise SpotifyError(f"{method} {url} -> {e.code}: {e.read().decode(errors='replace')}")
    raise SpotifyError(f"{method} {url} kept failing after {tries} tries")


def access_token():
    cid, secret = env("SPOTIFY_CLIENT_ID"), env("SPOTIFY_CLIENT_SECRET")
    basic = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    data = http(
        "POST",
        "https://accounts.spotify.com/api/token",
        data={"grant_type": "refresh_token", "refresh_token": env("SPOTIFY_REFRESH_TOKEN")},
        headers={"Authorization": f"Basic {basic}"},
        form=True,
    )
    if data.get("refresh_token") and data["refresh_token"] != os.environ["SPOTIFY_REFRESH_TOKEN"]:
        print("::warning::Spotify issued a new refresh token. If adds start failing, "
              "run get_token.py again and update SPOTIFY_REFRESH_TOKEN.")
    return data["access_token"]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)          # drop (Deluxe), [Remastered] etc
    s = re.sub(r"\b(feat|ft)\b.*", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def similar(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b or a in b or b in a:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


def id_from_url(url, kind):
    if not url:
        return None
    m = re.search(rf"(?:open\.spotify\.com/(?:intl-[a-z-]+/)?{kind}/|spotify:{kind}:)([A-Za-z0-9]{{22}})", url)
    return m.group(1) if m else None


def search(token, artist, title, kind):
    queries = [
        f'{"album" if kind == "album" else "track"}:"{title}" artist:"{artist}"',
        f"{artist} {title}",
    ]
    best, best_score = None, 0.0
    for q in queries:
        url = f"{API}/search?" + urllib.parse.urlencode({"q": q, "type": kind, "limit": 10})
        results = http("GET", url, token).get(f"{kind}s", {}).get("items", [])
        for r in results:
            if not r:
                continue
            artist_score = max((similar(artist, a.get("name", "")) for a in r.get("artists", [])), default=0)
            title_score = similar(title, r.get("name", ""))
            score = artist_score * 0.5 + title_score * 0.5
            if artist_score >= 0.75 and title_score >= 0.75 and score > best_score:
                best, best_score = r, score
        if best:
            break
    return best


def album_track_uris(token, album_id):
    uris, url = [], f"{API}/albums/{album_id}/tracks?limit=50"
    while url:
        page = http("GET", url, token)
        uris += [t["uri"] for t in page.get("items", []) if t and t.get("uri")]
        url = page.get("next")
    return uris


def existing_uris(token, playlist_id):
    uris, url = set(), f"{API}/playlists/{playlist_id}/items?limit=50"
    while url:
        page = http("GET", url, token)
        for entry in page.get("items", []):
            obj = (entry or {}).get("item") or (entry or {}).get("track")
            if obj and obj.get("uri"):
                uris.add(obj["uri"])
        url = page.get("next")
    return uris


def add_uris(token, playlist_id, uris):
    for i in range(0, len(uris), ADD_CHUNK):
        http("POST", f"{API}/playlists/{playlist_id}/items", token, data={"uris": uris[i:i + ADD_CHUNK]})


def find_or_create_playlist(token, name, description="", force_new=False):
    url = None if force_new else f"{API}/me/playlists?limit=50"
    while url:
        page = http("GET", url, token)
        for pl in page.get("items", []):
            if pl and pl.get("name") == name:
                print(f"Using existing playlist '{name}' ({pl['id']})")
                return pl["id"]
        url = page.get("next")
    pl = http("POST", f"{API}/me/playlists", token,
              data={"name": name, "description": description, "public": False})
    print(f"Created playlist '{name}' ({pl['id']})")
    return pl["id"]


def add_weekly(token, conf, picks, in_order):
    """This week's own "Vol. NNN" playlist, in running order. Returns its id."""
    name = conf["weekly_playlist"].format(vol=int(picks.get("volume") or 1))
    weekly_id = find_or_create_playlist(token, name, f"{conf.get('name', '')}, {picks.get('date', '')}")
    have = existing_uris(token, weekly_id)
    new = [u for u in in_order if u not in have]
    if new:
        add_uris(token, weekly_id, new)
    print(f"::notice title={name}::https://open.spotify.com/playlist/{weekly_id} ({len(new)} tracks added)")
    return weekly_id


def process(token, path, summary):
    with open(path) as f:
        picks = json.load(f)
    which = (picks.get("list") or "").lower()
    if picks.get("playlist_name"):
        # One-off list with its own playlist, found by name or created.
        playlist_id = find_or_create_playlist(
            token, picks["playlist_name"], picks.get("playlist_description", ""),
            force_new=bool(picks.get("new_playlist")))
        print(f"::notice title=Playlist::https://open.spotify.com/playlist/{playlist_id}")
        which = which or "custom"
    elif which in configured_lists():
        conf = configured_lists()[which]
        if conf.get("playlist_secret"):
            playlist_id = env(conf["playlist_secret"])
        elif conf.get("playlist_name"):
            playlist_id = find_or_create_playlist(token, conf["playlist_name"], conf.get("playlist_description", ""))
            print(f"::notice title=Playlist::https://open.spotify.com/playlist/{playlist_id}")
        else:
            raise SpotifyError(f"lists.yml: '{which}' needs a playlist_secret or a playlist_name")
    elif which in PLAYLIST_ENV:
        playlist_id = env(PLAYLIST_ENV[which])
    else:
        raise SpotifyError(f"{path}: 'list' {which!r} isn't in lists.yml (or give the file a 'playlist_name')")

    already = existing_uris(token, playlist_id)
    to_add, lines, missing = [], [], []
    in_order = []   # every track found, in running order, for a weekly playlist

    for item in picks.get("items", []):
        artist, title = item.get("artist", ""), item.get("title", "")
        kind = "album" if (item.get("kind") or "album").lower() == "album" else "track"
        label = f"{artist} — {title}"

        if item.get("spotify") is False:   # marked as not there, e.g. only other recordings are
            missing.append(label)
            lines.append(f"- ✗ {label} ({kind}): marked as not on Spotify")
            continue

        sid = id_from_url(item.get("spotify_url"), kind)
        if not sid:
            found = search(token, artist, title, kind)
            sid = found["id"] if found else None
        if not sid:
            missing.append(label)
            lines.append(f"- ✗ {label} ({kind}): not on Spotify")
            continue

        uris = album_track_uris(token, sid) if kind == "album" else [f"spotify:track:{sid}"]
        in_order += [u for u in uris if u not in in_order]
        fresh = [u for u in uris if u not in already and u not in to_add]
        to_add += fresh
        already.update(fresh)
        note = f"{len(fresh)} added" if fresh else "already in playlist"
        lines.append(f"- ✓ {label} ({kind}): {note}")

    if to_add:
        add_uris(token, playlist_id, to_add)

    # Lists with a "weekly_playlist" in lists.yml (The Weekly Dig) also get a
    # new playlist each week, e.g. "The Weekly Dig — Vol. 003", in running order,
    # unless "weekly_playlists: false" at the top of lists.yml turns them all off.
    weekly_id = ""
    conf = configured_lists().get(which, {})
    if conf.get("weekly_playlist") and in_order:
        if _WEEKLY_PLAYLISTS:
            weekly_id = add_weekly(token, conf, picks, in_order)
            picks["weekly_playlist_url"] = f"https://open.spotify.com/playlist/{weekly_id}"
        # Save the links in the picks file, so the site can link to them.
        picks["playlist_url"] = f"https://open.spotify.com/playlist/{playlist_id}"
        with open(path, "w") as f:
            json.dump(picks, f, indent=2, ensure_ascii=False)
            f.write("\n")

    header = f"### {which.title()} list, {picks.get('date', '')}: {len(to_add)} tracks added"
    summary.append("\n".join([header, *lines, ""]))
    print(header)
    print("\n".join(lines))
    print(f"::notice title=Result::{len(to_add)} tracks added")
    if missing:
        print("Not on Spotify:", "; ".join(missing))
        print(f"::warning title=Not on Spotify::{'; '.join(missing)}")
    return {"list": which, "date": picks.get("date", ""), "playlist_id": playlist_id,
            "weekly_playlist_id": weekly_id, "added": len(to_add), "missing": missing}


def main(paths):
    if not paths:
        print("No picks files to process.")
        return 0
    token = access_token()
    summary, results, failed = [], [], 0
    for p in paths:
        try:
            results.append({"file": p, **process(token, p, summary)})
        except (SpotifyError, OSError, ValueError) as e:
            # One bad list shouldn't stop the others.
            failed += 1
            print(f"::error title={p}::{e}")
            results.append({"file": p, "error": str(e)})
    # The weekly workflow reads this to say in the email how each playlist went.
    if os.environ.get("ADD_TRACKS_RESULTS"):
        with open(os.environ["ADD_TRACKS_RESULTS"], "w") as f:
            json.dump(results, f, indent=2)
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        with open(out, "a") as f:
            f.write("\n".join(summary))
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main([p for p in sys.argv[1:] if p.endswith(".json")]))
    except SpotifyError as e:
        print(f"::error::{e}")
        sys.exit(1)
