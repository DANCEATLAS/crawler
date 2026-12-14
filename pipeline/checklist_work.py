"""The list works on itself (13 December 2026).

The owner, 13 December, 14:27: the solving has to go on while nobody works. If he does not open an AI for half a year
the checklist goes on developing: it understands what was solved, which ties happen, which new checklists have to be
opened.

A machine cannot think as a session does, and a model's word is not a fact. What this stage does every night, inside the
free tier, is the part of a session's work that two models can do honestly:

  1. LINES ARE GONE OVER. A few lines a night, the ones never visited first and among them the weakest. One model is
     asked what is missing around the line: parts of it that are not on the list, lines it cannot work without or that
     pull against it, things nobody could answer about it. A DIFFERENT model, shown the proposals without their reasons,
     says yes or no to each.
  2. THE CONTROL. Among the proposals the checker sees there is always one that is false by construction: the words of
     a line from a far part of the list, offered as a part of this one. A checker that says yes to it could not have
     said no to anything, and nothing of that line is entered that night (the register's rule H5: a witness must be
     able to say no).
  3. A DOCUMENT IS READ. One part of one document a night, of those no session read against the list: what it says the
     product or the work depends on that the list has no line for. Proposed by one model, checked by another, with the
     same control.
  4. THE RED TEAM'S CANDIDATES ARE JUDGED. Two a night, by a model that did not name them: already on the list (where),
     not a gap (why), or new (under which line, in one plain line). A new one becomes a line.

Everything is written to pipeline_state/checklist_machine.json and nowhere else: lines in the state "unknown", each with
the model that proposed it and the model that confirmed it. The source kept by hand is never touched. A session adopts a
line by writing it into the source, or throws it out by naming it in the source's `machine_lines_thrown_out`; what was
thrown out is counted against the models that entered it. One model alone enters nothing. The stage asks nothing that
costs money and fails no night: when no model, or no second model, can be asked, it does less and says so.

What moved (a line that rose or fell) is not this stage's work: the stage `checklist` reads it every night from what
the machine counts.
"""
import hashlib
import os
import re
from collections import OrderedDict

from . import checklist as C
from . import shield
from .redteam import same, words

CONTRACT = "da_checklist_machine_v1"
LINES_A_NIGHT, DOCUMENTS_A_NIGHT, CANDIDATES_A_NIGHT = 4, 1, 2
MOST_NEW_A_NIGHT, MOST_UNDER_ONE_LINE, MOST_QUESTIONS_A_LINE, MOST_DEEP = 8, 5, 3, 5
ITS_OWN_LINES_AFTER = 30                    # days before the machine goes over a line it proposed itself: a guess is not broken into more guesses at once
A_PART_OF_A_DOCUMENT = 24000                # characters read in one night
TRY_A_CANDIDATE_AGAIN_AFTER = 14            # days
KEPT = {"refused": 400, "nights": 400}
WEAK = {"unknown": 0, "nothing": 1, "paper": 2, "gap": 2, "partial": 3}
FAR = {"N": ("V", "W"), "O": ("V", "W"), "F": ("V", "W"), "X": ("V", "W")}            # where a false proposal is taken from: nowhere near the line
FAR_DEFAULT = ("N", "O")
FIRST = "LBEKRPTVMWXCDFONA"                 # among lines equally weak: the launch first, then the product from its weakest part (the body, the eyes, community, returning) to the machine and the library

ASKED_AS = 3                                # the way the models are asked. When it changes, the round starts again: what was gone over with an older question is gone over anew.
                                            # 1 (13 December): "what is missing around this line?"; four lines and a document on the real service all came back empty.
                                            # 2 (13 December): two steps: first what the line needs, then which of that the list does not have. Five lines entered; the checker
                                            #    refused every tie ("already on the list": both ends of a tie always are) and every question ("not an element").
                                            # 3 (13 December): the checker is told how a part, a tie and a question are each judged.

