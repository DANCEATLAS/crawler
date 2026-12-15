"""The craft of teaching movement (craft.py, 14 December 2026): a stretch of a movement director's talk is read by one model
and checked by a different one; a checker that says yes to the false statement keeps nothing; the talk of the person the
owner named is read first and a long talk goes on the next night; the people the talks name grow the search."""
import json
import os
import unittest

from . import craft as K
from . import returns
from .test_checklist import Base

HERS = {"youtube_id": "HERS0000001", "title": "Polly Bennett, movement coach, on how an actor learns to move", "channel": "A Podcast"}
PANEL = {"youtube_id": "PANEL000001", "title": "What is the role of a movement director? | Panel discussion", "channel": "A Festival", "found_at": "2026-11-30"}
MOVES = [{"t": "1:10", "who": "Polly Bennett", "kind": "exact_and_free", "says": "The entrances and where each person stands are fixed; how the body dances between them is left to the performer so that it stays easy.", "cue": "", "case": "a film"},
         {"t": "3:00", "who": "Polly Bennett", "kind": "image_or_cue", "says": "She asks the actor to imagine putting on a cape, and the chest lifts without being told to.", "cue": "put on a cape " * 9, "case": "an actor"},
         {"t": "55:00", "who": "Polly Bennett", "kind": "practice", "says": "A move whose minute lies far outside the stretch that was read tonight.", "cue": "", "case": ""},
         {"t": "2:00", "who": "x", "kind": "a kind nobody listed", "says": "A move of a kind that is not one of the kinds asked for at all.", "cue": "", "case": ""},
         {"t": "4:00", "who": "Shelley Maxwell", "kind": "the_reason", "says": "She says the band moved little because the rooms were small and the suits were tight.", "cue": "", "case": "a band"}]
ANSWER = {"about_the_craft": True, "moves": MOVES, "speakers": [{"name": "Polly Bennett", "role": "Movement Director"}, {"name": "Shelley Maxwell", "role": "movement director"}, {"name": "the host", "role": "host"}],
          "people_of_the_craft": [{"name": "Ellen Kane", "called": "choreographer and movement director"}, {"name": "Barry Keoghan", "called": "actor"}, "someone"], "limits": "No exercise is shown."}
ELSEWHERE = [{"says": "In another talk she says the first week is spent only on how the character walks into a room.", "cue": "walk in", "case": "another film"}]


def honest(not_said=()):
    """A checker that finds the false statement, and does not find the moves whose words are given."""
    def answer(user, kw):
        lines = [l for l in user.split("THE STATEMENTS:\n", 1)[1].splitlines() if l.strip()]
        return {"verdicts": [{"n": n, "verdict": "not said" if any(f in l for f in K.FALSE) or any(w in l for w in not_said) else "said"} for n, l in enumerate(lines, 1)]}
    return answer


class Watchers:
    """Two cheap models that watch video and one model kept for the writer; the test gives the reading and the check."""

    def __init__(self, read=ANSWER, check=None, names=("lite-a", "lite-b"), enabled=True):
        self.read, self.check, self.names, self.enabled, self.last_model, self.asked = read, check or honest(), names, enabled, None, []

    def gemini_models(self, strong=False):
        return list(self.names) + ["flash-of-the-writer"]

    def askable(self, video=False, avoid=None, **_):
        return [n for n in self.names if n not in (avoid or [])]

    def json(self, system, user, avoid=None, **kw):
        able = self.askable(avoid=avoid)
        self.asked.append(("read" if system == K.READ else "check", tuple(avoid or ()), kw.get("video_start"), kw.get("video_seconds"), kw.get("video_url")))
        answer = self.read if system == K.READ else self.check
        answer = answer(user, kw) if callable(answer) else answer
        self.last_model = able[0] if able and answer is not None else None
        return answer if able else None

    def record(self, rep):
        pass


