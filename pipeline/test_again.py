"""pipeline/again.py: the night goes back to what waits (31 December 2026).

The owner, that day: the machine is to work better, faster, deeper; what matters is that it is finished and works, with less told to him. Read from the
night of 30 December: 133 of 310 minutes used, 262 of the day's thousand cheap questions asked, and every stage with work waiting had stopped at a
budget or a rule of stopping a session once typed. These tests hold the round to what it says of itself: turns in a written order; a stage with
nothing waiting is left; the clock and what is left aside of the day end it; a fault in a turn is a note; one record, and none beside the night's own.
"""
import datetime
import json
import os
import unittest
from unittest.mock import patch

from . import again as A
from . import common as C
from . import run as R
from .test_foundation import TemporaryProject


def record(stage, counters=None, notes=(), started=None, errors=()):
    return {"stage": stage, "started": started or C.now_iso(), "finished": C.now_iso(), "counters": dict(counters or {}), "notes": list(notes), "errors": list(errors)}


class Clock:
    """A clock that a turn moves on: nothing here waits for real time."""
    def __init__(self, at=1_000_000.0):
        self.at = at

    def time(self):
        return self.at

    def sleep(self, seconds):
        self.at += seconds


NOTHING = {"llm_requests": 0, "llm_unanswered": 0, "asked": 0, "tonight_read": 0, "questions": 0}


