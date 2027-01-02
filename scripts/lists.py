#!/usr/bin/env python3
"""
Reads lists.yml, the one file that describes every weekly list.

Used by the "Weekly lists" workflow and by the other scripts:

  python scripts/lists.py due [ids]        JSON list of ids to run today (or the ids given)
  python scripts/lists.py prompt ID DATE   writes .weekly/prompt-ID.md, the brief for Claude
  python scripts/lists.py check ID FILE    checks a picks file Claude wrote
"""

import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "lists.yml"
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def load():
    data = yaml.safe_load(CONFIG.read_text()) or {}
    seen = set()
    for item in data.get("lists", []):
        lid = str(item.get("id", "")).strip().lower()
        if not lid or lid in seen:
            raise SystemExit(f"lists.yml: every list needs a unique id (problem with {item.get('name')!r})")
        seen.add(lid)
        item["id"] = lid
        item.setdefault("name", lid.title())
        item.setdefault("type", "music")
        item.setdefault("day", "monday")
        item.setdefault("count", 10)
        item.setdefault("sources", [])
        item.setdefault("kinds", ["book", "magazine", "designer"])
        item["day"] = str(item["day"]).lower()
    return data


def all_lists():
    return load().get("lists", [])


def get(lid):
    for item in all_lists():
        if item["id"] == lid:
            return item
    raise SystemExit(f"No list called {lid!r} in lists.yml")


def folder(item):
    """Where a list's weekly files live, relative to the repo root."""
    return Path("picks") / item["id"] if item["type"] in ("music", "dig") else Path(item["id"])


def london_today():
    return datetime.now(ZoneInfo("Europe/London")).date()


def ran_recently(item, today, days=3):
    """True if this list already has picks from the last few days."""
    for f in (ROOT / folder(item)).glob("*.json"):
        try:
            if 0 <= (today - date.fromisoformat(f.stem)).days < days:
                return True
        except ValueError:
            continue
    return False


def due(ids=None, today=None, day=None, skip_recent=False):
    """Which lists to run. Named ids win; otherwise the lists for `day`
    (a weekday name, default today's). With skip_recent, lists that already
    ran in the last few days are left out, so a late or repeated scheduled
    run never does the same list twice."""
    today = today or london_today()
    lists = [l for l in all_lists() if not l.get("paused")]
    if ids:
        wanted = [i.strip().lower() for i in ids if i.strip()]
        return [l["id"] for l in lists if l["id"] in wanted]
    day = (day or DAYS[today.weekday()]).lower()
    picked = [l for l in lists if l["day"] == day]
    if skip_recent:
        picked = [l for l in picked if not ran_recently(l, today)]
    return [l["id"] for l in picked]


def recent_picks(item, weeks=8, day=None):
    """Titles already featured, so Claude doesn't repeat them. A re-run of
    the same day doesn't count its own earlier picks."""
    files = [f for f in sorted((ROOT / folder(item)).glob("*.json")) if f.stem != day][-weeks:]
    out = []
    for f in files:
        try:
            data = json.loads(f.read_text())
        except Exception:
            continue
        for it in data.get("items", []):
            who = it.get("artist") or it.get("by") or ""
            out.append(f"- {who} — {it.get('title', '')}".strip())
    return out


def volume(item, day):
    """The Weekly Dig's issue number: one more than the issues before this date."""
    earlier = [f for f in (ROOT / folder(item)).glob("*.json") if f.stem < day]
    return len(earlier) + 1


def is_records(item):
    """True for a dig-type list about records in shops (London Crates):
    "records: true" under "site" in lists.yml."""
    return bool((item.get("site") or {}).get("records"))


def shop_names(item):
    return [s["name"] for s in (item.get("site") or {}).get("shops") or []]


def dig_history(item, day):
    """Everything the Dig has featured so far, so it never repeats a track
    and knows which artists and labels it has already covered."""
    tracks, artists, labels = [], {}, {}
    for f in sorted((ROOT / folder(item)).glob("*.json")):
        if f.stem >= day:
            continue
        try:
            data = json.loads(f.read_text())
        except Exception:
            continue
        for it in data.get("items", []):
            on = f" (on {it['album']})" if it.get("album") and is_records(item) else ""
            tracks.append(f"- {it.get('artist', '')} — {it.get('title', '')}{on}")
            a, l = it.get("artist"), it.get("label")
            if a:
                artists[a] = artists.get(a, 0) + 1
            if l:
                labels[l] = labels.get(l, 0) + 1
    fmt = lambda d: ", ".join(f"{k} ({v})" for k, v in sorted(d.items(), key=lambda kv: -kv[1])) or "(none yet)"
    return "\n".join(tracks) or "- (nothing yet, this is the first edition)", fmt(artists), fmt(labels)


