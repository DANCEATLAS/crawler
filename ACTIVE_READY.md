# Active-ready — the starting line

_Measured 2026-12-02 by `pipeline/readiness.py` (standard AR-1); no model calls. The goal: many thousands._

## 83 profiles are active-ready

Active-ready means the machine has gathered and source-checked everything an AI teaching service needs to write the lesson for that dance. It is not human-reviewed, rights-cleared or platform-tested: that comes after this line (ACTIVE_PROFILE_STANDARD.md).

Since 24 November 2026 a reference clip counts as the licensed picture only when its list was read, the clip shows the dance and it declares a licence (`pipeline/footage.py`). On that day the count went from 41 to 31: twelve profiles had been counted on a clip nobody had read, and they wait until a licensed picture is found (`pipeline/pictures.py` looks for one every night).

Since 30 November 2026 a studied video is read against what the dance is (`pipeline/identity.py`): a search by a dance's name also finds other things of that name. On that day the count went from 48 to 43. Nine profiles left: two models had read a lesson or the hero video they rested on as something else (choreography to pop songs called Formation, Waka Waka and La Bamba; a fitness routine; a school drill). Four joined through lessons whose steps two readers of the video agreed on. A removal that a stricter second question does not confirm is put back; the others return when a lesson and a hero video of the dance itself are found.

| Step | Profiles |
|---|---:|
| In the atlas | 1,490 |
| Researched from sources (in the atlas) | 968 |
| Published (passed every gate) | 818 |
| **Active-ready** | **83** |
| One item short | 107 |
| Two items short | 91 |
| Three to five short | 142 |
| Story-ready, teaching withheld (sacred or restricted) | 101 |

Video studied so far: 520 lessons, 623 performances.

Pace over the last two weeks: +30 active-ready a week.
Pace over the last two weeks: +203 published a week.

## What holds profiles back most

| Missing item | Profiles |
|---|---:|
| the steps with their counts | 431 |
| what to avoid: common mistakes or safety | 267 |
| a lesson or performance the machine studied, with timestamps | 226 |
| a hero video that passed the vision check | 217 |
| a licensed picture or licensed footage | 191 |
| two or more signature moves | 168 |
| posture | 153 |
| tempo, meter or the teacher's count | 141 |
| ordered basic steps or a lesson ladder | 125 |
| arms and hands | 121 |
| the instruments and what the music sounds like | 100 |
| origins, meaning and occasions, dress and setting — written from sources | 95 |
| formation and use of space | 57 |
| known to be living, revived or historical | 9 |

## Closest to the line

- **Abbots Bromley Horn Dance** — needs: the steps with their counts
- **Aerial dance** — needs: the steps with their counts
- **Agwara** — needs: the steps with their counts
- **Alegrías** — needs: the steps with their counts
- **Bachata (dance)** — needs: a hero video that passed the vision check
- **Ballet** — needs: a hero video that passed the vision check
- **Barn dance** — needs: what to avoid: common mistakes or safety
- **Belly dance** — needs: a hero video that passed the vision check
- **Bugg** — needs: ordered basic steps or a lesson ladder
- **Cachimbo** — needs: a licensed picture or licensed footage
- **Cakewalk** — needs: the steps with their counts
- **Cariñosa** — needs: what to avoid: common mistakes or safety
- **Carolina shag** — needs: a licensed picture or licensed footage
- **Cendrawasih** — needs: the steps with their counts
- **Ceracap Inai** — needs: a licensed picture or licensed footage
- **Chari Dance** — needs: the steps with their counts
- **Charleston** — needs: a hero video that passed the vision check
- **Charleston** — needs: what to avoid: common mistakes or safety
- **Chinese square dancing** — needs: the steps with their counts
- **Choobazi** — needs: the steps with their counts
- **Chopi Timbila** — needs: the steps with their counts
- **Chunaengjeon** — needs: the steps with their counts
- **Cinta Sayang** — needs: a licensed picture or licensed footage
- **Contact Improvisation** — needs: the steps with their counts
- **Country Swing** — needs: a licensed picture or licensed footage
- **Dance of Osman Taka** — needs: the steps with their counts
- **Danza de la Botella** — needs: the steps with their counts
- **Danza Prima** — needs: the steps with their counts
- **Dashing White Sergeant** — needs: a licensed picture or licensed footage
- **Dhemsa** — needs: the steps with their counts
- **Dunhuang dance** — needs: the steps with their counts
- **Dutty Wine** — needs: a licensed picture or licensed footage
- **Eccentric dance** — needs: the steps with their counts
- **Ekitaguriro** — needs: what to avoid: common mistakes or safety
- **Electric Slide** — needs: origins, meaning and occasions, dress and setting — written from sources
- **Entogoro** — needs: the steps with their counts
- **Fa’ataupati** — needs: the instruments and what the music sounds like
- **Fancy Shawl Dance** — needs: what to avoid: common mistakes or safety
- **Farruca** — needs: a licensed picture or licensed footage
- **Formation dance** — needs: the steps with their counts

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
