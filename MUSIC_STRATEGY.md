# Music choices for Active Profiles

## 21 December 2026: where the four doors stand

**The owner, that day** (in full in `PRODUCT_VISION.md`): "i want to solve the music rights and music researched"; "you find me the best"; "i need to know the dance teaching has hacked this limit and also the music limit". The rights are not a limit that can be broken: they are the four doors written below on 1 December. Where each stands, as the machine itself counted on the night of 20 December:

| Door | Stands at |
|---|---|
| A. Free recordings | 706 gathered for 194 dances. None read: none heard, none put to the test of rights. A tempo is measured for 157 of the 689 recordings found. |
| B. The real recordings in their owners' players | A song is held for 72 of the 1,044 dances asked; for 826 the music has another name, or none, in the catalogue asked. No link and no playlist is given to anybody. |
| C. Music of our own, made for teaching | The orders are written. No maker is chosen, no piece is made, and none may be without the owner's written go. |
| D. A licence | Money. Not now. |

**What changed outside** (a review of December 2026, read as a search returned it): makers that say they trained on licensed music now give the right to use what they make in trade; the open model named below as the first candidate stands under a free licence, and its makers' card says what it makes may be used in trade. **The order** is in `LEDGER.md`, open item 56: the free recordings read first, then the canon and the links, then the first pieces of our own as one prepared step for his go.

## 7 December 2026: the teaching instrument (the owner's direction; the research arm)

**His words (16:47 Japan time; in full in `PRODUCT_VISION.md`).** The rights to real recordings will not be solved soon by a small company that lives on grants and answers to no investor. Money will be spent one day; until then everything is built to the point where spending is the most economical and strategic thing to do. So: build now the research that a future tool for making music can be connected to, so that it makes music that is "the most authentic, closest to source, yet genuine, original, and acceptable by the harshest critics", **made for teaching**: a version that is slower to follow, then more advanced ones; music that is felt in the background while the mentor "is kind of singing it, using his teaching to become a singing", in the learner's own language. The student is still offered a playlist of the most important real songs. "We need an absolute teaching instrument of music."

**What teaching music is.** Six properties. The first three are held by the library's own research into how teachers teach (`pedagogy/bdf_system.json`); the last three are his requirements.
1. *Slow first, then faster, then full speed.* 35 teachers of 35 studied lessons do it, and it is the practice learners most often say made a step fall into place (18 comments).
2. *The count is heard.* 75 teachers count aloud or speak the rhythm (68 lessons, 7 talks); learners' most frequent trouble with it is a count they cannot follow.
3. *Music from the start, not only at the end.* 63 teachers.
4. *Room for a voice.* The mentor speaks and sings the steps on the beat. So a teaching version has no lead singer, leaves the middle of the sound open, and has a place for a call at the end of a phrase.
5. *The learner's own language.* The calls are words, and words are translated when they are used; what is kept now is the call as teachers say it, and the count it sits on.
6. *True to its source, and original.* True by what the style's own recordings measure and its own people say. Original: it leans on no one song and no one voice.

**What a maker must be told: the music card** (`pipeline/teaching_music.py`, stage `teaching_music`; one card a dance in `public/catalog/m/<slug>.json`, an index in `public/catalog/music_cards.json`). 29 points in seven parts, each with its witnesses and one of three states (`LEDGER.md`, rule 12): held by two witnesses that do not depend on each other; one witness; missing. The card is made by rule from what the library already holds. Nothing is invented to fill it.

| Part | Points | On 718 dances that may be taught (held / one witness) |
|---|---|---|
| The music | which music it is danced to; living or not; whose; how it sounds | danced to: 19 / 28; the rest in words by one witness (605 to 718) |
| Time | tempo; meter; how teachers count aloud; the rhythm cell; the rhythm as a grid; the counts the steps land on; real beat grids | tempo 15 / 152; counted 65 / 165; steps 85 / 161; beat grids 9 / 49; rhythm cell 0 / 426; **grid: none** |
| Sound | instruments; voice; key and mode measured; harmony; feel | instruments 0 / 530; key and mode 9 / 48; **harmony: none; feel: none** |
| Form | how a piece unfolds; how long real pieces are | form 0 / 471; length 9 / 49 |
| Canon | songs; performers; albums; recordings with identifiers; a recording the mentor may play itself | songs 18; performers 12; albums 10; recordings 83 / 94; **free recordings: none read** |
| Teaching | the short words teachers call on the beat; the dance's own called or sung instruction; what goes wrong with the timing | calls 3 / 228; timing 1 / 20; **own calls: none** |
| Judgement | by measure; by those who know; by listeners | by measure 11 / 68; **those who know: none; listeners: none** |

