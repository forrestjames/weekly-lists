#!/usr/bin/env python3
"""Builds site/data/year-2026.json from hand-collected year-end lists.

Add a new list by appending to ALBUM_LISTS / SONG_LISTS (rank|artist|title per line,
rank blank for unranked lists) and re-running. Albums/songs that appear on several
lists are matched on a normalised artist + title key.
"""
import json, re, unicodedata, pathlib, datetime

def lines(txt):
    out = []
    for ln in txt.strip().splitlines():
        ln = ln.strip()
        if not ln: continue
        r, a, t = [x.strip() for x in ln.split("|", 2)]
        out.append((int(r) if r else None, a, t))
    return out

# ---- sources -----------------------------------------------------------
# id, name, url, kind (albums|songs), size (full list length), partial (entries known, not the whole list)
SOURCES = {}
def src(id, name, url, kind, size, txt, note=""):
    SOURCES[id] = dict(id=id, name=name, url=url, kind=kind, size=size, note=note, items=lines(txt))

src("pitchfork", "Pitchfork", "https://pitchfork.com/story/best-albums-2026/", "albums", 50, """
1|Tinashe|Popstar
2|underscores|U
3|Cameron Winter|Live at Carnegie Hall
4|Wendy Eisenberg|Wendy Eisenberg
5|Aldous Harding|Train on the Island
6|Slayyyter|WOR$T GIRL IN AMERICA
7|Fine|Jazz Dreams
8|Nirosta Steel|My Skyscraper
9|Sideshow|Tigray Funk
10|Ana Roxanne|Poem 1
11|SML|Spontaneous Music Live
12|Charli XCX|Music, Fashion, Film
13|My New Band Believe|My New Band Believe
14|@|Autosmile
15|Kelela|New Avatar
16|L'Rain|Fata Morgana
17|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
18|Rylo Rodriguez|S.K.A.T.E.
19|Atlas Sound|Thanatos
20|Grace Ives|Girlfriend
21|Djrum|DJ-Kicks
22|Tara Clerkin Trio|Somewhere Good
23|Phoebe Bridgers|Lost Weekend
24|Picture|Uuuuuuuu
25|Bill Orcutt|Music in Continuous Motion
26|Jeff Parker ETA IVtet|Happy Today
27|Boards of Canada|Inferno
28|Ratboys|Singin' to an Empty Chair
29|Lambchop|Punching the Clown
30|Loidis|From the Toolkit of Lovers
31|Zel|Still Right Here
32|300SkullsAndCounting & Jenny Sparks|This Is Spa Town!
33|Mandy, Indiana|URGH
34|Worldpeace DMT|Stick Around for Tea
35|Twisted Teens|Blame the Clown
36|Armand Hammer|Snakes & Ladders
37|The Femcels|I Have to Get Hotter
38|B0YG1RL & Novagang|Exit 2B
39|Los Thuthanaka|Wak'a
40|Xaviersobased|Xavier
41|Marina Herlop|Dja Dja
42|Gilla Band|Pugnello
43|This Is Lorelei|The Singer in My Band
44|Madonna|Confessions II
45|Star Moles|Highway to Hell
46|Lex Walton|Ultimate Love Forever
47|Chanel Beads|Your Day Will Come
48|The Avalanches|No Bad Memories
49|Neurosis|An Undying Love for a Burning World
50|Feeble Little Horse|Bitknot
""")

src("stereogum", "Stereogum", "https://stereogum.com/2520250/the-50-best-albums-of-2026/lists/year-in-review/2026-in-review", "albums", 50, """
1|Tinashe|Popstar
2|Slayyyter|WOR$T GIRL IN AMERICA
3|Ratboys|Singin' To An Empty Chair
4|Phoebe Bridgers|Lost Weekend
5|PISS|you made me / skin on linen
6|underscores|U
7|Olivia Rodrigo|you seem pretty sad for a girl so in love
8|Armand Hammer|Snakes & Ladders
9|Lambchop|Punching The Clown
10|Kelela|new avatar
11|Charli XCX|Music, Fashion, Film
12|Kevin Morby|Little Wide Open
13|Sophia Stel|the greatest album of all time
14|Westside Cowboy|It Goes On
15|L'Rain|fata morgana
16|This Is Lorelei|The Singer In My Band
17|Wild Pink|Still Coming Down
18|Greg Freeman|All Set The Bone
19|Aldous Harding|Train On The Island
20|ear|Rumspringa
21|Sam And Louise Sullivan|Love & Devotion
22|Gilla Band|Pugnello
23|Worm|Necropalace
24|Friko|Something Worth Waiting For
25|Isaiah Rashad|IT'S BEEN AWFUL
26|Tiffany Day|HALO
27|Star Moles|Highway To Hell
28|Mandy, Indiana|URGH
29|Ana Roxanne|Poem 1
30|Robyn|Sexistential
31|Arima Ederra|A Rush To Nowhere
32|Neurosis|An Undying Love For A Burning World
33|DIIV|ZIRP!
34|Quiet Light|Blue Angel Sparkling Silver 2
35|Atlas Sound|Thanatos
36|Fire-Toolz|Lavender Networks
37|Nia Archives|Emotional Junglist
38|Slippers|Slippers 08
39|Squirrel Flower|Say A Prayer To The Gods Of Getting Going
40|Roc Marciano|656
41|Chat Pile|Who Loves The Sun
42|Angel Du$t|Cold 2 The Touch
43|Radie Peat|No Human Tongue Can Tell
44|Helen|Linda's Head
45|2hollis|Pirouette
46|June McDoom|Follow The Light
47|Styrofoam Winos|Any River
48|Horse Lords|Demand To Be Taken To Heaven Alive!
49|Poison Ruïn|Hymns From The Hills
50|Victoryland|My Heart Is A Room With No Cameras In It
""")

src("bestfit", "The Line of Best Fit", "https://www.thelineofbestfit.com/features/articles/2026-best-albums-ranked", "albums", 50, """
1|PISS|you made me / skin on linen
2|Chanel Beads|Your Day Will Come
3|Fine|Jazz Dreams
4|underscores|U
5|Tinashe|Popstar
6|Mandy, Indiana|URGH
7|Kelela|New Avatar
8|Tara Clerkin Trio|Somewhere Good
9|Cameron Winter|Live at Carnegie Hall
10|Amanda Bergman|embraced for a second as we die
11|Olivia Rodrigo|you seem pretty sad for a girl so in love
12|Dev Lemons|hunting what we already killed
13|Nia Archives|Emotional Junglist
14|Aldous Harding|Train on the Island
15|@|Autosmile
16|Emma Ogier|Fly 1111
17|Ceebo|Bloccstar
18|Fontaines D.C.|Dopamine Chamber
19|Madonna|CONFESSIONS II
20|Ana Roxanne|Poem 1
21|Boards of Canada|Inferno
22|L'Rain|Fata Morgana
23|Charli xcx|Wuthering Heights
24|Blackhaine|Saints in the Wethouse
25|Marina Herlop|Dja Dja
26|Slayyyter|WOR$T GIRL IN AMERICA
27|Brennan Wedl|Brennan Wedl
28|Gilla Band|Pugnello
29|Phoebe Bridgers|Lost Weekend
30|feeble little horse|bitknot
31|June McDoom|Follow The Light
32|Vince Staples|Cry Baby
33|Jalen Ngonda|Doctrine of Love
34|Victoryland|My heart is a room with no cameras in it
35|Quiet Light|Blue Angel Sparkling Silver 2
36|Arca|XXXXX
37|Sheherazaad|Khudgarzi
38|Brat Star|Southern Ontario Gothic
39|Knats|A Great Day in Newcastle
40|Arima Ederra|A Rush to Nowhere
41|Ecco2k|Echo
42|Wendy Eisenberg|Wendy Eisenberg
43|YHWH Nailgun|Magazine
44|Chat Pile|Who Loves The Sun
45|Sophia Stel|The Greatest Album of All Time
46|Charli xcx|Music, Fashion, Film
47|Robyn|Sexistential
48|daine|In Endless Awe & Agony
49|This Is Lorelei|The Singer In My Band
50|Ovven|Gnawing At The Cord
""")

src("timeout", "Time Out", "https://www.timeout.com/music/best-albums-of-2026", "albums", 29, """
1|Tinashe|Popstar
2|Fontaines D.C.|Dopamine Chamber
3|Slayyyter|WOR$T GIRL IN AMERICA
4|Gilla Band|Pugnello
5|Olivia Rodrigo|you seem pretty sad for a girl so in love
6|Neurosis|An Undying Love for a Burning World
7|Grace Ives|Girlfriend
8|RAYE|THIS MUSIC MAY CONTAIN HOPE.
9|Phoebe Bridgers|Lost Weekend
10|Beverly Glenn-Copeland|Laughter in Summer
11|Charli xcx|Music, Fashion, Film
12|heavensouls|Westside Trapped
13|Madonna|Confessions II
14|The Mary Wallopers|Paddywhackery
15|Ecco2k|Echo
16|Sasha Keable|Act II
17|Broken Social Scene|Remember the Humans
18|Erykah Badu & The Alchemist|Before the World Blows
19|Twisted Teens|Florida Water Blues
20|Funebrarum|Beckoning the Void of Eternal Silence
21|My New Band Believe|My New Band Believe
22|Troye Sivan|She's the Best
23|Mandy, Indiana|URGH
24|Kevin Morby|Little Wide Open
25|Avalon Emerson & the Charm|Written Into Changes
26|Modest Mouse|An Eraser and a Maze
27|Baby Nova|Shhugar
28|Tara Clerkin Trio|Somewhere Good
29|Joji|Piss in the Wind
""")

src("slant", "Slant", "https://www.slantmagazine.com/music/the-50-best-albums-of-2026/", "albums", 50, """
1|Slayyyter|WOR$T GIRL IN AMERICA
2|Phoebe Bridgers|Lost Weekend
3|Madonna|Confessions II
4|Tinashe|Popstar
5|Charli XCX|Music, Fashion, Film
6|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
7|Troye Sivan|She's the Best
8|underscores|U
9|Aldous Harding|Train on the Island
10|Feeble Little Horse|Bitknot
11|Ratboys|Singin' to an Empty Chair
12|HorsegiirL|Nature Is Healing
13|The Avalanches|No Bad Memories
14|Vince Staples|Cry Baby
15|Genesis Owusu|Redstar Wu & the Worldwide Scourge
16|Mitski|Nothing's About to Happen to Me
17|PISS|you made me / skin on linen
18|Kelela|New Avatar
19|Kim Petras|Detour
20|Kacey Musgraves|Middle of Nowhere
21|Remi Wolf|Mud
22|My New Band Believe|My New Band Believe
23|Fcukers|Ö
24|Jessie Ware|Superbloom
25|Grace Ives|Girlfriend
26|Mandy, Indiana|URGH
27|Robyn|Sexistential
28|Tiffany Day|Halo
29|Gorillaz|The Mountain
30|Tori Amos|In Times of Dragons
31|Brutalismus 3000|Harmony
32|Charli XCX|Wuthering Heights
33|Nirosta Steel|My Skyscraper
34|Boards of Canada|Inferno
35|Cameron Winter|Live at Carnegie Hall
36|Wingdings|Wingdings
37|The Tubs|Hard Life
38|Armand Hammer|Snakes & Ladders
39|Twisted Teens|Florida Water Blues
40|Ella Langley|Dandelion
41|Bill Orcutt & Mabe Fratti|Almost Waking
42|Jill Scott|To Whom This May Concern
43|Beck|Ride Lonesome
44|DJ Love|Budots Republic
45|Jana Horn|Jana Horn
46|RAYE|This Music May Contain Hope
47|Orville Peck|Mule
48|Beth Orton|The Ground Above
49|Death Cab for Cutie|I Built You a Tower
50|Beverly Glenn-Copeland|Laughter in Summer
""")

src("popmatters", "PopMatters", "https://www.popmatters.com/80-best-albums-of-2026", "albums", 80, """
1|Nia Archives|Emotional Junglist
2|Tinashe|Popstar
3|Slayyyter|WOR$T GIRL IN AMERICA
4|Wishy|Nature's Pill
5|HAAi|Digitise
6|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
7|DJ Seinfeld|If This Is It
8|underscores|U
9|Jungle|Sunshine
10|PISS|you made me / skin on linen
11|Paris Paloma|The Fatal Flaw
12|Chat Pile|Who Loves the Sun
13|Kim Gordon|Play Me
14|Kneecap|Fenian
15|Fatoumata Diawara|Massa
16|Neurosis|An Undying Love for a Burning World
17|Ibibio Sound Machine|Chopping Mountain
18|Angine de Poitrine|Vol. II
19|Kelela|New Avatar
20|Ariana Grande|Petal
21|Ane Brun|I Thought We Were the Same
22|A.A. Williams|Solstice
23|Genesis Owusu|Redstar Wu & the Worldwide Scourge
24|Fcukers|Ö
25|Jessie Ware|Superbloom
26|Kevin Morby|Little Wide Open
27|Wesley Joseph|Forever Ends Someday
28|The Messthetics & James Brandon Lewis|Deface the Currency
29|Overmono|Pure Devotion
30|Ratboys|Singin' to an Empty Chair
31|Andrew Sa|American Rough
32|Courtney Barnett|Creature of Habit
33|Ebbb|Shallow Hits
34|Phoebe Bridgers|Lost Weekend
35|Twisted Teens|Blame the Clown
36|Upper Wilds|Mercury
37|Girl Ultra|RRRomeo
38|American Football|American Football (LP4)
39|Emperor X|Unified Field
40|Allison Russell|In the Hour of Chaos
41|Westside Cowboy|It Goes On
42|Miss Grit|Under My Umbrella
43|Greg Freeman|All Set the Bone
44|Willow|The Thread
45|Tomora|Come Closer
46|Low Cut Connie|Livin in the USA
47|Vince Staples|Cry Baby
48|Nubiyan Twist|Chasing Shadows
49|Dummy|Do You Love the Color of the Sky?
50|Margaret Glaspy|I Am Both
51|Fontaines D.C.|Dopamine Chamber
52|Spanish Love Songs|Future Nausea
53|Joy Oladokun|Hope Is a Heavy Thing
54|Editors|Surface, Echo & Sound
55|Patrick Shiroishi & Jason Nazary|Here I Am No I
56|Rebecca Black|Age of the Exhibitionist
57|Alewya|Zero
58|Cor de Lux|Year of the Horse
59|Danny L Harle|Cerulean
60|Cocanha|Flame Folclòre
61|Sofy|How to Perform Magic
62|The Overlook|Say It
63|Rhiannon Giddens|Hope Is the Thing with Feathers
64|Russian Circles|Nine
65|Ayanna Witter-Johnson|New Roots
66|Arlo Parks|Ambiguous Desire
67|Tigran Hamasyan|Manifeste
68|Anitta|Equilibrivm
69|DOMi & JD Beck|Who Asked?
70|Lemoncello|Perfect Place
71|Da Cruz|Som Sistema
72|Gorillaz|The Mountain
73|Nicole Atkins|Drama
74|Mildred|Fenceline
75|Mastodon|Marrow Deep
76|The Delines|The Set Up
77|Lammoth|Onward
78|Icona Pop|Ritual
79|Willow Avalon|Pink Pocket Pistol
80|A Place for Owls|All Thieves, Vol. 1
""")

src("wire", "The Wire", "https://www.thewire.co.uk/home/", "albums", 50, """
1|Wendy Eisenberg|Wendy Eisenberg
2|Boards of Canada|Inferno
3|Sarah Davachi|The Will of Tongues
4|L'Rain|Fata Morgana
5|Lucy Liyou|MR COBRA
6|Tara Clerkin Trio|Somewhere Good
7|SML|Spontaneous Music Live
8|Ahmed|Play Monk
9|Tomeka Reid Quartet|Dance! Skip! Hop!
10|Jeff Parker ETA IVtet|Happy Today
11|Finn Loxbo|Lummernikt
12|Angine de Poitrine|Vol. II
13|Mamer|All the Joys, All the Pains
14|Dewa Alit & Gamelan Salukat|Baur Bentur
15|Horse Lords|Demand to Be Taken to Heaven Alive!
16|Phillip Golub|Partisan Ship
17|Guttersnipe|Extinction Burst!
18|Marina Herlop|Dja Dja
19|Aldous Harding|Train on the Island
20|Shy One|Mali
21|Fire-Toolz|Lavender Networks
22|Klara Lewis|Opening
23|Djrum|DJ-Kicks
24|PISS|you made me / skin on linen
25|Marvin Tate|Controlled Burn
26|The Handover|New Old Medicine
27|Loraine James|Detached from the Rest of You
28|Oren Ambarchi|Cooked
29|Trio Imagination|Creative Inspirations
30|Laurie Anderson & Sexmob|Let X=X (Live)
31|Éliane Radigue|Occam XIII, Occam River XI, Occam V
32|Quiet Light|Blue Angel Sparkling Silver 2
33|Dis Fig|What to Make of These Mortal Hands
34|The Olivia Tremor Control|The Same Place
35|Picture|Uuuuuuuu
36|Cop Tears|The Rules of the Game
37|Mariá Portugal|EROSÃO Percussion Trio
38|Shane Parish|Autechre Guitar
39|Kali Malone|Burning Song
40|GB|Herzsprung
41|John McGuire|Double String Trios
42|GBSR Duo & Taylor MacLennan|Morton Feldman: Trios
43|Leila Bordreuil & Kali Malone|Music for Intersecting Planes
44|Wild Up|Julius Eastman Vol. 5: Gay Guerrilla
45|Lolina|Monopoly of Mistakes
46|Cowboy Builder|COLD
47|Annea Lockwood|World Rhythms
48|Kelela|New Avatar
49|Seefeel|Sol.Hz
50|Nu Jazz|Un Jazz
""")

