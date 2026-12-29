"""Music written as notes: a tune is read and added up, joined to a dance by three things of different kinds, and none of its notes is copied.

The tunes below were made up for these tests. None is taken from the collection the night reads.
"""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from . import notation as abc, closed, inner as I, run as R, tunes as T

JIG = """X: 701
T: First Test Jig, The
R: jig
M: 6/8
L: 1/8
Z: abc 1.6
Z: Transcribed by A. TESTER, someone@example.org
K: D
A|dfa dfa|g2e f2d|dfa dfa|e3 e2A|dfa dfa|g2e f2d|edc ABc|d3 d2:|
|:e|faf d2f|gbg e2g|faf d2f|e3 e2e|faf d2f|gbg e2g|edc ABc|d3 d2:|
"""
REEL = """X: 1176
T: SECOND TEST REEL
M: C|
L: 1/8
Z: Transcribed by A. TESTER, someone@example.org
K: G
d>e f<g (3abc' d'2|{g}a2 [df]2 z2 a2|"G"g2 ~f2 e2 d2|d8||
B2 d2 g2 d2|B2 d2 g4|+G2B2+ A2 G2 E2|D8|]
"""
SLIP = """X: 1116
T: Third Test Slip Jig
M: 9/8
K: A
|:c2A A2A czA|Bcd ecA Bcd|c2A A2A czA|B2G GzA Bcd:|
"""
BROKEN = """X: 1177
T: A Reel With A Slip Of The Pen
M: C|
L: 1/8
Z: Transcribed by A. TESTER
K: D
d2 e2 f2 g2|a2 g2 f2|d2 e2 f2 g2|a8||
"""
SLIDE = """X: 702
T: A Slide Among The Jigs
R: slide
M: 6/8
L: 1/8
Z: Transcribed by A. TESTER
K: D
dfa dfa|g2e f2d|dfa dfa|d6||
"""
AGAIN = REEL.replace("SECOND TEST REEL", "Second Test Reel, written out again").replace("d8||", "d6||")      # the same number by another hand, with a slip


def one(text):
    return abc.read(abc.tunes_in(text)[0])


class TheNotesAreReadAndAddedUp(unittest.TestCase):
    def test_a_jig_with_an_upbeat_and_two_parts_marked_to_repeat(self):
        r = one(JIG)
        self.assertEqual((r["metre"], r["beats_in_a_bar"], r["adds_up"], r["parts"], r["parts_marked_to_repeat"]), ("6/8", 2, True, [8, 8], [True, True]))
        self.assertEqual((r["bars_once_through"], r["bars_with_the_repeats"], r["upbeat_in_beats"]), (16, 32, 0.33))

    def test_a_dotted_pair_a_group_of_three_a_grace_note_and_a_chord_take_the_time_the_notation_gives_them(self):
        r = one(REEL)
        self.assertEqual((r["metre"], r["beats_in_a_bar"], r["adds_up"], r["bars_that_do_not_add_up"], r["parts"], r["upbeat_in_beats"]), ("C|", 2, True, 0, [4, 4], 0))
        self.assertEqual(r["notes"], 28)                               # a chord sounds once, a rest and a grace note are not counted

    def test_a_metre_in_eighths_with_no_unit_written_takes_the_eighth_and_a_part_of_four_bars_is_four(self):
        r = one(SLIP)
        self.assertEqual((r["metre"], r["beats_in_a_bar"], r["parts"], r["parts_marked_to_repeat"], r["bars_with_the_repeats"]), ("9/8", 3, [4], [True], 8))
        self.assertEqual(abc.unit(None, abc.metre("2/4")[0]), abc.F(1, 16))

    def test_a_bar_in_the_middle_that_holds_too_little_is_not_passed_over(self):
        r = one(BROKEN)
        self.assertEqual((r["adds_up"], r["bars_that_do_not_add_up"], r["parts"]), (False, 1, None))

    def test_a_second_ending_is_not_counted_twice_and_an_unknown_metre_is_not_read(self):
        r = one("X:1\nM:C\nL:1/4\nK:C\n|: A B c d |1 e f g a :|2 e f g2 ||\n")
        self.assertEqual((r["adds_up"], r["parts"], r["parts_marked_to_repeat"]), (True, [2], [True]))
        self.assertIn("not_read", one("X:1\nM:none\nK:C\nABc\n"))
        self.assertEqual(len(abc.tunes_in(JIG + "\n" + REEL)), 2)


