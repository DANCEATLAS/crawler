# The package pilot: five dances built to the end

**Begun 30 November 2026, on the owner's word ("kadima"). Read `INTELLIGENCE_PICTURE.md`, "The package", first. This file is the record of the pilot: what was built, what it showed, what it cost.**

## The five dances, and why these

| # | Dance | Kind | Why it was chosen | State |
|---|---|---|---|---|
| 1 | Galop | a historical dance known from manuals | active-ready on today's line, so it shows what "active" is worth in grades; the research had listed two dance manuals and read neither | **built** (`packages/galop.json`) |
| 2 | Bachata | widely taught, many video lessons | what a learner asks for; three lessons found, a hero video of known dancers, and no research record at all | **built** (`packages/bachata.json`) |
| 3 | Kalamatianos | a folk dance with written descriptions | taught at folk dance camps whose syllabi are open; three lessons found; no research record | waits for its research record: the writing failed in run 80, and it is first in the night's order |
| 4 | Locking | a street style | lessons found; one of the ten genres of the open motion set AIST++; no research record until run 80 | **built** third, 1 December (`packages/locking.json`) |
| 5 | Te Kaimatoa (Kiribati) | barely documented | three sources, no lesson: shows where the machine cannot reach grade 3 and a person is needed | to build |

## What a package file holds (`packages/<slug>.json`, schema `package-pilot-1`)

- `particles`: every source read, with its kind, address, language, the day it was read, **how** it was read (by which stage, in full or from an excerpt) and a note on what it cannot say.
- `statements`: each sentence a page or the mentor would say, in the file's own words; whether a learner acts on it; the particles that agree and those that differ; the kinds that agree; its grade now and its grade on the repository alone; why; what is open.
- `verdict`, `what_it_cost`, `what_the_machine_lacked`.