src("mojo", "Mojo", "https://www.mojo4music.com/magazine/latest-issues/mojo-398-january-2027-peter-gabriel/", "albums", 75, """
1|Beck|Ride Lonesome
2|Boards of Canada|Inferno
3|Aldous Harding|Train on the Island
4|Fontaines D.C.|Dopamine Chamber
5|Dry Cleaning|Secret Love
6|Bill Callahan|My Days of 58
7|Richard Thompson|Hippies, Thugs and Heroes
8|Neil Young and the Chrome Hearts|Second Song
9|The Lemon Twigs|Look for Your Mind!
10|The Coral|388
11|The Tubs|Hard Life
12|Twisted Teens|The Holy Cross Tigers
13|Paul McCartney|The Boys of Dungeon Lane
14|The Womack Sisters|The Womack Sisters
15|Phoebe Bridgers|Lost Weekend
16|Jeff Parker ETA IVtet|Happy Today
17|Ezra Collective|Here Because of Hope
18|Sunn O)))|Sunn O)))
19|The Rolling Stones|Foreign Tongues
20|Panda Bear & Sonic Boom|A ? of When
21|Kevin Morby|Little Wide Open
22|Jack White|Frozen Charlotte
23|The Durutti Column|Renascent
24|Lambchop|Punching the Clown
25|Dexys Midnight Runners|Love
26|Wendy Eisenberg|Wendy Eisenberg
27|Shabaka|Of the Earth
28|The Black Crowes|A Pound of Feathers
29|Gorillaz|The Mountain
30|Beth Orton|The Ground Above
31|Echo & the Bunnymen|Apples for Isaac
32|Lee "Scratch" Perry & Mouse on Mars|Spatial, No Problem.
33|My New Band Believe|My New Band Believe
34|Arab Strap|Half-Told Tales
35|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
36|Tyler Ballgame|For the First Time, Again
37|Tori Amos|In Times of Dragons
38|Bill Orcutt & Mabe Fratti|Almost Waking
39|Squeeze|Trixies
40|Kurt Vile|Philadelphia's Been Good to Me
41|Kneecap|Fenian
42|Dinosaur Jr.|There Near
43|Angine de Poitrine|Vol. II
44|Madonna|Confessions II
45|Tara Clerkin Trio|Somewhere Good
46|Getdown Services|Massive Champion
47|Kim Gordon|Play Me
48|Mitski|Nothing's About to Happen to Me
49|Flea|Honora
50|Westside Cowboy|It Goes On
51|Queens of the Stone Age|Perfecth
52|Jalen Ngonda|Doctrine of Love
53|Bonnie "Prince" Billy|We Are Together Again
54|Hen Ogledd|Discombobulated
55|Robyn Hitchcock|The Confuser
56|Shane Parish|Autechre Guitar
57|Mike D|Thank You
58|The Mary Wallopers|Paddywhackery
59|Setting|Setting
60|Tinariwen|Hoggar
61|Billy Strings|So Much for Goodbyes
62|Alabama Shakes|I Must Be Dreaming
63|Jill Scott|To Whom This May Concern
64|SML|Spontaneous Music Live
65|Charli XCX|Music, Fashion, Film
66|The Black Keys|Peaches!
67|Jake Xerxes Fussell|The Old Beloved Path
68|Cameron Winter|Live at Carnegie Hall
69|Sleaford Mods|The Demise of Planet X
70|Erykah Badu & The Alchemist|Before the World Blows
71|This Is Lorelei|The Singer in My Band
72|Julia Jacklin|The Gem
73|Basic|Basic
74|Brother Wallace|Electric Love
75|Alela Diane|Who's Keeping Time?
""")

src("rollingstone", "Rolling Stone", "https://www.gmanetwork.com/news/lifestyle/hobbiesandactivities/1011637/olivia-rodrigo-tinashe-top-rolling-stone-s-best-albums-songs-of-2026/story/", "albums", 100, """
1|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
2|Tinashe|Popstar
3|Phoebe Bridgers|Lost Weekend
4|Noah Kahan|The Great Divide
5|Harry Styles|Kiss All the Time. Disco, Occasionally.
6|Karol G|No Me Arrepiento de Sentir Tanto
7|Slayyyter|WOR$T GIRL IN AMERICA
8|Drake|HABIBTI
9|Madonna|Confessions II
10|Ashley Monroe|Dear Nashville
11|Paul McCartney|The Boys of Dungeon Lane
12|Don Toliver|OCTANE
13|Charli XCX|Music, Fashion, Film
14|Chuwi|Libertad
15|Billy Strings|So Much for Goodbyes
16|Westside Cowboy|It Goes On
17|Beck|Ride Lonesome
18|Robyn|Sexistential
19|U2|Carnaval de Luz
20|Álvaro Díaz|Omakase
""", note="Only the top 20 of Rolling Stone's 100 were readable.")

src("complex", "Complex", "https://www.complex.com/music/a/dimassanfiorenzo/best-albums-2026-so-far", "albums", 50, """
1|Drake|Iceman
2|Don Toliver|OCTANE
3|Pooh Shiesty|All Eyes on Shiest
4|J. Cole|The Fall-Off
5|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
6|Tinashe|Popstar
7|Erykah Badu & The Alchemist|Before the World Blows
8|Rylo Rodriguez|S.K.A.T.E.
9|Karol G|No Me Arrepiento de Sentir Tanto
10|Baby Keem|Ca$ino
11|Jhené Aiko|Westside Whimsy
12|Kehlani|Kehlani
13|underscores|U
14|Rod Wave|Don't Look Down
15|Isaiah Rashad|IT'S BEEN AWFUL
16|Ken Carson|xperiment
17|Drake|HABIBTI (FOMO)
18|Steve Lacy|Oh Yeah?
19|Adéla|PRIMA
20|A$AP Rocky|Don't Be Dumb
21|LUCKI|Dr*gs R Bad
22|BossMan Dlow|Chicken Talkin Bastard
23|Loe Shimmy|Pretty Girlz Run the World
24|Brent Faiyaz|Icon
25|Vince Staples|Cry Baby
26|Future|The Real Me
27|Ariana Grande|Petal
28|Pz'|No Turning Back
29|BabyChiefDoIt|Rise Against My Broken Odds
30|Jordan Ward|Backward
31|Slayr|Half Blood (BloodLuxe)
32|Molly Santana|Black Punk
33|Action Bronson|Planet Frog
34|Charli XCX|Music, Fashion, Film
35|Nino Paid|Somewhere Over the Rainbow
36|Xaviersobased|Xavier
37|French Montana & Max B|Coke Wave 3.5: Narcos
38|Errol Holden|Supreme Magnetic 3
39|Latto|Big Mama
40|YoungBoy Never Broke Again|Slime Cry
41|TXT|7th Year: A Moment of Stillness in the Thorns
42|Belly Gang Kushington|GOOD DOPE SELL ITSELF
43|Ayra Starr|Starrgirl
44|2hollis|Pirouette
45|BTS|ARIRANG
46|Snoh Aalegra|Legendary Love
47|Your Old Droog|Bread & Butter
48|Ye|Bully
49|Karrahbooo|NOT DA 2
50|Jack Harlow|Monica
""")

src("dazed", "Dazed", "https://www.dazeddigital.com/music/article/71423/1/the-20-best-albums-of-2026-ranked-underscores-charli-xcx-kelela-tinashe", "albums", 20, """
1|underscores|U
2|Tinashe|Popstar
3|Kiss Facility|Khazna
4|Kelela|New Avatar
5|Sophia Stel|The Greatest Album of All Time
6|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
7|Charli XCX|Music, Fashion, Film
8|Kim Petras|Detour
9|Nia Archives|Emotional Junglist
10|Ecco2k|Echo
11|Steve Lacy|Oh Yeah?
12|Bassvictim|?
13|ear|Rumspringa
14|Liim|A Sunflower Garden in Harlem Is Hard to Find
15|Thoom|Everyday, Everything Is at Stake
16|Kibo|Kwengletaria:Ragamyff
17|Phoebe Bridgers|Lost Weekend
18|Naomi Scott|F.I.G.
19|The Femcels|I Have to Get Hotter
20|Xaviersobased|Xavier
""")

src("stilllistening", "Still Listening", "https://www.stilllisteningmagazine.com/features/the-top-50-albums-of-2026", "albums", 50, """
1|PISS|you made me / skin on linen
2|Phoebe Bridgers|Lost Weekend
3|underscores|U
4|@|Autosmile
5|Star Moles|Highway to Hell
6|By Storm|My Ghosts Go Ghost
7|Fine|Jazz Dreams
8|Fontaines D.C.|Dopamine Chamber
9|Trooper Salute|Tomodachi ga Imashita
10|heavensouls|Cantu of the Sower
11|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
12|Aldous Harding|Train on the Island
13|Boards of Canada|Inferno
14|Chat Pile|Who Loves the Sun
15|Sophia Stel|The Greatest Album of All Time
16|Quadeca|Life 1
17|Madonna|Confessions II
18|Alabama Shakes|I Must Be Dreaming
19|Armand Hammer|Snakes & Ladders
20|Kelela|New Avatar
21|Mary in the Junkyard|Role Model Hermit
22|Charli XCX|Music, Fashion, Film
23|Denzel Curry & Kenny Beats|II
24|Gorillaz|The Mountain
25|Tinashe|Popstar
26|Dummy|Do You Love the Color of the Sky?
27|Wendy Eisenberg|Wendy Eisenberg
28|Grace Ives|Girlfriend
29|Feeble Little Horse|Bitknot
30|Fcukers|Ö
31|Dagmar Zuniga|in filth your mystery is kingdom / far smile peasant in yellow music
32|Loidis|From the Toolkit of Lovers
33|Anja Ngozi|Context
34|Ugly|The South Facade
35|ear|Rumspringa
36|Gilla Band|Pugnello
37|Worldpeace DMT|Stick Around for Tea
38|Lex Walton|Ultimate Love Forever
39|Otta|Astra
40|Ancient Infinity Orchestra|It's Always About Liberation
41|Paint|Whip of an Ear
42|From|Furar Hondo
43|Bedouine|Neon Summer Skin
44|Oral Habit|A Broken Chord
45|Akriila|Lucy Miró al Mundo y Notó Que Está Girando
46|Gezebelle Gaburgably|The Freezer
47|Westside Cowboy|It Goes On
48|Liim|A Sunflower Garden in Harlem Is Hard to Find
49|Sooj|Crusher
50|Angine de Poitrine|Vol. II
""")

src("sundaytimes", "The Sunday Times", "https://www.thetimes.com/culture/music/article/best-albums-2026-ranked-music-records-paul-mccartney-michael-kiwanuka-hn3njcdlm", "albums", 20, """
1|Paul McCartney|The Boys of Dungeon Lane
2|Michael Kiwanuka|Fudge
3|Phoebe Bridgers|Lost Weekend
4|RAYE|This Music May Contain Hope
5|Harry Styles|Kiss All the Time. Disco, Occasionally.
6|Fontaines D.C.|Dopamine Chamber
7|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
8|Beck|Ride Lonesome
9|Robyn|Sexistential
10|Mary in the Junkyard|Role Model Hermit
11|Cameron Winter|Live at Carnegie Hall
12|Gorillaz|The Mountain
13|Tyler Ballgame|For the First Time, Again
14|Madonna|Confessions II
15|Boards of Canada|Inferno
16|Beabadoobee|Pylon
17|The Rolling Stones|Foreign Tongues
18|The Strokes|Reality Awaits
19|Charli XCX|Music, Fashion, Film
20|Mitski|Nothing's About to Happen to Me
""")

src("time", "TIME (Jenn Pelly)", "https://time.com/article/2026/12/04/the-10-best-albums-of-2026/", "albums", 10, """
1|Wendy Eisenberg|Wendy Eisenberg
2|Cameron Winter|Live at Carnegie Hall
3|Tinashe|Popstar
4|The Tubs|Hard Life
5|Aldous Harding|Train on the Island
6|L'Rain|Fata Morgana
7|@|Autosmile
8|Nirosta Steel|My Skyscraper
9|Kelela|New Avatar
10|Kim Gordon|Play Me
""")

src("vulture", "Vulture (Craig Jenkins)", "https://www.vulture.com/article/best-new-music-albums-2026.html", "albums", 10, """
1|Stevie Wonder|Songs in the Key of Life - The EP
2|Paul McCartney|The Boys of Dungeon Lane
3|Victoria Monét|Frequency of Love
4|Boards of Canada|Inferno
5|The Olivia Tremor Control|The Same Place
6|Tinashe|Popstar
7|Kelela|New Avatar
8|Neurosis|An Undying Love for a Burning World
9|Kacey Musgraves|Middle of Nowhere
10|Lip Critic|Theft World
""")

src("skinny", "The Skinny", "https://www.yearendlists.com/2026/the-skinny-albums-of-2026", "albums", 10, """
1|Phoebe Bridgers|Lost Weekend
2|Mitski|Nothing's About to Happen to Me
3|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
4|Fontaines D.C.|Dopamine Chamber
5|Robyn|Sexistential
6|Aldous Harding|Train on the Island
7|Wendy Eisenberg|Wendy Eisenberg
8|Boards of Canada|Inferno
9|Slayyyter|WOR$T GIRL IN AMERICA
10|Charli XCX|Music, Fashion, Film
""")

src("snapes", "The Guardian (Laura Snapes)", "https://www.yearendlists.com/2026/laura-snapes-10-albums-i-loved-in-2026", "albums", 10, """
1|Robyn|Sexistential
2|Gilla Band|Pugnello
3|Tinashe|Popstar
4|Charli XCX|Music, Fashion, Film
5|underscores|U
6|Olof Dreijer|Loud Bloom
7|Wendy Eisenberg|Wendy Eisenberg
8|heavensouls|Westside Trapped
9|Grace Ives|Girlfriend
10|Hekt|Forever
""", note="One critic's personal list.")

src("slate", "Slate (Carl Wilson)", "https://www.yearendlists.com/2026/carl-wilson-the-20-best-albums-of-2026", "albums", 20, """
|Phoebe Bridgers|Lost Weekend
|Willi Carlisle|The Universal Bubba
|Charli XCX|Music, Fashion, Film
|Charlotte Cornfield|Hurts Like Hell
|Cain Culto|CULTO
|Lambchop|Punching the Clown
|James Brandon Lewis Quartet|Omni
|James Brandon Lewis & Red Lily|Calling Antonín
|The Messthetics & James Brandon Lewis|Deface the Currency
|James Brandon Lewis & Lutosławski Quartet|These Are Soulful Days
|Madra Salach|It's a Hell of an Age
|David Maranha & Rodrigo Amado|Desolation Row
|Bill Orcutt & Mabe Fratti|Almost Waking
|Joe Pernice|Sunny, I Was Wrong
|PISS|you made me / skin on linen
|Ratboys|Singin' to an Empty Chair
|Tomeka Reid Quartet|Dance! Skip! Hop!
|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
|Maryam Saleh|Syrr
|Souled American|Sanctions
|Paulie Swan|Swans Today
|Paulie Swan|Swans Tomorrow
|Tinashe|Popstar
|underscores|U
""", note="Unranked, listed alphabetically.")

src("ap", "The Associated Press", "https://www.wftv.com/entertainment/aps-top-albums-2026/I45RQTVX4I7H3HRJWBRQF454PA/", "albums", 10, """
|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
|Charli XCX|Music, Fashion, Film
|BTS|ARIRANG
|Kacey Musgraves|Middle of Nowhere
|Tinashe|Popstar
|Jill Scott|To Whom This May Concern
|Neurosis|An Undying Love for a Burning World
|Ca7riel & Paco Amoroso|Free Spirits
|Nirosta Steel|My Skyscraper
|Vince Staples|Cry Baby
""", note="Unranked.")

