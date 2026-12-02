"""Which dances stand near which, and how easy a dance is to enter (2 December 2026).

Made by rule from what the door already holds for each dance: no model is asked and no service is called, so it costs
nothing and can be made again every night. A link between two dances is either named by a profile (it grew out of, it
was influenced by, related) or measured (same country, same region, same family, same meter, tempos that overlap,
shared instruments, danced the same way: alone, in a pair, in a group). Every link carries its reasons, so that a
mentor can say why it leads a learner from one dance to the next.

A dance whose teaching is withheld is never a place to lead a learner to. The entry measure is a first rule of thumb
and says so: no learner has tested it.
"""
import glob
import json
import os
import re

from .music import _n

CONTRACT = "da_near_v1"
WITHHELD = ("teaching_withheld", "story_ready_teaching_withheld")
KEEP = 8
FLOOR = 1.5
PAIR = ("partner", "couple", "lead and follow", "lead follow", "follower", "embrace", "in pairs", "pair")
GROUP = ("circle", "line", "chain", "group", "procession", "square", "longways", "ring", "row")
BEGIN = ("beginner", "beginners", "absolute", "basics", "basic", "first steps", "from zero", "easy")


def how_danced(mv):
    t = " " + _n(str(mv.get("partnering") or "") + " " + str(mv.get("formation_and_space") or "")) + " "
    if not t.strip():
        return None
    if any(" " + w + " " in t for w in ("solo", "alone", "no partner", "unpartnered")) and not any(" " + w in t for w in ("couple", "partner ")):
        return "alone"
    if any(" " + w in t for w in PAIR):
        return "pair"
    if any(" " + w in t for w in GROUP):
        return "group"
    return "alone" if " solo" in t else None


def tempo(mp):
    nums = [int(x) for x in re.findall(r"\d{2,3}", str(mp.get("tempo_bpm") or "")) if 30 <= int(x) <= 300]
    return (min(nums), max(nums)) if nums else None


def instruments(mp):
    out = set()
    for i in mp.get("instruments") or []:
        w = _n(str(i).split("(")[0])
        if w:
            out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


def features(doc):
    c, p = doc.get("card") or {}, doc.get("profile") or {}
    mv, mp = p.get("movement_profile") or {}, p.get("music_profile") or {}
    lessons = [l for l in (c.get("tutorials") or []) if isinstance(l, dict)]
    named = {}
    for s in c.get("related_slugs") or []:
        named[str(s)] = "related"
    return {"slug": doc.get("slug"), "name": doc.get("name") or c.get("name"), "state": doc.get("state"), "withheld": doc.get("state") in WITHHELD or bool(c.get("_is_sacred")),
            "researched": bool(p), "country": _n(c.get("country")), "region": _n(c.get("region")), "family": _n(c.get("family")), "meter": _n(mp.get("meter")), "tempo": tempo(mp),
            "instruments": instruments(mp), "how": how_danced(mv), "difficulty": _n(mv.get("difficulty")), "lessons": lessons, "named": named,
            "connections": [x for x in (p.get("connections") or []) if isinstance(x, dict)],
            "counted": any(re.search(r"\d", str(s)) for s in ((p.get("teaching") or {}).get("basic_steps") or []))
                       or any(str(s.get("counts") or "").strip() for l in (doc.get("lessons") or []) for s in (l.get("steps") or []) if isinstance(s, dict))}


def entry(f):
    """How easy the dance is to begin, 0 to 100, with its reasons. None for a dance that is not taught."""
    if f["withheld"] or not f["researched"]:
        return None
    score, why = 0, []

    def add(n, reason):
        nonlocal score
        score += n
        why.append(reason)

    if "beginner" in f["difficulty"]:
        add(25, "its profile calls it a beginner's dance")
    elif "intermediate" in f["difficulty"]:
        add(12, "its profile calls it intermediate")
    if f["lessons"]:
        add(15, "a lesson was found")
        if len(f["lessons"]) >= 3:
            add(10, "three lessons or more were found")
        if any("beginner" in _n(l.get("level")) or any(w in " " + _n(l.get("title")) + " " for w in BEGIN) for l in f["lessons"]):
            add(10, "a lesson is made for beginners")
    if f["counted"]:
        add(15, "its steps are on record with counts")
    if f["how"] in ("alone", "group"):
        add(10, "no partner is needed")
    if f["tempo"] and f["tempo"][0] <= 110:
        add(5, "it can be danced slowly")
    if f["state"] == "active_ready":
        add(10, "its page holds everything on the starting line")
    return {"score": min(score, 100), "because": why, "measure": "a first rule of thumb; not tested with learners"}


