"""The map of every place where knowledge about dances lives (19 December 2026): kept by hand, refused when it contradicts
itself, counted into the road from crumbs to the agent, and its open places asked whether they answer the night."""
import os
import unittest
from unittest.mock import patch

from . import places as P
from .common import HttpError, jload
from .run import DAILY
from .test_foundation import TemporaryProject

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def open_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def place(i, state, takes="nothing", **more):
    return dict({"id": i, "name": "Place " + i, "holds": "something", "state": state, "takes": takes, "checked": "not checked: written from general knowledge"}, **more)


def hand(*places_):
    return {"contract": "da_places_hand_v1", "what_this_is": "a map", "states": {}, "takes": {}, "the_walls": [{"n": 1, "wall": "A wall.", "whose": "the owner's"}],
            "agents_given_the_door": [], "kinds": [{"id": "E", "kind": "Encyclopedias", "what_they_know": "what a dance is", "places": list(places_)}]}


class TheMapKeptByHand(unittest.TestCase):
    def test_the_map_in_the_repository_is_whole(self):
        doc = jload(os.path.join(HERE, P.HAND))
        self.assertEqual(P.problems(doc, DAILY), [])
        all_ = P.places(doc)
        # fifteen kinds of place, and people and other minds among them: the map is of where knowledge lives, not of what a machine can fetch
        self.assertEqual([k["id"] for k in doc["kinds"]], ["E", "H", "S", "B", "N", "M", "F", "L", "T", "D", "U", "V", "G", "P", "A"])
        self.assertGreaterEqual(len(all_), 70)
        self.assertEqual(sum(1 for p in all_ if p["state"] in P.STATES), len(all_))
        # what is not read outnumbers what is: the map says so, and most of it says it was never checked
        read = [p for p in all_ if p["state"] == "read"]
        self.assertLess(len(read), len(all_) / 2)
        self.assertTrue(all(p["by"] and p["takes"] != "nothing" for p in read))
        self.assertGreater(sum(1 for p in all_ if p["checked"].startswith("not checked")), len(all_) / 2)
        # an address to ask is given only for a place that is open and unread, and it carries no key
        for p in all_:
            if p.get("probe"):
                self.assertEqual(p["state"], "open")
                self.assertFalse(any(w in p["probe"]["address"].lower() for w in ("key=", "token=", "api_key", "apikey")))
        # the walls are written, each with whose it is to move; no agent was ever given the door
        self.assertEqual(len(doc["the_walls"]), 9)
        self.assertTrue(all(w["wall"] and w["whose"] for w in doc["the_walls"]))
        self.assertEqual(doc["agents_given_the_door"], [])

    def test_a_map_that_contradicts_itself_is_refused(self):
        bad = hand(place("E1", "read", "facts"),                                   # read by nobody
                   place("E2", "read", "nothing", by=["research"]),                # read, and nothing taken
                   place("E3", "read", "facts", by=["a_stage_that_is_gone"]),
                   place("E4", "closed"),                                          # closed, and not why
                   place("E5", "his"),                                             # waits for the owner, and not for what
                   place("E6", "open", "facts"),                                   # not read, and something taken
                   place("E7", "maybe"), place("E7", "unknown"),
                   place("E8", "open", probe={"address": "http://plain.example", "expect": "x"}))
        said = " | ".join(P.problems(bad, DAILY))
        for words in ("E1 is said to be read, and no stage is named", "E2 is said to be read, and nothing is said to be taken", "'a_stage_that_is_gone', which is no stage of the night",
                      "E4 is closed and the map does not say why", "E5 waits for the owner and the map does not say for which step", "E6 is not read, and something is said to be taken",
                      "E7 has a state the map does not know", "E7 is written twice", "E8 has an address to ask that is not whole"):
            self.assertIn(words, said)
        good = hand(place("E1", "read", "facts", by=["research"]), place("E2", "read", "checks", by=["crawl"]), place("E3", "closed", why="money"), place("E4", "his", whose="a free key"), place("E5", "unknown"))
        self.assertEqual(P.problems(good, DAILY), [])


