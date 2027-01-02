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

    def test_every_pile_of_waiting_work_is_said_with_its_pace_and_whose_it_is(self):
        # 31 December 2026: read by hand from the night of 30 December, 133 of 310 minutes were used and 262 of a thousand cheap questions were asked while
        # eleven hundred films of lessons waited; and the count of lessons waiting said 2, because it did not hold the films found on the teachers' shelves.
        def at(stage, started, finished, notes=(), **counters):
            return {"stage": stage, "started": started, "finished": finished, "counters": counters, "notes": list(notes), "errors": []}
        night = [at("health", "2026-12-30T17:00:00Z", "2026-12-30T17:01:00Z"),
                 at("pairs", "2026-12-30T17:01:00Z", "2026-12-30T17:06:00Z", ["answered by: gemini-3.5-flash-lite 4, gemini-3.1-flash-lite 4"], tonight_read=4, pairs_waiting=3793),
                 at("pedagogy", "2026-12-30T17:10:00Z", "2026-12-30T18:06:00Z", ["model trouble: overloaded 9", "answered by: gemini-3.5-flash-lite 46, gemini-3.1-flash-lite 39, gemini-3.6-flash 5"], video_ok=3, video_not_a_lesson=1),
                 at("shelves", "2026-12-30T18:06:00Z", "2026-12-30T18:16:00Z", shelves_due=732, shelves_read=299, candidates_waiting_for_the_study=3),
                 at("music", "2026-12-30T18:16:00Z", "2026-12-30T18:17:00Z", asked=1, waiting_for_another_night=269),
                 at("witness", "2026-12-30T18:17:00Z", "2026-12-30T18:29:00Z", verdict_read=48, dances_waiting_to_be_read=456),
                 at("free_music", "2026-12-30T18:29:00Z", "2026-12-30T18:30:00Z", candidates_so_far=756, candidates_read_so_far=0),
                 at("inner", "2026-12-30T18:30:00Z", "2026-12-30T18:31:00Z", with_a_count=501, with_a_count_tied_to_a_beat_of_the_music=2, of_them_waiting_for_a_lesson_to_be_heard=58),
                 at("build", "2026-12-30T17:06:00Z", "2026-12-30T17:06:00Z", pages_a_rule_cannot_judge_waiting_for_a_reading=219),
                 at("near", "2026-12-30T18:29:00Z", "2026-12-30T18:29:00Z", named_and_not_on_the_list=111),
                 at("dossier", "2026-12-30T18:36:00Z", "2026-12-30T18:36:00Z", subjects_of_a_dance_nothing_speaks_of=4477),
                 at("pairs", "2026-12-30T18:31:00Z", "2026-12-30T18:36:00Z", tonight_read=14, pairs_waiting=3813),
                 at("redteam", "2026-12-30T18:36:00Z", "2026-12-30T18:37:00Z", candidates_waiting_for_a_judgement=70),
                 # the round that goes back to what waits: what its turns counted stands under the stage's name, and a total counted again stands over the earlier one
                 at("again", "2026-12-30T18:37:00Z", "2026-12-30T19:37:00Z", ["answered by: gemini-3.1-flash-lite 100"], watch_video_ok=30, watch_video_not_a_lesson=10, pairs_tonight_read=40,
                    pairs_pairs_waiting=3773, music_asked=59, music_waiting_for_another_night=210, witness_verdict_read=24, witness_dances_waiting_to_be_read=432,
                    beat_tonight_lessons_heard_by_both=56, beat_lessons_waiting_to_be_heard=786)]
        self.world(runs=[at("places", "2026-12-29T19:00:00Z", "2026-12-29T19:01:00Z", places_open=25, places_unknown=16)] + night)     # a stage the night did not run: its newest record
        self.save("pipeline_state/shelves.json", {"waiting": {"shelf%d" % i: {"slugs": ["waltz"]} for i in range(3)} | {"w0": {"slugs": ["waltz"]}}})    # one of them was watched since
        self.save("pipeline_state/returns.json", {"history": [{"night": "2026-12-29", "piles": {"lessons_to_watch": 30, "pairs_to_compare": 3700, "recordings_to_look_up": 269}}, {"night": "2026-12-28"}]})
        m = returns.measure(".", today="2026-12-30")
        p = {x["key"]: x for x in m["the_piles"]}
        self.assertEqual(m["stages"]["pedagogy"]["figures"]["lessons_waiting"], 11)                  # eight of the search's own finds and three from the shelves
        self.assertEqual((p["lessons_to_watch"]["waits"], p["lessons_to_watch"]["worked_last_night"], p["lessons_to_watch"]["arrived_last_night"], p["lessons_to_watch"]["nights_at_this_pace"]), (11, 44, 25, 1))
        self.assertEqual((p["pairs_to_compare"]["waits"], p["pairs_to_compare"]["worked_last_night"], p["pairs_to_compare"]["arrived_last_night"], p["pairs_to_compare"]["nights_at_this_pace"]), (3773, 58, 131, 66))
        self.assertIn("as many arrive as are worked, and the pile does not shrink", p["pairs_to_compare"]["says"])
        self.assertEqual(p["recordings_to_look_up"]["says"], "dances whose named recordings wait to be looked up in the catalogue: 210 wait; the night worked 60 and 1 arrived; at this pace and with no more arriving, 4 nights")
        self.assertEqual((p["dances_for_the_second_witness"]["waits"], p["dances_for_the_second_witness"]["worked_last_night"], p["dances_for_the_second_witness"]["arrived_last_night"]), (432, 72, None))   # no night before kept it
        self.assertEqual((p["shelves_to_read"]["waits"], p["shelves_to_read"]["nights_at_this_pace"]), (433, 2))
        for key, waits, why in (("free_recordings_to_read", 756, "no reader of a recording is built"), ("counts_to_tie_to_a_beat", 58, "the night hears their lessons first (the pile above); a dance leaves this pile when a lesson of it is heard tied, or when every lesson of it was heard"),
                                ("pages_to_read", 219, "a reading decides whether the article is about the dance, wider than it, or about another; no reader of such a page is built"),
                                ("names_not_on_the_list", 111, "the finder of dances reads three catalogues and not the profiles' own words"),
                                ("subjects_nothing_speaks_of", 4477, "no stage asks a source for what a dance lacks: the night reads each place once, for everything"),
                                ("places_to_read", 41, "a place is read only after a session reads its terms and writes its reader"), ("candidates_to_judge", 70, "only a session judges a candidate")):
            self.assertEqual((p[key]["waits"], p[key]["whose"], p[key]["worked_last_night"], p[key]["says"].endswith("nothing works them: " + why)), (waits, returns.SESSION, None, True))
        self.assertEqual((p["lessons_to_hear"]["waits"], p["lessons_to_hear"]["worked_last_night"], p["lessons_to_hear"]["nights_at_this_pace"], p["lessons_to_hear"]["whose"]), (786, 56, 15, returns.MACHINE))   # the hearing in the night's round (1 January 2027)
        self.assertNotIn("pictures_to_find", p)                                                      # no record counts it: it is left out, not written as none
        self.assertEqual((m["the_night"]["minutes_in_stages"], m["the_night"]["answers_of_the_cheap_readers"]), (153, 193))
        self.assertEqual(m["the_night"]["says"], "the night's stages took 153 of the 310 minutes the night may take, and its cheap readers answered 193 of about 1000 questions free each day")
        rec = returns.run(".", today="2026-12-30")
        doc = jload("pipeline_state/returns.json", {})
        self.assertEqual(([x["key"] for x in doc["the_piles"]], doc["the_night"]["minutes_in_stages"]), ([x["key"] for x in m["the_piles"]], 153))
        self.assertEqual((doc["history"][-1]["piles"]["pairs_to_compare"], doc["history"][-1]["minutes"], doc["history"][-1]["cheap_answers"], [h["night"] for h in doc["history"]]), (3773, 153, 193, ["2026-12-29", "2026-12-28", "2026-12-30"]))
        self.assertEqual((rec["counters"]["piles_of_waiting_work"], rec["counters"]["piles_nothing_works"], rec["counters"]["piles_that_do_not_shrink"]), (13, 7, 1))
        # what the piles are for, as a pace: the dances that reached the line of late
        moves = doc["the_line"]["moves"]
        self.assertEqual((moves["ready"], moves["on_the_way"], moves["since_the_night_before"], moves["nights_read"]), (1, 2, None, 0))    # one night counted the line: no pace is said from it
        self.assertEqual(moves["says"], "the line: 1 dances are ready and 2 are on the way")
        kept = [{"night": "2026-12-%02d" % (10 + n), "ready": 180 + 6 * n} for n in range(20)]                # twenty nights, six dances a night
        got = returns.line_moves(kept + [{"night": "2026-12-30", "ready": 300}], {"ready": 300, "on_the_way": 901})
        self.assertEqual((got["since_the_night_before"], got["a_night_of_late"], got["nights_read"], got["nights_at_this_pace"]), (6, 6.0, returns.PACE_NIGHTS, 151))
        self.assertEqual(got["says"], "the line: 300 dances are ready and 901 are on the way; +6 since the night before, 6.0 a night over the last 14 nights; at that pace the dances on the way take 151 nights")
        self.assertIn("do not reach it", returns.line_moves([{"night": "a", "ready": 300}, {"night": "b", "ready": 298}], {"ready": 298, "on_the_way": 901})["says"])
        self.assertIn(moves["says"], rec["notes"])
        for said in (m["the_night"]["says"], p["pairs_to_compare"]["says"], p["free_recordings_to_read"]["says"]):
            self.assertIn(said, rec["notes"])                                                        # in the record itself: whoever reads the night's newest records reads it
        # the crawl before the night: the searches it asked of those it may, when its own report counts them
        self.save("pipeline_state/crawl_report.json", {"stops": [], "searches": {"asked": 3, "it_may_ask": 80}})
        said = returns.measure(".", today="2026-12-30")["the_night"]
        self.assertEqual((said["searches_the_crawl_asked"], said["searches_the_crawl_may_ask"], said["says"].endswith("; the crawl before it asked 3 of the 80 searches of the video service it may ask")), (3, 80, True))
        self.save("pipeline_state/crawl_report.json", {"stops": []})                                  # a report that does not count them: nothing is said
        self.assertNotIn("searches_the_crawl_asked", returns.measure(".", today="2026-12-30")["the_night"])
        # a pile the night worked none of is said so, and the limit of the night's step stands as the workflow has it
        self.world(runs=[at("health", "2026-12-31T17:00:00Z", "2026-12-31T17:01:00Z"), at("music", "2026-12-31T17:01:00Z", "2026-12-31T17:02:00Z", waiting_for_another_night=269)])
        m = returns.measure(".", today="2026-12-31")
        self.assertEqual([x["says"] for x in m["the_piles"] if x["key"] == "recordings_to_look_up"], ["dances whose named recordings wait to be looked up in the catalogue: 269 wait; the night worked none of them"])
        import os
        workflow = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(returns.__file__))), ".github", "workflows", "atlas_daily.yml")
        self.assertIn("timeout-minutes: %d" % returns.NIGHT_MAY_TAKE, open(workflow, encoding="utf-8").read())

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
