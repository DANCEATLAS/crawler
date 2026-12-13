"""The list works on itself (checklist_work.py): what one model proposes and a different model confirms is entered as the
machine's and nowhere but in the machine's own file; a checker that says yes to a false proposal enters nothing; one model
alone enters nothing; and the stage `checklist` shows what moved."""
import json
import os
import re
import tempfile
import unittest

from . import checklist as C
from . import checklist_work as W

DOMAINS = [{"id": "L", "name": "The launch"}, {"id": "T", "name": "The mentor"}, {"id": "E", "name": "The mentor's eyes and ears"}, {"id": "V", "name": "The movement"},
           {"id": "N", "name": "The machine"}, {"id": "O", "name": "Money and organisation"}]


def line(id_, parent, state="nothing", text=None, **more):
    return dict({"id": id_, "parent": parent, "text": text or "the line " + id_, "state": state, "added": "2026-12-13"}, **more)


ITEMS = [line("L0", "L", text="The best teacher, with the widest knowledge, fitted to each person, in a product people want to keep using"),
         line("L0.1", "L0", text="The best teacher", **{"with": ["T1", "T2"]}), line("L1", "L", text="The launch gate"), line("L1.1", "L1", text="BDF sees and hears the person", **{"with": ["E1"]}),
         line("T1", "T", "nothing", "Speaking: when to speak, when to wait, the open microphone, silence", not_understood=["Not tried on anything."]),
         line("T1.1", "T1", "nothing", "Being interrupted in the middle of a sentence"), line("T2", "T", "partial", "Correcting: what goes wrong and how to say it"),
         line("T3", "T", "kept", "Teaching rules are never written by hand"), line("T4", "T", "paper", "A forecast about voices", forecast={"by": "2027-12-31", "probability": 0.3, "came_true": None}),
         line("E1", "E", "nothing", "Hearing a person in a room where music plays: echo, interruption, a child's speech"), line("V1", "V", "unknown", "The feel: what makes steps into dancing"),
         line("N1", "N", "partial", "The night runs by itself and a failure is seen and said in the chat"), line("O1", "O", "partial", "One account, one person: the keys of the account and the copies of the library"),
         {"id": "T.board.x", "parent": "T1", "bound": {"kind": "board", "ref": "missing"}}]


def source(**more):
    return dict({"what_this_is": "a test", "how_to_use": ["read it all"], "domains": DOMAINS, "items": [dict(i) for i in ITEMS]}, **more)


def about_T1(**more):
    """The source with T1 as the one line nobody examined: the line the list goes over first."""
    items = [dict(i, state="unknown") if i["id"] == "T1" else dict(i) for i in ITEMS if i["id"] != "V1"]
    return source(items=items, **more)


def proposals(user):
    return re.findall(r"^(\d+)\. (.+)$", user.split("THE PROPOSALS:\n", 1)[1].split("\n\nTHE INDEX", 1)[0], re.M)


def yes_to(*fragments, already=None):
    """A checker that says yes only to the proposals holding one of these words; everything else, the false one too, gets a no."""
    def answer(system, user):
        out = []
        for n, text in proposals(user):
            ok = any(f in text for f in fragments)
            out.append({"n": int(n), "ok": ok, "already": (already or {}).get(next((f for f in (already or {}) if f in text), None), ""), "why": "it is a part" if ok else "not a part of this line"})
        return {"verdicts": out}
    return answer


def yes_to_all(system, user):
    return {"verdicts": [{"n": int(n), "ok": True, "already": "", "why": "fine"} for n, _ in proposals(user)]}


class Models:
    """Free models that answer what the test gives them, in turn; an answer may be a function of the question."""

    def __init__(self, *answers, enabled=True, names=("lite-a", "lite-b")):
        self.answers, self.enabled, self.names, self.requests, self.last_model, self.asked = list(answers), enabled, names, 0, None, []

    def askable(self, avoid=None, **_):
        return [n for n in self.names if n not in (avoid or [])]

    def json(self, system, user, temperature=0.2, max_tokens=4000, avoid=None):
        self.requests += 1
        self.asked.append((system, user, tuple(avoid or ())))
        answer = self.answers.pop(0) if self.answers else None
        if callable(answer):
            answer = answer(system, user)
        able = self.askable(avoid)
        self.last_model = able[0] if able and answer is not None else None
        return answer


