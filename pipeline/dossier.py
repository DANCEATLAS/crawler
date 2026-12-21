"""The dossier, counted: which kinds of source speak of each subject of a dance, and what compares them (17 December 2026).

The owner, 30 November: "chips of information ... in every language, from every kind of research and connection", joined
into the profile; "an intelligence picture of very many profiles". 17 December, 15:10: "find every bit, cross ref, build
from crumbs a big picture". The same day, 16:50: the crumbs are "pictures, texts, different languages, influencers who
talk about all kinds of dances", joined "from all the edges of the material online" into a full picture, with "a way to
make sure that everything in it is accurate, by getting the same information again from additional sources or in other
ways"; "there is already very great depth in the dance styles, but less depth in the certainty that the information is
cross-referenced, and less certainty in certain styles about which there is not much information".

The plan for this has stood since 30 November (`INTELLIGENCE_PICTURE.md`; `LEDGER.md`, open item 14). Its first step was
"count what we have: a dossier index per dance and its number of kinds of evidence. No new source; it shows where every
dance is thin." It was not built until this day: for seventeen days each of his messages was answered with something
else (the list, X15.2 and X15.9). This stage is that first step and no more.

What it counts. The library already knows a dance in several ways that do not depend on each other:
  words      what texts say: the profile, written from the encyclopedia and the other texts gathered for the dance
  lesson     what a teacher says and does in a filmed lesson a machine studied
  film       what is seen and heard in a film of the dance being danced, as a machine wrote it down
  measure    the tempo measured on a recording
  catalogue  the songs the catalogues of music name for the style
  picture    a photograph that was looked at and shows people dancing
For thirteen subjects (where and when, the occasion, dress, formation, who dances with whom, posture, arms, steps, the
count, tempo, instruments, songs, what goes wrong) it writes which kinds say something, for every dance shown at the door;
and for each subject two kinds speak of, whether anything in the machine compares them. Today three things compare:
`crossref` sets two teachers' counts side by side and the written tempo beside the measured one, and `witness` reads a
profile's statements against the other texts. The rest lies side by side, and this file says how much.

Two things that look like kinds and are not counted as one.
  - A film whose reader was told what the profile says. Since the identity card went into the film reader's question
    (`pedagogy.observe`, `identity.card`: "WHAT IT IS", "HOW IT IS DANCED"), what that reader wrote down cannot witness
    what the profile says: it had read it. Such a film is written as `film_told` and never makes a second kind. A film
    read with the dance's name alone is `film`; its reader knew the name, and may have written what it knew of a famous
    dance and not what it saw (`VULNERABILITIES.md`, J33).
  - A picture. It was looked at ("people dancing: yes"), and nothing it shows was written down, so it speaks of no subject.

What this is not. A reading: no model is asked and no service. Nothing here says two kinds AGREE; it says they both speak
and whether anything compares them. Measured on 17 December, a comparison by fixed words is too loose to be one: the
written formation and the film's named the same kind of formation for 82 of 100 dances, and for 55 of 100 when each
profile was set beside another dance's film; for instruments 59 against 23. The join has to be made by a reader, slot by
slot, with another dance's film among the pairs as its control. That is the next build, and this file is its work list.
"""
import os

from .near import load_docs, save_if_changed
from .readiness import _by_slug, _given
from .research import RESULTS_DIR, _said, _said_not, has_count_sequence

CONTRACT = "da_dossier_v1"
OUT = os.path.join("public", "catalog", "dossier.json")
SUBJECTS = (("where_and_when", "where the dance comes from, and when"), ("occasion", "when and where it is danced"), ("dress", "what is worn and held"),
            ("formation", "the formation and the use of space"), ("partnering", "who dances with whom, and the hold"), ("posture", "posture"), ("arms", "arms and hands"),
            ("steps", "what the feet do"), ("count", "how it is counted"), ("tempo", "how fast its music is"), ("instruments", "the instruments"),
            ("songs", "its music by name: songs and recordings"), ("mistakes", "what goes wrong, and what to avoid"))
