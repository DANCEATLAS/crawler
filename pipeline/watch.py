"""The watch (13 December 2026): one question a night about the world outside, asked of a free model that searches the web.

The owner, 13 December: the list has to foresee where the technology and the market are going, and to go on doing so when
nobody opens an AI for half a year. Until that day the watch was a table sessions filled by hand and a file of six entries
nobody had checked again since 11 November (the register, J1).

What a machine can do here for nothing depends on the provider. Its price page, read on 13 December 2026, says the search
tool is free for one older model of the lite family (500 requests a day) and "not available" on the free tier for the newer
ones. So this stage finds out by asking: it tries the lite models it may use, remembers which one answered WITH SOURCES and
which refused and what it said, and from then on asks the one that works. A refusal costs nothing: no billing is attached
to the key. An answer that names no source is not kept: it may be the model's memory.

Each night: the next subject in a fixed round (glasses, assistants, makers of motion, makers of music, children and the
law, rights in a dance, funders, the market, why people stay; since 16 December also how an AI behaves naturally with a
person, machines that befriend, and what dancing does), and any forecast of the checklist whose day has come.

What is kept is ONE MODEL'S READING OF WHAT IT FOUND, with the addresses it found it at: one witness, read by no session.
It is shown as that (public/catalog/watch.json; the checklist's lines of foresight) and it changes no line's state.
The stage fails no night: when no free model searches, it says which were tried and what each said.

THE STUDIES (added the same day, because on the real service no free model searched: the register, J9). Eight of the subjects
ask what studies can answer: makers of motion, makers of music, why people stay, teaching with devices, children and devices,
and since 16 December 2026 (the owner: "all the time to study what exists, what is new") how an AI behaves naturally with a
person, machines that befriend, and what dancing does to a person.
For one of them a night, the newest studies are taken from the open index of papers the machine already reads (Europe PMC:
no key, no cost, abstracts open to read), and since 17 December 2026, for the six subjects whose field posts its newest work
as preprints, from a second one as well (arXiv: open, no key, no cost; a preprint is reviewed by nobody yet and says so). One model says in its own words what each abstract found and which main line of
the checklist it bears on; a DIFFERENT model checks each reading against the abstract, and among the readings there is
always one claim that is false by construction: a checker that says the abstract said it keeps nothing that night.
A reading that repeats a run of the abstract's own words is dropped: a source's text is not copied.
The other subjects ask about products, prices, laws, rights, grants and the market. No open index of studies answers
those; they stay unanswered until a model searches, and the list says so.

29 December 2026: what a session did with that, and the guard. On 27 December five subjects were added for what the owner
calls the heart of the product (reading movement from film; the whole body; the doors of the video platforms; music that
follows the dancer; movement and music together). They were added to the round of the search only, the half no free model
has ever answered, and the ledger said the night asks them. The list's own page said "nothing" beside each; no session read
it. Read again that day on the provider's price page: the search tool is not available on the free tier for its current
text models. So four of the five now ask the open indexes, each question tried on the real service by a hand-run that names
the subject and keeps the titles the index gave for a session to read; a subject may be read from the second index alone.
Every subject now either has an index or is named in ONLY_A_SEARCH_ANSWERS with where it is read instead, and a test fails
when a subject is added with neither: a subject cannot be put where nothing answers without saying so.
"""
import hashlib
import json
import os
import re
import urllib.parse
from collections import OrderedDict

from .near import save_if_changed

