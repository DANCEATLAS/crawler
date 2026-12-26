"""What the writer may not fill (pipeline/research.py, rule 13 and keep_to_the_sources; 22 December 2026): offline tests.

The contract asked the writer for a ladder of lessons with drills and a credible instructor for every dance, and for a
version for older people and for children that it was allowed to derive. So it wrote them where its sources say nothing
of the footwork, and for dances it called sacred itself. A rule in a contract is not a rule that is kept: the function is."""
import copy
import unittest

from . import build_catalog, research
from .common import jload
from .taxonomy import FAMILIES, REGIONS
from .test_foundation import TemporaryProject, record

STEPS = ["Step to the side on count one", "Close the feet on count two", "Step back on count three"]
LADDER = [{"level": "beginner", "drills": ["walk the basic"]}, {"level": "improver", "drills": ["add the turn"]}, {"level": "advanced", "drills": ["style it"]}]
VERSIONS = {"seniors": {"seated_version": "From a chair, tap the feet in turn.", "avoid": ["turning fast"]}, "children": {"game_version": "A game of statues."}, "derived": True}


def profile(footwork, sacred=False):
    return {"name": "A dance", "is_sacred": sacred, "movement_profile": {"footwork": footwork, "posture": "upright"},
            "teaching": {"basic_steps": list(STEPS), "formation": "a circle", "rhythm": "four beats"},
            "episode_brief": {"logline": "A story.", "lesson_ladder": copy.deepcopy(LADDER), "instructor_persona": "A warm teacher from the village who learned it from her mother"},
            "adaptations": copy.deepcopy(VERSIONS)}


class TheContract(unittest.TestCase):
    def test_it_says_what_may_not_be_filled_and_still_takes_its_two_lists(self):
        text = research.EDITORIAL.format(regions=", ".join(REGIONS), families=", ".join(FAMILIES.keys()))
        self.assertIn("13. WHAT YOU MAY NOT FILL", text)
        self.assertIn("An empty list here is the right answer", text)
        self.assertLess(text.index("13. WHAT YOU MAY NOT FILL"), text.index("Output JSON with keys"))


class WhereTheSourcesAreSilent(unittest.TestCase):
    def test_no_step_no_drill_and_no_version_is_kept(self):
        p = profile("not described in sources")
        self.assertEqual(research.keep_to_the_sources(p), ["basic_steps", "lesson_ladder", "adaptations"])
        self.assertEqual(p["teaching"], {"basic_steps": [], "formation": "a circle", "rhythm": "four beats"})        # what the sources do say stays
        self.assertEqual(p["episode_brief"]["lesson_ladder"], [])
        self.assertEqual(p["adaptations"], {"withheld": research.SILENT, "derived": True})
        self.assertTrue(p["episode_brief"]["instructor_persona"])                                                    # the dance may be taught one day: the instructor stays
        self.assertEqual(research.keep_to_the_sources(p), [])                                                        # a second time there is nothing to take out

    def test_a_section_that_is_missing_or_only_says_the_detail_is_not_described_is_silent(self):
        for footwork in (None, "", "Slow steps with the music; the detailed footwork is not described in sources"):
            self.assertIn("basic_steps", research.keep_to_the_sources(profile(footwork)), footwork)

    def test_a_profile_whose_sources_describe_the_footwork_is_left_as_it_is(self):
        p = profile("Three steps to four beats, the weight changing on one, two and three.")
        before = copy.deepcopy(p)
        self.assertEqual(research.keep_to_the_sources(p), [])
        self.assertEqual(p, before)

    def test_what_is_not_a_profile_is_left_alone(self):
        self.assertEqual(research.keep_to_the_sources(None), [])
        self.assertEqual(research.keep_to_the_sources({"name": "bare"}), ["basic_steps"][:0])
        thin = {"movement_profile": {"footwork": "not described in sources"}, "teaching": "none", "episode_brief": None, "adaptations": {"derived": True}}
        self.assertEqual(research.keep_to_the_sources(thin), [])