PROPOSE = """You are going over ONE LINE of a checklist. The checklist holds every element a product depends on, as a tree of lines.

THE PRODUCT: %s

Work in two steps.
STEP 1. In "needed", list the 6 most important things that would have to exist, or be known, for THIS LINE to work on the day the product is launched. Short phrases of at most 14 words. Think of what a person who had to make this line work tomorrow would ask for first.
STEP 2. For each of them decide whether the list already has it: under the line, among its ties, or in the INDEX.
- A needed thing that is a PART of this line and is not on the list goes to "children": "text", one plain sentence of at most 22 words naming what must exist or be known; and "why", why the line cannot work without it, at most 20 words. At most 4.
- A needed thing that IS a line of the INDEX and is not among this line's ties goes to "ties": its "id"; "kind", which is "needs" when this line cannot work without it and "does_not_fit" when the two pull against each other; and "why" in at most 25 words. At most 3.
- In "questions": up to 2 things nobody could answer today about this line that are not asked yet. Each ends with a question mark.

Rules. Name what must exist or be known. Do not state facts about the world, a company, a device, a law or a number. Not a solution, not advice, not a task to do. Do not repeat what is already under the line or in the INDEX. Plain words, no jargon.

Return only JSON: {"needed": ["..."], "children": [{"text": "...", "why": "..."}], "ties": [{"id": "...", "kind": "needs", "why": "..."}], "questions": ["...?"]}"""

READ = """You read one document of a project, or one part of it, against the project's checklist. The checklist holds every element the product depends on, as a tree of lines; its main lines are in the INDEX.

THE PRODUCT: %s

Work in two steps.
STEP 1. In "depends_on", list up to 8 things this document says the product or the work depends on. Short phrases of at most 14 words, in your own words.
STEP 2. For each of them decide whether the INDEX has a line for it. Those with NO line go to "missing", at most 4: "under", the id of the INDEX line it belongs under; "text", the element in one plain sentence of at most 22 words naming what must exist or be known; "why", what in the document shows it, in your own words, at most 25 words.

Rules. The document may be old: do not copy its claims about what exists or what is true; name the element. Do not copy the document's sentences. Not a solution, not advice, not a task.

Return only JSON: {"depends_on": ["..."], "missing": [{"under": "id", "text": "...", "why": "..."}]}"""

CHECK = """You check proposals made for a checklist that holds every element a product depends on, as a tree of lines. Its main lines are in the INDEX.

THE PRODUCT: %s

Each numbered proposal is one of three kinds. Judge each on its own, by the rule of its kind.

"A part of X: ..." offers a new line under the line X. Say NO when: it restates X, or something already under X, or a line of the INDEX (then give that line's id in "already"); it is not a part of X, because X could work without it or it belongs elsewhere in the list; it is a solution, a piece of advice or a task, and not an element that must exist or be known; it states a fact about the world.

"A tie: X cannot work without Y" or "A tie: X pulls against Y" joins two lines that are BOTH on the list already: that is what a tie is, so leave "already" empty. Say YES when X truly cannot work on the day of the launch unless Y works, or when making X work makes Y harder. Say NO when the two can work without each other and do not pull against each other, or when all they share is a word.

"A question about X: ..." is something nobody can answer today. Say YES when it is a real question about X, the list itself does not answer it, and its answer would change what has to be built. Say NO when it is not a question, when it asks how to carry out a task, or when it only repeats X.

Be strict with parts: a list of proposals usually holds some that must be refused.

Return only JSON: {"verdicts": [{"n": 1, "ok": true, "already": "", "why": "at most 15 words"}]}"""

PLACE = """A red team named something as missing from a project. Say whether the project's checklist already has it. The checklist holds every element the product depends on, as a tree of lines; its main lines are in the INDEX.

THE PRODUCT: %s

Answer one of three:
- "known": a line of the INDEX already holds it. Give that line's "id".
- "not_a_gap": it is not an element the product depends on (a solution, a task, a detail of one case, or it is wrong). Say "why".
- "new": the list has no line for it. Give "id": the INDEX line it belongs under, and "line": the element in one plain sentence of at most 22 words, naming what must exist or be known, with no numbers and no claims about what is true.

Return only JSON: {"verdict": "known", "id": "...", "line": "", "why": "at most 20 words"}"""


