"""The checklist (checklist.py): a bound line takes its state from what the machine counts, what exists and has no line is
said, a tie holds only when what made it hold is written, and what a session left undone is counted."""
import json
import re
import os
import tempfile
import unittest

from . import checklist as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAINS = [{"id": "L", "name": "The launch"}, {"id": "T", "name": "The mentor"}, {"id": "B", "name": "The body"}]


def line(id_, parent, state="nothing", text=None, **more):
    return dict({"id": id_, "parent": parent, "text": text or "the line " + id_, "state": state, "added": "2026-12-13"}, **more)


def source(items, **more):
    return dict({"what_this_is": "a test", "how_to_use": ["read it all"], "domains": DOMAINS, "items": items}, **more)


class Base(unittest.TestCase):
    def folder(self, **files):
        root = tempfile.mkdtemp()
        for rel, obj in files.items():
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(obj if isinstance(obj, str) else json.dumps(obj))
        return root

    def read(self, doc, root=None, day="2026-12-13", history=()):
        world = C.World(root or self.folder())
        lines, faults = C.read_lines(doc, world)
        pic, detail = C.picture(doc, lines, world, day, list(history))
        return lines, faults, pic, detail


class Bound(Base):
    FILES = {"pipeline_state/vision_status.json": {"areas": [{"id": "mentor", "elements": [{"id": "science", "en": "Research on how movement is taught", "level": 3, "fact": "112 topics"},
                                                                                         {"id": "agent", "en": "The agent itself", "level": 1, "fact": "on paper"}]}]},
             "public/catalog/experience.json": {"lines": [{"id": "names_a_song", "part": "music", "the_mentor": "names a real recording", "have": 69, "of": 170, "in_the_library": {"have": 220, "of": 849}},
                                                          {"id": "remembers_the_learner", "part": "people", "the_mentor": "remembers the person", "have": 0, "of": 170, "state": "not made yet", "waits_for": "a learner's record"}]},
             "public/catalog/person.json": {"needs": {"young_children": {"says": "a teacher made a lesson of it for children", "dances_held": 0, "dances_with_one_witness": 4, "a_second_witness_is_possible": False}},
                                            "nothing_answers": {"for_an_ailment": {"a_person_asks": "a dance for back pain", "what_would_answer_it": "published evidence"}}},
             "public/catalog/music_cards.json": {"points": {"danced_to": {"held": 50, "one_witness": 73, "missing": 720}}},
             "VULNERABILITIES.md": "# The register\n\n- **I9. Room, floor, shoes.** Nothing is held.\n",
             "LEDGER.md": "# LEDGER\n\n## Rules that bind\n\n1. **Truth over volume.** text\n\n## Open, in order\n\n1. **Judge the candidates.** text\n\n## When you finish\n"}

    def test_a_bound_line_takes_its_state_and_its_figure_from_what_the_machine_counts(self):
        root = self.folder(**self.FILES)
        items = [{"id": "T.board.science", "parent": "T", "bound": {"kind": "board", "ref": "science"}}, {"id": "T.board.agent", "parent": "T", "bound": {"kind": "board", "ref": "agent"}},
                 {"id": "T.drill.a", "parent": "T", "bound": {"kind": "drill", "ref": "names_a_song"}}, {"id": "T.drill.b", "parent": "T", "bound": {"kind": "drill", "ref": "remembers_the_learner"}},
                 {"id": "T.need.a", "parent": "T", "bound": {"kind": "need", "ref": "young_children"}}, {"id": "T.need.b", "parent": "T", "bound": {"kind": "need", "ref": "for_an_ailment"}},
                 {"id": "T.card.a", "parent": "T", "bound": {"kind": "card", "ref": "danced_to"}}, {"id": "T.hole.I9", "parent": "T", "bound": {"kind": "hole", "ref": "I9"}},
                 {"id": "T.rule.1", "parent": "T", "bound": {"kind": "ledger", "ref": "rule 1"}}, {"id": "T.open.1", "parent": "T", "bound": {"kind": "ledger", "ref": "open 1"}}]
        lines, faults, pic, _ = self.read(source(items), root)
        self.assertEqual(faults, [])
        self.assertEqual([lines[i["id"]]["state"] for i in items], ["nightly", "paper", "partial", "nothing", "nothing", "nothing", "partial", "gap", "unknown", "gap"])
        self.assertEqual(lines["T.board.science"]["text"], "Research on how movement is taught")
        self.assertIn("69 of 170", lines["T.drill.a"]["figure"])
        self.assertIn("waits for a learner's record", lines["T.drill.b"]["figure"])
        self.assertIn("no second witness can exist yet", lines["T.need.a"]["figure"])                 # one witness is not held: the need is answered by nothing yet
        self.assertEqual(lines["T.hole.I9"]["text"], "Room, floor, shoes.")
        self.assertIn("nothing checks that it is kept", lines["T.rule.1"]["figure"])                  # a rule written down is not a rule kept
        self.assertEqual((pic["work"], pic["partly"], pic["do_not_work"]), (1, 2, 7))

    def test_a_line_bound_to_something_that_is_gone_is_said_and_nothing_breaks(self):
        root = self.folder(**self.FILES)
        lines, faults, pic, _ = self.read(source([{"id": "T.hole.Z9", "parent": "T", "bound": {"kind": "hole", "ref": "Z9"}}, {"id": "T.board.x", "parent": "T", "bound": {"kind": "board", "ref": "gone"}}]), root)
        self.assertEqual((pic["bound_to_something_that_is_gone"], lines["T.hole.Z9"]["state"], lines["T.hole.Z9"].get("broken")), (2, "unknown", True))

    def test_what_exists_and_has_no_line_is_said(self):
        root = self.folder(**dict(self.FILES, **{"MUSIC_STRATEGY.md": "# Music", "CHECKLIST.md": "# made"}))
        doc = source([{"id": "T.board.science", "parent": "T", "bound": {"kind": "board", "ref": "science"}}, line("T1", "T")],
                     documents=[{"file": "LEDGER.md", "read_for_this_list": True, "lines": ["T1"]}])
        lines, faults, pic, detail = self.read(doc, root)
        self.assertEqual(detail["missing"]["board"], ["agent"])
        self.assertEqual(detail["missing"]["hole"], ["I9"])
        self.assertEqual(detail["missing"]["ledger"], ["rule 1", "open 1"])
        self.assertEqual(detail["missing"]["document"], ["MUSIC_STRATEGY.md", "VULNERABILITIES.md"])
        self.assertEqual(pic["documents"]["in_the_repository"], 3)                                   # the list's own readable copy is not counted among the documents


