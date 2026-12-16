"""Lessons made for a kind of person (teaching.FOR_PEOPLE, for_whom.py, 15 December 2026): they are searched for in their own
turn, each kind's first search before any kind's second; a video is kept when its own title says whom it is for and learners
praise it; such a lesson is read by one model and checked by a different one; the kind of person least read goes first."""
import datetime as dt
import json
import os
import unittest
from unittest import mock

from . import fit
from . import for_whom as W
from . import returns
from . import teaching
from .test_checklist import Base

SENIORS = {"youtube_id": "SENIORS0001", "title": "Gentle Dance Class for Seniors | 30 minutes", "channel": "A Studio", "pos": 9}
NOT_SAID = {"youtube_id": "NOTSAID0001", "title": "Motown follow along", "channel": "A Gym", "pos": 30}
KIDS = {"youtube_id": "KIDS0000001", "title": "Dance Class for Kids ages 5 to 8", "channel": "A School", "pos": 4}
A_SET = {"youtube_id": "ASET0000001", "title": "ECSTATIC DANCE deep house journey", "channel": "A DJ", "pos": 50}
TOPICS = {"older-beginners": {"lessons": [SENIORS, NOT_SAID]}, "children": {"lessons": [KIDS]}, "arriving": {"lessons": [A_SET]}}
MOVES = [{"t": "0:20", "who": "", "kind": "to_begin", "says": "The teacher says that people over sixty who have not danced for years need no experience and no special shoes to begin.", "cue": "", "case": "These learners are over sixty and have not danced for years."},
         {"t": "3:10", "who": "", "kind": "safety", "says": "The teacher tells them to keep a chair beside them and to hold its back whenever they turn.", "cue": "hold the chair", "case": "These learners may be unsure of their balance."},
         {"t": "2:00", "who": "", "kind": "a kind nobody listed", "says": "A statement of a kind that is not among the kinds this reading asks for.", "cue": "", "case": "These learners are of some kind."},
         # the reason is a few of the teacher's own words and no fact about the learners: it never reaches the checker
         {"t": "4:00", "who": "", "kind": "pace_and_rest", "says": "The teacher counts the step slowly, eight counts at a time, before the music is put on.", "cue": "", "case": "eight counts at a time"},
         {"t": "5:00", "who": "", "kind": "safety", "says": "The teacher tells them to bend the knees slightly with every heel movement so the legs do not look stiff.", "cue": "", "case": "These learners are older people."},
         # the words given are the title's own: that the lesson is for them is known already
         {"t": "0:05", "who": "", "kind": "to_begin", "says": "The teacher says that this gentle class is made for seniors and that they are welcome.", "cue": "class for seniors", "case": "These learners are seniors and are welcome."}]
FOR_KIDS = [{"t": "1:00", "who": "", "kind": "first_words", "says": "The teacher greets the children by asking each of them to show the biggest jump they have, before anything is taught.", "cue": "show me your jump", "case": "These learners are small children."}]
LENGTHS = {"SENIORS0001": 2400, "KIDS0000001": 500}


def honest(not_said=()):
    def answer(user):
        lines = [l for l in user.split("THE STATEMENTS:\n", 1)[1].splitlines() if l.strip()]
        return {"verdicts": [{"n": n, "verdict": "not said" if any(f in l for f, _ in W.FALSE) or any(w in l for w in not_said)
                              else "to anyone" if "bend the knees" in l or any(g in l for g, _ in W.GENERAL) else "said"}
                             for n, l in enumerate(lines, 1)]}
    return answer


class Watchers:
    def __init__(self, read=None, check=None, names=("lite-a", "lite-b")):
        # the checker is honest: in the children's lesson it does not find what was said to the older people
        self.read, self.names, self.enabled, self.last_model, self.asked = read, names, True, None, []
        self.check = check or (lambda user: honest(("over sixty", "hold its back") if "for Kids" in user else ())(user))

    def gemini_models(self, strong=False):
        return list(self.names) + ["flash-of-the-writer"]

    def askable(self, video=False, avoid=None, **_):
        return [n for n in self.names if n not in (avoid or [])]

    def json(self, system, user, avoid=None, **kw):
        able = self.askable(avoid=avoid)
        reading = system == W.READ
        self.asked.append(("read" if reading else "check", kw.get("video_url", "")[-11:], kw.get("video_start"), user))
        answer = (self.read or ({"moves": FOR_KIDS, "limits": ""} if "for Kids" in user else {"made_for": "people over sixty", "moves": MOVES, "limits": ""})) if reading else self.check(user)
        self.last_model = able[0] if able else None
        return answer if able else None

    def record(self, rep):
        pass


