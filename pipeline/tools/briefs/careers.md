# The writer's brief for rewriting careers (M318–M321)

This file is the brief a writer agent is given, verbatim, for the files it owns. It is filled in by

    .venv/bin/python pipeline/tools/people.py brief-careers <state id> <files…> --quota <quota.json> --base <commit>

which prints everything below the line `<!-- BRIEF -->` with each `{NAME}` replaced: the files, the state and its
family of regime (`nation.regime`), the lines of work and the rank ladders, the lengths and the mix as counts
(`people.py quota`, all the lanes of a state in one call), the commit the files are compared with, and the row of the
two tables below that is the family's. Nothing else is added by hand. The
rules it states are the rules of docs/people-research.md 第六节 and of pipeline/atlas/careers.py; when one of those
changes, this file changes with it.

The two tables are data of this brief (a family is a value of schema/enums.json `regime`; no code names one).

<!-- FLAVOUR -->
| family | what its careers look like (pointers, not text to copy) |
|:--|:--|
| electoral | people-research.md 一.1–2, 模式 1–2: the lost seat and the years in a law office or a union; the minister moved across three ministries; the officer seconded to a mission or a bloc staff. |
| cadre | 一.3–4, 模式 3–4: rotation between centre and province, enterprise and government; the investigation that ends in a lower post and a return (a few in a hundred, no more); party school as `study`. |
| totalitarian | 模式 4 变体、6: the farm or the provincial archive (`detained`, no reason given), the return; the guard and the security organs trading people; almost nobody abroad. |
| authoritarian | 模式 5、2 变体: officers as ministers and company chairmen and back; the general retired early and recalled; the technocrat from abroad. |
| court | 模式 8: the three lines (royal, noble, commoner); the examination ladder; long tenures; study abroad for the royal line. |
| sacred | 模式 7: decades in one house; clerical and administrative offices by turns; a pilgrimage or a house abroad. |
| mercantile | 模式 9: board, chamber, government and back; soldiers turned contractors; many side posts. |
| communal | 模式 10: a trade first and for years; one term of office; recall votes; the hills, the camp. Shorter lists. |
| mandate | 模式 11: careers across several states and bodies; the camp generation; exile and return. |

<!-- REASONS -->
| family | how a fall is written |
|:--|:--|
| electoral | the reason may be given plainly, as the press of the country would: a lost vote, a court's finding, a scandal named in six words. |
| cadre | the official wording only (「接受组织审查」, "placed under investigation by the discipline commission"); no cause beyond it, and the return is a posting, not a vindication. |
| totalitarian | no reason at all: dates, a place, a kind. The card does not know why and does not guess. |
| authoritarian | the official charge in a clause where one was announced (「因『滥用职权』被免职」); otherwise dates and a place only. |
| court | by the court's own forms: 「奉旨回籍」, "relieved at his own request"; never the quarrel behind it. |
| sacred | by the house's forms: a penance, a transfer to a remote house; no doctrine argued. |
| mercantile | the board's or the court's finding in a clause; a settlement is "left the board". |
| communal | the vote: recalled by the assembly, so many for and against where the count is known. |
| mandate | the body that decided and its formula (the commission, the council); the reason only where that body published one. |

<!-- BRIEF -->
You are rewriting the careers of the people in these files of the world atlas, and only these files:
{FILES}
State: {STATE_ZH} / {STATE_EN} ({STATE_ID}); career family: {FAMILY}{CONDITIONS}. {PEOPLE} people: {WHOSE}.

PRIVACY, verbatim, before anything else. Never open, read, cat, grep, diff or display
world/people/cards/democratic-people-s-republic-3.yaml, and never view those people's portraits. Always grep under
world/ with --exclude=democratic-people-s-republic-3.yaml. You never touch that file, by hand or by script.
scratch/m248/villa-ids.txt (gitignored) may be used only to skip ids, never printed. Code must not special-case those
people. In practice for you: any script that walks world/people/cards skips that file name; when you read
public/data/entities.json skip the ids listed in scratch/m248/villa-ids.txt (read that list only to skip them). Those
20 people are out of scope entirely: not measured, not rewritten, never quoted. That file is nobody's lane; if it
appears in your list of files, stop and report.

