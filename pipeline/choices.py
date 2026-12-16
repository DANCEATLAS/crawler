"""The choices a mentor can put before a person, and what it can show for each (16 December 2026).

The owner, 16 December 2026: BDF comes to know its client by choices that are shown, "like a multiple-choice
questionnaire": "which part of the world interests you", "which kind of movement: from the hip", "which music: of love,
of heroism"; "a very short demonstration and a very short question", the profile built all the time; "change direction"
opens it anew; and the person need not dance: "sit, watch".

The library held the pieces in three places and nothing put them side by side: the parts of the world and their places
(index.json), the needs a person may bring with the dances that answer each (person.json), and for each dance on the
starting line the moments of its lessons and the recordings named for it (b/<dance>.json). This stage does that by rule,
with no model: for every choice, the ready dances that answer it, and what of each can be put before a person today.

It decides nothing. Which choice is shown first and which next is not known; how a reaction is read is not known; both
are subjects of study (teaching.PERSON_SCIENCE) and the file names them with whether one was read. And it says what a
demonstration is today: a moment of a teacher's lesson opened on the film's own platform, and the name of a recording.
The mentor has no body and no voice of its own, and nobody looked at a moment for whether it shows the thing chosen:
under "the hips lead" stands a moment of a lesson of a dance in which the hips lead.
"""
import glob
import os
from collections import Counter, OrderedDict, defaultdict

from .near import save_if_changed

CONTRACT = "da_choices_v1"
SHOWN = 3                             # dances written out under one choice; the counts are of all
SHOWN_IN_A_PLACE = 1
LISTED = 40                           # ready dances named under one choice
MAY_BE_TAUGHT = ("building", "active_ready")
# which moment of a lesson stands for a short demonstration: the dance danced, before a step taken apart
MOMENTS = ("demo", "slow", "basic", "count", "breakdown", "practice")
SAID = ("16 December 2026: BDF comes to know its client by choices that are shown, 'like a multiple-choice questionnaire': which part of the world, which kind of movement ('from the hip'), "
        "which music ('of love', 'of heroism'); 'a very short demonstration and a very short question', the profile built all the time; 'change direction' opens the experience anew; "
        "the person does not have to dance: 'sit, watch'.")
# his own three examples, and where this file answers each: (his words, axis, choices)
HIS_EXAMPLES = (("which region of the world interests you", "the_world", ()),
                ("which kind of movement: movement from the hip", "body", ("hips",)),
                ("music of love", "mood", ("sensual_and_romantic",)),
                ("music of heroism", "mood", ("powerful",)))
# what this file does not know, and the subjects of study each waits for (teaching.PERSON_SCIENCE)
NOT_KNOWN = (
    ("which_choice_is_shown_first_and_which_next", "Nothing says which choice to show a stranger first, nor which next. The order of this file is the order of the library's own lists and means nothing.",
     ("finding_what_a_person_likes_by_showing",)),
    ("how_a_reaction_is_read", "Nothing reads a person: a choice that is said or pressed is all a mentor gets from this file. What a face, a voice and a body show, how surely, and what a product may read, is being studied.",
     ("signs_of_interest_in_a_person", "the_smallest_reactions", "reading_a_feeling_from_a_face", "reading_a_feeling_from_a_voice")),
    ("how_short_a_demonstration_may_be", "Nothing says how many seconds of a dance let a person know whether it speaks to them. A moment here is as long as the lesson's own part: see 'seconds'.",
     ("finding_what_a_person_likes_by_showing",)),
    ("whether_a_moment_shows_the_thing_chosen", "Under 'the hips lead' stands a moment of a lesson of a dance in which the hips lead. Nobody looked at that moment for whether the hips are what it shows. The same holds under every need.", ()),
    ("what_the_music_is_of", "The mood of a dance's music is read by rule from the dance's research: one witness. No recording was listened to for its mood. 'Music of love' and 'music of heroism' are answered here by the needs "
                             "sensual_and_romantic and powerful; his words may mean more than that.", ()),
    ("where_a_dance_is_from", "The country of a dance is said by its research alone: one witness.", ()),
    ("a_person_who_only_sits_and_watches", "A film opens on its own platform and a recording opens as a search on a music service: what a mentor can put before a person who only watches is a list of addresses.", ()),
)


def moment_of(bundle):
    """The moment of a lesson that can stand for a short demonstration of the dance -> (the moment, whether it is the dance danced)."""
    shown = [x for x in (bundle.get("show") or []) if isinstance(x, dict) and x.get("youtube_id") and isinstance(x.get("start"), (int, float)) and not isinstance(x.get("start"), bool)]
    for what in MOMENTS:
        for x in shown:
            if x.get("what") == what:
                return x, what == "demo"
    return (shown[0], False) if shown else (None, False)