CONTRACT = "da_watch_v1"
SUBJECTS = OrderedDict((
    ("glasses", "Augmented-reality glasses and headsets sold to the public: which devices show a figure standing in the room, at what price and with what field of view, how many are sold, and from what age a child may use them."),
    ("assistants", "Voice assistants on glasses, phones and headsets: which makers let another company's agent speak, see through the camera and remember a person."),
    ("makers_of_motion", "AI models that make a human figure dance from words or from music: which dances they can dance, what they were trained on, and what they still get wrong."),
    ("makers_of_music", "AI makers of music and the rights in what they make: licences with the record labels, whether a made piece may be used outside the maker's own platform, and open models anyone may run."),
    ("children_and_the_law", "Laws on AI companions and chatbots for children and teenagers: what is in force, what was passed and where, and what duties they set."),
    ("rights_in_a_dance", "Rights in choreography and in dances that spread online: court decisions and registrations about who owns a dance."),
    ("funders", "Grants for projects that teach dance or keep dance heritage with technology: which funders give them and what proof they ask for."),
    ("the_market", "Products that teach dance with AI, on phones, headsets, glasses or screens: who launched what, at what price, and what is known about how many people stay."),
    ("why_people_stay", "What is measured about why people keep using, or stop using, apps that teach movement (dance, fitness): how many are still there after months, and why."),
    ("teaching_with_devices", "What studies measure about teaching dance or other movement with augmented or virtual reality, with a figure on a screen, or with an app: what helped people learn, what did not, and how it was measured."),
    ("children_and_devices", "What studies measure about children and teenagers who use headsets, glasses, chatbots or AI companions: the harm, the good, and from what age."),
    # the owner, 16 December 2026, 12:52: "to follow every technology that develops in this field of behaviour with AI, natural behaviour, making a natural
    # contact with AI"; the product as a layer between a person and the harmful effects of AI; and what the one process does to a person
    ("natural_behaviour_with_a_person", "AI that talks and behaves naturally with a person: models that listen and speak at the same time, that speak first, that remember a person, and figures that gesture as they talk: "
                                        "what was released, by whom, and what the people who use it say it is like."),
    ("machines_that_befriend", "AI companions and chatbots that act as a friend or a partner for adults: what is measured about loneliness, dependence and wellbeing among the people who use them, and what their makers changed."),
    ("what_dancing_does", "What trials and reviews measure about what dancing does to a person: strength and balance, the brain, mood, sleep, loneliness, and how a person sees themselves."),
    # the owner, 27 December 2026, 11:49: the developments in reading movement from film are to be checked on a standing basis, so that the day the
    # films of the video platforms can be read simply everything is ready to take what they give (the ledger, open item 60)
    ("eyes_for_movement", "AI models that watch a video and say what a moving body does, step by step: which models can tell which foot moves and in which direction, "
                          "what tests measure it (fine-grained motion understanding in video), what the newest models score on them, and which of those models are free to use."),
    ("joints_from_one_camera", "Reading a dancer's whole body as numbers from one ordinary video (pose estimation, markerless motion capture): the joints, the hands and fingers, the face and "
                               "the eyes; which open models do it, how exact they are on fast footwork, on long skirts, on two dancers together and on a group, and under what licence each may be used."),
    ("doors_of_the_video_platforms", "What YouTube, TikTok and Instagram allow a program to do with public videos: their terms on downloading and on automated access, their official "
                                     "ways for a program or an AI model to watch or study a video, and what changed."),
    # the owner, 27 December 2026, 13:49: to move is one thing, to move in the rhythm of the music is another; the motion map and the music are to be slowed and
    # sped together to the person's pace, the music made by a machine with every right; "the absolute value, MVP of this" (the ledger, open item 61)
    ("music_that_follows_the_dancer", "Music that follows a dancer's pace: changing the speed of a recording without changing its pitch and how it sounds when slowed a lot; finding the beats, the bars "
                                      "and the one of a recording by machine; and AI makers of music that make a piece at a named tempo and give its beats: which are open, and what their licences allow."),
    ("movement_and_music_together", "AI models and data that tie a dance's movement to its music beat by beat (music to dance, dance to music, recordings with both): which dances they cover, how the tie "
                                    "is measured, and whether a move and its music can be played slower or faster together."),
))
STUDIES = OrderedDict((                                 # the subjects studies can answer, each with what is asked of the open index of papers (its ABSTRACT field)
    ("makers_of_motion", '(ABSTRACT:"dance generation" OR ABSTRACT:"motion generation" OR ABSTRACT:"motion synthesis" OR ABSTRACT:"music-to-dance" OR ABSTRACT:"text-to-motion") AND (ABSTRACT:dance OR ABSTRACT:"human motion")'),
    ("why_people_stay", '(ABSTRACT:dance OR ABSTRACT:exergame OR ABSTRACT:"fitness app" OR ABSTRACT:"exercise app") AND (ABSTRACT:adherence OR ABSTRACT:dropout OR ABSTRACT:attrition OR ABSTRACT:retention OR ABSTRACT:"long-term engagement")'),
    ("teaching_with_devices", '(ABSTRACT:dance OR ABSTRACT:"motor learning" OR ABSTRACT:"movement training") AND (ABSTRACT:"augmented reality" OR ABSTRACT:"virtual reality" OR ABSTRACT:"mixed reality" OR ABSTRACT:avatar OR ABSTRACT:"virtual instructor") AND (ABSTRACT:learning OR ABSTRACT:teaching OR ABSTRACT:feedback)'),
    ("makers_of_music", '(ABSTRACT:"music generation" OR ABSTRACT:"generative music" OR ABSTRACT:"text-to-music" OR ABSTRACT:"AI-generated music")'),
    ("children_and_devices", '(ABSTRACT:"virtual reality" OR ABSTRACT:"augmented reality" OR ABSTRACT:chatbot OR ABSTRACT:"AI companion" OR ABSTRACT:"conversational agent" OR ABSTRACT:"smart glasses") AND (ABSTRACT:children OR ABSTRACT:adolescents) AND (ABSTRACT:safety OR ABSTRACT:harm OR ABSTRACT:wellbeing OR ABSTRACT:"screen time" OR ABSTRACT:privacy)'),
    ("natural_behaviour_with_a_person", '(ABSTRACT:"conversational agent" OR ABSTRACT:"spoken dialogue" OR ABSTRACT:"virtual agent" OR ABSTRACT:"voice assistant" OR ABSTRACT:"social robot") AND (ABSTRACT:"turn-taking" OR ABSTRACT:proactive OR ABSTRACT:backchannel OR ABSTRACT:rapport OR ABSTRACT:"co-speech gesture" OR ABSTRACT:"long-term interaction")'),
    ("machines_that_befriend", '(ABSTRACT:"AI companion" OR ABSTRACT:"companion chatbot" OR ABSTRACT:"social chatbot" OR ABSTRACT:"AI chatbot" OR ABSTRACT:"conversational AI") AND (ABSTRACT:loneliness OR ABSTRACT:"emotional dependence" OR ABSTRACT:"problematic use" OR ABSTRACT:attachment OR ABSTRACT:wellbeing OR ABSTRACT:"well-being")'),
    ("what_dancing_does", '(ABSTRACT:dance OR ABSTRACT:dancing) AND (ABSTRACT:randomized OR ABSTRACT:randomised OR ABSTRACT:"meta-analysis") AND (ABSTRACT:"muscle strength" OR ABSTRACT:balance OR ABSTRACT:cognition OR ABSTRACT:depression OR ABSTRACT:mood OR ABSTRACT:sleep OR ABSTRACT:loneliness OR ABSTRACT:"self-esteem")'),
    # 29 December 2026: the subjects of the heart of the product (the ledger, open items 60 and 61). None: the first index, one of the life sciences, is not asked;
    # the subject is read from the second index alone. Where the first is asked it is asked what trials with people measure: how exact a body read from one camera is,
    # and what is known about a person moving to a beat at their own speed.
    ("eyes_for_movement", None),
    ("joints_from_one_camera", '(ABSTRACT:"markerless motion capture" OR ABSTRACT:markerless OR ABSTRACT:"human pose estimation") AND (ABSTRACT:smartphone OR ABSTRACT:monocular OR ABSTRACT:"single camera" OR ABSTRACT:"single video" OR ABSTRACT:"one camera") AND (ABSTRACT:accuracy OR ABSTRACT:validity OR ABSTRACT:validation OR ABSTRACT:agreement)'),
    ("music_that_follows_the_dancer", '(ABSTRACT:dance OR ABSTRACT:dancing OR ABSTRACT:"moving to music" OR ABSTRACT:"movement to music") AND (ABSTRACT:tempo OR ABSTRACT:"musical beat" OR ABSTRACT:entrainment OR ABSTRACT:"sensorimotor synchronization" OR ABSTRACT:"sensorimotor synchronisation")'),
    ("movement_and_music_together", None),
))
THE_INDEX_OF_STUDIES = "Europe PMC"
# A second index for the subjects whose field posts its newest work as preprints (the list's line F8.1.4, open since 13 December 2026).
# The first is an index of the life sciences: it holds trials with people, and almost nothing of what the makers of motion and of music
# and the builders of talking machines write. arXiv is open to a machine (no key, no cost, one request every three seconds); a preprint
# is reviewed by nobody yet, and each reading taken from one carries that in its journal. What it is asked is its abs field, and each
# question was put to it by hand on 17 December 2026 with its four newest papers read by title.
THE_SECOND_INDEX = "arXiv"
ALSO_ASKED = OrderedDict((
    ("makers_of_motion", '(abs:"dance generation" OR abs:"motion generation" OR abs:"motion synthesis" OR abs:"music-to-dance" OR abs:"text-to-motion") AND (abs:dance OR abs:"human motion")'),
    ("teaching_with_devices", '(abs:dance OR abs:"motor learning" OR abs:"movement training") AND (abs:"augmented reality" OR abs:"virtual reality" OR abs:"mixed reality" OR abs:avatar OR abs:"virtual instructor") AND (abs:learning OR abs:teaching OR abs:feedback)'),
    ("makers_of_music", '(abs:"music generation" OR abs:"generative music" OR abs:"text-to-music" OR abs:"AI-generated music")'),
    ("children_and_devices", '(abs:"virtual reality" OR abs:"augmented reality" OR abs:chatbot OR abs:"AI companion" OR abs:"conversational agent" OR abs:"smart glasses") AND (abs:children OR abs:adolescents) AND (abs:safety OR abs:harm OR abs:wellbeing OR abs:"screen time" OR abs:privacy)'),
    ("natural_behaviour_with_a_person", '(abs:"conversational agent" OR abs:"spoken dialogue" OR abs:"virtual agent" OR abs:"voice assistant" OR abs:"social robot") AND (abs:"turn-taking" OR abs:proactive OR abs:backchannel OR abs:rapport OR abs:"co-speech gesture" OR abs:"long-term interaction")'),
    ("machines_that_befriend", '(abs:"AI companion" OR abs:"companion chatbot" OR abs:"social chatbot" OR abs:"AI chatbot" OR abs:"conversational AI") AND (abs:loneliness OR abs:"emotional dependence" OR abs:"problematic use" OR abs:attachment OR abs:wellbeing OR abs:"well-being")'),
    # 29 December 2026: each put to the index by a hand-run that names the subject (run(only=...)), and the titles it gave read by a session
    ("eyes_for_movement", '(abs:"fine-grained motion" OR abs:"motion understanding" OR abs:"fine-grained action" OR abs:"fine-grained video") AND (abs:benchmark OR abs:"video language model" OR abs:"vision-language model" OR abs:"multimodal large language model") AND (abs:video)'),
    ("joints_from_one_camera", '(abs:"whole-body" OR abs:"expressive human" OR abs:"SMPL-X" OR abs:"hand and face" OR abs:"hands and face") AND (abs:monocular OR abs:"single video" OR abs:"in-the-wild" OR abs:"single camera") AND (abs:"pose estimation" OR abs:"mesh recovery" OR abs:"motion capture" OR abs:"pose and shape")'),
    ("music_that_follows_the_dancer", '(abs:"beat tracking" OR abs:downbeat OR abs:"tempo estimation" OR abs:"time-scale modification" OR abs:"time stretching" OR abs:"tempo control" OR abs:"tempo-conditioned") AND (abs:music)'),
    ("movement_and_music_together", '(abs:"beat alignment" OR abs:"beat-aligned" OR abs:"rhythm-aware" OR abs:"music-dance" OR abs:"dance-music" OR abs:"dance-to-music" OR abs:"music and dance") AND (abs:dance) AND (abs:music)'),
))
# The subjects no open index of studies answers, each with where it is read instead, or None when it is read nowhere. A subject of the watch is in STUDIES
# or here, never in neither: whoever adds a subject says which, and a subject is not put where nothing answers without the list saying so (29 December 2026).
ONLY_A_SEARCH_ANSWERS = OrderedDict((
    ("glasses", "the monthly check of the web, part a"),
    ("assistants", "the monthly check of the web, part b"),
    ("children_and_the_law", "the monthly check of the web, part e"),
    ("rights_in_a_dance", None),
    ("funders", None),
    ("the_market", None),
    ("doors_of_the_video_platforms", "the monthly check of the web, part g"),
))
STUDIES_A_NIGHT, STUDIES_FETCHED, STUDIES_NO_OLDER_THAN, STUDY_TEXT = 5, 25, 730, 1800      # read a night; asked of the index; days; characters of an abstract shown to a model
STUDIES_FRESH_FOR = 30                                  # days a subject's studies count as current: the round of twelve takes twelve nights
TITLES_KEPT = 12                                        # by hand: the titles an index gave, kept for a session to read what a question brings
STUDIES_KEPT = {"found": 400, "nights": 200, "seen": 500}
READ_STUDIES = """You read new studies for a project and say what each one means for the project's checklist. The checklist holds every element the product depends on, as a tree of lines; its main lines are in the INDEX.

THE PRODUCT: %s

THE SUBJECT WATCHED: %s

For each numbered study read the abstract and answer:
- "says": the one finding that matters most to the product, in your own words, at most 35 words, with its number or size when the abstract gives one. Do not copy the abstract's sentences. Say only what the abstract reports: nothing from memory, no conclusion of your own.
- "touches": the id of the ONE line of the INDEX the finding bears on most.
- "how": "supports" when the finding agrees with what that line needs or assumes; "against" when it shows that what the line needs or assumes may be wrong, or harder than it reads; "new" when the finding is about something the INDEX has no line for (then "touches" is the line it would belong under).
- "why": at most 20 words on how the finding bears on that line.
When a study has nothing for this product, answer {"n": its number, "nothing": true}. Most lists of studies hold some of these.

Return only JSON: {"studies": [{"n": 1, "says": "...", "touches": "...", "how": "supports", "why": "..."}]}"""
CHECK_STUDIES = """You check readings of studies. Each numbered item gives the abstract of a study, a CLAIM about what that study found, and a LINE of a project's checklist the claim is said to bear on.

THE PRODUCT: %s

For each item answer two things, from the abstract only:
- "said": true when the abstract itself reports what the CLAIM says. False when the abstract does not report it, reports something else, or the claim adds a number or a conclusion the abstract does not give.
- "bears": true when the finding matters to the LINE: knowing it would change how that line is built or judged. False when all they share is a word.
Be strict: a list like this usually holds claims that are wrong.

Return only JSON: {"verdicts": [{"n": 1, "said": true, "bears": true, "why": "at most 15 words"}]}"""
SYSTEM = ("You answer only from what a web search finds today, not from memory. Name nothing you did not find. Use your own words and do not copy sentences. "
          "Plain sentences, no advice, no headings, no lists.")