A first piece of teaching music could be asked for when three points are held: which music, how fast, how it is counted. **Today: two dances (salsa and bachata).**

**The seven points nobody holds for any dance, and what fills each.** This is the arm's work, clocks first:
1. *Harmony.* The chords of real recordings were measured by AcousticBrainz, which is frozen and may leave. The night already fetches that document for the tempo and throws the rest away. **Keep it**: chords, key strength, how often chords change, loudness, how dense the hits are.
2. *The instruments, by a second witness.* MusicBrainz credits instruments on recordings. Read the credits of every two-witness recording; an instrument the research names and the credits show is held. The same question brings each recording's own identifier, which the playlist needs.
3. *The rhythm as a grid.* Which voice on which count. Written sources give it for the known cells (clave, tresillo, the bachata bongo); two readers on each of two sources. Later, measured on sound we may analyse.
4. *Feel.* Straight or swung. Only sound says it; the only sound we may analyse is the free recordings, once they are read (`free_music.py`), with an open analysis library in the workflow.
5. *The dance's own called or sung instruction.* A caller, a cantante de rueda, a song that tells the steps. A question to add to each dance's research.
6. *By those who know.* What the style's own musicians and dancers say must be in the music and must not. A question to add to each dance's research, quotes checked as every claim is.
7. *By listeners.* Nobody listens now. Learners will. Before them: a made piece is measured against its card (tempo, key and mode, length, count).

And two that are held for few: which music a dance is danced to when it has another name (`VULNERABILITIES.md` A1b), and the tempo measured on the style's own recordings (A10).

**What the mentor's research did not hold.** Its 90 topics had four on rhythm and music and none on music made for a lesson. Eight were added to the nightly reading that day, ahead of everything waiting, each tried on the paper database first: sound that leads a movement (147 papers), finding the beat (104), movement turned into sound (77), familiar music and movement (42), singing while moving (40), dance and its music taught together (27), slowed music for learning (7), music made for exercise classes (4). Three searches were left out: speech over music brought papers on hearing loss, learning in the mother tongue brought none, and words called on the beat did not answer. Those three are his fourth and fifth properties, and they need another kind of source.

**Money.** The card costs nothing. Making music costs a graphics processor by the hour or a paid service (`VULNERABILITIES.md` A9 and the watch table). The first spend that would make sense is small and late: a handful of styles whose cards are full, a few levels each, measured against their cards before anybody listens. Not now.

**Never** (unchanged since 1 December, and written in the index of the cards): a remake of a named song; the voice of a real singer; the music of a sacred or restricted dance; a made piece passed off as a people's own recording.

**The same evening, 17:23: "cross ref authentication must - and system ready for activation for mass song production at 'go' moment is must."** Both are built: `pipeline/music_orders.py`, stage `music_orders` after `teaching_music`, writes `public/catalog/music_orders.json` every night. Nothing is made and nothing is spent.

*Authentication, twice.* (1) An order hands a maker only facts held by two witnesses that do not depend on each other. A fact with one witness is named in the order as waiting, with what would authenticate it, and is not handed over. (2) A made piece is kept only when a measure that is not its maker's own agrees with its order: what a maker says about its own piece is one witness, the measure is the second. A name on a label is a fact like any other: a made piece names the tradition it learned from only when two witnesses hold whose music it is, and it is not offered before.

*The order.* Ready when the three facts nothing can be asked without are authenticated: which music, how fast, how it is counted. Complete when the sound itself is authenticated too (instruments, the rhythm as a grid, feel, key and mode, harmony, form). Three levels, as teachers do (slow first, then faster, then full speed), and the numbers are the style's own: slow is the slowest the style's music is held to run, full is the middle of its measured recordings, faster is halfway. A level slower than the style itself is not ordered: how slow helps a learner, and where a style stops being itself, are not known yet.

