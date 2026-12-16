"""The choices a mentor can put before a person (choices.py, 16 December 2026): gathered by rule from the library's own files;
every count is of the dances on the starting line; a dance with nothing to show is never written out as something to show;
a dance two kinds of witness stand behind comes first; the file decides nothing and says what it does not know."""
import json
import os
import unittest

from . import choices as C
from . import returns
from .test_checklist import Base


def dance(slug, name, country, code, family, state):
    return {"slug": slug, "name": name, "country": country, "country_code": code, "family": family, "state": state}


INDEX = {"regions": ["Caribbean", "Europe", "Oceania"],
         "places": {"DO": {"region": "Caribbean", "dances": 2}, "CU": {"region": "Caribbean", "dances": 1}, "GR": {"region": "Europe", "dances": 1}, "FJ": {"region": "Oceania", "dances": 1}},
         "families": {"latin-caribbean": {"name": "Latin & Caribbean", "dances": 3}, "folk-circle": {"name": "Folk & circle", "dances": 2}},
         "dances": {"bachata": dance("bachata", "Bachata", "Dominican Republic", "DO", "latin-caribbean", "active_ready"),
                    "merengue": dance("merengue", "Merengue", "Dominican Republic", "DO", "latin-caribbean", "active_ready"),
                    "rumba": dance("rumba", "Rumba", "Cuba", "CU", "latin-caribbean", "building"),                      # researched, not on the starting line
                    "sirtaki": dance("sirtaki", "Sirtaki", "Greece", "GR", "folk-circle", "active_ready"),
                    "meke": dance("meke", "Meke", "Fiji", "FJ", "folk-circle", "teaching_withheld"),                    # never taught: it stands under no count
                    "shuffle": dance("shuffle", "Shuffle", None, None, None, "active_ready")}}                          # its research names no single country
BUNDLES = {"bachata": {"slug": "bachata", "name": "Bachata", "show": [{"what": "breakdown", "youtube_id": "BREAK000001", "start": 60, "end": 100, "note": "The basic step, taken apart."},
                                                                         {"what": "demo", "youtube_id": "DEMO0000001", "start": 11, "end": 51, "note": "The teachers  dance the whole sequence."}],
                       "hear": [{"title": "Bachata rosa", "artist": "Juan Luis Guerra"}]},
           "merengue": {"slug": "merengue", "name": "Merengue", "show": [{"what": "practice", "youtube_id": "PRACT000001", "start": 5, "end": 30}], "hear": []},
           "sirtaki": {"slug": "sirtaki", "name": "Sirtaki", "show": [], "hear": [{"title": "Zorba's Dance", "artist": "Mikis Theodorakis"}]},
           "shuffle": {"slug": "shuffle", "name": "Shuffle", "show": [{"what": "demo", "youtube_id": "SHUFFLE0001", "start": 0, "end": 20}], "hear": []}}
PERSON = {"groups": [{"key": "body", "name": "What the body does", "needs": ["hips"]}, {"key": "mood", "name": "What mood", "needs": ["sensual_and_romantic", "powerful"]},
                     {"key": "care", "name": "Where care comes first", "needs": ["for_an_ailment"]}],
          "needs": {"hips": {"says": "the hips lead", "a_second_witness_is_possible": True}, "sensual_and_romantic": {"says": "its music is sensual or romantic", "a_second_witness_is_possible": False},
                    "powerful": {"says": "its music is powerful", "a_second_witness_is_possible": False}},
          "by_need": {"hips": {"held": [{"dance": "merengue", "ready": True, "witnesses": ["a", "b"]}, {"dance": "rumba", "ready": False, "witnesses": ["a", "b"]}], "one witness": ["bachata", "sirtaki"]},
                      "sensual_and_romantic": {"held": [], "one witness": ["bachata"]}, "powerful": {"held": [], "one witness": []}},
          "nothing_answers": {"for_an_ailment": {"group": "care", "a_person_asks": "a dance for back pain", "what_would_answer_it": "published evidence for a kind of dance and a condition"}}}
