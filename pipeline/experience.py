"""The drill: the experience the owner described, run against the data of every ready dance (7 December 2026).

On 7 December he described the moment the library exists for. The mentor offers a song and plays it; the person hears
it and sees the mentor dance; over the song the mentor shows a move or explains; it makes a playlist of the style; it
opens the world the dance comes from; and the person comes back. Each line of that scene needs data.

This stage asks, by rule, for every dance on the starting line, whether the data each line needs is there, and counts.
A line whose data nobody makes yet is counted as well, at nothing, with the name of what it waits for: a hole that is
not counted is a hole nobody sees. When a later stage begins to make that data, the line gets a test here and its
count starts to move. `VULNERABILITIES.md` explains every line.
"""
import glob
import json
import os
import re

from .music import offered
from .near import save_if_changed

CONTRACT = "da_experience_v1"


def _digits(steps):
    return any(re.search(r"\d", str(s)) for s in steps or [])


def offers(b, c):
    """How many small things the mentor could put before a person without being asked: ways to open, moments, named
    parts of a lesson, songs, pictures, next dances, where the dance belongs."""
    return (len(b.get("open_with") or []) + len(b.get("show") or []) + len((b.get("lesson_map") or {}).get("parts") or []) + len(b.get("hear") or []) + min(len(c.get("images") or []), 3)
            + len((b.get("next") or {}).get("near") or []) + (1 if (b.get("care") or {}).get("where_it_belongs") else 0))


def strong(k):
    """The style's songs that have a witness (canon.py)."""
    return [x for x in (k.get("songs") or []) if x.get("strength") == 2]


def on_the_beat(found, t):
    """A found recording whose tempo and beats were measured. Whether the measure agrees with the tempo the dance's
    research gives is counted by the tempo stage: that text mixes beats and measures, and is the weaker of the two."""
    return any((t.get((r.get("catalogue") or {}).get("id")) or {}).get("measured") for r in found)