*The meter that evening, rehearsed on a copy of the library.* 718 orders. **Ready: 2** (salsa at 160, 184 and 207 beats a minute; bachata at 100, 113 and 126): 6 pieces. Complete: none. With a label that may name its tradition: none. One fact away: 10 (tempo: samba, hustle, makossa, dancehall, ballet, mambo; the count: bachata, jumpstyle; which music: the Carolina shag, the peabody). Lacking: which music 699, tempo 704, the count 653; all three, 634. The sound: instruments authenticated for none of the 530 dances where one witness names them, form for none of 471, and the grid, the feel and the harmony held by nobody.

*The gate.* By measure: the tempo ordered, within 4 in a hundred (a number chosen with no made piece in hand, to be read against the first real pieces); the tempo inside the span the style holds; the maker's word and the measure agree; major or minor only when five measured recordings or more agree and none differs; no singing, when the measure can tell. Not checked yet, and said with every verdict: the instruments, where the first count falls, the feel, what those who know say, what a listener says. Reading the rehearsal corrected two things: three bachata recordings in major had made "major" a demand (a measure often takes a minor key for its relative major, and three recordings do not make a style), and the label named a tradition on one witness (salsa "of the United States").

*The line and its three locks.* `produce()` asks a maker for each level of each ready order, measures the piece, gates it, keeps it, and asks a refused level once more at most. It asks nothing unless three things exist: the owner's go, written in `pipeline_state/spending_policy.json` (`music_making`: enabled, his words, the most pieces that may ever be asked); a maker named in `MUSIC_MAKER` with its adapter (`pipeline/makers/<name>.py`: `make`); a measure of our own (`pipeline/sound.py`: `measure`, `keep`). None exists. The line was tried end to end in the tests with a stand-in maker.

*What the go moment itself still needs* (the same list stands in every night's file, `at_go`): his go in the spending policy; a maker, its terms read that day (who owns a piece, may it leave the maker's platform and be sold, must its machine origin be said, what the maker learned from); its adapter, one small file; the measure of our own, tried on the free recordings first; a place for the sound that is not the public repository (his decision); the first pieces heard by a person before any is offered; a label that may name the tradition.

*What raises the number of ready orders, by what it opens.* Which music a dance is danced to when the music has another name (`VULNERABILITIES.md` A1b): 699 lack it. A second witness for the tempo: more measured recordings, and for the competition dances the tempi the dance-sport bodies publish, taken only where the same dance is meant: 704. A second teacher for the count: 653. Then whose music it is, against Wikidata, for the label.

*13 December, the first real run, read by eye* (atlas_daily 104; pull request 69 corrects). 843 orders, 6 ready: salsa, bachata, bossa nova, cumbia, disco, and flamenco, whose tempo "60-200" two recordings had "confirmed". Every tempo lies in a span whose top is twice its bottom, at some reading; such a span names several forms and no measure can confirm it (`VULNERABILITIES.md`, H5). 25 dances have such a span; 5 orders are ready. And the octave: salsa is counted near 200 where a measure reads 100, bossa nova is counted at 60 where a measure reads 120; a maker thinks as a measure does, so each level now carries both numbers.

*The voice of the lesson.* His fourth and fifth properties had no source. Their sources are of another kind: the crafts that have always put a voice over dance music, and what is known of a voice heard over sound and of words fitted to a beat. Fourteen topics joined the nightly reading after the eight (`teaching.py`, `VOICE_TOPICS`; the strand "voice"), each article asked of Wikipedia that evening as the stage asks it: the caller of square and contra dances; hearing a voice over music; words set to a tune; rhythm spoken in syllables; counting aloud; the rhythm of a language; learning in the first language; mouth music for dancing; songs that time work; call and response; music with a part left out; music taught through movement; saying the cue oneself; the musical phrase. Four have a paper search that answered on the subject (19, 3, 14 and 53 papers); five searches did not answer in a minute or brought something else, and are to be tried again. Two things follow for the instrument. The mentor's sung instruction is no invention: many dances have their own, and each dance's own is asked of its research (point 5 above). And one made piece serves every language: the piece has no words, the voice is added in the lesson, and it can land on the beat because every beat of a piece we made is measured.

## 1 December 2026: where this stands, and the way

**The owner's direction (1 December 2026; his words are in `PRODUCT_VISION.md`).** Dance and music go together. He has not been given confidence that music is solved: whether the mentor can play music, what the rights require, and that the research knows the most important albums and songs of every style. Users should be able to listen to the legendary music and enjoy it. And under all of it: the machine commands the music of a style so well that it can make its own tracks, authentic to the ear and fitted to the dance exactly. No shortcuts.

