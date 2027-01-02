"""The inner film (27 December 2026): one file for a dance that a mentor enters, the dance count by count as a figure does it.

The owner, 27 December, 11:49: what he was given that morning read as a report and not as tools. The day the films of the video
platforms can be read simply, everything has to be ready to take what they give, cross it and turn it into code: "a film in the
background that we produce", with points of the body the BDF can translate into the dance; and it has to be clear that the BDF
can work with that information at once.

So this stage builds the place that knowledge of movement is received in, out of what is already held, every night, for no
money, and says of every line who says it and how many witnesses agree:

  the count    how teachers count the dance aloud (crossref: held when two teachers count the same)
  the steps    the steps of a studied lesson with the teacher's own counts, where two readers of the film wrote the same steps.
               The words about the feet are ONE reader's; which foot begins a step is kept only where both readers' words name
               the same foot, and where they name different feet that is written down as not known
  the rows     count by count: which foot, what it does, where it goes, whether the weight is on it. Only the counts on which
               two readers of one film wrote the same foot and the same direction (the trial of close watching, deepwatch)
  the frames   the film in the background, feet only: where a plain figure's two feet stand after each count. DRAWN by rule from
               the rows of a pattern two readers wrote the same from its first count to its last: a drawing of what the
               witnesses say, not a measurement, and it says so
  the music    how fast it runs (crossref: held when two witnesses give the same span), and the music that may be played and
               slowed in a lesson. The owner, 27 December, 13:49: to move is one thing and to move in the
               rhythm of the music is another; the map and the music have to be slowed and sped together, to the person's pace
  the tunes    since 29 December: tunes written as notes (tunes.py), joined to a dance by the kind of tune its own research
               names. Notes carry no speed: a player sets it, and every beat and bar is known. Which of them a dance's own
               teachers play, and how they sound, is not known, and the file says so
  the clock    the map is written in COUNTS, not in seconds, so it can be played at any speed without being rewritten. What ties
               a count to a beat of the music (which beat is the one) is not known for any dance yet, and the file says so
  the joints   numbers measured from a film under an open licence. None enters until two readers of joints agree on them and a
               session has set the film beside the screen (LEDGER.md, open item 59): the list is empty, and it is there

Nothing is written for a dance whose teaching is withheld, and the door counts every night that nothing is. Nothing here is
taught to anyone yet. What an agent can do with a file is not assumed: it is examined (pipeline/examine.py).
"""
import glob
import os
import re
from math import gcd

from .common import Report, jload, jsave, today

CONTRACT = "da_inner_film_v0"
FOLDER = os.path.join("public", "catalog", "inner")
INDEX = os.path.join("public", "catalog", "inner.json")
TRIAL = os.path.join("pipeline_state", "deepwatch_trial.json")
NOT_TAUGHT = ("teaching_withheld", "story_ready_teaching_withheld", "not_published", "listed")
FOOT = re.compile(r"\b(left|right)\b", re.I)
STEP, APART = 1.0, 0.4          # in the drawing: the length of a step, and how far apart two feet stand side by side
MOVES = {"forward": (0.0, STEP), "back": (0.0, -STEP), "left": (-STEP, 0.0), "right": (STEP, 0.0), "in place": (0.0, 0.0)}
MOST_APART = 2.0                # steps between the two feet: a deep lunge. Beyond it the rows are not something a body does
WAYS = ("far", "close", "itself")
WHAT = ("The dance as a figure does it, count by count, for a mentor to enter. Every line says who says it and how many witnesses agree. "
        "\"the_frames\" are drawn by rule from rows two readers wrote the same: a drawing of what the witnesses say, not a measurement. "
        "What is not known is listed under \"not_known_yet\" and must be answered as not known.")


def first_foot(words):
    """The foot a reader's words name first: "left", "right", or None."""
    m = FOOT.search(str(words or ""))
    return m.group(1).lower() if m else None


