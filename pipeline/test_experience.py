"""The drill counts, line by line, what the data of the ready dances can serve; a line nobody makes yet is counted at nothing."""
import unittest

from . import experience

FULL = {"slug": "kolo", "hear": [{"title": "t"}], "core": {"counted_steps_from_lessons": [{"name": "basic", "counts": "1-2-3"}]}, "show": [{"what": "demo"}], "lesson_map": {"parts": []},
        "teach": {"what_teachers_say": ["x"], "what_goes_wrong": ["y"]}, "watch": {"lessons": [{"learners": {"comments_read": 3}}]},
        "care": {"where_it_belongs": "weddings", "seated_version": "yes"}, "next": {"near": [{"slug": "oro", "ready": True}]}}
THIN = {"slug": "oro", "hear": [], "core": {"basic_steps": ["Step to the side", "Close"]}, "show": [], "teach": {}, "watch": {"lessons": [{}]}, "care": {}, "next": {"near": [{"slug": "kolo", "ready": False}]}}
FOUND = {"status": "found"}


class Drill(unittest.TestCase):
    def test_every_line_is_counted_and_a_line_nobody_makes_is_counted_at_nothing(self):
        lines, lacks = experience.drill({"kolo": FULL, "oro": THIN}, {"kolo": {"lat": 44.0, "lng": 20.9, "images": [1, 2, 3], "wikidata_qid": "Q1"}, "oro": {"lat": None, "images": [1]}},
                                        {"kolo": {"recordings": [FOUND, FOUND, FOUND, {"status": "not_found"}]}}, {"kolo": {"candidates": [{"read": False}]}})
        row = {l["id"]: l for l in lines}
        self.assertEqual(len(lines), len(experience.LINES))
        self.assertEqual({k: row[k]["have"] for k in ("names_a_song", "three_songs", "five_songs_for_a_playlist", "may_play_it_itself", "counted_steps", "on_the_map", "three_pictures", "a_next_dance")},
                         {"names_a_song": 1, "three_songs": 1, "five_songs_for_a_playlist": 0, "may_play_it_itself": 0, "counted_steps": 1, "on_the_map": 1, "three_pictures": 1, "a_next_dance": 1})
        self.assertEqual((row["a_score_of_the_step"]["state"], row["a_score_of_the_step"]["have"], row["a_score_of_the_step"]["of"]), ("not made yet", 0, 2))
        self.assertIn("count by count", row["a_score_of_the_step"]["waits_for"])
        self.assertNotIn("waits_for", row["names_a_song"])
        self.assertEqual(lacks["kolo"], ["five_songs_for_a_playlist", "ten_songs_to_discover", "the_performers_of_the_style", "may_play_it_itself", "tempo_with_a_second_witness", "knows_the_beat_of_the_song", "teaching_music_could_be_asked_for", "counts_as_two_teachers_count", "shares_words_of_movement", "ten_things_to_offer"])        # a candidate nobody has read is not music the mentor may play
        self.assertIn("counted_steps", lacks["oro"])                                               # steps with no count are not counted steps
        self.assertNotIn("a_score_of_the_step", lacks["oro"])                                      # a line nobody makes is the library's hole, not this dance's

    def test_a_free_recording_counts_once_it_has_been_read_and_the_styles_music_once_it_is_gathered(self):
        canon = {"kolo": {"songs": [{"title": str(i), "strength": 2} for i in range(10)] + [{"title": "filed under kolo alone", "strength": 1}], "performers": [{"name": n, "strength": 1} for n in "abc"] + [{"name": "d", "strength": 0}]}}
        lines, _ = experience.drill({"kolo": FULL}, {}, {}, {"kolo": {"candidates": [{"read": "music of this dance"}]}}, canon)
        have = {l["id"]: l["have"] for l in lines}
        self.assertEqual((have["may_play_it_itself"], have["ten_songs_to_discover"], have["the_performers_of_the_style"]), (1, 1, 1))
        canon["kolo"]["songs"][0]["strength"] = 1                                                  # nine songs with two witnesses are not ten
        canon["kolo"]["performers"][0]["strength"] = 0                                             # and a performer whose tag is not shown to mean this music is not counted
        again = {l["id"]: l["have"] for l in experience.drill({"kolo": FULL}, {}, {}, {}, canon)[0]}
        self.assertEqual((again["ten_songs_to_discover"], again["the_performers_of_the_style"]), (0, 0))

    def test_the_beat_of_a_recording_counts_when_it_was_measured_and_the_recording_is_offered(self):
        rows = lambda **named: {"kolo": {"recordings": [{"status": "found", "catalogue": {"id": "rec-1"}, "named": dict({"title": "t", "artist": "a"}, **named)}]}}
        beat = lambda music, tempo: {l["id"]: l["have"] for l in experience.drill({"kolo": FULL}, {}, music, {}, {}, tempo)[0]}["knows_the_beat_of_the_song"]
        self.assertEqual(beat(rows(), {"rec-1": {"measured": True, "bpm": 232.0}}), 1)
        self.assertEqual(beat(rows(), {"rec-1": {"measured": False}}), 0)
        self.assertEqual(beat(rows(), {}), 0)
        self.assertEqual(beat(rows(named_by="catalogues", two_sources=False), {"rec-1": {"measured": True, "bpm": 120.0}}), 0)      # a recording one catalogue alone files under the style is not offered
        self.assertEqual(beat(rows(named_by="catalogues", two_sources=True), {"rec-1": {"measured": True, "bpm": 120.0}}), 1)

    def test_ten_small_things_to_offer_are_counted_from_what_the_dance_already_holds(self):
        rich = dict(FULL, open_with=["a", "b", "c"], show=[1, 2, 3], hear=[1, 2], lesson_map={"parts": [1, 2]}, next={"near": [{"slug": "x", "ready": True}]})
        self.assertEqual(experience.offers(rich, {"images": [1, 2, 3, 4]}), 3 + 3 + 2 + 2 + 3 + 1 + 1)
        self.assertEqual(experience.offers(THIN, {"images": [1]}), 0 + 0 + 0 + 0 + 1 + 1 + 0)


if __name__ == "__main__":
    unittest.main()