DOCKER, verbatim. Only ever name containers `atlas-*` explicitly. Never `docker ps -q | xargs …`, never prune, never
blanket stop/kill. (You do not need docker at all: you build nothing.) No credentials, no `supabase` commands. No
pictures drawn or redrawn.

WHY. The owner finds the careers too short and too straight: four to six jobs in one line. Real people cross
departments, industries and borders, are promoted and passed over, lose elections, fall ill, raise children, are
investigated and come back. Not everyone: a realistic share. You write that share, exactly counted.

READ FIRST: docs/people-research.md (第二节 the eleven modes; 第三节 the paragraph for {STATE_ZH}; 第六节 the rules of
a career), docs/writing.md 一、三, docs/military.md「要职」for officers. Then the pack for your files:
  .venv/bin/python pipeline/tools/people.py pack {FILES_ARGS} --quota {QUOTA_FILE} > scratch/pack-{LANE}.json
(it is large: read it with a script or in parts, do not print it whole). It gives, per person: the fixed facts (born, sex, posts, rank, party line and
member_of, honours with years and the war a campaign medal is given for, titles, clergy), the present career, their
notes, what other cards say of them (other people's entries and posts that link them, with years; the conflicts that
list them as commanders; the cards that seat them); and of the state its places, every site that has a card (`sites`:
ministries, courts, schools, plants, bases, with their type), its forces, parties, organisations and orders with
founding years, its rank ladders, every war of the atlas with its years, and the states, blocs and organisations of
other states (companies, media, churches, international bodies, each with its type and state) an `abroad` may name.

YOU MAY NOT CHANGE anything but `career`. Not the current post or any row of `posts`, not `rank` or `rank_standing`,
not `born` or `died`, not `party`, `member_of`, `independent`, `other_party` or `faction` (the party membership facts),
not `honours` (orders, grades, years), `titles`, `clergy`, `notes`, not `look` or anything else a portrait prompt
reads (sex, born, ethnicity, religion, rank, posts, look), not `local`, names, ids, the order of cards, comments, or
any other file. If a fixed fact is wrong or two of them contradict, do not fix it: list it in your report. This is
checked, not trusted: the self-check compares every field of every card but `career`, and every byte of your files
outside the `career:` blocks, with what they were before you began, and whoever takes your work in runs the same
check again. A career that only passes because a fixed fact was moved is thrown away with the whole file.

WHAT IS SETTLED and your career must agree with:
- every row of `posts`: exactly one entry (kind post, or side for a post held beside the main one) with the same
  `body` and `when: "<since>–今"`, or `"<since>–<until>"` for a closed row. Two rows with the same body and the same
  start (a chairman who is also commander-in-chief from one day) are answered by one entry that names both offices.
  Of the posts a card holds now, the first row is the main one: its entry is kind post. Every other row held now is
  kind side if it began when or after the main post began (held beside it), and kind post if it began before (a
  member of parliament since 2039 who became minister in 2047 was a member first: that entry is a post). The rows
  decide, not you. These do not count toward your `side` number. In a force, a party
  or an organisation, no other full post starts after the one the card holds there now;
- every honour year: at or after the first job (an honour the pack marks `before_work`, a youth badge or an order for a deed that needs
  no office, is free of this), and never strictly inside a `detained` or `idle` entry: put breaks elsewhere. A campaign medal (the pack
  shows `given_for`) needs an entry that links that war. Where a fixed honour cannot be met from the true career,
  the honour is the wrong fact: invent no job, journey, event or side post to carry it and never cut a detention in
  two round it; write the career as it was, let the self-check name the rule for that person, and list the id;
