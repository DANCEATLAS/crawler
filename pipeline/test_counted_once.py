"""A dance is counted once (22 December 2026): offline tests of the rule that tells that two entries of the list are one
dance (pipeline/audit.py, twins) and of what the open door says with it (pipeline/door.py)."""
import datetime as dt
import json
import tempfile
import unittest

from . import audit, door
from .test_door import STYLES, library, read

DAY = dt.date(2026, 12, 22)


def entry(name, item=None, page=None):
    return {"name": name, "wikidata_qid": item, "wikipedia_url": page}


class TwoEntriesOneDance(unittest.TestCase):
    def test_one_item_and_like_names(self):
        t = audit.twins({"bachata": entry("Bachata", "Q1"), "bachata-dance": entry("Bachata (dance)", "Q1"), "salsa": entry("Salsa", "Q2")})
        self.assertEqual(t["bachata"], t["bachata-dance"])
        self.assertNotIn("salsa", t)

    def test_one_item_and_unlike_names_are_not_joined(self):
        self.assertEqual(audit.twins({"vannam": entry("Vannam", "Q5"), "dance-in-sri-lanka": entry("Dance in Sri Lanka", "Q5")}), {})

    def test_one_article_needs_names_more_alike_than_one_item_does(self):
        page = "https://en.wikipedia.org/wiki/Hula"
        self.assertEqual(audit.twins({"hula": entry("Hula", page=page), "hula-kahiko": entry("Hula kahiko", page=page)}), {})
        t = audit.twins({"jig": entry("Jig", page=page + "/"), "jig-ireland": entry("Jigs", page=page.upper())})
        self.assertEqual(t["jig"], t["jig-ireland"])

    def test_one_name(self):
        t = audit.twins({"tanoura": entry("Tanoura", "Q1"), "tanoura-egypt": entry("tanoura", "Q2"), "other": entry("Other")})
        self.assertEqual(sorted(t), ["tanoura", "tanoura-egypt"])
        self.assertEqual(audit.twins({"a": entry(""), "b": entry(None)}), {})        # no name is not a name

    def test_three_entries_are_one_group(self):
        t = audit.twins({"a": entry("Mbende Jerusarema", "Q1"), "b": entry("Mbende Jerusarema dance", "Q1"), "c": entry("Mbende Jerusarema", "Q9")})
        self.assertEqual(len(set(t.values())), 1)
        self.assertEqual(len(t), 3)


class TheEntryToReadInstead(unittest.TestCase):
    STYLES = {"cumbia": entry("Cumbia", "Q1"), "cumbia-colombia": entry("Cumbia", "Q1"), "jig": entry("Jig", "Q2"), "jig-ireland": entry("Jig", "Q2"), "solo": entry("Solo", "Q3")}

    def test_the_entry_furthest_along_is_kept(self):
        ready = {"cumbia": {"state": "building"}, "cumbia-colombia": {"state": "active_ready"}, "jig": {"state": "building"}, "jig-ireland": {"state": "building"}}
        again = door.counted_once(self.STYLES, ready, {"jig-ireland": [1, 2], "jig": [1]})
        self.assertEqual(again, {"cumbia": "cumbia-colombia", "jig": "jig-ireland"})

    def test_then_the_shorter_slug(self):
        self.assertEqual(door.counted_once(self.STYLES, {}, {}), {"cumbia-colombia": "cumbia", "jig-ireland": "jig"})

    def test_a_state_nobody_named_does_not_stop_the_count(self):
        self.assertEqual(door.counted_once(self.STYLES, {"cumbia": {"state": "a new state"}}, {})["cumbia"], "cumbia-colombia")


class TheDoorCountsADanceOnce(unittest.TestCase):
    def test_the_list_says_which_entries_are_one_dance(self):
        with tempfile.TemporaryDirectory() as root:
            styles = json.loads(json.dumps(STYLES))
            styles["salsa"]["wikidata_qid"] = "Q208239"
            styles["salsa-dance"] = dict(json.loads(json.dumps(STYLES["salsa"])), slug="salsa-dance", name="Salsa (dance)", wikidata_qid="Q208239")
            library(root, styles)
            out = door.run(root, DAY)
            idx = read(root, "index.json")
            self.assertEqual(idx["count"], 4)
            self.assertEqual((idx["counted_once"]["dances"], idx["counted_once"]["entries_that_repeat_a_dance"]), (3, 1))
            self.assertEqual(idx["counted_once"]["states"], {"building": 1, "listed": 1, "story_ready_teaching_withheld": 1})
            self.assertEqual(idx["dances"]["salsa-dance"]["same_as"], "salsa")             # salsa is further along: it has a state and a lesson
            self.assertNotIn("same_as", idx["dances"]["salsa"])
            self.assertEqual(read(root, "d/salsa-dance.json")["same_as"], "salsa")
            self.assertNotIn("same_as", read(root, "d/salsa.json"))
            self.assertEqual((out["counters"]["dances"], out["counters"]["dances_counted_once"], out["counters"]["entries_that_repeat_a_dance"]), (4, 3, 1))
            counts = read(root, "manifest.json")["counts"]
            self.assertEqual((counts["in_the_door"], counts["dances_counted_once"], counts["active_ready_counted_once"]), (4, 3, 0))
            self.assertIn("same_as", read(root, "manifest.json")["dance_file"]["sections"])

    def test_a_list_with_no_double_says_so(self):
        with tempfile.TemporaryDirectory() as root:
            library(root)
            door.run(root, DAY)
            idx = read(root, "index.json")
            self.assertEqual((idx["counted_once"]["dances"], idx["counted_once"]["entries_that_repeat_a_dance"]), (3, 0))


if __name__ == "__main__":
    unittest.main()
