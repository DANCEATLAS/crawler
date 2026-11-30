"""Offline checks for the steps question (30 November 2026): a studied lesson is asked for its steps with the teacher's
own counts, of two different models, and the answer counts only when the two readings agree."""
import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch
from . import common, door, pedagogy, readiness, spending
from .common import jload, jsave
from .test_engine import LISTED, free_policy


class TwoModels:
    """A stand-in for the engine with two models. Each answer is a dict, or None for a question nobody answered."""
    gemini_key, dry = "fixture", False

    def __init__(self, answers, models=("lite-a", "lite-b")):
        self.answers, self.models, self.last_model, self.asked = list(answers), list(models), None, []

    def gemini_models(self, strong=False):
        return list(self.models) + ["flash-the-writers"]

    def askable(self, strong=False, video=False, avoid=None):
        return [m for m in self.gemini_models() if m not in (avoid or ())]

    def json(self, system, user, avoid=None, **kw):
        free = self.askable(avoid=avoid)
        self.asked.append({"avoid": set(avoid or ()), "start": kw.get("video_start"), "seconds": kw.get("video_seconds"), "url": kw.get("video_url"), "user": user})
        self.last_model = None
        answer = self.answers.pop(0) if (free and self.answers) else None
        if answer is not None:
            self.last_model = free[0]
        return answer


def lesson(slug="uzicko-kolo", yid="vid1", scheme="1-2-3", steps=None, structure=None, ratio=0.5, **more):
    return dict({"youtube_id": yid, "slug": slug, "dance": slug, "title": "TUTORIAL: " + slug, "channel": "a teacher", "status": "ok",
                 "url": "https://www.youtube.com/watch?v=" + yid, "viewer_ratio": ratio,
                 "extraction": {"counting_scheme": scheme, "lesson_structure": structure or [],
                                "steps_taught": steps if steps is not None else [{"name": "basic step", "counts": "1-8", "description": "the whole dance"}]}}, **more)


def step(t, counts, feet="right foot steps to the side and takes the weight", name="", body=""):
    return {"t": t, "name": name, "counts": counts, "feet": feet, "body": body}


def answer(steps, aloud=True, counting="1-2-3-4"):
    return {"teaches_steps": True, "counts_aloud": aloud, "counting": counting, "steps": steps, "pattern": "the four steps repeat to the left", "cannot_tell": ""}


FOUR = [step("1:10", "1-2"), step("1:40", "3-4"), step("2:15", "5-6", name="cross"), step("2:50", "7-8")]
TWO = [step("1:12", "1-4"), step("2:20", "5-8")]


class ReadingTests(unittest.TestCase):
    def test_a_time_that_cannot_be_read_is_no_time(self):
        self.assertEqual([pedagogy._seconds(t) for t in ("2:05", "1:02:03", "0:00", "abc", "2:75", "", None, "125")], [125, 3723, 0, None, None, None, None, None])

    def test_the_question_looks_from_the_breakdown_the_first_study_marked(self):
        marked = lesson(structure=[{"t": "0:00", "segment": "intro"}, {"t": "2:00", "segment": "breakdown"}, {"t": "5:00", "segment": "slow_practice"}])
        self.assertEqual(pedagogy.steps_window(marked), (100, 480))
        self.assertEqual(pedagogy.steps_window(lesson(structure=[{"t": "0:05", "segment": "count_in"}])), (0, 480))
        self.assertEqual(pedagogy.steps_window(lesson(structure=[{"t": "soon", "segment": "breakdown"}])), (0, 480))
        self.assertEqual(pedagogy.steps_window(lesson()), (0, 480))

    def test_counts_are_read_the_same_however_they_are_written(self):
        tokens = pedagogy.count_tokens
        self.assertEqual([tokens(c) for c in ("1-2", "3&4", "5-8", "1 to 4", "one and two", "quick quick slow", "1-2-3", "throughout the song", "", None)],
                         [["1", "2"], ["3", "&", "4"], ["5", "6", "7", "8"], ["1", "2", "3", "4"], ["1", "&", "2"], ["quick", "quick", "slow"], ["1", "2", "3"], [], [], []])

    def test_a_reading_keeps_only_what_can_be_checked(self):
        raw = answer([step("1:10", "1-2"), step("9:59", "3-4"),                       # a time outside the eight minutes supplied
                      step("soon", "5-6"), step("2:00", "7-8", feet="steps"),       # a time that is no time; feet that say nothing
                      step("2:30", "all through the music"), "not a step"] + [step("3:%02d" % i, "1-2") for i in range(20)])
        r = pedagogy.read_steps(raw, 0, 480)
        self.assertEqual([(s["t"], s["counts"]) for s in r["steps"][:2]], [("1:10", "1-2"), ("2:30", "")])     # a step the teacher did not count stays, uncounted
        self.assertEqual((len(r["steps"]), r["counts_aloud"], r["teaches_steps"]), (12, True, True))
        self.assertIsNone(pedagogy.read_steps("the model answered with a sentence", 0, 480))
        self.assertEqual(pedagogy.read_steps(dict(raw, counts_aloud="yes"), 0, 480)["counts_aloud"], False)    # true means true

    def test_two_readings_agree_on_the_counts_not_on_where_they_cut_them(self):
        read = lambda steps, **k: pedagogy.read_steps(answer(steps, **k), 0, 480)
        self.assertEqual(pedagogy.readings_agree(read(FOUR), read(TWO)), (True, 1.0))
        waltz = [step("1:10", "1-2-3"), step("1:50", "1-2-3")]
        self.assertEqual(pedagogy.readings_agree(read(FOUR), read(waltz))[0], False)                           # other counts
        self.assertEqual(pedagogy.readings_agree(read(FOUR), read(FOUR, aloud=False))[0], False)               # one of them heard no counting
        self.assertEqual(pedagogy.readings_agree(read(FOUR), read([step("1:10", "1-8")]))[0], False)           # one counted step is no breakdown
        self.assertEqual(pedagogy.readings_agree(read(FOUR), None)[0], False)


