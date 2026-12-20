"""The map of every place where knowledge about dances lives, counted and asked every night (19 December 2026).

The owner, that day: "I want to feel that there is absolute control of the concept of turning crumbs into one piece, and
I want to feel absolute control that you command all the available sources that have information in them, and that you
know how to take the information out of all these sources, and you know how to consolidate everything into one body of
evidence from which one can go quickly to the next stage, the agent ... that works with the client on the dance." And:
"I do not know where your barriers are, and where you do good work and where you do not."

Until that day there was no map. A source entered the machine when a message asked for it (the encyclopedia in November,
the register, books, lessons, three indexes of scholarship on 17 December), and nothing said which places exist that the
machine does not read, or why. `INTELLIGENCE_PICTURE.md` holds a table of nineteen families written on 30 November "from
general knowledge of the sources". This stage makes the map a thing the machine keeps and measures.

The map itself is kept by hand: `pipeline_state/places.json`. Fifteen kinds of place (encyclopedias, registers of
heritage, scholarship, books, newspapers, museums and archives, films of the dance, lessons, people who talk about a
dance, steps written down, music, movement as numbers, peoples and places, people, other minds), and under each the
places, each with one state:
  read     the night reads it (and `takes` says what it takes: facts, or only a check, a look, a measure)
  open     free to read, and the night does not read it
  his      waits for a step that is the owner's: a free account, a key, a message carried
  closed   by money, by its terms, by rights, by a rule of the owner's, or because no machine has a door: `why` says which
  unknown  never asked

What the stage does every night, with no model:
  1. It refuses a map that contradicts itself (a place that is read by no stage, a closed place with no reason).
  2. It asks each open place that has an address one small question, once, and writes whether it answered the night's
     machines: a place that answers a person's browser may refuse a machine in a data centre, and the other way round.
  3. It counts the road in four links and writes it where every session and every outside mind reads it first
     (`public/catalog/places.json`; the page `VISION_AND_LIST.md`; `OUTSIDE_BRIEF.md`):
       the places       how many are on the map, read, open, waiting for him, closed, never asked
       the taking       from how many of the places read is what they say taken, and from how many is it only checked
       the one body     how many dances are known in one way only; what lies side by side and is compared by nothing
       to the agent     how many dances have a small ready file; whether its statements carry a grade; whether any
                        agent was ever given the door

What this is not. The map is a session's list: 56 of its 73 places were written from general knowledge on the day it
was made, and say so in `checked`. A place that answers is not a place that is read: it is a door that opens. And the
count of places is no measure of knowledge: one place read well is worth ten that are listed.
"""
import os

from .common import HttpError, Report, http, jload, jsave, today, warn
from .near import save_if_changed

CONTRACT = "da_places_v1"
HAND = os.path.join("pipeline_state", "places.json")
ASKED = os.path.join("pipeline_state", "places_asked.json")
OUT = os.path.join("public", "catalog", "places.json")
STATES = ("read", "open", "his", "closed", "unknown")
TAKES = ("facts", "checks", "looks", "measures", "nothing")
NOT_A_STAGE = ("crawl", "session")             # the daily crawl is a workflow of its own; a session is the assistant at work


def places(doc):
    return [dict(p, kind=k.get("kind"), kind_id=k.get("id")) for k in (doc or {}).get("kinds") or [] for p in k.get("places") or []]


def problems(doc, stages=()):
    """What is wrong with the map as written, as sentences. A map that says a place is read and names no stage that reads
    it, or that a place is closed and not why, tells the owner something nobody knows."""
    out, seen = [], set()
    for p in places(doc):
        i = str(p.get("id") or "?")
        if i in seen:
            out.append("%s is written twice" % i)
        seen.add(i)
        for key in ("name", "holds", "checked"):
            if not str(p.get(key) or "").strip():
                out.append("%s has no '%s'" % (i, key))
        if p.get("state") not in STATES:
            out.append("%s has a state the map does not know: %r" % (i, p.get("state")))
        if p.get("takes") not in TAKES:
            out.append("%s takes something the map does not know: %r" % (i, p.get("takes")))
        if p.get("state") == "read":
            by = p.get("by") or []
            if not by:
                out.append("%s is said to be read, and no stage is named that reads it" % i)
            for s in by:
                if stages and s not in stages and s not in NOT_A_STAGE:
                    out.append("%s is said to be read by '%s', which is no stage of the night" % (i, s))
            if p.get("takes") == "nothing":
                out.append("%s is said to be read, and nothing is said to be taken from it" % i)
        elif p.get("takes") != "nothing":
            out.append("%s is not read, and something is said to be taken from it" % i)
        if p.get("state") == "closed" and not str(p.get("why") or "").strip():
            out.append("%s is closed and the map does not say why" % i)
        if p.get("state") == "his" and not str(p.get("whose") or "").strip():
            out.append("%s waits for the owner and the map does not say for which step" % i)
        if p.get("probe") and not (str((p["probe"] or {}).get("address") or "").startswith("https://") and (p["probe"] or {}).get("expect")):
            out.append("%s has an address to ask that is not whole" % i)
    return out


