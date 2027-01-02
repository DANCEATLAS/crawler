"""Publish the QC-gated catalogue the website loads (served from raw.githubusercontent.com).

Inputs
  app_catalog.json        the website's current dataset (dw_app_v1; downloaded by `bootstrap`)
  hero_results.json       crawler hero picks (+ hero QC replacements)
  pipeline_state/hero_qc.json
  tutorial_results.json   crawler tutorial picks
  research_results/*.json + qc_results/*.json   researched profiles and their gates

Outputs (public/catalog/)
  dances.app.json   dw_app_v1 — same contract the app reads today, plus the new fields
  profiles_v2.json  rich sections / teaching / claims per slug (only research_gate == publish)
  stats.json        counts for the status page
  retired.json      slugs the app must hide (rejected after review)

Policy: nothing researched reaches the site unless QC says "publish"; a dance already
published by the app keeps its card text unless it was still "needs_curation".
Refuses to publish if the catalogue would shrink by more than 10 % (ALLOW_SHRINK=true overrides).
"""
import os, json
from collections import Counter
from .common import log, warn, norm, now_iso, jload, jsave, load_state, save_state, Report, PIPELINE_VERSION
from .catalog import load_app_catalog, NameIndex
from .taxonomy import country_lookup, FAMILIES
from .research import RESULTS_DIR, keep_to_the_sources, wrong_page, no_compositions, _name_words
from .qc import QC_DIR
from .sync import build_payload
from .footage import confirmed as footage_confirmed
from . import closed, restriction

WRONG_PAGE = "written from a page about something else"
PAGES_READ = "pages_read.json"          # what a reading said of the article a record was written from: {"pages": {slug: {"says": "about" | "wider" | "something_else", "url", "is", "read_by", "on", "why"}}}
HELD_BACK = ("teaching", "movement_profile", "adaptations")     # what the deep profile of a withheld dance never carries (the same keys the open door removes)
NOT_SHOWN = "The writer's list of steps is not shown: this profile's own sources do not describe the footwork. Steps are in the lessons that were watched, when there are any."


SECTIONS = ("origins_and_history", "how_it_is_danced", "music_and_instruments", "costume_and_setting", "occasions_and_meaning", "notable_figures", "regional_variants", "lineage")


def good_sections(deep):
    """The eight sections under their own names: a name a model misspelt ("how_in_is_danced", "costume-and_setting") is put
    under the name it meant when one is plainly nearest; True when something was renamed (26 December 2026)."""
    import difflib
    sec, changed = deep.get("sections") or {}, False
    for k in [k for k in sec if k not in SECTIONS]:
        near = difflib.get_close_matches(str(k).replace("-", "_"), SECTIONS, n=1, cutoff=0.8)
        if near and near[0] not in sec:
            sec[near[0]] = sec.pop(k)
            changed = True
    return changed


def honest_steps(deep):
    """A deep profile as it may be published (22 December 2026): where its own movement section says the footwork is not
    described in the sources, the list of "basic steps" and the ladder of lessons are the writer filling a gap, and they
    are not shown (the starting line does not count them either: pipeline/readiness.py, AR-2). True when something was taken out."""
    from .research import _said_not
    mv, teach, eb = deep.get("movement_profile") or {}, deep.get("teaching"), deep.get("episode_brief")
    if not _said_not(mv.get("footwork")):
        return False
    changed = False
    if isinstance(teach, dict) and "basic_steps" in teach:          # a list, or the empty list the stored record now holds: the reader is told why there is none
        deep["teaching"] = dict({k: v for k, v in teach.items() if k != "basic_steps"}, steps_not_shown=NOT_SHOWN)
        changed = True
    if isinstance(eb, dict) and "lesson_ladder" in eb:
        deep["episode_brief"] = {k: v for k, v in eb.items() if k != "lesson_ladder"}
        changed = True
    return changed

CATALOG_DIR = os.environ.get("CATALOG_DIR", "public/catalog")
SACRED_SLUGS = set()

def _flag(cc):
    if not cc or len(cc) != 2 or not cc.isalpha():
        return None
    return "".join(chr(0x1F1E6 + ord(c.upper()) - ord("A")) for c in cc)

HELD_FROM_RULE = 3      # of the film search (crawler.py, HERO_RULE): from this rule on a film is chosen with no figure of likes, views or comments