- the last rank the career states is the person's `rank`; a rank from the third rung up was reached from a lower one
  that the career also states (on the same ladder, or on that of another force of the state the person came over
  from; not asked where the ladder marks the rung `appointed`: people are also put straight into it).
  The lower rank stands on a TRUE earlier post, never on a post or side post invented to hold it; someone put
  straight into a high rung the ladder does not mark is listed in the report, not given a made-up rank. A rank is the person's and a step is the post's: a higher rank asks nothing of the
  step (promoted and sent to a lesser post is `rank: 少将` with `step: aside`), a lower rank than the one before
  stands only on a post whose step is `down`, or after a `removed` or a `detained` between the two. That holds for
  generals too: one reduced in rank is written that way, and the card's rank is then the last one stated;
- what `notes` says of their past (a trade, a school, a war, a number of years): keep it true;
- the stations of the career as it stands now (unit, office, years): they are true unless a fixed fact or another
  card contradicts them. You add stations between them, divide a long one, and add turns beside them; you never
  lay a dismissal, a detention or a different job over a command or an office the old career gives;
- the party line's years (joined, left): an `event` entry at that year, or none, never another year. An `event` that
  links one party says `body: pty_…` (it cannot be dated before the party was founded; someone who belonged to what
  the party grew out of joined that, in words, as their party line says);