# (id, part, what the mentor does with it, test(bundle, card, found recordings, free candidates, the style's music, measured tempos, the dance's words of movement, its cross-referenced statements, its music card) or None, what it waits for)
LINES = (
    ("names_a_song", "music", "names a real recording of this dance's music", lambda b, c, f, fr, k, t, m, x, mc: bool(b.get("hear")), None),
    ("three_songs", "music", "has three recordings to choose from", lambda b, c, f, fr, k, t, m, x, mc: len(f) >= 3, None),
    ("five_songs_for_a_playlist", "music", "has five recordings, enough for a first playlist", lambda b, c, f, fr, k, t, m, x, mc: len(f) >= 5, None),
    ("ten_songs_to_discover", "music", "has ten songs of the style to explore", lambda b, c, f, fr, k, t, m, x, mc: len(strong(k)) >= 10, None),
    ("the_performers_of_the_style", "music", "names the performers who made the style", lambda b, c, f, fr, k, t, m, x, mc: sum(1 for w in (k.get("performers") or []) if w.get("strength")) >= 3, None),
    ("opens_that_very_recording", "music", "opens that very recording on the person's own service", None, "the recording's own address on each service; today the library holds a search address"),
    ("may_play_it_itself", "music", "plays a recording by itself, with no service in between", lambda b, c, f, fr, k, t, m, x, mc: any(x.get("read") for x in fr), None),
    ("tempo_with_a_second_witness", "music", "knows how fast the dance's music is from two witnesses: its research and a measure of a real recording", lambda b, c, f, fr, k, t, m, x, mc: bool((x.get("tempo") or {}).get("held")), None),
    ("knows_the_beat_of_the_song", "music", "dances and counts on the beat of that recording", lambda b, c, f, fr, k, t, m, x, mc: on_the_beat(f, t), None),
    ("knows_if_a_song_suits_a_child", "music", "knows which songs not to play to a child", None, "the explicit mark of each recording"),
    ("a_playlist_exists", "music", "sends a playlist of the style", None, "a playlist of the style on each service, made from recordings that were found"),
    ("teaching_music_could_be_asked_for", "music", "hands a maker of teaching music the style as data: which music it is, how fast and how it is counted, each held by two witnesses", lambda b, c, f, fr, k, t, m, x, mc: bool(mc.get("a_first_piece_could_be_asked_for")), None),
    ("a_song_of_our_own", "music", "plays music made for the lesson, in the style's own way", None, "music of our own, when a tool can make it faithfully from the style's own description"),
    ("counted_steps", "movement", "teaches the basic step with its counts", lambda b, c, f, fr, k, t, m, x, mc: bool((b.get("core") or {}).get("counted_steps_from_lessons")) or _digits((b.get("core") or {}).get("basic_steps")), None),
    ("a_moment_to_show", "movement", "shows a moment of a real lesson, to the second", lambda b, c, f, fr, k, t, m, x, mc: bool(b.get("show")), None),
    ("a_lesson_map", "movement", "finds a named step inside a lesson", lambda b, c, f, fr, k, t, m, x, mc: bool(b.get("lesson_map")), None),
    ("a_score_of_the_step", "movement", "knows the step count by count: which foot, where, the weight", None, "the step written as a score, count by count"),
    ("counts_as_two_teachers_count", "movement", "counts the dance aloud the way two teachers who do not depend on each other count it", lambda b, c, f, fr, k, t, m, x, mc: bool((x.get("counted") or {}).get("held")), None),
    ("shares_words_of_movement", "movement", "finds how teachers of other dances teach a turn, a kick, a heel: by the words its own teachers use", lambda b, c, f, fr, k, t, m, x, mc: len(m.get("words") or []) >= 3, None),
    ("in_the_universal_map", "movement", "knows which movements this dance shares with the others", None, "every step written in one shared vocabulary of movement, the same for all dances, by two readers; today only words are shared"),
    ("motion_a_figure_can_dance", "movement", "dances the step with a body of its own", None, "movement as data, or footage that may be used as a reference"),
    ("what_to_look_for_in_the_learner", "movement", "sees what the learner does and says what to change", None, "checkpoints a camera can see, tied to the counts"),
    ("what_teachers_say", "teaching", "says what teachers say", lambda b, c, f, fr, k, t, m, x, mc: bool((b.get("teach") or {}).get("what_teachers_say")), None),
    ("what_goes_wrong", "teaching", "knows what goes wrong", lambda b, c, f, fr, k, t, m, x, mc: bool((b.get("teach") or {}).get("what_goes_wrong")), None),
    ("what_learners_say", "teaching", "knows where learners of a lesson say they are stuck", lambda b, c, f, fr, k, t, m, x, mc: any(l.get("learners") for l in ((b.get("watch") or {}).get("lessons") or [])), None),
    ("words_on_the_count", "teaching", "speaks over the music, a word on each count", None, "what to say on each count of the step"),
    ("cross_checked", "teaching", "says only what sources that do not depend on each other agree on", None, "the cross-reference machine (the package)"),
    ("where_it_belongs", "world", "tells where and when the dance is danced", lambda b, c, f, fr, k, t, m, x, mc: bool((b.get("care") or {}).get("where_it_belongs")), None),
    ("on_the_map", "world", "puts the dance on the map", lambda b, c, f, fr, k, t, m, x, mc: c.get("lat") is not None and c.get("lng") is not None, None),
    ("three_pictures", "world", "shows three pictures it may show", lambda b, c, f, fr, k, t, m, x, mc: len(c.get("images") or []) >= 3, None),
    ("linked_to_the_world", "world", "is tied to its people, place and instruments as things of their own", lambda b, c, f, fr, k, t, m, x, mc: bool(c.get("wikidata_qid")), None),
    ("its_own_words", "world", "teaches a few of the dance's own words and how they sound", None, "a short glossary per dance, with the sound of each word"),
    ("dress_and_place_as_data", "world", "changes dress and place to the dance's own", None, "dress and setting as data, not as a paragraph"),
    ("care_notes", "world", "knows what must not be done or said about this dance", None, "notes of care from sources, per dance"),
    # 13 December 2026 (the red team, reading its own sheet): this line counted 824 dances by a seated version that the writer of the
    # profile proposed from the dance's description. A proposal is not a witness: nobody checked one of them.
    ("a_seated_version", "people", "offers a way to dance it seated that a teacher or a published source stands behind", None,
     "lessons that teachers made for seated dancers (the lesson search never asked for one: none is held) or published guidance; what the profiles carry today is their writer's own proposal, checked against nothing"),
    ("a_next_dance", "people", "leads to a next dance that is ready", lambda b, c, f, fr, k, t, m, x, mc: any(r.get("ready") for r in ((b.get("next") or {}).get("near") or [])), None),
    ("ten_things_to_offer", "people", "has ten small things to put before a person without being asked", lambda b, c, f, fr, k, t, m, x, mc: offers(b, c) >= 10, None),
    ("knows_when_to_speak", "people", "offers, waits, and does not repeat itself when nobody answers", None, "the rules of an open microphone, written down and tried on a simulated learner"),
    ("where_to_dance_nearby", "people", "says where this dance is danced near the person", None, "places to dance, by style, from open map data"),
    ("remembers_the_learner", "people", "remembers the person from one talk to the next", None, "a learner's record, and a place to keep it"),
)


