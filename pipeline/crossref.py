"""Cross-reference: the statements that are compared by rule (7 December 2026; LEDGER rule 12).

The owner: "crossreferencing is prob the most important rule". Nothing is put before a person on one witness. For many
dances the library already holds the same thing said by sources that do not depend on each other, and nothing compared
them. This stage compares them and writes, for each statement, who holds it and who says otherwise.

  counted   How teachers count the dance aloud. Witnesses: teachers of different channels, each in a filmed lesson. A
            teacher who counts "5-6-7-8" and one who counts "1-2-3-4" agree (to four or eight); one who counts "1-2-3"
            does not. It is what teachers say, not the meter: samba teachers count three steps over two beats.
  tempo     How fast its music is. Witnesses of two kinds: the tempo the dance's research gives (words, taken from
            written sources) and the measured tempo of each recording offered for the dance (a measure of the sound).
  said      (17 December 2026) What the dance's profile states in words: where it comes from, who dances it, when.
            Each statement stands on one source. `pipeline/witness.py` reads it against the other sources gathered for
            the dance and writes down which of them state the same and which state it otherwise, each with its
            sentence. The rule is applied here. A witness is a source of another kind than the statement's own: the
            heritage register, a book, a work of scholarship, a site, against the encyclopedia. The encyclopedia in
            another language is the same encyclopedia; that it says the same is counted on its own and holds nothing.
            So is a source of another kind that says it in the words of the statement's own source: one was copied
            from the other (seen in the first run: the encyclopedia's sentences were the register's).

A statement is held when at least two witnesses agree and they outnumber those who say otherwise. The dissent stays in
the record, by name. A dance with one witness is counted as waiting for a second; nothing is concluded about it.

What this is not: a reader. Two readers of one source check a reading; they are not two witnesses
(`VULNERABILITIES.md` C1). No model is asked here and no service: everything compared is already in the repository.
"""
import collections
import os
import re
import statistics

from .music import _n, offered
from .near import save_if_changed
from .tempo import dance_tempo, fits

CONTRACT = "da_crossref_v1"
FAMILIES = (("to two, four or eight", frozenset((2, 4, 7, 8, 16))), ("to three or six", frozenset((3, 6))), ("to twelve", frozenset((10, 11, 12))))


def said_count(scheme):
    """The largest count a teacher says aloud, from the study's note of how the lesson counts. None when the lesson
    counts in words ("slow-slow-quick-quick"). A meter written as 3/4 is not a count."""
    text = re.sub(r"\b\d{1,2}/(?:2|4|8|16)\b", " ", str(scheme or ""))
    nums = [int(x) for x in re.findall(r"(?<![\d.])\d{1,2}(?![\d.])", text) if 1 <= int(x) <= 16]
    return max(nums) if nums else None


def family(n):
    """Counts that are one way of counting: a salsa teacher's 7 is an eight with a silent beat; 4 is half an eight."""
    for name, members in FAMILIES:
        if n in members:
            return name
    return {5: "to five", 9: "to nine"}.get(n, "to %d" % n)


def counted(lessons):
    """lessons: [(channel, lesson id, the study's note of how the lesson counts)] of one dance. One voice a teacher."""
    voices = {}
    for channel, vid, scheme in sorted(lessons, key=lambda x: (str(x[0]), str(x[1]))):
        n, key = said_count(scheme), _n(channel or "")
        if n and key and key not in voices:
            voices[key] = {"teacher": channel, "lesson": vid, "says": " ".join(str(scheme).split())[:120], "count": n}
    if not voices:
        return None
    groups = {}
    for w in voices.values():
        groups.setdefault(family(w["count"]), []).append(w)
    name, held = sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))[0]
    against = [w for k, v in sorted(groups.items()) if k != name for w in v]
    return {"says": "teachers count it aloud " + name, "count": sorted(collections.Counter(w["count"] for w in held).items(), key=lambda kv: (-kv[1], -kv[0]))[0][0],
            "held_by": len(held), "against": len(against), "held": len(held) >= 2 and len(held) > len(against), "witnesses": held[:6], "say_otherwise": against[:4]}


def _fold(bpm):
    """One tempo counted in halves or in doubles is the same beat: bring it between 70 and 140."""
    while bpm < 70:
        bpm *= 2
    while bpm >= 140:
        bpm /= 2
    return bpm


def too_wide(span):
    """True when every tempo lies in the span at some reading (as measured, at half, at double), by the same give `fits` allows."""
    return span[1] * 1.08 >= 2 * span[0] * 0.92