KINDS = {"needs": "needs", "need": "needs", "cannot work without": "needs", "does_not_fit": "does_not_fit", "does not fit": "does_not_fit", "pulls against": "does_not_fit", "conflicts": "does_not_fit"}


def phrases(value, most=6):
    return [short(v, 110) for v in (value if isinstance(value, list) else []) if isinstance(v, str) and v.strip()][:most]


def short(text, most=220):
    return " ".join(str(text or "").split())[:most]


def load(root="."):
    m = C.jread(os.path.join(root, *C.MACHINE), {}) or {}
    for key, kind in (("lines", list), ("ties", list), ("questions", list), ("refused", list), ("nights", list), ("visited", dict), ("documents", dict), ("candidates_judged", dict), ("score", dict)):
        if not isinstance(m.get(key), kind):
            m[key] = kind()
    m["contract"] = CONTRACT
    return m


def product(lines):
    says = lines[C.THE_PRODUCT]["text"] if C.THE_PRODUCT in lines else "a mentor that teaches anyone to dance"
    gate = lines[C.THE_GATE]["text"] if C.THE_GATE in lines else ""
    return short(says, 400) + (" It is launched only when: " + "; ".join(short(lines[k]["text"], 90) for k in (C.children_of(lines).get(C.THE_GATE) or [])[:14]) + "." if gate else "")


def index(doc, lines, kids):
    """The list's main lines, for a model to place things by: every domain, the lines written by hand right under it, and the launch one level deeper."""
    out = []
    for d in doc.get("domains") or []:
        out.append("%s. %s" % (d["id"], d["name"]))
        for id_ in kids.get(d["id"]) or []:
            if "bound" in lines[id_]:
                continue
            out.append("  %s %s" % (id_, short(lines[id_]["text"], 120)))
            if d["id"] == "L":
                out.extend("    %s %s" % (k, short(lines[k]["text"], 110)) for k in kids.get(id_) or [] if "bound" not in lines[k])
    return "\n".join(out)


def in_the_index(doc, lines, kids):
    ids = set()
    for d in doc.get("domains") or []:
        for id_ in kids.get(d["id"]) or []:
            if "bound" not in lines[id_]:
                ids.add(id_)
                if d["id"] == "L":
                    ids.update(k for k in kids.get(id_) or [] if "bound" not in lines[k])
    return ids


def sheet(id_, lines, kids):
    """One line as a model is shown it: where it hangs, what hangs under it, what it is tied to, what is asked about it."""
    line, chain, at = lines[id_], [], lines[id_]["parent"]
    while at in lines:
        chain.append("%s %s" % (at, short(lines[at]["text"], 110)))
        at = lines[at]["parent"]
    under = ["- %s %s" % (k, short(lines[k]["text"], 130)) for k in kids.get(id_) or []][:40]
    tied = ["- %s %s" % (w, short(lines[w]["text"], 110)) for w in line["with"] if w in lines] + ["- %s %s" % (i, short(l["text"], 110)) for i, l in lines.items() if id_ in l["with"]]
    asked = ["- " + short(q, 200) for q in list(line["not_understood"]) + list(line.get("asked_by_the_machine") or [])]
    return ("THE LINE: %s %s (its state: %s)\nIT HANGS UNDER: %s\nALREADY UNDER IT:\n%s\nALREADY TIED TO:\n%s\nALREADY ASKED ABOUT IT:\n%s"
            % (id_, short(line["text"], 400), line["state"], " < ".join(chain) or "the domain " + str(line.get("domain")), "\n".join(under) or "- nothing", "\n".join(tied[:30]) or "- nothing", "\n".join(asked) or "- nothing"))


