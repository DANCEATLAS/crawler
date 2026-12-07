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

from .near import save_if_changed

CONTRACT = "da_experience_v1"


def _digits(steps):
    return any(re.search(r"\d", str(s)) for s in steps or [])


# (id, part, what the mentor does with it, test(bundle, card, found recordings, free candidates) or None, what it waits for)
LINES = (
    ("names_a_song", "music", "names a real recording of this dance's music", lambda b, c, f, fr: bool(b.get("hear")), None),
    ("three_songs", "music", "has three recordings to choose from", lambda b, c, f, fr: len(f) >= 3, None),
    ("five_songs_for_a_playlist", "music", "has five recordings, enough for a first playlist", lambda b, c, f, fr: len(f) >= 5, None),
    ("opens_that_very_recording", "music", "opens that very recording on the person's own service", None, "the recording's own address on each service; today the library holds a search address"),
    ("may_play_it_itself", "music", "plays a recording by itself, with no service in between", lambda b, c, f, fr: any(x.get("read") for x in fr), None),
    ("knows_the_beat_of_the_song", "music", "dances and counts on the beat of that recording", None, "the tempo and the beats of each recording"),
    ("knows_if_a_song_suits_a_child", "music", "knows which songs not to play to a child", None, "the explicit mark of each recording"),
    ("a_playlist_exists", "music", "sends a playlist of the style", None, "a playlist of the style on each service, made from recordings that were found"),
    ("counted_steps", "movement", "teaches the basic step with its counts", lambda b, c, f, fr: bool((b.get("core") or {}).get("counted_steps_from_lessons")) or _digits((b.get("core") or {}).get("basic_steps")), None),
    ("a_moment_to_show", "movement", "shows a moment of a real lesson, to the second", lambda b, c, f, fr: bool(b.get("show")), None),
    ("a_lesson_map", "movement", "finds a named step inside a lesson", lambda b, c, f, fr: bool(b.get("lesson_map")), None),
    ("a_score_of_the_step", "movement", "knows the step count by count: which foot, where, the weight", None, "the step written as a score, count by count"),
    ("motion_a_figure_can_dance", "movement", "dances the step with a body of its own", None, "movement as data, or footage that may be used as a reference"),
    ("what_to_look_for_in_the_learner", "movement", "sees what the learner does and says what to change", None, "checkpoints a camera can see, tied to the counts"),
    ("what_teachers_say", "teaching", "says what teachers say", lambda b, c, f, fr: bool((b.get("teach") or {}).get("what_teachers_say")), None),
    ("what_goes_wrong", "teaching", "knows what goes wrong", lambda b, c, f, fr: bool((b.get("teach") or {}).get("what_goes_wrong")), None),
    ("what_learners_say", "teaching", "knows where learners of a lesson say they are stuck", lambda b, c, f, fr: any(l.get("learners") for l in ((b.get("watch") or {}).get("lessons") or [])), None),
    ("words_on_the_count", "teaching", "speaks over the music, a word on each count", None, "what to say on each count of the step"),
    ("cross_checked", "teaching", "says only what sources that do not depend on each other agree on", None, "the cross-reference machine (the package)"),
    ("where_it_belongs", "world", "tells where and when the dance is danced", lambda b, c, f, fr: bool((b.get("care") or {}).get("where_it_belongs")), None),
    ("on_the_map", "world", "puts the dance on the map", lambda b, c, f, fr: c.get("lat") is not None and c.get("lng") is not None, None),
    ("three_pictures", "world", "shows three pictures it may show", lambda b, c, f, fr: len(c.get("images") or []) >= 3, None),
    ("linked_to_the_world", "world", "is tied to its people, place and instruments as things of their own", lambda b, c, f, fr: bool(c.get("wikidata_qid")), None),
    ("its_own_words", "world", "teaches a few of the dance's own words and how they sound", None, "a short glossary per dance, with the sound of each word"),
    ("dress_and_place_as_data", "world", "changes dress and place to the dance's own", None, "dress and setting as data, not as a paragraph"),
    ("care_notes", "world", "knows what must not be done or said about this dance", None, "notes of care from sources, per dance"),
    ("a_seated_version", "people", "offers a way to dance it seated", lambda b, c, f, fr: bool((b.get("care") or {}).get("seated_version")), None),
    ("a_next_dance", "people", "leads to a next dance that is ready", lambda b, c, f, fr: any(r.get("ready") for r in ((b.get("next") or {}).get("near") or [])), None),
    ("where_to_dance_nearby", "people", "says where this dance is danced near the person", None, "places to dance, by style, from open map data"),
    ("remembers_the_learner", "people", "remembers the person from one talk to the next", None, "a learner's record, and a place to keep it"),
)


def drill(bundles, cards, music, free):
    """(lines with their counts, per dance the counted lines it lacks)"""
    lines, lacks = [], {s: [] for s in bundles}
    for lid, part, does, test, waits in LINES:
        have = 0
        if test:
            for s, b in bundles.items():
                found = [r for r in ((music.get(s) or {}).get("recordings") or []) if isinstance(r, dict) and r.get("status") == "found"]
                ok = bool(test(b, cards.get(s) or {}, found, (free.get(s) or {}).get("candidates") or []))
                have += ok
                if not ok:
                    lacks[s].append(lid)
        row = {"id": lid, "part": part, "the_mentor": does, "have": have, "of": len(bundles), "state": "counted" if test else "not made yet"}
        if waits:
            row["waits_for"] = waits
        lines.append(row)
    return lines, lacks


def run(root="."):
    from .common import Report, jload, today
    rep = Report("experience")
    cat = os.path.join(root, "public", "catalog")
    bundles, cards = {}, {}
    for f in sorted(glob.glob(os.path.join(cat, "b", "*.json"))):
        b = jload(f, None)
        if isinstance(b, dict) and b.get("slug"):
            bundles[b["slug"]] = b
            cards[b["slug"]] = (jload(os.path.join(cat, "d", b["slug"] + ".json"), {}) or {}).get("card") or {}
    lines, lacks = drill(bundles, cards, jload(os.path.join(root, "music_results.json"), {}) or {}, jload(os.path.join(root, "music_free.json"), {}) or {})
    n = len(bundles)
    rep.inc("ready_dances", n)
    rep.inc("lines_of_the_scene", len(lines))
    rep.inc("lines_not_made_yet", sum(1 for l in lines if l["state"] != "counted"))
    rep.inc("lines_every_ready_dance_has", sum(1 for l in lines if l["state"] == "counted" and n and l["have"] == n))
    rep.inc("lines_fewer_than_half_have", sum(1 for l in lines if l["state"] == "counted" and l["have"] * 2 < n))
    for l in lines:
        if l["state"] == "counted":
            rep.inc("have_" + l["id"], l["have"])
    obj = {"contract": CONTRACT, "what_this_is": "The scene the library exists for, line by line, and for each line how many of the ready dances hold the data it needs. A line marked 'not made yet' waits for data nobody makes today. Made by rule every night.",
           "ready_dances": n, "lines": lines, "dances": {s: v for s, v in sorted(lacks.items()) if v}}
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(cat, "experience.json"), obj, today()) else 0)
    return rep.finish()
