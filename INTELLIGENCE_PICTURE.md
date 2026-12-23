# The intelligence picture: what else can be known about a dance, and where it is

**Written 30 November 2026. A plan. Nothing here is built unless its row says "have". Read `LEDGER.md` first; this file is its open item 14.** On 17 December the owner asked for the same again, in other words; the plan was read against what had been built since, its first step was built, and the last section, "The method, studied", was added (`LEDGER.md`, open item 50).

## The owner's question (30 November 2026, translated from Hebrew)

"It may be that our thinking, that we have enough information to make a profile active, is not right, and we need more. Which further elements can lift our understanding of a dance style? Perhaps a library built from reels on TikTok, Instagram and YouTube, and many ends joined into one source of knowledge. That is one example; there are surely dozens of techniques for taking chips of information and joining them into the profile. The platform has to give a solution so complete that nobody in the world thinks 'I could do that too, it is easy'. What we defined as an active profile is the surface, the beginning. Perhaps everything sitting on an ordered profile is one element, and there should be another department inside the profile, not all of it shown to people outside: chips of information, particles, ideas, in every language, from every kind of research and connection. We need an intelligence picture of very many profiles, starting with every possible language but going far beyond, down to things that do not exist in video channels at all: where they are, how we reach them, and how to do all of it free."

## The idea: a profile has two floors

