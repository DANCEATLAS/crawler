"""The small file a mentor reads first (2 December 2026).

One dance, distilled to a few kilobytes, so that an agent can answer at once without searching ten files: how to open,
what the dance is, the basic step with its counts, what goes wrong and what a teacher says, the moments of a lesson to
show (film, start and end in seconds), what to watch, what to hear, where to go next and why, and how long each of
these has held. It is made by rule from the door's own file for the dance, the lesson studies, the links of `near.py`,
the recordings of `music.py`, the films of `films.py` and the record of `survival.py`: no model is asked.

Only a dance on the starting line gets one. A dance that leaves the line loses it the same night.
"""
import glob
import json
import os

from . import survival
from .music import offered
from .near import load_docs, save_if_changed

CONTRACT = "da_bundle_v1"
CLIP = 40          # a moment to show is at most this many seconds; where the part runs on, `part_ends` says until when
WHAT = ("demo", "basic", "breakdown", "count", "slow", "mistakes", "practice")
FROM_STUDY = {"full_demo": "demo", "breakdown": "breakdown", "count_in": "count", "slow_practice": "slow", "mistakes": "mistakes", "music_practice": "practice", "follow_along": "practice"}


def lessons_of(doc):
    """The dance's lessons in the door's order, each with the timed parts of its study where there is one."""
    studied = {l.get("youtube_id"): l for l in (doc.get("lessons") or []) if isinstance(l, dict)}
    out, seen = [], set()
    for l in [x for x in ((doc.get("card") or {}).get("tutorials") or []) if isinstance(x, dict)] + list(studied.values()):
        i = l.get("youtube_id")
        if i and i not in seen:
            seen.add(i)
            out.append(dict(l, **(studied.get(i) or {})))
    return out


def moments(lessons, films):
    """One moment of each kind to show: the teacher's own chapters first, then the parts a lesson study timed; and the
    moment most comments point to. A film the service no longer knows is not offered."""
    there = [l for l in lessons if (films.get(l["youtube_id"]) or {}).get("there") is not False]
    out = []
    for what in WHAT:
        hit = None
        for l in there:
            c = next((c for c in ((films.get(l["youtube_id"]) or {}).get("chapters") or []) if c.get("kind") == what), None)
            if c:
                hit = _moment(what, l["youtube_id"], c["s"], c["e"], c.get("title"), "the teacher's chapters")
                break
        for l in there if not hit else ():
            parts = sorted((p for p in (l.get("parts") or []) if isinstance(p, dict) and isinstance(p.get("seconds"), (int, float))), key=lambda p: p["seconds"])
            i = next((i for i, p in enumerate(parts) if FROM_STUDY.get(p.get("segment")) == what), None)
            if i is not None:
                start = int(parts[i]["seconds"])
                hit = _moment(what, l["youtube_id"], start, int(parts[i + 1]["seconds"]) if i + 1 < len(parts) else start + CLIP, str(parts[i].get("note") or "")[:140], "the lesson study")
                break
        if hit:
            out.append(hit)
    named = [(m, l["youtube_id"]) for l in there for m in ((films.get(l["youtube_id"]) or {}).get("moments") or []) if int(m.get("n") or 0) >= 2]
    if named:
        m, i = max(named, key=lambda x: (x[0]["n"], -x[0]["s"]))
        out.append(_moment("learners_point_here", i, m["s"], m["s"] + CLIP, "%d comments point to this moment" % m["n"], "comments, counted"))
    return out


def lesson_map(lessons, films):
    """The first lesson whose teacher marked three parts or more: its own table of contents, each part with its seconds.
    Most parts carry the name of a step, and that is what a mentor looks for."""
    for l in lessons:
        f = films.get(l["youtube_id"]) or {}
        parts = [c for c in (f.get("chapters") or []) if c.get("kind") not in ("intro", "outro")]
        if f.get("there") is not False and len(parts) >= 3:
            return {"youtube_id": l["youtube_id"], "parts": [{"start": c["s"], "end": c["e"], "title": c["title"]} for c in parts[:12]], "from": "the teacher's chapters"}
    return None


def _moment(what, film, start, ends, note, source):
    start, ends = int(start), max(int(start) + 5, int(ends))
    m = {"what": what, "youtube_id": film, "start": start, "end": min(ends, start + CLIP), "note": note, "from": source}
    if ends > start + CLIP:
        m["part_ends"] = ends
    return m


def _few(lessons, studies, key, n, width=120):
    out = []
    for l in lessons:
        for s in ((studies.get(l["youtube_id"]) or {}).get(key) or []):
            s = " ".join(str(s).split())[:width]
            if s and s not in out and len(out) < n:
                out.append(s)
    return out


