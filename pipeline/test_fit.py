"""The cut by person (fit.py, 15 December 2026): what the research holds is placed under every kind of person its own words
name; a lesson made for a kind of person, its own title saying so, stands under that kind with what was read in it; a kind is
counted by how many kinds of witness speak to it; a word that only looks like a kind of person places nothing."""
import json
import os
import unittest

from . import fit as F
from . import returns
from .test_checklist import Base

SYSTEM = {
    "adjustments": [{"tag": "body_adaptation", "comments": 47, "learners_say": ["age-related challenges like being in 50s, 60s, or 70s", "returning after injuries or long breaks"],
                     "teachers_offer": [{"difficulty": "The learner has knee pain", "adjustment": "Keep the step small and stay off the jump", "teacher": "A", "dance": "Salsa", "url": "u1"}]}],
    "struggles": [{"tag": "other", "theme": "nervous about being watched at a school dance", "count": 22}, {"tag": "other", "theme": "finding the one in the music", "count": 21}],
    "adaptations": [{"kind": "easier", "difficulty": "Heavy landings from the hop", "adjustment": "Stay on the flat foot", "teacher": "B", "dance": "Tap", "url": "u2"},
                    {"kind": "easier", "difficulty": "No chair of the right height", "adjustment": "Sit on a couch: the dance is done seated", "teacher": "C", "dance": "Chair dance", "url": "u3"},
                    {"kind": "slower", "difficulty": "Hold an imaginary paintbrush", "adjustment": "Keep the arms relaxed", "teacher": "D", "dance": "Waltz", "url": "u4"}],
    "mentor": {"feelings": [{"feeling": "frustrated", "seen": 50, "responses": [{"response": "The teacher says she was confused by it once too", "teacher": "E", "dance": "Ballet", "url": "u5"}]}]},
    "science": [{"key": "s1", "topic": "older adults and dance", "findings": [{"finding": "Long practice improves balance in older adults."}, {"finding": "Metaphors help children learn a movement."}]}],
    "papers": [{"key": "p1", "topic": "attentional focus", "findings": [{"finding": "An external focus of attention helps a skill to be learned."}]}],
}
PERSON = {"needs": {"older_people": {"dances_held": 0, "dances_with_one_witness": 3}, "weddings": {"dances_held": 2, "dances_with_one_witness": 137}}}
CRAFT = {"by_kind": {"no_dance_background": [{"says": "A performer told to be someone is afraid; she takes apart what makes that person move.", "who": "P B", "talk": "T1", "t": "17:13"}]}}