class Search(unittest.TestCase):
    def test_each_kind_of_person_has_its_first_search_before_any_has_its_second(self):
        pool = teaching.people_searches()
        with_searches = [slug for slug, _, _, _, qs in teaching.FOR_PEOPLE if qs]
        self.assertEqual([slug for slug, _ in pool[:len(with_searches)]], with_searches)
        self.assertEqual(len(pool), sum(len(qs) for _, _, _, _, qs in teaching.FOR_PEOPLE))
        kinds = {k for ks in fit.KINDS.values() for k in ks}
        named = {k for ks in teaching.MADE_FOR.values() for k in ks}
        self.assertEqual((named - kinds, sorted(kinds - named)), (set(), ["roots"]))                       # every kind of person but one has a topic; the one is said in fit.NOT_DONE
        self.assertIn("roots", fit.NOT_DONE[0])
        self.assertTrue(all(any(slug == s for s, _, _ in teaching.FOUNDATIONS) for slug in teaching.MADE_FOR))   # each topic has a name beside the other topics
        self.assertEqual([q for slug, _, qs in teaching.FOUNDATIONS if slug.startswith("for-") for q in qs], [])   # and is searched in its own turn only

    def test_a_video_is_kept_when_its_own_title_says_whom_it_is_for_and_learners_praise_it(self):
        pool = teaching.people_searches()
        found = {pool[0][1]: ["BACK0000001", "BACK0000002", "BACK0000003"], pool[1][1]: ["BACK0000001"]}
        facts = {"BACK0000001": "Returning to dance after 20 years | adult class", "BACK0000002": "Salsa basic step", "BACK0000003": "Back to dance after a long break"}
        praise = {"BACK0000001": ["thank you so much", "best teacher ever, so clear"], "BACK0000003": ["nice"]}
        asked = []
        with mock.patch.object(teaching, "ytdlp_search", lambda q, n=15: asked.append(q) or found.get(q, [])), \
             mock.patch.object(teaching, "video_facts", lambda ids, talk=False: [{"youtube_id": i, "title": facts[i], "channel": "c", "comments": 5} for i in ids]), \
             mock.patch.object(teaching, "fetch_comments", lambda yid, n=60: praise.get(yid, [])):
            store, state = {}, {"videos_seen": ["OLD00000001"], "foundation_search": 64}
            self.assertEqual(teaching.discover_people(store, state, 2, today=dt.date(2026, 12, 15)), 1)
        self.assertEqual(asked, [pool[0][1], pool[1][1]])
        kept = store["topics"][pool[0][0]]["lessons"]
        self.assertEqual([(l["youtube_id"], l["made_for"], l["found_at"], l["found_by"]) for l in kept], [("BACK0000001", ["coming_back"], "2026-12-15", pool[0][1])])
        self.assertEqual((state["people_search"], state["foundation_search"], "BACK0000002" in state["videos_seen"], "OLD00000001" in state["videos_seen"]), (2, 64, True, True))
        self.assertEqual([teaching.says_whom(s, t) for s, t in (("for-seated", "Chair dance for beginners"), ("for-seated", "Salsa basic step"), ("children", "キッズダンス 初心者"),
                                                               ("older-beginners", "Line dance 60+ easy"), ("nothing-such", "for seniors"))], [True, False, True, True, False])
        # the title must also say it is about dancing (read by eye on 16 December: a search for stage fright kept talks about speaking in public,
        # and the older search for seniors kept chair exercises); a first lesson may be named by its dance; ease in the body is also called movement
        self.assertEqual([teaching.says_whom(s, t) for s, t in (("for-a-stage", "7 Steps to Overcome Stage Fright"), ("for-a-stage", "Stage fright for dancers: what to do"),
                                                               ("older-beginners", "15-Minute Chair Exercises For Seniors"), ("older-beginners", "Chair Zumba for Seniors"),
                                                               ("for-fitness", "Fun, low impact workout for TOTAL beginners"), ("first-steps", "Forró do Zero (AULA 1) para iniciantes"),
                                                               ("arriving", "Mindful movement to let go"), ("for-seated", "Gentle movement in a chair"))],
                         [False, True, False, True, False, True, True, False])