def film_is_held(h, e):
    """A dance's own film chosen under the rule of 1 January 2027 is shown only when the check that looks at it has passed it, that very film, with a
    picture of it seen by a model. Until that day a film was shown as soon as the crawl chose it and looked at afterwards; its likes stood for the look.
    A film chosen under the older rules is shown as before: it was on the page already."""
    h, e = h or {}, e or {}
    if not h.get("hero_video_youtube_id"):
        return False
    try:
        new_rule = int(h.get("rule") or 0) >= HELD_FROM_RULE
    except (TypeError, ValueError):
        new_rule = False
    return new_rule and not (e.get("hero") == h["hero_video_youtube_id"] and e.get("verdict") == "pass" and bool(e.get("vision")))


def attach_media(slug, style, heroes, hero_qc, tutorials, studied=None):
    """Attach crawler results after research has established the final sacred flags.

    Both original and discovered entries use this path. Restriction flags always
    remove teaching links, including links inherited from the bundled catalogue.
    """
    h = heroes.get(slug) or {}
    e = hero_qc.get(slug) or {}
    held = film_is_held(h, e)
    if held:
        pass        # chosen by its title alone and not yet looked at: the dance keeps what it had, and the film waits for the check (pipeline/hero_qc.py)
    elif h.get("hero_video_youtube_id"):
        style["hero_video_youtube_id"] = h["hero_video_youtube_id"]
        if h.get("video_stack"):
            style["video_stack"] = h["video_stack"]
        style["hero_source"] = "crawler:" + str(h.get("status") or "")
    elif e.get("remove_from_db"):
        style["hero_video_youtube_id"] = None
        if e.get("namesake"):   # the video showed another thing of the same name, and the stack was found by the same name
            style.pop("video_stack", None)
    if e and not held:
        style["hero_qc"] = {k: e.get(k) for k in ("verdict", "checked_at", "soft_fail")}
    t = tutorials.get(slug) or {}
    if style.get("_is_sacred") or style.get("is_sacred") or style.get(restriction.HELD):
        style.pop("tutorials", None)
    elif isinstance(t, dict) and t.get("lessons"):
        # a candidate lesson (found by title and engagement only) is shown once the video study confirmed it teaches
        # this dance; a lesson the study rejected is never shown
        seen = studied or {}
        shown = [l for l in t["lessons"] if seen.get(l.get("youtube_id")) != "not_a_lesson"
                 and (l.get("lesson_status") != "candidate" or seen.get(l.get("youtube_id")) == "ok")]
        if shown:
            style["tutorials"] = shown
        else:
            style.pop("tutorials", None)
    # 22 December 2026 (pipeline/closed.py): a lesson on a card is its film, title, teacher, level and state, and nothing
    # counted or copied from the comments under it; a film in the stack carries no score; no title carries a telephone
    # number or an address for mail. This holds for the lessons and films the bundled catalogue brought with it as well.
    if isinstance(style.get("tutorials"), list):
        style["tutorials"] = [closed.card_lesson(l) for l in style["tutorials"]]
    if isinstance(style.get("video_stack"), list):
        style["video_stack"] = [closed.film(v) for v in style["video_stack"]]