def carry_over(item, day):
    """Tracks from the last edition that may stay one more week, for lists
    with "hits_stay_weeks" in lists.yml: a track can appear in at most that
    many editions in a row."""
    weeks = int(item.get("hits_stay_weeks") or 1)
    files = [f for f in sorted((ROOT / folder(item)).glob("*.json")) if f.stem < day]
    if weeks < 2 or not files:
        return []
    def keys(f):
        try:
            return {(i.get("artist", ""), i.get("title", "")) for i in json.loads(f.read_text()).get("items", [])}
        except Exception:
            return set()
    sets = [keys(f) for f in files[-weeks:]]
    last = sets[-1]
    # a track that's already been in every one of the last N editions has used its weeks up
    return sorted(k for k in last if not (len(sets) >= weeks and all(k in x for x in sets)))


VOICE = ("Plain and warm, short sentences, no em dashes, no corporate framing. "
         "Honest: only describe what you actually read in a source. "
         "Don't use copywriter words like \"lands\".")

MUSIC_SHAPE = """{
  "list": "%(id)s",
  "date": "%(date)s",
  "email_intro": "One or two plain lines for the top of the email: anything worth knowing about this week, such as a source you couldn't read. Empty if nothing to say.",
  "items": [
    {"artist": "...", "title": "...", "kind": "album",
     "spotify_url": "https://open.spotify.com/album/...",
     "tags": ["ambient", "jazz"], "note": "One or two honest sentences.",
     "source": "Where you found it", "source_url": "https://the exact article or review"},
    {"artist": "...", "title": "...", "kind": "track",
     "link": "https://... (Bandcamp or label, only when Spotify doesn't have it)",
     "tags": ["..."], "note": "...", "source": "...", "source_url": "..."}
  ]
}"""

DESIGN_SHAPE = """{
  "list": "%(id)s",
  "date": "%(date)s",
  "email_intro": "One or two plain lines for the top of the email, or empty.",
  "items": [
    {"title": "...", "by": "author, studio, brand or publisher", "kind": "%(kind)s",
     "tags": ["posters", "typography"], "note": "Two or three honest sentences.",
     "instagram": ["@handle"], "shop": "Magma", "price": "£25",
     "link": "https://the real product or profile page",
     "art": "https://a real image url of the cover or work",
     "images": ["https://the cover again", "https://an inside spread or another angle", "https://..."],
     "pictures_from": ["https://another page that shows the work"]}
  ]
}"""


