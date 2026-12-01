# Music choices for Active Profiles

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