def steps_of(lesson):
    """The steps of one studied lesson that two readers of its film wrote the same (the same moment, the same counts). Each
    with the teacher's counts and one reader's words; "begins_with" only where both readers' words name the same foot."""
    from . import pedagogy
    study = lesson.get("steps_study") or {}
    readings = [r for r in (study.get("readings") or []) if isinstance(r, dict)]
    if study.get("status") != "ok" or len(readings) < 2:
        return []
    one = study.get("agree") == "one_step"
    try:
        pairs = pedagogy.same_moments(readings[0], readings[1], strong=one)
    except Exception:                               # noqa: BLE001 (a study in an older form: it gives no step and stops nothing)
        pairs = []
    out = []
    for a, b in pairs[:1] if one else pairs:
        fa, fb = first_foot(a.get("feet")), first_foot(b.get("feet"))
        step = {"name": str(a.get("name") or b.get("name") or "")[:80], "counts": str(a.get("counts") or "")[:40], "at": a.get("t"),
                "feet_in_one_readers_words": str(a.get("feet") or "")[:200], "body_in_one_readers_words": str(a.get("body") or "")[:200]}
        if fa and fb and fa == fb:
            step["begins_with"] = fa
        elif fa and fb:
            step["the_readers_differ_on_the_foot"] = [fa, fb]
        out.append(step)
    return out


def rows_of(window):
    """The counts of one window of a lesson on which two readers wrote the same foot and the same direction, in the way of
    watching that gave most of them. -> (rows, way, whole): whole when both readers wrote the same counts and agree on every one."""
    from . import deepwatch
    best, best_way, best_whole = [], None, False
    for way in WAYS:
        two = [r for r in ((window.get("readings") or {}).get(way) or {}).values() if isinstance(r, dict)][:2]
        if len(two) < 2:
            continue
        a, b = deepwatch.by_label(two[0].get("counts") or []), deepwatch.by_label(two[1].get("counts") or [])
        rows = []
        for k, x in a.items():
            y = b.get(k)
            if y and x.get("foot") in ("left", "right", "both") and x["foot"] == y.get("foot") and x.get("where") in MOVES and x["where"] == y.get("where"):
                rows.append({"count": k[0], "turn": k[1], "foot": x["foot"], "where": x["where"],
                             "does": x.get("does") if x.get("does") == y.get("does") and x.get("does") != deepwatch.NOT_TOLD else None,
                             "weight": {"yes": True, "no": False}.get(x.get("weight")) if x.get("weight") == y.get("weight") else None})
        if len(rows) > len(best):
            best, best_way, best_whole = rows, way, len(rows) >= 2 and len(rows) == len(a) == len(b)
    return best, best_way, best_whole


def frames(rows):
    """The film in the background, feet only: where a plain figure's two feet stand after each count, drawn by rule from the rows
    of a whole pattern. x grows to the dancer's right and y forward, in steps; the figure begins with its feet side by side."""
    at = {"left": [-APART / 2, 0.0], "right": [APART / 2, 0.0]}
    out = [{"count": "start", "left": list(at["left"]), "right": list(at["right"]), "moved": None, "weight_on": None}]
    for r in rows:
        dx, dy = MOVES[r["where"]]
        for foot in (("left", "right") if r["foot"] == "both" else (r["foot"],)):
            other = "right" if foot == "left" else "left"
            if r.get("does") == "closes":           # the foot is brought beside the other
                at[foot] = [at[other][0] + (-APART if foot == "left" else APART), at[other][1]]
            else:
                at[foot] = [at[foot][0] + dx, at[foot][1] + dy]
        out.append({"count": r["count"], "left": [round(v, 2) for v in at["left"]], "right": [round(v, 2) for v in at["right"]],
                    "moved": r["foot"], "weight_on": r["foot"] if r.get("weight") else None})
    return out


def cannot(drawn):
    """Why a body cannot do the pattern these frames draw; None when it can. Two readers of one make can write the same wrong
    rows (27 December, the first inner films: a basic step read the same by both, in which one foot walks forward for ever and
    the other back). The drawing shows it: feet that end further apart than a body reaches are not a dance's pattern."""
    far = max(((f["left"][0] - f["right"][0]) ** 2 + (f["left"][1] - f["right"][1]) ** 2) ** 0.5 for f in drawn)
    return None if far <= MOST_APART else "the feet come %.1f steps apart" % far