GRADES_SAY = ("What stands behind what this file states, subject by subject. One kind of grade only: whether a second kind of source says the same of the dance. "
              "It does not say that a statement teaches well, may be taught, or is safe for a body, and no person who dances has confirmed anything. "
              "held: two kinds of source say the same specific thing, one that would not be true of most dances. general: two kinds agree, in words that fit many dances "
              "(upright, soft knees, steps to the side): it does not tell this dance from another. otherwise: a second kind says otherwise (a flag to look at: another community's "
              "way, a stage version, another dance, or a mistake). "
              "read: two kinds were set side by side and neither confirms the other. not_compared: two kinds speak and nothing has compared them yet. one: one kind of source speaks.")
GRADED_FIELDS = {"steps": ["core.basic_steps"], "count": ["core.counted_steps_from_lessons"], "tempo": ["core.tempo"], "mistakes": ["core.avoid", "teach.what_goes_wrong"], "occasion": ["care.where_it_belongs"]}


def grades_of(e, read=None):
    """The grades of one dance (the list, X7 and X7.1; 20 December 2026). e: its entry in dossier.json (which kinds of source
    speak of each subject, what was compared and whether it held); read: its pairs as the reader of pairs wrote them, for
    the words each kind used. None when the dossier does not know the dance."""
    if not e:
        return None
    out, n = {}, {"held": 0, "general": 0, "otherwise": 0, "read": 0, "not_compared": 0, "one": 0}
    compared, other, general = e.get("compared") or {}, set(e.get("a_second_kind_says_otherwise") or []), set(e.get("agree_in_general_words") or [])
    for subject, kinds in (e.get("subjects") or {}).items():
        real = [k for k in kinds if k != "film_told"]              # a film whose reader had been told what the profile says is no second kind
        if not real:
            continue
        g = ("otherwise" if subject in other else "held" if compared.get(subject) is True else "general" if subject in general and subject in compared
             else "read" if subject in compared else "not_compared" if len(real) >= 2 else "one")
        row = {"grade": g, "kinds": real}
        if g in ("held", "general", "otherwise"):
            want = {"held": "same", "general": "general", "otherwise": "otherwise"}[g]
            w = next(({"first": x["a_words"], "second": x["b_words"]} for key, x in sorted((read or {}).items())
                      if key.split("|", 1)[0] == subject and x.get("verdict") == want and x.get("a_words") and x.get("b_words")), None)
            if w:
                row["in_their_words"] = w
        if subject in GRADED_FIELDS:
            row["grades"] = GRADED_FIELDS[subject]
        out[subject] = row
        n[g] += 1
    return {"what_this_is": GRADES_SAY, "subjects": out, "counts": n}