class Ties(Base):
    def test_a_tie_holds_only_when_what_made_it_hold_is_written(self):
        items = [line("T1", "T", "nightly", **{"with": ["T2", "B1"]}), line("T2", "T", "nightly"), line("B1", "B", "nothing"), line("B2", "B", "partial", **{"with": ["T2"]}), line("B3", "B", "nothing")]
        _, _, pic, detail = self.read(source(items))
        self.assertEqual((pic["ties"]["declared"], pic["ties"]["hold_with_what_made_them_hold"], pic["ties"]["open"]), (3, 0, 3))        # two ends that look well are still an open tie
        self.assertEqual([(x["line"], x["waits_for"]) for x in detail["ties"]["ahead_of_their_partner"]], [("T1", "B1")])
        self.assertEqual(detail["alone"], ["B3"])
        doc = source(items, ties_that_hold=[{"between": ["T1", "T2"], "since": "2026-12-13", "what_made_it": "a measure that can say no"}], ties_that_do_not_fit=[{"between": ["B2", "B3"], "why": "they pull apart"}])
        _, faults, pic, detail = self.read(doc)
        self.assertEqual((faults, pic["ties"]["declared"], pic["ties"]["hold_with_what_made_them_hold"], pic["ties"]["do_not_fit"], pic["ties"]["open"], detail["alone"]), ([], 4, 1, 1, 2, []))

    def test_a_part_of_the_product_rests_on_the_lines_tied_to_it_and_on_everything_under_them(self):
        items = [line("L0", "L", "nothing"), line("L0.1", "L0", "nothing", "The best teacher", **{"with": ["T1"]}), line("L0.2", "L0", "nothing", "The widest knowledge"), line("L1", "L"),
                 line("L1.1", "L1", "nothing", "The body dances", **{"with": ["B1"]}), line("T1", "T", "partial", not_understood=["how?"]), line("T1.1", "T1", "nightly"), line("T1.2", "T1", "unknown"),
                 line("B1", "B", "nothing"), line("B2", "B", "nothing")]
        _, _, pic, detail = self.read(source(items))
        best, widest = detail["parts"]
        self.assertEqual((best["rests_on"], best["work"], best["partly"], best["do_not"], best["questions"], best["weakest"]), (3, 1, 1, 1, 1, ["T1.2"]))
        self.assertEqual((widest["rests_on"], detail["gate"][0]["rests_on"]), (0, 1))
        self.assertEqual((pic["not_reached_from_the_launch"], detail["unreached"]), (1, ["B2"]))                                    # no line of the launch leads to it: nobody said what it serves