src("guardian", "The Guardian", "https://www.aol.co.uk/articles/50-best-albums-2026-50-140028000.html", "albums", 50, """
6|Madonna|Confessions II
7|Gilla Band|Pugnello
8|Wendy Eisenberg|Wendy Eisenberg
9|Phoebe Bridgers|Lost Weekend
10|Grace Ives|Girlfriend
11|underscores|U
12|Slayyyter|WOR$T GIRL IN AMERICA
13|Kelela|New Avatar
14|My New Band Believe|My New Band Believe
15|Mitski|Nothing's About to Happen to Me
16|Aldous Harding|Train on the Island
17|Troye Sivan|She's the Best
18|Kacey Musgraves|Middle of Nowhere
19|Jill Scott|To Whom This May Concern
20|Mandy, Indiana|URGH
21|Nirosta Steel|My Skyscraper
22|Sophia Stel|The Greatest Album of All Time
23|@|Autosmile
24|Tara Clerkin Trio|Somewhere Good
25|Michael Kiwanuka|Fudge
26|The Tubs|Hard Life
27|Boards of Canada|Inferno
28|Vince Staples|Cry Baby
29|L'Rain|Fata Morgana
30|Momoko Gill|Momoko
31|Fine|Jazz Dreams
32|Dry Cleaning|Secret Love
33|Olof Dreijer|Loud Bloom
34|Shygirl|Swallow!
35|Kim Petras|Detour
36|Thundercat|Distracted
37|Erykah Badu & The Alchemist|Before the World Blows
38|Nia Archives|Emotional Junglist
39|Westside Cowboy|It Goes On
40|Hekt|Forever
41|Avalon Emerson & the Charm|Written Into Changes
42|Kibo|Kwengletaria: Ragamyff
43|Kurt Vile|Philadelphia's Been Good to Me
44|Lambchop|Punching the Clown
45|Chanel Beads|Your Day Will Come
46|Arlo Parks|Ambiguous Desire
47|Nick Hakim|I Can See
48|Fcukers|Ö
49|Genesis Owusu|Redstar Wu & the Worldwide Scourge
50|Kelsey Lu|So Help Me God
""", note='Numbers 6 to 50. The top five had not been revealed when this was read.')

src("zoladz", "The New York Times (Lindsay Zoladz)", "https://www.albumoftheyear.org/list/2741-the-new-york-times-lindsay-zoladzs-best-albums-of-2026/", "albums", 10, """
1|Phoebe Bridgers|Lost Weekend
2|Nirosta Steel|My Skyscraper
3|Madonna|Confessions II
4|Tinashe|Popstar
5|Greg Freeman|All Set the Bone
6|Cameron Winter|Live at Carnegie Hall
7|The Womack Sisters|The Womack Sisters
8|Grace Ives|Girlfriend
9|Charli XCX|Music, Fashion, Film
9|Charli XCX|Wuthering Heights
10|Star Moles|Highway to Hell
""")

src("caramanica", "The New York Times (Jon Caramanica)", "https://www.albumoftheyear.org/list/2740-the-new-york-times-jon-caramanicas-best-albums-of-2026/", "albums", 10, """
1|Tiffany Day|HALO
2|Zach Bryan|With Heaven on Top
3|Drake|ICEMAN
3|Drake|MAID OF HONOUR
3|Drake|HABIBTI
4|Abraham Vazquez|No Me Despedí
5|Emma Ogier|Fly 1111
6|PISS|you made me / skin on linen
7|Pz'|No Turning Back
8|Ella Langley|Dandelion
9|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
10|underscores|U
""")

src("quietus", "The Quietus", "https://www.yearendlists.com/2026/quietus-albums-of-the-year-2026", "albums", 100, """
1|MPTL Microplastics|Sod In Heaven
2|Kelela|New Avatar
3|Gilla Band|Pugnello
4|Shovel Dance Collective|Everything in Readiness
5|Curbside Lambsear|Put Rings on All My Fingers to Weigh Down My Hands
6|France|Good Thoughts, Bad Thoughts
7|Factory Floor|One Trip
8|Nuhara|Rama
9|Leo Chadburn, Phaedra Ensemble|English Dancing Master
10|Guttersnipe|Extinction Burst!
11|Squarepusher|Kammerkonzert
12|Charli XCX|Music, Fashion, Film
13|Wendy Eisenberg|Wendy Eisenberg
14|Quiet Light|Blue Angel Sparkling Silver 2
15|La Tène|Melnetta / Tardive
16|underscores|U
17|Trá Pháidín|Cloch 's Claí
18|Richard Skelton & Lawrence English|Noon
19|One Leg One Eye|Crone
20|Tinashe|Popstar
21|Sunn O)))|Sunn O)))
22|Finn Loxbo|Lummernikt
23|L'Rain|Fata Morgana
24|Bethlehem بيت لحم|Bethlehem بيت لحم
25|Blackhaine|Saints in the Wethouse
26|Tara Clerkin Trio|Somewhere Good
27|Boards of Canada|Inferno
28|Dialect|Full Serpent
29|Joshua Chuquimia Crampton|Anata
30|My New Band Believe|My New Band Believe
31|PISS|You Made Me / Skin on Linen
32|Build Buildings x Molly Gochman|Continuum
33|Juni Habel|Evergreen In Your Mind
34|Anthony Child|Beginning of the Shadow
35|Sourdure|Outredore
36|@|Autosmile
37|B0YG1RL|B0YG1RL
38|Cocanha|Flame Folclòre
39|Kristen Gallerneaux|Life Day
40|Radie Peat|No Human Tongue Can Tell
41|Another Country $$$$|Cursed Frame
42|Sideshow|Tigray Funk
43|Bergrún Snæbjörnsdóttir|Skinweeper
44|Neurosis|An Undying Love for a Burning World
45|Kemialliset Ystävät|Joskussaaret
46|10LEC6|Ako Akas
47|TOMO|Wheel of Life
48|Godflesh|Decay
49|Relentless Youth Club|Dźivo Droma
50|Dry Cleaning|Secret Love
51|Gnod|Chronicles of Gnowt (Vol 2)
52|Saint Abdullah & Eomac|When the Sandbox Has No Edge
53|Kim Gordon|Play Me
54|Foetus|Halt
55|Caterina Barbieri & Bendik Giske|At Source
56|Storefront Church|Blue Movie
57|Faucheuse|Comme un Poignard
58|Hakushi Hasegawa|Honest Feeling Album
59|The Heads|yourprettyplaceisgoingtohell
60|Marina Herlop|Dja Dja
61|Xaviersobased|Xavier
62|Armand Hammer|Snakes & Ladders
63|Lea Bertucci|The Days Pass Quickly Immersed in the Shadow of Eternity
64|Tiiva|This Could Be a Start
65|Hey Colossus|Heaven Was Wild
66|K.O. QUEEN|GIRLS! GIRLS! GIRLS!
67|Bill Orcutt & Mabe Fratti|Almost Waking
68|Phillip Golub|Partisan Ship
69|Deafkids|Cicatrizes do Futuro
70|Warning|Rituals of Shame
71|Pat Thomas & XT|Strata, Act (Joy Contemporary)
72|James Ellis Ford|Lost in Another World
73|More Eaze|Sentence Structure in the Country
74|Nick Granata|My Heart Is Running Backwards! A Martial Artist! With a Closed Fist! Woof!
75|gyyuck|GYYUCK
76|Aja Ireland|Moult Mouth
77|Melvins, Napalm Death|Savage Imperial Death March
78|Elizabeth Vogler|Le Carnaval Perdu
79|Reigns|The Antigeist
80|Fake Dust|Decrepitizing Din of the Cerebral Psyopticon
81|Kirara|Recovering
82|Oren Ambarchi|Cooked
83|Panopticon|Det hjemsøkte hjertet
84|Lord Jah-Monte Ogbon|As of Now
85|Jaeychino|If You Knew
86|megiapa|Intentions
87|Prairie Princess|Jewish American Prairie Princess
88|Legs on Wheels|Gobble
89|FRANTX|IDUTYDU
90|Marisa Anderson|The Anthology of UnAmerican Folk Music, Vol. 1
91|Fine|Jazz Dreams
92|Bad Mothers Union|Sore Losers
93|Hedgehog|Mmm… Cafe Oto
94|Genesis Owusu|Redstar Wu & the Worldwide Scourge
95|Galaxians|Feel in Motion
96|Converge|Love Is Not Enough
97|Sly & The Family Drone|With Love
98|Klara Lewis|Opening
99|The Odyssey Cult|Vol. 3
100|The Shits|Diet of Worms
""")

src("crack", "Crack", "https://www.yearendlists.com/2026/crack-magazine-the-top-50-albums-of-2026", "albums", 50, """
1|Tinashe|Popstar
2|Fine|Jazz Dreams
3|amil raja|ephemera
4|Picture|Uuuuuuuu
5|300SkullsAndCounting & Jenny Sparks|This Is Spa Town!
6|underscores|U
7|GB|Herzsprung
8|Anthony Calonico|Spacious Heart
9|Alewya|Zero
10|Simo Cell & Abdullah Miniawy|Dying Is the Internet
11|DNGDNGDNG|Vestigio
12|Dawuna|African Family Laptop Musick
13|Kelela|New Avatar
14|@|Autosmile
15|Fontaines D.C.|Dopamine Chamber
16|Sideshow|Tigray Funk
17|Nirosta Steel|My Skyscraper
18|Jaeychino|If You Knew
19|K Wata|Give U Space
20|Phoebe Bridgers|Lost Weekend
21|Loidis|From the Toolkit of Lovers
22|Hekt|Forever
23|Feeble Little Horse|Bitknot
24|Bill Orcutt & Mabe Fratti|Almost Waking
25|Maxime Denuc|Club Imperiale
26|Basma & Temir Alcy|NAD (ناض)
27|Kibo|Kwengletaria: Ragamyff
28|Father Dionysios Tabakis|Paradise Metal
29|This Is Lorelei|The Singer in My Band
30|Topdown Dialectic|False LP A
31|Wendy Eisenberg|Wendy Eisenberg
32|Olof Dreijer|Loud Bloom
33|Kurt Vile|Philadelphia's Been Good to Me
34|Vince Staples|Cry Baby
35|Gilla Band|Pugnello
36|Tony Bontana|My Name
37|The Crying Nudes|DJ
38|Aldous Harding|Train on the Island
39|RIP Magic|1,2,3
40|Beatrice M.|Sinking
41|Heavensouls|Westside Trapped
42|DJ Plead|Please
43|Holy Tongue|Basilikum
44|DJ Ramon Sucesso|Sexta dos Crias 2.0
45|Thoom|Everyday, Everything Is at Stake
46|Kim Gordon|Play Me
47|Shackleton|Euphoria Bound
48|Cate Kennan|Shadows
49|YHWH Nailgun|Magazine
50|Madonna|Confessions II
""")

src("roughtrade", "Rough Trade", "https://www.yearendlists.com/2026/rough-trade-albums-of-the-year-2026", "albums", 100, """
1|Phoebe Bridgers|Lost Weekend
2|Kneecap|Fenian
3|Fcukers|Ö
4|Overpass|Elsewhere, Always
5|Gorillaz|The Mountain
6|Mary in the Junkyard|Role Model Hermit
7|Jalen Ngonda|Doctrine of Love
8|Fat Dog|Cancel Me (I'm Tired)
9|Mandy, Indiana|URGH
10|Vanishing Twin|Archives
11|Westside Cowboy|It Goes On
12|Interpol|This Mirror Weighs a Ton
13|My New Band Believe|My New Band Believe
14|Pigeon|Outtanational
15|Vince Staples|Cry Baby
16|Jack White|Frozen Charlotte
17|Tyler Ballgame|For the First Time, Again
18|The Durutti Column|Renascent
19|Kristin Hersh|Sugar on Blackstone
20|The Molotovs|Wasted on Youth
21|Ratboys|Singin' to an Empty Chair
22|Man/Woman/Chainsaw|Cannonball
23|Getdown Services|Massive Champion
24|Friko|Something Worth Waiting For
25|This Is Lorelei|The Singer in My Band
26|Shygirl|Swallow!
27|Boards of Canada|Inferno
28|Basement|Wired
29|Slayyyter|WOR$T GIRL IN AMERICA
30|Memorials|All Clouds Bring Not Rain
31|James Blake|Trying Times
32|Ezra Collective|Here Because of Hope
33|Haylie Davis|Wandering Star
34|Twisted Teens|The Holy Cross Tigers
35|Aldous Harding|Train on the Island
36|Angine de Poitrine|Vol. II
37|Broken Social Scene|Remember the Humans
38|Joshua Idehen|I Know You're Hurting, Everyone Is Hurting, Everyone Is Trying, You Have Got to Try
39|ear|Rumspringa
40|Snocaps|Snocaps
41|Blondshell|Violins
42|The Avalanches|No Bad Memories
43|Fontaines D.C.|Dopamine Chamber
44|underscores|U
45|Lily Allen|West End Girl
46|Julia Jacklin|The Gem
47|Charli XCX|Music, Fashion, Film
48|Peaches|No Lube So Rude
49|Orville Peck|Mule
50|A$AP Rocky|Don't Be Dumb
51|Lambchop|Punching the Clown
52|Sleaford Mods|The Demise of Planet X
53|Overmono|Pure Devotion
54|Jungle|Sunshine
55|Queens of the Stone Age|Perfecth
56|Mike D|Thank You
57|Mitski|Nothing's About to Happen to Me
58|Deary|Birding
59|Ceremony|Tell Me Your Dream
60|DIIV|ZIRP!
61|Greg Mendez|Beauty Land
62|Radie Peat|No Human Tongue Can Tell
63|Muna|Dancing on the Wall
64|Beck|Ride Lonesome
65|Joyeria|Decay Decay Decay
66|Digitalism|Optimism
67|Max Richter|While the Flood Rages
68|Beabadoobee|Pylon
69|Lime Garden|Maybe Not Tonight
70|Cameron Winter|Live at Carnegie Hall
71|The Bevis Frond|Horrorful Heights
72|Tommy Lefroy|The Precariat
73|Angel Du$t|Cold 2 the Touch
74|The Cribs|Selling a Vibe
75|Iceage|For Love of Grace & the Hereafter
76|De La Soul|Cabin in the Sky
77|Cardinals|Masquerade
78|The Delines|The Set Up
79|RAYE|This Music May Contain Hope
80|Hemlocke Springs|The Apple Tree Under the Sea
81|Brigitte Calls Me Baby|Irreversible
82|PVA|No More Like This
83|Courtney Barnett|Creature of Habit
84|Dry Cleaning|Secret Love
85|Joe Pernice|Sunny, I Was Wrong
86|Dagmar Zuniga|in filth your mystery is kingdom / far smile peasant in yellow music
87|The Itch|It's the Hope That Kills You
88|The Reds, Pinks & Purples|Acknowledge Kindness
89|Victoryland|My Heart Is a Room With No Cameras in It
90|Robyn|Sexistential
91|Arlo Parks|Ambiguous Desire
92|Alela Diane|Who's Keeping Time?
93|Dove Ellis|Blizzard
94|The Bobby Lees|New Self
95|Modern Woman|Johnny's Dreamworld
96|Feeble Little Horse|Bitknot
97|MT Jones|Joy
98|Julianna Barwick and Mary Lattimore|Tragic Magic
99|Dexys Midnight Runners|Love
100|The Early Years|Modern Moonlight
""")

src("paste", "Paste", "https://www.yearendlists.com/2026/paste-the-50-best-albums-of-2026", "albums", 50, """
1|Heavensouls|Westside Trapped
2|Grace Ives|Girlfriend
3|SML|Spontaneous Music Live
4|Ratboys|Singin' to an Empty Chair
5|Tinashe|Popstar
6|Star Moles|Highway to Hell
7|Armand Hammer|Snakes & Ladders
8|PISS|You Made Me / Skin on Linen
9|L'Rain|Fata Morgana
10|Teller Bank$|NOAH
11|Josh Johnson|Animative
12|Twisted Teens|Blame the Clown
13|Slayyyter|WOR$T GIRL IN AMERICA
14|Cameron Winter|Live at Carnegie Hall
15|Nirosta Steel|My Skyscraper
16|Sideshow|Tigray Funk
17|@|Autosmile
18|Kelela|New Avatar
19|Tomeka Reid Quartet|Dance! Skip! Hop!
20|Kim Petras|Detour
21|Fine|Jazz Dreams
22|Elucid & Sebb Bash|I Guess U Had to Be There
23|Westside Cowboy|It Goes On
24|Gregory Uhlmann|Extra Stars
25|Wendy Eisenberg|Wendy Eisenberg
26|underscores|U
27|Aldous Harding|Train on the Island
28|zayALLCAPS|My Uncle Told Me Some Real Ass Sh*t on the Phone Yesterday
29|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
30|Greg Freeman|All Set the Bone
31|Kelsey Lu|So Help Me God
32|Phoebe Bridgers|Lost Weekend
33|Nashpaints|Everyone Good Is Called Molly
34|Jess Williamson|A Mile South of Heaven
35|Charli XCX|Music, Fashion, Film
36|Lex Walton|Ultimate Love Forever
37|Ibrahim Alfa Jnr|Infinite Black Inside
38|My New Band Believe|My New Band Believe
39|Ana Roxanne|Poem 1
40|Gilla Band|Pugnello
41|Lily Seabird|Lightspheres on Their Way
42|Immanuel Wilkins|Immanuel Wilkins Quartet: Live at the Village Vanguard Vol. 1
43|Asher White|Love Aggregates
44|Mandy, Indiana|URGH
45|Lambchop|Punching the Clown
46|Madonna|Confessions II
47|Neurosis|An Undying Love for a Burning World
48|Fatboi Sharif & Child Actor|Crayola Circles
49|Jill Scott|To Whom This May Concern
50|Greg Mendez|Beauty Land
""")

