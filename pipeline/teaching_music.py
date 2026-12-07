"""The music card of a dance: what a maker of teaching music must know about a style, with its witnesses (7 December 2026).

The owner: the rights to real recordings will not be solved soon by a small company that lives on grants. What can be
built now, at no cost, is the research that will let a future tool make original music that is true to its source and
made for teaching: slower at first, with room for the mentor to speak and sing over it in the learner's own language.
"We need an absolute teaching instrument of music." The tool is not in our hands yet. What it will need to be told is.

One card a dance (`public/catalog/m/<slug>.json`) and an index (`public/catalog/music_cards.json`) that counts, point by
point, how many cards hold it. A point is `held` (two witnesses that do not depend on each other), has `one witness`, or
is `missing`, and a missing point says what would fill it. Nothing is made up to fill a card: this stage only gathers
what other stages wrote, and their witnesses. No model, no service.

  the_music   which music the dance is danced to, whose it is, whether it lives
  time        tempo, meter, how teachers count it aloud, the rhythm cell, where the steps land, real beat grids
  sound       instruments, voice, how it sounds; key and mode measured on real recordings
  form        how a piece unfolds, and how long real pieces are
  canon       the style's own songs, albums and performers, and recordings with identifiers: to learn from, to compare with
  teaching    what makes it a teaching instrument: the words teachers call on the beat, the counted steps, what goes wrong
  judgement   how a made piece can be checked: by measure today; by those who know and by listeners, not yet
  care        what is never done
"""
import collections
import glob
import os
import re
import statistics

from .music import _n, offered
from .near import save_if_changed

CONTRACT = "da_music_card_v1"
HELD, ONE, MISSING = "held", "one witness", "missing"
TIMING = re.compile(r"\b(rhythm|beat|beats|timing|music|tempo|count|counts|counting|rush|rushing|too fast|too slow|off[- ]beat|ahead|behind)\b", re.I)
NEVER = ["a remake of a named song", "the voice of a real singer", "the music of a sacred or restricted dance",
         "a made piece passed off as a people's own recording: it is labelled as made, and as teaching music, and it names the tradition it learned from"]
# What would fill a point nobody holds yet. Written once, so every card and the index say the same.
FILLS = {
    "danced_to": "which music the dance is danced to, held by two witnesses: the catalogues know none under the dance's own name",
    "tradition": "whether the dance is living, revived or historical", "belongs_to": "the country or people the music belongs to", "described": "how the music sounds, in words",
    "tempo": "how fast the music is, by the research and by a measure of a real recording", "meter": "the meter", "counted": "how teachers count the dance aloud, by two teachers",
    "rhythm_cell": "the rhythm cell, in words", "rhythm_as_a_grid": "the rhythm written as a grid of beats, voice by voice (which drum on which count): nobody wrote it",
    "where_the_steps_land": "the counts the steps land on, from a lesson", "beat_grids": "every beat of a real recording, measured",
    "instruments": "the instruments", "voice": "how it is sung, and in which language", "key_and_mode": "major or minor, and the keys, measured on real recordings",
    "harmony": "the chords of real recordings: the measures exist in a frozen public source and are not kept yet", "feel": "straight or swung, and by how much: it can only be measured on sound",
    "form": "how a piece unfolds", "length": "how long real pieces are, measured",
    "songs": "the style's own songs, each held by two witnesses", "performers": "the style's performers, by a tag that two works show to mean this music", "albums": "the style's albums",
    "recordings": "recordings with their identifiers, to learn from and to compare with", "free_recordings": "a recording the mentor may play by itself: candidates were found by licence and nobody has read them",
    "calls": "the short words teachers call on the beat", "own_called_instruction": "whether the dance has its own tradition of called or sung instruction, and its calls: not researched",
    "what_goes_wrong_with_the_music": "what learners get wrong about the timing, from lessons",
    "by_measure": "something a made piece can be measured against", "by_those_who_know": "what the style's own musicians and dancers say must be in the music and must not: not researched",
    "by_listeners": "nobody has listened; learners will",
}
PARTS = {"the_music": ("danced_to", "tradition", "belongs_to", "described"), "time": ("tempo", "meter", "counted", "rhythm_cell", "rhythm_as_a_grid", "where_the_steps_land", "beat_grids"),
         "sound": ("instruments", "voice", "key_and_mode", "harmony", "feel"), "form": ("form", "length"), "canon": ("songs", "performers", "albums", "recordings", "free_recordings"),
         "teaching": ("calls", "own_called_instruction", "what_goes_wrong_with_the_music"), "judgement": ("by_measure", "by_those_who_know", "by_listeners")}