def card(slug, entry, bundle, pictures):
    """What of one ready dance can be put before a person. pictures: True, False, or None when nobody counted them."""
    it, demo = moment_of(bundle)
    song = next((h for h in (bundle.get("hear") or []) if isinstance(h, dict) and h.get("title")), None)
    out = OrderedDict((("dance", slug), ("name", entry.get("name") or bundle.get("name") or slug), ("country", entry.get("country") or None), ("moment", None), ("song", None)))
    if it:
        start, end = int(it["start"]), it.get("end")
        m = OrderedDict((("what", it.get("what")), ("the_dance_danced", demo), ("url", "https://www.youtube.com/watch?v=%s&t=%ds" % (it["youtube_id"], start)), ("youtube_id", it["youtube_id"]), ("start", start)))
        if isinstance(end, (int, float)) and not isinstance(end, bool) and end > start:
            m["end"], m["seconds"] = int(end), int(end) - start
        if it.get("note"):
            m["the_lesson_study_says"] = " ".join(str(it["note"]).split())[:200]
        out["moment"] = m
    if song:
        out["song"] = OrderedDict((("title", song.get("title")), ("artist", song.get("artist") or None)))
    if pictures is not None:
        out["three_pictures"] = bool(pictures)
    return out


def facts(ready, dances, lacks):
    """For each dance on the starting line: what there is to show. lacks: experience.json's own list of what each ready dance lacks, or None when it is not written."""
    out = {}
    for slug, b in ready.items():
        it, demo = moment_of(b)
        lack = None if lacks is None else (lacks.get(slug) or [])
        pictures = None if lack is None else "three_pictures" not in lack
        out[slug] = {"moment": bool(it), "demo": bool(demo), "song": any(isinstance(h, dict) and h.get("title") for h in b.get("hear") or []), "pictures": pictures,
                     "lacks": len(lack or []), "card": card(slug, dances.get(slug) or {}, b, pictures)}
    return out


def option(key, says, slugs, F, held=None, shown=SHOWN, may_be_taught=None):
    """One choice. slugs: the dances under it; only those on the starting line are counted. held: those two kinds of witness stand behind (a need)."""
    slugs = sorted({s for s in slugs if s in F})
    order = sorted(slugs, key=lambda s: (0 if held is None or s in held else 1, 0 if F[s]["demo"] else 1, 0 if F[s]["moment"] else 1, 0 if F[s]["song"] else 1, 0 if F[s]["pictures"] else 1, F[s]["lacks"], s))
    o = OrderedDict((("choice", key), ("says", says)))
    if may_be_taught is not None:
        o["dances_that_may_be_taught"] = may_be_taught
    o["ready_dances"] = len(slugs)
    if held is not None:
        o["of_them_held_by_two_kinds_of_witness"] = sum(1 for s in slugs if s in held)
    o["with_a_moment_of_a_lesson"] = sum(1 for s in slugs if F[s]["moment"])
    o["with_the_dance_danced"] = sum(1 for s in slugs if F[s]["demo"])
    o["with_a_song_named"] = sum(1 for s in slugs if F[s]["song"])
    if all(F[s]["pictures"] is not None for s in slugs):
        o["with_three_pictures"] = sum(1 for s in slugs if F[s]["pictures"])
    o["to_show"] = [F[s]["card"] for s in order if F[s]["moment"]][:shown]
    o["dances"] = order[:LISTED]
    return o


def the_world(index, F):
    """The parts of the world, and under each its places that have a dance on the starting line. A dance stands where its research says it is from."""
    places, dances = index.get("places") or {}, index.get("dances") or {}
    in_region, in_place, taught_region, taught_place, name = defaultdict(list), defaultdict(list), Counter(), Counter(), {}
    nowhere = []
    for slug, e in sorted(dances.items()):
        code = e.get("country_code")
        region = (places.get(code) or {}).get("region")
        if not region:
            if slug in F:
                nowhere.append(slug)
            continue
        name.setdefault(code, e.get("country") or code)
        if e.get("state") in MAY_BE_TAUGHT:
            taught_region[region] += 1
            taught_place[code] += 1
        if slug in F:
            in_region[region].append(slug)
            in_place[code].append(slug)
    options = []
    for region in index.get("regions") or []:
        o = option(region, region, in_region[region], F, may_be_taught=taught_region[region])
        theirs = sorted((c for c in places if (places[c] or {}).get("region") == region), key=lambda c: (-len(in_place[c]), name.get(c) or c))
        o["places"] = len(theirs)
        o["places_with_a_ready_dance"] = sum(1 for c in theirs if in_place[c])
        o["then"] = [option(c, name.get(c) or c, in_place[c], F, shown=SHOWN_IN_A_PLACE, may_be_taught=taught_place[c]) for c in theirs if in_place[c]]
        o["places_with_none_ready"] = [name.get(c) or c for c in theirs if not in_place[c]]
        options.append(o)
    return options, nowhere


