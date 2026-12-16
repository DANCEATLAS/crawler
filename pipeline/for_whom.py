"""Lessons made for a kind of person, read for what the teacher does because of who the learner is (15 December 2026).

The owner, 15 December 2026: "you have a database in which one learns how dance is taught, and there you need to build the
cut, in the most extreme way, of how to communicate with each client according to where he is, his wishes, his needs and
his abilities."

The mentor's research reads a lesson for how a dance is taught. It never asked a lesson made for people of seventy, for
children of five or for people who sit what its teacher does BECAUSE of who they are. This stage asks that, of the lessons
the teaching stage keeps under a topic made for a kind of person (teaching.FOR_PEOPLE) and whose own title says whom they
are for. It reads with the reader of craft.py: one cheap model watches ten minutes of the lesson and writes down what is
done for these learners; a different model is shown the statements with controls set among them (an invented one, and one
kept from a lesson made for another kind of person; since the third form also a thing a teacher says to any class) and says
of each whether the stretch shows it. A reading whose checker says yes to a control is thrown out.

The first form of the questions was read by eye on 16 December 2026 after its first run: 45 statements, every one confirmed
by the checker, and about half were how a step is done, said as to any class ("bend the knees slightly with every heel
movement" under safety). The second form asks of each statement whom it is done for, drops a statement that does not say,
and has the second model say whether a thing is done for these learners or said to anyone. The first readings are made again.

The second form was read by eye the same day after its first run (13 lessons, 102 minutes, 25 statements kept). How a step is
done was gone. About 15 of the 25 were what was asked for ("if the steps are too complicated, stay in one position and keep
moving", in a lesson for beginners; which dance fits the room, for a couple before their wedding). In 14 of the 25 the
reason written was no fact about the learners: a few of the teacher's own words ("we have two options", "it's up to you") or
a fact about the lesson ("all moves are low impact"), so the count "named no learner: 0" did not say what it seemed to. Four
only said who the lesson is for, one said a thing twice, and five were things said as to any class (a choice left open in a
step, stretch first, the room needed); of 26 statements the second model called one "to anyone". The third form: the reason
is one English sentence that begins "These learners" and is a fact about them; a statement whose reason does not begin so,
or whose words given are the title's own, is dropped before the check; the second model is told that a reason which is not about who the learners are makes a thing "to
anyone"; and a third control is set, a thing a teacher says to any class: a checker that calls it done for these learners
is not telling the two apart, and the reading is thrown out. The readings are made again.

Every night: the kind of person with the fewest minutes read goes first; a lesson begun is finished before a new one; the
first thirty minutes of a lesson are read. The cut itself (public/catalog/fit.json) is written by fit.py, later in the night.
Nothing is written about a kind of person that no lesson shows, and no rule of teaching is made by hand (T13).
"""
import os
from collections import Counter, OrderedDict

from . import craft

VERSION = 3                          # 16 December 2026, twice in one day: see above
MINUTES = 30                         # of one lesson: the first half hour says whom it is for and how these learners are met
TRIES = craft.TRIES
NEVER = 10 ** 9                      # no statement of the same lesson is set as a control: a teacher says the same thing twice in one class
KINDS = OrderedDict((
    ("to_begin", "what these learners are told they need, or do not need, in order to begin: room, shoes, equipment, a partner, having danced before. That the lesson is for them is known from its title and is never a move"),
    ("first_words", "how these learners are met before any step: what is said to them first"),
    ("because_of_who", "what the teacher does, changes or leaves out because of who the learners are, with the reason if one is given"),
    ("safety", "what these learners are told to watch, to avoid or to stop at for the sake of their BODY: pain, strain, falling, breath. Never a correction of how a step looks"),
    ("pace_and_rest", "how fast it goes for them, how often a thing is repeated, when they rest"),
    ("when_it_is_hard", "what is offered when a thing is hard for them: another way, a smaller version, a support"),
    ("their_choice", "what is left to the learner to choose: how far, how big, sitting or standing, stopping"),
    ("about_them", "what the teacher tells these learners about themselves as dancers: what they can do, what does not matter"),
    ("in_front_of_others", "what these learners are told about being seen by other people or dancing near them: at a party, at their wedding, in a class"),
    ("what_they_come_for", "what the teacher says these learners come for, or what the lesson promises them"),
))
# statements no lesson makes, each under a reason as the true ones carry: a control without one would be told apart by that alone
FALSE = (("The teacher tells the learners to hold their breath through every step so that they keep their balance.", "These learners lose their balance easily."),
         ("The teacher says that anyone who cannot do the first step within a minute should stop the lesson and not come back.", "These learners are slow to pick up a step."),
         ("The teacher asks the learners to keep their eyes closed for the whole lesson.", "These learners are shy of being seen."),
         ("The teacher says the lesson must be done without any music for the first month.", "These learners have never danced."),
         ("The teacher tells the learners never to repeat a step they got wrong.", "These learners are discouraged by their mistakes."))