**What exists (measured on the repository that day).**
- The strategy below was written on 11 November. Nothing of it was carried out: no track was cleared, checked or made.
- 1,342 dances have a written profile, each with a music profile (tempo, meter, rhythm pattern, instruments, vocal style, form, mood, a description of the sound). All of it is the writer's text. None of it was measured on sound.
- 334 dances name recordings: 581 recordings, each with an artist. For 190 the title is found in one of the dance's own quote-checked claims; the other 391 rest on the writer alone, which is grade 0 in the package's terms. None was checked to exist. None has a place where it can be heard. 1,008 dances name no recording.
- The starting line (AR-1) has two music items, `rhythm` and `sound`. Both are met by text. Nothing on the line asks for music that can be heard.

**What the rights allow (read on 1 December; sources at the end of this section).** A recording carries two rights: the song (its music and words) and the recording itself. To play it under a lesson, a film or a scene needs the permission of both owners for that use.

| Door | What it gives | What it forbids | Cost |
|---|---|---|---|
| A. Free recordings | The real, historical sound, played by the mentor anywhere: under a lesson, in a headset, slowed, looped | Whatever the tests below do not let through | Free |
| B. The official player | The legends themselves, heard inside the product | Not a soundtrack. YouTube's player stays visible and at least 200 by 200 pixels, does not play in the background, and its sound is not separated or altered. Spotify forbids synchronising a recording with visual media, streams through its developer tools only for its Premium subscribers, and forbids commercial streaming integrations | Free; the listener's own account |
| C. Our own music | Practice tracks made for the lesson: exact tempo, a slow and a full version, a count-in, phrases the steps fit | Not a remake of a named song, not a real singer's voice, not the words of a real song, nothing from a restricted repertoire | Free with an open model; to be measured |
| D. A licence | A legend as a soundtrack | Negotiated for each song with both owners, or bought through a licensing partner | Money: not now |

Door A, the tests. United States law is the one read; other countries differ, so both keys are asked for. The recording: published before 1926 (recordings of 1925 became free on 1 January 2026, and each 1 January adds a year), or a work of the United States government, or under an open licence that allows adaptation and commercial use. The song: published before 1931, or its authors dead for more than 70 years. Places to look: the Library of Congress National Jukebox, the Internet Archive, Wikimedia Commons, Musopen, the recordings of United States military bands.

Door C, the tools read on 1 December:
- **Google Lyria 3 on the Gemini API**: priced per song (a 30-second clip or a full song), no free tier, billing has to be attached. Closed by the owner's rule (no billing on the Google project). Its filters refuse a named artist's voice and copyrighted lyrics.
- **Google Lyria RealTime**: experimental, instrumental only, tempo set as a number (60 to 200), no price on the pages read. Whether the machine's free key may use it is not known. One request would tell: it is answered or refused, and nothing can be charged to a key without billing.
- **Suno**: songs of the free tier carry no commercial rights, and downloads are for paid accounts. **Udio**: no downloads. Closed.
- **ACE-Step 1.5**: open source, the code under the MIT licence; runs without a graphics card (slowly); takes duration, tempo, key and time signature as settings; 10 seconds to 10 minutes; can also read tempo, key and meter from a sound file. A copy of its model card says it was trained on licensed, royalty-free and synthetic music and that its output may be used commercially; the project's own page does not describe the training data and asks users to check originality and to say that a machine was involved. The first candidate, because it needs no key, no account and no money and can run on the free GitHub machine. Not yet run. Before a track of its making is shown, its model card is read on its own page.
- **ElevenLabs Music**: see the finding of 11 November below.

**Rules added that day.**
1. A recording named in a profile is a statement like any other: it has sources and a grade, or it is not shown.
2. "The most important recordings of a style" is what the sources about the style say (its own articles in its own language, reference works, registers), never what the writer says.
3. A track we make is called ours and labelled as made by a machine. It is never named after a real song or artist. Its brief describes the idiom (pulse, accents, the role of each instrument, form, tempo range), never a recording to copy.
4. A restricted or ceremonial repertoire is not imitated, as its dance is not taught.
5. A track is not shown until its tempo and meter were measured on the sound and are the dance's, and a person with an ear for the style has heard it. The owner is the first such person; a musician of the tradition is the standard (grade 4 of the package).

