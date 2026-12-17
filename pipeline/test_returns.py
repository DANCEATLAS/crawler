"""Offline checks for the stage that reads what each automation gave back for what it spent (14 December 2026): a stage
that ran without error and gave little is marked, in one sentence made from its own records, and the checklist no longer
calls it "works every night"."""
import unittest
from unittest.mock import patch

from . import checklist as C
from . import returns
from .common import jload
from .test_foundation import TemporaryProject

NIGHT = "2026-12-13T01:16:03Z"


def run_of(stage, **counters):
    return {"stage": stage, "started": NIGHT, "finished": NIGHT, "counters": counters, "errors": []}


class ReturnsTests(TemporaryProject):
    def world(self, **more):
        judged = {"cuba": ("reject", ["not_a_dance"]), "bhutan": ("reject", ["not_a_dance", "country"]), "kolo-2": ("review", ["not_duplicate"]), "shumka": ("publish", []), "old": ("reject", ["not_a_dance"])}
        judged.update({"junk%d" % i: ("reject", ["not_a_dance"]) for i in range(8)})
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": g, "reasons": r, "researched_at": "2026-11-01T00:00:00Z" if s == "old" else "2026-12-10T00:00:00Z"} for s, (g, r) in judged.items()})
        self.save("pipeline_state/research_index.json", dict({s: {"kind": "new", "researched_at": "2026-12-10T00:00:00Z"} for s in judged}, waltz={"kind": "enrich", "researched_at": "2026-12-01T00:00:00Z"}))
        self.save("pipeline_state/candidates.json", {"a": {"status": "queued"}, "b": {"status": "queued"}, "c": {"status": "researched"}})
        self.save("dance_list.json", [{"slug": s, "publish": True, "has_hero": s == "waltz"} for s in ("waltz", "polka", "hora", "jig")])
        self.save("crawler_cache.json", {"polka": {"status": "blank", "tried_at": "2026-12-01"}, "hora": {"status": "blank", "rule": 2, "left_out": {"fewer than 5 likes": 3}}, "jig": {"hero_video_youtube_id": "v"}})
        self.save("tutorial_results.json", {"waltz": {"lessons": [{"youtube_id": "w%d" % i} for i in range(9)]}})
        self.save("pedagogy/videos/w0.json", {"youtube_id": "w0", "status": "ok", "extraction": {"language": "Spanish (Mexico)"}})
        for n, said in enumerate(("English", "en", "es", "Indonesian and English", "unknown", "")):          # the language the reader named for each lesson it watched
            self.save("pedagogy/videos/lang%d.json" % n, {"youtube_id": "lang%d" % n, "status": "ok", "extraction": {"language": said}})
        self.save("pedagogy/videos/not.json", {"youtube_id": "not", "status": "not_a_lesson", "extraction": {"language": "English"}})
        self.save("pipeline_state/active_ready.json", {"profiles": {"waltz": {"state": "active_ready", "missing": []}, "polka": {"state": "building", "missing": ["footwork_counts"]},
                                                                    "hora": {"state": "building", "missing": ["footwork_counts", "hero_video"]}, "jig": {"state": "not_published", "missing": ["published"]}}})
        runs = [run_of("health"), run_of("research", llm_requests=60, screen_not_a_dance=5, screen_listed_already=2, waiting_to_be_read=9), run_of("pedagogy", video_ok=1, video_not_a_lesson=1, steps_ok=1, steps_no_counts=6, steps_differ=3, llm_requests=30),
                run_of("hero_qc"), run_of("canon", asked_so_far=60, dances_with_a_song=5, dances_whose_music_has_another_name_or_none=40), run_of("free_music", candidates_so_far=7, dances_with_a_candidate_so_far=3),
                run_of("episodes", status_complete=30, status_draft=20), run_of("experience"), run_of("near")]
        self.save("pipeline_state/runs.json", runs + list(more.get("runs") or []))

    def test_each_stage_says_what_came_of_what_it_spent_and_is_marked_by_a_written_rule(self):
        self.world()
        m = returns.measure(".", today="2026-12-14")["stages"]
        self.assertEqual((m["research"]["weak"], m["research"]["figures"]), (True, {"new_researched": 12, "published": 1, "not_dances": 10, "listed_already": 1, "queued": 2, "listed_never_researched": 3, "taken_out_before_the_writer": 7}))
        self.assertIn("of 12 new candidates the writer researched in 7 days, 1 were published; 10 were not dances and 1 were second pages of listed dances; last night two readers took 7 out of the queue before the writer and 9 wait to be read",
                      m["research"]["says"])                                              # the profile judged in November is outside the seven days
        self.assertEqual((m["pedagogy"]["weak"], m["pedagogy"]["figures"]["lessons_waiting"], m["pedagogy"]["figures"]["steps_counted"]), (True, 8, 1))        # eight found lessons wait and two were watched: more than three nights long
        # 17 December 2026: the languages the lessons watched are taught in, by the reader's own word. "es" and "Spanish (Mexico)" are one language; a lesson with no language named, and a video that is not a lesson, are left out
        f = m["pedagogy"]["figures"]
        self.assertEqual((f["lessons_with_a_language_named"], f["taught_in_english"], f["languages_named"], f["lessons_by_language"]), (5, 2, 3, {"english": 2, "spanish": 2, "indonesian": 1}))
        self.assertIn("of 5 lessons watched whose reader named the language, 2 are taught in English; 3 languages are named in all (after English: spanish 2, indonesian 1)", m["pedagogy"]["says"])
        self.assertEqual([returns.language(x) for x in ("Bahasa Indonesia", "Mandarin Chinese / English", "N/A", None, "Acoli")], ["indonesian", "chinese", "", "", "acholi"])
        self.assertEqual((m["hero_qc"]["weak"], m["hero_qc"]["figures"]), (True, {"without_a_film": 2, "looked_for_under_the_newest_search": 1, "left_out_by_reason": {"fewer than 5 likes": 3}}))
        self.assertEqual((m["canon"]["weak"], m["free_music"]["weak"], m["free_music"]["says"], m["episodes"]["weak"]), (True, True, "7 free recordings gathered for 3 dances; 0 read; 0 offered to a learner", False))
        self.assertEqual(m["experience"]["says"], "1 dances are ready and 2 are on the way; they lack most: footwork_counts 2, hero_video 1; 1 lack one item only (footwork_counts 1)")
        self.assertEqual((m["health"]["weak"], m["health"]["figures"]["questions_asked_last_night"]), (False, 90))                                           # few lessons wait: an idle night is not marked for that
        self.assertNotIn("near", m)                                                                                                                           # no rule is written for it: it is left out, not called good

    def test_a_subject_of_study_with_a_record_is_not_a_subject_read(self):
        # 17 December 2026: twelve subjects about the person had a record ("thin", "no sources") and not one finding, and nothing counted it
        from . import teaching as T
        older = [k for k, *_ in T.SCIENCE if k not in T.PERSON_TOPICS]
        for k in older[:10]:
            self.save("pedagogy/science/%s.json" % k, {"key": k, "status": "ok", "findings": [{}, {}]})
        self.save("pedagogy/science/%s.json" % older[10], {"key": older[10], "status": "thin", "findings": []})
        for k in T.PERSON_TOPICS[:5]:
            self.save("pedagogy/science/%s.json" % k, {"key": k, "status": "thin", "findings": []})
        self.save("pedagogy/science/paper-med-1.json", {"key": "paper-med-1", "status": "ok"})                # a paper of the open search is not a subject
        self.world(runs=[run_of("teaching", science_thin=5, science_no_sources=1)])
        m = returns.measure(".", today="2026-12-17")["stages"]["teaching"]
        self.assertEqual((m["weak"], m["figures"]), (True, {"subjects": len(T.SCIENCE), "stand_on_findings": 10, "about_the_person": 32, "about_the_person_that_stand": 0, "a_record_and_nothing_stood": 6,
                                                            "stood_last_night": 0, "did_not_stand_last_night": 6, "left_for_the_index": 0}))
        self.assertIn("of the 32 about the person, 0; 6 have a record on which nothing stood; last night 0 were read and stood and 6 did not stand", m["says"])
        for k in T.PERSON_TOPICS[:20]:
            self.save("pedagogy/science/%s.json" % k, {"key": k, "status": "ok", "findings": [{}, {}]})
        self.world(runs=[run_of("teaching", science_ok=4, science_left_for_a_night_the_index_answers=2)])
        m = returns.measure(".", today="2026-12-18")["stages"]["teaching"]
        self.assertEqual((m["weak"], m["figures"]["about_the_person_that_stand"], m["says"].endswith("; 2 were left unread because an index of papers did not answer")), (False, 20, True))

    def test_the_file_is_written_with_a_history_and_the_checklist_calls_a_weak_stage_working_in_part(self):
        self.world()
        with patch("builtins.print"):
            first = returns.run(".", today="2026-12-13")
            returns.run(".", today="2026-12-14")
            returns.run(".", today="2026-12-14")
        doc = jload("pipeline_state/returns.json")
        self.assertEqual((first["counters"]["stages_that_gave_little"], doc["contract"], [h["night"] for h in doc["history"]], doc["history"][-1]["weak"], jload("public/catalog/returns.json")["stages"] == doc["stages"]),
                         (5, "da_returns_v1", ["2026-12-13", "2026-12-14"], ["canon", "free_music", "hero_qc", "pedagogy", "research"], True))
        world = C.World(".")
        text, state, figure = world.resolve("stage", "research")
        self.assertEqual((state, figure.startswith("last ran 2026-12-13; no error; it gave little for what it spent: of 12 new candidates")), ("partial", True))
        self.assertEqual((world.resolve("stage", "episodes")[1], world.resolve("stage", "episodes")[2]), ("nightly", "last ran 2026-12-13; no error; 30 of 50 episode packs are complete"))
        self.assertEqual(world.resolve("stage", "near")[1:], ("nightly", "last ran 2026-12-13; no error"))                                                     # a stage nothing is written for stays as it was


if __name__ == "__main__":
    unittest.main()