class Named(unittest.TestCase):
    def test_a_title_that_says_who_the_learner_is_says_so_wherever_the_lesson_was_found(self):
        # read on 16 December 2026: the lesson for a couple before their wedding was found by a search for a party and stood under "an evening out"
        self.assertEqual(teaching.kinds_named("party", "Wedding First Dance Tutorial Video - The Basic Steps"), ("an_evening_out", "a_wedding"))
        self.assertEqual(teaching.kinds_named("older-beginners", "Latin Dance Workout for Beginners & Seniors // Fun 20 minute Cardio"), ("an_older_person", "first_time"))
        # words that are also in the names of songs and bands, or that say how a lesson feels, count only where the search itself was aimed at such a person
        self.assertEqual(teaching.kinds_named("first-steps", "Blinding Lights dance tutorial for beginners, slow, step by step | Seventeen"), ("first_time",))
        self.assertEqual(teaching.kinds_named("party", "Motown follow along"), ())
        # in the cut such a lesson stands under both kinds, and it is one lesson, read once
        wedding = {"youtube_id": "WEDDING0001", "title": "Wedding First Dance Tutorial Video - The Basic Steps", "channel": "A Studio", "pos": 5}
        reading = {"youtube_id": "WEDDING0001", "version": W.VERSION, "read_to": 540,
                   "moves": [{"t": "6:19", "kind": "their_choice", "says": "The teacher says which dance fits the room they will have.", "cue": "", "case": "These learners will dance at their own wedding.", "reader": "a", "checker": "b"}]}
        out = fit.build({}, {}, {}, {"party": {"lessons": [wedding]}}, {}, {"WEDDING0001": reading})
        K = {k["kind"]: k for k in out["kinds"]}
        c = out["counts"]
        self.assertEqual((K["a_wedding"]["witnesses"]["lessons_made_for_them"], K["an_evening_out"]["witnesses"]["lessons_made_for_them"], len(K["a_wedding"]["done_for_them"]), c["kinds_with_a_lesson_made_for_them"],
                          c["lessons_made_for_a_kind_of_person"], c["of_them_read_for_what_is_done_for_them"], c["minutes_of_them_read"], c["things_done_for_them_confirmed_by_a_second_model"]),
                         (1, 1, 1, 2, 1, 1, 9, 1))
        store = {"talks": {}}
        self.assertEqual(W.take_in(store, {"party": {"lessons": [wedding]}}, "2026-12-16"), (1, 0))
        self.assertEqual((store["talks"]["WEDDING0001"]["kinds"], store["talks"]["WEDDING0001"]["topics"]), (["an_evening_out", "a_wedding"], ["party"]))


