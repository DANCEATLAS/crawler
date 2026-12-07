"""The words of movement that teachers of different dances share: a first map for teaching movement (7 December 2026).

The owner asked for a universal map for teaching movement, drawn from the best teachers and the best lessons in the
world, so that knowledge can be retrieved fast. The library studies lessons one dance at a time: 607 lessons name
1,761 steps under 1,423 different names, so nothing learned about one dance is found from another. But the teachers of
different dances use the same words when they name a step: turn, side, heel, bounce, kick.

This stage finds those words by rule: a word that the lessons of at least five dances use in the name of a step. For
each word it gathers, across all dances: steps named with it (with their counts and the lesson), what teachers say
with that word, what goes wrong with it, the pictures teachers use for it, and what to take care of. And for each
dance: its words, and the dances whose teachers share the most words with it.

A word is not a movement. A turn in a waltz and a turn in salsa are two turns, and this map says only that teachers of
both use the word. It is a way in, and a measure. The map itself, every step written count by count in one vocabulary
by two readers, is not made (`VULNERABILITIES.md` B0, B1). No model is asked and no service: the studies are already
in the repository.
"""
import glob
import math
import os

from .music import _n
from .near import save_if_changed

CONTRACT = "da_moves_v1"
MIN_DANCES = 5
# Words of the language, not of movement. They are listed in the file under left_out, so nothing is dropped unseen.
FUNCTION = frozenset("and the with for from into over out off then that this your you are its his her one two three four five six seven eight first second third "
                     "con les des del las los una por para und der die das dan yang".split())
GENERIC = frozenset("step basic basico paso pas movement move dance sequence routine variation part position pattern combination combo figure count rhythm style motion simple "
                    "full half double single gerakan ragam".split())


def tokens(text):
    return [w for w in _n(text).split() if len(w) >= 3 and not w.isdigit()]


def base(word, known):
    """The word a longer form belongs to ("turning", "turns" and "turned" are turn), when that word is itself in use."""
    forms = []
    if word.endswith("ing"):
        forms += [word[:-3], word[:-4], word[:-3] + "e"]              # turning, stepping, sliding
    if word.endswith("ed"):
        forms += [word[:-2], word[:-3], word[:-1]]                    # turned, stepped, raised
    if word.endswith("es"):
        forms += [word[:-2]]                                          # touches
    if word.endswith("s") and not word.endswith("ss"):
        forms += [word[:-1]]                                          # turns, hips
    for b in forms:
        if len(b) >= 3 and b in known:
            return b
    return word


