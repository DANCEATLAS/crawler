# What will break: the register of vulnerabilities

_Opened 7 December 2026 at the owner's request. English, for the work; he is told the essence in the chat, in Hebrew._

On 7 December he asked for "a very meticulous understanding of the vulnerabilities": the holes in the process that will show as "major hiccups" on the day the data is connected to BDF, and above all the research and the data sets that are being missed now and that will be expensive or impossible to catch up on later, because they take time. He asked that hunting for them become part of the process, and that the unknown be defined instead of waiting for him to name it.

This file is that register. **Rule 11 of `LEDGER.md`: it is read at the start of every session, after "What takes months", and a hole is closed here only with the figure that shows it closed.**

## How the holes are hunted (the tools)

1. **The drill** (built 7 December; `pipeline/experience.py` → `public/catalog/experience.json`; every night, by rule, no cost). The scene he described is written as 37 lines (30 on the first day), from "names a real recording" to "remembers the person". For every dance on the starting line the stage asks whether the data each line needs is there, and counts. A line nobody makes data for is counted at nothing and names what it waits for. First count, 131 ready dances: 14 of the 30 lines have no data at all; 3 lines are held by every dance; 7 more are held by fewer than half.
2. **The simulated learner** (not built; next). Every night a free model plays a learner and asks a ready dance's mentor the questions a person asks; a second model answers from the bundle only; a third marks every answer that was not in the data. The count of questions the library cannot answer is the list of what to research. The same set of questions is the test any future platform must pass, which is what makes moving from one platform to another quick.
3. **The watch on outside rules and tools** (done by hand 7 December; a tripwire is not built). The platforms change their rules without notice: Spotify changed what a small developer may do three times in two years. A nightly stage should keep a fingerprint of each rules page the plan leans on and say when one changed; once a month the technology watch answers a fixed list of questions with dates and sources (below).
4. **The outside critic** (not built). What another assistant did for him by hand on 2 December: once a month a model of another family reads this register, the contracts and his own words, and proposes holes; they are added here as candidates and checked against the data before they count.
5. **Reading by eye** (a standing rule): the first real run of every stage is read, a sample of what it kept and of what it threw away. On 2 December that is how a bare "can't" counted as a stuck learner was found, and a court hearing kept as music.

## 131 and 1,561 (the owner asked, 7 December)

The library lists 1,561 dances and works on all of them every night. 961 are published, 723 are researched and may be taught, and 131 hold every item of the starting line. The first drill counted the 131, the best the library has: a hole there is a hole everywhere. He answered that all the styles are to be developed all the time, and since pull request 62 the drill counts every line twice: over the dances on the starting line, and over all 723 that may be taught (`in_the_library`). Over the 723: a real song can be named for 174, steps have counts for 306, a moment of a lesson can be shown for 289, 57 are on the map, 213 have three pictures.

## The owner's second message of 7 December: what it added

- **Music is to be solved at once**; later, music of our own made in the style's way; and with it discovery: playlists, listening, the culture a music belongs to. Built the same day: A1 and A4 below.
- **A universal map for teaching movement**, drawn from the best teachers and lessons in the world and from the movement director whose actors matched another person's way of moving. B0 below.
- **An open microphone.** BDF does not wait to be asked and does not always ask: it shows, presents and talks, like a feed a person scrolls without effort, turned toward learning, moving and meeting people. It must take into account that the person may not be listening, or may be listening and not answering, and must not repeat itself. F5 below.
- **Development never ends**: to know what will always remain to develop, and to build research parts that keep finding where the library falls. That is this file and its tools.

## What it means to develop, and what never ends (the owner asked, 7 December)

**To develop a dance** is to move it along one road: listed (1,561) → researched (1,117) → published (961) → may be taught (723) → on the starting line (131) → holds every line of the scene (none: sixteen lines are made for no dance yet) → tried with a learner (none). Every night works on the whole road, not on the 131.

**Seven fronts stay open however much is built.** Each has a meter that the night reads, so that a fall is seen early:

1. **The list of dances.** Researched pages name dances the list does not hold. Meter: `near.json`: 157 named and never researched, 51 named and not on the list.
2. **Each dance, line by line.** Meter: the drill (`experience.json`), every line counted over the starting line and over all dances that may be taught.
3. **Sources leave.** In five nights 112 films, 60 lessons, 21 pictures and 3 recordings left the door. Meter: `survival.json`, `films.json`.
4. **Truth.** Every statement needs a second witness that does not depend on the first. Meter: built on 7 December for a style's songs (their strength); not built for statements about a dance (C1).
5. **Music.** New recordings every day, and the services change their rules. Meter: the counters of `canon`, `music`, `tempo`, `free_music`, every night.
6. **The rules and tools outside.** One free source closed while this file was written. Meter: the technology watch, monthly, with fixed questions; the tripwire is not built (G4).
7. **The learner.** Until people use it, only a simulated learner can say where a lesson fails. Meter: not built (tool 2).

## The register

Each item: what the day needs, what the library has (7 December), the hole, whether a clock runs (data that cannot be made later, or a free source that may close), the free tool, and what is next.

### A. Music: the first thing a person meets

- **A1. The mentor can rarely name a song.** Has: a real recording found in the open catalogue for 45 of 131 ready dances; three for 3 dances; five, enough for a first playlist, for none. Hole: recordings are named by the writer, three at most, and never gathered by style. Tool: the music of a style as the open catalogues file it (Wikidata: works and performers by genre; MusicBrainz genres), by rule, twenty and more per style, each named by two sources before it counts. Clock: none; but it is the first line of the scene.
  **Built 7 December** (`pipeline/canon.py`, stage `canon` before `music`; `music_canon.json`): songs and albums that Wikidata files under the style, the most written about first, and the performers MusicBrainz users tagged with it; a song whose performer both file under the style is marked as held by two sources; the music stage then looks the songs up. Tried on the live catalogues for bachata before it was written: "Obsesión", "Bachata Rosa", "Propuesta Indecente"; Aventura, Antony Santos, Frank Reyes, Juan Luis Guerra. It finds nothing for a dance whose music has another name (the lindy hop and swing): that mapping is not made.
  **Read on the live catalogues before its first run, the same day (rules 2, pull request 63).** Ordered by fame alone, the list of salsa began with a Eurovision entry and two pop hits that carry salsa as one genre of several; Celia Cruz and Héctor Lavoe came after them. Fame does not order the list now; witnesses do. Strength 2: the song's performer is tagged with the style in MusicBrainz as well. Strength 1: one catalogue, and the style is the song's only genre. Strength 0: the style is one genre of several; kept in the record, offered to nobody and not looked up. A stray tag is not a witness (MusicBrainz users tagged Dolly Parton with hip hop once and with country seventeen times): the style's tag must be at least a quarter as strong as the performer's strongest tag. A name that only resembles the performer's is not the performer. When the second catalogue is silent, songs keep the strength one catalogue gives and the dance is asked again. Each recording at the door now says who named it: the dance's research, or the open catalogues.
  **The first real run, read the same day (160 dances; rules 3, pull request 65).** 29 dances have songs of their own, 15 have five, 10 have ten; 120 songs with two witnesses. By eye the two-witness songs are the style's own: for salsa "El gran varón", "Quimbara", "Pedro Navaja", "El Cantante"; for samba Carmen Miranda, Cartola, Beth Carvalho; for swing "In the Mood" and "Jumpin' at the Woodside". Three faults were corrected. A song with several performers was looked up under whichever stood first ("La cumparsita" under a pop singer): the performer tagged with the style stands first. Songs that one catalogue alone files under a style are true to the form and odd to dance to ("Gaston", from a film, under waltz): they are kept and no longer looked up or offered. Performers of a tag had no witness (rappers under "hustle"): a tag is taken to mean this music only when two works are held through it, and a work's own title that names the style is a witness of its own.
