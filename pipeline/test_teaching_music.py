"""The music card of a dance (teaching_music.py): what a maker of teaching music must know, point by point, with its witnesses."""
import unittest

from . import experience, teaching_music as M

DOC = {"name": "Salsa", "state": "active_ready", "card": {"country": "Cuba", "region": "Caribbean"},
       "profile": {"tradition_status": "living", "music_profile": {"tempo_bpm": "160-220 bpm", "meter": "4/4", "rhythm_pattern": "clave", "instruments": ["congas", "piano"], "vocal_style": "not described in sources",
                                                                   "musical_form": "montuno", "sound_description": "bright"}},
       "lessons": [{"channel": "Teacher A", "youtube_id": "v1", "cues": ["left right left", "Shift your weight forward onto the ball of the foot", "quick quick"], "steps": [{"name": "Basic", "counts": "1-2-3, 5-6-7"}, {"name": "Turn", "counts": "null"}],
                    "common_mistakes": ["Rushing the count", "Looking down"]},
                   {"channel": "Teacher B", "youtube_id": "v2", "cues": ["Left right left!"], "steps": [{"name": "Basic step", "counts": "1-2-3-5-6-7"}], "common_mistakes": ["rushing the count"]}]}
CANON = {"asked_as": "Salsa", "the_tag_means_this_music": True,
         "songs": [{"title": "Quimbara", "performers": ["Celia Cruz"], "year": "1974", "wikidata": "Q1", "strength": 2, "witnesses": ["its performer is tagged with the style in MusicBrainz"]},
                   {"title": "A pop hit", "performers": ["Somebody"], "strength": 0}],
         "albums": [], "performers": [{"name": "Celia Cruz", "mbid": "a1", "tagged": 3, "strength": 2}, {"name": "A stray", "mbid": "a2", "tagged": 1, "strength": 0}]}
MUSIC = {"recordings": [{"status": "found", "named": {"title": "Quimbara", "artist": "Celia Cruz", "named_by": "catalogues", "two_sources": True}, "catalogue": {"id": "m1", "title": "Quimbara", "artist": "Celia Cruz"}},
                        {"status": "found", "named": {"title": "x", "artist": "y"}, "named_in_sources": False, "catalogue": {"id": "m2", "title": "X", "artist": "Marc Anthony"}},
                        {"status": "found", "named": {"title": "z", "artist": "w", "named_by": "catalogues", "two_sources": False}, "catalogue": {"id": "m3", "title": "Z", "artist": "W"}}]}
TEMPOS = {"m1": {"measured": True, "bpm": 105.0, "beats": 400, "key": "C minor", "seconds": 280}, "m2": {"measured": True, "bpm": 95.0, "beats": 380, "key": "D major", "seconds": 300}, "m3": {"measured": True, "bpm": 60.0, "beats": 1, "key": "A major", "seconds": 100}}
CROSS = {"counted": {"says": "teachers count it aloud to two, four or eight", "count": 7, "held_by": 2, "against": 0, "held": True, "witnesses": [{"teacher": "Teacher A"}, {"teacher": "Teacher B"}], "say_otherwise": []},
         "tempo": {"says": "its music runs at 160-220 bpm", "beats_a_minute": [160, 220], "measured": [95.0, 105.0], "held_by": 3, "against": 0, "held": True, "witnesses": [{"who": "the dance's research", "says": "160-220 bpm"}, {"title": "Quimbara", "performer": "Celia Cruz"}], "say_otherwise": []}}