def tempo(text, meter, measured):
    """text, meter: what the dance's research gives. measured: [{"bpm", "performer", "title", "recording", "named_by"}]
    of the recordings offered for the dance. A performer is one witness however many of their recordings were measured."""
    span = dance_tempo(text, meter)
    people = lambda rows: len({_n(r["performer"]) for r in rows})
    if not span and not measured:
        return None
    if span:
        agree = [dict(r, how=fits(r["bpm"], span)) for r in measured if fits(r["bpm"], span) != "outside"]
        other = [r for r in measured if fits(r["bpm"], span) == "outside"]
        # A witness must be able to say no. A measure is read as it is, at half or at double, with a twelfth of give on each
        # side: so a span whose top is twice its bottom holds every tempo, and no measure can confirm it (found on 13 December
        # reading the first orders for teaching music: flamenco, "60-200", was "held" by two recordings at 92 and 164).
        wide = too_wide(span)
        held_by = 1 + (0 if wide else people(agree))
        out = {"says": "its music runs at " + " ".join(str(text).split())[:80], "beats_a_minute": span, "witnesses": [{"who": "the dance's research", "says": " ".join(str(text).split())[:80]}] + ([] if wide else agree[:6])}
        if wide:
            out["too_wide_for_a_measure_to_test"] = "the research gives a span whose top is about twice its bottom or more: every tempo lies in it at some reading, so it names several forms and a measure can neither confirm nor refuse it"
    else:                                                            # the research gives no tempo: recordings can still agree with each other
        middle = statistics.median(_fold(r["bpm"]) for r in measured)
        agree = [r for r in measured if abs(_fold(r["bpm"]) - middle) <= middle * 0.08]
        other = [r for r in measured if r not in agree]
        held_by = people(agree)
        out = {"says": "its music runs at about %d beats a minute (or half, or double)" % round(middle), "beats_a_minute": [round(middle * 0.92), round(middle * 1.08)], "witnesses": agree[:6]}
    return dict(out, measured=sorted(round(r["bpm"], 1) for r in measured), held_by=held_by, against=people(other), held=held_by >= 2 and held_by > people(other), say_otherwise=other[:4])


def said(cl, sources, reading, fp):
    """What a dance's profile states in words, with its second witnesses. cl: witness.claims(record); sources:
    witness.listed(record); reading: the dance's entry written by pipeline/witness.py, or None; fp: the fingerprint of
    the record as it stands (a reading of older statements is not used)."""
    from . import witness as W
    out = {"statements": len(cl), "held": 0, "another_kind_says_it_in_the_same_words": 0, "the_same_encyclopedia_says_it_too": 0, "a_source_says_otherwise": 0, "on_one_source": len(cl)}
    if not (isinstance(reading, dict) and reading.get("version") == W.VERSION and reading.get("verdict") == "read" and reading.get("fingerprint") == fp):
        out["waits"] = "to be read against the other sources gathered for it" if W.readable(cl, sources) else "nothing was gathered to read it against: it was researched from one text"
        return out
    cut = lambda ws: [{"source": w.get("source"), "kind": w.get("kind"), "quote": str(w.get("quote") or "")[:240]} for w in ws]
    found = []
    for s in reading.get("statements") or []:
        too = [w for w in s.get("said_too") or [] if isinstance(w, dict)]
        same = [w for w in too if w.get("the_same_encyclopedia")]
        copied = [w for w in too if not w.get("the_same_encyclopedia") and w.get("in_the_same_words")]
        other = [w for w in too if not w.get("the_same_encyclopedia") and not w.get("in_the_same_words")]
        against = [w for w in s.get("said_otherwise") or [] if isinstance(w, dict)]
        held = bool(other) and 1 + len(other) > len(against)         # its own source and those of another kind in their own words, against all who say otherwise
        out["held"] += 1 if held else 0
        out["another_kind_says_it_in_the_same_words"] += 1 if (copied and not held) else 0
        out["the_same_encyclopedia_says_it_too"] += 1 if (same and not held and not copied) else 0
        out["a_source_says_otherwise"] += 1 if against else 0
        if too or against:
            found.append({"says": s.get("text"), "stands_on": W.kind(s.get("stands_on")), "held": held, "witnesses": cut(other), "in_the_same_words": cut(copied),
                          "the_same_encyclopedia_says_it_too": cut(same), "say_otherwise": cut(against)})
    out["on_one_source"] = len(cl) - out["held"] - out["another_kind_says_it_in_the_same_words"] - out["the_same_encyclopedia_says_it_too"]
    out.update(read_on=str(reading.get("asked_at") or "")[:10], found=found)
    return out


