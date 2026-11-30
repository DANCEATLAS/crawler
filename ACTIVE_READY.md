# Active-ready — the starting line

_Measured 2026-11-30 by `pipeline/readiness.py` (standard AR-1); no model calls. The goal: many thousands._

## 47 profiles are active-ready

Active-ready means the machine has gathered and source-checked everything an AI teaching service needs to write the lesson for that dance. It is not human-reviewed, rights-cleared or platform-tested: that comes after this line (ACTIVE_PROFILE_STANDARD.md).

Since 24 November 2026 a reference clip counts as the licensed picture only when its list was read, the clip shows the dance and it declares a licence (`pipeline/footage.py`). On that day the count went from 41 to 31: twelve profiles had been counted on a clip nobody had read, and they wait until a licensed picture is found (`pipeline/pictures.py` looks for one every night).

Since 30 November 2026 a studied video is read against what the dance is (`pipeline/identity.py`): a search by a dance's name also finds other things of that name. On that day the count went from 48 to 43. Nine profiles left: two models had read a lesson or the hero video they rested on as something else (choreography to pop songs called Formation, Waka Waka and La Bamba; a fitness routine; a school drill). Four joined through lessons whose steps two readers of the video agreed on. A removal that a stricter second question does not confirm is put back; the others return when a lesson and a hero video of the dance itself are found.

| Step | Profiles |
|---|---:|
| In the atlas | 1,451 |
| Researched from sources (in the atlas) | 905 |
| Published (passed every gate) | 757 |
| **Active-ready** | **47** |
| One item short | 81 |
| Two items short | 74 |
| Three to five short | 179 |
| Story-ready, teaching withheld (sacred or restricted) | 86 |

Video studied so far: 465 lessons, 544 performances.

Pace over the last two weeks: +21 active-ready a week.
Pace over the last two weeks: +199 published a week.

## What holds profiles back most

| Missing item | Profiles |
|---|---:|
| the steps with their counts | 421 |
| a lesson or performance the machine studied, with timestamps | 271 |
| what to avoid: common mistakes or safety | 254 |
| a hero video that passed the vision check | 218 |
| a licensed picture or licensed footage | 184 |
| two or more signature moves | 182 |
| tempo, meter or the teacher's count | 164 |
| posture | 157 |
| arms and hands | 123 |
| ordered basic steps or a lesson ladder | 122 |
| the instruments and what the music sounds like | 105 |
| origins, meaning and occasions, dress and setting — written from sources | 95 |
| formation and use of space | 58 |
| known to be living, revived or historical | 28 |

## Closest to the line

- **Abbots Bromley Horn Dance** — needs: the steps with their counts
- **Aerial dance** — needs: the steps with their counts
- **Agwara** — needs: the steps with their counts
- **Alegrías** — needs: the steps with their counts
- **Barn dance** — needs: what to avoid: common mistakes or safety
- **Biyelgee** — needs: the steps with their counts
- **Bugg** — needs: ordered basic steps or a lesson ladder
- **Cariñosa** — needs: what to avoid: common mistakes or safety
- **Carolina shag** — needs: a licensed picture or licensed footage
- **Chari Dance** — needs: the steps with their counts
- **Charleston Stroll** — needs: a lesson or performance the machine studied, with timestamps
- **Chinese square dancing** — needs: the steps with their counts
- **Choobazi** — needs: the steps with their counts
- **Chunaengjeon** — needs: the steps with their counts
- **Cinta Sayang** — needs: a licensed picture or licensed footage
- **Courante** — needs: known to be living, revived or historical
- **Dance of Osman Taka** — needs: the steps with their counts
- **Dashing White Sergeant** — needs: a licensed picture or licensed footage
- **Dikir barat** — needs: the steps with their counts
- **Dutty Wine** — needs: a licensed picture or licensed footage
- **Eccentric dance** — needs: the steps with their counts
- **Ekitaguriro** — needs: what to avoid: common mistakes or safety
- **Electric Slide** — needs: origins, meaning and occasions, dress and setting — written from sources
- **Fancy Shawl Dance** — needs: what to avoid: common mistakes or safety
- **Farruca** — needs: a licensed picture or licensed footage
- **Fouetté** — needs: the instruments and what the music sounds like
- **Fusion Dance** — needs: what to avoid: common mistakes or safety
- **Garrotín** — needs: what to avoid: common mistakes or safety
- **Geommu** — needs: the steps with their counts
- **Gloving** — needs: the steps with their counts
- **Gombey** — needs: the steps with their counts
- **Grotesque dance** — needs: the steps with their counts
- **Hiplet** — needs: the steps with their counts
- **Huaylas (Huaylarsh)** — needs: a licensed picture or licensed footage
- **Hustle** — needs: a hero video that passed the vision check
- **Improv Tribal Style Belly Dance** — needs: the steps with their counts
- **J-Setting** — needs: the steps with their counts
- **Jacking** — needs: a licensed picture or licensed footage
- **Jota Aragonesa** — needs: known to be living, revived or historical
- **Kaşık Havası** — needs: the steps with their counts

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
