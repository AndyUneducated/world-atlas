# World Atlas · 世界地图

[![Deploy](https://github.com/AndyUneducated/world-atlas/actions/workflows/deploy.yml/badge.svg)](https://github.com/AndyUneducated/world-atlas/actions/workflows/deploy.yml)
![React 19](https://img.shields.io/badge/React-19-61dafb?logo=react&logoColor=white)
![TypeScript 7](https://img.shields.io/badge/TypeScript-7-3178c6?logo=typescript&logoColor=white)
![MapLibre GL 6](https://img.shields.io/badge/MapLibre_GL-6-396cb2?logo=maplibre&logoColor=white)
![Vite 8](https://img.shields.io/badge/Vite-8-646cff?logo=vite&logoColor=white)
![Tailwind CSS 4](https://img.shields.io/badge/Tailwind_CSS-4-06b6d4?logo=tailwindcss&logoColor=white)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776ab?logo=python&logoColor=white)
![NumPy · SciPy · Shapely](https://img.shields.io/badge/NumPy_·_SciPy_·_Shapely-013243?logo=numpy&logoColor=white)
![PMTiles](https://img.shields.io/badge/tiles-PMTiles_·_tippecanoe-f97316)

An interactive atlas of **Homeworld**, a fictional planet. The mapped regions are China's
territories, among them North Viking Island (北维京岛领地) and the Viking Islands
(维京群岛领地); the US state of California; and Ranova (拉诺瓦岛), a tropical island
about 1,500 km south-east of California shared by 30 nations in three blocs, and claimed
whole by the United Republic it once was, now a government in exile; Vedra (维德拉岛), an
island of some 570,000 km² north-east of Ranova shared by seven states; and Ilmara (伊尔马拉岛), a cool,
rich island of 420,000 km² north-west of Vedra whose four states form a strong union with its own
parliament, court, currency, joint forces and capital district. Every place, route, party and
organisation has a card, as do 252 large companies (their own kind of card: `docs/companies.md`), and so do almost 6,500 people (heads of state and government, ministers, judges, state
officers, party leaders, commanders and their staffs), each with a career from birth and a portrait drawn by a
local image model; the 1,527 armed forces, 339 orders and decorations and 16 wars and conflicts have cards too. The 100 wonders and the 16 wars
each have an oil painting by the same local model (`pipeline/tools/paintings.py`; the wonders' scenes are in `world/wonders.yaml`).

Live site: https://world.anning.org/

## How it works

Everything on the map is generated from the YAML files in `world/`. Nothing in
`public/data/` is edited by hand.

```mermaid
flowchart LR
  W["world/*.yaml<br/>canon and generator parameters"] --> B["pipeline/build.py"]
  B --> R["one region per territory<br/>cn-nv, cn-vk, cn-ao, cn-es, us-ca, ranova, vedra, ilmara"]
  R <-.-> C[(".cache/regions<br/>one result per region")]
  R --> M["merge: crossings,<br/>traffic and service"]
  M --> D["public/data<br/>GeoJSON, entities, terrain PMTiles"]
  D --> V["pipeline/verify.py"]
  D --> T["pipeline/tiles.py<br/>tippecanoe → PMTiles"]
  D & T --> A["React + MapLibre app"]
```

Each region (territory) is built on its own from its generator file. Its terrain, coast,
districts, roads, railways, streets and buildings come out as one result, which is cached
under the hash of its inputs and the pipeline code. The regions are then merged: lines
between territories are joined through their undersea tunnels, and the traffic and service
figures on the route cards are computed over the whole map.

| Path | Contents |
|:--|:--|
| `schema/` | The cards' definition (M313): one file per kind of card, the shapes they share and every enumerated value with its names; the build's validation and the site's types and tables of names all come from it ([`docs/schema.md`](docs/schema.md)) |
| `world/planet.yaml` | Planet and coordinate reference system |
| `world/registry/` | China and the US (ISO 3166-1), Ranova's blocs, party internationals, required facilities, building types, licence plates, insignia traditions (`insignia.yaml`), how forces are numbered (`numbering.yaml`), the file stem of each state (`files.yaml`), the known debt the checks let stand (`debt.yaml`: every list is empty since M322; the two classes still open, pictures drawn before recipes were kept and careers not fully typed, are only counted, in `debt-ceiling.yaml`), how many general officers a state may have and how high its ranks may stand, by regime and strength (`rank-bands.yaml`, M324), and the flag system (`flag-system.yaml`) with every flag's design record (`flags/`) |
| `world/divisions/` | Administrative divisions: territory, cities, districts |
| `world/features/` | Natural features: mountain ranges, rivers, lakes, coastal landforms (bays, fjords, capes, straits, islands, river mouths), peaks, passes and glaciers |
| `world/transport/` | Numbered routes (expressways, highways, cross-territory `CHN-G1…`), intercity railways and engineering standards |
| `world/places/` | Landmarks, buildings and transport facilities (airports, ports, harbours, spaceports) |
| `world/generator/` | Layout parameters: coastline, terrain, city anchors, seeds |
| `world/names/` | Stems and suffixes for generated street names (`streets.yaml`), the name pools people are named from (`pools/`) and each state's name profile (`profiles.yaml`) |
| `world/climate.yaml`, `economy.yaml`, `politics.yaml` | Climate, economy and population, and election models |
| `world/military/` | Each state's armed forces (M229), in `<stem>-<n>.yaml` (at most 60 a file, filed by state as person cards are): the forces on its card, their services, and their commands, districts, theatres and fleets, with commanders, mottos, honours, rank ladders, uniforms and defence zones (see `docs/military.md`) |
| `world/party-structure/` | Each party's and organisation's organs, departments and officeholders |
| `world/people/` | The person registry (`registry.yaml`): every officeholder's permanent id (`per_…`) and frozen name; person cards (`cards/<stem>-<n>.yaml`, filed by the card's `state`, at most 120 a file; the stems are in `world/registry/files.yaml`); each state's rules for titles and honours (`honours.yaml`); what the portrait model is told (`looks.yaml`: the house style and each state's look and dress) |
| `public/portraits/` | One portrait per person card, `<id>.webp` at 768×1024, drawn locally (see Portraits below) and committed |
| `public/orders/` | One picture per order, `<id>.webp` at 768×768, drawn locally and committed |
| `pipeline/` | Python generator |
| `src/` | Web app |

The pipeline is seeded and deterministic: the same YAML always produces the same map.
Changing a city's area, moving its anchor, or adding a route only means editing YAML and
re-running the build.

Rivers, coastal landforms, peaks, passes and glaciers are found by the generator. An entry in `world/features/`
names one with `detect: {kind, at_km}`, which claims the nearest landform of that kind.
After each build, `.cache/candidates-<territory>.json` lists every landform found,
named or not, with its district and size, so new ones can be named by adding entries.

Entities can also be added or edited in bulk from a spreadsheet:
`npm run data:import -- file.csv` checks every row and writes into `world/` only if the
whole file passes. Templates and a guide (in Chinese) are in [`templates/csv/`](templates/csv/README.md).

Standard buildings come in batches. A place takes its subtype and site from a building type
(`type:`, from `world/registry/building_types.yaml`), and a building group (`groups:` in a places
file) lays its members out on fixed slots from one anchor, along the district's streets.
`npm run data:add -- batch.yaml` mints the ids, picks free spots, checks the batch and writes it
(template: [`templates/batch/places.yaml`](templates/batch/places.yaml));
`npm run data:place` checks where places stand against the last build in seconds, without
building, and `npm run data:place -- --free <district> --type <type>` lists free spots.

## Conventions

- **IDs.** Each entity has a permanent ID (`div_…`, `nat_…`, `rte_…`, `poi_…`, `bld_…`, `pty_…` for parties)
  that never changes. Business codes (division codes, state codes, route numbers) are
  separate fields and may change. They always run in order with no gaps: when a route or
  division is added, removed or regraded, the numbers after it close up, and freed numbers
  are reused.
- **Status.** `canon` comes from the world setting. `generated` was filled in by the
  generator or an assistant and is pending review. `draft` is a work in progress (the
  default for rows imported from CSV).
- **Names.** BCP 47 keys: `zh`, `en`, and the local languages of each region: the
  fictional Viking (`art-x-viking`) and Buckham (`art-x-buckham`) on North Viking Island
  and the Viking Islands, Tavrunaq (`art-x-tavrunaq`) on the Arctic Ocean Territory, Ivuran
  (`art-x-ivuran`) on the Everlong Summer Islands, Spanish (`es`) in California, and on
  Ranova Ranovan (`art-x-ranova`) and Kasiri (`art-x-kasiri`); on Vedra Vanian
  (`art-x-vanian`) and Arshaveti (`art-x-arshaveti`); on Ilmara Halvic (`art-x-halvic`) and
  Meersk (`art-x-meersk`).
- **Hierarchy.** Country → territory (`dependency`) → city (`locality`) → district
  (`borough`), following the Overture Maps division subtypes. Ranova belongs to no country:
  its nations are themselves `country` entries with no parent; the United Republic in exile
  is a country like the others, marked `uncontrolled` for the capital and area it does not
  hold. Vedra's seven states are likewise parentless countries; Vania and Kastria have
  first-level units (`dependency`: provinces, autonomous regions, a colony, an occupied zone)
  above their cities; Ilmara's four states have none, and form a union, which is a bloc with a
  `nation` block (`world/registry/blocs.yaml`): its card is laid out like a state's, and its own
  district is a city of the state it lies in. On all three islands the city is the last level the layout draws; its
  districts and counties (wards, M238–M239, in `world/divisions/*-wards.yaml`, each state
  with its own word for a county) are split from the city's land afterwards, so the city's
  streets, places, elections and economy stay the city's. A ward grows from its seed to hold
  the places its card names, until it has its area (M275, `pipeline/atlas/wards.py`); its
  economy, people, climate and vote are computed like any district's and add up to the city's
  (M273).
- **Cards of a level are equally full.** Every division carries what the fullest cards of its
  level do, wherever it lies: `pipeline/verify.py` lists any that lack a field or a card's
  worth of text.
- **No footholds.** A city or district holds no piece of land beside a sibling's other than
  its main one (M237): the partition's last pass hands such a piece to the neighbour it
  touches, and `pipeline/verify.py` checks it.
- **Codes.** The World Geographic Code ([`docs/codes.md`](docs/codes.md)): the globe in 10°
  zones (`K04` = 10°–20°N, 150°–140°W). A state or territory has a three-letter code (`KAS`),
  a numeric code from its capital's zone and its serial there (`130501`), and from them its
  calling code (`+130501`) and domain (`.kas`). Divisions extend their parent's code two digits
  a level (`VAN-01`, `VAN-01-03`), every city has a city code (`VAN SVT`). China and the
  United States keep their real ISO codes. Licence plate prefixes follow each state's own rule
  (`world/registry/plates.yaml`): usually two letters for a territory, province or city and one
  character for the town below, but some states use three, one or none. Every card that shows a
  plate draws it whole (M274): the registry also gives each state's colours, signs and serial
  pattern, and what differs in one of its divisions.
- **Politics.** A legislature has one or more chambers, each with how it is chosen (elected,
  delegated by member units, appointed, hereditary, by lot, by sector) and its powers; delegated
  chambers take their seats from the units' governing parties. Vania's and Kastria's provinces have
  governments and assemblies of their own. Institutions are stored under plain names (领地议会) and
  shown with their place outside their own card. Parties carry organs, departments, the offices
  their people hold and the party international they belong to.
- **People.** Leaders, former leaders, heirs, ministers, judges, speakers, state officers, provincial
  governors, mayors, party leaders and their seconds (总书记, 秘书长), the heads of organisations, and the commanders and
  key posts of every armed force have person cards (`world/people/cards/`),
  all with the same parts in the same order: born, posts held now, career from birth, party, life and
  honours; rank, clerical rank and titles only where they apply. Card text links a place, party or
  organisation as `[[id]]`; every full name of a person with a card is a link wherever any card's text names them
  (found in the site, longest name first). The build checks
  dates, ages, birthplaces, that every office the cards give a person is among their posts (tied by the id of the
  body each post is held in, M311; the line after a person's name is their own first post), each
  state's rules for titles and honours (`world/people/honours.yaml`), and that everyone in scope has
  a card. How people are named (name pools, the eight things a name follows, Chinese spellings) is in
  [`docs/names.md`](docs/names.md), with the wording every card shares (fixed fields, honours, the full names of
  forces and institutions). A part a card has nothing for is left out: the site shows a section only when the card fills it.
  A career is a list of records (M318): each entry says what it is (`kind`: born, study, early work, post, side post,
  a break, an investigation, exile, retirement, a lost election, a dismissal, a resignation …), and a post its line of
  work, centre or local, how it stands to the post before, the card of its body and the rank reached. From those
  fields the build holds every typed career to its rules and each state's people to the mix of its family of
  regime (`world/people/careers.yaml`: how many cross departments and sectors, go abroad, are passed over, lose an
  election, are investigated and return; every band is held at the state and over the family, and must be one the
  rows of `posts` leave room for), in `pipeline/atlas/careers.py`; a seat has one holder at a time, and nobody joins a
  party before it was founded; a writer of careers changes `career` and nothing else, which
  `pipeline/tools/people.py careers --base <commit>` checks; careers written before M318 are counted
  debt until rewritten ([`docs/people-research.md`](docs/people-research.md) 第六节, [`docs/debt/careers.md`](docs/debt/careers.md)).
  The rules the site and the build share (the world's present year, 2050; the order of a person's roles;
  the `[[id]]` link pattern) are in one file, `src/lib/people-rules.json`. The portrait at the top of a
  person's card, like the flag at the top of a place's, opens large on a click. Each portrait's pose, light,
  background, expression, brushwork and suit colour are picked from `_vary` in `world/people/looks.yaml` by the
  person's id, so the people of a state do not all sit alike; a portrait that still came out too like another in
  its state is listed in `world/people/portrait-takes.yaml` and drawn again as a second take.
- **Orders and decorations.** Each state's orders, medals, honorary titles and court honours are in
  `world/people/orders/<state>.yaml` (`issuer`: the state, territory, province or union that awards it; type, precedence, founding year, grades, what they are given for, design,
  ribbon stripes, origin, and the prompt for a picture of the highest grade); `world/people/honours.yaml` keeps each
  state's cult and pomp. The build ties every honour line of a person card to the order it names (the grade, years
  and repeats read from the line, so the line stays the one record) and lists the holders, by grade, on the order's
  card; a person's honours show the ribbon, drawn from its stripes, and link the order. The explore list groups
  orders by state in order of precedence.
- **Armed forces.** Each state's forces are in `world/military/<stem>-<n>.yaml` (M316), down to
  regiments and battalions (level 3): the forces its card lists at the top, their services below, their regional
  commands, and the subunits of every force big enough to have them (levels 0–1 of 1,000 or more, level 2 of 5,000 or
  more, and in the seven military powers of 1,000 or more: a build check). A
  force names its commander and its other key posts (`offices`: deputies, chiefs of staff, commissars, chaplains,
  senior enlisted advisers …, by the state's own system; M248), each of whom must have a person card, with a rank
  from the state's ladder where they hold one (enlisted grades, civilians, clerics, honorary and former ranks
  excepted); a portrait of an officer wears the uniform of the force they serve in. It also names its motto,
  honorary titles, collective honours (tied to the order cards like a person's), equipment, uniform (which dresses
  its commander's portrait) and, for districts and fleets, a defence zone: a list of the state's divisions that the
  build joins into one area in `public/data/zones.geojson`, drawn by the "defence zones" layer. A zone may be whole
  cities or districts and counties; its tier (1–3) is how many forces above it, itself included, hold a zone, and a
  force with a zone of its own may go to level 3 (a front-line regiment, a garrison). Zones are coloured by service
  (land, sea, security), drawn by tier with a switch for each, and named with the unit's echelon mark (XX a division);
  a zone's name opens its force's card. Force names link wherever card text gives them in full, like people's names;
  the explore list shows each state's forces as a tree. What a force is is written on its record, not read from its
  name (M314): its service (`branch`: stated, or its type's, or that of the force above it), its own kinds of troops
  (`arms`), its echelon, its own `number`, and the union whose joint force it is (`union`); the build holds the name's
  wording to the number and the echelon, holds each state's numbered formations to a run without gaps unless
  `world/registry/numbering.yaml` accounts for them, and stops on a fault. A rank ladder grades its general officers'
  rungs (M324: `grade`, what a rung stands for whatever it is called), a state says what family its regime is of
  (`nation.regime`) and each of its top-level forces whether it is regular, and `build.py --check` holds each state's
  generals to the band of its regime and regular strength (`world/registry/rank-bands.yaml`: a top rank between two
  grades, a count per thousand troops); a state whose ranks are inflated on purpose says so in a sentence its card
  shows, and must then be above its band. The branches a state's card shows under each force come from the force cards. The rules for writing them are in `docs/military.md`.
- **First load.** The first visit downloads about 40 MB. The waiting screen shows sentences from the cards, the size
  downloaded, the speed and the time left, says when the network is slow, silent or gone, and reconnects by itself
  (`docs/loading.md`).
- **Wars and conflicts** (M268–M269). `world/conflicts.yaml` holds a card for each conflict a state's card lists among
  its wars (14): the sides (states, forces, commanders; a side may be no state, such as insurgents or a breakaway
  regime), status and years, the ground fought over, cause, outcome, ceasefire terms, casualties and refugees, and an
  overview. The build ties each state's war entries to the cards by name and checks both ways. Each card opens with an
  oil painting (`pipeline/tools/paintings.py`, the same local model as the portraits, one house style), and selecting
  it lights up its states and its forces' zones on the map. The explore list has a "wars and conflicts" group.
- **Unit insignia** (M266). Every force has a badge, drawn by rule at build time (`pipeline/atlas/insignia.py`, written
  to `public/insignia/<id>.svg`, not committed): the state's tradition in `world/registry/insignia.yaml` gives the
  outline, colours and its own symbols; the force's level gives the marks (a service's colour band, a division's
  number, a battalion's bend); what the force is (its `arms`, and the arms its type gives) picks the charge from a library of about a hundred
  symbols, unless its record settles it (`charge`); the registry is keyed by branch, arm and id, never by a pattern
  on names (M314). The build
  checks that no two badges are alike, every charge stays inside its outline and stands out from its field, and each
  state's badges vary. The badge heads the force's card and opens large; subunit lists show it small; on the map (M271) a
  first-tier defence zone's name carries its badge from zoom 6, loaded when first needed and dropped first where
  names crowd.
- **Map menu.** One list (M242): a row for each kind of layer with its line drawn as the map draws it and a switch
  for each level it has (boundaries: nation, province, city, district; defence zones: tiers 1–3; roads; rail;
  surface), the on-screen controls, and along the bottom the tools, appearance and language. Every boundary is one
  administrative colour, its level told by width and dash; the accent colour marks only the selection (M241).
- **Explore list.** Six categories (M243) — places, politics, military, transport, nature, buildings and wonders —
  each folding its groups (countries; territories and provinces; cities; districts and counties; …; stations; ports;
  every other named building), each group its subgroups by state or kind.
- **Flags.** Every flag below a state (cities, provinces, parties, organisations) has a design
  record in `world/registry/flags/` that gives its era, pattern, what it inherits and what each
  colour and charge means; the record replaces the entity's own `flag` and `flag_notes`.
  `world/registry/flag-system.yaml` holds each state's palette and rules for its cities, after the
  research in [`docs/flags-research.md`](docs/flags-research.md). Card text tells a flag's use and
  story, not its look.
- **Regions.** Each territory has one generator file, `world/generator/<region>.yaml`
  (`cn-nv`, `cn-vk`, `cn-ao`, `cn-es`, `us-ca`, `ranova`, `vedra`, `ilmara`); its natural features live in `world/features/<region>-*.yaml` and are
  only matched and used for street names inside that region.
- **Routes.** Four grades, the same in every territory: national expressways `NVI-G1…`,
  territorial expressways `NVI-S1…`, territorial highways `NVI-S101…` and city roads
  `NVI-X1…`: the owner (a territory's or state's code, or for roads across a whole island its
  landmass code, `K04A`, `N05A`), the series letter and the number. Expressways between
  territories are `CHN-G1…` (`world/transport/cn-xtr.yaml`). California has territorial
  highways and county roads only, under real-style numbers (`I-5`, `US-101`, `SR-1`, `G4`, and the private `P48`);
  Ranova has territorial highways `K04A-S101…` and Masovoly's military roads, whose
  `MAS-PA` codes are random, not a series; Vedra and Ilmara have territorial highways `N05A-S101…` and `O03A-S101…`. A route's
  `via` lists cities or districts; `ring`, `straight` (straight legs, crossing hills and
  water on structures) and per-leg `legs` overrides shape the path. Territorial routes name
  a `shield` glyph for the upper half of their sign.
- **Engineering.** `world/transport/engineering.yaml` holds the standard of each road and
  rail network: grade limits, bridge and tunnel thresholds, unit costs in US dollars, speed
  limits, cross-sections and technical data. The generator derives each route's bridge and
  tunnel lengths (and names its longest bridge and tunnel), construction cost, yearly upkeep
  and per-segment speed limits from it. Daily traffic, lanes, railway ridership and headways
  come from gravity models over the people along each line. Expressways, territorial
  highways and railways carry a `background` (why and how they were built), and each
  territory names the `operators` of its expressways, highways and railways.
- **Streets.** City streets are generated from the `streets` section of a generator file:
  each district's built-up area gets arterials (主干道), collectors (次干道) and local
  streets (支路) in a planned, mixed or organic style. Fixed names such as 人民大道 are
  pinned to grid lines under `named`; all other names are composed from the stems and
  suffixes in `world/names/streets.yaml`. Arterials and collectors are clickable routes;
  local streets are drawn and labelled only.
- **Buildings.** The blocks between a city's streets are filled with generated building
  footprints whose type (slab estates, towers, courtyard blocks, shops, houses, sheds, parks)
  follows the district style, optionally weighted per district (`mix`). Places with a `site` (size and layout template) are drawn as
  clickable landmarks; streets and generated buildings keep out of their grounds.
  The `airport`, `port` and `spaceport` layouts draw runways, piers and launch pads, and an
  optional `angle_deg` turns a site to an absolute bearing (east = 0°, counter-clockwise).
  A `harbour` is a dug-basin port: its `terminals` (`container`, `bulk`, `oil`, `roro`) fill
  the moles between the basins in order, behind breakwaters and in front of a rail yard. An
  `offshore_port` is a reclaimed island whose sea bridge lands next to the harbour named in
  `bridge_to`. Ports and harbours snap to the nearest coast and airports and spaceports step
  inland off the water, so sites stay in place when the districts are repartitioned.
- **Railways.** Intercity and freight lines in `world/transport/*-rail.yaml` list their stops (cities
  or districts) and are laid over the terrain with gentler gradients than roads; `ring` and
  `legs` (straight legs) work as on roads, `tech`
  sets their operating and design speeds, and an optional `trains_per_day` fixes the
  timetable instead of a demand-driven headway. City metro
  lines come from the `metro` section of a generator file and stay inside a district's
  built-up area. Stations are places of subtype `station`; lines and stations get IDs
  derived from stable keys, so they survive rebuilds.

## Development

Requirements: Node 22.12+ (CI uses 24) and Python 3.12+ (CI uses 3.14).

```sh
pip install -r pipeline/requirements.txt
npm install
npm run gate        # build public/data and run every check: the gate (the same as `npm run data`)
npm run dev         # http://localhost:5173
```

`npm run gate` (`scripts/gate.sh`) is the one list of what must pass before a push, and CI runs the same script
(`--ci`). It prints a line per step with its exit status and seconds, ends with `PASS` or `FAIL` and exits non-zero on
any failure; each step's output is kept in `scratch/gate/`. `npm run gate -- --fast` runs the checks that need no
build (the site's types and reading layer, the checks of the sources, the key of the Linux record) in well under a
minute. After a deploy, `npm run live` (`scripts/live-check.py`) asks the site which commit it was built from
(`data/build.json`) and prints `PASS` when that is `HEAD` ([`docs/engineering.md`](docs/engineering.md), 关口).

`npm run ship -- "<commit message>"` (`scripts/ship.sh`, M328) is the gate, the commit, the push, the wait for the
CI run of that commit and the live check, as one command with an honest exit code at every stage: it works only on
`main`, stops on a gate that says `FAIL`, lists the new files and adds none that is not named (`--add <path>`,
`--add-all-new`, or `--without-new` to leave them), never adds `.claude/` or `scratch/`, never amends or forces.
`--no-wait` returns after the push and `--watch-only` waits for the run of `HEAD` alone; `--dry-run` says every step
and does none. `npm run state` prints where the work stands from the coordinator's state file. How work is carried
from an order to the live site (the state file, questions to the owner at plan time, the register of things noticed
and not changed, subagents' records and their screening) is in [`docs/working-state.md`](docs/working-state.md), and
what "done" means for each kind of change in [`docs/review.md`](docs/review.md) 九.

`pipeline/requirements.txt` pins numpy, scipy and shapely. The deployed site is built by CI on Linux, and that build
is the truth: a build on another system differs in a few generated details (after M316 a Mac's build differs from a Linux build of the same sources in five lines' paths; a Linux build on ARM and one on x86 are byte for byte the same),
so what the Linux build generates is recorded in `world/registry/linux-build.json` and every machine checks against
it; `npm run data:linux` makes the Linux build here, in a container that is CI's system by definition (Ubuntu 24.04
and the Python build `pipeline/python-version` names, which the workflow installs too), and brings its record in
([`docs/platforms.md`](docs/platforms.md)).

A build is one pipeline of steps in three stages (`pipeline/atlas/pipeline.py`; [`docs/engineering.md`](docs/engineering.md), 一条流水线):

| Stage | What it does | Starts from |
|:--|:--|:--|
| map (`atlas/mapstage.py`) | each region in its own process, cached by its key; the merge; lines between territories; traffic; climate; the layers, road graph and terrain archive into `public/data` | the sources without their text; kept whole in `.cache/map` |
| cards (`atlas/cardstage.py`) | card text, states, economy, elections, companies, plates, forces, people, orders, insignia, conflicts, pictures, where each card belongs, the figures text names by token, thumbnails, wards | the map stage's result, every time |
| write | `entities.json`, `zones.geojson`, `manifest.json`, `warnings.json` | the cards |

With the stage caches warm, rebuilding every region takes about 4 minutes on an 18-core machine (one process per
region, the largest started first; 3 min 40 s with the cards, measured 2027-01-01); when nothing the map is made of
has changed the map stage is skipped and a build takes about 45 seconds. The whole gate then takes about a minute and
a half, and its fast tier 11 seconds. The build says which it did: `map: cached`, or `map: made again, because …`. Every command of `pipeline/build.py` is these same steps and the same table of checks
(`atlas/checks.py`); they differ in where the run starts and whether it writes:

| Option | Effect |
|:--|:--|
| (none) | The map stage where its inputs changed (regions that did not change come from `.cache`), then the cards and write stages. It exits 3, with the data written, if the build has a warning |
| `--check` | The checks of the sources alone, in about 11 s (`npm run data:check`) |
| `--lint` | `--check`, then the cards stage as a dry run on the last map with every check a build stops on and those that hold only publication (a stale picture, the debt ratchet), writing nothing: about 45 s, exit 1 on any problem (`npm run data:lint`). It is a writer's check between builds and no step of the gate: the build and `verify.py` run every one of its rows. It needs a map that has every card of the sources: with none built, or a new place or line the map has not, it stops with one sentence naming the command |
| `--text` | The cards and write stages on the map as last built, in about 45 s: enough after editing notes, traits, parties, forces, person cards, orders or conflicts. If anything the map is made of has changed it stops and says what: run a build |
| `--only <region> …` | Rebuild only the named regions (`cn-vk`, `ranova`, …); the others come from their last cached result, even if out of date. Such a map is not today's: `--text` and verify.py refuse it, and the next plain build rebuilds exactly the regions that were out of date |
| `--fresh` | Ignore the cached map, regions and stages |
| `--audit-map` | Build every region (or those of `--only`) from nothing and compare each with its stored result; stores and writes nothing, exits 1 on a difference or when there is nothing stored to compare (about 4 minutes) |
| `--jobs N` | Regions built at once, one process each (default: one per core, at most 8) |

The map is rebuilt when anything it reads changes: its code (every module the map stage can run, its imports read
from the syntax tree by `atlas/cache.py`), what those modules read of `schema/` (the values of the enumerations and
tables they name, not the files' bytes), the machine that builds it (system, processor, C library, Python, the
numeric libraries, GEOS and Pillow), or its sources, the order of their records included (M331: the map depends on
it) and the table each record stands in (M334: a road and a railway are told apart by their table). The
code of the cards (ranks, careers, people, figures …), the checks of the sources (`atlas/worldcheck.py`, M331) and
the parts of `schema/` only cards or checks use are not among them (M327): the map stage does not run them, every build is held to that
(the interpreter reports each function that runs while the map is made, and the build stops on one outside the key),
and `pipeline/tests/mapkey.py`, a step of the gate, holds the stored regions to it again. An edit there costs a
text-only build, not a rebuild of every region and a Linux build. `python pipeline/build.py --audit-map` builds every
region from nothing and compares it with its stored result, byte for byte; `.github/workflows/audit.yml` runs it
weekly. What it reads is recorded, not listed by hand: the regions
and the steps after them read the world through a recorder and are stopped on a table their key does not cover, or
on a file of `world/` they open for themselves. It is built without card text, so an edit to text never rebuilds it.
A step of the cards stage declares the card keys it adds, removes or changes and is held to them on every run; a
check is registered once and runs in every command that has what it needs. While the map stage writes `public/data`
the last output waits in `.cache/data.prev` and is put back if the map stage fails; once a map is made it is kept,
and if the cards stage then stops, `public/data` holds that map's layers until `--text` writes the cards.
`verify.py` (about 45 s) runs the cards and write stages a second time from the same map and compares the bytes with
the files on disk.

Adding a region, step by step, with the scaffold command `pipeline/new_region.py`:
[`docs/adding-a-region.md`](docs/adding-a-region.md).

### One definition per kind of card

What a card of each kind holds is said once, in `schema/` (M313, `docs/engineering.md` §7, [`docs/schema.md`](docs/schema.md)):
`schema/kinds/<kind>.json` gives a kind's fields (required unless the key ends in `?`), the field that says what type
of it a card is, how it belongs, its pictures, its seats (where the card names who holds an office, and whether the
holder is a person with a card, a person of the registry or a name only) and the keys a source record may write
besides; `schema/enums.json` gives every enumerated value with its zh/en name, icon and explore-panel group;
`schema/types.json` the shapes kinds share. Both sides read it:

- `npm run gen` (`scripts/gen-schema.mjs`) writes `src/lib/schema/*.gen.ts`: `Entity` as a union of the kinds' card
  types told apart by `kind`, the tables of names, the icons, the explore groups, the seats. `npm run check:schema`
  (the first step of `npm run build` and of CI) fails when they differ from what the definition gives.
- `pipeline/atlas/schema.py` reads the same files: `--check` holds the definition to itself and every source record's
  keys to its kind (a misspelt key, or a spelling a migration retired, is refused); `--lint`, `--text` and a full build
  hold every card to its kind before `entities.json` is written, and stop on any fault; `verify.py` runs it again.
  The pipeline's lists of allowed values (force types, organisation types, languages …) are read from the definition.
- `npm run test:site` holds every built card to its kind a second time, in JavaScript, before running the readers.

Adding a field, a type or a kind is: edit `schema/`, run `npm run gen`, fix what `tsc` and `--lint` then ask for.

### The site's reading layer

The site reads a card's data through one layer, `src/lib/read/` (M312, `docs/engineering.md` §4). Each piece of
information has one function, used by the card, every list, search and the explore panel, so the same card cannot
read two ways in two places:

| What | Reader | Rule |
|:--|:--|:--|
| Where a card belongs | `stateOf` / `ownState`, `lineage`, `ancestorsOf`, `parentOf` / `ownParent`, `whereOf`, `spansOf`, `isWithin`, `nearestAbove`, `pathLabel`, `issuerOf`, `seatOf` (`belong.ts`) | The build writes `ancestors` nearest first for every kind of card, and `state`: the state or territory the card is or is part of (`pipeline/atlas/belong.py`, by the `belongs` of each kind's definition in `schema/kinds/`; none for a bloc, a conflict, an order a union awards). A road or range of an island that enters more than one state has `spans`, those states by their share of it, and no `state`; its card says "crossing A and B". An order names who awards it as `issuer`, in the sources and the data |
| Colour | `accentColor` (`colour.ts`) | Always `#RRGGBB`: the card's own; else the one it takes from its network, its line or its party; else the own colour of the nearest thing it lies under, then its state's; else the atlas's. A division's is the colour the map draws it in |
| Mark | `markOf`, drawn by `<EntityMark size>` (`mark.ts`, `components/EntityMark.tsx`) | A person's portrait (in a list its thumbnail), a force's insignia, an order's ribbon and medal, a company's logo, a flag, a road's shield, a railway or metro line's colour bar, another numbered road's number plate, else the icon of its type in the card's colour. A place that flies another card's flag (a ministry) has its type's icon as its mark; the flag heads its card through `fliesFlagOf` |
| A person's career | `careerOf` (`person.ts`) | Line by line (M318): each entry's date and words, what it is (`kind`), the kind's name as a small label for the kinds that are not ordinary work (`label` in `schema/enums.json` `career_kind`), and whether it runs beside the main line (`side`). `career` is sealed inside the shared shape `PersonFacts`; the entry's other fields are the build's |
| A person's line and place in a list | `personPost`, `personPostSince`, `headLine`, `personRank`, `personSeats` (`person.ts`) | The line is their own first post (M311); the place is by the seat they are filed under (`subtype`, in the order of the person card's types, `schema/enums.json` `person_role`) |
| A person's party | `partyOf` (`person.ts`) | The first of the parties their card says are theirs (`member_of`, M314); their colour is that party's. One with none of them says why on the card: `independent`, or `other_party` (theirs has no card). The party line is words (it links parties they left or may not join too) and is never read for it |
| The line under a name in search | `resultLine` (`line.ts`) | A person: their state and post ("加州 · 州长"); anything else: where it lies, or for a card that lies in nothing what it is |
| What a territory calls its emblems | `emblemsAs` (`line.ts`) | A city's are the city's (市花); a territory or province calls them as its kind of unit does (`unit_type`: 区, 州, 省) |
| What a state or region does differently | `offMap`, `regionOf` / `regionsOf`, `sharedLands`, `isShared`, `landName`, `roadClass` / `roadClasses`, `unitWords`, `partyUnitWords`, `stationService` (`region.ts`) | A state's traits are data (M315): whether it is drawn on the map (`off_map`, written by the build for the states of `world/registry/countries.yaml`), what it calls the classes of its roads (`road_system`), what kind a first-level unit is and what it calls its capital, election and seats (`unit_type`), what a station serves (`serves`), and the regions with the name of their land and their states (`manifest.json` `regions`). No code tells a state by its id, its name in any language or its code: `pipeline/atlas/codecheck.py` fails `build.py --check` when it does (exceptions are registered by exact line or count in `scripts/state-names.json`) |
| Names | `displayName`, `shortName`, `otherName`, `namesOf` (a card's name in every language), `nameIn` (the name of a nested record: a legislature, an office), `typeName`, `typeHeading` (`names.ts`) | A type's name comes from the kind's enumeration in `schema/enums.json` (generated tables); a list's heading is the same row's plural |
| Kind and type | `isA`, `typeOf`, `extentOf` (`kind.ts`) | `Entity` is a union by `kind`; a component narrows to a kind before reading that kind's fields |
| Who a card seats | `seatedPeople` (`seats.ts`), drawn by `seatRow` / `PersonName` (`components/Seat.tsx`) | By the seats the kind's definition lists; a holder links to their card exactly when they have one |
| Numbers and dates | `formatNumber`, `formatQuantity`, `quantity`, `formatDistance`, `formatDate`, `formatSpan`, `formatWhen` … (`format.ts`) | A measured figure to three significant digits below 100 and whole from 100 up (0.0561, 1.23, 12.3, 650), whatever the unit; metric units as symbols in both languages, time and age as words; a date written `YYYY`, `YYYY.MM` or `YYYY-MM-DD`, in full or in figures |

**Components never read the fields behind a reader; they import the reader.** The sealed fields (`ancestors`,
`parent`, `in`, `state`, `spans`, `based`, `ward`, `short_names`, `color`, `post`, `roles`, `portrait`,
`portrait_thumb`, `image`, `logo`, `logo_mark`, `flag`, `emblem_of`, `unit_type`, `road_system`, `off_map`) are the fields marked `$sealed` in
the kinds' definitions (`schema/kinds/`); the generator leaves them out of the card types the rest of the site sees, so
reading one elsewhere does not compile. To give another field one reader: mark it `$sealed` in its kind's definition,
run `npm run gen`, write the reader in `src/lib/read/`. A reader does not guess: what the build guarantees (a state
for a person, a portrait, a name for a type) it
takes as given, and throws on a card that breaks the guarantee. The checks that hold the layer:

- `npm run check:layer` (`scripts/check-reading-layer.mjs`, part of `npm run build` and of CI). What is
  guaranteed: `tsc` rejects a read of a sealed field from a value typed `Entity` (the mechanism); and in every file
  outside the layer the script rejects a sealed name read as a property of anything (`.name`, `?.name`, a quoted
  key), one destructured out of a cast (over any number of lines), an inline object type that names one (an
  annotation, a parameter's type, an intersection, a cast), any cast or `any` (`as any`, `as unknown as`, a cast to
  a written shape), a card copied through JSON, and the patterns of `layer.json` (`toLocaleString`, `new Date(`, a
  unit typed after a value or set in its own element beside a formatted number, a mark drawn without `EntityMark`).
  The places where the same word is something else are listed one by one in `layer.json`, and a stale entry fails.
  What is not guaranteed: a field read through a type declared by name outside the layer that has it (`type Shape =
  { state?: string }`), a card walked as a bag of keys (`Object.entries(e)`), a key passed as a variable to a
  helper, `"state" in e`. A text check cannot tell these from honest code; they are left to review;
- `npm run test:site` (`scripts/site-test.mjs`, a step of the gate, beside verify): every card held to its
  kind's definition (`schema/`), then every reader run over every card of the built data by the contract in
  `src/lib/read/contract.ts`, which reads how each kind belongs from the kinds' definitions (a state wherever one is due, nothing under a state that holds no land, a division's card colour
  equal to its map colour, the mark its kind must have, a name for its type, dates the formatter can write, a card
  behind every `[[id]]` link). Every function the layer exports must be exercised by the contract, on every card
  it can be called on: an export the contract never reaches fails the test, so a reader that can throw cannot ship
  untried;
- on the data side, `pipeline/atlas/belong.py`: a build stops, writing nothing, on a card with no rule for its
  kind, ancestors out of order, a place under no division, anything lying under a landless state, a `state` other
  than the rule gives, a link to no card, a road whose share across a border is too near the sliver tolerance to
  call, or a source key that is not in the built data as written; `--lint` lists the same, and verify runs them again with the pictures
  (a portrait and its thumbnail for every person, an insignia for every force, a medal for every order, a logo for
  every company, each a file).

Should a card get through all of that and still fail to draw, an error boundary round the card, round the search
box and round its lists (tried afresh when the search text or scope changes) shows "This card could not be shown"
with its id and a way to try again, and the map goes on working. It is not a way to show a card
with something missing; the checks above are the gate.

Portrait thumbnails (`public/portraits/thumb/<id>.webp`, 96 px, about 25 MB in all) are made by the build from the
portraits (`pipeline/atlas/thumbs.py`, in `--text` too), like the insignia, and are not in git; a build redraws
only those older than their portrait.

Small tools in `pipeline/tools/` read the sources or the last build, so checks need no build or browser.
`import_csv.py` and `plot.py` need two more libraries: `pip install -r pipeline/requirements-tools.txt`.

| Tool | Use |
|:--|:--|
| `plot.py <id or lon,lat> [--km 3] [--refs]` | PNG of the built map around a place, in km: districts, streets, roads, rail, buildings, landmark sites and parts |
| `cards.py <ids or world/… files> [--min N] [--flags]` | Card text lengths, years, superlatives to verify and missing English, straight from the sources |
| `elections.py [territory] [--districts]` | Rerun the elections with the current sources: seats, cabinet, mayors, councils |
| `names.py save <file>` / `names.py diff <a> <b>` | Snapshot and compare the generated station and route names around a naming change |
| `replace.py <edits.yaml> [--dry]` | A batch of exact text replacements, applied all or nothing |
| `people.py freeze` / `people.py check` / `people.py brief <state>` / `people.py lint <cards.yaml …>` | Register everyone the last build drew or named who is not in `world/people/registry.yaml` yet (the build then takes their names from there, so nothing added later renames anyone); a state's people in scope with their roles, places and parties, for writing cards; check card files without building |
| `people.py register per_… 中文名 "English Name" …` | Register written people under ids from `new_id.py per N`; refuses an id or a name already taken, and locks the file so several writers can run it at once |
| `likeness.py [--state <id>] [--new ids.txt] [--bump]` | Portraits of one state that came out too alike (thumbnail similarity above 0.85); `--bump` gives one of each pair its next take in `portrait-takes.yaml` for `portraits.py make` to redraw |
| `portraits.py prompts [id …]` / `portraits.py make [--state <id>] [id …]` | Print each person's portrait prompt; draw the missing portraits with the local image model |
| `medals.py prompts [id …]` / `medals.py make [id …]` | Print each order's picture prompt; draw the missing pictures with the same model |
| `pictures.py status` / `pictures.py stale` / `pictures.py accept <id> --because "…"` | What the pictures were made from (`world/registry/pictures/`): how many have a recipe, which are stale because their card changed since, and the record that a stale one is still right |

Flags have two tools of their own: `python pipeline/flagcheck.py [id …]` runs the ten flag checks without a build,
and `python pipeline/flagpreview.py <group>` writes one design-record file for the flag sheet at
`http://localhost:5173/flags.html?c=records&f=<group>`.

Every new card takes an ID from `python pipeline/new_id.py <prefix> [count]` (`rte`, `poi`, `div` for the map;
`per`, `mil`, `ord`, `cfl`, `pty`, `org` for people, forces, orders, conflicts, parties and organisations), which
mints IDs no source uses yet. `python pipeline/new_card.py person|force <state id> [count]` says which file a person's
card or a force goes into (the state's highest-numbered file, or the next number, which it creates, when that is full);
records never move once filed (`docs/engineering.md`, 源文件按国家归档). `npm run fonts` re-downloads the Latin label
glyphs into `public/fonts/`; CJK labels are drawn from local fonts and need none.

The build fails if two territories' land overlaps. `python pipeline/verify.py` then checks the
output against invariants that earlier bugs broke (highlights on the drawn line, unbroken routes,
route numbers without gaps, route shapes that do not double back, government buildings in every
territory, label glyphs, model consistency, file sizes the browser and GitHub Pages accept, and no
build warnings: sites that overlap, ports off the coast, places outside every town), and the newer rules: the
flag checks, every chamber with its building and its seats, licence plates, records that still hold (a card declares them in `records:` and its text names them and the figures the build
measured with `{{tokens}}` the build fills, `pipeline/atlas/figures.py`; no check reads a number out of prose), every state, city, organisation and natural feature reachable in the explore list, every place inside
the division it is filed under, every card picture present as a file, no link markup left showing in any text, and a
definition that holds together with every card as its kind's definition says (`pipeline/atlas/schema.py`: a type with no name or icon is refused by
`build.py --check` as soon as it is added to `schema/enums.json`, and a card of a type no enumeration lists stops the build).
`verify.py --only <text>` runs only the checks whose title contains the text and `--all` lists every offender; each
check prints the seconds it took, a check that crashes is reported as failed and the others still run, and a check
that could not check says `SKIPPED`, which is not a pass (exit 2). CI runs the gate (`sh scripts/gate.sh --ci`): it checks that the generated types are those the cards' definition gives, type-checks the site and checks its reading
layer first, builds (the build validates the sources first, every record to its full depth, and fails on a warning), stops if the committed record of the Linux build is not what it generated (`pipeline/tools/machines.py check`; the record is uploaded either way), then runs verify beside the site test, the planted faults (of the built cards and of the sources), the vector tiles and the site build, and deploys only if
every step passed. Pushing to `main` runs the pipeline and
deploys to GitHub Pages through `.github/workflows/deploy.yml`; CI keeps `.cache` between
runs under the key of the map's inputs, so only the regions that changed are rebuilt, and a commit that changes no
input of the map restores the cache of the commit before and saves none.

Display-only layers with many features (land cover, streams, sea depth, streets, buildings) are packed into a
[PMTiles](https://docs.protomaps.com/pmtiles/) vector tile archive by `pipeline/tiles.py`
with [tippecanoe](https://github.com/felt/tippecanoe), and the site reads them tile by tile.
CI always builds the archive. The packed layers come from the map stage alone, so when a build leaves the map as it
was, `tiles.py` says "already packed for this map" and does nothing (it goes by the key of the map's inputs and the
archive's sha256, which it wrote into the manifest when it packed). CI has no `public/data` to begin with, so it
merges the map and packs on every run; with the repository variable `ATLAS_TILES_REUSE` set to `1` (M332, off
unless set) `tiles.py` takes the archive of an earlier run instead, when that archive's record names the very same
six layer files by sha256, the same command line, `tiles.py` and tippecanoe program, and the archive hashes to
what the record says; anything else is packed as ever (`docs/engineering.md`, 关口). Without tippecanoe a local build loads the same layers as
GeoJSON, but `buildings.geojson` is now larger than a browser can parse in one piece (about
512 MB), so a local preview of the whole map needs tippecanoe.

Portraits are drawn on the owner's machine, not in CI: `pipeline/tools/portraits.py make` builds each prompt from
the card (age, sex, the card's own `look`, the dress of the person's role and headwear for their faith) and the state's
entry in `world/people/looks.yaml`, takes the seed from the person's id (and its take number, for a retake listed in
`world/people/portrait-takes.yaml`), and runs Z-Image-Turbo through
[mflux](https://github.com/filipstrand/mflux) from a separate environment, `$PORTRAIT_GEN` (default `~/.portrait-gen`:
a venv with mflux and its `batch.py`). The 768×1024 PNG originals stay there; the site gets the same size as WebP in
`public/portraits/`, one file for the card and the enlarged view, loaded only when a card is opened; lists show the
96 px thumbnail the build makes from it.
`pipeline/tools/medals.py make` draws the orders the same way: the order's `image` line after `_medal_style` in
`looks.yaml`, square 768×768, into `public/orders/`.

Every portrait, medal, painting and logo has a recipe, one line in `world/registry/pictures/<family>.yaml`, which the
tool writes as it draws: the tool, model, seed and prompt, a digest of each input (age, look, dress, rank …) and of the
picture's file. `build.py --lint` and `verify.py` fail on a picture without one, and on a stale one, whose card has changed
since (`pipeline/atlas/pictures.py`). A stale picture is drawn again by naming it (`portraits.py make <id>`), or
accepted with a reason (`pictures.py accept`). Pictures older than the recipes are marked `before-recipes`. The units'
insignia and the thumbnails have none: the build draws them on every run, so they cannot be out of date.

The design rules, both the owner's and those made without an explicit instruction, are recorded in
[`DECISIONS.md`](DECISIONS.md); each region's setting is in [`docs/regions/`](docs/regions/), and
older milestones are in [`docs/roadmap-archive.md`](docs/roadmap-archive.md).

## License

Code: MIT. World content (`world/` and the generated map data): CC BY-NC-SA 4.0.
See [`LICENSE`](LICENSE).