src("consequence", "Consequence", "https://www.yearendlists.com/2026/consequence-the-50-best-albums-of-2026", "albums", 50, """
1|Phoebe Bridgers|Lost Weekend
2|Neurosis|An Undying Love for a Burning World
3|Charli XCX|Music, Fashion, Film
4|Boards of Canada|Inferno
5|Iceage|For Love of Grace & the Hereafter
6|Ratboys|Singin' to an Empty Chair
7|The Scythe|Strictly 4 the Scythe
8|Tinashe|Popstar
9|Wild Pink|Still Coming Down
10|PISS|You Made Me / Skin on Linen
11|Westside Cowboy|It Goes On
12|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
13|Mastodon|Marrow Deep
14|Zach Bryan|With Heaven on Top
15|My New Band Believe|My New Band Believe
16|Isaiah Rashad|IT'S BEEN AWFUL
17|Jill Scott|To Whom This May Concern
18|Vince Staples|Cry Baby
19|Converge|Love Is Not Enough
20|Cain Culto|CULTO
21|Genesis Owusu|Redstar Wu & the Worldwide Scourge
22|Kacey Musgraves|Middle of Nowhere
23|Mandy, Indiana|URGH
24|Open Mike Eagle & Kenny Segal|Doomed!
25|Dua Saleh|Of Earth & Wires
26|Fontaines D.C.|Dopamine Chamber
27|Lip Critic|Theft World
28|RAYE|This Music May Contain Hope
29|Mitski|Nothing's About to Happen to Me
30|Hudson Freeman|Doom Country
31|Fred Again.. & Latin Mafia|9 Months & 50 Hours
32|Puscifer|Normal Isn't
33|Kelela|New Avatar
34|Standing on the Corner|Standing on the Corner II
35|Johnny Blue Skies & the Dark Clouds|Mutiny After Midnight
36|Remi Wolf|Mud
37|Chat Pile|Who Loves the Sun
38|Robyn|Sexistential
39|Mon Rovîa|Bloodline
40|Trueno|Turrazo
41|Troye Sivan|She's the Best
42|Truck Violence|The weathervane is my body
43|Fcukers|Ö
44|The Strokes|Reality Awaits
45|Protomartyr|Hotel Usona
46|Wishy|Nature's Pill
47|Karol G|No Me Arrepiento de Sentir Tanto
48|Ministry|Hate to Go – Take Out or Delivery
49|zayALLCAPS|My Uncle Told Me Some Real Ass Sh*t on the Phone Yesterday
50|Jack White|Frozen Charlotte
""")

src("uncut", "Uncut", "https://www.yearendlists.com/2026/uncut-80-best-albums-of-2026", "albums", 80, """
1|Phoebe Bridgers|Lost Weekend
2|Aldous Harding|Train on the Island
3|Boards of Canada|Inferno
4|Lambchop|Punching the Clown
5|Neil Young and the Chrome Hearts|Second Song
6|Bill Callahan|My Days of 58
7|Paul McCartney|The Boys of Dungeon Lane
8|Johnny Blue Skies & the Dark Clouds|Mutiny After Midnight
9|The Rolling Stones|Foreign Tongues
10|Dry Cleaning|Secret Love
11|The Durutti Column|Renascent
12|Angine de Poitrine|Vol. II
13|Beck|Ride Lonesome
14|Tara Clerkin Trio|Somewhere Good
15|Kacey Musgraves|Middle of Nowhere
16|The Tubs|Hard Life
17|Lee "Scratch" Perry and Mouse on Mars|Spatial, No Problem.
18|Jack White|Frozen Charlotte
19|Jeff Parker ETA IVtet|Happy Today
20|Kim Gordon|Play Me
21|The Lemon Twigs|Look for Your Mind!
22|The Womack Sisters|The Womack Sisters
23|Sunn O)))|Sunn O)))
24|Kevin Morby|Little Wide Open
25|Richard Thompson|Hippies, Thugs and Heroes
26|Lucinda Williams|World's Gone Wrong
27|Billy Strings|So Much for Goodbyes
28|Kurt Vile|Philadelphia's Been Good to Me
29|Radie Peat|No Human Tongue Can Tell
30|Marisa Anderson|The Anthology of UnAmerican Folk Music, Vol. 1
31|Echo & the Bunnymen|Apples for Isaac
32|Flea|Honora
33|Panda Bear and Sonic Boom|A ? of When
34|Westside Cowboy|It Goes On
35|Alabama Shakes|I Must Be Dreaming
36|Horse Lords|Demand to Be Taken to Heaven Alive!
37|Charlotte Cornfield|Hurts Like Hell
38|SML|Spontaneous Music Live
39|Greazy Alice|As Time Goes By
40|Courtney Barnett|Creature of Habit
41|The Sleeves|The Sleeves
42|Thomas Dollbaum|Birds of Paradise
43|Dinosaur Jr.|There Near
44|Julia Jacklin|The Gem
45|Gorillaz|The Mountain
46|Julia Holter|Materia
47|Mildred|Fenceline
48|Teenage Fanclub|Do Not Dare to Dream
49|L'Rain|Fata Morgana
50|Brown Horse|Total Dive
51|Seefeel|Sol.Hz
52|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
53|Wendy Eisenberg|Wendy Eisenberg
54|Ratboys|Singin' to an Empty Chair
55|Jake Xerxes Fussell|The Old Beloved Path
56|Shearwater|The New World
57|Bonnie "Prince" Billy|We Are Together Again
58|Buck Meek|The Mirror
59|Way Dynamic|Massive Shoe
60|Tinariwen|Hoggar
61|Memorials|All Clouds Bring Not Rain
62|Mitski|Nothing's About to Happen to Me
63|Brian Fallon|Not Bad for New Jersey
64|Margo Cilker|Little White Cross
65|Beth Orton|The Ground Above
66|Jalen Ngonda|Doctrine of Love
67|Julianna Barwick and Mary Lattimore|Tragic Magic
68|Setting|Setting
69|Ty Segall|Chrome
70|Zoh Amba|Eyes Full
71|Ellie O'Neill|Time of Fallow
72|This Is Lorelei|The Singer in My Band
73|Protomartyr|Hotel Usona
74|The Coral|388
75|Trashcan Sinatras|Ever the Optimist
76|Aja Monet|The Color of Rain
77|Liam Hayes|Dancing Backwards
78|Queens of the Stone Age|Perfecth
79|Sarah Davachi|The Will of Tongues
80|Ezra Collective|Here Because of Hope
""")

src("npr", "NPR Music", "https://www.albumoftheyear.org/list/2709-npr-musics-26-best-albums-of-2026/", "albums", 26, """
|Neurosis|An Undying Love for a Burning World
|Erik Hall, Metropolis Ensemble & Sandbox Percussion|Canto Ostinato
|Fontaines D.C.|Dopamine Chamber
|Balming Tiger|Gongbu
|Westside Cowboy|It Goes On
|Vince Staples|Cry Baby
|Jason Moran|Jason Moran Plays Duke Ellington
|Mandy, Indiana|URGH
|Lawrence Matthews|Why Not You, Brother?
|Beth Taylor & Hamish Brown|The Deeps Have Music
|Willi Carlisle|The Universal Bubba
|Fabiano do Nascimento & Vittor Santos E Orquestra|Vila
|Criolo, Amaro Freitas & Dino d'Santiago|CRIOLO, AMARO E DINO
|Tinashe|Popstar
|Armand Hammer|Snakes & Ladders
|Aldous Harding|Train on the Island
|Rincon Sapiência|Um Corpo Preto
|Cécile McLorin Salvant, Metropole Orkest & Jules Buckley|With Every Breath I Take
|Tiffany Day|HALO
|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
|L'Rain|Fata Morgana
|underscores|U
|GENA|The Pleasure Is Yours
|Josh Johnson|Animative
|Isaiah Rashad|IT'S BEEN AWFUL
|Phoebe Bridgers|Lost Weekend
""", note="Unranked. Read from Album of the Year's copy of the list.")

src("bandcamp", "Bandcamp Daily", "https://daily.bandcamp.com/best-of-2026/the-best-albums-of-2026", "albums", 20, """
|Erykah Badu & The Alchemist|Before the World Blows
|Boards of Canada|Inferno
|Dawuna|Love's Arp
|Dummy|Do You Love the Color of the Sky?
|Feeble Little Horse|Bitknot
|Hermanos Gutiérrez|Los Ojos Del Cóndor
|Helado Tropical|Helado Tropical
|The Hobknobs|Helmets Off
|Haruomi Hosono|Yours Sincerely
|L'Rain|Fata Morgana
|Mass of the Fermenting Dregs|Iwaou
|Memorials|All Clouds Bring Not Rain
|Neurosis|An Undying Love for a Burning World
|Genesis Owusu|Redstar Wu & the Worldwide Scourge
|Papangu|Celestial
|Arlo Parks|Ambiguous Desire
|Frankie Rose|HILA
|Ana Roxanne|Poem 1
|Weird Nightmare|Hoopla
|White Fence|Orange
""", note='Unranked.')

src("ra", "Resident Advisor", "https://www.albumoftheyear.org/list/2684-resident-advisors-best-records-of-2026/", "albums", 25, """
1|Various Artists|The Collected Works of Dek Bass
2|Picture|Uuuuuuuu
3|Zoë Mc Pherson & Jay Mitta|3OK
4|Devon Rexi & John T. Gast|Breathstep
5|underscores|U
6|Priori|9
7|Kelela|New Avatar
8|Various Artists|Mzansi Bass
9|xavisphone|Balança e Paixão
10|Four Tet|Wingdings
11|zakè, Ossa & ASC|Microliths and Momentary Drifts
12|PT Musik|Consumação
13|B0YG1RL|B0YG1RL
14|K Wata|Give U Space
15|Debit|Potpourri
16|DJ Plead|Please
17|Liz Harris|Music for Two Films About Water
18|Beatrice M.|Sinking
19|Azzi On The Beat|Mara Gram
20|Various Artists|American Dub Electronics
21|upsammy & Valentina Magaletti|Seismo
22|Brendon Moeller|Nothing Remains Hidden
23|Loidis|From the Toolkit of Lovers
24|YHWH Nailgun|Magazine
25|Carmen Villain|Memoria
""")

src("fader", "The Fader", "https://www.yearendlists.com/2026/the-fader-the-50-best-albums-of-2026", "albums", 50, """
1|Tinashe|Popstar
2|Chxrry|U, Me & My Ego
3|underscores|U
4|Kelela|New Avatar
5|B0YG1RL|B0YG1RL
6|Kim Petras|Detour
7|Fred Again.. & Latin Mafia|9 Months & 50 Hours
8|Chanel Beads|Your Day Will Come
9|ST6 JodyBoof|Strike Club
10|Cruel Santino|K.O.T.B - The Bomberman Chronicles
11|Navy Blue|Sir Render
12|The Femcels|I Have to Get Hotter
13|Charli XCX|Music, Fashion, Film
14|Samba Jean-Baptiste|+3
15|Robi|sorry si soy GRRRIS
16|@|Autosmile
17|Emma Ogier|Fly 1111
18|Ayra Starr|Starrgirl
19|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
20|Lilen|play
21|Skaiwater|wonderful
22|Jackzebra|Zhuang Zhuang Mixtape
23|Lone|Hyperphantasia
24|Lucy Bedroque|C
25|Alchemical Sisters|Alchemical Sisters
26|Manuel Turizo|Apambichao
27|Mike Shabb|Sewaside IV
28|Fatboi Sharif & Child Actor|Crayola Circles
29|Boards of Canada|Inferno
30|Cletus Strap|Rappers Suck.
31|Shygirl|Swallow!
32|Kuru|Backstage Hologram
33|Syd|Beard
34|Fine|Jazz Dreams
35|Ravyn Lenae|Blue Island
36|Kelsey Lu|So Help Me God
37|James Ivy|The Seams
38|Naomi Scott|F.I.G.
39|Phoebe Bridgers|Lost Weekend
40|Helen|Linda's Head
41|Poison Girl Friend|Reprises
42|Cute Door|Impossible Moose
43|Santos Bravos|Dual
44|Tiffany Day|HALO
45|Ana Roxanne|Poem 1
46|Jae Stephens|Audacity
47|iKeda|Bangs N Braces
48|Destin Conrad|Roadrunner
49|Tommy Fleece|Ultrasonic
50|Nia Archives|Emotional Junglist
""")

src("exclaim", "Exclaim!", "https://www.albumoftheyear.org/list/2674-exclaims-50-best-albums-of-2026/", "albums", 50, """
1|PISS|you made me / skin on linen
2|Phoebe Bridgers|Lost Weekend
3|Angine de Poitrine|Vol. II
4|underscores|U
5|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
6|Slayyyter|WOR$T GIRL IN AMERICA
7|Neurosis|An Undying Love for a Burning World
8|Kiwi Jr.|Blowin' Up
9|Boards of Canada|Inferno
10|Tinashe|Popstar
11|Fontaines D.C.|Dopamine Chamber
12|Aldous Harding|Train on the Island
13|Kelela|New Avatar
14|Charli XCX|Music, Fashion, Film
15|KNEECAP|Fenian
16|Aquakultre|1783
17|Dry Cleaning|Secret Love
18|Converge|Hum of Hurt
18|Converge|Love Is Not Enough
19|Mandy, Indiana|URGH
20|@|Autosmile
21|Bibi Club|Amaro
22|Chat Pile|Who Loves the Sun
23|Charlotte Cornfield|Hurts Like Hell
24|Cameron Winter|Live at Carnegie Hall
25|Sophia Stel|The Greatest Album of All Time
26|Genesis Owusu|Redstar Wu & the Worldwide Scourge
27|Loukeman|Sd-3
28|Joyce Manor|I Used to Go to This Bar
29|Madonna|Confessions II
30|Julia Jacklin|The Gem
31|Westside Cowboy|It Goes On
32|Ratboys|Singin' to an Empty Chair
33|Nixon Boyd|Every Time We Turn a Corner
34|My New Band Believe|My New Band Believe
35|Carly Rae Jepsen|Day and Night
36|Grace Ives|Girlfriend
37|Isaiah Rashad|IT'S BEEN AWFUL
38|Worldpeace DMT|Stick Around for Tea
39|Shiv and The Carvers|Always Watching
40|Mitski|Nothing's About to Happen to Me
41|Arca|XXXXX
42|Arielle Soucy|Passages
43|Charli XCX|Wuthering Heights
44|Les Louanges|Alouette!
45|Cola|Cost of Living Adjustment
46|Cadence Weapon & Junia-T|Forager
47|Protomartyr|Hotel Usona
48|Fine|Jazz Dreams
49|Le Ren|Don't Be Funny Without Me
50|Fcukers|Ö
""")

src("treble", "Treble", "https://yearendlists.com/2026/treble-the-50-best-albums-of-2026", "albums", 53, """
1|Tinashe|Popstar
2|Chat Pile|Who Loves the Sun
3|Poison Ruïn|Hymns from the Hills
4|Emma Ruth Rundle|These Killing Times
5|Fontaines D.C.|Dopamine Chamber
6|Boards of Canada|Inferno
7|Converge|Love Is Not Enough
8|Converge|Hum of Hurt
9|Cinder Well|A Blooming Body
10|Armand Hammer|Snakes & Ladders
11|Carly Rae Jepsen|Day and Night
12|Mandy, Indiana|URGH
13|Big Brave|In Grief or in Hope
14|Neurosis|An Undying Love for a Burning World
15|Ratboys|Singin' to an Empty Chair
16|Protomartyr|Hotel Usona
17|Horse Lords|Demand to Be Taken to Heaven Alive!
18|Elucid & Sebb Bash|I Guess U Had to Be There
19|Gilla Band|Pugnello
20|Station Model Violence|Station Model Violence
21|Nine Inch Nails & Boys Noize|Nine Inch Noize
22|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
23|Yard Act|You're Gonna Need a Little Music
24|Mastodon|Marrow Deep
25|Mitski|Nothing's About to Happen to Me
26|Slayyyter|WOR$T GIRL IN AMERICA
27|Water Damage|Repair
28|Sarah Davachi|The Will of Tongues
29|Denzel Curry & Kenneth Blume|II
30|Dummy|Do You Love the Color of the Sky?
31|The Twilight Sad|It's the Long Goodbye
32|Portrayal of Guilt|…Beginning of the End
33|Loraine James|Detached from the Rest of You
34|Fucked Up|Grass Can Move Stones Part 1: Year of the Goat
35|Fucked Up|Grass Can Move Stones Part 2: Year of the Monkey
36|Fucked Up|Grass Can Move Stones Part 3: Year of the Rooster
37|underscores|U
38|Phoebe Bridgers|Lost Weekend
39|Loidis|From the Toolkit of Lovers
40|Sunn O)))|Sunn O)))
41|More Eaze|Valley and Structure
42|SML|Spontaneous Music Live
43|Open Mike Eagle & Kenny Segal|Doomed!
44|Ora Cogan|Hard Hearted Woman
45|GENA|The Pleasure Is Yours
46|The Messthetics and James Brandon Lewis|Deface the Currency
47|Factory Floor|One Trip
48|By Storm|My Ghosts Go Ghost
49|Jeremiah Chiu|Edge Conditions
50|Hammok|When Does This Place Become Our Scene
51|Nirosta Steel|My Skyscraper
52|Lily Seabird|Lightspheres on Their Way
53|Heavensouls|Cantu of the Sower
""")

