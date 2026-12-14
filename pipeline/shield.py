"""The shield (14 December 2026): where the work leans, measured from the list's own records. No model.

The owner, 14 December 2026: "i want the checklist to be a shield from biased work, so find the biases and fix list and
grow the tools supporting it"; "learning the weakest links"; "dont let any issue be discovered when it's too late".

A lean is a habit of the work that bends it away from what the launch needs: building where something can be counted,
serving the newest message, grading one's own work, keeping a title in place of what was said. Each lean that can be read
from the records is read here every night, as a number with the lines behind it. The stage `checklist` calls `measure` and
writes the result at the top of CHECKLIST.md and into public/catalog/checklist.json. Nothing here changes a line: a
session changes the list, and the list's own nightly work (checklist_work.py) takes its order of lines from `weakest_links`.

What the shield cannot see is written on the lines under X15 as not measured: a lean with no measure is the session's word.
"""
import json
import os
import re
from collections import Counter, OrderedDict

AGAIN_AFTER = 30                    # days after which a message of the owner is to be compared with the list again
NAMED = 15                          # the most lines named in one measure on the page
HOPS = 2                            # how far a tie is followed when counting what rests on a line: the line a part of the launch needs, and the lines that line needs.
                                    # Measured on 14 December 2026: one step tells 155 weak lines apart into three groups only; three steps and more reach nearly every line from every part
NOT_BEGUN = re.compile(r"not started|not known|not yet served|not built|nothing gathers", re.I)      # a long-lead item says so in its own title (LEDGER.md, "What takes months")
PARTS_OF_THE_WORLD = OrderedDict((
    ("Africa", "DZ AO BJ BW BF BI CM CV CF TD KM CG CD CI DJ EG GQ ER SZ ET GA GM GH GN GW KE LS LR LY MG MW ML MR MU MA MZ NA NE NG RW ST SN SC SL SO ZA SS SD TZ TG TN UG ZM ZW RE YT EH SH"),
    ("Asia", "AF AM AZ BH BD BT BN KH CN CY GE HK IN ID IR IQ IL JP JO KZ KW KG LA LB MO MY MV MN MM NP KP OM PK PS PH QA SA SG KR LK SY TW TJ TH TL TR TM AE UZ VN YE"),
    ("Europe", "AL AD AT BY BE BA BG HR CZ DK EE FO FI FR DE GI GR HU IS IE IT XK LV LI LT LU MT MD MC ME NL MK NO PL PT RO RU SM RS SK SI ES SE CH UA GB VA IM JE GG AX"),
    ("North America (the United States and Canada)", "US CA GL BM PM"),
    ("Latin America and the Caribbean", "MX GT BZ SV HN NI CR PA CU JM HT DO PR BS BB TT GD LC VC AG DM KN AW CW KY GP MQ VI VG TC AI MS SX BQ BL MF AR BO BR CL CO EC GY PY PE SR UY VE GF FK"),
    ("Oceania", "AU NZ FJ PG SB VU NC PF WS TO KI TV NR PW FM MH CK NU TK AS GU MP WF PN"),
))
WHERE = {code: part for part, codes in PARTS_OF_THE_WORLD.items() for code in codes.split()}
NO_COUNTRY = "no country written"


def days_between(a, b):
    try:
        from datetime import date
        return (date.fromisoformat(str(b)[:10]) - date.fromisoformat(str(a)[:10])).days
    except Exception:
        return None