BEGIN = ("danced_to", "tempo", "counted")          # with these three held, a first piece of teaching music could be asked for


def _said(text):
    t = " ".join(str(text or "").split())
    return t if t and t.lower() not in ("none", "null", "n/a") and not t.lower().startswith("not described") else None


def point(state, value=None, witnesses=None, **more):
    return dict({"state": state, "value": value, "witnesses": witnesses or []}, **more)


def missing(key):
    """A point nobody holds. What would fill it is said once, in the index (music_cards.json, points.<key>.what_fills_it)."""
    return {"state": MISSING}


def by_performers(rows):
    return len({_n(r["performer"]) for r in rows if r.get("performer")})


def card(slug, doc, canon, music, tempos, free, cross):
    """doc: the door's page of the dance. canon: its entry in music_canon.json. music: its entry in music_results.json.
    tempos: music_tempo.json. free: its entry in music_free.json. cross: its entry in crossref.json."""
    prof, lessons, c = (doc.get("profile") or {}), [l for l in (doc.get("lessons") or []) if isinstance(l, dict)], (doc.get("card") or {})
    mp = prof.get("music_profile") if isinstance(prof.get("music_profile"), dict) else {}
    canon, cross = canon or {}, cross or {}
    p = {}
    two = lambda works: [w for w in works or [] if w.get("strength") == 2]
    songs, albums, who = two(canon.get("songs")), two(canon.get("albums")), [w for w in canon.get("performers") or [] if w.get("strength")]

    # the music
    if songs or albums or canon.get("the_tag_means_this_music"):
        p["danced_to"] = point(HELD, canon.get("asked_as"), ["works that Wikidata files under this name"] + (["performers whom MusicBrainz users tag with it"] if canon.get("the_tag_means_this_music") else ["a work's own title"]))
    elif canon.get("songs") or canon.get("performers"):
        p["danced_to"] = point(ONE, canon.get("asked_as"), ["one catalogue"])
    else:
        p["danced_to"] = dict(missing("danced_to"), the_catalogues_were_asked=bool(canon))
    p["tradition"] = point(ONE, prof.get("tradition_status"), ["the dance's research"]) if _said(prof.get("tradition_status")) else missing("tradition")
    place = [x for x in (c.get("country"), c.get("region")) if _said(x)]
    p["belongs_to"] = point(ONE, ", ".join(place), ["the dance's research"]) if place else missing("belongs_to")
    p["described"] = point(ONE, _said(mp.get("sound_description")), ["the dance's research"]) if _said(mp.get("sound_description")) else missing("described")

    # time
    t = cross.get("tempo")
    p["tempo"] = point(HELD if t["held"] else ONE, t["says"], [w.get("who") or ("a measure of %s, %s" % (w.get("title"), w.get("performer"))) for w in t["witnesses"]][:6],
                       beats_a_minute=t.get("beats_a_minute"), measured=t.get("measured"), say_otherwise=len(t.get("say_otherwise") or [])) if t else missing("tempo")
    p["meter"] = point(ONE, _said(mp.get("meter")), ["the dance's research"]) if _said(mp.get("meter")) else missing("meter")
    k = cross.get("counted")
    p["counted"] = point(HELD if k["held"] else ONE, k["says"], ["the teacher %s, in a filmed lesson" % w["teacher"] for w in k["witnesses"]][:6], count=k["count"], say_otherwise=k["against"]) if k else missing("counted")
    p["rhythm_cell"] = point(ONE, _said(mp.get("rhythm_pattern")), ["the dance's research"]) if _said(mp.get("rhythm_pattern")) else missing("rhythm_cell")
    p["rhythm_as_a_grid"] = missing("rhythm_as_a_grid")
    steps = [{"step": str(s.get("name"))[:80], "counts": " ".join(str(s.get("counts")).split())[:60], "teacher": l.get("channel"), "lesson": l.get("youtube_id")}
             for l in lessons for s in (l.get("steps") or []) if isinstance(s, dict) and _said(s.get("counts")) and _said(s.get("name"))]
    p["where_the_steps_land"] = point(HELD if len({_n(s["teacher"] or "") for s in steps}) >= 2 else ONE, steps[:6], sorted({"the teacher %s, in a filmed lesson" % s["teacher"] for s in steps if s["teacher"]})[:4]) if steps else missing("where_the_steps_land")
    measured = []
    for r in (music or {}).get("recordings") or []:
        cat = (r.get("catalogue") or {}) if isinstance(r, dict) else {}
        m = tempos.get(cat.get("id")) or {}
        if isinstance(r, dict) and offered(r) and m.get("measured"):
            measured.append({"title": cat.get("title"), "performer": cat.get("artist") or "", "musicbrainz": cat.get("id"), "bpm": m.get("bpm"), "key": m.get("key"), "seconds": m.get("seconds"), "beats": m.get("beats")})
    grids = [m for m in measured if m.get("beats")]
    state = lambda rows: HELD if by_performers(rows) >= 2 else ONE
    p["beat_grids"] = point(state(grids), len(grids), ["a measure of the sound of %d recordings by %d performers (AcousticBrainz)" % (len(grids), by_performers(grids))], recordings=[m["musicbrainz"] for m in grids][:12]) if grids else missing("beat_grids")

    # sound
    inst = [str(x) for x in (mp.get("instruments") or []) if _said(x)] if isinstance(mp.get("instruments"), list) else ([_said(mp.get("instruments"))] if _said(mp.get("instruments")) else [])
    p["instruments"] = point(ONE, inst[:16], ["the dance's research"], would_make_it_held="the instruments credited on the style's recordings in MusicBrainz") if inst else missing("instruments")
    p["voice"] = point(ONE, _said(mp.get("vocal_style")), ["the dance's research"]) if _said(mp.get("vocal_style")) else missing("voice")
    keys = [m["key"] for m in measured if _said(m.get("key"))]
    if keys:
        modes = collections.Counter("minor" if "minor" in key.lower() else "major" for key in keys)
        p["key_and_mode"] = point(state([m for m in measured if _said(m.get("key"))]), {"major": modes.get("major", 0), "minor": modes.get("minor", 0), "keys": dict(collections.Counter(keys).most_common(6))},
                                  ["a measure of the sound of %d recordings (AcousticBrainz)" % len(keys)])
    else:
        p["key_and_mode"] = missing("key_and_mode")
    p["harmony"], p["feel"] = missing("harmony"), missing("feel")

    # form
    p["form"] = point(ONE, _said(mp.get("musical_form")), ["the dance's research"]) if _said(mp.get("musical_form")) else missing("form")
    secs = [m["seconds"] for m in measured if m.get("seconds")]
    p["length"] = point(state([m for m in measured if m.get("seconds")]), {"shortest": min(secs), "middle": round(statistics.median(secs)), "longest": max(secs)}, ["the length of %d real recordings" % len(secs)]) if secs else missing("length")

    # canon
    work = lambda w: {"title": w.get("title"), "by": (w.get("performers") or [None])[0], "year": w.get("year"), "wikidata": w.get("wikidata"), "witnesses": w.get("witnesses")}
    p["songs"] = point(HELD, [work(w) for w in songs[:25]], ["Wikidata", "a second witness named with each song"]) if songs else missing("songs")
    p["albums"] = point(HELD, [work(w) for w in albums[:10]], ["Wikidata", "a second witness named with each album"]) if albums else missing("albums")
    p["performers"] = point(HELD, [{"name": w["name"], "musicbrainz": w.get("mbid"), "made_a_work_filed_under_the_style": w.get("strength") == 2} for w in who[:15]],
                            ["MusicBrainz users' tag", "works that Wikidata files under the style"]) if who else missing("performers")
    recs = []
    for r in (music or {}).get("recordings") or []:
        cat = (r.get("catalogue") or {}) if isinstance(r, dict) else {}
        if isinstance(r, dict) and offered(r) and cat.get("id"):
            by_cat = (r.get("named") or {}).get("named_by") == "catalogues"
            recs.append({"title": cat.get("title"), "performer": cat.get("artist"), "musicbrainz": cat.get("id"), "named_by": "the open catalogues, two witnesses" if by_cat else "the dance's research",
                         "the_name_stands_in_a_checked_source": None if by_cat else bool(r.get("named_in_sources"))})
    strong = [r for r in recs if r["named_by"] != "the dance's research" or r["the_name_stands_in_a_checked_source"]]
    p["recordings"] = point(HELD if strong else ONE, recs[:20], ["MusicBrainz, where each was found"] + (["the catalogues or a checked source that name it"] if strong else [])) if recs else missing("recordings")
    cands = len((free or {}).get("candidates") or [])
    p["free_recordings"] = dict(missing("free_recordings"), candidates_not_read=cands)

    # teaching
    calls = {}
    for l in lessons:
        for cue in l.get("cues") or []:
            cue = " ".join(str(cue).split()).strip(" .!,")
            if cue and len(cue.split()) <= 3 and len(cue) <= 28:
                calls.setdefault(_n(cue), {"call": cue, "teachers": set()})["teachers"].add(_n(l.get("channel") or ""))
    called = sorted(calls.values(), key=lambda x: (-len(x["teachers"]), x["call"].lower()))[:10]
    p["calls"] = point(HELD if called and len(called[0]["teachers"]) >= 2 else ONE, [{"call": x["call"], "teachers": len(x["teachers"])} for x in called], ["teachers, in filmed lessons"]) if called else missing("calls")
    p["own_called_instruction"] = missing("own_called_instruction")
    wrong = []
    for l in lessons:
        for line in l.get("common_mistakes") or []:
            line = " ".join(str(line).split())
            if TIMING.search(line) and line not in [w["says"] for w in wrong]:
                wrong.append({"says": line[:160], "teacher": l.get("channel")})
    p["what_goes_wrong_with_the_music"] = point(HELD if len({_n(w["teacher"] or "") for w in wrong}) >= 2 else ONE, wrong[:5], ["teachers, in filmed lessons"]) if wrong else missing("what_goes_wrong_with_the_music")

    # judgement
    checks = [name for name, key in (("its tempo lies in the span the style holds", "tempo"), ("it is counted as teachers count the dance", "counted"), ("major or minor as the style's recordings are", "key_and_mode"),
                                     ("its length is that of real pieces", "length")) if p[key]["state"] == HELD]
    p["by_measure"] = point(HELD if len(checks) >= 2 else ONE, checks, ["what this card holds twice"]) if checks else missing("by_measure")
    p["by_those_who_know"], p["by_listeners"] = missing("by_those_who_know"), missing("by_listeners")

    states = collections.Counter(v["state"] for v in p.values())
    out = {"contract": CONTRACT, "slug": slug, "name": doc.get("name") or slug, "on_the_starting_line": doc.get("state") == "active_ready",
           "what_this_is": "the music card of this dance; music_cards.json says what a card is, what would fill each missing point, and what is never done",
           "points": {"held": states.get(HELD, 0), "one_witness": states.get(ONE, 0), "missing": states.get(MISSING, 0)},
           "a_first_piece_could_be_asked_for": all(p[key]["state"] == HELD for key in BEGIN)}
    for part, keys in PARTS.items():
        out[part] = {key: p[key] for key in keys}
    out["care"] = {"the_tradition_is_named": ", ".join(place) or None, "inscribed_by_unesco": bool(prof.get("unesco")) or None}
    return out