def to_visit(lines, machine, day, n, first=()):
    """The lines to go over tonight: those never visited first; among them the weakest links first (`first`: the lines where nothing
    exists that the most of the launch rests on, shield.weakest_links, 14 December 2026), then the weakest, the shallow before the deep,
    the launch before the rest; then the longest unvisited."""
    visited, pool = machine.get("visited") or {}, []
    link = {id_: n_ for n_, id_ in enumerate(first)}
    for id_, line in lines.items():
        if "bound" in line or "forecast" in line or line["state"] in C.WORKS or line.get("depth", 1) > MOST_DEEP:
            continue
        if "machine" in line and (C.days_between(line.get("added") or day, day) or 0) < ITS_OWN_LINES_AFTER:
            continue
        pool.append(id_)
    pool.sort(key=lambda i: (visited.get(i) or "", link.get(i, len(link)), WEAK.get(lines[i]["state"], 9), lines[i].get("depth", 1), FIRST.find(lines[i].get("domain") or "?") % 99, C.natural(i)))
    return pool[:max(0, n)]


def decoy(id_, lines, day):
    """A proposal that is false by construction: the words of a line from a far part of the list. The same line and day give the same one."""
    here = lines[id_].get("domain")
    far = FAR.get(here, FAR_DEFAULT)
    near = set(lines[id_]["with"]) | {i for i, l in lines.items() if id_ in l["with"]}
    pool = sorted((i for i, l in lines.items() if "bound" not in l and "machine" not in l and "forecast" not in l and l.get("domain") in far and i not in near and 30 <= len(l["text"]) <= 200), key=C.natural)
    if not pool:
        return None, 0
    h = int(hashlib.sha1(("%s|%s" % (day, id_)).encode("utf-8")).hexdigest(), 16)
    return pool[h % len(pool)], h


def ask(llm, system, user, avoid=None, temperature=0.2):
    """One question to one model. (the model that answered, its answer) or (None, None)."""
    answer = llm.json(system, user, temperature=temperature, max_tokens=2500, avoid=list(avoid) if avoid else None)
    model = getattr(llm, "last_model", None)
    return (model, answer) if model and isinstance(answer, dict) else (None, None)


def check(llm, lines, context, idx, proposals, first, the_decoy, h):
    """A different model says yes or no to each proposal, the false one among them. None when no second model could be asked;
    (the model, None) when it said yes to the false one; else (the model, {the proposal's place in `proposals`: its verdict})."""
    if not llm.askable(avoid=[first]):
        return None
    shown = list(range(len(proposals)))
    at = h % (len(shown) + 1)
    shown.insert(at, None)                                     # None stands for the false proposal
    numbered = []
    for n, k in enumerate(shown, 1):
        numbered.append("%d. %s" % (n, the_decoy if k is None else proposals[k]["say"]))
    model, answer = ask(llm, CHECK % product(lines), "%s\n\nTHE PROPOSALS:\n%s\n\nTHE INDEX:\n%s" % (context, "\n".join(numbered), idx), avoid=[first], temperature=0.1)
    if not model:
        return None
    said = {}
    for v in answer.get("verdicts") or []:
        if isinstance(v, dict):
            try:
                said[int(v.get("n"))] = v
            except (TypeError, ValueError):
                continue
    if (said.get(at + 1) or {}).get("ok") is True:
        return model, None
    return model, {k: said.get(n) or {} for n, k in enumerate(shown, 1) if k is not None}


def is_a_line(text):
    text = short(text, 400)
    return 12 <= len(text) <= 260 and len(words(text)) >= 2 and not re.search(r"https?://", text)


def like_one_of(text, others):
    w = words(text)
    return any(same(w, words(o)) for o in others)


def next_id(parent, machine, lines):
    most = 0
    for m in machine["lines"]:
        got = re.match(re.escape(parent) + r"\.m(\d+)$", m.get("id") or "")
        if got:
            most = max(most, int(got.group(1)))
    id_ = "%s.m%d" % (parent, most + 1)
    while id_ in lines:
        most += 1
        id_ = "%s.m%d" % (parent, most + 1)
    return id_


def score(machine, model, what, n=1):
    if model and n:
        s = machine["score"].setdefault(model, {})
        s[what] = int(s.get(what) or 0) + n


def refuse(machine, line, what, said, by, day):
    machine["refused"].append({"line": line, "what": short(what, 240), "said": short(said, 160), "by": by, "on": day})
    machine["refused"] = machine["refused"][-KEPT["refused"]:]