ASK = "Today is %s. %s Say what is known as of today and what changed in the last six months, with dates. At most 150 words. Where you are not sure, say so."
SCORE = ("Today is %s. On %s this forecast was written: \"%s\" It was to happen by %s. Did it happen by that day? Begin with one word: yes, no or unclear. "
         "Then at most 80 words on what you found, with dates.")
TRIES_A_NIGHT, ASK_A_REFUSER_AGAIN_AFTER, KEPT = 3, 30, 300
FRESH_FOR = 45                                          # days a subject's reading counts as current: the round of the subjects takes fourteen nights


def days_between(a, b):
    from datetime import date
    try:
        return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days
    except Exception:
        return None


def read_answer(j):
    """(the text, the sources, the searches) out of what the provider returned, in either of the two shapes its documentation has shown."""
    text, sources, queries = [], [], []
    cand = ((j or {}).get("candidates") or [{}])[0] if isinstance(j, dict) else {}
    for p in ((cand.get("content") or {}).get("parts") or []):
        if p.get("text") and not p.get("thought"):
            text.append(p["text"])
    meta = cand.get("groundingMetadata") or {}
    queries += [q for q in meta.get("webSearchQueries") or [] if isinstance(q, str)]
    for c in meta.get("groundingChunks") or []:
        web = (c or {}).get("web") or {}
        if web.get("uri"):
            sources.append({"title": str(web.get("title") or "")[:120], "url": web["uri"]})
    for step in (j.get("steps") or []) if isinstance(j, dict) else []:                 # the newer shape: steps of a search and of the model's words
        if step.get("type") == "google_search_call":
            queries += [q for q in ((step.get("arguments") or {}).get("queries") or []) if isinstance(q, str)]
        for block in step.get("content") or []:
            if isinstance(block, dict) and block.get("text"):
                text.append(block["text"])
                for a in block.get("annotations") or []:
                    if a.get("type") == "url_citation" and a.get("url"):
                        sources.append({"title": str(a.get("title") or "")[:120], "url": a["url"]})
    seen, unique = set(), []
    for s in sources:
        if s["url"] not in seen:
            seen.add(s["url"])
            unique.append(s)
    return " ".join(" ".join(text).split()), unique[:10], queries[:8]