def run(include_review=False):
    rep = Report("build")
    app = {s["slug"]: dict(s) for s in load_app_catalog()}
    if not app:
        rep.error("app_catalog.json missing — run bootstrap first"); return rep.finish()
    swept = closed.sweep(".")      # before anything is read: the stored files are cleaned of what the crawl of earlier days kept (22 December 2026)
    heroes = jload("hero_results.json", {}) or {}
    hq = load_state("hero_qc.json", {})
    tutorials = jload("tutorial_results.json", {}) or {}
    import glob
    studied = {os.path.basename(f)[:-5]: (jload(f, {}) or {}).get("status") for f in glob.glob(os.path.join("pedagogy", "videos", "*.json"))}
    qindex = load_state("qc_index.json", {})
    fchecks = load_state("footage_checks.json", {}) or {}   # which reference clips were read and found to show the dance (pipeline/footage.py)
    styles = {}
    v2 = {}
    retired = []
    counters = Counter()
    for name, n in swept.items():
        counters["cleaned_rows_" + name.replace(".json", "")] = n
    audit = load_state("audit.json", {})
    gone = {k: v for k, v in audit.items() if v.get("decision") in ("retire", "merge")}
    # 1. existing app dances
    for slug, s in app.items():
        if slug in gone:
            retired.append({"slug": slug, "reason": gone[slug].get("reason"), "merged_into": gone[slug].get("into")}); counters["retired_by_audit"] += 1
            continue
        st = dict(s)
        # aliases of entries merged into this one
        for other, g in gone.items():
            if g.get("into") == slug and other in app:
                for a in [app[other].get("name")] + list(app[other].get("aliases") or []):
                    if a and norm(a) != norm(st.get("name") or "") and norm(a) not in {norm(x) for x in (st.get("aliases") or [])}:
                        st["aliases"] = list(st.get("aliases") or []) + [a]
        styles[slug] = st
    # 2. researched profiles (existing or new)
    own, readings = {}, load_state(restriction.STATE, {}) or {}       # what each entry earns alone about its teaching, and the readings it rests on
    wrong, qindex_changed, today_iso = {}, False, now_iso()[:10]
    wrong_before = load_state("wrong_pages.json", {}) or {}
    refused = load_state("refused_pages.json", {}) or {}                  # lasting: a page refused for a dance stays refused for it
    refused_changed, to_read = False, {}
    # 1 January 2027 (the gap G26): 219 records are written from an article whose title shares no word with the dance's name, and the rule names
    # only persons and works. "A reading decides, not a rule": this is where a reading is kept. A session wrote the first by name (a dance of Peru
    # joined to the item of a festival in Bolivia, and standing on the starting line); two readers of the night are to write here too. A reading
    # holds for the page it read: a record written again from another page is read anew.
    readings_of_pages = (load_state(PAGES_READ, {}) or {}).get("pages") or {}
    # every researched record, published or not: what a writer composed from nothing is taken out of it (J62), and the article
    # it was written from is looked at (J63)
    for path in sorted(glob.glob(os.path.join(RESULTS_DIR, "*.json"))):
        rec = jload(path)
        if not isinstance(rec, dict):
            continue
        slug = rec.get("slug") or os.path.basename(path)[:-5]
        if isinstance(rec.get("profile"), dict):
            # a profile written before 22 December 2026 is held to what the writer may not fill (pipeline/research.py, rule 13):
            # no steps where its sources do not describe the footwork, none at all for a dance it calls sacred; and since
            # 26 December no profile keeps what a writer composed from nothing
            a, b = keep_to_the_sources(rec["profile"]), no_compositions(rec["profile"])
            if a:
                counters["research_records_held_to_their_sources"] += 1
            if b:
                counters["records_whose_compositions_were_taken_out"] += 1
            if a or b:
                jsave(path, rec)
        other = wrong_page(rec)
        page_now = (((rec.get("evidence") or {}).get("wikipedia") or {}) if isinstance(rec.get("evidence"), dict) else {}) or {}
        read = readings_of_pages.get(slug) if isinstance(readings_of_pages.get(slug), dict) else None
        read = read if read and read.get("url") and read.get("url") == page_now.get("url") else None
        if not other and read and read.get("says") == "something_else":
            other = {"title": page_now.get("title"), "url": page_now.get("url"), "qid": page_now.get("qid"), "is": read.get("is") or "another subject", "read_by": read.get("read_by")}
            counters["written_from_a_page_a_reading_called_another_subject"] += 1
        if other:
            wrong[slug] = dict(other, name=rec.get("name"), found=(wrong_before.get(slug) or {}).get("found") or today_iso)
            counters["written_from_a_page_about_something_else"] += 1
            had = list(refused.get(slug) or [])
            now_ = had + [u for u in (other.get("url"), other.get("title"), other.get("qid")) if u and u not in had]
            if now_ != had:
                refused[slug], refused_changed = now_, True
        else:
            title = (((rec.get("evidence") or {}).get("wikipedia") or {}).get("title")) if isinstance(rec.get("evidence"), dict) else None
            prof = rec.get("profile") if isinstance(rec.get("profile"), dict) else {}
            names = [rec.get("name"), slug.replace("-", " ")] + [a for a in (prof.get("aliases") or []) if isinstance(a, str)][:8]
            if title and not (_name_words(title) & set().union(*[_name_words(n) for n in names if n])) and not (read and read.get("says") in ("about", "wider")):
                to_read[slug] = {"name": rec.get("name"), "title": title, "url": ((rec.get("evidence") or {}).get("wikipedia") or {}).get("url")}
    counters["pages_a_rule_cannot_judge_waiting_for_a_reading"] = len(to_read)
    read_open = set()                                                 # entries whose profile, as it stands, two readers read as open: the family's hold ends for these
    for slug, q in qindex.items():
        gate = q.get("publish_gate")
        rec = jload(os.path.join(RESULTS_DIR, slug + ".json"))
        qc = jload(os.path.join(QC_DIR, slug + ".json"))
        if not rec or not qc:
            continue
        # a profile written from the article of a person, a song, an album or an award is not a profile of this dance: it is
        # not published, whatever its judge said, and the research writes it again with that page refused (26 December 2026, J63)
        if slug in wrong:
            counters["published_gate_closed_for_a_page_about_something_else"] += 1
            if q.get("held_for") != WRONG_PAGE:
                q["gate_before"], q["publish_gate"], q["held_for"], qindex_changed = q.get("publish_gate"), "reject", WRONG_PAGE, True
            gate, qc = "reject", dict(qc, publish_gate="reject", reasons=list(qc.get("reasons") or []) + [WRONG_PAGE])
        elif q.get("held_for") == WRONG_PAGE:        # written again from another page, or the rule no longer names it: the judge's own gate stands again
            q.pop("held_for", None)
            q["publish_gate"] = q.pop("gate_before", None) or q.get("publish_gate")
            gate, qindex_changed = q.get("publish_gate"), True
        p = rec.get("profile") or {}
        existing = styles.get(slug)
        if slug in gone:
            continue
        if existing is None and gate == "reject":
            counters["new_rejected_hidden"] += 1; continue
        if existing is None and gate == "review" and not include_review:
            counters["new_review_hidden"] += 1; continue
        if existing is not None and gate == "reject":
            counters["existing_research_rejected"] += 1
        payload = build_payload(rec, qc, {"tier": (existing or {}).get("tier"), "profile": (existing or {}).get("profile"), "publish_gate": (existing or {}).get("publish_gate"),
                                          "era": (existing or {}).get("era"), "country": (existing or {}).get("country"), "country_code": (existing or {}).get("country_code"),
                                          "region": (existing or {}).get("region"), "wikipedia_url": (existing or {}).get("wikipedia_url"), "wikidata_qid": (existing or {}).get("wikidata_qid"),
                                          "lat": (existing or {}).get("lat"), "form_id": (existing or {}).get("family"), "is_sacred": (existing or {}).get("_is_sacred")} if existing is not None else None)
        if existing is None:
            iso, region_guess = country_lookup(p.get("country") or "")
            st = {"slug": slug, "name": p.get("name") or rec.get("name") or slug, "country": p.get("country"), "country_code": rec.get("country_code") or iso,
                  "region": rec.get("region") or region_guess, "family": rec.get("family"), "flag_emoji": _flag(rec.get("country_code") or iso), "era": p.get("era"),
                  "tagline": p.get("tagline"), "profile": p.get("profile"), "insight": p.get("insight"), "aliases": p.get("aliases") or [], "related": p.get("related") or [],
                  "sources": rec.get("sources") or [], "wikipedia_url": rec.get("wikipedia_url"), "wikidata_qid": rec.get("wikidata_qid"), "unesco": bool(p.get("unesco") or rec.get("unesco_ref")),
                  "hero_video_youtube_id": (heroes.get(slug) or {}).get("hero_video_youtube_id"), "video_stack": (heroes.get(slug) or {}).get("video_stack") or [],
                  "image_significance": None, "lat": (rec.get("coords") or {}).get("lat"), "lng": (rec.get("coords") or {}).get("lng"),
                  "tier": "content_ready" if gate == "publish" else "needs_curation", "publish_gate": "publish" if gate == "publish" else "review",
                  "_is_sacred": bool(qc.get("is_sacred")), "is_sacred": bool(qc.get("is_sacred")), "updated_at": rec.get("researched_at", "")[:10], "origin": "pipeline"}
            counters["new_" + gate] += 1
        else:
            st = existing
            counters["existing_" + gate] += 1
        # a country or region that the research corrected (sync.build_payload): the old catalogue's word is kept beside it
        for k in ("country", "region"):
            if existing is not None and payload.get(k) and existing.get(k) and norm(str(existing[k])) != norm(str(payload[k])):
                st[k + "_before_research"] = existing[k]
                counters[k + "_corrected"] += 1
        # apply additive payload (no hero fields in payload)
        for k, v in payload.items():
            if k in ("research", "qc"):  # keep heavy stuff out of the app contract; it goes to profiles_v2 / qc_results
                continue
            if k == "form_id":
                st["family"] = v; continue
            st[k] = v
        st["research_gate"] = gate
        if gate == "publish":
            st["sources"] = list(dict.fromkeys(list(st.get("sources") or []) + list(rec.get("sources") or [])))
            merged_aliases = list(st.get("aliases") or [])
            for a in (p.get("aliases") or []):
                if a and norm(a) not in {norm(x) for x in merged_aliases} and norm(a) != norm(st.get("name") or ""):
                    merged_aliases.append(a)
            st["aliases"] = merged_aliases[:20]
            if not st.get("flag_emoji") and st.get("country_code"):
                st["flag_emoji"] = _flag(st["country_code"])
            v2[slug] = {"sections": p.get("sections"), "teaching": p.get("teaching"), "claims": [{"text": c.get("text"), "source": c.get("source")} for c in (rec.get("claims") or []) if c.get("supported")][:60],
                        "citation": rec.get("citation"), "albums": [a for a in (rec.get("albums") or []) if norm(a.get("title") or "") not in {norm(t) for t in ((qc.get("judge") or {}).get("album_doubt") or []) if isinstance(t, str)}],
                        "images": rec.get("images"), "gaps": p.get("gaps"), "confidence": p.get("confidence"),
                        "music_profile": p.get("music_profile"), "movement_profile": p.get("movement_profile"), "episode_brief": p.get("episode_brief"),
                        "connections": p.get("connections"), "movie_ready": bool(rec.get("movie_ready")), "schema": rec.get("schema"),
                        "tradition_status": p.get("tradition_status"), "adaptations": p.get("adaptations"), "footage": footage_confirmed(slug, rec, fchecks),
                        "researched_at": rec.get("researched_at"), "qc_score": qc.get("qc_score")}
            st["movie_ready"] = bool(rec.get("movie_ready"))
            if p.get("tradition_status"):
                st["tradition_status"] = p.get("tradition_status")
        styles[slug] = st
        own[slug] = restriction.own_ruling(st, rec, q, readings.get(slug))
        if restriction.verdict(readings.get(slug), rec) == "open":
            read_open.add(slug)
    # One dance, one ruling (22 December 2026, pipeline/restriction.py). Whether teaching is withheld is decided here,
    # for the whole catalogue at once, and written on the entry: every later stage reads it there. Until this day each
    # entry was ruled on alone, so one dance could be withheld under one entry and taught under another, and the older
    # single file of deep profiles listed the steps of 324 of the 356 dances whose teaching the door withheld.
    for slug, st in styles.items():
        if slug not in own:
            own[slug] = restriction.own_ruling(st, None, None, readings.get(slug))
    held = restriction.holds(styles, own, readings, read_open)
    save_state("read_as_open.json", sorted(s for s in read_open if s not in held))      # the crawl is told: one ruling (26 December 2026, J64)
    for slug, st in styles.items():
        if slug in held:
            st[restriction.HELD] = held[slug]
        else:
            st.pop(restriction.HELD, None)
        if st.get("family") == restriction.FAMILY and slug in read_open and slug not in held:
            st["read_open"] = True                                    # filed under ritual and sacred, read as open: the door's own count does not take it for a slip
            counters["ritual_and_sacred_read_as_open"] += 1
        else:
            st.pop("read_open", None)
        if slug in v2 and restriction.withheld(st):
            for k in HELD_BACK:
                v2[slug].pop(k, None)
            if isinstance(v2[slug].get("episode_brief"), dict):
                v2[slug]["episode_brief"] = {k: v for k, v in v2[slug]["episode_brief"].items() if k not in ("lesson_ladder", "instructor_persona")}
            counters["deep_profile_teaching_withheld"] += 1
        elif slug in v2 and honest_steps(v2[slug]):
            counters["deep_profile_steps_not_shown"] += 1
        if slug in v2:
            deep = v2[slug]
            eb = deep.get("episode_brief")
            composed = False
            if isinstance(eb, dict) and ("lesson_ladder" in eb or "instructor_persona" in eb):
                deep["episode_brief"] = {k: v for k, v in eb.items() if k not in ("lesson_ladder", "instructor_persona")}
                composed = True
            if deep.pop("adaptations", None) is not None:
                composed = True
            if composed:        # what a writer composed from nothing is shown for no dance (26 December 2026, J62)
                counters["deep_profile_compositions_not_shown"] += 1
            if isinstance(deep.get("sections"), dict) and good_sections(deep):
                counters["deep_profile_section_names_corrected"] += 1
    for why in restriction.ORDER:
        counters["teaching_held_" + why] = sum(1 for h in held.values() if h.get("why") == why)
    # the working record of a dance that is held back for any reason keeps no step list either, and what the repository
    # still holds of its lessons is set aside (26 December 2026, J61)
    for slug in sorted(held):
        path = os.path.join(RESULTS_DIR, slug + ".json")
        rec = jload(path)
        if isinstance(rec, dict) and isinstance(rec.get("profile"), dict) and keep_to_the_sources(rec["profile"], withheld=True):
            jsave(path, rec)
            counters["records_of_withheld_dances_held_to_the_rule"] += 1
    try:
        for k, n in closed.set_aside_for_withheld(".", set(held)).items():
            if n:
                counters["withheld_" + k] += n
    except Exception as e:
        warn("set aside for withheld dances", e)
    save_state("wrong_pages.json", wrong)
    if refused_changed:
        save_state("refused_pages.json", refused)
    # the title shares no word with the dance's name and no rule can say what the article is about: these wait for a reading
    save_state("pages_to_read.json", {"what_this_is": "Records whose article's title shares no word with the dance's name, and which the rule about persons and works "
                                                      "does not name. Most are wider articles that cover the dance; some are articles of another dance. A reading decides, not a rule.",
                                      "count": len(to_read), "pages": to_read})
    if qindex_changed:
        save_state("qc_index.json", qindex)
    try:        # a dance held back tonight has no pattern of its own in the study's file when the door looks (26 December 2026, J57)
        from . import pedagogy
        counters["patterns_of_withheld_dances_taken_out"] = pedagogy.leave_out(set(held))
    except Exception as e:
        warn("patterns of withheld dances", e)
    # Final pass: new and original entries receive the same media treatment.
    for slug, st in styles.items():
        attach_media(slug, st, heroes, hq, tutorials, studied)
        counters["films_held_until_looked_at"] += 1 if film_is_held(heroes.get(slug), hq.get(slug)) else 0
    # retired: existing app dances whose research+QC concluded duplicate/reject AND judge says reject (conservative: only explicit duplicates)
    for slug, q in qindex.items():
        qc = jload(os.path.join(QC_DIR, slug + ".json")) or {}
        d = qc.get("duplicate_of")
        if d and slug in app and qc.get("publish_gate") == "reject":
            retired.append({"slug": slug, "duplicate_of": d.get("slug"), "score": d.get("score")})
    # resolve related names -> slugs where possible (app uses names today; keep names, add related_slugs)
    idx = NameIndex([{"slug": s, "name": st.get("name"), "aliases": st.get("aliases") or []} for s, st in styles.items()])
    for slug, st in styles.items():
        rs = []
        for r in (st.get("related") or [])[:14]:
            name = r.get("name") if isinstance(r, dict) else r
            f, sc = idx.find(name or "", threshold=0.93)
            if f and f != slug and f not in rs:
                rs.append(f)
        st["related_slugs"] = rs
    # shrink guard
    prev = jload(os.path.join(CATALOG_DIR, "stats.json"), {}) or {}
    prev_n = int(prev.get("count") or 0)
    if prev_n and len(styles) < 0.9 * prev_n and os.environ.get("ALLOW_SHRINK") != "true":
        rep.error(f"refusing to publish: catalogue would shrink {prev_n} -> {len(styles)}"); return rep.finish()
    gen = now_iso()
    jsave(os.path.join(CATALOG_DIR, "dances.app.json"), {"contract": "dw_app_v1", "count": len(styles), "generated_at": gen, "pipeline": PIPELINE_VERSION, "styles": styles})
    jsave(os.path.join(CATALOG_DIR, "profiles_v2.json"), {"schema": "dw_profiles_v2", "count": len(v2), "generated_at": gen, "profiles": v2})
    jsave(os.path.join(CATALOG_DIR, "retired.json"), {"generated_at": gen, "retired": retired})
    stats = {"generated_at": gen, "count": len(styles), "with_hero": sum(1 for s in styles.values() if s.get("hero_video_youtube_id")),
             "hero_qc_pass": sum(1 for s in styles.values() if (s.get("hero_qc") or {}).get("verdict") == "pass"),
             "deep_profiles": len(v2), "movie_ready": sum(1 for v in v2.values() if v.get("movie_ready")),
             "with_albums": sum(1 for s in styles.values() if s.get("albums")), "with_images": sum(1 for s in styles.values() if s.get("images")),
             "with_tutorials": sum(1 for s in styles.values() if s.get("tutorials")), "content_ready": sum(1 for s in styles.values() if s.get("tier") == "content_ready"),
             "new_from_pipeline": sum(1 for s in styles.values() if s.get("origin") == "pipeline"), "retired": len(retired), "counters": dict(counters), "pipeline": PIPELINE_VERSION,
             "research_gates": dict(Counter(s.get("research_gate") or "unreviewed" for s in styles.values()))}
    jsave(os.path.join(CATALOG_DIR, "stats.json"), stats)
    for k, v in counters.items():
        rep.inc(k, v)
    rep.note(f"catalogue built: {stats}")
    return rep.finish()