- **A1b. Most dances are danced to a music with another name.** Has: of the first 160 dances asked, 118 found nothing under their own name (acro dance, the lindy hop, hip-hop dance, kathak, Irish dance). Hole: which music a dance is danced to is a statement about the dance; the research says it in words and nothing checks it. Tool: the cross-reference machine, with "this dance is danced to this music" as one of its first kinds of statement; then the style's songs are gathered under that music's name. Until then these dances have only the recordings their own research names.
- **A2. No recording has an address of its own.** Has: a search address on five services. Hole: no identifier (ISRC, the service's own id), so nothing can be opened, queued or put in a playlist. Tool: MusicBrainz holds ISRCs and links for the recordings the music stage already found. Clock: addresses die; the survival record should hold them.
- **A3. The services' rules forbid the scene as he told it.** Read 7 December. Spotify's developer policy forbids synchronising sound recordings with any visual media, allows streaming only for Premium subscribers, bars commercial streaming integrations, and lists voice-enabled experiences among the uses it restricts; a new app serves 5 users, and more only for a registered business with a launched service and 250,000 monthly users. So BDF can neither play a song through Spotify, nor dance to it there, nor make a playlist in a person's Spotify account. Apple's MusicKit lets subscribers play the catalogue and create playlists inside another app or site (a paid developer membership; its licence must be read for the dancing figure before anything leans on it). YouTube's player must stay visible, with no background play and no separated sound (read 1 December). Amazon Music carries the same ban on synchronising with visual media. **What stays open:** a link, and a public playlist of our own that a person saves; the person plays the song on their own app and BDF listens and follows (live beat tracking exists and nothing is licensed); recordings BDF may play by itself (A6); music made for us or a catalogue licensed for apps, both later and the second paid. Clock: the rules move; see tool 3.
- **A4. Nobody knows the beat of a song.** Has: a tempo range per dance, in words. Hole: no tempo, no beats, no sections per recording, so nothing can count or dance on the beat of a real song. Spotify closed its audio analysis to new apps on 27 November 2024. AcousticBrainz stopped in 2022; its data (CC0, by MusicBrainz id, with tempo) is frozen, still downloadable, and its site and API stay up "for now". **Tool, and a clock: take that data now for every recording the music stage finds.**
  **Built 7 December** (`pipeline/tempo.py`, stage `tempo` after `music`; `music_tempo.json`, `music_beats/`). Tried live first: for "Bachata rosa" it gave 116.6 beats a minute, 499 beats with their times, the key and the length. Each tempo is read against the tempo the dance's research gives (as measured, at half, at double, outside). The drill counts the line "dances and counts on the beat of that recording" from it: a found recording whose tempo and beats were measured.
  **The first real run, read:** AcousticBrainz had measured 95 of the 459 recordings asked about, one in five; the beats of those 95 are kept (409 KB). To do: for a recording nobody measured, ask about the other recordings of the same song by the same performer, and say so in the record.
- **A10. The tempo of a dance is free text.** Has: a tempo in the research of each dance, written as beats a minute, measures a minute, or a word ("andante"). Hole: of 38 measured recordings whose dance gives a tempo, 15 fell outside it; mostly the text is at fault (boogie-woogie "28-52 mpm" against a recording at 165 beats; swing "170-200" against "Hey! Ba-Ba-Re-Bop" at 136). Corrected in part: measures are turned into beats by the dance's meter. Tool: the tempo of a style measured on its own two-witness recordings, kept beside the text, and the two compared every night.
- **A5. Nothing says which songs are not for a child.** The services mark explicit recordings; the library holds no mark. Follows A2.
- **A6. Free recordings are unread.** 329 candidates for 90 of 310 dances asked; none read; the rule lets in spoken recordings. Next: `LEDGER.md` item 28.
- **A7. The music stage's two faults** (the date kept; "feat.") are still open (`LEDGER.md` item 27).

- **A8. A free source closed while this was written.** ListenBrainz, the open record of what people listen to, would have said which recordings of a performer matter most. Asked live on 7 December, it answered that the question now needs a token, because of scrapers. A free account gives one: his step, if wanted.
- **A9. Music of our own** (his future door): not made. What it will need is the style's own description as data (instruments, the rhythm cell, tempo, form), which the research holds in part, and the tempo and beats of real recordings (A4) to be measured against.
  **Looked up on 7 December** (the watch table below has the sources). The tools exist and the rules are not settled. The record labels sued the two largest makers in 2024; both are turning to models built on licensed music, and the talks stalled over whether a made song may leave the maker's own platform. Open models that anyone may run and sell from exist since 2026 (ACE-Step 1.5, YuE); they need a graphics processor, which the free machine does not have, and nobody cleared what they were trained on. Our reading, not a lawyer's: "a song like this one" is the request that carries risk, because it leans on one protected work; "music in the style, made from the style's own description" does not lean on any one work. **What to hold now so the door opens fast:** for each dance the style as data (961 dances have it as text: tempo, meter, rhythm cell, instruments, form), the measured tempo and beats of real recordings (A4), and the style's own songs to compare a made piece against (A1). Not made: a card per style in the form a generator takes, and a way to judge by rule whether a made piece sits inside the style (tempo, meter and instruments measured on the sound).

### B. Movement: what the person sees and does

- **B0. There is no universal map of movement.** Has: 607 lessons studied, 1,761 steps named in them, under 1,423 different names; 43 names recur in three dances or more, and most of those are "1", "2", "side". Nothing says that the grapevine of one dance is the same movement in another, so nothing learned in one dance is known in the next, and nearness between dances is measured by country and tempo, not by movement. Tool: one shared vocabulary of movement (the alphabet B1 is written in), drawn from the lessons themselves and from what the movement directors' research says moves a body; every step tagged by two readers. Then: nearness by movement, and "you already know this from".
  **A first layer, built 7 December** (`pipeline/moves.py`, stage `moves`; `public/catalog/moves.json`): the words that teachers of at least five dances use when they name a step, found by rule in the studied lessons of dances that may be taught: 61 words from 560 lessons of 347 dances (turn 39 dances, arm 36, back 31, side 26, hand 24, kick 22, walk 21). For each word: steps across dances with their counts and the lesson, the best ranked teachers first; what teachers say with the word; what goes wrong with it; the pictures teachers use; what to take care of. For each dance: its words, and the dances whose teachers use three of the same words. Read by eye before it was published: for "heel" it holds "having two heels on the ground at the same time" (pachanga) and "like you're trying to look at the heel of your sneaker"; under "turn" it also holds "feet turned out like a duck", which is not a turn. **A word is not a movement.** This is a way in by word and a measure (108 dances hold three shared words); the map itself, every step written in one vocabulary by two readers, is still to build, and it is what the cross-reference machine is for.

- **B1. There is no score of a step.** Has: a name and a count ("1-2-3-tap") for 131 dances, and sentences. Hole: nothing says, count by count, which foot, where, and where the weight is. A figure that dances, a voice that cues and a camera that checks all need that one thing. Tool: a score a person can read, filled from the studied lessons by two readers, and from two teachers where there are two. **Clock: a lesson that is gone cannot be read again** (6 films the service no longer knows; 60 of 741 lessons left the door in five nights, most by the machine's own re-checks).
- **B2. No figure can dance these dances, and none will from nothing.** Read 7 December: real-time full-body motion is still called difficult in the research; dance generators are trained on a narrow range of genres and struggle with the style of a specific dance. Whatever engine comes will need the score (B1) and footage it may use as a reference; the library points to films it does not own. Tool: mark, per dance, the footage under a free licence (the footage stage already asks Wikimedia Commons) as usable for reference, and count it.
- **B3. Nothing tells a camera what to look for.** What goes wrong is a sentence (95 dances). Follows B1: each mistake tied to a count and to something a camera can see.
- **B4. The first "reality" is a voice.** Read 7 December: the display glasses of 2026 show a small single image suited to overlays, and both Meta's and Google's are only opening to outside apps. So the first BDF on a person's face is a voice in the ear and a line of text, not a figure. Every step must be teachable by voice alone, a word on each count. Has: what teachers say (127 dances), not tied to counts. Follows B1.
- **B5. What is shown today may be gone tomorrow.** In five nights 112 of 2,372 films and 60 of 741 lessons left the door (about one in a hundred a night). The survival record sees it; the monthly snapshot keeps a copy of the catalogue; a bundle carries no version.
- **B6. The ceiling** stands (`LEDGER.md`, "What takes months", item 2): a lesson is found for a minority of the listed dances, and the others need written descriptions.

### C. Truth

- **C1. The cross-reference machine is not built** ("What takes months", item 3): every sentence the mentor would say has one source at most, and no grade. The main build; B1 should be its first kind of statement.
  **Its first part, built 7 December after the owner's word that cross-reference is the most important rule (`LEDGER.md`, rule 12; `pipeline/crossref.py`, stage `crossref` → `public/catalog/crossref.json`).** Two statements are compared by rule, with no model and no service, from what the repository already holds. *How teachers count the dance aloud*: each teacher (a channel) is one witness; 282 dances have a teacher who counts aloud, **70 are held by two teachers or more**, 202 wait for a second teacher, in 10 the teachers do not agree, in 5 the count is held and one teacher says otherwise (named). *How fast its music is*: the tempo the research gives and the measured tempo of each offered recording are witnesses of two kinds; 177 dances have one of them, **16 are held by two**, 149 wait for a second, in 12 the measure says otherwise (cumbia: the research says 80, a recording measures 98). Read by eye before publishing: the alegrías are counted to twelve by two teachers; salsa to "1-2-3, 5-6-7" by two; samba teachers count three steps over two beats, so the statement is what teachers say and not the meter. **Still not built:** statements made in words (what goes wrong, where a dance comes from, which music it is danced to, a step written count by count). They need a reader, and two readers of one source are not two witnesses.
- **C2. A source can vanish and take the proof with it.** Claims keep a quote and an address; no archived copy is asked for. Tool: the Wayback Machine answers for free whether a page has a snapshot, and takes a request to save one (an account of his own gives the higher limit). Clock: yes.
- **C3. One free engine does all the reading and writing.** If its free tier shrinks, the nights slow or stop. Read 7 December: GitHub Models is free for every account and can be called from a workflow with the workflow's own token; the free limits are small (about 150 requests a day for a small model, 8,000 tokens in). Enough for second readers of another family and for the critic. No step of his.
- **C4. 48 pairs of pages are one dance**, 2 of them both on the starting line, so 131 ready dances are 129 at most. `audit` does not read the list.
- **C5. 157 listed dances are named by their neighbours and not researched; 51 named dances are not on the list.** Research takes the first; the list refills as new pages name new dances. `discover` does not read the second.

### D. The world

- **D1. 11 of 131 ready dances have a place on the map.** The geography he asks for starts with a point. Tool: the dance's Wikidata item (known for all 131), by rule.
- **D2. 55 of 131 have three pictures that may be shown.**
- **D3. People, places, instruments and festivals are words in a paragraph.** The item that ties a dance to them is known and its links are not read. Tool: the same item, by rule: country, people, instruments, what it is part of.
- **D4. No dance has its own words with their sound.** The spoken-word files on Wikimedia Commons that the free-music stage throws away are that. Tool: by rule.
- **D5. Dress and setting are a paragraph**, not data a figure could wear.
- **D6. No notes of care as data.** "Sacred" and "restricted" are marks; what must not be done, said or worn is not written per dance. He warned that peoples can be hurt. Tool: from the sources the research already reads.
- **D7. No calendar.** When a dance is danced (a festival, a season) is not data; it is what would let the world be alive on a given day.

### E. People

- **E1. Nothing says where a dance is danced near a person.** OpenStreetMap has approved tags for dance venues, with the styles danced and whether teaching is offered. Tool: one question a month to the open map, kept with its date. **Clock: a history of where each style is danced cannot be rebuilt later.**
- **E2. The mentor remembers nobody.** No learner's record, no talks kept, no place to keep them; the site may not ask for a sign-in (his rule of 21 November). The experience needs it. To prepare: what the record holds, in an open form that is ours and moves with us. His decision when.
- **E3. A hub needs people**, and no data makes them. E1 and a list of where each style's people already gather are what can be prepared.
- **E4. Children and the camera**: rules to be written before anyone is seen or heard.

### F. The mentor itself

- **F1. BDF has never been run, even in text.** Nobody knows which questions the bundles cannot answer. Tool 2. **Clock: a test set and its history are built over time.**
- **F2. What BDF offers was not written down** until the drill's 30 lines ("do you want me to play it, show a move, explain, only listen, a playlist?").
- **F3. No voice, no look.** Not now; when made, in open forms (glTF, VRM) so that they move between platforms.
- **F4. The cost of a live minute is not known.** Minimalism means most of what is said is made beforehand; the bundle is that.

- **F5. The open microphone is not designed.** BDF is to offer without being asked, like a feed, and to read silence. Needs: for each dance a stock of small things to offer (counted by the drill: 119 of 131 ready dances hold ten; 447 of 723); an order of offering; rules for speaking, waiting and not repeating; and a test with a simulated learner who does not answer (tool 2). His aim for it is inspiration, learning, moving and meeting people; the measure should be whether the person moved and learned, not how long they stayed.

### G. Independence

- **G1. The data is already neutral**: plain files with contracts and a manifest.
- **G2. The library has no face an agent can plug into.** Read 7 December: the Model Context Protocol is now under the Linux Foundation and is built into Claude, Copilot, Gemini and ChatGPT. A small server over the same files would let any of them use the library. A free tier exists; an account is his step. Not urgent.
- **G3. The talks and the learner's record must be ours** (E2).
- **G4. No tripwire on the rules** (tool 3).

### H. The process

- **H1. Views over time may not be kept**: the video service allows a copy for thirty days. "How long has it held" is therefore our own observation (the survival record), not the service's numbers.
- **H2. The viral list** stands still since 16 November (`LEDGER.md` item 19).
- **H3. The technology watch** was twelve days overdue; it now has fixed questions (below) and a month.
- **H4. A tool that asks a catalogue is tried on the live catalogue before its first run, and its answers are read** (7 December). The stage that gathers a style's music passed all its tests and would have offered pop hits as salsa; five questions to the live catalogues showed it in ten minutes. A record such a stage writes carries the number of its rules, so a changed rule asks again.

## The order (clocks first)

1. A4: the tempo data. **Built 7 December**; read its nights.
2. A1: the music of a style. **Built 7 December**; then A2, each recording's own address. A1b, the music of a dance whose music has another name (118 of the first 160 dances), goes with item 3.
3. C1 with B0 and B1: the cross-reference machine. **Its first part is built (7 December): two statements compared by rule.** Next: the statements in words, with the music a dance is danced to (A1b), the step written count by count (B1) in one vocabulary (B0), and the country against Wikidata.
4. F1 with C3 and F5: the simulated learner on a second free engine, with a learner who asks and a learner who stays silent.
5. D1 and D3: the map point and the world's links, by rule.
6. C2: ask for snapshots of the sources.
7. E1: places to dance, monthly.
8. G4: the tripwire.

## The technology watch: fixed questions, asked 7 December 2026

| Question | Answer that day | Source |
|---|---|---|
| May a mentor play a streamed song and dance to it? | Spotify: no (no synchronising with visual media; Premium only; no commercial streaming integrations). Apple: playing and playlists for subscribers in another app; the licence to be read. | developer.spotify.com/policy; developer.spotify.com/policy/complying; developer.apple.com/musickit |
| May a small company make playlists in a person's Spotify? | No: 5 users; more only for a registered business with 250,000 monthly users. | developer.spotify.com/documentation/web-api/concepts/quota-modes; Spotify community, "Updating the Criteria for Web API Extended Access" |
| Who gives the beat of a song for free? | Spotify closed it to new apps (27 November 2024). AcousticBrainz: frozen, CC0, still there. | developer.spotify.com/blog/2024-11-27-changes-to-the-web-api; acousticbrainz.org |
| Can a figure dance any dance, live? | No. Talking figures are products; full-body motion in real time is research; dance generators know few genres. | arxiv.org/abs/2512.13674; arxiv.org/abs/2405.03178; arxiv.org/abs/2502.18309 |
| Where will BDF first stand in the world? | Display glasses with a small single image; Meta opened its display to outside apps in May 2026; Google's glasses come in 2026. | 9to5google.com (15 May 2026; 8 December 2025); engadget.com |
| What connects data to any agent? | The Model Context Protocol, under the Linux Foundation since December 2025. | campustechnology.com (15 December 2025) |
| Is there a second free engine? | GitHub Models, from the workflow's own token; small limits. | github.blog; docs.github.com/en/billing/concepts/product-billing/github-models |
| Is there open data of where people dance? | OpenStreetMap: `leisure=dance`, `dance:style`, `dance:teaching`. | wiki.openstreetmap.org/wiki/Tag:leisure=dance |
| Can a source be kept from vanishing? | The Wayback Machine's Save Page Now. | archive.org; the public notes of its API |
| Can music of our own be made with no rights to clear? | Not settled. Udio signed licences with Universal, Warner and Merlin; Suno settled with Warner and in September 2026 released models built on licensed music, while Universal and Sony were still suing it in April 2026 and the talks stalled over keeping made songs inside the maker's platform. Open models: ACE-Step 1.5 (January 2026; weights under MIT; output may be sold), YuE (Apache 2.0); YuE2 forbids commercial use; MiniMax Music 3 asks that machine origin be disclosed. All need a graphics processor. | Associated Press, 26 February 2026 (wbur.org); edm.com, 14 April 2026; musicbusinessworldwide.com (Suno v6); creativeainews.com (open music models, 2026); heise.de (YuE) |
| Does a free source of what people listen to still answer? | ListenBrainz: its popularity questions answer 401 without a token since some time before 7 December 2026 (asked live). A free account gives a token. | asked live, 7 December 2026 |

Next watch: January 2027. Add a question whenever a plan starts to lean on somebody else's rules.
