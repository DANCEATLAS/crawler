# Active-ready — the starting line

_Measured 2026-12-04 by `pipeline/readiness.py` (standard AR-1); no model calls. The goal: many thousands._

## 120 profiles are active-ready

Active-ready means the machine has gathered and source-checked everything an AI teaching service needs to write the lesson for that dance. It is not human-reviewed, rights-cleared or platform-tested: that comes after this line (ACTIVE_PROFILE_STANDARD.md).

Since 24 November 2026 a reference clip counts as the licensed picture only when its list was read, the clip shows the dance and it declares a licence (`pipeline/footage.py`). On that day the count went from 41 to 31: twelve profiles had been counted on a clip nobody had read, and they wait until a licensed picture is found (`pipeline/pictures.py` looks for one every night).

Since 30 November 2026 a studied video is read against what the dance is (`pipeline/identity.py`): a search by a dance's name also finds other things of that name. On that day the count went from 48 to 43. Nine profiles left: two models had read a lesson or the hero video they rested on as something else (choreography to pop songs called Formation, Waka Waka and La Bamba; a fitness routine; a school drill). Four joined through lessons whose steps two readers of the video agreed on. A removal that a stricter second question does not confirm is put back; the others return when a lesson and a hero video of the dance itself are found.

| Step | Profiles |
|---|---:|
| In the atlas | 1,534 |
| Researched from sources (in the atlas) | 1,054 |
| Published (passed every gate) | 901 |
| **Active-ready** | **120** |
| One item short | 110 |
| Two items short | 88 |
| Three to five short | 185 |
| Story-ready, teaching withheld (sacred or restricted) | 108 |

Video studied so far: 572 lessons, 706 performances.

Pace over the last two weeks: +44 active-ready a week.
Pace over the last two weeks: +212 published a week.

## What holds profiles back most

| Missing item | Profiles |
|---|---:|
| the steps with their counts | 465 |
| what to avoid: common mistakes or safety | 287 |
| a hero video that passed the vision check | 253 |
| a lesson or performance the machine studied, with timestamps | 225 |
| a licensed picture or licensed footage | 205 |
| two or more signature moves | 170 |
| ordered basic steps or a lesson ladder | 145 |
| posture | 144 |
| tempo, meter or the teacher's count | 131 |
| arms and hands | 119 |
| the instruments and what the music sounds like | 103 |
| origins, meaning and occasions, dress and setting — written from sources | 94 |
| formation and use of space | 55 |
| known to be living, revived or historical | 9 |

## Closest to the line

- **Aerial dance** — needs: the steps with their counts
- **Agwara** — needs: the steps with their counts
- **Alegrías** — needs: the steps with their counts
- **Apache** — needs: the steps with their counts
- **Attan** — needs: a hero video that passed the vision check
- **Bachata (dance)** — needs: a hero video that passed the vision check
- **Balboa** — needs: a hero video that passed the vision check
- **Ballet** — needs: a hero video that passed the vision check
- **Barn dance** — needs: what to avoid: common mistakes or safety
- **Belly dance** — needs: a hero video that passed the vision check
- **Breaking (B-boying)** — needs: the steps with their counts
- **Breaking (B-boying)** — needs: the steps with their counts
- **Bugg** — needs: ordered basic steps or a lesson ladder
- **Cachimbo** — needs: a licensed picture or licensed footage
- **Cakewalk** — needs: the steps with their counts
- **Cariñosa** — needs: what to avoid: common mistakes or safety
- **Carolina shag** — needs: a licensed picture or licensed footage
- **Ceracap Inai** — needs: a licensed picture or licensed footage
- **Chari Dance** — needs: the steps with their counts
- **Charleston** — needs: a hero video that passed the vision check
- **Charleston** — needs: what to avoid: common mistakes or safety
- **Choobazi** — needs: the steps with their counts
- **Chopi Timbila** — needs: the steps with their counts
- **Chunaengjeon** — needs: the steps with their counts
- **Cinta Sayang** — needs: a licensed picture or licensed footage
- **Contact Improvisation** — needs: the steps with their counts
- **Country Swing** — needs: a licensed picture or licensed footage
- **Crank That (Soulja Boy)** — needs: a licensed picture or licensed footage
- **Cupid Shuffle** — needs: the steps with their counts
- **Dance of Osman Taka** — needs: the steps with their counts
- **Danza Prima** — needs: the steps with their counts
- **Dashing White Sergeant** — needs: a licensed picture or licensed footage
- **Dhemsa** — needs: the steps with their counts
- **Dutty Wine** — needs: a licensed picture or licensed footage
- **Eccentric dance** — needs: the steps with their counts
- **Egedege Dance** — needs: the steps with their counts
- **Ekitaguriro** — needs: what to avoid: common mistakes or safety
- **Electric Slide** — needs: origins, meaning and occasions, dress and setting — written from sources
- **Entogoro** — needs: the steps with their counts
- **Fancy Shawl Dance** — needs: what to avoid: common mistakes or safety

## The fifteen items

1. passed every quality gate and the independent judge
2. origins, meaning and occasions, dress and setting — written from sources
3. known to be living, revived or historical
4. the steps with their counts
5. posture
6. arms and hands
7. formation and use of space
8. two or more signature moves
9. tempo, meter or the teacher's count
10. the instruments and what the music sounds like
11. ordered basic steps or a lesson ladder
12. what to avoid: common mistakes or safety
13. a hero video that passed the vision check
14. a lesson or performance the machine studied, with timestamps
15. a licensed picture or licensed footage

Evidence may come from quote-checked text, from a lesson the machine studied, or (never for counts) from the dance's own performance video. `pipeline_state/active_ready.json` records which, per profile.