def what_it_said(e):
    """What a refusal said, from the provider's own answer only. Never the exception's own text: that can hold the address asked, and the address holds the key."""
    said = " ".join(str(getattr(e, "body", "") or "").split())
    if said.startswith("<"):                                    # a page of markup is not something the service said (17 December 2026: an index answered 500 with its error page)
        said = ""
    said = re.sub(r"key=[^&\s\"']+", "key=...", said)[:240]
    return ("%s %s" % (getattr(e, "code", "") or "", said)).strip() or type(e).__name__


def search(llm, model, question):
    """One question to one model with the search tool. (text, sources, queries); raises what the provider raised."""
    gen = {"temperature": 0.2, "maxOutputTokens": 1500}
    body = {"system_instruction": {"parts": [{"text": SYSTEM}]}, "contents": [{"role": "user", "parts": [{"text": question}]}], "tools": [{"google_search": {}}], "generationConfig": gen}
    u = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s" % (model, urllib.parse.quote(llm.gemini_key))
    _, txt, _ = llm._model_http("gemini", model, "maxOutputTokens", gen, u, method="POST", json_body=body, timeout=120)
    return read_answer(json.loads(txt))


def candidates(llm, state, day):
    """The models to ask tonight, in order: one that searched before; then the lite models never tried or refused long ago, the oldest family first
    (the price page gives the free search to the older one)."""
    known = state.get("models") or {}
    try:
        names = [m for m in llm.gemini_models() if "lite" in m]
    except Exception:
        names = []
    works = [m for m in names if (known.get(m) or {}).get("searches")]
    rest = [m for m in names if m not in works and (m not in known or (days_between(known[m].get("on") or day, day) or 0) >= ASK_A_REFUSER_AGAIN_AFTER)]
    rest.sort(key=lambda m: (0 if "2.5" in m else 1, m))
    return works + rest


