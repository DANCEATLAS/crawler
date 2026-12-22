"""Offline checks for the trial of close watching (21 December 2026): what the lane sends when a window is watched closely,
how two readings are set side by side, and that a run by hand writes its one file and nothing else."""
import json
import os
import unittest
from unittest.mock import patch

from . import common, deepwatch as W, run as R, spending
from .common import jload
from .test_engine import LISTED, free_policy
from .test_foundation import TemporaryProject


def reading(*feet, where="forward"):
    return {"feet_seen": "yes", "facing": "back", "counts": [{"count": str(n + 1), "foot": f, "does": "steps", "where": where, "weight": "yes"} for n, f in enumerate(feet)]}


class Readers:
    """Two stand-in models. Each answers only when it is the one model not avoided, as the trial asks."""
    enabled = True

    def __init__(self, far, close, names=("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")):
        self.far, self.close, self.names, self.last_model, self.asked = far, close, list(names), None, []

    def gemini_models(self, strong=False):
        return self.names + ["gemini-3.6-flash"]

    def askable(self, strong=False, video=False, avoid=None):
        return [m for m in self.names if m not in (avoid or ())]

    def json(self, system, user, avoid=None, **kw):
        free = [m for m in self.names if m not in (avoid or ())]
        self.last_model = free[0] if len(free) == 1 else None
        self.asked.append((self.last_model, kw))
        if not self.last_model:
            return None
        return (self.close if kw.get("video_fps") else self.far)[self.last_model]


class TheWindow(unittest.TestCase):
    def test_the_first_marked_moment_of_movement_is_taken_and_held_between_twelve_and_twenty_four_seconds(self):
        rec = {"lessons": [{"youtube_id": "a", "evidence": [{"topic": "teaching", "start_s": 0, "end_s": 9}]},
                           {"youtube_id": "b", "evidence": [{"topic": "movement", "start_s": 55, "end_s": 113}, {"topic": "movement", "start_s": 200, "end_s": 210}]}]}
        self.assertEqual(W.window_of(rec), ("b", 55, 79))
        rec["lessons"][1]["evidence"][0]["end_s"] = 58
        self.assertEqual(W.window_of(rec), ("b", 55, 67))
        self.assertIsNone(W.window_of({"lessons": [{"youtube_id": "a", "evidence": []}]}))
        self.assertIsNone(W.window_of(None))

    def test_an_answer_is_held_to_its_form_and_an_unknown_word_is_not_a_foot(self):
        got = W.tidy({"feet_seen": "yes", "facing": "front", "counts": [{"count": 1, "foot": "Left", "where": "sideways", "does": "steps", "weight": "yes"}, "junk",
                                                                             {"count": "2", "foot": "the other one", "where": "back"}], "said": ["step forward", 7]})
        self.assertEqual([(c["foot"], c["where"]) for c in got["counts"]], [("left", "cannot tell"), ("cannot tell", "back")])
        self.assertEqual(got["said"], ["step forward"])
        self.assertIsNone(W.tidy({"counts": "none"}))
        self.assertIsNone(W.tidy("no"))


class SideBySide(unittest.TestCase):
    def test_two_readings_agree_count_by_count_and_a_mirrored_reading_is_seen_as_such(self):
        one, two = reading("left", "right", "left", "cannot tell"), reading("left", "right", "right", "left")
        self.assertEqual(W.agree(one, two), {"counts": [4, 4], "set_side_by_side": 4, "compared": 3, "same_foot": 2, "mirrored": 1, "where_compared": 4, "same_where": 4})
        flipped = reading("right", "left", "right")
        got = W.agree(reading("left", "right", "left"), flipped)
        self.assertEqual((got["same_foot"], got["mirrored"]), (0, 3))
        self.assertEqual(W.agree(None, one)["compared"], 0)

    def test_a_count_is_set_beside_the_same_count_and_not_beside_the_same_place(self):
        # the second reader began one count later and wrote the "and": by place every row would be one off
        count = lambda n, foot, where="forward": {"count": n, "foot": foot, "does": "steps", "where": where, "weight": "yes"}
        one = {"counts": [count("1", "left"), count("2", "right"), count("3", "left"), count("4", "right")]}
        two = {"counts": [count("2", "right"), count("and", "left"), count("3", "left"), count("4.", "right"), count("5", "left")]}
        got = W.agree(one, two)
        self.assertEqual((got["set_side_by_side"], got["compared"], got["same_foot"]), (3, 3, 3))
        self.assertEqual(W.agree(two, one)["same_foot"], 3)                     # the same whichever reading comes first

    def test_a_count_named_twice_is_compared_by_its_turn(self):
        count = lambda n, foot: {"count": n, "foot": foot, "does": "steps", "where": "forward", "weight": "yes"}
        one = {"counts": [count("1", "left"), count("2", "right"), count("1", "right"), count("2", "left")]}
        two = {"counts": [count("1", "left"), count("2", "right"), count("1", "left"), count("2", "left")]}
        got = W.agree(one, two)
        self.assertEqual((got["set_side_by_side"], got["same_foot"]), (4, 3))

    def test_the_count_a_reader_named_in_one_spelling(self):
        self.assertEqual([W.label({"count": c}) for c in ("1", " 2 ", "and", "&", "4 and", "3+", "count 5", "", None, "one")], ["1", "2", "&", "&", "4&", "3&", "5", "", "", ""])
        self.assertEqual(W.label(None), "")

    def test_readings_that_name_no_count_are_compared_by_place(self):
        count = lambda foot: {"count": "", "foot": foot, "does": "steps", "where": "forward", "weight": "yes"}
        got = W.agree({"counts": [count("left"), count("right")]}, {"counts": [count("left"), count("left")]})
        self.assertEqual((got["set_side_by_side"], got["same_foot"]), (2, 1))

    def test_the_sum_counts_only_windows_that_two_readers_read_both_ways(self):
        whole = {"readings": {"far": {"a": reading("cannot tell", "left"), "b": reading("right", "left")}, "close": {"a": reading("left", "right"), "b": reading("left", "right")}}}
        half = {"readings": {"far": {"a": reading("left")}, "close": {"a": reading("left"), "b": reading("left")}}}
        s = W.summary([whole, half])
        self.assertEqual((s["windows"], s["read_both_ways_by_two"]), (2, 1))
        self.assertEqual((s["far"]["counts_with_a_foot_named"], s["far"]["counts_written"], s["far"]["same_foot"], s["far"]["compared"]), (3, 4, 1, 1))
        self.assertEqual((s["close"]["same_foot"], s["close"]["compared"]), (2, 2))
        self.assertIn("1 windows read by two readers both ways", W.says(s))