GOOD = {"needed": ["a rule for silence", "hearing the learner over the music", "a way to know the learner is still there"],
        "children": [{"text": "The length of a silence after which the mentor speaks again", "why": "without it the mentor talks over a learner who is thinking"},
                     {"text": "A way to tell a learner who thinks from a learner who left the room", "why": "the two silences need opposite answers"}],
        "ties": [{"id": "E1", "kind": "needs", "why": "speaking at the right moment depends on hearing the person over the music"}, {"id": "Z9", "kind": "needs", "why": "no such line"},
                 {"id": "O1", "kind": "Pulls against", "why": "an open microphone in a home pulls against keeping nothing about a person"}],
        "questions": ["How long does a beginner stay silent before the silence means they are lost?", "Speaking matters."]}


class Base(unittest.TestCase):
    def folder(self, doc=None, **files):
        root = tempfile.mkdtemp()
        files = dict({"pipeline_state/checklist.json": doc or source()}, **files)
        for rel, obj in files.items():
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(obj if isinstance(obj, str) else json.dumps(obj))
        return root

    def read(self, root, *rel):
        with open(os.path.join(root, *rel), encoding="utf-8") as fh:
            return json.load(fh)

    def machine(self, root):
        return self.read(root, "pipeline_state", "checklist_machine.json")

    def one_line(self, n=1):
        os.environ["CHECKLIST_LINES"], os.environ["CHECKLIST_DOCUMENTS"], os.environ["CHECKLIST_CANDIDATES"] = str(n), "0", "0"
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in ("CHECKLIST_LINES", "CHECKLIST_DOCUMENTS", "CHECKLIST_CANDIDATES")])