def ask(llm, state, question, day, rep):
    """The question, to the first model that answers with sources. (model, text, sources, queries) or None."""
    tried = 0
    for model in candidates(llm, state, day):
        if tried >= TRIES_A_NIGHT:
            break
        tried += 1
        rep.inc("questions")
        try:
            text, sources, queries = search(llm, model, question)
        except Exception as e:
            state.setdefault("models", {})[model] = {"searches": False, "said": what_it_said(e), "on": day}
            rep.inc("refused_or_failed")
            continue
        if text and sources:
            state.setdefault("models", {})[model] = {"searches": True, "on": day}
            return model, text[:1200], sources, queries
        state.setdefault("models", {})[model] = {"searches": False, "said": "it answered and named no source" if text else "it answered nothing", "on": day}
        rep.inc("answered_with_no_source")
    return None


def newest_studies(query, day, n=STUDIES_FETCHED):
    """The newest studies whose abstract matches, from the open index of papers: (the studies, whether the index gave them newest first).
    Each: its address, title, day of publication, journal and abstract. Nothing older than two years, nothing without an abstract to read."""
    from datetime import date, timedelta
    from .common import get_json
    since = (date.fromisoformat(day[:10]) - timedelta(days=STUDIES_NO_OLDER_THAN)).isoformat()
    base = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
    args = {"query": "(%s) AND HAS_ABSTRACT:y AND FIRST_PDATE:[%s TO %s]" % (query, since, day[:10]), "format": "json", "resultType": "core", "pageSize": str(n), "sort": "P_PDATE_D desc"}
    try:
        got = get_json(base + urllib.parse.urlencode(args), timeout=60, retries=2)
    except Exception as e:
        if getattr(e, "code", None) not in (400, 404):
            raise
        args.pop("sort")                                       # the index did not take the order asked for: ask without it, and order what comes back
        got = get_json(base + urllib.parse.urlencode(args), timeout=60, retries=2)
    out = []
    for r in ((got or {}).get("resultList") or {}).get("result") or []:
        text = " ".join(re.sub(r"<[^>]+>", " ", str(r.get("abstractText") or "")).split())
        published = str(r.get("firstPublicationDate") or r.get("pubYear") or "")[:10]
        if len(text) < 400 or not r.get("id") or not published or published < since[:len(published)]:
            continue
        journal = (((r.get("journalInfo") or {}).get("journal") or {}).get("title") or ("a preprint" if r.get("source") == "PPR" else ""))
        out.append({"address": "https://europepmc.org/article/%s/%s" % (r.get("source") or "MED", r["id"]), "title": " ".join(str(r.get("title") or "").split()).rstrip(".")[:240],
                    "published": published, "journal": str(journal)[:90], "text": text[:STUDY_TEXT]})
    as_given = [p["published"] for p in out]
    out.sort(key=lambda p: p["published"], reverse=True)
    return out, as_given == [p["published"] for p in out]


def newest_preprints(query, day, n=STUDIES_FETCHED):
    """The newest preprints of the second index whose abstract matches, in the shape newest_studies gives. Nothing older than two years."""
    from datetime import date, timedelta
    from .teaching import arxiv
    since = (date.fromisoformat(day[:10]) - timedelta(days=STUDIES_NO_OLDER_THAN)).isoformat()
    return [{"address": p["url"], "title": p["title"][:240], "published": p["published"], "journal": p["journal"][:90], "text": p["text"][:STUDY_TEXT]}
            for p in arxiv(query, n=n, newest=True) if p["published"] >= since]


def indexes_of(subject):
    """Where a subject's studies are read from, in words."""
    if subject not in STUDIES:
        return None
    second = "%s (preprints)" % THE_SECOND_INDEX if subject in ALSO_ASKED else ""
    return " and ".join(x for x in (THE_INDEX_OF_STUDIES if STUDIES[subject] else "", second) if x) or None


