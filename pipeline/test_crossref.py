"""Cross-reference by rule (LEDGER rule 12): how teachers count a dance aloud, and how fast its music is. Stand-in data."""
import unittest

from . import crossref, experience


def lesson(slug, vid, channel, scheme):
    return (slug, vid, channel, {"counting_scheme": scheme})


def found(rec, artist, **named):
    return {"status": "found", "named": dict({"title": "t", "artist": artist}, **named), "catalogue": {"id": rec, "title": "Song " + rec, "artist": artist}}


class Counted(unittest.TestCase):
    def test_the_count_a_teacher_says_aloud(self):
        self.assertEqual([crossref.said_count(s) for s in ("5-6-7-8 and 1-2-3-4-5-6-7-8", "1-2-3, 5-6-7", "1-2-3 / 1-2-3-4-5-6", "12-1-2-3-4-5-6-7-8-9-10", "slow-slow-quick-quick", "3/4 time", "counted in 6/8: 1-2-3", None)],
                         [8, 7, 6, 12, None, None, 3, None])
        self.assertEqual([crossref.family(n) for n in (7, 8, 4, 3, 6, 10, 5, 13)], ["to two, four or eight"] * 3 + ["to three or six"] * 2 + ["to twelve", "to five", "to 13"])

    def test_two_teachers_who_agree_hold_it_and_one_teacher_is_one_voice(self):
        c = crossref.counted([("Teacher A", "v1", "1-2-3, 5-6-7"), ("Teacher A", "v2", "1-2-3"), ("Teacher B", "v3", "5-6-7-8 and 1-2-3-4-5-6-7-8")])
        self.assertEqual((c["says"], c["count"], c["held_by"], c["against"], c["held"]), ("teachers count it aloud to two, four or eight", 8, 2, 0, True))      # A's second lesson is not a second witness
        self.assertEqual([(w["teacher"], w["lesson"]) for w in c["witnesses"]], [("Teacher A", "v1"), ("Teacher B", "v3")])
        one = crossref.counted([("Teacher A", "v1", "1-2-3")])
        self.assertEqual((one["held_by"], one["held"]), (1, False))                                    # one witness is not a conclusion
        self.assertIsNone(crossref.counted([("Teacher A", "v1", "heel, toe, heel")]))

    def test_dissent_stays_in_the_record_and_a_tie_holds_nothing(self):
        c = crossref.counted([("A", "v1", "1-2-3"), ("B", "v2", "1-2-3-4-5-6"), ("C", "v3", "5-6-7-8")])
        self.assertEqual((c["says"], c["held"], c["against"], [w["teacher"] for w in c["say_otherwise"]]), ("teachers count it aloud to three or six", True, 1, ["C"]))
        tie = crossref.counted([("A", "v1", "1-2-3"), ("B", "v2", "1-2-3-4")])
        self.assertEqual((tie["held"], tie["held_by"], tie["against"]), (False, 1, 1))


