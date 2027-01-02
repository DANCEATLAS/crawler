"""The checklist (13 December 2026).

The owner, 13 December: every element that BDF and Dance Atlas depend on stands on one list that grows from within. When he
asks where things stand, the list is read first, all of it; what does not yet work by itself, or together with the rest, is
what the answer is made of. The ties between the lines are the work: everything is built toward the product he defined that
day (the best teacher, with the widest knowledge, fitted to each person, in a product people want to keep using).

The list is kept by hand in pipeline_state/checklist.json by every AI that works here. This stage cannot think; it does what
a machine can do for such a list every night:

  1. fills the figure of every line that is bound to something the machine counts (an element of the board, a gap of the
     register, a line of the drill, a point of the music card, a need of the person, a stage, a topic of the research, a
     practice of the teachers, a rule or an open item of the ledger, a chair of the red team, a workflow);
  2. checks that the list is closed: whatever exists in those places, and every document of the repository, has a line.
     What has none is said;
  3. says what a session left undone: lines never gone over, lines gone over long ago, lines that are still one line, lines
     that say nothing of what is not understood;
  4. reads the ties: a tie holds only when it is written down with what made it hold; a tie may be written as one that does
     not fit; every other tie is open, however good its two ends look;
  5. says what each of the four parts of the product rests on, and which lines no part of the launch reaches;
  6. says which forecasts have come due;
  7. keeps the history of the list's own size: a list that stopped growing is the failure this stage exists to show.

It writes public/catalog/checklist.json (for any agent) and CHECKLIST.md at the root (for whoever reads). It never changes
the source, asks no model and costs nothing.
"""
import glob
import json
import os
import re
from collections import Counter, OrderedDict

from .near import save_if_changed

from . import shield

CONTRACT = "da_checklist_v1"
SOURCE = ("pipeline_state", "checklist.json")
WORKS, PARTLY, NOT = ("nightly", "proven", "kept"), ("partial",), ("unknown", "nothing", "paper", "gap")
STATES = WORKS + PARTLY + NOT
MARK = dict([(s, "x") for s in WORKS] + [(s, "~") for s in PARTLY] + [(s, " ") for s in NOT])
FOLD_AFTER = 9                                           # in CHECKLIST.md a longer run of machine-counted lines of one kind under one parent is written as one line
STALE_AFTER = 30                                         # days after which a line gone over is to be gone over again
LEVEL = {0: "nothing", 1: "paper", 2: "partial", 3: "nightly", 4: "proven", 5: "proven"}
THE_PRODUCT, THE_GATE = "L0", "L1"
MACHINE = ("pipeline_state", "checklist_machine.json")    # what the list's own nightly work proposed (checklist_work.py); never written here
RANK = {"unknown": 0, "nothing": 0, "gap": 0, "paper": 1, "partial": 2, "nightly": 3, "kept": 3, "proven": 4}
MOVES_KEPT = 600
NOT_MADE_ON_THE_PAGE = 44                                # characters of a line of which nothing exists or is known, on that page (31 December 2026: the gaps took the room; rule 20.
                                                         # 90 until 1 January 2027, when six gaps found by the sweep were written and the page stood at 81,678.
                                                         # That day a working line's text went from 140 characters to 128 as well: the suite refuses a page over
                                                         # the limit, the night runs the suite first, and 700 characters of room is a night that may not run)
GAP_STATES = ("open", "closing", "walled", "closed")       # the gaps (rule 20 of the ledger): open, the way is built and the record is awaited, a wall with a name stands in it, closed
GAP_SAYS = ("missing", "closes_by", "closed_when", "whose")  # what every gap says; a gap that lacks one is a fault of the source, and the suite refuses it
WHOLE = "VISION_AND_LIST.md"                              # the page made to be read in full at the start of every session (rule 19 of the ledger)
WHOLE_LIMIT = 80000                                      # characters. Chosen by a session on 16 December 2026 from that day's page: what a session reads at its start and still has room to work in
MOVED_ON_THE_PAGE = 5                                    # lines of "what moved" on that page; the rest are counted
PROPOSED_ON_THE_PAGE = 0                                 # lines the machine proposed that the page writes out; the rest are counted
FOLD_FROM = 3                                            # so many lines that work, side by side under one line with nothing beneath them, are given on one line by what they are called
NOT_MADE = ("nothing", "unknown")                        # 22 December 2026: lines of which nothing exists, or nothing is known, are given the same way, each by its first words
FIRST_WORDS = 30                                         # characters of a not-made line on that page (34 until 31 December 2026, when the page stood at 79,340). The page stood at 79,056 of its 80,000 and the day's lines did not fit: what stands on the
                                                         # page had to change (the list, N10.1). A session reads in CHECKLIST.md, in full, the domain it is about to work in (how_to_use)
# 21 December 2026: the night runs the self-test before anything else, and the self-test holds this page under WHOLE_LIMIT. The page stood at
# 78,587 characters, and two of its parts grew by themselves every night: the lines the machine proposes (up to forty were written out) and what
# moved (twenty). A few more proposals and the night would have refused to run because of a page made for sessions. Those two parts are now
# bounded, so only a session's own lines make the page longer, and a session runs the self-test before it publishes.
LINE_ON_THE_PAGE = 128                                   # characters of one line's text on that page. 19 December 2026: the page passed the limit above twice in one day (81,600 characters in the morning; again with twenty
                                                         # more lines in the afternoon). The limit was not raised: every line is on the page, and the tail of a long one is in CHECKLIST.md. 170 in the morning, 140 since the afternoon.
                                                         # At about twenty lines a session this holds for a few sessions only: what stands on the page has to change, not the length of a line (the list, N10.1)


def moves(before, lines, day):
    """What moved since the last count: a line whose state rose or fell, a line that is new, a line that is gone.
    This is how the list knows, with no session, what was solved and what fell back."""
    out = []
    if not isinstance(before, dict) or not before:
        return out                                          # the first count has nothing to compare with
    for id_, line in lines.items():
        was = before.get(id_)
        if was is None:
            out.append({"day": day, "id": id_, "how": "new", "to": line["state"], "by": "the machine's proposal" if "machine" in line else "what the machine counts" if "bound" in line else "a session"})
        elif was != line["state"]:
            a, b = RANK.get(was, 0), RANK.get(line["state"], 0)
            out.append({"day": day, "id": id_, "how": "better" if b > a else "worse" if b < a else "changed", "from": was, "to": line["state"]})
    for id_ in before:
        if id_ not in lines:
            out.append({"day": day, "id": id_, "how": "gone", "from": before[id_]})
    return out
CLOSED_BY_SESSIONS = ("board", "hole", "drill", "card", "need", "stage", "topic", "ledger", "chair", "workflow", "watch")      # a session adds to these, so a session adds the line


def plain(key):
    return str(key).replace("_", " ")


def natural(id_):
    return [(0, int(p)) if p.isdigit() else (1, p) for p in re.split(r"[.]", id_)]


def days_between(a, b):
    from datetime import date
    try:
        return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days
    except Exception:
        return None