def ask(place):
    """One small question to one open place: {"answers": yes or no, "how": what came back}. Nothing of the answer is kept."""
    probe = place.get("probe") or {}
    try:
        _, body, _ = http(probe["address"], timeout=25, retries=0)
    except HttpError as e:
        return {"answers": False, "how": "HTTP %s" % e.code}
    except Exception as e:
        return {"answers": False, "how": type(e).__name__}
    return {"answers": True, "how": "answered"} if str(probe["expect"]) in (body or "") else {"answers": False, "how": "answered without what was expected"}


def road(doc, asked, root="."):
    """The road from crumbs to the agent, in four links, each a few numbers read from the machine's own files."""
    ps = places(doc)
    by_state = {s: sum(1 for p in ps if p.get("state") == s) for s in STATES}
    read = [p for p in ps if p.get("state") == "read"]
    open_asked = [p for p in ps if p.get("state") == "open" and p.get("probe")]
    dossier = (jload(os.path.join(root, "public", "catalog", "dossier.json"), {}) or {}).get("counts") or {}
    small = os.path.join(root, "public", "catalog", "b")
    files = [f for f in (os.listdir(small) if os.path.isdir(small) else []) if f.endswith(".json")]
    grades = [(jload(os.path.join(small, f), {}) or {}).get("grades") for f in files]              # written by `bundle` from the dossier and the reader of pairs (the list, X7), since 20 December 2026
    graded = sum(1 for g in grades if g)
    holding = sum(1 for g in grades if isinstance(g, dict) and int((g.get("counts") or {}).get("held") or 0) > 0)
    return {
        "the_places": dict({"on_the_map": len(ps), "kinds": len((doc or {}).get("kinds") or [])}, **dict(by_state, **{
            "open_places_with_an_address_to_ask": len(open_asked), "of_them_answered_the_night_when_last_asked": sum(1 for p in open_asked if (asked.get(p["id"]) or {}).get("answers")),
            "written_from_general_knowledge_and_not_checked": sum(1 for p in ps if str(p.get("checked") or "").startswith("not checked"))})),
        "the_taking": {"places_read": len(read), "what_they_say_is_taken": sum(1 for p in read if p.get("takes") == "facts"),
                       "only_checked_against_a_profile": sum(1 for p in read if p.get("takes") == "checks"),
                       "only_looked_at_or_measured": sum(1 for p in read if p.get("takes") in ("looks", "measures"))},
        "the_one_body": {"published_dances": int(dossier.get("dances") or 0), "known_in_one_way_only_by_words": int(dossier.get("dances_known_by_words_alone") or 0),
                         "subjects_two_kinds_of_source_speak_of": int(dossier.get("subjects_of_a_dance_two_kinds_or_more_speak_of") or 0),
                         "of_those_nothing_compares": int(dossier.get("of_those_nothing_compares") or 0),
                         "statements_in_words": int(dossier.get("statements_in_words") or 0), "of_them_held_by_a_second_kind_of_source": int(dossier.get("statements_in_words_held") or 0)},
        "to_the_agent": {"dances_with_a_small_ready_file": len(files), "of_them_with_a_grade_on_what_they_state": graded,
                         "of_them_in_which_a_second_kind_of_source_holds_something": holding,
                         "agents_ever_given_the_door": len((doc or {}).get("agents_given_the_door") or [])}}


