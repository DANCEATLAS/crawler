"""The door: one documented way into the library, for the website and for any agent. Offline, no model calls.

The owner's direction (21 November 2026): the product will be an agent that holds a full conversation and draws on
the whole library and on the education of how to teach. Until that technology arrives the knowledge is kept ready,
so that every profile can be activated overnight. Ready means readable through one door:

  public/catalog/manifest.json   da_manifest_v1   where to start: every file, its contract, the standing rules
  public/catalog/index.json      da_index_v1      every dance in a few fields, with the address and fingerprint of its file
  public/catalog/d/<slug>.json   da_dance_v1      everything about one dance
  public/catalog/machine.json    da_machine_v1    how the machine is doing: nights, pace, what holds pages back

A dance file changes only when the dance does. It carries no clock, so an unchanged dance costs no commit, and an
agent that kept yesterday's fingerprints fetches only what moved. Sacred or restricted dances carry their story and
no teaching material: what must not be taught is not in the door.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
from collections import Counter
from .common import norm, now_iso
from .purpose import PURPOSE
from .readiness import LABEL, STANDARD, _by_slug, _given, _load
from . import closed, restriction
from .taxonomy import COUNTRIES_N, FAMILIES, ISO_TO_REGION, REGIONS

BASE = "https://raw.githubusercontent.com/DANCEATLAS/crawler/main/public/catalog/"
LIGHT = ("slug", "name", "aliases", "tagline", "country", "country_code", "flag_emoji", "region", "family", "era", "hero_video_youtube_id",
         "tier", "publish_gate", "research_gate", "unesco", "lat", "lng", "tradition_status")
WITHHELD = ("teaching", "movement_profile", "adaptations")          # never in the door for a sacred or restricted dance
COMPOSED = {"lesson_ladder", "instructor_persona", "adaptations"}    # what a writer composed from nothing: in the door for no dance (26 December 2026, J62)
WITHHELD_STATES = ("story_ready_teaching_withheld", "teaching_withheld")
EMPTY = (None, "", [], {})
TEACHES = re.compile(r"\b(tutorial|lessons?|how to|learn(?:ing)?|step by step|basic steps?|beginners?|class(?:es)?|master ?class|workshop|teach(?:ing|es)?"
                     r"|instruction(?:al)?|aprende|paso a paso|clases?|c[oó]mo bailar|pasos b[aá]sicos|cours|apprendre|lernen|урок)\b", re.I)   # a video title that offers to teach
RENAMED = {"how_is_danced": "how_it_is_danced"}                    # a key the writing model misspelt
NOTE = "Gathered and written by a machine from public sources and checked against them. Not reviewed by a person, not rights-cleared, not tested on learners. The rules are in manifest.json."
RULES = [
    "Everything here was gathered and written by a machine from public sources and checked against them: quotes, links, timestamps. It has not been reviewed by a person, cleared for rights or tested on learners. Say so when you use it.",
    "A dance with teaching_withheld is sacred or restricted, or is held back until that has been read: the field says which (its own mark, an entry of the same dance that is withheld, a filing under ritual and sacred or a keyword mark that has not been read as open yet). Tell its story with care. Never teach it, and never rebuild its steps from other sources. One dance has one ruling: when one entry of it is withheld, all are. A dance the catalogue filed under ritual and sacred whose profile two readers read as danced in public and unrestricted carries read_open and is taught; its family is not shown, because a dance that is taught is not called sacred here.",
    "An entry with same_as repeats a dance the list already holds under another entry: read the entry it names, and count the dance once (index.json, counted_once).",
    "Never invent steps, counts, origins, credits or rankings. What is missing is missing: readiness.missing names it.",
    "What a machine saw in a video is a candidate, not a verified fact (verification: model_candidate). A performance never supplies counts.",
    "Teach from bdf_teaching_system.json: dna is the default behaviour, adjustments and mentor.feelings answer a difficulty or a feeling, learner_model is what to keep in mind about one person. It is evidence, not a verdict. mentor_brief.json holds the same in a few thousand words, sized to sit beside one dance in a conversation.",
    "Atlas (traditions) and Viral (challenges and dance culture) are separate collections.",
    "Videos, pictures and music are linked, never copied. A link is not a licence to reuse.",
    "The state active_ready means the machine has gathered everything a teaching service needs for that dance, a lesson it watched among it. Activation still needs human review, music rights and platform tests (ACTIVE_PROFILE_STANDARD.md).",
    "No file here carries a sentence a learner wrote, a telephone number or an address from a film's title, or a score made of likes and views. Where a profile's own sources do not describe the footwork, no list of steps is shown for it (teaching.steps_not_shown).",
]
FILES = (("manifest.json", "da_manifest_v1", "where to start: every file, its contract and the standing rules"),
         ("index.json", "da_index_v1", "every dance in a few fields, with the address and fingerprint of its own file"),
         ("bdf_teaching_system.json", "da_bdf_teaching_v1", "how to teach anyone to dance: the teaching DNA, how to adjust, the mentor, what to remember about a learner, with the evidence"),
         ("active_ready.json", "da_active_ready_v1", "the starting line: which dances have everything a teaching service needs"),
         ("machine.json", "da_machine_v1", "how the machine is doing: the last nights, the pace, what holds pages back"),
         ("site.json", "da_site_v1", "the words of the website's newer screens"),
         ("viral.json", "da_viral_v1", "the viral dance challenges: who made each, when, the song and the sources; in order of date, not a ranking"),
         ("research.json", "da_research_v1", "the mentor's reading list: every research topic and where it stands, what was found with its checked quotes, the papers of the open search"),
         ("mentor_brief.json", "da_mentor_brief_v1", "the mentor in a few thousand words, sized for an agent's context: the default behaviour, the six moments, what to do when it is hard"),
         ("bundles.json", "da_bundles_v1", "the dances that have a small file for a mentor to read first, at b/<slug>.json: how to open, the basic step, what goes wrong, moments to show, what to hear, where to go next; and under `grades`, subject by subject, what stands behind what the file states (two kinds of source say the same specific thing, two agree in general words only, a second kind says otherwise, one kind speaks)"),
         ("experience.json", "da_experience_v1", "the scene the library exists for, line by line, and how many ready dances hold the data each line needs; the holes, counted"),
         ("moves.json", "da_moves_v1", "the words of movement that teachers of at least five dances share, and for each: steps across dances with their counts, what teachers say, what goes wrong, the pictures they use; a way in by word, made by rule from the studied lessons"),
         ("crossref.json", "da_crossref_v1", "statements compared across witnesses that do not depend on each other, by rule: how teachers of different channels count a dance aloud, how fast its music is by its research and by measured recordings, and what its profile states in words with the sources of another kind that state the same; each with who holds it and who says otherwise"),
         ("dossier.json", "da_dossier_v1", "the dossier, counted: for every published dance, which kinds of source say something about each of thirteen subjects (words, a lesson, a film, a measure, a catalogue of music), and on which subjects anything in the machine compares them; a subject two kinds speak of is not a subject they agree on; a film whose reader had been told what the profile says is written down and is no second kind"),
         ("places.json", "da_places_v1", "the map of every place where knowledge about dances lives, in fifteen kinds (encyclopedias, registers of heritage, scholarship, books, newspapers, museums and archives, films, lessons, people who talk about a dance, steps written down, music, movement as numbers, peoples and places, people, other minds): for each place whether the night reads it, what it takes from it, and when it is closed, why and whose step would open it; the road from crumbs to the agent in four links, counted; kept by hand and mostly not checked, and it says so"),
         ("music_cards.json", "da_music_cards_v1", "the index of the music cards (m/<slug>.json, da_music_card_v1): what a maker of teaching music must know about each style, point by point with its witnesses, and for each point how many dances hold it by two witnesses, by one, or not at all"),
         ("music_orders.json", "da_music_orders_v1", "orders for teaching music: for each dance what would be handed to a maker of music on the day the owner says go, holding only facts authenticated by two witnesses that do not depend on each other; the queue of ready orders with their levels (slow, faster, full); the meter (how many are ready, which one witness would open more); the gate a made piece must pass by a measure that is not its maker's; and what the go moment still needs. Nothing is made and nothing is spent"),
         ("person.json", "da_person_v1", "the person: the needs someone may bring to the mentor (who is dancing, with whom, how much room, what the body does, how far along, what for, what mood, what kind of dance), and for each need the dances that answer it with their witnesses (held by two kinds of witness, or by one); the needs nothing answers, with what would answer each; the reverse index need -> dances"),
         ("redteam.json", "da_redteam_v1", "the red team: each night one chair before one part of the vision, asked by two free models what nobody has named; the candidates waiting for a judgement (never believed unjudged), and the team's own scoreboard by chair and by model"),
         ("checklist.json", "da_checklist_v1", "the checklist: every element BDF and Dance Atlas depend on, as one tree of lines with their state; the product as the owner defined it and what each of its four parts rests on; the conditions of the launch gate; the ties between lines (those that hold with what made them hold, those that do not fit, the open ones); the questions nobody has answered; the forecasts; what exists and has no line; an AI asked for a status reads this first, all of it"),
         ("watch.json", "da_watch_v1", "the watch: one question a night about the world outside the library (glasses, assistants, makers of motion and of music, children and the law, rights in a dance, funders, the market, why people stay), asked of a free model that searches the web; each reading is one model's reading with the addresses it found it at, read by no session: a lead, never a fact"),
         ("returns.json", "da_returns_v1", "what each automation gave back for what it spent, by rule from the machine's own records every night: one sentence a stage and a mark on the stages that ran without error and gave little (the writer's new candidates that were not dances, lessons found and not watched, dances asked for a film with the same search, recordings gathered and read by nothing); the mark says where to look and is not a measure of quality"),
         ("fit.json", "da_fit_v1", "how to speak with each person: what the mentor's research holds, cut by who the learner is (the owner, 15 December 2026): four axes (where the person is, what they wish, what they need, what they can do), twenty-two kinds of person; for each, the lessons made for them and what was read in those lessons (what the teacher does because of who they are, each statement confirmed by a second model; how the lesson goes, the first words, what is offered when a thing is hard, what their learners write), what learners, teachers, studies and people of the craft say wherever their own words name the kind, and how many dances answer them. It says what it does not do"),
         ("choices.json", "da_choices_v1", "the choices a mentor can put before a person in order to learn what fits them (the owner, 16 December 2026: 'a very short demonstration and a very short question'): eleven axes (the part of the world with its places, the family of dances, and each group of needs: who is dancing, with whom, how much room, what the body does, how far along, what for, what mood, what kind, where care comes first); for each choice the dances on the starting line that answer it, counted, and up to three written out with what can be shown today: a moment of a teacher's lesson to the second, the name of a recording, whether three pictures may be shown. It decides nothing: not_known says what is not known (which choice is shown first, how a reaction is read, whether a moment shows the thing chosen) and which subjects of study each waits for"),
         ("craft.json", "da_craft_v1", "the craft of teaching movement: what movement directors and movement coaches say about how movement is taught, read from their talks (the owner, 30 November and 14 December 2026): each move is what one talk says at the minute given, in a reader's own words, confirmed against the video by a second model; by kind (an image or a cue, where a movement starts, what is exact and what is free, what makes it mechanical, the reason, the order of work); the people of the craft; what nothing reads. Nothing in it is joined across talks into a rule"),
         ("near.json", "da_near_v1", "for every researched dance: the dances near it with the reasons, a first measure of how easy it is to begin, and what the library still lacks"),
         ("retired.json", "", "entries that were removed or merged, and where they went"),
         ("episodes.json", "dw_episodes_v1", "draft scripts per dance (a presentation asset, not proof of readiness)"),
         ("dances.app.json", "dw_app_v1", "the older single file the website loaded before the index; kept for compatibility"),
         ("profiles_v2.json", "dw_profiles_v2", "the older single file of deep profiles; the same content is in d/<slug>.json"))
SECTIONS = {"card": "identity and the short story: names, places, era, family, hero video, pictures, sources",
            "profile": "the deep profile of a published dance: story sections, music, movement, connections, footage, checked claims",
            "readiness": "the dance against the starting line: how many of the items it has and which are missing",
            "lessons": "lessons the machine studied: parts with their time, steps with counts, cues, common mistakes, what works",
            "performances": "what the machine saw in the dance's own performance video",
            "episodes": "the state of the draft scripts and where they are",
            "teaching_withheld": "present on a sacred or restricted dance: why nothing is taught",
            "same_as": "present when this entry is a second entry of a dance the atlas already holds: the entry to read instead"}
PREFIXES = ("the ", "republic of ", "kingdom of ", "state of ", "federal republic of ", "people s republic of ")
ONE_COUNTRY_WITH_AND = {norm(x) for x in ("Antigua and Barbuda", "Bosnia and Herzegovina", "Saint Kitts and Nevis", "Saint Vincent and the Grenadines",
                                          "Sao Tome and Principe", "Trinidad and Tobago")}


def places(text, first=None):
    """Every country a free-text origin names, in order, as ISO codes: 'France and Italy' is two places, not a third country."""
    out = [first] if first else []

    def find(piece):
        n = norm(piece)
        hit = COUNTRIES_N.get(n) if n else None
        if n and not hit:
            hit = next((COUNTRIES_N[n[len(p):]] for p in PREFIXES if n.startswith(p) and n[len(p):] in COUNTRIES_N), None)
        return hit[0] if hit else None

    for chunk in re.split(r",|/|;|\(|\)|:|–|—|→", str(text or "")):
        chunk = chunk.replace("&", " and ")
        pieces = [chunk] if norm(chunk) in ONE_COUNTRY_WITH_AND else re.split(r"\band\b", chunk)
        for piece in pieces:
            code = find(piece)
            if code and code not in out:
                out.append(code)
    return out


def _sacred(style, ready):
    """Is teaching withheld? The readiness measure decides for a dance the writer has researched and the gates passed:
    it read the sources, and a bare keyword such as "ceremony" is ritual context, not a restriction (LEDGER rule 3).
    Until then the catalogue's broader flags decide, on the careful side."""
    # 22 December 2026: one function for every published file (pipeline/restriction.py). It adds what this one lacked:
    # an entry the catalogue holds back is withheld whatever the measure says of it.
    return restriction.withheld(style, (ready or {}).get("state"))