def make(doc, near=None, music=None, held=None, started=None, films=None, studies=None, canon=None, grades=None):
    films, studies, canon = films or {}, studies or {}, canon or {}
    c, p = doc.get("card") or {}, doc.get("profile") or {}
    t, mv, mp, eb = p.get("teaching") or {}, p.get("movement_profile") or {}, p.get("music_profile") or {}, p.get("episode_brief") or {}
    lessons = lessons_of(doc)
    openers = []
    for s in (c.get("tagline"), c.get("insight"), eb.get("logline")):
        s = str(s or "").strip()
        if s and s not in openers:
            openers.append(s)
    steps = []
    for l in lessons:
        for s in l.get("steps") or []:
            if isinstance(s, dict) and str(s.get("counts") or "").strip().lower() not in ("", "null", "none", "n/a") and len(steps) < 4:
                steps.append({"name": s.get("name"), "counts": s.get("counts"), "from_lesson": l["youtube_id"]})
    watch = []
    for l in lessons[:3]:
        f = films.get(l["youtube_id"]) or {}
        row = {"youtube_id": l["youtube_id"], "title": str(l.get("title") or "")[:90], "level": l.get("level"), "published": f.get("published"), "minutes": round(f["seconds"] / 60) if f.get("seconds") else None,
               "there": False if f.get("there") is False else None, "counting": str(l.get("counting_scheme") or "")[:100] or None,
               "works": str(((l.get("what_works") or [None])[0]) or "")[:140] or None, "hinders": str(((l.get("what_hinders") or [None])[0]) or "")[:140] or None,
               "learners": {"comments_read": f["comments"], "say_they_are_stuck": f.get("stuck", 0), "say_it_fell_into_place": f.get("clicked", 0)} if isinstance(f.get("comments"), int) and f["comments"] else None}
        watch.append({k: v for k, v in row.items() if v is not None})
    hear = []
    if (music or {}).get("offer"):
        for r in (music.get("recordings") or []):
            if isinstance(r, dict) and offered(r) and len(hear) < 5:
                by = (r.get("named") or {}).get("named_by") == "catalogues"
                hear.append({"title": (r.get("catalogue") or {}).get("title"), "artist": (r.get("catalogue") or {}).get("artist"), "named_in_sources": bool(r.get("named_in_sources")),
                             "named_by": "the open catalogues, under the style" if by else "the dance's research", "two_sources": bool((r.get("named") or {}).get("two_sources")) if by else None,
                             "links": (r.get("listen") or {}).get("search")})
    n = near or {}
    seniors = None      # the writer's own seated version is offered to no agent (26 December 2026, J62): no source and no teacher gave it
    hero = c.get("hero_video_youtube_id")
    return {"contract": CONTRACT, "slug": doc.get("slug"), "name": doc.get("name"), "state": doc.get("state"), "note": doc.get("note"),
            "is": {"country": c.get("country"), "region": c.get("region"), "family": c.get("family"), "era": c.get("era"), "tradition": p.get("tradition_status") or c.get("tradition_status")},
            "open_with": openers[:3],
            "core": {"basic_steps": [str(x)[:160] for x in (t.get("basic_steps") or [])][:10], "rhythm": str(t.get("rhythm") or "")[:300], "meter": mp.get("meter"), "tempo": mp.get("tempo_bpm"),
                     "counted_steps_from_lessons": steps, "avoid": str(mv.get("what_to_avoid") or "")[:240]},
            "teach": {"what_goes_wrong": _few(lessons, studies, "common_mistakes", 4), "what_teachers_say": _few(lessons, studies, "cues", 4), "pictures_teachers_use": _few(lessons, studies, "metaphors", 3),
                      "care": _few(lessons, studies, "safety", 2), "from": "the lessons studied for this dance, as a machine read them"},
            "show": moments(lessons, films), **({"lesson_map": lesson_map(lessons, films)} if lesson_map(lessons, films) else {}),
            "watch": {k: v for k, v in (("film", hero), ("film_published", (films.get(hero) or {}).get("published")), ("lessons", watch)) if v is not None},
            "hear": hear,
            "discover": {"performers": [w.get("name") for w in (canon.get("performers") or []) if w.get("strength")][:6],
                         "songs": [{"title": x.get("title"), "by": (x.get("performers") or [None])[0], "year": x.get("year"), "two_sources": bool(x.get("two_sources"))} for x in (canon.get("songs") or []) if x.get("strength") == 2][:8],
                         "albums": [{"title": x.get("title"), "by": (x.get("performers") or [None])[0], "year": x.get("year"), "two_sources": bool(x.get("two_sources"))} for x in (canon.get("albums") or []) if x.get("strength") == 2][:3],
                         "from": "what the open catalogues file under the style, each held by two witnesses (the performer is filed under the style by a second catalogue, or the work's own title names the style); nobody listened"},
            "next": {"entry": n.get("entry"), "near": [{"slug": r["slug"], "name": r["name"], "ready": bool(r.get("ready")), "why": r["why"][:3]} for r in (n.get("near") or [])[:5]]},
            "care": {"taught": True, "where_it_belongs": str((p.get("sections") or {}).get("occasions_and_meaning") or "")[:260],
                     "seated_version": str(seniors.get("seated_version") or "")[:220] or None if isinstance(seniors, dict) else None,
                     # 13 December 2026: what the writer of a profile proposed was carried here with a warning beside it.
                     # 26 December 2026 (J62): it is carried for no dance. A way to dance seated has to come from a teacher's lesson or a published source.
                     "seated_version_is": "none is held: no lesson made for seated dancers was looked for yet, and what the writer of a profile proposed by itself is carried for no dance"},
            "held": dict(held or {}, clock_started=started),
            **({"grades": grades} if grades else {}),
            "more": "d/" + str(doc.get("slug")) + ".json"}


def studies_for(docs, root="."):
    """What the mentor's study read in each lesson of these dances: lesson id -> the reading."""
    from .common import jload
    out = {}
    for d in docs.values():
        for l in lessons_of(d):
            v = jload(os.path.join(root, "pedagogy", "videos", str(l["youtube_id"]) + ".json"), None)
            if isinstance(v, dict) and v.get("status") == "ok" and isinstance(v.get("extraction"), dict):
                out[l["youtube_id"]] = v["extraction"]
    return out


