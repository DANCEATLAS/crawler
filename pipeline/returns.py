"""What each automation gave back for what it spent (14 December 2026).

The owner asked that day: the research runs by itself, but does it work well, and is content added in the best way? Read
from the machine's own records, the answer had stood there for weeks and nothing had read it: the writer spent five in
six of its answers for new candidates on things that were not dances or were listed already; the night asked about 350
of the 1,000 cheap questions it is given free while 453 lessons already found waited to be watched; 410 dances were
asked for a film with the same English words every three weeks; 510 free recordings were gathered and none read. Every
one of those stages was green: it ran, and it reported no error. The list called each of them "works every night".

A stage that ran is not a stage that gave something. So each night this stage reads, for every automation whose record
allows it, what it spent and what came of it, says it in one sentence, and marks the stage weak by a rule written here.
The checklist reads the file: a weak stage is no longer "works every night" but "works in part", with the sentence
beside it (pipeline/checklist.py, bound lines of kind `stage`). No model is asked; it reads files only.

A rule here is a threshold chosen by a session on the day it was written, from one day's figures. It says where to look;
it is not a measure of quality, and a stage that is not marked is not thereby good.
"""
import calendar
import glob
import os
import re
import time
from collections import Counter, OrderedDict

from .common import Report, jload, jsave, now_iso

OUT = os.path.join("pipeline_state", "returns.json")
PUBLIC = os.path.join("public", "catalog", "returns.json")
FREE_CHEAP_A_DAY = 1000     # two cheap models, 500 requests a day each (measured 24 and 30 November 2026, LEDGER.md); read again when the provider changes it
DAYS = 7
KEEP = 60                   # nights of figures kept, to see what does not move


def _j(root, *parts, default=None):
    return jload(os.path.join(root, *parts), default)


LANGUAGE = {"en": "english", "es": "spanish", "id": "indonesian", "pt": "portuguese", "fr": "french", "de": "german", "it": "italian", "ja": "japanese", "ko": "korean", "ru": "russian",
            "zh": "chinese", "hi": "hindi", "ar": "arabic", "tr": "turkish", "el": "greek", "ms": "malay", "sr": "serbian", "mandarin": "chinese", "mandarin chinese": "chinese",
            "bahasa indonesia": "indonesian", "brazilian portuguese": "portuguese", "filipino": "tagalog", "acoli": "acholi"}
NO_LANGUAGE = ("", "none", "unknown", "n/a", "no speech", "instrumental", "null")


def language(said):
    """The language a reader named for a lesson, as one word: "Spanish (Mexico)" and "es" are spanish. "" when it named none."""
    whole = re.sub(r"\s*\(.*$", "", str(said or "").strip().lower())
    s = whole if whole in NO_LANGUAGE else re.split(r"[,/;]| and | with ", whole)[0].strip()
    return "" if s in NO_LANGUAGE else LANGUAGE.get(s, s)


def _last(runs):
    out = {}
    for r in runs:
        if isinstance(r, dict) and r.get("stage"):
            out[r["stage"]] = r
    return out


def _c(last, stage):
    return (last.get(stage) or {}).get("counters") or {}


def _days_before(stamp, days):
    try:
        t = time.mktime(time.strptime(str(stamp)[:10], "%Y-%m-%d")) - days * 86400
        return time.strftime("%Y-%m-%d", time.localtime(t))
    except Exception:
        return ""