def _full(d):
    return {k: v for k, v in d.items() if v not in EMPTY}


def _tidy(obj):
    """Keys as the contract names them: no stray spaces, a known misspelling put right. A correctly named key wins."""
    if isinstance(obj, list):
        return [_tidy(x) for x in obj]
    if not isinstance(obj, dict):
        return obj
    out = {}
    for k, v in obj.items():
        key = RENAMED.get(k.strip(), k.strip())
        if key == k or out.get(key) in EMPTY:
            out[key] = _tidy(v)
    return out


def _secs(t):
    """'1:13' -> 73; None when the mark is not a time."""
    try:
        parts = [int(p) for p in str(t).strip().split(":")]
    except ValueError:
        return None
    return sum(p * 60 ** i for i, p in enumerate(reversed(parts)))


def _said(rows):
    return [r for r in rows or [] if _given(r)]


def steps_read(rec):
    """How the lesson's steps were read, when the steps question was asked of it and its two readings agreed."""
    st = rec.get("steps_study") or {}
    if st.get("status") != "ok":
        return None
    w = st.get("window") or {}
    return _full({"readings": len(st.get("readings") or []), "by": [r.get("model") for r in st.get("readings") or [] if r.get("model")],
                  "counts_alike": st.get("likeness"), "from_s": w.get("start_s"), "to_s": w.get("end_s"), "asked_on": str(st.get("asked_at") or "")[:10],
                  "checked_by_a_person": bool(st.get("human_verified"))})