class TheRoad(TemporaryProject):
    def lay(self):
        self.save(P.HAND, hand(place("E1", "read", "facts", by=["research"]), place("E2", "read", "checks", by=["witness"]), place("E3", "read", "looks", by=["pictures"]),
                               place("E4", "open", probe={"address": "https://one.example/q", "expect": '"results"'}), place("E5", "open", probe={"address": "https://two.example/q", "expect": '"items"'}),
                               place("E6", "open"), place("E7", "his", whose="a free key"), place("E8", "closed", why="money"), place("E9", "unknown")))
        self.save("public/catalog/dossier.json", {"counts": {"dances": 10, "dances_known_by_words_alone": 6, "subjects_of_a_dance_two_kinds_or_more_speak_of": 20, "of_those_nothing_compares": 19,
                                                             "statements_in_words": 90, "statements_in_words_held": 1}})
        self.save("public/catalog/b/kolo.json", {"slug": "kolo", "held": {}})
        self.save("public/catalog/b/hora.json", {"slug": "hora", "grades": {"subjects": {"formation": {"grade": "held"}}, "counts": {"held": 1, "one": 3}}})
        self.save("public/catalog/b/polka.json", {"slug": "polka", "grades": {"subjects": {"formation": {"grade": "one"}}, "counts": {"held": 0, "one": 4}}})

    def test_the_road_is_counted_in_four_links_from_the_machines_own_files(self):
        self.lay()
        rec = P.run(asking=False)
        self.assertEqual(rec["errors"], [])
        out = jload(P.OUT)
        r = out["the_road"]
        self.assertEqual((r["the_places"]["on_the_map"], r["the_places"]["read"], r["the_places"]["open"], r["the_places"]["his"], r["the_places"]["closed"], r["the_places"]["unknown"]), (9, 3, 3, 1, 1, 1))
        self.assertEqual((r["the_taking"]["what_they_say_is_taken"], r["the_taking"]["only_checked_against_a_profile"], r["the_taking"]["only_looked_at_or_measured"]), (1, 1, 1))
        self.assertEqual((r["the_one_body"]["published_dances"], r["the_one_body"]["known_in_one_way_only_by_words"], r["the_one_body"]["of_those_nothing_compares"], r["the_one_body"]["of_them_held_by_a_second_kind_of_source"]), (10, 6, 19, 1))
        # a small file for an agent is not a graded file, and a file is not an agent that tried it
        self.assertEqual((r["to_the_agent"]["dances_with_a_small_ready_file"], r["to_the_agent"]["of_them_with_a_grade_on_what_they_state"], r["to_the_agent"]["agents_ever_given_the_door"]), (3, 2, 0))
        # a file that says 'one kind of source' of everything carries grades, and nothing in it is held by a second kind
        self.assertEqual(r["to_the_agent"]["of_them_in_which_a_second_kind_of_source_holds_something"], 1)
        self.assertIn("3 dances have a small ready file for an agent; 2 of those files say, subject by subject, what stands behind what they state, and in 1 a second kind of source holds something", out["the_road_in_words"][3])
        words = out["the_road_in_words"]
        self.assertEqual([w.split(":")[0] for w in words], ["The places", "The taking", "The one body", "To the agent"])
        self.assertIn("The night reads 3. 3 are free to read and are not read; 1 wait for a step of the owner's; 1 are closed; 1 were never asked.", words[0])
        self.assertIn("0 agents were ever given the door", words[3])
        # the public file names every place and gives no address that is asked: those are the night's own
        listed = [p for k in out["kinds"] for p in k["places"]]
        self.assertEqual((len(listed), any("probe" in p for p in listed), out["what_is_wrong_with_the_map"]), (9, False, []))
        self.assertEqual((rec["counters"]["places_on_the_map"], rec["counters"]["places_read"], rec["counters"]["agents_ever_given_the_door"], rec["counters"].get("open_places_asked")), (9, 3, 0, None))
        self.assertEqual(P.run(asking=False)["counters"]["file_rewritten"], 0)

    def test_an_open_place_with_an_address_is_asked_once_and_what_came_back_is_written_without_its_answer(self):
        self.lay()
        asked = []

        def answer(url, timeout=0, retries=0):
            asked.append((url, retries))
            if "one.example" in url:
                return 200, '{"results": [{"title": "a private thing the place said"}]}', {}
            raise HttpError(429, "slow down, key 12345", url)
        with patch.object(P, "http", answer):
            rec = P.run()
        self.assertEqual((sorted(u for u, _ in asked), {r for _, r in asked}), (["https://one.example/q", "https://two.example/q"], {0}))      # one question each, no second try
        kept = jload(P.ASKED)
        self.assertEqual((kept["E4"]["answers"], kept["E4"]["how"], bool(kept["E4"]["first_answered"])), (True, "answered", True))
        self.assertEqual((kept["E5"]["answers"], kept["E5"]["how"], kept["E5"]["first_answered"]), (False, "HTTP 429", None))                       # the code, and nothing of what the place said
        written = "".join(open_text(path) for path in (P.ASKED, P.OUT))
        self.assertFalse("private thing" in written or "12345" in written)
        self.assertEqual((rec["counters"]["open_places_asked"], rec["counters"]["open_places_that_answered"], rec["counters"]["open_places_that_did_not_answer"]), (2, 1, 1))
        r = jload(P.OUT)["the_road"]["the_places"]
        self.assertEqual((r["open_places_with_an_address_to_ask"], r["of_them_answered_the_night_when_last_asked"]), (2, 1))
        # a place that answers is a door that opens, not a place that is read
        self.assertEqual(jload(P.OUT)["the_road"]["the_places"]["read"], 3)
        # an answer without what was expected is not an answer
        with patch.object(P, "http", lambda url, timeout=0, retries=0: (200, "<html>come back later</html>", {})):
            P.run()
        self.assertEqual((jload(P.ASKED)["E4"]["answers"], jload(P.ASKED)["E4"]["how"], bool(jload(P.ASKED)["E4"]["first_answered"])), (False, "answered without what was expected", True))

    def test_a_map_with_a_fault_is_counted_and_the_fault_is_an_error_of_the_night(self):
        self.save(P.HAND, hand(place("E1", "read", "facts")))
        rec = P.run(asking=False)
        self.assertEqual(len(rec["errors"]), 1)
        self.assertIn("no stage is named", rec["errors"][0])
        self.assertEqual(jload(P.OUT)["what_is_wrong_with_the_map"], ["E1 is said to be read, and no stage is named that reads it"])


if __name__ == "__main__":
    unittest.main()