class Card(unittest.TestCase):
    def setUp(self):
        self.c = M.card("salsa", DOC, CANON, MUSIC, TEMPOS, {"candidates": [{}, {}]}, CROSS)

    def test_a_point_is_held_by_two_witnesses_or_has_one_or_is_missing(self):
        c = self.c
        self.assertEqual((c["the_music"]["danced_to"]["state"], c["the_music"]["danced_to"]["value"], c["time"]["tempo"]["state"], c["time"]["counted"]["state"]), ("held", "Salsa", "held", "held"))
        self.assertEqual((c["sound"]["instruments"]["state"], c["sound"]["instruments"]["value"], c["time"]["meter"]["state"], c["sound"]["voice"]), ("one witness", ["congas", "piano"], "one witness", {"state": "missing"}))
        self.assertEqual([c[part][key] for part, key in (("time", "rhythm_as_a_grid"), ("sound", "harmony"), ("sound", "feel"), ("teaching", "own_called_instruction"), ("judgement", "by_those_who_know"), ("judgement", "by_listeners"))], [{"state": "missing"}] * 6)
        self.assertEqual((c["canon"]["free_recordings"], c["a_first_piece_could_be_asked_for"], c["on_the_starting_line"]), ({"state": "missing", "candidates_not_read": 2}, True, True))
        self.assertEqual(c["points"], {"held": 13, "one_witness": 7, "missing": 9})

    def test_only_what_two_witnesses_hold_is_in_the_canon_and_only_offered_recordings_are_measured(self):
        c = self.c
        self.assertEqual(([w["title"] for w in c["canon"]["songs"]["value"]], [w["name"] for w in c["canon"]["performers"]["value"]], c["canon"]["albums"]), (["Quimbara"], ["Celia Cruz"], {"state": "missing"}))
        self.assertEqual([(r["musicbrainz"], r["named_by"]) for r in c["canon"]["recordings"]["value"]], [("m1", "the open catalogues, two witnesses"), ("m2", "the dance's research")])     # m3: one catalogue alone; not offered
        self.assertEqual((c["time"]["beat_grids"]["value"], c["time"]["beat_grids"]["state"], c["sound"]["key_and_mode"]["value"]["minor"], c["form"]["length"]["value"]), (2, "held", 1, {"shortest": 280, "middle": 290, "longest": 300}))

    def test_what_makes_it_a_teaching_instrument_comes_from_the_lessons(self):
        t = self.c["teaching"]
        self.assertEqual((t["calls"]["state"], t["calls"]["value"]), ("held", [{"call": "left right left", "teachers": 2}, {"call": "quick quick", "teachers": 1}]))      # a long sentence is not a call
        self.assertEqual((t["what_goes_wrong_with_the_music"]["state"], [w["says"] for w in t["what_goes_wrong_with_the_music"]["value"]]), ("held", ["Rushing the count", "rushing the count"]))
        self.assertEqual(([s["counts"] for s in self.c["time"]["where_the_steps_land"]["value"]], self.c["time"]["where_the_steps_land"]["state"]), (["1-2-3, 5-6-7", "1-2-3-5-6-7"], "held"))
        self.assertEqual(self.c["judgement"]["by_measure"]["value"], ["its tempo lies in the span the style holds", "it is counted as teachers count the dance", "major or minor as the style's recordings are", "its length is that of real pieces"])

    def test_a_dance_nobody_asked_about_has_an_honest_empty_card(self):
        c = M.card("kolo", {"name": "Kolo", "state": "building", "card": {}, "profile": {"x": 1}}, None, None, {}, None, None)
        self.assertEqual((c["points"], c["a_first_piece_could_be_asked_for"], c["the_music"]["danced_to"]), ({"held": 0, "one_witness": 0, "missing": 29}, False, {"state": "missing", "the_catalogues_were_asked": False}))

    def test_the_index_counts_every_point_and_says_once_what_fills_it_and_what_is_never_done(self):
        empty = M.card("kolo", {"name": "Kolo", "state": "building", "card": {}, "profile": {"x": 1}}, None, None, {}, None, None)
        idx = M.index({"salsa": self.c, "kolo": empty}, M.practices_of({"practices": [{"tag": "tempo_ramp", "do": "Start slow", "lessons": 35, "teachers": 35, "learner_voice": {"clicked": 18}}, {"tag": "imagery"}]}))
        self.assertEqual((idx["cards"], idx["on_the_starting_line"], idx["a_first_piece_could_be_asked_for"]), (2, 1, ["salsa"]))
        self.assertEqual(idx["points"]["tempo"], {"part": "time", "held": 1, "one_witness": 0, "missing": 1, "what_fills_it": M.FILLS["tempo"]})
        self.assertEqual(sorted(idx["points"]), sorted(k for keys in M.PARTS.values() for k in keys))
        self.assertEqual(idx["what_the_teaching_research_says"], [{"practice": "tempo_ramp", "do": "Start slow", "lessons": 35, "teachers": 35, "learners_said_it_fell_into_place": 18}])
        self.assertIn("a remake of a named song", idx["never"])
        full = {"hear": [], "core": {}, "show": [], "teach": {}, "watch": {"lessons": []}, "care": {}, "next": {"near": []}}
        have = {l["id"]: l["have"] for l in experience.drill({"salsa": dict(full, slug="salsa"), "kolo": dict(full, slug="kolo")}, {}, {}, {}, None, None, None, None, set(idx["a_first_piece_could_be_asked_for"]))[0]}
        self.assertEqual(have["teaching_music_could_be_asked_for"], 1)


if __name__ == "__main__":
    unittest.main()
