# Weekly lists

Rob's List, Juno Weekly, Pitchfork Weekly and Design Shelf: picked every week,
added to Spotify, put on the website and emailed. All of it runs here in
GitHub, on its own.

## How it works

The "Weekly lists" action (`.github/workflows/weekly-lists.yml`) runs every
Monday for the music lists and every Saturday for Design Shelf:

1. It reads `lists.yml` to see which lists are due.
2. Claude curates each one, side by side, and writes a picks file.
3. The picks are saved, added to Spotify, the site data is rebuilt, and it
   all goes in one commit.
4. One email with every list. If a list fails, the others still go out and
   the email says which one didn't run.

To run it by hand: Actions > Weekly lists > Run workflow. Leave "lists" blank
for today's lists, or name some, like `pitchfork`.

Weekly "Vol. NNN" playlists are off for now (`weekly_playlists: false` at the
top of `lists.yml`): new tracks go only into each list's Archive playlist. Set
it to `true` to make a new playlist each week again.

## The Weekly Dig

A bigger, editorial music list that runs on Fridays (`type: dig` in
`lists.yml`). About 30 tracks in four sections, in running order like a DJ
set, plus Record of the Week, Artist of the Week, Label Spotlight, the
Producer's Notebook and the Vinyl Wishlist. It has its own page on the site.

- Spotify: a new "The Weekly Dig — Vol. NNN" playlist each week, and every
  track also goes into "The Weekly Dig — Archive".
- It never repeats a track from an earlier edition, and keeps count of the
  artists and labels it has covered.
- Favourites and feedback: write them under `feedback:` in the Dig's block
  in `lists.yml`, and every run takes them into account.
- Every week's picks are kept in `picks/dig/`, including tracks that aren't
  on Spotify.

## Afro Heat

Contemporary Afrobeats for Jim's Monday dance class, made on Sundays. A big hit
can stay for two weeks in a row (`hits_stay_weeks`). It is a
`type: dig` list too, so it gets the same page, energy graph, weekly
"Afro Heat — Vol. NNN" playlist and "Afro Heat — Archive". Its block in
`lists.yml` sets the class shape (Warm-Up, Build, Pure Fire, Cool-Down),
its two features (Fire of the Week, Artist to Watch) and, under `site:`,
the words the page uses. Class feedback goes under its `feedback:`.

Any dig-type list can do the same: `features:` picks from record_of_week,
artist_of_week, label_spotlight, producers_notebook and vinyl_wishlist
(all five if left out), and `site:` sets title, short, tagline,
running_order, graph, empty, listen_for_label and sources_title.
`site: records: true` puts the record first instead of the track, with its
shop, price and format, and `site: shops:` adds a street sign per shop that
filters the list.

## London Crates

A weekly dig through Honest Jon's and Sounds of the Universe, out on
Thursdays: about 24 records, chosen for variety. It gets a weekly "London
Crates — Vol. NNN" playlist and "London Crates — Archive". Sounds of the
Universe usually refuses automated visits, so its half can run short, and the
small print on the page says how its records were found.

## Sleeve Notes

A dozen record covers to look at, out on Sundays (`type: art`). Each has the
designer's credit, one idea to steal, the cover's main colours and a link to
hear it. Editions are kept in `sleeves/`. It has no playlist. The weekly run
looks at every cover with `scripts/sleeves.py` before writing about it, because
streaming services often show a reissue's sleeve. Favourites and feedback go
under its `feedback:`.

## Adding or changing a list

Everything about each list is in `lists.yml`: name, day, colour, playlist,
taste and sources. Edit it right on GitHub (the pencil icon).

- New source: add a line under that list's `sources`.
- New music list: copy a block, give it a new `id`, `name`, `colour` and a
  `playlist_name`. It gets its own tab on the site and its own playlist.
- Pause a list: add `paused: true`.

## Secrets

Settings > Secrets and variables > Actions:

- `CLAUDE_CODE_OAUTH_TOKEN`: from `claude setup-token` on your Mac. Uses your
  Claude subscription. Lasts about a year.
- `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN`,
  `ROB_PLAYLIST_ID`, `JUNO_PLAYLIST_ID`: from `get_token.py`.
