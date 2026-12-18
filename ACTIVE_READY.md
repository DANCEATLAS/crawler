# Active-ready — the starting line

_Measured 2026-12-18 by `pipeline/readiness.py` (standard AR-1); no model calls. The goal: many thousands._

## 208 profiles are active-ready

Active-ready means the machine has gathered and source-checked everything an AI teaching service needs to write the lesson for that dance. It is not human-reviewed, rights-cleared or platform-tested: that comes after this line (ACTIVE_PROFILE_STANDARD.md).

Since 24 November 2026 a reference clip counts as the licensed picture only when its list was read, the clip shows the dance and it declares a licence (`pipeline/footage.py`). On that day the count went from 41 to 31: twelve profiles had been counted on a clip nobody had read, and they wait until a licensed picture is found (`pipeline/pictures.py` looks for one every night).

Since 30 November 2026 a studied video is read against what the dance is (`pipeline/identity.py`): a search by a dance's name also finds other things of that name. On that day the count went from 48 to 43. Nine profiles left: two models had read a lesson or the hero video they rested on as something else (choreography to pop songs called Formation, Waka Waka and La Bamba; a fitness routine; a school drill). Four joined through lessons whose steps two readers of the video agreed on. A removal that a stricter second question does not confirm is put back; the others return when a lesson and a hero video of the dance itself are found.

| Step | Profiles |
|---|---:|
| In the atlas | 1,772 |
| Researched from sources (in the atlas) | 1,529 |
| Published (passed every gate) | 1,351 |
| **Active-ready** | **208** |
| One item short | 248 |
| Two items short | 155 |
| Three to five short | 253 |
| Story-ready, teaching withheld (sacred or restricted) | 195 |

Video studied so far: 1,002 lessons, 973 performances.

Pace over the last two weeks: +44 active-ready a week.
Pace over the last two weeks: +225 published a week.

## What holds profiles back most

| Missing item | Profiles |
|---|---:|
| the steps with their counts | 627 |
| what to avoid: common mistakes or safety | 358 |
| a licensed picture or licensed footage | 277 |
| a lesson or performance the machine studied, with timestamps | 253 |
| a hero video that passed the vision check | 230 |
| two or more signature moves | 189 |
| ordered basic steps or a lesson ladder | 166 |
| posture | 147 |
| arms and hands | 142 |
| tempo, meter or the teacher's count | 137 |
| origins, meaning and occasions, dress and setting — written from sources | 119 |
| the instruments and what the music sounds like | 102 |
| formation and use of space | 67 |
| known to be living, revived or historical | 6 |

## Closest to the line

- **Aerial dance** — needs: the steps with their counts
- **Agwara** — needs: the steps with their counts
- **Akdağmadeni halay** — needs: a licensed picture or licensed footage
- **Al-Ayyala** — needs: the steps with their counts
- **Alegrías** — needs: the steps with their counts
- **Allemande** — needs: a hero video that passed the vision check
- **Allemande** — needs: origins, meaning and occasions, dress and setting — written from sources
- **Apache** — needs: the steps with their counts
- **Assiko** — needs: the steps with their counts
- **Attan** — needs: a hero video that passed the vision check
- **Baladi** — needs: a hero video that passed the vision check
- **Balboa** — needs: a hero video that passed the vision check
- **ball de bastons** — needs: the steps with their counts
- **Ballet** — needs: a hero video that passed the vision check
- **Bandari dance** — needs: a hero video that passed the vision check
- **Barn dance** — needs: what to avoid: common mistakes or safety
- **Baroque dance** — needs: what to avoid: common mistakes or safety
- **Belarusian folk dance** — needs: the steps with their counts
- **Bèlè** — needs: the steps with their counts
- **Belly dance** — needs: a hero video that passed the vision check
- **Biguine** — needs: the steps with their counts
- **Bihu** — needs: a hero video that passed the vision check
- **Bomba** — needs: a hero video that passed the vision check
- **Boogaloo** — needs: a hero video that passed the vision check
- **Bossa Nova** — needs: a hero video that passed the vision check
- **Branle** — needs: a hero video that passed the vision check
- **Branle** — needs: the steps with their counts
- **Brazilian Zouk** — needs: a licensed picture or licensed footage
- **Breaking (B-boying)** — needs: the steps with their counts
- **Britannia Coconut Dancers** — needs: the steps with their counts
- **Bugg** — needs: ordered basic steps or a lesson ladder
- **Bush dance** — needs: the steps with their counts
- **Cachimbo** — needs: a licensed picture or licensed footage
- **Cajun music** — needs: the steps with their counts
- **Cakewalk** — needs: the steps with their counts
- **Calypso (dance)** — needs: the steps with their counts
- **Candombe** — needs: a lesson or performance the machine studied, with timestamps
- **Capoeira** — needs: the steps with their counts
- **Carimbó** — needs: what to avoid: common mistakes or safety
- **Cariñosa** — needs: what to avoid: common mistakes or safety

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
