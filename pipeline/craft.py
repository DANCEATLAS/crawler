"""The craft of teaching movement (14 December 2026): what movement directors and movement coaches say about how movement
is taught, read from their talks by questions made for such a talk.

The owner, 30 November 2026: a movement director brings people with no dance into another person's way of moving; learn how
she works, and the craft around her. The owner, 14 December 2026: "to see all her podcasts, all the dance lessons, all the
people connected to her branch, and to draw from there insights into how movement is taught, without it being mechanical,
but on the other hand without it being formless"; "methodically, over years". He said it in answer to a question about a
dance with no fixed steps: that question is the research's to answer, not his.

What was wrong before (read on 14 December): a talk of a movement director was read with the questions of a dance lesson
(which views are on the screen, how many seconds pass before the first movement, which of the teachers' practices it
shows). Twenty talks were stored, found by twelve fixed searches; fifteen were read; what came out was general. Nothing
asked what is exact in a movement and what is free.

What this stage does every night, within CRAFT_BUDGET questions:
1. It reads the next stretch (STRETCH seconds) of the next talk with questions made for the craft: each thing the stretch
   says about how movement is taught is one "move of the method", with its minute, its speaker and its kind (KINDS).
2. A different model watches the same stretch and says of each move whether the talk says it. Among the moves there is one
   that is false by construction; a checker that says yes to it keeps nothing from that stretch.
3. It looks for more talks: of the movement director the owner named, and of the people of the craft that the talks read
   so far have named (the roster), one search a turn.
4. It writes public/catalog/craft.json: the moves kept, by kind, each with its talk and minute; the people; what is unread.

A move kept is what ONE talk says, read by one model and confirmed by a second. Nothing here joins what several people say
into a rule of teaching: that is a session's work, or a later stage's (rule 12: one witness is offered to nobody).
A talk's words are not copied: a move is written in the reader's own words, and a cue is at most CUE_WORDS words.
"""
import hashlib
import os
import re
from collections import Counter, OrderedDict

from .near import save_if_changed

CONTRACT = "da_craft_v1"
VERSION = 2                          # 15 December 2026, after the first real run was read by eye against the talk's own captions (see IMPLEMENTATION_LEDGER.md):
                                     # the checker now sees whom a statement is about; a statement that is true of another stretch is set among them;
                                     # a person of the craft is only one the talk itself calls so. Readings of version 1 are made again
FAR = 1200                           # seconds between two stretches of one talk before a statement of one may be set, as a control, among those of the other
TOPIC = "movement-directors"         # where the mentor's research keeps the talks it found (teaching.MOVEMENT_TALKS)
STRETCH = 600                        # seconds of a talk read in one question
CUE_WORDS = 12
MOVES_A_STRETCH = 12
TRIES = 3                            # a stretch no two models could read is left behind after this many nights
TALKS_KEPT = 400
A_NIGHT = 4                          # talks kept from one search at most
THE_NAMED = "Polly Bennett"          # the movement director the owner named (30 November 2026)
HER_SEARCHES = ("Polly Bennett movement coach interview", "Polly Bennett podcast", "Polly Bennett movement director masterclass", "Polly Bennett choreographer interview",
                "Polly Bennett movement coach actor preparation", "Polly Bennett movement director talk", "Polly Bennett in conversation movement")
CRAFT_ROLES = ("movement director", "movement coach", "choreographer", "teacher of movement", "movement teacher")
KINDS = OrderedDict((
    ("image_or_cue", "an image, a task or a few words given to a performer to bring a movement about"),
    ("where_it_starts", "where in the body a movement begins, or what happens just before the part everyone sees"),
    ("exact_and_free", "what must be exact in a movement or a dance, and what is left free"),
    ("against_the_mechanical", "what makes a movement mechanical or dead, and what is done about it"),
    ("the_reason", "why this person or this dance moves so: history, conditions, character, the time and the place"),
    ("studying_the_mover", "how the mover or the dance was studied before teaching: what was watched, read or asked, and what was looked for"),
    ("order_of_work", "what comes first and what comes later: qualities before phrases, play before precision, and the like"),
    ("no_dance_background", "how a person with no dance training is brought in: fear, being watched, the first minutes"),
    ("correcting", "how a wrong or stiff attempt is answered"),
    ("practice", "how much, how often, and how what was learned is kept"),
    ("other", "something else about how movement is taught"),
))
THE_QUESTION = ("exact_and_free", "against_the_mechanical", "image_or_cue", "the_reason")       # the kinds that bear on what he asked on 14 December
FALSE = ("The performer was told to hold the breath for the whole scene so that the body stays still.",
         "The work began by fixing the performer's feet to the floor with weights for the first week.",
         "The speaker says movement is taught best with the eyes closed and the music turned off for a month.",
         "The performer learned every movement backwards first, from the last count to the first.",
         "The speaker says a performer should never watch film of the person they are to move like.")