def prompt(lid, day):
    item = get(lid)
    if item["type"] == "dig":
        return dig_prompt(item, day)
    if item["type"] == "art":
        return art_prompt(item, day)
    out_path = f"out/{lid}.json"
    sources = "\n".join(f"- {s}" for s in item["sources"]) or "- Use your judgement."
    already = "\n".join(recent_picks(item, day=day)) or "- (nothing yet)"
    notes = (item.get("notes") or "").strip()
    is_design = item["type"] == "design"
    extra = f"\nAlso: {notes}\n" if notes else ""

    if is_design:
        kinds = ", ".join(f'"{k}"' for k in item["kinds"])
        task = f"""Curate this week's {item['name']}: {item['count']} picks.

What I like: {item.get('taste', '').strip()}

Check the newest stock at these first, then widen if you need to:
{sources}

For every pick:
- "kind" is one of: {kinds}.
- Instagram handles: include one for each designer, brand, studio, publisher, shop or magazine where it exists, but only after a web search returns the actual instagram.com profile. Never guess. Leave the list empty if you can't confirm one.
- "link" is the real product or profile page you opened.
- "art" must be a real image URL you found: the og:image, or the first image in a Shopify shop's product JSON (the product URL plus ".json"). Never guess one.
- "images": two to five real picture URLs for the pick, cover first, then inside spreads, other angles or more of the work. A Shopify shop's product JSON lists them all. Never guess one.
- "pictures_from": one or two more pages showing the work. Always fill it for designers and brands, and for any pick without "art".
- "tags": two to four short lowercase tags. "note": two or three sentences.
- The website is public, so nothing personal about me."""
        shape = DESIGN_SHAPE % {"id": lid, "date": day, "kind": item["kinds"][0]}
    else:
        task = f"""Curate this week's {item['name']}: the {item['count']} best new releases from the past seven days.

What I like: {item.get('taste', '').strip()}

Sources:
{sources}

Rules:
- Only releases out in the past seven days. Check each release date against a second source (label, Bandcamp, Spotify) and leave out anything not out yet.
- "kind" is "album" for albums and EPs, "track" for a single song. Put singles in playlist order among the albums.
- Find each pick on Spotify with the helper: python3 scripts/spotify_lookup.py "ARTIST" "TITLE" album  (or track). Use the URL it prints as "spotify_url". If it prints NOT FOUND, try a different spelling once, then leave spotify_url out and give a Bandcamp or label "link" instead. Never guess a Spotify link.
- "tags": two to four short lowercase genre tags. "note": one or two honest sentences on what it is and why it's worth my time.
- "source": the publication or show it came from. "source_url": the exact page, if you have one.
- If a source can't be read, use another one from the list, and say which ones failed in "email_intro"."""
        shape = MUSIC_SHAPE % {"id": lid, "date": day}

    text = f"""# Weekly list: {item['name']}

Today is {day}. You are running unattended in a scheduled job, so don't ask questions. Make sensible choices and get it done.

{task}
{extra}

Don't repeat anything from recent weeks:
{already}

Voice for notes and the intro: {VOICE}

## Output

Write exactly one file, `{out_path}`, as valid JSON in this shape:

```json
{shape}
```

Read web pages with WebFetch (it can read a Shopify shop's .json too). You can't run curl or other shell commands, so don't try.
Leave out any field you don't have, except "list", "date" and "items". Don't edit or commit any other file; the next step does that.
When the file is written, check it with: python3 scripts/lists.py check {lid} {out_path}
If the check complains, fix the file and check again.
"""
    dest = ROOT / ".weekly" / f"prompt-{lid}.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(text)
    print(dest.relative_to(ROOT))


# The editorial features a dig-type list can carry, with an example of each
# for the output shape. A list names the ones it wants under "features" in
# lists.yml (key, name, about); The Weekly Dig uses all five by default.
FEATURE_EXAMPLES = {
    "record_of_week": {"artist": "...", "title": "album, EP, compilation or track", "label": "...", "year": "...",
                       "why": "A short paragraph.", "link": "https://...", "spotify_url": "https://..."},
    "artist_of_week": {"name": "...", "background": "A short paragraph on their musical background.",
                       "tracks": [{"title": "...", "link": "https://..."}, {"title": "..."}, {"title": "..."}]},
    "label_spotlight": {"name": "...", "about": "A short paragraph.", "link": "https://...",
                        "releases": [{"artist": "...", "title": "...", "year": "...", "link": "https://..."}]},
    "producers_notebook": [{"idea": "...", "from": "artist and track it comes from", "try": "How to try it in Ableton."}],
    "vinyl_wishlist": [{"artist": "...", "title": "...", "label": "...", "price": "£24.99 (the amount only)", "format": "2xLP, limited 7\", etc.", "shop": "...", "link": "https://..."}],
}
DEFAULT_FEATURES = [
    {"key": "record_of_week", "name": "Record of the Week",
     "about": "one exceptional album, EP or compilation that deserves a deeper listen."},
    {"key": "artist_of_week", "name": "Artist of the Week",
     "about": "an artist I may not know, their musical background and three essential tracks."},
    {"key": "label_spotlight", "name": "Label Spotlight",
     "about": "one independent record label and three releases from its catalogue."},
    {"key": "producers_notebook", "name": "The Producer's Notebook",
     "about": "three interesting musical ideas from this week's selections that I could experiment with in Ableton."},
    {"key": "vinyl_wishlist", "name": "The Vinyl Wishlist",
     "about": "three to five records worth buying physically, with prices and purchase links when available."},
]