def compute(docs):
    feats = {s: features(d) for s, d in docs.items()}
    by_name = {}
    for s, d in docs.items():
        c = d.get("card") or {}
        for nm in [s.replace("-", " "), d.get("name")] + list(c.get("aliases") or []):
            if _n(nm):
                by_name.setdefault(_n(nm), s)
    for s, f in feats.items():                                    # what a profile names, as slugs
        for x in f["connections"]:
            t = by_name.get(_n(x.get("name")))
            if t and t != s:
                f["named"][t] = _n(x.get("relation")) or "related"
    rel = {"parent": "it grew out of this dance", "influence": "it was influenced by this dance", "child": "this dance grew out of it", "related": "its profile names this dance"}
    out = {}
    for s, a in feats.items():
        if not a["researched"]:
            continue
        rows = []
        for t, b in feats.items():
            if t == s or b["withheld"] or not b["researched"] or b["state"] == "not_published":
                continue
            sc, why = 0.0, []
            if t in a["named"]:
                sc += 3
                why.append(rel.get(a["named"][t], "its profile names this dance (" + a["named"][t] + ")"))
            if s in b["named"]:
                sc += 2
                why.append("the other dance's profile names it")
            if a["country"] and a["country"] == b["country"]:
                sc += 1
                why.append("same country")
            elif a["region"] and a["region"] == b["region"]:
                sc += 0.5
                why.append("same region")
            if a["family"] and a["family"] == b["family"]:
                sc += 0.5
                why.append("same family of dances")
            if a["meter"] and a["meter"] == b["meter"]:
                sc += 0.3
                why.append("same meter")
            if a["tempo"] and b["tempo"] and min(a["tempo"][1], b["tempo"][1]) - max(a["tempo"][0], b["tempo"][0]) >= 15:
                sc += 0.3
                why.append("tempos that overlap")
            both = a["instruments"] & b["instruments"]
            if both and len(both) / len(a["instruments"] | b["instruments"]) >= 0.25:
                sc += round(len(both) / len(a["instruments"] | b["instruments"]), 2)
                why.append("shared instruments: " + ", ".join(sorted(both)[:4]))
            if a["how"] and a["how"] == b["how"]:
                sc += 0.3
                why.append({"alone": "both danced alone", "pair": "both danced in a pair", "group": "both danced in a group"}[a["how"]])
            if sc >= FLOOR:
                rows.append({"slug": t, "name": b["name"], "score": round(sc, 2), "why": why})
        rows.sort(key=lambda r: (-r["score"], r["slug"]))
        out[s] = {"entry": entry(a), "near": rows[:KEEP]}
    return out


def load_docs(root="."):
    docs = {}
    for f in sorted(glob.glob(os.path.join(root, "public", "catalog", "d", "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception:
            continue
        if isinstance(d, dict) and d.get("slug"):
            docs[d["slug"]] = d
    return docs


def save_if_changed(path, obj, day):
    """The day in the file moves only when what the file says has changed."""
    try:
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh)
    except Exception:
        old = None
    if isinstance(old, dict) and {k: v for k, v in old.items() if k != "updated"} == obj:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(dict(obj, updated=day), fh, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    return True


def run(root="."):
    from .common import Report, today
    rep = Report("near")
    docs = load_docs(root)
    near = compute(docs)
    rep.inc("dances_read", len(docs))
    rep.inc("dances_with_a_page_of_links", len(near))
    rep.inc("dances_with_a_near_dance", sum(1 for v in near.values() if v["near"]))
    rep.inc("dances_with_no_near_dance", sum(1 for v in near.values() if not v["near"]))
    rep.inc("links", sum(len(v["near"]) for v in near.values()))
    rep.inc("links_named_by_a_profile", sum(1 for v in near.values() for r in v["near"] if any("names" in w or "grew out" in w or "influenced" in w for w in r["why"])))
    rep.inc("dances_with_an_entry_measure", sum(1 for v in near.values() if v["entry"]))
    obj = {"contract": CONTRACT, "what_this_is": "For every researched dance: the dances near it, each with its reasons, and a first measure of how easy it is to begin. Made by rule from the library, with no model. A dance whose teaching is withheld is never offered as a next dance.", "dances": near}
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, "public", "catalog", "near.json"), obj, today()) else 0)
    return rep.finish()