def jread(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def ledger_blocks(text):
    """The ledger's numbered lines, by the block they stand in: its standing rules, what takes months, the open work."""
    out = OrderedDict()
    for title, name in (("Rules that bind", "rule"), ("What takes months", "months"), ("Open, in order", "open")):
        if "\n## " + title not in text:
            continue
        block = text.split("\n## " + title, 1)[1].split("\n## ", 1)[0]
        for n, head in re.findall(r"^(\d+)\. \*\*(.+?)\*\*", block, re.M):
            out["%s %s" % (name, n)] = head.strip().rstrip(".:")
    return out


class World:
    """Everything the machine counts that a line may be bound to, read once."""

    def __init__(self, root="."):
        cat, st = os.path.join(root, "public", "catalog"), os.path.join(root, "pipeline_state")
        self.root = root
        self.board = OrderedDict((e["id"], e) for a in (jread(os.path.join(st, "vision_status.json"), {}) or {}).get("areas") or [] for e in a.get("elements") or [])
        self.hole = OrderedDict()
        try:
            from .redteam import known
            for g in known(root):
                hid, _, title = g.partition(". ")
                self.hole[hid] = title.strip()
        except Exception:
            pass
        self.drill = OrderedDict((l["id"], l) for l in (jread(os.path.join(cat, "experience.json"), {}) or {}).get("lines") or [])
        self.card = (jread(os.path.join(cat, "music_cards.json"), {}) or {}).get("points") or {}
        person = jread(os.path.join(cat, "person.json"), {}) or {}
        self.need = OrderedDict(list((person.get("needs") or {}).items()) + list((person.get("nothing_answers") or {}).items()))
        self.unanswered = set(person.get("nothing_answers") or {})
        self.stage = {}
        for r in jread(os.path.join(st, "runs.json"), []) or []:
            if isinstance(r, dict) and r.get("stage"):
                self.stage[r["stage"]] = r
        # what each stage gave back for what it spent (pipeline/returns.py, 14 December 2026): a stage that ran without error and gave little is not "works every night"
        self.returns = (jread(os.path.join(st, "returns.json"), {}) or {}).get("stages") or {}
        self.topic = {}
        for f in glob.glob(os.path.join(root, "pedagogy", "science", "*.json")):
            note = jread(f, {}) or {}
            self.topic[note.get("key") or os.path.basename(f)[:-5]] = note
        self.practice = OrderedDict((p["tag"], p) for p in (jread(os.path.join(root, "pedagogy", "bdf_system.json"), {}) or {}).get("practices") or [] if p.get("tag"))
        try:
            with open(os.path.join(root, "LEDGER.md"), encoding="utf-8") as fh:
                self.ledger = ledger_blocks(fh.read())
        except Exception:
            self.ledger = OrderedDict()
        red = jread(os.path.join(st, "redteam.json"), {}) or {}
        self.sat = red.get("sat") or {}
        self.candidates = red.get("candidates") or []
        self.judged = jread(os.path.join(st, "redteam_judged.json"), {}) or {}
        self.workflow = OrderedDict()
        for f in sorted(glob.glob(os.path.join(root, ".github", "workflows", "*.yml"))):
            try:
                with open(f, encoding="utf-8") as fh:
                    crons = re.findall(r"cron:\s*[\"']([^\"']+)[\"']", fh.read())
            except Exception:
                crons = []
            self.workflow[os.path.basename(f)[:-4]] = crons
        watch = jread(os.path.join(cat, "watch.json"), {}) or {}
        self.watch = watch.get("subjects") or {}
        self.read_outside = [r for r in watch.get("read_outside") or [] if isinstance(r, dict)]      # what the watch read in studies, the newest first
        self.documents = sorted(os.path.basename(f) for f in glob.glob(os.path.join(root, "*.md")) if os.path.basename(f) not in ("CHECKLIST.md", WHOLE))      # the list's own readable copy is not a document to cover

    def everything(self, kind):
        """Every reference of one kind that exists now: the list must have a line for each."""
        if kind == "stage":
            try:
                from .run import DAILY
                return list(DAILY)
            except Exception:
                return sorted(self.stage)
        if kind == "topic":
            try:
                from .teaching import SCIENCE
                return [t[0] for t in SCIENCE]
            except Exception:
                return sorted(self.topic)
        if kind == "chair":
            try:
                from .redteam import CHAIRS
                return [c[0] for c in CHAIRS]
            except Exception:
                return sorted(self.sat)
        if kind == "watch":
            try:
                from .watch import SUBJECTS
                return list(SUBJECTS)
            except Exception:
                return sorted(self.watch)
        if kind == "drill" and not self.drill:
            try:
                from .experience import LINES
                return [l[0] for l in LINES]
            except Exception:
                return []
        if kind == "need" and not self.need:
            try:
                from .person import NEEDS, NO_READER
                return list(NEEDS) + list(NO_READER)
            except Exception:
                return []
        if kind == "card" and not self.card:
            try:
                from .teaching_music import PARTS
                return [k for keys in PARTS.values() for k in keys]
            except Exception:
                return []
        return list(getattr(self, kind, {}) or {})

    def resolve(self, kind, ref):
        """(what the line says, its state, its figure) for a bound line; None when what it is bound to is gone."""
        if kind == "board":
            e = self.board.get(ref)
            return e and (e.get("en") or plain(ref), LEVEL.get(e.get("level"), "unknown"), "the board: level %s; %s" % (e.get("level"), e.get("fact") or "no fact written"))
        if kind == "hole":
            return (self.hole[ref], "gap", "a named gap of the register (VULNERABILITIES.md, %s)" % ref) if ref in self.hole else None
        if kind == "drill":
            l = self.drill.get(ref)
            if not l:
                return (("The mentor: " + plain(ref)), "unknown", "the drill has not counted it yet") if ref in self.everything("drill") else None
            have, of, lib = l.get("have") or 0, l.get("of") or 0, l.get("in_the_library") or {}
            state = "nothing" if not have or l.get("state") == "not made yet" else "nightly" if of and have >= of else "partial"
            figure = "%d of %d dances on the starting line; %d of %d that may be taught" % (have, of, lib.get("have") or 0, lib.get("of") or 0)
            return "The mentor " + (l.get("the_mentor") or plain(ref)), state, figure + ("; waits for " + l["waits_for"] if l.get("waits_for") else "")
        if kind == "card":
            c = self.card.get(ref)
            if not c:
                return (("The music card: " + plain(ref)), "unknown", "not counted yet") if ref in self.everything("card") else None
            held, one, missing = c.get("held") or 0, c.get("one_witness") or 0, c.get("missing") or 0
            state = "nothing" if not held else "nightly" if not one and not missing else "partial"
            return "The music card: %s" % plain(ref), state, "held for %d dances, one witness for %d, missing for %d" % (held, one, missing)
        if kind == "need":
            n = self.need.get(ref)
            if not n:
                return (("A person asks for: " + plain(ref)), "unknown", "not read yet") if ref in self.everything("need") else None
            if ref in self.unanswered:
                return "A person asks for: %s" % (n.get("a_person_asks") or plain(ref)), "nothing", "nothing reads it; what would answer it: %s" % (n.get("what_would_answer_it") or "not written")
            held, one = n.get("dances_held") or 0, n.get("dances_with_one_witness") or 0
            return ("A person asks for: %s (%s)" % (plain(ref), n.get("says") or ""), "partial" if held else "nothing",
                    "held for %d dances; one witness for %d%s" % (held, one, "" if n.get("a_second_witness_is_possible", True) else "; no second witness can exist yet"))
        if kind == "stage":
            r = self.stage.get(ref)
            if not r:
                return (("The night's stage: " + ref), "unknown", "no run of it is in the record") if ref in self.everything("stage") else None
            errors = len(r.get("errors") or [])
            gave = self.returns.get(ref) if isinstance(self.returns.get(ref), dict) else {}
            figure = "last ran %s; %s" % ((r.get("finished") or r.get("started") or "")[:10], "%d errors" % errors if errors else "no error")
            if gave.get("says"):
                figure += "; %s%s" % ("it gave little for what it spent: " if gave.get("weak") else "", gave["says"])
            return "The night's stage: " + ref, "partial" if (errors or gave.get("weak")) else "nightly", figure
        if kind == "topic":
            if ref not in self.everything("topic"):
                return None
            note = self.topic.get(ref)
            if not note:
                return "The science of learning movement: " + plain(ref), "nothing", "no note of it yet"
            findings = note.get("findings")
            n = len(findings) if isinstance(findings, list) else int(findings or 0)
            return "The science of learning movement: " + plain(ref), "partial" if n else "nothing", "%d findings with checked quotes; a machine's reading, tested on no learner" % n
        if kind == "practice":
            p = self.practice.get(ref)
            return p and ("The teachers' practice: %s" % (p.get("meaning") or plain(ref)), "partial", "%s lessons, %s teachers; a machine's reading, tested on no learner" % (p.get("lessons", 0), p.get("teachers", 0)))
        if kind == "ledger":
            if ref not in self.ledger:
                return None
            block = ref.split(" ")[0]
            if block == "rule":
                return "The ledger's rule %s: %s" % (ref.split(" ")[1], self.ledger[ref]), "unknown", "a standing rule; nothing checks that it is kept"
            return ("%s: %s" % ("What takes months" if block == "months" else "Open work %s" % ref.split(" ")[1], self.ledger[ref]), "gap", "LEDGER.md, %s" % ("what takes months" if block == "months" else "open, in order"))
        if kind == "chair":
            if ref not in self.everything("chair"):
                return None
            named = sum(1 for c in self.candidates if any((n.get("chair") if isinstance(n, dict) else n) == ref for n in c.get("named_by") or []))
            sat = int(self.sat.get(ref) or 0)
            return "The red team's chair: " + plain(ref), "partial" if sat else "nothing", "sat %d times; named %d candidates" % (sat, named)
        if kind == "watch":
            if ref not in self.everything("watch"):
                return None
            w = self.watch.get(ref) or {}
            st = w.get("studies") or {}
            studies = ""
            if st.get("last_read"):
                studies = "%d new studies read from an open index of papers and %d readings kept, the last on %s%s; studies only, each reading made by one model and checked against the abstract by a second, read by no session" % (
                    int(st.get("read") or 0), int(st.get("kept") or 0), st["last_read"], "" if st.get("current") else " (it is old)")
            elif st.get("index"):
                studies = "its open index of papers has not been read yet"
            elif "studies" in w:
                studies = "no open index of studies answers what it asks"
            if not w.get("last_answered"):
                if st.get("last_read"):
                    return "The watch: " + plain(ref), "partial" if st.get("current") else "paper", "no free model searches the web; " + studies
                return "The watch: " + plain(ref), "nothing", "no free model has answered it with a search yet" + ("; " + studies if studies else "")
            return ("The watch: " + plain(ref), "partial" if w.get("current") else "paper",
                    "last answered on %s by %s, with %d addresses; one model's reading, read by no session%s%s" % (w["last_answered"], w.get("by"), len(w.get("found_at") or []), "" if w.get("current") else "; it is old",
                                                                                                                   "; " + studies if st.get("last_read") else ""))
        if kind == "workflow":
            if ref not in self.workflow:
                return None
            crons = self.workflow[ref]
            return "The workflow " + ref, "unknown", ("on a schedule (%s); the machine cannot see from inside whether it ran" % ", ".join(crons)) if crons else "started by hand only"
        return None


def read_lines(doc, world, machine=None):
    """Every line of the source with its text, state and figure filled; the faults of the source itself.

    `machine` is what the list's own nightly work proposed (pipeline_state/checklist_machine.json): lines, ties and questions
    that one model proposed and a different model confirmed. They are taken in after the lines written by hand, each marked
    with the two models, in the state "unknown"; a line a session threw out (`machine_lines_thrown_out` in the source) is not."""
    faults, lines = [], OrderedDict()
    domains = [d["id"] for d in doc.get("domains") or []]
    for item in doc.get("items") or []:
        id_ = item.get("id")
        if not id_ or id_ in lines or id_ in domains:
            faults.append("a line with no id of its own: %r" % (id_,))
            continue
        line = {"id": id_, "parent": item.get("parent"), "added": item.get("added"), "examined": item.get("examined"), "not_understood": list(item.get("not_understood") or []), "with": list(item.get("with") or [])}
        bound = item.get("bound")
        if bound:
            got = world.resolve(bound.get("kind"), bound.get("ref"))
            line["bound"] = dict(bound)
            if got:
                line["text"], line["state"], line["figure"] = got
            else:
                line["text"], line["state"], line["broken"] = item.get("text") or "%s %s" % (bound.get("kind"), bound.get("ref")), "unknown", True
        else:
            line["text"], line["state"] = item.get("text") or "", item.get("state") or "unknown"
            if line["state"] not in STATES:
                faults.append("%s has a state the list does not know: %r" % (id_, line["state"]))
                line["state"] = "unknown"
            if not line["text"]:
                faults.append("%s says nothing" % id_)
        if item.get("forecast"):
            line["forecast"] = dict(item["forecast"])
        for key in ("shown_by", "good_enough"):              # 14 December 2026: what shows a state written by hand; the written measure of 'good enough' (shield.py)
            if item.get(key):
                line[key] = item[key]
        lines[id_] = line
    thrown = set(doc.get("machine_lines_thrown_out") or [])
    for m in (machine or {}).get("lines") or []:
        id_ = m.get("id")
        if not id_ or id_ in lines or id_ in domains or id_ in thrown or m.get("parent") not in lines or not m.get("text"):
            continue                                        # the parent went, or a session threw the line out: the machine's line goes with it
        lines[id_] = {"id": id_, "parent": m["parent"], "text": m["text"], "state": "unknown", "added": m.get("added"), "examined": None, "not_understood": [], "with": [],
                      "machine": dict(m.get("by") or {}), "why": m.get("why"), **({"from": m["from"]} if m.get("from") else {})}
    for q in (machine or {}).get("questions") or []:
        if q.get("line") in lines and q.get("asks"):
            lines[q["line"]].setdefault("asked_by_the_machine", []).append(q["asks"])
    for t in (machine or {}).get("ties") or []:
        a, b = (list(t.get("between") or []) + [None, None])[:2]
        if t.get("kind") == "needs" and a in lines and b in lines and a != b and b not in lines[a]["with"]:
            lines[a]["with"].append(b)
            lines[a].setdefault("with_by_the_machine", []).append(b)
    for id_, line in lines.items():
        if line["parent"] not in lines and line["parent"] not in domains:
            faults.append("%s hangs under %r, which is not on the list" % (id_, line["parent"]))
        for w in line["with"]:
            if w not in lines:
                faults.append("%s is tied to %r, which is not on the list" % (id_, w))
        seen, at = set(), id_
        while at in lines and at not in seen:
            seen.add(at)
            at = lines[at]["parent"]
        line["domain"] = at if at in domains else None
        line["depth"] = len(seen)
    for name in ("ties_that_hold", "ties_that_do_not_fit"):
        for t in doc.get(name) or []:
            for id_ in t.get("between") or []:
                if id_ not in lines:
                    faults.append("%s names %r, which is not on the list" % (name, id_))
    for said in doc.get("the_owner_said") or []:
        for id_ in said.get("lines") or []:
            if id_ not in lines and id_ not in domains:
                faults.append("what the owner said on %s points at %r, which is not on the list" % (said.get("on"), id_))
        if not said.get("lines"):
            faults.append("what the owner said on %s is carried by no line: %s" % (said.get("on"), (said.get("says") or "")[:60]))
    for d in (doc.get("documents") or []) + (doc.get("outside_the_repository") or []):
        for id_ in d.get("lines") or []:
            if id_ not in lines and id_ not in domains:
                faults.append("the document %s points at %r, which is not on the list" % (d.get("file") or d.get("what"), id_))
    faults.extend(gap_faults(doc, lines, domains))
    return lines, faults


def gap_faults(doc, lines, domains=()):
    """What is wrong with the gaps as they are written (rule 20 of the ledger; the owner, 31 December 2026: "you need to define the gaps for me,
    and you need to define how you close them"; never "oops, I forgot": "that is why we built you a ledger").

    A gap says what is missing, how it is closed, when it counts as closed and whose it is; it stands on lines of the list; a wall has a name;
    a closed gap says the day and what closed it, and stays on the list. Nothing here judges whether a gap is true: that is read by name."""
    faults, seen = [], set()
    for g in doc.get("the_gaps") or []:
        if not isinstance(g, dict) or not g.get("id") or g.get("id") in seen:
            faults.append("a gap with no id of its own: %r" % ((g.get("id") if isinstance(g, dict) else g),))
            continue
        id_ = g["id"]
        seen.add(id_)
        for need in GAP_SAYS:
            if not str(g.get(need) or "").strip():
                faults.append("the gap %s does not say %s" % (id_, {"missing": "what is missing", "closes_by": "how it is closed", "closed_when": "when it counts as closed", "whose": "whose it is"}[need]))
        if g.get("state") not in GAP_STATES:
            faults.append("the gap %s has a state the list does not know: %r" % (id_, g.get("state")))
        if g.get("state") == "walled" and not str(g.get("wall") or "").strip():
            faults.append("the gap %s is called walled and names no wall" % id_)
        if g.get("state") == "closed" and not (g.get("closed_on") and str(g.get("closed_by") or "").strip()):
            faults.append("the gap %s is called closed and does not say the day and what closed it" % id_)
        if not g.get("opened"):
            faults.append("the gap %s does not say the day it was written" % id_)
        if not g.get("lines"):
            faults.append("the gap %s stands on no line of the list" % id_)
        if "piles" in g and not (isinstance(g["piles"], list) and all(isinstance(p, str) and p for p in g["piles"])):
            faults.append("the gap %s names its piles in a form the list does not read" % id_)
        for l in g.get("lines") or []:
            if l not in lines and l not in domains:
                faults.append("the gap %s points at %r, which is not on the list" % (id_, l))
    told = doc.get("told_the_owner_last")
    if told is not None and not (isinstance(told, dict) and told.get("on") and str(told.get("said") or "").strip()):
        faults.append("what the owner was told last does not say the day and what was said")
    return faults


def under_no_gap(doc, lines, at_nothing=(), piles=()):
    """What the machine's own records hold as open and no gap names (rule 20; the owner, 1 January 2027: "catch all the gaps, find them and close").

    Three kinds are read every night: a saying of the owner for which every line stands at nothing; a pile of work that waits (pipeline/returns.py);
    an open work of the ledger. A saying is under a gap that stands on one of its lines, on a line above one of them, or on its domain; a pile is
    under a gap that names it (`piles`); an open work is under a gap that stands on its own line. Nothing here judges a gap: it finds what has none,
    so that a session does not have to remember to look."""
    gaps = [g for g in doc.get("the_gaps") or [] if isinstance(g, dict) and g.get("id")]
    stands = {l for g in gaps for l in g.get("lines") or []}
    named = {p for g in gaps for p in g.get("piles") or []}

    def covered(i):
        seen = []
        while i and i in lines and i not in seen:
            seen.append(i)
            i = lines[i].get("parent")
        return bool(set(seen) & stands) or bool(seen and lines[seen[0]].get("domain") in stands)

    return OrderedDict([
        ("sayings_of_the_owner_at_nothing", [r["id"] for r in at_nothing or [] if isinstance(r, dict) and r.get("id") and not any(covered(l) for l in r.get("lines") or [])]),
        ("piles_that_wait", [p["key"] for p in piles or [] if isinstance(p, dict) and p.get("key") and int(p.get("waits") or 0) > 0 and p["key"] not in named]),
        ("open_works_of_the_ledger", [i for i, l in lines.items() if i.startswith("N.open.") and l.get("state") not in WORKS and i not in stands])])


def gaps_page(doc, long=False, unnamed=None):
    """The gaps as both pages give them: every gap that is not closed, whole, in the order they are worked; then the closed ones, each with its day.

    The page read in full gives what is missing, how it is closed and when it counts as closed. CHECKLIST.md adds what moved, by day, and what each stands on."""
    gaps = [g for g in doc.get("the_gaps") or [] if isinstance(g, dict) and g.get("id")]
    if not gaps:
        return []
    out = ["## The gaps, and how each is closed", "",
           "_Rule 20 of the ledger. Read first, with what the owner was told last. Work is named by the gap it closes; after every action what closed, moved or opened is written here "
           "(`the_gaps` in `pipeline_state/checklist.json`); an answer to the owner is these and nothing else. In the order they are worked. "
           "**open**: not built; **closing**: built, the record awaited; **walled**: the wall is named%s._" % ("" if long else " (how it is measured: `CHECKLIST.md`)"), ""]
    for g in gaps:
        if g.get("state") == "closed":
            continue
        head = "- **%s · %s · %s.** %s" % (g["id"], g.get("state"), str(g.get("whose") or "").rstrip("."), g.get("missing"))
        ways = " **Closes by:** %s **Closed when:** %s" % (g.get("closes_by"), g.get("closed_when"))
        wall = " **The wall:** %s" % g["wall"] if g.get("wall") else ""
        row = head + ways + wall if long or g.get("state") != "walled" else head + wall     # a wall is measured, not worked: the page read in full names it, and the long list says how it is measured and when it falls
        out.append(row)
        if long:
            if g.get("lines"):
                out.append("  - stands on: %s; written %s" % (", ".join(g["lines"]), g.get("opened")))
            for m in g.get("moved") or []:
                out.append("  - %s: %s" % (m.get("on"), m.get("says")))
    if unnamed is not None:                                 # found by the machine itself, every night: what is open in its own records and stands under no gap
        found = [(what, ids) for what, ids in (("sayings of the owner for which every line stands at nothing", unnamed.get("sayings_of_the_owner_at_nothing")),
                                               ("piles of work that wait", unnamed.get("piles_that_wait")), ("open works of the ledger", unnamed.get("open_works_of_the_ledger"))) if ids]
        out.append("")
        out.append("**Under no gap (read from the machine's own records this night):** " + (
            "; ".join("%s: %s" % (what, ", ".join(ids[:40]) + (" and %d more" % (len(ids) - 40) if len(ids) > 40 else "")) for what, ids in found) + ". Each is to be named by a gap, or a gap written for it."
            if found else "nothing: every saying of the owner at nothing, every pile that waits and every open work of the ledger is named by a gap."))
    closed = [g for g in gaps if g.get("state") == "closed"]
    if closed:
        out.append("")
        out.append("**Closed, and by what:**")
        for g in closed:
            out.append("- **%s** %s Closed on %s by: %s" % (g["id"], g.get("missing"), g.get("closed_on"), g.get("closed_by")))
    told = doc.get("told_the_owner_last")
    if isinstance(told, dict) and told.get("said"):
        out.append("")
        out.append("**What the owner was told last (%s):** %s" % (told.get("on"), told["said"]))
    out.append("")
    return out


def children_of(lines):
    kids = {}
    for id_, line in lines.items():
        kids.setdefault(line["parent"], []).append(id_)
    for k in kids:
        kids[k].sort(key=lambda i: (1 if "bound" in lines[i] else 0, (lines[i].get("bound") or {}).get("kind", ""), natural(i)))
    return kids


def under(id_, kids):
    out, stack = [], list(kids.get(id_) or [])
    while stack:
        at = stack.pop()
        out.append(at)
        stack.extend(kids.get(at) or [])
    return out


def not_on_the_list(doc, world, lines):
    """What exists and has no line: the list is closed only when this is empty."""
    bound = {}
    for line in lines.values():
        b = line.get("bound")
        if b:
            bound.setdefault(b["kind"], set()).add(b["ref"])
    out = OrderedDict()
    for kind in CLOSED_BY_SESSIONS + ("practice",):
        missing = [r for r in world.everything(kind) if r not in bound.get(kind, ())]
        if missing:
            out[kind] = missing
    named = {d.get("file") for d in doc.get("documents") or []}
    missing = [f for f in world.documents if f not in named]
    if missing:
        out["document"] = missing
    return out


def ties(doc, lines, machine=None):
    declared = OrderedDict()
    for id_, line in lines.items():
        for w in line["with"]:
            if w in lines and w != id_:
                declared.setdefault(frozenset((id_, w)), (id_, w))
    hold = OrderedDict((frozenset(t["between"]), t) for t in doc.get("ties_that_hold") or [] if len(t.get("between") or []) == 2)
    unfit = OrderedDict((frozenset(t["between"]), t) for t in doc.get("ties_that_do_not_fit") or [] if len(t.get("between") or []) == 2)
    for t in (machine or {}).get("ties") or []:              # a pull the machine proposed and a second model confirmed: shown as the machine's, beside the sessions'
        pair = list(t.get("between") or [])
        if t.get("kind") == "does_not_fit" and len(pair) == 2 and pair[0] in lines and pair[1] in lines and frozenset(pair) not in unfit and frozenset(pair) not in hold:
            unfit[frozenset(pair)] = {"between": pair, "why": t.get("why"), "found": t.get("added"), "machine": dict(t.get("by") or {})}
    open_ = [pair for key, pair in declared.items() if key not in hold and key not in unfit]
    tied = set(i for key in list(declared) + list(hold) + list(unfit) for i in key)
    ahead = []
    for a, b in open_:
        for x, y in ((a, b), (b, a)):
            if lines[x]["state"] in WORKS + PARTLY and lines[y]["state"] in NOT:
                ahead.append({"line": x, "state": lines[x]["state"], "waits_for": y, "whose_state_is": lines[y]["state"]})
    both = [list(pair) for pair in open_ if lines[pair[0]]["state"] not in NOT and lines[pair[1]]["state"] not in NOT]      # nobody wrote what makes it hold: a session, or the list's own work, is to look
    return {"declared": len(set(declared) | set(hold) | set(unfit)), "hold": list(hold.values()), "do_not_fit": list(unfit.values()), "open": open_, "ahead_of_their_partner": ahead, "tied": tied,
            "both_ends_work_at_least_in_part": both}


def rests_on(id_, lines, kids):
    """What a part of the product rests on: the lines it is tied to, and everything under them."""
    out = []
    for w in lines[id_]["with"]:
        if w in lines:
            for x in [w] + under(w, kids):
                if x not in out:
                    out.append(x)
    return out


def picture(doc, lines, world, day, history, machine=None, moved=None):
    kids = children_of(lines)
    t = ties(doc, lines, machine)
    hand = [l for l in lines.values() if "bound" not in l and "machine" not in l]
    by_machine = [l for l in lines.values() if "machine" in l]
    states = Counter(l["state"] for l in lines.values())
    never = [i for i, l in lines.items() if not l.get("examined")]
    stale = [i for i, l in lines.items() if l.get("examined") and (days_between(l["examined"], day) or 0) > STALE_AFTER]
    never = [i for i in never if "machine" not in lines[i]]
    one_line = [l["id"] for l in hand if not kids.get(l["id"]) and l["state"] not in WORKS and "forecast" not in l]
    silent = [l["id"] for l in hand if not kids.get(l["id"]) and l["state"] not in WORKS and not l["not_understood"] and "forecast" not in l]
    alone = [l["id"] for l in hand if l["id"] not in t["tied"]]
    reached = set()
    for start in [i for i, l in lines.items() if l["domain"] == "L"]:                # the launch leads to a line through a tie from any line of the launch, and to everything under that line
        reached.update(rests_on(start, lines, kids))
    unreached = [i for i in lines if i not in reached and lines[i]["domain"] != "L"]

    def stands(part):
        rest = [i for i in rests_on(part, lines, kids) if lines[i]["domain"] != "L"]
        count = Counter("works" if lines[i]["state"] in WORKS else "partly" if lines[i]["state"] in PARTLY else "not" for i in rest)
        hand_rest = [i for i in rest if "bound" not in lines[i]]
        return {"id": part, "says": lines[part]["text"], "state": lines[part]["state"], "rests_on": len(rest), "work": count["works"], "partly": count["partly"], "do_not": count["not"],
                "by_hand": len(hand_rest), "by_hand_that_do_not_work": sum(1 for i in hand_rest if lines[i]["state"] in NOT), "questions": sum(len(lines[i]["not_understood"]) for i in rest),
                "weakest": [i for i in hand_rest if lines[i]["state"] in ("unknown", "nothing")][:14]}

    parts = [stands(part) for part in kids.get(THE_PRODUCT) or []]
    gate = [stands(part) for part in kids.get(THE_GATE) or []]
    launch = list(kids.get(THE_PRODUCT) or []) + list(kids.get(THE_GATE) or [])
    the_shield = shield.measure(doc, lines, kids, t, moved or [], getattr(world, "root", "."), day, WORKS, PARTLY, launch)       # 14 December 2026: where the work leans (shield.py)
    domains = []
    for d in doc.get("domains") or []:
        mine = [l for l in lines.values() if l["domain"] == d["id"]]
        count = Counter("works" if l["state"] in WORKS else "partly" if l["state"] in PARTLY else "not" for l in mine)
        domains.append({"id": d["id"], "name": d["name"], "he": d.get("he"), "why": d.get("why"), "lines": len(mine), "by_hand": sum(1 for l in mine if "bound" not in l), "work": count["works"], "partly": count["partly"],
                        "do_not": count["not"], "questions": sum(len(l["not_understood"]) for l in mine), "share_that_does_not_work": round(count["not"] / len(mine), 2) if mine else None,
                        "not_reached_from_the_launch": sum(1 for i in unreached if lines[i]["domain"] == d["id"])})
    forecasts = []
    for l in lines.values():
        f = l.get("forecast")
        if f:
            forecasts.append({"id": l["id"], "says": l["text"], "by": f.get("by"), "probability": f.get("probability"), "made": f.get("made"), "basis": f.get("basis"), "came_true": f.get("came_true"),
                              "due": bool(f.get("by") and f["by"] <= day and f.get("came_true") is None)})
    forecasts.sort(key=lambda f: f.get("by") or "")
    missing = not_on_the_list(doc, world, lines)
    docs = doc.get("documents") or []
    waiting = [c.get("id") for c in world.candidates if c.get("id") not in world.judged]
    now = {"lines": len(lines), "by_hand": len(hand), "by_the_machine": len(by_machine), "questions": sum(len(l["not_understood"]) for l in lines.values()),
           "questions_by_the_machine": sum(len(l.get("asked_by_the_machine") or []) for l in lines.values()), "ties": t["declared"], "hold": len(t["hold"]), "do_not_fit": len(t["do_not_fit"]),
           "the_owner_said": len(doc.get("the_owner_said") or [])}
    past = [h for h in history if h.get("day") != day]
    before = past[-1] if past else None
    grew_on = None
    for a, b in zip(history, history[1:]):
        if b.get("lines", 0) > a.get("lines", 0):
            grew_on = b.get("day")
    if history and history[-1].get("day") == day and before and history[-1].get("lines", 0) > before.get("lines", 0):
        grew_on = day
    out = OrderedDict()
    out["lines"] = len(lines)
    out["written_by_hand"] = len(hand)
    out["counted_by_the_machine"] = len(lines) - len(hand) - len(by_machine)
    out["proposed_by_the_machine_and_confirmed_by_a_second_model"] = len(by_machine)
    out["by_state"] = OrderedDict((s, states.get(s, 0)) for s in STATES)
    out["work"], out["partly"], out["do_not_work"] = sum(states[s] for s in WORKS), sum(states[s] for s in PARTLY), sum(states[s] for s in NOT)
    out["questions_nobody_has_answered"] = now["questions"]
    out["questions_asked_by_the_machine"] = now["questions_by_the_machine"]
    out["never_gone_over_by_a_session"] = len(never)
    out["gone_over_more_than_%d_days_ago" % STALE_AFTER] = len(stale)
    out["still_one_line"] = len(one_line)
    out["say_nothing_of_what_is_not_understood"] = len(silent)
    out["ties"] = OrderedDict((("declared", t["declared"]), ("hold_with_what_made_them_hold", len(t["hold"])), ("do_not_fit", len(t["do_not_fit"])), ("open", len(t["open"])),
                               ("a_line_ahead_of_the_line_it_needs", len(t["ahead_of_their_partner"])), ("both_ends_work_at_least_in_part_and_nobody_wrote_what_holds_them", len(t["both_ends_work_at_least_in_part"])),
                               ("lines_by_hand_tied_to_nothing", len(alone)), ("do_not_fit_proposed_by_the_machine", sum(1 for x in t["do_not_fit"] if x.get("machine")))))
    out["not_reached_from_the_launch"] = len(unreached)
    out["forecasts"] = OrderedDict((("made", len(forecasts)), ("due", sum(1 for f in forecasts if f["due"])), ("next_due", next((f["by"] for f in forecasts if f["came_true"] is None and not f["due"]), None))))
    out["what_the_owner_said"] = now["the_owner_said"]
    out["documents"] = OrderedDict((("in_the_repository", len(world.documents)), ("read_for_this_list", sum(1 for d in docs if d.get("read_for_this_list") is True)),
                                    ("never_read_for_this_list", sum(1 for d in docs if d.get("read_for_this_list") is False)), ("made_by_the_machine", sum(1 for d in docs if d.get("made_by_the_machine"))),
                                    ("outside_the_repository_never_read", sum(1 for d in doc.get("outside_the_repository") or [] if d.get("read_for_this_list") is False))))
    out["not_on_the_list"] = OrderedDict((k, len(v)) for k, v in missing.items())
    out["bound_to_something_that_is_gone"] = sum(1 for l in lines.values() if l.get("broken"))
    out["red_team_candidates_waiting_for_a_judgement"] = len(waiting)
    work = (machine or {}).get("nights") or []
    out["the_list_works_on_itself"] = OrderedDict((("nights_it_worked", len(work)), ("last_worked_on", work[-1].get("day") if work else None),
                                                   ("lines_it_has_gone_over", len((machine or {}).get("visited") or {})), ("documents_it_has_read", len((machine or {}).get("documents") or {})),
                                                   ("red_team_candidates_it_judged", len((machine or {}).get("candidates_judged") or {})),
                                                   ("times_its_checker_failed_the_control", sum(int(n.get("control_failed") or 0) for n in work))))
    outside = [r for r in world.read_outside if r.get("touches") in lines]
    out["read_outside"] = OrderedDict((("subjects_of_the_watch", len(world.everything("watch"))), ("answered_by_a_search", sum(1 for w in world.watch.values() if w.get("last_answered"))),
                                       ("read_in_studies", sum(1 for w in world.watch.values() if (w.get("studies") or {}).get("last_read"))),
                                       ("no_open_index_answers", sum(1 for w in world.watch.values() if "studies" in w and not (w.get("studies") or {}).get("index"))),
                                       ("readings_kept", len(outside)), ("against_a_line", sum(1 for r in outside if r.get("how") == "against")), ("about_something_the_list_lacks", sum(1 for r in outside if r.get("how") == "new")),
                                       ("lines_a_reading_bears_on", len({r["touches"] for r in outside}))))
    recent = [m for m in (moved or []) if (days_between(m.get("day") or day, day) or 0) <= 7]
    out["moved_in_the_last_7_days"] = OrderedDict((k, sum(1 for m in recent if m.get("how") == k)) for k in ("better", "worse", "new", "gone"))
    out["shield"] = shield.numbers(the_shield)
    out["grew_by"] = (now["lines"] - before["lines"]) if before else None
    out["since"] = before["day"] if before else None
    out["last_grew_on"] = grew_on
    out["days_since_it_grew"] = days_between(grew_on, day) if grew_on else None
    detail = {"parts": parts, "gate": gate, "by_machine": [l["id"] for l in by_machine], "moved": list(moved or []), "domains": domains, "forecasts": forecasts, "missing": missing, "ties": t, "never": never, "stale": stale, "one_line": one_line, "silent": silent, "alone": alone, "unreached": unreached,
              "waiting": waiting, "now": now, "read_outside": outside, "shield": the_shield}
    return out, detail


def box(line):
    return "[%s]" % MARK.get(line["state"], " ")


def markdown(doc, lines, pic, detail, faults, day):
    kids = children_of(lines)
    w = []
    add = w.append
    add("# The checklist")
    add("")
    add("*Written by the machine on %s from `pipeline_state/checklist.json`. Do not edit this file: add to the source, and the night writes this again.*" % day)
    add("")
    add(doc.get("what_this_is") or "")
    add("")
    add("## How to use it (rule 14 of the ledger)")
    add("")
    for n, step in enumerate(doc.get("how_to_use") or [], 1):
        add("%d. %s" % (n, step))
    add("")
    if doc.get("how_it_grows_by_itself"):
        add("## How the list works on itself, with no session")
        add("")
        for n, step in enumerate(doc["how_it_grows_by_itself"], 1):
            add("%d. %s" % (n, step))
        add("")
    w.extend(gaps_page(doc, long=True, unnamed=detail.get("under_no_gap")))
    add("## The product, as the owner defined it")
    add("")
    if THE_PRODUCT in lines:
        add("**%s**" % lines[THE_PRODUCT]["text"])
        add("")
        for title, rows in (("Part of the product", detail["parts"]), ("Condition of the launch gate", detail["gate"])):
            add("| %s | Rests on | Do not work | In part | Work | Questions | Lines by hand under it that nobody examined or where nothing exists |" % title)
            add("| --- | --- | --- | --- | --- | --- | --- |")
            for p in rows:
                add("| **%s** %s | %d lines | %d | %d | %d | %d | %s |" % (p["id"], p["says"], p["rests_on"], p["do_not"], p["partly"], p["work"], p["questions"], ", ".join(p["weakest"]) or ("nothing is tied to it" if not p["rests_on"] else "none")))
            add("")
    w.extend(shield.page(detail["shield"], lines))
    add("## The picture on %s" % day)
    add("")
    add("- **%d lines**: %d written by hand, %d counted by the machine, %d proposed by the machine and confirmed by a second model. %s" % (pic["lines"], pic["written_by_hand"], pic["counted_by_the_machine"],
        pic["proposed_by_the_machine_and_confirmed_by_a_second_model"],
        ("The list grew by %d since %s." % (pic["grew_by"], pic["since"])) if pic["grew_by"] else "The list has not grown since %s." % pic["since"] if pic["since"] else "This is its first count."))
    add("- **%d do not work, %d work in part, %d work.** By state: %s." % (pic["do_not_work"], pic["partly"], pic["work"], ", ".join("%s %d" % (s, n) for s, n in pic["by_state"].items() if n)))
    add("- **%d questions nobody has answered** are written on the lines by sessions; %d more were asked by the machine." % (pic["questions_nobody_has_answered"], pic["questions_asked_by_the_machine"]))
    wk, mv = pic["the_list_works_on_itself"], pic["moved_in_the_last_7_days"]
    add("- **The list works on itself:** %s In the last seven days %d lines moved up, %d fell back, %d are new, %d are gone." % (
        ("%d nights so far, the last on %s; %d lines gone over, %d documents read, %d of the red team's candidates judged; its checker failed the control %d times." % (
            wk["nights_it_worked"], wk["last_worked_on"], wk["lines_it_has_gone_over"], wk["documents_it_has_read"], wk["red_team_candidates_it_judged"], wk["times_its_checker_failed_the_control"]))
        if wk["nights_it_worked"] else "it has not worked a night yet.", mv["better"], mv["worse"], mv["new"], mv["gone"]))
    t = pic["ties"]
    add("- **Ties: %d declared. %d hold, with what made them hold. %d do not fit. %d are open.** In %d of the open ones a line is ahead of the line it needs. %d lines written by hand are tied to nothing." %
        (t["declared"], t["hold_with_what_made_them_hold"], t["do_not_fit"], t["open"], t["a_line_ahead_of_the_line_it_needs"], t["lines_by_hand_tied_to_nothing"]))
    if pic["not_reached_from_the_launch"]:
        add("- **%d lines are reached by no line of the launch**: nothing says which part of the product or which condition of the gate they serve.%s" % (pic["not_reached_from_the_launch"],
            " They are: %s." % ", ".join(detail["unreached"][:40]) if len(detail["unreached"]) <= 40 else ""))
    else:
        add("- **Every line is reached from a line of the launch.** That says which part of the product or which condition of the gate a line serves. It does not say that the tie holds.")
    add("- **%d lines were never gone over by a session**; %d were gone over more than %d days ago; %d are still one line; %d say nothing of what is not understood." %
        (pic["never_gone_over_by_a_session"], pic["gone_over_more_than_%d_days_ago" % STALE_AFTER], STALE_AFTER, pic["still_one_line"], pic["say_nothing_of_what_is_not_understood"]))
    d = pic["documents"]
    add("- **Documents: %d in the repository; %d read for this list, %d never read for it, %d made by the machine.** Outside the repository %d were never read for it." %
        (d["in_the_repository"], d["read_for_this_list"], d["never_read_for_this_list"], d["made_by_the_machine"], d["outside_the_repository_never_read"]))
    ro = pic["read_outside"]
    add("- **From outside: of the watch's %d subjects, %d were answered by a search of the web, %d are read in studies, and no open index answers %d.** %d readings of studies are kept, bearing on %d lines: %d speak against a line, %d are about something the list lacks." %
        (ro["subjects_of_the_watch"], ro["answered_by_a_search"], ro["read_in_studies"], ro["no_open_index_answers"], ro["readings_kept"], ro["lines_a_reading_bears_on"], ro["against_a_line"], ro["about_something_the_list_lacks"]))
    f = pic["forecasts"]
    add("- **Forecasts: %d made, %d due.**%s" % (f["made"], f["due"], " The next comes due on %s." % f["next_due"] if f["next_due"] else ""))
    add("- **The red team: %d candidates wait for a judgement.**" % pic["red_team_candidates_waiting_for_a_judgement"])
    if pic["not_on_the_list"]:
        add("- **Not on the list** (the list is not closed): " + "; ".join("%s: %s" % (plain(k), ", ".join(map(str, detail["missing"][k][:12])) + (" and %d more" % (len(detail["missing"][k]) - 12) if len(detail["missing"][k]) > 12 else ""))
                                                                              for k in pic["not_on_the_list"]) + ".")
    else:
        add("- **Nothing the machine counts and no document of the repository is missing from the list.** What was said and never written down cannot be checked this way.")
    if pic["bound_to_something_that_is_gone"]:
        add("- **%d lines are bound to something that is gone:** %s." % (pic["bound_to_something_that_is_gone"], ", ".join(i for i, l in lines.items() if l.get("broken"))))
    if faults:
        add("- **The source has %d faults:** %s" % (len(faults), "; ".join(faults[:20])))
    add("")
    add("### The domains, weakest first")
    add("")
    add("| Domain | Lines | By hand | Do not work | Partly | Work | Questions | Not reached from the launch |")
    add("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for dm in sorted(detail["domains"], key=lambda x: (-(x["share_that_does_not_work"] or 0), x["id"])):
        add("| **%s** %s | %d | %d | %d (%d%%) | %d | %d | %d | %d |" % (dm["id"], dm["name"], dm["lines"], dm["by_hand"], dm["do_not"], round(100 * (dm["share_that_does_not_work"] or 0)), dm["partly"], dm["work"], dm["questions"],
                                                                     dm["not_reached_from_the_launch"]))
    add("")
    add("## Where the ties do not fit (%d)" % len(detail["ties"]["do_not_fit"]))
    add("")
    for tie in detail["ties"]["do_not_fit"]:
        a, b = tie["between"]
        add("- **%s ↔ %s.** %s *(%s: %s. %s: %s. Found %s%s.)*" % (a, b, tie.get("why") or "", a, lines[a]["text"], b, lines[b]["text"], tie.get("found") or "",
                                                                    ("; proposed by %s and confirmed by %s, no session has looked at it" % (tie["machine"].get("proposed"), tie["machine"].get("confirmed"))) if tie.get("machine") else ""))
    add("")
    add("## Ties that hold, and what made them hold (%d)" % len(detail["ties"]["hold"]))
    add("")
    for tie in detail["ties"]["hold"]:
        a, b = tie["between"]
        add("- **%s ↔ %s.** %s *(since %s)*" % (a, b, tie.get("what_made_it") or "", tie.get("since") or ""))
    add("")
    add("Every other tie is open: %d of them. A tie is not taken to hold because both of its ends look well." % len(detail["ties"]["open"]))
    add("")
    if detail["ties"]["ahead_of_their_partner"]:
        add("### A line ahead of the line it needs (%d)" % len(detail["ties"]["ahead_of_their_partner"]))
        add("")
        for x in detail["ties"]["ahead_of_their_partner"]:
            add("- **%s** (%s) needs **%s** (%s): %s ← %s" % (x["line"], x["state"], x["waits_for"], x["whose_state_is"], lines[x["line"]]["text"], lines[x["waits_for"]]["text"]))
        add("")
    if detail["moved"]:
        add("## What moved (the newest first)")
        add("")
        for m in list(reversed(detail["moved"]))[:60]:
            what = lines[m["id"]]["text"] if m["id"] in lines else ""
            add("- %s · **%s** %s%s%s" % (m["day"], m["id"], {"better": "moved up", "worse": "fell back", "changed": "changed", "new": "is new", "gone": "is gone"}[m["how"]],
                                          (": %s → %s" % (m.get("from"), m.get("to"))) if m.get("from") and m.get("to") else (" (by %s)" % m["by"]) if m.get("by") else "", (". " + what) if what else ""))
        add("")
    if detail.get("read_outside"):
        add("## What the watch read outside (%d readings of studies; the newest first)" % len(detail["read_outside"]))
        add("")
        add("Each is one model's reading of one abstract, checked against it by a second model, read by no session. A lead, never a fact. Those that speak against a line and those about something the list lacks come first.")
        add("")
        order = {"against": 0, "new": 1, "supports": 2}
        for r in sorted(detail["read_outside"], key=lambda r: order.get(r.get("how"), 3))[:40]:
            add("- %s · %s · **%s %s** · %s *(%s, %s; %s)*" % (r.get("on"), plain(r.get("subject") or ""), {"against": "against", "new": "new under", "supports": "supports"}.get(r.get("how"), "bears on"), r["touches"], r.get("says"),
                                                         r.get("title"), r.get("published"), r.get("address")))
        add("")
    add("## Forecasts")
    add("")
    add("| Line | By | Chance | What is forecast | Came true |")
    add("| --- | --- | --- | --- | --- |")
    for fc in detail["forecasts"]:
        add("| %s | %s | %s | %s | %s |" % (fc["id"], fc["by"], ("%d%%" % round(100 * fc["probability"])) if fc.get("probability") is not None else "", fc["says"],
                                         "**due: to be scored**" if fc["due"] else "not yet due" if fc["came_true"] is None else "yes" if fc["came_true"] else "no"))
    add("")
    add("## The documents")
    add("")
    for dd in doc.get("documents") or []:
        how = "made by the machine" if dd.get("made_by_the_machine") else "read for this list" if dd.get("read_for_this_list") else "**never read for this list**"
        add("- `%s`: %s; carried by %s%s" % (dd["file"], how, ", ".join(dd.get("lines") or []), ". " + dd["note"] if dd.get("note") else ""))
    for dd in doc.get("outside_the_repository") or []:
        add("- %s, %s: %s; carried by %s%s" % (dd.get("where"), dd.get("what"), "read for this list" if dd.get("read_for_this_list") else "**never read for this list**", ", ".join(dd.get("lines") or []),
                                                ". " + dd["note"] if dd.get("note") else ""))
    add("")
    add("## What the owner said, and the lines that carry it (%d)" % len(doc.get("the_owner_said") or []))
    add("")
    for said in doc.get("the_owner_said") or []:
        add("- %s · %s → %s" % (said.get("on"), said.get("says"), ", ".join(said.get("lines") or [])))
    add("")
    add("## The lines")
    add("")
    add("`[x]` works (the machine makes it every night for all, or people confirmed it, or a rule that is kept) · `[~]` in part · `[ ]` does not work yet (nobody examined it, nothing exists, on paper only, or a named gap)")
    add("")

    def write(id_, depth):
        line = lines[id_]
        pad = "  " * depth
        tail = " — *%s*" % line["state"] + ("; %s" % line["figure"] if line.get("figure") else "") + (" **(what it was bound to is gone)**" if line.get("broken") else "")
        if line.get("forecast"):
            tail += "; forecast for %s at %d%%" % (line["forecast"].get("by"), round(100 * (line["forecast"].get("probability") or 0)))
        if "machine" in line:
            tail += "; proposed by %s, confirmed by %s, %s; no session has looked at it" % (line["machine"].get("proposed") or "a model", line["machine"].get("confirmed") or "a second model", line.get("added") or "")
            if line.get("from"):
                tail += "; from the red team's %s" % line["from"]
        add("%s- %s **%s** %s%s" % (pad, box(line), id_, line["text"], tail))
        for q in line["not_understood"]:
            add("%s  - ? %s" % (pad, q))
        for q in line.get("asked_by_the_machine") or []:
            add("%s  - ? (the machine asks) %s" % (pad, q))
        if line["with"]:
            add("%s  - with: %s" % (pad, ", ".join(line["with"])))
        fold(kids.get(id_) or [], depth + 1)

    def fold(children, depth):
        """Lines written by hand in full; a long run of lines the machine counts, of one kind under one parent, as one line (each is whole in public/catalog/checklist.json)."""
        runs = OrderedDict()
        for kid in children:
            runs.setdefault((lines[kid].get("bound") or {}).get("kind"), []).append(kid)
        for kind, run_ in runs.items():
            if kind is None or len(run_) <= FOLD_AFTER:
                for kid in run_:
                    write(kid, depth)
                continue
            count = Counter("x" if lines[i]["state"] in WORKS else "~" if lines[i]["state"] in PARTLY else " " for i in run_)
            weak = [plain(lines[i]["bound"]["ref"]) for i in run_ if lines[i]["state"] in NOT]
            add("%s- %d lines counted by the machine (%s): %d do not work, %d in part, %d work.%s" % ("  " * depth, len(run_), kind, count[" "], count["~"], count["x"],
                (" Those that do not: %s." % "; ".join(weak[:60]) + (" and %d more." % (len(weak) - 60) if len(weak) > 60 else "")) if weak else ""))

    by_domain = {dm["id"]: dm for dm in detail["domains"]}
    for d0 in doc.get("domains") or []:
        dm = by_domain.get(d0["id"]) or {}
        add("### %s. %s" % (d0["id"], d0["name"]))
        add("")
        add("%s *%d lines: %d do not work, %d in part, %d work; %d questions.*" % (d0.get("why") or "", dm.get("lines", 0), dm.get("do_not", 0), dm.get("partly", 0), dm.get("work", 0), dm.get("questions", 0)))
        add("")
        fold(kids.get(d0["id"]) or [], 0)
        add("")
    return "\n".join(w).rstrip() + "\n"


def headline(text, limit=None):
    """A line as the page gives it: whole, or its first LINE_ON_THE_PAGE characters cut at a word. Every line is on the page; the long tail of a long line is in CHECKLIST.md."""
    text, limit = str(text or ""), limit or LINE_ON_THE_PAGE
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:( ") + " …"


def first_words(text):
    """A line by its first words, cut at a word: how the page named a line of which nothing exists, from 22 to 31 December 2026. The page now gives such lines by what they are called."""
    text = str(text or "").strip()
    if len(text) <= FIRST_WORDS:
        return text.rstrip(".")
    return text[:FIRST_WORDS].rsplit(" ", 1)[0].rstrip(",;:( ") + " …"


def whole(doc, lines, pic, detail, day):
    """What the product is for, and every line kept by hand with its state, on one page made to be read IN FULL at the start of every session.

    The owner, 16 December 2026: "we have the checklist and we have the vision, and every time we talk you go back there, read it in full"
    and draw from it "how the vision can be brought closer to the product". The rule that the list is read first, all of it, stood since
    13 December (rule 14) while CHECKLIST.md grew to 325,000 characters, and what a session read before an answer was its top (X15.21).
    This page leaves out what is not understood about each line (CHECKLIST.md keeps it) and gives the lines the machine counts as counts.
    Its length is counted every night against WHOLE_LIMIT."""
    from .purpose import PURPOSE
    out = []
    add = out.append
    add("# Dance Atlas: what it is for, and the whole list")
    add("")
    add("_The machine wrote this page on %s from `pipeline/purpose.py` and `pipeline_state/checklist.json`. It is made to be read in full at the start of every session (`LEDGER.md`, rule 19): "
        "first what the product is for, then every line of the list kept by hand, with its state. Having read it, the session says, unasked, what brings the product closer to the vision. "
        "Nothing here is written by hand. The longer copies: `LEDGER.md`, \"What this is for\"; `CHECKLIST.md`, every line with what is not understood about it._" % day)
    add("")
    add("## What it is for")
    add("")
    add("_%s._" % str(PURPOSE.get("said_by") or "the owner").rstrip("."))
    add("")
    for key, says in PURPOSE.items():
        if key in ("said_by", "read_more"):
            continue
        title = key.replace("_", " ").capitalize().replace("bdf", "BDF")
        if isinstance(says, (list, tuple)):
            add("**%s**" % title)
            for s in says:
                add("- %s" % s)
        else:
            add("**%s.** %s" % (title, says))
        add("")
    out.extend(gaps_page(doc, unnamed=detail.get("under_no_gap")))
    by_hand = [l for l in lines.values() if not l.get("bound") and not l.get("machine")]
    counted = [l for l in lines.values() if l.get("bound")]
    proposed = [l for l in lines.values() if l.get("machine")]
    three = lambda ls: (sum(1 for l in ls if l["state"] in WORKS), sum(1 for l in ls if l["state"] in PARTLY), sum(1 for l in ls if l["state"] in NOT))
    add("## The product as it stands")
    add("")
    if THE_PRODUCT in lines:
        add(lines[THE_PRODUCT]["text"])
        add("")
    add("| part | state | lines it rests on | work | in part | do not |")
    add("|---|---|---|---|---|---|")
    for p in detail.get("parts") or []:
        add("| **%s** %s | %s | %d | %d | %d | %d |" % (p["id"], p["says"], p["state"], p["rests_on"], p["work"], p["partly"], p["do_not"]))
    add("")
    links = ((detail.get("shield") or {}).get("weakest_links") or {}).get("first") or []
    if links:
        add("The weakest links: the lines where nothing exists that the most of the launch rests on.")
        for x in links[:10]:
            add("- **%s** %s (%d parts of the launch rest on it)" % (x["id"], x["says"], x["the_launch_rests_on_it_in"]))
        add("")
    if detail.get("road"):
        add("## The road from crumbs to the agent")
        add("")
        add("_Counted every night by `places` from the map kept by hand (`pipeline_state/places.json`). An answer to the owner says these four first (rule 14)._")
        add("")
        for n, says in enumerate(detail["road"]):
            add("%d. %s" % (n + 1, says))
        add("")
    if detail.get("walls") and not doc.get("the_gaps"):   # 31 December 2026: the gaps carry the walls, each with its name and whose it is to move (rule 20)
        add("**The walls, and whose each is to move**")
        for wall in detail["walls"]:
            add("- %s _%s_" % (wall.get("wall"), str(wall.get("whose") or "").capitalize()))
        add("")
    add("## What moved in the last seven days")
    add("")
    add(", ".join("%s: %d" % (how, n) for how, n in (pic.get("moved_in_the_last_7_days") or {}).items()) or "nothing")
    recent = [m for m in reversed(detail.get("moved") or []) if m.get("how") in ("better", "worse") and days_between(m.get("day"), day) is not None and days_between(m.get("day"), day) <= 7]
    fell = [m for m in recent if m.get("how") == "worse"]      # 31 December 2026: the page writes out the lines that fell back (each is a gap opening); those that rose are counted
    for m in fell[:MOVED_ON_THE_PAGE]:
        add("- %s: **%s** from %s to %s (%s)" % (m["how"], m["id"], m.get("from"), m.get("to"), m.get("day")))
    if len(recent) > len(fell[:MOVED_ON_THE_PAGE]):
        add("- and %d more: `CHECKLIST.md` has each" % (len(recent) - len(fell[:MOVED_ON_THE_PAGE])))
    add("")
    add("## What waits for a session")
    add("")
    add("- Lines the machine proposed and a second model confirmed, to be adopted or thrown out by a session: %d." % len(proposed))
    for l in proposed[:PROPOSED_ON_THE_PAGE]:
        add("  - **%s** %s" % (l["id"], headline(l["text"])))
    if len(proposed) > PROPOSED_ON_THE_PAGE:
        add("  - and %d more: `CHECKLIST.md` has each" % (len(proposed) - PROPOSED_ON_THE_PAGE) if PROPOSED_ON_THE_PAGE else "  - `CHECKLIST.md` has each (the gaps say who judges them)")
    waiting = detail.get("waiting")
    add("- Candidates of the red team waiting for a judgement: %d." % (len(waiting) if isinstance(waiting, (list, tuple)) else int(waiting or 0)))
    add("- Lines never gone over by a session: %d." % int(pic.get("never_gone_over_by_a_session") or 0))
    open_questions = [q for q in doc.get("asked_of_the_owner") or [] if isinstance(q, dict) and not q.get("answered")]
    if open_questions:
        add("- What only the owner can decide, and is not decided:")
        for q in open_questions:
            add("  - **%s** %s (%s)" % (q.get("id"), q.get("asks"), "put to him on %s, no answer" % q["put_to_him"] if q.get("put_to_him") else "never put to him"))
    add("")
    add("## Every line kept by hand (%d), by domain" % len(by_hand))
    add("")
    add("`[x]` works (made every night, shown, or a rule kept), `[~]` works in part, `[ ]` does not work, is on paper only, or is not known. "
        "A line longer than %d characters (one of which nothing exists or is known: %d) is cut here at a word and ends in …; `CHECKLIST.md` has it whole. "
        "Lines that work, stand side by side under one line and have nothing beneath them are given together, by what they are called. "
        "Lines of which nothing exists or nothing is known, standing the same way, are given together too, by what they are called "
        "(31 December 2026: their first words gave way to the gaps above, which say which of them are worked now): "
        "read the domain in `CHECKLIST.md`, in full, before working in it." % (LINE_ON_THE_PAGE, NOT_MADE_ON_THE_PAGE))
    parents = {l.get("parent") for l in by_hand if l.get("parent")}
    folds = lambda l: l["state"] in WORKS and l["id"] not in parents and bool(l.get("parent"))
    blank = lambda l: l["state"] in NOT_MADE and l["id"] not in parents and bool(l.get("parent"))
    add("")
    for d in doc.get("domains") or []:
        theirs = sorted((l for l in by_hand if l.get("domain") == d.get("id")), key=lambda l: natural(l["id"]))
        if not theirs:
            continue
        add("### %s. %s (%d lines: %d work, %d in part, %d do not)" % ((d.get("id"), d.get("name"), len(theirs)) + three(theirs)))
        k = 0
        while k < len(theirs):
            l = theirs[k]
            indent = "  " * max(0, min(4, int(l.get("depth") or 1) - 1))
            run_ = [l]
            while folds(l) and k + len(run_) < len(theirs) and folds(theirs[k + len(run_)]) and theirs[k + len(run_)].get("parent") == l.get("parent"):
                run_.append(theirs[k + len(run_)])
            if len(run_) >= FOLD_FROM:
                add("%s- [x] %s (%d lines that work)" % (indent, " ".join("**%s**" % x["id"] for x in run_), len(run_)))
                k += len(run_)
                continue
            run_ = [l]
            while blank(l) and k + len(run_) < len(theirs) and blank(theirs[k + len(run_)]) and theirs[k + len(run_)].get("parent") == l.get("parent"):
                run_.append(theirs[k + len(run_)])
            if len(run_) >= FOLD_FROM:
                add("%s- [ ] %s (%d lines of which nothing exists or is known)" % (indent, " ".join("**%s**" % x["id"] for x in run_), len(run_)))
                k += len(run_)
                continue
            add("%s- %s **%s** %s" % (indent, box(l), l["id"], headline(l["text"], NOT_MADE_ON_THE_PAGE if l["state"] in NOT_MADE else None)))
            k += 1
        add("")
    add("## The lines the machine counts (%d), by kind" % len(counted))
    add("")
    add("Each is bound to a thing the machine makes or keeps (a stage of the night, a subject of study, a hole, an open item of the ledger) and takes its state from it. `CHECKLIST.md` writes each one out.")
    kinds = OrderedDict()
    for l in counted:
        kinds.setdefault(l["bound"]["kind"], []).append(l)
    for kind, ls in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
        add("- `%s`: %d lines: %d work, %d in part, %d do not" % ((kind, len(ls)) + three(ls)))
    add("")
    text = "\n".join(out)
    return text + "\n_This page is %d characters long. The limit a session chose for it is %d: past that, it is no longer read in full by rule, and the page or the limit has to change._\n" % (len(text), WHOLE_LIMIT)


def run(root="."):
    from .common import Report, jload, today
    rep = Report("checklist")
    day = today()
    doc = jread(os.path.join(root, *SOURCE))
    cat = os.path.join(root, "public", "catalog")
    if not isinstance(doc, dict) or not doc.get("items"):
        rep.note("no checklist is kept yet (pipeline_state/checklist.json): nothing written")
        return rep.finish()
    world = World(root)
    machine = jread(os.path.join(root, *MACHINE), {}) or {}
    lines, faults = read_lines(doc, world, machine)
    state_path = os.path.join(root, "pipeline_state", "checklist_state.json")
    state = jread(state_path, {}) or {}
    history = list(state.get("history") or [])
    now_states = OrderedDict((i, l["state"]) for i, l in lines.items())
    moved = (list(state.get("moved") or []) + moves(state.get("states"), lines, day))[-MOVES_KEPT:]
    _, first = picture(doc, lines, world, day, history, machine, moved)
    entry = dict(first["now"], day=day)
    if history and history[-1].get("day") == day:
        history[-1] = entry
    elif not history or {k: v for k, v in history[-1].items() if k != "day"} != first["now"]:
        history.append(entry)
    history = history[-400:]
    pic, detail = picture(doc, lines, world, day, history, machine, moved)
    detail["under_no_gap"] = under_no_gap(doc, lines, ((detail.get("shield") or {}).get("what_he_said") or {}).get("at_nothing"),
                                           (jread(os.path.join(root, "pipeline_state", "returns.json"), {}) or {}).get("the_piles"))
    kept = {"history": history, "states": now_states, "moved": moved}
    if kept != {"history": state.get("history") or [], "states": state.get("states"), "moved": state.get("moved") or []}:
        os.makedirs(os.path.dirname(state_path), exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump(kept, fh, ensure_ascii=False, indent=1)
    t = detail["ties"]
    out = OrderedDict()
    out["contract"] = CONTRACT
    out["what_this_is"] = doc.get("what_this_is")
    out["how_to_use"] = doc.get("how_to_use")
    out["states"] = doc.get("states")
    out["the_product"] = {"says": lines[THE_PRODUCT]["text"] if THE_PRODUCT in lines else None, "parts": detail["parts"]}
    out["the_launch_gate"] = {"says": lines[THE_GATE]["text"] if THE_GATE in lines else None, "conditions": detail["gate"]}
    out["picture"] = pic
    out["shield"] = detail["shield"]
    out["domains"] = sorted(detail["domains"], key=lambda x: (-(x["share_that_does_not_work"] or 0), x["id"]))
    out["ties"] = {"that_do_not_fit": t["do_not_fit"], "that_hold": t["hold"], "open": [list(p) for p in t["open"]], "a_line_ahead_of_the_line_it_needs": t["ahead_of_their_partner"],
                   "both_ends_work_at_least_in_part_and_nobody_wrote_what_holds_them": t["both_ends_work_at_least_in_part"]}
    out["what_moved"] = list(reversed(moved))[:200]
    out["forecasts"] = detail["forecasts"]
    out["not_on_the_list"] = detail["missing"]
    out["faults_of_the_source"] = faults
    out["to_go_over"] = {"never_gone_over_by_a_session": len(detail["never"]), "still_one_line": detail["one_line"], "say_nothing_of_what_is_not_understood": detail["silent"], "tied_to_nothing": detail["alone"],
                         "red_team_candidates_waiting": detail["waiting"]}
    out["documents"] = {"in_the_repository": doc.get("documents"), "outside": doc.get("outside_the_repository")}
    out["the_owner_said"] = doc.get("the_owner_said")
    out["the_gaps"] = doc.get("the_gaps") or []
    out["told_the_owner_last"] = doc.get("told_the_owner_last")
    out["under_no_gap"] = detail["under_no_gap"]
    out["lines"] = [OrderedDict((k, l[k]) for k in ("id", "parent", "domain", "text", "state", "figure", "not_understood", "asked_by_the_machine", "with", "with_by_the_machine", "added", "examined", "forecast", "bound", "broken", "machine", "why", "from") if l.get(k) not in (None, [], ""))
                    for l in lines.values()]
    save_if_changed(os.path.join(cat, "checklist.json"), out, day)
    text = markdown(doc, lines, pic, detail, faults, day)
    path = os.path.join(root, "CHECKLIST.md")
    try:
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    except Exception:
        old = None
    strip = lambda s: re.sub(r"on \d{4}-\d{2}-\d{2}", "", s or "")
    if strip(old) != strip(text):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    detail["road"] = (jload(os.path.join(cat, "places.json"), {}) or {}).get("the_road_in_words") or []        # the road from crumbs to the agent, counted by `places` (19 December 2026)
    detail["walls"] = (jload(os.path.join(root, "pipeline_state", "places.json"), {}) or {}).get("the_walls") or []
    page = whole(doc, lines, pic, detail, day)               # the page made to be read in full (rule 19 of the ledger)
    path = os.path.join(root, WHOLE)
    try:
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
    except Exception:
        old = None
    if strip(old) != strip(page):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(page)
    rep.inc("page_read_in_full_characters", len(page))
    for state_ in GAP_STATES:
        rep.inc("gaps_" + state_, sum(1 for g in doc.get("the_gaps") or [] if isinstance(g, dict) and g.get("state") == state_))
    for what, ids in detail["under_no_gap"].items():
        rep.inc("under_no_gap_" + what, len(ids))
    if any(detail["under_no_gap"].values()):
        rep.note("open in the machine's own records and under no gap: " + "; ".join("%s: %s" % (what.replace("_", " "), ", ".join(ids[:30])) for what, ids in detail["under_no_gap"].items() if ids))
    if len(page) > WHOLE_LIMIT:
        rep.note("the page made to be read in full (%s) is %d characters, over the %d a session chose: it is no longer read in full by rule" % (WHOLE, len(page), WHOLE_LIMIT))
    rep.inc("lines", pic["lines"])
    rep.inc("written_by_hand", pic["written_by_hand"])
    rep.inc("proposed_by_the_machine", pic["proposed_by_the_machine_and_confirmed_by_a_second_model"])
    for how, n in pic["moved_in_the_last_7_days"].items():
        rep.inc("moved_in_7_days_" + how, n)
    rep.inc("do_not_work", pic["do_not_work"])
    rep.inc("work_in_part", pic["partly"])
    rep.inc("work", pic["work"])
    rep.inc("questions_nobody_has_answered", pic["questions_nobody_has_answered"])
    rep.inc("ties_declared", pic["ties"]["declared"])
    rep.inc("ties_that_hold", pic["ties"]["hold_with_what_made_them_hold"])
    rep.inc("ties_that_do_not_fit", pic["ties"]["do_not_fit"])
    rep.inc("ties_open", pic["ties"]["open"])
    rep.inc("never_gone_over_by_a_session", pic["never_gone_over_by_a_session"])
    rep.inc("still_one_line", pic["still_one_line"])
    rep.inc("not_reached_from_the_launch", pic["not_reached_from_the_launch"])
    rep.inc("documents_never_read_for_the_list", pic["documents"]["never_read_for_this_list"])
    rep.inc("not_on_the_list", sum(pic["not_on_the_list"].values()))
    rep.inc("bound_to_something_that_is_gone", pic["bound_to_something_that_is_gone"])
    rep.inc("forecasts_due", pic["forecasts"]["due"])
    rep.inc("faults_of_the_source", len(faults))
    for key, n in pic["shield"].items():
        if isinstance(n, int) and not isinstance(n, bool):
            rep.inc("shield_" + key, n)
    links = detail["shield"]["weakest_links"]["first"][:3]
    if links:
        rep.note("weakest links: " + "; ".join("%s (%d parts of the launch rest on it)" % (x["id"], x["the_launch_rests_on_it_in"]) for x in links))
    if pic["grew_by"] is not None:
        rep.inc("grew_by", pic["grew_by"])
    if pic["not_on_the_list"]:
        rep.note("not on the list: " + "; ".join("%s %s" % (k, ", ".join(map(str, v[:8]))) for k, v in detail["missing"].items()))
    if faults:
        rep.note("the source has faults: " + "; ".join(faults[:6]))
    if pic["days_since_it_grew"] and pic["days_since_it_grew"] > 7:
        rep.note("the list has not grown for %d days" % pic["days_since_it_grew"])
    weakest = out["domains"][:3]
    rep.note("weakest domains: " + "; ".join("%s %s (%d of %d lines do not work)" % (d["id"], d["name"], d["do_not"], d["lines"]) for d in weakest))
    return rep.finish()