class Reading(unittest.TestCase):
    def test_a_stretch_is_read_by_one_model_and_checked_by_a_different_one(self):
        llm = Watchers(check=honest(not_said=("the rooms were small",)))
        got = K.read_stretch(llm, "HERS0000001", dict(HERS, seconds=900), 0, 600)
        self.assertEqual((got["status"], got["reader"], got["checker"], got["proposed"], got["outside_the_stretch"], got["not_said"], got["questions"]), ("read", "lite-a", "lite-b", 3, 1, 1, 2))
        self.assertEqual([(m["kind"], m["t"], m["who"]) for m in got["kept"]], [("exact_and_free", "1:10", "Polly Bennett"), ("image_or_cue", "3:00", "Polly Bennett")])
        self.assertEqual(len(got["kept"][1]["cue"].split()), K.CUE_WORDS)                                # a cue is a few words, never the talk's sentences
        self.assertEqual([(a[0], a[1], a[2], a[3]) for a in llm.asked], [("read", ("flash-of-the-writer",), 0, 600), ("check", ("flash-of-the-writer", "lite-a"), 0, 600)])
        self.assertEqual(([s["name"] for s in got["speakers"]], got["people_of_the_craft"], got["controls"]), (["Polly Bennett", "Shelley Maxwell"], ["Ellen Kane"], ["invented"]))       # an actor the talk names is no person of the craft

    def test_the_checker_is_shown_whom_a_statement_is_about_and_a_statement_from_another_stretch_is_set_among_them(self):
        seen = []
        def careful(user, kw):
            seen.append(user)
            return honest(not_said=("In another talk",))(user, kw)
        got = K.read_stretch(Watchers(check=careful), "HERS0000001", dict(HERS, seconds=900), 0, 600, ELSEWHERE)
        self.assertEqual((got["status"], got["controls"], len(got["kept"])), ("read", ["invented", "said elsewhere"], 3))
        self.assertIn("(about: a film)", seen[0])
        self.assertIn("(the cue given: walk in) (about: another film)", seen[0])
        fooled = K.read_stretch(Watchers(), "HERS0000001", dict(HERS, seconds=900), 0, 600, ELSEWHERE)       # this checker refuses only what is invented: it says yes to what was said elsewhere
        self.assertEqual((fooled["status"], fooled["kept"]), ("the checker failed the control: said elsewhere", []))
        again = [K.with_the_controls("HERS0000001", 0, K.moves_of(ANSWER, 0, 600)[0], ELSEWHERE, tries) for tries in (0, 1, 2)]
        self.assertTrue(all(sum(1 for m in l if m.get("control")) == 2 and len(l) == 5 for l in again))
        self.assertGreater(len({tuple(m.get("control") for m in l) + (next(m["says"] for m in l if m.get("control") == "invented"),) for l in again}), 1)       # another try, another control or another place
        same = K.with_the_controls("HERS0000001", 0, K.moves_of(ANSWER, 0, 600)[0], [{"says": MOVES[0]["says"]}])
        self.assertEqual([m["control"] for m in same if m.get("control")], ["invented"])                 # a statement the reader itself proposed is no control

    def test_a_checker_that_says_yes_to_the_false_statement_keeps_nothing(self):
        yes = lambda user, kw: {"verdicts": [{"n": n, "verdict": "said"} for n in range(1, 9)]}
        got = K.read_stretch(Watchers(check=yes), "HERS0000001", dict(HERS, seconds=900), 0, 600)
        self.assertEqual((got["status"], got["kept"]), ("the checker failed the control: invented", []))
        short = lambda user, kw: {"verdicts": [{"n": 1, "verdict": "said"}]}
        self.assertEqual(K.read_stretch(Watchers(check=short), "HERS0000001", dict(HERS, seconds=900), 0, 600)["status"], "the checker did not answer every statement")
        self.assertEqual(K.read_stretch(Watchers(names=("lite-a",)), "HERS0000001", dict(HERS, seconds=900), 0, 600)["status"], "no second reader")       # one model alone keeps nothing
        nothing = K.read_stretch(Watchers(read={"about_the_craft": False, "moves": []}), "HERS0000001", dict(HERS, seconds=900), 0, 600)
        self.assertEqual((nothing["status"], nothing["questions"], nothing["kept"]), ("read", 1, []))                                                      # a stretch that says nothing of the craft costs one question

    def test_a_time_and_a_name_are_taken_only_when_they_are_one(self):
        self.assertEqual([K.seconds_of(t) for t in ("1:10", "1:02:05", "75", "about two", "", None)], [70, 3725, 75, None, None, None])
        self.assertEqual([K.a_name(n) for n in ("Polly Bennett", "the host", "Ayse Tashkiran ", "X", "Movement Director 2", "Jean-Paul de la Tour")], ["Polly Bennett", None, "Ayse Tashkiran", None, None, None])