**The order of work.**
1. *Know.* A music stage: for every dance the recordings its sources name; each checked to exist (MusicBrainz, Wikidata: title, performer, year, label), with its official place to listen and its rights by the tests above. Free; the machine alone.
2. *Hear the real thing.* Door A for every dance old enough; door B for the rest.
3. *Our own.* For the five dances of the pilot first: a brief from what step 1 knows, tracks from the open model, measured, then heard by the owner.

The pilot is the five dances of `PACKAGE_PILOT.md`: the galop (door A should be fully open), bachata and locking (door B and a track of our own), kalamatianos (its 7/8 is the hard test for a made track), te kaimatoa (nothing is imitated: what the archives hold under a licence, or nothing).

### The same day, later: original music as a live show (the owner's third message)

His words are in `PRODUCT_VISION.md`. He solves music through original music, and it has to feel like a live performance: musicians seen in the background, playing, in the dress of the tradition, people dancing with them, an authentic street party. Then, for the curious, a lesson in the music itself and the stories of its musicians. He said the answer on command of the music had not satisfied him.

**What command of the music means: the score is ours.** A finished song asked of a generator gives command of nothing: no instrument can be heard alone, the player on the stage cannot be shown playing what is heard, the piece cannot be slowed cleanly, and its pattern cannot be taught. So our music is composed as a score (data: every instrument's part, bar by bar, with tempo, form and the dance's cues) and rendered as one track for every instrument. The vision asks for exactly this (V14: instrument roles; full-tempo, slow-practice, cue and loop versions; permitted stems; review by musicians of the tradition).

The elements, each with its level on the board (`pipeline_state/vision_status.json`, pillar `music`):
1. *The idiom*, from sources: the pulse, the meter, the tempo range, what each instrument does and its pattern, the form, how the dance sits on it.
2. *The musicians and recordings that matter*, from sources, each checked to exist, with the official place to hear it: for the stories, and for listening through the official player.
3. *The band*: which instruments, how many players, where each stands, what each wears, how each instrument is played (for the figure that plays it).
4. *The score*: original pieces as data. Tempo, length, loops and any instrument alone all follow from it.
5. *The sound*: a track for every instrument. By machine first (samples under free licences, or the open model track by track). The same score can later be played by musicians of the tradition, who are then named: that is the authentic level, and it costs money.
6. *The band on stage*: each figure moves with its own track. Production (pillar `spatial`).
7. *The street party*: dancers around the band, a crowd, the place and its sound (pillar `world`).
8. *The lesson in the music*: "listen to the güira alone; clap it; now the bass comes in", from elements 1 and 5.
9. *The ear*: the machine measures (tempo, meter, each pattern against element 1); the owner listens; a musician of the tradition confirms.

**The order of work, amended.** The first thing made is something to hear: one original bachata piece, by hand, every instrument on its own track, for the owner's ear. It tests the method (from score to tracks); its sound is a first sketch and is to be judged as one. Then the music stage (elements 1 and 2 from sources), and the score and the rendering as stages for the pilot's dances.