class Cut(Base):
    def test_an_item_is_placed_under_every_kind_of_person_its_own_words_name(self):
        out = F.build(SYSTEM, PERSON, CRAFT)
        K = {c["kind"]: c for c in out["kinds"]}
        older = K["an_older_person"]
        self.assertEqual(([x["says"][:11] for x in older["learners_say"]], [x["finding"][:13] for x in older["studies_say"]], older["teachers_do"], older["stands_on"]),
                         (["age-related"], ["Long practice", "Metaphors hel"], [], "two kinds of witness or more"))       # a finding stands under the kind its study's subject names, and under the kind its own words name
        self.assertEqual(older["dances_that_answer"], {"needs": ["older_people"], "dances_held_by_two_witnesses": 0, "dances_with_one_witness": 3})
        self.assertEqual(([x["teacher"] for x in K["pain_or_injury"]["teachers_do"]], [x["teacher"] for x in K["limited_movement"]["teachers_do"]]), (["A"], ["C"]))
        self.assertEqual(([x["says"][:9] for x in K["coming_back"]["learners_say"]], [x["says"][:9] for x in K["pain_or_injury"]["learners_say"]]), (["returning"], ["returning"]))       # one item, two kinds of person
        self.assertEqual(([x["teacher"] for x in K["discouraged"]["teachers_do"]], K["discouraged"]["teachers_do"][0]["when"]), (["E"], "the learner is frustrated"))                  # a feeling is a kind by what it is, not by its words
        self.assertEqual((K["a_teenager"]["stands_on"], K["afraid_of_being_seen"]["witnesses"]["comments_behind_them"], K["a_child"]["stands_on"]), ("one kind of witness", 22, "one kind of witness"))
        self.assertEqual((K["first_time"]["the_craft_says"][0]["t"], K["a_wedding"]["stands_on"], K["a_wedding"]["dances_that_answer"]["dances_held_by_two_witnesses"]), ("17:13", "nothing", 2))

    def test_a_word_that_only_looks_like_a_kind_of_person_places_nothing(self):
        out = F.build(SYSTEM, PERSON, CRAFT)
        K = {c["kind"]: c for c in out["kinds"]}
        self.assertEqual((K["a_heavier_or_unfit_body"]["stands_on"], K["ease_of_mind"]["stands_on"], K["attention_and_memory"]["stands_on"]), ("nothing", "nothing", "nothing"))       # heavy landings; relaxed arms; a focus of attention
        self.assertEqual([t["teacher"] for t in K["pain_or_injury"]["teachers_do"]], ["A"])                 # a paintbrush is no pain
        placed = out["what_was_placed"]
        self.assertEqual((placed["what teachers do when something is hard"], placed["what learners write under lessons"]),
                         ({"items": 4, "under_a_kind_of_person": 2}, {"items": 4, "under_a_kind_of_person": 3}))
        self.assertEqual(F.kinds_of("my daughter is six and loves it"), [("what_they_can_do", "a_child")])
        self.assertEqual(F.kinds_of("the promise of spring"), [])

    def test_the_night_writes_the_cut_and_says_what_it_does_not_do(self):
        root = self.folder(**{"pedagogy/bdf_system.json": SYSTEM, "public/catalog/person.json": PERSON, "public/catalog/craft.json": CRAFT,
                              "pipeline_state/runs.json": []})
        rec = F.run(root)
        with open(os.path.join(root, "public", "catalog", "fit.json"), encoding="utf-8") as fh:
            out = json.load(fh)
        c = out["counts"]
        self.assertEqual((rec["errors"], c["kinds_of_person"], c["spoken_to_by_nothing"], c["lessons_made_for_a_kind_of_person"], len(out["kinds"]), len(out["not_done"])),
                         ([], 22, len(out["spoken_to_by_nothing"]), 0, 22, 6))
        self.assertEqual(c["spoken_to_by_two_kinds_of_witness_or_more"] + c["spoken_to_by_one_kind_of_witness"] + c["spoken_to_by_nothing"], 22)
        self.assertEqual(list(out["axes"]), ["where_they_are", "what_they_wish", "what_they_need", "what_they_can_do"])
        self.assertEqual(F.run(self.folder())["notes"], ["the mentor's research is not written yet: nothing to cut"])
        runs = [{"stage": "fit", "started": "2026-12-15T01:00:00Z", "counters": dict(c, items_of_the_research=874, items_under_a_kind_of_person=223), "errors": []}]
        got = returns.measure(self.folder(**{"pipeline_state/runs.json": runs}), "2026-12-15")["stages"]["fit"]
        self.assertEqual(got["weak"], True)
        self.assertIn("0 have a lesson made for them and 0 have one read for what is done for them", got["says"])

    def test_a_lesson_made_for_a_kind_of_person_stands_under_that_kind_with_what_was_read_in_it(self):
        topics = {"older-beginners": {"lessons": [{"youtube_id": "SEN00000001", "title": "Easy dance for seniors", "channel": "A Studio"}, {"youtube_id": "MOT00000001", "title": "Motown follow along", "channel": "A Gym"},
                                                  {"youtube_id": "SET00000001", "title": "Golden age hits for seniors", "channel": "A DJ"}]}}
        methods = {"SET00000001": {"status": "not_a_lesson"},
                   "SEN00000001": {"status": "ok", "method": {"teacher_system": "The class begins seated and stands only for the last song.",
                                                               "adaptations": [{"difficulty": "Standing for a whole song", "adjustment": "Stay seated and do the arms only"}, "not a record"],
                                                               "mentor": {"moments": [{"moment": "opening", "says": "The teacher welcomes them and says to go at their own pace."}, {"moment": "closing", "says": "The teacher thanks them."}],
                                                                          "what_stays": "They are left feeling able to move."},
                                                               "learner_voice": {"struggles": [{"theme": "balance when turning", "count": 4}], "meant": [{"theme": "the first time moving in years", "count": 9}]}}}}
        out = F.build({}, {}, {}, topics, methods, {})
        older = {c["kind"]: c for c in out["kinds"]}["an_older_person"]
        made, lesson = older["lessons_made_for_them"], older["in_their_lessons"][0]
        self.assertEqual((made["topics"], made["kept_under_the_topic"], made["whose_own_title_says_so"], made["read_for_how_they_teach"], made["read_for_what_is_done_for_them"]), (["older-beginners"], 3, 1, 1, 0))
        self.assertEqual((lesson["how_it_goes"][:16], lesson["first_words"], lesson["when_it_is_hard"], [(x["says"], x["what"]) for x in lesson["their_learners_write"]], lesson["how_they_are_left"], lesson["url"]),
                         ("The class begins", ["The teacher welcomes them and says to go at their own pace."], [{"when": "Standing for a whole song", "does": "Stay seated and do the arms only"}],
                          [("balance when turning", "struggles"), ("the first time moving in years", "meant")], "They are left feeling able to move.", "https://www.youtube.com/watch?v=SEN00000001"))
        self.assertEqual((older["spoken_to_by"], older["stands_on"], out["counts"]["kinds_with_a_lesson_made_for_them"], out["counts"]["lessons_made_for_a_kind_of_person"], out["counts"]["of_them_read_for_how_they_teach"],
                          "an_older_person" in out["no_lesson_made_for_them"], "pregnancy" in out["no_lesson_made_for_them"]),
                         (["learners themselves", "teachers"], "two kinds of witness or more", 1, 1, 1, False, True))


if __name__ == "__main__":
    unittest.main()
