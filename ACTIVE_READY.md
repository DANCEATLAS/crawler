# Active-ready — the starting line

_Measured 2026-12-22 by `pipeline/readiness.py` (standard AR-2); no model calls. The goal: many thousands._

## 210 profiles are active-ready

Active-ready means the machine has gathered and source-checked everything an AI teaching service needs to write the lesson for that dance. It is not human-reviewed, rights-cleared or platform-tested: that comes after this line (ACTIVE_PROFILE_STANDARD.md).

Since 24 November 2026 a reference clip counts as the licensed picture only when its list was read, the clip shows the dance and it declares a licence (`pipeline/footage.py`). On that day the count went from 41 to 31: twelve profiles had been counted on a clip nobody had read, and they wait until a licensed picture is found (`pipeline/pictures.py` looks for one every night).

Since 30 November 2026 a studied video is read against what the dance is (`pipeline/identity.py`): a search by a dance's name also finds other things of that name. On that day the count went from 48 to 43. Nine profiles left: two models had read a lesson or the hero video they rested on as something else (choreography to pop songs called Formation, Waka Waka and La Bamba; a fitness routine; a school drill). Four joined through lessons whose steps two readers of the video agreed on. A removal that a stricter second question does not confirm is put back; the others return when a lesson and a hero video of the dance itself are found.

| Step | Profiles |
|---|---:|
| In the atlas | 1,875 |
| Researched from sources (in the atlas) | 1,697 |
| Published (passed every gate) | 1,508 |
| **Active-ready** | **210** |
| One item short | 165 |
| Two items short | 145 |
| Three to five short | 290 |
| Story-ready, teaching withheld (sacred or restricted) | 345 |

Video studied so far: 1,169 lessons, 1,060 performances.

Pace over the last two weeks: +32 active-ready a week.
Pace over the last two weeks: +243 published a week.

## What holds profiles back most

| Missing item | Profiles |
|---|---:|
| the steps with their counts | 567 |
| a lesson the machine studied, with timestamps | 498 |
| what to avoid: common mistakes or safety | 309 |
| a licensed picture or licensed footage | 273 |
| ordered basic steps or a lesson ladder | 250 |
| a hero video that passed the vision check | 200 |
| two or more signature moves | 163 |
| posture | 130 |
| arms and hands | 119 |
| origins, meaning and occasions, dress and setting — written from sources | 111 |
| tempo, meter or the teacher's count | 105 |
| the instruments and what the music sounds like | 88 |
| formation and use of space | 56 |
| known to be living, revived or historical | 3 |

## Closest to the line

- **Aerial dance** — needs: the steps with their counts
- **Agbadza** — needs: the steps with their counts
- **Alegrías** — needs: the steps with their counts
- **Allemande** — needs: origins, meaning and occasions, dress and setting — written from sources
- **Attan** — needs: a hero video that passed the vision check
- **Baladi** — needs: a hero video that passed the vision check
- **Balboa** — needs: a hero video that passed the vision check
- **Ballet** — needs: a hero video that passed the vision check
- **Bandari dance** — needs: a hero video that passed the vision check
- **Barn dance** — needs: what to avoid: common mistakes or safety
- **Baroque dance** — needs: what to avoid: common mistakes or safety
- **Bèlè** — needs: the steps with their counts
- **Belly dance** — needs: a hero video that passed the vision check
- **Bihu** — needs: a hero video that passed the vision check
- **Black Bottom (dance)** — needs: a lesson the machine studied, with timestamps
- **Bomba** — needs: a hero video that passed the vision check
- **Bon Odori** — needs: what to avoid: common mistakes or safety
- **Boogaloo** — needs: a hero video that passed the vision check
- **Bossa Nova** — needs: a hero video that passed the vision check
- **Branle** — needs: a hero video that passed the vision check
- **Brazilian Zouk** — needs: a licensed picture or licensed footage
- **Cachimbo** — needs: a licensed picture or licensed footage
- **Cachucha** — needs: what to avoid: common mistakes or safety
- **Cajun music** — needs: the steps with their counts
- **Cajun Waltz** — needs: a lesson the machine studied, with timestamps
- **Cakewalk** — needs: the steps with their counts
- **Calypso (dance)** — needs: the steps with their counts
- **Candombe** — needs: a lesson the machine studied, with timestamps
- **Cariñosa** — needs: what to avoid: common mistakes or safety
- **Carolina shag** — needs: a licensed picture or licensed footage
- **Ceracap Inai** — needs: a licensed picture or licensed footage
- **Charleston** — needs: a hero video that passed the vision check
- **Cheraw (Bamboo dance)** — needs: the steps with their counts
- **Cinta Sayang** — needs: a licensed picture or licensed footage
- **Classical Ballet** — needs: the steps with their counts
- **Classical Persian Dance** — needs: a licensed picture or licensed footage
- **Conga line** — needs: a lesson the machine studied, with timestamps
- **Contradanza** — needs: what to avoid: common mistakes or safety
- **Corridinho** — needs: the steps with their counts
- **Cotillion** — needs: what to avoid: common mistakes or safety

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
14. a lesson the machine studied, with timestamps
15. a licensed picture or licensed footage

Evidence may come from quote-checked text, from a lesson the machine studied, or (never for counts) from the dance's own performance video. `pipeline_state/active_ready.json` records which, per profile.