def jread(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def natural(id_):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", str(id_))]


def under(id_, kids):
    out, stack = [], list(kids.get(id_) or [])
    while stack:
        at = stack.pop()
        out.append(at)
        stack.extend(kids.get(at) or [])
    return out


def what_rests(lines, kids, launch, hops=HOPS):
    """For every line: the parts of the product and the conditions of the gate that rest on it, directly or through one line between.
    A tie to a line is a tie to everything under it."""
    out = {}
    for part in launch:
        seen, frontier = set(), [part]
        for _ in range(hops):
            nxt = []
            for x in frontier:
                for w in lines[x].get("with") or []:
                    if w in lines:
                        for y in [w] + under(w, kids):
                            if y not in seen and y != part:
                                seen.add(y)
                                nxt.append(y)
            frontier = nxt
        for y in seen:
            out.setdefault(y, []).append(part)
    return out


def weakest_links(lines, kids, carries, most=NAMED):
    """The lines written by hand where nothing exists, ordered by how much of the launch rests on them.

    `carries` (what_rests) says, for a line, which parts of the product and which conditions of the gate rest on it. Everything
    under a line rests on it too, so of a line and the lines under it only the highest is named. Among lines that carry the
    same, the one more other lines name as needed comes first, and of those the one nobody has examined."""
    needed_by = Counter()
    for id_, line in lines.items():
        for w in line.get("with") or []:
            if w in lines and w != id_:
                needed_by[w] += 1
    weak = lambda i: i in lines and "bound" not in lines[i] and "machine" not in lines[i] and lines[i]["state"] in ("unknown", "nothing")
    pool = []
    for id_, line in lines.items():
        if not weak(id_) or line.get("domain") == "L" or not carries.get(id_) or weak(line.get("parent")):
            continue
        below = under(id_, kids)
        pool.append({"id": id_, "says": line["text"], "state": line["state"], "the_launch_rests_on_it_in": len(carries[id_]), "which": list(carries[id_]), "lines_that_need_it": needed_by[id_],
                     "lines_under_it": len(below), "questions_on_it": len(line.get("not_understood") or [])})
    pool.sort(key=lambda x: (-x["the_launch_rests_on_it_in"], -x["lines_that_need_it"], 0 if x["state"] == "unknown" else 1, natural(x["id"])))       # of two that carry the same, the one nobody examined first
    return pool[:most], len(pool)


def said_and_stands(doc, lines, day, works, partly):
    """What the owner said, by what its lines have become: every line it stands on is at nothing; something exists in part; all of it works."""
    nothing, in_part, all_work = [], 0, 0
    for w in doc.get("the_owner_said") or []:
        ids = [i for i in w.get("lines") or [] if i in lines]
        states = [lines[i]["state"] for i in ids]
        if states and all(s in works for s in states):
            all_work += 1
        elif any(s in works or s in partly for s in states):
            in_part += 1
        else:
            nothing.append({"id": w.get("id"), "on": w.get("on"), "says": w.get("says"), "lines": ids, "days": days_between(w.get("on"), day)})
    nothing.sort(key=lambda x: (x["on"] or "", natural(x["id"])))
    return {"said": len(doc.get("the_owner_said") or []), "every_line_at_nothing": len(nothing), "something_exists_in_part": in_part, "all_of_it_works": all_work,
            "oldest_at_nothing_days": nothing[0]["days"] if nothing else None, "at_nothing": nothing}


def where_the_night_goes(doc, lines, moved, day, works, partly, days=30):
    """By domain: the share that does not work, beside the lines the night feeds (counted by the machine and standing at least in part) and the lines that rose."""
    rose = Counter()
    for m in moved or []:
        if m.get("how") == "better" and (days_between(m.get("day") or day, day) or 0) <= days and m.get("id") in lines:
            rose[lines[m["id"]].get("domain")] += 1
    rows = []
    for d in doc.get("domains") or []:
        mine = [l for l in lines.values() if l.get("domain") == d["id"]]
        if not mine:
            continue
        fed = sum(1 for l in mine if "bound" in l and (l["state"] in works or l["state"] in partly))
        rows.append({"id": d["id"], "name": d.get("name"), "lines": len(mine), "do_not_work": sum(1 for l in mine if l["state"] not in works and l["state"] not in partly),
                     "fed_by_the_night": fed, "rose_in_%d_days" % days: rose[d["id"]]})
    for r in rows:
        r["share_that_does_not_work"] = round(r["do_not_work"] / r["lines"], 2)
    rows.sort(key=lambda r: (-r["share_that_does_not_work"], r["id"]))
    total = sum(r["fed_by_the_night"] for r in rows)
    weakest = [r for r in rows if r["share_that_does_not_work"] >= 0.7]
    return {"lines_the_night_feeds": total, "of_them_in_the_weakest_domains": sum(r["fed_by_the_night"] for r in weakest), "the_weakest_domains": [r["id"] for r in weakest],
            "weak_domains_the_night_feeds_nothing_in": [r["id"] for r in weakest if not r["fed_by_the_night"]], "by_domain": rows}


def the_chat(doc, day):
    """Every message the owner wrote, and what carries it. A message with words that no entry of the_owner_said carries is a hole in the list."""
    said = {w.get("id") for w in doc.get("the_owner_said") or []}
    msgs = list(doc.get("the_chat") or [])
    words = [m for m in msgs if m.get("kind") == "says"]
    not_carried = [m.get("n") for m in words if not m.get("carried_by")]
    gone = sorted({c for m in msgs for c in m.get("carried_by") or [] if c not in said})
    named = {c for m in msgs for c in m.get("carried_by") or []}
    first = min((m.get("on") for m in msgs if m.get("on")), default=None)
    from_no_message = [w.get("id") for w in doc.get("the_owner_said") or [] if first and (w.get("on") or "") >= first and w.get("id") not in named]
    old = [m.get("n") for m in words if (days_between(m.get("compared_on") or m.get("on"), day) or 0) > AGAIN_AFTER]
    return OrderedDict((("messages", len(msgs)), ("with_words", len(words)), ("steps_of_work_only", sum(1 for m in msgs if m.get("kind") == "step")),
                        ("documents_he_passed_on", sum(1 for m in msgs if m.get("kind") == "document")), ("carried_by_no_entry", not_carried), ("carried_by_an_entry_that_is_gone", gone),
                        ("entries_said_in_the_chat_that_no_message_names", from_no_message), ("last_message_on", max((m.get("on") for m in msgs if m.get("on")), default=None)),
                        ("last_compared_on", max((m.get("compared_on") for m in msgs if m.get("compared_on")), default=None)), ("compared_more_than_%d_days_ago" % AGAIN_AFTER, old)))


def asked_of_the_owner(doc, lines, day):
    """What only the owner can decide and was put to him, by age. He is asked only when the work cannot go on without him; what waits is counted so that it is not forgotten."""
    open_ = [dict(q, days=days_between(q.get("on"), day)) for q in doc.get("asked_of_the_owner") or [] if not q.get("answered")]
    open_.sort(key=lambda q: (q.get("on") or "", str(q.get("id"))))
    return {"open": len(open_), "put_to_him_and_waiting": sum(1 for q in open_ if q.get("put_to_him")), "never_put_to_him": sum(1 for q in open_ if not q.get("put_to_him")),
            "answered": sum(1 for q in doc.get("asked_of_the_owner") or [] if q.get("answered")), "oldest_days": open_[0]["days"] if open_ else None, "waiting": open_}


def on_the_word_of_a_session(lines, kids, works, partly):
    """Lines written by hand that are said to work, or to work in part, with nothing named that shows it and nothing the machine counts under them."""
    out = []
    for id_, line in lines.items():
        if "bound" in line or "machine" in line or line.get("forecast") or not (line["state"] in works or line["state"] in partly) or line.get("shown_by"):
            continue
        if any("bound" in lines[x] and (lines[x]["state"] in works or lines[x]["state"] in partly) for x in under(id_, kids)):
            continue
        out.append(id_)
    return out


def the_level_desired(lines, launch):
    """The parts of the product and the conditions of the gate, by whether a measure of 'good enough' is written on them."""
    have = [i for i in launch if lines[i].get("good_enough")]
    return {"parts_and_conditions": len(launch), "with_a_written_measure": len(have), "with_none": [i for i in launch if i not in have]}


def the_library(root):
    """Where the library leans: of the dances of each part of the world, how many stand on the starting line."""
    index = jread(os.path.join(root, "public", "catalog", "index.json"), {}) or {}
    rows = OrderedDict((part, {"part": part, "listed": 0, "ready": 0, "teaching_withheld": 0}) for part in list(PARTS_OF_THE_WORLD) + [NO_COUNTRY])
    for d in (index.get("dances") or {}).values():
        code = d.get("country_code") or ((d.get("countries") or [None])[0])
        row = rows[WHERE.get(str(code or "").upper(), NO_COUNTRY)]
        row["listed"] += 1
        row["ready"] += 1 if d.get("state") == "active_ready" else 0
        row["teaching_withheld"] += 1 if "withheld" in str(d.get("state") or "") else 0
    out = []
    for r in rows.values():                                  # a dance whose teaching is withheld can never stand on the line: the share is of those that may be taught
        if r["listed"]:
            may = r["listed"] - r["teaching_withheld"]
            out.append(dict(r, may_be_taught=may, share_ready=round(r["ready"] / may, 3) if may else 0.0))
    out.sort(key=lambda r: (r["share_ready"], r["part"]))
    may, ready = sum(r["may_be_taught"] for r in out), sum(r["ready"] for r in out)
    return {"listed": sum(r["listed"] for r in out), "may_be_taught": may, "ready": ready, "share_ready": round(ready / may, 3) if may else None, "by_part_of_the_world": out}


def the_scene(root):
    """The oldest definition beside the newest: 'ready' is the starting line of 17 November; the drill of 13 December asks what BDF needs in the scene."""
    e = jread(os.path.join(root, "public", "catalog", "experience.json"), {}) or {}
    dances, counted = e.get("dances") or {}, [l for l in e.get("lines") or [] if l.get("state") == "counted"]
    lacking = sorted(len(v or []) for v in dances.values())
    return {"dances_on_the_starting_line_in_the_drill": len(dances), "answer_every_line_the_drill_counts": sum(1 for n in lacking if n == 0), "lines_the_drill_counts": len(counted),
            "lines_nothing_makes_yet": sum(1 for l in e.get("lines") or [] if l.get("state") != "counted"), "the_best_dance_lacks": lacking[0] if lacking else None,
            "the_middle_dance_lacks": lacking[len(lacking) // 2] if lacking else None}


def takes_months(lines, kids, parent="L6"):
    """The long-lead list of the ledger, and which of its items say in their own title that they have not begun."""
    items = [lines[i] for i in kids.get(parent) or [] if (lines[i].get("bound") or {}).get("kind") == "ledger"]
    return {"items": len(items), "not_begun_by_their_own_words": [{"id": l["id"], "says": l["text"]} for l in items if NOT_BEGUN.search(l["text"] or "")]}


def ties_to_judge_first(ties, carries, lines, most=12):
    """Open ties whose two ends both exist at least in part: only these can be judged today. The most central first."""
    both = [list(p) for p in ties.get("both_ends_work_at_least_in_part") or []]
    both.sort(key=lambda p: (-(len(carries.get(p[0]) or ()) + len(carries.get(p[1]) or ())), natural(p[0]), natural(p[1])))
    return {"can_be_judged_today": len(both), "first": [{"between": p, "says": [lines[p[0]]["text"], lines[p[1]]["text"]]} for p in both[:most]]}


def measure(doc, lines, kids, ties, moved, root, day, works, partly, launch):
    carries = what_rests(lines, kids, launch)
    links, links_all = weakest_links(lines, kids, carries)
    word = on_the_word_of_a_session(lines, kids, works, partly)
    out = OrderedDict()
    out["what_this_is"] = "Where the work leans, read from the list's own records every night (pipeline/shield.py). A number here is a question to a session, never a verdict."
    out["weakest_links"] = {"lines_where_nothing_exists_that_the_launch_rests_on": links_all, "first": links}
    out["what_he_said"] = said_and_stands(doc, lines, day, works, partly)
    out["the_chat"] = the_chat(doc, day)
    out["asked_of_the_owner"] = asked_of_the_owner(doc, lines, day)
    out["where_the_night_goes"] = where_the_night_goes(doc, lines, moved, day, works, partly)
    out["on_the_word_of_a_session"] = {"lines": len(word), "which": word}
    out["the_level_desired"] = the_level_desired(lines, launch)
    out["the_scene"] = the_scene(root)
    out["the_library"] = the_library(root)
    out["takes_months"] = takes_months(lines, kids)
    out["ties_to_judge_first"] = ties_to_judge_first(ties, carries, lines)
    return out


def numbers(sh):
    """The few numbers of the shield that go into the picture and the night's record."""
    chat, lib, scene = sh["the_chat"], sh["the_library"], sh["the_scene"]
    parts = [r for r in lib["by_part_of_the_world"] if r["part"] != NO_COUNTRY and r["listed"] >= 20]
    return OrderedDict((
        ("weakest_links", sh["weakest_links"]["lines_where_nothing_exists_that_the_launch_rests_on"]),
        ("said_and_every_line_at_nothing", sh["what_he_said"]["every_line_at_nothing"]),
        ("oldest_said_at_nothing_days", sh["what_he_said"]["oldest_at_nothing_days"]),
        ("messages_of_the_chat", chat["messages"]), ("messages_carried_by_no_entry", len(chat["carried_by_no_entry"])),
        ("messages_compared_long_ago", len(chat["compared_more_than_%d_days_ago" % AGAIN_AFTER])),
        ("asked_of_the_owner_and_open", sh["asked_of_the_owner"]["open"]), ("decisions_of_his_never_put_to_him", sh["asked_of_the_owner"]["never_put_to_him"]),
        ("weak_domains_the_night_feeds_nothing_in", len(sh["where_the_night_goes"]["weak_domains_the_night_feeds_nothing_in"])),
        ("states_on_the_word_of_a_session", sh["on_the_word_of_a_session"]["lines"]),
        ("launch_lines_with_no_measure_of_good_enough", len(sh["the_level_desired"]["with_none"])),
        ("dances_that_answer_the_whole_scene", scene["answer_every_line_the_drill_counts"]),
        ("least_ready_part_of_the_world", parts[0]["part"] if parts else None), ("its_share_ready", parts[0]["share_ready"] if parts else None),
        ("long_lead_items_not_begun", len(sh["takes_months"]["not_begun_by_their_own_words"])),
        ("ties_that_can_be_judged_today", sh["ties_to_judge_first"]["can_be_judged_today"])))


def page(sh, lines):
    """The shield as it stands at the top of CHECKLIST.md."""
    w = []
    add = w.append
    pct = lambda x: "%d%%" % round(100 * (x or 0))
    add("## The shield: where the work leans")
    add("")
    add("*Read from the list's own records every night, with no model (`pipeline/shield.py`). Each number is a question to the session that reads it, never a verdict. The leanings themselves are the lines under X15.*")
    add("")
    wl = sh["weakest_links"]
    add("### The weakest links (%d lines where nothing exists and a part of the launch rests on them; the first %d)" % (wl["lines_where_nothing_exists_that_the_launch_rests_on"], len(wl["first"])))
    add("")
    add("| Line | State | Parts of the product and conditions of the gate that rest on it, directly or through one line between | Lines that need it | Lines under it |")
    add("| --- | --- | --- | --- | --- |")
    for x in wl["first"]:
        add("| **%s** %s | %s | %d: %s | %d | %d |" % (x["id"], x["says"], x["state"], x["the_launch_rests_on_it_in"], ", ".join(x["which"]), x["lines_that_need_it"], x["lines_under_it"]))
    add("")
    said = sh["what_he_said"]
    add("### What he said, by what has become of it")
    add("")
    add("Of %d things the owner said, **%d stand on lines where nothing exists**, %d on lines of which something exists in part, %d on lines that all work.%s" % (
        said["said"], said["every_line_at_nothing"], said["something_exists_in_part"], said["all_of_it_works"],
        " The oldest that stands at nothing is %d days old." % said["oldest_at_nothing_days"] if said["at_nothing"] else ""))
    add("")
    for x in said["at_nothing"][:NAMED]:
        add("- %s · **%s** %s *(lines: %s)*" % (x["on"], x["id"], x["says"], ", ".join(x["lines"]) or "none"))
    if len(said["at_nothing"]) > NAMED:
        add("- and %d more, newer." % (len(said["at_nothing"]) - NAMED))
    add("")
    chat = sh["the_chat"]
    if chat["messages"]:
        key = "compared_more_than_%d_days_ago" % AGAIN_AFTER
        add("### The chat, message by message")
        add("")
        add("%d messages of the owner are indexed (the last on %s): %d with words, %d that are a step of the work only, %d documents he passed on. **%d are carried by no entry of what he said.** %d were last compared with the list more than %d days ago; the last comparison was on %s." % (
            chat["messages"], chat["last_message_on"], chat["with_words"], chat["steps_of_work_only"], chat["documents_he_passed_on"], len(chat["carried_by_no_entry"]), len(chat[key]), AGAIN_AFTER, chat["last_compared_on"]))
        if chat["carried_by_no_entry"]:
            add("Not carried: messages %s." % ", ".join(str(n) for n in chat["carried_by_no_entry"]))
        if chat["entries_said_in_the_chat_that_no_message_names"]:
            add("Entries of what he said that no message is named for: %s." % ", ".join(chat["entries_said_in_the_chat_that_no_message_names"]))
        add("")
    ask = sh["asked_of_the_owner"]
    add("### What only the owner can decide, and waits (%d: %d put to him, %d never put)" % (ask["open"], ask["put_to_him_and_waiting"], ask["never_put_to_him"]))
    add("")
    add("He is asked only when the work cannot go on without him (O5). What waits is kept here so that a session's reading does not stand in its place unseen. At a status update at most one is put to him: the oldest that the most rests on.")
    add("")
    for q in ask["waiting"]:
        add("- %s (%s days) · **%s** %s *(%s%s)*" % (q.get("on"), q.get("days"), q.get("id"), q.get("asks"), "put to him on %s" % q["put_to_him"] if q.get("put_to_him") else "never put to him",
                                                   "; lines: %s" % ", ".join(q.get("lines") or []) if q.get("lines") else ""))
    if not ask["waiting"]:
        add("Nothing is written as waiting for him.")
    add("")
    night = sh["where_the_night_goes"]
    add("### Where the night goes")
    add("")
    add("The night feeds %d lines (counted by the machine and standing at least in part). **%d of them are in the weakest domains** (%s: those where seven lines in ten do not work).%s" % (
        night["lines_the_night_feeds"], night["of_them_in_the_weakest_domains"], ", ".join(night["the_weakest_domains"]) or "none",
        " In %s the night feeds nothing." % ", ".join(night["weak_domains_the_night_feeds_nothing_in"]) if night["weak_domains_the_night_feeds_nothing_in"] else ""))
    add("")
    add("| Domain | Lines | Do not work | Fed by the night | Rose in 30 days |")
    add("| --- | --- | --- | --- | --- |")
    for r in night["by_domain"]:
        add("| **%s** %s | %d | %s | %d | %d |" % (r["id"], r["name"], r["lines"], pct(r["share_that_does_not_work"]), r["fed_by_the_night"], r["rose_in_30_days"]))
    add("")
    scene, lib = sh["the_scene"], sh["the_library"]
    add("### The oldest definition beside the newest")
    add("")
    add("%d dances stand on the starting line; that line is the definition of 17 November. The drill of 13 December asks what BDF needs in the scene: of the %d dances it read, **%d answer every line it counts**; the best lacks %s of %d, the one in the middle lacks %s; %d more lines of the scene are made by nothing yet." % (
        lib["ready"], scene["dances_on_the_starting_line_in_the_drill"], scene["answer_every_line_the_drill_counts"], scene["the_best_dance_lacks"], scene["lines_the_drill_counts"],
        scene["the_middle_dance_lacks"], scene["lines_nothing_makes_yet"]))
    add("")
    add("### Where the library leans")
    add("")
    add("Of the dances of each part of the world that may be taught, how many stand on the starting line. A dance is listed under the first country written for it.")
    add("")
    add("| Part of the world | Dances listed | Teaching withheld | May be taught | On the starting line | Share |")
    add("| --- | --- | --- | --- | --- | --- |")
    for r in lib["by_part_of_the_world"]:
        add("| %s | %d | %d | %d | %d | %s |" % (r["part"], r["listed"], r["teaching_withheld"], r["may_be_taught"], r["ready"], pct(r["share_ready"])))
    add("")
    level = sh["the_level_desired"]
    add("### The level desired")
    add("")
    add("Of the %d parts of the product and conditions of the gate, %d carry a written measure of what is good enough. **%d carry none**: %s." % (
        level["parts_and_conditions"], level["with_a_written_measure"], len(level["with_none"]), ", ".join(level["with_none"]) or "none"))
    add("")
    word = sh["on_the_word_of_a_session"]
    add("### States on the word of a session (%d)" % word["lines"])
    add("")
    add("Lines written by hand that are said to work, or to work in part, where nothing is named that shows it (`shown_by`) and the machine counts nothing under them: %s%s." % (
        ", ".join(word["which"][:60]) or "none", " and %d more" % (len(word["which"]) - 60) if len(word["which"]) > 60 else ""))
    add("")
    months = sh["takes_months"]
    add("### What takes months and has not begun (%d of %d)" % (len(months["not_begun_by_their_own_words"]), months["items"]))
    add("")
    for x in months["not_begun_by_their_own_words"]:
        add("- **%s** %s" % (x["id"], x["says"]))
    add("")
    tj = sh["ties_to_judge_first"]
    add("### Ties that can be judged today (%d; the first %d)" % (tj["can_be_judged_today"], len(tj["first"])))
    add("")
    add("Both ends exist at least in part and nobody wrote what makes the tie hold or why it does not fit. A session, not the machine, writes that.")
    add("")
    for x in tj["first"]:
        add("- **%s ↔ %s.** %s ↔ %s" % (x["between"][0], x["between"][1], x["says"][0], x["says"][1]))
    add("")
    return w
