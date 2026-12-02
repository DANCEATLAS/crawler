"""The small file a mentor reads first (2 December 2026).

One dance, distilled to a few kilobytes, so that an agent can answer at once without searching ten files: how to open,
what the dance is, the basic step with its counts, the moments of a lesson to show (film, start and end in seconds),
what to watch, what to hear, where to go next and why, and how long each of these has held. It is made by rule from
the door's own file for the dance, from the links of `near.py`, the recordings of `music.py` and the record of
`survival.py`: no model is asked and no service is called.

Only a dance on the starting line gets one. A dance that leaves the line loses it the same night.
"""
import glob
import json
import os

from . import survival
from .near import load_docs, save_if_changed

CONTRACT = "da_bundle_v1"
CLIP = 40          # a moment to show is at most this many seconds
ORDER = ("full_demo", "breakdown", "count_in", "slow_practice", "mistakes", "music_practice", "follow_along")


def moments(lessons):
    """One moment of each kind, from the timed parts a lesson was read into: where to start and where to stop."""
    out = []
    for kind in ORDER:
        for l in lessons:
            parts = sorted((p for p in (l.get("parts") or []) if isinstance(p, dict) and isinstance(p.get("seconds"), (int, float))), key=lambda p: p["seconds"])
            hit = next((i for i, p in enumerate(parts) if p.get("segment") == kind), None)
            if hit is None:
                continue
            start = int(parts[hit]["seconds"])
            nxt = int(parts[hit + 1]["seconds"]) if hit + 1 < len(parts) else start + CLIP
            out.append({"what": kind, "youtube_id": l.get("youtube_id"), "start": start, "end": max(start + 5, min(nxt, start + CLIP)), "note": str(parts[hit].get("note") or "")[:140]})
            break
    return out


def make(doc, near, music, held, started):
    c, p = doc.get("card") or {}, doc.get("profile") or {}
    t, mv, mp, eb = p.get("teaching") or {}, p.get("movement_profile") or {}, p.get("music_profile") or {}, p.get("episode_brief") or {}
    lessons = [l for l in (doc.get("lessons") or []) if isinstance(l, dict)]
    openers = []
    for s in (c.get("tagline"), c.get("insight"), eb.get("logline")):
        s = str(s or "").strip()
        if s and s not in openers:
            openers.append(s)
    steps = []
    for l in lessons:
        for s in l.get("steps") or []:
            if isinstance(s, dict) and str(s.get("counts") or "").strip() and len(steps) < 4:
                steps.append({"name": s.get("name"), "counts": s.get("counts"), "from_lesson": l.get("youtube_id")})
    hear = []
    if (music or {}).get("offer"):
        for r in (music.get("recordings") or []):
            if isinstance(r, dict) and r.get("status") == "found" and len(hear) < 3:
                hear.append({"title": (r.get("catalogue") or {}).get("title"), "artist": (r.get("catalogue") or {}).get("artist"), "named_in_sources": bool(r.get("named_in_sources")), "links": (r.get("listen") or {}).get("search")})
    n = near or {}
    seated = str((((p.get("adaptations") or {}).get("seniors") or {}) if isinstance((p.get("adaptations") or {}).get("seniors"), dict) else {}).get("seated_version") or "")[:220]
    return {"contract": CONTRACT, "slug": doc.get("slug"), "name": doc.get("name"), "state": doc.get("state"), "note": doc.get("note"),
            "is": {"country": c.get("country"), "region": c.get("region"), "family": c.get("family"), "era": c.get("era"), "tradition": p.get("tradition_status") or c.get("tradition_status")},
            "open_with": openers[:3],
            "core": {"basic_steps": [str(x)[:160] for x in (t.get("basic_steps") or [])][:10], "rhythm": str(t.get("rhythm") or "")[:300], "meter": mp.get("meter"), "tempo": mp.get("tempo_bpm"),
                     "counted_steps_from_lessons": steps, "avoid": str(mv.get("what_to_avoid") or "")[:240]},
            "show": moments(lessons),
            "watch": {"film": c.get("hero_video_youtube_id"), "lessons": [{"youtube_id": l.get("youtube_id"), "title": str(l.get("title") or "")[:90], "level": l.get("level")} for l in lessons[:3]]},
            "hear": hear,
            "next": {"entry": n.get("entry"), "near": [{"slug": r["slug"], "name": r["name"], "why": r["why"][:3]} for r in (n.get("near") or [])[:5]]},
            "care": {"taught": True, "where_it_belongs": str((p.get("sections") or {}).get("occasions_and_meaning") or "")[:260], "seated_version": seated or None},
            "held": dict(held or {}, clock_started=started),
            "more": "d/" + str(doc.get("slug")) + ".json"}


def build(docs, near, music, state):
    """slug -> bundle, for the dances on the starting line."""
    items, out = (state or {}).get("items") or {}, {}
    for slug, doc in docs.items():
        if doc.get("state") != "active_ready":
            continue
        held = {}
        for slot, ids in survival.held_now(doc, (music or {}).get(slug)).items():
            first = [items[k]["first"] for k in (slot + ":" + slug + ":" + i for i in ids) if k in items]
            held[slot] = {"held": len(ids), "oldest_since": min(first) if first else None}
        out[slug] = make(doc, (near or {}).get(slug), (music or {}).get(slug), held, (state or {}).get("started"))
    return out


def run(root="."):
    from .common import Report, jload, load_state, today
    rep = Report("bundle")
    cat = os.path.join(root, "public", "catalog")
    bundles = build(load_docs(root), (jload(os.path.join(cat, "near.json"), {}) or {}).get("dances") or {}, jload(os.path.join(root, "music_results.json"), {}) or {}, load_state("survival.json", {}) or {})
    day, sizes = today(), []
    for slug, b in bundles.items():
        rep.inc("written", 1 if save_if_changed(os.path.join(cat, "b", slug + ".json"), b, day) else 0)
        sizes.append(len(json.dumps(b, ensure_ascii=False).encode("utf-8")))
    for f in glob.glob(os.path.join(cat, "b", "*.json")):
        if os.path.basename(f)[:-5] not in bundles:
            os.remove(f)                                           # the dance left the starting line: its small file goes the same night
            rep.inc("removed")
    rep.inc("bundles", len(bundles))
    rep.inc("with_three_ways_to_open", sum(1 for b in bundles.values() if len(b["open_with"]) >= 3))
    rep.inc("with_a_moment_to_show", sum(1 for b in bundles.values() if b["show"]))
    rep.inc("with_counted_steps", sum(1 for b in bundles.values() if b["core"]["counted_steps_from_lessons"] or b["core"]["basic_steps"]))
    rep.inc("with_a_recording_to_hear", sum(1 for b in bundles.values() if b["hear"]))
    rep.inc("with_a_next_dance", sum(1 for b in bundles.values() if b["next"]["near"]))
    rep.inc("largest_bytes", max(sizes) if sizes else 0)
    rep.inc("average_bytes", int(sum(sizes) / len(sizes)) if sizes else 0)
    save_if_changed(os.path.join(cat, "bundles.json"), {"contract": "da_bundles_v1", "what_this_is": "The dances that have a small file for a mentor to read first, at b/<slug>.json. Each is made by rule from the dance's own file in d/; nothing in it was reviewed by a person.", "count": len(bundles), "dances": sorted(bundles)}, day)
    return rep.finish()