def features(item):
    """The editorial features a dig-type list asks for, in order."""
    out = []
    for f in item.get("features") or DEFAULT_FEATURES:
        if f.get("key") not in FEATURE_EXAMPLES:
            raise SystemExit(f"lists.yml: {item['id']} asks for an unknown feature {f.get('key')!r} "
                             f"(one of {', '.join(FEATURE_EXAMPLES)})")
        out.append({"key": f["key"], "name": f.get("name") or f["key"], "about": " ".join(str(f.get("about", "")).split())})
    return out


# What the optional per-track fields are for. A list can change these under
# "field_hints" in lists.yml, or set one to "" to leave that field out.
FIELD_HINTS = {
    "listen_for": "Producer's Ear only: what to listen for and how to use the idea in Ableton.",
    "sample_note": "Producer's Ear only, where relevant: possible sampling material (clearance may be needed).",
}


def dig_shape(item, day, vol):
    first = (item.get("sections") or [{"name": "..."}])[0]["name"]
    hints = {**FIELD_HINTS, **(item.get("field_hints") or {})}
    example = {
        "list": item["id"], "date": day, "volume": vol,
        "email_intro": "Two or three plain lines introducing this week's edition.",
        "sources_checked": [
            {"name": "A source that worked", "ok": True, "note": "what you read there"},
            {"name": "A source that failed", "ok": False, "note": "why it couldn't be read"}],
        "items": [{
            "section": first, "artist": "...", "title": "track title", "kind": "track",
            "album": "album or EP", "label": "...", "country": "country or scene",
            "year": "original release year", "reissue": "reissue date or empty",
            "genre": "...", "bpm": "number, or unknown", "energy": 3,
            "note": "Why it was selected, one to three sentences.",
            "based_on": "sources",
            "listen_for": hints["listen_for"],
            "sample_note": hints["sample_note"],
            "source": "where you found it", "source_url": "https://...",
            "link": "https://the record or release page",
            "spotify_url": "https://open.spotify.com/track/...",
            "bandcamp_url": "https://...", "youtube_url": "https://..."}],
        "features": {f["key"]: FEATURE_EXAMPLES[f["key"]] for f in features(item)},
    }
    for k, v in hints.items():
        if not v:
            example["items"][0].pop(k, None)
    if is_records(item):
        example["items"][0].update({
            "album": "the record's title, as the shop lists it",
            "record_by": "only when the record is credited to someone else, e.g. Various",
            "shop": " or ".join(shop_names(item)), "price": "£24.99, or leave out",
            "format": "LP, 2LP, 7\", 12\", etc., or leave out", "link": "https://the record's page at the shop"})
        example["small_print"] = "Two or three plain sentences for the foot of the page."
    return json.dumps(example, indent=2, ensure_ascii=False)