def lesson(rec):
    """One studied lesson, as the door shows it: what the teacher does, described. The teacher's own words stay out."""
    e, w = rec.get("extraction") or {}, rec.get("observation_window") or {}
    steps = []
    for s in e.get("steps_taught") or []:
        if isinstance(s, dict) and s.get("name"):
            # "t" and "seconds": where in the video the teacher shows the step (the steps question, pipeline/pedagogy.py)
            steps.append(_full({"name": s.get("name"), "counts": s.get("counts") if _given(s.get("counts")) else None, "description": s.get("description"),
                                "t": s.get("t"), "seconds": _secs(s.get("t")) if s.get("t") else None}))
    parts = [_full({"t": p.get("t"), "seconds": _secs(p.get("t")), "segment": p.get("segment"), "note": p.get("note")})
             for p in e.get("lesson_structure") or [] if isinstance(p, dict)]
    return _full({"youtube_id": rec.get("youtube_id"), "url": rec.get("url"), "title": closed.no_contact(rec.get("title")), "channel": closed.no_contact(rec.get("channel")),
                  "analysed_on": str(rec.get("analysed_at") or "")[:10], "level": e.get("level"), "language": e.get("language"),
                  "counting_scheme": e.get("counting_scheme") if _given(e.get("counting_scheme")) else None,
                  "parts": parts, "steps": steps, "cues": _said(e.get("cues")), "images": _said(e.get("metaphors")),
                  "common_mistakes": _said(e.get("common_mistakes")), "safety": _said(e.get("safety")),
                  "teacher_style": e.get("teacher_style"), "distinctive_method": e.get("distinctive_method"),
                  "what_works": _said((e.get("absorbability") or {}).get("what_works")), "what_hinders": _said((e.get("absorbability") or {}).get("what_hinders")),
                  "evidence": [_full(x) for x in e.get("evidence_segments") or [] if isinstance(x, dict)],
                  "steps_read": steps_read(rec),
                  "seen": _full({"from_s": w.get("start_s"), "to_s": w.get("end_s"), "checked_by_a_person": bool(w.get("human_verified"))})})


def show(rec):
    w = rec.get("observation_window") or {}
    return _full({"youtube_id": rec.get("youtube_id"), "url": rec.get("url"), "analysed_on": str(rec.get("analysed_at") or "")[:10],
                  "observation": _full(rec.get("observation") or {}),
                  "seen": _full({"from_s": w.get("start_s"), "to_s": w.get("end_s"), "checked_by_a_person": bool(w.get("human_verified"))})})


def shown_family(style):
    """The family a visitor is shown. The catalogue files every dance under one of eight families, and the page prints the family
    "ritual and sacred" as the one word "sacred". A dance filed there whose profile two readers read as danced in public and
    unrestricted is taught (restriction.py), and a page must not call sacred what it teaches. Seen on 23 December 2026 on the pages of
    the Polonaise, Capoeira and Sega. Its family is not shown; the filing stays in the working file, as the mark that sent it to be
    read, and read_open on its card says what the reading found."""
    fam = style.get("family")
    return None if (fam == restriction.FAMILY and style.get("read_open")) else fam


def light(style, ready, lessons):
    """The few fields a list, a map or a search needs. Same names as dw_app_v1 where the field existed."""
    e = {k: style[k] for k in LIGHT if style.get(k) not in EMPTY and style.get(k) is not False}
    if "family" in e and shown_family(style) is None:
        e.pop("family")
    if e.get("aliases"):
        e["aliases"] = [a for a in e["aliases"] if isinstance(a, str)][:8]
    cs = places(style.get("country"), style.get("country_code"))
    if cs:
        e["countries"] = cs
    sacred = _sacred(style, ready)
    if sacred:
        e["is_sacred"] = True
    if (style.get("hero_qc") or {}).get("verdict") == "pass":
        e["hero_ok"] = True
    e["state"] = (ready or {}).get("state") or "listed"
    if ready:
        e["have"], e["of"] = ready["have"], ready["of"]
    if lessons and not sacred:
        e["lessons"] = len(lessons)
    return e


ORDER_OF_STATES = ("active_ready", "building", "story_ready_teaching_withheld", "teaching_withheld", "not_published", "listed")


def counted_once(styles, ready, lessons):
    """{slug: the entry to read instead}, for every entry that repeats a dance the list already holds (22 December 2026).
    The rule is the audit's own (pipeline/audit.py, twins). Of the entries of one dance the one kept is the one furthest
    along: its state first, then the lessons watched, then the shorter slug. Nothing is merged here and no entry is
    removed: the list says which entries are one dance, and counts the dance once."""
    from .audit import twins
    groups = {}
    for slug, mark in twins(styles).items():
        groups.setdefault(mark, []).append(slug)
    rank = lambda s: (ORDER_OF_STATES.index((ready.get(s) or {}).get("state") or "listed") if ((ready.get(s) or {}).get("state") or "listed") in ORDER_OF_STATES else len(ORDER_OF_STATES),
                      -len(lessons.get(s) or ()), len(s), s)
    out = {}
    for group in groups.values():
        keep = min(group, key=rank)
        out.update({s: keep for s in group if s != keep})
    return out