src("flood", "FLOOD", "https://www.yearendlists.com/2026/flood-the-best-albums-of-2026", "albums", 50, """
1|Phoebe Bridgers|Lost Weekend
2|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
3|Gorillaz|The Mountain
4|Fontaines D.C.|Dopamine Chamber
5|Slayyyter|WOR$T GIRL IN AMERICA
6|Westside Cowboy|It Goes On
7|Kacey Musgraves|Middle of Nowhere
8|Tinashe|Popstar
9|Vince Staples|Cry Baby
10|Erykah Badu & The Alchemist|Before the World Blows
11|Chat Pile|Who Loves the Sun
12|underscores|U
13|The Womack Sisters|The Womack Sisters
14|Boards of Canada|Inferno
15|Mandy, Indiana|URGH
16|Cameron Winter|Live at Carnegie Hall
17|This Is Lorelei|The Singer in My Band
18|Charli XCX|Music, Fashion, Film
19|Star Moles|Highway to Hell
20|Kelela|New Avatar
21|Julia Jacklin|The Gem
22|Mitski|Nothing's About to Happen to Me
23|PISS|You Made Me / Skin on Linen
24|Ratboys|Singin' to an Empty Chair
25|Chanel Beads|Your Day Will Come
26|Earl Sweatshirt, MIKE & Surf Gang|Pompeii // Utility
27|@|Autosmile
28|Armand Hammer|Snakes & Ladders
29|Bill Callahan|My Days of 58
30|Katie Dey|Universal Will
31|Aldous Harding|Train on the Island
32|The Avalanches|No Bad Memories
33|Interpol|This Mirror Weighs a Ton
34|Isaiah Rashad|IT'S BEEN AWFUL
35|Kelsey Lu|So Help Me God
36|By Storm|My Ghosts Go Ghost
37|Emma Ogier|Fly 1111
38|Robyn|Sexistential
39|Julia Cumming|Julia
40|Michael Kiwanuka|Fudge
41|Jack White|Frozen Charlotte
42|Angine de Poitrine|Vol. II
43|Courtney Barnett|Creature of Habit
44|June McDoom|Follow the Light
45|Tyler Ballgame|For the First Time, Again
46|Hemlocke Springs|The Apple Tree Under the Sea
47|Tomora|Come Closer
48|Death Cab for Cutie|I Built You a Tower
49|Sylvan Esso|Ow ∞
50|April + Vista|Traditional Noise
""")

src("loudquiet", "Loud and Quiet", "https://www.albumoftheyear.org/list/2672-loud-and-quiet-albums-of-the-year-2026/", "albums", 39, """
1|Charlotte Cornfield|Hurts Like Hell
2|Tara Clerkin Trio|Somewhere Good
3|Modern Woman|Johnny's Dreamworld
4|Graham Reynolds|The Portcullis
5|Protomartyr|Hotel Usona
6|Charli XCX|Music, Fashion, Film
7|Octo Octa|Sigils For Survival
8|Wendy Eisenberg|Wendy Eisenberg
9|Maria BC|Marathon
10|Lambchop|Punching the Clown
11|Radie Peat|No Human Tongue Can Tell
12|Mary in the Junkyard|Role Model Hermit
13|Iceage|For Love of Grace & the Hereafter
14|Colin Stetson & Brìghde Chaimbeul|All the Light in the World
15|Ivy Knight|Iron Mountain
16|Kevin Morby|Little Wide Open
17|Nina Winder-Lind|Wild Love
18|Gilla Band|Pugnello
19|Nirosta Steel|My Skyscraper
20|@|Autosmile
21|Mandy, Indiana|URGH
22|Kelsey Lu|So Help Me God
23|Bill Orcutt & Mabe Fratti|Almost Waking
24|Aldous Harding|Train on the Island
25|Phoebe Bridgers|Lost Weekend
26|My New Band Believe|My New Band Believe
27|PISS|you made me / skin on linen
28|Actress|Radical Frame
29|MPTL Microplastics|Sod In Heaven
30|Gold Panda|Ton Up
31|waterbaby|Memory Be a Blade
32|Fire-Toolz|Lavender Networks
33|Fine|Jazz Dreams
34|For Breakfast|Longer Than Spring
35|Spike|Spike
36|Fontaines D.C.|Dopamine Chamber
37|Greg Mendez|Beauty Land
38|Kelela|New Avatar
39|Factory Floor|One Trip
""")

src("kcrw", "KCRW", "https://www.yearendlists.com/2026/kcrw-the-26-best-albums-of-2026", "albums", 26, """
|Panda Bear and Sonic Boom|A ? of When
|Michael Kiwanuka|Fudge
|Joy Oladokun|Hope Is a Heavy Thing
|Jungle|Sunshine
|Gorillaz|The Mountain
|Fcukers|Ö
|Harmony Index|Lights On
|Arlo Parks|Ambiguous Desire
|Sparklmami|in this body
|Leon Bridges|Happiness Anytime
|Beck|Ride Lonesome
|Ed O'Brien|Blue Morpho
|James Blake|Trying Times
|Fontaines D.C.|Dopamine Chamber
|Tricky|Different When It's Silent
|Boards of Canada|Inferno
|Meshell Ndegeocello|Synonym
|Love Spells|Love Is the Law
|King Gizzard & The Lizard Wizard|Alien Metal
|Tyler Ballgame|For the First Time, Again
|Vince Staples|Cry Baby
|Aja Monet|The Color of Rain
|Spacemoth|Inward Eye
|untitled (halo)|untitled (halo)
|Hannah Lew|Hannah Lew
|Sophia Stel|The Greatest Album of All Time
""", note='Counted as unranked.')

src("albumism", "Albumism", "https://www.yearendlists.com/2026/albumism-the-50-best-albums-of-2026", "albums", 50, """
1|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
2|Interpol|This Mirror Weighs a Ton
3|Tori Amos|In Times of Dragons
4|Jessie Ware|Superbloom
5|Madonna|Confessions II
6|Jill Scott|To Whom This May Concern
7|Boards of Canada|Inferno
8|Kacey Musgraves|Middle of Nowhere
9|Meshell Ndegeocello|Synonym
10|Harry Styles|Kiss All the Time. Disco, Occasionally.
11|Robyn|Sexistential
12|Phoebe Bridgers|Lost Weekend
13|Beck|Ride Lonesome
14|Carly Rae Jepsen|Day and Night
15|Zo! & Tall Black Guy|Expansions
16|Kim Gordon|Play Me
17|Kevin Morby|Little Wide Open
18|Lalah Hathaway|Made in Chicago
19|Noah Kahan|The Great Divide
20|Cleo Sol|Gentlewoman
21|Yebba|Jean
22|Rapsody|God Gotta Afro & Gold Hoops
23|Tom Misch|Full Circle
24|Yumi Zouma|No Love Lost to Kindness
25|Ego Ella May|Good Intentions
26|Iceage|For Love of Grace & the Hereafter
27|Erykah Badu & The Alchemist|Before the World Blows
28|Caroline Rose|Gentling the Horse at the Walt Whitman Mall
29|Emma Ogier|Fly 1111
30|RAYE|This Music May Contain Hope
31|Thundercat|Distracted
32|Jack White|Frozen Charlotte
33|Anderson .Paak & Cordae|Heavy Is the Crown
34|Pete Yorn|All the Beauty
35|The Avalanches|No Bad Memories
36|Hieroglyphics|All Said and Done
37|Ella Langley|Dandelion
38|Kings of Leon|O My Beloved
39|Ezra Collective|Here Because of Hope
40|Little Big Town|It's a Dying Art
41|Naomi Scott|F.I.G.
42|Gracie Abrams|Daughter from Hell
43|Michael Kiwanuka|Fudge
44|Foo Fighters|Your Favorite Toy
45|Arlo Parks|Ambiguous Desire
46|Shania Twain|Little Miss Twain
47|Natalie Imbruglia|Algorithm
48|The Strokes|Reality Awaits
49|Melanie C|Sweat
50|Zach Bryan|With Heaven on Top
""")

src("bbc6", "BBC Radio 6 Music", "https://www.yearendlists.com/2026/bbc-radio-6-music-albums-of-the-year-2026", "albums", 25, """
|Angine de Poitrine|Vol. II
|Blackhaine|Saints in the Wethouse
|Esa Williams|Dala What We Must
|Fat Dog|Cancel Me (I'm Tired)
|Floating Points & San Francisco Ballet Orchestra|Mere Mortals
|Jesca Hoop|Long Wave Home
|Jill Scott|To Whom This May Concern
|Lip Critic|Theft World
|Mike D|Thank You
|Momoko Gill|Momoko
|Moses Boyd|Songs for Sinners
|Pan Amsterdam|Panarama
|Pet Shop Boys|A Man from the Future
|Pina Palau|You Better Get Used to It
|PISS|You Made Me / Skin on Linen
|Shearwater|The New World
|Shy One|Mali
|Sparklmami|in this body
|Tara Clerkin Trio|Somewhere Good
|The Leaf Library|After The Rain, Strange Seeds
|The Yummy Fur|Everybody Talks About the Weather
|This Is Lorelei|The Singer in My Band
|Tomora|Come Closer
|Trá Pháidín|Cloch 's Claí
|Westside Cowboy|It Goes On
""", note='Unranked.')

src("gvb", "Gorilla vs. Bear", "https://www.albumoftheyear.org/list/2680-gorilla-vs-bears-albums-of-2026/", "albums", 50, """
1|Star Moles|Highway to Hell
2|The Crying Nudes|DJ
3|Jump Source|Fold
4|Fine|Jazz Dreams
5|Jana Horn|Jana Horn
6|Hekt|Forever
7|Nashpaints|Everyone Good Is Called Molly
8|Gun Outfit|Process and Reality
9|helllhound|Here In the Valley
10|Harmony Index|Lights On
11|Jam City|My World
12|Abbey Blackwell|Dream a Day
13|Armand Hammer|Snakes & Ladders
14|Helen|Linda's Head
15|Hana Stretton|tiarn
16|Paycheque|Paycheque
17|Jess Williamson|A Mile South of Heaven
18|Panda Bear and Sonic Boom|A ? of When
19|Boyhood|I'll Dream InStead
20|Ivy Knight|Iron Mountain
21|June McDoom|Follow the Light
22|Sophia Stel|The Greatest Album of All Time
23|Tinashe|Popstar
24|Lancer|Giving Up
25|Buzzy Lee|Shoulder to Shoulder
26|BFTT|Loving (Pullman Close)
27|underscores|U
28|Marci|Mask Lady and Late Night Girl
29|Loukeman|Sd-3
30|Avalon Emerson & the Charm|Written Into Changes
31|Andy Stott|Late Loop
32|Nirosta Steel|My Skyscraper
33|Born At Midnite|Eternal BAM Nation
34|Widowspeak|Roses
35|Georgia Gets By|Heavy Meadow
36|Thoom|Everyday, Everything Is at Stake
37|Ms Ray|Melt
38|Shabazz Palaces|It's A Style Sport
39|Cate Kennan|Shadows
40|Aldous Harding|Train on the Island
41|Slayyyter|WOR$T GIRL IN AMERICA
42|Loidis|From the Toolkit of Lovers
43|Carla dal Forno|Confession
44|Ela Minus & Nick León|qué les pasó a mis amigos?
45|Fight Bite|Party!
46|Weird Baile|Collected rips 2004-2024
47|Andy Boay|Doomed
48|Alewya|Zero
49|J.tripp|HEART OF THE TOTAL ECLIPSE
50|Various Artists|you were so close
""")

src("djmag", "DJ Mag", "https://www.albumoftheyear.org/list/2721-dj-mags-top-albums-of-2026/", "albums", 50, """
|Ahadadream|P ★ K I
|Alchemical Sisters|Alchemical Sisters
|Arca|XXXXX
|Avalon Emerson & the Charm|Written Into Changes
|Beatrice M.|Sinking
|BexBlu & Paul Stephan|ALWAYS MOVING
|Black Rave Culture|Black Rave Culture Vol 4
|Boards of Canada|Inferno
|Cap1talA, Awaiting Kvng & CLARK|GRACE 4 DA HUNGRY
|Catch|The Elephant In The Room
|Dave Angel|A Time And Place
|Debit|Potpourri
|DJ Plead|Please
|DJ_Dave|Hardcore Software
|Ekkel|Me & The Ghost
|Ezra Collective|Here Because of Hope
|GENA|The Pleasure Is Yours
|Gorgon City|Aether
|gyrofield|Great Jobs
|IZCO|POWERSCROFT
|Jay Mitta|Kazi Kwanza
|JAZZWRLD|Secrets of the WRLD
|Joe James|The Ends, Never Ends
|OR (John Talabot)|Music for Empty Stadiums
|Kelela|New Avatar
|Kibo|Kwengletaria: Ragamyff
|Kid Drama|Machines and Other Things
|KMRU|Kin
|Baalti & Lapgan|Threads
|Loidis|From the Toolkit of Lovers
|Marina Herlop|Dja Dja
|Martyn|Music for Existing
|Overmono|Pure Devotion
|S.O.N.S|Time Echoes
|Safety Trance|sacrificio
|Scorcher|ADMD (All Dorks Must Die)
|Shy One|Mali
|Shygirl|Swallow!
|Simo Cell & Abdullah Miniawy|Dying Is the Internet
|Space Afrika|Quiet Storm
|Steffi|Half An Owl and A Full Moon Rising
|TeeZandos|STILL ODD
|Tinashe|Popstar
|underscores|U
|UNIIQU3|Mass Appeal
|V.I.V.E.K|The Escape To Nowhere
|Voices from the Lake|II
|W1ZZY|Voice of The 6
|Xylitol|Blumenfantasie
|Yu Su|Foundry
""", note='Unranked.')

src("atlantic", "The Atlantic (Spencer Kornhaber)", "https://www.yearendlists.com/2026/spencer-kornhaber-the-10-best-albums-of-2026", "albums", 10, """
1|Neurosis|An Undying Love for a Burning World
2|2Charm|Star Scum City
3|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
4|Tinashe|Popstar
5|Nine Inch Nails & Boys Noize|Nine Inch Noize
6|Emma Ogier|Fly 1111
7|Armand Hammer|Snakes & Ladders
8|Marina Herlop|Dja Dja
9|God of War|molly picture
10|Neil Young and the Chrome Hearts|Second Song
""")

src("nme", "NME", "https://www.nme.com/lists/end-of-year/best-albums-2026-3979017", "albums", 50, """
|Snail Mail|Ricochet
|chalk|crystalpunk
|Silica Gel|Ballad of You
|xaviersobased|xavier
|Vince Staples|Cry Baby
|Dry Cleaning|Secret Love
|Aldous Harding|Train on the Island
|Gorillaz|The Mountain
|The Strokes|Reality Awaits
|Static Dress|Injury Episode
|Six Sex|Ultra
|Liim|A Sunflower Garden in Harlem Is Hard to Find
|My New Band Believe|My New Band Believe
|Swim Deep|Hum
|Yard Act|You're Gonna Need a Little Music
|Gurriers|Nobody's Coming to Save You
|BTS|Arirang
|Chxrry|U Me & My Ego
|Ravyn Lenae|Blue Island
|Chanel Beads|Your Day Will Come
|Man/Woman/Chainsaw|Cannonball
|Gilla Band|Pugnello
|Grace Ives|Girlfriend
|Rachel Chinouriri|I Think I Spoke Too Soon
|Adult DVD|Adult DVD
|Lime Garden|Maybe Not Tonight
|Fcukers|Ö
|Elmiene|Sounds For Someone
|Haute & Freddy|Big Disgrace
|RAYE|This Music May Contain Hope
|300SkullsAndCounting & Jenny Sparks|This Is Spa Town!
|@|Autosmile
|Westside Cowboy|It Goes On
|Ceebo|Bloccstar
|Mandy, Indiana|URGH
|Kelela|New Avatar
|Robyn|Sexistential
|Ayra Starr|Starrgirl
|Cameron Winter|Live at Carnegie Hall
|PISS|you made me / skin on linen
|Slayyyter|WOR$T GIRL IN AMERICA
|Nia Archives|Emotional Junglist
|Charli XCX|Music, Fashion, Film
|This Is Lorelei|The Singer in My Band
|Fontaines D.C.|Dopamine Chamber
|Madonna|Confessions II
|Phoebe Bridgers|Lost Weekend
|underscores|U
|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
|Tinashe|Popstar
""", note="The page shows no rank numbers, so entries are unranked. The page lists the artist for My New Band Believe oddly; entered under the band's own name.")

