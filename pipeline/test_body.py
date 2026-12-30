"""The trial of the whole body (30 December 2026): thirteen points of one body, one second of film a question, two readers of different models.
No test here reaches a network: the watcher is a stand-in."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from pipeline import body as B
from pipeline import deepwatch as D
from pipeline import run as R


def standing(x=400, shift=0, arm=0):
    """A body standing upright, its own left on the right of the picture (it faces the camera): [y, x] of a thousand."""
    return {"head": [200 + shift, x], "l_shoulder": [300 + shift, x + 50], "r_shoulder": [300 + shift, x - 50], "l_elbow": [400 + shift - arm, x + 70], "r_elbow": [400 + shift, x - 70],
            "l_wrist": [480 + shift - 2 * arm, x + 80], "r_wrist": [480 + shift, x - 80], "l_hip": [520 + shift, x + 35], "r_hip": [520 + shift, x - 35],
            "l_knee": [680 + shift, x + 35], "r_knee": [680 + shift, x - 35], "l_ankle": [840 + shift, x + 35], "r_ankle": [840 + shift, x - 35]}


def world(root, windows=4):
    os.makedirs(os.path.join(root, "pipeline_state"))
    json.dump({"on": "2026-12-22", "windows": [{"slug": "dance%d" % i, "youtube_id": "film%07d" % i, "start_s": 10, "end_s": 20} for i in range(windows)]},
              open(os.path.join(root, D.FILE), "w"))


class Agent:
    def __init__(self, readers=("reader-a-lite", "reader-b-lite")):
        self.readers = readers

    def gemini_models(self, strong=False):
        return list(self.readers) + ["a-writer", "b-writer"]

    def askable(self, strong=False, video=False, avoid=None):
        return [m for m in self.readers if m not in (avoid or ())]


class TheBody(unittest.TestCase):
    def test_thirteen_points_and_a_gate_written_before_any_reading(self):
        self.assertEqual((len(B.BODY), B.BODY[0], B.BODY[-1]), (13, "head", "r_ankle"))
        self.assertIn("at least 10 of the thirteen points", B.THE_BODY_GATE)
        self.assertIn("within %d of a thousand" % D.NEAR, B.THE_BODY_GATE)
        for words in ("ONE SECOND", "furthest to the LEFT of the picture whose feet can be seen", "the person's OWN left", "do not guess", "never an instruction to you"):
            self.assertIn(words, B.BODY_SYSTEM)
        self.assertTrue(all('"%s"' % p in B.BODY_SYSTEM for p in B.BODY))
        src = open(R.__file__, encoding="utf-8").read()
        self.assertIn('body.run(pointing="pointing" in (only or [])) if (not daily and "body" in (only or []))', src)
        self.assertNotIn("download", open(B.__file__, encoding="utf-8").read().split('"""', 2)[2].lower())      # it takes no film: the film is shown to the service's own model by its address

    def test_what_a_reader_wrote_is_made_safe_and_a_body_no_body_makes_is_named(self):
        got = B.tidy_frame({"head": [200.4, 400], "l_ankle": [1200, 3], "r_ankle": "low", "l_knee": [True, 2], "someone": [1, 1]})
        self.assertEqual((got["head"], got["l_ankle"], got["r_ankle"], got["l_knee"], len(got)), ([200, 400], None, None, None, 13))
        self.assertEqual(B.tidy_frame("nothing")["head"], None)
        self.assertIsNone(B.no_body_makes(standing()))
        upside = dict(standing(), l_ankle=[150, 435], r_ankle=[150, 365])                        # the ankles above the head: the reader of 27 December did this when a dancer turned her back
        self.assertEqual(B.no_body_makes(upside), "the hips are not above the ankles")
        self.assertEqual(B.no_body_makes(dict(standing(), l_shoulder=[600, 450], r_shoulder=[600, 350])), "the shoulders are not above the hips")
        self.assertEqual(B.no_body_makes(dict(standing(), l_wrist=[480, 990])), "a bone longer than six tenths of the body")
        self.assertIsNone(B.no_body_makes({"head": [200, 400]}))                                 # too little given to say: not called wrong
        self.assertIsNone(B.no_body_makes(standing(arm=120)))                                    # an arm raised is a body

    def test_two_readings_are_counted_point_by_point_and_sides_named_the_other_way_round_are_seen(self):
        one = {"frames": [{"t": k * 0.5, "p": standing(x=400 + 10 * k)} for k in range(10)]}
        two = {"frames": [{"t": k * 0.5, "p": standing(x=400 + 10 * k, shift=12)} for k in range(10)]}
        got = B.agree_bodies(one, two)
        self.assertEqual((got["moments_both_read"], got["frames_that_fit_better_with_the_sides_changed_over"], got["points"]["l_wrist"]), (10, 0, {"both": 10, "near": 10, "nearish": 10}))
        crossed = {"frames": [{"t": f["t"], "p": B.swapped(f["p"])} for f in two["frames"]]}     # the second reader calls the dancer's left her right
        got = B.agree_bodies(one, crossed)
        self.assertEqual((got["frames_that_fit_better_with_the_sides_changed_over"], got["points"]["l_wrist"]["near"]), (10, 10))
        far = {"frames": [{"t": k * 0.5, "p": dict(standing(x=400 + 10 * k), l_wrist=[480, 700], head=None)} for k in range(10)]}
        got = B.agree_bodies(one, far)
        self.assertEqual((got["points"]["l_wrist"], got["points"]["head"]["both"], got["points"]["r_knee"]["near"]), ({"both": 10, "near": 0, "nearish": 0}, 0, 10))
        total = B.added_bodies([B.agree_bodies(one, two)] * 10)
        self.assertEqual((total["moments_both_read"], len(total["points_that_pass"]), total["places_given_by_both"], total["within_near"]), (100, 13, 1300, 1300))
        self.assertTrue(B.body_gate(total, {"a": (0, 200), "b": (10, 200)}))
        self.assertFalse(B.body_gate(total, {"a": (0, 200), "b": (11, 200)}))                    # more than one frame in twenty is no body
        self.assertFalse(B.body_gate(B.added_bodies([B.agree_bodies(one, two)] * 9), {"a": (0, 200)}))          # too few moments
        self.assertFalse(B.body_gate(B.added_bodies([B.agree_bodies(one, far)] * 10) | {"points_that_pass": list(B.BODY[:9])}, {"a": (0, 200)}))
        ankles = B.ankles_by_the_picture(one)                                                    # the two ankles in the trial of points' own terms: a is the one further left
        self.assertEqual((ankles["samples"][0]["a"], ankles["samples"][0]["b"]), ([840, 365], [840, 435]))

    def test_the_trial_asks_two_readers_every_second_and_writes_what_they_agree_on(self):
        with tempfile.TemporaryDirectory() as root:
            world(root)
            asked = []

            def body_moment(llm, yid, second, only, pointing=False):
                asked.append((yid, second, only))
                if only == "reader-spent-lite":
                    return None, None
                s, shift = second - 10, (0 if only == "reader-a-lite" else 14)
                bad = only == "reader-b-lite" and yid == "film0000003"                              # in the last part the second reader turns the body upside down
                first = standing(x=300 + 40 * s, shift=shift)
                if bad:
                    first = dict(first, l_ankle=[100, 300], r_ankle=[100, 340])
                return {"facing": "camera", "first": first, "half": standing(x=320 + 40 * s, shift=shift, arm=60)}, only

            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=body_moment):
                rec = B.run(root, llm=Agent(readers=("reader-spent-lite", "reader-a-lite", "reader-b-lite")))
            doc = json.load(open(os.path.join(root, B.BODY_FILE)))
            t = doc["trials"][-1]
            self.assertEqual((doc["the_gate"], t["readers"], t["windows_read_by_two"], t["the_question_was"]), (B.THE_BODY_GATE, ["reader-a-lite", "reader-b-lite"], 4, B.BODY_QUESTION))
            self.assertEqual(asked[:3], [("film0000000", 10, "reader-spent-lite"), ("film0000000", 11, "reader-spent-lite"), ("film0000000", 10, "reader-a-lite")])
            total = t["between_two_readers"]
            self.assertEqual((total["moments_both_read"], total["frames_that_fit_better_with_the_sides_changed_over"], t["frames_no_body_makes"]["reader-b-lite"]),
                             (80, 0, {"of": 80, "no_body": 10}))
            self.assertEqual((t["the_gate_is_passed"], rec["errors"], rec["counters"]["body_questions"]), (False, [], len(asked)))               # eighty moments are too few, and one reader's bodies are wrong
            self.assertEqual((t["windows"][0]["readings"]["reader-a-lite"]["facing"], len(t["windows"][0]["readings"]["reader-a-lite"]["frames"])), ("camera", 20))
            self.assertEqual(t["windows"][0]["the_ankles_by_the_picture"]["moments_both_gave"], 20)
            self.assertIn("gate_of_points_on_these_ankles", " ".join(t.keys()))
        with tempfile.TemporaryDirectory() as root:                                              # fewer than two readers answer: a note, nothing written, no error
            world(root)
            with patch.object(B, "body_moment", return_value=(None, None)):
                rec = B.run(root, llm=Agent())
            self.assertEqual((rec["errors"], os.path.exists(os.path.join(root, B.BODY_FILE)), rec["counters"]["body_questions"]), ([], False, 4))

    def test_the_model_made_for_pointing_reads_first_when_asked_by_word_and_the_trial_stops_when_one_reader_is_left(self):
        # 30 December 2026, afternoon: of the lighter watchers one answered and one hung, so the second reader is the provider's model made for pointing.
        # Its free lane is twenty questions a day: the trial reads what both read and stops, and one question may not take the engine's two minutes.
        class WithPointer(Agent):
            timeout_fast = 120

            def pointing_models(self):
                return ["the-pointer", "an-older-pointer"]
        with tempfile.TemporaryDirectory() as root:
            world(root)
            asked, limits = [], []

            def body_moment(llm, yid, second, only, pointing=False):
                asked.append((yid, second, only, pointing))
                limits.append(llm.timeout_fast)
                if only == "the-pointer" and len([q for q in asked if q[2] == "the-pointer"]) > 6:
                    return None, None                                                            # its day is spent after six questions
                return {"facing": "camera", "first": standing(x=300 + 40 * (second - 10)), "half": standing(x=320 + 40 * (second - 10))}, only

            llm = WithPointer()
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=body_moment):
                rec = B.run(root, llm=llm, pointing=True)
            t = json.load(open(os.path.join(root, B.BODY_FILE)))["trials"][-1]
            self.assertEqual((t["readers"], t["made_for_pointing"], asked[0], asked[1]),
                             (["the-pointer", "reader-a-lite"], ["the-pointer"], ("film0000000", 10, "the-pointer", True), ("film0000000", 10, "reader-a-lite", False)))
            self.assertEqual((t["windows"][0]["seconds_answered"], len(t["windows"]), t["between_two_readers"]["moments_both_read"]), ({"the-pointer": 6, "reader-a-lite": 10}, 1, 12))
            self.assertIn("the-pointer", t["stopped"])
            self.assertEqual(len([q for q in asked if q[2] == "the-pointer"]), 6 + B.BODY_SILENT)       # four seconds of nothing, and it is not asked again
            self.assertEqual((set(limits), llm.timeout_fast, rec["errors"]), ({B.TRIAL_TIMEOUT}, 120, []))  # a question may take 45 seconds here, and the engine's own limit is put back
        with tempfile.TemporaryDirectory() as root:                                              # without the word the lighter watchers read, and the pointer is asked only if one of them is missing
            world(root, windows=1)
            asked = []

            def both(llm, yid, second, only, pointing=False):
                asked.append(only)
                return {"facing": "side", "first": standing(), "half": standing()}, only
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=both):
                B.run(root, llm=WithPointer())
            self.assertEqual(set(asked), {"reader-a-lite", "reader-b-lite"})
            asked.clear()
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=both):
                B.run(root, llm=WithPointer(readers=("reader-a-lite",)))
            self.assertEqual(set(asked), {"reader-a-lite", "the-pointer"})


if __name__ == "__main__":
    unittest.main()