EXPERIENCE = {"lines": [{"id": "may_play_it_itself", "have": 0, "of": 4, "state": "counted"}, {"id": "motion_a_figure_can_dance", "have": 0, "of": 4, "state": "not made yet"},
                        {"id": "dress_and_place_as_data", "have": 0, "of": 4, "state": "not made yet"}],
              "dances": {"bachata": ["may_play_it_itself"], "merengue": ["may_play_it_itself", "three_pictures"], "sirtaki": ["may_play_it_itself", "three_pictures", "a_moment_to_show"], "shuffle": ["may_play_it_itself", "three_pictures"]}}


class Gathered(unittest.TestCase):
    def setUp(self):
        self.out = C.build(INDEX, PERSON, BUNDLES, EXPERIENCE, {"finding_what_a_person_likes_by_showing": 2})
        self.axes = {a["axis"]: {o["choice"]: o for o in a["options"]} for a in self.out["axes"]}

    def test_a_part_of_the_world_counts_the_dances_on_the_starting_line_and_names_its_places(self):
        car, eur, oce = (self.axes["the_world"][k] for k in ("Caribbean", "Europe", "Oceania"))
        self.assertEqual((car["ready_dances"], car["dances_that_may_be_taught"], car["places"], car["places_with_a_ready_dance"], [p["choice"] for p in car["then"]], car["places_with_none_ready"]),
                         (2, 3, 2, 1, ["DO"], ["Cuba"]))
        self.assertEqual((car["then"][0]["says"], car["then"][0]["ready_dances"], len(car["then"][0]["to_show"])), ("Dominican Republic", 2, 1))
        # the dance danced comes before a step practised; a dance with no moment of a lesson is counted, and never written out as something to show
        self.assertEqual(([c["dance"] for c in car["to_show"]], car["with_the_dance_danced"], car["with_a_song_named"], car["with_three_pictures"]), (["bachata", "merengue"], 1, 1, 1))
        self.assertEqual((eur["ready_dances"], eur["with_a_moment_of_a_lesson"], eur["to_show"], eur["dances"]), (1, 0, [], ["sirtaki"]))
        # a dance that is never taught stands under no count
        self.assertEqual((oce["ready_dances"], oce["dances_that_may_be_taught"], oce["then"], oce["places_with_none_ready"]), (0, 0, [], ["Fiji"]))
        self.assertEqual((self.out["no_place"]["dances"], self.out["counts"]["ready_dances"], self.out["counts"]["ready_dances_with_no_place"], self.out["counts"]["places"], self.out["counts"]["places_with_a_ready_dance"]),
                         (["shuffle"], 4, 1, 4, 2))

    def test_what_is_shown_of_a_dance_is_a_moment_of_a_lesson_and_the_name_of_a_recording(self):
        bachata, merengue = self.axes["the_world"]["Caribbean"]["to_show"]
        m = bachata["moment"]
        self.assertEqual((m["what"], m["the_dance_danced"], m["url"], m["seconds"], m["the_lesson_study_says"], bachata["song"]["title"], bachata["three_pictures"], bachata["country"]),
                         ("demo", True, "https://www.youtube.com/watch?v=DEMO0000001&t=11s", 40, "The teachers dance the whole sequence.", "Bachata rosa", True, "Dominican Republic"))
        self.assertEqual((merengue["moment"]["what"], merengue["moment"]["the_dance_danced"], merengue["song"], merengue["three_pictures"]), ("practice", False, None, False))
        today = self.out["what_a_demonstration_is_today"]
        self.assertEqual((today["ready_dances"], today["with_a_moment_of_a_lesson"], today["of_them_the_dance_danced"], today["with_a_song_named"], today["with_three_pictures"], today["a_recording_the_mentor_may_play_itself"],
                          today["a_figure_that_dances_the_step"], today["dress_and_place_that_change_with_the_dance"], today["music_of_our_own"], today["moments_looked_at_for_whether_they_show_the_thing_chosen"]),
                         (4, 3, 2, 2, 1, 0, "not made", "not made", "not counted", 0))

    def test_under_a_need_a_dance_two_kinds_of_witness_stand_behind_comes_first(self):
        hips = self.axes["body"]["hips"]
        self.assertEqual((hips["says"], hips["dances_that_may_be_taught"], hips["ready_dances"], hips["of_them_held_by_two_kinds_of_witness"], [c["dance"] for c in hips["to_show"]], hips["dances"]),
                         ("the hips lead", 4, 3, 1, ["merengue", "bachata"], ["merengue", "bachata", "sirtaki"]))
        self.assertNotIn("a_second_witness", hips)
        self.assertEqual(self.axes["mood"]["sensual_and_romantic"]["a_second_witness"], "none can exist yet")
        ailment = self.axes["care"]["for_an_ailment"]
        self.assertEqual((ailment["nothing_answers_it"], ailment["says"], ailment["to_show"]), (True, "a dance for back pain", []))

    def test_the_file_decides_nothing_and_says_what_it_does_not_know(self):
        known = {k["what"]: k for k in self.out["not_known"]}
        self.assertEqual(list(known)[:2], ["which_choice_is_shown_first_and_which_next", "how_a_reaction_is_read"])
        self.assertIn("whether_a_moment_shows_the_thing_chosen", known)
        self.assertEqual(known["which_choice_is_shown_first_and_which_next"]["studied_under"], [{"subject": "finding_what_a_person_likes_by_showing", "findings_kept": 2}])
        from . import teaching
        subjects = {key for key, *_ in teaching.PERSON_SCIENCE}
        self.assertTrue(all(s in subjects for _, _, waits in C.NOT_KNOWN for s in waits))                    # every subject it waits for is one the machine reads
        c = self.out["counts"]
        self.assertEqual((c["axes"], c["choices"], c["choices_nothing_answers"], c["choices_with_a_ready_dance"], c["choices_with_a_moment_to_show"], c["choices_with_nothing_to_show"],
                          c["subjects_of_study_it_waits_for"], c["of_them_read"]), (5, 9, 1, 6, 4, 5, 5, 1))      # Europe and the folk dances have a ready dance and no moment of a lesson
        # his own three examples of 16 December, answered from the same counts
        his = {h["his_words"]: h for h in self.out["his_own_examples"]}
        self.assertEqual((his["which kind of movement: movement from the hip"]["ready_dances"], his["music of love"]["choices"], his["music of love"]["with_the_dance_danced"], his["music of heroism"]["ready_dances"],
                          his["which region of the world interests you"]["ready_dances"]), (3, ["sensual_and_romantic"], 1, 0, 3))