src("clash", "Clash", "https://www.clashmusic.com/features/albums-of-the-year-2026/", "albums", 60, """
60|HAAi|DIGITiSE
59|Amelie Lens|AURA
58|Keo|Put A Smile On For Me
57|Jessie Ware|Superbloom
56|Ayra Starr|Starrgirl
55|Nia Archives|Emotional Junglist
54|Finn Wolfhard|Fire From The Hip
53|Sideshow|Tigray Funk
52|Lime Garden|Maybe Not Tonight
51|Moses Boyd|Songs For Sinners
50|Erykah Badu & The Alchemist|Before The World Blows
49|Sophia Stel|the greatest album of all time
48|Bleachers|everyone for ten minutes
47|Thundercat|Distracted
46|fakemink|Terrified
45|Paul McCartney|The Boys Of Dungeon Lane
44|Skepta|The Fork & The Knife
43|Knats|A Great Day In Newcastle
42|Angine de Poitrine|Vol.II
41|Iceage|For Love of Grace & the Hereafter
40|Converge|Love Is Not Enough
39|Beatrice M|Sinking
38|The Avalanches|No Bad Memories
37|ADÉLA|PRIMA
36|Joe James|The Ends, Never Ends
35|Aldous Harding|Train on the Island
34|Beth Orton|The Ground Above
33|300SkullsAndCounting & Jenny Sparks|This Is Spa Town!
32|Actress|Radical Frame
31|Westside Cowboy|It Goes On
30|L'Rain|Fata Morgana
29|This Is Lorelei|The Singer in My Band
28|K Wata|Give You Space
27|Ryan Beatty|Sweet Fortune
26|Fcukers|Ö
25|Troye Sivan|She's the Best
24|Dry Cleaning|Secret Love
23|My New Band Believe|My New Band Believe
22|Grace Ives|Girlfriend
21|PISS|you made me / skin on linen
20|Madonna|Confessions II
19|Slayyyter|WOR$T GIRL IN AMERICA
18|Dawuna|Love's Arp
17|Phoebe Bridgers|Lost Weekend
16|Radie Peat|No Human Tongue Can Tell
15|Tara Clerkin Trio|Somewhere Good
14|Boards of Canada|Inferno
13|Genesis Owusu|Redstar Wu & The Worldwide Scourge
12|Fontaines D.C.|Dopamine Chamber
11|Tinashe|Popstar
10|Charli XCX|Music, Fashion, Film
9|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
8|@|Autosmile
7|Space Afrika|Quiet Storm
6|Alewya|Zero
5|Vince Staples|Cry Baby
4|GENA|The Pleasure Is Yours
3|Shy One|Mali
2|Kelela|New Avatar
1|underscores|U
""", note="Entry 10 is a pair of Charli XCX releases; only Music, Fashion, Film is entered.")

src("ringer", "The Ringer", "https://www.theringer.com/2026/12/09/music/best-albums-2026-top-10-charli-xcx-phoebe-bridgers-tinashe", "albums", 15, """
1|Charli XCX|Music, Fashion, Film
2|Phoebe Bridgers|Lost Weekend
3|Slayyyter|WOR$T GIRL IN AMERICA
4|Tinashe|Popstar
5|Jess Williamson|A Mile South of Heaven
6|Ratboys|Singin' to an Empty Chair
7|underscores|U
8|Vince Staples|Cry Baby
9|The Avalanches|No Bad Memories
10|Nia Archives|Emotional Junglist
|Lex Walton|Ultimate Love Forever
|Kelela|New Avatar
|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
|Oso Oso|An Exchange of Information
|Feeble Little Horse|Bitknot
""", note="Top 10 ranked, plus five unranked honorable mentions.")

# ---- songs --------------------------------------------------------------
src("stereogum-s", "Stereogum", "https://stereogum.com/2523504/the-50-best-songs-of-2026/lists/year-in-review/2026-in-review/", "songs", 50, """
1|L'Rain|soulless cycle
2|Charli XCX|Rock Music
3|Jump Source|Shattered
4|This Is Lorelei|Oh No Now My
5|Tinashe|Melatonin
6|DIIV|Kid
7|Olivia Rodrigo|expectations
8|@|Autosmile
9|Yung Miami|Spend Dat
10|Sophia Stel|I Do
11|RIP Magic|Screwdark
12|Haute & Freddy|Femme Hysteria
13|Olivia Rodrigo|stupid song
14|AZ Chike|Look Like My Mama
15|Mitski|I'll Change For You
16|Robyn|Talk To Me
17|Kelela|idea 1
18|Nick Hakim|Real Here Now
19|SML|The Drums
20|Phoebe Bridgers|Bobby
21|Dagmar Zuniga|Even God Gets Stuck In Devotion
22|underscores|The Peace
23|Lana Del Rey|White Feather Hawk Tail Deer Hunter
24|ear|Ne Plus Ultra
25|The War On Drugs|Who's That
26|Charli XCX|Yeah
27|Belly Gang Kushington & 21 Savage|WTF Goin
28|Billboard Style|Billboard Style
29|Debbii Dawson|Where Have All The Good Men Gone?
30|Father John Misty|The Payoff
31|Madonna|Danceteria
32|Ela Minus & Nick León|qué les pasó a mis amigos?
33|daine|PQC
34|Kacey Musgraves|Dry Spell
35|Wishy|Lovesick
36|Kim Petras|Jeep
37|Slippers|Wants For Everyone
38|Olivia Rodrigo|maggots for brains
39|Drake|Janice STFU
40|God's Hate|Won't Be Disgraced
41|Slayyyter|DANCE...
42|Gouge Away|Figurine
43|OsamaSon|off that!
44|Adéla|KGB
45|Angel Du$t|I'm The Outside
46|Jess Williamson|Hum Of The City
47|Grace Ives|What If
48|Hulder|View From Nemeton
49|BabyChiefDoit|Ghetto Love Story
50|Kurt Vile|Chance To Bleed
""")

src("timeout-s", "Time Out", "https://www.timeout.com/music/best-songs-of-2026", "songs", 21, """
1|Slayyyter|Brand New Chanel$
2|Fontaines D.C.|Where Is Gone?
3|Converge|We Were Never the Same
4|The Avalanches|Can't Get Over Losing You
5|Olivia Rodrigo|drop dead
6|Radie Peat|Willow Garden
7|Gorillaz|Orange County
8|Adéla|Nicole Kidman
9|Man/Woman/Chainsaw|Nosedive
10|Ænigmatum|Pitiless Mechanism
11|Vince Staples|Cotton
12|Justice|Flower In A Hurricane
13|Charli XCX|Wink Wink
14|Shearling|Your Reward
15|Tinashe|Melatonin
16|Alex G & Paul Buchanan|Pain Is the Heart of Love
17|Thaiboy Digital & swedm®|Destiny
18|Fcukers|LUCKY
19|Madonna & Sabrina Carpenter|Bring Your Love
20|fakemink|Night, Blooming Jasmine
21|Troye Sivan|Party
""")

src("rollingstone-s", "Rolling Stone", "https://www.gmanetwork.com/news/lifestyle/hobbiesandactivities/1011637/olivia-rodrigo-tinashe-top-rolling-stone-s-best-albums-songs-of-2026/story/", "songs", 100, """
1|Tinashe|Melatonin
2|Karol G|Bby Wow
3|Ella Langley|Choosin' Texas
4|Phoebe Bridgers|I Can't Wait
5|Drake|Janice STFU
6|Bruce Springsteen|Streets of Minneapolis
7|Shakira & Burna Boy|Dai Dai
8|Harry Styles|Aperture
9|Olivia Rodrigo|u + me = 3
10|Yung Miami|Spend Dat
11|Kelela|The Bridge
12|Charli XCX|SS26
13|Belly Gang Kushington & 21 Savage|WTF Goin
14|Slayyyter|Brand New Chanel$
15|Beyoncé|Cuerpo (Tumbao)
16|Swapmeet|I Know!
17|Madonna|Danceteria
18|underscores|Lovefield
19|BTS|Hooligan
20|PinkPantheress & Zara Larsson|Stateside (Remix)
""", note="Only the top 20 of Rolling Stone's 100 were readable.")

src("ap-s", "The Associated Press", "https://www.wftv.com/entertainment/aps-top-songs-2026/WZTQJUWTO46CDPXEASN6L42KEE/", "songs", 10, """
|Ella Langley|Choosin' Texas
|Olivia Rodrigo|u + me = 3
|Ella Mai|There Goes My Heart
|Iceage|Star
|Yung Miami|Spend Dat
|Karol G|Bby Wow
|Lana Del Rey|White Feather Hawk Tail Deer Hunter
|Dalvin La Melodia|Amnesia
|Lil Baby|Dead Fresh
|Adéla|Nicole Kidman
""", note="Unranked.")

src("pitchfork-s", "Pitchfork", "https://ondarock.com/news/top-100-best-songs-2026-pitchfork/", "songs", 100, """
1|@|Autosmile
2|Cameron Winter|Emperor XIII in Shades
3|Tinashe|Melatonin
4|underscores|The Peace
5|300SkullsAndCounting & Jenny Sparks|The Ballad of St. Nick's Park
6|My New Band Believe|Love Story
7|Aldous Harding|One Stop
8|Madonna|Danceteria
9|Los Thuthanaka|Quta (capo-kullawada)
10|Miimii KDS|6 O'Clock
11|Kim Petras|Brutalist
12|Grace Ives|Stupid Bitches
13|Xaviersobased, Skrillex & Dylan Brady|Party at My Place
14|Charli XCX|Wink Wink
15|Nirosta Steel|Boss Trix (Benny's Song)
16|Olivia Rodrigo|The Cure
17|Tara Clerkin Trio|Lazy Daisy
18|Fine|Everything in the Shade
19|Wendy Eisenberg|Old Myth Dying
20|Star Moles|Born Again
21|kllhhr|Skin
22|Haruomi Hosono|Sincerely
23|Slayyyter|Dance…
24|Lex Walton|USA = Fag Nation
25|Lana Del Rey|White Feather Hawk Tail Deer Hunter
26|Kelela|Idea 1
27|Yung Miami|Spend Dat
28|ear|Ne Plus Ultra
29|Rylo Rodriguez|Low Top Vanz
30|Phoebe Bridgers|Lost Boys
31|The Femcels|Indiest Girl at School
32|Marina Herlop|Vas volant
33|The War on Drugs|Who's That
34|Ricardo Villalobos & goat (JP)|Orin (Ricardo Villalobos Variation)
35|Kurt Vile|Chance to Bleed
36|fakemink|Blow the Speaker
37|fka boursin|From Space Between
38|This Is Lorelei|Billy Came Back
39|Quiet Light|Berlin
40|Debit|Assimilate
41|Zara Larsson & PinkPantheress|Midnight Sun (Girls Trip)
42|Hana Stretton|As It Was Before This
43|Bill Orcutt & Mabe Fratti|Forced & Forced & Forced
44|K Wata|Give You Space
45|Beth Orton|Celestial Light
46|Gelli Haha|Klouds Will Carry Me to Sleep
47|Worldpeace DMT|Stratocaster
48|B0YG1RL & Novagang|Little Haiti
49|Westside Cowboy|Kick Stones (The Boys)
50|Bill Callahan|Why Do Men Sing
51|Twisted Teens|Is It Real?
52|Drake|Janice STFU
53|Robyn|Talk to Me
54|Visible Cloaks|Shapes
55|Horse Lords|Demand to Be Taken to Heaven Alive!
56|DJ Plead|pa700
57|deBasement|Cut the Line
58|Naomi Scott|Hellbent
59|Erika de Casier|Whispers
60|Pz'|Havana
61|Kacey Musgraves|Dry Spell
62|Beverly Glenn-Copeland|Light of the Heavens
63|Zsela|Kinda Guy
64|Jess Williamson|The Gem and Mineral Show
65|GB|Adrenaline
66|Carré|Hibiscus
67|Ruth Garbus|I Think I'm Ready Now
68|Dry Cleaning|Joy
69|ksuuvi|Shake n Bake
70|Harmony Index|Keep on Calling
71|Sophia Stel|Bitches Talk Shit
72|Jump Source|Shattered
73|Don Toliver|E85
74|Massive Attack & Tom Waits|Boots on the Ground
75|amil raja|Ill Be There for U
76|Cancer House|Flowers Over There
77|Heavee|Mainframe
78|Liim|R.I.P Peace
79|Chxrry|U, Me & My Ego
80|American Football|Bad Moons
81|Brat Star|Margot Tenenbaum
82|Tomeka Reid Quartet|Dance! Skip! Hop!
83|Belly Gang Kushington & 21 Savage|WTF Goin
84|Greg Freeman|Indu
85|Eliana Glass|On the Way Down (E at Home Version)
86|Avalon Emerson|God Damn (Finito)
87|730turk|Fish Grease
88|No.006|ai4.ing2q.ang4r.en2r.ang4s.i1sh.i3l.i4zh
89|Earl Sweatshirt, MIKE & Surf Gang|Leadbelly
90|Dinosaur Jr.|No Friends
91|The Durutti Column|Liars
92|Portraits of Tracy|Caught in a Jam
93|Bladee|Eyelash
94|Dewa Alit & Gamelan Salukat|Sukat Tacala
95|Iceage|Star
96|Kim Gordon|Not Today
97|Lightris|Up Down
98|Kevin Morby|Javelin
99|Lily Konigsberg|Free Byrd
100|ADÉLA|Nicole Kidman
""", note="Read from Onda Rock's report of the list.")

src("npr-s", "NPR Music", "https://www.wamc.org/2026-12-08/npr-musics-50-best-songs-of-2026", "songs", 50, """
1|Mon Laferte|No Le Regales Tu Corazón
2|Gia Margaret|Everyone Around Me Dancing
3|Colin Stetson & Brìghde Chaimbeul|Dirt Dance
4|Sophia Stel|Now I've Got a Lot You Know
5|Andrew Sa|Your Whisper
6|Noah Kahan|The Great Divide
7|PISS|blocking a scene you can't remember
8|Kacey Musgraves|Dry Spell
9|Olivia Rodrigo|Expectations
10|Yebba|Yellow Eyes
11|MUNA|So What
12|Sluice|Beadie
13|Lily Seabird|Election Day
14|Earl Sweatshirt|Leadbelly
15|mary in the junkyard|Blood
16|Tomeka Reid Quartet|dance! skip! hop!
17|Baby Rose|Friends Again
18|Robyn|Talk to Me
19|Stevie Wonder|I'm Into Livin'
20|Tierra Whack|WAX PAPER
21|Portraits of Tracy|Caught in a Jam
22|Mastodon|Your Ghost Again
23|Friko|Seven Degrees
24|Johnny Blue Skies|Don't Let Go
25|Remi Wolf|Bottle
26|Fred again.. and Jamie T|Lights Burn Dimmer
27|Bricknasty|bobinov
28|RAYE|Click Clack Symphony.
29|Third Coast Percussion and Jlin|Grannie's Cherry Pie
30|Silvia Perez Cruz|Gelando
31|X Alfonso|Unicornio
32|feeble little horse|DMT
33|Jakub Jósef Orliński|Non t'amo per il ciel
34|Jack White|G.O.D. And The Broken Ribs
35|Horse Lords|Brain of the Firm
36|Dawuna|Be Careful II
37|Danielle Ponder|SKN
38|Liim|R.I.P Peace
39|Jess Williamson|Goodbye to All That
40|Gilla Band|Crisp Pop
41|Jim Legxacy|idk idk
42|Don Toliver|E85
43|Medium Build|In My Gut
44|Joyce Wrice|Wish I Knew
45|Helado Tropical|Sensación
46|Lana Del Rey|White Feather Hawk Tail Deer Hunter
47|Daniil Trifonov|Levante
48|AZ Chike|Negative
49|Emma Ogier|Baby Don't Hurt Me
50|Isaia Huron|Maggie
""", note="Featured guests left off the artist name.")

src("fader-s", "The Fader", "https://thefader.com/2026/12/07/the-50-best-songs-2026", "songs", 50, """
1|Worldpeace DMT|Stratocaster
2|Tinashe|Melatonin
3|daine|PQC
4|underscores|Do it
5|Baby Osamaa|UPTOWN BROAD
6|Rylo Rodriguez|Low Top Vanz
7|Slayyyter|brand new chanel$
8|Andry Kiddos|por como me cuidas
9|xaviersobased|Party At My Place
10|Tiffany Day|EVERYTHING I'VE EVER WANTED
11|Trim|Coconut Water
12|Kim Petras|Brutalist
13|Rachel Chinouriri|One song away from crying
14|Frost Children|Satellites
15|The Femcels|Is Loser An Emotion You Feel Too?
16|Feid|PARADIXE
17|Ravyn Lenae|Potential
18|kuru|Pray for...
19|Robyn|Sexistential
20|CYN NARCO|PROLLY
21|Nino Paid|Cup Full of Pain
22|Olivia Rodrigo|begged
23|Solana, Killertunes|Okunkun
24|luracks|JUMP IN THE CROWD
25|LATIN MAFIA|Departamento
26|Earl Sweatshirt|Chali 2na
27|Felicity J Lord|Nilo
28|Liim|1980
29|Lucy Liyou|Crisis (Identity)
30|Angine de Poitrine|Sarniezz
31|Cavalier|Dead Birds
32|Chxrry|U, Me & My Ego
33|Luca Olivotto|The Equalizer (Original Mix)
34|Emyl Rusev, Juan Duque, Juliana|Así de Rico (Va uno a ver y ve Remizzz)
35|heavensouls|model housing
36|@|Autosmile
37|A2O LITE|NEON
38|Beth Orton|Love You Right
39|Charli xcx|SS26
40|Death Cab for Cutie|Pep Talk
41|Fox BD|I'm Adapted
42|Ninajirachi, Porter Robinson|WannaCry
43|Portraits of Tracy|This Song May Or May Not Be About An Alt-Right Influencer
44|Quiet Light|Berlin
45|Tierra Whack|TOTEM
46|WOODZ|Human Extinction
47|ADÉLA|Ain't In LA
48|VICTONY|Slick
49|Say Now|Met my match
50|diamond*|FØURS
""", note="Featured guests left off the artist name.")

