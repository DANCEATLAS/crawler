"""Catalogue audit: find entries that should not be in the Atlas (doubles, non-dances) and merge/retire them.

Deterministic signals (certain → retire/merge automatically):
  * research notes marked "NOT A DANCE" / `duplicate_of` in danceworld_final_622.json
  * two slugs sharing the same Wikidata id or the same Wikipedia article
  * the entry's name is a country
  * exact normalised name/alias collision between two slugs
Model signal (batched, cheap): "is this a dance tradition?" with a category; a confident
"no" retires the entry and it is listed in QC_REPORT.md.  Decisions live in
pipeline_state/audit.json; put manual overrides in audit_overrides.json ({slug: "keep"|"retire"|"merge:<slug>"}).
"""
import os, json
from collections import defaultdict
from .common import LLM, log, warn, norm, similarity, now_iso, jload, load_state, save_state, Report

MAX_JUDGE_RETIRE = int(os.environ.get("MAX_JUDGE_RETIRE", "25"))
SAFE_RETIRE_CATEGORIES = {"country", "place", "tv_show", "group_or_company", "person", "song_or_album", "festival", "category_page"}
from .catalog import load_app_catalog, completeness
from .taxonomy import COUNTRIES_N

JUDGE = """You classify catalogue entries for an encyclopedia of dance traditions. For each entry decide whether it is a DANCE TRADITION OR STYLE (a named way of dancing practised by people: folk, social, ritual, classical, street, partner, stage genres and specific named dances) — as opposed to a country, a place, a TV show, a company or troupe, a person, a song, a festival, an instrument, a music genre with no dance of its own, or a generic category page.
Return JSON: {"results": [{"slug": str, "is_dance": bool, "category": "dance|country|place|tv_show|group_or_company|person|song_or_album|festival|instrument|music_genre_only|category_page|other", "confidence": 0-1, "note": "<=15 words"}]}"""

