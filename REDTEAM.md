# The red team: hunting what nobody has named

_Opened 13 December 2026 at the owner's request. English, for the work; he is told the essence in the chat, in Hebrew. Rule 13 of `LEDGER.md`._

## His words

"The tendency in your answers is to tell me what has happened, but the biggest issues that there are for this vision [are the] countless elements that I have not even discovered that are missing." A quick answer from another model had shown him "just how easily doing things a little different will make a massive difference to the process. And they might be wrong, they might be right. Don't take it as the truth." "What I'm most interested in is finding a process that will continuously develop better understanding how to uncover these elements that we are not aware of yet." The machines gain capabilities "faster than we can even understand that they're happening", so "the final vision, there is a great chance that it won't look like the vision we have now". "This needs to be an ongoing mission, just like it's an ongoing mission to find out how teaching dancing happens."

## What it is for

One product only: a thing that is missing and that nobody had named, with the figure that shows it. A report of what was done is not its product. `VULNERABILITIES.md` is where a found thing is entered; this file says how things are found, and how the finding itself is made better.

## The hunters

Nobody can list what they do not know. What can be built is hunters: each one puts the library in front of something it was not built for, and writes down where it fails.

1. **The chairs** (every night; `pipeline/redteam.py` → `public/catalog/redteam.json`, `pipeline_state/redteam.json`). A chair is someone who would see what we do not: the parent of a four-year-old, a physiotherapist, an engineer of display glasses, the keeper of a tradition, a grant officer, a rival with a thousand times the money, someone nobody thought of (27 chairs). Each night the next chair is seated before the next of six parts of the vision (the mentor, the music school, the worlds, the person, the mentor's body and eyes, the ground), shown what the library holds there, counted that night by rule, and the gaps the register already names, and asked for what is missing and is not on the list. Two different free models answer. Over 162 nights every chair meets every part.
2. **The person** (every night; `pipeline/person.py` → `public/catalog/person.json`). Asking as a person asks, not as a builder builds: 44 needs someone may bring (who is dancing, with whom, how much room, what the body does, how far along, what for, what mood, what kind of dance, where care comes first), and for each the dances that answer it, by witnesses. A need that nothing answers is a gap found.
3. **The watch of the frontier** (every working session, by search; to be made nightly). For each new capability: what does it take as input, and do we hold that? The fixed questions are in `VULNERABILITIES.md`, "The technology watch".
4. **The outside answer** (whenever it comes). Whatever the owner passes on from another model, or any article, is filed as candidates and compared with the register: what is new, what is known, what is wrong. Not believed, not ignored.
5. **The first real run, read by eye** (rule 11). Reading finds what no test finds: on 13 December alone, a tempo that every measure "confirmed", a label that named the wrong people, a page that holds two dances.
6. **The instruments are hunted too.** Every tool that says "held" or "ready" is asked what it could have said instead (H5: a witness must be able to say no).

## A candidate is not a finding

What a chair or an outside model names is a **candidate**. It is kept with who named it; the same thing named again by another chair or another model is counted, not doubled. In a working session each candidate is judged: **confirmed** (a figure from the library, or two sources that do not depend on each other, and an entry in the register), **already known**, or **dismissed** with the reason. The judgements are kept by hand in `pipeline_state/redteam_judged.json` (`{"R12": {"verdict": "confirmed" | "known" | "dismissed", "as": "I9", "why": "...", "on": "2026-12-20"}}`). Nothing a chair says reaches a learner.

## The hunt keeps its own score

For every chair and every model the public file counts what it named and what became of it. A chair that sat three times, was judged, and brought nothing confirmed is marked for replacing. Every chair may name a chair that is missing; those names are kept. Once a month the session reads the score: which hunter found the confirmed things, which found none, and what kind of thing no hunter could have found (that kind needs a new hunter). This is the part that grows: not the list of gaps, the ways of finding them.

## The rule for a session

An answer to the owner opens with what is missing and was not known. It says what was done only where that changes what he must decide. Every session: read the candidates that wait (`public/catalog/redteam.json`, the most named first), judge them, enter the confirmed ones in the register with their figures, run the watch, and read the score.

## The first hunt, 13 December 2026

Done by the session with searches, before the first chair sat. Entered in `VULNERABILITIES.md` as part I and H5; the sources are in `IMPLEMENTATION_LEDGER.md` under that date.

| | What nobody had named | Found by |
|---|---|---|
| I1 | Nobody had written down who is asking: the needs of a person had no structure | his own list, turned into a map |
| I2 | The versions for children and older people are a writer's proposal, checked against nothing, and were counted and offered as data | the instruments hunted |
| I3 | Health: no load, no evidence, no rule of care | the chair of a physiotherapist |
| I4 | A friend for a child is a regulated thing | the watch |
| I5 | A viral dance or a film routine may be owned | the chair of a rights lawyer; the watch |
| I6 | The glasses cannot see the dancer | the watch |
| I7 | The mentor's body will be driven by words and music: the map of movement is its language | the watch |
| I8 | The door to the glasses opened on 10 December 2026, as a web app | the watch |
| I9 | Room, floor and shoes | the chair of an engineer of glasses |
| I10 | A dance of two or of many, learned alone | the person |
| I11 | Why people come: an occasion, a date, their roots | the person |
| I12 | Grants need proof, and nobody has asked which | the chair of a grant officer |
| I13 | Lessons were never searched by who they are for | the person |
| I14 | One page, two dances, again | reading by eye |
| H5 | A witness must be able to say no | reading by eye |

## The hunt feeds the checklist (13 December, afternoon)

What the hunt finds is entered as lines of the checklist (`CHECKLIST.md`; rule 14 of the ledger): a candidate that is judged, a gap of the register, a need that finds no dance, a tool that could not have said no. The six hunters and the 27 chairs are themselves lines of it (X8), with their state. The checklist asks of the hunt what the hunt asks of everything else: five candidates have waited for a judgement since the first night, and two wordings of one thing are still counted as two.

## Next for the hunt itself

- The watch every night: one question with a web search from the free engine on one of seven subjects in turn (glasses, voice agents, motion makers, music makers, children and the law, rights, funders), each answer kept with its sources; tried by hand from the workflow first (H4).
- A second family of models among the chairs (the free models GitHub offers a workflow), so that two readers are two minds.
- Real people's words: what lessons' titles and comments say people came for, counted by fixed phrases, beside what the chairs imagine.