class StudyTests(unittest.TestCase):
    def test_two_readings_that_agree_replace_the_first_studys_short_list(self):
        rec = lesson(structure=[{"t": "1:00", "segment": "breakdown"}])
        llm = TwoModels([answer(TWO), answer(FOUR)])
        self.assertEqual(pedagogy.study_steps(rec, "Užičko kolo", llm), "ok")
        ex, st = rec["extraction"], rec["steps_study"]
        self.assertEqual([(s["t"], s["counts"], s["name"]) for s in ex["steps_taught"]], [("1:10", "1-2", "counts 1-2"), ("1:40", "3-4", "counts 3-4"), ("2:15", "5-6", "cross"), ("2:50", "7-8", "counts 7-8")])
        self.assertEqual(ex["steps_first_study"], [{"name": "basic step", "counts": "1-8", "description": "the whole dance"}])     # nothing is lost
        self.assertEqual((st["status"], st["likeness"], [r["model"] for r in st["readings"]], st["window"]["start_s"], st["window"]["end_s"], st["human_verified"]),
                         ("ok", 1.0, ["lite-a", "lite-b"], 40, 520, False))
        self.assertEqual([(q["avoid"], q["start"], q["seconds"]) for q in llm.asked],                                              # the second reading is another model's,
                         [({"flash-the-writers"}, 40, 480), ({"flash-the-writers", "lite-a"}, 40, 480)])                           # and neither is the writer's
        self.assertIn("from 0:40 to 8:40", llm.asked[0]["user"])
        # the standard reads it as it reads any lesson: two or more steps with counts the teacher gave
        published = ({}, {"status": "researched", "profile": {}}, {"publish_gate": "publish"})
        self.assertIn("footwork_counts", readiness.evaluate(*published, lessons=[lesson()])["missing"])
        after = readiness.evaluate(*published, lessons=[rec])
        self.assertEqual(("footwork_counts" in after["missing"], after["via"]["footwork_counts"]), (False, "lesson"))
        # and the open file says where each step is shown and how the steps were read
        shown = door.lesson(rec)
        self.assertEqual((shown["steps"][0]["t"], shown["steps"][0]["seconds"], shown["steps_read"]["readings"], shown["steps_read"]["counts_alike"], shown["steps_read"]["checked_by_a_person"]),
                         ("1:10", 70, 2, 1.0, False))
        self.assertNotIn("steps_read", door.lesson(lesson()))

    def test_readings_that_differ_change_nothing(self):
        rec = lesson()
        waltz = [step("1:10", "1-2-3"), step("1:50", "1-2-3")]
        self.assertEqual(pedagogy.study_steps(rec, "x", TwoModels([answer(FOUR), answer(waltz)])), "differ")
        self.assertEqual((rec["extraction"]["steps_taught"], "steps_first_study" in rec["extraction"], rec["steps_study"]["status"]),
                         ([{"name": "basic step", "counts": "1-8", "description": "the whole dance"}], False, "differ"))

    def test_a_teacher_who_does_not_count_is_written_down_as_that(self):
        rec = lesson(scheme="")
        uncounted = [step("1:10", ""), step("1:50", "")]
        self.assertEqual(pedagogy.study_steps(rec, "x", TwoModels([answer(uncounted, aloud=False), answer(uncounted, aloud=False)])), "no_counts")
        self.assertEqual(pedagogy.study_steps(lesson(), "x", TwoModels([answer([]), answer([step("1:10", "1-8")])])), "no_counts")

    def test_one_reading_alone_does_not_count_and_is_not_a_lost_question(self):
        rec, llm = lesson(), TwoModels([answer(FOUR)], models=("lite-a",))
        self.assertEqual(pedagogy.study_steps(rec, "x", llm), "one_reading")
        self.assertEqual((len(llm.asked), len(rec["steps_study"]["readings"]), rec["extraction"]["steps_taught"][0]["counts"]), (1, 1, "1-8"))
        rec, llm = lesson(), TwoModels([answer(FOUR), None])                          # the other model was asked and did not answer
        self.assertEqual((pedagogy.study_steps(rec, "x", llm), len(llm.asked)), ("one_reading", 2))
        self.assertEqual(pedagogy.study_steps(lesson(), "x", TwoModels([None])), "failed")


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cwd = os.getcwd()
        self.addCleanup(os.chdir, self.cwd)
        os.chdir(self.tmp.name)
        os.makedirs(pedagogy.VIDEOS_DIR)
        os.makedirs("pipeline_state")

    def test_the_question_goes_to_lessons_whose_dance_still_lacks_counted_steps(self):
        days_ago = lambda n: time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(time.time() - n * 86400))
        line = {"near": {"state": "building", "missing": ["footwork_counts"]}, "far": {"state": "building", "missing": ["footwork_counts", "mistakes", "picture"]},
                "ready": {"state": "active_ready", "missing": []}, "other": {"state": "building", "missing": ["picture"]},
                "withheld": {"state": "teaching_withheld", "missing": ["footwork_counts"]}, "done": {"state": "building", "missing": ["footwork_counts"]},
                "silent": {"state": "building", "missing": ["footwork_counts"]}, "again": {"state": "building", "missing": ["footwork_counts", "mistakes"]},
                "wait": {"state": "building", "missing": ["footwork_counts"]}}
        jsave(os.path.join("pipeline_state", "active_ready.json"), {"profiles": line})
        recs = [lesson("near", "n1", scheme=""), lesson("near", "n2", scheme="1-2-3"), lesson("far", "f1"), lesson("ready", "r1"), lesson("other", "o1"), lesson("withheld", "w1"),
                lesson("done", "d1", steps_study={"version": 1, "status": "ok", "asked_at": days_ago(40)}),
                lesson("silent", "s1", steps_study={"version": 1, "status": "no_counts", "asked_at": days_ago(40)}),
                lesson("again", "a1", steps_study={"version": 1, "status": "failed", "asked_at": days_ago(5)}),
                lesson("wait", "x1", steps_study={"version": 1, "status": "one_reading", "asked_at": days_ago(1)}),
                dict(lesson("near", "n3"), status="not_a_lesson")]
        for r in recs:
            jsave(os.path.join(pedagogy.VIDEOS_DIR, r["youtube_id"] + ".json"), r)
        picked = pedagogy.pick_step_targets(10)
        # nearest the line first; of a dance's lessons the one whose teacher was heard counting; one lesson a dance; nothing asked twice
        self.assertEqual([(slug, rec["youtube_id"]) for slug, path, rec in picked], [("near", "n2"), ("again", "a1"), ("far", "f1")])
        self.assertEqual([slug for slug, path, rec in pedagogy.pick_step_targets(1)], ["near"])
        self.assertEqual([slug for slug, path, rec in pedagogy.pick_step_targets(10, only={"far"})], ["far"])
        # a differing pair is asked again after a month, not before
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "f1.json"), lesson("far", "f1", steps_study={"version": 1, "status": "differ", "asked_at": days_ago(10)}))
        self.assertNotIn("far", [slug for slug, path, rec in pedagogy.pick_step_targets(10)])
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "f1.json"), lesson("far", "f1", steps_study={"version": 1, "status": "differ", "asked_at": days_ago(31)}))
        self.assertIn("far", [slug for slug, path, rec in pedagogy.pick_step_targets(10)])