def index(cards, practices):
    """Point by point, how many cards hold it; and what the mentor's own research says about music in teaching."""
    points = {}
    for part, keys in PARTS.items():
        for key in keys:
            s = collections.Counter(c[part][key]["state"] for c in cards.values())
            points[key] = {"part": part, "held": s.get(HELD, 0), "one_witness": s.get(ONE, 0), "missing": s.get(MISSING, 0), "what_fills_it": FILLS[key]}
    return {"contract": "da_music_cards_v1",
            "what_this_is": "The index of the music cards (m/<slug>.json). A card holds what a maker of teaching music must know about one style, point by point, each with its witnesses. held: two witnesses that do not depend on each other. one witness: kept, and waiting for a second. missing: nobody holds it; what_fills_it says what would. Here: for each point, how many dances hold it. Made by rule from the library; nobody listened. The cards are the food of a future tool that makes original teaching music; the tool is not chosen and nothing is made yet.",
            "cards": len(cards), "on_the_starting_line": sum(1 for c in cards.values() if c["on_the_starting_line"]),
            "a_first_piece_could_be_asked_for": sorted(s for s, c in cards.items() if c["a_first_piece_could_be_asked_for"]),
            "points": points,
            "what_the_teaching_research_says": practices,
            "what_teaching_music_is": ["slower first, then faster, then full speed", "the count can be heard", "room is left for a voice: the mentor speaks and sings the steps on the beat, in the learner's own language",
                                       "true to the style by what its own recordings measure and its own people say", "original: it leans on no one song and no one voice"],
            "never": NEVER}


