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

    def test_how_far_apart_two_readers_are_is_told_across_the_picture_and_in_height(self):
        # 30 December 2026, the first trial read by name: the two readers agreed on where a point is across the picture and differed on its height.
        one = {"frames": [{"t": k * 0.5, "p": standing(x=400 + 10 * k)} for k in range(10)]}
        two = {"frames": [{"t": k * 0.5, "p": standing(x=403 + 10 * k, shift=40)} for k in range(10)]}
        pair = B.agree_bodies(one, two)
        got = B.added_bodies([pair])
        self.assertEqual((got["apart_across_the_picture_in_the_middle"], got["apart_in_height_in_the_middle"], got["frames_that_fit_better_with_the_sides_changed_over"]), (3, 40, 0))
        before = {k: v for k, v in pair.items() if k not in ("across", "height")}                # the first trial was counted before the two were told apart
        self.assertEqual((B.added_bodies([before])["apart_in_height_in_the_middle"], B.added_bodies([before])["places_given_by_both"]), (None, 130))

    def night_world(self, parts, limit):
        """A model made for pointing with `limit` questions a night, and one lighter watcher that always answers."""
        class WithPointer(Agent):
            timeout_fast = 120

            def pointing_models(self):
                return ["the-pointer"]
        asked, spent = [], [0]

        def body_moment(llm, yid, second, only, pointing=False):
            asked.append((yid, second, only, pointing))
            if only == "the-pointer":
                spent[0] += 1
                if spent[0] > limit:
                    return None, None
            shift = 0 if only == "the-pointer" else 14
            return {"facing": "away", "first": standing(x=300 + 40 * (second - 10), shift=shift), "half": standing(x=320 + 40 * (second - 10), shift=shift)}, only
        return WithPointer(readers=("reader-a-lite",)), asked, spent, body_moment

    def test_the_night_reads_the_part_read_longest_ago_and_the_gate_is_read_over_all_the_parts_two_readers_hold(self):
        # 30 December 2026: the pointing model's free lane is some twenty questions a day, a third of one gate. The night reads a different part of a
        # lesson each night, keeps what was read, and reads the gate over every part the same two readers hold; a night fails nothing.
        with tempfile.TemporaryDirectory() as root:
            world(root, windows=6)
            llm, asked, spent, body_moment = self.night_world(6, limit=20)
            notes = []
            for night, day in enumerate(("2026-12-30", "2026-12-31", "2027-01-01")):
                del asked[:]
                spent[0] = 0
                rep = D.Report("points")
                with patch.object(B, "body_moment", side_effect=body_moment):
                    B.night(rep, day, root, llm)
                rec = rep.finish()
                notes.append(" ".join(rec["notes"]))
                t = json.load(open(os.path.join(root, B.BODY_FILE)))["trials"][-1]
                self.assertEqual((asked[0], rec["errors"], t["asked_by"], t["on"]), (("film%07d" % (2 * night), 10, "the-pointer", True), [], D.BY_THE_NIGHT, day))
                self.assertEqual(([w["youtube_id"] for w in t["windows"] if w["compare"]], t["between_two_readers"]["moments_both_read"], t["the_gate_is_passed"]),
                                 (["film%07d" % (2 * night), "film%07d" % (2 * night + 1)], 40, False))    # twenty seconds by two: forty moments, too few for a gate
                held = t["over_the_parts_these_two_readers_hold"]
                self.assertEqual((held["parts"], held["between_two_readers"]["moments_both_read"], held["the_gate_is_passed"]), (2 * night + 2, 40 * night + 40, night == 2))
                self.assertIn("the-pointer", t["stopped"])
            self.assertIn("asked by the night itself", notes[0])
            self.assertIn("over the 6 parts these two readers hold (120 moments): 13 of 13 points pass and the gate is passed", notes[2])
            self.assertIn("across the picture 0, in height 14", notes[2])
            points = json.load(open(os.path.join(root, D.POINTS_FILE)))                         # each night's trial is the newest where the daily reading looks
            newest = points["trials"][-1]
            self.assertEqual((len(points["trials"]), newest["the_whole_body"]["trial"], newest["asked_by"], newest["the_readers_are"], newest["on"]),
                             (3, 2, D.BY_THE_NIGHT, B.WHOLE_BODY, "2027-01-01"))
            self.assertEqual((newest["between_two_readers"]["moments_both_gave"], newest["the_gate_is_passed"], newest["the_whole_body"]["over_the_parts_these_two_readers_hold"]["the_gate_is_passed"]),
                             (40, False, True))
            self.assertNotIn("readings", newest["windows"][0])                                     # the frames stay in the trial's own file
            self.assertTrue(D.moments_due(points, "2027-01-02") and D.points_due(points, "2027-01-02"))     # it is neither of the two trials the night waits for
            self.assertIsNone(D.earlier_reading(points, {"youtube_id": "film0000000", "start_s": 10, "end_s": 20}, "nobody"))
            self.assertEqual(llm.timeout_fast, 120)

    def test_the_night_gives_the_whole_body_a_bounded_time_and_a_hand_run_has_none(self):
        with tempfile.TemporaryDirectory() as root:
            world(root, windows=3)
            llm, asked, spent, answer = self.night_world(3, limit=10 ** 6)
            clock = [1000.0]

            def body_moment(*a, **k):
                clock[0] += 60                                                                   # every question takes a minute
                return answer(*a, **k)
            rep = D.Report("points")
            with patch.object(B, "body_moment", side_effect=body_moment), patch.object(B.time, "time", side_effect=lambda: clock[0]):
                B.night(rep, "2026-12-30", root, llm)
            t = json.load(open(os.path.join(root, B.BODY_FILE)))["trials"][-1]
            self.assertIn("%d minutes" % B.BODY_MINUTES, t["stopped"])
            self.assertEqual((len(t["windows"]), t["windows"][0]["seconds_answered"], t["windows"][1]["seconds_answered"]),
                             (2, {"the-pointer": 10, "reader-a-lite": 10}, {"the-pointer": 2, "reader-a-lite": 2}))                      # what was read is kept; the third part is not begun
        with tempfile.TemporaryDirectory() as root:
            world(root, windows=1)
            clock = [1000.0]
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=body_moment), patch.object(B.time, "time", side_effect=lambda: clock[0]):
                B.run(root, llm=llm, pointing=True)
            t = json.load(open(os.path.join(root, B.BODY_FILE)))["trials"][-1]
            self.assertEqual((t["asked_by"], "stopped" in t), (B.BY_HAND, False))

    def test_trials_held_from_an_earlier_hand_are_told_where_the_daily_reading_looks_once_and_a_night_that_reads_nothing_says_what_is_held(self):
        # 30 December 2026: the first trial was read by hand before the trial wrote anything into the file of the trial of points, and that night the
        # pointing model's day was already spent. An hour later (run 190) a second hand-run read five seconds of the same part: the fuller reading of
        # twenty-two seconds stays the one that is held, and both trials are told, in the order they were held.
        with tempfile.TemporaryDirectory() as root:
            world(root, windows=2)
            llm, asked, spent, body_moment = self.night_world(2, limit=10 ** 6)
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=body_moment):
                B.run(root, llm=llm, windows=1, pointing=True)                                    # ten seconds of the first part by both
            short_llm, _, _, short = self.night_world(2, limit=3)
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=short):
                B.run(root, llm=short_llm, windows=1, pointing=True)                              # and then three seconds of it
            doc = json.load(open(os.path.join(root, B.BODY_FILE)))
            self.assertEqual([t["between_two_readers"]["moments_both_read"] for t in doc["trials"]], [20, 6])
            held = doc["trials"][-1]["over_the_parts_these_two_readers_hold"]
            self.assertEqual((held["parts"], held["between_two_readers"]["moments_both_read"]), (1, 20))     # the fuller reading is the one held
            os.remove(os.path.join(root, D.POINTS_FILE))                                         # as it stood that afternoon: trials held, nothing told
            for night in range(2):                                                               # the second night finds them told and tells nothing twice
                rep = D.Report("points")
                with patch.object(B, "body_moment", return_value=(None, None)):
                    B.night(rep, "2026-12-30", root, llm)
                rec = rep.finish()
                points = json.load(open(os.path.join(root, D.POINTS_FILE)))
                self.assertEqual(([t["the_whole_body"]["trial"] for t in points["trials"]], points["trials"][-1]["asked_by"], rec["errors"]), ([0, 1], B.BY_HAND, []))
                self.assertEqual(rec["counters"].get("body_trials_told_in_the_points_file"), 2 if night == 0 else None)
                self.assertTrue(any("was not read" in n for n in rec["notes"]))
                self.assertTrue(any("what is held of the whole body from the-pointer and reader-a-lite: 1 parts, 20 moments read by both" in n and "the gate over them is not passed" in n
                                    for n in rec["notes"]))
            points["trials"] = [{"on": "2026-12-29", "the_readers_are": D.HEAVIER}, points["trials"][1]]      # the first told entry is gone, and a trial of another kind stands first
            json.dump(points, open(os.path.join(root, D.POINTS_FILE), "w"))
            self.assertEqual(B.told_in_the_points_file(root, doc), 1)
            points = json.load(open(os.path.join(root, D.POINTS_FILE)))
            self.assertEqual([(t.get("the_whole_body") or {}).get("trial") for t in points["trials"]], [None, 0, 1])     # put back before the one held after it
            self.assertEqual(len(json.load(open(os.path.join(root, B.BODY_FILE)))["trials"]), 2)
            self.assertIsNone(B.standing({"trials": []}))

    def test_a_fault_of_the_measure_is_a_note_and_never_stops_the_night(self):
        with tempfile.TemporaryDirectory() as root:
            world(root, windows=2)
            llm, asked, spent, body_moment = self.night_world(2, limit=10 ** 6)
            rep = D.Report("points")
            rep.inc("questions", 12)                                                             # what the stage had counted before it
            with patch.object(B, "body_moment", side_effect=body_moment), patch.object(B, "over", side_effect=KeyError("a field that is not there")):
                B.night(rep, "2026-12-30", root, llm)
            rec = rep.finish()
            self.assertEqual((rec["errors"], rec["counters"]["questions"]), ([], 12))
            self.assertTrue(any("stopped on a fault of its own and the night went on: KeyError" in n for n in rec["notes"]))
            self.assertEqual(llm.timeout_fast, 120)
            with patch.object(B, "today", return_value="2026-12-30"), patch.object(B, "body_moment", side_effect=body_moment), patch.object(B, "over", side_effect=KeyError("x")):
                self.assertRaises(KeyError, B.run, root, llm, 1, True)                           # by hand a fault is seen as a fault


if __name__ == "__main__":
    unittest.main()