class Lines(Base):
    def test_what_one_model_proposes_and_a_different_model_confirms_is_entered_as_the_machines(self):
        self.one_line()
        root = self.folder(about_T1())                   # T1 is then the weakest line never visited
        with open(os.path.join(root, "pipeline_state", "checklist.json"), "rb") as fh:
            before = fh.read()
        llm = Models(GOOD, yes_to("length of a silence", "cannot work without E1", "pulls against O1", "How long does a beginner", already={"cannot work without E1": "E1", "How long does a beginner": "T1"}))
        rec = W.run(root, llm)                                                                          # a checker that calls a tie or a question "already on the list" has only said what a tie and a question are
        m = self.machine(root)
        self.assertEqual((rec["errors"], rec["counters"]["questions"], rec["counters"]["proposed"], rec["counters"]["confirmed"], rec["counters"]["refused"], rec["counters"]["control_failed"]), ([], 2, 5, 4, 1, 0))
        self.assertEqual([(l["id"], l["parent"], l["by"]) for l in m["lines"]], [("T1.m1", "T1", {"proposed": "lite-a", "confirmed": "lite-b"})])
        self.assertEqual([(t["between"], t["kind"]) for t in m["ties"]], [(["T1", "E1"], "needs"), (["T1", "O1"], "does_not_fit")])       # the tie to a line that does not exist was never offered
        self.assertEqual([q["asks"] for q in m["questions"]], ["How long does a beginner stay silent before the silence means they are lost?"])   # "Speaking matters." is not a question
        self.assertEqual([(r["line"], r["said"]) for r in m["refused"]], [("T1", "not a part of this line")])
        self.assertEqual((m["visited"], m["score"]["lite-a"], m["score"]["lite-b"]), ({"T1": rec["started"][:10]}, {"proposed": 5, "refused": 1, "confirmed": 4}, {"checked": 5}))
        self.assertEqual(llm.asked[1][2], ("lite-a",))                                                  # the checker is never the model that proposed
        self.assertNotIn("without it the mentor talks over", llm.asked[1][1])                           # and it is not shown the proposer's reasons
        with open(os.path.join(root, "pipeline_state", "checklist.json"), "rb") as fh:
            self.assertEqual(fh.read(), before)                                                         # the source kept by hand is never touched
        seen = m["nights"][-1]["visited"][0]                                                             # what a session reads by eye: what the first model said the line needs, and how much was left to offer
        self.assertEqual((seen["line"], seen["how"], seen["needed"][0], seen["returned"], seen["offered"]), ("T1", "gone over", "a rule for silence", {"children": 2, "ties": 3, "questions": 2}, 5))

    def test_the_stage_checklist_shows_the_machines_lines_as_the_machines(self):
        self.one_line()
        root = self.folder(about_T1())
        W.run(root, Models(GOOD, yes_to("length of a silence", "cannot work without E1", "pulls against O1", "How long does a beginner")))
        C.run(root)
        out = self.read(root, "public", "catalog", "checklist.json")
        mine = [l for l in out["lines"] if l.get("machine")]
        self.assertEqual([(l["id"], l["state"], l["machine"]["confirmed"]) for l in mine], [("T1.m1", "unknown", "lite-b")])
        pic = out["picture"]
        self.assertEqual((pic["proposed_by_the_machine_and_confirmed_by_a_second_model"], pic["questions_asked_by_the_machine"], pic["ties"]["do_not_fit_proposed_by_the_machine"],
                          pic["the_list_works_on_itself"]["nights_it_worked"], pic["the_list_works_on_itself"]["lines_it_has_gone_over"]), (1, 1, 1, 1, 1))
        with open(os.path.join(root, "CHECKLIST.md"), encoding="utf-8") as fh:
            text = fh.read()
        for part in ("**T1.m1** The length of a silence after which the mentor speaks again", "proposed by lite-a, confirmed by lite-b", "no session has looked at it", "? (the machine asks) How long does a beginner",
                     "**T1 ↔ O1.**", "with: E1"):
            self.assertIn(part, text)

    def test_a_checker_that_says_yes_to_the_false_proposal_enters_nothing(self):
        self.one_line()
        root = self.folder(about_T1())
        llm = Models(GOOD, yes_to_all)
        rec = W.run(root, llm)
        m = self.machine(root)
        self.assertEqual((m["lines"], m["ties"], m["questions"], rec["counters"]["control_failed"], rec["counters"]["confirmed"], m["score"]["lite-b"]), ([], [], [], 1, 0, {"failed_the_control": 1}))
        self.assertIn("said yes to the false proposal", rec["notes"][0])
        self.assertEqual(list(m["visited"]), ["T1"])                                                     # the list moves on: another line tomorrow
        false_one = [t for n, t in proposals(llm.asked[1][1]) if not any(f in t for f in ("length of a silence", "thinks from a learner", "without E1", "against O1", "How long does a beginner"))]
        self.assertEqual(len(false_one), 1)
        self.assertTrue(any(w in false_one[0] for w in ("The night runs by itself", "One account, one person")))      # the words of a line from a far part of the list

    def test_one_model_alone_enters_nothing_and_the_line_comes_again(self):
        self.one_line()
        root = self.folder(about_T1())
        rec = W.run(root, Models(GOOD, names=("lite-a",)))
        self.assertEqual((rec["errors"], rec["counters"]["lines_no_second_model"], rec["counters"]["confirmed"], os.path.exists(os.path.join(root, "pipeline_state", "checklist_machine.json"))), ([], 1, 0, False))
        self.assertIn("nobody answered tonight", rec["notes"][0])

    def test_what_is_already_under_the_line_is_not_offered_again(self):
        self.one_line()
        root = self.folder(about_T1())
        llm = Models({"children": [{"text": "Being interrupted by the learner in the middle of a sentence", "why": "x"}],
                      "ties": [{"id": "T1.1", "kind": "needs", "why": "its own part"}, {"id": "T1", "kind": "needs", "why": "itself"}, {"id": "T", "kind": "needs", "why": "a domain is not a line"}], "questions": []})
        rec = W.run(root, llm)
        self.assertEqual((llm.requests, rec["counters"]["lines_nothing_to_add"], rec["counters"]["proposed"]), (1, 1, 0))         # nothing was left to check: the checker is not asked
        self.assertEqual(list(self.machine(root)["visited"]), ["T1"])

    def test_no_more_than_five_lines_of_the_machines_hang_under_one_line(self):
        self.one_line()
        five = [{"id": "T1.m%d" % k, "parent": "T1", "text": "an earlier proposal number %d about waiting" % k, "by": {"proposed": "lite-a", "confirmed": "lite-b"}, "added": "2026-12-13"} for k in range(1, 6)]
        root = self.folder(about_T1(), **{"pipeline_state/checklist_machine.json": {"lines": five}})
        rec = W.run(root, Models({"children": GOOD["children"][:1], "ties": [], "questions": []}, yes_to("length of a silence")))
        self.assertEqual((len(self.machine(root)["lines"]), rec["counters"]["confirmed"], rec["counters"]["new_lines"]), (5, 0, 0))