def under_it(parent, lines, kids, machine):
    """Everything a new part of `parent` must not repeat: the line itself, what hangs under it, and what was refused for it before."""
    return [lines[parent]["text"]] + [lines[k]["text"] for k in kids.get(parent) or []] + [r["what"] for r in machine["refused"] if r.get("line") == parent]


def enter_line(machine, lines, kids, parent, text, why, by, day, night, source=None):
    """A line the two models agree on is entered, unless a rule of the list itself says no. True when it was."""
    text = short(text, 260)
    if parent not in lines or not is_a_line(text):
        return False
    if like_one_of(text, under_it(parent, lines, kids, machine)):
        return False
    if sum(1 for m in machine["lines"] if m.get("parent") == parent) >= MOST_UNDER_ONE_LINE or night["new_lines"] >= MOST_NEW_A_NIGHT:
        return False
    entry = OrderedDict((("id", next_id(parent, machine, lines)), ("parent", parent), ("text", text), ("why", short(why, 200)), ("by", by), ("added", day)))
    if source:
        entry["from"] = source
    machine["lines"].append(entry)
    night["new_lines"] += 1
    return True


def go_over(llm, id_, doc, lines, kids, idx, machine, day, night, seen):
    """One line: proposed by one model, checked by another with the control. What happened, in a word; `seen` is filled with what the first model
    said the line needs and how much of what it returned was left to offer, so that a session can read the night by eye."""
    context = sheet(id_, lines, kids)
    first, answer = ask(llm, PROPOSE % product(lines), "%s\n\nTHE INDEX:\n%s" % (context, idx), temperature=0.7)
    if not first:
        return "nobody answered"
    known_ids, proposals = set(lines), []
    seen.update(needed=phrases(answer.get("needed")), returned={k: len(answer.get(k) or []) if isinstance(answer.get(k), list) else 0 for k in ("children", "ties", "questions")})
    for c in (answer.get("children") or [])[:4]:
        if isinstance(c, dict) and is_a_line(c.get("text")) and not like_one_of(c["text"], under_it(id_, lines, kids, machine)):
            proposals.append({"kind": "child", "text": short(c["text"], 260), "why": c.get("why"), "say": "A part of %s (%s): %s" % (id_, short(lines[id_]["text"], 90), short(c["text"], 260))})
    tied = set(lines[id_]["with"]) | {i for i, l in lines.items() if id_ in l["with"]}
    family, at = set(C.under(id_, kids)) | {id_}, lines[id_]["parent"]         # a line is already joined to what it hangs under and to what hangs under it
    while at in lines:
        family.add(at)
        at = lines[at]["parent"]
    for t in (answer.get("ties") or [])[:3]:
        kind = KINDS.get(str((t or {}).get("kind") if isinstance(t, dict) else "").strip().lower().replace("-", "_"))
        if isinstance(t, dict) and kind and t.get("id") in known_ids and t["id"] not in family and t["id"] not in tied:
            verb = "cannot work without" if kind == "needs" else "pulls against"
            proposals.append({"kind": "tie", "id": t["id"], "tie": kind, "why": t.get("why"), "say": "A tie: %s (%s) %s %s (%s)" % (id_, short(lines[id_]["text"], 80), verb, t["id"], short(lines[t["id"]]["text"], 80))})
    asked = list(lines[id_]["not_understood"]) + list(lines[id_].get("asked_by_the_machine") or [])
    for q in (answer.get("questions") or [])[:2]:
        if isinstance(q, str) and is_a_line(q) and "?" in q and not like_one_of(q, asked) and len(lines[id_].get("asked_by_the_machine") or []) < MOST_QUESTIONS_A_LINE:
            proposals.append({"kind": "question", "text": short(q, 260), "say": "A question about %s (%s): %s" % (id_, short(lines[id_]["text"], 80), short(q, 260))})
    seen["offered"] = len(proposals)
    score(machine, first, "proposed", len(proposals))
    night["proposed"] += len(proposals)
    if first not in night["models"]:
        night["models"].append(first)
    if not proposals:
        return "nothing to add"
    false_line, h = decoy(id_, lines, day)
    if not false_line:
        return "no control could be made"
    got = check(llm, lines, context, idx, proposals, first, "A part of %s (%s): %s" % (id_, short(lines[id_]["text"], 90), short(lines[false_line]["text"], 260)), h)
    if got is None:
        return "no second model"
    second, verdicts = got
    if second not in night["models"]:
        night["models"].append(second)
    if verdicts is None:
        night["control_failed"] += 1
        score(machine, second, "failed_the_control")
        return "the checker failed the control"
    score(machine, second, "checked", len(proposals))
    by = {"proposed": first, "confirmed": second}
    for k, p in enumerate(proposals):
        v = verdicts.get(k) or {}
        already = v.get("already") if p["kind"] == "child" else ""            # both ends of a tie are on the list by nature; a question is not a line
        if v.get("ok") is not True or already:
            refuse(machine, id_, p.get("text") or p["say"], ("already on the list as %s. " % already if already else "") + str(v.get("why") or "the checker did not say yes"), by, day)
            score(machine, first, "refused")
            night["refused"] += 1
            continue
        entered = False
        if p["kind"] == "child":
            entered = enter_line(machine, lines, kids, id_, p["text"], p.get("why"), by, day, night)
        elif p["kind"] == "tie":
            machine["ties"].append({"between": [id_, p["id"]], "kind": p["tie"], "why": short(p.get("why"), 220), "by": by, "added": day})
            entered = True
        elif p["kind"] == "question":
            machine["questions"].append({"line": id_, "asks": p["text"], "by": by, "added": day})
            entered = True
        if entered:
            score(machine, first, "confirmed")
            night["confirmed"] += 1
    return "gone over"