def in_its_own_words(says, abstract, run=8):
    """False when the reading repeats a run of the abstract's own words. A source's text is not copied."""
    a = " " + " ".join(re.findall(r"\w+", abstract.lower())) + " "
    w = re.findall(r"\w+", says.lower())
    return not any((" " + " ".join(w[i:i + run]) + " ") in a for i in range(0, max(0, len(w) - run + 1)))


def false_claim(lines, subject, day):
    """A claim no abstract makes: the words of a line of the list about the machine or the money. The same subject and day give the same one."""
    pool = sorted(l["text"] for l in lines.values() if "bound" not in l and "machine" not in l and "forecast" not in l and l.get("domain") in ("N", "O") and 30 <= len(l["text"]) <= 200)
    h = int(hashlib.sha1(("%s|%s" % (day, subject)).encode("utf-8")).hexdigest(), 16)
    return (pool[h % len(pool)] if pool else "The files kept by hand reach the repository only through one person's browser."), h


def read_studies(llm, subject, papers, doc, lines, kids, idx, day):
    """What tonight's studies mean for the list. One model reads; a different one checks each reading against its abstract, a false claim among them.
    (the readings kept or None, how it went, what was counted)."""
    from . import checklist_work as W
    count = {"readings": 0, "dropped_as_copied": 0, "dropped_as_unplaced": 0, "models": []}
    numbered = "\n\n".join("STUDY %d. %s (%s, %s)\n%s" % (n, p["title"], p["journal"] or "no journal named", p["published"], p["text"]) for n, p in enumerate(papers, 1))
    first, answer = W.ask(llm, READ_STUDIES % (W.product(lines), SUBJECTS[subject]), "%s\n\nTHE INDEX:\n%s" % (numbered, idx))
    if not first:
        return None, "nobody answered", count
    count["models"].append(first)
    allowed, readings, taken = W.in_the_index(doc, lines, kids), [], set()
    for s in answer.get("studies") or []:
        if not isinstance(s, dict) or s.get("nothing"):
            continue
        try:
            n = int(s.get("n"))
        except (TypeError, ValueError):
            continue
        says, touches, how = " ".join(str(s.get("says") or "").split()), str(s.get("touches") or "").strip(), str(s.get("how") or "").strip().lower()
        if not 1 <= n <= len(papers) or n in taken or not says:
            continue
        if len(says.split()) > 60 or touches not in allowed or how not in ("supports", "against", "new"):
            count["dropped_as_unplaced"] += 1
            continue
        if not in_its_own_words(says, papers[n - 1]["text"]):
            count["dropped_as_copied"] += 1
            continue
        taken.add(n)
        readings.append({"n": n, "says": says, "touches": touches, "how": how, "why": W.short(s.get("why"), 160)})
    count["readings"] = len(readings)
    if not readings:
        return [], "nothing for the list", count
    if not llm.askable(avoid=[first]):
        return None, "no second model", count
    claim, h = false_claim(lines, subject, day)
    at = h % (len(readings) + 1)
    shown = readings[:at] + [None] + readings[at:]              # None stands for the false claim, put on the abstract of one of tonight's studies
    items = []
    for k, r in enumerate(shown, 1):
        of = r or readings[h % len(readings)]
        items.append("ITEM %d\nABSTRACT: %s\nCLAIM: %s\nLINE: %s %s" % (k, papers[of["n"] - 1]["text"], claim if r is None else r["says"], of["touches"], W.short(lines[of["touches"]]["text"], 160)))
    second, verdicts = W.ask(llm, CHECK_STUDIES % W.product(lines), "\n\n".join(items), avoid=[first], temperature=0.1)
    if not second:
        return None, "no second model", count
    count["models"].append(second)
    said = {}
    for v in verdicts.get("verdicts") or []:
        if isinstance(v, dict):
            try:
                said[int(v.get("n"))] = v
            except (TypeError, ValueError):
                continue
    if (said.get(at + 1) or {}).get("said") is True:
        return None, "the control failed", count
    kept = []
    for k, r in enumerate(shown, 1):
        v = said.get(k) or {}
        if r is not None and v.get("said") is True and v.get("bears") is True:
            p = papers[r["n"] - 1]
            kept.append(OrderedDict((("on", day), ("subject", subject), ("title", p["title"]), ("published", p["published"]), ("journal", p["journal"]), ("address", p["address"]),
                                     ("says", r["says"]), ("touches", r["touches"]), ("how", r["how"]), ("why", r["why"]), ("by", {"read": first, "confirmed": second}))))
    return kept, "read", count