class Round(Base):
    def test_a_new_way_of_asking_starts_the_round_again(self):
        self.one_line()
        old = {"asked_as": W.ASKED_AS - 1, "visited": {"T1": "2026-12-13"}, "documents": {"OLD.md": {"mark": "x", "parts_read": 1}}, "lines": [{"id": "T2.m1", "parent": "T2", "text": "an earlier line that stays", "by": {}, "added": "2026-12-13"}]}
        root = self.folder(about_T1(), **{"pipeline_state/checklist_machine.json": old})
        W.run(root, Models({"needed": [], "children": [], "ties": [], "questions": []}))
        m = self.machine(root)
        self.assertEqual((m["asked_as"], list(m["visited"]), m["documents"], [l["id"] for l in m["lines"]]), (W.ASKED_AS, ["T1"], {}, ["T2.m1"]))       # T1 was gone over again; what the machine entered stays
        self.assertEqual(m["nights"][-1]["visited"][0]["returned"], {"children": 0, "ties": 0, "questions": 0})


class Order(Base):
    def test_the_lines_never_visited_come_first_and_among_them_the_weakest(self):
        doc = source()
        lines, _ = C.read_lines(doc, C.World(self.folder(doc)), {"lines": [{"id": "T2.m1", "parent": "T2", "text": "a young line of the machine's own", "by": {}, "added": "2026-12-10"},
                                                                         {"id": "T2.m2", "parent": "T2", "text": "an old line of the machine's own", "by": {}, "added": "2026-10-01"}]})
        order = W.to_visit(lines, {"visited": {}}, "2026-12-13", 99)
        self.assertEqual(order[:4], ["V1", "T2.m2", "L0", "L1"])                                         # nobody examined them: first; then where nothing exists, the shallow before the deep, the launch before the rest
        for never in ("T3", "T4", "T.board.x", "T2.m1"):                                                 # a rule kept, a forecast, a line the machine counts, the machine's own young line
            self.assertNotIn(never, order)
        order = W.to_visit(lines, {"visited": {"V1": "2026-12-12", "E1": "2026-12-11", "T2.m2": "2026-12-12"}}, "2026-12-13", 99)
        self.assertEqual((order[-3:], order[0] not in ("V1", "E1", "T2.m2")), (["E1", "V1", "T2.m2"], True))                 # visited lines go to the back, the longest unvisited of them first


class Documents(Base):
    DOC = "# An old brief\n\nThe product needs a way to pause the lesson when the learner leaves the room, and a parent's consent before a child's first lesson.\n"

    def setUp(self):
        os.environ["CHECKLIST_LINES"], os.environ["CHECKLIST_DOCUMENTS"], os.environ["CHECKLIST_CANDIDATES"] = "0", "1", "0"
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in ("CHECKLIST_LINES", "CHECKLIST_DOCUMENTS", "CHECKLIST_CANDIDATES")])

    def test_a_document_no_session_read_is_read_once_and_again_only_when_it_changed(self):
        doc = source(documents=[{"file": "OLD.md", "read_for_this_list": False, "lines": ["T1"]}, {"file": "READ.md", "read_for_this_list": True, "lines": ["T1"]}, {"file": "MADE.md", "made_by_the_machine": True, "lines": ["T1"]}])
        root = self.folder(doc, **{"OLD.md": self.DOC, "READ.md": "# read", "MADE.md": "# made"})
        found = {"missing": [{"under": "T1", "text": "A way to pause the lesson when the learner leaves the room", "why": "the brief asks for it"},
                             {"under": "T9", "text": "A parent's consent before a child's first lesson", "why": "the brief asks for it"}]}
        llm = Models(found, yes_to("pause the lesson"))
        rec = W.run(root, llm)
        m = self.machine(root)
        self.assertEqual([(l["id"], l["from"]) for l in m["lines"]], [("T1.m1", "OLD.md")])              # the second names a line that is not in the index: never offered
        self.assertEqual((m["documents"]["OLD.md"]["parts_read"], m["documents"]["OLD.md"]["of"], rec["counters"]["documents_read"], llm.requests), (1, 1, 1, 2))
        self.assertIn("THE DOCUMENT OLD.md, part 1 of 1", llm.asked[0][1])
        llm = Models(found)
        W.run(root, llm)
        self.assertEqual(llm.requests, 0)                                                                # read already, and unchanged
        with open(os.path.join(root, "OLD.md"), "a", encoding="utf-8") as fh:
            fh.write("\nA new paragraph.\n")
        llm = Models({"missing": []})
        rec = W.run(root, llm)
        self.assertEqual((llm.requests, rec["counters"]["documents_read_nothing_to_add"]), (1, 1))

    def test_a_long_document_is_read_a_part_a_night(self):
        doc = source(documents=[{"file": "LONG.md", "read_for_this_list": False, "lines": ["T1"]}])
        root = self.folder(doc, **{"LONG.md": "word " * 11000})                                          # 55,000 characters: three parts
        for night in (1, 2, 3):
            llm = Models({"missing": []})
            W.run(root, llm)
            self.assertEqual((llm.requests, self.machine(root)["documents"]["LONG.md"]["parts_read"], "part %d of 3" % night in llm.asked[0][1]), (1, night, True))
        llm = Models({"missing": []})
        W.run(root, llm)
        self.assertEqual(llm.requests, 0)