def the_families(index, F):
    dances = index.get("dances") or {}
    by, taught = defaultdict(list), Counter()
    for slug, e in dances.items():
        if e.get("family"):
            by[e["family"]].append(slug)
            taught[e["family"]] += 1 if e.get("state") in MAY_BE_TAUGHT else 0
    return [option(key, (f or {}).get("name") or key, by[key], F, may_be_taught=taught[key]) for key, f in (index.get("families") or {}).items()]


def the_needs(person, F):
    """One axis for each group of needs (who is dancing, what the body does, what mood...). A need nothing answers is written with what would answer it."""
    needs, by_need, nothing = person.get("needs") or {}, person.get("by_need") or {}, person.get("nothing_answers") or {}
    axes = []
    for g in person.get("groups") or []:
        options = []
        for need in g.get("needs") or []:
            if need in needs:
                got = by_need.get(need) or {}
                held = {x.get("dance") for x in got.get("held") or [] if isinstance(x, dict)}
                one = {x for x in got.get("one witness") or [] if isinstance(x, str)}
                o = option(need, needs[need].get("says") or need, held | one, F, held=held, may_be_taught=len(held | one))
                if not needs[need].get("a_second_witness_is_possible"):
                    o["a_second_witness"] = "none can exist yet"
                options.append(o)
            elif need in nothing:
                options.append(OrderedDict((("choice", need), ("says", nothing[need].get("a_person_asks")), ("nothing_answers_it", True), ("what_would_answer_it", nothing[need].get("what_would_answer_it")),
                                            ("ready_dances", 0), ("to_show", []), ("dances", []))))
        axes.append(OrderedDict((("axis", g.get("key")), ("asks", g.get("name")), ("read_from", "person.json: each need with the dances that answer it, by witness"), ("options", options))))
    return axes


def build(index, person, bundles, experience, studied=None):
    """index.json, person.json, {slug: the small file of a ready dance}, experience.json (or None), {subject of study: findings kept} -> choices.json."""
    lines = {l.get("id"): l for l in (experience or {}).get("lines") or [] if isinstance(l, dict)}
    F = facts(bundles, index.get("dances") or {}, (experience or {}).get("dances") if experience else None)
    world, nowhere = the_world(index, F)
    axes = [OrderedDict((("axis", "the_world"), ("asks", "Which part of the world"), ("read_from", "index.json: the country the research of each dance gives, one witness"), ("options", world))),
            OrderedDict((("axis", "the_family"), ("asks", "Which family of dances"), ("read_from", "index.json: the family its research gives each dance, one witness"), ("options", the_families(index, F))))]
    axes += the_needs(person, F)
    flat = [o for a in axes for o in a["options"]]
    n = len(F)
    line = lambda lid: ("not made" if (lines.get(lid) or {}).get("state") == "not made yet" else (lines.get(lid) or {}).get("have")) if lid in lines else "not counted"
    today = OrderedDict((
        ("says", "A moment of a teacher's lesson, opened at its second on the film's own platform; the name of a recording, which opens as a search on a music service; pictures the library may show. "
                 "The mentor has no body that moves and no voice that sings: nothing here is the mentor's own."),
        ("ready_dances", n), ("with_a_moment_of_a_lesson", sum(1 for f in F.values() if f["moment"])), ("of_them_the_dance_danced", sum(1 for f in F.values() if f["demo"])),
        ("with_a_song_named", sum(1 for f in F.values() if f["song"])),
        ("with_three_pictures", sum(1 for f in F.values() if f["pictures"]) if experience else "not counted"),
        ("a_recording_the_mentor_may_play_itself", line("may_play_it_itself")), ("a_figure_that_dances_the_step", line("motion_a_figure_can_dance")),
        ("dress_and_place_that_change_with_the_dance", line("dress_and_place_as_data")), ("music_of_our_own", line("a_song_of_our_own")),
        ("moments_looked_at_for_whether_they_show_the_thing_chosen", 0)))
    studied = studied or {}
    not_known = [OrderedDict((("what", key), ("says", says), ("studied_under", [OrderedDict((("subject", s), ("findings_kept", int(studied.get(s) or 0)))) for s in subjects]))) for key, says, subjects in NOT_KNOWN]
    by_axis = {a["axis"]: {o["choice"]: o for o in a["options"]} for a in axes}
    his = []
    for words, axis, keys in HIS_EXAMPLES:
        opts = [by_axis.get(axis, {}).get(k) for k in keys] if keys else list(by_axis.get(axis, {}).values())
        opts = [o for o in opts if o]
        his.append(OrderedDict((("his_words", words), ("axis", axis), ("choices", [o["choice"] for o in opts]), ("ready_dances", sum(o["ready_dances"] for o in opts)),
                                ("with_the_dance_danced", sum(o.get("with_the_dance_danced", 0) for o in opts)), ("with_a_song_named", sum(o.get("with_a_song_named", 0) for o in opts)))))
    counts = OrderedDict((
        ("axes", len(axes)), ("choices", len(flat)), ("choices_nothing_answers", sum(1 for o in flat if o.get("nothing_answers_it"))),
        ("choices_with_a_ready_dance", sum(1 for o in flat if o["ready_dances"])), ("choices_with_a_moment_to_show", sum(1 for o in flat if o["to_show"])),
        ("choices_with_the_dance_danced", sum(1 for o in flat if o.get("with_the_dance_danced"))), ("choices_with_a_song_named", sum(1 for o in flat if o.get("with_a_song_named"))),
        ("choices_with_nothing_to_show", sum(1 for o in flat if not o["to_show"])),
        ("places", sum(o.get("places", 0) for o in world)), ("places_with_a_ready_dance", sum(o.get("places_with_a_ready_dance", 0) for o in world)),
        ("ready_dances", n), ("ready_dances_with_no_place", len(nowhere)),
        ("subjects_of_study_it_waits_for", len({s for _, _, subjects in NOT_KNOWN for s in subjects})), ("of_them_read", sum(1 for s in {s for _, _, subjects in NOT_KNOWN for s in subjects} if studied.get(s)))))
    return OrderedDict((
        ("contract", CONTRACT),
        ("what_this_is", "The choices a mentor can put before a person in order to learn what fits them, and for each choice the dances on the starting line that answer it and what of each can be shown today: "
                         "a moment of a teacher's lesson to the second, the name of a recording, pictures. Made by rule every night from index.json, person.json, experience.json and the small file of each ready dance; no model. "
                         "It decides nothing: see not_known."),
        ("the_owner_said", SAID),
        ("how_to_read", "axes: one question each. options: the choices under it. Every count is of the dances on the starting line (ready_dances) unless its name says otherwise. to_show: up to three dances with a moment of a lesson; "
                        "a dance two kinds of witness stand behind comes first, then one whose moment is the dance danced. dances: the ready dances under the choice, in the same order. A part of the world has its places under 'then'."),
        ("what_a_demonstration_is_today", today),
        ("not_known", not_known),
        ("his_own_examples", his),
        ("no_place", OrderedDict((("says", "ready dances whose research names no single country: they stand under no part of the world"), ("dances", nowhere)))),
        ("counts", counts),
        ("axes", axes)))


