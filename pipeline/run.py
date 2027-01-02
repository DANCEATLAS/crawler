"""CLI entry point.

  python -m pipeline.run discover [--max-new N]
  python -m pipeline.run research [--new N] [--enrich N] [--only slug,slug]
  python -m pipeline.run qc [--only slug,slug]
  python -m pipeline.run hero_qc [--budget N] [--no-vision]
  python -m pipeline.run sync [--only slug,slug]
  python -m pipeline.run teaching [--budget N]   # how the best online classes teach (BDF research): teachers, method study, science, fusion
  python -m pipeline.run report
  python -m pipeline.run bootstrap    # download app_catalog.json if missing (APP_CATALOG_URL)
  python -m pipeline.run build        # publish public/catalog/* (QC-gated) + regenerate dance_list.json
  python -m pipeline.run pedagogy [--budget N]   # study N tutorial videos: how the best teachers teach (pedagogy/, ULTIMATE_TEACHER.md)
  python -m pipeline.run episodes [--only slug]  # episode packs for every published profile (episodes/, public/catalog/episodes.json)
  python -m pipeline.run translate [--budget N]  # narration of gap-free packs into TRANSLATE_LANGS (episodes/i18n/<lang>/)
  python -m pipeline.run readiness    # active-ready: every profile against the starting line (ACTIVE_READY.md); offline
  python -m pipeline.run door         # the door: manifest, index, one file per dance, machine.json in public/catalog/ (offline; for the site and for any agent)
  python -m pipeline.run health       # self-tuning (pipeline_state/tuning.json) and lessons learned from QC (pipeline_state/lessons_learned.json)
  python -m pipeline.run footage      # read the reference-footage lists: a clip found by a dance's name is kept only when it shows that dance (pipeline/footage.py)
  python -m pipeline.run pictures     # a licensed picture for the profiles that have none: found near the dance on Wikimedia or in Openverse, read before it is kept (pipeline/pictures.py)
  python -m pipeline.run daily        # bootstrap → health → audit → discover → research → qc → hero_qc → build → teaching → pedagogy → footage → pictures → episodes → translate → activation → readiness → door → sync → report
  python -m pipeline.run selftest     # offline checks, no network
  python -m pipeline.run build,episodes,readiness,activation,door   # several stages in one run, in the order given: it stops at the first that fails
"""
import sys, os, argparse, json, time, traceback

def _env_int(k, d):
    try:
        return int(os.environ.get(k, d))
    except Exception:
        return d

DAILY = ["bootstrap", "health", "feet", "points", "audit", "pairs", "discover", "research", "qc", "hero_qc", "build", "teaching", "craft", "for_whom", "pedagogy", "footage", "pictures", "canon", "music", "free_music", "tunes", "tempo", "episodes", "translate", "readiness", "activation", "door", "near", "survival", "films", "shelves", "moves", "order", "witness", "crossref", "inner", "pairs", "dossier", "teaching_music", "music_orders", "person", "fit", "bundle", "experience", "choices", "redteam", "again", "returns", "watch", "places", "checklist_work", "checklist", "outside", "sync", "report"]

BY_HAND = ("deepwatch", "joints", "itself", "examine", "beat")      # 21 December 2026: trials a session runs by hand and the night never does; a thing is tried before it is built into the night (the list, X15.9)