def dance(slug, style, deep, ready, lessons, shows, pack, names=None, same_as=None):
    """Everything about one dance. No clock inside: the content alone decides whether the file changes."""
    sacred = _sacred(style, ready)
    out = {"contract": "da_dance_v1", "slug": slug, "name": style.get("name") or slug, "state": (ready or {}).get("state") or "listed", "note": NOTE}
    if same_as:
        out["same_as"] = same_as
    cs = places(style.get("country"), style.get("country_code"))
    if cs:
        out["countries"] = cs
    card = _full(style)
    if "family" in card and shown_family(style) is None:
        card.pop("family")
    # the last gate before the open files (22 December 2026, pipeline/closed.py): nothing counted or copied from comments
    # beside a lesson, no score on a film, no telephone number or address for mail in a title, whatever the build left
    if isinstance(card.get("tutorials"), list):
        card["tutorials"] = [closed.card_lesson(l) for l in card["tutorials"]]
    if isinstance(card.get("video_stack"), list):
        card["video_stack"] = [closed.film(v) for v in card["video_stack"]]
    if sacred:
        card.pop("tutorials", None)
        if isinstance(card.get("video_stack"), list):      # the hero passed the vision check as a performance and stays
            card["video_stack"] = [v for v in card["video_stack"]
                                   if not (isinstance(v, dict) and v.get("role") != "hero" and TEACHES.search(str(v.get("title") or "")))]
    out["card"] = card
    if deep:
        prof = _full(_tidy(deep))
        if sacred:
            for k in WITHHELD:
                prof.pop(k, None)
        # what a writer composed from nothing (a ladder of lessons, an instructor, versions for seniors and children) leaves
        # with no dance (26 December 2026, J62); the build takes it out, and the door does not pass it if it comes anyway
        prof.pop("adaptations", None)
        if isinstance(prof.get("episode_brief"), dict):
            prof["episode_brief"] = {k: v for k, v in prof["episode_brief"].items() if k not in COMPOSED}
        out["profile"] = prof
    if ready:
        out["readiness"] = _full({"standard": STANDARD, "have": ready["have"], "of": ready["of"],
                                  "missing": [{"key": k, "label": LABEL.get(k, k)} for k in ready.get("missing") or []],
                                  "via": ready.get("via"), "ritual_context": bool(ready.get("ritual_context")) or None})
    if sacred:
        hold = style.get(restriction.HELD) if isinstance(style.get(restriction.HELD), dict) else {}
        # the dance's own note when it has one; when it is held for another reason, the reason is said (22 December 2026)
        out["teaching_withheld"] = (str(style.get("sacred_note") or "").strip() if hold.get("why", "own") == "own" else "") or restriction.note(hold or {"why": "own"}, names)
    else:
        if lessons:
            out["lessons"] = [lesson(x) for x in sorted(lessons, key=lambda x: str(x.get("youtube_id")))]
        if shows:
            out["performances"] = [show(x) for x in sorted(shows, key=lambda x: str(x.get("youtube_id")))]
    if pack:
        out["episodes"] = dict(_full({k: pack.get(k) for k in ("status", "chapters", "scenes", "gaps", "runtime_min", "polished", "languages")}), file=f"episodes/{slug}.json")
    return out


def facets(index):
    """What a list page needs to count, so that no page has to guess: the dances of each country (a dance counts under every
    country it belongs to), the regions that hold them, each family, and how many dances have no place or no family yet."""
    places, fam = {}, Counter()
    for e in index.values():
        for code in e.get("countries") or []:
            places.setdefault(code, {"region": ISO_TO_REGION.get(code) or "Other", "dances": 0})["dances"] += 1
        fam[e.get("family") if e.get("family") in FAMILIES else ""] += 1
    held = {p["region"] for p in places.values()}
    return {"regions": [r for r in REGIONS + ["Other"] if r in held],
            "places": {k: places[k] for k in sorted(places)},
            "no_place": sum(1 for e in index.values() if not e.get("countries")),
            "families": {k: {"name": name, "dances": fam[k]} for k, name in FAMILIES.items() if fam.get(k)},
            "no_family": fam.get("", 0)}


def fingerprint(obj):
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def _save_index(path, head, dances, retired):
    """The index with one dance on a line: light, and a nightly diff stays readable."""
    one = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    rows = ",\n".join(f"  {one(k)}:{one(v)}" for k, v in dances.items())
    body = ",\n".join(f" {one(k)}:{one(v)}" for k, v in head.items())
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("{\n" + body + ",\n \"dances\":{\n" + rows + "\n },\n \"retired\":" + one(retired) + "\n}\n")
    os.replace(tmp, path)


def write_dance(path, obj, today):
    """Write the file only when the dance changed. Returns (fingerprint, day it last changed, written?)."""
    fp = fingerprint(obj)
    old = _load(path, None)
    if isinstance(old, dict) and old.get("fingerprint") == fp and old.get("updated"):
        return fp, old["updated"], False
    _save(path, dict(obj, fingerprint=fp, updated=today.isoformat()))
    return fp, today.isoformat(), True


def _time(s):
    try:
        return dt.datetime.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None


def nights(runs, gap_hours=6):
    """The stage records of pipeline_state/runs.json, joined into runs: a new one starts after a pause of `gap_hours`,
    after a night's report, and at a night's health check."""
    out, last = [], None
    for r in runs or []:
        t = _time(r.get("started")) if isinstance(r, dict) else None
        if t is None:
            continue
        # A run begins after a pause. It also begins where a night's own order says so, pause or no pause: a night ends with
        # its report and begins with its health check. Without this, stages run by hand in the hours after a night were added
        # to that night (25 November 2026: the page said the night of 24 November had worked 503 minutes and asked 391
        # questions; it had worked 161 minutes and asked 335).
        if (not out or (t - last).total_seconds() > gap_hours * 3600 or "report" in out[-1]["stages"]
                or (r.get("stage") == "health" and out[-1]["stages"])):
            out.append({"date": r["started"][:10], "started": r["started"], "stages": [], "errors": [], "questions": 0, "unanswered": 0, "trouble": []})
        n = out[-1]
        n["finished"] = r.get("finished") or r["started"]
        n["stages"].append(r.get("stage"))
        n["errors"] += [f"{r.get('stage')}: {e}" for e in r.get("errors") or []]
        c = r.get("counters") or {}
        n["questions"] += int(c.get("llm_requests") or 0)
        n["unanswered"] += int(c.get("llm_unanswered") or 0)
        n["trouble"] += [f"{r.get('stage')}: {x}" for x in r.get("notes") or [] if str(x).startswith("model trouble")]
        last = _time(n["finished"]) or t
    for n in out:
        a, b = _time(n["started"]), _time(n["finished"])
        n["minutes"] = round((b - a).total_seconds() / 60) if a and b else None
        # a nightly run, not one stage tried by hand. The door is built before the night's last two stages (sync, report):
        # a run that has reached both video stages is tonight's run, or the page would always show the night before.
        n["whole"] = "research" in n["stages"] and ("report" in n["stages"] or {"pedagogy", "teaching"} <= set(n["stages"]))
    return out