class WhoWroteItOutAndWhatItIsCalled(unittest.TestCase):
    def test_the_name_is_kept_and_no_address_is(self):
        self.assertEqual(T.credit(["abc 1.6", "Transcribed by A. TESTER, someone@example.org"]), "A. Tester")
        self.assertEqual(T.credit(['"Transcribed by Bob Example, bob@example.org"']), "Bob Example")
        self.assertIsNone(T.credit(["Transcribed by someone@example.org"]))
        self.assertIsNone(T.credit(["abc 1.6", "All ornaments (~) are trills."]))
        self.assertEqual(T.credit(["Transcribed byA.LEE EXAMPLE"]), "A. Lee Example")

    def test_a_name_cut_short_is_given_whole_and_a_name_seen_once_is_not_printed(self):
        got = T.credits(["Trish Example"] * 5 + ["Trish Exam"] * 2 + ["Trish sExam", None])
        self.assertEqual((got["Trish Example"], got["Trish Exam"], got["Trish sExam"]), ("Trish Example", "Trish Example", None))

    def test_a_title_is_written_as_it_is_said(self):
        self.assertEqual((T.title("Greencastle Hornpipe., The"), T.title("DOCTOR O'NEILL"), T.title("Hunt, The")), ("The Greencastle Hornpipe", "Doctor O'Neill", "The Hunt"))


def dance(slug, name, country, meter, music, state="active_ready"):
    return {"slug": slug, "name": name, "state": state, "card": {"country": country},
            "profile": {"music_profile": {"meter": meter}, "sections": {"music_and_instruments": music}}}


class WhatJoinsATuneToADance(unittest.TestCase):
    def test_the_kind_is_named_by_the_dance_s_own_research_and_the_metre_can_refute(self):
        t = T.tie(dance("a", "Treble reel", "Ireland", "2/2 or 4/4", "Written in simple metre."))
        self.assertEqual((t["of_ireland"], t["kinds"]), (True, {"reel": True}))
        t = T.tie(dance("b", "Irish dance", "Ireland", "4/4, 9/8", "Reels in 4/4 time, slip jigs in 9/8 time, light and single jigs, and hornpipes."))
        self.assertEqual(t["kinds"], {"slip jig": True, "reel": True, "hornpipe": True})                 # a slip jig is not a jig
        t = T.tie(dance("c", "Set", "Ireland", "not described in sources", "Danced to reels and jigs."))
        self.assertEqual(t["kinds"], {"double jig": None, "reel": None})
        t = T.tie(dance("d", "Odd", "Ireland", "3/4", "Called a reel by some."))
        self.assertEqual(t["kinds"], {"reel": False})
        self.assertFalse(T.tie(dance("e", "Virginia reel", "United States", "2/4", "A reel."))["of_ireland"])
        self.assertEqual(T.metres_in("in common time, formerly 3/2"), {"4/4", "3/2"})

    def test_the_book_s_sections_and_the_transcriber_s_word(self):
        self.assertEqual([T.kind_of(n) for n in (700, 701, 1115, 1116, 1175, 1176, 1555, 1556, 1780, 1781)],
                         [None, "double jig", "double jig", "slip jig", "slip jig", "reel", "reel", "hornpipe", "hornpipe", None])
        kinds, counts = T.table({"a": JIG + "\n" + SLIDE, "b": REEL + "\n" + BROKEN, "c": AGAIN + "\n" + SLIP})
        self.assertEqual({k: [x["number"] for x in v] for k, v in kinds.items()}, {"double jig": [701], "slip jig": [1116], "reel": [1176], "hornpipe": []})
        self.assertEqual((counts["written_out"], counts["written_out_twice"], counts["every_bar_adds_up"], counts["a_bar_does_not_add_up"], counts["the_transcriber_names_another_kind"]), (5, 1, 3, 1, 1))
        reel = kinds["reel"][0]
        self.assertEqual((reel["title"], reel["file"], reel["parts_in_bars"], reel["metre"]), ("Second Test Reel", "b.abc", [4, 4], "C|"))     # of two hands the one that adds up


class Rep:
    def __init__(self, name=None):
        self.counters, self.notes = {}, []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)

    def finish(self):
        return {"counters": self.counters, "notes": self.notes}