Sources read on 1 December 2026: [YouTube API Services, Required Minimum Functionality](https://developers.google.com/youtube/terms/required-minimum-functionality) and [the guide to its developer policies](https://developers.google.com/youtube/terms/developer-policies-guide); [Spotify Developer Policy](https://developer.spotify.com/policy/); [Duke Law, Public Domain Day 2026](https://web.law.duke.edu/cspd/publicdomainday/2026/); Google's pages on [music generation](https://ai.google.dev/gemini-api/docs/music-generation) and [Lyria RealTime](https://ai.google.dev/gemini-api/docs/realtime-music-generation) and published lists of its prices; [Music Business Worldwide on Suno's terms](https://musicbusinessworldwide.com/5-things-to-know-about-sunos-bmg-licensing-deal-download-caps-watermarks-and-more); [ACE-Step 1.5](https://github.com/ACE-Step/ACE-Step-1.5).

## The strategy of 11 November 2026 (kept as written)

Revision DA-VISION-2026-11-11-ACTIVE. Primary sources checked 11 November 2026. This is an acquisition and vetting strategy; **no tracks have been cleared by this work**.

The goal is outstanding music that makes people want to move, with real choices. A generic royalty-free loop is not an acceptable substitute for musical credibility. An admired recording is a listening/reference candidate until rights for the actual product use are documented.

## Four workable routes

| Route | What it provides | Work and cost decision |
|---|---|---|
| Existing masterpiece, directly licensed | Exact composition/performance the tradition values | Identify composition and master owners; request relevant app, synchronized lesson, group, recording and user-export rights when outreach is authorized. Quote before commitment; reserve expensive catalogue deals for proven demand |
| Public-domain composition plus cleared performance | Recognizable repertoire with a documented recording chain | Verify public-domain status in target territories and any protected arrangement; use a genuinely cleared recording or a newly commissioned performance. Old composition does not make every recording free |
| Openly licensed composition AND recording | Potential low-cost production-ready choice | Verify licensor authority, exact licence/version, attribution, territory and derivative/commercial permissions. Exclude NC for commercial scope and ND where synchronization/adaptation requires permission; BY-SA needs product-specific review |
| Original music with expert musicians, optionally assisted by AI | Reusable practice choices with control over tempo, phrase length, stems and rights | Commission original compositions/performances or acquire written reuse permissions when budget authorized. Brief style, groove, instrumentation and function, never imitate an identifiable artist or copy a melody. AI terms and originality still need review |

These routes may coexist in one profile. Offer a reference/masterpiece lane, a clearly labeled cleared practice lane, and an export-allowed lane. A user who picks a reference song must not accidentally gain permission to reuse it. Platform music licences may apply only within that platform; do not assume a song can be embedded in exported files. A replacement practice track is labeled a replacement and never presented as the original challenge song.

## What must be collected

For each candidate: recording identity and hash, composition and arrangement, performers and owners, source URL, exact licence/contract evidence, reviewer/date/recheck, territories, term, attribution, cost, restrictions, revocation process, and permissions for interactive lessons, group playback, synchronization, tempo edits, stems, recording, social export and any sublicensing. Store no confidential contracts or personal contact data in the public repository.

Musical review records: tradition/variant and occasion, pulse and accents, tempo range rather than a forced number, phrase/cycle structure, instrumentation/timbre, vocals and meaning, groove, performance quality, cultural suitability and what must remain invariant. Blind comparisons and practitioner/musician comments are stronger than a model's adjective or popularity count. Do not call music a masterpiece without meaningful evidence of excellence and cultural fit.

The machine-readable initial gate is music_options[] in pipeline_state/activation_inputs.json. Required fields: asset_id, status=reviewed, composition_evidence, recording_evidence, reviewer, quality_review, territories, conditions, reviewed_on, recheck_on, valid_from, valid_until (ISO date or explicit perpetual), uses={interactive_lesson,group_session,recording,social_export,tempo_edit}, with each use explicitly true. It currently requires two distinct assets. Narrower-use tracks can be retained as candidates but do not pass this full-use gate. Expiry or missing evidence blocks readiness. Full contracts and conditions still require qualified review; passing a JSON check is not a legal opinion.

## Current findings that change the decision

- The US Copyright Office distinguishes the underlying musical work and sound recording. Re-recording the performance alone therefore does not establish rights to the composition or all intended uses. [Official guidance](https://www.copyright.gov/engage/musicians/).
- Creative Commons treats music synchronized with moving images as adaptation. Exact licence conditions matter; “free online” is insufficient. [Official FAQ](https://creativecommons.org/faq/).
- ElevenLabs Music terms, updated 9 October 2026, restrict creating/contributing to a Music Library without express written authorization, with stated exceptions. This makes its standard commercial-use offer insufficient evidence for Dance Atlas's reusable user-facing music collection. Keep it conditional; obtain a written scope determination before selection. No subscription or generation is authorized here. [Official terms §4.2](https://elevenlabs.io/music-terms).

## Economical order of work

First reuse existing verified recording references and music descriptions to assemble candidate shortlists. Check rights and artistic fit before generating or commissioning audio. Choose a small, diverse pilot with at least two musically credible options per dance. Reuse recording sessions, stems and cleared assets only where culturally appropriate; never flatten different traditions into one interchangeable loop. Cache legal/quality evidence, recheck due dates, and stop a route when rights or cost cannot support the required product use. Store links/metadata now; bulk audio production waits for validated demand, permissions and an approved budget.