KINDS = (("words", "what texts say: the profile, written from the encyclopedia and the other texts gathered for the dance"),
         ("lesson", "what a teacher says and does in a filmed lesson a machine studied"),
         ("film", "what is seen and heard in a film of the dance, written down by a machine that was given the dance's name and nothing else"),
         ("measure", "the tempo measured on a recording"), ("catalogue", "the songs the catalogues of music name for the style"),
         ("picture", "a photograph that was looked at and shows people dancing; nothing it shows was written down"))
NOT_A_KIND = {"film_told": "a film whose reader had been told what the profile says: it cannot witness the profile"}
FEEL = ("slow", "moderate", "fast", "accelerating", "varied")
SHOWN = ("active_ready", "building", "teaching_withheld", "story_ready_teaching_withheld")      # a published profile; a dance only listed, or not published, has no profile to count
COMPARED_BY = {"count": "crossref: teachers of different channels", "tempo": "crossref: the written tempo beside the measured one"}
# 20 December 2026: the reader of pairs (`pipeline/pairs.py`). Two models read what two kinds of source say of one subject,
# without the dance's name, after passing an examination of a hundred pairs with known answers. "Compared" for these
# subjects means a pair of the dance on it was read; "held" that a second kind says the same specific thing and none says otherwise.
READ_BY_PAIRS = ("occasion", "dress", "formation", "partnering", "posture", "arms", "steps", "instruments", "mistakes")
COMPARED_BY.update({k: "pairs: two models read the two texts side by side, without the dance's name" for k in READ_BY_PAIRS if k not in COMPARED_BY})


def _told(v):
    """A short field that says something ("none" is what a film shows of partnering; a model's stand-in for nothing is not)."""
    s = str(v or "").strip().lower()
    return len(s) >= 4 and s not in ("null", "unknown", "n/a", "not described", "not visible", "unclear") and "not described" not in s and "cannot be" not in s[:40]


def speaks(rec, lessons=(), shows=(), cross=None, canon=None):
    """{subject: [the kinds that say something about it]} for one dance, from what the library holds. lessons, shows:
    the studied lessons and the observed films of the dance (records with status ok); cross: the dance's entry in
    crossref.json; canon: its entry in music_canon.json."""
    p = (rec or {}).get("profile") or {}
    secs, teach, mp, mv = (p.get(k) or {} for k in ("sections", "teaching", "music_profile", "movement_profile"))
    L = [x.get("extraction") or {} for x in lessons]
    blind = [x.get("observation") or {} for x in shows if not x.get("identity_card")]
    told = [x.get("observation") or {} for x in shows if x.get("identity_card")]
    cross, canon = cross or {}, canon or {}
    steps = [str(s) for s in (teach.get("basic_steps") or []) if len(str(s).strip()) >= 12 and not _said_not(str(s))]
    out = {k: [] for k, _ in SUBJECTS}

    def put(subject, **kinds):
        out[subject] += [k for k, yes in kinds.items() if yes]

    def film(test):
        """A film read with the name alone is a kind; one read by a reader that had been told is written down and is not."""
        return {"film": any(test(o) for o in blind), "film_told": (not any(test(o) for o in blind)) and any(test(o) for o in told)}

    put("where_and_when", words=_said(secs.get("origins_and_history")))
    put("occasion", words=_said(secs.get("occasions_and_meaning")), **film(lambda o: _said(o.get("setting"))))
    put("dress", words=_said(secs.get("costume_and_setting")), **film(lambda o: _said(o.get("costume_and_props"))))
    put("formation", words=_said(mv.get("formation_and_space")) or _said(teach.get("formation")), **film(lambda o: _said(o.get("formation_and_space"))))
    put("partnering", words=_told(mv.get("partnering")), **film(lambda o: _told(o.get("partnering"))))
    put("posture", words=_said(mv.get("posture")), **film(lambda o: _said(o.get("posture"))))
    put("arms", words=_said(mv.get("arms_and_hands")), **film(lambda o: _said(o.get("arms_and_hands"))))
    put("steps", words=_said(mv.get("footwork")) or bool(steps), lesson=any(x.get("steps_taught") for x in L), **film(lambda o: _said(o.get("footwork"))))
    put("count", words=has_count_sequence(mv.get("footwork")) or has_count_sequence(" ".join(steps)), lesson=any(_given(x.get("counting_scheme")) for x in L))
    put("tempo", words=not _said_not(mp.get("tempo_bpm")), measure=bool((cross.get("tempo") or {}).get("measured")),
        **film(lambda o: str((o.get("music_heard") or {}).get("tempo_feel") or "").strip().lower() in FEEL))
    put("instruments", words=bool(mp.get("instruments")), **film(lambda o: bool((o.get("music_heard") or {}).get("instruments"))))
    put("songs", words=bool(mp.get("reference_recordings")) or any(isinstance(a, dict) and a.get("verified") for a in (rec or {}).get("albums") or []), catalogue=bool(canon.get("songs")))
    put("mistakes", words=_said(mv.get("what_to_avoid")), lesson=any(x.get("common_mistakes") or x.get("safety") for x in L))
    return out