def regen_dance_list():
    """Hand every catalogue dance (incl. new ones) to the crawler; reset slugs whose hero was removed."""
    cat = jload(os.path.join(CATALOG_DIR, "dances.app.json"), {}) or {}
    styles = cat.get("styles") or {}
    if not styles:
        warn("no catalogue to build dance_list from"); return 0
    cache = jload("crawler_cache.json", {}) or {}
    hq = load_state("hero_qc.json", {})
    read_open = set(load_state("read_as_open.json", []) or [])
    rows, reset = [], 0
    for slug, s in sorted(styles.items()):
        # "has a hero" means a video that did not fail the check. Until 30 November 2026 a failed video still counted, so the
        # crawl never looked again for the 222 dances whose video had failed with no passing challenger (157 of their pages
        # still carried the failed video), although the check had taken them out of the crawl's cache for exactly that.
        has_hero = bool(s.get("hero_video_youtube_id")) and (s.get("hero_qc") or {}).get("verdict") != "fail"
        rows.append({"slug": slug, "name": s.get("name") or slug, "aliases": [a for a in (s.get("aliases") or []) if isinstance(a, str)][:8],
                     "wikipedia": s.get("wikipedia_url") or "", "country": s.get("country") or "", "publish": s.get("publish_gate") != "reject",
                     "has_hero": has_hero, "is_sacred": bool(s.get("_is_sacred") or s.get("is_sacred")),
                     # one ruling (26 December 2026, J64): the crawl looked for no lesson of 45 dances on a list typed into it
                     # in November, 8 of which the catalogue has since read as open and teaches; and it looked for lessons of
                     # 46 dances the catalogue holds back for their family, their twin, or because nobody has read them yet
                     "ruled": "held" if s.get(restriction.HELD) else "open" if slug in read_open else None})
        if not has_hero and (hq.get(slug) or {}).get("remove_from_db") and slug in cache:
            cache.pop(slug, None); reset += 1
    jsave("dance_list.json", rows)
    if reset:
        jsave("crawler_cache.json", cache)
    log(f"dance_list.json: {len(rows)} entries, {sum(1 for r in rows if not r['has_hero'])} without hero, cache reset {reset}")
    return len(rows)

def bootstrap():
    """Make sure app_catalog.json exists (download from the app when missing)."""
    from .catalog import APP_CATALOG
    if os.path.exists(APP_CATALOG):
        return True
    url = os.environ.get("APP_CATALOG_URL", "").strip()
    if not url:
        warn("app_catalog.json missing and APP_CATALOG_URL not set"); return False
    try:
        from .common import http
        st, txt, _ = http(url, timeout=120)
        j = json.loads(txt)
        n = len(j.get("styles") or {}) if isinstance(j, dict) else len(j)
        if n < 500:
            warn("downloaded catalogue looks wrong", n); return False
        open(APP_CATALOG, "w", encoding="utf-8").write(txt)
        log(f"bootstrap: downloaded app catalogue ({n} styles)")
        return True
    except Exception as e:
        warn("bootstrap download failed", e); return False