- Email (optional): `SMTP_USER` (the Gmail address it sends from),
  `SMTP_PASSWORD` (a Gmail app password), `EMAIL_TO`. Without these the
  rundown arrives as a GitHub issue, which GitHub emails to you.

## Spotify

When a picks file is pushed, the "Add picks to Spotify" action runs and adds
each album (whole) or single (one track) to the right playlist, in order.
Anything already there is skipped. Anything Spotify doesn't have is listed in
the run summary.

To re-run a week: Actions > Add picks to Spotify > Run workflow, and give it
the file path.

Secrets needed (Settings > Secrets and variables > Actions):
`SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN`,
`ROB_PLAYLIST_ID`, `JUNO_PLAYLIST_ID`. Get them by running `get_token.py`
once on your Mac.

## Design Shelf

The Saturday design list lives in `design/YYYY-MM-DD.json`, outside
`picks/`, so the Spotify action never sees it. Each pick looks like:

```json
{"title": "Poster Cult", "by": "Dafi Kühne", "kind": "book",
 "tags": ["posters", "letterpress"], "note": "One or two honest sentences.",
 "instagram": ["@dafikuhne"], "shop": "Draw Down", "price": "$60",
 "link": "https://draw-down.com/products/dafi-kuhne-poster-cult"}
```

`kind` is `book`, `magazine` or `designer`. Only `title` is required.
If the build can't find a picture, add `"pictures_from": ["https://..."]` with
one or more pages that show the work (a review, a poster archive).
Pictures: the "Build site data" action reads each new pick's shop page and
saves the cover (plus up to four more photos from Shopify shops like Magma,
magCulture, Draw Down, Counter-Print and Perimeter) into `archive.json`. Set
`art` by hand if a shop page has no usable picture.

## Website data

Every time a Rob, Juno or Design Shelf file lands on main, the "Build site
data" action rebuilds two files the website reads:

- `site/data/latest.json`: this week's picks for every edition
- `site/data/archive.json`: every past week, newest first

Picks can carry extra fields for the site, all optional:
`tags` (list), `note`, `source`, `source_url` (the exact article; the page
shows it as a "Source" button, and without it the button links to the
publication's site when the name is one the page knows, listed in
`SOURCE_SITES` in `site/index.html`), `link` (a Bandcamp or label link when
there's no Spotify one), and `art` (a cover image URL, to set a cover by
hand). The Spotify script ignores them.

Cover art: the same action looks up every pick that has no `art` on Spotify
and saves the cover (and the album link, if the pick had none) into
`archive.json`. Earlier results are reused, so only new picks cost a lookup.
It uses the `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` secrets; without
them, or if Spotify is down, the data still builds and the page falls back to
finding covers in the browser. Anything Spotify can't match is logged as
"Not found on Spotify" in the run, and you can add an `art` URL for it.

To rebuild by hand: `python scripts/build_site_data.py`.

## The website

`site/index.html` is a single-page browser for every pick. It reads
`site/data/archive.json`, which carries the cover art, and looks up genre and
release year from the iTunes Search API in the browser (cached in
localStorage). If a pick has no saved cover it also tries Spotify, iTunes and
MusicBrainz. A lookup that fails (offline, rate limited) is retried after an
hour; one that finds nothing is retried after a week. Genre comes from a
pick's `tags` first, then iTunes.

The nav has five sections: Music, Design, Learning, 2026 and Saved. Music is
one wall holding every music list, including The Weekly Dig, Afro Heat and
London Crates; Design holds Sleeve Notes, Design Shelf and Menswear. The lists
are switches on their wall, and search and the genre filter go through all of
them. Genres are grouped into families (`FAMILIES` in `site/index.html`).

The Music front page opens with a poster for each list. Lists of type `dig` and
`art` keep their own issue page too (`#s=dig`), reached from the poster, the
list's banner or the tiles that start each edition in the mosaic. A list's
colours come from `lists.yml`; `LOOK` in `site/index.html` can give it its own
poster colours and tagline. Views: Mosaic, Grid, Weeks, Genres, List.

On a phone the controls are panels that open from a bar at the bottom.

To preview locally: `python3 -m http.server -d site`, then open
http://localhost:8000.