def _rate(hist, key, days=14):
    """Change a day over the last `days` days of the readiness history; None with less than two days."""
    if len(hist) < 2:
        return None
    end = dt.date.fromisoformat(hist[-1]["date"])
    first = next((h for h in hist if dt.date.fromisoformat(h["date"]) >= end - dt.timedelta(days=days)), hist[0])
    span = (end - dt.date.fromisoformat(first["date"])).days
    return None if span < 1 else round((hist[-1].get(key, 0) - first.get(key, 0)) / span, 1)


def study(root, today=None, budget=None):
    """The mentor's study in a few numbers, for the owner's page: how much of the reading list is read, what is read next,
    and how far the topics of the owner's direction of 21 November have come. No model, no network."""
    from . import teaching as T
    notes = {}
    for f in glob.glob(os.path.join(root, "pedagogy", "science", "*.json")):
        r = _load(f, {})
        if isinstance(r, dict) and r.get("key"):
            notes[r["key"]] = r
    keys = [item[0] for item in T.SCIENCE]
    read = lambda k: (notes.get(k) or {}).get("status") == "ok"
    n = int(os.environ.get("SCIENCE_BUDGET", "3")) if budget is None else budget
    c = (_load(os.path.join(root, "public", "catalog", "bdf_teaching_system.json"), {}) or {}).get("counts") or {}
    return _full({"topics": len(keys), "topics_read": sum(1 for k in keys if read(k)),
                  "first": {"topics": len(T.FIRST_TOPICS), "read": sum(1 for k in T.FIRST_TOPICS if read(k))},
                  "next": [item[0] for item in T.pick_science(notes, n, today)],
                  "papers_read": sum(1 for k, r in notes.items() if k.startswith("paper-") and r.get("status") == "ok"),
                  "lessons_studied": c.get("lessons_studied_for_method"), "teachers_studied": c.get("teachers_studied"),
                  "findings_checked": c.get("science_findings_checked"),
                  "practices": c.get("practices_total"), "practices_in_dna": c.get("practices_with_two_or_more_kinds")})


def mentor_brief(system):
    """The mentor in a few thousand words, for an agent that is about to teach: the same lines as bdf_teaching_system.json,
    the strongest first and a few of each, so that it fits beside one dance in a conversation. Nothing is written here that
    the study did not write, but for 'what_it_is_for': what all of it is for, in the owner's words of 16 December 2026 (purpose.py),
    marked as his. None when the study has no teaching DNA yet."""
    if not isinstance(system, dict) or not system.get("dna"):
        return None
    words = lambda rows, key, n: [str(r[key]).strip() for r in (rows or []) if isinstance(r, dict) and str(r.get(key) or "").strip()][:n]
    mentor, c = system.get("mentor") or {}, system.get("counts") or {}
    return _full({
        "contract": "da_mentor_brief_v1",
        "what_it_is_for": PURPOSE,                               # the owner, 16 December 2026: every platform that works on this vision is to understand it completely
        "what_this_is": "How to teach anyone to dance, as far as the nightly study has come. Use 'default' as the way to teach, 'moments' at the points that decide "
                        "whether a learner stays, 'when_it_is_hard' and 'when_a_feeling_shows' to answer the person, and 'remember' over time. It is evidence, "
                        "not a verdict: watched and read by a machine, not checked by a person, not tested on learners. The whole study with its proof is in bdf_teaching_system.json.",
        "stands_on": _full({k: c.get(k) for k in ("teachers_studied", "lessons_studied_for_method", "comments_read", "science_findings_checked", "practices_with_two_or_more_kinds", "practices_total",
                                                  "default_rules_standing_without_comments", "answers_standing_on_film", "answers_standing_on_comments_alone")}),
        "default": [_full({"theme": r.get("theme"), "do": r.get("do"), "kinds_of_evidence": r.get("evidence_kinds")}) for r in system["dna"] if isinstance(r, dict) and r.get("do")],
        "moments": [_full({"moment": m.get("moment"), "title": m.get("title"), "seen": m.get("seen"), "teachers_do": words(m.get("examples"), "says", 3)})
                    for m in mentor.get("moments") or [] if isinstance(m, dict)],
        # 23 December 2026: a difficulty is first what the films show (how many teachers meet it there, and the difficulty as they name it);
        # learners_say is what learners wrote under lessons until 21 December, and nothing is added to it
        "when_it_is_hard": [_full({"about": a.get("tag"), "teachers_on_film": a.get("teachers"), "teachers_name": [str(x) for x in (a.get("teachers_name") or [])[:2]],
                                   "learners_say": [str(x) for x in (a.get("learners_say") or [])[:2]],
                                   "teachers_offer": words(a.get("teachers_offer"), "adjustment", 3), "research_adds": [str(x) for x in (a.get("research") or [])[:2]]})
                            for a in system.get("adjustments") or [] if isinstance(a, dict)],
        "when_a_feeling_shows": [_full({"feeling": f.get("feeling"), "seen": f.get("seen"), "teachers_answer": words(f.get("responses"), "response", 2)})
                                 for f in mentor.get("feelings") or [] if isinstance(f, dict)],
        "what_teachers_believe": [_full({"about": b.get("title"), "teachers": b.get("teachers"), "in_their_words": words(b.get("beliefs"), "belief", 2)})
                                  for b in mentor.get("creed") or [] if isinstance(b, dict)],
        "how_they_sound": [v[0] for v in (mentor.get("voice") or [])[:5] if isinstance(v, (list, tuple)) and v],
        "remember": [str(x["remember"]) for x in system.get("learner_model") or [] if isinstance(x, dict) and x.get("remember")]})


PAPERS_SHOWN = 120   # the newest papers in research.json; all of them stay in pedagogy/science/ and in bdf_teaching_system.json