- **The page** is what a visitor reads. The starting line (AR-1 until 22 December 2026, AR-2 since: the writer's steps count only where the sources describe the footwork, and the studied video is a lesson; `pipeline/readiness.py`) asks fifteen things of it: published, story, living or historical, steps with counts, posture, arms, formation, signature moves, rhythm, sound, a lesson plan, mistakes, a checked hero video, a studied video, a licensed picture.
- **The dossier** is everything known about the dance, kept whether or not the page shows it: one chip per fact, each with what it says, where it came from, in which language, on what date, under what licence, and how it was checked. The page is written from the best-supported chips. The mentor (BDF) reads the whole dossier: a mentor in conversation needs ten times what a page shows.
- The chips of today exist but lie apart: `research_results/`, `pedagogy/videos/`, `pedagogy/performances/`, `tutorial_results.json`, `native_names.json`, `picture_finds.json`, `footage_checks.json`, the identity, restriction and tradition readings. Nothing counts them per dance.
- **The measure changes with it.** Not "does the page have the item" but "how many independent kinds of evidence stand behind this dance", the way the mentor's DNA already counts kinds of evidence behind a practice.

## What the fifteen items do not ask

The dance's names in other languages. Who its masters are and which recordings to watch. What carries over from a dance the learner already knows. The images and cues its teachers use. What its learners struggle with. Its music as data (tempo range, meter, pattern). Its movement as a signature that can be compared with other dances. Its etiquette. Where it is danced now. The body: who can dance it, how it is adapted, what it strains. A dated primary source. Dress and props as fields.

## The families of chips

State: **have** (in the machine), **next** (free, reachable, proposed first), **later**, **closed** (the owner of the data does not allow it).

| # | Family | What it gives | Where it is, free | State |
|---|---|---|---|---|
| 1 | Names in every language | search words, and recognition of a lesson's title in any language | the labels and other names of the dance's **own Wikidata item** (one request, hundreds of languages); Wikipedia titles | have in part (`native_names.json`, from the article's links; 122 addresses lead to a wider article). **next:** from the item itself |
| 2 | The words of lessons | counts as spoken, cues, "a common mistake is", in the teacher's language, for the whole lesson | the captions of the videos already found (yt-dlp, no download of the video; to be tried from the Actions runner) | **next**. The study watches the first ten minutes of a video; the words cover all of it for few tokens |
| 3 | Short clips | the dance as people do it now; one move a clip; many bodies and places | YouTube Shorts: the same free search, and the study can watch them (the lesson rule asks two minutes at least, so they are left out today) | **next** |
| 3b | TikTok, Instagram at scale | the same | TikTok's research tools are for non-profit researchers in the US, Europe, Canada and Brazil. Instagram's hashtag search needs a business account, app review and business verification, 30 hashtags a week, for brand and campaign uses | **closed**. No scraping against a platform's terms. A clip a source names can be shown by its public embed |
| 4 | Other platforms, other languages | Chinese, Japanese, Russian, Korean teaching lives elsewhere | Bilibili, Niconico, VK, Rutube, Naver, Dailymotion, Vimeo, the Internet Archive, Wikimedia Commons | later: titles and captions; the study can watch only YouTube addresses |
| 5 | Dance descriptions on paper | steps with counts for dances no video teaches | folk dance camp syllabi (Stockton: every dance taught since 1948, all years open), federations' dance descriptions, the Scottish, contra and English country dance databases; old manuals (Library of Congress: over 200, about 1490 to 1920, with 75 clips) | **next**: 421 dances lack counted steps. The machine writes its own note with the source's address; it does not copy the text |
| 6 | Heritage registers | official descriptions, communities, living status | UNESCO's lists; national inventories (France, Switzerland, Finland, Indonesia, Korea, Peru and others) | later; each has its own licence |
| 7 | Research beyond medicine | ethnochoreology, dance history, theses | OpenAlex, CORE, DOAJ, open thesis catalogues | have Europe PMC only; **next**. *17 December: four indexes are asked one question a dance and their abstracts read as witnesses (`pipeline/witness.py`); see "The method, studied"* |
| 8 | Music as data | meter, tempo range, rhythm pattern, instruments | Wikidata, MusicBrainz, The Session (tune types), federations' tempo tables | later |
| 9 | A movement signature | the same 25 questions for every dance (what leads, level, energy, hold, footwork kind, set or improvised), so dances can be compared | the performance study that already runs, two readers | **next**; after Lomax's choreometrics |
| 10 | Masters and landmark recordings | whom to watch and what to notice | Wikidata (dancers by genre), federations' and festivals' own channels and lists of champions | **next**: the practice `watch_the_masters` needs it |
| 11 | Bridges between dances | "you dance X: this part of Y will feel familiar" | shared rhythm, steps and family; Wikidata relations; the signatures of row 9 | later |
| 12 | The image bank | the images and cues teachers use for each move, with teacher and timestamp | rows 2 and the lesson study | **next**: the movement directors' craft, dance by dance |
| 13 | What learners struggle with | per dance, in learners' words | the comments under its lessons (have, pooled for the mentor; per dance: next), row 2 | have in part |
| 14 | Pictures and objects | dress, instruments, old pictures, with an open licence | museums' open collections (The Met, Smithsonian, Europeana, Library of Congress, New York Public Library) | **next**: 186 dances lack a picture |
| 15 | Where it lives now | festivals, schools, interest by country | Wikidata events, federations' calendars, OpenStreetMap (`dance:style`), Wikipedia page views by language | later |
| 16 | The body | strain and injuries by style, intensity, seated and wheelchair forms | open papers, the Compendium of Physical Activities, Para Dance Sport rules | later |
| 17 | Time | first mentions, the name's rise and fall | old newspapers (Chronicling America, Trove, Europeana, Gallica), Google Books Ngram | later |
| 19 | The conditions that shaped the movement | why the dance is danced as it is: the room and the crowd, the floor, the shoes and the dress, who was allowed to dance with whom and when | the research the writer already reads, heritage registers, old manuals and newspapers (rows 5, 6, 17); as fields with their sources, not as prose | **next**, with the dossier: it is the answer to a learner's "why do they do that?" (the owner's article of 30 November: a band that began in tiny venues and in suits moves little) |
| 18 | Motion data | the movement as numbers, for a mentor that sees | AIST++ (ten street genres, 1,408 sequences; its videos have their own terms of use) and other capture sets | later, with the VR and AR mentor |

Checked on the web on 30 November 2026: rows 3b, 5 (Stockton, Library of Congress) and 18. The other rows are written from general knowledge of the sources: each is checked at its first real request, and its licence is read before a chip is kept.

## Rules for every chip

1. A chip names its source, language, date and licence, and how it was checked. A chip without a source is not kept.
2. What a search by name brings is read before it counts (names collide: videos, pictures and Wikipedia addresses all showed it on 30 November).
3. Anything a model judges is judged by two readers, or looked at as well as read.
4. A source's text is not copied: the machine writes its own note and gives the address.
5. No scraping against a platform's terms, no paid service, no sign-in.
6. The dossier is not secret (the repository is open); it is simply more than the page shows.
7. A chip credits the person whose work it is: the teacher of a lesson, the movement director of a talk, the photographer, the writer of a description. The mentor learns from named people, and says so.

## The order proposed

1. **Count what we have**: a dossier index per dance and its number of kinds of evidence. No new source; it shows where every dance is thin. *Built on 17 December, seventeen days after it was put first (`pipeline/dossier.py`, `public/catalog/dossier.json`).*
2. **Names from the dance's own Wikidata item**, then searches in every language it has a name in, for the dances still without a lesson.
3. **The words of lessons**: try captions from the runner on ten lessons; if they come, read mistakes, counts and cues from every studied lesson.
4. **Dance descriptions on paper**: match the open syllabi to the dances that lack counted steps.
5. **Shorts** as a library of single moves.

Then rows 9, 10, 12 and 14.

## The package (the owner's next message, the same day, translated)

"We began with the basic, more human things: a picture, a carefully chosen film, the values of the dance that matter most. Now we have to get into the thick of it: how every profile becomes a very significant package that can be put, with complete confidence, in front of a client who goes and learns a dance from it. That includes the most advanced teaching in the world and the best access to verified information. The verified information will probably come from sources that are not well defined: particles of information that have to be handled and worked into one. I ask you to understand what this means."

### What it means (the reading proposed to him)

**A package has three parts, and the third is what makes it a package.**
1. *The dance*: what to learn (steps with counts, rhythm, posture, moves, why it is danced so, whom to watch).
2. *The teaching*: how to teach it to this person. The path in order; for each moment the cue in several kinds (plain words, an image, a count or a sound, a demonstration); what learners find hard there and what helps; how to check oneself; adaptations; bridges from what the learner already knows. The mentor's general DNA exists (`BDF_TEACHING_SYSTEM.md`); this part, dance by dance, is thin today (a lesson plan and common mistakes).
3. *The proof*: behind every statement of 1 and 2, the particles it stands on and its grade.

**From a particle to verified knowledge: six steps, each written down.** Collected (source, language, date, licence). Read (is it about this dance? names collide). Attached to one statement ("the basic step is three steps and a tap, counted 1, 2, 3, tap"). Compared with the other particles on that statement (agree, differ, silent). Graded. Joined into the statement, with a disagreement kept and shown, never averaged away. A particle is read again when its source changes or after a set time.

**The grade of a statement** (the way intelligence work grades a report: how reliable the source, how well confirmed the content):

| Grade | What stands behind the statement |
|---|---|
| 0 | a model wrote it from general knowledge, no source: not shown |
| 1 | one source says it |
| 2 | two independent sources of the same kind agree (two lessons by different teachers) |
| 3 | sources of different kinds agree (a lesson, a written description, a research paper or a register) |
| 4 | a named person who dances it has confirmed it |
| 5 | learners have learned from it (the mentor's own sessions, when there are any) |

Independent means not copied from each other: two videos of one teacher are one source, and a page that repeats an encyclopedia is that encyclopedia.

**The confidence line (a draft).** A package can be put before a learner when every statement a learner acts on (steps and counts, rhythm, the path, what to avoid) stands at grade 3, none of them carries an open disagreement, and the dance is not restricted. The machine can reach grade 3 alone: it can show that sources agree. Whether they are right is grade 4, and that needs a person who dances it; "complete confidence" honestly means grade 4 on at least a sample. Grade 5 comes only when the mentor teaches people. The starting line of today (AR-1) asks that each item exists and was read; it does not ask how well each is confirmed, and none of the 45 profiles on it has been measured against this line.

**How to find out what a package costs: five dances built to the end.** One with many video lessons, one folk dance with written descriptions, one historical dance known from manuals, one street style, one barely documented. Each package is built completely, by hand where the machine cannot yet do it; every particle and grade is written down; the work is counted. What the five show is then built into the machine. This comes before step 1 of "The order proposed" or together with it: the five say what to count.

## The package grows: the music and the world (owner, 1 December 2026)

His words are in `PRODUCT_VISION.md`, "Owner update — 1 December 2026". The reading:

**A package has five parts.** To the dance, the teaching and the proof are added:

4. *The music*: what it is as data (pulse, meter, tempo range, the pattern of each instrument, form), the recordings that matter with their sources, where each can be heard, and a practice track made for the lesson. `MUSIC_STRATEGY.md`, the section of 1 December, holds the rights, the doors and the order of work.
5. *The world*: what a traveller would meet. The table below.

The proof covers all five: a recording, a garment, a word and how it is said are statements with particles and grades, like a step.

| The world: a chip | What the mentor does with it | Where it is, free (a lead until read; each item's licence is read) | State on 1 December |
|---|---|---|---|
| The place: the region, and the kind of space it is danced in (a square, a yard, a hall, a street corner, a club) | Changes the set; says where we are | The research record; the dance's article in its own language; Wikidata coordinates; real 360° photographs under free licences (Wikimedia Commons); free photographs of surroundings (Poly Haven) | A paragraph per dance (`costume_and_setting`, 1,334 dances), the writer's text; no place as data |
| The occasion: when, why, who with whom | Tells it; chooses the mood | The record (`occasions_and_meaning`); registers | A paragraph per dance |
| The dress: each garment by its own name, who wears it, what it means, what is not worn as a costume | Changes outfit; names what it wears | Museum collections with open images (The Met, the Smithsonian; Europeana per item); Wikimedia Commons; registers | The same paragraph; no garment as data, no picture of dress as such |
| The dance's own words: names of steps, the count, the calls, a greeting and a thanks, in the language the music was made in, with how they are said | Offers them; uses them if the learner says yes | The dance's article in its own language; Wiktionary; pronunciations recorded by native speakers under free licences (Wikimedia Commons, Lingua Libre) | The dance's name in other languages (crawler); no terms, no pronunciation |
| The sound of the place | Sets the scene before the music | Field recordings under free licences (Freesound, per item) | Nothing |
| The people and the manners: how one asks for a dance, what is polite, what is not done | Teaches it as part of the dance | Registers; teachers' lessons; ethnography | Partly, inside prose |
| Invitations: the short offers the mentor may make, and when | "Do you want to hear what this word means?" at a pause, never inside a count | Built from the chips above | Nothing |

**The lesson first: the mentor's sheet.** He asked that the world never harm the teaching, and that information be retrieved at once. So the mentor reads a package as one small core and several drawers:
- *The core* (always loaded, a few kilobytes): the path of the lesson, the counts, the cue for each moment, what goes wrong and what helps, the tempo. Nothing else.
- *The drawers* (opened when the learner says yes, or asks): the music, the world, the history, the proof. Each chip in a drawer has a spoken form of one or two sentences and a longer one.
- An invitation belongs to a pause of the lesson, and the learner's no is remembered.

The files are static and are served as they are (`public/catalog/`): one request for the core, one for a drawer.

**Is the method right? (his question; the answer given.)**
- Right for what the mentor knows and says: small statements, each with its sources and grade, one file per dance, the same for a step, a song or a garment. A mentor that speaks must not invent and must find a fact at once; the method is built for both.
- Two additions were needed and are made here: music and the world as parts of the package; the core kept apart from the drawers.
- What the method does not produce: the avatar, the clothes and the sets as things seen in a headset, the voice, the motion. Those are production. The research gives each an exact brief with licensed references, and says what may not be made (a ceremonial dress is not a costume). The tools for making them are chosen when the pilot's packages exist; nothing is decided or spent now.
- What a machine cannot give: that a track sounds right, that a garment is right, that a word is said so. A person who knows confirms it (grade 4). For music the owner's ear is the first.

## A deeper line (a draft for the owner to steer)

AR-1 stays the starting line; the confidence line above is about how well a statement is confirmed, this one about how much is known. A second line could ask of a profile, beyond the fifteen items: its own name in at least three languages; the music as data from two sources; a movement signature two readers agree on; two masters with a recording each; two bridges to other dances; three images from its teachers; what its learners find hard and what helps; one written description of its steps or one primary source. It should be set after step 1 shows what the dances already have.

## The method, studied (17 December 2026)

**The owner, that day, 16:50** (in full in `PRODUCT_VISION.md`). The crumbs are "pictures, texts, different languages, influencers who talk about all kinds of dances", joined "from all the edges of the material online, from the level of chips of information" into a full picture, "which also has a way to make sure that everything in it is accurate, by getting the information again from additional sources or in other ways. But this research, to understand how this is done, gives the impression of being critical, because the chips of information will become more and more critical."

This section is what one session read and measured that day about how the joining is done. Each work is named so that it can be read again; none was read past what its own summary says.

### What the field knows

1. **A source is weighed by how often it proves right.** The field that joins what many sources say about one thing does not count votes. It estimates how reliable each source is from how its statements fare, and how true each statement is from the reliability of those who make it, the two together (Li and others, "A survey on truth discovery", 2015).
2. **Sources that copy are one source, and copying shows in shared mistakes.** The same survey: sources that make many of the same mistakes are unlikely to be independent, and this stops working when they copy a good source, because then they share only what is true (the method is of Dong, Berti-Equille and Srivastava, 2009, "Integrating conflicting data: the role of source dependence"). Here it means: shared wording shows a copy, a translation hides it, and agreement among texts that all drew on one good article proves nothing.
3. **One claim that seems to come from many.** Intelligence work calls it circular reporting: information that appears to come from several independent sources and comes from one. The encyclopedia keeps its own list of cases in which a sentence written in it was repeated by a newspaper and the newspaper was then given as its source. A book or a page published after an encyclopedia article may be the article.
4. **A text is checked fact by fact.** The work on whether what a language model writes is true breaks the text into small facts, finds evidence for each and judges each against its evidence (FActScore, 2023; SAFE and VeriScore, 2024). A statement of a profile that holds three facts is three statements.
5. **The encyclopedia's languages are written apart.** Studies of its language editions find that they are not translations of one another and do not hold the same facts (Hecht and Gergle, 2010; a study of 2025 sets English beside French, Russian and Chinese sentence by sentence). So the article in the language of the dance's own place is a source of facts the English one lacks. Whether it is a second witness is another matter: in the twelve dances read by eye on 17 December its sentences were translations.
6. **How peoples sing and dance was once coded by one scheme, and the data is open.** The Global Jukebox was opened in 2022: 5,779 songs of 992 societies, each coded on 37 measures of style. Its coding of dance is what row 9 leans on; whether the dance codings themselves are public was not read.

### What was measured here

- **The texts gathered for a dance are mostly one text cut several ways.** Three runs of the second witness on twelve dances, each read by eye (`LEDGER.md`, open item 49): of 75 statements one was held by a second source of another kind in its own words.
- **Half the library is known in one way.** Counted for the first time (`public/catalog/dossier.json`, the working copy of 17 December): of 1,258 published dances 628 are known by words alone, 536 of them from texts of one family; 353 by two kinds of source, 199 by three, 71 by four, 7 by five.
- **What lies side by side is compared by nothing.** Two kinds of source or more speak of the same subject of a dance 2,651 times (the written steps and a teacher's for 537 dances, the written occasion and a film's for 323, dress 266, formation 264, instruments 258). Something compares them 43 times; with the counts of two teachers, witnesses are set side by side on 176 subjects and hold on 133.
- **A comparison by fixed words is not a comparison.** For 236 dances the written formation and the film's observation each name a kind of formation (a circle, a line, couples, a solo, a set, a procession). They named a common one for 82 of 100. When each profile was set beside another dance's film, 55 of 100. For instruments, 59 of 100 against 23. One such agreement says little about one dance.
- **A film's reader had been told what the profile says.** 433 of 931 films were described by a reader that had first been given the profile's own summary and how it is danced (`VULNERABILITIES.md`, J33).

### Rules added to "Rules for every chip"

8. A second witness is a source of another kind **that had not read the first**. A copy (shared wording), a translation (the same encyclopedia in another language) and a reader that was told what the first says are not second witnesses. Each is written down as what it is and counted on its own.
9. A statement is one fact with its sentence. What holds two facts is two statements. *Not done: the profiles' statements are compound, and the second witness judges them whole and writes "part".*
10. What can be seen, heard or measured is made sure of that way and not by one more text: the count by teachers, the tempo by a measure, formation and dress by a film, the steps by a lesson.
11. A join is a reader's work, slot by slot, and among its pairs is one that should not agree: another dance's film, a year moved. A count of shared words is not a join.
12. A source keeps a record: how often another kind held what it said, and how often another kind said otherwise. *Not built.*
13. The word of a person of the culture is a kind of its own (grade 4 above). The owner, 17 December: "in the future we will ask our community, people who represent cultures, to help us represent their culture in the most respectful way." Nobody is asked now, and nothing in the files can yet receive such a word.

### The indexes of scholarship (row 7), as asked from 17 December

| Index | What it holds | A key | Tried by hand that day |
|---|---|---|---|
| OpenAlex | the largest open index: works of every field, with abstracts | needed since February 2026 for any real use; free, from a person's account. The owner said yes at 16:50; the account is his to open | 157 works for a Greek dance, among them a study of how it is counted; 46 for a Mongolian dance. From the night's machines, without a key: refused (HTTP 429), twice |
| The directory of open-access journals (DOAJ) | articles of open journals, many small and regional, in the language of the place | none | five articles on one dance of Sumatra, with abstracts in Indonesian and English; none for the Greek dance. Run 134: answered for 12 dances of 12, 19 works read |
| The open archive of French research (HAL) | theses, articles and chapters; ethnology | none | not tried by hand: the session's reader is declined there. Run 134: answered for 12 dances of 12, 18 works read |
| The index of research on education (ERIC) | what was written on teaching, in English | none | one paper for a Cajun dance, of 1993. Run 134: answered for 12 dances of 12, 8 works read |

The index of every publisher's records (Crossref) was tried and left out: asked for a dance by name it returned works by authors of that name. Each index is asked one question a dance; a work is kept when its title and abstract name the dance and speak of dancing; only the abstract is read.

### The first run with three indexes (atlas_daily 134, the same day)

All three indexes that ask for no key answered the night's machines. For twelve dances 45 works were read against, and not one of their sentences stated a statement of a profile. The ten works one index holds on one famous dance are about what is done with it: a programme of the dance for older people, a sensor that detects its steps, teacher training. None says where it began. Looking a dance up by its name brings works that use the dance, not works that describe it. They are crumbs of other rows of this plan (16, the body; 13, what learners struggle with; 18, motion data), and the reader of that day throws them away: it asks a source only whether it states what the profile already states.

### The order now

1. **The reader of crumbs** (the list, X1.6): every source read for what it says, each thing said kept as one fact with its sentence and placed under a subject, the same fact joined across sources of different kinds. First after run 134: the second witness of today checks what a profile already states and takes nothing new from a source.
2. **The join by a reader** (X1.9): the written word beside a film read by the name alone, and beside a lesson, slot by slot, with another dance's film among the pairs. The work list is in `dossier.json`: 2,608 subjects.
3. **The reader of a lesson is not told either**, and the reader that knows a name is tested with a film shown under another dance's name (X1.8).
4. **Kinds of source never asked**: old encyclopedias and books already transcribed; digitised newspapers; the national inventories of heritage; museums' objects; films in which a person talks about a dance without teaching it; the words of whole lessons.
5. **A source's record** (rule 12 above), and the grade of every statement in the dance's own file and in the mentor's small file (the list, X7).

## Questions, or another way (21 December 2026)

**The owner, that day, 12:01** (in full in `PRODUCT_VISION.md`). The goal is "the most comprehensive knowledge in the world about every dance style of which information exists on the internet". "Does the way to it pass through very specific questions", "a checklist of 1,000 questions, or 200, or 5: that has to be defined at the operative level"; "will your method develop if you have to answer questions, or is there another way"; learn "how the people who build a picture from chips of information on the internet do it", and find what is closest to Dance Atlas, where the chips are mostly videos people put up of themselves dancing.

This section is what one session read that day. Each work is named so that it can be read again; none was read past its summary or the page found, and one could not be read at all (said where it stands).

### What those who do it do

1. **Collection is driven by questions, in layers.** Intelligence work calls the few questions that matter most priority requirements; each is broken into indicators and specific requirements, and each specific question is given to whoever can collect its answer (US Army, "Priority intelligence requirement management in divisions and corps", 2025; the United Nations' peacekeeping-intelligence lessons, 2026, which set no number for such questions). The plan of collection is kept current all the time. An old field manual: knowing where, when and what to look for is what tells what to look with.
2. **A knowledge base is defined by the questions it has to answer.** Those who build ontologies call them competency questions: its requirements, written as questions in plain language, used to set its scope and to test it afterwards (Grüninger and Fox, 1995; a survey by Monfardini and others, 2023).
3. **A fixed list is precise and loses what it did not ask; open reading finds it and is loose.** A survey of how language models build knowledge graphs (2025) sets the two ways side by side: with a schema, for structure and consistency; without one, for discovery; and a middle way that reads openly first, defines what it found and then makes it alike across the base. A study of schemas written by models (2026) found where the fixed way loses: the relations the schema had no place for.
4. **A reader that never stops begins from a list, and a belief once in can keep the truth out.** The never-ending language learner (Carnegie Mellon) ran from 2010, reading the web every day and learning each day to read better than the day before. It began from an ontology given to it; of some fifty million candidate beliefs it promoted a few million. A study of it says it shut out what disagreed with what it already held, so a wrong belief could keep a right one out. *Here the profile is written first, and every witness is asked whether it says what the profile says.*
5. **A living picture is a question, a search repeated on a clock, and a date on what is shown.** A living systematic review is updated as new evidence comes, by frequent searches, often monthly, with the methods of any review and a table of what is new (Elliott and others, 2017; Cochrane's guidance, 2019). It is kept living only while the question matters, the evidence is uncertain and new evidence is likely.
6. **A writer of an encyclopedia page asks before it writes.** STORM (Stanford, 2024) takes the points of view on a subject from pages on like subjects, lets each put questions to sources, and only then outlines. Its makers name two dangers: the bias of the sources passes into the page, and facts that have nothing to do with each other get joined.
7. **Completeness is measured against one's peers.** A tool of Wikidata shows how complete an item is beside items like it, and lists the properties most of them have and it lacks (Recoin, 2018).

### What is closest to Dance Atlas

- **In its subject and its method: Lomax's choreometrics.** Films of dance from peoples all over the world, each coded on one sheet of rating scales taken from Laban's analysis, dozens of qualities of movement for a film (the Library of Congress, 2014; "Alan Lomax and the temple of movement", 2016); 2,128 coded analyses (Moving Image Archive News). It does not write down steps so that a dance could be danced again, and it was never tested for agreement beyond its two own coders. **Its codings are still not public as data** (the question left open here on 17 December): the Global Jukebox said in 2022 that they "will be published in the future", and its nine public datasets, in a copy of the page stored on 16 December 2026, hold none of dance. Its coding of song has 37 measures; two of its other sheets have 36 and 51.
- **In its shape: the atlas of living things that people build with their telephones.** Every observation is one chip with a picture, a day and a place. It becomes "research grade" when more than two thirds of those who name the species agree, two at the least (iNaturalist's help pages; Mesaglio and others, 2023). Some sixty million such observations have gone on to the world's index of biodiversity. *Here an observation is a clip and the species is the style; a clip keeps its place and its day (the list, X1.6.1).*
- **In its discipline with what people post: the Berkeley Protocol** (the United Nations' human rights office with Berkeley, 2020), the first worldwide standard for using what is posted on social media as evidence: six phases, among them collection, preservation and verification.
- **In its material: the makers of dance video sets.** The largest found (CIPE-Dance, June 2026) cut some 300,000 clips of more than thirty genres from the videos of about 500 creators on Douyin or TikTok and had one vision model describe every clip on five fixed aspects: which parts of the body move and how, the genre and its vocabulary, the expression, the camera, the look. Nothing checks a description: no person, no second source. The work on recognising a style from the body estimates the pose from the video and counts kinds of movement by part of the body (154 kinds of 16 parts in one study of 2021; Laban's measures in studies of 2025), on ten genres or so.
- **In its measure of knowledge: a set of questions.** NRITYAM (June 2026): 9,260 questions and answers on the world's dance traditions in twelve languages, written and checked with dance artists of each place. *Not read in full that day: the session's reader was limited at the paper's site. Its samples are public.*

Nobody was found who joins the halves: the clips people post, coded on one sheet, cross-referenced with texts and lessons, graded, and kept living, for every style.

### What it answers

1. **Questions, and beside them one open question.** A list every dance goes through is what lets 1,434 pictures be compared, shows what is missing in each, and tells the night what to look for. What the list did not ask is taken by one open question put to every source; what recurs there is proposed as a question.
2. **Tens, not thousands.** The sheets that went round the world had 36 to 51 measures. The first list here has 46 (`pipeline_state/atlas_questions.json`): a film can answer 34 of them, a lesson 32, a text 40.
3. **A question is asked of a source, not of a dance.** One film, one lesson, one text at a time, not shown the profile. The dance's answer is what sources of different kinds give alike. Today the order is the other way: a writer answers for the dance and witnesses are looked for afterwards.
4. **Short answers that a rule can compare.** The reader of pairs compares prose with prose and has to be asked for every pair: some 110 pairs a day, and of the 40 agreements it found on its first day 30 were in words that fit any dance. A source coded once is compared with every other source by rule, and how common an answer is can be counted: that is what an agreement on it is worth.
5. **Where sources differ, both answers stand, each with its place and time.** The machine counted 13 subjects of a dance until today, in prose; a profile is one page for one name.
6. **The method grows in two ways.** The gaps give the night its work: a question no source of a dance answers names the kind of source that could. And the open question changes the list.

### What is not known

- Whether a small free model codes one source well on thirty questions at once; how often two coders agree; which questions tell one dance from another. Nothing was tried: the list was written by one session and no person who dances saw it.
- The films already studied were described in prose by a reader that was given the dance's name. Coding that prose is a second-hand reading.
- "Analyse the legs": the readers here watch a public video by its address and write what they see. The pose as numbers needs the video's frames, which the platforms' terms do not give; it waits with row 18 of the plan above.
- What people post on TikTok and Instagram stays closed to the machine (row 3b). The short clips of YouTube are open to the search the machine already uses and are not read yet (row 3).

### The order now (`LEDGER.md`, open item 54)

1. **A trial of the list on what the machine already holds for the ready dances**: each film's, each lesson's and each profile's words coded apart, by two coders; counted: how often the coders agree on a question, and how often two sources of one dance agree against two sources of different dances.
2. The questions that fail are rewritten or dropped, and the marks are set from what the trial shows.
3. The cross-reference by rule goes into the dossier and the small ready file. The reader of pairs stays for what stays prose.
4. The night looks for what is missing; short clips are coded on the list, without the dance's name.
5. The open question is read for what recurs.

## A second reader (21 December 2026)

**The owner, that day, 12:42** (in full in `PRODUCT_VISION.md`): would it help if another Claude chat tested the platforms, the aims and the chance of reaching them; and if yes, "the biggest overview and analysis it can generate".

**What was done.** A second reader was started that knew nothing of the work: its own copy of the public repository, read only, no browser, the builder's notes closed to it. Its brief (`CLEAN_READER.md` keeps the next version) sent it to the data before the machine's account of itself: six dances followed to the bottom, then the records, the code, the platforms, the aims, the idea. It worked forty minutes and wrote some 17,000 words. The full text is kept in the owner's project and not here, because it draws once on a private fact. What it named was then counted again by a session in the files, finding by finding; this section holds what was counted.

**Its verdict, in its words.** "Dance Atlas today is Wikipedia's dance articles restated by a small free model", "plus the first eight minutes of one to three YouTube lessons for 552 dances, wrapped in a measuring apparatus that is growing faster than the knowledge." "It is honestly built and honestly labelled", and "naming has taken the place of deciding."

**Counted again by the session**

| What the reader said | The session's own count |
|---|---|
| 9,167 of 9,589 statements cite Wikipedia; 1,175 of 1,434 profiles cite nothing else | the same |
| 206 profiles list steps while their movement block says the footwork is not described | 203 by the session's test, 24 of them ready |
| of the ready: 8 with no lesson; a lesson holds 3 steps of 53 characters at the median | the same; 8 ready dances say of their own steps "not described" (the reader: 11) |
| 14 dances withheld under one entry and taught under a twin | 14 groups of one name |
| of the entries filed under "ritual and sacred": 258 withheld, 98 being built, 11 ready | the same |
| two public files disagree about withholding for 349 dances, 76 of them ready at the door | the same |
| 167 groups of entries of one name | the same, 176 entries too many |
| YouTube searched with an outside downloader in three places, installed by two workflows | the same; closed that day |
| 940 learners' comments word for word in 205 public files | the same |
| the owner's address in one public file, and on the changes made through his browser | one file; 312 of 431 changes in the session's copy |
| "15 trials of dance" in the ledger; the paper says 5, with 107 people | the paper read again: 5 and 107 |
| some 1,880 files of film scripts rewritten every night | 1,882 in the night of 20 December |

**Not counted again:** what it read of the world outside (how general models fare on expert questions about dance; where glasses stand; the principles of heritage work); its two examples of a short article stretched into a full profile; the rate at which the history grows (it measured about 7 MB a night on a shallow copy; the ledger says 3). Its chances for each aim are its judgement, and it says so.

**What it says of the aims** (its judgement). The goal as worded, on free tiers and with no people: unlikely. In a form that can be shown ("for these fifty dances the atlas answers expert questions better than any general model and better than the encyclopedia"): about even, if the method changes. The best teacher of any dance, on glasses: far. "A talking friend that knows a great deal about dances, gets a person off the sofa for two minutes of a first step, plays the right clip of a real teacher": reachable now, for the twenty to fifty best-filmed dances. A product that holds people as a feed does and cannot harm: no. "A dance friend built to be needed less over time": perhaps.

**What it says of the idea**

1. *Three knowings.* Knowing about a dance lives in words, and a machine can hold more of it than any dancer. Knowing how lives in a body and passes in presence. Knowing with is belonging, and is a community's. The honest voice of BDF follows from it: "a well-read friend who has never danced, who knows who has, and says so."
2. *Provenance, not certainty.* Online, the knowledge of a small dance is usually a tree with one root: ten pages that agree are one witness heard ten times, and two models of one maker are one mind. Cross-reference catches slips (it caught a tempo four times too slow). The ground of trust is who first said a thing and in what capacity, and kinds of evidence that are independent by nature: a film shows, a measure measures, a community declares. "The word to keep is 'grade, with its ground'."
3. *A taking.* What makes an atlas a taking: teaching what was not offered for teaching; deciding for a people what of theirs is sacred; inventing in a people's name; offering no door through which anyone can object. Its way to keep "nobody is approached" and open that door: nobody is approached, but anybody may approach, by one line on every page.
4. *No ability to harm* cannot be a property of anything that speaks with people. It can be a discipline, defined by what the thing lacks: no open-ended companionship, no memory of what is intimate, no initiative outside a visit, no endless next, no score of the person, no pretending, nobody paid by the minute. And there are two kinds of wanting to return: the pull of a practice, which ends by itself and which the person endorses afterwards, and the pull of a feed. "A product can be the first kind and harmless. It cannot be the second kind and harmless." The feed asked for on 19 December is the second kind.
5. *Medicine.* The evidence is for dancing among people. If much of the active ingredient is other people, BDF is "not the medicine. It is the invitation to it", and counts as its failure a person who dances only with it for a year.
6. *A teacher* is made by the loop with a learner, and "the loop has not been closed once". A library is the right food for a guide.
7. *The arrangement.* The one who pays cannot check, so the one who builds becomes its own witness, and honesty turns into volume; every worry becomes a rule and a stage; the builder says hard things about the parts and not about the whole.

**Its ideas** (the order of work drawn from them is open item 55 of the ledger): the first conversation, with the owner as the learner; his own measure, on a dance he knows first-hand; the session as the scholar and the night as the courier, ten dances to the bottom; provenance through the encyclopedia's own footnotes (tried once: the most particular fact of one profile carries no reference at all); the unlocked door, and a ruling that belongs to a context; what BDF never does written as an examination, and a visit that ends; an examination set by outsiders; movement measured on films free to reuse; the invitation, not the profile, as the unit; BDF says how it knows; a map that shows its blank spaces; one in, one out; the clean reader every month.

**What the same question showed at the window.** The session opened the site as a visitor, which the reader could not: a dance's page fell 7 times in 28 (J47). So each of the day's two tests found, within the hour, a fault that had stood unseen: the reader in the library, the session at the window.

**Where the brief was blind** (the reader's own last part). It called the code "standard library only" while the night installed a downloader. Its map left out the two platforms the knowledge comes from, Wikipedia and YouTube. It handed over the owner's limits as fixed walls, and three of the deepest findings press on those walls. And the owner's words reached the reader already translated and shortened by the builder. The next version of the brief gives no map.

## Seeing the movement (21 December 2026, afternoon)

**The owner, that day, 14:26** (in full in `PRODUCT_VISION.md`): "make sure videos are learned deeply"; "most of the dancing insight is from analyzing movement or mimicking"; "can this be now happening? or just save dif videos based on te crowd wisdom analysis"; and the same of music: its rights, and the best of it found.

This section is what one session read that afternoon. Each work is named so that it can be read again; the papers were read as the summaries a search returned and no further, and the two pages of rules through a reader's summary of a stored copy.

### What the machine did until that day

A lesson's reader was shown the first eight minutes of a film, one frame a second, at low detail, and wrote a name and a line for each step: 2,847 steps for 1,007 lessons. A film of a performance was read once, five minutes of it, in general words. Nothing measured a movement, and nobody compared a reading with the screen (`VULNERABILITIES.md`, J49).

### What the model service allows (its page on films, a copy stored on 2 November 2026)

- A film is sampled at one frame a second unless more is asked for; a caller may ask for more frames a second, and for a part of the film by its seconds. The page says the default "may miss details in videos with rapid motion".
- A frame is 66 tokens at low detail and 258 otherwise; sound is 32 tokens a second. So twenty-four seconds at eight frames a second in full detail is some fifty thousand tokens: a short window, not a lesson.
- A public film of the video service may be handed over by its address: in preview, free, and on the free tier up to eight hours of film a day.
- Some models, the machine's first free one among them, may be told to go through a long film by themselves, choosing where to look closely. Asking for more frames and for a part of the film works only without that.

### What research says such a reader can do

- Readers of this kind "perform poorly in understanding fine-grained motions" (MotionBench, 2025).
- Set to judge movement, they agree with experts on coarse things and break down on which part of the body does what: agreement 0.70 against 0.10 (NextMotionQA, June 2026).

So more frames may help and may not: the trial of close watching measures it on our own lessons before anything is built on it.

### What numbers can be had

- From one camera, the body's joints are found to within centimetres; the faults are jitter, feet that slide and movement no body makes (a paper of CVPR 2026 on natural motion from one camera).
- The feet are the weak part: such readers "often fail to capture fine-grained articulations, especially in the feet" (FootMR, 3DV 2026). One work of May 2026 is on dance alone (DanceHMR).
- The newest run as the film plays, on a strong graphics card (TokCap, December 2026: 52 frames a second). An older, lighter open reader of joints runs on any machine and in a browser; that is the one the free machine can carry.

### What the rules allow (the video service's developer policies, a copy stored on 20 December 2026)

No copy of a film is kept and its sound is not separated from its picture. Data taken through the interface is kept thirty days, then refreshed or deleted, and no new figure is made from it: a score built on likes or views is the page's own example. Nothing is taken by any way but the interface (`VULNERABILITIES.md`, J50).

### What follows

1. **Words from the service's films, numbers from free films.** The films people learn from stay where they are: the service's own model watches them, and BDF can show them in the service's own player at the right second. A movement can be measured only on a film that may be copied: 434 in the library carry an open licence on the open media archive.
2. **A measure answers the list of questions.** Steps a minute, the rise and fall, the travel, where the arms are, how far the knees bend: these are answers to the body's questions of `pipeline_state/atlas_questions.json`, given by a coder that reads no words.
3. **Mimicking, in the product, is the learner's own body.** The reader of joints that runs on the free machine also runs on a learner's device, sees nobody but the learner, and sends nothing away. What it needs beside it is the count of the step, which is what (1) and (2) are for.
4. **The best lessons are chosen by what is in them,** not by a score made from learners' words.

### Music, the same afternoon

The doors of 1 December stand (`MUSIC_STRATEGY.md`). What changed outside, as a review of December 2026 puts it: "The model race turned into a rights race". Makers that say they trained on licensed music now sell songs with the right to use them in trade; two of the large record companies are still in court with the best-known maker; and an open model under a free licence, which the strategy named as the first candidate, has grown (its makers' card says it learned from licensed, free and machine-made music and that what it makes may be used in trade; nobody outside can check the card). None of this opens the door to the real recordings as a soundtrack: that is still a licence, and money.

### The second trial (22 December 2026): the readers hear, they do not see the feet

The first trial (five windows) said close watching might read a step the teacher does not say. Thirty windows say it does not. Two free readers, each asked for the dancer's foot and for the side of the picture the foot is on, at one frame a second and at eight: they name the same foot on 68 of 97 counts far and 56 of 106 close; at eight frames nearly every count on which they differ is mirrored, so they agree that the foot changes and not on which foot. They agree less on the side of the picture (44 of 97, 36 of 106) than on the foot, and a reader's own three answers (foot, picture side, facing) fit each other on under half the counts. Where a teacher says a foot aloud they agree on 17 of 19 counts.

What follows for the library. (1) A lesson is read for its teacher's words, for the whole lesson: the counts as spoken and the feet as spoken are what this machine can take from a film today. (2) A step that is shown and not said is not known to the library, and its file should say "shown, not read" and not carry a guess. (3) Which foot moves, taken from the picture, is a matter of joints and numbers: a reader of joints on films under an open licence. Research read on 21 December puts such readers at centimetres for the body's large joints and weaker at the feet; none has been run here. (4) The measure of this trial was agreement between two readers, which a shared habit can raise ("start with the left"): 70 in 100 far is not 70 in 100 right. Nobody has set a reading beside the film.

## The map of places (19 December 2026)

The owner, that day: "absolute control that you command all the available sources that have information in them, and that you know how to take the information out of all these sources".

The table of families above was written on 30 November from general knowledge, and nothing measured it. It is now kept as data, place by place: `pipeline_state/places.json` (by hand), counted every night by `pipeline/places.py` into `public/catalog/places.json`. A place has one of five states: the night reads it; it is free to read and not read; it waits for a step of the owner's; it is closed, with why; it was never asked. For a place that is read, the map says what is taken: what the place says, or only a check against a profile, a look, a measure.

**Counted on the day it was written:** 75 places in 15 kinds. The night reads 19. From 10 of them what the place says is taken; 4 (the three indexes of scholarship and the digitised books) are read only for whether they state what a profile already states; 5 are looked at or measured. 17 are free to read and not read; 13 were never asked; 6 wait for a free account or key; 20 are closed. 54 of the 75 states were written from general knowledge and checked against nothing.

**The road in four links**, written by the same stage every night and put at the top of the page every session reads: the places; the taking; the one body (from `dossier.json`); to the agent (the small ready files, whether they carry a grade, whether any agent was given the door).

**What this changes in the order.** The reader of crumbs stays first: it is the second link, and the map shows it from the other side (nothing of what scholarship and books say is taken). After it, the open places are wired in one by one, those that answered the night's machines first. A place that a mind from outside names (`pipeline/outside.py`) is a candidate until a session has looked at the place itself.

**The first asking** (atlas_daily 137, 19 December). Of the ten open places that have an address, five answered the night's machine: old encyclopedias and reference books already transcribed (Wikisource), the Library of Congress's dance instruction manuals of 1490 to 1920, a museum of performance's open catalogue, a database of traditional tunes by type of dance, and the index of publishers' records. Five did not: two refused a machine in a data centre, one said too many requests, one said its address is gone, one did not answer in 25 seconds. The manuals come first among them: steps written down in words, free of rights, for dances no lesson was filmed of.

## What a mind from outside added to the method (19 December 2026, afternoon)

Another AI read the brief (`OUTSIDE_BRIEF.md`) and answered its six questions; the owner carried it. Each thing was looked at before it was entered (`pipeline_state/outside_carried.json`). Added to "Rules for every chip":

14. **Who said it first.** A statement is traced to the earliest source that can be named. Sources that only repeat it are one witness with it (the list, X1.5.1).
15. **A fact keeps its place.** Where, when, among whom and of which variant of the dance it is said go with every fact. A profile is one page for one name, and the dance of one valley in 1900 is not the dance of a city's school today (X1.6.1).
16. **A fact keeps its kind.** Something seen; a reading of what was seen; a claim about the past; a convention of teaching. Each is held by a different witness (X1.6.2).
17. **One good witness is kept.** It is shown with its grade. A gate of two witnesses, used alone, takes out the dances of the peoples written about least (X1.11).
18. **A disagreement is told apart**: a mistake, a copy gone wrong, or another community's way of the same dance (X1.10).
19. **An echo is not a witness.** What this library published, found again on another site, is its own voice (X1.12).
20. **A grade is of one kind**: true of the dance; teaches well; may be taught; safe for a body (X7.1).
21. **The reader is examined first.** A hundred pairs with known answers, among them pairs that mislead and pairs where "cannot be known" is right, before a reader of pairs runs on the 2,924 that wait (X1.9.1).

**The order now** replaces the one above: the examination; the reader of pairs on what already lies side by side; the grade into the small ready file; an agent given the door in simulation. The reader of crumbs and new places follow.

## The reader of pairs (20 December 2026)

The first join made by a reader (`pipeline/pairs.py`). Until this day two kinds of source lay side by side on 3,332 subjects of a dance and nothing compared them on 3,284.

- **A pair** is one subject of one dance as two kinds of source state it: the profile's words beside one film, beside one teacher's lesson, or a lesson beside a film. Nine subjects, 3,677 pairs.
- **Four verdicts.** `same`: B states, in its own words, a specific thing A states (specific: not true of most dances). `otherwise`: on a specific point both speak of, they cannot both be right. `apart`: each is specific, of different things. `cannot`: one side is too general or too uncertain.
- **Without the name.** Every name the library holds for the dance is taken out of both texts. A reader that knows a famous dance must not answer from what it knows.
- **Two readings and a rule.** A verdict stands when two models gave it. For `same` and `otherwise` the reader copies the words of each text that carry it, and they have to stand in the texts.
- **A known pair and a control in every batch.** The known pair is from the examination: when it comes out a false yes the batch is thrown away. The control is this dance's text beside another dance's: it gives how often the reader says `same` of two texts that were never about one dance.
- **The examination first.** A hundred pairs with the answer a session gave by eye (`pipeline_state/pairs_examination.json`). The reader reads nothing of the library until it passes.

**What a hundred pairs judged by eye showed.**
- A film is one performance in one setting. Of eighty pairs drawn from the library, 39 are `same`, 27 `apart`, 14 `cannot`, and none a clear `otherwise`. Where the two differ, the film shows a class, a party or a stage and the text describes the dance at home.
- Neighbours agree. Of ten pairs made of one dance's text and a neighbouring dance's film, five are `same` by what the texts say. A second kind of source that says the same confirms the statement; it does not show that the film is of this dance and of no other.
- Some subjects carry little. On posture both sides say "upright"; on instruments a film often hears "percussion". Such a pair is `cannot`, and a reader that calls it `same` is making the mistake the examination is there to count.

**What the first reading of the library showed (21 December).** The reader called such pairs `same` all the same: 12 of the 22 in the examination, and 3 of its first 10 controls (one dance's text beside another dance's film: "upright, soft knees, weight transfers"; "stepping to the side"). A rule in the question had not been enough. From that day a `same` carries a weight, specific or general, each named in the things a film or a text states; what agrees in general words only is written `general`, graded `general` in the small ready file, and not counted as held. A cross-reference that any dance would pass is no cross-reference of this dance. Read by eye the same morning, the weight held on the controls (none of 13 came out specific) and not on every pair: three of nine specific agreements set side by side phrases that do not say one thing. So a rule, not a model, has the last word: the two phrases a reader copies have to share a word.
