"""Offline self-test (no network, no secrets). Run: python -m pipeline.run selftest"""
import json
from .common import norm, slugify, similarity, LLM
from .catalog import NameIndex, completeness
from .research import verify_claims
from .qc import deterministic_gates, decide
from .sync import build_payload
from .hero_qc import check_video
from .taxonomy import country_lookup, sacred_hint

class kept:
    """A file left as it was: `with kept(path): ...` puts back what the file held before, or removes it if it was not there.

    The tests run stages on folders of their own, and every such run still leaves its record in the real record of runs
    (Report.finish writes it where the pipeline keeps its state). Found on 13 December 2026 by reading the checklist's first real
    run by eye: 48 of the 400 records in pipeline_state/runs.json had been written by tests that day, 8 of them with errors, and
    the last record of the stages redteam, person and music_orders was a test's. Whoever reads the record (the machine room, the
    weekly e-mail, the health check, the checklist) must find real runs in it and nothing else."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        try:
            with open(self.path, "rb") as fh:
                self.before = fh.read()
        except OSError:
            self.before = None
        return self

    def __exit__(self, *exc):
        import os
        if self.before is None:
            if os.path.exists(self.path):
                os.remove(self.path)
        else:
            with open(self.path, "wb") as fh:
                fh.write(self.before)
        return False


def run():
    from .common import state_path
    with kept(state_path("runs.json")):
        return _run()


def _run():
    fails = []
    def check(name, cond, detail=""):
        print(("ok   " if cond else "FAIL ") + name + ("" if cond else "  " + str(detail)))
        if not cond:
            fails.append(name)
    # text utils
    check("norm accents", norm("Bharatanāṭyam  (dance)") == "bharatanatyam dance", norm("Bharatanāṭyam  (dance)"))
    check("slugify", slugify("Són Cubano!") == "son-cubano", slugify("Són Cubano!"))
    check("country lookup", country_lookup("Côte d'Ivoire") == ("CI", "Africa"), country_lookup("Côte d'Ivoire"))
    check("country lookup multi", country_lookup("Lebanon, Syria")[0] == "LB")
    # index + duplicates
    cat = [{"slug": "tango", "name": "Tango", "aliases": ["tango argentino"]}, {"slug": "son-cubano", "name": "Son Cubano", "aliases": ["son"]}, {"slug": "hora-israeli", "name": "Hora (Israeli)", "aliases": []}]
    idx = NameIndex(cat)
    check("index exact alias", idx.find("Tango Argentino")[0] == "tango")
    check("index fuzzy", idx.find("Son cubano dance")[0] in ("son-cubano",) or idx.find("Son Cubanos")[0] == "son-cubano", idx.find("Son Cubanos"))
    check("index miss", idx.find("Kecak")[0] is None)
    # claims verification
    ev = {"wikipedia": {"url": "https://en.wikipedia.org/wiki/Tango", "text": "Tango is a partner dance and social dance that originated in the 1880s along the Río de la Plata, the natural border between Argentina and Uruguay."}}
    claims = [{"text": "Tango began in the 1880s on the Río de la Plata.", "source": "https://en.wikipedia.org/wiki/Tango", "quote": "originated in the 1880s along the Río de la Plata"},
              {"text": "It was invented in Paris.", "source": "https://en.wikipedia.org/wiki/Tango", "quote": "the dance was invented in Paris by French nobles"}]
    vc, st = verify_claims(claims, ev)
    check("claims verified", vc[0]["supported"] and not vc[1]["supported"] and st["rate"] == 0.5, st)
    # QC gates on a good synthetic record
    long = ("Tango took shape in the port districts of Buenos Aires and Montevideo in the 1880s. " * 25).strip()
    rec = {"slug": "tango", "profile": {"name": "Tango", "tagline": "Close-embrace dance born on the Río de la Plata.",
           "insight": "In 1913 Paris went tango-mad: the dance crossed from the Buenos Aires waterfront to the ballrooms of Europe within a single season.",
           "profile": "Tango is a partner dance that began along the Río de la Plata in the 1880s, danced in a close embrace with improvised walking steps to bandoneón-led orchestras.",
           "profile_long": long, "sections": {"origins_and_history": long[:400], "how_it_is_danced": long[:400], "music_and_instruments": long[:300], "occasions_and_meaning": long[:300]},
           "country": "Argentina", "aliases": ["tango argentino"], "is_sacred": False},
           "citation": {"claims": 8, "supported": 7, "rate": 0.875}, "sources": ["https://en.wikipedia.org/wiki/Tango", "https://www.wikidata.org/wiki/Q1"], "wikipedia_url": "https://en.wikipedia.org/wiki/Tango",
           "region": "South America", "country_code": "AR"}
    gates, dup, sacred = deterministic_gates(rec, idx, {d["slug"]: d for d in cat})
    bad = [g["gate"] for g in gates if not g["ok"]]
    check("gates pass on good record", not bad, bad)
    jd = {"accuracy": 9, "respect": 9, "specificity": 8, "teaching_value": 7, "insight_ok": True, "verdict": "publish", "factual_doubt": []}
    gate, score, reasons = decide(gates, jd, dup, sacred)
    check("decision publish", gate == "publish" and score > 7.5, (gate, score, reasons))
    gate2, _, _ = decide(gates, None, dup, sacred)
    check("decision review without judge", gate2 == "review")
    rec_bad = json.loads(json.dumps(rec)); rec_bad["citation"] = {"claims": 3, "supported": 1, "rate": 0.33}; rec_bad["profile"]["profile_long"] += " As an AI I cannot verify this."
    g3, d3, s3 = deterministic_gates(rec_bad, idx, {})
    gate3, _, r3 = decide(g3, jd, d3, s3)
    check("decision reject on AI tells", gate3 == "reject", (gate3, r3))
    # new candidate duplicate of existing
    rec_dup = json.loads(json.dumps(rec)); rec_dup["slug"] = "tango-argentino"
    g4, d4, _ = deterministic_gates(rec_dup, idx, {d["slug"]: d for d in cat})
    check("duplicate detected", d4 and d4["slug"] == "tango", d4)
    # sacred cue
    sh, cues = sacred_hint("A sacred temple ritual performed by priests as an offering to the deity")
    check("sacred cue", sh, cues)
    # sync payload: existing content_ready keeps card text; needs_curation upgrades
    qc = {"publish_gate": "publish", "qc_score": 8.2, "reasons": [], "gates": gates, "judge": jd, "qc_at": "2026-10-26T00:00:00Z", "is_sacred": False}
    p1 = build_payload(rec, qc, {"tier": "content_ready", "profile": "x", "era": "1880s"})
    check("no overwrite of curated card", "tagline" not in p1 and "profile_long" in p1 and "research" in p1, list(p1))
    p2 = build_payload(rec, qc, {"tier": "needs_curation", "profile": ""})
    check("upgrade thin entry", p2.get("tagline") and p2.get("tier") == "content_ready" and p2.get("region") == "South America", {k: p2.get(k) for k in ("tagline", "tier", "region")})
    # completeness ordering
    c1 = completeness({"slug": "a", "profile": "x" * 3000, "insight": "i", "hero_video_youtube_id": "v", "albums": [1, 2, 3], "images": [1, 2], "sources": ["a", "b"], "wikipedia_url": "w", "country": "c", "region": "r"})
    c2 = completeness({"slug": "b", "profile": "short"})
    check("completeness ordering", c1 > c2, (c1, c2))
    # hero checks without vision
    meta = {"v1": {"title": "Tango performance at the milonga", "channel": "Milonga TV", "desc": "", "category": "22", "live": "none", "tags": [], "duration": 180, "hd": True, "dimension": "2d", "embeddable": True, "privacy": "public", "views": 1000, "likes": 50, "thumb": None},
            "v2": {"title": "Tango (Official Music Video)", "channel": "Vevo", "desc": "", "category": "10", "live": "none", "tags": [], "duration": 200, "hd": True, "dimension": "2d", "embeddable": True, "privacy": "public", "views": 1000, "likes": 50, "thumb": None}}
    llm = LLM(); llm.dry = True
    r1 = check_video("v1", {"name": "Tango", "aliases": []}, meta, llm, use_vision=False)
    r2 = check_video("v2", {"name": "Tango", "aliases": []}, meta, llm, use_vision=False)
    r3 = check_video("v3", {"name": "Tango", "aliases": []}, meta, llm, use_vision=False)
    check("hero pass", r1["verdict"] == "pass", r1)
    check("hero music video fails", r2["verdict"] == "fail", r2)
    check("hero missing fails", r3["verdict"] == "fail", r3)
    print("SELFTEST", "PASSED" if not fails else "FAILED: " + ", ".join(fails))
    # episode packs and the teaching playbook (movie phase)
    try:
        from .episodes import build_pack, render_md as _epmd, verify_polish
        from .pedagogy import render_playbook, _aggregate
        rec = {"slug": "test-dance", "name": "Test Dance", "researched_at": "2026-11-03T00:00:00Z", "citation": {"claims": 5, "supported": 5}, "sources": ["https://en.wikipedia.org/wiki/Test"],
               "images": [{"url": "u1", "thumb": "t1", "attribution": "a", "license": "CC BY-SA 4.0"}] * 3, "footage": [{"url": "f1", "title": "Test Dance 1950", "license": "CC BY"}],
               "albums": [{"title": "Album", "artist": "Band", "year": "1960"}], "region": "Europe",
               "profile": {"name": "Test Dance", "country": "Testland", "era": "19th century", "insight": "A hook with a year 1880 in it for the cold open.", "tagline": "tag", "aliases": ["Tanz"],
                           "sections": {k: "This is a long enough section sentence about the dance. It continues with Dr. Smith of St. Louis in 1880. A third sentence ends it." for k in ("origins_and_history", "how_it_is_danced", "music_and_instruments", "costume_and_setting", "occasions_and_meaning", "notable_figures", "regional_variants", "lineage")},
                           "teaching": {"basic_steps": ["Step forward on the left foot on count one", "Close the right foot on count two", "Step back on three", "Close on four", "Turn a quarter on five and six"]},
                           "music_profile": {"tempo_bpm": "about 120 bpm", "meter": "2/4 time signature", "rhythm_pattern": "oompah with syncopation on the and", "instruments": ["banjo", "violin"], "sound_description": "A bright march with a bouncing oompah bass under syncopated melody lines."},
                           "movement_profile": {"posture": "Upright torso, chest lifted, weight slightly forward over the balls of the feet.", "footwork": "Walk on counts 1-2-3-4 with a kick on 4, strut on 5-6-7-8.", "arms_and_hands": "Arms swing freely from the shoulder, elbows soft.", "formation_and_space": "Couples in a procession around the room.", "signature_moves": [{"name": "The Strut", "description": "A high step with the knee lifted."}, {"name": "The Kick", "description": "A low kick on count four."}], "what_to_avoid": "Do not lock the knees or lean back from the waist.", "difficulty": "beginner"},
                           "episode_brief": {"title_hook": "The dance that won the cake", "logline": "A walk that became a strut.", "beats": ["a", "b", "c", "d", "e"], "lesson_ladder": [{"level": "Beginner", "goal": "walk the basic in time", "drills": ["walk and count", "add the kick"]}, {"level": "Intermediate", "goal": "add the strut"}, {"level": "Advanced", "goal": "dance it with a partner"}], "instructor_persona": "A precise vernacular jazz dancer.", "music_cue": "bright 2/4"},
                           "connections": [{"name": "Ragtime", "relation": "sibling", "note": "shares the music."}, {"name": "Lindy Hop", "relation": "descendant"}], "tradition_status": "revived", "is_sacred": False,
                           "adaptations": {"seniors": {"seated_version": "Seated: tap the counts with the feet and swing the arms.", "counts": "1-2-3-4"}, "children": {"game_version": "Walk-freeze game: freeze on count 8.", "counts": "1-8"}, "derived": True}}}
        pack = build_pack(rec, {"qc_score": 9.9, "is_sacred": False}, {"hero_video_youtube_id": "abc", "hero_qc": {"verdict": "pass"}}, {})
        check("episode pack complete", pack["status"] == "complete" and not pack["gaps"], pack["gaps"])
        check("episode pack scenes", len(pack["episode_1"]["scenes"]) == 10 and len(pack["chapters"]) == 3 and all(len(c["scenes"]) == 9 for c in pack["chapters"]))
        check("episode tempo parsed", pack["music_brief"]["tempo_bpm"] == 120 and pack["music_brief"]["meter"] == "2/4", pack["music_brief"].get("meter"))
        check("episode sentences keep initials", any("Dr. Smith of St. Louis" in n for n in pack["episode_1"]["scenes"][1]["narration"]), pack["episode_1"]["scenes"][1]["narration"])
        md = _epmd(pack)
        check("episode markdown", "## Episode 1" in md and "## Chapter 3" in md and "Music brief" in md and "Narrator's wardrobe" in md)
        check("narrator dressed from sources", pack["visual_brief"]["wardrobe"]["dress_the_narrator"] is True and not pack["visual_brief"]["wardrobe"]["restricted_attire"])
        kept = verify_polish(pack, {"episode_1": [{"code": "hook", "narration": ["In 1880 a walk became a strut."]}, {"code": "where", "narration": ["Founded by Napoleon in 1799."]}]}, rec)
        check("polish verified (keeps true, drops invented)", kept == 1 and pack["episode_1"]["scenes"][0]["narration"] == ["In 1880 a walk became a strut."] and "Napoleon" not in " ".join(pack["episode_1"]["scenes"][1]["narration"]), kept)
        sacred = dict(rec); sacred["profile"] = dict(rec["profile"], is_sacred=True, sacred_note="Restricted to initiates; we do not teach it.")
        sp = build_pack(sacred, {}, {}, {})
        check("sacred pack withholds chapters", sp["status"] == "withheld-chapters" and not sp["chapters"] and "Restricted" in " ".join(sp["episode_1"]["scenes"][8]["narration"]))
        check("sacred pack keeps the narrator in neutral dress", sp["visual_brief"]["wardrobe"]["restricted_attire"] is True and not sp["visual_brief"]["wardrobe"]["dress_the_narrator"])
        agg = _aggregate([{"status": "ok", "slug": "a", "dance": "A", "youtube_id": "x", "extraction": {"counting_scheme": "5-6-7-8", "cues": ["and one", "from the top"], "common_mistakes": ["rushing the count"], "absorbability": {"what_works": ["slow first"], "what_hinders": []}, "demonstration": {"angles": ["front", "back"], "tempo_progression": ["slow", "full"], "repetitions_per_step": 3}, "lesson_structure": [{"t": "0:00", "segment": "intro"}, {"t": "1:00", "segment": "breakdown"}, {"t": "4:00", "segment": "music_practice"}], "quotes": [{"t": "0:10", "text": "hi"}]}}])
        check("pedagogy aggregate", agg["videos"] == 1 and agg["counting"] == "5-6-7-8" and agg["segment_order"] == ["intro", "breakdown", "music_practice"], agg)
        check("playbook renders", "ULTIMATE TEACHER" in render_playbook({"videos_ok": 1, "videos_total": 1, "global": agg, "by_family": {}, "by_slug": {"a": agg}}))
        from .translate import verify as _tv, episode1_ready
        check("translation keeps numbers and names", _tv(["Count 1-2-3-4 with Cakewalk."], ["Cuenta 1-2-3-4 con Cakewalk."], ["Cakewalk"]) and not _tv(["Count 1-2-3-4 with Cakewalk."], ["Cuenta 1-2-3 con Cakewalk."], ["Cakewalk"]) and not _tv(["Count 1-2-3-4 with Cakewalk."], ["Cuenta 1-2-3-4 con el paseo."], ["Cakewalk"]))
        check("episode 1 ready", episode1_ready(pack) and not episode1_ready({"episode_1": {"scenes": [{"needs": ["tempo"]}]}}))
        from .health import GATE_ADVICE, GAP_ADVICE, FLOOR
        check("health advice tables", "insight_concrete" in GATE_ADVICE and "tempo (bpm)" in GAP_ADVICE and 0.5 <= FLOOR < 1.0)
        from .weekly_report import _bar, _chip, mdbar, _inline
        check("report e-mail pieces", "width='50%'" in _bar(5, 10) and "+2" in _chip(5, 3) and "−2" in _chip(3, 5) and mdbar(1, 2) == "`██████░░░░░░`" and "<strong>x</strong>" in _inline("**x**"))
    except Exception as e:
        check("movie phase selftest", False, repr(e))
    import unittest
    from . import test_foundation, test_progress_digest, test_activation, test_readiness_research, test_spending, test_engine, test_teaching, test_door
    from . import test_footage, test_pictures, test_crawler_lessons   # 24 November 2026: what a search by name brings is read first; lesson rule 2
    from . import test_steps                                          # 30 November 2026: the steps question, asked of two models
    from . import test_identity                                       # 30 November 2026: a video found by a name is read against what the dance is
    from . import test_restriction                                    # 30 November 2026: a keyword mark is read by two models before it holds a dance back
    from . import test_tradition                                      # 30 November 2026: living, revived or historical, read for the profiles written before the writer was asked
    from . import test_teaching_music                                 # 7 December 2026: the music card of a dance, for a maker of teaching music
    from . import test_music_orders                                   # 7 December 2026, evening: orders of authenticated facts, the gate and the line of the go moment
    from . import test_person                                         # 13 December 2026: the needs of a person, answered by witnesses or said to be unanswered
    from . import test_redteam                                        # 13 December 2026: the nightly hunt for what nobody named; candidates, never believed unjudged
    from . import test_checklist                                      # 13 December 2026: the checklist: bound lines, what has no line, ties that hold only with what made them, what a session left undone
    from . import test_checklist_work                                 # 13 December 2026: the list works on itself: two different models, a control, the machine's own file
    from . import test_watch                                          # 13 December 2026: the watch: the free model that searches is found by asking; no source, no reading; the key in no record
    from . import test_screen                                         # 14 December 2026: before the writer, two readers say whether the candidate is a dance and whether the atlas lists it already
    from . import test_returns                                        # 14 December 2026: what each automation gave back for what it spent; a stage that ran is not a stage that gave something
    from . import test_craft                                          # 14 December 2026: a movement director's talk read by questions made for it; a second model checks every move against the video
    from . import test_for_whom                                       # 15 December 2026: lessons made for a kind of person are searched for in their own turn, read by one model and checked by another; the least read kind of person goes first
    from . import test_purpose                                        # 16 December 2026: what BDF is for, in the owner's words, is carried by the door of the library and the mentor's brief
    from . import test_choices                                        # 16 December 2026: the choices a mentor can put before a person and what can be shown for each; counted on the starting line; it decides nothing
    from . import test_fit                                            # 15 December 2026: the mentor's research cut by who the learner is; a word that only looks like a kind of person places nothing
    from . import test_shield                                         # 14 December 2026: where the work leans: the weakest links, what he said that stands at nothing, the chat indexed
    from . import test_crossref                                       # 7 December 2026, rule 12: witnesses compared by rule
    from . import test_witness                                        # 17 December 2026, rule 12: what a profile states in words is read against the dance's other sources; two readers, two controls; the same encyclopedia holds nothing
    from . import test_dossier                                        # 17 December 2026: the dossier counted: which kinds of source speak of each subject of a dance; a film whose reader was told the profile is no second kind
    from . import test_pairs                                          # 20 December 2026: the reader of pairs: two kinds of source on one subject, read side by side without the dance's name; a hundred pairs with known answers are its gate
    from . import test_sheet                                          # 21 December 2026: the atlas's questions: the one list every dance goes through, each question asked of one source at a time; kept by hand and held to its rules
    from . import test_one_ruling                                     # 22 December 2026: one dance, one ruling: whether teaching is withheld is decided for the whole catalogue at once; withheld wins among the entries of one dance; two public files give one answer
    from . import test_closed                                         # 22 December 2026: what a public file never carries: a learner's sentence, a contact in a title, a score; no comment is asked for; the door looks at what it published
    from . import test_ready_is_true                                  # 22 December 2026: the starting line (AR-2): the writer's list of steps counts only where the sources describe the footwork; ready needs a lesson watched
    from . import test_counted_once                                   # 22 December 2026: two entries of one dance are told apart from two dances, and the open door counts a dance once
    from . import test_withheld_packs                                 # 26 December 2026: a withheld dance carries no teaching in its pack or in the study of lessons; a pack copies nothing that moves every night; a description keeps no address
    from . import test_learners_side                                  # 23 December 2026: what is hard for a learner stands on what the films show; studies that asked learners are read from the index of education
    from . import test_writer_keeps_to_sources                        # 22 December 2026: what the writer may not fill: no step, drill, seated version or game where its sources are silent on the footwork, none for a dance it calls sacred; the contract says so and a function holds every profile to it
    from . import test_limits                                         # 21 December 2026: the owner's limits read in the repository itself: nothing reaches YouTube outside its own interface, and no record holds an address; found broken by a second reader
    from . import test_inner                                          # 27 December 2026: the inner film a mentor enters, the examination of an agent on it, and the feet test asked in the service's other way of watching
    from . import test_body                                           # 30 December 2026: a trial run by hand: thirteen points of one body, one second of film a question, two readers; its gate written before any reading
    from . import test_again                                          # 31 December 2026: the night goes back to what waits, by turns, until its clock or the day's free questions end
    from . import test_discover_names                                 # 1 January 2027: the finder of dances takes the names two profiles or more give (the gap G13)
    from . import test_health_size                                    # 1 January 2027: the repository's size, read every night as its host counts it (the gap G28)
    from . import test_beat                                           # 31 December 2026: the trial of the count on the beat, by hand: two readers hear a teacher count over music
    from . import test_points                                         # 29 December 2026: a trial run by hand: the lawful watcher of a film asked for the places of the ankles as numbers
    from . import test_tunes                                          # 29 December 2026: music written as notes: read and added up, joined to a dance by three things of different kinds, none copied
    from . import test_shelves                                        # 29 December 2026: the shelf of a teacher the library holds, read through the video service's own interface; a candidate by its own title
    from . import test_joints                                         # 27 December 2026: a trial run by hand: the joints of open films read as numbers; the arithmetic of a step, which films may be read, and that nothing is fetched in a test
    from . import test_deepwatch                                      # 21 December 2026: a trial run by hand: the window of a lesson watched at eight frames a second and in full detail by two readers; what the lane sends, and how two readings are set side by side
    from . import test_places                                         # 19 December 2026: the map of every place where knowledge about dances lives; a map that contradicts itself is refused; the road in four links
    from . import test_outside                                        # 19 December 2026: a model of another maker asked every night, only when the spending policy allows; what it names is a candidate; the token reaches no file
    from . import test_moves                                          # 7 December 2026: the words of movement teachers of different dances share
    from . import test_order                                          # 2 January 2027: the order of teaching, counted from a dance's own teachers (the gap G8)
    from . import test_canon                                          # 7 December 2026: the music of a style and the beat of a recording
    from . import test_experience                                     # 7 December 2026: the drill counts every line of the scene, made or not
    from . import test_free_music                                     # 2 December 2026, night: free recordings are candidates until read
    from . import test_bundle                                         # 2 December 2026: near, survival and the bundle, made by rule
    from . import test_music                                          # 2 December 2026: a named recording is looked up, never invented
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(module) for module in (test_inner, test_order, test_points, test_body, test_again, test_beat, test_health_size, test_discover_names, test_tunes, test_shelves, test_joints, test_withheld_packs, test_learners_side, test_writer_keeps_to_sources, test_one_ruling, test_closed, test_ready_is_true, test_counted_once, test_foundation, test_progress_digest, test_activation, test_readiness_research, test_spending, test_engine, test_teaching, test_door,
                                                                                                      test_footage, test_pictures, test_crawler_lessons, test_steps, test_identity, test_restriction, test_tradition, test_music, test_bundle, test_free_music, test_experience, test_canon, test_moves, test_crossref, test_witness, test_dossier, test_pairs, test_sheet, test_limits, test_deepwatch, test_places, test_outside, test_teaching_music, test_music_orders, test_person, test_redteam, test_checklist, test_checklist_work, test_watch, test_screen, test_returns, test_shield, test_craft, test_fit, test_for_whom, test_purpose, test_choices))
    import os
    from . import common as _common
    os.environ["DA_SELFTEST"] = "1"                                   # 23 December 2026: a test that reaches the network with no stand-in is refused there and named (common.http)
    del _common.SELFTEST_REACHED[:]
    try:
        result = unittest.TextTestRunner(verbosity=1).run(suite)
    finally:
        os.environ.pop("DA_SELFTEST", None)
    check("no test reached the network without a stand-in", not _common.SELFTEST_REACHED, sorted(set(_common.SELFTEST_REACHED))[:6])
    return {"counters": {"failures": len(fails) + len(result.failures) + len(result.errors)}}