def dig_prompt(item, day):
    lid = item["id"]
    vol = volume(item, day)
    sources = "\n".join(f"- {s}" for s in item["sources"])
    sections = "\n".join(f"{n}. {sec['name']}: {sec['count']} tracks. {' '.join(str(sec.get('about', '')).split())}"
                         for n, sec in enumerate(item.get("sections", []), 1))
    names = ", ".join(f'"{sec["name"]}"' for sec in item.get("sections", []))
    total = sum(int(sec.get("count", 0)) for sec in item.get("sections", [])) or item["count"]
    tracks, artists, labels = dig_history(item, day)
    feedback = (item.get("feedback") or "").strip()
    notes = " ".join(str(item.get("notes") or "").split())
    running = " ".join(str(item.get("running_order") or
                           "warm and soulful first, building to the dancefloor, ending somewhere unexpected").split())
    feats = "\n".join(f"- {f['name']} (\"{f['key']}\"): {f['about']}" for f in features(item))
    fb_block = f"\n## My feedback and favourites\n\n{feedback}\n" if feedback else ""
    stay = carry_over(item, day)
    stay_block = ("\nExcept: big hits can stay for " + str(item.get("hits_stay_weeks")) + " weeks in a row, so the class can learn them. "
                  "You may keep up to " + str(item.get("hits_max_carry", 4)) + " of these from last week if they're still among the hottest records, "
                  "ideally in the same part of the set. Everything else on the list above is off limits.\n"
                  + "\n".join(f"- {a} — {t}" for a, t in stay) + "\n") if stay else ""
    rec_block = f"""
## This list is about records, not tracks

Each item is one record in one shop, and its "title" is the one track to play first. Never use the same record twice, in this edition or an earlier one.
- "album" is the record's title and is always filled in. "artist" is who plays the track. On a compilation, set "record_by" to "Various".
- "shop" is exactly one of: {", ".join(shop_names(item))}. "link" is the record's page at that shop when you have it. "price" and "format" come from that page, or are left out.
- If Spotify only has a different recording of the track, leave spotify_url out and set "spotify" to false, so the scripts don't match the wrong one.
- "small_print" is shown at the foot of the page. Say which day each shop was read, how the records from a shop you couldn't read were found, that they may have sold out, and that energy levels are your guess because you haven't heard the records.
""" if is_records(item) else ""
    text = f"""# {item['name']}, Vol. {vol:03d}

Today is {day}. You are running unattended in a scheduled job, so don't ask questions. Make sensible choices and get it done.

## Who you are for me

{item.get('brief', '').strip()}

## My musical interests

{' '.join(str(item.get('taste', '')).split())}

## Sources

{sources}

{notes}

## This week: about {total} tracks in these sections

{sections}

Put all the tracks in one list, "items", in the running order of the whole set ({running}). Give each track its "section", one of {names}. "kind" is always "track".

For each track fill in: artist, title, album or EP, label, country or scene, original release year, reissue date where relevant, genre, BPM if reliably available, energy from 1 to 5, why it was selected, discovery source, a direct link to the record or release, and Spotify, Bandcamp and YouTube links where available.
- Do not invent tracks, release dates, BPMs or links. Write "unknown" when something can't be verified.
- You can't listen to the music. Set "based_on" to "sources" when the description comes from what a shop, label or reviewer wrote, or "metadata" when it's your own read from the genre, label and context.
- Find each track on Spotify with the helper: python3 scripts/spotify_lookup.py "ARTIST" "TITLE" track. Use the URL it prints. If it prints NOT FOUND, try once more with a different spelling, then leave spotify_url out. Never guess a Spotify link. Tracks that aren't on Spotify are still worth including; they're kept on the site.
- Notes are one to three sentences, plain and specific.
{rec_block}
## Editorial features (in "features")

{feats}

## Sources report

List every source you tried in "sources_checked", with "ok" true or false and a short note. Never silently skip a source.

## Never repeat a track from earlier editions

{tracks}
{stay_block}
Artists featured so far (count): {artists}
Labels featured so far (count): {labels}
Different tracks by the same artist are fine where justified.
{fb_block}
Voice: {VOICE}

## Output

Write exactly one file, `out/{lid}.json`, as valid JSON in this shape:

```json
{dig_shape(item, day, vol)}
```

Read web pages with WebFetch (it can read Bandcamp and Shopify pages). You can't run curl or other shell commands, so don't try. If a site says "too many requests", try once more after a minute, then move on.
Don't edit or commit any other file; the next step does that.
When the file is written, check it with: python3 scripts/lists.py check {lid} out/{lid}.json
If the check complains, fix the file and check again.
"""
    dest = ROOT / ".weekly" / f"prompt-{lid}.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(text)
    print(dest.relative_to(ROOT))


ART_SHAPE = """{
  "list": "%(id)s",
  "date": "%(date)s",
  "email_intro": "One or two plain lines about this week's sleeves, or empty.",
  "small_print": "One or two plain sentences for the foot of the page, such as a credit you couldn't trace.",
  "items": [
    {"artist": "...", "title": "...", "label": "...", "year": "1963", "country": "Brazil",
     "credits": [["Design", "..."], ["Photography", "..."]],
     "steal": "The idea to steal, in one or two short sentences.",
     "note": "First item only: three to five sentences on how the cover works.",
     "alt": "What the picture shows, for someone who can't see it.",
     "source_url": "https://the page that credits the designer",
     "spotify_url": "https://open.spotify.com/album/...",
     "art": "https://the image address the helper printed"}
  ]
}"""