def compared(subject, cross, read=None):
    """(is anything in the machine comparing the kinds on this subject, does what they say hold) for one dance.
    read: {subject: [the verdicts that stand for the dance's pairs on it]} from the reader of pairs."""
    cross = cross or {}
    if subject in READ_BY_PAIRS:
        v = (read or {}).get(subject) or []
        return bool(v), "same" in v and "otherwise" not in v
    if subject == "tempo":
        t = cross.get("tempo") or {}
        return bool(t.get("measured")) and int(t.get("held_by") or 0) + int(t.get("against") or 0) >= 2, bool(t.get("held"))
    if subject == "count":
        c = cross.get("counted") or {}
        return int(c.get("held_by") or 0) + int(c.get("against") or 0) >= 2, bool(c.get("held"))
    return False, False


def entry(rec, lessons=(), shows=(), cross=None, canon=None, texts=1, read=None):
    """One dance: the kinds that speak of it, subject by subject; what is compared; its statements in words."""
    by = speaks(rec, lessons, shows, cross, canon)
    kinds = [k for k, _ in KINDS if any(k in v for v in by.values())]
    if (rec or {}).get("images"):
        kinds.append("picture")
    said = (cross or {}).get("said") or {}
    out = {"kinds": kinds, "texts_of_how_many_families": texts, "teachers": len({str(x.get("channel") or x.get("youtube_id")) for x in lessons}),
           "film": "name_only" if any(not x.get("identity_card") for x in shows) else ("told" if shows else None),
           "subjects": {k: v for k, v in by.items() if v}, "compared": {}, "statements": int(said.get("statements") or 0), "statements_held": int(said.get("held") or 0),
           "statements_read": "read_on" in said}
    for k in COMPARED_BY:
        is_compared, held = compared(k, cross, read)
        if is_compared:
            out["compared"][k] = held
    other = sorted(k for k, v in (read or {}).items() if "otherwise" in v)
    if other:
        out["a_second_kind_says_otherwise"] = other      # a flag for a session: another community's way, a stage version, another dance, or a mistake (the list, X1.10)
    # 21 December 2026: two kinds agree, in words that fit many dances (upright, soft knees, steps to the side). Not 'held': on
    # that day 3 of the reader's first 10 controls, one dance's text beside ANOTHER dance's film, came out 'same' in such words.
    general = sorted(k for k, v in (read or {}).items() if "general" in v and "same" not in v and "otherwise" not in v)
    if general:
        out["agree_in_general_words"] = general
    return out