class ARunByHand(TemporaryProject):
    def test_each_reader_is_asked_far_and_close_and_one_file_is_written(self):
        self.save(os.path.join("public", "catalog", "d", "salsa.json"), {"lessons": [{"youtube_id": "yid", "evidence": [{"topic": "movement", "start_s": 55, "end_s": 113}]}]})
        self.save(os.path.join("public", "catalog", "d", "bachata.json"), {"lessons": [{"youtube_id": "other", "evidence": []}]})
        a, b = "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"
        llm = Readers(far={a: {"counts": [{"foot": "cannot tell"}]}, b: {"counts": [{"foot": "left"}]}},
                      close={a: {"counts": [{"foot": "left", "where": "forward"}]}, b: {"counts": [{"foot": "left", "where": "forward"}]}})
        with patch.dict("os.environ", {"DEEPWATCH_SLUGS": "salsa,bachata,no-such-dance"}):
            rec = W.run(llm=llm, pace=0)
        self.assertEqual((rec["counters"]["windows"], rec["counters"]["questions"], rec["counters"]["dances_with_no_marked_moment_of_movement"]), (1, 4, 2))
        self.assertEqual([(m, bool(kw.get("video_fps")), bool(kw.get("video_detail")), kw["video_start"], kw["video_seconds"]) for m, kw in llm.asked],
                         [(a, False, False, 55, 24), (b, False, False, 55, 24), (a, True, True, 55, 24), (b, True, True, 55, 24)])
        out = jload(W.FILE, None)
        self.assertEqual(out["summary"]["close"]["same_foot"], 1)
        self.assertEqual(out["windows"][0]["compare"]["far"]["compared"], 0)
        self.assertEqual(sorted(os.listdir("pipeline_state")), ["deepwatch_trial.json", "runs.json"])
        self.assertFalse(any("yid" in n for n in rec.get("notes") or []))

    def test_with_one_reader_nothing_is_asked(self):
        llm = Readers(far={}, close={}, names=("gemini-3.5-flash-lite",))
        rec = W.run(llm=llm, pace=0)
        self.assertEqual(llm.asked, [])
        self.assertIn("nothing was asked", " ".join(rec["notes"]))

    def test_the_trial_is_run_by_hand_and_is_no_stage_of_the_night(self):
        self.assertNotIn("deepwatch", R.DAILY)
        self.assertEqual(R.stages_of("deepwatch"), ["deepwatch"])
        self.assertIsNone(R.stages_of("deepwatch,no-such-stage"))


class WhatTheLaneSends(unittest.TestCase):
    def test_close_watching_asks_for_frames_and_full_detail_and_far_watching_stays_as_it_was(self):
        with patch.object(spending, "_ALLOWANCE", spending.ModelAllowance(free_policy())), patch.dict("os.environ", {"GEMINI_API_KEY": "fixture"}):
            llm = common.LLM()
        sent = []

        def http(url, **kw):
            sent.append(kw.get("json_body") or {})
            return 200, json.dumps({"candidates": [{"content": {"parts": [{"text": "{\"ok\": true}"}]}}]}), {}
        with patch.object(common, "get_json", return_value=LISTED), patch.object(common, "http", side_effect=http), patch.object(common.time, "sleep"):
            llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", video_seconds=24, video_start=55)
            llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", video_seconds=24, video_start=55, video_fps=8, video_detail=True)
        meta = [[p["video_metadata"] for p in body["contents"][0]["parts"] if "video_metadata" in p][0] for body in sent]
        self.assertEqual(meta, [{"start_offset": "55s", "end_offset": "79s"}, {"start_offset": "55s", "end_offset": "79s", "fps": 8.0}])
        self.assertEqual([body["generationConfig"].get("mediaResolution") for body in sent], ["MEDIA_RESOLUTION_LOW", None])


if __name__ == "__main__":
    unittest.main()