# what a teacher says to any class, each under a reason that says nothing of who the learners are: the third control
GENERAL = (("The teacher counts the beats aloud while showing the step.", "These learners are following the count."),
           ("The teacher tells the learners which foot the step begins with.", "These learners are learning the step."),
           ("The teacher shows the same step again on the other side.", "These learners are learning the step."),
           ("The teacher names the step before showing it.", "These learners are told what the step is called."),
           ("The teacher tells the learners to keep in time with the music.", "These learners are dancing to the music."))
OPENS = "these learners "            # how the reason of a statement begins: a sentence about the learners, never the teacher's words

READ = """You are watching one stretch of an online dance lesson whose own title says it is made for a particular kind of learner. It is studied for the design of an AI dance mentor that must speak with each person according to where they are, what they wish, what they need and what they can do.

Write down ONLY what the teacher does or says BECAUSE OF WHO THESE LEARNERS ARE. Each thing is one "move". Rules:
- How a step is done, counted, timed or made to look good is NOT a move, however it is said: "bend the knees with every heel movement", "turn the torso toward the moving foot", "alternate the feet" are said to any class. Leave them out.
- A move is something that would be different, or missing, in a class for other people: how they are met; what they need or do not need in order to begin; what is made smaller, slower, shorter or left out for them; what they may choose because of who they are; what they are told to take care of in their body; what they are told about themselves; what they are promised.
- That the lesson is for these learners is known from its title. "This lesson is for beginners", "anybody can do this" are NOT moves: leave them out.
- A choice the teacher leaves open in a step ("start with either foot", "feet open or closed, it is up to you") is a move only when the lesson gives a reason that lies in who the learners are.
- "case": ONE plain sentence IN ENGLISH that begins with the words "These learners" and states the fact about them that makes the teacher do or say this: their age, their body, what they have or have not done before, how they feel, where they will dance, what they come for. Examples: "These learners have never danced." "These learners may have knees that hurt." "These learners are sitting." "These learners feel silly when they dance." It is a fact about the learners that the lesson itself gives or plainly shows, NEVER the teacher's words repeated and never a description of the step. A thing for which you cannot write this sentence is not a move: leave it out.
- Only what is said or shown in this stretch. Nothing from what you know of such learners or of teaching. If the stretch shows nothing done for these learners in particular, return an empty list: that is a good answer.
- "t": the minute and second where it is said or done, as "m:ss" counted from the start of the WHOLE video.
- "who": "".
- "kind": exactly one of the kinds listed below.
- "says": one or two sentences IN YOUR OWN WORDS, concrete: what the teacher does or says for these learners, and the reason when the teacher gives one.
- "cue": the few words the teacher gives them, when a few words carry it (at most %d); else "".
- At most %d moves, and fewer is better.
Also give "made_for": who the teacher or the title says the lesson is for, in a few words; "" when neither says.

THE KINDS:
%s

Answer in JSON only: {"made_for": "", "moves": [{"t": "", "who": "", "kind": "", "says": "", "cue": "", "case": "These learners ..."}], "limits": "what this stretch does not show, in one sentence"}""" % (
    craft.CUE_WORDS, craft.MOVES_A_STRETCH, "\n".join("- %s: %s" % kv for kv in KINDS.items()))

CHECK = """You are watching one stretch of an online dance lesson made for a particular kind of learner. Someone wrote down things they believe the teacher does or says in this stretch BECAUSE OF WHO THE LEARNERS ARE; after each, in brackets, the fact about the learners that is said to be the reason. Some are wrong, and at least one is. For each numbered statement give one verdict, judged near the minute given:
- "said": the stretch shows this, AND the reason in brackets is a fact about who these learners are (their age, their body, what they have done before, how they feel, where they will dance, what they come for) that the lesson itself gives or plainly shows.
- "to anyone": the stretch shows this, but a teacher would say or do it in any class: it is how a step is done, counted, named, repeated or chosen, or the reason in brackets says nothing of who these learners are ("they are learning the step", "they have two options").
- "not said": the stretch does not show this, or shows the opposite.
- "otherwise": the stretch shows something close, and the statement gets an important part wrong: what is done, the reason given, or the learners it is meant for.
A statement may be true of this teacher, or shown in another part of the same lesson or in another lesson, and still not be in THIS stretch: then it is "not said".
Judge only by this stretch of the video, never by what you know of teaching or of such learners.
Answer in JSON only: {"verdicts": [{"n": 1, "verdict": "said"}]}"""