def compute(dances):
    """dances: {slug: (name, state, entry)}. The file."""
    names = [k for k, _ in SUBJECTS]
    by_subject = {k: {"nothing_speaks_of_it": 0, "one_kind": 0, "two_kinds_or_more": 0, "two_kinds_and_nothing_compares_them": 0, "compared": 0, "held": 0,
                      "the_second_is_only_a_film_whose_reader_was_told": 0} for k in names}
    by_kinds, alone, one_text, out = {}, [], 0, {}
    for slug, (name, state, e) in sorted(dances.items()):
        real = [k for k in e["kinds"] if k != "picture"]
        by_kinds[str(len(real))] = by_kinds.get(str(len(real)), 0) + 1
        if real in ([], ["words"]):
            alone.append(slug)
            one_text += 1 if e["texts_of_how_many_families"] <= 1 else 0
        for k in names:
            v = e["subjects"].get(k) or []
            n = len([x for x in v if x not in NOT_A_KIND])
            b = by_subject[k]
            b["nothing_speaks_of_it" if not v else ("one_kind" if n < 2 else "two_kinds_or_more")] += 1
            b["the_second_is_only_a_film_whose_reader_was_told"] += 1 if (n == 1 and "film_told" in v) else 0
            b["two_kinds_and_nothing_compares_them"] += 1 if (n >= 2 and k not in e["compared"]) else 0
            b["compared"] += 1 if k in e["compared"] else 0
            b["held"] += 1 if e["compared"].get(k) else 0
        out[slug] = dict(e, name=name, state=state)
    total = lambda key: sum(b[key] for b in by_subject.values())
    counts = {"dances": len(dances), "dances_by_how_many_kinds_speak_of_them": dict(sorted(by_kinds.items())), "dances_known_by_words_alone": len(alone),
              "of_them_with_texts_of_one_family_only": one_text,
              "dances_with_a_film_read_by_the_name_alone": sum(1 for _, _, e in dances.values() if e["film"] == "name_only"),
              "dances_whose_only_film_was_read_by_a_reader_told_what_the_profile_says": sum(1 for _, _, e in dances.values() if e["film"] == "told"),
              "subjects_of_a_dance_two_kinds_or_more_speak_of": total("two_kinds_or_more"), "of_those_nothing_compares": total("two_kinds_and_nothing_compares_them"),
              "subjects_of_a_dance_whose_witnesses_are_compared": total("compared"), "of_those_held": total("held"),
              "subjects_of_a_dance_on_which_a_second_kind_says_otherwise": sum(len(e.get("a_second_kind_says_otherwise") or ()) for _, _, e in dances.values()),
              "subjects_of_a_dance_on_which_two_kinds_agree_in_general_words_only": sum(len(e.get("agree_in_general_words") or ()) for _, _, e in dances.values()),
              "subjects_of_a_dance_one_kind_speaks_of": total("one_kind"), "subjects_of_a_dance_nothing_speaks_of": total("nothing_speaks_of_it"),
              "statements_in_words": sum(e["statements"] for _, _, e in dances.values()), "statements_in_words_held": sum(e["statements_held"] for _, _, e in dances.values())}
    return {"contract": CONTRACT,
            "what_this_is": "For every dance shown at the door: which kinds of source say something about each of thirteen subjects, and whether anything in the machine compares them. kinds are ways of knowing that do not depend on each other (words, lesson, film, measure, catalogue, picture). A subject two kinds speak of is not a subject they agree on: 'compared' names the subjects on which a stage sets witnesses that do not depend on each other side by side (two teachers' counts; the written tempo and the measured one), and its value says whether what they say holds. film_told is a film whose reader had been told what the profile says; it is written down and never counts as a second kind. No model is asked.",
            "subjects": dict(SUBJECTS), "kinds": dict(KINDS), "not_a_kind": NOT_A_KIND, "what_compares": COMPARED_BY, "counts": counts, "by_subject": by_subject,
            "known_by_words_alone": alone[:400], "dances": out}


def run(root="."):
    from .common import Report, jload, today
    from . import pairs as P, witness as W
    rep = Report("dossier")
    read_pairs = jload(os.path.join(root, P.STATE), {}) or {}
    docs = load_docs(root)
    cross = (jload(os.path.join(root, "public", "catalog", "crossref.json"), {}) or {}).get("dances") or {}
    canon = jload(os.path.join(root, "music_canon.json"), {}) or {}
    lessons, shows = _by_slug(os.path.join(root, "pedagogy", "videos")), _by_slug(os.path.join(root, "pedagogy", "performances"))
    dances = {}
    for slug, d in sorted(docs.items()):
        if d.get("state") not in SHOWN:
            continue
        rec = jload(os.path.join(root, RESULTS_DIR, slug + ".json"), {}) or {}
        texts = len({W.family(s["url"]) for s in W.listed(rec)}) or 1
        dances[slug] = (d.get("name") or slug, d.get("state"), entry(rec, lessons.get(slug) or (), shows.get(slug) or (), cross.get(slug), canon.get(slug) if isinstance(canon, dict) else None, texts, P.standing(read_pairs, slug)))
    obj = compute(dances)
    for k, v in obj["counts"].items():
        if isinstance(v, int):
            rep.inc(k, v)
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, OUT), obj, today()) else 0)
    return rep.finish()
