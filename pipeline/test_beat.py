"""pipeline/beat.py: the trial of the count on the beat (31 December 2026).

The owner: the music mapped with the motion; the notes and the rhythm tied to the movements. A count was tied to a beat for no dance. These tests
hold the trial to what it says of itself: it asks two readers of different models about the part of a lesson in which the teacher practises with
music, tells them nothing of the dance, writes down what both say the same, and reaches no dance's file.
"""
import json
import os
import unittest

from . import beat as B
from . import run as R
from .test_foundation import TemporaryProject


def lesson(slug, yid, teacher, scheme="1-2-3-4", music="2:05", status="ok"):
    parts = [{"t": "0:00", "segment": "intro"}, {"t": "0:40", "segment": "breakdown"}] + ([{"t": music, "segment": "music_practice"}] if music else [])
    return {"slug": slug, "youtube_id": yid, "channel": teacher, "status": status, "title": "A lesson that names " + slug, "extraction": {"counting_scheme": scheme, "lesson_structure": parts}}


def heard(counts=8, lasts="one beat", bar=4, strong="one", speed=180, words=None, music=True, count=True, sure="yes"):
    return {"music_plays": music, "a_count_is_spoken_over_the_music": count, "words_of_the_count": words or ["one", "two", "three", "five", "six", "seven"],
            "counts_in_a_phrase": counts, "a_count_lasts": lasts, "uneven_pattern": None, "beats_in_a_bar": bar, "word_on_the_strong_beat": strong,
            "beats_a_minute": speed, "heard_at": "2:10", "sure": sure}


class Readers:
    """Two cheap readers and a writer; each answers by (model, film) from a table. A film it has no answer for gets nothing."""
    gemini_key, dry = "k", False

    def __init__(self, answers, models=("reader-a-lite", "reader-b-lite", "writer-flash")):
        self.answers, self.models, self.asked, self.last_model = answers, list(models), [], None

    def gemini_models(self, strong=False):
        return list(self.models)

    def json(self, system, user, **k):
        model = next(m for m in self.models if m not in (k.get("avoid") or ()))
        film = k["video_url"].split("v=")[1]
        self.asked.append((model, film, user, k))
        got = self.answers.get((model, film), self.answers.get(film))
        self.last_model = model if got is not None else None
        return got

    def record(self, rep):
        rep.note("answered by: reader-a-lite %d" % len(self.asked))