def documents_to_read(doc, machine, root):
    """The documents no session read against the list, each with the part of it the machine has not read yet (or all of it again when the document changed)."""
    out = []
    for d in doc.get("documents") or []:
        if d.get("read_for_this_list") is not False or d.get("made_by_the_machine") or not d.get("file"):
            continue
        try:
            with open(os.path.join(root, d["file"]), encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        mark = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
        parts = max(1, -(-len(text) // A_PART_OF_A_DOCUMENT))
        seen = machine["documents"].get(d["file"]) or {}
        done = int(seen.get("parts_read") or 0) if seen.get("mark") == mark else 0
        if done < parts:
            out.append((d["file"], text[done * A_PART_OF_A_DOCUMENT:(done + 1) * A_PART_OF_A_DOCUMENT], mark, done, parts))
    out.sort(key=lambda x: (x[4] - x[3], x[0]))               # the document nearest to being read whole first: a short one is read in a night
    return out


def read_a_document(llm, name, text, mark, done, parts, doc, lines, kids, idx, machine, day, night, seen):
    """One part of one document against the list: proposed by one model, checked by another with the control."""
    first, answer = ask(llm, READ % product(lines), "THE DOCUMENT %s, part %d of %d:\n%s\n\nTHE INDEX:\n%s" % (name, done + 1, parts, text, idx), temperature=0.4)
    if not first:
        return "nobody answered"
    placed, proposals = in_the_index(doc, lines, kids), []
    seen.update(depends_on=phrases(answer.get("depends_on"), 8), returned=len(answer.get("missing") or []) if isinstance(answer.get("missing"), list) else 0)
    for m in (answer.get("missing") or [])[:4]:
        if isinstance(m, dict) and m.get("under") in placed and is_a_line(m.get("text")) and not like_one_of(m["text"], under_it(m["under"], lines, kids, machine)):
            proposals.append({"under": m["under"], "text": short(m["text"], 260), "why": m.get("why"), "say": "A part of %s (%s): %s" % (m["under"], short(lines[m["under"]]["text"], 90), short(m["text"], 260))})
    score(machine, first, "proposed", len(proposals))
    night["proposed"] += len(proposals)
    if first not in night["models"]:
        night["models"].append(first)
    read = {"mark": mark, "parts_read": done + 1, "of": parts, "on": day, "by": first}
    seen["offered"] = len(proposals)
    if not proposals:
        machine["documents"][name] = read
        return "read: nothing to add"
    under = proposals[0]["under"]
    false_line, h = decoy(under, lines, day)
    if not false_line:
        return "no control could be made"
    got = check(llm, lines, "A DOCUMENT OF THE PROJECT WAS READ AGAINST THE LIST (%s). What follows is offered as missing from the list." % name, idx, proposals, first,
                "A part of %s (%s): %s" % (under, short(lines[under]["text"], 90), short(lines[false_line]["text"], 260)), h)
    if got is None:
        return "no second model"
    second, verdicts = got
    if second not in night["models"]:
        night["models"].append(second)
    if verdicts is None:
        night["control_failed"] += 1
        score(machine, second, "failed_the_control")
        return "the checker failed the control"
    score(machine, second, "checked", len(proposals))
    by = {"proposed": first, "confirmed": second}
    for k, p in enumerate(proposals):
        v = verdicts.get(k) or {}
        if v.get("ok") is True and not v.get("already") and enter_line(machine, lines, kids, p["under"], p["text"], p.get("why"), by, day, night, source=name):
            score(machine, first, "confirmed")
            night["confirmed"] += 1
        else:
            refuse(machine, p["under"], p["text"], ("already on the list as %s. " % v["already"] if v.get("already") else "") + str(v.get("why") or "not entered"), by, day)
            score(machine, first, "refused")
            night["refused"] += 1
    machine["documents"][name] = read
    return "read"


def judge_a_candidate(llm, c, doc, lines, kids, idx, machine, day, night):
    """One of the red team's candidates, by a model that did not name it: known, not a gap, or new and where."""
    namers = [n.get("model") for n in c.get("named_by") or [] if isinstance(n, dict) and n.get("model")]
    if not llm.askable(avoid=namers):
        return "no second model"
    model, answer = ask(llm, PLACE % product(lines), "NAMED AS MISSING: %s\nWHY IT MATTERS, AS ITS NAMER SAID: %s\n\nTHE INDEX:\n%s" % (short(c.get("what"), 400), short(c.get("why"), 300), idx), avoid=namers, temperature=0.1)
    if not model:
        return "nobody answered"
    if model not in night["models"]:
        night["models"].append(model)
    verdict, where = answer.get("verdict"), answer.get("id")
    by = {"proposed": (namers or ["the red team"])[0], "confirmed": model}
    entry = {"verdict": "unplaced", "by": model, "on": day, "why": short(answer.get("why"), 200)}
    if verdict == "known" and where in lines:
        entry.update(verdict="known", **{"as": where})
    elif verdict == "not_a_gap":
        entry.update(verdict="not_a_gap")
    elif verdict == "new" and where in in_the_index(doc, lines, kids) and enter_line(machine, lines, kids, where, answer.get("line"), "named by the red team: " + short(c.get("why"), 150), by, day, night, source=c["id"]):
        entry.update(verdict="new", **{"as": machine["lines"][-1]["id"]})
        night["confirmed"] += 1
    machine["candidates_judged"][c["id"]] = entry
    return entry["verdict"]


def env(name, default):
    try:
        return max(0, int(os.environ.get(name) or default))
    except ValueError:
        return default


def run(root=".", llm=None):
    from .common import Report, jsave, today
    rep, day = Report("checklist_work"), today()
    doc = C.jread(os.path.join(root, *C.SOURCE))
    if not isinstance(doc, dict) or not doc.get("items"):
        rep.note("no checklist is kept yet: the list has nothing to work on")
        return rep.finish()
    if llm is None:
        from .common import LLM
        llm = LLM()
    machine = load(root)
    if not getattr(llm, "enabled", False):
        rep.note("no model can be asked: the list did not work on itself tonight")
        return rep.finish()
    if machine.get("asked_as") != ASKED_AS:                   # the way of asking changed: what was gone over with the older question is gone over anew
        machine["visited"], machine["documents"], machine["asked_as"] = {}, {}, ASKED_AS
    world = C.World(root)
    night = {"day": day, "visited": [], "documents": [], "candidates": [], "proposed": 0, "confirmed": 0, "refused": 0, "control_failed": 0, "new_lines": 0, "models": []}
    before = int(getattr(llm, "requests", 0) or 0)

    def fresh():
        lines, _ = C.read_lines(doc, world, machine)
        kids = C.children_of(lines)
        return lines, kids, index(doc, lines, kids)

    lines, kids, idx = fresh()
    launch = list(kids.get(C.THE_PRODUCT) or []) + list(kids.get(C.THE_GATE) or [])
    links = [x["id"] for x in shield.weakest_links(lines, kids, shield.what_rests(lines, kids, launch), most=10 ** 6)[0]]
    rep.inc("weakest_links", len(links))
    for id_ in to_visit(lines, machine, day, env("CHECKLIST_LINES", LINES_A_NIGHT), links):
        seen = {}
        how = go_over(llm, id_, doc, lines, kids, idx, machine, day, night, seen)
        rep.inc("lines_" + how.replace(" ", "_"))
        if how in ("nobody answered", "no second model"):
            break                                               # nobody is left to ask tonight: the same lines come first tomorrow
        machine["visited"][id_] = day
        night["visited"].append(dict({"line": id_, "how": how}, **seen))
        lines, kids, idx = fresh()
    for name, text, mark, done, parts in documents_to_read(doc, machine, root)[:env("CHECKLIST_DOCUMENTS", DOCUMENTS_A_NIGHT)]:
        seen = {}
        how = read_a_document(llm, name, text, mark, done, parts, doc, lines, kids, idx, machine, day, night, seen)
        rep.inc("documents_" + how.replace(" ", "_").replace(":", ""))
        if how in ("nobody answered", "no second model"):
            break
        night["documents"].append(dict({"document": name, "part": done + 1, "of": parts, "how": how}, **seen))
        lines, kids, idx = fresh()
    red = C.jread(os.path.join(root, "pipeline_state", "redteam.json"), {}) or {}
    by_hand = C.jread(os.path.join(root, "pipeline_state", "redteam_judged.json"), {}) or {}
    waiting = []
    for c in red.get("candidates") or []:
        seen = machine["candidates_judged"].get(c.get("id"))
        again = seen and seen.get("verdict") == "unplaced" and (C.days_between(seen.get("on") or day, day) or 0) >= TRY_A_CANDIDATE_AGAIN_AFTER
        if c.get("id") and c["id"] not in by_hand and (not seen or again):
            waiting.append(c)
    for c in waiting[:env("CHECKLIST_CANDIDATES", CANDIDATES_A_NIGHT)]:
        how = judge_a_candidate(llm, c, doc, lines, kids, idx, machine, day, night)
        rep.inc("candidates_" + how.replace(" ", "_"))
        if how in ("nobody answered", "no second model"):
            break
        night["candidates"].append({"candidate": c["id"], "how": how})
        lines, kids, idx = fresh()
    thrown = set(doc.get("machine_lines_thrown_out") or [])
    for m in machine["lines"]:                                  # what a session threw out is counted once against the model that proposed it
        if m.get("id") in thrown and not m.get("thrown_out"):
            m["thrown_out"] = day
            score(machine, (m.get("by") or {}).get("proposed"), "thrown_out_by_a_session")
    worked = bool(night["visited"] or night["documents"] or night["candidates"])
    if worked:
        machine["nights"] = (machine["nights"] + [night])[-KEPT["nights"]:]
    if worked or any(m.get("thrown_out") == day for m in machine["lines"]):
        jsave(os.path.join(root, *C.MACHINE), machine)
    rep.inc("questions", int(getattr(llm, "requests", 0) or 0) - before)
    for key in ("proposed", "confirmed", "refused", "control_failed", "new_lines"):
        rep.inc(key, night[key])
    rep.inc("lines_the_machine_has_entered_so_far", len(machine["lines"]))
    rep.inc("lines_it_has_gone_over_so_far", len(machine["visited"]))
    if night["control_failed"]:
        rep.note("the checker said yes to the false proposal %d times tonight: nothing of those lines was entered" % night["control_failed"])
    if not worked:
        rep.note("nobody answered tonight: the same lines come first tomorrow")
    if hasattr(llm, "record"):
        llm.record(rep)
    return rep.finish()