def measure(root=".", today=None):
    """{"stages": {stage: {"says", "weak", "figures"}}, "the_line": {...}, "the_free_day": {...}, "the_piles": [...], "the_night": {...}}; a stage with no record is left out."""
    runs = _j(root, "pipeline_state", "runs.json", default=[]) or []
    last = _last(runs)
    today = today or time.strftime("%Y-%m-%d", time.gmtime())
    earlier = [h for h in (_j(root, OUT, default={}) or {}).get("history") or [] if isinstance(h, dict) and h.get("night") != today and isinstance(h.get("piles"), dict)]
    before = earlier[-1]["piles"] if earlier else None
    out = OrderedDict()

    def put(stage, says, weak, **figures):
        out[stage] = {"says": says, "weak": bool(weak), "figures": figures}

    # the writer: what became of the new candidates it researched
    qc, idx = _j(root, "pipeline_state", "qc_index.json", default={}) or {}, _j(root, "pipeline_state", "research_index.json", default={}) or {}
    since = _days_before(today, DAYS)
    new = [q for s, q in qc.items() if (idx.get(s) or {}).get("kind") == "new" and str(q.get("researched_at") or "")[:10] >= since]
    if "research" in last or new:
        pub = sum(1 for q in new if q.get("publish_gate") == "publish")
        nad = sum(1 for q in new if "not_a_dance" in (q.get("reasons") or []))
        dup = sum(1 for q in new if q.get("publish_gate") != "publish" and "not_duplicate" in (q.get("reasons") or []) and "not_a_dance" not in (q.get("reasons") or []))
        c = _c(last, "research")
        taken = int(c.get("screen_not_a_dance") or 0) + int(c.get("screen_listed_already") or 0)
        cands = _j(root, "pipeline_state", "candidates.json", default={}) or {}
        queued = sum(1 for v in cands.values() if isinstance(v, dict) and v.get("status") == "queued")
        listed = [d.get("slug") for d in _j(root, "dance_list.json", default=[]) or [] if isinstance(d, dict)]
        never = sum(1 for s in listed if not (idx.get(s) or {}).get("researched_at"))
        says = ("of %d new candidates the writer researched in %d days, %d were published; %d were not dances and %d were second pages of listed dances"
                % (len(new), DAYS, pub, nad, dup))
        says += "; last night two readers took %d out of the queue before the writer and %d wait to be read" % (taken, int(c.get("waiting_to_be_read") or 0)) if (taken or c.get("waiting_to_be_read")) else ""
        says += "; %d candidates are queued; %d listed dances were never researched" % (queued, never)
        put("research", says, len(new) >= 10 and pub * 2 < len(new), new_researched=len(new), published=pub, not_dances=nad, listed_already=dup, queued=queued,
            listed_never_researched=never, taken_out_before_the_writer=taken)

    # the lessons: found, watched, and what the watching gave
    tut = _j(root, "tutorial_results.json", default={}) or {}
    found = {l.get("youtube_id") for v in tut.values() if isinstance(v, dict) for l in (v.get("lessons") or []) if isinstance(l, dict) and l.get("youtube_id")}
    # 31 December 2026: since 29 December the films found on the teachers' shelves wait for the same watcher, and this count did not hold them: it said
    # that 2 lessons waited on the night 1,101 did, and the rule below that marks an idle free day never fired.
    shelf = (_j(root, "pipeline_state", "shelves.json", default={}) or {}).get("waiting")
    found |= set(shelf) if isinstance(shelf, dict) else set()
    studied = [jload(f, {}) or {} for f in glob.glob(os.path.join(root, "pedagogy", "videos", "*.json"))]
    watched = {v.get("youtube_id") for v in studied}
    # 17 December 2026: the reader that watches a lesson names the language it is taught in, and nothing counted it. The owner: searching
    # for lessons in every language is "very important". One model's word for each lesson; a lesson whose reader named none is left out.
    tongues = Counter(t for t in (language((v.get("extraction") or {}).get("language")) for v in studied if v.get("status") == "ok") if t)
    if "pedagogy" in last:
        c = _c(last, "pedagogy")
        ok, nl = int(c.get("video_ok") or 0), int(c.get("video_not_a_lesson") or 0)
        so, nc, df = int(c.get("steps_ok") or 0), int(c.get("steps_no_counts") or 0), int(c.get("steps_differ") or 0)
        waiting, asked = len(found - watched), so + nc + df
        says = "%d lessons found wait to be watched; last night %d were watched and %d of them were not lessons" % (waiting, ok + nl, nl)
        says += "; the steps question gave counted steps for %d of %d dances asked (%d teachers do not count aloud, %d times the two readers differed)" % (so, asked, nc, df) if asked else ""
        named, english = sum(tongues.values()), tongues.get("english", 0)
        says += "; of %d lessons watched whose reader named the language, %d are taught in English; %d languages are named in all (after English: %s)" % (
            named, english, len(tongues), ", ".join("%s %d" % (k, v) for k, v in tongues.most_common(4) if k != "english")[:120] or "none") if named else ""
        put("pedagogy", says, waiting > 3 * max(1, ok + nl) or (asked >= 10 and so * 4 < asked), lessons_waiting=waiting, watched_last_night=ok + nl, not_lessons=nl,
            steps_asked=asked, steps_counted=so, teachers_do_not_count=nc, readers_differed=df, lessons_with_a_language_named=named, taught_in_english=english,
            languages_named=len(tongues), lessons_by_language=dict(tongues.most_common(12)))

    # the reading of studies (17 December 2026). Nothing here counted it until that day, and twelve subjects about the person had a record
    # and not one finding: a subject with a record is not a subject read. Counted from the notes themselves, not from the night's counters.
    if "teaching" in last:
        from . import teaching as T
        notes = {}
        for f in glob.glob(os.path.join(root, T.SCIENCE_DIR, "*.json")):
            n = jload(f, {}) or {}
            if isinstance(n, dict) and n.get("key"):
                notes[n["key"]] = n
        stands = lambda k: (notes.get(k) or {}).get("status") == "ok"
        keys = [item[0] for item in T.SCIENCE]
        read, person_read = sum(1 for k in keys if stands(k)), sum(1 for k in T.PERSON_TOPICS if stands(k))
        nothing = sum(1 for k in keys if k in notes and not stands(k))
        c = _c(last, "teaching")
        ok, thin, none, left = (int(c.get(k) or 0) for k in ("science_ok", "science_thin", "science_no_sources", "science_left_for_a_night_the_index_answers"))
        says = ("of %d subjects of study, %d stand on findings found in their sources; of the %d about the person, %d; %d have a record on which nothing stood; "
                "last night %d were read and stood and %d did not stand" % (len(keys), read, len(T.PERSON_TOPICS), person_read, nothing, ok, thin + none))
        says += "; %d were left unread because an index of papers did not answer" % left if left else ""
        put("teaching", says, person_read * 2 < len(T.PERSON_TOPICS) or (ok + thin + none >= 3 and not ok), subjects=len(keys), stand_on_findings=read,
            about_the_person=len(T.PERSON_TOPICS), about_the_person_that_stand=person_read, a_record_and_nothing_stood=nothing,
            stood_last_night=ok, did_not_stand_last_night=thin + none, left_for_the_index=left)

    # the films: the dances that have none, and whether the newest search has looked for them
    cache = _j(root, "crawler_cache.json", default={}) or {}
    blank = [cache[d["slug"]] for d in _j(root, "dance_list.json", default=[]) or [] if isinstance(d, dict) and d.get("publish") and not d.get("has_hero")
             and isinstance(cache.get(d.get("slug")), dict) and not cache[d["slug"]].get("hero_video_youtube_id")]
    if "hero_qc" in last:
        rules = [int(b.get("rule") or 1) for b in blank]
        newest = max(rules) if rules else 1
        looked = sum(1 for r in rules if r == newest) if newest > 1 else 0
        why = Counter()
        for b in blank:
            why.update({k: int(v) for k, v in (b.get("left_out") or {}).items() if isinstance(v, int)})
        says = "%d listed dances have no film; %d of them were looked for under the newest search" % (len(blank), looked)
        says += "; the videos left out, by reason: " + ", ".join("%s %d" % (k, v) for k, v in why.most_common(4)) if why else "; why their videos were left out is written for none of them yet"
        total = sum(1 for d in _j(root, "dance_list.json", default=[]) or [] if isinstance(d, dict))
        put("hero_qc", says, total and len(blank) * 10 > total, without_a_film=len(blank), looked_for_under_the_newest_search=looked, left_out_by_reason=dict(why.most_common(8)))

    # the music
    c = _c(last, "canon")
    if c:
        a, s, o = int(c.get("asked_so_far") or 0), int(c.get("dances_with_a_song") or 0), int(c.get("dances_whose_music_has_another_name_or_none") or 0)
        put("canon", "a song is held for %d of %d dances asked; for %d the music has another name or none in the catalogue" % (s, a, o), a >= 50 and s * 5 < a,
            asked=a, with_a_song=s, another_name_or_none=o)
    c = _c(last, "free_music")
    if c:
        n, r, o = int(c.get("candidates_so_far") or 0), int(c.get("candidates_read_so_far") or 0), int(c.get("offered_to_learners") or 0)
        put("free_music", "%d free recordings gathered for %d dances; %d read; %d offered to a learner" % (n, int(c.get("dances_with_a_candidate_so_far") or 0), r, o), n > 0 and r == 0,
            gathered=n, read=r, offered=o)
    c = _c(last, "tempo")
    if c:
        a, w = int(c.get("asked_so_far") or 0), int(c.get("with_a_tempo_so_far") or 0)
        put("tempo", "a tempo is measured for %d of %d recordings found" % (w, a), a >= 50 and w * 3 < a, recordings=a, with_a_tempo=w)
    c = _c(last, "episodes")
    if c:
        done, packs = int(c.get("status_complete") or 0), sum(int(c.get(k) or 0) for k in ("status_complete", "status_draft", "status_withheld-chapters"))
        put("episodes", "%d of %d episode packs are complete" % (done, packs), packs >= 50 and done * 10 < packs, packs=packs, complete=done)
    c = _c(last, "crossref")
    if c:
        two, one = int(c.get("counted_and_held_by_two_teachers") or 0), int(c.get("counted_by_one_teacher_waiting_for_a_second") or 0)
        words, held, same, against, alone, copied = (int(c.get(k) or 0) for k in (
            "statements_the_profiles_make_in_words", "statements_held_by_a_second_source_of_another_kind", "statements_the_same_encyclopedia_says_too_in_another_language",
            "statements_a_source_says_otherwise", "dances_researched_from_one_text", "statements_another_kind_of_source_says_in_the_same_words"))
        # 17 December 2026: what the profiles state in words is counted too. Until that day each statement stood on one source and nothing here said so.
        put("crossref", "the count is held by two teachers for %d dances; for %d one teacher counts and no second was found" % (two, one)
            + ("; of %d statements the profiles make in words, %d are held by a second source of another kind in its own words, %d more are said by another kind of source in the same words "
               "(one copied the other), %d by the same encyclopedia in another language, a source says otherwise for %d; %d dances were researched from one text"
               % (words, held, copied, same, against, alone) if words else ""),
            two * 2 < one or (words and held * 2 < words), held_by_two=two, one_witness=one, statements=words, statements_held=held, statements_said_in_the_same_words_by_another_kind=copied,
            statements_said_too_by_the_same_encyclopedia=same, statements_a_source_says_otherwise=against, dances_researched_from_one_text=alone)
    # the second witness of a statement made in words (17 December 2026): how many dances were read against their other sources, and what the reading kept
    c = _c(last, "witness")
    if c:
        read, waits, stated, other, same, against, thrown, asked, copied, with_study, studies, no_index = (int(c.get(k) or 0) for k in (
            "dances_read_so_far", "dances_waiting_to_be_read", "statements_read_so_far", "stated_too_by_a_source_of_another_kind_so_far", "stated_too_only_by_the_same_encyclopedia_so_far",
            "a_source_states_otherwise_so_far", "readings_thrown_away_by_a_control_so_far", "llm_requests", "stated_too_in_the_same_words_by_another_kind_so_far",
            "dances_read_against_a_work_of_scholarship_so_far", "works_of_scholarship_read_against", "dances_the_index_of_scholarship_did_not_answer_for"))
        put("witness", "%d dances are read against the other sources gathered for them and %d wait; of %d statements read, a source of another kind states %d too in its own words and %d in the same words, "
                       "only the same encyclopedia in another language %d, and a source states %d otherwise; %d readings were thrown away by a control; %d dances were read against a work of scholarship; "
                       "tonight: %d questions, %d works of scholarship%s, no index of scholarship answered for %d dances"
                       % (read, waits, stated, other, copied, same, against, thrown, with_study, asked, studies,
                          (" (" + ", ".join("%s %d" % (k[len("works_read_from_"):], int(v or 0)) for k, v in sorted(c.items()) if k.startswith("works_read_from_")) + ")") if any(k.startswith("works_read_from_") for k in c) else "", no_index),
            read < waits or (stated >= 50 and other * 10 < stated), dances_read=read, dances_waiting=waits, statements_read=stated, stated_too_by_another_kind=other,
            stated_too_in_the_same_words=copied, stated_too_only_by_the_same_encyclopedia=same, a_source_states_otherwise=against, thrown_away_by_a_control=thrown,
            dances_read_against_a_work_of_scholarship=with_study, questions_tonight=asked, works_of_scholarship_tonight=studies, index_of_scholarship_away_for=no_index)
    # the dossier, counted (17 December 2026; the plan of 30 November, its first step): what lies side by side and is compared by nothing
    c = _c(last, "dossier")
    if c:
        two, bare, compared, held, alone, one_family, told, dances = (int(c.get(k) or 0) for k in (
            "subjects_of_a_dance_two_kinds_or_more_speak_of", "of_those_nothing_compares", "subjects_of_a_dance_whose_witnesses_are_compared", "of_those_held", "dances_known_by_words_alone",
            "of_them_with_texts_of_one_family_only", "dances_whose_only_film_was_read_by_a_reader_told_what_the_profile_says", "dances"))
        put("dossier", "of %d subjects of a dance that two kinds of source or more speak of, nothing compares %d; witnesses are set side by side on %d subjects and hold on %d; of %d published dances "
                       "%d are known by words alone, %d of them from texts of one family; for %d dances the only film was read by a reader that had been told what the profile says"
                       % (two, bare, compared, held, dances, alone, one_family, told),
            two >= 50 and bare * 2 > two, subjects_two_kinds_speak_of=two, of_those_nothing_compares=bare, subjects_compared=compared, subjects_held=held, dances_known_by_words_alone=alone,
            of_them_from_texts_of_one_family=one_family, dances_whose_only_film_reader_was_told=told)
    # the map of places (19 December 2026): weak while more places stand open and unread, or never asked, than the night reads
    c = _c(last, "places")
    if c:
        on, read, opn, his, closed, never, taken, less, files, graded, agents = (int(c.get(k) or 0) for k in (
            "places_on_the_map", "places_read", "places_open", "places_his", "places_closed", "places_unknown", "places_read_whose_words_are_taken",
            "places_read_and_only_checked_looked_at_or_measured", "dances_with_a_small_ready_file", "small_files_with_a_grade", "agents_ever_given_the_door"))
        put("places", "of %d places where knowledge about dances lives, the night reads %d (what the place says is taken from %d; %d are only checked, looked at or measured); %d are free to read and not read, "
                      "%d wait for the owner, %d are closed, %d were never asked; %d dances have a small file for an agent, %d of those files carry a grade on what they state, and %d agents were ever given the door"
                      % (on, read, taken, less, opn, his, closed, never, files, graded, agents),
            opn + never > read or not agents, places_on_the_map=on, read=read, what_they_say_is_taken=taken, only_checked_looked_at_or_measured=less, open_and_not_read=opn, waiting_for_the_owner=his,
            closed=closed, never_asked=never, small_files=files, small_files_with_a_grade=graded, agents_ever_given_the_door=agents)
    # a mind of another maker (19 December 2026): weak when nothing answered, and while what it named waits for a session
    c = _c(last, "outside")
    if c:
        put_q, answered, named, wrong, waiting, carried, carried_named = (int(c.get(k) or 0) for k in (
            "questions_put_to_an_outside_mind", "questions_answered", "things_named_as_missing", "states_said_to_be_wrong", "answers_waiting_for_a_session", "answers_the_owner_carried", "things_named_in_them"))
        put("outside", "the night put %d questions to a model of another maker and %d were answered; the owner carried the brief to another AI %d times, and %d things were named in what came back; "
                       "%d of what outside minds named waits for a session to judge" % (put_q, answered, carried, carried_named, waiting),
            not (answered or carried) or waiting >= 30, questions_put=put_q, questions_answered=answered, named_as_missing=named, states_said_to_be_wrong=wrong,
            answers_the_owner_carried=carried, things_named_in_them=carried_named, waiting_for_a_session=waiting)
    # the reader of pairs (20 December 2026): weak while it has not passed its examination, and while more pairs wait than are read
    c = _c(last, "pairs")
    if c:
        lib, read, wait, same, other, apart, cannot, differed, passed, fy, tonight, thrown, ready, ready_done, ctrl, ctrl_same, general, ctrl_general, weighs = (int(c.get(k) or 0) for k in (
            "pairs_in_the_library", "pairs_read", "pairs_waiting", "pairs_same", "pairs_otherwise", "pairs_apart", "pairs_cannot", "pairs_differed", "examination_passed", "examination_false_yes",
            "tonight_read", "tonight_batches_thrown_away_for_a_known_pair", "ready_dances_with_pairs", "ready_dances_all_of_whose_pairs_are_read", "tonight_controls_read", "tonight_controls_same",
            "pairs_general", "tonight_controls_general", "examination_weighs"))
        put("pairs", ("the examination of the reader of pairs is not finished: %d of %d batches have two readings (the two models are seldom both free at one hour); nothing is known of the reader yet "
                      "and it reads nothing; %d pairs lie side by side in the library" % (int(c.get("examination_batches_with_two_readings") or 0), int(c.get("examination_batches") or 0), lib))
                     if (not passed and int(c.get("examination_not_answered_in_full") or 0)) else
                     ("the reader of pairs has not passed its examination and reads nothing; %d pairs lie side by side in the library" % lib) if not passed else
                     ("of %d pairs that lie side by side in the library, %d are read and %d wait; of those read, a second kind of source says the same specific thing in %d, agrees in general "
                      "words only in %d, says otherwise in %d, speaks of something else in %d, cannot be compared in %d, and the two readers differed on %d; tonight %d were read, %d batches were "
                      "thrown away by a pair whose answer is known, and of %d pairs that were never about one dance the reader said 'same' of a specific thing in %d and of a general one in %d; "
                      "all the pairs of %d of %d ready dances are read; in its examination the reader made %d false yes%s"
                      % (lib, read, wait, same, general, other, apart, cannot, differed, tonight, thrown, ctrl, ctrl_same, ctrl_general, ready_done, ready, fy,
                         "" if weighs else ", and did not show that it tells a specific 'same' from a general one: every 'same' is written general")),
            not passed or wait > read, pairs_in_the_library=lib, read=read, waiting=wait, a_second_kind_says_the_same=same, agree_in_general_words_only=general, says_otherwise=other, speaks_of_something_else=apart,
            cannot_be_compared=cannot, the_two_readers_differed=differed, read_tonight=tonight, batches_thrown_away_by_a_known_pair=thrown, controls_read_tonight=ctrl,
            controls_read_same_tonight=ctrl_same, controls_read_general_tonight=ctrl_general, tells_specific_from_general=bool(weighs), ready_dances_with_pairs=ready, ready_dances_all_read=ready_done, examination_passed=bool(passed), examination_false_yes=fy)
    c = _c(last, "moves")
    if c:
        n, d, w = int(c.get("steps_named") or 0), int(c.get("different_names") or 0), int(c.get("words_shared_by_five_dances") or 0)
        put("moves", "of %d steps teachers named, %d carry a name no other lesson uses; %d words are shared by five dances" % (n, d, w), n >= 100 and d * 10 > n * 8,
            steps_named=n, different_names=d, words_shared_by_five_dances=w)

    # the craft of teaching movement (14 December 2026): how much of what the movement directors say has been read, and what was kept of it
    c = _c(last, "craft")
    if c:
        found, ended, mins, of, kept, hers, hers_read = (int(c.get(k) or 0) for k in ("talks_found", "talks_read_to_the_end", "minutes_read", "minutes_found", "moves_kept", "talks_of_the_named_person", "of_them_read_to_the_end"))
        put("craft", "of %d talks of movement directors found, %d are read to the end (%d of %d minutes); %d things said about how movement is taught are kept; of the %d talks of the person the owner named, %d are read to the end; "
                     "her interviews in writing and her podcasts outside the video platform are read by nothing" % (found, ended, mins, of, kept, hers, hers_read),
            ended * 2 < found or not kept, talks_found=found, talks_read_to_the_end=ended, minutes_read=mins, minutes_found=of, moves_kept=kept, talks_of_the_named_person=hers, of_them_read_to_the_end=hers_read)

    # the cut by person (15 December 2026): how many kinds of person have a lesson made for them, and how many of those lessons were read
    c = _c(last, "fit")
    if c:
        kinds, two, none, with_a_lesson, read, lessons, lessons_read, done = (int(c.get(k) or 0) for k in (
            "kinds_of_person", "spoken_to_by_two_kinds_of_witness_or_more", "spoken_to_by_nothing", "kinds_with_a_lesson_made_for_them", "kinds_with_such_a_lesson_read",
            "lessons_made_for_a_kind_of_person", "of_them_read_for_what_is_done_for_them", "things_done_for_them_confirmed_by_a_second_model"))
        put("fit", "of %d kinds of person, %d have a lesson made for them and %d have one read for what is done for them (%d lessons, %d read, %d things confirmed by a second model); "
                   "%d kinds are spoken to by two kinds of witness, %d by nothing" % (kinds, with_a_lesson, read, lessons, lessons_read, done, two, none),
            read * 2 < kinds, kinds_of_person=kinds, kinds_with_a_lesson=with_a_lesson, kinds_with_a_lesson_read=read, lessons=lessons, lessons_read=lessons_read, things_confirmed=done,
            by_two_kinds_of_witness=two, by_nothing=none)
    c = _c(last, "for_whom")
    if c:
        lessons, minutes, whole, kept, asked, proposed, failed, anyone, unnamed, title = (int(c.get(k) or 0) for k in (
            "lessons_made_for_a_kind_of_person", "minutes_read", "minutes_to_read", "statements_kept", "questions_asked", "moves_proposed", "control_failed",
            "moves_said_to_anyone", "moves_without_the_learner_named", "moves_that_only_repeat_the_title"))
        put("for_whom", "of %d lessons made for a kind of person, %d of %d minutes are read; %d things done for such learners are kept; tonight: %d questions, %d statements reached the second model, "
                        "%d of them said to any class; before it %d gave no fact about the learners as their reason and %d only repeated the title; %d readings thrown out by a control" % (
            lessons, minutes, whole, kept, asked, proposed, anyone, unnamed, title, failed), not kept or minutes * 4 < whole, lessons=lessons, minutes_read=minutes, minutes_to_read=whole, statements_kept=kept,
            questions=asked, proposed_tonight=proposed, control_failed_tonight=failed)

    c = _c(last, "choices")
    if c:
        n, shown, danced, nothing, places, with_one, ready, ready_danced, waits, read = (int(c.get(k) or 0) for k in (
            "choices", "choices_with_a_moment_to_show", "choices_with_the_dance_danced", "choices_with_nothing_to_show", "places", "places_with_a_ready_dance", "ready_dances", "ready_with_the_dance_danced",
            "subjects_of_study_it_waits_for", "of_them_read"))
        put("choices", "of %d choices a mentor can put before a person, %d have a ready dance with a moment of a lesson to show, %d one in which the dance is danced, and %d have nothing to show; %d of %d places have a ready dance; "
                       "of %d ready dances %d hold the dance danced; the mentor can move, sing and play nothing itself; no moment was looked at for whether it shows the thing chosen; "
                       "which choice is shown first is not known (%d of %d subjects of study read)" % (n, shown, danced, nothing, with_one, places, ready, ready_danced, read, waits),
            nothing * 4 > n or ready_danced * 2 < ready or not read, choices=n, with_a_moment_to_show=shown, with_the_dance_danced=danced, with_nothing_to_show=nothing, places=places,
            places_with_a_ready_dance=with_one, ready_dances=ready, ready_with_the_dance_danced=ready_danced)

    # the line: what the dances on the way lack
    line = (_j(root, "pipeline_state", "active_ready.json", default={}) or {}).get("profiles") or {}
    way = [p for p in line.values() if isinstance(p, dict) and p.get("state") == "building"]
    lack, one = Counter(m for p in way for m in p.get("missing") or []), Counter((p.get("missing") or [None])[0] for p in way if len(p.get("missing") or []) == 1)
    ready = sum(1 for p in line.values() if isinstance(p, dict) and p.get("state") == "active_ready")
    the_line = {"ready": ready, "on_the_way": len(way), "what_they_lack": dict(lack.most_common()), "one_item_short": sum(one.values()), "the_one_item": dict(one.most_common())}
    if "experience" in last and (ready or way):
        top = ", ".join("%s %d" % (k, v) for k, v in lack.most_common(3))
        put("experience", "%d dances are ready and %d are on the way; they lack most: %s; %d lack one item only (%s)"
            % (ready, len(way), top or "nothing", sum(one.values()), ", ".join("%s %d" % (k, v) for k, v in one.most_common(3)) or "none"), False, **the_line)

    # the free day: what the night asked of what it is given
    start = (last.get("health") or {}).get("started") or ""
    asked = sum(int((r.get("counters") or {}).get("llm_requests") or 0) for r in runs if isinstance(r, dict) and start and str(r.get("started") or "") >= start)
    waiting = (out.get("pedagogy") or {}).get("figures", {}).get("lessons_waiting", 0)
    free = {"questions_asked_last_night": asked, "cheap_questions_free_a_day": FREE_CHEAP_A_DAY, "lessons_waiting": waiting}
    if "health" in last:
        put("health", "the night asked %d questions of all kinds; about %d cheap ones are free each day%s" % (asked, FREE_CHEAP_A_DAY, "; %d lessons found wait to be watched" % waiting if waiting else ""),
            asked * 2 < FREE_CHEAP_A_DAY and waiting > 100, **free)
    the_piles, the_night = piles(runs, last, waiting, before, _j(root, "pipeline_state", "crawl_report.json", default=None))
    return {"stages": out, "the_line": the_line, "the_free_day": free, "the_piles": the_piles, "the_night": the_night}


