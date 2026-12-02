"""Which dances stand near which, how easy a dance is to enter, and what the library still lacks (2 December 2026).

Made by rule from what the door already holds for each dance: no model is asked and no service is called, so it costs
nothing and is made again every night. A link between two dances is either named (a researched profile says one grew
out of the other, influenced it, is its sibling or its variant; or a page lists it as related) or measured (same
country, same region, same family, same meter, tempos that overlap, shared instruments, danced the same way). Every
link carries its reasons, so that a mentor can say why it leads a learner from one dance to the next.

A dance whose teaching is withheld is never a place to lead a learner to. The entry measure is a first rule of thumb
and says so: no learner has tested it.

Reading the names that profiles give each other also shows what is missing, and the file says it: dances on the list
that researched pages name and that were never researched (the research stage takes the most named first), dances
that are named and are not on the list at all, and pages that look like two pages for one dance.
"""
import glob
import json
import os
import re
import urllib.parse

from .music import _n

CONTRACT = "da_near_v1"
WITHHELD = ("teaching_withheld", "story_ready_teaching_withheld")
KEEP = 8
FLOOR = 1.5
NOTHING_SAID = ("not described", "not specified", "none described", "none specified", "none mentioned", "unknown", "n a")
NO_PARTNER = ("no partner interaction", "no partner", "no partners", "not a partner", "non partner", "without a partner", "without partner", "without partners", "no partnering", "not partnered", "unpartnered")
PAIR = ("partner", "partners", "partnered", "partnering", "couple", "couples", "pair", "pairs", "embrace", "lead and follow", "lead follow", "lead and follower", "leader and follower", "closed position", "closed hold", "leads", "follows")
GROUP = ("circle", "circles", "semicircle", "line", "lines", "chain", "chains", "ring", "rings", "row", "rows", "group", "groups", "procession", "ensemble", "communal", "longways", "column", "columns")
SOLO = ("solo", "soloist", "alone", "individual", "individually", "individualistic")
BEGIN = ("beginner", "beginners", "absolute", "basics", "basic", "first steps", "from zero", "easy")
SAME_WAY = {"alone": "both danced alone", "pair": "both danced in a pair", "group": "both danced in a group"}


def _has(t, words):
    return any(" " + w + " " in t for w in words)


def _cues(s):
    """(no partner is said, a pair is said, a group is said, alone is said), or None when the field says nothing."""
    t = " " + _n(s) + " "
    if not t.strip() or any(t.startswith(" " + w + " ") for w in NOTHING_SAID):
        return None
    no = _has(t, NO_PARTNER) or t.startswith(" none ") or t.strip() == "no"
    for w in NO_PARTNER:
        t = t.replace(" " + w + " ", " ")
    return no, _has(t, PAIR), _has(t, GROUP), _has(t, SOLO)


def how_danced(mv):
    """"pair", "group", "alone", "no_partner" (alone or in a group, both are said), or None when the profile does not
    settle it. Whole words only, and a profile that says both ways is left unsettled."""
    p, f = _cues(mv.get("partnering")), _cues(mv.get("formation_and_space"))
    free = lambda group, solo: "group" if group and not solo else "alone" if solo and not group else "no_partner"
    for i, c in enumerate((p, f)):
        if not c:
            continue
        no, pair, group, solo = c
        if i == 0 and f:                                           # the space the dance takes can say group or alone
            fg, fs = f[2], f[3]
        else:
            fg = fs = False
        if no and not pair:
            return free(group or fg, solo or fs)
        if pair:
            return "pair" if not (no or group or solo) else None
        if group or solo:
            return free(group, solo)
        return None                                                # the field speaks and settles nothing: do not guess from the other
    return None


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


def plain(k):
    """A name without the word dance: "bachata dance" and "bachata" are one name."""
    return " ".join(w for w in k.split() if w not in ("dance", "dances", "dancing")) or k


def features(doc):
    c, p = doc.get("card") or {}, doc.get("profile") or {}
    mv, mp = p.get("movement_profile") or {}, p.get("music_profile") or {}
    title = urllib.parse.unquote(str(c.get("wikipedia_url") or "").rsplit("/", 1)[-1]).replace("_", " ")
    slug = str(doc.get("slug"))
    return {"slug": slug, "name": doc.get("name") or c.get("name") or slug, "state": doc.get("state"), "withheld": doc.get("state") in WITHHELD or bool(c.get("_is_sacred")),
            "researched": bool(p), "country": _n(c.get("country")), "region": _n(c.get("region")), "family": _n(c.get("family")), "meter": _n(mp.get("meter")), "tempo": tempo(mp),
            "instruments": instruments(mp), "how": how_danced(mv), "difficulty": _n(mv.get("difficulty")), "lessons": [l for l in (c.get("tutorials") or []) if isinstance(l, dict)],
            "own_names": [doc.get("name") or c.get("name"), slug.replace("-", " "), re.sub(r"\s*\(.*?\)\s*$", "", title)], "aliases": list(c.get("aliases") or []),
            "related": [str(s) for s in (c.get("related_slugs") or [])], "connections": [x for x in (p.get("connections") or []) if isinstance(x, dict)],
            "counted": any(re.search(r"\d", str(s)) for s in ((p.get("teaching") or {}).get("basic_steps") or []))
                       or any(str(s.get("counts") or "").strip() for l in (doc.get("lessons") or []) for s in (l.get("steps") or []) if isinstance(s, dict))}


