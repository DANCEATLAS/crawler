"""The order of teaching is counted from a dance's own teachers, and says no more than they do (2 January 2027, G8)."""
import unittest

from . import order


def study(slug, vid, channel, *names):
    return (slug, vid, channel, {"steps_taught": [{"name": n} for n in names]})


class Order(unittest.TestCase):
    def test_an_order_is_held_when_two_teachers_teach_it_so_and_none_the_other_way(self):
        obj = order.compute([study("x", "a", "One", "Basic Step", "Right Turn", "Cross Body Lead"),
                             study("x", "b", "Two", "Side basic", "Right turns", "Cross-body lead", "Dip")], {"x": "X"})
        d = obj["dances"]["x"]
        self.assertEqual(d["says"], order.HELD)
        self.assertEqual(d["two_teachers_begin_with"].lower().split()[-1] in ("step", "basic"), True)
        self.assertEqual([s["matched_by"] for s in d["the_steps_in_the_order_held"]], ["basic", "right turn", "body cross lead"])
        self.assertEqual(d["pairs_held"], 3)
        self.assertEqual(obj["counts"]["with_an_order_two_teachers_hold"], 1)

    def test_one_teacher_with_two_lessons_holds_nothing(self):
        obj = order.compute([study("x", "a", "One", "Basic", "Turn"), study("x", "b", "one ", "Basic", "Turn")], {})
        self.assertNotIn("x", obj["dances"])
        self.assertEqual(obj["counts"]["of_them_with_one_teacher"], 1)

    def test_lessons_that_go_both_ways_are_not_an_order(self):
        obj = order.compute([study("x", "a", "One", "Gypsy", "Swing"), study("x", "b", "Two", "Swing", "Gypsy")], {})
        d = obj["dances"]["x"]
        self.assertEqual(d["says"], order.BOTH_WAYS)
        self.assertEqual(d["pairs_taught_both_ways"], 1)
        self.assertNotIn("pairs_held", d)

    def test_a_pair_one_lesson_contradicts_is_not_held(self):
        obj = order.compute([study("x", "a", "One", "Shuffle", "Flap"), study("x", "b", "Two", "Shuffle", "Flap"), study("x", "c", "Three", "Flap", "Shuffle")], {})
        d = obj["dances"]["x"]
        self.assertEqual(d["says"], order.FIRST)                      # two of the three begin with the shuffle: that is said, and no order
        self.assertEqual((d.get("pairs_held"), d["pairs_taught_both_ways"]), (None, 1))

    def test_a_shared_first_step_alone_is_said_as_that_and_no_more(self):
        obj = order.compute([study("cabbage-patch", "a", "One", "Cabbage Patch", "Arms"), study("cabbage-patch", "b", "Two", "The cabbage patch", "Footwork")], {"cabbage-patch": "Cabbage Patch"})
        d = obj["dances"]["cabbage-patch"]
        self.assertEqual(d["says"], order.FIRST)
        self.assertNotIn("pairs_held", d)

    def test_teachers_who_name_no_step_alike_give_no_order_and_the_reason_is_written(self):
        obj = order.compute([study("x", "a", "One", "Marcha con cadera", "Paso en V"), study("x", "b", "Two", "Hip march", "V step")], {})
        d = obj["dances"]["x"]
        self.assertEqual((d["says"], d["because"]), (order.NOTHING, "its teachers name no step alike"))
        self.assertEqual(obj["counts"]["whose_teachers_name_no_step_alike"], 1)

    def test_a_basic_turn_is_a_turn_and_the_dances_own_name_is_not_a_step_word(self):
        known = {"basic", "turn", "salsa", "step"}
        self.assertEqual(order.key_of("Basic Turn", known), ("turn",))
        self.assertEqual(order.key_of("Salsa basic steps", known, frozenset(("salsa",))), ("basic",))
        self.assertEqual(order.key_of("Fwd & Back Basic Step", known), ("basic",))
        self.assertIsNone(order.key_of("The movement", known))

    def test_a_longer_form_is_read_only_where_the_whole_name_is_held_and_not_taught_before_it(self):
        obj = order.compute([study("x", "a", "One", "Pretzel Turn", "Pretzel turn with kick"), study("x", "b", "Two", "Pretzel Turn", "Box")], {})
        self.assertEqual(obj["dances"]["x"]["longer_forms"], [{"of": "Pretzel Turn", "is": "Pretzel turn with kick"}])
        obj = order.compute([study("x", "a", "One", "Pretzel turn with kick", "Pretzel Turn"), study("x", "b", "Two", "Pretzel Turn", "Box")], {})
        self.assertNotIn("longer_forms", obj["dances"]["x"])


if __name__ == "__main__":
    unittest.main()