Kinds used so far: encyclopedia; register (a state's or a community's official description); primary manual; dance-history reference (a named writer's reconstruction that says which manuals it rests on); a teacher's lesson (written or on video: one kind, a teacher's word); dancers' own notation (a step sheet); performance on video. Encyclopedias count as one kind, whatever their language or publisher, because they copy from one another. A source can be set aside as unreliable and still be kept, so that its disagreement stays on record.

## Dance 1: the galop

The profile is active-ready (15 of 15 items). Measured by grades:

| | On the repository alone | After one evening of reading |
|---|---|---|
| Statements | 14 | 14 |
| Grade 3 | 2 | 7 |
| Grade 2 | 2 | 4 |
| Grade 1 | 9 | 3 |
| Grade 0 (a model's own sentence) | 1 | 0 |
| Of the 8 a learner acts on, at grade 3 | 2 | 6 |

What was read by hand: the section on the galop in a manual of 1904 (public domain), and excerpts of two reconstruction sites and one encyclopedia; four web requests. The manual gives the step foot by foot (a slide to the side, the other foot brought up, four times, then a half turn and the other foot leads); the lesson the machine had studied teaches an eight-count, a four-count and a two-count galop; the two reconstructions describe exactly those. Three kinds agree, so the pattern and its count went from grade 1 to grade 3.

**Not yet a package for a learner:** the cues and the style note stand at grade 2, and nobody who dances it has confirmed anything (grade 4).

**The sentence that was nobody's.** The page said "avoid heavy, flat-footed steps". No source says it: the writer wrote it, and the starting line accepted it as "what to avoid". It is replaced in the package by what a manual and a reconstruction say (keep it sliding, at most a slight spring, no hop), with their disagreement about the spring kept.

## Dance 2: bachata

One of the most asked-for dances has no research record, so it is not on today's line at all. The repository held one particle: the older page, which names its sources without quoting them.

| | On the repository alone | After one evening of reading |
|---|---|---|
| Statements | 15 | 15 |
| Grade 3 | 0 | 5 |
| Grade 2 | 0 | 5 |
| Grade 1 | 4 | 5 |
| Grade 0 | 11 | 0 |
| Of the 9 a learner acts on, at grade 3 | 0 | 3 |

What was read by hand: the encyclopedia article in full; excerpts of UNESCO's register and of seven teachers' written lessons; three web requests. **Settled at grade 3:** the count (in four, two bars counted to eight), the basic step (three steps to the side and a tap without weight, then back), and the lift of the hip on 4 and 8: an article, five teaching sites, a line dancers' step sheet and the register agree. One source disagreed (a shopping site's machine-made page gives another rhythm): it is set aside as unreliable and kept on record.

**Below the line:** the hold, the size of the steps, the roles and all of the teaching (the order, the cue, the common mistake) stand on teachers' sites alone: one kind, grade 2 at most. Five recordings are named (three lessons, the hero video, the register's own film from the Dominican Republic) and none was watched: they are the missing kinds. One sentence of the older page (that the music was once looked down on) was not found in any source this evening: grade 1, to verify or to leave out.

**After the machine's first run on it (run 80, the same evening).** Pull request 51 was merged and the machine was run by hand on bachata, salsa, kalamatianos and locking: research, judging, the lesson study, pictures, the line. Twenty minutes later **bachata and salsa were active-ready (the line went from 45 to 47)**, locking was one item short (a checked hero video), and the writing of kalamatianos failed and waits for the night. The lessons and the hero videos had been there all along; only the research record was missing. For bachata the two measures now stand side by side: 15 of 15 items on the starting line, and 3 of the 10 statements a learner acts on at grade 3. The machine's own particles were folded into the package: its record reads the register as well as the encyclopedia, one lesson on video counts "1-2-3-tap-5-6-7-tap", and two lessons teach the same first figures after the basic (forward and back, in place, a box step, a simple turn for each partner). And once more the record's "what to avoid" is the writer's own sentence, with no source.

## Dance 4: locking (built third, 1 December 2026)

Built before kalamatianos, whose research had failed in the writing in run 80. Locking was researched for the first time in that run (pull request 51 put the widely taught dances first) and stands one item from the starting line: no checked hero video.

- 13 statements, 8 that a learner acts on. On the repository alone none of the 8 is at grade 3: all nine claims of the research record come from one encyclopedia article, though the record lists four more. After one web search read by hand: 3 of the 8 (what the lock is; the vocabulary of named moves; that it is improvised).
- What the dance is stands on four kinds of source: the article, the originator's own site (campbellock.dance), a school's page and dance journalism. How to teach it stands on one lesson on video; two fuller lessons were found by the crawl and never watched.
- A disagreement the machine cannot see: the record holds as a quote-checked claim that the lock appeared while Don Campbell was failing at the Robot Shuffle; dance journalism and an older copy of the article say the Funky Chicken. A quotation proves that the source says it, not that it is so.
- A wrong particle: the record attached a "book" from the Internet Archive that has nothing to do with the dance.
- New on the list of what the machine lacks: it does not read the dance's own people (here the originator's site, which gives the reason for the point: the "reason for the movement" that the mentor's research looks for), and it does not read dance journalism, which names whom to watch.

## What the 45 active-ready profiles stand on (measured 30 November)

- Counted steps: 44 from a studied lesson, 1 from the writer's text alone; in 4 profiles two readers agreed on the steps.
- What to avoid: 35 from a studied lesson that names mistakes, **10 from the writer's own sentence alone**.
- Studied lessons per profile: one (15 profiles), two (19), three (10), none (1).
- Quote-checked claims per profile: 6 to 11, almost all from encyclopedia articles.

So the teaching part of an active-ready profile stands on one or two lessons: grade 1 or 2. Grade 3 needs a source of another kind that says the same.

## What the pilot found about the list itself

**549 of the 1,451 dances have no research record, and the best-known dances of the world are among them**: salsa, bachata, the tango, ballet, hip-hop, samba, the waltz, belly dance, locking, the charleston. A page without a research record cannot reach the starting line. The reason: their older pages are the fullest, and the queue of pages to deepen took the least complete first. 168 of them already have two or more lessons found.

Prepared with this file (`pipeline/research.py`, `pick_enrichment_targets`): a page never researched for which two or more lessons were found goes first, the most lessons and the most praise first. The first in the new order: ballet, salsa, locking, ballroom dance, contemporary dance, Latin dance, samba, bhangra, tap dance, the waltz, the mambo, hip-hop. At about twenty a night the 168 take some nine nights.

## What the machine lacked, from dance 1

1. It lists books and does not read them.
2. It has no place for written dance descriptions (row 5 of the plan).
3. The lesson study writes down a step's name and count, not what the feet do.
4. Nothing joins the claims of several sources on one statement, so nothing can say "agree" or "differ", and no statement has a grade.
5. The starting line accepts the writer's own sentence for "what to avoid" (10 of 45 profiles).
6. No person who dances a dance is asked.

From dance 2:

7. A widely taught dance had no research record, and so its three lessons were never watched: the lesson study follows the research (the queue's order is changed with this file).
8. It does not read teachers' written lessons, the most plentiful kind of source for a widely taught dance.
9. It has no way to set a source aside as unreliable and keep its disagreement.
10. It does not watch a register's own film, and a hero video is checked but not observed for what it shows of the dance.

## Next

Since 1 December a package has five parts (`INTELLIGENCE_PICTURE.md`, "The package grows"): the music and the world are added to the dance, the teaching and the proof. What is left of the pilot, in order:

1. The music and the world of the three packages built, by hand, bachata first (the case the owner described: legendary recordings still in copyright, a language of its own, a place). Each adds to the file a `music` part (the recordings its sources name, each checked to exist; where each can be heard; its rights by the tests of `MUSIC_STRATEGY.md`; the brief for a practice track) and a `world` part (place, occasion, dress, the dance's own words with how they are said, invitations).
2. Dance 3 (kalamatianos) when its research record exists: the open camp syllabi are its written descriptions, and its 7/8 is the hard test for a made track. Then dance 5 (te kaimatoa): nothing of it is imitated.
3. The first practice tracks for the pilot, from the open model, measured, then heard by the owner.
4. Then build into the machine what the five showed, in the order they show to matter most. Who can confirm a dance (grade 4) is the owner's question.