class Undone(Base):
    def test_what_a_session_left_undone_is_counted(self):
        items = [line("T1", "T", "partial", examined="2026-12-13"), line("T1.1", "T1", "nothing", examined="2026-11-01", not_understood=["what is it?"]), line("T1.2", "T1", "nothing"),
                 line("T2", "T", "kept"), line("T3", "T", "paper", forecast={"by": "2027-01-01", "probability": 0.3, "came_true": None})]
        _, _, pic, detail = self.read(source(items), day="2026-12-13")
        self.assertEqual((pic["never_gone_over_by_a_session"], pic["gone_over_more_than_30_days_ago"], detail["stale"]), (3, 1, ["T1.1"]))
        self.assertEqual((detail["one_line"], detail["silent"]), (["T1.1", "T1.2"], ["T1.2"]))                                      # a rule kept and a forecast are not asked to be broken down
        self.assertEqual(pic["questions_nobody_has_answered"], 1)

    def test_a_forecast_comes_due_on_its_day(self):
        items = [line("T1", "T", "paper", forecast={"by": "2027-01-01", "probability": 0.3, "came_true": None}), line("T2", "T", "paper", forecast={"by": "2027-06-01", "probability": 0.7, "came_true": None}),
                 line("T3", "T", "paper", forecast={"by": "2026-12-01", "probability": 0.5, "came_true": False})]
        _, _, pic, detail = self.read(source(items), day="2027-01-01")
        self.assertEqual((pic["forecasts"]["made"], pic["forecasts"]["due"], pic["forecasts"]["next_due"], [f["id"] for f in detail["forecasts"] if f["due"]]), (3, 1, "2027-06-01", ["T1"]))

    def test_a_list_that_stopped_growing_is_said(self):
        items = [line("T1", "T"), line("T2", "T")]
        history = [{"day": "2026-12-01", "lines": 1}, {"day": "2026-12-05", "lines": 2}, {"day": "2026-12-20", "lines": 2}]
        _, _, pic, _ = self.read(source(items), day="2026-12-20", history=history)
        self.assertEqual((pic["grew_by"], pic["since"], pic["last_grew_on"], pic["days_since_it_grew"]), (0, "2026-12-05", "2026-12-05", 15))
        _, _, pic, _ = self.read(source(items), day="2026-12-13", history=[])
        self.assertEqual((pic["grew_by"], pic["last_grew_on"]), (None, None))