def entry(f):
    """How easy the dance is to begin, 0 to 100, with its reasons: what the dance asks of a body, then what the library
    holds for a beginner. None for a dance that is not taught, and for a dance of which neither is known."""
    if f["withheld"] or not f["researched"]:
        return None
    level = f["difficulty"] if f["difficulty"] and not any(f["difficulty"].startswith(w) for w in NOTHING_SAID) else ""
    if not level and not f["lessons"]:
        return None
    score, why = 0, []

    def add(n, reason):
        nonlocal score
        score += n
        why.append(reason)

    if level:
        add(25 if level.startswith("beginner") else 12 if level.startswith("intermediate") else 0, "its profile says of its difficulty: " + " ".join(level.split()[:6]))
    if f["how"] in ("alone", "group", "no_partner"):
        add(10, "no partner is needed")
    if f["tempo"] and f["tempo"][0] <= 110:
        add(5, "its music can be as slow as %d beats a minute" % f["tempo"][0])
    if f["lessons"]:
        add(15, "a lesson was found")
        if len(f["lessons"]) >= 3:
            add(10, "three lessons or more were found")
        if any("beginner" in _n(l.get("level")) or _has(" " + _n(l.get("title")) + " ", BEGIN) for l in f["lessons"]):
            add(10, "a lesson is made for beginners")
    if f["counted"]:
        add(15, "its steps are on record with counts")
    if f["state"] == "active_ready":
        add(10, "its page holds everything on the starting line")
    return {"score": min(score, 100), "because": why, "measure": "a first rule of thumb; not tested with learners"}


def kind(relation):
    r = _n(relation)
    return ("from" if r in ("parent", "ancestor", "precursor") else "to" if r in ("child", "descendant") else "influence" if r == "influence" else "sibling" if r == "sibling"
            else "variant" if "variant" in r or r == "subclass" else "music" if r in ("shares music", "shares rhythm") else "region" if r in ("same region", "shares region") else "named")


def said(k, page, mine):
    """The reason, as read on `page`'s list beside the other dance ("it"). `mine`: the page's own profile says it."""
    if k in ("from", "to"):
        return (page + " grew out of it") if (k == "from") == mine else ("it grew out of " + page)
    return {"influence": "one influenced the other", "sibling": "siblings: they grew from one root", "variant": "one is a variant of the other", "music": "they share music",
            "region": "named together for their region"}.get(k, "named in " + (page + "'s" if mine else "its") + " profile")


def name_index(feats):
    """A name, as a profile writes it, to the page it means. Where two pages carry one name, the researched one."""
    rank = lambda s: (0 if feats[s]["state"] == "active_ready" else 1 if feats[s]["researched"] and feats[s]["state"] != "not_published" else 2 if feats[s]["researched"] else 3, len(s), s)
    order, exact, loose = sorted(feats, key=rank), {}, {}
    for field in ("own_names", "aliases"):                         # a page's own name comes before another page's alias
        for s in order:
            for nm in feats[s][field]:
                k = _n(nm)
                if k:
                    exact.setdefault(k, s)
                    loose.setdefault(plain(k), s)
    return lambda nm: exact.get(_n(nm)) or loose.get(plain(_n(nm)))