class Again(TemporaryProject):
    def stages(self, clock, plan, called):
        """plan: key -> list of (minutes the turn takes, counters, notes) for each of its turns in order; after the list, a turn that does nothing."""
        def turn_of(key):
            def turn(minutes):
                called.append((key, round(minutes, 1)))
                took, counters, notes = plan[key].pop(0) if plan.get(key) else (1, NOTHING, [])
                clock.at += 60 * took
                rep = C.Report({"watch": "pedagogy"}.get(key, key))
                for k, v in counters.items():
                    rep.inc(k, v)
                for n in notes:
                    rep.note(n)
                return rep.finish()
            return turn
        return {key: (A.STAGES[key][0], turn_of(key)) + A.STAGES[key][2:] for key in A.STAGES}

    def round(self, plan, night_minutes_gone=133, runs=(), body_read=True, by_hand=None):
        clock, called = Clock(), []
        self.save("pipeline_state/runs.json", list(runs))
        with patch.object(A.time, "time", side_effect=clock.time), patch.object(A.time, "sleep", side_effect=clock.sleep), patch.dict(A.STAGES, self.stages(clock, plan, called)), \
                patch.object(A, "body_read_tonight", return_value=body_read):
            rec = A.run(night_began=None if by_hand else clock.at - 60 * night_minutes_gone, minutes=by_hand)
        with open("pipeline_state/runs.json", encoding="utf-8") as f:
            return rec, called, json.load(f)

    def test_the_free_day_and_who_answered_in_it(self):
        utc = datetime.timezone.utc
        self.assertEqual(A.day_began(datetime.datetime(2026, 12, 31, 1, 30, tzinfo=utc)), datetime.datetime(2026, 12, 30, 8, 0, tzinfo=utc))    # a morning session is still in yesterday's day
        self.assertEqual(A.day_began(datetime.datetime(2026, 12, 31, 17, 7, tzinfo=utc)), datetime.datetime(2026, 12, 31, 8, 0, tzinfo=utc))
        runs = [record("pedagogy", notes=["answered by: gemini-3.5-flash-lite 46, gemini-3.1-flash-lite 39, gemini-3.6-flash 5"], started="2026-12-30T17:45:13Z"),
                record("points", notes=["model trouble: overloaded 2", "answered by: gemini-3.5-flash-lite 24, gemini-robotics-er-2-preview 22"], started="2026-12-30T08:30:00Z"),
                record("witness", notes=["answered by: gemini-3.1-flash-lite 48"], started="2026-12-30T07:59:00Z"),      # the day before
                {"stage": "broken"}, "not a record"]
        used = A.asked_today(runs, datetime.datetime(2026, 12, 31, 1, 30, tzinfo=utc))
        self.assertEqual(used, {"gemini-3.5-flash-lite": 70, "gemini-3.1-flash-lite": 39, "gemini-3.6-flash": 5, "gemini-robotics-er-2-preview": 22})
        self.assertEqual(A.asked_today(runs, datetime.datetime(2026, 12, 31, 9, 0, tzinfo=utc)), {})                                               # a new day
        edge = A.A_CHEAP_MODEL_ANSWERS - A.LEFT_FOR_THE_DAY
        self.assertEqual([A.readers_with_room(u) for u in ({}, {"gemini-3.8-flash": 20}, {"gemini-3.5-flash-lite": edge}, {"gemini-3.5-flash-lite": edge - 1},
                                                           {"gemini-3.5-flash-lite": edge, "gemini-3.1-flash-lite": 10}, {"gemini-3.5-flash-lite": edge, "gemini-3.1-flash-lite": edge + 30})],
                         [2, 2, 1, 2, 1, 0])

    def test_the_round_takes_turns_in_its_written_order_and_a_stage_with_nothing_waiting_is_left(self):
        watched = lambda ok, no: (10, {"video_ok": ok, "video_not_a_lesson": no, "llm_requests": ok + no, "llm_unanswered": 0, "stopped_early": 1},
                                  ["lessons to study: %d (budget 40)" % (ok + no), "model trouble: overloaded 3, waited_seconds 45", "answered by: gemini-3.5-flash-lite %d, gemini-3.1-flash-lite %d" % (ok, no)])
        plan = {"watch": [watched(28, 12), watched(30, 10), watched(9, 2)],
                "counts": [(6, {"steps_ok": 4, "steps_no_counts": 2, "steps_differ": 1, "steps_one_reading": 1, "dances_waiting_for_the_steps_question": 25, "llm_requests": 16, "llm_unanswered": 1}, [])],
                "beat": [(4, {"questions": 60, "tonight_lessons_heard_by_both": 28, "tonight_lessons_tied": 11, "lessons_heard_so_far": 36, "lessons_waiting_to_be_heard": 560, "lessons_set_aside_after_3_days": 2,
                              "llm_requests": 60, "llm_unanswered": 2}, []),
                         (3, {"questions": 40, "tonight_lessons_heard_by_both": 20, "tonight_lessons_tied": 6, "lessons_heard_so_far": 56, "lessons_waiting_to_be_heard": 540, "lessons_set_aside_after_3_days": 2,
                              "llm_requests": 40, "llm_unanswered": 0}, [])],
                "pairs": [(5, {"tonight_read": 20, "tonight_batches": 5, "pairs_waiting": 3793, "pairs_read": 897, "llm_requests": 10, "llm_unanswered": 0}, ["answered by: gemini-3.1-flash-lite 5, gemini-3.5-flash-lite 5"]),
                          (5, {"tonight_read": 15, "tonight_batches": 4, "pairs_waiting": 3778, "pairs_read": 912, "llm_requests": 8, "llm_unanswered": 0}, ["model trouble: overloaded 1"])],
                "witness": [(8, {"verdict_read": 24, "dances_waiting_to_be_read": 431, "llm_requests": 47, "llm_unanswered": 1}, [])],
                "music": [(2, {"asked": 14, "found": 9, "found_so_far": 840, "waiting_for_another_night": 255, "requests": 30}, [])]}
        rec, called, runs = self.round(plan, night_minutes_gone=133)
        cycle = ["watch", "counts", "beat", "pairs", "watch", "witness", "music"]
        self.assertEqual([k for k, _ in called][:7], cycle)                                                               # one cycle, the watcher twice; the hearing after the counted steps
        # the second cycle: the watcher's third turn, the pairs' second, and the first turns in which nothing waits. A stage whose turn gave nothing rests
        # twelve minutes and is asked again; after three such turns in a row it is left for the night. While every stage rests, the round waits for the first.
        self.assertEqual([k for k, _ in called][7:], cycle + ["beat", "pairs", "counts", "watch", "witness", "music", "beat", "pairs", "counts", "watch", "witness", "music", "beat", "pairs"])
        c = rec["counters"]
        self.assertEqual((c["turns_watch"], c["watch_video_ok"], c["watch_video_not_a_lesson"], c["watch_stopped_early"]), (6, 67, 24, 3))   # what a turn counted is added
        self.assertEqual((c["turns_pairs"], c["pairs_tonight_read"], c["pairs_tonight_batches"], c["pairs_pairs_waiting"], c["pairs_pairs_read"]), (5, 35, 9, 3778, 912))
        self.assertEqual((c["turns_counts"], c["counts_steps_ok"], c["counts_steps_no_counts"], c["counts_steps_differ"], c["counts_dances_waiting_for_the_steps_question"]), (4, 4, 2, 1, 25))
        self.assertEqual((c["music_asked"], c["music_found"], c["music_found_so_far"], c["music_waiting_for_another_night"]), (14, 9, 840, 255))   # and what states the whole is the last turn's
        said = " | ".join(rec["notes"])
        self.assertIn("the watcher of lessons: 6 turns more; 91 films watched, 67 teach and 24 are not a lesson", said)
        self.assertIn("the question of counted steps: 4 turns more; counted steps for 4 dances, 2 teachers do not count aloud, the two readers differed for 1, one reading or none for 1; 25 wait", said)
        self.assertIn("the reader of pairs: 5 sittings more; 35 pairs read in 9 batches; 3778 wait", said)
        self.assertEqual((c["turns_beat"], c["beat_questions"], c["beat_tonight_lessons_heard_by_both"], c["beat_tonight_lessons_tied"], c["beat_lessons_heard_so_far"], c["beat_lessons_waiting_to_be_heard"]),
                         (5, 100, 48, 17, 56, 540))                                                                       # what a turn counted is added; what states the whole is the last turn's
        self.assertIn("the hearing of the count on the music: 5 turns; 48 lessons heard by two readers, in 17 of them the count is tied to the pulse; 56 heard so far, 540 wait, 2 set aside", said)
        self.assertIn("the second witness: 4 turns more; 24 dances read; 431 wait", said)
        self.assertIn("the catalogue of recordings: 4 sittings more; 14 recordings asked; 255 wait", said)
        self.assertEqual(sum("was left for the night: nothing waited, or nobody answered, 3 turns in a row" in n for n in rec["notes"]), 6)
        self.assertIn("model trouble: waited_seconds 135, overloaded 10", said)
        self.assertIn("answered by: gemini-3.5-flash-lite 72, gemini-3.1-flash-lite 29", said)                             # in the engine's words: the day's count finds them
        self.assertEqual(A.asked_today(runs)["gemini-3.5-flash-lite"], 72)
        self.assertEqual(([r["stage"] for r in runs], rec["errors"], C.Report.HOLD), (["again"], [], None))                # one record, and no turn's record beside the night's own
        self.assertEqual((rec["counters"]["minutes"], rec["counters"]["turns_that_gave_nothing"], rec["counters"]["seconds_waited_for_a_resting_stage"]), (95, 18, 14 * 60))

    def test_the_clock_of_the_night_ends_the_round(self):
        long_turn = lambda: (20, {"video_ok": 30, "video_not_a_lesson": 10, "llm_requests": 40, "llm_unanswered": 0}, [])
        full = lambda: {"beat": [(6, {"questions": 60, "llm_requests": 60, "llm_unanswered": 0}, []) for _ in range(9)], "watch": [long_turn() for _ in range(9)], "pairs": [(8, {"tonight_read": 10}, []) for _ in range(9)], "counts": [(10, {"steps_ok": 3, "llm_requests": 20, "llm_unanswered": 0}, []) for _ in range(9)],
                        "witness": [(12, {"llm_requests": 20, "llm_unanswered": 0}, []) for _ in range(9)], "music": [(6, {"asked": 5}, []) for _ in range(9)]}
        rec, called, _ = self.round(full(), night_minutes_gone=A.UNTIL_MINUTE - 50)                      # fifty minutes of the night are left
        self.assertEqual(called, [("watch", 22), ("counts", 12), ("beat", 8), ("pairs", 8), ("watch", 6)])   # a turn is given its own minutes at most, or what the clock has left; with under three left none begins
        self.assertTrue(any("the round's clock ended with turns still to take: the watcher of lessons, the question of counted steps, the hearing of the count on the music, the reader of pairs, "
                            "the second witness, the catalogue of recordings" in n for n in rec["notes"]))
        rec, called, _ = self.round({k: [(1, {"llm_requests": 1, "llm_unanswered": 0, "tonight_read": 1, "asked": 1}, []) for _ in range(400)] for k in A.STAGES}, night_minutes_gone=10)
        self.assertLessEqual(rec["counters"]["minutes"], A.OWN_MINUTES)                                    # a night that came early to its round: the round's own clock
        self.assertGreater(len(called), 100)
        rec, called, _ = self.round(full(), night_minutes_gone=A.UNTIL_MINUTE - 2)
        self.assertEqual((called, any("clock ended" in n for n in rec["notes"])), ([], True))
        rec, called, _ = self.round({"watch": [long_turn() for _ in range(9)]}, by_hand=30)               # by hand: the minutes given, and no night's clock
        self.assertEqual((called[0], rec["counters"]["minutes"] <= 43), (("watch", 22), True))

    def test_what_is_left_aside_of_the_free_day_is_left(self):
        edge = A.A_CHEAP_MODEL_ANSWERS - A.LEFT_FOR_THE_DAY
        today = [record("pedagogy", notes=["answered by: gemini-3.5-flash-lite %d, gemini-3.1-flash-lite %d" % (edge, edge + 5)])]
        rec, called, _ = self.round({"music": [(2, {"asked": 10}, [])]}, runs=today)
        self.assertEqual(sorted({k for k, _ in called}), ["music"])                                         # the catalogue asks no model: it still takes its turns
        self.assertEqual(sum("the day's free questions are down to what is left aside" in n for n in rec["notes"]), 5)
        today = [record("pedagogy", notes=["answered by: gemini-3.5-flash-lite %d, gemini-3.1-flash-lite 10" % (edge - 30)])]
        plan = {"watch": [(5, {"video_ok": 20, "llm_requests": 40, "llm_unanswered": 0}, ["answered by: gemini-3.5-flash-lite 40"]) for _ in range(3)],
                "pairs": [(5, {"tonight_read": 5}, []) for _ in range(9)]}
        rec, called, _ = self.round(plan, runs=today)
        # after the watcher's first turn one cheap model is past the edge: the watcher needs one reader and goes on, a reading by two needs two and is left
        self.assertEqual([k for k, _ in called], ["watch", "watch", "music", "watch", "watch", "music", "watch", "music", "watch"])
        self.assertEqual((sum("down to what is left aside" in n for n in rec["notes"]), sum("nothing waited, or nobody answered" in n for n in rec["notes"])), (4, 2))

    def test_a_fault_in_a_turn_is_a_note_and_the_round_goes_on(self):
        clock, called = Clock(), []
        stages = self.stages(clock, {"pairs": [(5, {"tonight_read": 9}, [])], "music": [(1, {"asked": 3}, [])]}, called)

        def broken(minutes):
            called.append(("watch", minutes))
            raise KeyError("a field that is not there")
        stages["watch"] = (stages["watch"][0], broken) + stages["watch"][2:]
        witness = stages["witness"][1]

        def with_an_error(minutes):
            rec = witness(minutes)
            rec["errors"].append("witness alegrias: 'verdict'")
            return rec
        stages["witness"] = (stages["witness"][0], with_an_error) + stages["witness"][2:]
        self.save("pipeline_state/runs.json", [])
        with patch.object(A.time, "time", side_effect=clock.time), patch.object(A.time, "sleep", side_effect=clock.sleep), patch.dict(A.STAGES, stages), patch.object(A, "body_read_tonight", return_value=True):
            rec = A.run(night_began=clock.at - 60 * 133)
        self.assertEqual([k for k, _ in called].count("watch"), 1)                                           # left at its fault, once
        self.assertTrue(any("the watcher of lessons was left for the night: a fault of its own: KeyError" in n for n in rec["notes"]))
        self.assertEqual((rec["counters"]["pairs_tonight_read"], rec["counters"]["music_asked"]), (9, 3))      # the others took their turns
        self.assertEqual(rec["errors"], ["the second witness: witness alegrias: 'verdict'"] * A.IDLE)             # what a turn wrote as its error is the round's error
        self.assertIsNone(C.Report.HOLD)

    def test_the_whole_body_is_asked_first_when_the_night_did_not_read_it(self):
        from . import body as B
        clock, called = Clock(), []
        self.save("pipeline_state/runs.json", [])

        def night(rep, day, root=".", llm=None):
            called.append(("body", day))
            rep.inc("body_questions", 40)
            rep.note("the trial of the whole body, one second a question (...)")
        for read, fault in ((False, False), (True, False), (False, True)):
            del called[:]
            with patch.object(A.time, "time", side_effect=clock.time), patch.object(A.time, "sleep", side_effect=clock.sleep), patch.dict(A.STAGES, self.stages(clock, {}, called)), patch.object(A, "today", return_value="2026-12-31"), \
                    patch.object(A, "body_read_tonight", return_value=read), patch.object(B, "night", side_effect=RuntimeError("no") if fault else night):
                rec = A.run(night_began=clock.at - 60 * 133)
            if read:
                self.assertNotIn("body", [k for k, _ in called])
            elif fault:
                self.assertTrue(any("the whole body's turn stopped on a fault of its own: RuntimeError" in n for n in rec["notes"]))
                self.assertIn("watch", [k for k, _ in called])                                              # and the round went on
            else:
                self.assertEqual((called[0], rec["counters"]["turns_body"], rec["counters"]["body_questions"]), (("body", "2026-12-31"), 1, 40))
        del called[:]                                                                                   # by hand the round does not ask the whole body: a session's trial is not the night's
        with patch.object(A.time, "time", side_effect=clock.time), patch.object(A.time, "sleep", side_effect=clock.sleep), patch.dict(A.STAGES, self.stages(clock, {}, called)), \
                patch.object(A, "body_read_tonight", return_value=False), patch.object(B, "night", side_effect=night):
            rec = A.run(night_began=None, minutes=20)
        self.assertEqual((("body", "2026-12-31") in called or any(k == "body" for k, _ in called), rec["counters"].get("turns_body")), (False, None))
        # what it reads of the night: a trial of that day, asked by the night itself, read by two
        self.save(B.BODY_FILE, {"trials": [{"on": "2026-12-31", "asked_by": B.BY_HAND, "windows_read_by_two": 1}, {"on": "2026-12-30", "asked_by": "the night itself", "windows_read_by_two": 1}]})
        self.assertFalse(A.body_read_tonight(".", "2026-12-31"))
        self.save(B.BODY_FILE, {"trials": [{"on": "2026-12-31", "asked_by": "the night itself", "windows_read_by_two": 0}, {"on": "2026-12-31", "asked_by": "the night itself", "windows_read_by_two": 2}]})
        self.assertTrue(A.body_read_tonight(".", "2026-12-31"))

    def test_a_turns_record_is_held_back_and_the_nights_own_is_written(self):
        self.save("pipeline_state/runs.json", [])
        C.Report.HOLD = []
        try:
            rep = C.Report("pedagogy")
            rep.inc("video_ok", 3)
            rec = rep.finish()
            self.assertEqual((C.Report.HOLD, json.load(open("pipeline_state/runs.json"))), ([rec], []))
        finally:
            C.Report.HOLD = None
        rep = C.Report("pedagogy")
        rep.inc("video_ok", 100)
        rep.finish()
        self.assertEqual([r["counters"] for r in json.load(open("pipeline_state/runs.json"))], [{"video_ok": 100}])

    def test_the_round_stands_in_the_night_before_its_last_stages(self):
        d = R.DAILY
        self.assertEqual((d.count("again"), d.index("again"), d[d.index("again") + 1]), (1, d.index("redteam") + 1, "returns"))
        for after in ("returns", "watch", "places", "checklist_work", "checklist", "outside", "sync", "report"):   # what counts and writes the night comes after it
            self.assertLess(d.index("again"), d.index(after))
        for before in ("pedagogy", "shelves", "witness", "inner", "dossier", "bundle", "door"):
            self.assertLess(d.index(before), d.index("again"))
        src = open(os.path.join(os.path.dirname(R.__file__), "run.py"), encoding="utf-8").read()
        self.assertIn('again.run(night_began=began if daily else None, minutes=next((int(w) for w in (only or []) if w.isdigit()), None))', src)
        self.assertEqual(R.stages_of("again"), ["again"])
        self.assertLess(A.UNTIL_MINUTE + 40, 310 + 1)                                                           # the workflow's own limit for the night's step, with room for a last turn and the last stages

    def test_the_round_at_dawn_is_started_from_outside_the_nights_queue_and_only_when_nothing_is_in_its_way(self):
        # 1 January 2027, from the record of the first night that ran the round: 252 of 310 minutes and 567 of some 1,000 answers. The clock is lengthened,
        # and the answers the night leaves are spent by a second round before the readers' day begins again (08:00 UTC).
        self.assertEqual((A.UNTIL_MINUTE, A.OWN_MINUTES, A.AT_DAWN_MINUTES, A.DAY_BEGINS_UTC), (270, 200, 75, 8))
        here = os.path.dirname(os.path.dirname(os.path.abspath(R.__file__)))
        dog = open(os.path.join(here, ".github", "workflows", "watchdog.yml"), encoding="utf-8").read()
        night = open(os.path.join(here, ".github", "workflows", "atlas_daily.yml"), encoding="utf-8").read()
        self.assertIn("gh workflow run atlas_daily.yml --repo \"$REPO\" -f stage=again -f only=%d" % A.AT_DAWN_MINUTES, dog)
        self.assertNotIn("concurrency", dog)                                       # the watchdog is outside the night's queue: a run of it can never take a waiting night's place
        self.assertIn('- cron: "11 15-20 * * *"', dog)                             # written seven to ten hours before the dawn: so late does the service start this repository's schedules (read 1 January 2027)
        self.assertIn("group: atlas-pipeline", night)
        self.assertEqual(night.count("- cron:"), 1)                                # and the night's own workflow has one schedule, the night
        step = dog[dog.index("The round at dawn"):]
        for guard in ('if [ "$HOUR" -ge 6 ]', 'pipeline: daily ($YESTERDAY|$TODAY)', 'pipeline: again $TODAY', '[ "$NIGHT" != "0" ] || [ "$CRAWL" != "0" ]'):
            self.assertIn(guard, step)
        self.assertLess((6 * 60 + 15 + A.AT_DAWN_MINUTES) / 60.0, A.DAY_BEGINS_UTC)  # started at the last minute, with a quarter of an hour to set up, it ends before the day begins again
        # by hand, or at dawn, the round runs for the number given as its word
        turn = lambda: (20, {"video_ok": 30, "video_not_a_lesson": 10, "llm_requests": 40, "llm_unanswered": 0}, [])
        rec, called, _ = self.round({"watch": [turn() for _ in range(9)], "pairs": [(8, {"tonight_read": 10}, []) for _ in range(9)]}, by_hand=A.AT_DAWN_MINUTES, body_read=False)
        self.assertLessEqual(rec["counters"]["minutes"], A.AT_DAWN_MINUTES + A.WATCH_MINUTES)       # no turn begins after its clock; the last may run over
        self.assertGreater(len(called), 3)
        self.assertNotIn("body", [name for name, _ in called])                     # the whole body is the night's own question, never the dawn's

    def test_a_turn_is_the_stages_own_function_with_the_rounds_numbers(self):
        from . import music, pairs, pedagogy, witness
        seen = {}

        def watcher(**k):
            seen["watch"] = (k, os.environ.get("PEDAGOGY_MAX_MINUTES"))
            return {"counters": {}}
        with patch.dict(os.environ, {"PEDAGOGY_MAX_MINUTES": "90"}), patch.object(pedagogy, "run", side_effect=watcher), \
                patch.object(pairs, "run", side_effect=lambda **k: seen.setdefault("pairs", k)), patch.object(witness, "run", side_effect=lambda **k: seen.setdefault("witness", k)), \
                patch.object(music, "run", side_effect=lambda **k: seen.setdefault("music", k)):
            A._watch(12.7)
            films = dict(seen)["watch"]
            A._counts(9.9)
            A._pairs(8)
            A._witness(11.2)
            A._music(0.4)
            self.assertEqual(os.environ["PEDAGOGY_MAX_MINUTES"], "90")                                      # the night's own setting is put back
        self.assertEqual(films, ({"budget": A.WATCH_A_TURN, "performances": 0, "steps": 0, "checks": 0}, "12"))
        self.assertEqual(seen, {"watch": ({"budget": 0, "performances": 0, "steps": A.COUNTS_A_TURN, "checks": 0}, "9"),      # the steps question alone: no film is taken
                                "pairs": {"budget": A.PAIRS_A_DAY, "minutes": 8}, "witness": {"budget": A.WITNESS_A_TURN, "minutes": 11}, "music": {"budget": A.MUSIC_A_TURN, "minutes": 1}})
        import inspect
        for stage, said in ((pedagogy, seen["watch"][0]), (pairs, seen["pairs"]), (witness, seen["witness"]), (music, seen["music"])):
            inspect.signature(stage.run).bind(**said)                                                       # a stage whose own function changed its words fails here, not in a night
        self.assertGreater(A.PAIRS_A_DAY, pairs.BATCHES_A_DAY)                                              # the night's two sittings share thirty; the round may go on to ninety
        self.assertEqual((A.A_CHEAP_MODEL_ANSWERS, A.LEFT_FOR_THE_DAY, A.DAY_BEGINS_UTC), (500, 100, 8))
