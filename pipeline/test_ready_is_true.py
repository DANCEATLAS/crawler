"""The starting line says only what is true (AR-2, 22 December 2026): offline tests.

A second reader of the library found dances counted as ready whose "basic steps" were a list the writer made while the
same profile said its sources do not describe the footwork, and dances counted as ready of which no lesson was ever
watched. The rule now: where the sources are silent the writer's list fills nothing and is not shown, and "video to learn
from" is a lesson."""
import unittest

from . import build_catalog, readiness
from .common import jload
from .test_engine import full_record
from .test_foundation import TemporaryProject, record

STYLE, QC = {"hero_qc": {"verdict": "pass"}}, {"publish_gate": "publish"}
LESSON = {"extraction": {"steps_taught": [{"name": "basic", "counts": "1-2"}, {"name": "turn", "counts": "3-4"}], "counting_scheme": "1-2-3-4",
                         "lesson_structure": [{}, {}, {}], "common_mistakes": ["rushing"]}}
THIN = {"extraction": {"steps_taught": [{"name": "basic", "counts": "1-2"}, {"name": "turn", "counts": "3-4"}], "counting_scheme": "1-2-3-4", "lesson_structure": [{}]}}
SHOW = {"observation": {"posture": "Upright torso, knees soft, weight forward.", "arms_and_hands": "Arms swing freely from the shoulder.",
                        "formation_and_space": "Two facing lines travelling sideways.", "signature_moments": [{"what": "a"}, {"what": "b"}]}}
LADDER = [{"level": "beginner"}, {"level": "improver"}, {"level": "advanced"}]


def silent():
    rec = full_record()
    rec["profile"]["movement_profile"]["footwork"] = "not described in sources"
    rec["profile"]["episode_brief"] = {"lesson_ladder": LADDER}
    return rec


class TheStandard(unittest.TestCase):
    def test_it_has_a_new_name(self):
        self.assertEqual(readiness.STANDARD, "AR-2")
        self.assertEqual(readiness.LABEL["study_video"], "a lesson the machine studied, with timestamps")
        self.assertEqual(len(readiness.ITEMS), 15)


class TheWritersListWhereTheSourcesAreSilent(unittest.TestCase):
    def test_it_fills_nothing(self):
        out = readiness.evaluate(STYLE, silent(), QC, [THIN])
        self.assertIn("lesson_plan", out["missing"])            # three steps and a ladder of three, and none of it counts
        self.assertEqual(out["state"], "building")

    def test_a_lesson_that_was_watched_fills_what_the_text_cannot(self):
        out = readiness.evaluate(STYLE, silent(), QC, [LESSON])
        self.assertEqual((out["state"], out["missing"]), ("active_ready", []))
        self.assertEqual((out["via"]["lesson_plan"], out["via"]["footwork_counts"]), ("lesson", "lesson"))

    def test_an_empty_movement_section_is_silent_too(self):
        rec = silent()
        del rec["profile"]["movement_profile"]["footwork"]
        self.assertIn("lesson_plan", readiness.evaluate(STYLE, rec, QC, [THIN])["missing"])

    def test_where_the_footwork_is_described_the_list_counts_as_before(self):
        rec = full_record()
        rec["profile"]["episode_brief"] = {"lesson_ladder": LADDER}
        out = readiness.evaluate(STYLE, rec, QC, [THIN])
        self.assertNotIn("lesson_plan", out["missing"])
        self.assertNotIn("lesson_plan", out["via"])             # filled by the text

    def test_counts_written_in_the_list_do_not_count_either(self):
        rec = silent()
        rec["profile"]["teaching"]["basic_steps"] = ["Step forward on count 1, close on 2, step back on 3, close on 4"] * 3
        out = readiness.evaluate(STYLE, rec, QC, [])
        self.assertIn("footwork_counts", out["missing"])
        self.assertIn("lesson_plan", out["missing"])