def twins(styles):
    """slug -> the mark of its group, for every entry that stands in the list more than once, by the rule this audit
    merges by: a shared Wikidata item with names at least half alike, a shared article with names three quarters alike,
    or one name. The audit itself looks at the bundled catalogue only, so a dance the pipeline found a second time was
    never compared with its first entry: on 22 December 2026 the published list held 1,857 entries and 1,637 dances.
    This function is the same rule over any list; the open door uses it to count a dance once (pipeline/door.py).
    Stricter than restriction.one_dance on purpose: here two entries must be the same dance, there it is enough that
    they may be."""
    parent = {s: s for s in styles}

    def top(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(a, b):
        a, b = top(a), top(b)
        if a != b:
            parent[max(a, b)] = min(a, b)

    for key, alike in (("wikidata_qid", 0.5), ("wikipedia_url", 0.75)):
        groups = defaultdict(list)
        for slug in sorted(styles):
            v = str((styles[slug] or {}).get(key) or "").strip().rstrip("/").lower()
            if v:
                groups[v].append(slug)
        for slugs in groups.values():
            for i, a in enumerate(slugs):
                for b in slugs[i + 1:]:
                    if similarity((styles[a] or {}).get("name") or a, (styles[b] or {}).get("name") or b) >= alike:
                        join(a, b)
    names = defaultdict(list)
    for slug in sorted(styles):
        names[norm((styles[slug] or {}).get("name"))].append(slug)
    for n, slugs in names.items():
        if n:
            for b in slugs[1:]:
                join(slugs[0], b)
    size = defaultdict(int)
    for s in styles:
        size[top(s)] += 1
    return {s: top(s) for s in styles if size[top(s)] > 1}


def deterministic(styles, research):
    decisions = {}
    def mark(slug, decision, reason, into=None):
        if slug not in decisions:
            decisions[slug] = {"decision": decision, "reason": reason, "into": into, "by": "rule"}
    # research notes
    for slug, r in research.items():
        if slug not in styles:
            continue
        notes = (r.get("notes") or "").upper()
        if "NOT A DANCE" in notes or "MISLABEL" in notes:
            mark(slug, "retire", "research notes: not a dance")
        if r.get("duplicate_of") and r["duplicate_of"] in styles and r["duplicate_of"] != slug:
            mark(slug, "merge", "research notes: duplicate", r["duplicate_of"])
    # country names
    for slug, s in styles.items():
        if norm(s.get("name")) in COUNTRIES_N and norm(s.get("name")) == norm(s.get("country") or ""):
            mark(slug, "retire", "name is a country")
    # shared ids
    for key in ("wikidata_qid", "wikipedia_url"):
        groups = defaultdict(list)
        for slug, s in styles.items():
            v = (s.get(key) or "").strip().rstrip("/")
            if v:
                groups[v.lower()].append(slug)
        for v, slugs in groups.items():
            live = [x for x in slugs if x not in decisions]
            if len(live) < 2:
                continue
            targets = {d.get("into") for d in decisions.values() if d.get("into")}
            keep = max(live, key=lambda x: (x in targets, completeness(styles[x]), -len(x)))
            for other in live:
                if other == keep:
                    continue
                sim = similarity(styles[other].get("name") or other, styles[keep].get("name") or keep)
                # a shared Wikidata item is strong evidence, a shared article weaker; very different names need a human either way
                if (key == "wikidata_qid" and sim >= 0.5) or sim >= 0.75:
                    mark(other, "merge", f"shares {key} with {keep} (name similarity {sim:.2f})", keep)
                else:
                    mark(other, "review", f"shares {key} with {keep} but names differ ({sim:.2f}) — check the data", keep)
    # exact name collisions
    names = defaultdict(list)
    for slug, s in styles.items():
        names[norm(s.get("name"))].append(slug)
    for n, slugs in names.items():
        live = [x for x in slugs if x not in decisions]
        if len(live) > 1 and n:
            targets = {d.get("into") for d in decisions.values() if d.get("into")}
            keep = max(live, key=lambda x: (x in targets, completeness(styles[x]), -len(x)))
            for other in live:
                if other != keep:
                    mark(other, "merge", f"same name as {keep}", keep)
    # never retire a merge target
    for slug, d in list(decisions.items()):
        if d.get("into") and decisions.get(d["into"], {}).get("decision") in ("merge", "retire"):
            decisions.pop(d["into"], None)
    return decisions

def run(llm_budget=300):
    rep = Report("audit")
    styles = {s["slug"]: s for s in load_app_catalog()}
    if not styles:
        rep.error("app_catalog.json missing"); return rep.finish()
    research = {r.get("slug"): r for r in (jload("danceworld_final_622.json", []) or []) if isinstance(r, dict)}
    audit = load_state("audit.json", {})
    overrides = jload("audit_overrides.json", {}) or {}
    # earlier runs let the judge retire entries in categories it proved unreliable on; hand those back to a human
    for slug, d in audit.items():
        cat = (d.get("judge") or {}).get("category") or "other"
        if d.get("by") == "judge" and d.get("decision") == "retire" and cat not in SAFE_RETIRE_CATEGORIES:
            d["decision"] = "review"
            d["reason"] = "judge (needs a human for this category): " + str(d.get("reason") or "").replace("judge: ", "", 1)
            rep.inc("judge_retire_reopened")
    rules = deterministic(styles, research)
    for slug, d in rules.items():
        if audit.get(slug, {}).get("by") == "override":
            continue
        if audit.get(slug, {}).get("decision") != d["decision"]:
            audit[slug] = dict(d, at=now_iso())
            rep.inc("rule_" + d["decision"])
    # model pass over entries not yet judged
    llm = LLM()
    todo = [s for s in styles if s not in audit or (audit[s].get("by") == "rule" and audit[s].get("decision") == "keep" and not audit[s].get("judge"))]
    todo = [s for s in todo if s not in rules][:llm_budget]
    if llm.enabled and todo:
        for i in range(0, len(todo), 8):
            batch = todo[i:i + 8]
            items = [{"slug": s, "name": styles[s].get("name"), "country": styles[s].get("country"), "tagline": styles[s].get("tagline"),
                      "profile": (styles[s].get("profile") or "")[:300], "wikipedia_url": styles[s].get("wikipedia_url")} for s in batch]
            res = llm.json(JUDGE, json.dumps(items, ensure_ascii=False), strong=False, temperature=0.0, max_tokens=2500)
            results = {r.get("slug"): r for r in ((res or {}).get("results") or []) if isinstance(r, dict)}
            for s in batch:
                r = results.get(s)
                if not r:
                    continue
                conf = float(r.get("confidence") or 0)
                if (not r.get("is_dance")) and conf >= 0.8:
                    # categories where the judge proved unreliable (sabar = drum AND dance, disco, khaleegi...) go to a human
                    if (r.get("category") or "other") not in SAFE_RETIRE_CATEGORIES:
                        audit[s] = {"decision": "review", "reason": f"judge (needs a human for this category): {r.get('category')} — {r.get('note')}", "by": "judge", "judge": r, "at": now_iso()}
                        rep.inc("judge_review_category")
                        continue
                    # never retire an entry other entries were merged into (the merge would otherwise point at a hidden page)
                    if any(d.get("decision") == "merge" and d.get("into") == s for d in audit.values()):
                        audit[s] = {"decision": "review", "reason": f"judge wants to retire a merge target: {r.get('category')} — {r.get('note')}", "by": "judge", "judge": r, "at": now_iso()}
                        rep.inc("judge_review_merge_target")
                        continue
                    # safety valve: a judge that wants to retire more than MAX_JUDGE_RETIRE entries in one run is sent to a human
                    if rep.counters.get("judge_retire", 0) >= MAX_JUDGE_RETIRE:
                        audit[s] = {"decision": "review", "reason": f"judge (over daily retire cap): {r.get('category')} — {r.get('note')}", "by": "judge", "judge": r, "at": now_iso()}
                        rep.inc("judge_review_capped")
                        continue
                    audit[s] = {"decision": "retire", "reason": f"judge: {r.get('category')} — {r.get('note')}", "by": "judge", "judge": r, "at": now_iso()}
                    rep.inc("judge_retire")
                else:
                    audit[s] = {"decision": "keep", "reason": "judge: dance" if r.get("is_dance") else f"judge unsure ({conf})", "by": "judge", "judge": r, "at": now_iso()}
                    rep.inc("judge_keep")
            save_state("audit.json", audit)
    elif todo:
        rep.note(f"judge disabled; {len(todo)} entries not judged")
    for slug, dec in overrides.items():
        if dec in ("keep", "retire"):
            audit[slug] = {"decision": dec, "reason": "manual override", "by": "override", "at": now_iso()}
        elif isinstance(dec, str) and dec.startswith("merge:"):   # "merge:<slug>" folds this entry into another one
            into = dec.split(":", 1)[1].strip()
            if into in styles and into != slug:
                audit[slug] = {"decision": "merge", "reason": f"manual override: duplicate of {into}", "into": into, "by": "override", "at": now_iso()}
    # consistency: a merge must end at a live entry. Chains are shortened, 2-way cycles (rule A says X->Y, rule B says Y->X)
    # keep the more complete entry, and a merge into a retired entry goes to a human instead of hiding both.
    for slug, d in list(audit.items()):
        if d.get("decision") != "merge":
            continue
        target, seen = d.get("into"), [slug]
        while target and target not in seen and audit.get(target, {}).get("decision") == "merge":
            seen.append(target)
            target = audit[target].get("into")
        if target in seen:  # cycle
            cyc = seen[seen.index(target):]
            keep = max(cyc, key=lambda x: (completeness(styles.get(x) or {}), -len(x)))
            for x in cyc:
                if x == keep:
                    audit[x] = {"decision": "keep", "reason": "merge cycle resolved: kept as the more complete entry", "by": "rule", "at": now_iso()}
                else:
                    audit[x] = {"decision": "merge", "reason": f"merge cycle resolved: duplicate of {keep}", "into": keep, "by": "rule", "at": now_iso()}
            rep.inc("merge_cycle_resolved")
        elif not target or target not in styles or audit.get(target, {}).get("decision") == "retire":
            audit[slug] = {"decision": "review", "reason": f"merge target {target} is retired or missing — check the data", "into": target, "by": "rule", "at": now_iso()}
            rep.inc("merge_target_hidden")
        elif target != d.get("into"):
            d["into"] = target
            rep.inc("merge_chain_shortened")
    save_state("audit.json", audit)
    n_retire = sum(1 for v in audit.values() if v.get("decision") in ("retire", "merge"))
    rep.inc("retired_or_merged_total", n_retire)
    rep.note(f"audit: {n_retire} entries retired/merged of {len(styles)}; judged so far {sum(1 for v in audit.values() if v.get('judge'))}")
    return rep.finish()