def compute(studies, names, profiles, music, tempos, stated=None):
    """studies: moves.read_studies(); names: {slug: name}; profiles: {slug: the research's music profile};
    music: music_results.json; tempos: music_tempo.json; stated: {slug: said(...)} for every published dance."""
    stated = stated or {}
    lessons = {}
    for slug, vid, channel, ex in studies:
        scheme = str(ex.get("counting_scheme") or "").strip()
        if scheme and scheme.lower() not in ("null", "none", "n/a"):
            lessons.setdefault(slug, []).append((channel, vid, scheme))
    dances = {}
    for slug in sorted(set(lessons) | {s for s in profiles if s in names} | {s for s in stated if s in names}):
        entry = {}
        if stated.get(slug):
            entry["said"] = stated[slug]
        c = counted(lessons.get(slug) or [])
        if c:
            entry["counted"] = c
        mp = profiles.get(slug) or {}
        measured = []
        for r in ((music.get(slug) or {}).get("recordings") or []) if isinstance(music.get(slug), dict) else []:
            cat = r.get("catalogue") or {} if isinstance(r, dict) else {}
            t = tempos.get(cat.get("id")) or {}
            if isinstance(r, dict) and offered(r) and t.get("measured") and t.get("bpm"):
                measured.append({"bpm": t["bpm"], "performer": cat.get("artist") or "", "title": cat.get("title"), "recording": cat.get("id"),
                                 "named_by": "catalogues" if (r.get("named") or {}).get("named_by") == "catalogues" else "research"})
        t = tempo(mp.get("tempo_bpm"), mp.get("meter"), measured)
        if t:
            entry["tempo"] = t
        if entry:
            dances[slug] = dict(entry, name=names.get(slug) or slug)
    has = lambda kind, test: sum(1 for d in dances.values() if kind in d and test(d[kind]))
    counts = {"dances_whose_teachers_count_aloud": has("counted", lambda c: True), "counted_and_held_by_two_teachers": has("counted", lambda c: c["held"]),
              "counted_by_one_teacher_waiting_for_a_second": has("counted", lambda c: c["held_by"] == 1 and not c["against"]),
              "counted_and_the_teachers_do_not_agree": has("counted", lambda c: not c["held"] and c["held_by"] + c["against"] >= 2),
              "counted_held_with_a_teacher_who_says_otherwise": has("counted", lambda c: c["held"] and c["against"]),
              "dances_with_a_tempo_from_the_research_or_a_measure": has("tempo", lambda t: True), "tempo_held_by_two_witnesses": has("tempo", lambda t: t["held"]),
              "tempo_with_one_witness_waiting_for_a_second": has("tempo", lambda t: not t["held"] and not t["against"]),
              "tempo_where_the_measure_says_otherwise": has("tempo", lambda t: not t["held"] and t["against"]),
              "tempo_where_the_research_span_is_too_wide_to_test": has("tempo", lambda t: bool(t.get("too_wide_for_a_measure_to_test")))}
    words = [d["said"] for d in dances.values() if "said" in d]
    counts.update({"statements_the_profiles_make_in_words": sum(w["statements"] for w in words),
                   "statements_held_by_a_second_source_of_another_kind": sum(w["held"] for w in words),
                   "statements_another_kind_of_source_says_in_the_same_words": sum(w["another_kind_says_it_in_the_same_words"] for w in words),
                   "statements_the_same_encyclopedia_says_too_in_another_language": sum(w["the_same_encyclopedia_says_it_too"] for w in words),
                   "statements_a_source_says_otherwise": sum(w["a_source_says_otherwise"] for w in words),
                   "statements_on_one_source": sum(w["on_one_source"] for w in words),
                   "dances_read_for_a_second_witness": sum(1 for w in words if "read_on" in w),
                   "dances_waiting_to_be_read_for_one": sum(1 for w in words if str(w.get("waits") or "").startswith("to be read")),
                   "dances_researched_from_one_text": sum(1 for w in words if str(w.get("waits") or "").startswith("nothing was gathered"))})
    return {"contract": CONTRACT,
            "what_this_is": "For each dance, statements compared across witnesses that do not depend on each other, by rule. counted: how teachers of different channels count the dance aloud (what they say, not the meter). said: what its profile states in words, each statement with the sources of another kind that state the same and those that state it otherwise, as two models read them (pipeline/witness.py); the encyclopedia in another language is counted on its own and holds nothing. tempo: how fast its music is, by the dance's research and by the measured tempo of recordings offered for it. held is true when at least two witnesses agree and outnumber those who say otherwise; say_otherwise names the dissent. One witness is not a conclusion.",
            "counts": counts, "dances": dances}


def run(root="."):
    from .common import Report, jload, today
    from .moves import read_studies
    from .near import load_docs, WITHHELD
    from .research import RESULTS_DIR
    rep = Report("crossref")
    docs = load_docs(root)
    may = {s for s, d in docs.items() if d.get("state") not in WITHHELD and not (d.get("card") or {}).get("_is_sacred")}
    from . import witness as W
    profiles, stated = {}, {}
    published = {s for s, d in docs.items() if d.get("state") != "not_published"}     # a dance whose teaching is withheld still has its story told: its statements count
    for slug in sorted(may | published):
        rec = jload(os.path.join(root, RESULTS_DIR, slug + ".json"), {}) or {}
        mp = (rec.get("profile") or {}).get("music_profile") or {}
        if slug in may and isinstance(mp, dict) and mp:
            profiles[slug] = mp
        cl = W.claims(rec)
        if slug in published and cl:
            stated[slug] = said(cl, W.listed(rec), jload(os.path.join(root, W.OUT_DIR, slug + ".json"), None), W.fingerprint(rec))
    obj = compute(read_studies(root, may), {s: docs[s].get("name") or s for s in may | published}, profiles,
                  jload(os.path.join(root, "music_results.json"), {}) or {}, jload(os.path.join(root, "music_tempo.json"), {}) or {}, stated)
    for k, v in obj["counts"].items():
        rep.inc(k, v)
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, "public", "catalog", "crossref.json"), obj, today()) else 0)
    return rep.finish()