READ = """You are watching one stretch of a talk, an interview, a panel or a demonstration in which a movement director or a movement coach speaks about the work: someone who brings performers, often people with no dance training, into a way of moving. It is studied for the design of an AI mentor that will teach dances.

Write down what THIS STRETCH says about HOW MOVEMENT IS TAUGHT. Each thing said is one "move". Rules:
- Only what is said or shown in this stretch. Nothing from what you know of the speakers or of the craft. If the stretch says nothing about how movement is taught (credits, a career, the plot of a film), return an empty list.
- "t": the minute and second where it is said, as "m:ss" counted from the start of the WHOLE video.
- "who": the name of the person who says it, as the talk gives it; "" if it does not.
- "kind": exactly one of the kinds listed below.
- "says": one or two sentences IN YOUR OWN WORDS, concrete: what is done and what it is for. Never a general remark such as "movement connects mind and body".
- "cue": if a few words or an image were given to a performer to bring a movement about, those few words (at most %d); else "".
- "case": the performer, the role, the film, the play or the dance it was about, if named; else "".
- At most %d moves: the most concrete ones.
Also list "speakers" (each name with a role: movement director, movement coach, choreographer, actor, director, host, other) and "people_of_the_craft": only people whom the talk itself calls a movement director, a movement coach, a choreographer or a teacher of movement, each with those words. Never an actor, a film director, a writer or a singer.

THE KINDS:
%s

Answer in JSON only: {"about_the_craft": true or false, "speakers": [{"name": "", "role": ""}], "moves": [{"t": "", "who": "", "kind": "", "says": "", "cue": "", "case": ""}], "people_of_the_craft": [{"name": "", "called": "movement director"}], "limits": "what this stretch does not show, in one sentence"}""" % (
    CUE_WORDS, MOVES_A_STRETCH, "\n".join("- %s: %s" % kv for kv in KINDS.items()))

CHECK = """You are watching one stretch of a talk in which a movement director or a movement coach speaks about the work. Someone wrote down things they believe are said in this stretch. Some may be wrong, and at least one is. For each numbered statement say whether the stretch says it, near the minute given.
- "said": the stretch says this, in substance, by any speaker.
- "not said": the stretch does not say this, or says the opposite.
- "otherwise": the stretch says something close, and the statement gets an important part wrong: what is done, what it is for, or whom or which work it is about.
A statement may be true of the speaker, or said in another part of the same talk or in another talk, and still not be said in THIS stretch: then it is "not said".
Judge only by this stretch of the video, never by what you know of the speakers or the craft.
Answer in JSON only: {"verdicts": [{"n": 1, "verdict": "said"}]}"""


def _p(root, *parts):
    return os.path.join(root, *parts)