class Candidates(Base):
    RED = {"candidates": [{"id": "R1", "what": "Nothing says how far the furniture is from the dancer", "why": "a child crashes into a table", "named_by": [{"model": "lite-a"}]},
                          {"id": "R2", "what": "A small child's attention runs out in minutes", "why": "the lesson is too long", "named_by": [{"model": "lite-a"}]},
                          {"id": "R3", "what": "Buy a mat", "why": "it is soft", "named_by": [{"model": "lite-a"}]},
                          {"id": "R4", "what": "Judged by a session already", "why": "", "named_by": [{"model": "lite-a"}]}]}

    def setUp(self):
        os.environ["CHECKLIST_LINES"], os.environ["CHECKLIST_DOCUMENTS"], os.environ["CHECKLIST_CANDIDATES"] = "0", "0", "3"
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in ("CHECKLIST_LINES", "CHECKLIST_DOCUMENTS", "CHECKLIST_CANDIDATES")])

    def test_a_candidate_of_the_red_team_is_known_or_becomes_a_line_or_is_not_a_gap(self):
        root = self.folder(**{"pipeline_state/redteam.json": self.RED, "pipeline_state/redteam_judged.json": {"R4": {"verdict": "dismissed"}}})
        llm = Models({"verdict": "known", "id": "E1", "line": "", "why": "the room is heard and seen there"},
                     {"verdict": "new", "id": "T1", "line": "How long a small child can attend before the mentor must change the game", "why": "no line holds a child's attention"},
                     {"verdict": "not_a_gap", "id": "", "line": "", "why": "a purchase, not an element"})
        rec = W.run(root, llm)
        m = self.machine(root)
        self.assertEqual({k: (v["verdict"], v.get("as")) for k, v in m["candidates_judged"].items()}, {"R1": ("known", "E1"), "R2": ("new", "T1.m1"), "R3": ("not_a_gap", None)})
        self.assertEqual([(l["id"], l["from"], l["by"]) for l in m["lines"]], [("T1.m1", "R2", {"proposed": "lite-a", "confirmed": "lite-b"})])
        self.assertTrue(all(a[2] == ("lite-a",) for a in llm.asked))                                     # judged by a model that did not name it
        self.assertEqual((rec["counters"]["candidates_known"], rec["counters"]["candidates_new"], rec["counters"]["candidates_not_a_gap"]), (1, 1, 1))
        llm = Models({"verdict": "known", "id": "E1"})
        W.run(root, llm)
        self.assertEqual(llm.requests, 0)                                                                # each is judged once; the one a session judged is left to the session

    def test_a_candidate_named_by_every_model_waits(self):
        red = {"candidates": [{"id": "R1", "what": "Something", "why": "", "named_by": [{"model": "lite-a"}, {"model": "lite-b"}]}]}
        root = self.folder(**{"pipeline_state/redteam.json": red})
        rec = W.run(root, Models({"verdict": "known", "id": "E1"}))
        self.assertEqual((rec["errors"], rec["counters"]["candidates_no_second_model"]), ([], 1))