class ADanceTheWriterCallsSacred(unittest.TestCase):
    def test_gets_no_step_drill_game_or_instructor_whatever_the_sources_describe(self):
        p = profile("Three steps to four beats, the weight changing on one, two and three.", sacred=True)
        self.assertEqual(research.keep_to_the_sources(p), ["basic_steps", "lesson_ladder", "instructor_persona", "adaptations"])
        self.assertEqual((p["teaching"]["basic_steps"], p["episode_brief"]["lesson_ladder"], p["episode_brief"]["instructor_persona"]), ([], [], ""))
        self.assertEqual(p["adaptations"]["withheld"], "sacred or restricted dance: no teaching adaptations")
        self.assertEqual(p["movement_profile"]["footwork"], "Three steps to four beats, the weight changing on one, two and three.")   # how it is danced is part of its story

    def test_a_note_that_was_already_there_is_kept(self):
        p = profile("not described in sources", sacred=True)
        p["adaptations"] = {"withheld": "sacred or restricted dance: no teaching adaptations", "derived": True}
        self.assertNotIn("adaptations", research.keep_to_the_sources(p))


class TheWriterIsHeldToIt(unittest.TestCase):
    def test_whatever_the_model_returns(self):
        out = research.normalize({"name": "Soca", "is_sacred": False, "movement_profile": {"footwork": "not described in sources"},
                                  "teaching": {"basic_steps": STEPS}, "episode_brief": {"lesson_ladder": LADDER, "beats": []}, "adaptations": VERSIONS})
        self.assertEqual((out["teaching"]["basic_steps"], out["episode_brief"]["lesson_ladder"]), ([], []))
        self.assertEqual(out["adaptations"], {"withheld": research.SILENT, "derived": True})
        kept = research.normalize({"name": "Salsa", "is_sacred": False, "movement_profile": {"footwork": "Three steps to four beats, the weight changing on one, two and three."},
                                   "teaching": {"basic_steps": STEPS}, "episode_brief": {"lesson_ladder": LADDER}, "adaptations": VERSIONS})
        # 26 December 2026: steps the sources describe stay; the ladder, the instructor and the versions for seniors and
        # children are the writer's own for every dance, and a profile written from now carries none of them
        self.assertEqual((kept["teaching"]["basic_steps"], kept["episode_brief"]["lesson_ladder"]), (STEPS, []))
        self.assertEqual(kept["adaptations"], {"withheld": research.WRITER_ALONE, "derived": True})


class TheStoredRecords(TemporaryProject):
    def test_the_build_holds_a_profile_written_before_the_rule_to_it(self):
        self.save("app_catalog.json", {"styles": {s: {"slug": s, "name": s.title()} for s in ("soca", "salsa")}})
        q = {"publish_gate": "publish", "qc_score": 9}
        self.save("pipeline_state/qc_index.json", {"soca": q, "salsa": q})
        for slug, footwork in (("soca", "not described in sources"), ("salsa", "Three steps to four beats, the weight changing on one, two and three.")):
            r = record(slug)
            r["profile"].update(profile(footwork), name=slug.title())
            self.save(f"research_results/{slug}.json", r)
            self.save(f"qc_results/{slug}.json", dict(q, is_sacred=False))
        build_catalog.run()
        soca, salsa = jload("research_results/soca.json"), jload("research_results/salsa.json")
        self.assertEqual((soca["profile"]["teaching"]["basic_steps"], soca["profile"]["episode_brief"]["lesson_ladder"]), ([], []))
        self.assertEqual(soca["profile"]["adaptations"]["withheld"], research.SILENT)
        self.assertEqual(soca["researched_at"], "2026-01-01T00:00:00Z")                  # the day it was researched is not touched: nothing is judged again for this
        self.assertEqual(salsa["profile"]["teaching"]["basic_steps"], STEPS)
        self.assertEqual(jload("public/catalog/stats.json")["counters"]["research_records_held_to_their_sources"], 1)
        deep = jload("public/catalog/profiles_v2.json")["profiles"]
        self.assertNotIn("adaptations", deep["soca"])              # shown for no dance since 26 December 2026
        self.assertNotIn("Step to the side", str(deep["soca"]))
        build_catalog.run()
        self.assertNotIn("research_records_held_to_their_sources", jload("public/catalog/stats.json")["counters"])     # a second build finds nothing to do


if __name__ == "__main__":
    unittest.main()