def read_studies(root, may):
    """[(slug, lesson id, channel, extraction)] for the studied lessons of dances that may be taught."""
    import json
    out = []
    for f in sorted(glob.glob(os.path.join(root, "pedagogy", "videos", "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                j = json.load(fh)
        except Exception:
            continue
        if isinstance(j, dict) and j.get("status") == "ok" and j.get("slug") in may and isinstance(j.get("extraction"), dict):
            out.append((j["slug"], j.get("youtube_id"), j.get("channel"), j["extraction"]))
    return out


def _counts(step):
    c = " ".join(str(step.get("counts") or "").split())
    return None if c.lower() in ("", "null", "none", "n/a") else c[:60]


def _says(studies, field, word, known, most, rank):
    """Lines of the lesson studies (cues, mistakes, pictures, care) that use the word: the ones heard in most dances
    first, and among equals the line of the best ranked teacher."""
    seen = {}
    for slug, vid, channel, ex in studies:
        for line in ex.get(field) or []:
            line = " ".join(str(line).split())
            if len(line.split()) >= 2 and len(line) <= 180 and word in {base(w, known) for w in tokens(line)}:
                e = seen.setdefault(_n(line), {"text": line, "in": set(), "best": (10 ** 6, slug, vid)})
                e["in"].add(slug)
                e["best"] = min(e["best"], (rank.get(channel, 10 ** 6), slug, vid))
    rows = sorted(seen.values(), key=lambda e: (-len(e["in"]), e["best"][0], e["text"].lower()))[:most]
    return [{"text": e["text"], "dances": len(e["in"]), "from": e["best"][1], "lesson": e["best"][2]} for e in rows]


def compute(studies, names, ready=(), rank=None):
    """studies: read_studies(); names: {slug: display name}; ready: slugs on the starting line; rank: {channel: place among the ranked teachers}."""
    rank = rank or {}
    steps = [(slug, vid, ch, s) for slug, vid, ch, ex in studies for s in (ex.get("steps_taught") or []) if isinstance(s, dict) and str(s.get("name") or "").strip()]
    known = {w for _, _, _, s in steps for w in tokens(s["name"])}
    words_of = lambda s: {base(w, known) for w in tokens(s["name"])}
    home = {}                                                        # word -> the dances whose step names use it
    for slug, _, _, s in steps:
        for w in words_of(s):
            home.setdefault(w, set()).add(slug)
    shared = {w: d for w, d in home.items() if len(d) >= MIN_DANCES}
    left_out = sorted(w for w in shared if w in FUNCTION or w in GENERIC)
    vocab = {w: d for w, d in shared.items() if w not in left_out}
    words = {}
    for w, dances in sorted(vocab.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        ex, used = [], set()
        for slug, vid, ch, s in sorted((x for x in steps if w in words_of(x[3])), key=lambda x: (rank.get(x[2], 10 ** 6), x[0] not in ready, not _counts(x[3]), x[0], str(x[3]["name"]))):
            if slug not in used and len(ex) < 12:                    # one step a dance, the best ranked teachers first
                used.add(slug)
                ex.append({"dance": slug, "name": names.get(slug) or slug, "step": str(s["name"])[:90], "counts": _counts(s), "lesson": vid})
        words[w] = {"dances": len(dances), "steps": ex, "teachers_say": _says(studies, "cues", w, known, 8, rank), "goes_wrong": _says(studies, "common_mistakes", w, known, 8, rank),
                    "pictures": _says(studies, "metaphors", w, known, 6, rank), "care": _says(studies, "safety", w, known, 4, rank)}
    mine = {}
    for w, dances in vocab.items():
        for slug in dances:
            mine.setdefault(slug, set()).add(w)
    n = max(len({slug for slug, _, _, _ in steps}), 1)
    weight = {w: math.log(n / len(d)) for w, d in vocab.items()}       # a word few dances use says more than a word many use
    per = {}
    for slug, ws in sorted(mine.items()):
        others = []
        for other, ows in mine.items():
            both = ws & ows
            if other != slug and len(both) >= 3:                      # two words in common are met by chance
                others.append((-round(sum(weight[w] for w in both), 3), other, sorted(both)))
        per[slug] = {"name": names.get(slug) or slug, "words": sorted(ws),
                     "same_words_as": [{"slug": o, "name": names.get(o) or o, "ready": o in ready, "words": both} for _, o, both in sorted(others)[:5]]}
    counts = {"lessons": len(studies), "dances_with_a_studied_lesson": len({slug for slug, _, _, _ in studies}), "steps_named": len(steps), "different_names": len({_n(s["name"]) for _, _, _, s in steps}),
              "words_shared_by_five_dances": len(words), "words_with_what_teachers_say": sum(1 for v in words.values() if v["teachers_say"]), "words_with_what_goes_wrong": sum(1 for v in words.values() if v["goes_wrong"]),
              "dances_with_a_shared_word": len(per), "dances_with_three_shared_words": sum(1 for v in per.values() if len(v["words"]) >= 3), "dances_whose_teachers_share_three_words_with_another": sum(1 for v in per.values() if v["same_words_as"])}
    return {"contract": CONTRACT,
            "what_this_is": "The words that teachers of at least five dances use when they name a step, found by rule in the studied lessons. For each word: steps named with it across dances, what teachers say with it, what goes wrong, the pictures teachers use, what to take care of. For each dance: its words, and the dances whose teachers use at least three of the same words (same_words_as). A word is not a movement: \"turned out\" is found under turn. This is a way in and a measure, not yet the map.",
            "counts": counts, "left_out": left_out, "words": words, "dances": per}


def run(root="."):
    from .common import Report, jload, today
    from .near import load_docs, WITHHELD
    rep = Report("moves")
    docs = load_docs(root)
    may = {s for s, d in docs.items() if d.get("state") not in WITHHELD and not (d.get("card") or {}).get("_is_sacred")}
    ready = {s for s, d in docs.items() if d.get("state") == "active_ready"}
    rank = {t.get("teacher"): i for i, t in enumerate((jload(os.path.join(root, "pedagogy", "teachers.json"), {}) or {}).get("teachers") or []) if isinstance(t, dict)}
    obj = compute(read_studies(root, may), {s: d.get("name") or s for s, d in docs.items()}, ready, rank)
    for k, v in obj["counts"].items():
        rep.inc(k, v)
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, "public", "catalog", "moves.json"), obj, today()) else 0)
    return rep.finish()
