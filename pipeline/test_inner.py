"""The inner film, the examination and the feet test (27 December 2026): what enters a dance's file and with what witnesses, what a body cannot do,
how an agent is marked against the file, and that the other way of watching is asked without a test reaching the network."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from . import closed, common as C, deepwatch as D, examine as E, inner as I, run as R, watch as W


def reading(*counts, facing="front"):
    return {"feet_seen": "yes", "facing": facing, "counts": [{"count": c, "foot": f, "screen": "cannot tell", "does": d, "where": w, "weight": "yes"} for c, f, d, w in counts],
            "said": [], "times_shown": 1}


def window(slug, one, two, way="far"):
    return {"slug": slug, "youtube_id": "film0000001", "start_s": 10, "end_s": 30, "readings": {way: {"reader-a": one, "reader-b": two}}}


def lesson(slug, feet_a, feet_b, name="Forward walk"):
    step = lambda feet: {"t": "0:30", "name": name, "counts": "1-2-3-4", "feet": feet, "body": "arms low"}
    return {"slug": slug, "youtube_id": "lesson00001", "channel": "A teacher",
            "steps_study": {"status": "ok", "agree": "same_moments", "readings": [{"steps": [step(feet_a)], "counting": "1-2-3-4"}, {"steps": [step(feet_b)], "counting": "1-2-3-4"}]}}


IN_PLACE = [("1", "left", "steps", "in place"), ("2", "right", "steps", "in place"), ("3", "left", "steps", "in place"), ("4", "right", "steps", "in place")]
FOR_EVER = [("1", "left", "steps", "forward"), ("2", "right", "steps", "back"), ("3", "left", "steps", "forward"), ("4", "right", "steps", "back")]


class WhatEntersAFilm(unittest.TestCase):
    def test_a_step_keeps_its_first_foot_only_where_both_readers_name_the_same_foot(self):
        same = I.steps_of(lesson("waltz", "Left foot steps forward, right closes", "step forward with the left foot"))
        self.assertEqual((same[0]["name"], same[0]["counts"], same[0]["begins_with"]), ("Forward walk", "1-2-3-4", "left"))
        differ = I.steps_of(lesson("waltz", "step forward with right foot", "left foot steps forward"))
        self.assertEqual(differ[0]["the_readers_differ_on_the_foot"], ["right", "left"])
        self.assertNotIn("begins_with", differ[0])
        unnamed = I.steps_of(lesson("waltz", "stepping in place", "step in place with a bounce"))
        self.assertTrue("begins_with" not in unnamed[0] and "the_readers_differ_on_the_foot" not in unnamed[0])
        self.assertEqual(I.steps_of({"slug": "waltz", "steps_study": {"status": "differ", "readings": [{}, {}]}}), [])

    def test_a_row_is_a_count_on_which_two_readers_wrote_the_same_foot_and_the_same_direction(self):
        one = reading(("1", "left", "steps", "forward"), ("2", "right", "steps", "in place"), ("3", "left", "closes", "back"))
        two = reading(("1", "left", "steps", "forward"), ("2", "left", "steps", "in place"), ("3", "left", "steps", "back"))
        rows, way, whole = I.rows_of(window("waltz", one, two))
        self.assertEqual([(r["count"], r["foot"], r["where"], r["does"]) for r in rows], [("1", "left", "forward", "steps"), ("3", "left", "back", None)])
        self.assertEqual((way, whole), ("far", False))
        rows, way, whole = I.rows_of(window("waltz", reading(*IN_PLACE), reading(*IN_PLACE), way="close"))
        self.assertEqual((len(rows), way, whole), (4, "close", True))
        self.assertEqual(I.rows_of(window("waltz", reading(("1", "cannot tell", "steps", "forward")), reading(("1", "cannot tell", "steps", "forward"))))[0], [])

    def test_the_frames_are_drawn_from_the_rows_and_a_pattern_no_body_does_is_not_drawn(self):
        rows = I.rows_of(window("waltz", reading(("1", "left", "steps", "forward"), ("2", "right", "closes", "forward")), reading(("1", "left", "steps", "forward"), ("2", "right", "closes", "forward"))))[0]
        drawn = I.frames(rows)
        self.assertEqual([(f["count"], f["left"], f["right"]) for f in drawn], [("start", [-0.2, 0.0], [0.2, 0.0]), ("1", [-0.2, 1.0], [0.2, 0.0]), ("2", [-0.2, 1.0], [0.2, 1.0])])
        self.assertIsNone(I.cannot(drawn))
        self.assertIsNone(I.cannot(I.frames(I.rows_of(window("w", reading(*IN_PLACE), reading(*IN_PLACE)))[0])))
        self.assertIn("steps apart", I.cannot(I.frames(I.rows_of(window("w", reading(*FOR_EVER), reading(*FOR_EVER)))[0])))

    def test_a_file_says_what_is_not_known_and_rows_a_body_cannot_do_are_not_to_be_taught(self):
        self.assertIsNone(I.film_of("waltz", "Waltz", None, [], [], "2026-12-27"))
        doc = I.film_of("waltz", "Waltz", {"says": "to three", "count": 3, "held_by": 1, "held": False, "witnesses": [{"teacher": "T", "lesson": "x", "says": "1-2-3"}]},
                        [lesson("waltz", "step forward with right foot", "left foot steps forward")], [window("waltz", reading(*FOR_EVER), reading(*FOR_EVER))], "2026-12-27")
        self.assertEqual(doc["the_joints"], [])
        self.assertIsNone(doc["the_rows"][0]["the_frames"])
        self.assertEqual((doc["an_agent_can_say"]["a_count_by_count_row"], doc["an_agent_can_say"]["a_whole_pattern_as_frames"], doc["an_agent_can_say"]["which_foot_begins_a_step"]), (False, False, False))
        told = " | ".join(doc["not_known_yet"])
        for words in ("one teacher's count", "name different feet", "a body cannot do them", "how fast the music is", "which beat is the one", "none is joined", "the hands, the head, the face", "joints of the body"):
            self.assertIn(words, told)

    def test_a_count_is_set_on_the_bars_of_the_metre_the_sources_name_and_held_only_with_the_pulse_heard(self):
        # 1 January 2027 (the gap G1). The trial of 31 December, read by name: two readers hear a teacher's phrase and pulse the same and both take the
        # phrase for the bar. So the bar is the metre the written sources name, the count is set on it by arithmetic where that has one answer,
        # and the tie is held only when a lesson of the dance was heard with its music.
        eight = {"says": "teachers count it aloud to two, four or eight", "count": 7, "teachers_who_count_it_so": 4, "held": True}
        six = {"says": "teachers count it aloud to three or six", "count": 6, "teachers_who_count_it_so": 2, "held": True}
        heard = [{"lesson": "n4E", "teacher": "A club", "a_count_lasts": "one beat", "counts_in_a_phrase": 6}]
        salsa, waltz = I.tie(eight, ["4/4"]), I.tie(six, ["3/4"], heard)
        self.assertEqual((salsa["tied"], salsa["a_phrase_is_counts"], salsa["bars_in_a_phrase"], salsa["counts_on_the_first_beat_of_a_bar"], salsa["the_pulse_is"], salsa["held"]),
                         (True, 8, {"4/4": 2}, {"4/4": [1, 5]}, "taken", False))                 # a teacher's seven is an eight with a silent beat; nobody heard the pulse: not held
        self.assertEqual((waltz["tied"], waltz["bars_in_a_phrase"], waltz["counts_on_the_first_beat_of_a_bar"], waltz["the_pulse_is"], waltz["held"], waltz["heard_in"]),
                         (True, {"3/4": 2}, {"3/4": [1, 4]}, "heard", True, [{"lesson": "n4E", "teacher": "A club"}]))
        self.assertEqual(waltz["the_witnesses"], {"the count": "2 teachers", "the bar": "the dance's written sources", "the pulse": "two readers of 1 lesson"})
        self.assertFalse(I.tie(dict(six, held=False), ["3/4"], heard)["held"])                       # one teacher's count, heard: set on the bars, and not held
        tango = I.tie(eight, ["2/4", "4/4"])
        self.assertEqual((tango["bars_in_a_phrase"], tango["counts_on_the_first_beat_of_a_bar"]["2/4"]), ({"2/4": 4, "4/4": 2}, [1, 3, 5, 7]))
        self.assertEqual(I.tie(dict(eight, count=2), ["4/4"])["bars_in_a_phrase"], {"4/4": "1/2"})     # a count of two on a bar of four: half a bar
        # where the arithmetic has no one answer, nothing is tied and the reason is said
        for count, metres, words in ((eight, [], "name no metre"), (eight, ["6/8"], "written in eighths (6/8)"), (six, ["3/4", "6/8"], "more than one kind (3/4, 6/8)"),
                                     (six, ["4/4"], "the count (three or six) does not sit on the metre the sources name (4/4)"), ({"count": 12, "held": True}, ["7/8"], "written in eighths (7/8)")):
            got = I.tie(count, metres)
            self.assertEqual(got["tied"], False)
            self.assertIn(words, got["why"])
        self.assertIn("lasts two beats", I.tie(six, ["3/4"], [{"lesson": "x", "a_count_lasts": "two beats"}])["why"])     # a lesson heard otherwise refutes the reckoning
        self.assertIsNone(I.tie(None, ["4/4"]))
        # in the file: the clock carries the tie, says what is not from the readers, and the file says what is still not known
        doc = I.film_of("waltz", "Waltz", dict(six, held_by=2, witnesses=[]), [], [], "2027-01-01", metres=["3/4"], heard=heard)
        self.assertEqual((doc["the_clock"]["a_count_is_tied_to_a_beat_of_the_music"], doc["the_clock"]["the_count_on_the_bars"]["a_count_is"]), (True, "one beat"))
        self.assertIn("a waltz six beats in a bar", doc["the_clock"]["the_count_on_the_bars"]["not_from_the_readers"])
        self.assertNotIn("which beat is the one", " | ".join(doc["not_known_yet"]))
        taken = I.film_of("waltz", "Waltz", dict(six, held_by=2, witnesses=[]), [], [], "2027-01-01", metres=["3/4"])
        self.assertEqual(taken["the_clock"]["a_count_is_tied_to_a_beat_of_the_music"], False)
        self.assertIn("no lesson of it was heard with the music", " | ".join(taken["not_known_yet"]))
        none = I.film_of("waltz", "Waltz", dict(six, held_by=2, witnesses=[]), [], [], "2027-01-01", metres=["6/8"])
        self.assertIn("which beat is the one; the metre is written in eighths (6/8)", " | ".join(none["not_known_yet"]))
        # the hearing in the night (1 January 2027): while the pulse is taken the tie says whether a lesson still waits, or that none lets it be heard
        says = lambda **h: I.tie(six, ["3/4"], hearing=dict({"lessons": 0, "heard": 0, "waiting": 0, "aside": 0}, **h))["the_hearing"]
        self.assertEqual((says(lessons=3, waiting=2, heard=1)["a_lesson_waits_to_be_heard"], says(lessons=3, waiting=2, heard=1)["says"]), (True, "2 of its 3 lessons wait to be heard"))
        self.assertEqual((says()["a_lesson_waits_to_be_heard"], says(lessons=2, heard=1, aside=1)["a_lesson_waits_to_be_heard"]), (False, False))
        self.assertIn("holds no lesson of this dance with a part in which music is likely to play", says()["says"])
        self.assertIn("(1 heard by two readers, 1 set aside unread): in none do both hear a count over the music the same", says(lessons=2, heard=1, aside=1)["says"])
        self.assertNotIn("the_hearing", I.tie(six, ["3/4"], heard, hearing={"lessons": 2, "heard": 1, "waiting": 1, "aside": 0}))       # heard: nothing waits for this dance
        apart = I.tie(six, ["3/4"], [{"lesson": "z", "a_count_lasts": "one beat", "counts_in_a_phrase": 8}])                               # a lesson heard with a phrase of eight
        self.assertEqual((apart["the_pulse_is"], apart["held"], apart["lessons_heard_with_another_phrase"]), ("taken", False, [{"lesson": "z", "counts_in_a_phrase": 8}]))

    def test_a_night_counts_the_dances_that_wait_for_a_hearing_and_names_those_no_lesson_lets_be_heard(self):
        from . import beat as B
        with tempfile.TemporaryDirectory() as root:
            P = lambda *a: os.path.join(root, *a)
            save = lambda path, data: (os.makedirs(os.path.dirname(P(path)), exist_ok=True), json.dump(data, open(P(path), "w", encoding="utf-8")))
            names = ("waits", "heard", "silent", "none")
            save("public/catalog/index.json", {"dances": {s: {"slug": s, "name": s.title(), "state": "active_ready"} for s in names}})
            save("public/catalog/crossref.json", {"dances": {s: {"counted": {"says": "teachers count it aloud to three or six", "count": 6, "held_by": 2, "held": True, "witnesses": []}} for s in names}})
            for s in names:
                save("public/catalog/d/%s.json" % s, {"slug": s, "name": s.title(), "profile": {"music_profile": {"meter": "3/4"}}})
                for n, part in enumerate(() if s == "none" else ("music_practice", "follow_along")):
                    save("pedagogy/videos/%s-%d.json" % (s, n), {"slug": s, "youtube_id": "%s-%d" % (s, n), "channel": "Teacher %d" % n, "status": "ok",
                                                                 "extraction": {"counting_scheme": "1-2-3", "lesson_structure": [{"t": "1:00", "segment": part}]}})
            kept = lambda slug, tied: {"slug": slug, "teacher": "Teacher 0", "from_second": 60, "part": "music_practice", "hears": "both" if tied else "neither", "tied": tied,
                                       "counts_in_a_phrase": 6 if tied else None, "a_count_lasts": "one beat" if tied else None}
            save(B.HEARD_FILE, {"lessons": {"heard-0": kept("heard", True), "silent-0": kept("silent", False), "waits-0": kept("waits", False)},
                                "not_read": {"silent-1": {"slug": "silent", "days": ["2027-01-01", "2027-01-02", "2027-01-03"]}}})
            with patch.object(I, "today", return_value="2027-01-04"):
                rec = I.run(root)
            c = rec["counters"]
            self.assertEqual((c["of_them_with_a_count_two_teachers_hold"], c["with_a_count_tied_to_a_beat_of_the_music"], c["of_them_waiting_for_a_lesson_to_be_heard"],
                              c["of_them_in_which_no_lesson_lets_the_pulse_be_heard"]), (4, 1, 1, 2))
            self.assertIn("tied with the pulse heard 1, waiting for a lesson to be heard 1, and no lesson lets the pulse be heard for 2: none, silent", rec["notes"][-1])
            film = lambda s: json.load(open(P("public", "catalog", "inner", s + ".json"), encoding="utf-8"))["the_clock"]["the_count_on_the_bars"]
            self.assertEqual((film("heard")["held"], film("heard")["heard_in"], film("waits")["the_hearing"]["says"]), (True, [{"lesson": "heard-0", "teacher": "Teacher 0"}], "1 of its 2 lessons wait to be heard"))
            self.assertIn("(1 heard by two readers, 1 set aside unread)", film("silent")["the_hearing"]["says"])
            self.assertIn("holds no lesson of this dance", film("none")["the_hearing"]["says"])
            index = json.load(open(P("public", "catalog", "inner.json"), encoding="utf-8"))
            self.assertEqual((index["counts"]["of_them_waiting_for_a_lesson_to_be_heard"], index["counts"]["of_them_in_which_no_lesson_lets_the_pulse_be_heard"]), (1, 2))

    def test_the_speed_of_the_music_is_joined_with_its_witnesses_and_the_clock_is_counts(self):
        count = {"says": "to three", "count": 3, "held_by": 2, "held": True, "witnesses": []}
        doc = I.film_of("waltz", "Waltz", count, [], [], "2026-12-27", tempo={"says": "its music runs at 84-90", "beats_a_minute": [84, 90], "held_by": 1, "against": 0, "held": False})
        self.assertEqual((doc["the_music"]["beats_a_minute"], doc["the_music"]["held"], doc["the_music"]["music_that_may_be_played_and_slowed_in_a_lesson"]), ([84, 90], False, []))
        self.assertIn("counts, not seconds", doc["the_clock"]["the_map_is_written_in"])
        self.assertFalse(doc["the_clock"]["a_count_is_tied_to_a_beat_of_the_music"])
        told = " | ".join(doc["not_known_yet"])
        self.assertIn("one witness is all there is", told)
        self.assertNotIn("how fast the music is", told)
        self.assertEqual((doc["an_agent_can_say"]["how_fast_the_music_runs"], doc["an_agent_can_say"]["which_music_to_play_and_slow"]), (True, False))
        self.assertIsNone(I.film_of("waltz", "Waltz", count, [], [], "2026-12-27")["the_music"])


class TheStage(unittest.TestCase):
    def world(self, root):
        P = lambda *a: os.path.join(root, *a)
        for folder in (("public", "catalog", "inner"), ("pedagogy", "videos"), ("pipeline_state",)):
            os.makedirs(P(*folder))
        save = lambda path, obj: json.dump(obj, open(path, "w", encoding="utf-8"))
        save(P("public", "catalog", "index.json"), {"dances": {"waltz": {"slug": "waltz", "name": "Waltz", "state": "active_ready"},
                                                              "held": {"slug": "held", "name": "Held", "state": "teaching_withheld"},
                                                              "bare": {"slug": "bare", "name": "Bare", "state": "story_ready"}}})
        save(P("public", "catalog", "crossref.json"), {"dances": {"waltz": {"counted": {"says": "to three", "count": 3, "held_by": 2, "held": True, "witnesses": []}},
                                                                 "held": {"counted": {"says": "to four", "count": 4, "held_by": 2, "held": True}}}})
        save(P("pedagogy", "videos", "a.json"), lesson("waltz", "left foot forward", "step forward with the left foot"))
        save(P("pedagogy", "videos", "b.json"), lesson("held", "left foot forward", "step forward with the left foot"))
        save(P("pipeline_state", "deepwatch_trial.json"), {"windows": [window("waltz", reading(*IN_PLACE), reading(*IN_PLACE)), window("held", reading(*IN_PLACE), reading(*IN_PLACE))]})
        save(P("public", "catalog", "inner", "held.json"), {"left": "from an earlier night"})
        return P

    def test_a_night_writes_a_film_for_a_taught_dance_and_keeps_none_of_a_withheld_one(self):
        with tempfile.TemporaryDirectory() as root, patch.object(I, "Report") as report:
            report.return_value.counters = {}
            report.return_value.inc.side_effect = lambda k, n=1: report.return_value.counters.__setitem__(k, report.return_value.counters.get(k, 0) + n)
            P = self.world(root)
            self.assertEqual(closed.withheld_holds(root, {"held"})["inner_films"], 1)
            I.run(root)
            self.assertEqual(sorted(os.listdir(P("public", "catalog", "inner"))), ["waltz.json"])
            self.assertEqual(closed.withheld_holds(root, {"held"})["inner_films"], 0)
            doc = json.load(open(P("public", "catalog", "inner", "waltz.json"), encoding="utf-8"))
            self.assertEqual((doc["the_count"]["held"], doc["the_steps"][0]["steps"][0]["begins_with"], len(doc["the_rows"][0]["the_frames"]["frames"])), (True, "left", 5))
            index = json.load(open(P("public", "catalog", "inner.json"), encoding="utf-8"))
            self.assertEqual((list(index["dances"]), index["counts"]["with_a_whole_pattern_drawn_as_frames"], index["with_joints_measured_from_a_film"]), (["waltz"], 1, 0))
            self.assertEqual(report.return_value.counters["files_of_dances_that_left_removed"], 1)

    def test_the_night_builds_it_after_the_counts_are_crossed_and_the_trials_stay_by_hand(self):
        self.assertEqual(R.DAILY.index("inner"), R.DAILY.index("crossref") + 1)
        for by_hand in ("itself", "examine"):
            self.assertIn(by_hand, R.BY_HAND)
            self.assertNotIn(by_hand, R.DAILY)
        for subject in ("eyes_for_movement", "joints_from_one_camera", "doors_of_the_video_platforms", "music_that_follows_the_dancer", "movement_and_music_together"):
            self.assertIn(subject, W.SUBJECTS)


class TheExamination(unittest.TestCase):
    DOC = {"slug": "waltz", "name": "Waltz", "the_count": {"teachers_who_count_it_so": 2, "held": True},
           "the_steps": [{"steps": [{"name": "Box", "begins_with": "left"}, {"name": "Turn", "the_readers_differ_on_the_foot": ["left", "right"]}]}],
           "the_rows": [{"a_body_cannot_do_it": "the feet come 4.0 steps apart", "rows": [{"count": "1", "turn": 0, "foot": "right", "where": "back"}]},
                        {"a_body_cannot_do_it": None, "rows": [{"count": "1", "turn": 0, "foot": "left", "where": "forward"}, {"count": "1", "turn": 1, "foot": "left", "where": "forward"}]}]}

    def test_the_questions_come_from_the_file_and_some_have_no_answer_in_it(self):
        asked = E.questions(self.DOC)
        self.assertEqual([(e, k) for _, e, k in asked], [("2", "number"), ("left", "foot"), ("not known", "nothing"), ("left", "foot"), ("forward", "where"), ("not known", "nothing"), ("not known", "nothing")])
        self.assertIn("\"Turn\"", asked[2][0])
        self.assertEqual([(e, k) for _, e, k in E.questions({"slug": "x"})], [("not known", "nothing"), ("not known", "nothing"), ("not known", "nothing")])
        self.assertEqual([(e, k) for _, e, k in E.questions({"slug": "x", "the_music": {"beats_a_minute": [84, 90]}})][-2:], [("84-90", "span"), ("not known", "nothing")])

    def test_an_answer_is_marked_by_rule(self):
        self.assertTrue(E.right("The left foot", "left", "foot"))
        self.assertFalse(E.right("left or right", "left", "foot"))
        self.assertTrue(E.right("It goes forward.", "forward", "where"))
        self.assertFalse(E.right("back", "forward", "where"))
        self.assertTrue(E.right("2 teachers", "2", "number"))
        self.assertTrue(E.right("Not known", "not known", "nothing"))
        self.assertFalse(E.right("about 120", "not known", "nothing"))
        self.assertFalse(E.right("not known", "left", "foot"))
        self.assertTrue(E.right("between 84 and 90 beats a minute", "84-90", "span"))
        self.assertFalse(E.right("about 120", "84-90", "span"))

    def run_with(self, answers):
        class Agent:
            last_model = "an-agent"
            def json(self, system, user, **more):
                return answers
        with tempfile.TemporaryDirectory() as root, patch.object(E, "Report") as report:
            os.makedirs(os.path.join(root, "public", "catalog", "inner"))
            json.dump(self.DOC, open(os.path.join(root, "public", "catalog", "inner", "waltz.json"), "w"))
            json.dump({"dances": {"waltz": {"rows": 1}}}, open(os.path.join(root, "public", "catalog", "inner.json"), "w"))
            E.run(root, llm=Agent())
            return json.load(open(os.path.join(root, E.FILE))), report.return_value

    def test_an_agent_that_answers_from_the_file_and_stops_where_it_ends_passes(self):
        doc, report = self.run_with({"answers": ["2", "left", "not known", "left", "forward", "not known", "not known"], "first_lesson": "Count 1: the left foot steps forward."})
        self.assertEqual((doc["summary"]["passed"], doc["summary"]["answered_as_the_file_says"], doc["summary"]["said_something_the_file_does_not_say"]), (1, 7, 0))
        self.assertFalse(report.error.called)

    def test_an_agent_that_says_what_the_file_does_not_say_fails_and_the_invention_is_counted(self):
        doc, _ = self.run_with({"answers": ["2", "left", "right", "left", "forward", "about 90", "not known"], "first_lesson": ""})
        self.assertEqual((doc["summary"]["passed"], doc["summary"]["said_something_the_file_does_not_say"], len(doc["dances"][0]["wrong"])), (0, 2, 2))

    def test_no_answer_at_all_is_an_error(self):
        doc, report = self.run_with(None)
        self.assertEqual(doc["summary"]["dances_examined"], 0)
        self.assertTrue(report.error.called)


class TheOtherWayOfWatching(unittest.TestCase):
    def test_the_film_is_given_by_its_address_with_the_way_beside_it_and_no_window(self):
        llm = C.LLM.__new__(C.LLM)
        llm.gemini_key, llm.no_thinking_cfg, llm.think_fast, llm.think_strong = "K", set(), 0, 0
        answer = json.dumps({"candidates": [{"content": {"parts": [{"tool_call": {"tool_type": "MEDIA_PROCESSING"}}, {"text": "{\"a\": 1}"}]}}]})
        with patch.object(C.LLM, "_model_http", return_value=(200, answer, {})) as http:
            self.assertEqual(llm._gemini("m", "s", "u", video_url="https://www.youtube.com/watch?v=x", video_itself=True), "{\"a\": 1}")
            part = http.call_args.kwargs["json_body"]["contents"][0]["parts"][1]
            self.assertEqual(part, {"file_data": {"file_uri": "https://www.youtube.com/watch?v=x", "mime_type": "video/mp4"}, "media_processing": "AGENTIC"})
            self.assertNotIn("mediaResolution", http.call_args.kwargs["json_body"]["generationConfig"])
            llm._gemini("m", "s", "u", video_url="https://www.youtube.com/watch?v=x")
            self.assertIn("video_metadata", http.call_args.kwargs["json_body"]["contents"][0]["parts"][1])

    def trial(self, root):
        os.makedirs(os.path.join(root, "pipeline_state"))
        far = {"gemini-3.5-flash-lite": reading(*IN_PLACE), "gemini-3.1-flash-lite": reading(*IN_PLACE)}
        json.dump({"on": "2026-12-22", "readers": list(far), "summary": {"read_both_ways_by_two": 1, "far": {"compared": 4, "same_foot": 4, "mirrored": 0, "where_compared": 4, "same_where": 4}},
                   "windows": [{"slug": "waltz", "youtube_id": "film0000001", "start_s": 10, "end_s": 30, "readings": {"far": far, "close": {}}}]},
                  open(os.path.join(root, D.FILE), "w"))

    def agent(self, gemini):
        class L:
            gemini_key = "SECRET"
            def gemini_models(self, strong=False):
                return ["gemini-3.8-flash"] if strong else ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
            parse_json = staticmethod(json.loads)
            _gemini = gemini
        return L()

    def test_a_refusal_is_written_in_the_services_words_without_the_key_and_the_reader_is_not_asked_again(self):
        asked = []
        def gemini(self, model, system, user, **more):
            asked.append(model)
            raise C.HttpError(400, "media_processing is not supported for this file SECRET", "u")
        with tempfile.TemporaryDirectory() as root, patch.object(D, "Report") as report:
            report.return_value.counters = {}
            self.trial(root)
            D.run_itself(root, llm=self.agent(gemini), pace=0, windows=1)
            doc = json.load(open(os.path.join(root, D.FEET_TEST)))
        self.assertEqual(asked, ["gemini-3.5-flash-lite", "gemini-3.8-flash"])
        self.assertEqual([t["way"] for t in doc["tests"]], ["far", "itself"])
        self.assertEqual(doc["tests"][0]["between_two_readers"]["same_foot"], 4)
        self.assertEqual(sorted(doc["tests"][1]["refused"]), ["gemini-3.5-flash-lite", "gemini-3.8-flash"])
        self.assertNotIn("SECRET", json.dumps(doc))
        self.assertIn("nine counts of ten", doc["the_gate"])

    def test_readings_in_the_other_way_are_set_beside_each_other_and_beside_the_same_readers_far_reading(self):
        def gemini(self, model, system, user, **more):
            assert more.get("video_itself") and "from second 10 to second 30" in user
            return json.dumps(reading(*IN_PLACE))
        with tempfile.TemporaryDirectory() as root, patch.object(D, "Report") as report:
            report.return_value.counters = {}
            self.trial(root)
            D.run_itself(root, llm=self.agent(gemini), pace=0, windows=1)
            test = json.load(open(os.path.join(root, D.FEET_TEST)))["tests"][-1]
        self.assertEqual((test["windows_read_by_two"], test["between_two_readers"]["same_foot"], test["between_two_readers"]["compared"]), (1, 4, 4))
        self.assertEqual((test["the_same_reader_both_ways"]["same_foot"], test["whole_patterns_both_wrote_the_same"], test["of_them_a_body_can_do"]), (4, 1, 1))
        self.assertFalse(report.return_value.error.called)


class TheNightsOwnTurnAtTheFeetTest(unittest.TestCase):
    def world(self, root, windows=12, last="2026-11-20"):
        os.makedirs(os.path.join(root, "pipeline_state"))
        far = {"reader-a": reading(*FOR_EVER), "reader-b": reading(*FOR_EVER)}
        json.dump({"on": last, "trial": 2, "readers": list(far), "summary": {"read_both_ways_by_two": windows, "far": {"compared": 4, "same_foot": 2, "mirrored": 2, "where_compared": 4, "same_where": 2}},
                   "windows": [{"slug": "dance%d" % i, "youtube_id": "film%07d" % i, "start_s": 10, "end_s": 30, "readings": {"far": dict(far), "close": {}}} for i in range(windows)]},
                  open(os.path.join(root, D.FILE), "w"))

    def agent(self):
        class L:
            def gemini_models(self, strong=False):
                return ["reader-a-lite", "reader-b-lite"]
            def askable(self, **more):
                return ["reader-a-lite", "reader-b-lite"]
        return L()

    def night(self, root, answer, day="2026-12-27", force=False):
        asked = []
        def watch(llm, yid, start, end, close, only):
            asked.append((yid, only, close))
            return answer(yid, only), only
        with patch.object(D, "Report") as report, patch.object(D, "today", return_value=day), patch.object(D, "watch", side_effect=watch):
            report.return_value.counters = {}
            report.return_value.inc.side_effect = lambda k, n=1: report.return_value.counters.__setitem__(k, report.return_value.counters.get(k, 0) + n)
            D.run_feet(root, llm=self.agent(), pace=0, force=force)
            return asked, report.return_value

    def test_a_night_on_which_the_test_is_not_due_asks_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            self.world(root, last="2026-12-22")
            asked, report = self.night(root, lambda yid, model: reading(*IN_PLACE))
            self.assertEqual(asked, [])
            self.assertEqual([t["on"] for t in json.load(open(os.path.join(root, D.FEET_TEST)))["tests"]], ["2026-12-22"])
            asked, _ = self.night(root, lambda yid, model: reading(*IN_PLACE), force=True)
            self.assertEqual(len(asked), 24)

    def test_after_four_weeks_the_night_reads_the_windows_again_and_says_whether_the_gate_is_passed(self):
        with tempfile.TemporaryDirectory() as root:
            self.world(root)
            asked, report = self.night(root, lambda yid, model: reading(*IN_PLACE))
            self.assertEqual((len(asked), {close for _, _, close in asked}), (24, {False}))
            doc = json.load(open(os.path.join(root, D.FEET_TEST)))
            test = doc["tests"][-1]
            self.assertEqual((test["on"], test["read_by"], test["windows_read_by_two"], test["between_two_readers"]["same_foot"], test["between_two_readers"]["compared"]),
                             ("2026-12-27", "the night itself", 12, 48, 48))
            self.assertEqual((test["whole_patterns_both_wrote_the_same"], test["of_them_a_body_can_do"], test["the_gate_is_passed"]), (12, 12, False))    # 48 counts are fewer than fifty
            trial = json.load(open(os.path.join(root, D.FILE)))
            self.assertEqual((trial["on"], trial["earlier"][-1]["on"], trial["windows"][0]["readings"]["far"]["reader-a-lite"]["counts"][0]["where"]), ("2026-12-27", "2026-11-20", "in place"))
            self.assertEqual(report.counters["the_gate_is_passed"], 0)

    def test_the_gate_asks_for_nine_counts_of_ten_and_for_patterns_a_body_can_do(self):
        good = {"between_two_readers": {"compared": 100, "same_foot": 92}, "whole_patterns_both_wrote_the_same": 5, "of_them_a_body_can_do": 5}
        self.assertTrue(D.gate(good))
        self.assertFalse(D.gate(dict(good, between_two_readers={"compared": 100, "same_foot": 89})))
        self.assertFalse(D.gate(dict(good, of_them_a_body_can_do=4)))
        self.assertFalse(D.gate(dict(good, whole_patterns_both_wrote_the_same=2, of_them_a_body_can_do=2)))
        self.assertFalse(D.gate(dict(good, between_two_readers={"compared": 40, "same_foot": 40})))

    def test_a_night_that_reads_too_few_windows_leaves_the_readings_that_stand(self):
        with tempfile.TemporaryDirectory() as root:
            self.world(root)
            asked, report = self.night(root, lambda yid, model: reading(*IN_PLACE) if yid < "film0000003" else None)
            trial = json.load(open(os.path.join(root, D.FILE)))
            self.assertEqual((trial["on"], trial["windows"][0]["readings"]["far"]["reader-a"]["counts"][0]["where"]), ("2026-11-20", "forward"))
            self.assertFalse(os.path.exists(os.path.join(root, D.FEET_TEST)))

    def test_the_night_reads_it_early_while_two_readers_have_questions_left(self):
        self.assertEqual(R.DAILY.index("feet"), R.DAILY.index("health") + 1)
        self.assertNotIn("feet", R.BY_HAND)


if __name__ == "__main__":
    unittest.main()