class Gaps(Base):
    """Rule 20 of the ledger (the owner, 31 December 2026): "you need to define the gaps for me, and you need to define how you close them"."""
    GAP = {"id": "G1", "state": "open", "whose": "the machine's", "missing": "No count is tied to a beat.", "closes_by": "The tie by arithmetic.", "closed_when": "`inner` counts a tie.",
           "lines": ["T1"], "opened": "2026-12-31"}

    def faults(self, *gaps, **more):
        return [f for f in self.read(source([line("T1", "T")], the_gaps=list(gaps), **more))[1]]

    def test_a_gap_says_what_is_missing_how_it_is_closed_when_it_counts_as_closed_and_whose_it_is(self):
        self.assertEqual(self.faults(self.GAP), [])
        for key, says in (("missing", "what is missing"), ("closes_by", "how it is closed"), ("closed_when", "when it counts as closed"), ("whose", "whose it is")):
            self.assertEqual(self.faults(dict(self.GAP, **{key: "  "})), ["the gap G1 does not say " + says])
        self.assertEqual(self.faults(dict(self.GAP, state="nearly")), ["the gap G1 has a state the list does not know: 'nearly'"])
        self.assertEqual(self.faults(dict(self.GAP, opened=None)), ["the gap G1 does not say the day it was written"])
        self.assertEqual(self.faults(self.GAP, self.GAP), ["a gap with no id of its own: 'G1'"])

    def test_a_gap_stands_on_lines_of_the_list(self):
        self.assertEqual(self.faults(dict(self.GAP, lines=[])), ["the gap G1 stands on no line of the list"])
        self.assertEqual(self.faults(dict(self.GAP, lines=["T1", "T9", "T"])), ["the gap G1 points at 'T9', which is not on the list"])

    def test_a_wall_has_a_name_and_a_closed_gap_says_the_day_and_what_closed_it(self):
        self.assertEqual(self.faults(dict(self.GAP, state="walled")), ["the gap G1 is called walled and names no wall"])
        self.assertEqual(self.faults(dict(self.GAP, state="walled", wall="No free reader gives it.")), [])
        self.assertEqual(self.faults(dict(self.GAP, state="closed")), ["the gap G1 is called closed and does not say the day and what closed it"])
        self.assertEqual(self.faults(dict(self.GAP, state="closed", closed_on="2026-12-31")), ["the gap G1 is called closed and does not say the day and what closed it"])
        self.assertEqual(self.faults(dict(self.GAP, state="closed", closed_on="2026-12-31", closed_by="A test holds it; a crawl was read by name.")), [])
        self.assertEqual(self.faults(self.GAP, told_the_owner_last={"on": "2026-12-31", "said": ""}), ["what the owner was told last does not say the day and what was said"])

    def test_the_pages_give_every_gap_whole_in_the_order_it_is_worked_and_keep_the_closed_ones(self):
        doc = source([line("T1", "T")], the_gaps=[dict(self.GAP, id="G2", state="walled", wall="No free reader gives it.", whose="the technology's"), dict(self.GAP, moved=[{"on": "2026-12-31", "says": "A trial was read by name."}]),
                                                 dict(self.GAP, id="G3", state="closed", closed_on="2026-12-31", closed_by="A test holds it.")],
                     told_the_owner_last={"on": "2026-12-31", "said": "The gaps, and from him nothing."})
        short, long = "\n".join(C.gaps_page(doc)), "\n".join(C.gaps_page(doc, long=True))
        self.assertIn("- **G1 · open · the machine's.** No count is tied to a beat. **Closes by:** The tie by arithmetic. **Closed when:** `inner` counts a tie.", short)
        self.assertIn("- **G2 · walled · the technology's.** No count is tied to a beat. **The wall:** No free reader gives it.", short)        # a wall is named on the page read in full
        self.assertIn("- **G2 · walled · the technology's.** No count is tied to a beat. **Closes by:** The tie by arithmetic. **Closed when:** `inner` counts a tie. **The wall:** No free reader gives it.", long)
        self.assertLess(short.index("**G2 "), short.index("**G1 "))                         # the order of the source is the order they are worked
        self.assertIn("- **G3** No count is tied to a beat. Closed on 2026-12-31 by: A test holds it.", short)
        self.assertLess(short.index("**G1 "), short.index("**Closed, and by what:**"))
        self.assertIn("**What the owner was told last (2026-12-31):** The gaps, and from him nothing.", short)
        self.assertNotIn("A trial was read by name", short)                               # what moved, by day, is in the long list only
        self.assertIn("  - 2026-12-31: A trial was read by name.", long)
        self.assertIn("  - stands on: T1; written 2026-12-31", long)
        self.assertEqual(C.gaps_page(source([line("T1", "T")])), [])

    def test_what_is_open_in_the_machines_own_records_and_under_no_gap_is_named(self):
        # 1 January 2027. The owner: "catch all the gaps - find them and close". Held against the machine's own records, the gaps written the day
        # before missed 52 of his 56 sayings that stand at nothing, 14 piles and 66 open works of the ledger: they had been written from the order
        # of work. Every night the list now names what has no gap.
        items = [line("T1", "T"), line("T1.1", "T1"), line("T2", "T"), line("B1", "B"), line("N.open.1", "T", state="gap"), line("N.open.2", "T", state="gap"), line("N.open.3", "T", state="kept")]
        lines = self.read(source(items))[0]
        said = [{"id": "W1", "lines": ["T1.1"]}, {"id": "W2", "lines": ["T2", "B1"]}, {"id": "W3", "lines": ["T2"]}, {"id": "W4", "lines": []}]
        piles = [{"key": "films_to_watch", "waits": 40}, {"key": "pages_to_read", "waits": 9}, {"key": "empty", "waits": 0}, {"key": "not_counted", "waits": None}]
        gaps = lambda **more: source(items, the_gaps=[dict(self.GAP, **more)])
        none = C.under_no_gap(source(items), lines, said, piles)
        self.assertEqual((none["sayings_of_the_owner_at_nothing"], none["piles_that_wait"], none["open_works_of_the_ledger"]),
                         (["W1", "W2", "W3", "W4"], ["films_to_watch", "pages_to_read"], ["N.open.1", "N.open.2"]))     # a pile that is empty or not counted waits for nothing; a work that is kept is not open
        found = C.under_no_gap(gaps(lines=["T1", "N.open.2"], piles=["films_to_watch"]), lines, said, piles)
        self.assertEqual((found["sayings_of_the_owner_at_nothing"], found["piles_that_wait"], found["open_works_of_the_ledger"]),
                         (["W2", "W3", "W4"], ["pages_to_read"], ["N.open.1"]))              # a saying is under the gap that stands on a line above one of its lines
        by_domain = C.under_no_gap(gaps(lines=["B"]), lines, said, piles)
        self.assertEqual(by_domain["sayings_of_the_owner_at_nothing"], ["W1", "W3", "W4"])   # or on the domain of one of them
        self.assertEqual(C.under_no_gap(gaps(lines=["T"]), lines, said, piles)["open_works_of_the_ledger"], ["N.open.1", "N.open.2"])   # an open work only under a gap that stands on its own line
        doc = gaps(lines=["T1", "N.open.2"], piles=["films_to_watch"])
        page = "\n".join(C.gaps_page(doc, unnamed=found))
        self.assertIn("**Under no gap (read from the machine's own records this night):** sayings of the owner for which every line stands at nothing: W2, W3, W4; piles of work that wait: pages_to_read; "
                      "open works of the ledger: N.open.1. Each is to be named by a gap, or a gap written for it.", page)
        self.assertLess(page.index("**G1 "), page.index("**Under no gap"))
        clean = "\n".join(C.gaps_page(doc, unnamed={"sayings_of_the_owner_at_nothing": [], "piles_that_wait": [], "open_works_of_the_ledger": []}))
        self.assertIn("**Under no gap (read from the machine's own records this night):** nothing: every saying", clean)
        self.assertNotIn("Under no gap", "\n".join(C.gaps_page(doc)))                       # a page made without the night's records says nothing of it
        self.assertEqual(self.faults(dict(self.GAP, piles="films_to_watch")), ["the gap G1 names its piles in a form the list does not read"])
        self.assertEqual(self.faults(dict(self.GAP, piles=["films_to_watch"])), [])

    def test_the_gaps_as_they_are_kept_name_every_pile_the_machine_declares(self):
        import inspect
        from . import returns
        with open(os.path.join(os.path.dirname(C.__file__), "..", "pipeline_state", "checklist.json"), encoding="utf-8") as fh:
            kept = json.load(fh)
        named = {p for g in kept["the_gaps"] for p in g.get("piles") or []}
        declared = set(re.findall(r'\n    pile\("([a-z_]+)"', inspect.getsource(returns.piles)))
        self.assertGreaterEqual(len(declared), 14)
        self.assertEqual(sorted(declared - named), [], "a pile the machine counts and no gap names: bind it to its gap, or write the gap (rule 20)")


