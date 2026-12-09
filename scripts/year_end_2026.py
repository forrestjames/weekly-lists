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
""", note="One critic's personal list. The Guardian's staff albums list was not out yet.")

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

src("pitchfork-s", "Pitchfork", "https://pitchfork.com/story/best-songs-2026/", "songs", 100, """
1|@|Autosmile
20|Star Moles|Born Again
33|The War on Drugs|Who's That
35|Kurt Vile|Chance to Bleed
90|Dinosaur Jr.|No Friends
100|Adéla|Nicole Kidman
""", note="Only six entries of Pitchfork's 100 were readable (Pitchfork blocks automated reading).")

# ---- genres for the site's "For your taste" filter ---------------------------
# Words match the taste filter on the site (electronic, experimental, ambient, jazz, soul, world,
# guitar, beats...). Only albums on 3+ lists and songs on 2+ lists are tagged; anything else is
# shown under "Everything" unless it is on The Wire.
ALBUM_GENRES = {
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
}
SONG_GENRES = {
 "Tinashe":"soul electronic","Yung Miami":"hip-hop","Adéla":"electronic","Slayyyter":"pop","@":"experimental","Karol G":"pop",
 "Ella Langley":"country","Olivia Rodrigo":"pop","Belly Gang Kushington & 21 Savage":"hip-hop","Madonna":"pop","Drake":"hip-hop",
 "The War On Drugs":"guitar","Lana Del Rey":"pop","Kurt Vile":"guitar",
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
for it in albums:
    d = {akey(k): v for k, v in SPOTIFY_ALBUMS.items()}.get(akey(it["artist"]))
    if d and it["n"] >= 3: it.update(d)   # n>=3 so a second album by the same artist is not mislabelled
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