def drill(bundles, cards, music, free, canon=None, tempo=None, moves=None, crossref=None, music_cards=None):
    """(lines with their counts, per dance the counted lines it lacks)"""
    lines, lacks = [], {s: [] for s in bundles}
    for lid, part, does, test, waits in LINES:
        have = 0
        if test:
            for s, b in bundles.items():
                found = [r for r in ((music.get(s) or {}).get("recordings") or []) if isinstance(r, dict) and offered(r)]
                ok = bool(test(b, cards.get(s) or {}, found, (free.get(s) or {}).get("candidates") or [], (canon or {}).get(s) or {}, tempo or {}, (moves or {}).get(s) or {}, (crossref or {}).get(s) or {}, {"a_first_piece_could_be_asked_for": s in (music_cards or ())}))
                have += ok
                if not ok:
                    lacks[s].append(lid)
        row = {"id": lid, "part": part, "the_mentor": does, "have": have, "of": len(bundles), "state": "counted" if test else "not made yet"}
        if waits:
            row["waits_for"] = waits
        lines.append(row)
    return lines, lacks


def run(root="."):
    from .common import Report, jload, load_state, today
    from . import bundle as B
    from .near import load_docs
    rep = Report("experience")
    cat = os.path.join(root, "public", "catalog")
    docs = load_docs(root)
    music, free = jload(os.path.join(root, "music_results.json"), {}) or {}, jload(os.path.join(root, "music_free.json"), {}) or {}
    canon, tempo = jload(os.path.join(root, "music_canon.json"), {}) or {}, jload(os.path.join(root, "music_tempo.json"), {}) or {}
    moves = (jload(os.path.join(cat, "moves.json"), {}) or {}).get("dances") or {}
    crossref = (jload(os.path.join(cat, "crossref.json"), {}) or {}).get("dances") or {}
    music_cards = set((jload(os.path.join(cat, "music_cards.json"), {}) or {}).get("a_first_piece_could_be_asked_for") or [])
    ready = {}
    for f in sorted(glob.glob(os.path.join(cat, "b", "*.json"))):
        b = jload(f, None)
        if isinstance(b, dict) and b.get("slug"):
            ready[b["slug"]] = b
    cards = {s: (d.get("card") or {}) for s, d in docs.items()}
    lines, lacks = drill(ready, cards, music, free, canon, tempo, moves, crossref, music_cards)
    # The whole library (owner, 7 December: "we need to keep developing all the styles, all the time"): the same lines
    # over every dance that is researched and may be taught, with the same small file made for each in memory.
    taught = {s: d for s, d in docs.items() if d.get("profile") and d.get("state") in ("building", "active_ready")}
    near = (jload(os.path.join(cat, "near.json"), {}) or {}).get("dances") or {}
    films = (load_state("films.json", {}) or {}).get("films") or {}
    studies = B.studies_for(taught, root)
    wide, _ = drill({s: B.make(d, near.get(s), music.get(s), None, None, films, studies, canon.get(s)) for s, d in taught.items()}, cards, music, free, canon, tempo, moves, crossref, music_cards)
    for l, w in zip(lines, wide):
        l["in_the_library"] = {"have": w["have"], "of": w["of"]}
    n = len(ready)
    library = {"listed": len(docs), "published": sum(1 for d in docs.values() if d.get("profile")), "may_be_taught": len(taught), "on_the_starting_line": n}
    rep.inc("listed", library["listed"])
    rep.inc("may_be_taught", library["may_be_taught"])
    rep.inc("ready_dances", n)
    rep.inc("lines_of_the_scene", len(lines))
    rep.inc("lines_not_made_yet", sum(1 for l in lines if l["state"] != "counted"))
    rep.inc("lines_every_ready_dance_has", sum(1 for l in lines if l["state"] == "counted" and n and l["have"] == n))
    rep.inc("lines_fewer_than_half_have", sum(1 for l in lines if l["state"] == "counted" and l["have"] * 2 < n))
    for l in lines:
        if l["state"] == "counted":
            rep.inc("have_" + l["id"], l["have"])
            rep.inc("library_has_" + l["id"], l["in_the_library"]["have"])
    obj = {"contract": CONTRACT, "what_this_is": "The scene the library exists for, line by line. For each line: how many of the dances on the starting line hold the data it needs (have, of), and how many of all the dances that may be taught (in_the_library). A line marked 'not made yet' waits for data nobody makes today. Made by rule every night.",
           "library": library, "ready_dances": n, "lines": lines, "dances": {s: v for s, v in sorted(lacks.items()) if v}}
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(cat, "experience.json"), obj, today()) else 0)
    return rep.finish()