class Faults(Base):
    def test_the_faults_of_the_source_are_said(self):
        doc = source([line("T1", "T"), line("T1", "T"), line("T2", "Z"), line("T3", "T", "splendid", **{"with": ["T9"]}), {"id": "T4", "parent": "T", "state": "nothing", "text": ""}],
                     the_owner_said=[{"on": "2026-12-13", "says": "everything works together", "lines": []}, {"on": "2026-12-13", "says": "a checklist", "lines": ["T8"]}],
                     ties_that_hold=[{"between": ["T1", "T7"], "what_made_it": "x"}], documents=[{"file": "A.md", "lines": ["T6"]}])
        _, faults, _, _ = self.read(doc)
        said = " | ".join(faults)
        for part in ("no id of its own: 'T1'", "T2 hangs under 'Z'", "T3 has a state the list does not know", "T3 is tied to 'T9'", "T4 says nothing", "is carried by no line", "points at 'T8'", "names 'T7'", "A.md points at 'T6'"):
            self.assertIn(part, said)


class Run(Base):
    def test_a_run_writes_the_file_for_agents_and_the_file_for_readers_and_keeps_its_own_history(self):
        doc = source([line("L0", "L"), line("L0.1", "L0", "nothing", "The best teacher", **{"with": ["T1"]}), line("T1", "T", "partial", not_understood=["how is the best known?"])],
                     ties_that_do_not_fit=[{"between": ["L0.1", "T1"], "why": "best by whose judgement", "found": "2026-12-13"}], the_owner_said=[{"on": "2026-12-13", "says": "the best teacher", "lines": ["L0.1"]}])
        root = self.folder(**{"pipeline_state/checklist.json": doc})
        rec = C.run(root)
        self.assertEqual((rec["errors"], rec["counters"]["lines"], rec["counters"]["ties_that_do_not_fit"], rec["counters"]["questions_nobody_has_answered"]), ([], 3, 1, 1))
        with open(os.path.join(root, "public", "catalog", "checklist.json"), encoding="utf-8") as fh:
            out = json.load(fh)
        self.assertEqual((out["contract"], len(out["lines"]), out["the_product"]["parts"][0]["rests_on"], out["picture"]["grew_by"]), ("da_checklist_v1", 3, 1, None))
        with open(os.path.join(root, "CHECKLIST.md"), encoding="utf-8") as fh:
            text = fh.read()
        for part in ("## Where the ties do not fit (1)", "best by whose judgement", "- [~] **T1** the line T1", "  - ? how is the best known?", "## What the owner said"):
            self.assertIn(part, text)
        with open(os.path.join(root, "pipeline_state", "checklist_state.json"), encoding="utf-8") as fh:
            self.assertEqual([h["lines"] for h in json.load(fh)["history"]], [3])
        # the page made to be read in full at the start of every session (rule 19, 16 December 2026): what it is for, then every line kept by hand with its
        # state. What is not understood about a line stays in the longer copy
        with open(os.path.join(root, C.WHOLE), encoding="utf-8") as fh:
            page = fh.read()
        for part in ("## What it is for", "no ability to harm", "layer between a person and the harmful effects of AI", "## The product as it stands", "| **L0.1** The best teacher | nothing | 1 |",
                     "## Every line kept by hand (3), by domain", "### L. The launch (2 lines: 0 work, 0 in part, 2 do not)", "  - [ ] **L0.1** The best teacher", "- [~] **T1** the line T1",
                     "## The lines the machine counts (0), by kind"):
            self.assertIn(part, page)
        self.assertNotIn("how is the best known?", page)
        self.assertEqual((rec["counters"]["page_read_in_full_characters"], [n for n in rec["notes"] if "no longer read in full" in n]), (len(page), []))
        before = [os.path.getmtime(os.path.join(root, f)) for f in ("CHECKLIST.md", C.WHOLE)]
        C.run(root)                                                                                    # nothing changed: nothing is written again
        self.assertEqual([os.path.getmtime(os.path.join(root, f)) for f in ("CHECKLIST.md", C.WHOLE)], before)

    def test_a_page_too_long_to_be_read_in_full_is_said(self):
        # the rule that the list is read first, all of it, stood from 13 December while CHECKLIST.md grew to 325,000 characters (X15.21)
        # (19 December 2026: a long line is given on the page by its first 170 characters, so it takes more lines than before to pass the limit)
        # (22 December 2026: lines of which nothing exists are given together by their first words, so the lines here are on paper: those are written out)
        doc = source([line("L0", "L")] + [line("T%d" % n, "T", "paper", "a line of the mentor " + "that is long " * 40) for n in range(1, 600)])
        root = self.folder(**{"pipeline_state/checklist.json": doc})
        rec = C.run(root)
        self.assertGreater(rec["counters"]["page_read_in_full_characters"], C.WHOLE_LIMIT)
        self.assertEqual(len([n for n in rec["notes"] if "no longer read in full by rule" in n]), 1)

    def test_a_night_with_no_list_does_not_fail(self):
        rec = C.run(self.folder())
        self.assertEqual((rec["errors"], "no checklist is kept yet" in rec["notes"][0]), ([], True))