class Sessions(Base):
    def test_a_line_a_session_threw_out_is_gone_from_the_list_and_counted_against_its_model(self):
        mine = {"lines": [{"id": "T1.m1", "parent": "T1", "text": "A proposal a session did not want", "by": {"proposed": "lite-a", "confirmed": "lite-b"}, "added": "2026-12-13"},
                          {"id": "T1.m2", "parent": "T1", "text": "A proposal that stays", "by": {"proposed": "lite-a", "confirmed": "lite-b"}, "added": "2026-12-13"}]}
        doc = source(machine_lines_thrown_out=["T1.m1"])
        root = self.folder(doc, **{"pipeline_state/checklist_machine.json": mine})
        lines, faults = C.read_lines(doc, C.World(root), mine)
        self.assertEqual((faults, "T1.m1" in lines, "T1.m2" in lines), ([], False, True))
        os.environ["CHECKLIST_LINES"], os.environ["CHECKLIST_DOCUMENTS"], os.environ["CHECKLIST_CANDIDATES"] = "0", "0", "0"
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in ("CHECKLIST_LINES", "CHECKLIST_DOCUMENTS", "CHECKLIST_CANDIDATES")])
        W.run(root, Models())
        m = self.machine(root)
        self.assertEqual((m["score"]["lite-a"]["thrown_out_by_a_session"], [l.get("thrown_out") is not None for l in m["lines"]]), (1, [True, False]))
        W.run(root, Models())
        self.assertEqual(self.machine(root)["score"]["lite-a"]["thrown_out_by_a_session"], 1)            # counted once

    def test_no_model_and_no_list_do_not_fail(self):
        rec = W.run(self.folder(), Models(enabled=False))
        self.assertEqual((rec["errors"], "no model can be asked" in rec["notes"][0]), ([], True))
        root = tempfile.mkdtemp()
        rec = W.run(root, Models())
        self.assertEqual((rec["errors"], "no checklist is kept yet" in rec["notes"][0]), ([], True))


class Moves(Base):
    def test_the_list_knows_what_rose_what_fell_what_is_new_and_what_is_gone(self):
        lines = {"T1": {"state": "partial"}, "T2": {"state": "nothing"}, "T3": {"state": "nightly", "bound": {}}, "T1.m1": {"state": "unknown", "machine": {}}, "T5": {"state": "paper"}}
        got = C.moves({"T1": "nothing", "T2": "partial", "T5": "paper", "T9": "gap"}, lines, "2026-12-14")
        self.assertEqual([(m["id"], m["how"], m.get("from"), m.get("to"), m.get("by")) for m in got],
                         [("T1", "better", "nothing", "partial", None), ("T2", "worse", "partial", "nothing", None), ("T3", "new", None, "nightly", "what the machine counts"),
                          ("T1.m1", "new", None, "unknown", "the machine's proposal"), ("T9", "gone", "gap", None, None)])
        self.assertEqual(C.moves(None, lines, "2026-12-14"), [])                                         # a first count has nothing to compare with

    def test_a_run_keeps_what_moved_and_shows_it(self):
        doc = source()
        root = self.folder(doc)
        C.run(root)
        doc["items"][4]["state"] = "partial"                                                             # T1: nothing, then in part
        doc["items"].append(line("T8", "T", "nothing", "A new line a session added"))
        with open(os.path.join(root, "pipeline_state", "checklist.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        C.run(root)
        state = self.read(root, "pipeline_state", "checklist_state.json")
        self.assertEqual([(m["id"], m["how"]) for m in state["moved"]], [("T1", "better"), ("T8", "new")])
        out = self.read(root, "public", "catalog", "checklist.json")
        self.assertEqual((out["picture"]["moved_in_the_last_7_days"], [m["id"] for m in out["what_moved"]]), ({"better": 1, "worse": 0, "new": 1, "gone": 0}, ["T8", "T1"]))
        with open(os.path.join(root, "CHECKLIST.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("## What moved (the newest first)", text)
        self.assertIn("**T1** moved up: nothing → partial", text)
        C.run(root)
        self.assertEqual(len(self.read(root, "pipeline_state", "checklist_state.json")["moved"]), 2)     # nothing moved: nothing is added