def tunes_of(doc):
    """What the inner film carries of a dance's tunes written as notes (`tunes.py`): how many, of which kinds, and the file that leads to them. None when none are joined."""
    if not isinstance(doc, dict) or not doc.get("tunes") or not doc.get("kinds"):
        return None
    return {"what": "tunes written as notes", "tunes": doc["tunes"], "kinds": [k.get("kind") for k in doc["kinds"] if isinstance(k, dict)],
            "file": "tunes/%s.json" % doc.get("slug"), "speed": "any: notes carry no speed of their own, and a player sets it",
            "every_beat_and_every_bar_is_known_from_the_metre": True, "the_sound": "made by a player from the notes; no recording is joined, and nobody has heard it",
            "which_of_them_the_dance's_own_teachers_play": "not known: they are joined by their kind", "played_to_a_learner": 0}


DUPLE = ("2/2", "2/4", "4/4")          # a bar of two or four beats, each beat a note of its own: a count of two, four or eight is reckoned on it
TRIPLE = ("3/4",)                      # a bar of three beats: a count of three or six


def tie(count, metres, heard=(), hearing=None):
    """How a count of the dance sits on the bars of its music, from three witnesses of three kinds (1 January 2027; the list, A11.27.1; the gap G1).

    count: the count its teachers say aloud (`the_count`). metres: the metres the dance's written sources name. heard: lessons of this dance in which
    two readers heard a teacher count over the music and gave the same phrase and the same length of a count (pipeline/beat.py).
    The trial of 31 December, read by name, said what each witness is good for: two readers of one family hear a teacher's phrase and pulse the
    same, and both took the phrase for the bar (a waltz, six beats in a bar). So the bar is never taken from a reader: it is the metre the written
    sources name, and the count is set on it by arithmetic. That is done only where the arithmetic has one answer: a count of two, four or eight on
    a bar of two or four beats, a count of three or six on a bar of three. A metre of eighths (6/8, 7/8, 9/8) is left: whether a count there is an
    eighth or a beat of several is heard, not reckoned. Where the count and the metre do not fit, that is said, with both.
    The pulse (one count to one beat) is `heard` when a lesson of the dance was heard so; until then it is `taken`, and the tie is not held.
    hearing: what the hearing has done for this dance ({"lessons", "heard", "waiting", "aside"}): while the pulse is taken, the tie says whether a
    lesson still waits to be heard, or that the library holds no lesson in which the pulse can be heard."""
    from .crossref import family
    if not isinstance(count, dict) or not count.get("count"):
        return None
    fam, metres = family(count["count"]), sorted(set(metres or ()))
    same = lambda h: not h.get("counts_in_a_phrase") or family(h["counts_in_a_phrase"]) == fam          # a lesson heard with another phrase does not witness this count
    pulse = [h for h in heard or () if isinstance(h, dict) and h.get("a_count_lasts") == "one beat" and same(h)]
    other = [h for h in heard or () if isinstance(h, dict) and h.get("a_count_lasts") and h.get("a_count_lasts") != "one beat" and same(h)]
    apart = [h for h in heard or () if isinstance(h, dict) and not same(h)]
    base = {"tied": False, "the_count": fam, "the_metre_its_sources_name": metres}
    if not metres:
        return dict(base, why="the dance's written sources name no metre: the bar is not known")
    said = int(count["count"])
    if fam == "to two, four or eight" and all(m in DUPLE for m in metres):
        phrase, per_bar = (8 if said == 7 else said), {m: (2 if m != "4/4" else 4) for m in metres}        # a teacher's seven is an eight with a silent beat
    elif fam == "to three or six" and all(m in TRIPLE for m in metres):
        phrase, per_bar = said, {m: 3 for m in metres}
    elif any(m.endswith(("/8", "/16")) for m in metres) and len(metres) == 1:
        return dict(base, why="the metre is written in eighths (%s): whether a count is an eighth or a beat of several is heard, not reckoned, and no rule here reckons it" % metres[0])
    elif len(metres) > 1 and not (all(m in DUPLE for m in metres) or all(m in TRIPLE for m in metres)):
        return dict(base, why="the sources name metres of more than one kind (%s): which the counted dance is danced to is not known" % ", ".join(metres))
    else:
        return dict(base, why="the count (%s) does not sit on the metre the sources name (%s): one of the two is to be read again" % (fam[3:], ", ".join(metres)))
    if other:
        return dict(base, why="a lesson of this dance was heard with a count that lasts %s, not one beat: the reckoning does not hold for it" % other[0]["a_count_lasts"])
    bars = {m: (phrase // n if phrase % n == 0 else "%d/%d" % (phrase // gcd(phrase, n), n // gcd(phrase, n))) for m, n in per_bar.items()}
    h = hearing if isinstance(hearing, dict) and not pulse else None
    waits = None if h is None else bool(h.get("waiting"))
    return {"tied": True, "the_count": fam, "the_metre_its_sources_name": metres, "a_phrase_is_counts": phrase, "a_count_is": "one beat",
            "the_pulse_is": "heard" if pulse else "taken",
            "heard_in": [{"lesson": h.get("lesson"), "teacher": h.get("teacher")} for h in pulse][:4],
            "bars_in_a_phrase": bars, "counts_on_the_first_beat_of_a_bar": {m: list(range(1, phrase + 1, n)) for m, n in per_bar.items()},
            "the_witnesses": {"the count": "%d teacher%s" % (count.get("teachers_who_count_it_so") or 0, "" if (count.get("teachers_who_count_it_so") or 0) == 1 else "s"),
                              "the bar": "the dance's written sources", "the pulse": ("two readers of %d lesson%s" % (len(pulse), "" if len(pulse) == 1 else "s")) if pulse else "none: one count to a beat is taken, not heard"},
            "held": bool(count.get("held") and pulse),
            **({} if h is None else {"the_hearing": {
                "a_lesson_waits_to_be_heard": waits, "lessons_in_which_music_is_likely_to_play": h.get("lessons") or 0, "heard_by_two_readers": h.get("heard") or 0,
                "set_aside_unread": h.get("aside") or 0,
                "says": ("%d of its %d lessons wait to be heard" % (h["waiting"], h.get("lessons") or 0)) if waits
                        else "the library holds no lesson of this dance with a part in which music is likely to play: the pulse cannot be heard in what is held" if not h.get("lessons")
                        else "every lesson of it that could be heard was asked, in up to three of its parts (%d heard by two readers, %d set aside unread): in none do both hear a count over the music the same"
                             % (h.get("heard") or 0, h.get("aside") or 0)}}),
            **({"lessons_heard_with_another_phrase": [{"lesson": x.get("lesson"), "counts_in_a_phrase": x.get("counts_in_a_phrase")} for x in apart][:4]} if apart else {}),
            "not_from_the_readers": "the beats in a bar and the speed: two readers of one family gave a waltz six beats in a bar (31 December 2026)"}


def film_of(slug, name, counted, lessons, windows, day, tempo=None, tunes=None, metres=None, heard=None, hearing=None):
    """One dance's inner film from what is held about it; None when nothing is."""
    doc = {"contract": CONTRACT, "slug": slug, "name": name, "updated": day, "what_this_is": WHAT,
           "the_count": None, "the_steps": [], "the_rows": [], "the_music": None, "the_tunes": tunes_of(tunes),
           "the_clock": {"the_map_is_written_in": "counts, not seconds: it can be played slower or faster without being rewritten",
                         "a_count_is_tied_to_a_beat_of_the_music": False},
           "the_joints": [], "not_known_yet": []}
    if isinstance(tempo, dict) and isinstance(tempo.get("beats_a_minute"), list) and len(tempo["beats_a_minute"]) == 2:
        doc["the_music"] = {"says": tempo.get("says"), "beats_a_minute": tempo["beats_a_minute"], "witnesses_who_agree": tempo.get("held_by") or 0,
                            "a_measure_says_otherwise": bool(tempo.get("against")), "held": bool(tempo.get("held")),
                            "music_that_may_be_played_and_slowed_in_a_lesson": [doc["the_tunes"]] if doc["the_tunes"] else []}
    if isinstance(counted, dict) and counted.get("count"):
        doc["the_count"] = {"says": counted.get("says"), "count": counted.get("count"), "teachers_who_count_it_so": counted.get("held_by") or 0,
                            "teachers_who_count_otherwise": counted.get("against") or 0, "held": bool(counted.get("held")),
                            "witnesses": [{"teacher": str(w.get("teacher") or "").strip(), "lesson": w.get("lesson"), "says": w.get("says")}
                                          for w in (counted.get("witnesses") or [])[:6] if isinstance(w, dict)]}
    bar = tie(doc["the_count"], metres, heard, hearing) if doc["the_count"] else None
    if bar:
        doc["the_clock"]["the_count_on_the_bars"] = bar
        doc["the_clock"]["a_count_is_tied_to_a_beat_of_the_music"] = bool(bar.get("held"))       # held: two teachers' count, the written metre, and the pulse heard in a lesson
    for lesson in lessons:
        steps = steps_of(lesson)
        if steps:
            doc["the_steps"].append({"lesson": lesson.get("youtube_id"), "teacher": str(lesson.get("channel") or "").strip(), "read_by": 2,
                                     "the_readers_wrote_the_same": (lesson.get("steps_study") or {}).get("agree"), "steps": steps})
    for w in windows:
        rows, way, whole = rows_of(w)
        if rows:
            drawn = frames(rows) if whole else None
            no = cannot(drawn) if drawn else None
            doc["the_rows"].append({"lesson": w.get("youtube_id"), "from_second": w.get("start_s"), "to_second": w.get("end_s"), "read_by": 2, "watched": way,
                                    "left_and_right_of_where": "as the readers wrote them; the question did not say whose left",
                                    "whole_pattern": whole, "a_body_cannot_do_it": no, "rows": rows,
                                    "the_frames": {"drawn_by_rule_from_the_rows": True, "measured_from_a_film": False, "frames": drawn} if drawn and not no else None})
    if not (doc["the_count"] or doc["the_steps"] or doc["the_rows"]):
        return None
    steps = [s for block in doc["the_steps"] for s in block["steps"]]
    can = {"how_it_is_counted": bool(doc["the_count"]), "its_steps_by_name_and_count": bool(steps),
           "which_foot_begins_a_step": any(s.get("begins_with") for s in steps), "a_count_by_count_row": any(not b["a_body_cannot_do_it"] for b in doc["the_rows"]),
           "a_whole_pattern_as_frames": any(b["the_frames"] for b in doc["the_rows"]), "how_fast_the_music_runs": bool(doc["the_music"]),
           "which_music_to_play_and_slow": bool(doc["the_tunes"]), "the_hands_the_face_and_the_eyes_count_by_count": False, "joints_measured_from_a_film": False}
    doc["an_agent_can_say"] = can
    missing = doc["not_known_yet"]
    if not doc["the_count"]:
        missing.append("how teachers count this dance aloud")
    elif not doc["the_count"]["held"]:
        missing.append("whether a second teacher counts it the same: one teacher's count is all there is")
    if not steps:
        missing.append("its steps by name and count: no lesson of it was read the same by two readers")
    for s in steps:
        if s.get("the_readers_differ_on_the_foot"):
            missing.append("which foot begins the step \"%s\": the two readers of the film name different feet" % s["name"])
        elif not s.get("begins_with"):
            missing.append("which foot begins the step \"%s\"" % s["name"])
    if not doc["the_rows"]:
        missing.append("what each foot does on each count: no part of a lesson was read count by count by two readers")
    else:
        for b in doc["the_rows"]:
            if b["a_body_cannot_do_it"]:
                missing.append("what each foot does on each count: the two readers of lesson %s wrote the same rows and a body cannot do them (%s); those rows are not to be taught"
                               % (b["lesson"], b["a_body_cannot_do_it"]))
        if not can["a_whole_pattern_as_frames"]:
            missing.append("a whole pattern from its first count to its last that a body can do")
    if not doc["the_music"]:
        missing.append("how fast the music is")
    elif not doc["the_music"]["held"]:
        missing.append("whether a second witness gives the same speed of the music: " + ("a measure says otherwise" if doc["the_music"]["a_measure_says_otherwise"] else "one witness is all there is"))
    if not bar or not bar.get("tied"):
        missing.append("how a count of the dance sits on the beats of its music: which beat is the one" + ("; " + bar["why"] if bar and bar.get("why") else ""))
    elif not bar.get("held"):
        missing.append("whether a count of this dance is one beat of its music: " + ("it was heard so, and one teacher's count is all there is" if bar["the_pulse_is"] == "heard"
                       else "the count is set on the bars of the metre its sources name, and no lesson of it was heard with the music"))
    if doc["the_tunes"]:
        missing.append("which of the tunes joined to this file the dance's own teachers play, and how they sound: a player makes the sound from the notes, and nobody has heard it")
    else:
        missing.append("music that may be played and slowed in a lesson of this dance: none is joined to this file")
    missing.append("what the hands, the head, the face and the eyes do count by count")
    missing.append("the joints of the body as numbers: none measured that two readers agree on")
    return doc


def run(root="."):
    rep, day = Report("inner"), today()
    P = lambda *a: os.path.join(root, *a)
    rows = (jload(P("public", "catalog", "index.json"), {}) or {}).get("dances") or {}
    if isinstance(rows, list):
        rows = {r.get("slug"): r for r in rows if isinstance(r, dict)}
    from . import restriction
    styles = (jload(P("public", "catalog", "dances.app.json"), {}) or {}).get("styles") or {}
    held = {s for s, v in styles.items() if isinstance(v, dict) and v.get(restriction.HELD)}       # the door's own word for a withheld dance, beside the list's state
    taught = {s: r for s, r in rows.items() if isinstance(r, dict) and r.get("state") and r.get("state") not in NOT_TAUGHT and s not in held}
    counted = (jload(P("public", "catalog", "crossref.json"), {}) or {}).get("dances") or {}
    lessons = {}
    for path in sorted(glob.glob(P("pedagogy", "videos", "*.json"))):
        rec = jload(path, None)
        if isinstance(rec, dict) and (rec.get("steps_study") or {}).get("status") == "ok" and rec.get("slug") in taught:
            lessons.setdefault(rec["slug"], []).append(rec)
    windows = {}
    for w in ((jload(P(TRIAL), {}) or {}).get("windows") or []):
        if isinstance(w, dict) and w.get("slug") in taught:
            windows.setdefault(w["slug"], []).append(w)
    from .near import load_docs
    from .tunes import tie as joined_to_tunes
    metres = {s: (joined_to_tunes(d) or {}).get("metres") or [] for s, d in load_docs(root).items() if s in taught}        # the metres a dance's own research names
    # Lessons two readers heard (pipeline/beat.py: by hand, or in the night's round), and for each dance what the hearing has still to do
    from . import beat
    left, aside, every, store, _ = beat.waiting(root)
    heard, hearing = {}, {}
    for vid, h in sorted(store.items()):
        if h.get("tied") and h.get("slug") in taught:
            heard.setdefault(h["slug"], []).append({"lesson": vid, "teacher": h.get("teacher"), "a_count_lasts": h.get("a_count_lasts"), "counts_in_a_phrase": h.get("counts_in_a_phrase")})
    waits = {r["youtube_id"] for r in left}
    for r in every:
        t = hearing.setdefault(r["slug"], {"lessons": 0, "heard": 0, "waiting": 0, "aside": 0})
        t["lessons"] += 1
        t["waiting" if r["youtube_id"] in waits else "aside" if r["youtube_id"] in aside else "heard"] += 1
    os.makedirs(P(FOLDER), exist_ok=True)
    index, made, unheard = {}, set(), []
    orders = (jload(P("public", "catalog", "order.json"), {}) or {}).get("dances") or {}       # 2 January 2027, the gap G8: the order its own teachers teach the steps in (`order`)
    for slug in sorted(taught):
        doc = film_of(slug, taught[slug].get("name") or slug, (counted.get(slug) or {}).get("counted"), lessons.get(slug) or [], windows.get(slug) or [], day,
                      tempo=(counted.get(slug) or {}).get("tempo"), tunes=jload(P("public", "catalog", "tunes", slug + ".json"), None),
                      metres=metres.get(slug), heard=heard.get(slug), hearing=hearing.get(slug) or {"lessons": 0, "heard": 0, "waiting": 0, "aside": 0})
        if not doc:
            continue
        told = orders.get(slug) if isinstance(orders.get(slug), dict) else None
        doc["the_order_of_teaching"] = dict({k: v for k, v in told.items() if k != "name"}, counted_from="the order in which its own teachers teach the steps, by the names "
                                            "they give them; no model, and nobody who dances has confirmed it") if told else None
        doc["an_agent_can_say"]["in_which_order_its_teachers_teach_its_steps"] = bool(told and told.get("says") == "an order two teachers hold")
        doc["an_agent_can_say"]["with_which_step_its_teachers_begin"] = bool(told and told.get("two_teachers_begin_with"))
        before = jload(P(FOLDER, slug + ".json"), None)
        if not isinstance(before, dict) or dict(before, updated=None) != dict(doc, updated=None):
            jsave(P(FOLDER, slug + ".json"), doc)       # a file whose content did not change keeps its day
            rep.inc("files_written")
        made.add(slug)
        steps = [s for b in doc["the_steps"] for s in b["steps"]]
        index[slug] = {"name": doc["name"], "count_held_by_two_teachers": bool(doc["the_count"] and doc["the_count"]["held"]), "steps": len(steps),
                       "steps_with_the_first_foot": sum(1 for s in steps if s.get("begins_with")), "rows": sum(len(b["rows"]) for b in doc["the_rows"]),
                       "whole_patterns_as_frames": sum(1 for b in doc["the_rows"] if b["the_frames"]),
                       "patterns_a_body_cannot_do": sum(1 for b in doc["the_rows"] if b["a_body_cannot_do_it"]),
                       "speed_of_the_music": bool(doc["the_music"]), "tunes_written_as_notes": (doc["the_tunes"] or {}).get("tunes") or 0,
                       "not_known_yet": len(doc["not_known_yet"])}
        rep.inc("dances_with_an_inner_film")
        rep.inc("with_an_order_of_teaching_two_teachers_hold", 1 if doc["an_agent_can_say"]["in_which_order_its_teachers_teach_its_steps"] else 0)
        rep.inc("with_a_first_step_two_teachers_share", 1 if doc["an_agent_can_say"]["with_which_step_its_teachers_begin"] else 0)
        rep.inc("with_a_count", 1 if doc["the_count"] else 0)
        rep.inc("with_a_count_two_teachers_hold", 1 if index[slug]["count_held_by_two_teachers"] else 0)
        rep.inc("with_steps_two_readers_wrote_the_same", 1 if steps else 0)
        rep.inc("steps", len(steps))
        rep.inc("steps_whose_first_foot_two_readers_name_the_same", index[slug]["steps_with_the_first_foot"])
        rep.inc("steps_on_which_the_readers_name_different_feet", sum(1 for s in steps if s.get("the_readers_differ_on_the_foot")))
        rep.inc("with_rows_count_by_count", 1 if doc["the_rows"] else 0)
        rep.inc("rows", index[slug]["rows"])
        rep.inc("with_a_whole_pattern_drawn_as_frames", 1 if index[slug]["whole_patterns_as_frames"] else 0)
        rep.inc("patterns_two_readers_wrote_the_same_that_a_body_cannot_do", index[slug]["patterns_a_body_cannot_do"])
        rep.inc("with_the_speed_of_the_music", 1 if doc["the_music"] else 0)
        rep.inc("with_a_speed_of_the_music_two_witnesses_hold", 1 if doc["the_music"] and doc["the_music"]["held"] else 0)
        rep.inc("with_music_that_may_be_played_and_slowed", 1 if doc["the_tunes"] else 0)
        bar = doc["the_clock"].get("the_count_on_the_bars") or {}
        rep.inc("with_a_count_set_on_the_bars_of_its_metre", 1 if bar.get("tied") else 0)
        rep.inc("of_them_with_a_count_two_teachers_hold", 1 if bar.get("tied") and doc["the_count"] and doc["the_count"]["held"] else 0)
        rep.inc("with_a_count_whose_metre_no_source_names", 1 if bar and not bar.get("tied") and not bar.get("the_metre_its_sources_name") else 0)
        rep.inc("with_a_count_that_does_not_sit_on_its_metre", 1 if bar and not bar.get("tied") and "does not sit" in str(bar.get("why")) else 0)
        rep.inc("with_a_count_tied_to_a_beat_of_the_music", 1 if bar.get("held") else 0)
        # the gap G1 is closed by these three: of the dances whose count two teachers hold and is set on its bars, each is tied with the pulse heard,
        # or waits for a lesson to be heard, or is named as a dance no lesson of which lets the pulse be heard
        if bar.get("tied") and doc["the_count"] and doc["the_count"]["held"] and not bar.get("held"):
            waits = bool((bar.get("the_hearing") or {}).get("a_lesson_waits_to_be_heard"))
            rep.inc("of_them_waiting_for_a_lesson_to_be_heard" if waits else "of_them_in_which_no_lesson_lets_the_pulse_be_heard")
            if not waits:
                unheard.append(slug)
    for path in glob.glob(P(FOLDER, "*.json")):         # a dance that left the list, or whose teaching is now withheld, keeps no file
        if os.path.basename(path)[:-5] not in made:
            os.remove(path)
            rep.inc("files_of_dances_that_left_removed")
    for k in ("of_them_waiting_for_a_lesson_to_be_heard", "of_them_in_which_no_lesson_lets_the_pulse_be_heard"):        # written when they are nothing too: the gap G1 is closed on the first
        rep.inc(k, 0)
    counts = dict(rep.counters) if isinstance(getattr(rep, "counters", None), dict) else {}
    jsave(P(INDEX), {"contract": CONTRACT, "updated": day, "what_this_is": WHAT, "file": "inner/{slug}.json",
                     "counts": {k: v for k, v in counts.items() if not k.startswith("files_")}, "with_joints_measured_from_a_film": 0, "dances": index})
    rep.note("inner films: %d dances; a count two teachers hold for %d; steps two readers wrote the same for %d; rows count by count for %d; a whole pattern drawn for %d; tunes written as notes for %d; a count set on the bars of the metre its sources name for %d (two teachers hold the count of %d), and tied with the pulse heard for %d; joints for 0"
             % (len(index), counts.get("with_a_count_two_teachers_hold", 0), counts.get("with_steps_two_readers_wrote_the_same", 0),
                counts.get("with_rows_count_by_count", 0), counts.get("with_a_whole_pattern_drawn_as_frames", 0), counts.get("with_music_that_may_be_played_and_slowed", 0),
                counts.get("with_a_count_set_on_the_bars_of_its_metre", 0), counts.get("of_them_with_a_count_two_teachers_hold", 0), counts.get("with_a_count_tied_to_a_beat_of_the_music", 0)))
    rep.note("of the %d dances whose count two teachers hold and is set on its bars: tied with the pulse heard %d, waiting for a lesson to be heard %d, and no lesson lets the pulse be heard for %d%s"
             % (counts.get("of_them_with_a_count_two_teachers_hold", 0), counts.get("with_a_count_tied_to_a_beat_of_the_music", 0), rep.counters.get("of_them_waiting_for_a_lesson_to_be_heard", 0),
                len(unheard), (": " + ", ".join(unheard[:40])) if unheard else ""))
    return rep.finish()