def studies_tonight(root, llm, state, day, rep, index=None, second=None, subject=None):
    """One subject's newest studies, read against the list. The round moves on unless nobody could be asked or no index answered.
    index, second: stand-ins for the two indexes. With a stand-in for the first and none for the second, the second is not asked.
    subject: by hand, this subject is read now and the round keeps its place; the titles the indexes gave are kept for a session to read."""
    from .common import jload
    st = state.setdefault("studies", {})
    for key, kind in (("seen", dict), ("last_read", dict), ("read", dict), ("kept", dict), ("found", list), ("nights", list)):
        if not isinstance(st.get(key), kind):
            st[key] = kind()
    turn, by_hand = int(st.get("turn") or 0), subject is not None
    subject = subject or list(STUDIES)[turn % len(STUDIES)]
    night = OrderedDict((("day", day), ("subject", subject)))
    if by_hand:
        night["by_hand"] = True
    away, asked, papers, newest_first = [], 0, [], False
    if STUDIES[subject]:
        asked += 1
        try:
            papers, newest_first = (index or newest_studies)(STUDIES[subject], day)
        except Exception as e:
            away.append((THE_INDEX_OF_STUDIES, what_it_said(e)))
    if subject in ALSO_ASKED and (second is not None or index is None):
        asked += 1
        try:
            more = (second or newest_preprints)(ALSO_ASKED[subject], day)
            have = {p["address"] for p in papers}
            papers = sorted(papers + [p for p in more if p["address"] not in have], key=lambda p: p["published"], reverse=True)
            night["from_the_second_index"] = len(more)
            rep.inc("studies_in_the_second_index", len(more))
        except Exception as e:
            away.append((THE_SECOND_INDEX, what_it_said(e)))
    if not asked:                                               # a rehearsal with a stand-in for the first index only, and the subject is read from the second alone
        if not by_hand:
            st["turn"] = turn + 1
        return
    if len(away) == asked:
        rep.inc("the_index_of_studies_did_not_answer")
        rep.note("the open index of papers did not answer tonight (%s): the same subject is read tomorrow" % "; ".join(said for _, said in away))
        return
    if away:                                                    # one of two answered: the subject is read from it, and the other's studies come at the subject's next turn
        night["index_away"] = away[0][0]
        rep.inc("one_index_of_studies_did_not_answer")
        rep.note("%s did not answer tonight (%s): %s is read from the other index" % (away[0][0], away[0][1], subject))
    seen = list(st["seen"].get(subject) or [])
    new = [p for p in papers if p["address"] not in seen][:STUDIES_A_NIGHT]
    night.update(in_the_index=len(papers), given_newest_first=bool(newest_first) if STUDIES[subject] else True, new=len(new))
    if by_hand:
        night["titles_the_indexes_gave"] = ["%s (%s)" % (p["title"][:150], p["published"]) for p in papers[:TITLES_KEPT]]
    rep.inc("studies_in_the_index", len(papers))
    rep.inc("studies_new", len(new))
    how, kept, count = "nothing new", [], {}
    if new:
        doc = jload(os.path.join(root, "pipeline_state", "checklist.json"), None)
        if not isinstance(doc, dict) or not doc.get("items"):
            rep.note("no checklist is kept: the studies have no list to be read against")
            return
        from . import checklist as C, checklist_work as W
        lines, _ = C.read_lines(doc, C.World(root), W.load(root))
        kids = C.children_of(lines)
        kept, how, count = read_studies(llm, subject, new, doc, lines, kids, W.index(doc, lines, kids), day)
        night.update(readings=count.get("readings", 0), models=count.get("models") or [])
        if how in ("nobody answered", "no second model"):
            rep.inc("studies_" + how.replace(" ", "_"))
            rep.note("the studies were not read tonight (%s): the same subject is read tomorrow" % how)
            return
        if how == "the control failed":                          # nothing is kept and the studies are not marked as read: they come again in the subject's next turn
            rep.inc("studies_control_failed")
            rep.note("the checker said a study reported the false claim: nothing was kept of tonight's studies (%s)" % subject)
        else:
            st["seen"][subject] = (seen + [p["address"] for p in new])[-STUDIES_KEPT["seen"]:]
            st["last_read"][subject] = day
            st["read"][subject] = int(st["read"].get(subject) or 0) + len(new)
            st["kept"][subject] = int(st["kept"].get(subject) or 0) + len(kept or [])
            st["found"] = (st["found"] + list(kept or []))[-STUDIES_KEPT["found"]:]
            rep.inc("studies_read", len(new))
            rep.inc("readings_made", count.get("readings", 0))
            rep.inc("readings_kept", len(kept or []))
            rep.inc("readings_dropped_as_copied", count.get("dropped_as_copied", 0))
            rep.inc("readings_dropped_as_unplaced", count.get("dropped_as_unplaced", 0))
    night.update(how=how, kept=len(kept or []))
    if not by_hand:
        st["turn"] = turn + 1
    st["nights"] = (st["nights"] + [night])[-STUDIES_KEPT["nights"]:]