class TheRecordOfRuns(Base):
    def test_the_suite_leaves_the_record_of_real_runs_as_it_was(self):
        from .selftest import kept
        root = self.folder(**{"pipeline_state/runs.json": [{"stage": "research", "started": "2026-12-13T04:00:00Z", "errors": []}]})
        path = os.path.join(root, "pipeline_state", "runs.json")
        with kept(path):
            with open(path, "w", encoding="utf-8") as fh:                                              # what a test that runs a stage does to the record
                json.dump([{"stage": "redteam", "started": "2026-12-13T07:02:06Z", "errors": ["a test of an error"]}], fh)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual([r["stage"] for r in json.load(fh)], ["research"])
        gone = os.path.join(root, "pipeline_state", "none.json")
        with kept(gone):
            with open(gone, "w", encoding="utf-8") as fh:
                fh.write("[]")
        self.assertFalse(os.path.exists(gone))                                                         # a record that was not there is not left behind

    def test_a_stage_line_reads_the_last_record_of_its_stage(self):
        root = self.folder(**{"pipeline_state/runs.json": [{"stage": "research", "started": "2026-12-12T16:00:00Z", "finished": "2026-12-12T17:00:00Z", "errors": []},
                                                           {"stage": "research", "started": "2026-12-13T16:00:00Z", "finished": "2026-12-13T17:00:00Z", "errors": ["the provider did not answer"]}]})
        text, state, figure = C.World(root).resolve("stage", "research")
        self.assertEqual((state, figure), ("partial", "last ran 2026-12-13; 1 errors"))