class TheStage(unittest.TestCase):
    def world(self, root):
        P = lambda *a: os.path.join(root, *a)
        os.makedirs(P("public", "catalog", "d"))
        os.makedirs(P("pipeline_state"))
        for d in (dance("treble-reel", "Treble reel", "Ireland", "2/2 or 4/4", "Reels, played evenly."),
                  dance("virginia-reel", "Virginia reel", "United States", "2/4", "Reels and jigs."),
                  dance("kept-back", "Kept back", "Ireland", "6/8", "Jigs.", state="teaching_withheld"),
                  dance("held", "Held by the door", "Ireland", "6/8", "Jigs."),
                  dance("slide", "Slide", "Ireland", "12/8", "Slides in 12/8 time.")):
            json.dump(d, open(P("public", "catalog", "d", d["slug"] + ".json"), "w", encoding="utf-8"))
        from . import restriction
        json.dump({"styles": {"held": {restriction.HELD: True}}}, open(P("public", "catalog", "dances.app.json"), "w", encoding="utf-8"))
        return P

    def place(self, asked):
        texts = {"0701-0720": JIG, "1176-1275": REEL + "\n" + BROKEN, "1116-1135_mh": SLIP}

        def fetch(url):
            self.assertTrue(url.startswith(T.PLACE) and url.endswith(".abc"))
            asked.append(url)
            return texts.get(url[len(T.PLACE):-4], "").encode("utf-8"), "text/plain"
        return fetch

    def test_a_night_reads_the_place_once_joins_the_tunes_and_copies_no_note(self):
        with tempfile.TemporaryDirectory() as root, patch.object(T, "Report", Rep):
            P, asked = self.world(root), []
            os.makedirs(P("public", "catalog", "tunes"))
            json.dump({"left": "from an earlier night"}, open(P("public", "catalog", "tunes", "kept-back.json"), "w"))
            self.assertEqual(closed.withheld_holds(root, {"kept-back"})["tunes_for_a_lesson"], 1)
            got = T.run(root, fetch=self.place(asked))
            self.assertEqual(len(asked), len(T.FILES))
            self.assertEqual(sorted(os.listdir(P("public", "catalog", "tunes"))), ["of_ireland", "treble-reel.json"])
            self.assertEqual(closed.withheld_holds(root, {"kept-back", "held"})["tunes_for_a_lesson"], 0)
            doc = json.load(open(P("public", "catalog", "tunes", "treble-reel.json"), encoding="utf-8"))
            self.assertEqual((doc["tunes"], [k["kind"] for k in doc["kinds"]], doc["kinds"][0]["the_dance's_own_metre_agrees"], doc["played_to_a_learner"]), (1, ["reel"], True, 0))
            table = json.load(open(P("public", "catalog", "tunes", "of_ireland", "reel.json"), encoding="utf-8"))
            self.assertEqual([(t["number"], t["title"], t["written_out_by"], t["file"]) for t in table["tunes"]], [(1176, "Second Test Reel", "A. Tester", "1176-1275.abc")])
            everything = "".join(open(os.path.join(folder, name), encoding="utf-8").read() for folder, _, names in os.walk(P("public")) for name in names if "tunes" in folder or name == "tunes.json")
            self.assertNotIn("@", everything)                                  # no address of a transcriber
            self.assertNotIn("B2 d2 g2 d2", everything)                        # and none of the notes
            self.assertEqual((got["counters"]["every_bar_adds_up"], got["counters"]["a_bar_does_not_add_up"], got["counters"]["dances_with_tunes_written_as_notes"], got["counters"]["dances_of_ireland"]), (3, 1, 1, 2))
            index = json.load(open(P("public", "catalog", "tunes.json"), encoding="utf-8"))
            self.assertEqual((list(index["dances"]), index["the_tunes"]["reel"]["tunes"], index["rights"]["this_is"]), (["treble-reel"], 1, "a reading of what public pages say, not legal advice"))

            def gone(url):
                raise OSError("the place is asked a second time")
            day = doc["updated"]
            T.run(root, fetch=gone)                                            # the next night: the notes were finished in 2000 and are not asked for again
            self.assertEqual(json.load(open(P("public", "catalog", "tunes", "treble-reel.json"), encoding="utf-8"))["updated"], day)

    def test_a_place_that_does_not_answer_changes_nothing_and_says_so(self):
        with tempfile.TemporaryDirectory() as root, patch.object(T, "Report", Rep):
            P = self.world(root)

            def silent(url):
                raise OSError("no answer")
            got = T.run(root, fetch=silent)
            self.assertEqual(got["counters"]["files_the_place_did_not_give"], len(T.FILES))
            self.assertFalse(os.path.exists(P("public", "catalog", "tunes.json")))
            self.assertIn("nothing was changed", got["notes"][0])

    def test_the_night_reads_the_notes_before_it_builds_the_inner_film_and_the_film_carries_them(self):
        self.assertLess(R.DAILY.index("free_music"), R.DAILY.index("tunes"))
        self.assertLess(R.DAILY.index("tunes"), R.DAILY.index("inner"))
        self.assertLess(R.DAILY.index("tunes"), R.DAILY.index("door"))
        joined = {"slug": "treble-reel", "tunes": 345, "kinds": [{"kind": "reel", "tunes": 345}]}
        counted = {"says": "to eight", "count": 8, "held_by": 2, "held": True}
        with_tunes = I.film_of("treble-reel", "Treble reel", counted, [], [], "2026-12-29", tempo={"beats_a_minute": [85, 120], "held": False}, tunes=joined)
        self.assertEqual((with_tunes["the_tunes"]["tunes"], with_tunes["the_tunes"]["file"], with_tunes["an_agent_can_say"]["which_music_to_play_and_slow"]), (345, "tunes/treble-reel.json", True))
        self.assertEqual(with_tunes["the_music"]["music_that_may_be_played_and_slowed_in_a_lesson"], [with_tunes["the_tunes"]])
        self.assertFalse(with_tunes["the_clock"]["a_count_is_tied_to_a_beat_of_the_music"])
        without = I.film_of("treble-reel", "Treble reel", counted, [], [], "2026-12-29")
        self.assertEqual((without["the_tunes"], without["an_agent_can_say"]["which_music_to_play_and_slow"]), (None, False))
        self.assertTrue(any("none is joined" in line for line in without["not_known_yet"]))
        self.assertFalse(any("none is joined" in line for line in with_tunes["not_known_yet"]))


if __name__ == "__main__":
    unittest.main()
