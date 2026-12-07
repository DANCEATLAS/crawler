"""The words of movement that teachers of different dances share: found by rule in the lesson studies, with stand-in studies."""
import unittest

from . import experience, moves


def study(slug, vid, channel, steps, cues=(), mistakes=(), pictures=(), care=()):
    return (slug, vid, channel, {"steps_taught": [{"name": n, "counts": c} for n, c in steps], "cues": list(cues), "common_mistakes": list(mistakes), "metaphors": list(pictures), "safety": list(care)})


DANCES = ["salsa", "bachata", "waltz", "polka", "jive", "kolo"]
STUDIES = [study(d, "vid-" + d, "Teacher " + d, [("Right Turn", "1-2-3"), ("Basic Step", "1-2"), ("Heel Tap" if i < 5 else "Hop", "null"), ("Side Step", "5-6")],
                 cues=["Now turn", "Spot the wall when turning"] if i < 2 else ["Now turn"], mistakes=["Leaning back during turns"] if d == "waltz" else [],
                 pictures=["Turn like a door on its hinge"] if d == "polka" else [], care=["Do not turn on a locked knee"] if d == "jive" else [])
           for i, d in enumerate(DANCES)]
STUDIES.append(study("salsa", "vid-salsa-2", "The best teacher", [("Cross Body Lead with Turns", "1-2-3, 5-6-7"), ("Sidestep variation", "")], cues=["now TURN"]))
NAMES = {d: d.title() for d in DANCES}


class Moves(unittest.TestCase):
    def setUp(self):
        self.got = moves.compute(STUDIES, NAMES, ready={"waltz"}, rank={"The best teacher": 0, "Teacher waltz": 1})

    def test_a_word_teachers_of_five_dances_use_is_shared_and_words_of_the_language_are_left_out_in_the_open(self):
        w = self.got["words"]
        self.assertEqual(sorted(w), ["heel", "right", "side", "tap", "turn"])                       # "hop" is one dance's word; "sidestep" is another word
        self.assertEqual(self.got["left_out"], ["basic", "step"])
        self.assertEqual((w["turn"]["dances"], w["heel"]["dances"]), (6, 5))
        c = self.got["counts"]
        self.assertEqual((c["lessons"], c["dances_with_a_studied_lesson"], c["steps_named"], c["words_shared_by_five_dances"]), (7, 6, 26, 5))

    def test_the_steps_of_a_word_come_one_a_dance_with_the_best_ranked_teacher_first(self):
        steps = self.got["words"]["turn"]["steps"]
        self.assertEqual([(s["dance"], s["step"], s["counts"], s["lesson"]) for s in steps[:3]],
                         [("salsa", "Cross Body Lead with Turns", "1-2-3, 5-6-7", "vid-salsa-2"), ("waltz", "Right Turn", "1-2-3", "vid-waltz"), ("bachata", "Right Turn", "1-2-3", "vid-bachata")])
        self.assertEqual(len(steps), 6)                                                              # "turns" is turn; one step for each dance
        self.assertIsNone(self.got["words"]["heel"]["steps"][0]["counts"])                           # a count written as "null" is no count

    def test_what_teachers_say_with_the_word_and_what_goes_wrong_with_it(self):
        t = self.got["words"]["turn"]
        self.assertEqual([(x["text"], x["dances"], x["lesson"]) for x in t["teachers_say"]], [("Now turn", 6, "vid-salsa-2"), ("Spot the wall when turning", 2, "vid-bachata")])
        self.assertEqual([(x["text"], x["from"]) for x in t["goes_wrong"]], [("Leaning back during turns", "waltz")])
        self.assertEqual(([x["text"] for x in t["pictures"]], [x["text"] for x in t["care"]]), (["Turn like a door on its hinge"], ["Do not turn on a locked knee"]))
        self.assertEqual(self.got["words"]["heel"]["teachers_say"], [])

    def test_a_dance_knows_its_words_and_whose_teachers_use_the_same(self):
        d = self.got["dances"]
        self.assertEqual(d["salsa"]["words"], ["heel", "right", "side", "tap", "turn"])
        self.assertEqual(d["kolo"]["words"], ["right", "side", "turn"])
        self.assertEqual((d["kolo"]["same_words_as"][0]["words"], d["salsa"]["same_words_as"][0]["ready"] in (True, False)), (["right", "side", "turn"], True))
        self.assertEqual(self.got["counts"]["dances_with_three_shared_words"], 6)

    def test_a_longer_form_belongs_to_its_word_only_when_the_word_is_in_use(self):
        known = {"turn", "step", "slide", "touch", "clap", "swing"}
        self.assertEqual([moves.base(w, known) for w in ("turning", "turned", "turns", "stepping", "sliding", "touches", "clapping", "swing", "cross", "running")],
                         ["turn", "turn", "turn", "step", "slide", "touch", "clap", "swing", "cross", "running"])

    def test_the_drill_counts_a_dance_that_holds_three_shared_words(self):
        full = {"slug": "kolo", "hear": [], "core": {}, "show": [], "teach": {}, "watch": {"lessons": []}, "care": {}, "next": {"near": []}}
        have = lambda mv: {l["id"]: l["have"] for l in experience.drill({"kolo": full}, {}, {}, {}, None, None, mv)[0]}["shares_words_of_movement"]
        self.assertEqual((have(self.got["dances"]), have({"kolo": {"words": ["turn", "side"]}}), have(None)), (1, 0, 0))


if __name__ == "__main__":
    unittest.main()