class Beat(TemporaryProject):
    def library(self):
        for row in (lesson("salsa", "salsa-one", "Teacher A", "1-2-3-pause-5-6-7-pause", "4:37"), lesson("salsa", "salsa-two", "Teacher B", "quick-quick-slow", "2:18"),
                    lesson("salsa", "salsa-three", "Teacher A", "1-2-3", "1:00"),                        # a second lesson of the same teacher: not a second witness
                    lesson("waltz", "waltz-one", "Teacher C", "1-2-3", "1:12"), lesson("waltz", "waltz-two", "Teacher D", "1-2-3 / 4-5-6", "2:51"),
                    lesson("kolo", "kolo-one", "Teacher E", "1-2-3-4", "3:00"),
                    lesson("silent", "no-count", "Teacher F", "none", "1:00"), lesson("dry", "no-music", "Teacher G", "1-2", None),
                    lesson("refused", "not-a-lesson", "Teacher H", "1-2", "1:00", status="not_a_lesson")):
            self.save("pedagogy/videos/%s.json" % row["youtube_id"], row)

    def test_a_time_and_a_counting_word_are_read_the_same_whoever_wrote_them(self):
        self.assertEqual([B.seconds_of(t) for t in ("5:06", "0:59", "1:02:03", "12", "", None, "a:b", "1:2:3:4")], [306, 59, 3723, None, None, None, None, None])
        self.assertEqual([B.word(w) for w in ("One", "1", "uno", "eins", " un ", "sieben", "Ocho!", "and", "&", "y", "et", "quick", "Slow.", None)],
                         ["1", "1", "1", "1", "1", "7", "8", "and", "and", "and", "and", "quick", "slow", ""])

    def test_the_lessons_of_a_trial_hold_a_count_and_a_part_with_music_and_two_teachers_come_first(self):
        self.library()
        rows = B.candidates(".")
        self.assertEqual(sorted(r["youtube_id"] for r in rows), ["kolo-one", "salsa-one", "salsa-three", "salsa-two", "waltz-one", "waltz-two"])   # no count, no part with music, not a lesson: left
        self.assertEqual(next(r for r in rows if r["youtube_id"] == "salsa-one"), {"slug": "salsa", "youtube_id": "salsa-one", "teacher": "Teacher A", "start_s": 277,
                                                                                    "the_first_study_heard": "1-2-3-pause-5-6-7-pause"})
        # dances two teachers count first; two lessons of a dance at most, of different teachers; then the dance with one
        self.assertEqual([r["youtube_id"] for r in B.pick(rows, 8)], ["salsa-one", "salsa-two", "waltz-one", "waltz-two", "kolo-one"])
        self.assertEqual([r["youtube_id"] for r in B.pick(rows, 3)], ["salsa-one", "salsa-two", "waltz-one"])
        self.assertEqual([r["youtube_id"] for r in B.pick(rows, 8, ["waltz", "nothing-such", "kolo"])], ["waltz-one", "waltz-two", "kolo-one"])               # only the dances named, in the order named

    def test_a_reader_is_told_the_seconds_and_nothing_of_the_dance_and_only_the_one_named_is_asked(self):
        llm = Readers({"salsa-one": heard()})
        row = {"slug": "salsa", "youtube_id": "salsa-one", "teacher": "Teacher A", "start_s": 277, "the_first_study_heard": "1-2-3"}
        got = B.ask(llm, "reader-b-lite", row)
        model, film, user, k = llm.asked[0]
        self.assertEqual((model, film, user), ("reader-b-lite", "salsa-one", "THE PART OF THE LESSON: from 4:37 to 5:22 of the film."))
        self.assertEqual((k["video_start"], k["video_seconds"], k["strong"], k["temperature"], sorted(k["avoid"])), (277, B.WINDOW, False, 0.0, ["reader-a-lite", "writer-flash"]))
        for told in ("salsa", "Salsa", "Teacher", "1-2-3"):
            self.assertNotIn(told, user)
            self.assertNotIn(told, B.BEAT_SYSTEM)
        self.assertEqual((got["counts_in_a_phrase"], got["a_count_lasts"], got["beats_in_a_bar"]), (8, "one beat", 4))
        llm.last_model = None
        asked_other = Readers({})                                                                     # nobody answered: no reading, whatever came back
        self.assertIsNone(B.ask(asked_other, "reader-a-lite", row))

    def test_an_answer_is_kept_field_by_field_and_what_is_not_of_the_kind_asked_is_nothing(self):
        self.assertEqual([B.tidy(x) for x in (None, [], "words", 7)], [None, None, None, None])
        t = B.tidy({"music_plays": "yes", "a_count_is_spoken_over_the_music": True, "words_of_the_count": ["one", 2, "", None, {"a": 1}] + ["x"] * 30, "counts_in_a_phrase": 800,
                    "a_count_lasts": "three beats", "uneven_pattern": "  ", "beats_in_a_bar": 4.0, "word_on_the_strong_beat": 1, "beats_a_minute": "fast", "heard_at": "soon", "sure": "very"})
        self.assertEqual((t["music_plays"], t["a_count_is_spoken_over_the_music"], t["words_of_the_count"][:3], len(t["words_of_the_count"]), t["counts_in_a_phrase"], t["a_count_lasts"],
                          t["uneven_pattern"], t["beats_in_a_bar"], t["word_on_the_strong_beat"], t["beats_a_minute"], t["heard_at"], t["sure"]),
                         (False, True, ["one", "2", "x"], 16, None, None, None, 4, "1", None, None, None))

    def test_two_readings_are_tied_when_both_hear_a_count_over_music_and_say_the_same_three_things(self):
        a, b = B.tidy(heard()), B.tidy(heard(strong="1", speed=172))
        got = B.agree(a, b)
        self.assertEqual((got["both_hear_a_count_over_music"], got["same_counts_in_a_phrase"], got["same_length_of_a_count"], got["same_beats_in_a_bar"],
                          got["same_word_on_the_strong_beat"], got["speeds_within_a_tenth"], got["one_speed_is_twice_the_other"], got["tied"]), (True, True, True, True, True, True, False, True))
        self.assertEqual((B.agree(a, B.tidy(heard(counts=4)))["tied"], B.agree(a, B.tidy(heard(lasts="two beats")))["tied"]), (False, False))
        # 31 December 2026, read by name: both readers gave a waltz six beats in a bar. The bar they say is kept and ties nothing, whether they agree on it or not.
        other_bar = B.agree(a, B.tidy(heard(bar=3)))
        self.assertEqual((other_bar["same_beats_in_a_bar"], other_bar["tied"], B.READERS_DO_NOT_WITNESS), (False, True, ("beats_in_a_bar", "beats_a_minute")))
        half = B.agree(a, B.tidy(heard(speed=90)))
        self.assertEqual((half["speeds_within_a_tenth"], half["one_speed_is_twice_the_other"], half["tied"]), (False, True, True))     # the speed is said beside the tie, not inside it
        unsure = B.agree(B.tidy(heard(lasts="cannot tell")), B.tidy(heard(lasts="cannot tell")))
        self.assertEqual((unsure["same_length_of_a_count"], unsure["tied"]), (None, False))               # two who cannot tell have not said the same thing
        one = B.agree(a, B.tidy(heard(count=False)))
        self.assertEqual((one["both_hear_a_count_over_music"], one["one_hears_it_and_the_other_does_not"], one["same_counts_in_a_phrase"], one["tied"]), (False, True, None, False))
        self.assertEqual(B.said(B.tidy(heard(music=False))), "hears no music")
        self.assertEqual(B.said(B.tidy(heard(count=False))), "hears music and no count over it")
        self.assertEqual(B.said(None), "gave nothing")
        self.assertEqual(B.said(a), "8 counts (one two three five six seven), a count lasts one beat, 4 in a bar, 'one' on the strong beat, 180 a minute, sure: yes")

    def test_a_trial_writes_what_two_readers_say_lesson_by_lesson_and_reaches_no_dances_file(self):
        self.library()
        answers = {"salsa-one": heard(), "salsa-two": heard(strong="1", speed=176),
                   ("reader-a-lite", "waltz-one"): heard(counts=3, bar=3, speed=150, words=["one", "two", "three"]),
                   ("reader-b-lite", "waltz-one"): heard(counts=6, bar=3, speed=150, words=["1", "2", "3", "4", "5", "6"]),
                   ("reader-a-lite", "waltz-two"): heard(counts=6, bar=3, speed=152), ("reader-b-lite", "waltz-two"): heard(count=False),
                   ("reader-a-lite", "kolo-one"): heard(counts=4, bar=2, speed=120)}                         # the second reader gives nothing for it
        before = sorted(os.listdir("pedagogy/videos")), {f: open(os.path.join("pedagogy/videos", f)).read() for f in os.listdir("pedagogy/videos")}
        llm = Readers(answers)
        rec = B.run(".", llm)
        c = rec["counters"]
        self.assertEqual((c["lessons_with_a_count_and_a_part_with_music"], c["lessons_of_this_trial"], c["questions"], c["lessons_asked"], c["read_by_both"], c["both_hear_a_count_over_music"],
                          c["one_hears_it_and_the_other_does_not"], c["same_counts_in_a_phrase"], c["same_beats_in_a_bar"], c["tied"], c["dances_held_by_two_teachers"]),
                         (6, 5, 10, 5, 4, 3, 1, 2, 3, 2, 1))
        self.assertEqual(sorted({m for m, *_ in llm.asked}), ["reader-a-lite", "reader-b-lite"])            # the writer is not asked
        with open(B.TRIAL_FILE, encoding="utf-8") as f:
            doc = json.load(f)
        trial = doc["trials"][-1]
        self.assertEqual((doc["contract"], doc["the_gate"], trial["asked_by"], trial["the_readers_are"], trial["dances_held_by_two_teachers"], trial["said"]["the_gate_is_passed"], trial["stopped"]),
                         ("da_beat_trial_v1", B.GATE, B.BY_HAND, ["reader-a-lite", "reader-b-lite"], ["salsa"], False, None))
        self.assertEqual([(w["youtube_id"], sorted(w["readings"]), (w.get("agree") or {}).get("tied")) for w in trial["windows"]],
                         [("salsa-one", ["reader-a-lite", "reader-b-lite"], True), ("salsa-two", ["reader-a-lite", "reader-b-lite"], True),
                          ("waltz-one", ["reader-a-lite", "reader-b-lite"], False), ("waltz-two", ["reader-a-lite", "reader-b-lite"], False), ("kolo-one", ["reader-a-lite"], None)])
        notes = rec["notes"]
        self.assertIn("5 lessons asked, 4 read by both; in 3 both hear a count over music (in 1 one does and the other does not)", notes[0])
        self.assertIn("tied 2; dances two teachers hold the same: 1; the gate is not passed", notes[0])
        self.assertEqual(notes[1], "salsa (Teacher A, film salsa-one from 4:37; the first study heard: 1-2-3-pause-5-6-7-pause): reader-a-lite: 8 counts (one two three five six seven), "
                                   "a count lasts one beat, 4 in a bar, 'one' on the strong beat, 180 a minute, sure: yes | reader-b-lite: 8 counts (one two three five six seven), "
                                   "a count lasts one beat, 4 in a bar, 'one' on the strong beat, 180 a minute, sure: yes | tied")
        self.assertTrue(notes[5].startswith("kolo (Teacher E, film kolo-one from 3:00;") and notes[5].endswith("reader-b-lite: gave nothing"))
        # nothing of a dance is touched: the studies stand as they stood, and no file but the trial's is written
        self.assertEqual((sorted(os.listdir("pedagogy/videos")), {f: open(os.path.join("pedagogy/videos", f)).read() for f in os.listdir("pedagogy/videos")}), before)
        self.assertEqual(sorted(os.listdir("pipeline_state")), ["beat_trial.json", "runs.json"])
        self.assertFalse(os.path.exists("public"))
        # a second trial is kept beside the first
        B.run(".", Readers(answers), lessons=2, only=["waltz"])
        with open(B.TRIAL_FILE, encoding="utf-8") as f:
            again = json.load(f)["trials"]
        self.assertEqual(([len(t["windows"]) for t in again], [w["slug"] for w in again[-1]["windows"]]), ([5, 2], ["waltz", "waltz"]))

    def test_a_trial_stops_at_a_silent_reader_and_is_not_run_with_one_reader_or_none(self):
        self.library()
        for n in range(4):
            self.save("pedagogy/videos/more-%d.json" % n, lesson("more%d" % n, "more-%d" % n, "Teacher M%d" % n))
        quiet = Readers({("reader-a-lite", f): heard() for f in ("salsa-one", "salsa-two", "waltz-one", "waltz-two", "kolo-one", "more-0", "more-1")})
        rec = B.run(".", quiet)
        self.assertEqual((rec["counters"]["lessons_asked"], rec["counters"]["read_by_both"]), (B.SILENT, 0))
        self.assertIn("stopped: reader-b-lite gave nothing for %d lessons in a row" % B.SILENT, rec["notes"][0])
        one = B.run(".", Readers({}, models=("reader-a-lite", "writer-flash")))
        self.assertEqual((one["counters"].get("questions"), any("fewer than two readers of different models" in n for n in one["notes"])), (None, True))
        nobody = Readers({})
        nobody.gemini_key = ""
        none = B.run(".", nobody)
        self.assertEqual((nobody.asked, none["notes"]), ([], ["no reader that hears a film can be asked: nothing was read"]))

    def test_the_trial_is_run_by_hand_and_never_by_the_night(self):
        self.assertIn("beat", R.BY_HAND)
        self.assertNotIn("beat", R.DAILY)
        self.assertEqual(R.stages_of("beat"), ["beat"])
        src = open(os.path.join(os.path.dirname(R.__file__), "run.py"), encoding="utf-8").read()
        self.assertIn('beat.run(lessons=next((int(w) for w in (only or []) if w.isdigit()), None), only=[w for w in (only or []) if not w.isdigit()] or None)', src)
        self.assertIn("nine lessons of ten", B.GATE)
        self.assertIn("a session reads a trial by name", B.GATE)