def compute(docs):
    """(per dance: entry, near, named), what is missing."""
    feats = {s: features(d) for s, d in docs.items()}
    find = name_index(feats)
    twins = {}
    for s, f in feats.items():
        twins.setdefault(plain(_n(f["name"])), []).append(s)
    twin_of = {s: set(v) - {s} for v in twins.values() if len(v) > 1 for s in v}
    facts, listed, named, absent = {}, {}, {}, {}                  # (page, other) -> [(kind, mine)]
    for s, f in feats.items():
        if not f["researched"]:
            continue
        named[s] = []
        for x in f["connections"]:
            t = find(x.get("name"))
            t = None if t == s or t in twin_of.get(s, ()) else t
            named[s].append({"name": x.get("name"), "relation": x.get("relation"), "slug": t, "state": feats[t]["state"] if t else None})
            if t:
                facts.setdefault((s, t), []).append((kind(x.get("relation")), True))
                facts.setdefault((t, s), []).append((kind(x.get("relation")), False))
            elif _n(x.get("name")) and find(x.get("name")) is None:
                absent.setdefault(_n(x.get("name")), {"name": str(x.get("name")), "by": set()})["by"].add(s)
        for t in f["related"]:
            if t in feats and t != s:
                listed.setdefault((s, t), True)
                listed.setdefault((t, s), False)
    out = {}
    for s, a in feats.items():
        if not a["researched"]:
            continue
        rows = []
        for t, b in feats.items():
            if t == s or b["withheld"] or not b["researched"] or b["state"] == "not_published" or t in twin_of.get(s, ()):
                continue
            sc, why = 0.0, []
            fs = facts.get((s, t)) or []
            if fs:
                sc += 3 + (1 if any(m for _, m in fs) and any(not m for _, m in fs) else 0)
                for k, mine in fs:
                    w = said(k, a["name"], mine)
                    if w not in why:
                        why.append(w)
            elif (s, t) in listed:
                sc += 2
                why.append("listed as related on " + (a["name"] + "'s" if listed[(s, t)] else "its") + " page")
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
            if a["how"] in SAME_WAY and a["how"] == b["how"]:
                sc += 0.3
                why.append(SAME_WAY[a["how"]])
            if sc >= FLOOR:
                rows.append({"slug": t, "name": b["name"], "score": round(sc, 2), "ready": b["state"] == "active_ready", "why": why, "_n": len(b["lessons"])})
        rows.sort(key=lambda r: (-r["score"], not r["ready"], -r["_n"], r["slug"]))
        out[s] = {"entry": entry(a), "near": [{k: v for k, v in r.items() if k != "_n"} for r in rows[:KEEP]], "named": named[s]}
    waiting = {}
    for (s, t), fs in facts.items():
        if any(m for _, m in fs) and not feats[t]["researched"]:
            waiting.setdefault(t, set()).add(s)
    missing = {"named_and_never_researched": sorted(({"slug": t, "name": feats[t]["name"], "named_by": len(v)} for t, v in waiting.items()), key=lambda r: (-r["named_by"], r["slug"])),
               "named_and_not_on_the_list": sorted(({"name": v["name"], "named_by": len(v["by"])} for v in absent.values() if len(v["by"]) >= 2), key=lambda r: (-r["named_by"], r["name"])),
               "pages_that_look_like_one_dance": sorted(([{"slug": s, "state": feats[s]["state"]} for s in sorted(v)] for v in twins.values() if len(v) > 1), key=lambda v: v[0]["slug"])}
    return out, missing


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
    near, missing = compute(docs)
    rep.inc("dances_read", len(docs))
    rep.inc("dances_with_a_page_of_links", len(near))
    rep.inc("dances_with_a_near_dance", sum(1 for v in near.values() if v["near"]))
    rep.inc("dances_with_no_near_dance", sum(1 for v in near.values() if not v["near"]))
    rep.inc("links", sum(len(v["near"]) for v in near.values()))
    rep.inc("links_that_a_profile_names", sum(1 for v in near.values() for r in v["near"] if r["score"] >= 3))
    rep.inc("links_to_a_dance_on_the_starting_line", sum(1 for v in near.values() for r in v["near"] if r["ready"]))
    rep.inc("dances_with_an_entry_measure", sum(1 for v in near.values() if v["entry"]))
    rep.inc("names_in_profiles", sum(len(v["named"]) for v in near.values()))
    rep.inc("names_that_meet_a_page", sum(1 for v in near.values() for x in v["named"] if x["slug"]))
    rep.inc("named_and_never_researched", len(missing["named_and_never_researched"]))
    rep.inc("named_and_not_on_the_list", len(missing["named_and_not_on_the_list"]))
    rep.inc("pairs_that_look_like_one_dance", len(missing["pages_that_look_like_one_dance"]))
    rep.inc("of_them_both_on_the_starting_line", sum(1 for v in missing["pages_that_look_like_one_dance"] if sum(1 for x in v if x["state"] == "active_ready") >= 2))
    obj = {"contract": CONTRACT, "what_this_is": "For every researched dance: the dances near it, each with its reasons; a first measure of how easy it is to begin; and what its own profile names. Made by rule from the library, with no model. A dance whose teaching is withheld is never offered as a next dance. `missing` is what reading the names shows the library still lacks.",
           "dances": near, "missing": missing}
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, "public", "catalog", "near.json"), obj, today()) else 0)
    return rep.finish()
