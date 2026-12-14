"""The shield (shield.py, 14 December 2026): the weakest links are the lines where nothing exists that the most of the launch
rests on; what the owner said is counted by what has become of it; a message that nothing carries is said; what only he can
decide is kept by age; a state that names nothing that shows it is counted; the library's lean and the whole scene are read."""
import json
import os
import unittest

from . import checklist as C
from . import checklist_work as W
from . import shield as S
from .test_checklist import Base, ROOT, line, source

ITEMS = [line("L0", "L", "kept", "the product"), line("L0.1", "L0", "partial", **{"with": ["T1"]}), line("L1", "L", "nothing", "the gate"),
         line("L1.1", "L1", "nothing", **{"with": ["B1", "T1"]}), line("L1.2", "L1", "nothing", **{"with": ["B2"]}),
         line("T1", "T", "partial", **{"with": ["B3"]}), line("T2", "T", "partial", shown_by="a file that shows it"),
         line("B1", "B", "nothing"), line("B1.1", "B1", "nothing"), line("B2", "B", "unknown"), line("B3", "B", "nothing")]


class Shield(Base):
    def shield(self, root=None, day="2026-12-13", **more):
        lines, faults, pic, detail = self.read(source(ITEMS, **more), root, day)
        return lines, pic["shield"], detail["shield"]

    def test_the_weakest_link_is_the_line_where_nothing_exists_that_the_most_of_the_launch_rests_on(self):
        lines, numbers, sh = self.shield()
        first = sh["weakest_links"]["first"]
        self.assertEqual([x["id"] for x in first], ["B3", "B2", "B1"])                                   # B3 is needed by T1, which two parts of the launch need: found through one line between
        self.assertEqual((first[0]["which"], first[2]["which"], first[2]["lines_under_it"]), (["L0.1", "L1.1"], ["L1.1"], 1))                      # of B2 and B1, which carry the same, the one nobody examined comes first
        self.assertEqual(numbers["weakest_links"], 3)                                                    # B1.1 stands under B1, which is itself named: it is not named again

    def test_the_lists_own_nightly_work_goes_to_the_weakest_links_first(self):
        lines, _, sh = self.shield()
        links = [x["id"] for x in sh["weakest_links"]["first"]]
        plain = W.to_visit(lines, {"visited": {}}, "2026-12-13", 99)
        first = W.to_visit(lines, {"visited": {}}, "2026-12-13", 99, links)
        self.assertEqual((first[:3], sorted(first) == sorted(plain), plain[:3] != first[:3]), (["B3", "B2", "B1"], True, True))
        self.assertEqual(W.to_visit(lines, {"visited": {"B3": "2026-12-12"}}, "2026-12-13", 99, links)[-1], "B3")       # a line already visited still goes to the back

    def test_what_he_said_is_counted_by_what_has_become_of_it(self):
        said = [{"id": "W1", "on": "2026-12-10", "says": "teach", "lines": ["T1"]}, {"id": "W2", "on": "2026-12-01", "says": "a body", "lines": ["B1"]},
                {"id": "W3", "on": "2026-12-02", "says": "the product", "lines": ["L0"]}, {"id": "W4", "on": "2026-11-20", "says": "an older thing", "lines": ["B2", "B3"]}]
        _, numbers, sh = self.shield(the_owner_said=said)
        got = sh["what_he_said"]
        self.assertEqual((got["every_line_at_nothing"], got["something_exists_in_part"], got["all_of_it_works"]), (2, 1, 1))
        self.assertEqual(([x["id"] for x in got["at_nothing"]], numbers["oldest_said_at_nothing_days"]), (["W4", "W2"], 23))        # the oldest first

    def test_a_message_that_nothing_carries_is_said(self):
        said = [{"id": "W1", "on": "2026-12-10", "says": "teach", "lines": ["T1"]}, {"id": "W2", "on": "2026-11-02", "says": "a body", "lines": ["B1"]},
                {"id": "W3", "on": "2026-12-02", "says": "named by no message", "lines": ["L0"]}, {"id": "W0", "on": "2026-10-01", "says": "from a document older than the chat", "lines": ["L0"]}]
        chat = [{"n": 1, "on": "2026-12-10", "kind": "says", "gist": "teach", "carried_by": ["W1"], "compared_on": "2026-12-13"}, {"n": 2, "on": "2026-12-11", "kind": "says", "gist": "something new"},
                {"n": 3, "on": "2026-12-11", "kind": "step", "gist": "the browser is open"}, {"n": 4, "on": "2026-12-12", "kind": "says", "gist": "x", "carried_by": ["W9"], "compared_on": "2026-12-13"},
                {"n": 5, "on": "2026-11-01", "kind": "says", "gist": "a body", "carried_by": ["W2"], "compared_on": "2026-11-01"}, {"n": 6, "on": "2026-11-01", "kind": "document", "gist": "a paper", "carried_by": ["W2"]}]
        _, numbers, sh = self.shield(the_owner_said=said, the_chat=chat)
        got = sh["the_chat"]
        self.assertEqual((got["messages"], got["with_words"], got["steps_of_work_only"], got["documents_he_passed_on"]), (6, 4, 1, 1))
        self.assertEqual((got["carried_by_no_entry"], got["carried_by_an_entry_that_is_gone"], got["entries_said_in_the_chat_that_no_message_names"], got["compared_more_than_30_days_ago"]), ([2], ["W9"], ["W3"], [5]))
        self.assertEqual((numbers["messages_carried_by_no_entry"], numbers["messages_compared_long_ago"]), (1, 1))

    def test_what_only_he_can_decide_is_kept_by_age(self):
        asked = [{"id": "Q1", "on": "2026-12-10", "asks": "may it?", "put_to_him": "2026-12-10", "answered": None}, {"id": "Q2", "on": "2026-12-01", "asks": "how many?", "put_to_him": None, "answered": None},
                 {"id": "Q3", "on": "2026-11-01", "asks": "which?", "put_to_him": "2026-11-01", "answered": "the first"}]
        _, numbers, sh = self.shield(asked_of_the_owner=asked)
        got = sh["asked_of_the_owner"]
        self.assertEqual((got["open"], got["put_to_him_and_waiting"], got["never_put_to_him"], got["answered"], got["oldest_days"], [q["id"] for q in got["waiting"]]), (2, 1, 1, 1, 12, ["Q2", "Q1"]))

    def test_a_state_that_names_nothing_that_shows_it_is_counted(self):
        _, numbers, sh = self.shield()
        self.assertEqual(sh["on_the_word_of_a_session"]["which"], ["L0", "L0.1", "T1"])                  # T2 names what shows it
        self.assertEqual(sh["the_level_desired"], {"parts_and_conditions": 3, "with_a_written_measure": 0, "with_none": ["L0.1", "L1.1", "L1.2"]})
        items = [dict(i, good_enough="he said when") if i["id"] == "L1.1" else i for i in ITEMS]
        lines, faults, pic, detail = self.read(source(items))
        self.assertEqual((detail["shield"]["the_level_desired"]["with_none"], pic["shield"]["launch_lines_with_no_measure_of_good_enough"]), (["L0.1", "L1.2"], 2))

    def test_where_the_library_leans_and_whether_any_dance_answers_the_whole_scene(self):
        index = {"dances": {"a": {"country_code": "NG", "state": "active_ready"}, "b": {"country_code": "NG", "state": "building"}, "c": {"countries": ["US"], "state": "active_ready"},
                            "d": {"country_code": "IN", "state": "teaching_withheld"}, "e": {"state": "listed"}}}
        drill = {"lines": [{"id": "a", "state": "counted"}, {"id": "b", "state": "counted"}, {"id": "c", "state": "not made yet"}], "dances": {"x": [], "y": ["a"], "z": ["a", "b"]}}
        root = self.folder(**{"public/catalog/index.json": index, "public/catalog/experience.json": drill})
        _, numbers, sh = self.shield(root)
        rows = {r["part"]: (r["listed"], r["may_be_taught"], r["ready"], r["share_ready"]) for r in sh["the_library"]["by_part_of_the_world"]}
        self.assertEqual(rows, {"Africa": (2, 2, 1, 0.5), "Asia": (1, 0, 0, 0.0), "North America (the United States and Canada)": (1, 1, 1, 1.0), S.NO_COUNTRY: (1, 1, 0, 0.0)})
        self.assertEqual((sh["the_library"]["ready"], sh["the_library"]["may_be_taught"]), (2, 4))
        self.assertEqual(sh["the_scene"], {"dances_on_the_starting_line_in_the_drill": 3, "answer_every_line_the_drill_counts": 1, "lines_the_drill_counts": 2, "lines_nothing_makes_yet": 1,
                                           "the_best_dance_lacks": 0, "the_middle_dance_lacks": 1})
        self.assertEqual(numbers["dances_that_answer_the_whole_scene"], 1)

    def test_a_long_lead_item_that_has_not_begun_says_so_and_a_tie_with_two_living_ends_can_be_judged(self):
        ledger = "# L\n\n## What takes months: the list\n1. **The knowledge. Running.** x\n2. **Movement as data. Not known.** y\n\n## Where things are\n"
        items = ITEMS + [dict(line("L6", "L", "partial"), **{"with": ["T1", "T2"]}), {"id": "L.months.1", "parent": "L6", "bound": {"kind": "ledger", "ref": "months 1"}, "added": "2026-12-13"},
                         {"id": "L.months.2", "parent": "L6", "bound": {"kind": "ledger", "ref": "months 2"}, "added": "2026-12-13"}]
        lines, faults, pic, detail = self.read(source(items), self.folder(**{"LEDGER.md": ledger}))
        sh = detail["shield"]
        self.assertEqual((sh["takes_months"]["items"], [x["id"] for x in sh["takes_months"]["not_begun_by_their_own_words"]]), (2, ["L.months.2"]))
        self.assertEqual((sh["ties_to_judge_first"]["can_be_judged_today"], sh["ties_to_judge_first"]["first"][0]["between"]), (3, ["L0.1", "T1"]))      # the tie the launch itself rests on comes first

    def test_the_night_writes_the_shield_on_the_page_and_in_the_file_for_agents(self):
        root = self.folder(**{"pipeline_state/checklist.json": source(ITEMS, the_owner_said=[{"id": "W1", "on": "2026-12-01", "says": "a body", "lines": ["B1"]}])})
        rec = C.run(root)
        with open(os.path.join(root, "public", "catalog", "checklist.json"), encoding="utf-8") as fh:
            out = json.load(fh)
        with open(os.path.join(root, "CHECKLIST.md"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertEqual((rec["errors"], rec["counters"]["shield_weakest_links"], rec["counters"]["shield_said_and_every_line_at_nothing"]), ([], 3, 1))
        self.assertEqual([x["id"] for x in out["shield"]["weakest_links"]["first"]], ["B3", "B2", "B1"])
        self.assertLess(page.index("## The shield: where the work leans"), page.index("## The picture on"))
        for part in ("### The weakest links", "### What he said, by what has become of it", "### Where the night goes", "### States on the word of a session", "**W1** a body"):
            self.assertIn(part, page)
        self.assertTrue(any("weakest links: B3" in n for n in rec["notes"]))


class TheRealShield(Base):
    """The list this repository keeps: every message of the owner is indexed and carried, and a new state names what shows it."""

    def setUp(self):
        path = os.path.join(ROOT, *C.SOURCE)
        if not os.path.exists(path):
            self.skipTest("no checklist is kept here")
        with open(path, encoding="utf-8") as fh:
            self.doc = json.load(fh)
        self.lines, self.faults, self.pic, self.detail = self.read(self.doc, ROOT)
        self.items = {i["id"]: i for i in self.doc["items"]}

    def test_every_message_of_the_owner_is_indexed_and_what_he_said_in_it_is_carried(self):
        chat, said = self.doc.get("the_chat") or [], {w["id"] for w in self.doc["the_owner_said"]}
        self.assertGreaterEqual(len(chat), 59)
        self.assertEqual(len({m["n"] for m in chat}), len(chat))
        for m in chat:
            self.assertIn(m.get("kind"), ("says", "step", "document"), m.get("n"))
            self.assertTrue(m.get("on") and m.get("gist"), m.get("n"))
            self.assertNotIn("@", m["gist"])                                                             # no address of his is written in a public file
            self.assertTrue(set(m.get("carried_by") or []) <= said, "message %s is carried by an entry that is gone" % m.get("n"))
            if m["kind"] != "step":
                self.assertTrue(m.get("carried_by"), "message %s of the owner is carried by no entry of the_owner_said: write what he said there, and its lines" % m.get("n"))
                self.assertTrue(m.get("compared_on"), m.get("n"))
        self.assertEqual(self.detail["shield"]["the_chat"]["carried_by_no_entry"], [])

    def test_a_new_line_said_to_work_names_what_shows_it(self):
        word = set(self.detail["shield"]["on_the_word_of_a_session"]["which"])
        new = sorted(i for i in word if (self.items[i].get("added") or "") >= "2026-12-14")
        self.assertEqual(new, [], "added since 14 December, said to work or to work in part, and naming nothing that shows it (shown_by): %s" % ", ".join(new))

    def test_the_leanings_are_lines_and_each_is_tied_to_what_it_bends(self):
        leans = [i for i in self.doc["items"] if i.get("parent") == "X15" and "bound" not in i]
        self.assertGreaterEqual(len(leans), 15)
        self.assertEqual([i["id"] for i in leans if not i.get("with") or not i.get("not_understood")], [])
        self.assertGreaterEqual(len(self.doc["how_to_use"]), 11)

    def test_what_only_he_can_decide_is_written_whole(self):
        for q in self.doc.get("asked_of_the_owner") or []:
            self.assertTrue(q.get("id") and q.get("on") and q.get("asks") and "put_to_him" in q and "answered" in q, q.get("id"))
            self.assertTrue(all(l in self.lines for l in q.get("lines") or []), q.get("id"))
        self.assertGreaterEqual(len(self.doc.get("asked_of_the_owner") or []), 2)


if __name__ == "__main__":
    unittest.main()