def sieve(move, lesson):
    """A statement proposed by the reader, before any checker sees it -> None to keep it, else the name it is counted and dropped under.
    Read by eye on 16 December 2026: a reason that was a few of the teacher's own words, and statements that only repeated the title."""
    case = " ".join(str(move.get("case") or "").lower().split())
    if not case.startswith(OPENS):
        return "without_the_learner_named"
    cue, title = (" ".join(str(x or "").lower().split()) for x in (move.get("cue"), (lesson or {}).get("title")))
    if len(cue.split()) >= 2 and cue in title:
        return "only_the_title"
    return None


HOW = dict(read=READ, check=CHECK, false=FALSE, kinds=KINDS, what="LESSON", far=NEVER, needs_case=sieve, general=GENERAL)
THEIRS = ("to_begin", "because_of_who", "safety")          # the kinds of statement that belong to one kind of learner: only these are set as a control in a lesson made for another


def _p(root, *parts):
    return os.path.join(root, *parts)


def load(root):
    from .common import jload
    store = jload(_p(root, "pedagogy", "for_whom", "_lessons.json"), {}) or {}
    store.setdefault("talks", OrderedDict())              # the name the reader of craft.py gives to what it reads
    return store


def reading(root, yid):
    from .common import jload
    return jload(_p(root, "pedagogy", "for_whom", "%s.json" % yid), None)


def take_in(store, topics, day, not_lessons=()):
    """The lessons the teaching stage keeps under a topic made for a kind of person, whose own title says whom they are for.
    not_lessons: videos the mentor's research watched and found to be no lesson (a music set, a trailer).
    -> (taken in tonight, kept under such a topic and not taken: the title does not say so)."""
    from . import teaching
    new = unsaid = 0
    theirs = OrderedDict()                                         # lesson -> (the topics it is kept under, the kinds of person its title names), as the research stands tonight
    for slug in teaching.MADE_FOR:
        for l in ((topics or {}).get(slug) or {}).get("lessons") or []:
            yid = l.get("youtube_id")
            if not yid or yid in not_lessons:
                continue
            kinds = teaching.kinds_named(slug, l.get("title"))
            if not kinds:
                unsaid += 1
                continue
            under, named = theirs.setdefault(yid, ([], []))
            under.append(slug)
            named += [k for k in kinds if k not in named]
            if yid not in store["talks"]:
                store["talks"][yid] = {"title": l.get("title") or "", "channel": l.get("channel") or "", "topics": [], "kinds": [], "praise": int(l.get("pos") or 0), "taken_in": day}
                new += 1
    for yid, (under, named) in theirs.items():
        store["talks"][yid].update(topics=under, kinds=named)
    for yid in [y for y in store["talks"] if y not in theirs]:       # kept before under a looser rule, or found since to be no lesson: it is nobody's lesson
        del store["talks"][yid]
    return new, unsaid


def upto(lesson):
    return min(int(lesson.get("seconds") or 0), MINUTES * 60)


def minutes_read(store, readings):
    """Seconds of lessons read so far, by kind of person."""
    out = Counter()
    for yid, r in readings.items():
        for k in (store["talks"].get(yid) or {}).get("kinds") or []:
            out[k] += int(r.get("read_to") or 0)
    return out


def order(store, readings, skip=()):
    """Which lesson is read next: the kind of person with the least read comes first; a lesson begun before a new one; then the most praised."""
    read = minutes_read(store, readings)
    waiting = [(yid, t) for yid, t in store["talks"].items() if yid not in skip and t.get("seconds") and not t.get("gone") and t.get("kinds")
               and (readings.get(yid) or {}).get("read_to", 0) < upto(t)]
    key = lambda item: (min(read[k] for k in item[1]["kinds"]), 0 if (readings.get(item[0]) or {}).get("read_to") else 1, -int(item[1].get("praise") or 0), item[0])
    return [yid for yid, _ in sorted(waiting, key=key)]


def of_others(store, readings, yid):
    """Statements kept from lessons made for OTHER kinds of person, of the kinds that belong to their learners: a control is taken from them."""
    mine = set((store["talks"].get(yid) or {}).get("kinds") or [])
    return [m for other, r in readings.items() if other != yid and not mine & set((store["talks"].get(other) or {}).get("kinds") or [])
            for m in r.get("moves") or [] if m.get("kind") in THEIRS]