def library(root, today=None, budget=None):
    """The mentor's reading list as one open file, for the owner and for any agent: every research topic and where it stands
    (read, read next, waiting, or tried without a usable result), first by the three strands of the owner's direction of
    21 November 2026 and then by the themes of the teaching vocabulary; what each reading found, with the quotes that were
    checked against the source; and the papers of the open search. No model, no network. None when no note exists yet."""
    from . import teaching as T
    notes = {}
    for f in glob.glob(os.path.join(root, "pedagogy", "science", "*.json")):
        r = _load(f, {})
        if isinstance(r, dict) and r.get("key"):
            notes[r["key"]] = r
    if not notes:
        return None
    n = int(os.environ.get("SCIENCE_BUDGET", "3")) if budget is None else budget
    nxt = [item[0] for item in T.pick_science(notes, n, today)]
    STATE = {"ok": "read", "thin": "thin", "no_sources": "no_sources", "failed": "unanswered"}

    def found(r):
        """What a reading found. Only a note that stands on two or more checked quotes is used; nothing else is shown as a finding."""
        srcs = {s.get("url"): s for s in r.get("sources") or [] if isinstance(s, dict)}
        cited = [u for u in dict.fromkeys(f.get("source") for f in r.get("findings") or []) if u in srcs]
        # what a note about the person tells the figure to do is checked by nothing yet: it is not shown (teaching.fuse, 17 December 2026)
        return _full({"principle": r.get("principle"), "for_the_teacher": None if r.get("key") in T.PERSON_TOPICS else r.get("for_the_teacher"), "when_it_does_not_apply": r.get("when_it_does_not_apply"),
                      "findings": [_full({k: f.get(k) for k in ("finding", "quote", "source")}) for f in r.get("findings") or []],
                      "sources": [_full({k: srcs[u].get(k) for k in ("url", "title", "authors", "year", "journal")}) for u in cited]})

    def topic(item):
        key, _, _, tags = item
        r = notes.get(key) or {}
        state = STATE.get(r.get("status"), "waiting")
        if state != "read" and key in nxt:
            state = "next"
        out = {"key": key, "name": key.replace("_", " "), "state": state, "tags": [t for t in tags if t in T.PRACTICES],
               "on": str(r.get("written_at") or "")[:10]}
        return _full(dict(out, **found(r)) if state == "read" else out)

    by_key = {item[0]: item for item in T.SCIENCE}
    theme_of = {t: name for name, tags in T.THEMES for t in tags}
    mine = {k for _, _, keys in T.STRANDS for k in keys}
    groups = [{"key": key, "name": name, "owner": True, "topics": [topic(by_key[k]) for k in keys if k in by_key]} for key, name, keys in T.STRANDS]
    for name, _ in T.THEMES:
        rows = [topic(item) for item in T.SCIENCE if item[0] not in mine and theme_of.get((item[3] or [""])[0]) == name]
        if rows:
            groups.append({"key": re.sub(r"[^a-z]+", "-", name.lower()).strip("-"), "name": name, "owner": False, "topics": rows})
    placed = {t["key"] for g in groups for t in g["topics"]}
    rest = [topic(item) for item in T.SCIENCE if item[0] not in placed]
    if rest:
        groups.append({"key": "other", "name": "Other", "owner": False, "topics": rest})
    papers = sorted((r for k, r in notes.items() if k.startswith("paper-") and r.get("status") == "ok"), key=lambda r: str(r.get("written_at") or ""), reverse=True)
    shown = []
    for r in papers[:PAPERS_SHOWN]:
        src = (r.get("sources") or [{}])[0]
        shown.append(_full(dict({"key": r["key"], "title": r.get("topic"), "on": str(r.get("written_at") or "")[:10], "tags": [t for t in r.get("tags") or [] if t in T.PRACTICES],
                                  "authors": src.get("authors"), "year": src.get("year"), "journal": src.get("journal"), "url": src.get("url"), "cited_by": src.get("cited_by")}, **found(r))))
    topics = [t for g in groups for t in g["topics"]]
    states = Counter(t["state"] for t in topics)
    search = _load(os.path.join(root, "pedagogy", "research_state.json"), {}) or {}
    return {"contract": "da_research_v1",
            "what_this_is": "The reading list of the mentor's study. A finding is shown only when the words quoted for it were found in the source. Most studies are about learning movement in general, not dance. Read by a machine, not yet checked by a person.",
            "counts": {"topics": len(topics), **{k: states.get(k, 0) for k in ("read", "next", "waiting", "thin", "no_sources", "unanswered")},
                       "owner_topics": len(mine), "owner_read": sum(1 for t in topics if t["key"] in mine and t["state"] == "read"),
                       "papers": len(papers), "papers_shown": len(shown),
                       "findings_checked": sum(len(r.get("findings") or []) for r in notes.values() if r.get("status") == "ok"),
                       "searches": len(T.PAPER_QUERIES), "searches_asked": min(len(T.PAPER_QUERIES), int(search.get("paper_first") or 0) + int(search.get("paper_search") or 0))},
            "a_night": {"topics": n, "papers": int(os.environ.get("PAPER_BUDGET", "2"))},
            "next": nxt, "groups": groups, "papers": shown}


VIRAL_ORDER = "by when each challenge began, newest first. This is not a ranking: no popularity is known or claimed."


def viral(root):
    """The viral dance challenges as one open file, built from this repository alone: the verified facts, the category, the
    videos found. No rank and no view counts: none is known, and the list is in order of date. None when the list is missing."""
    P = lambda *a: os.path.join(root, *a)
    facts = _load(P("viral_challenges_verified.json"), None)
    if not isinstance(facts, list) or not facts:
        return None
    found = _load(P("viral_results.json"), {})
    found = found if isinstance(found, dict) else {}
    cats = (_load(P("viral_categories.json"), {}) or {}).get("categories") or {}
    rows = []
    for f in facts:
        if not isinstance(f, dict) or not f.get("slug"):
            continue
        r = found.get(f["slug"]) if isinstance(found.get(f["slug"]), dict) else {}
        date = str(f.get("origin_date") or "").strip()
        year = re.match(r"\d{4}", date) or re.match(r"\d{4}", str(r.get("origin_year") or ""))
        stack = [_full({k: v.get(k) for k in ("youtube_id", "role", "title", "channel")}) for v in r.get("video_stack") or [] if isinstance(v, dict) and v.get("youtube_id")]
        rows.append(_full({"slug": f["slug"], "name": f.get("name"), "category": cats.get(f["slug"]), "song": f.get("song"),
                           "origin_date": date, "origin_year": int(year.group(0)) if year else None,
                           "originator": f.get("originator"), "originator_story": f.get("originator_story"), "timeline": f.get("timeline"), "peak_period": f.get("peak_period"),
                           "fun_facts": f.get("fun_facts"),
                           "celebrity_performances": [c for c in (_full(x) for x in f.get("celebrity_performances") or [] if isinstance(x, dict)) if c],
                           "platform": r.get("platform"), "hero_video_youtube_id": r.get("hero_video_youtube_id"), "hero_title": r.get("hero_brief"), "hero_channel": r.get("channel"),
                           "video_stack": stack, "original_video_url": f.get("original_video_url") if str(f.get("original_video_url") or "").startswith("http") else None,
                           "sources": [u for u in f.get("sources") or [] if isinstance(u, str) and u.startswith("http")]}))
    rows.sort(key=lambda x: str(x.get("name") or "").lower())
    rows.sort(key=lambda x: (x.get("origin_year") or 0, x.get("origin_date") or ""), reverse=True)      # stable: names stay in order within a date
    return {"contract": "da_viral_v1", "count": len(rows), "order": VIRAL_ORDER,
            "categories": dict(sorted(Counter(x["category"] for x in rows if x.get("category")).items())), "challenges": rows}


def crawl_notes(crawl, gen):
    """What the crawl said about itself (pipeline_state/crawl_report.json, written by crawler.py), as notes for the machine's
    page: every part that ended before its work was done, and silence for two days. Without these a crawl that found
    almost nothing looks like any other: its run is green and only its log knows (24 November 2026)."""
    if not isinstance(crawl, dict) or not crawl.get("at"):
        return []
    notes = ["crawl: " + str(x)[:160] for x in crawl.get("stops") or []]
    a, b = _time(crawl.get("at")), _time(gen)
    if a and b and (b - a).total_seconds() > 48 * 3600:
        notes.append(f"crawl: no report since {str(crawl['at'])[:10]}")
    return notes