class VideoToLearnFromIsALesson(unittest.TestCase):
    def test_a_performance_alone_does_not_make_a_dance_ready(self):
        out = readiness.evaluate(STYLE, full_record(), QC, [], [SHOW])
        self.assertEqual((out["state"], out["missing"]), ("building", ["study_video"]))

    def test_a_lesson_does(self):
        out = readiness.evaluate(STYLE, full_record(), QC, [LESSON], [])
        self.assertEqual((out["state"], out["via"]["study_video"]), ("active_ready", "lesson"))

    def test_a_withheld_dance_is_not_asked_for_a_lesson(self):
        rec = full_record()
        rec["profile"]["is_sacred"] = True
        out = readiness.evaluate(STYLE, rec, QC, [], [SHOW])
        self.assertEqual((out["state"], out["missing"]), ("story_ready_teaching_withheld", []))


class WhatIsPublished(unittest.TestCase):
    def deep(self, footwork):
        return {"movement_profile": {"footwork": footwork, "posture": "upright"}, "teaching": {"basic_steps": ["Step to the side"], "formation": "a circle"},
                "episode_brief": {"logline": "A story.", "lesson_ladder": LADDER}}

    def test_the_list_is_not_shown_where_the_sources_are_silent(self):
        d = self.deep("not described in sources")
        self.assertTrue(build_catalog.honest_steps(d))
        self.assertEqual(d["teaching"], {"formation": "a circle", "steps_not_shown": build_catalog.NOT_SHOWN})
        self.assertEqual(d["episode_brief"], {"logline": "A story."})
        self.assertEqual(d["movement_profile"]["posture"], "upright")          # what the sources do describe stays
        self.assertFalse(build_catalog.honest_steps(d))                        # nothing more to take out

    def test_it_is_shown_where_the_footwork_is_described(self):
        d = self.deep("Three steps to four beats, the weight changing on one, two and three.")
        self.assertFalse(build_catalog.honest_steps(d))
        self.assertEqual(d["teaching"]["basic_steps"], ["Step to the side"])
        self.assertIn("lesson_ladder", d["episode_brief"])

    def test_a_profile_with_no_list_is_left_alone(self):
        d = {"movement_profile": {}, "teaching": {"formation": "a circle"}}
        self.assertFalse(build_catalog.honest_steps(d))
        self.assertEqual(d["teaching"], {"formation": "a circle"})


class TheBuild(TemporaryProject):
    def test_the_file_of_deep_profiles_shows_no_list_the_sources_do_not_carry(self):
        self.save("app_catalog.json", {"styles": {s: {"slug": s, "name": s.title()} for s in ("soca", "salsa")}})
        q = {"publish_gate": "publish", "qc_score": 9}
        self.save("pipeline_state/qc_index.json", {"soca": q, "salsa": q})
        for slug, footwork in (("soca", "not described in sources"), ("salsa", "Three steps to four beats, the weight changing on one, two and three.")):
            r = record(slug)
            r["profile"].update(teaching={"basic_steps": ["A rotation of the hips and waist"], "formation": "a crowd"}, movement_profile={"footwork": footwork},
                                episode_brief={"logline": "A story.", "lesson_ladder": LADDER})
            self.save(f"research_results/{slug}.json", r)
            self.save(f"qc_results/{slug}.json", dict(q, is_sacred=False))
        build_catalog.run()
        deep = jload("public/catalog/profiles_v2.json")["profiles"]
        self.assertEqual(deep["soca"]["teaching"], {"formation": "a crowd", "steps_not_shown": build_catalog.NOT_SHOWN})
        self.assertNotIn("lesson_ladder", deep["soca"]["episode_brief"])
        self.assertEqual(deep["salsa"]["teaching"]["basic_steps"], ["A rotation of the hips and waist"])
        self.assertEqual(jload("public/catalog/stats.json")["counters"]["deep_profile_steps_not_shown"], 1)


if __name__ == "__main__":
    unittest.main()