def clock(seconds):
    seconds = int(seconds or 0)
    return "%d:%02d" % (seconds // 60, seconds % 60)


def seconds_of(t):
    """'12:05' or '1:02:05' as seconds; None when it is no time."""
    parts = re.findall(r"\d+", str(t or ""))
    if not parts or len(parts) > 3 or not re.fullmatch(r"\s*\d+(?::\d{1,2}){0,2}\s*", str(t)):
        return None
    out = 0
    for p in parts:
        out = out * 60 + int(p)
    return out


def a_name(text):
    """A person's name as a talk gives it, or None: two to four words, each beginning with a capital, no digits."""
    name = " ".join(str(text or "").replace(",", " ").split())
    words = name.split()
    if not 2 <= len(words) <= 4 or len(name) > 40 or re.search(r"\d|[@/#:]", name) or not all(w[:1].isupper() for w in words):
        return None
    return name


def is_hers(talk):
    return THE_NAMED.lower() in ("%s %s" % (talk.get("title") or "", talk.get("channel") or "")).lower() or bool(talk.get("named_by_the_owner"))


# ------------------------------------------------------------------ the talks
def load(root):
    from .common import jload
    store = jload(_p(root, "pedagogy", "craft", "_talks.json"), {}) or {}
    store.setdefault("talks", OrderedDict())
    store.setdefault("seen", [])
    store.setdefault("turn", 0)
    return store


def reading(root, yid):
    from .common import jload
    return jload(_p(root, "pedagogy", "craft", "%s.json" % yid), None)


def take_in_the_topic(root, store, day):
    """The talks the mentor's research already found (pedagogy/foundation_lessons.json) are the first talks of the craft."""
    from .common import jload
    from . import teaching as T
    lessons = (((jload(_p(root, "pedagogy", "foundation_lessons.json"), {}) or {}).get("topics") or {}).get(TOPIC) or {}).get("lessons") or []
    added = 0
    for l in lessons:
        yid = l.get("youtube_id")
        if yid and yid not in store["talks"]:
            store["talks"][yid] = {"title": l.get("title") or "", "channel": l.get("channel") or "", "found_by": "the mentor's research: " + str(l.get("found_by") or "a search"),
                                   "found_at": l.get("found_at") or day, **({"named_by_the_owner": True} if yid in T.NAMED else {})}
            added += 1
    return added


def facts(ids):
    """Title, channel, length and views of up to 50 videos, as the video service gives them (one quota unit)."""
    from .hero_qc import _api, _isodur
    out = {}
    for it in (_api("videos", {"part": "snippet,statistics,contentDetails,status", "id": ",".join(list(ids)[:50])}) or {}).get("items") or []:
        sn, st = it.get("snippet") or {}, it.get("statistics") or {}
        out[it["id"]] = {"title": (sn.get("title") or "")[:140], "channel": sn.get("channelTitle") or "", "seconds": _isodur((it.get("contentDetails") or {}).get("duration")),
                         "views": int(st.get("viewCount") or 0), "embeddable": bool((it.get("status") or {}).get("embeddable")), "music": str(sn.get("categoryId")) == "10"}
    return out


def names_the_craft(title, names):
    """A title is a talk of the craft when it names the craft, or a person of the craft, and does not announce something else."""
    from . import teaching as T
    t = str(title or "")
    if T.NOT_A_MOVEMENT_TALK.search(t):
        return False
    return bool(T.MOVEMENT_TITLE.search(t)) or any(n.lower() in t.lower() for n in names)


def roster(readings):
    """The people of the craft, from the talks read so far: who spoke with a role of the craft, and whom the speakers named.
    A name is searched for when it spoke in a talk with such a role, or was named in two talks."""
    people = OrderedDict()
    for yid, rec in readings.items():
        for s in rec.get("speakers") or []:
            name = a_name(s.get("name"))
            if name and any(r in str(s.get("role") or "").lower() for r in CRAFT_ROLES):
                p = people.setdefault(name, {"name": name, "speaks_in": [], "named_in": []})
                if yid not in p["speaks_in"]:
                    p["speaks_in"].append(yid)
        for n in rec.get("people_of_the_craft") or []:
            name = a_name(n)
            if name:
                p = people.setdefault(name, {"name": name, "speaks_in": [], "named_in": []})
                if yid not in p["named_in"] and yid not in p["speaks_in"]:
                    p["named_in"].append(yid)
    for p in people.values():
        p["searched_for"] = bool(p["speaks_in"]) or len(p["named_in"]) >= 2
    return people


def searches_tonight(store, people, n):
    """Her own searches and the roster's names take turns, one search a turn."""
    names = [p["name"] for p in people.values() if p["searched_for"] and p["name"].lower() != THE_NAMED.lower()]
    out = []
    for _ in range(max(0, n)):
        turn = int(store.get("turn") or 0)
        store["turn"] = turn + 1
        if turn % 2 == 0 or not names:
            done = int(store.get("her_turn") or 0)
            store["her_turn"] = done + 1
            out.append((HER_SEARCHES[done % len(HER_SEARCHES)], THE_NAMED))
        else:
            done = int(store.get("roster_turn") or 0)
            store["roster_turn"] = done + 1
            name = names[done % len(names)]
            out.append(("%s movement director interview" % name, name))
    return out


def find(store, people, n, day, rep, search=None, look_up=None):
    """A few searches a night for more talks of the craft. A talk is kept on its title, its length and its being playable."""
    if search is None:
        from .teaching import ytdlp_search as search
    look_up = look_up or facts
    names = [THE_NAMED] + [p["name"] for p in people.values() if p["searched_for"]]
    seen, added = set(store.get("seen") or []), 0
    for q, who in searches_tonight(store, people, n):
        rep.inc("searches")
        new = [x for x in (search(q) or []) if x not in seen and x not in store["talks"]]
        seen.update(new)
        kept = 0
        for yid, f in (look_up(new) if new else {}).items():
            if (kept < A_NIGHT and len(store["talks"]) < TALKS_KEPT and 120 <= f["seconds"] <= 10800 and f["embeddable"] and not f["music"] and f["views"] >= 100
                    and names_the_craft(f["title"], names)):
                store["talks"][yid] = {"title": f["title"], "channel": f["channel"], "seconds": f["seconds"], "found_by": q, "found_at": day}
                kept += 1
        added += kept
    store["seen"] = sorted(seen)[-6000:]
    rep.inc("talks_found_tonight", added)
    return added


def lengths(store, look_up=None):
    """The length of a talk whose length is not known yet (the mentor's research does not keep it)."""
    need = [yid for yid, t in store["talks"].items() if not t.get("seconds") and not t.get("gone")][:50]
    if not need:
        return 0
    got = (look_up or facts)(need)
    for yid in need:
        if yid in got and got[yid]["seconds"]:
            store["talks"][yid]["seconds"] = got[yid]["seconds"]
        elif got or yid in got:                              # the service answered and does not know this video: it is gone, or cannot be played
            store["talks"][yid]["gone"] = True
    return len(need)


# ------------------------------------------------------------------ the reading
def moves_of(answer, start, end, kinds=None):
    """The moves of an answer that can be kept as proposals: a known kind, something said, a minute inside the stretch.
    kinds: the kinds of another reading that uses this reader (for_whom.py: lessons made for a kind of person)."""
    kinds = KINDS if kinds is None else kinds
    out, outside = [], 0
    for m in (answer or {}).get("moves") or []:
        if not isinstance(m, dict):
            continue
        says, kind, at = " ".join(str(m.get("says") or "").split()), str(m.get("kind") or "").strip(), seconds_of(m.get("t"))
        if kind not in kinds or not 25 <= len(says) <= 400:
            continue
        if at is None or not start - 45 <= at <= end + 45:
            outside += 1
            continue
        out.append({"t": clock(at), "who": (a_name(m.get("who")) or ""), "kind": kind, "says": says, "cue": " ".join(str(m.get("cue") or "").split()[:CUE_WORDS]),
                    "case": " ".join(str(m.get("case") or "").split())[:120]})
    return out[:MOVES_A_STRETCH], outside


def with_the_controls(yid, start, moves, elsewhere=(), tries=0, false=None, general=None):
    """The moves with the controls set among them at places the checker cannot guess. A control is a statement this stretch
    does not make: one that no talk of the craft makes, and, when the readings hold one, a statement kept from ANOTHER stretch
    (a checker that asks itself only whether a statement sounds like the craft says yes to that one). Seen on 15 December:
    the first checker found all sixteen statements of four stretches and refused the invented one each time, which shows that
    it does not say yes to everything and nothing more. A control carries "control": what it is. Another try, another control.
    general: for a reading that asks whom a thing is done for (for_whom.py), statements of what a teacher says to any class, each
    with the reason it is given under: a checker that calls one of them done for these learners does not tell the two apart."""
    false = FALSE if false is None else false
    h = int(hashlib.sha1(("%s|%s|%s" % (yid, start, tries)).encode("utf-8")).hexdigest(), 16)
    at = lambda n: moves[(h // n) % len(moves)]["t"] if moves else clock(start)
    invented = false[h % len(false)]
    says, case = (invented, "") if isinstance(invented, str) else invented       # a reading whose statements each carry a reason gives its invented ones a reason too
    controls = [{"t": at(1), "says": says, "cue": "", "case": case, "control": "invented"}]
    pool = [m for m in elsewhere if m.get("says") and all(m["says"] != x["says"] for x in moves)]
    if pool:
        e = pool[(h // 11) % len(pool)]
        controls.append({"t": at(5), "says": e["says"], "cue": e.get("cue") or "", "case": e.get("case") or "", "control": "said elsewhere"})
    if general:
        said, why = general[(h // 13) % len(general)]
        controls.append({"t": at(7), "says": said, "cue": "", "case": why, "control": "said to anyone"})
    listed = list(moves)
    for n, c in enumerate(controls):
        listed.insert((h // (3 + 4 * n)) % (len(listed) + 1), c)
    return listed


def readers(llm):
    """-> (the writer's models, which these questions never go to; the cheap models that watch video and can be asked now).
    The flash models are the writer's (twenty answers a day each): a stretch goes to the flash-lite models only, as the steps question does."""
    models = getattr(llm, "gemini_models", None)
    writers = [m for m in (models(False) if models else []) if "lite" not in m]
    ask = getattr(llm, "wait_until_askable", None) or llm.askable     # a model that only rests for a minute is waited for
    return writers, ask(video=True, avoid=writers)


def read_stretch(llm, yid, talk, start, end, elsewhere=(), tries=0, read=None, check=None, false=None, kinds=None, what="TALK", needs_case=False, general=None):
    """One stretch read by one model and checked by a different one. Two questions at most.
    -> {"start", "end", "status", "reader", "checker", "proposed", "kept": [...], ...}; status 'read' moves the talk on.
    read, check, false, kinds, what: another reading's own questions, controls and kinds (for_whom.py reads lessons with this reader).
    needs_case: True, or the reading's own sieve (move, talk) -> None to keep the statement, else the name under which it is counted
    and dropped before any checker sees it. general: see with_the_controls."""
    read, check = read or READ, check or CHECK
    ask = dict(strong=False, temperature=0.1, max_tokens=3000, video_url="https://www.youtube.com/watch?v=%s" % yid, video_seconds=end - start, video_start=start)
    where = "THE %s: %s (channel: %s).\nTHE STRETCH: from %s to %s of the video." % (what, talk.get("title") or "", talk.get("channel") or "", clock(start), clock(end))
    out = {"start": start, "end": end, "status": "no reader", "questions": 0}
    writers, able = readers(llm)
    if not able:                                             # nobody can be asked now (16 December 2026: the second night of one day found the
        return out                                           # cheap models spent, and 15 and 23 stretches were counted as asked): not a question
    alive = getattr(llm, "alive", None)
    if alive and len(alive(video=True, avoid=writers)) < 2:  # one model alone cannot check its own reading: nothing is asked
        out["status"] = "no second reader"
        return out
    answer = llm.json(read, where, avoid=writers or None, **ask)
    out["questions"] = 1
    reader = getattr(llm, "last_model", None)
    if not isinstance(answer, dict) or not reader:
        return out
    moves, outside = moves_of(answer, start, end, kinds)
    if needs_case:                                           # for_whom.py: a statement that does not say whom it is done for is not a statement about a kind of person
        sieve = needs_case if callable(needs_case) else (lambda m, _talk: None if m["case"] else "without_the_learner_named")
        named, dropped = [], Counter()
        for m in moves:
            why = sieve(m, talk)
            if why:
                dropped[why] += 1
            else:
                named.append(m)
        out["without_the_learner_named"] = 0
        out.update(dropped)
        moves = named
    out.update(reader=reader, proposed=len(moves), outside_the_stretch=outside, kept=[], limits=" ".join(str(answer.get("limits") or "").split())[:240],
               speakers=[{"name": a_name(s.get("name")), "role": str(s.get("role") or "").strip().lower()[:40]} for s in answer.get("speakers") or [] if isinstance(s, dict) and a_name(s.get("name"))][:8],
               people_of_the_craft=[a_name(n.get("name")) for n in answer.get("people_of_the_craft") or []
                                    if isinstance(n, dict) and a_name(n.get("name")) and any(r in str(n.get("called") or "").lower() for r in CRAFT_ROLES)][:12])
    if answer.get("made_for"):                               # a lesson's reader says whom the lesson is for (for_whom.py)
        out["made_for"] = " ".join(str(answer["made_for"]).split())[:160]
    if not moves:
        out["status"] = "read"                               # the stretch says nothing about how movement is taught: nothing to check
        return out
    if not (getattr(llm, "wait_until_askable", None) or llm.askable)(video=True, avoid=writers + [reader]):
        out["status"] = "no second reader"
        return out
    listed = with_the_controls(yid, start, moves, elsewhere, tries, false, general)
    statements = "\n".join("%d. [%s] %s%s%s" % (n, m["t"], m["says"], (" (the cue given: %s)" % m["cue"]) if m["cue"] else "", (" (about: %s)" % m["case"]) if m["case"] else "")
                           for n, m in enumerate(listed, 1))
    out["questions"] = 2
    verdicts = llm.json(check, where + "\n\nTHE STATEMENTS:\n" + statements, avoid=writers + [reader], **ask)
    checker = getattr(llm, "last_model", None)
    if not isinstance(verdicts, dict) or not checker or checker == reader:
        out["status"] = "no second reader"
        return out
    said = {}
    for v in verdicts.get("verdicts") or []:
        if isinstance(v, dict) and str(v.get("n")).isdigit():
            said[int(v["n"])] = str(v.get("verdict") or "").strip().lower()
    out["checker"] = checker
    fooled = [m["control"] for n, m in enumerate(listed, 1) if m.get("control") and said.get(n) == "said"]
    out["controls"] = [m["control"] for m in listed if m.get("control")]
    if fooled or len(said) < len(listed):                    # yes to a control, or statements left unanswered: this checker's word is worth nothing tonight
        out["status"] = ("the checker failed the control: " + ", ".join(fooled)) if fooled else "the checker did not answer every statement"
        return out
    real = [(n, m) for n, m in enumerate(listed, 1) if not m.get("control")]
    out["kept"] = [dict(m, reader=reader, checker=checker) for n, m in real if said.get(n) == "said"]
    out.update(status="read", not_said=sum(1 for n, m in real if said.get(n) == "not said"), said_otherwise=sum(1 for n, m in real if said.get(n) == "otherwise"),
               said_to_anyone=sum(1 for n, m in real if said.get(n) == "to anyone"))
    return out


def order(store, readings):
    """Which talk is read next: the owner's named person first, a talk already begun before a new one, then as found."""
    def key(item):
        yid, t = item
        rec = readings.get(yid) or {}
        return (0 if is_hers(t) else 1, 0 if rec.get("read_to") else 1, str(t.get("found_at") or ""), yid)
    waiting = [(yid, t) for yid, t in store["talks"].items() if t.get("seconds") and not t.get("gone") and (readings.get(yid) or {}).get("read_to", 0) < t["seconds"]]
    return [yid for yid, _ in sorted(waiting, key=key)]


def read_a_talk(llm, yid, talk, rec, budget, day, rep, others=(), far=None, **how):
    """Read stretches of one talk until the budget of questions is spent or the talk ends. -> questions asked.
    others: statements kept from other talks, from which a control is taken. far: how many seconds away a statement of the SAME
    talk must be to serve as a control (a lesson repeats itself: for_whom.py takes none). how: another reading's own questions."""
    apart = FAR if far is None else far
    asked = 0
    rec.setdefault("stretches", [])
    rec.setdefault("moves", [])
    rec.setdefault("tries", {})
    while asked + 2 <= budget and rec.get("read_to", 0) < talk["seconds"]:
        start = int(rec.get("read_to", 0))
        end = min(talk["seconds"], start + STRETCH)
        if talk["seconds"] - end < 60:                       # a last minute is read with the stretch before it
            end = talk["seconds"]
        away = [m for m in rec["moves"] if abs(int(m.get("stretch", 0)) - start) >= apart]
        got = read_stretch(llm, yid, talk, start, end, list(others) + away, int(rec["tries"].get(str(start)) or 0), **how)
        questions = got.pop("questions", 1)
        if not questions:                                    # nobody could be asked: nothing is written, the stretch waits for a night with a reader
            rep.inc("stretches_nobody_could_be_asked")
            break
        asked += questions
        got["on"] = day
        rep.inc("stretches_asked")
        if got["status"] == "read":
            rec["read_to"] = end
            rec["moves"] += [dict(m, stretch=start) for m in got.get("kept") or []]
            for key in ("speakers", "people_of_the_craft"):
                have = rec.setdefault(key, [])
                for x in got.get(key) or []:
                    if x not in have:
                        have.append(x)
            rep.inc("stretches_read")
            rep.inc("moves_proposed", got.get("proposed", 0))
            rep.inc("moves_kept_tonight", len(got.get("kept") or []))
            rep.inc("moves_the_checker_did_not_find", got.get("not_said", 0) + got.get("said_otherwise", 0))
            rep.inc("moves_said_to_anyone", got.get("said_to_anyone", 0))
            rep.inc("moves_without_the_learner_named", got.get("without_the_learner_named", 0))
            rep.inc("moves_that_only_repeat_the_title", got.get("only_the_title", 0))
            rec["stretches"].append({k: v for k, v in got.items() if k not in ("kept", "speakers", "people_of_the_craft")})
        else:
            rep.inc("stretches_not_read")
            if got["status"].startswith("the checker failed the control"):
                rep.inc("control_failed")
            # a night on which nobody could be asked is not a try: the stretch waits. A try is a reading that a checker could not stand behind
            tries = int(rec["tries"].get(str(start)) or 0) + (1 if got["status"].startswith("the checker") else 0)
            rec["tries"][str(start)] = tries
            rec["stretches"] = rec["stretches"][-60:] + [{k: v for k, v in got.items() if k not in ("kept", "speakers", "people_of_the_craft")}]
            if tries >= TRIES:                               # left behind, and said: the talk goes on from the next stretch
                rec["read_to"] = end
                rec.setdefault("left_unread", []).append([start, end])
            break
    return asked


# ------------------------------------------------------------------ what is written for an agent
def build(store, readings):
    talks, people = store["talks"], roster(readings)
    live = OrderedDict((yid, t) for yid, t in talks.items() if not t.get("gone"))
    by_kind = OrderedDict((k, []) for k in KINDS)
    rows = []
    for yid, t in live.items():
        rec = readings.get(yid) or {}
        for m in rec.get("moves") or []:
            by_kind[m["kind"]].append(OrderedDict((("says", m["says"]), ("cue", m.get("cue") or None), ("who", m.get("who") or None), ("case", m.get("case") or None),
                                                   ("talk", yid), ("t", m["t"]), ("read_by", m.get("reader")), ("checked_by", m.get("checker")))))
        rows.append(OrderedDict((("youtube_id", yid), ("title", t.get("title")), ("channel", t.get("channel")), ("minutes", round((t.get("seconds") or 0) / 60) or None),
                                 ("minutes_read", round(min(rec.get("read_to", 0), t.get("seconds") or 0) / 60)), ("moves_kept", len(rec.get("moves") or [])),
                                 ("of_the_named_person", is_hers(t)), ("found_by", t.get("found_by")),
                                 ("left_unread", rec.get("left_unread") or None))))
    ended = lambda yid: (live[yid].get("seconds") or 0) > 0 and (readings.get(yid) or {}).get("read_to", 0) >= live[yid]["seconds"]
    hers = [yid for yid, t in live.items() if is_hers(t)]
    bearing = [m for k in THE_QUESTION for m in by_kind[k]]
    counts = OrderedDict((
        ("talks_found", len(live)), ("talks_read_to_the_end", sum(1 for yid in live if ended(yid))),
        ("talks_begun", sum(1 for yid in live if (readings.get(yid) or {}).get("read_to", 0) > 0 and not ended(yid))),
        ("talks_not_begun", sum(1 for yid in live if not (readings.get(yid) or {}).get("read_to", 0))),
        ("minutes_found", round(sum(t.get("seconds") or 0 for t in live.values()) / 60)),
        ("minutes_read", round(sum(min((readings.get(yid) or {}).get("read_to", 0), t.get("seconds") or 0) for yid, t in live.items()) / 60)),
        ("moves_kept", sum(len(v) for v in by_kind.values())), ("speakers_a_move_is_kept_from", len({m["who"] for v in by_kind.values() for m in v if m["who"]})),
        ("talks_of_the_named_person", len(hers)), ("of_them_read_to_the_end", sum(1 for yid in hers if ended(yid))),
        ("people_of_the_craft", len(people)), ("of_them_searched_for", sum(1 for p in people.values() if p["searched_for"])),
        ("talks_whose_video_is_gone", sum(1 for t in talks.values() if t.get("gone")))))
    out = OrderedDict()
    out["contract"] = CONTRACT
    out["what_this_is"] = ("What movement directors and movement coaches say about how movement is taught, read from their talks. Each move is what ONE talk says at the minute given, "
                           "written in a reader's own words by one model and confirmed against the same stretch of the video by a second. Nothing here is joined across talks into a rule.")
    out["asked_by"] = "the owner, 30 November and 14 December 2026: learn from the movement director he named, and from the people of her craft, how movement is taught"
    out["the_question"] = OrderedDict((("says", "How is movement taught so that it is neither mechanical nor without form; how is a dance with no fixed steps taught"),
                                       ("kinds_that_bear_on_it", list(THE_QUESTION)), ("moves_that_bear_on_it", len(bearing)), ("from_talks", len({m["talk"] for m in bearing})),
                                       ("by_speakers", len({m["who"] for m in bearing if m["who"]})), ("answered", False),
                                       ("note", "A session reads these moves and says what they amount to. Until one has, this stands unanswered.")))
    out["counts"] = counts
    out["kinds"] = KINDS
    out["by_kind"] = OrderedDict((k, v) for k, v in by_kind.items() if v)
    out["talks"] = rows
    out["people"] = list(people.values())
    out["not_read_by_anything"] = ["interviews in writing (newspapers, magazines, sites)", "podcasts that are sound only and stand on other platforms", "seminars and workshops with no public recording",
                                   "posts on social platforms", "books of the craft"]
    return out


def run(root=".", llm=None, search=None, look_up=None):
    from .common import Report, jload, jsave, today
    rep, day = Report("craft"), today()
    store = load(root)
    rep.inc("talks_taken_from_the_mentors_research", take_in_the_topic(root, store, day))
    readings = OrderedDict((yid, r) for yid in store["talks"] for r in [reading(root, yid)] if r and r.get("version") == VERSION)       # a reading made under an older way of asking is made again
    try:
        if os.environ.get("CRAFT_OFFLINE") != "1":
            lengths(store, look_up)
            find(store, roster(readings), int(os.environ.get("CRAFT_SEARCHES", "2") or 0), day, rep, search, look_up)
            lengths(store, look_up)
    except Exception as e:                                   # a search that fails does not stop the reading
        rep.note("the search for talks failed: %s" % type(e).__name__)
    budget = int(os.environ.get("CRAFT_BUDGET", "8") or 0)
    if llm is None and budget:
        from .common import LLM
        llm = LLM()
    asked = 0
    if budget and getattr(llm, "enabled", False):
        for yid in order(store, readings):
            if asked + 2 > budget or not readers(llm)[1]:
                break
            rec = readings.get(yid) or {"youtube_id": yid, "version": VERSION}
            rec.update(title=store["talks"][yid].get("title"), channel=store["talks"][yid].get("channel"), seconds=store["talks"][yid]["seconds"])
            others = [m for other, r in readings.items() if other != yid for m in r.get("moves") or []]
            asked += read_a_talk(llm, yid, store["talks"][yid], rec, budget - asked, day, rep, others)
            readings[yid] = rec
            jsave(_p(root, "pedagogy", "craft", "%s.json" % yid), rec)
    elif budget:
        rep.note("no model can be asked: no talk was read tonight")
    jsave(_p(root, "pedagogy", "craft", "_talks.json"), store)
    out = build(store, readings)
    save_if_changed(_p(root, "public", "catalog", "craft.json"), out, day)
    for k, v in out["counts"].items():
        rep.inc(k, v)
    rep.inc("questions_asked", asked)
    rep.inc("moves_that_bear_on_the_owners_question", out["the_question"]["moves_that_bear_on_it"])
    c = out["counts"]
    rep.note("the craft: %d talks found (%d of the person the owner named), %d read to the end, %d of %d minutes read; %d moves kept from %d speakers" % (
        c["talks_found"], c["talks_of_the_named_person"], c["talks_read_to_the_end"], c["minutes_read"], c["minutes_found"], c["moves_kept"], c["speakers_a_move_is_kept_from"]))
    if llm is not None and hasattr(llm, "record"):
        llm.record(rep)
    return rep.finish()