class TheRealList(Base):
    """The list this repository keeps: it is closed, it has no fault, and every line leads to the launch."""

    def setUp(self):
        path = os.path.join(ROOT, *C.SOURCE)
        if not os.path.exists(path):
            self.skipTest("no checklist is kept here")
        with open(path, encoding="utf-8") as fh:
            self.doc = json.load(fh)
        self.lines, self.faults, self.pic, self.detail = self.read(self.doc, ROOT)
        # 31 December 2026: the page was measured here without the road from crumbs to the agent, which the night adds (some 1,500 characters): the suite held a shorter page than the one written
        try:
            with open(os.path.join(ROOT, "public", "catalog", "places.json"), encoding="utf-8") as fh:
                self.detail["road"] = (json.load(fh) or {}).get("the_road_in_words") or []
        except Exception:
            self.detail["road"] = []

    def test_the_source_has_no_fault(self):
        self.assertEqual(self.faults, [])

    def test_whatever_a_session_adds_to_the_machine_or_to_the_records_has_a_line(self):
        for kind in C.CLOSED_BY_SESSIONS + ("document",):
            self.assertEqual(self.detail["missing"].get(kind, []), [], "the checklist has no line for these (%s): add one to pipeline_state/checklist.json" % kind)
        gone = [i for i, l in self.lines.items() if l.get("broken") and l["bound"]["kind"] in C.CLOSED_BY_SESSIONS]
        self.assertEqual(gone, [], "these lines are bound to something that is gone: say on the line what became of it")

    def test_every_line_leads_to_the_launch(self):
        self.assertEqual(self.detail["unreached"], [], "these lines serve no part of the product and no condition of the gate: tie each, or say why it is on the list")
        self.assertEqual(len(self.detail["parts"]), 4)
        for part in self.detail["parts"] + self.detail["gate"]:
            self.assertGreater(part["rests_on"], 0, "%s rests on nothing" % part["id"])

    def test_the_page_made_to_be_read_in_full_holds_every_line_kept_by_hand_and_stays_short_enough(self):
        page = C.whole(self.doc, self.lines, self.pic, self.detail, "2026-12-16")
        by_hand = [i for i, l in self.lines.items() if not l.get("bound") and not l.get("machine")]
        self.assertGreater(len(by_hand), 400)
        self.assertEqual([i for i in by_hand if "**%s** " % i not in page], [])
        self.assertLess(len(page), C.WHOLE_LIMIT, "the page is longer than a session reads in full: shorten it, or write in the list that it is no longer read in full (N10.1)")
        # it opens with what the product is for, and it is not counted among the documents a session has to read for the list
        self.assertLess(page.index("## What it is for"), page.index("## Every line kept by hand"))
        # 31 December 2026 (rule 20): the gaps stand second, each whole, with what the owner was told last
        gaps = self.doc.get("the_gaps") or []
        self.assertGreater(len(gaps), 10)
        self.assertLess(page.index("## What it is for"), page.index("## The gaps, and how each is closed"))
        self.assertLess(page.index("## The gaps, and how each is closed"), page.index("## The product as it stands"))
        for g in gaps:
            self.assertIn("**%s" % g["id"], page)
            for key in ("missing",) + {"closed": (), "walled": ("wall",)}.get(g["state"], ("closes_by", "closed_when")):
                self.assertIn(g[key], page, "%s: %s" % (g["id"], key))
        self.assertIn("**What the owner was told last (", page)
        self.assertTrue(any(g["state"] == "closed" for g in gaps) and any(g["state"] == "walled" for g in gaps))

    def test_the_page_does_not_grow_by_itself_in_the_night(self):
        # The night runs the self-test first, and the self-test holds the page under its limit. Two parts of the page are fed by the machine
        # every night (what it proposes, what moved): forty proposals written out would have stopped the night (21 December 2026).
        base = C.whole(self.doc, self.lines, self.pic, self.detail, "2026-12-16")
        many = dict(self.lines)
        for n in range(60):
            many["X1.m%d" % (900 + n)] = {"id": "X1.m%d" % (900 + n), "parent": "X1", "domain": "X", "depth": 2, "state": "unknown", "machine": True,
                                          "text": "A line the machine proposed in the night, long enough to matter on a page that is read in full: number %d" % n}
        moved = dict(self.detail, moved=list(self.detail.get("moved") or []) + [{"id": "A%d" % n, "how": "better", "from": "nothing", "to": "partial", "day": "2026-12-15"} for n in range(300)])
        grown = C.whole(self.doc, many, self.pic, moved, "2026-12-16")
        self.assertLess(len(grown) - len(base), 2500)
        self.assertIn("`CHECKLIST.md` has each (the gaps say who judges them)", grown)          # 31 December 2026: the proposals are counted on the page and written out in the long list
        self.assertLess(len(grown), C.WHOLE_LIMIT)

    def test_lines_that_work_side_by_side_are_given_on_one_line_and_none_is_lost(self):
        page = C.whole(self.doc, self.lines, self.pic, self.detail, "2026-12-16")
        row = next(r for r in page.split("\n") if "**O14.1** **O14.2**" in r)
        self.assertTrue(row.strip().startswith("- [x] **O14.1**") and "lines that work)" in row)
        self.assertIn("**O14.23** ", page)                                               # the one of them that does not work is written out
        self.assertNotIn("**O14.2** No", page)                                            # a folded line is not written out a second time
        self.assertNotIn(C.WHOLE, C.World(ROOT).documents)
        # 19 December 2026: the page had passed its limit. The limit stayed; a long line is given by its first words, cut at a word, and every line is still on the page
        long = "The beat for a learner who does not hear " * 8
        self.assertEqual((C.headline("A short line"), len(C.headline(long)) <= C.LINE_ON_THE_PAGE + 2, C.headline(long).endswith(" …"), C.headline(long)[:-2] in long), ("A short line", True, True, True))
        self.assertTrue(all("**%s** " % i in page for i, l in self.lines.items() if not l.get("bound") and not l.get("machine")))

    def test_lines_of_which_nothing_exists_are_given_together_by_what_they_are_called_and_none_is_lost(self):
        # 22 December 2026: the page stood at 79,056 of 80,000 characters and the day's lines did not fit. What stands on the page changed, not the limit.
        page = C.whole(self.doc, self.lines, self.pic, self.detail, "2026-12-22")
        # 31 December 2026: the same again (78,813). Each folded row ended by saying where the lines are written out; the page's head says it once, and the rows no longer do.
        # 31 December 2026, 12:34: the gaps took the room (rule 20). Such lines are given by what they are called, as the lines that work are; their first words left the page.
        rows = [r for r in page.split("\n") if "lines of which nothing exists or is known)" in r]
        self.assertNotIn("known; `CHECKLIST.md` has each", page)
        self.assertTrue(all(" …" not in r and ";" not in r for r in rows))
        self.assertGreater(len(rows), 15)
        for r in rows:
            self.assertTrue(r.strip().startswith("- [ ] **"))
            self.assertGreaterEqual(r.count("**") // 2, C.FOLD_FROM)
        parents = {l.get("parent") for l in self.lines.values() if not l.get("bound") and not l.get("machine")}        # beneath it among the lines kept by hand, as the page counts
        given = {i for i, l in self.lines.items() if not l.get("bound") and not l.get("machine") and any("**%s** " % i in r for r in rows)}
        self.assertTrue(given)
        for i in given:                                                                  # only a line with no line kept by hand beneath it, and only one of which nothing exists or is known
            self.assertIn(self.lines[i]["state"], C.NOT_MADE, i)
            self.assertNotIn(i, parents, i)
        # a line that exists on paper or works in part is written out, as before
        some = next(l for l in self.lines.values() if l["state"] == "partial" and not l.get("bound") and not l.get("machine"))
        self.assertIn("**%s** %s" % (some["id"], C.headline(some["text"])), page)
        self.assertEqual((C.first_words("A short line."), C.first_words("The beat for a learner who does not hear the beat at all")), ("A short line", "The beat for a learner who …"))
        self.assertIn("read the domain in `CHECKLIST.md`, in full, before working in it", page)

    def test_everything_the_owner_said_is_carried_by_a_line_and_the_protocol_is_there(self):
        self.assertGreaterEqual(len(self.doc["the_owner_said"]), 100)
        self.assertTrue(all(s.get("lines") and s.get("on") for s in self.doc["the_owner_said"]))
        self.assertGreaterEqual(len(self.doc["how_to_use"]), 8)
        self.assertGreaterEqual(len(self.doc["ties_that_do_not_fit"]), 18)