def counts(store, readings):
    from . import teaching
    lessons = {yid: t for yid, t in store["talks"].items() if not t.get("gone")}
    read = minutes_read(store, readings)
    kinds = sorted({k for ks in teaching.MADE_FOR.values() for k in ks})
    with_a_lesson = {k for t in lessons.values() for k in t.get("kinds") or []}
    c = OrderedDict()
    c["lessons_made_for_a_kind_of_person"] = len(lessons)
    c["lessons_begun"] = sum(1 for yid in lessons if (readings.get(yid) or {}).get("read_to"))
    c["lessons_read_as_far_as_they_are_read"] = sum(1 for yid, t in lessons.items() if t.get("seconds") and (readings.get(yid) or {}).get("read_to", 0) >= upto(t))
    c["minutes_read"] = sum(int((readings.get(yid) or {}).get("read_to") or 0) for yid in lessons) // 60
    c["minutes_to_read"] = sum(upto(t) for t in lessons.values()) // 60
    c["statements_kept"] = sum(len((readings.get(yid) or {}).get("moves") or []) for yid in lessons)
    c["kinds_of_person_searched_for"] = len(kinds)
    c["kinds_with_a_lesson"] = len(with_a_lesson)
    c["kinds_with_a_lesson_read"] = sum(1 for k in kinds if read[k])
    return c, [k for k in kinds if k not in with_a_lesson]


def run(root=".", llm=None, look_up=None):
    from .common import Report, jload, jsave, today
    rep, day = Report("for_whom"), today()
    store = load(root)
    from . import teaching
    not_lessons = {m.get("youtube_id") for m in teaching._records(_p(root, teaching.METHODS_DIR)).values() if isinstance(m, dict) and m.get("status") == "not_a_lesson"}
    new, unsaid = take_in(store, (jload(_p(root, "pedagogy", "foundation_lessons.json"), {}) or {}).get("topics") or {}, day, not_lessons)
    rep.inc("lessons_taken_in", new)
    rep.inc("lessons_under_such_a_topic_whose_title_does_not_say_whom_they_are_for", unsaid)
    readings = OrderedDict((yid, r) for yid in store["talks"] for r in [reading(root, yid)] if r and r.get("version") == VERSION)
    try:
        if os.environ.get("FOR_WHOM_OFFLINE") != "1":
            craft.lengths(store, look_up)
    except Exception as e:                                   # the length of a lesson not learned tonight: the lesson waits
        rep.note("the lengths of the lessons could not be asked: %s" % type(e).__name__)
    budget = int(os.environ.get("FOR_WHOM_BUDGET", "12") or 0)
    if llm is None and budget:
        from .common import LLM
        llm = LLM()
    asked, tried = 0, set()
    if budget and getattr(llm, "enabled", False):
        while asked + 2 <= budget and craft.readers(llm)[1]:
            waiting = order(store, readings, tried)
            if not waiting:
                break
            yid = waiting[0]
            tried.add(yid)                                   # one lesson is opened once a night: the next question goes to the kind of person now least read
            lesson = dict(store["talks"][yid], seconds=upto(store["talks"][yid]))
            rec = readings.get(yid) or {"youtube_id": yid, "version": VERSION}
            rec.update(title=lesson.get("title"), channel=lesson.get("channel"), seconds=lesson["seconds"], kinds=list(lesson.get("kinds") or []), topics=list(lesson.get("topics") or []))
            # ten minutes of one lesson, then the next lesson: the night goes round the kinds of person before it goes deep into one
            asked += craft.read_a_talk(llm, yid, lesson, rec, min(budget - asked, 2), day, rep, of_others(store, readings, yid), **HOW)
            said = [s.get("made_for") for s in rec.get("stretches") or [] if s.get("made_for")]
            if said:
                rec["made_for"] = said[0]
            readings[yid] = rec
            jsave(_p(root, "pedagogy", "for_whom", "%s.json" % yid), rec)
    elif budget:
        rep.note("no model can be asked: no lesson was read tonight")
    jsave(_p(root, "pedagogy", "for_whom", "_lessons.json"), store)
    c, without = counts(store, readings)
    for k, v in c.items():
        rep.inc(k, v)
    rep.inc("questions_asked", asked)
    rep.note("lessons made for a kind of person: %d kept (%d of %d kinds have one), %d of %d minutes read, %d statements kept; no lesson yet for: %s" % (
        c["lessons_made_for_a_kind_of_person"], c["kinds_with_a_lesson"], c["kinds_of_person_searched_for"], c["minutes_read"], c["minutes_to_read"], c["statements_kept"], ", ".join(without) or "none"))
    if llm is not None and hasattr(llm, "record"):
        llm.record(rep)
    return rep.finish()
