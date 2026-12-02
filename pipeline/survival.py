"""How long each thing the library leans on has held (2 December 2026).

Time cannot be bought later, so the clock starts the night this stage first runs. For every dance it writes down which
films, lessons, pictures and recordings the door holds for it, and the day each was first seen there. A thing that is
gone the next night is marked lost with the day; a thing that comes back is marked so. From this a mentor will know,
months from now, which demonstration has stood for half a year and which fell after a week, and which dance has three
of each kind to fall back on.

No service is called: the nightly checks of films and pictures already drop what is dead, and this stage keeps the
record of it. The record changes only when something appears or disappears.
"""
import os

SLOTS = ("film", "lesson", "picture", "recording")
ENOUGH = 3


def held_now(doc, music=None):
    """slot -> list of ids the door holds for this dance tonight."""
    c = doc.get("card") or {}
    films = [str(c.get("hero_video_youtube_id") or "")] + [str(v.get("youtube_id") or "") for v in (c.get("video_stack") or []) if isinstance(v, dict)]
    lessons = [str(l.get("youtube_id") or "") for l in (c.get("tutorials") or []) if isinstance(l, dict)]
    pictures = []
    for i in c.get("images") or []:
        pictures.append(str((i.get("url") or i.get("source_url") or i.get("file") or i.get("title") or "") if isinstance(i, dict) else i))
    recs = [str((r.get("catalogue") or {}).get("id") or "") for r in ((music or {}).get("recordings") or []) if isinstance(r, dict) and r.get("status") == "found"] if (music or {}).get("offer") else []
    out = {}
    for slot, ids in zip(SLOTS, (films, lessons, pictures, recs)):
        seen = []
        for i in ids:
            if i and i not in seen:
                seen.append(i)
        out[slot] = seen
    return out


def update(state, docs, music, day):
    """state is changed in place. Returns (per-dance summary, counters)."""
    state.setdefault("started", day)
    items = state.setdefault("items", {})
    present, per, n = set(), {}, {"new": 0, "lost": 0, "back": 0}
    for slug, doc in docs.items():
        now = held_now(doc, (music or {}).get(slug))
        per[slug] = {}
        for slot, ids in now.items():
            first = []
            for i in ids:
                k = slot + ":" + slug + ":" + i
                present.add(k)
                it = items.get(k)
                if it is None:
                    it = items[k] = {"first": day}
                    n["new"] += 1
                elif it.get("lost"):
                    it.pop("lost")
                    it["back"] = day
                    n["back"] += 1
                first.append(it["first"])
            per[slug][slot] = {"held": len(ids), "oldest_since": min(first) if first else None}
    for k, it in items.items():
        if k not in present and not it.get("lost"):
            it["lost"] = day
            n["lost"] += 1
    return per, n


def run(root="."):
    from .common import Report, jload, load_state, save_state, today
    from .near import load_docs
    rep = Report("survival")
    docs = load_docs(root)
    music = jload(os.path.join(root, "music_results.json"), {}) or {}
    state = load_state("survival.json", {}) or {}
    before = dict(state)
    per, n = update(state, docs, music, today())
    rep.inc("things_on_record", len(state["items"]))
    rep.inc("new_tonight", n["new"])
    rep.inc("lost_tonight", n["lost"])
    rep.inc("back_tonight", n["back"])
    for slot in SLOTS:
        rep.inc("dances_with_three_" + slot + "s", sum(1 for v in per.values() if v[slot]["held"] >= ENOUGH))
        rep.inc("dances_with_no_" + slot, sum(1 for v in per.values() if not v[slot]["held"]))
    if n["new"] or n["lost"] or n["back"] or not before:
        save_state("survival.json", state)
    return rep.finish()