def build(docs, near=None, music=None, state=None, films=None, studies=None, canon=None, dossier=None, pairs=None):
    """slug -> bundle, for the dances on the starting line."""
    items, out = (state or {}).get("items") or {}, {}
    for slug, doc in docs.items():
        if doc.get("state") != "active_ready":
            continue
        held = {}
        for slot, ids in survival.held_now(doc, (music or {}).get(slug)).items():
            first = [items[k]["first"] for k in (slot + ":" + slug + ":" + i for i in ids) if k in items]
            held[slot] = {"held": len(ids), "oldest_since": min(first) if first else None}
        out[slug] = make(doc, (near or {}).get(slug), (music or {}).get(slug), held, (state or {}).get("started"), films, studies, (canon or {}).get(slug),
                         grades_of((dossier or {}).get(slug), ((pairs or {}).get("dances") or {}).get(slug)))
    return out


def run(root="."):
    from .common import Report, jload, load_state, today
    rep = Report("bundle")
    cat = os.path.join(root, "public", "catalog")
    docs = {s: d for s, d in load_docs(root).items() if d.get("state") == "active_ready"}
    studies = studies_for(docs, root)
    bundles = build(docs, (jload(os.path.join(cat, "near.json"), {}) or {}).get("dances") or {}, jload(os.path.join(root, "music_results.json"), {}) or {}, load_state("survival.json", {}) or {},
                    (load_state("films.json", {}) or {}).get("films") or {}, studies, jload(os.path.join(root, "music_canon.json"), {}) or {},
                    (jload(os.path.join(cat, "dossier.json"), {}) or {}).get("dances") or {}, load_state("pairs.json", {}) or {})
    day, sizes = today(), []
    for slug, b in bundles.items():
        rep.inc("written", 1 if save_if_changed(os.path.join(cat, "b", slug + ".json"), b, day) else 0)
        sizes.append(len(json.dumps(b, ensure_ascii=False).encode("utf-8")))
    for f in glob.glob(os.path.join(cat, "b", "*.json")):
        if os.path.basename(f)[:-5] not in bundles:
            os.remove(f)                                           # the dance left the starting line: its small file goes the same night
            rep.inc("removed")
    rep.inc("bundles", len(bundles))
    rep.inc("with_grades", sum(1 for b in bundles.values() if b.get("grades")))
    rep.inc("with_a_subject_two_kinds_of_source_hold", sum(1 for b in bundles.values() if ((b.get("grades") or {}).get("counts") or {}).get("held")))
    rep.inc("with_a_subject_on_which_a_second_kind_says_otherwise", sum(1 for b in bundles.values() if ((b.get("grades") or {}).get("counts") or {}).get("otherwise")))
    rep.inc("with_a_subject_on_which_two_kinds_agree_in_general_words_only", sum(1 for b in bundles.values() if ((b.get("grades") or {}).get("counts") or {}).get("general")))
    rep.inc("with_three_ways_to_open", sum(1 for b in bundles.values() if len(b["open_with"]) >= 3))
    rep.inc("with_a_moment_to_show", sum(1 for b in bundles.values() if b["show"]))
    rep.inc("with_a_moment_from_the_teachers_chapters", sum(1 for b in bundles.values() if any(m["from"] == "the teacher's chapters" for m in b["show"])))
    rep.inc("with_a_lesson_map", sum(1 for b in bundles.values() if b.get("lesson_map")))
    rep.inc("with_a_moment_learners_point_to", sum(1 for b in bundles.values() if any(m["what"] == "learners_point_here" for m in b["show"])))
    rep.inc("with_counted_steps", sum(1 for b in bundles.values() if b["core"]["counted_steps_from_lessons"] or b["core"]["basic_steps"]))
    rep.inc("with_what_goes_wrong", sum(1 for b in bundles.values() if b["teach"]["what_goes_wrong"]))
    rep.inc("with_what_teachers_say", sum(1 for b in bundles.values() if b["teach"]["what_teachers_say"]))
    rep.inc("with_songs_of_the_style_to_discover", sum(1 for b in bundles.values() if b["discover"]["songs"]))
    rep.inc("with_performers_of_the_style", sum(1 for b in bundles.values() if b["discover"]["performers"]))
    rep.inc("with_a_recording_to_hear", sum(1 for b in bundles.values() if b["hear"]))
    rep.inc("with_a_next_dance", sum(1 for b in bundles.values() if b["next"]["near"]))
    rep.inc("with_a_next_dance_that_is_ready", sum(1 for b in bundles.values() if any(r["ready"] for r in b["next"]["near"])))
    rep.inc("largest_bytes", max(sizes) if sizes else 0)
    rep.inc("average_bytes", int(sum(sizes) / len(sizes)) if sizes else 0)
    save_if_changed(os.path.join(cat, "bundles.json"), {"contract": "da_bundles_v1", "what_this_is": "The dances that have a small file for a mentor to read first, at b/<slug>.json. Each is made by rule from the dance's own file in d/; nothing in it was reviewed by a person.", "count": len(bundles), "dances": sorted(bundles)}, day)
    return rep.finish()