def stages_of(stage):
    """What one run does. "daily" is the whole night. One name is one stage. Several names with commas are run in the order given, in one run:
    after a stage was run alone by hand, build,episodes,readiness,activation,door brings the open files up to date in one run instead of five
    (the workflows share one waiting place: a second waiting run replaces the first, so a chain of runs by hand has to be watched).
    None when a name is not a stage: nothing at all is run then, so a slip of the hand cannot run half a chain."""
    if stage == "daily":
        return list(DAILY)
    names = [n.strip() for n in (stage or "").split(",") if n.strip()]
    return names if names and all(n in DAILY or n in BY_HAND or n == "selftest" for n in names) else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage")
    ap.add_argument("--max-new", type=int, default=_env_int("DISCOVER_MAX_NEW", 40))
    ap.add_argument("--new", type=int, default=_env_int("RESEARCH_NEW", 15))
    ap.add_argument("--enrich", type=int, default=_env_int("RESEARCH_ENRICH", 15))
    ap.add_argument("--budget", type=int, default=_env_int("HERO_QC_BUDGET", 60))
    ap.add_argument("--no-vision", action="store_true")
    ap.add_argument("--only", type=str, default="")
    a = ap.parse_args(argv)
    only = [s.strip() for s in a.only.split(",") if s.strip()] or None
    results = {}
    began = time.time()        # the night's own clock: the round of further turns (pipeline/again.py) ends by it
    stages = stages_of(a.stage)
    if stages is None:
        print("unknown stage", a.stage); return 2
    daily = a.stage == "daily"
    def budget(name, value):
        """In the daily run the budgets follow pipeline_state/tuning.json (health stage): less when the models were failing, never more than set."""
        if not daily:
            return value
        from .health import scaled
        return scaled(name, value)
    for st in stages:
        try:
            if st == "bootstrap":
                from . import build_catalog; results[st] = {"ok": build_catalog.bootstrap()}
            elif st == "audit":
                from . import audit; results[st] = audit.run(llm_budget=_env_int("AUDIT_LLM_BUDGET", 300))
            elif st == "build":
                from . import build_catalog; results[st] = build_catalog.run(include_review=os.environ.get("INCLUDE_REVIEW") == "true"); build_catalog.regen_dance_list()
            elif st == "discover":
                from . import discover; results[st] = discover.run(max_new=a.max_new)
            elif st == "health":
                from . import health; results[st] = health.run()
            elif st == "research":
                from . import research; results[st] = research.run(budget_new=budget("RESEARCH_NEW", a.new), budget_enrich=budget("RESEARCH_ENRICH", a.enrich), only=only)
            elif st == "qc":
                from . import qc; results[st] = qc.run(only=only, readings=None if daily else _env_int("RESTRICTION_BACKLOG", 250))
            elif st == "hero_qc":
                from . import hero_qc; results[st] = hero_qc.run(budget=budget("HERO_QC_BUDGET", a.budget), use_vision=not a.no_vision, only=only)
            elif st == "pedagogy":
                from . import pedagogy; results[st] = pedagogy.run(budget=budget("PEDAGOGY_BUDGET", _env_int("PEDAGOGY_BUDGET", 6)) if daily else min(a.budget, 12), only=only, performances=None if daily else min(a.budget, 12),
                                                                              steps=None if daily else _env_int("STEPS_BACKLOG", 40),
                                                                              checks=None if daily else _env_int("IDENTITY_BACKLOG", 400))
            elif st == "footage":   # after the lesson study, so on a congested night it takes only the waiting that is left; by hand it reads the whole backlog
                from . import footage; results[st] = footage.run(budget=_env_int("FOOTAGE_BUDGET", 150) if daily else _env_int("FOOTAGE_BACKLOG", 600), only=only)
            elif st == "pictures":   # beside the footage check: both read what a search by name brought, and both take only the waiting that is left
                from . import pictures; results[st] = pictures.run(budget=_env_int("PICTURES_BUDGET", 60) if daily else _env_int("PICTURES_BACKLOG", 400), only=only)
            elif st == "music":      # 2 December 2026: every recording a profile names is looked up in the open catalogue; what is found gets places to hear it
                from . import music; results[st] = music.run(budget=_env_int("MUSIC_BUDGET", 150) if daily else _env_int("MUSIC_BACKLOG", 900), only=only)
            elif st == "episodes":
                from . import episodes; results[st] = episodes.run(polish_budget=budget("EPISODE_POLISH", _env_int("EPISODE_POLISH", 0)), only=only)
            elif st == "translate":
                from . import translate; results[st] = translate.run(budget=budget("TRANSLATE_BUDGET", _env_int("TRANSLATE_BUDGET", 6)) if daily else min(a.budget, 12), only=only)
            elif st == "activation":
                from . import activation; results[st] = activation.run()
            elif st == "readiness":
                from . import readiness; results[st] = readiness.run()
            elif st == "door":
                from . import door; results[st] = door.run()
            elif st == "teaching":
                from . import teaching; results[st] = teaching.run(budget=budget("TEACHING_BUDGET", _env_int("TEACHING_BUDGET", 8)) if daily else min(a.budget, 12), only=only)
            elif st == "canon":      # 7 December 2026: the songs, albums and performers of a style, from two open catalogues that do not depend on each other
                from . import canon; results[st] = canon.run(budget=_env_int("CANON_BUDGET", 60) if daily else _env_int("CANON_BACKLOG", 160), minutes=20 if daily else 45)
            elif st == "tempo":      # the tempo and every beat of each recording found, taken once from a public-domain source that is frozen
                from . import tempo; results[st] = tempo.run(budget=_env_int("TEMPO_BUDGET", 200) if daily else _env_int("TEMPO_BACKLOG", 600))
            elif st == "free_music": # 2 December 2026, night: recordings a mentor may play by itself (free licences on Wikimedia Commons), looked for every night; candidates until read
                from . import free_music; results[st] = free_music.run(budget=_env_int("FREE_MUSIC_BUDGET", 40) if daily else _env_int("FREE_MUSIC_BACKLOG", 150))
            elif st == "shelves":    # 29 December 2026: the shelves of the teachers whose lessons the library holds, read through the video service's own interface. In the night since two runs by hand were read by name (runs 177 and 178); after `films`, so that it takes only what the night's other questions leave of the day's units. A run by hand is a trial of 25 shelves.
                from . import shelves; results[st] = shelves.run(trial=not daily)
            elif st == "tunes":      # 29 December 2026: music written as notes that a mentor may play by itself at any speed; the notes are read and added up, and none is copied
                from . import tunes; results[st] = tunes.run()
            elif st == "near":       # 2 December 2026: which dances stand near which, by rule, from the door's files; no model, no service
                from . import near; results[st] = near.run()
            elif st == "survival":   # how long each film, lesson, picture and recording has held; the clock starts the first night
                from . import survival; results[st] = survival.run()
            elif st == "films":      # what each film says about itself (age, still there, the teacher's chapters) and counts of what its learners say; free units of the video service
                from . import films; results[st] = films.run(budget=_env_int("FILMS_BUDGET", 60), comments=_env_int("FILMS_COMMENTS", 250) if daily else _env_int("FILMS_COMMENTS_BACKLOG", 600))
            elif st == "moves":      # 7 December 2026: the words of movement that teachers of different dances share, and what they say, by rule from the lesson studies
                from . import moves; results[st] = moves.run()
            elif st == "order":      # 2 January 2027, the gap G8: the order in which a dance's own teachers teach its steps, counted from the lesson studies; no model, no service
                from . import order; results[st] = order.run()
            elif st == "witness":    # 17 December 2026, rule 12: what a profile states in words is read against the other sources gathered for the dance; a second model judges every copied sentence; two controls on every dance
                from . import witness; results[st] = witness.run(budget=budget("WITNESS_BUDGET", _env_int("WITNESS_BUDGET", 40)) if daily else _env_int("WITNESS_BACKLOG", 12), only=only)
            elif st == "crossref":   # 7 December 2026, rule 12: what witnesses that do not depend on each other agree on, by rule (how teachers count; how fast the music is)
                from . import crossref; results[st] = crossref.run()
            elif st == "pairs":      # 20 December 2026 (the ledger, open item 52): what two kinds of source say of one subject of a dance, read side by side by two models without the dance's name; an examination of a hundred pairs with known answers is its gate.
                                     # At the start of the night: it needs two models with free questions left, and by the night's end one of them has none (its first run, atlas_daily 141). It reads the texts as the night before left them.
                                     # And a second sitting before the dossier is counted (21 December): at the first, one of the two models answered "overloaded" and the examination stopped. The two sittings share one budget of batches.
                from . import pairs; results[st] = pairs.run()
            elif st == "dossier":    # 17 December 2026 (the plan of 30 November, its first step): which kinds of source speak of each subject of a dance, and what compares them; counted by rule, no model
                from . import dossier; results[st] = dossier.run()
            elif st == "teaching_music":   # 7 December 2026: the music card of each dance, what a maker of teaching music must know, point by point with its witnesses
                from . import teaching_music; results[st] = teaching_music.run()
            elif st == "music_orders":     # 7 December 2026, evening: an order for teaching music from each card, only authenticated facts; the gate and the line of the go moment (asks nothing without the owner's go)
                from . import music_orders; results[st] = music_orders.run()
            elif st == "person":           # 13 December 2026: the needs a person may bring and the dances that answer each, by witnesses; what nothing answers
                from . import person; results[st] = person.run()
            elif st == "redteam":          # 13 December 2026: one chair a night before one part of the vision, asked by two free models what nobody has named; candidates, never believed unjudged
                from . import redteam; results[st] = redteam.run()
            elif st == "for_whom":         # 15 December 2026: lessons made for a kind of person (older people, children, people who sit), read for what the teacher does because of who the learner is; a second model checks, with controls
                from . import for_whom; results[st] = for_whom.run()
            elif st == "fit":              # 15 December 2026: what the mentor's research holds, cut by who the learner is: where they are, what they wish, what they need, what they can do. No model
                from . import fit; results[st] = fit.run()
            elif st == "craft":            # 14 December 2026: what movement directors say about how movement is taught, read from their talks by questions made for such a talk; a second model checks every move
                from . import craft; results[st] = craft.run()
            elif st == "returns":          # 14 December 2026: what each automation gave back for what it spent, by rule from the records; a stage that ran is not a stage that gave something
                from . import returns; results[st] = returns.run()
            elif st == "watch":            # 13 December 2026: one question a night about the world outside, to a free model that searches; a reading with its addresses, never a fact
                from . import watch; results[st] = watch.run(only=None if daily else only)
            elif st == "places":           # 19 December 2026: the map of every place where knowledge about dances lives (kept by hand), counted; the open places that have an address are asked whether they answer the night; the road from crumbs to the agent in four links. No model
                from . import places; results[st] = places.run()
            elif st == "outside":          # 19 December 2026: the brief any outside mind can read, written from the machine's own files; and two questions a night to a model of another maker, through the repository's own free service. Candidates, never the truth
                from . import outside; results[st] = outside.run()
            elif st == "checklist_work":   # 13 December 2026: the list works on itself: lines gone over, a document read, candidates judged, by two different models with a control
                from . import checklist_work; results[st] = checklist_work.run()
            elif st == "checklist":        # 13 December 2026: every element BDF and Dance Atlas depend on, as one list; what exists and has no line, the ties, what a session left undone
                from . import checklist; results[st] = checklist.run()
            elif st == "bundle":     # the small file a mentor reads first, for every dance on the starting line
                from . import bundle; results[st] = bundle.run()
            elif st == "experience": # 7 December 2026: the scene the library exists for, run line by line against the data of every ready dance; a hole that is not counted is a hole nobody sees
                from . import experience; results[st] = experience.run()
            elif st == "choices":    # 16 December 2026: the choices a mentor can put before a person (a part of the world, what the body does, what mood) and what of each ready dance can be shown for it; decides nothing. No model
                from . import choices; results[st] = choices.run()
            elif st == "again":      # 31 December 2026: when the night's own stages are done it goes back to what waits (films of lessons, pairs, the second witness, the catalogue of
                                     # recordings, the whole body), by turns, until its clock or the day's free questions end. Before the night's last stages, which count and write
                                     # what the night made. By hand: twenty minutes, or the number given as its word (--only 45).
                from . import again; results[st] = again.run(night_began=began if daily else None, minutes=next((int(w) for w in (only or []) if w.isdigit()), None))
            elif st == "sync":
                from . import sync; results[st] = sync.run(only=only)
            elif st == "report":
                from . import report; results[st] = report.run()
            elif st == "beat":             # 31 December 2026, by hand only: the count on the beat. Two readers hear the part of a lesson in which the teacher practises with music and say
                                           # how the count sits on it; a session reads the trial by name. Its words: a number of lessons, and the dances to keep to (--only 8,salsa,waltz)
                                           # 2 January 2027: with the word "night" it runs by the night's rules (a lesson heard once, the wider parts, the dances a hearing closes first):
                                           # what the night's round does in its turn, tried by hand the day it is merged (--only night,10)
                from . import beat
                words = [w for w in (only or []) if not w.isdigit()]
                results[st] = beat.run(lessons=next((int(w) for w in (only or []) if w.isdigit()), None), only=[w for w in words if w != "night"] or None,
                                       **({"asked_by": beat.BY_THE_NIGHT} if "night" in words else {}))
            elif st == "joints":           # 27 December 2026, by hand only: the joints of a few films under an open licence, read on this machine, and what they say by rule
                from . import joints; results[st] = joints.run()
            elif st == "inner":            # 27 December 2026: the inner film, one file for a dance that a mentor enters: the count, the steps, the rows count by count and the frames
                from . import inner; results[st] = inner.run()                      # drawn from them, each line with its witnesses; out of what is held, for no money (the ledger, open item 60)
            elif st == "examine":          # 27 December 2026, by hand only: an agent is given one inner film and nothing else, and is marked by rule against the file
                from . import examine; results[st] = examine.run()
            elif st == "feet":             # 27 December 2026: the night's own turn at the feet test, once in four weeks; on every other night it asks nothing. Early in the night: the test
                from . import deepwatch; results[st] = deepwatch.run_feet(force=not daily)    # needs two readers with free questions left, and by the night's end one of them has none
            elif st == "points":           # 29 December 2026: the lawful watcher of a film asked for the places of the ankles as numbers. In the night: the heavier watchers, at the night's start,
                from . import deepwatch, body; results[st] = body.run(pointing="pointing" in (only or [])) if (not daily and "body" in (only or [])) else deepwatch.run_moments(pointing="pointing" in (only or [])) if (not daily and "moments" in (only or [])) else deepwatch.run_sounding() if (not daily and "pointing" in (only or [])) else deepwatch.run_points(strong="strong" in (only or []), nightly=daily)   # until one whole trial is read, then every four weeks. By hand: the lighter ones, or `--only strong`
            elif st == "itself":           # 27 December 2026, by hand only: the feet test asked in the service's other way of watching, in which the model moves along the film itself
                from . import deepwatch; results[st] = deepwatch.run_itself()
            elif st == "deepwatch":        # 21 December 2026, by hand only: is a step seen when the window of a lesson is watched at eight frames a second and in full detail, by two readers
                from . import deepwatch; results[st] = deepwatch.run()
            elif st == "selftest":
                from . import selftest; results[st] = selftest.run()
                if (results[st].get("counters") or {}).get("failures"):
                    return 1
            else:
                print("unknown stage", st); return 2
        except Exception as e:
            traceback.print_exc()
            results[st] = {"error": str(e)}
            if a.stage != "daily":
                if len(stages) > 1:
                    print("STOPPED at", st, "- not run:", ", ".join(stages[stages.index(st) + 1:]) or "nothing")
                return 1
    print("SUMMARY", json.dumps({k: (v.get("counters") if isinstance(v, dict) else v) for k, v in results.items()}, ensure_ascii=False))
    return 1 if any(isinstance(v, dict) and v.get("error") for v in results.values()) else 0

if __name__ == "__main__":
    sys.exit(main())