class Night(Base):
    def test_the_night_writes_the_file_and_the_measure_says_what_cannot_be_shown(self):
        files = {"public/catalog/index.json": INDEX, "public/catalog/person.json": PERSON, "pipeline_state/runs.json": []}
        files.update({"public/catalog/b/%s.json" % s: b for s, b in BUNDLES.items()})
        root = self.folder(**files)
        rec = C.run(root)
        with open(os.path.join(root, "public", "catalog", "choices.json"), encoding="utf-8") as fh:
            got = json.load(fh)
        c = rec["counters"]
        # with no count of the pictures written yet, none is claimed
        self.assertEqual((rec["errors"], got["contract"], c["choices"], c["ready_dances"], c["ready_with_the_dance_danced"], got["what_a_demonstration_is_today"]["with_three_pictures"],
                          "three_pictures" in got["axes"][0]["options"][0]["to_show"][0], c["file_rewritten"]), ([], "da_choices_v1", 9, 4, 2, "not counted", False, 1))
        self.assertEqual(C.run(root)["counters"]["file_rewritten"], 0)                                      # nothing changed: the day in the file does not move
        runs = [{"stage": "choices", "started": "2026-12-16T01:00:00Z", "counters": c, "errors": []}]
        says = returns.measure(self.folder(**{"pipeline_state/runs.json": runs}), "2026-12-16")["stages"]["choices"]
        self.assertEqual(says["weak"], True)
        self.assertIn("of 9 choices a mentor can put before a person", says["says"])
        self.assertIn("no moment was looked at for whether it shows the thing chosen", says["says"])
        # a library with no index: nothing is written and it is said
        empty = self.folder(**{"pipeline_state/runs.json": []})
        rec = C.run(empty)
        self.assertEqual((rec["errors"], os.path.exists(os.path.join(empty, "public", "catalog", "choices.json")), rec["notes"]), ([], False, ["the index of the library is not written yet: no choice to gather"]))


if __name__ == "__main__":
    unittest.main()