src("nylon-s", "Nylon", "https://www.nylon.com/entertainment/soundcheck-100-best-songs-2026", "songs", 100, """
100|Dua Saleh|I Do, I Do
99|Romy Mars|The Rage
98|Lambrini Girls|Cult of Celebrity
97|Rockie Rode|Forever
96|Angine de Poitrine|Fabienk
95|Danny L Harle|Two Hearts
94|Blondshell|Stone Fruit
93|iKeda|Go!
92|Cara Delevingne|Out Of My Head
91|Cameron Winter|$0 - Live At Carnegie Hall
90|Erika de Casier|Whispers
89|Bad Gyal|Un Coro y Ya :)
88|Girlsweetvoiced|Tonight
87|JT|Numb
86|Wet|Are You Willing
85|Guitarricadelafuente|La Nieve
84|Frost Children|Satellites
83|Tiffany Day|Everything I've Ever Wanted
82|Troye Sivan|Party
81|Don Toliver|E85
80|Baby Nova|Hot Honey
79|Kacey Musgraves|Mexico Honey
78|Girl Scout|Simple Life
77|Kid Sistr|Maniac
76|Tommy Lefroy|Slush Puppy
75|Mackeeper|Holy Moses
74|Nettspend|Paris Hilton
73|@|Autosmile
72|Medium Build|It's Not Easy (Falling In Love)
71|EsDeeKid|RockWave
70|Feeble Little Horse|Dior
69|The Strokes|Going Shopping
68|JT Foley|Pindrop
67|Bb trickz|a la mala
66|Niko Rubio|Tokyo
65|Fakemink|Tell Me What You're Missing .
64|Spill Tab|Suckerrr
63|Slow Pulp|Better Man
62|campthehills|bray fool
61|ear|Ne Plus Ultra
60|Justine Skye|Heart Attack
59|Natanya|DON'T ASK!
58|Suki Waterhouse|Jukebox
57|Me As A Girl|I Don't Know Why I Said That
56|Snail Mail|Dead End
55|Cobrah|Dog
54|Lizzy McAlpine|A car wash and a new pair of pants
53|The Avalanches|Can't Get Over Losing You
52|Quiet Light|Self Tape
51|Porch Light|Shut Out
50|Shygirl|Mantra
49|INJI|Bright Ideas
48|Florence Road|Hanging Out To Dry
47|Ryan Beatty|Secret Language
46|Judeline|La Falda
45|beabadoobee|Write Me A Letter
44|Chxrry|Call Security
43|Adéla|Nicole Kidman
42|Gracie Abrams|Here You Come, There You Go
41|Angèle|Love Triangle
40|untitled (halo)|how to make your love (stay)
39|MUNA|It Gets So Hot
38|Fine|Sometimes I Rush
37|Emma Ogier|Rocksteady/HeavyMetal
36|The Linda Lindas|Closer
35|Say Now|Hot & talking
34|Tyla|She Did It Again
33|Fontaines D.C.|Where Is Gone?
32|Holly Humberstone|To Love Somebody
31|Rose Gray|Club To Your Arms
30|Bassvictim|Sometimes I believe in God (Sometimes I believe in Me)
29|Daine|PQC
28|Kelela|Idea 1
27|Ravyn Lenae|Bobby
26|Fcukers|L.U.C.K.Y
25|This Is Lorelei|Billy Came Back
24|Jae Stephens|Expensive & Difficult
23|Harry Styles|Season 2 Weight Loss
22|Mitski|Fireproof
21|Turnstile|Birds: Slayyyter Version
20|Julien Baker|Hound
19|2hollis|Hurt
18|Chanel Beads|Song For The Messenger
17|Grace Ives|Stupid B*tches
16|Naomi Scott|Gracie
15|Karol G|BbY WOW
14|Remi Wolf|Champagne
13|Steve Lacy|oh yeah?
12|Madonna|Danceteria
11|Robyn|Talk To Me
10|Lana Del Rey|White Feather Hawk Tail Deer Hunter
9|GENER8ION|STORM II
8|Underscores|The Peace
7|Phoebe Bridgers|The Governor's Waltz
6|Charli xcx|House
5|Sophia Stel|Molly In The Club
4|Kim Petras|Jeep
3|Tinashe|Melatonin
2|Slayyyter|brand new chanel$
1|Olivia Rodrigo|The Cure
""", note="Featured guests left off the artist name.")

src("guardian-s", "The Guardian", "https://www.diken.com.tr/the-guardiana-gore-2026nin-en-iyi-20-sarkisi/", "songs", 20, """
1|Olivia Rodrigo|Expectations
2|Tinashe|Melatonin
3|Madonna|Danceteria
4|Fontaines D.C.|Where Is Gone?
5|Robyn|Talk to Me
6|@|Autosmile
7|Phoebe Bridgers|Lost Boys
8|Adéla|Nicole Kidman
9|Slayyyter|Brand New Chanel$
10|Grace Ives|Stupid Bitches
11|Charli XCX|SS26
12|Wendy Eisenberg|Meaning Business
13|300SkullsAndCounting & Jenny Sparks|The Ballad of St Nick's Park
14|My New Band Believe|Love Story
15|Harry Styles|Aperture
16|Kim Petras|Brutalist
17|Kim Gordon|Not Today
18|Lana Del Rey|White Feather Hawk Tail Deer Hunter
19|Haute and Freddy|Dance the Pain Away
20|The Tubs|Who's Gonna Love You Now?
""", note="Read from a Turkish news summary of the Guardian's list. Where an entry named several tracks, only the first is counted. Featured guests left off the artist name.")

src("bostonglobe", "The Boston Globe", "https://www.bostonglobe.com/2026/12/23/arts/best-albums-of-2026/", "albums", 30, """
|Andrew Sa|American Rough
|The Animeros|¡Qué Bárbaro!
|Anitta|EquiQUILIBRIVM
|Billy Bragg and Wilco|Mermaid Avenue: The Complete Sessions
|Cameron Winter|Live at Carnegie Hall
|Charli XCX|Wuthering Heights
|El Rubio Acordeón|Ensamble Etéreo
|Erykah Badu & The Alchemist|Before the World Blows
|Fenne Lily|Win Win
|Fontaines D.C.|Dopamine Chamber
|Genesis Owusu|Redstar Wu & the Worldwide Scourge
|Immanuel Wilkins Quartet|Live at the Village Vanguard
|John Coltrane|The Tiberi Tapes
|Krill|Secret Language
|Los Gaiteros de San Jacinto con Fruko y Carmelo Torres|Madre Cumbia
|Morphine|Cocoon
|Mystery Skulls|Moving to New York Mixtape
|Neurosis|An Undying Love for a Burning World
|Nina Ott Trio|Loudcloud
|The Olivia Tremor Control|The Same Place
|Perennial|Modernism
|Sam Burton|Fairweather Friend
|Soma79|Drinking Songs for Children
|Termanology and Paul Wall|Repeat Repeat Repeat
|Tinashe|Popstar
|Tyler Halverson|In Defense of Drinking
|Vanishing Twin|Archives
|Vince Staples|Cry Baby
|Willow|The Thread
|The Womack Sisters|The Womack Sisters
""", note="Unranked, in alphabetical order.")

src("spectrum", "Spectrum Culture", "https://spectrumculture.com/2026/12/17/top-20-albums-of-2026/", "albums", 20, """
1|Phoebe Bridgers|Lost Weekend
2|Boards of Canada|Inferno
3|Tinashe|Popstar
4|The Twilight Sad|It's the Long Goodbye
5|Bill Callahan|My Days of 58
6|Protomartyr|Hotel Usona
7|Dry Cleaning|Secret Love
8|Vince Staples|Cry Baby
9|Mandy, Indiana|URGH
10|The Messthetics and James Brandon Lewis|Deface the Currency
11|Ratboys|Singin' to an Empty Chair
12|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
13|Slayyyter|WOR$T GIRL IN AMERICA
14|Neurosis|An Undying Love for a Burning World
15|Armand Hammer|Snakes & Ladders
16|American Football|LP4
17|The Olivia Tremor Control|The Same Place
18|Mountain Goats|Days
19|Paul McCartney|The Boys of Dungeon Lane
20|Chat Pile|Who Loves the Sun
""")

src("conversation", "The Conversation", "https://theconversation.com/the-ten-best-albums-of-2026-according-to-music-experts-296618", "albums", 10, """
1|Phoebe Bridgers|Lost Weekend
2|Paul McCartney|The Boys of Dungeon Lane
3|Rachel Chinouriri|I Think I Spoke Too Soon
4|Michael Kiwanuka|Fudge
5|Kali Malone|Before We Burn
6|Bill Orcutt|Four Louies Live
7|Morphine|Cocoon
8|Boards of Canada|Inferno
9|Godflesh|Decay
10|Olivia Rodrigo|You Seem Pretty Sad for a Girl So in Love
""", note="The page gives entry 5 as Before We Burn in its heading but names a different track in the text.")

src("clash-s", "Clash", "https://www.clashmusic.com/features/songs-of-the-year-2026/", "songs", 60, """
1|Tinashe|Melatonin
2|Alewya|Cairo FM
3|300SkullsAndCounting & Jenny Sparks|The Ballad of St Nick's Park
4|Fontaines D.C.|Where Is Gone?
5|Olivia Rodrigo|The Cure
6|Madonna|Danceteria
7|Portraits of Tracy|Caught in a Jam
8|Slayyyter|Dance
9|underscores|The Peace
10|Ecco2k|Aldehydes and Ketones
11|Zara Larsson & PinkPantheress|Midnight Sun (Girls Trip)
12|Victony|Slick
13|Skepta|Currency
14|GENA|Circlesz
15|Natanya|Candyland!
16|John Glacier|Bond Girl
17|Steve Lacy|Nice Shoes
18|@|Autosmile
19|Kelela|linknb
20|Phoebe Bridgers|Lost Boys
21|Adéla|Ain't in LA
22|Erika de Casier|Whispers
23|Vince Staples|White Flag
24|Grace Ives|Stupid Bitches
25|Kim Gordon|Not Today
26|James Blake|Doesn't Just Happen
27|Navy Blue|Belladonna
28|Ryan Beatty|Delancey
29|nomi.|Sweet Talk
30|Jump Source|Shattered
31|Jill Scott|Me 4
32|Westside Cowboy|Kick Stones (The Boys)
33|The Strokes|Lonely in the Future
34|Blackhaine|Consumer
35|Naomi Scott|Hellbent
36|Aldous Harding|One Stop
37|Lancer|If I Hurt Myself
38|Keo|That's Me
39|Soccer Mommy|Rings of Saturn
40|Troye Sivan|Party
41|Earl Sweatshirt, MIKE & Surf Gang|Leadbelly
42|My New Band Believe|Love Story
43|Carré|Hibiscus
44|Dry Cleaning|Joy
45|DJ Suzy|Dream
46|Beth Orton|Celestial Light
47|FAUZIA|Without Me
48|Yung Miami|Spend Dat
49|Bleachers|Dirty Wedding Dress
50|Kim Petras|Brutalist
51|Worldpeace DMT|Ivy
52|Chxrry|Main Character
53|waterbaby|Memory Be a Blade
54|Bel Cobain|Am I Dumb
55|LIIM|Is Loving Really Bad?
56|This Is Lorelei|Billy Came Back
57|Don Toliver|Vogue
58|Fine|Everything in the Shade
59|Tara Clerkin Trio|Lazy Daisy
60|FLO|Leak It
""", note="Featured guests left off the artist name.")

# ---- genres for the site's "For your taste" filter ---------------------------
# Words match the taste filter on the site (electronic, experimental, ambient, jazz, soul, world,
# guitar, beats...). Only albums on 3+ lists and songs on 2+ lists are tagged; anything else is
# shown under "Everything" unless it is on The Wire.
ALBUM_GENRES = {
 "300SkullsAndCounting & Jenny Sparks":"electronic experimental","Ayra Starr":"world pop","Jess Williamson":"country","BTS":"pop",
 "Lime Garden":"guitar rock","Thundercat":"jazz soul","Liim":"experimental",
 "Tinashe":"soul electronic","Olivia Rodrigo":"pop rock","Charli XCX":"electronic pop","Phoebe Bridgers":"guitar indie",
 "underscores":"electronic","Kelela":"electronic r&b","Aldous Harding":"guitar folk","Boards of Canada":"electronic ambient",
 "Slayyyter":"pop","Wendy Eisenberg":"experimental guitar jazz","Madonna":"pop","PISS":"experimental","Fontaines D.C.":"post-punk guitar",
 "Robyn":"electronic pop","Cameron Winter":"songwriter","Gilla Band":"post-punk noise","Neurosis":"metal","L'Rain":"experimental soul",
 "Ratboys":"indie rock","Tara Clerkin Trio":"experimental","Grace Ives":"pop","Vince Staples":"hip-hop","Westside Cowboy":"country",
 "Mandy, Indiana":"electronic industrial","Twisted Teens":"indie rock","Gorillaz":"electronic","Paul McCartney":"rock","@":"experimental",
 "Beck":"country","Nia Archives":"jungle","Lambchop":"country","Kevin Morby":"guitar","Sophia Stel":"electronic","My New Band Believe":"guitar",
 "Armand Hammer":"hip-hop","Angine de Poitrine":"experimental","Mitski":"indie","Nirosta Steel":"experimental","Chat Pile":"noise rock",
 "Feeble Little Horse":"shoegaze","This Is Lorelei":"indie","Fine":"jazz","Jeff Parker ETA IVtet":"jazz","Ana Roxanne":"ambient",
 "The Tubs":"guitar","SML":"jazz","RAYE":"soul pop","Fcukers":"electronic","Star Moles":"indie","Marina Herlop":"experimental",
 "Erykah Badu & The Alchemist":"soul hip-hop","ear":"experimental","Kim Gordon":"experimental noise guitar","Kacey Musgraves":"country",
 "Ecco2k":"electronic","Bill Orcutt & Mabe Fratti":"experimental guitar","Quiet Light":"experimental","Jill Scott":"soul","Xaviersobased":"hip-hop",
 'The Olivia Tremor Control':'guitar rock',
 'Genesis Owusu':'hip-hop soul','Loidis':'electronic ambient','Dry Cleaning':'guitar rock','Emma Ogier':'electronic pop','Isaiah Rashad':'hip-hop','Jack White':'guitar rock','Arlo Parks':'soul pop','Kim Petras':'electronic pop','Tiffany Day':'electronic pop','Chanel Beads':'experimental pop','Radie Peat':'world experimental','Tyler Ballgame':'guitar pop','Michael Kiwanuka':'soul guitar','Ezra Collective':'jazz beats','The Avalanches':'electronic beats','Julia Jacklin':'guitar','Protomartyr':'guitar rock','Kelsey Lu':'experimental soul','Kneecap':'hip-hop electronic','Sideshow':'electronic beats','Mary in the Junkyard':'guitar rock','Picture':'electronic experimental','The Womack Sisters':'soul','Charlotte Cornfield':'guitar country','Sunn O)))':'experimental metal ambient','Panda Bear & Sonic Boom':'electronic pop','Iceage':'guitar rock','Converge':'metal','Greg Freeman':'guitar rock','heavensouls':'electronic beats','Horse Lords':'experimental guitar','Troye Sivan':'pop','Shygirl':'electronic pop','Dummy':'guitar experimental','Jalen Ngonda':'soul','Hekt':'electronic','Kurt Vile':'guitar rock','Courtney Barnett':'guitar rock','Kibo':'electronic experimental','Avalon Emerson & the Charm':'electronic pop','June McDoom':'soul guitar','Harry Styles':'pop','The Durutti Column':'guitar ambient','Drake':'hip-hop','Bill Callahan':'guitar country','Interpol':'guitar rock','Jessie Ware':'pop soul','B0YG1RL':'electronic pop','Tomeka Reid Quartet':'jazz','Neil Young and the Chrome Hearts':'guitar rock','Tori Amos':'pop','Carly Rae Jepsen':'pop','Jungle':'soul electronic','Karol G':'pop world','The Rolling Stones':'rock','Blackhaine':'electronic experimental','Billy Strings':'country','Zach Bryan':'country','Overmono':'electronic','Shy One':'electronic beats','Sarah Davachi':'experimental ambient classical','Memorials':'experimental guitar','Alabama Shakes':'soul rock','Mastodon':'metal','By Storm':'hip-hop experimental','The Messthetics & James Brandon Lewis':'jazz guitar','Olof Dreijer':'electronic','Mike D':'hip-hop','Alewya':'electronic world','GENA':'soul beats','The Femcels':'pop electronic','Fire-Toolz':'experimental electronic','Helen':'guitar','Factory Floor':'electronic','DJ Plead':'electronic beats','Lip Critic':'electronic rock','Beatrice M.':'electronic','Tomora':'electronic','Arca':'electronic experimental','Worldpeace DMT':'experimental electronic','Beth Orton':'guitar electronic','Queens of the Stone Age':'rock','Ella Langley':'country','Thoom':'experimental electronic','Lex Walton':'pop rock','Naomi Scott':'pop','Greg Mendez':'guitar','Victoryland':'guitar electronic','The Strokes':'guitar rock','YHWH Nailgun':'experimental rock',
}
SONG_GENRES = {
 "daine":"electronic beats","Don Toliver":"hip-hop","Rylo Rodriguez":"hip-hop","Frost Children":"electronic pop",
 "Portraits of Tracy":"electronic","Chxrry":"pop","Erika de Casier":"electronic soul","Liim":"experimental",
 "Tinashe":"soul electronic","Yung Miami":"hip-hop","Adéla":"electronic","Slayyyter":"pop","@":"experimental","Karol G":"pop",
 "Ella Langley":"country","Olivia Rodrigo":"pop","Belly Gang Kushington & 21 Savage":"hip-hop","Madonna":"pop","Drake":"hip-hop",
 "The War On Drugs":"guitar","Lana Del Rey":"pop","Kurt Vile":"guitar",
 'Fontaines D.C.':'guitar rock','Kim Petras':'pop','300SkullsAndCounting & Jenny Sparks':'electronic experimental','Phoebe Bridgers':'guitar',
 'Grace Ives':'pop','My New Band Believe':'guitar','This Is Lorelei':'guitar rock','Kim Gordon':'experimental guitar','Troye Sivan':'pop',
 'Zara Larsson & PinkPantheress':'electronic pop','Aldous Harding':'guitar','Harry Styles':'pop','Westside Cowboy':'country','Fine':'jazz',
 'VICTONY':'world','Tara Clerkin Trio':'experimental','Naomi Scott':'pop','Beth Orton':'guitar','Dry Cleaning':'guitar rock',
 'Earl Sweatshirt, MIKE & Surf Gang':'hip-hop','The Avalanches':'electronic','Fcukers':'electronic','Tomeka Reid Quartet':'jazz','Quiet Light':'experimental',
 'underscores':'electronic pop','Kelela':'electronic soul','Charli XCX':'electronic pop','ear':'electronic experimental','Jump Source':'electronic','Robyn':'electronic pop','Kacey Musgraves':'country','Iceage':'guitar rock',
}