def due_forecasts(root, state, day):
    doc = None
    try:
        with open(os.path.join(root, "pipeline_state", "checklist.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return []
    out = []
    for item in (doc or {}).get("items") or []:
        f = item.get("forecast") or {}
        if f.get("by") and f["by"] <= day and f.get("came_true") is None and item.get("id") not in (state.get("forecasts") or {}):
            out.append((item["id"], item.get("text") or "", f))
    return out


def public(state, day):
    subjects, st = OrderedDict(), state.get("studies") or {}
    for key, asks in SUBJECTS.items():
        last = next((a for a in reversed(state.get("answers") or []) if a.get("subject") == key), None)
        read_on = (st.get("last_read") or {}).get(key)
        subjects[key] = OrderedDict((("asks", asks), ("last_answered", last.get("on") if last else None), ("current", bool(last and (days_between(last["on"], day) or 0) <= FRESH_FOR)),
                                     ("by", last.get("model") if last else None), ("reading", last.get("says") if last else None), ("found_at", last.get("sources") if last else []),
                                     ("studies", OrderedDict((("index", indexes_of(key)), ("last_read", read_on),
                                                              ("current", bool(read_on and (days_between(read_on, day) or 0) <= STUDIES_FRESH_FOR)),
                                                              ("read", int((st.get("read") or {}).get(key) or 0)), ("kept", int((st.get("kept") or {}).get(key) or 0)))))))
    found = list(st.get("found") or [])
    return OrderedDict((("contract", CONTRACT),
                        ("what_this_is", "The watch: one question a night about the world outside the library, asked of a free model that searches the web. Each reading is ONE MODEL'S READING of what it found, "
                                         "with the addresses it found it at: one witness, read by no session. It is a lead, never a fact, and it changes the state of no line. "
                                         "The studies: for the subjects studies can answer, the newest studies of an open index of papers, each read by one model in its own words and checked against its abstract "
                                         "by a second. A reading says what one abstract reports and which line of the checklist it bears on. It is a lead for a session, never a fact."),
                        ("subjects", subjects),
                        ("read_outside", list(reversed(found))[:80]),
                        ("studies_read", sum(int(v or 0) for v in (st.get("read") or {}).values())), ("readings_kept", len(found)),
                        ("subjects_no_open_index_answers", [k for k in SUBJECTS if k not in STUDIES]),
                        ("subjects_nothing_answers_at_night", OrderedDict((k, ONLY_A_SEARCH_ANSWERS.get(k) or "nowhere") for k in SUBJECTS
                                                                          if k not in STUDIES and not subjects[k]["last_answered"])),
                        ("forecasts_it_scored", state.get("forecasts") or {}),
                        ("models", state.get("models") or {}),
                        ("answered", sum(1 for s in subjects.values() if s["last_answered"])), ("current", sum(1 for s in subjects.values() if s["current"]))))


def run(root=".", llm=None, index=None, second=None, only=None):
    """only: by hand, the subjects of studies named are read now, each from its indexes, and nothing else is asked."""
    from .common import Report, jload, jsave, today
    rep, day = Report("watch"), today()
    path = os.path.join(root, "pipeline_state", "watch.json")
    state = jload(path, {}) or {}
    before = json.dumps(state, sort_keys=True)
    if llm is None:
        from .common import LLM
        llm = LLM()
    if not getattr(llm, "enabled", False):
        rep.note("no model can be asked: the watch asked nothing tonight")
    elif not getattr(llm, "gemini_key", ""):
        rep.note("no model that could search can be asked: the watch searched nothing tonight")
    elif not only:
        turn = int(state.get("turn") or 0)
        key = list(SUBJECTS)[turn % len(SUBJECTS)]
        got = ask(llm, state, ASK % (day, SUBJECTS[key]), day, rep)
        if got:
            model, text, sources, queries = got
            state["answers"] = (list(state.get("answers") or []) + [{"on": day, "subject": key, "model": model, "says": text, "sources": sources, "searched": queries}])[-KEPT:]
            state["turn"] = turn + 1
            rep.inc("answered")
            for id_, text_, f in due_forecasts(root, state, day)[:1]:
                scored = ask(llm, state, SCORE % (day, f.get("made") or "an earlier day", text_, f["by"]), day, rep)
                if scored:
                    model, says, sources, _ = scored
                    first = (says.split() or [""])[0].strip(".,:;").lower()
                    state.setdefault("forecasts", {})[id_] = {"on": day, "model": model, "reads": first if first in ("yes", "no") else "unclear", "says": says, "sources": sources}
                    rep.inc("forecasts_scored")
        else:
            said = "; ".join("%s: %s" % (m, (v.get("said") or "")[:90]) for m, v in (state.get("models") or {}).items() if not v.get("searches"))
            rep.note("no free model answered with a search tonight" + (" (" + said + ")" if said else ""))
    if getattr(llm, "enabled", False) and callable(getattr(llm, "json", None)):
        asked = int(getattr(llm, "requests", 0) or 0)
        if only:
            for name in only:
                if name in STUDIES:
                    rep.inc("subjects_read_by_hand")
                    studies_tonight(root, llm, state, day, rep, index, second, subject=name)
                else:
                    rep.note("%s is not a subject an index of studies is asked about: nothing was read for it" % name)
        else:
            studies_tonight(root, llm, state, day, rep, index, second)
        rep.inc("questions_about_studies", int(getattr(llm, "requests", 0) or 0) - asked)
    if json.dumps(state, sort_keys=True) != before:
        jsave(path, state)
    out = public(state, day)
    save_if_changed(os.path.join(root, "public", "catalog", "watch.json"), out, day)
    rep.inc("subjects", len(SUBJECTS))
    rep.inc("subjects_answered_so_far", out["answered"])
    rep.inc("subjects_current", out["current"])
    rep.inc("models_that_search", sum(1 for v in (state.get("models") or {}).values() if v.get("searches")))
    rep.inc("subjects_read_from_studies_so_far", sum(1 for s in out["subjects"].values() if s["studies"]["last_read"]))
    rep.inc("subjects_an_index_of_studies_is_asked_about", len(STUDIES))
    rep.inc("subjects_nothing_answers_at_night", len(out["subjects_nothing_answers_at_night"]))
    rep.inc("of_them_read_nowhere_else", sum(1 for v in out["subjects_nothing_answers_at_night"].values() if v == "nowhere"))
    rep.inc("readings_of_studies_kept_so_far", out["readings_kept"])
    if hasattr(llm, "record") and int(getattr(llm, "requests", 0) or 0):
        llm.record(rep)
    return rep.finish()