class EngineTests(unittest.TestCase):
    """The two things the steps question asks of the engine: a part of the video that need not begin at its start,
    and a second answer from a model other than the first."""

    def llm(self):
        with patch.object(spending, "_ALLOWANCE", spending.ModelAllowance(free_policy())), patch.dict("os.environ", {"GEMINI_API_KEY": "fixture"}):
            return common.LLM()

    def test_a_second_reading_is_another_models_and_the_part_of_the_video_is_named(self):
        llm, sent = self.llm(), []
        def http(url, **kw):
            sent.append((url.split("/models/")[1].split(":")[0], kw.get("json_body") or {}))
            return 200, json.dumps({"candidates": [{"content": {"parts": [{"text": "{\"ok\": true}"}]}}]}), {}
        with patch.object(common, "get_json", return_value=LISTED), patch.object(common, "http", side_effect=http), patch.object(common.time, "sleep"):
            self.assertEqual(llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", video_seconds=480, video_start=100), {"ok": True})
            first = llm.last_model
            self.assertEqual(llm.askable(video=True, avoid={first})[0], "gemini-3.1-flash-lite")
            self.assertEqual(llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", avoid={first}), {"ok": True})
            self.assertEqual((first, llm.last_model), ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"))
            meta = [[p["video_metadata"] for p in body["contents"][0]["parts"] if "video_metadata" in p][0] for model, body in sent]
            self.assertEqual(meta, [{"start_offset": "100s", "end_offset": "580s"}, {"start_offset": "0s", "end_offset": "480s"}])
            # nobody else to ask is not a question that went unanswered
            asked = llm.requests
            self.assertIsNone(llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", avoid=set(llm.gemini_models(False))))
            self.assertEqual((llm.requests, llm.unanswered, llm.last_model, len(sent)), (asked, 0, None, 2))


if __name__ == "__main__":
    unittest.main()