class Night(Base):
    def night(self, root, llm, budget="4"):
        old = os.environ.get("FOR_WHOM_BUDGET")
        os.environ["FOR_WHOM_BUDGET"] = budget
        try:
            return W.run(root, llm, lambda ids: {i: {"title": "", "channel": "", "seconds": LENGTHS.get(i, 0), "views": 9, "embeddable": True, "music": False} for i in ids if i in LENGTHS})
        finally:
            os.environ.pop("FOR_WHOM_BUDGET", None) if old is None else os.environ.__setitem__("FOR_WHOM_BUDGET", old)

    def root(self):
        return self.folder(**{"pedagogy/foundation_lessons.json": {"topics": TOPICS}, "pipeline_state/runs.json": [],
                              "pedagogy/methods/ASET0000001.json": {"youtube_id": "ASET0000001", "status": "not_a_lesson"}})

    def test_a_lesson_is_read_by_one_model_and_checked_by_another_and_the_night_goes_round_the_kinds(self):
        root, llm = self.root(), Watchers()
        rec = self.night(root, llm)
        c = rec["counters"]
        self.assertEqual((rec["errors"], c["lessons_taken_in"], c["lessons_under_such_a_topic_whose_title_does_not_say_whom_they_are_for"], c["lessons_made_for_a_kind_of_person"]), ([], 2, 1, 2))   # the set of music is nobody's lesson
        self.assertEqual([(what, yid, start) for what, yid, start, _ in llm.asked], [("read", "SENIORS0001", 0), ("check", "SENIORS0001", 0), ("read", "KIDS0000001", 0), ("check", "KIDS0000001", 0)])
        with open(os.path.join(root, "pedagogy", "for_whom", "SENIORS0001.json"), encoding="utf-8") as fh:
            got = json.load(fh)
        self.assertEqual(([m["kind"] for m in got["moves"]], got["moves"][0]["reader"], got["moves"][0]["checker"], got["read_to"], got["seconds"], got["made_for"], got["kinds"]),
                         (["to_begin", "safety"], "lite-a", "lite-b", 600, 1800, "people over sixty", ["an_older_person"]))
        # the statement whose reason names no learner and the one that only repeats the title never reached the checker;
        # the one about how a step looks reached it and was said to be for any class
        first = got["stretches"][0]
        self.assertEqual((first["proposed"], first["without_the_learner_named"], first["only_the_title"], first["said_to_anyone"], c["moves_said_to_anyone"], c["moves_without_the_learner_named"],
                          c["moves_that_only_repeat_the_title"], got["version"]), (3, 1, 1, 1, 1, 1, 1, 3))
        self.assertNotIn("eight counts at a time", llm.asked[1][3])
        self.assertNotIn("made for seniors", llm.asked[1][3])
        self.assertEqual((c["statements_kept"], c["minutes_read"], c["minutes_to_read"], c["kinds_with_a_lesson"], c["kinds_with_a_lesson_read"], c["questions_asked"]), (3, 18, 38, 2, 2, 4))
        # among the children's statements three controls are set: an invented one, one kept from the older people's lesson (of a kind that belongs to its
        # learners), and a thing a teacher says to any class. The older people's lesson, read first, had no statement of another lesson: none was read yet
        statements = lambda user: [l for l in user.split("THE STATEMENTS:\n", 1)[1].splitlines() if l.strip()]
        general = lambda user: sum(any(g in l for g, _ in W.GENERAL) for l in statements(user))
        self.assertEqual((len(statements(llm.asked[1][3])), len(statements(llm.asked[3][3])), sum("over sixty" in l or "hold its back" in l for l in statements(llm.asked[3][3])),
                          general(llm.asked[1][3]), general(llm.asked[3][3])), (5, 4, 1, 1, 1))
        self.assertEqual(sorted(first["controls"]), ["invented", "said to anyone"])
        with open(os.path.join(root, "pedagogy", "for_whom", "KIDS0000001.json"), encoding="utf-8") as fh:
            kids = json.load(fh)
        self.assertEqual(([m["kind"] for m in kids["moves"]], kids["read_to"], sorted(kids["stretches"][0]["controls"])), (["first_words"], 500, ["invented", "said elsewhere", "said to anyone"]))
        # the next night the lesson not yet read to its end goes on from where it stopped (the children's lesson is read to its end)
        self.night(root, llm, budget="2")
        self.assertEqual([(what, yid, start) for what, yid, start, _ in llm.asked[4:]], [("read", "SENIORS0001", 600)])     # nothing in that stretch for these learners: nothing to check
        # the cut places what was kept under the kind of person the lesson is made for, with the minute it is said at
        out = fit.build({}, {}, {}, TOPICS, {"ASET0000001": {"status": "not_a_lesson"}}, {"SENIORS0001": got})
        K = {k["kind"]: k for k in out["kinds"]}
        older = K["an_older_person"]
        self.assertEqual((older["lessons_made_for_them"]["kept_under_the_topic"], older["lessons_made_for_them"]["whose_own_title_says_so"], older["lessons_made_for_them"]["read_for_what_is_done_for_them"],
                          older["lessons_made_for_them"]["minutes_read"], [d["what"] for d in older["done_for_them"]], older["done_for_them"][1]["url"], older["done_for_them"][1]["confirmed_by"], older["spoken_to_by"]),
                         (2, 1, 1, 10, ["to_begin", "safety"], "https://www.youtube.com/watch?v=SENIORS0001&t=190s", "lite-b", ["teachers"]))
        self.assertEqual(older["done_for_them"][1]["meant_for"], "These learners may be unsure of their balance.")
        self.assertEqual((K["a_child"]["witnesses"]["lessons_made_for_them"], K["a_child"]["done_for_them"], K["ease_of_mind"]["lessons_made_for_them"]["whose_own_title_says_so"],
                          out["counts"]["kinds_with_a_lesson_made_for_them"], out["counts"]["kinds_with_such_a_lesson_read"], out["counts"]["things_done_for_them_confirmed_by_a_second_model"]), (1, [], 0, 2, 1, 2))

    def test_a_night_with_nobody_to_ask_asks_nothing_and_writes_nothing(self):
        # 15 December 2026: the second night of one day found the cheap models spent; 23 stretches were counted as asked and 23 empty readings written
        root, llm = self.root(), Watchers(names=())
        rec = self.night(root, llm, budget="24")
        c = rec["counters"]
        self.assertEqual((llm.asked, c["questions_asked"], c.get("stretches_asked", 0), c["lessons_made_for_a_kind_of_person"], os.path.exists(os.path.join(root, "pedagogy", "for_whom", "SENIORS0001.json"))),
                         ([], 0, 0, 2, False))
        # a lesson kept before under a looser rule, or found since to be no lesson, leaves the store
        with open(os.path.join(root, "pedagogy", "for_whom", "_lessons.json"), encoding="utf-8") as fh:
            store = json.load(fh)
        store["talks"]["SPEAKING001"] = {"title": "7 Steps to Overcome Stage Fright", "channel": "x", "topics": ["for-a-stage"], "kinds": ["a_stage"], "seconds": 300}
        with open(os.path.join(root, "pedagogy", "for_whom", "_lessons.json"), "w", encoding="utf-8") as fh:
            json.dump(store, fh)
        rec = self.night(root, llm, budget="0")
        with open(os.path.join(root, "pedagogy", "for_whom", "_lessons.json"), encoding="utf-8") as fh:
            self.assertEqual(sorted(json.load(fh)["talks"]), ["KIDS0000001", "SENIORS0001"])

    def test_a_checker_that_says_yes_to_a_control_keeps_nothing(self):
        root = self.root()
        yes = lambda user: {"verdicts": [{"n": n, "verdict": "said"} for n, l in enumerate([l for l in user.split("THE STATEMENTS:\n", 1)[1].splitlines() if l.strip()], 1)]}
        rec = self.night(root, Watchers(check=yes), budget="2")
        with open(os.path.join(root, "pedagogy", "for_whom", "SENIORS0001.json"), encoding="utf-8") as fh:
            got = json.load(fh)
        self.assertEqual((got["moves"], got.get("read_to", 0), got["tries"], rec["counters"]["control_failed"], rec["counters"]["statements_kept"]), ([], 0, {"0": 1}, 1, 0))
        runs = [{"stage": "for_whom", "started": "2026-12-15T01:00:00Z", "counters": rec["counters"], "errors": []}]
        got = returns.measure(self.folder(**{"pipeline_state/runs.json": runs}), "2026-12-15")["stages"]["for_whom"]
        self.assertEqual(got["weak"], True)
        self.assertIn("1 readings thrown out by a control", got["says"])

    def test_a_checker_that_calls_a_thing_said_to_any_class_done_for_these_learners_keeps_nothing(self):
        # 16 December 2026, the second form read by eye: of 26 statements the second model called one "to anyone", and five choices
        # left open in a step stood among what is done for beginners. This checker refuses the invented statement and tells nothing else apart
        root = self.root()

        def lenient(user):
            lines = [l for l in user.split("THE STATEMENTS:\n", 1)[1].splitlines() if l.strip()]
            return {"verdicts": [{"n": n, "verdict": "not said" if any(f in l for f, _ in W.FALSE) else "said"} for n, l in enumerate(lines, 1)]}
        rec = self.night(root, Watchers(check=lenient), budget="2")
        with open(os.path.join(root, "pedagogy", "for_whom", "SENIORS0001.json"), encoding="utf-8") as fh:
            got = json.load(fh)
        self.assertEqual((got["moves"], got.get("read_to", 0), got["stretches"][-1]["status"], rec["counters"]["control_failed"], rec["counters"]["statements_kept"]),
                         ([], 0, "the checker failed the control: said to anyone", 1, 0))

    def test_the_reason_of_a_statement_is_a_sentence_about_the_learners(self):
        lesson = {"title": "20 Club Dance Moves ANYBODY Can Do in 2022"}
        self.assertEqual([W.sieve(m, lesson) for m in (
            {"case": "These learners have never danced.", "cue": "stay in one position"},
            {"case": "it's up to you", "cue": "totally up to you"},              # read on 16 December: the teacher's words where the reason should stand
            {"case": "we have two options", "cue": ""},
            {"case": "These learners", "cue": ""},
            {"case": "", "cue": ""},
            {"case": "These learners can be anybody at all.", "cue": "ANYBODY Can Do"})],
            [None, "without_the_learner_named", "without_the_learner_named", "without_the_learner_named", "without_the_learner_named", "only_the_title"])
        # the reader is asked for exactly this opening, and every control of the third kind carries it
        self.assertIn('begins with the words "These learners"', W.READ)
        self.assertTrue(all(case.lower().startswith(W.OPENS) and W.sieve({"case": case, "cue": ""}, lesson) is None for _, case in W.GENERAL + W.FALSE))
        self.assertIsNone(W.sieve({"case": "These learners sit.", "cue": ""}, lesson))


if __name__ == "__main__":
    unittest.main()