def art_prompt(item, day):
    """Sleeve Notes: covers to look at, so the brief makes Claude look at every one."""
    lid = item["id"]
    credited = {}
    for f in sorted((ROOT / folder(item)).glob("*.json")):
        if f.stem >= day:
            continue
        for it in json.loads(f.read_text()).get("items", []):
            for _, who in it.get("credits") or []:
                credited[who] = credited.get(who, 0) + 1
    people = ", ".join(f"{k} ({v})" for k, v in sorted(credited.items(), key=lambda kv: -kv[1])) or "(nobody yet)"
    already = "\n".join(recent_picks(item, weeks=1000, day=day)) or "- (nothing yet, this is the first edition)"
    sources = "\n".join(f"- {s}" for s in item["sources"]) or "- Use your judgement."
    feedback = (item.get("feedback") or "").strip()
    fb_block = f"\n## My feedback and favourites\n\n{feedback}\n" if feedback else ""
    text = f"""# {item['name']}, No. {volume(item, day):03d}

Today is {day}. You are running unattended in a scheduled job, so don't ask questions. Make sensible choices and get it done.

{item.get('brief', '').strip()}

What I like: {' '.join(str(item.get('taste', '')).split())}

## Where to look

{sources}

{' '.join(str(item.get('notes') or '').split())}

## This week: {item['count']} sleeves

The first item is the lead, shown big, with a "note". Items 5 and 6 are shown larger than the rest, so give them covers with detail. Put very different covers next to each other.

For every sleeve:
1. Get the cover: python3 scripts/sleeves.py "ARTIST" "TITLE". It saves the versions it finds and prints where. If it finds nothing, look for the album's link with WebSearch limited to open.spotify.com and run python3 scripts/sleeves.py LINK.
2. Look at the saved picture with Read. Streaming services often show a reissue's cover instead of the original. If it isn't the original sleeve, try another version, and if none is right, drop the record and choose another. Never write about a cover you haven't looked at.
3. Check who made it. "credits" is a list of [role, name] pairs, taken from a page you read, and "source_url" is that page. If nobody is credited anywhere, use [["Design", "not credited"]]. Never guess a name.
4. Write "steal": the one idea a designer could take from it, such as the type, the colour, the crop, the layout or the print trick. Describe only what you can see, or what the source says.
- "year" is when the record first came out. Leave out "label" or "spotify_url" if you can't confirm it.
- Copy "art" and "spotify_url" exactly from the helper.
- No nudity, and nothing gory or degrading: the page is public.

## Never repeat a sleeve

{already}

Credited so far (count): {people}. Favour people who haven't been featured yet.
{fb_block}
Voice: {VOICE}

## Output

Write exactly one file, `out/{lid}.json`, as valid JSON in this shape:

```json
{ART_SHAPE % {"id": lid, "date": day}}
```

Read web pages with WebFetch. You can't run curl or other shell commands, so don't try.
Don't edit or commit any other file; the next step does that.
When the file is written, check it with: python3 scripts/lists.py check {lid} out/{lid}.json
If the check complains, fix the file and check again.
"""
    dest = ROOT / ".weekly" / f"prompt-{lid}.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(text)
    print(dest.relative_to(ROOT))


def art_problems(item, data):
    """What's wrong with a Sleeve Notes picks file, item by item."""
    out, items = [], data.get("items") or []
    seen = set(recent_picks(item, weeks=1000, day=data.get("date")))
    if len(items) < item["count"] - 2:
        out.append(f"only {len(items)} sleeves; aim for {item['count']}")
    if items and not items[0].get("note"):
        out.append("item 1 is the lead, so it needs a note")
    for n, it in enumerate(items, 1):
        for k in ("artist", "title", "year", "steal", "alt"):
            if not it.get(k):
                out.append(f"item {n} has no {k}")
        for k in ("art", "source_url"):
            if not str(it.get(k, "")).startswith("https://"):
                out.append(f"item {n}: {k} should be an https link")
        url = it.get("spotify_url", "")
        if url and not url.startswith("https://open.spotify.com/album/"):
            out.append(f"item {n}: spotify_url should be an open.spotify.com album link")
        cr = it.get("credits")
        if not (isinstance(cr, list) and cr and all(isinstance(c, list) and len(c) == 2 and all(c) for c in cr)):
            out.append(f'item {n}: credits should be a list of ["role", "name"] pairs')
        if "—" in f"{it.get('note', '')}{it.get('steal', '')}":
            out.append(f"item {n} has an em dash")
        who = f"- {it.get('artist', '')} — {it.get('title', '')}"
        if who in seen:
            out.append(f"item {n}: {it.get('title')} has been featured already")
        seen.add(who)
    return out