# Spotify album ids and covers, looked up with Spotify search and checked by hand (artist and title match).
# Key = artist as written in the lists. Albums not here fall back to a Spotify search link.
SP = lambda i, c: {"spotify": f"https://open.spotify.com/album/{i}", "art": f"https://i.scdn.co/image/ab67616d0000b273{c}"}
SPOTIFY_ALBUMS = {
 "Tinashe": SP("06CjF89lLSSiVWXujVVtQs","f8dc54881b35310061266cdf"),
 "Charli XCX": SP("4bR7pd6TVS53l24qFV4wI8","238e2ff91714a8db91b8a64d"),
 "Phoebe Bridgers": SP("2NSzwyYvQvdOQAoEjrlw9c","25a647ace83ba32770ab5d0f"),
 "Kelela": SP("0t1I0Ic8IzTND3sesj9tDE","15c00fa655da7d2b186a470c"),
 "Aldous Harding": SP("0AePRMHymMl4oHBb5EuGiV","73870381d130b608e2deb080"),
 "Boards of Canada": SP("0mu3EvWYfNwBfISSg0q03p","c0588d9dcd8bd9e7a7845844"),
 "Slayyyter": SP("7u2puM5UcBisapXsAMG5jA","ae88eba898aaa0458dc2806b"),
 "Wendy Eisenberg": SP("461pbwQf3k7oOQ43DZjzf5","272a63020eaf0549aaec739f"),
 "Madonna": SP("1CWY6mfnuLlF4BKRLFcUDQ","2e45924aa55275c64280cada"),
 "Robyn": SP("6RYCig4T2bEZu2gnM0OxRL","95462e3fa8aca9db0fdd8c19"),
 "Gilla Band": SP("5pTvVhdMVV24CQep4GA38F","9816a8a78822e098f7f4458e"),
 "Neurosis": SP("0RgxfKNGhyiKlbkO4DO5rR","bd767c768b96b538e09be7af"),
 "L'Rain": SP("6jqiV5zozY66Gaw6YiFW2g","9ea5a26ce4370090fc6698f4"),
 "Ratboys": SP("74sjx2H7SMLQkZrJscHw8Y","36759abf53baa9daf1e49c7e"),
 "Tara Clerkin Trio": SP("4dGGdBotbFZuEYfuTdtFB6","eca1b78d8aa6be72c94ba0a8"),
 "Mandy, Indiana": SP("2W2pytiTdjR0VArgmbQD3M","515f91e90266ff3cdc78e7c8"),
 "Gorillaz": SP("1RvJmGd47lKS4XMXs9j8hD","eeb01b41f48210d032d1b6a4"),
 "@": SP("53a19c7TkUcgvZ1lnPLQCr","93c812017763535bb202b703"),
 "Lambchop": SP("4rcilPF4UhNyu09ahQt5zM","9e938c9a43d7bdc1b8b3c905"),
 "Kevin Morby": SP("4SE1kVQva7akjFCMxFiP7U","470e488aa6f4be979eefc329"),
 "Angine de Poitrine": SP("3FqqIeynZXFBcyLS9FlWMo","4821b77fd92093513d7634b5"),
 "Mitski": SP("2M9F3AsbWy7n4LwmJ8pqEu","be1cdc30c83c5822adac15a9"),
 "Nirosta Steel": SP("0yZchhNCCIzegjc1ElL5Em","ee4d016041b30616091da153"),
 "Chat Pile": SP("2ITnf8HOokOJxjv483Dszk","ab1229a45362b56b4d06a405"),
 "Feeble Little Horse": SP("5wpfyoOxAVSVtzszRHVcIZ","b89878a9b4cf4b7b71625711"),
 "This Is Lorelei": SP("24cxezS5U9YTFapgKpYG16","c456875e0df6d8195f4b5545"),
}
SPOTIFY_SONGS = {  # single-release albums on Spotify
 "Tinashe": {"spotify": "https://open.spotify.com/album/228ian0XYKvFtY1UchZy5d", "art": "https://i.scdn.co/image/ab67616d0000b27351a09fe2151501375959f883"},
}

# ---- matching ------------------------------------------------------------
def norm(s):
    s = s.replace("$", "s").replace("@", " at ").replace("&", " and ")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "", s)

def akey(a):
    k = norm(re.sub(r"^the\s+", "", a.strip(), flags=re.I))
    return k

ALIASES = {  # alternate spellings seen across lists -> one key
    "drake|habibtifomo": "drake|habibti",
    "jeffparkerandetaivtet|happytoday": "jeffparkeretaivtet|happytoday",
    "denzelcurryandkennethblume|ii": "denzelcurryandkennybeats|ii",
    # Twisted Teens put out three records together; lists name different ones, so count them as one pick
    "twistedteens|blametheclown": "twistedteens|trilogy",
    "twistedteens|floridawaterblues": "twistedteens|trilogy",
    "twistedteens|theholycrosstigers": "twistedteens|trilogy",
}
TITLE_OVERRIDE = {"twistedteens|trilogy": "Blame the Clown / Florida Water Blues / The Holy Cross Tigers"}

def build(kind):
    items = {}
    srcs = [s for s in SOURCES.values() if s["kind"] == kind]
    for s in srcs:
        for rank, a, t in s["items"]:
            key = akey(a) + "|" + norm(t)
            key = ALIASES.get(key, key)
            it = items.setdefault(key, dict(artist=a, title=TITLE_OVERRIDE.get(key, t), ranks={}, score=0.0, _k=key))
            it["ranks"][s["id"]] = rank
            # points: ranked lists give 1 down to ~0 by position; unranked give 0.5
            it["score"] += (1 - (rank - 1) / s["size"]) if rank else 0.5
            if len(a) > len(it["artist"]) and a.lower() == it["artist"].lower(): it["artist"] = a
    out = []
    for it in items.values():
        it["n"] = len(it["ranks"])
        it["score"] = round(it["score"], 3)
        out.append(it)
    out.sort(key=lambda x: (-x["n"], -x["score"], x["artist"].lower()))
    return out

albums, songs = build("albums"), build("songs")

# Reuse Spotify links and cover art the weekly lists already found for the same record
def known_links():
    root = pathlib.Path(__file__).resolve().parent.parent / "site" / "data"
    out = {}
    for f in ("archive.json", "latest.json"):
        try: d = json.loads((root / f).read_text())
        except Exception: continue
        for ed in d.get("editions", {}).values():
            for wk in ed.get("weeks", []):
                for it in wk.get("items", []):
                    if not it.get("artist") or not it.get("title"): continue
                    k = akey(it["artist"]) + "|" + norm(it["title"])
                    cur = out.setdefault(k, {})
                    if it.get("spotify_url") and "spotify" not in cur: cur["spotify"] = it["spotify_url"]
                    if it.get("art") and "art" not in cur: cur["art"] = it["art"]
    return out
KL = known_links()
for it in albums + songs:
    k = akey(it["artist"]) + "|" + norm(it["title"])
    for f in ("spotify", "art"):
        if KL.get(k, {}).get(f): it[f] = KL[k][f]
data = {
    "updated": datetime.date.today().isoformat(),
    "sources": [{k: v for k, v in s.items() if k != "items"} | {"count": len(s["items"])} for s in SOURCES.values()],
    "lists": {s["id"]: [dict(rank=r, artist=a, title=t) for r, a, t in s["items"]] for s in SOURCES.values()},
    "albums": albums,
    "songs": songs,
}
for it in albums:
    g = {akey(k): v for k, v in ALBUM_GENRES.items()}.get(akey(it["artist"]))
    if g and it["n"] >= 3: it["genre"] = g
for it in songs:
    g = {akey(k): v for k, v in SONG_GENRES.items()}.get(akey(it["artist"]))
    if g and it["n"] >= 2: it["genre"] = g
_sp = {akey(k): v for k, v in SPOTIFY_ALBUMS.items()}
for it in albums:   # sorted by list count, so only the artist's most listed album takes the id
    if it["n"] >= 3 and akey(it["artist"]) in _sp: it.update(_sp.pop(akey(it["artist"])))
for it in songs:
    d = {akey(k): v for k, v in SPOTIFY_SONGS.items()}.get(akey(it["artist"]))
    if d: it.update(d)

# ---- cover art and Spotify links for every entry --------------------------
# Results are kept in scripts/year-2026-links.json, so each record is looked up
# once. With SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET set, anything not looked
# up yet is searched on Spotify.
# Without them the build uses the saved results only, and the page finds the
# rest of the covers in the browser.
# Each record also gets "g", a genre to show beside it: its artist's genres on
# Spotify, or else Apple's genre for the record ("" when neither has one).
# A run stops starting new lookups after BUDGET seconds and saves what it has,
# so a big backlog is worked through over a few runs instead of one long one.
# If Spotify or Apple starts refusing (rate limits), that service is left alone
# for the rest of the run.
LINKS = pathlib.Path(__file__).resolve().parent / "year-2026-links.json"
import time as _time
BUDGET, T0, OFF, MISSES = 12 * 60, _time.time(), set(), {"apple": 0}
def out_of_time(): return _time.time() - T0 > BUDGET
def find_genre(token, sp, it, kind):
    import time, urllib.request, urllib.parse
    m = None if "spotify" in OFF else re.search(r"open\.spotify\.com/(album|track)/([A-Za-z0-9]+)", it.get("spotify", ""))
    if m:
        try:
            rec = sp.http("GET", f"{sp.API}/{m[1]}s/{m[2]}", token, tries=1)
            ids = [a["id"] for a in rec.get("artists", []) if a.get("id")][:2]
            gs = []
            for i in ids:
                for g in sp.http("GET", f"{sp.API}/artists/{i}", token, tries=1).get("genres", []):
                    if g not in gs: gs.append(g)
            if gs: return ", ".join(gs[:2])
        except Exception as e:
            print("Spotify genre failed, not using Spotify for the rest of this run:", it["artist"], it["title"], e, flush=True); OFF.add("spotify")
    if "apple" in OFF: return None
    for attempt in range(2):   # Apple asks for about 20 searches a minute at most; a 5xx gets one more try
      try:
        time.sleep(3 if attempt == 0 else 10)
        q = urllib.parse.urlencode({"term": it["artist"] + " " + it["title"].split(" / ")[0], "media": "music", "entity": "album" if kind == "albums" else "song", "limit": 10})
        with urllib.request.urlopen("https://itunes.apple.com/search?" + q, timeout=20) as r:
            res = json.loads(r.read()).get("results", [])
        MISSES["apple"] = 0
        a, t = norm(it["artist"].split(" & ")[0]), norm(it["title"].split(" / ")[0])
        for x in res:
            if a in norm(x.get("artistName", "")) and t[:12] in norm(x.get("collectionName", "") + x.get("trackName", "")):
                g = x.get("primaryGenreName", "")
                return "" if g in ("Music",) else g.lower()
        return ""
      except Exception as e:
        print("Apple genre failed:", it["artist"], it["title"], e, flush=True)
    MISSES["apple"] += 1
    if MISSES["apple"] >= 3:   # three records in a row: Apple is refusing, leave it for this run
        print("Not using Apple for the rest of this run", flush=True); OFF.add("apple")
    return None
def lookup_links(items, kind):
    try: cache = json.loads(LINKS.read_text())
    except Exception: cache = {}
    token = None
    try:
        import sys; sys.path.insert(0, str(LINKS.parent.parent)); sys.path.insert(0, str(LINKS.parent))
        from build_site_data import spotify_token
        import add_tracks as sp
        token = spotify_token()
    except Exception as e:
        print("Spotify lookup off:", e)
    for it in items:
        ck = kind + "|" + it["_k"]
        if ck not in cache and token and not (it.get("spotify") and it.get("art")):
            t = "album" if kind == "albums" else "track"
            try: r = sp.search(token, it["artist"].split(" & ")[0], it["title"].split(" / ")[0], t)
            except Exception as e: print("lookup failed:", it["artist"], it["title"], e); r = None
            hit = {}
            if r:
                imgs = (r.get("images") or (r.get("album") or {}).get("images") or [])
                hit["spotify"] = (r.get("external_urls") or {}).get("spotify") or f"https://open.spotify.com/{t}/{r['id']}"
                if imgs: hit["art"] = imgs[0]["url"]
            cache[ck] = hit
        for f, v in cache.get(ck, {}).items():
            it.setdefault(f, v)
        if token and "g" not in cache.get(ck, {}) and not out_of_time() and len(OFF) < 2:
            g = find_genre(token, sp, it, kind)
            if g is not None:   # None: no answer this run, so try again next run
                it["g"] = cache.setdefault(ck, {})["g"] = g
                done = sum("g" in v for v in cache.values())
                if done % 25 == 0: print(f"genres: {done} looked up, {_time.time() - T0:.0f}s", flush=True)
    if token: LINKS.write_text(json.dumps(dict(sorted(cache.items())), ensure_ascii=False, indent=0) + "\n")
lookup_links(albums, "albums")
lookup_links(songs, "songs")
_left = sum(1 for k, items in (("albums", albums), ("songs", songs)) for it in items if "g" not in it and "genre" not in it)
print(f"Genres still to look up: {_left}" + (" (stopped at the time limit; the next run carries on)" if out_of_time() else ""), flush=True)

# Each entry of a published list points at its record in albums/songs ("i"),
# so the list pages can show the same cover and play the same link.
for kind, items in (("albums", albums), ("songs", songs)):
    at = {it["_k"]: n for n, it in enumerate(items)}
    for s in SOURCES.values():
        if s["kind"] != kind: continue
        for row in data["lists"][s["id"]]:
            k = akey(row["artist"]) + "|" + norm(row["title"])
            n = at.get(ALIASES.get(k, k))
            if n is not None: row["i"] = n

out = pathlib.Path(__file__).resolve().parent.parent / "site" / "data" / "year-2026.json"
try:   # keep the "Updated" date when only covers and links changed
    old = json.loads(out.read_text())
    if old.get("lists") and [[(r["artist"], r["title"]) for r in v] for v in old["lists"].values()] == [[(r["artist"], r["title"]) for r in v] for v in data["lists"].values()]:
        data["updated"] = old.get("updated", data["updated"])
except Exception: pass
for it in albums + songs: it.pop("_k", None)
out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
n_alb = sum(1 for s in SOURCES.values() if s["kind"] == "albums")
print(f"{n_alb} album lists, {len(albums)} albums; {len(SOURCES)-n_alb} song lists, {len(songs)} songs")
for it in albums[:25]:
    print(it["n"], it["artist"], "-", it["title"])
print("--- songs")
for it in songs[:10]:
    print(it["n"], it["artist"], "-", it["title"])