def machine(runs, hist, state, names, owner, gen, study=None, crawl=None):
    """How the machine is doing, for one page in large type."""
    whole = [n for n in nights(runs) if n["whole"]]
    brief = lambda n: {k: n[k] for k in ("date", "started", "finished", "minutes", "questions", "unanswered")} | {"stages": len(n["stages"]), "errors": n["errors"][:10], "trouble": n["trouble"][:10]}
    profiles = (state or {}).get("profiles") or {}
    building = {s: v for s, v in profiles.items() if v.get("state") == "building"}
    blockers = Counter(k for v in building.values() for k in v.get("missing") or [])
    close = sorted((len(v["missing"]), s) for s, v in building.items() if v.get("missing"))[:40]
    hist = sorted((h for h in hist or [] if isinstance(h, dict) and h.get("date")), key=lambda h: h["date"])
    out = {"contract": "da_machine_v1", "generated_at": gen,
            "last_night": brief(whole[-1]) if whole else None,
            "nights": [{k: n[k] for k in ("date", "minutes", "questions", "unanswered")} | {"errors": len(n["errors"])} for n in whole[-30:]],
            "counts": (state or {}).get("counts") or {},
            "line": [{k: h.get(k) for k in ("date", "listed", "researched", "published", "active_ready", "lessons_studied", "performances_observed")} for h in hist[-400:]],
            "pace": {"days": min(14, (dt.date.fromisoformat(hist[-1]["date"]) - dt.date.fromisoformat(hist[0]["date"])).days) if len(hist) > 1 else 0,
                     "per_night": {k: _rate(hist, k) for k in ("listed", "published", "active_ready")}},
            "blockers": [{"key": k, "label": LABEL.get(k, k), "profiles": n} for k, n in blockers.most_common()],
            "closest": [{"slug": s, "name": names.get(s, s), "needs": [LABEL.get(k, k) for k in building[s]["missing"]], "need_keys": list(building[s]["missing"])} for _, s in close],
            "owner": _full({"status": (owner or {}).get("status"), "text": (owner or {}).get("reason"), "verified_at": (owner or {}).get("verified_at")})}
    if study:
        out["study"] = study
    if isinstance(crawl, dict) and crawl.get("at"):
        out["last_crawl"] = {k: crawl.get(k) for k in ("at", "hero", "lessons", "viral", "stops")}
        if out["last_night"]:
            out["last_night"]["trouble"] = (crawl_notes(crawl, gen) + out["last_night"]["trouble"])[:10]
    return out