def sentences(r):
    """The road as four sentences, the same four every time: what a session says first, and what an outside mind is shown."""
    p, t, b, a = r["the_places"], r["the_taking"], r["the_one_body"], r["to_the_agent"]
    return [
        "The places: %d places where knowledge about dances lives are on the map, in %d kinds. The night reads %d. %d are free to read and are not read; %d wait for a step of the owner's; %d are closed; %d were never asked."
        % (p["on_the_map"], p["kinds"], p["read"], p["open"], p["his"], p["closed"], p["unknown"]),
        "The taking: of the %d places read, what the place says is taken from %d; %d are read only for whether they state what a profile already states; %d are only looked at or measured."
        % (t["places_read"], t["what_they_say_is_taken"], t["only_checked_against_a_profile"], t["only_looked_at_or_measured"]),
        "The one body: of %d published dances, %d are known in one way only, by words. Two kinds of source speak of the same subject of a dance %d times, and nothing compares them %d times. Of %d statements in words, %d are held by a second kind of source."
        % (b["published_dances"], b["known_in_one_way_only_by_words"], b["subjects_two_kinds_of_source_speak_of"], b["of_those_nothing_compares"], b["statements_in_words"], b["of_them_held_by_a_second_kind_of_source"]),
        "To the agent: %d dances have a small ready file for an agent; %d of those files say, subject by subject, what stands behind what they state, and in %d a second kind of source holds something; %d agents were ever given the door."
        % (a["dances_with_a_small_ready_file"], a["of_them_with_a_grade_on_what_they_state"], a.get("of_them_in_which_a_second_kind_of_source_holds_something", 0), a["agents_ever_given_the_door"])]


def run(root=".", asking=True):
    from .run import DAILY
    rep = Report("places")
    doc = jload(os.path.join(root, HAND), {}) or {}
    wrong = problems(doc, DAILY)
    for w in wrong[:20]:
        rep.error("the map: " + w)
    asked = jload(os.path.join(root, ASKED), {}) or {}
    day = today()
    for p in places(doc):
        if p.get("state") == "open" and p.get("probe") and asking:
            got = ask(p)
            asked[p["id"]] = dict(got, on=day, first_answered=(asked.get(p["id"]) or {}).get("first_answered") or (day if got["answers"] else None))
            rep.inc("open_places_asked")
            rep.inc("open_places_that_answered" if got["answers"] else "open_places_that_did_not_answer")
            if not got["answers"]:
                warn("places", p["id"], got["how"])
    asked = {k: v for k, v in asked.items() if k in {p["id"] for p in places(doc)}}
    jsave(os.path.join(root, ASKED), asked)
    r = road(doc, asked, root)
    for k in ("on_the_map",) + STATES + ("written_from_general_knowledge_and_not_checked",):
        rep.inc("places_" + k, r["the_places"][k])
    rep.inc("places_read_whose_words_are_taken", r["the_taking"]["what_they_say_is_taken"])
    rep.inc("places_read_and_only_checked_looked_at_or_measured", r["the_taking"]["only_checked_against_a_profile"] + r["the_taking"]["only_looked_at_or_measured"])
    rep.inc("dances_with_a_small_ready_file", r["to_the_agent"]["dances_with_a_small_ready_file"])
    rep.inc("small_files_with_a_grade", r["to_the_agent"]["of_them_with_a_grade_on_what_they_state"])
    rep.inc("small_files_in_which_a_second_kind_holds_something", r["to_the_agent"]["of_them_in_which_a_second_kind_of_source_holds_something"])
    rep.inc("agents_ever_given_the_door", r["to_the_agent"]["agents_ever_given_the_door"])
    out = {"contract": CONTRACT, "what_this_is": (doc.get("what_this_is") or ""), "states": doc.get("states") or {}, "takes": doc.get("takes") or {},
           "the_road": r, "the_road_in_words": sentences(r),
           "kinds": [{"id": k.get("id"), "kind": k.get("kind"), "what_they_know": k.get("what_they_know"),
                      "places": [dict({x: v for x, v in p.items() if x != "probe"}, **({"asked": asked[p["id"]]} if p.get("id") in asked else {})) for p in k.get("places") or []]}
                     for k in doc.get("kinds") or []],
           "what_is_wrong_with_the_map": wrong}
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, OUT), out, day) else 0)
    return rep.finish()