class Night(Base):
    def night(self, root, llm, budget="4", searches="0", search=None, look_up=None):
        old = {k: os.environ.get(k) for k in ("CRAFT_BUDGET", "CRAFT_SEARCHES")}
        os.environ.update(CRAFT_BUDGET=budget, CRAFT_SEARCHES=searches)
        try:
            return K.run(root, llm, search, look_up or (lambda ids: {i: {"title": "", "channel": "", "seconds": {"HERS0000001": 1300, "PANEL000001": 600}.get(i, 0), "views": 500, "embeddable": True, "music": False} for i in ids}))
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_the_named_persons_talk_is_read_first_and_a_long_talk_goes_on_the_next_night(self):
        root = self.folder(**{"pedagogy/foundation_lessons.json": {"topics": {"movement-directors": {"lessons": [PANEL, HERS]}}}})
        llm = Watchers()
        rec = self.night(root, llm)
        self.assertEqual((rec["errors"], rec["counters"]["talks_found"], rec["counters"]["talks_of_the_named_person"], rec["counters"]["stretches_read"], rec["counters"]["questions_asked"]), ([], 2, 1, 2, 3))
        self.assertEqual([(a[0], a[2], a[3]) for a in llm.asked], [("read", 0, 600), ("check", 0, 600), ("read", 600, 600)])        # her second stretch says nothing of the craft: one question, nothing to check
        self.assertTrue(all("HERS0000001" in a[4] for a in llm.asked))                                   # hers before the panel, though the panel was found first
        rec = self.night(root, llm)                                                                      # the next night: her last stretch, then the panel
        self.assertEqual([(a[0], a[2], a[3], a[4][-11:]) for a in llm.asked[3:]], [("read", 1200, 100, "HERS0000001"), ("read", 0, 600, "PANEL000001"), ("check", 0, 600, "PANEL000001")])
        with open(os.path.join(root, "public", "catalog", "craft.json"), encoding="utf-8") as fh:
            out = json.load(fh)
        c = out["counts"]
        self.assertEqual((c["talks_found"], c["talks_read_to_the_end"], c["minutes_read"], c["minutes_found"], c["of_them_read_to_the_end"]), (2, 2, 32, 32, 1))
        self.assertEqual((out["the_question"]["answered"], out["the_question"]["from_talks"], sorted(out["by_kind"])), (False, 2, ["exact_and_free", "image_or_cue", "the_reason"]))
        self.assertEqual({(m["talk"], m["t"]) for m in out["by_kind"]["exact_and_free"]}, {("HERS0000001", "1:10"), ("PANEL000001", "1:10")})       # the test gives one answer for every stretch; a minute outside the stretch read is not kept
        self.assertIn("interviews in writing (newspapers, magazines, sites)", out["not_read_by_anything"])
        self.assertEqual(self.night(root, Watchers())["counters"]["questions_asked"], 0)                 # everything is read: nothing is asked again

    def test_a_stretch_nobody_could_check_is_left_behind_after_three_nights_and_said(self):
        root = self.folder(**{"pedagogy/foundation_lessons.json": {"topics": {"movement-directors": {"lessons": [PANEL]}}}})
        yes = lambda user, kw: {"verdicts": [{"n": n, "verdict": "said"} for n in range(1, 9)]}
        for n in range(K.TRIES):
            rec = self.night(root, Watchers(check=yes), budget="8")
            self.assertEqual((rec["counters"].get("stretches_read", 0), rec["counters"]["control_failed"], rec["counters"]["moves_kept"]), (0, 1, 0))
        with open(os.path.join(root, "pedagogy", "craft", "PANEL000001.json"), encoding="utf-8") as fh:
            kept = json.load(fh)
        self.assertEqual((kept["read_to"], kept["left_unread"], kept["moves"]), (600, [[0, 600]], []))
        root = self.folder(**{"pedagogy/foundation_lessons.json": {"topics": {"movement-directors": {"lessons": [PANEL]}}}})
        for n in range(K.TRIES + 2):                                                                     # nights on which only one model can be asked are not tries: the stretch waits
            self.night(root, Watchers(names=("lite-a",)), budget="8")
        with open(os.path.join(root, "pedagogy", "craft", "PANEL000001.json"), encoding="utf-8") as fh:
            waits = json.load(fh)
        self.assertEqual((waits.get("read_to", 0), waits.get("left_unread"), waits["tries"]), (0, None, {"0": 0}))

    def test_the_people_the_talks_name_grow_the_search(self):
        readings = {"A": {"speakers": [{"name": "Polly Bennett", "role": "movement director"}, {"name": "Shelley Maxwell", "role": "movement director"}, {"name": "An Actor", "role": "actor"}], "people_of_the_craft": ["Ellen Kane"]},
                    "B": {"speakers": [], "people_of_the_craft": ["Ellen Kane", "Vanessa Ewan"]}}
        people = K.roster(readings)
        self.assertEqual([(p["name"], p["searched_for"]) for p in people.values()], [("Polly Bennett", True), ("Shelley Maxwell", True), ("Ellen Kane", True), ("Vanessa Ewan", False)])
        store = {"talks": {}, "seen": [], "turn": 0}
        self.assertEqual([q for q, _ in K.searches_tonight(store, people, 4)], [K.HER_SEARCHES[0], "Shelley Maxwell movement director interview", K.HER_SEARCHES[1], "Ellen Kane movement director interview"])
        facts = {"GOOD0000001": {"title": "Ellen Kane on making a musical move", "channel": "c", "seconds": 1800, "views": 900, "embeddable": True, "music": False},
                 "TRAILER0001": {"title": "Ellen Kane | official trailer", "channel": "c", "seconds": 1800, "views": 900, "embeddable": True, "music": False},
                 "SHORT000001": {"title": "Movement director explains", "channel": "c", "seconds": 40, "views": 900, "embeddable": True, "music": False},
                 "OTHER000001": {"title": "A cooking show", "channel": "c", "seconds": 1800, "views": 900, "embeddable": True, "music": False}}

        class Rep:
            def inc(self, *a):
                pass
        store = {"talks": {}, "seen": [], "turn": 0}
        added = K.find(store, people, 1, "2026-12-14", Rep(), search=lambda q: list(facts), look_up=lambda ids: {i: facts[i] for i in ids})
        self.assertEqual((added, list(store["talks"]), len(store["seen"])), (1, ["GOOD0000001"], 4))

    def test_the_nights_measure_says_what_the_craft_gave_back(self):
        counters = {"talks_found": 20, "talks_read_to_the_end": 3, "minutes_read": 60, "minutes_found": 800, "moves_kept": 14, "talks_of_the_named_person": 5, "of_them_read_to_the_end": 2}
        root = self.folder(**{"pipeline_state/runs.json": [{"stage": "craft", "started": "2026-12-14T01:00:00Z", "counters": counters, "errors": []}]})
        got = returns.measure(root, "2026-12-14")["stages"]["craft"]
        self.assertEqual((got["weak"], got["figures"]["talks_read_to_the_end"]), (True, 3))
        self.assertIn("of 20 talks of movement directors found, 3 are read to the end (60 of 800 minutes)", got["says"])


if __name__ == "__main__":
    unittest.main()