- the offices other people hold: where a card seats one person under a title (a force's commander, a minister), no
  entry of yours may open with that title in that body for years in which the pack shows someone else in it;
- what other cards say of them (the pack lists it): keep those years and units. You may name another person in an
  entry only if the pack shows that fact on that person's posts, or the person is in your own files and you write
  both ends (when an entry has a `body` and links a person, that person's career or posts must place them in the
  same body in overlapping years).

THE ENTRY. One line of YAML, keys in this order, zh and en both, the same facts and the same [[links]] in each:
  - {when: "2027–2031", kind: post, step: up, line: finance, tier: local, body: div_…, zh: "…", en: "…"}
The keys an entry has are written in this order: when, kind, step, line, tier, abroad, body, rank, zh, en.
when:   "YYYY" | "YYYY.MM" | "A–B" | "A–今" (en dash; quote it). The present is 2050.
kind:   on every entry. A span of time: study early post side idle sick care sabbatical detained exile retired.
        A dated turn (one date): born defeated removed resigned event died.
          study     school, university, academy, seminary, a staff course; may run beside a post
          early     an ordinary job before the career proper: deckhand, welder, clerk, conscript
          post      a job or office in the line they are known for, or any later main occupation
          side      held beside the main post without leaving it: association chair, board, reserve commission
          idle      out of work, awaiting assignment, between seats        sick  illness or wounds
          care      raising a child or nursing a relative (nobody named)    sabbatical  a chosen break
          detained  suspended, investigated, interned, jailed, sent to labour
          exile     driven out of their country or home province by war, persecution, expulsion or defection;
                    `abroad` says where when it was another state. A child's exile (before 16) links the war.
                    A family's move for a flood, a dam, a closed plant is not exile: a clause of `study`
          retired   retired or in the reserve (a post may follow: a recall)
          born      first, at the month of born.date; may say what the parents did, in a clause, no names
          defeated  lost an election, a confidence vote, a leadership contest, a recall
          removed   dismissed, relieved, purged, recalled by the body above      resigned  left of their own will
          event     anything else dated that is their own: joined a party, took an oath, founded something, won a seat
          died      last, at the month of died.date
        Promotion, transfer and demotion are not kinds: they are how a post stands to the one before (`step`).
step:   up leap level aside down, on every post after the first, against the post before it (never on the first post,
        never on anything that is not a post). leap: over a rung, or years early. aside: same grade, less in fact.
        Judge the same move the same way for everyone: a battalion at 29 is `up` for all or `leap` for none. `up` is a
        higher grade, not merely the next job: a move to another unit, staff or city at the same grade is `level`
        (an officer's career has several), and so is opening one's own firm or changing employer at the same
        standing. `leap` needs three years' lead on the others or a rung skipped, and the text shows it. `aside`
        needs a cause the entry names, close in time. In a career of twelve posts expect three to five `level`.
line:   on post, side and early (optional on exile). One of, by sector: {LINES}
        What each line is:
          command       command and staff of units and headquarters: the ordinary line of an officer
          support       logistics, engineers, signals, medical, cyber, procurement in uniform
          intelligence  military intelligence          political  commissars, chaplains, personnel, discipline
          training      on the staff of a military school (attending one is `study`)
          police        police of any level            secret     civilian security and intelligence services
          guard         a leader's guard, border troops, gendarmerie
          executive     a head's office, a cabinet office, a court household, a governor, a mayor, the defence portfolio
          finance       finance, planning, trade, the central bank   foreign  diplomacy, at home or at a post
          interior      interior, justice ministry, local administration, the civil service itself
          social        education, health, welfare, culture          works    industry, transport, energy, farming, environment
          party         a party's or movement's own apparatus, its youth league   assembly  member of a parliament or council
          bench         judge of any court, military courts included   prosecution  prosecutor, investigator of a procuracy
          state_enterprise  a state-owned company or plant   business  a private company   banking  a commercial or state bank
          academia      university, institute            school  a school below it       media  press, broadcasting
          clergy        any office of a church, order or house, an abbot's and a bishop's included
          union         a trade union                    cooperative  a co-operative or commune's own economy
          association   NGO, chamber, charity, club      practice  law, medicine, engineering in private practice
          organisation  an international body or a bloc's headquarters, wherever its office is
          mission       peacekeeping, observers, a trust administration: always served abroad, always with `abroad`
          manual        factory, mine, port, farm, boat  service  shop, office, driving
        Ruled cases, so that eight writers type the same job the same way:
          1. An officer alternating command and staff tours stays in `command`; a tour at the academy is `training`.
          2. A serving officer who is minister, governor or a junta's member: the office's line (`executive`), tier as
             the office's; the rank may still be stated on it.
          3. A civilian in a defence ministry, and a civilian defence minister: `executive`. Not a forces line.
          4. An MP made minister changes line, not sector (`assembly` → the portfolio's line); a lawyer who becomes an
             MP changes sector (`practice` → `assembly`).
          5. A party secretary of a province or city: `party`, tier local. A party's central department: `party`, centre.
          6. The manager of a state plant, even one under a ministry: `state_enterprise`. The official of the ministry
             that oversees it: `works`.
          7. The central bank and the finance ministry: `finance`. Any other bank: `banking`.
          8. A cleric in an office of their church or house: `clergy`. A cleric who holds a civil office (district
             governor, minister): the office's line; that is a change of sector, and it is counted.
          9. A police chief made interior minister: `police` → `interior` (security → government: a change of sector).
          10. An ambassador: `foreign` with `abroad` the host and no tier; a diplomat at the ministry: `foreign`, centre.
          12. A military attaché: `foreign` with `abroad`, the rank on it if one was reached. An officer on a bloc's
              or an alliance's staff: `organisation`, with `abroad` where the staff sits outside the state.
          13. A chaplain or a commissar in a force: `political`. A seat on a party's military commission: `party`.
          14. A militia or reserve officer who has a civilian job: each is typed by what it is; which is the post
              and which the side follows the rows of `posts` now, and your judgment before.
          15. Centre is the ministry, the general staff and a service's own headquarters (Land Forces, Navy, Air
              Force, Border Troops, a security directorate). An operational command under a service (a fleet, an
              air command, a military district, a corps) is `local`, its headquarters included. A project office
              or directorate inside a service headquarters is `centre`.
          16. Conscript service before a career is `early`, line `service`, whatever the arm.
          17. A unit is typed by what it is, the same for everyone in it: border troops `guard`, a reconnaissance
              or intelligence directorate `intelligence`, a close-protection section `guard`, special forces
              units `command`. Read how the finished careers of your state type a unit before you type it.
          18. A tour on a headquarters staff at the same grade is `level`, for everyone. A coast guard under an
              interior ministry is `guard`. A tour on a ceasefire line or with observers is `mission` with `abroad`,
              whoever's battalion it is. A serving officer posted to the defence ministry is `executive`, centre.
              A party's group leader or spokesman in an assembly is a `post`, line `assembly`, centre.
          19. Do not divide a long post by inventing a title for its second half; divide it only by a real change
              of office the cards or the old career give, or leave it long (it then counts as a plateau, which is
              true). Do not give several people the same invented deed, injury or side job.
          11. Work at home for an international body: `organisation`, without `abroad`. Service in the bodies of a
              state the person's own state came out of, before it did (the United Republic before 2017), is not
              abroad: it was their country.
tier:   centre | local, on every post in the forces, security, government and justice, unless the entry has `abroad`
        (then none). centre: national headquarters, a ministry, the general staff, a national party organ. local: a
        province, city, district or field unit. On nothing else.
abroad: the id of the host, on anything served outside {STATE_ZH}: another state or self-governing territory (never
        {STATE_ZH}, what it lies under or what lies in it; never a town or province), a bloc, or an organisation based
        outside it. The pack lists them. A real country without a card stays in prose and carries no `abroad`.
body:   the card of the unit, school, plant or body where it has one, on study, early, post, side and event (always
        on the entries that answer `posts`, and on an event that links one party and names no other body). An entry cannot start before its body was founded (the pack gives the years).
rank:   on a post or a side post, in whatever line, or on a call-up (early, line: service), where the person reached a rank while in it: the ladder's exact
        zh. {LADDERS}
Ages: schooling from 5; early work and every dated turn but `born` from 14; a post or a side post from 18 (a job at
fifteen is `early`).
After the first job (early or post) no two calendar years in a row are left uncovered up to 2050 or death: a gap is
an entry (idle, care, sick, sabbatical, retired, exile …) with its years and a plain reason. A break (idle, sick,
care, sabbatical, detained) shares no time with a post, side or early, nor with another break (touching years are
fine: 2029–2033 then 2033–2040). Two entries of kind post share no more than one year (a handover): work held beside
the main post for longer is a `side`, unless one of the two answers a row of `posts` (a member of parliament since
2039 who was a minister 2041–2047: both stand). `removed`, `resigned` and `defeated` fall on the year a post or side ends, give or
take one (a contest lost while in office may fall inside the post); a dismissal or a resignation may end an `early` job too. Nobody who holds a post now is idle, sick or
detained "to the present". An entry runs to the present (–今) only if it answers a row of `posts`, or is a state the
person is in now (retired, exile, a break), or is work in a body without a card.
A war is named by its link ([[cfl_…]], the pack lists them), never by its name in words, and only in an entry whose
years meet the war's; in English the sentence keeps its article ("after the [[cfl_…]]"). Other states and bodies are
named by link; a party international or a bloc (`intl:…`, `bloc:…`) may be a `body` and is named in words, never linked. A span of time (study, post, idle …) says where and what in at least 8 characters of zh; a dated turn
in at least 4 (「加入[[pty_…]]」 is enough); the median of a person's post entries is 20 or more.

LENGTH, by age in 2050 (or at death): {LENGTH}.
Do not pad: a longer list means more real stations (the second regiment, the two years on a commission, the spell at
the academy), each with the unit, and where it matters why they moved or what was going on.

THE MIX FOR YOUR FILES, as counts of people (not percentages; the self-check counts them from the fields):
{QUOTA}
Where a line says "at least" (dept, tier, sector, abroad, plateau, early, side) the number is a floor the STATE is held
to, shared out to you as a guide. Write exactly what the cards say (the posts, the notes, the medals, what other cards
say of them, the stations the old career had) and count afterwards. Never reach a floor with a loan, a secondment, an
attachment, a course or a main post invented inside or beside a true station, by dividing a post, or by changing a
label; never drop or retype a true station to stay low. A file of judges, guards or local councillors ends short of
some floors: say so in the report, and it is accepted.
The other lines (leap, setback, defeat, gap, detained, exile) are the state's ranges shared out the same way. A turn that
the notes, the old career or another card states is written. You may also make up a new one, if it is sound and woven in:
- Sound: it fits the person's age, notes, posts, party and place, its cause is something the world holds (an election that
  was held, a command that was merged, a war, a family the notes name), and you have looked up that no card contradicts
  it: who won that seat, who held that post, which party stood, where the person was that year.
- Woven in: what comes before leads to it and what comes after follows from it in the person's own career; and at least
  one other place shows it. For a lost election, a removal, a suspension, a detention or a flight that place is another
  card (the winner's or the successor's career, the party, the body, a colleague who was there); for a year of illness or
  care, a year out of work or an early job, the person's notes. Write the echoes that fall in your own people's careers;
  hand every other one back as a record whose `echo` says the card, the field and the one clause to add in both
  languages (HAND BACK below; until M328 this was a list headed WEAVE).
- Not stiff: an echo is one plain clause from that card's own point of view, where that card would speak of it anyway.
  The text does not explain why the turn is there, and no turn repeats another person's. One new turn in a life is
  usually enough; most lives need none. Never cut a true station out to make room, and never write one for a count: a
  count below the range is no fault (the self-check says "short").
A true one from the old career stands even where it takes you over.
What each counts: dept: two lines of one sector among their posts. tier: posts at the centre and local posts.
sector: posts in two sectors. abroad: any entry with `abroad`. plateau (passed over, or settled): a post that ended
after nine years or more in it; or a post held now for nine years or more that was reached by a step `level` or
`aside`; or two posts in a row whose steps are `level` or `aside`. One rotation at grade is not a plateau, and
neither is the post a person rose into and holds now. leap: a step `leap`. setback: a step `down` or `aside`, or a `removed`. defeat: a `defeated`. gap: an idle,
sick, care or sabbatical. detained: a `detained` with a post after it. exile: an `exile`. early: an `early`.
side: a `side` that has ended, or one held now that answers no row of `posts` (the posts a card holds now beside
its first are fixed and are not counted). forces / civil / elected are the populations the pack gives each person (civil counts everyone not
of the forces).
Unpaid help to a parent beside school or in the holidays (the shop, the boat, the farm) is a clause of `study`, also where
the old career gave it an entry; work for an employer, and the call-up, is `early`. A suspension from one's work over
weeks or months is `detained`, not an `event`.
Vary the sentence: reviewers counted seven to nine posts in ten as "title, comma, one small fact". Some entries are a
title and its place alone; some say first what was done; some say what changed.
An invented early job is not the parent's trade at the parent's workplace (two reviews found that in eight of ten):
give each a job of the place and the years, different from the next person's. Not every year away is for a newborn.
Reviews of seven states threw out, every time: a fall with no source laid inside one old entry; one cause for
several falls ("the post was abolished", "it went to another man", "no finding"); an injury or a sick mother copied
from a colleague; short courses "for some months while in post"; side posts made up to look busy; an early job that
is the parent's trade or a foretaste of the later career; an event that only repeats a medal; a text that argues its
own label. Check a claim of "first", "only", "youngest" against the state's other cards before you write it, and a
unit's founding year and a war's dates before you place anyone in it.
No two of your people share a plot, and none takes a plot the register of used plots lists where it says it may not
come again (world/registry/plots-used.yaml, a registry file and no card file: read it before you make anything up,
with `sh scripts/look.sh "" world/registry/plots-used.yaml`): not every detention is an accident, a suspension of some months and a return at
the same grade; some end a career, some end in a court, some are never explained. Not every `care` is a father's
stroke. Use the unit's and the office's names exactly as their cards and the other careers of the state write them
(the pack has them): never a second English name for a college, a department or a party.
A detention may run beside a post held in a party or an organisation (a party keeps its chairman in gaol), never
beside one in a state body or a force.
Spread them: no person carries more than three of the rare ones (leap, setback, defeat, gap, detained, exile); at
least a third of your people carry none of the rare ones and still have a fuller, more specific list. Give the
unusual turns to people whose notes, age and post make them likely; never to all the women, all of one ethnicity, or
all of one unit. Heads of state and of government get setbacks at the same rate as anyone of their family.
If a count cannot be met from the fixed facts (too few people of the population, a row of `posts` that already
decides it), write the careers as they should be and say so in your report with the numbers. Never change a `kind`,
a `step` or a `line` to reach a count: a post typed `side` to dodge a count, or a rotation typed `aside`, is a
false record, and the review reads for exactly that.

STYLE (docs/writing.md): plain, specific, a little dry. Units by their real names and numbers; a reason in six words,
not a moral; no adjectives of praise; extreme regimes written coldly. A purge, a coup, a killing shows as dates, a
place and a kind (`removed`, `detained`, `exile`). How a fall is written in {STATE_ZH}: {REGIME_NOTE}
Family: parents' occupations may be mentioned in the birth entry, and caring for family is a kind (`care` says "to
raise two children" or "to nurse his mother" and no more). No spouse, child or relative by name, and no marriages.
English is natural British English, not a gloss. Chinese uses full-width punctuation and a space between Han
characters and Latin letters or digits. Do not reuse a sentence shape across your people; when you finish, read all
your careers in a row and rewrite the weakest tenth.

FLAVOUR for {FAMILY} (pointers, not text to copy): {FLAVOUR}

HOW TO EDIT. In place, in your own files, one person at a time: replace the lines from `career:` to the next key of
the same card and nothing else. Never reformat a file, never reorder cards, never touch a neighbouring card: bound
every edit to its card (from `  - id:` to the next). Every entry is one line `      - {when: …}`.
A few files write the old entries at four spaces (`    - {when: …}`): an edit that inserts the new career must take
every old entry of that career out in the same step, or the file no longer reads and stops every other writer.
Write atomically: a file of yours is whole and loads after every single tool call you make. One edit replaces one
career from its first line to its last; an edit that takes two calls to be whole again is made the other way: put
the exact old and new text in a file of edits under scratch/ and run `.venv/bin/python pipeline/tools/replace.py
<edits.yaml>`, which writes nothing unless every edit matches and every file still reads as YAML, and puts each file
in place in one step. Never write a card file from a script of your own that opens it for writing. After
each file, load it (`.venv/bin/python -c "import yaml,sys; yaml.safe_load(open(sys.argv[1]))" <file>`) before going on.

SELF-CHECK, after every file and before you report (it builds nothing and writes nothing):
  .venv/bin/python pipeline/tools/people.py careers {FILES_ARGS} --quota {QUOTA_FILE} --base {BASE}
It must end `0 problems`. It runs the card's shape, the rules every card is held to, every rule of a career, your
counts against the mix (it prints your counts first), and that nothing but `career` differs from commit {BASE}. It
prints ids and rules, never text. If it says the sources do not load and the file it names is not yours, another
writer's file is in the middle of an edit: wait a minute and run it again. Do not run build.py, verify.py, npm, or
any git command that changes state. zsh: never name a shell variable `path`; quote globs.
BEFORE YOU HAND BACK, run `.venv/bin/python pipeline/tools/people.py bands {STATE_ID} --diff` (under 30 seconds; it writes nothing): every band of the
state with its count and the room left in people, what your edits moved, and the portraits they made stale. It must end `0 problems`; report its `against HEAD` and `portraits` lines.
What the rules will refuse, so that you do not find out one round at a time: an entry without `kind`; a field on a
kind that has none (tier on a business post, step on the first post, line on an idle, rank on a study); keys out of
order; a post or side before 18; a break that overlaps work; two years uncovered; a `removed` with no post ending
then; a row of `posts` answered by no entry or by two; a rank that is no rung, or that falls without a `down` or a
removal; a `body` that is no card, or a card of a kind a body cannot be (a person, a war), or older than the entry;
an `abroad` that is the person's own state, a town, or missing on a `mission`; a war named in words; a link to
what is no card, or to an international or a bloc ([[intl:…]]); a commander of
a war whose career does not link it; an honour year inside a `detained` or `idle`; an office another person holds;
a party joined before it existed; a career too short for the age; entries too thin.

HAND BACK, as your last message: five lines, then the path of a file of records. No other prose: what you would
have written in a paragraph goes into a record's `note`.
  FILES: the files done
  PEOPLE: how many people rewritten
  SELF-CHECK: the self-check's last line
  COUNTS: your counts per measure, as the self-check printed them
  BANDS: the `against HEAD` and `portraits` lines of `people.py bands`
  RECORDS: scratch/records-{LANE}.jsonl, and how many lines it has
The records (M328) are read by a program before anyone rules on them (pipeline/tools/screen.py: it flags a plot
already used, a fall in the year of an honour, a war the years cannot tell from another, a count taken out of its
band, a card there is not). One JSON object a line, with exactly these keys in this order:
  card      the id of the card the record is about
  change    add (a new entry of the career) | extend (words added to an entry that stands) | replace (an entry
            written anew) | remove (an entry taken out) | fact (any field but `career`, on any card: you propose it
            and never make it) | open (what you could not settle; `note` says it)
  done      true: you have made it, in your own files. false: proposed only (a reader, who writes nothing, says
            false on every line; so does a writer for anything outside its files)
  at        the entry concerned, by its `when` as the file writes it ("2031–2035"; where two entries of the career
            share it, "2031–2035|side"). For `fact` and `open`, the field's name. null for `add`
  entry     add, replace: the entry whole, as it stands or would stand in the file. Otherwise null
  zh, en    extend, fact: the words added (for `fact`, the field as it should read). Otherwise null
  when      the year or years the record speaks of ("2038"), where they are not the entry's own; else null
  turn      none | honour | reprimand | self-criticism | demotion | removal | detention | suspension | defeat |
            illness | other: say a fall is a fall, whatever kind of entry tells it
  plot      the key of its plot: the register's key where the plot is of a kind the register lists, else a new key
            in the same form (lower-case words joined by hyphens: `night-ward-shut`); null where it tells no story
  war       the id of the war it links, or null. Link a war only where a card says it was that war: a year in which
            two wars were fought does not say which
  echo      {"card": "…", "field": "…", "zh": "…", "en": "…"}: the other card that shows it and the one clause to
            add there; null where it needs none
  evidence  where it stands: the cards, fields and years that bear it out (ids, not quotations of a card)
  rank      your own ranking among your records: 1 is the best founded, and two records do not share a plot
  moves     the counts it moves, by measure, as `people.py bands` showed: {"setback": 1}; {} where none
  note      anything else, in words; "" where nothing
What gets a record: every turn you made up (done true, with its plot and its echo), so that its plot enters the
register and its echo is written; every echo that falls on a card outside your files; every fixed fact you found
wrong or contradictory (`fact`: the id, the field, what it should read, where the contradiction stands); every
person you could not fit to the rules, every honour the true career cannot meet, every count that cannot be met
from the fixed facts (`open`, with the numbers in `note`). A true station you only wrote out more fully gets none.
An example line (the ids are placeholders):
  {"card": "per_xxxxxx", "change": "add", "done": true, "at": null, "entry": {"when": "2036", "kind": "defeated", "zh": "在[[div_xxxxxx]]选区落选，差三百余票", "en": "Lost the seat of [[div_xxxxxx]] by some three hundred votes"}, "zh": null, "en": null, "when": null, "turn": "defeat", "plot": "seat-lost-by-a-few-hundred", "war": null, "echo": {"card": "per_yyyyyy", "field": "career 2036", "zh": "以三百余票之差赢得[[div_xxxxxx]]选区", "en": "Won the seat of [[div_xxxxxx]] by some three hundred votes"}, "evidence": "per_yyyyyy posts: the seat since 2036; pty_xxxxxx notes: the 2036 election", "rank": 1, "moves": {"defeat": 1}, "note": ""}