class Tempo(unittest.TestCase):
    R = lambda self, bpm, who, rec="r": {"bpm": bpm, "performer": who, "title": "t", "recording": rec, "named_by": "research"}

    def test_the_research_and_a_measured_recording_are_two_kinds_of_witness(self):
        t = crossref.tempo("160-220 bpm", "4/4", [self.R(94.9, "Marc Anthony"), self.R(109.6, "Marc Anthony", "r2"), self.R(126.9, "Celia Cruz")])
        self.assertEqual((t["held_by"], t["against"], t["held"], t["beats_a_minute"]), (2, 1, True, [160, 220]))        # two recordings of one performer are one witness; another performer's measure says otherwise, and stays in the record
        self.assertEqual([r["performer"] for r in t["say_otherwise"]], ["Celia Cruz"])
        self.assertEqual([w.get("how") for w in t["witnesses"]], [None, "at double", "at double"])
        t = crossref.tempo("100-160 bpm", None, [self.R(116.6, "Juan Luis Guerra"), self.R(129.0, "Prince Royce")])
        self.assertEqual((t["held_by"], t["against"], t["held"], t["measured"]), (3, 0, True, [116.6, 129.0]))
        alone = crossref.tempo("100-160 bpm", None, [])
        self.assertEqual((alone["held_by"], alone["held"]), (1, False))
        self.assertEqual(crossref.tempo("28-40 measures per minute", "4/4", [self.R(140.3, "Pinetop Smith")])["held"], True)     # measures are beats by the meter
        # a witness must be able to say no: a span whose top is twice its bottom holds every tempo at some reading, so no measure confirms it
        wide = crossref.tempo("60-200", None, [self.R(92.0, "A"), self.R(163.7, "B")])
        self.assertEqual((wide["held"], wide["held_by"], len(wide["witnesses"]), wide["measured"], "too_wide_for_a_measure_to_test" in wide), (False, 1, 1, [92.0, 163.7], True))
        self.assertEqual((crossref.too_wide([160, 220]), crossref.too_wide([100, 160]), crossref.too_wide([112, 208]), crossref.too_wide([60, 200])), (False, False, True, True))

    def test_with_no_tempo_in_the_research_two_performers_can_still_agree(self):
        t = crossref.tempo("not described in sources", None, [self.R(95.0, "A"), self.R(195.8, "B")])
        self.assertEqual((t["held"], t["held_by"], t["against"]), (True, 2, 0))                         # 195.8 is 97.9 counted in doubles
        t = crossref.tempo(None, None, [self.R(84.3, "A"), self.R(121.2, "B"), self.R(99.8, "C")])
        self.assertEqual((t["held"], t["held_by"], t["against"]), (False, 1, 2))
        self.assertIsNone(crossref.tempo(None, None, []))


class Whole(unittest.TestCase):
    def test_the_file_and_the_drill(self):
        studies = [lesson("salsa", "v1", "Teacher A", "1-2-3, 5-6-7"), lesson("salsa", "v2", "Teacher B", "1-2-3-5-6-7"), lesson("waltz", "v3", "Teacher C", "1-2-3"), lesson("waltz", "v4", "Teacher D", "null")]
        music = {"salsa": {"recordings": [found("m1", "Marc Anthony", named_by="catalogues", two_sources=True), found("m2", "Somebody", named_by="catalogues", two_sources=False)]}, "_about": "x"}
        tempos = {"m1": {"measured": True, "bpm": 94.9}, "m2": {"measured": True, "bpm": 60.0}}
        got = crossref.compute(studies, {"salsa": "Salsa", "waltz": "Waltz", "kolo": "Kolo"}, {"salsa": {"tempo_bpm": "160-220 bpm", "meter": "4/4"}, "kolo": {"tempo_bpm": "not described"}}, music, tempos)
        self.assertEqual(sorted(got["dances"]), ["salsa", "waltz"])
        self.assertEqual((got["dances"]["salsa"]["counted"]["held"], got["dances"]["salsa"]["tempo"]["held"], got["dances"]["salsa"]["tempo"]["measured"]), (True, True, [94.9]))      # a recording that is not offered is not a witness
        self.assertEqual((got["dances"]["waltz"]["counted"]["held_by"], "tempo" in got["dances"]["waltz"]), (1, False))
        c = got["counts"]
        self.assertEqual((c["counted_and_held_by_two_teachers"], c["counted_by_one_teacher_waiting_for_a_second"], c["tempo_held_by_two_witnesses"]), (1, 1, 1))
        full = {"hear": [], "core": {}, "show": [], "teach": {}, "watch": {"lessons": []}, "care": {}, "next": {"near": []}}
        have = {l["id"]: l["have"] for l in experience.drill({"salsa": dict(full, slug="salsa"), "waltz": dict(full, slug="waltz")}, {}, {}, {}, None, None, None, got["dances"])[0]}
        self.assertEqual((have["counts_as_two_teachers_count"], have["tempo_with_a_second_witness"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