def run(root=".", today=None):
    P = lambda *a: os.path.join(root, *a)
    C = lambda *a: P("public", "catalog", *a)
    today = today or dt.date.today()
    gen = now_iso()
    styles = (_load(C("dances.app.json"), {}) or {}).get("styles") or {}
    if not styles:
        return {"error": "public/catalog/dances.app.json is missing or empty: run build first", "counters": {}}
    gone = [x for x in (_load(C("retired.json"), {}) or {}).get("retired", []) if isinstance(x, dict) and x.get("slug")]
    retired = {x["slug"]: x.get("merged_into") or x.get("duplicate_of") for x in gone}
    deep = (_load(C("profiles_v2.json"), {}) or {}).get("profiles") or {}
    state = _load(P("pipeline_state", "active_ready.json"), {}) or {}
    ready = state.get("profiles") or {}
    packs = (_load(C("episodes.json"), {}) or {}).get("packs") or {}
    lessons, shows = _by_slug(P("pedagogy", "videos")), _by_slug(P("pedagogy", "performances"))
    index, written, names = {}, 0, {}
    kept = Counter()                                                          # what the open files must not hold, counted in what was written
    every_name = {s: (styles[s] or {}).get("name") or s for s in styles}     # a withheld dance's note may name another entry
    again = counted_once({s: styles[s] for s in styles if s not in retired}, ready, lessons)       # entries that repeat a dance the list already holds
    for slug in sorted(styles):
        if slug in retired:
            continue
        st = styles[slug]
        names[slug] = st.get("name") or slug
        d0 = deep.get(slug)
        if isinstance(d0, dict) and (COMPOSED & set(d0) or (isinstance(d0.get("episode_brief"), dict) and COMPOSED & set(d0["episode_brief"]))):
            kept["composed"] += 1          # the build takes these out of every deep profile; one that still came with them is counted, and not passed
        doc = dance(slug, st, d0, ready.get(slug), lessons.get(slug), shows.get(slug), packs.get(slug), every_name, again.get(slug))
        kept.update(closed.found(doc))
        fp, updated, new = write_dance(C("d", slug + ".json"), doc, today)
        written += new
        index[slug] = dict(light(st, ready.get(slug), lessons.get(slug)), fp=fp, updated=updated)
        if slug in again:
            index[slug]["same_as"] = again[slug]
    removed = 0
    for f in glob.glob(C("d", "*.json")):
        if os.path.basename(f)[:-5] not in index:
            os.remove(f)
            removed += 1
    states = Counter(e["state"] for e in index.values())
    # The file of a withheld dance names its episode pack, so the pack is looked at too (26 December 2026): until that day
    # the pack of every withheld dance carried a teaching formula, and 44 of them the steps as teachers taught them on film.
    formula_kept = sorted(s for s, e in index.items() if e.get("state") in WITHHELD_STATES
                          and (_load(P("episodes", s + ".json"), {}) or {}).get("teaching_formula"))
    # and the study's own file: a dance the catalogue holds back has no pattern of its own there (the build takes it out)
    patterns_kept = sorted(s for s in ((_load(P("pedagogy", "teaching_patterns.json"), {}) or {}).get("by_slug") or {})
                           if (styles.get(s) or {}).get(restriction.HELD))
    # a translation of a pack that changed since, or that is gone (26 December 2026, J65)
    from . import translate
    old_words = translate.stale(root)
    # and every other place a census of the whole repository found it (26 December 2026, J61): the working record, the
    # studies of lessons, the lessons found, the counts set side by side
    still = closed.withheld_holds(root, {s for s, v in styles.items() if isinstance(v, dict) and v.get(restriction.HELD)})
    # The night looks at what it has just published (22 December 2026): no dance withheld under one entry and open under
    # another, nothing filed under ritual and sacred left open. Counted on the list itself, whatever the stages before did.
    readings = _load(P("pipeline_state", restriction.STATE), {}) or {}
    seen = restriction.contradictions({s: {"state": e["state"], "is_sacred": e.get("is_sacred"), "family": styles[s].get("family"), "read_open": styles[s].get("read_open"),
                                           "wikidata_qid": styles[s].get("wikidata_qid"), "name": styles[s].get("name")} for s, e in index.items()},
                                      freed={s for s in index if restriction.person_says(readings.get(s)) == "open"})
    once = Counter(e["state"] for e in index.values() if not e.get("same_as"))
    # 23 December 2026: no page calls sacred a dance it teaches. Counted on the list as published.
    shown_sacred = sorted(s for s, e in index.items() if e.get("family") == restriction.FAMILY and not e.get("is_sacred"))
    _save_index(C("index.json"), {"contract": "da_index_v1", "generated_at": gen, "count": len(index), "states": dict(sorted(states.items())),
                                  "counted_once": {"what_this_is": "The list holds some dances under two or three entries (the same Wikidata item or article with a like name, or one name). "
                                                             "An entry that repeats a dance carries same_as; counted without them, the list holds this many dances.",
                                                   "dances": len(index) - len(again), "entries_that_repeat_a_dance": len(again), "states": dict(sorted(once.items()))},
                                  "file": "d/{slug}.json", **facets(index)},
                index, {k: retired[k] for k in sorted(retired)})
    owner = (_load(P("pipeline_state", "vision_status.json"), {}) or {}).get("owner_action")
    _save(C("machine.json"), machine(_load(P("pipeline_state", "runs.json"), []), _load(P("pipeline_state", "active_ready_history.json"), []), state, names, owner, gen,
                                     study(root, today), crawl=_load(P("pipeline_state", "crawl_report.json"), None)))
    chart = viral(root)
    if chart:
        write_dance(C("viral.json"), chart, today)        # like a dance file: no clock inside, rewritten only when it changed
    shelf = library(root, today)
    if shelf:
        write_dance(C("research.json"), shelf, today)
    brief = mentor_brief(_load(C("bdf_teaching_system.json"), {}) or {})
    if brief:
        write_dance(C("mentor_brief.json"), brief, today)
    files, total = [], 0
    for name, contract, holds in FILES:
        if name != "manifest.json" and not os.path.exists(C(name)):
            continue
        size = os.path.getsize(C(name)) if os.path.exists(C(name)) else None
        total += size or 0
        files.append(_full({"file": name, "contract": contract, "holds": holds, "bytes": size}))
    d_bytes = sum(os.path.getsize(f) for f in glob.glob(C("d", "*.json")))
    teaching = _load(C("bdf_teaching_system.json"), {}) or {}
    _save(C("manifest.json"), {"contract": "da_manifest_v1", "generated_at": gen, "library": "Dance Atlas",
                               "what_this_is": "The whole Dance Atlas library, readable by a website or by any agent. Start here, read the rules, then index.json, then one file per dance.",
                               "what_it_is_for": PURPOSE,
                               "base": BASE, "rules": RULES, "files": files,
                               "dance_file": {"pattern": "d/{slug}.json", "contract": "da_dance_v1", "count": len(index), "bytes": d_bytes, "sections": SECTIONS,
                                              "changes": "A dance file carries no clock. Compare the fingerprint in index.json (fp) with the one you kept and fetch only what moved."},
                               "counts": dict(state.get("counts") or {}, in_the_door=len(index), dances_counted_once=len(index) - len(again),
                                              active_ready_counted_once=once.get("active_ready", 0)),
                               "teaching": _full({"file": "bdf_teaching_system.json", "how_to_use": teaching.get("how_to_use")}),
                               "whole_library": {"bytes_behind_this_door": total + d_bytes,
                                                 "copy": "A dated copy of the whole repository is published every month: https://github.com/DANCEATLAS/crawler/releases",
                                                 "note": "Small enough to keep on a phone or to load into an agent that works without a connection."},
                               "read_more": {"vision": "https://github.com/DANCEATLAS/crawler/blob/main/PRODUCT_VISION.md", "state": "https://github.com/DANCEATLAS/crawler/blob/main/LEDGER.md",
                                             "starting_line": "https://github.com/DANCEATLAS/crawler/blob/main/ACTIVE_READY.md"}})
    out = {"counters": {"dances": len(index), "written": written, "removed": removed, "bytes": d_bytes, "viral": (chart or {}).get("count", 0), "research_topics": ((shelf or {}).get("counts") or {}).get("topics", 0),
                        "teaching_withheld": sum(1 for e in index.values() if e.get("is_sacred")),
                        "dances_counted_once": len(index) - len(again), "entries_that_repeat_a_dance": len(again), "ready_counted_once": once.get("active_ready", 0),
                        "one_dance_two_rulings": len(seen["one_dance_two_rulings"]), "ritual_and_sacred_not_withheld": len(seen["ritual_and_sacred_not_withheld"]),
                        "taught_and_shown_as_sacred": len(shown_sacred), "read_as_open_and_family_not_shown": sum(1 for s in index if shown_family(styles[s]) is None and styles[s].get("family")),
                        "titles_with_a_contact": kept["contact"], "rows_with_something_from_comments": kept["learners"], "films_with_a_score": kept["scores"],
                        "descriptions_with_an_address": kept["described"], "withheld_with_a_teaching_formula": len(formula_kept),
                        "withheld_with_a_pattern_of_its_own": len(patterns_kept),
                        "profiles_that_came_with_a_writers_composition": kept["composed"],
                        "translations_of_a_pack_that_changed": len(old_words),
                        "withheld_and_its_record_lists_steps": still["records_with_steps"], "withheld_and_a_lesson_of_it_is_studied": still["lesson_studies"],
                        "withheld_and_lessons_found_are_kept": still["found_lessons"], "withheld_and_its_count_is_set_side_by_side": still["counts_set_side_by_side"],
                        "withheld_and_an_inner_film_of_it_is_kept": still["inner_films"], "withheld_and_tunes_for_a_lesson_are_kept": still["tunes_for_a_lesson"],
                        **{"state_" + k: v for k, v in states.items()}}}
    if seen["one_dance_two_rulings"] or seen["ritual_and_sacred_not_withheld"]:
        # everything is written; the run is marked failed so that it is seen (run "build" before "door": the build writes the ruling on each entry)
        out["error"] = ("the rule about sacred dances does not hold in what was published: one dance with two rulings "
                        + json.dumps(seen["one_dance_two_rulings"][:5]) + "; ritual and sacred, not withheld " + json.dumps(seen["ritual_and_sacred_not_withheld"][:8]))
    if shown_sacred:
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + "a dance that is taught is shown under the family ritual and sacred: " + json.dumps(shown_sacred[:8])
    if kept["contact"] or kept["learners"] or kept["scores"] or kept["described"]:
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + (
            f"the open files hold what they must not: {kept['contact']} titles with a telephone number or an address, "
            f"{kept['learners']} rows with something counted or copied from comments, {kept['scores']} films with a score, "
            f"{kept['described']} descriptions of a film or a picture with an address for mail")
    if formula_kept:
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + (
            "the episode pack of a withheld dance carries a teaching formula (run \"build\" and \"episodes\" before \"door\"): " + json.dumps(formula_kept[:8]))
    if old_words:
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + (
            "%d translations stand for a pack that changed or is gone (run \"episodes\" before \"door\")" % len(old_words))
    if kept["composed"]:
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + (
            "%d deep profiles came to the door with a ladder of lessons, an instructor or versions a writer composed (run \"build\" before \"door\")" % kept["composed"])
    if any(still.values()):
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + (
            "the repository still carries teaching of withheld dances (run \"build\" before \"door\"): " + json.dumps(still))
    if patterns_kept:
        out["error"] = (out.get("error", "") + " " if out.get("error") else "") + (
            "the study of lessons keeps a pattern of its own for a withheld dance (run \"build\" before \"door\"): " + json.dumps(patterns_kept[:8]))
    return out