def check(lid, path):
    item = get(lid)
    problems = []
    try:
        data = json.loads(Path(path).read_text())
    except FileNotFoundError:
        raise SystemExit(f"{path} doesn't exist yet")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path} isn't valid JSON: {e}")
    items = data.get("items")
    if data.get("list") != lid:
        problems.append(f'"list" should be "{lid}"')
    try:
        date.fromisoformat(str(data.get("date")))
    except ValueError:
        problems.append('"date" should look like 2026-11-16')
    if not isinstance(items, list) or not items:
        problems.append('"items" should be a non-empty list')
        items = []
    if item["type"] == "art":
        problems += art_problems(item, data)
    if item["type"] == "dig":
        sections = [sec["name"] for sec in item.get("sections", [])]
        feats = data.get("features") or {}
        for key in (f["key"] for f in features(item)):
            if not feats.get(key):
                problems.append(f'features is missing "{key}"')
        if is_records(item) and not data.get("small_print"):
            problems.append('"small_print" is missing')
        if not data.get("sources_checked"):
            problems.append('"sources_checked" should list every source you tried')
        for n, it in enumerate(items, 1):
            if it.get("section") not in sections:
                problems.append(f"item {n}: section should be one of {', '.join(sections)}")
            if not it.get("artist"):
                problems.append(f"item {n} has no artist")
            if is_records(item):
                if not it.get("album"):
                    problems.append(f"item {n}: album should be the record's title")
                if it.get("shop") not in shop_names(item):
                    problems.append(f"item {n}: shop should be one of {', '.join(shop_names(item))}")
            e = it.get("energy")
            if e not in (None, "", "unknown") and not (isinstance(e, int) and 1 <= e <= 5):
                problems.append(f"item {n}: energy should be a whole number from 1 to 5")
            url = it.get("spotify_url", "")
            if url and not url.startswith("https://open.spotify.com/"):
                problems.append(f"item {n}: spotify_url should be an open.spotify.com link")
    for n, it in enumerate(items, 1):
        if item["type"] == "art":
            continue
        if item["type"] == "dig":
            if not it.get("title"):
                problems.append(f"item {n} has no title")
            if "—" in (it.get("note") or ""):
                problems.append(f"item {n}: note has an em dash")
            continue
        if not it.get("title"):
            problems.append(f"item {n} has no title")
        if item["type"] == "music":
            if not it.get("artist"):
                problems.append(f"item {n} has no artist")
            if it.get("kind") not in ("album", "track"):
                problems.append(f'item {n}: kind should be "album" or "track"')
            url = it.get("spotify_url", "")
            if url and not url.startswith("https://open.spotify.com/"):
                problems.append(f"item {n}: spotify_url should be an open.spotify.com link")
        else:
            if it.get("kind") not in item["kinds"]:
                problems.append(f'item {n}: kind should be one of {", ".join(item["kinds"])}')
        if "—" in (it.get("note") or ""):
            problems.append(f"item {n}: note has an em dash")
    if problems:
        print("Problems:\n- " + "\n- ".join(problems))
        sys.exit(1)
    print(f"OK: {len(items)} picks")
    if item["type"] in ("design", "art"):
        from build_site_data import image_state   # the same check the site build makes
        bad = [it["title"] for it in items if not it.get("art") or image_state(it["art"]) != "ok"]
        if bad:
            print("But these have no main picture that loads. A pick without one is left off the site, "
                  "so give each a working \"art\", or swap the pick:\n- " + "\n- ".join(bad))


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    cmd, rest = argv[0], argv[1:]
    if cmd == "due":
        # due [ids] [--day monday] [--skip-recent]
        day = rest[rest.index("--day") + 1] if "--day" in rest else None
        skip = "--skip-recent" in rest
        words = [r for i, r in enumerate(rest) if not r.startswith("--") and not (i and rest[i - 1] == "--day")]
        ids = ",".join(words).split(",") if words and any(words) else None
        print(json.dumps(due(ids, day=day or None, skip_recent=skip)))
    elif cmd == "prompt":
        prompt(rest[0], rest[1] if len(rest) > 1 else london_today().isoformat())
    elif cmd == "timeouts":
        # {id: minutes} for the workflow; most lists get an hour
        print(json.dumps({l["id"]: int(l.get("timeout_minutes", 60)) for l in all_lists()}))
    elif cmd == "setting":
        # setting ID KEY DEFAULT: one value from a list's block, for the workflow
        print(get(rest[0]).get(rest[1], rest[2] if len(rest) > 2 else ""))
    elif cmd == "check":
        check(rest[0], rest[1])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