def practices_of(system):
    """The mentor's researched practices that are about music, with the evidence the teaching stage counted for each."""
    out = []
    for x in (system or {}).get("practices") or []:
        if isinstance(x, dict) and x.get("tag") in ("tempo_ramp", "counts_and_rhythm", "music_early"):
            out.append({"practice": x["tag"], "do": x.get("do"), "lessons": x.get("lessons"), "teachers": x.get("teachers"), "learners_said_it_fell_into_place": (x.get("learner_voice") or {}).get("clicked")})
    return out


def run(root="."):
    from .common import Report, jload, today
    from .near import load_docs, WITHHELD
    rep = Report("teaching_music")
    cat = os.path.join(root, "public", "catalog")
    docs = load_docs(root)
    canon, music = jload(os.path.join(root, "music_canon.json"), {}) or {}, jload(os.path.join(root, "music_results.json"), {}) or {}
    tempos, free = jload(os.path.join(root, "music_tempo.json"), {}) or {}, jload(os.path.join(root, "music_free.json"), {}) or {}
    cross = (jload(os.path.join(cat, "crossref.json"), {}) or {}).get("dances") or {}
    cards = {}
    for slug, doc in sorted(docs.items()):
        if doc.get("profile") and doc.get("state") not in WITHHELD + ("not_published",) and not (doc.get("card") or {}).get("_is_sacred"):
            cards[slug] = card(slug, doc, canon.get(slug), music.get(slug) if isinstance(music.get(slug), dict) else None, tempos, free.get(slug), cross.get(slug))
    folder = os.path.join(cat, "m")
    os.makedirs(folder, exist_ok=True)
    day = today()
    rep.inc("cards_rewritten", sum(1 for slug, c in cards.items() if save_if_changed(os.path.join(folder, slug + ".json"), c, day)))
    for f in glob.glob(os.path.join(folder, "*.json")):                # a dance that may no longer be taught keeps no card
        if os.path.basename(f)[:-5] not in cards:
            os.remove(f)
            rep.inc("cards_removed")
    idx = index(cards, practices_of(jload(os.path.join(root, "pedagogy", "bdf_system.json"), {})))
    save_if_changed(os.path.join(cat, "music_cards.json"), idx, day)
    rep.inc("cards", len(cards))
    rep.inc("a_first_piece_could_be_asked_for", len(idx["a_first_piece_could_be_asked_for"]))
    for key in ("danced_to", "tempo", "counted", "songs", "recordings", "instruments", "rhythm_cell", "beat_grids", "key_and_mode", "calls", "where_the_steps_land"):
        rep.inc("held_" + key, idx["points"][key]["held"])
        rep.inc("one_witness_" + key, idx["points"][key]["one_witness"])
    rep.inc("points_nobody_holds_for_any_dance", sum(1 for v in idx["points"].values() if not v["held"] and not v["one_witness"]))
    return rep.finish()