def run(root="."):
    from .common import Report, jload, today
    rep, day = Report("choices"), today()
    cat = os.path.join(root, "public", "catalog")
    index = jload(os.path.join(cat, "index.json"), None)
    if not isinstance(index, dict) or not index.get("dances"):
        rep.note("the index of the library is not written yet: no choice to gather")
        return rep.finish()
    bundles = {}
    for f in sorted(glob.glob(os.path.join(cat, "b", "*.json"))):
        b = jload(f, None)
        if isinstance(b, dict) and b.get("slug"):
            bundles[b["slug"]] = b
    from . import teaching
    studied = {}
    for key in {s for _, _, subjects in NOT_KNOWN for s in subjects}:
        note = jload(os.path.join(root, teaching.SCIENCE_DIR, "%s.json" % key), None)
        if isinstance(note, dict):
            studied[key] = len(note.get("findings") or [])
    experience = jload(os.path.join(cat, "experience.json"), None)
    out = build(index, jload(os.path.join(cat, "person.json"), {}) or {}, bundles, experience if isinstance(experience, dict) else None, studied)
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(cat, "choices.json"), out, day) else 0)
    c, t = out["counts"], out["what_a_demonstration_is_today"]
    for k, v in c.items():
        rep.inc(k, v)
    rep.inc("ready_with_a_moment_of_a_lesson", t["with_a_moment_of_a_lesson"])
    rep.inc("ready_with_the_dance_danced", t["of_them_the_dance_danced"])
    rep.note("the choices: of %d a mentor can put before a person, %d have a ready dance, %d a moment of a lesson to show, %d the dance danced, %d a song named; %d have nothing to show; "
             "%d of %d places have a ready dance; of %d ready dances %d hold a moment and %d the dance danced; no moment was looked at for whether it shows the thing chosen; of %d subjects of study it waits for, %d read" % (
                 c["choices"], c["choices_with_a_ready_dance"], c["choices_with_a_moment_to_show"], c["choices_with_the_dance_danced"], c["choices_with_a_song_named"], c["choices_with_nothing_to_show"],
                 c["places_with_a_ready_dance"], c["places"], c["ready_dances"], t["with_a_moment_of_a_lesson"], t["of_them_the_dance_danced"], c["subjects_of_study_it_waits_for"], c["of_them_read"]))
    return rep.finish()