# ------------------------------------------------------------------ the piles of waiting work (31 December 2026)
# The owner, that day: what matters is what the machine, finished, would look like, and what must happen to complete it. One part of finished can be
# read from the machine's own records every night: every pile of waiting work, what the night worked of it, what arrived, and the nights to its end at
# that pace; or that nothing works it, and whose that is. Read by hand from the night of 30 December, it took a session a morning; here it is a rule.
NIGHT_MAY_TAKE = 310        # minutes: the limit of the night's step in the workflow (.github/workflows/atlas_daily.yml)
MACHINE = "the machine's: a stage works it every night"
SESSION = "a session's: nothing works it until it is built"
CHEAP = "flash-lite"        # the cheap readers are named so (pipeline/common.py)


def _minutes(r):
    try:
        return max(0.0, (calendar.timegm(time.strptime(str(r.get("finished"))[:19], "%Y-%m-%dT%H:%M:%S")) - calendar.timegm(time.strptime(str(r.get("started"))[:19], "%Y-%m-%dT%H:%M:%S"))) / 60.0)
    except Exception:
        return 0.0


def piles(runs, last, lessons_waiting, before=None, crawl=None):
    """(the piles, the night). before: {key: what waited} as the night before wrote it, from which what arrived is counted; None when none is kept."""
    start = (last.get("health") or {}).get("started") or ""
    night = [r for r in runs if isinstance(r, dict) and start and str(r.get("started") or "") >= start]

    def worked(*pairs):
        return sum(int((r.get("counters") or {}).get(k) or 0) for r in night for st, k in pairs if r.get("stage") == st)

    def newest(*pairs):
        """A total that a later sitting counted again stands over an earlier one; a stage the night did not run is read from its newest record."""
        for r in list(reversed(night)) + [last.get(st) or {} for st, _ in pairs]:
            for st, k in pairs:
                if r.get("stage") == st and k in (r.get("counters") or {}):
                    return int(r["counters"][k] or 0)
        return None

    def less(a, b):
        return None if a is None else max(0, a - int(b or 0))

    rows, before = [], before if isinstance(before, dict) else {}

    def pile(key, what, waits, did, whose, why=""):
        if waits is None:
            return
        row = OrderedDict([("key", key), ("pile", what), ("waits", waits), ("worked_last_night", did if whose == MACHINE else None), ("arrived_last_night", None),
                           ("nights_at_this_pace", None), ("whose", whose)])
        if whose != MACHINE:
            row["says"] = "%s: %d wait; nothing works them: %s" % (what, waits, why)
        elif not did:
            row["says"] = "%s: %d wait; the night worked none of them" % (what, waits)
        else:
            row["nights_at_this_pace"] = -(-waits // did)
            if isinstance(before.get(key), int):
                row["arrived_last_night"] = max(0, waits - before[key] + did)
            came = row["arrived_last_night"]
            row["says"] = "%s: %d wait; the night worked %d%s; at this pace and with no more arriving, %d nights%s" % (
                what, waits, did, "" if came is None else " and %d arrived" % came, row["nights_at_this_pace"],
                "; as many arrive as are worked, and the pile does not shrink" if came is not None and came >= did else "")
        rows.append(row)

    pile("lessons_to_watch", "films of lessons found and not watched", lessons_waiting if "pedagogy" in last else None,
         worked(("pedagogy", "video_ok"), ("pedagogy", "video_not_a_lesson"), ("again", "watch_video_ok"), ("again", "watch_video_not_a_lesson")), MACHINE)
    pile("dances_to_ask_for_their_steps", "dances with a studied lesson that wait to be asked for their counted steps",
         newest(("again", "counts_dances_waiting_for_the_steps_question"), ("pedagogy", "dances_waiting_for_the_steps_question")),
         worked(("pedagogy", "steps_ok"), ("pedagogy", "steps_no_counts"), ("pedagogy", "steps_differ"), ("again", "counts_steps_ok"), ("again", "counts_steps_no_counts"), ("again", "counts_steps_differ")), MACHINE)
    pile("shelves_to_read", "shelves of teachers due and not read", less(newest(("shelves", "shelves_due")), newest(("shelves", "shelves_read"))), worked(("shelves", "shelves_read")), MACHINE)
    pile("pairs_to_compare", "pairs of statements two kinds of source make and nobody compared", newest(("again", "pairs_pairs_waiting"), ("pairs", "pairs_waiting")),
         worked(("pairs", "tonight_read"), ("again", "pairs_tonight_read")), MACHINE)
    pile("dances_for_the_second_witness", "dances whose statements wait for a second witness", newest(("again", "witness_dances_waiting_to_be_read"), ("witness", "dances_waiting_to_be_read")),
         worked(("witness", "verdict_read"), ("again", "witness_verdict_read")), MACHINE)
    pile("recordings_to_look_up", "dances whose named recordings wait to be looked up in the catalogue", newest(("again", "music_waiting_for_another_night"), ("music", "waiting_for_another_night")),
         worked(("music", "asked"), ("again", "music_asked")), MACHINE)
    pile("pictures_to_find", "dances that wait for a picture to be looked for", newest(("pictures", "waiting")), worked(("pictures", "searched")), MACHINE)
    pile("free_recordings_to_read", "free recordings gathered and read by nothing", less(newest(("free_music", "candidates_so_far")), newest(("free_music", "candidates_read_so_far"))), 0, SESSION,
         "no reader of a recording is built")
    # 1 January 2027 (the gap G1): the hearing takes a turn of the night's round. Two piles: the lessons that wait to be heard, which the night works,
    # and the dances the gap is closed by: those whose count two teachers hold, set on the bars of their metre, that wait for a lesson to be heard.
    pile("lessons_to_hear", "lessons that wait to be heard for how the teacher's count sits on the music", newest(("again", "beat_lessons_waiting_to_be_heard"), ("beat", "lessons_waiting_to_be_heard")),
         worked(("again", "beat_tonight_lessons_heard_by_both"), ("beat", "tonight_lessons_heard_by_both")), MACHINE)
    pile("counts_to_tie_to_a_beat", "dances whose count two teachers hold and is set on its bars, that wait for a lesson to be heard with its music",
         newest(("inner", "of_them_waiting_for_a_lesson_to_be_heard")), 0, SESSION, "the night hears their lessons first (the pile above); a dance leaves this pile when a lesson of it is heard tied, or when every lesson of it was heard")
    # 1 January 2027, the sweep for gaps (the owner: "catch all the gaps"): three piles the night counted and no stage worked, and nobody had named
    pile("pages_to_read", "records written from an article whose title shares no word with the dance's name", newest(("build", "pages_a_rule_cannot_judge_waiting_for_a_reading")), 0, SESSION,
         "a reading decides whether the article is about the dance, wider than it, or about another; no reader of such a page is built")
    pile("names_not_on_the_list", "dances that two profiles or more name and the list does not hold", newest(("near", "named_and_not_on_the_list")), 0, SESSION,
         "the finder of dances reads three catalogues and not the profiles' own words")
    pile("subjects_nothing_speaks_of", "subjects of a dance that no source speaks of", newest(("dossier", "subjects_of_a_dance_nothing_speaks_of")), 0, SESSION,
         "no stage asks a source for what a dance lacks: the night reads each place once, for everything")
    pile("places_to_read", "places that are free to read, or never asked, and not read", None if newest(("places", "places_open")) is None else newest(("places", "places_open")) + (newest(("places", "places_unknown")) or 0),
         0, SESSION, "a place is read only after a session reads its terms and writes its reader")
    pile("candidates_to_judge", "candidates the red team named that wait for a judgement", newest(("redteam", "candidates_waiting_for_a_judgement")), 0, SESSION, "only a session judges a candidate")

    from .again import answered_in
    cheap = sum(n for r in night for m, n in answered_in(r).items() if CHEAP in m)
    spent = int(round(sum(_minutes(r) for r in night)))
    the_night = OrderedDict([("minutes_in_stages", spent), ("minutes_the_night_may_take", NIGHT_MAY_TAKE), ("answers_of_the_cheap_readers", cheap), ("cheap_answers_free_a_day", FREE_CHEAP_A_DAY),
                             ("says", "the night's stages took %d of the %d minutes the night may take, and its cheap readers answered %d of about %d questions free each day" % (spent, NIGHT_MAY_TAKE, cheap, FREE_CHEAP_A_DAY))])
    asked = ((crawl or {}).get("searches") or {}) if isinstance(crawl, dict) else {}
    if isinstance(asked.get("asked"), int) and isinstance(asked.get("it_may_ask"), int):                   # the crawl before the night: what it asked of the video service
        the_night["searches_the_crawl_asked"], the_night["searches_the_crawl_may_ask"] = asked["asked"], asked["it_may_ask"]
        the_night["says"] += "; the crawl before it asked %d of the %d searches of the video service it may ask" % (asked["asked"], asked["it_may_ask"])
    return rows, the_night


PACE_NIGHTS = 14            # the pace of the line is read over so many nights at most: one night says little


def line_moves(history, line):
    """What the piles are for, said as a pace: how many dances reached the line of late, and the nights the dances on the way would take at that pace.
    It is arithmetic on the nights kept, not a promise: a dance reaches the line when its last missing item is found, and the items are not alike."""
    counted = [(h.get("night"), h.get("ready")) for h in history if isinstance(h, dict) and isinstance(h.get("ready"), int)]
    out = OrderedDict([("ready", line.get("ready")), ("on_the_way", line.get("on_the_way")), ("since_the_night_before", None), ("a_night_of_late", None), ("nights_read", 0),
                       ("nights_at_this_pace", None)])
    if len(counted) >= 2:
        out["since_the_night_before"] = counted[-1][1] - counted[-2][1]
        first = counted[-(PACE_NIGHTS + 1):][0]
        nights = len(counted[-(PACE_NIGHTS + 1):]) - 1
        pace = (counted[-1][1] - first[1]) / float(nights)
        out["a_night_of_late"], out["nights_read"] = round(pace, 1), nights
        if pace > 0 and isinstance(line.get("on_the_way"), int):
            out["nights_at_this_pace"] = int(-(-line["on_the_way"] // pace))
    out["says"] = "the line: %s dances are ready and %s are on the way" % (line.get("ready"), line.get("on_the_way"))
    if out["since_the_night_before"] is not None:
        out["says"] += "; %+d since the night before, %s a night over the last %d nights" % (out["since_the_night_before"], out["a_night_of_late"], out["nights_read"])
        out["says"] += "; at that pace the dances on the way take %d nights" % out["nights_at_this_pace"] if out["nights_at_this_pace"] else "; at that pace the dances on the way do not reach it"
    return out


def run(root=".", today=None):
    rep = Report("returns")
    try:
        m = measure(root, today)
    except Exception as e:
        rep.error("returns: %s" % e)
        return rep.finish()
    prev = jload(os.path.join(root, OUT), {}) or {}
    night = {"night": today or time.strftime("%Y-%m-%d", time.gmtime()), "weak": sorted(s for s, v in m["stages"].items() if v["weak"]),
             "ready": m["the_line"]["ready"], "lessons_waiting": m["the_free_day"]["lessons_waiting"], "questions": m["the_free_day"]["questions_asked_last_night"],
             "without_a_film": ((m["stages"].get("hero_qc") or {}).get("figures") or {}).get("without_a_film"),
             "piles": {p["key"]: p["waits"] for p in m["the_piles"]}, "minutes": m["the_night"]["minutes_in_stages"], "cheap_answers": m["the_night"]["answers_of_the_cheap_readers"]}
    history = [h for h in prev.get("history") or [] if isinstance(h, dict) and h.get("night") != night["night"]] + [night]
    m["the_line"]["moves"] = line_moves(history, m["the_line"])
    doc = OrderedDict([("contract", "da_returns_v1"),
                       ("what_this_is", "What each automation gave back for what it spent, read by rule from the machine's own records every night. A stage marked weak ran without error "
                                        "and gave little for what it spent; the mark says where to look and is not a measure of quality. The checklist shows the sentence beside the stage."),
                       ("updated", now_iso()), ("stages", m["stages"]), ("the_line", m["the_line"]), ("the_free_day", m["the_free_day"]),
                       ("the_piles", m["the_piles"]), ("the_night", m["the_night"]), ("history", history[-KEEP:])])
    jsave(os.path.join(root, OUT), doc)
    os.makedirs(os.path.dirname(os.path.join(root, PUBLIC)), exist_ok=True)
    jsave(os.path.join(root, PUBLIC), doc)
    rep.inc("stages_read", len(m["stages"]))
    rep.inc("stages_that_gave_little", len(night["weak"]))
    for s in night["weak"]:
        rep.note("%s: %s" % (s, m["stages"][s]["says"]))
    # every pile of waiting work, in the record itself: whoever reads the night's newest records reads where the machine stands against its end
    rep.note(m["the_line"]["moves"]["says"])
    rep.note(m["the_night"]["says"])
    for p in m["the_piles"]:
        rep.note(p["says"])
    rep.inc("piles_of_waiting_work", len(m["the_piles"]))
    rep.inc("piles_nothing_works", sum(1 for p in m["the_piles"] if p["whose"] != MACHINE))
    rep.inc("piles_the_night_worked_none_of", sum(1 for p in m["the_piles"] if p["whose"] == MACHINE and not p["worked_last_night"]))
    rep.inc("piles_that_do_not_shrink", sum(1 for p in m["the_piles"] if p["arrived_last_night"] is not None and p["worked_last_night"] and p["arrived_last_night"] >= p["worked_last_night"]))
    return rep.finish()
