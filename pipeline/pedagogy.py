"""Teacher intelligence — the machine studies how the best online teachers teach (MOVIE_PHASE.md).

The tutorial crawler finds lesson videos per dance and ranks them by what viewers say (tutorial_results.json). This stage
watches the best of them — a few a day, through Gemini's video understanding of the public YouTube URL (nothing is
downloaded; first 8 minutes, low resolution; free tier) — and extracts HOW the teacher teaches: the lesson's structure with
timestamps, the counting scheme, the cues and metaphors, demonstration angles and tempo progression, the mistakes the
teacher names, safety advice, the steps as taught with their counts, what makes the lesson easy to absorb — with short
verbatim quotes so every extraction can be checked against the video.

Per-video records accumulate in pedagogy/videos/<youtube_id>.json. pedagogy/teaching_patterns.json aggregates them
(overall, per dance family, per dance) and ULTIMATE_TEACHER.md is rendered from the aggregate: the cumulative playbook
of how the best teachers teach. pipeline/episodes.py follows it when it writes the chapter scripts, so every lesson in the
atlas is built on the same evidence rather than on one teacher's habits. The playbook grows a little every day; nothing is
ever extracted twice; a video that cannot be read is retried after 30 days.
"""
import calendar
import difflib
import os, re, json, glob, time, math
from collections import Counter, defaultdict
from .common import jload, jsave, load_state, log, warn, Report, LLM, now_iso, norm
from . import identity

PEDAGOGY_DIR = "pedagogy"
VIDEOS_DIR = os.path.join(PEDAGOGY_DIR, "videos")
PATTERNS = os.path.join(PEDAGOGY_DIR, "teaching_patterns.json")
PLAYBOOK = "ULTIMATE_TEACHER.md"
RETRY_DAYS = 30
REST_SECONDS = 300     # a rest of the watching when three films in a row got no answer from any watcher: the provider's busy spells last minutes
RESTS = 4              # such rests in one night; after them the stage stops as it always did
PERF_DIR = os.path.join(PEDAGOGY_DIR, "performances")   # what each dance looks and sounds like, observed in its hero video
PERF_SECONDS = 300
PERF_TEXT = ("setting", "dancers", "formation_and_space", "posture", "footwork", "arms_and_hands", "hips_and_torso", "partnering",
             "levels_jumps_turns", "costume_and_props", "cannot_infer")
PERF_SYSTEM = """You are documenting what a dance LOOKS and SOUNDS like in a public performance video, for a dance encyclopedia. Report only what is seen or heard in the supplied part of the video.
Output a single JSON object:
{"shows_dance": true|false  (people are visibly dancing the dance described under DANCE, or a close variant of it; false for talk, slideshows, music-only videos, and false for anything else that only shares the name: choreography or a flash mob to a pop song of that name, a fitness class, a school drill, a dance of another people. A detail of the description that this video does not show - fewer or more dancers, a stage, a prop that is not used - does not make it another dance),
 "setting": "<where and at what kind of occasion, as visible>",
 "dancers": "<how many; men, women, children or mixed as visible; solo, couples or group>",
 "formation_and_space": "<lines, circle, couples, procession; how the group travels>",
 "posture": "<torso, knees and weight, as visible>",
 "footwork": "<the stepping pattern as visible and how it sits on the beat; say what cannot be seen>",
 "arms_and_hands": "<what the arms and hands do; holds; held objects>",
 "hips_and_torso": "<isolations, bends, shimmies, or stillness>",
 "partnering": "<contact, holds, lead and follow, or none>",
 "levels_jumps_turns": "<jumps, squats, floor work, turns>",
 "costume_and_props": "<worn or held items visible>",
 "music_heard": {"instruments": ["<instrument clearly heard or seen>"], "vocals": "<none | solo | chorus | call and response>", "tempo_feel": "slow|moderate|fast|accelerating|varied", "meter_feel": "<duple | triple | compound | free; empty unless clear>"},
 "signature_moments": [{"start_s": 0, "end_s": 10, "what": "<one characteristic movement, described so a learner could recognise it>"}],
 "cannot_infer": "<occlusion, camera cuts, speed, low resolution, anything uncertain>"}
Rules: describe what is visible; never name a step you cannot see; never give history, meanings or origins (a video cannot show them); at most 6 signature_moments with real timestamps inside the supplied window; if shows_dance is false leave every other field empty. Low-resolution sampled frames do not establish exact weight transfer or fast footwork: say so in cannot_infer. This is an unreviewed observation, not a verified fact."""
SEGMENTS = ["intro", "context", "warmup", "full_demo", "breakdown", "count_in", "slow_practice", "follow_along", "layering", "mistakes", "music_practice", "recap", "other"]
SEGMENT_LABEL = {"intro": "welcome and what you will learn", "context": "where the dance comes from", "warmup": "warm-up", "full_demo": "the whole step at full speed, once",
                 "breakdown": "breakdown, one movement at a time", "count_in": "the count, out loud", "slow_practice": "slow practice", "follow_along": "follow-along with the teacher",
                 "layering": "adding the next layer (arms, turns, partner)", "mistakes": "common mistakes and corrections", "music_practice": "practice with the music, full tempo", "recap": "recap and homework", "other": "other"}

EXTRACT_SYSTEM = """You are studying HOW a dance teacher teaches, from a public tutorial video. Report only what is seen or heard in the video.
Output a single JSON object:
{"dance_confirmed": true|false  (the video teaches the dance described under DANCE, or a close variant of it; false for performances, vlogs, music videos, and false when it teaches something else that only shares the name: choreography to a song of that name, a fitness or party routine, a move of another dance style. A class that is simpler than the description, or that teaches one part of the dance, still teaches it),
 "teacher_style": "<two sentences on how this teacher works>", "language": "<spoken language>", "level": "beginner|intermediate|advanced|mixed",
 "lesson_structure": [{"t": "m:ss", "segment": "<one of: """ + ", ".join(SEGMENTS) + """>", "note": "<what happens>"}],
 "counting_scheme": "<how the teacher counts, e.g. 5-6-7-8 / quick-quick-slow / 1-2-3 / and-1-and-2>",
 "cues": ["<short verbal cue the teacher repeats (<= 8 words)>"], "metaphors": ["<image or comparison the teacher uses>"],
 "demonstration": {"angles": ["front"|"back"|"side"|"mirror"|"overhead"], "tempo_progression": ["slow"|"half"|"full"], "repetitions_per_step": <integer or null>},
 "common_mistakes": ["<mistake the teacher names and corrects>"], "safety": ["<body or safety advice given>"],
 "steps_taught": [{"name": "<step as the teacher calls it>", "counts": "<counts>", "description": "<one line>"}],
 "absorbability": {"what_works": ["<what makes this lesson easy to absorb>"], "what_hinders": ["<what gets in the way>"]},
 "quotes": [{"t": "m:ss", "text": "<verbatim quote, at most 15 words>"}],
 "evidence_segments": [{"start_s": 0, "end_s": 10, "topic": "movement|teaching",
   "observation": "<specific observed movement or teaching method; describe, do not transcribe>",
   "viewpoint": "<angle and whether the image is mirrored; unknown if unclear>",
   "cannot_infer": "<occlusion, weight transfer, fast movement or other uncertainty>"}],
 "distinctive_method": "<a specific unusual approach worth comparing, not a claim it is best>"}
Rules: 3 to 6 quotes; every list item must come from the video; empty lists when the video shows nothing of the kind;
never invent timestamps; if dance_confirmed is false, keep every list empty. Only the first 480 seconds are supplied.
Give at most 6 evidence_segments. A sampled frame does not establish continuous motion or weight transfer.
Separate what the teacher says from what you can observe. Never infer teaching effectiveness from views/likes.
The extraction is an unreviewed candidate. Describe uncertainty; do not invent corrections or missing counts."""


def evidence_segments(items):
    out = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        start, end = item.get("start_s"), item.get("end_s")
        if (type(start) not in (int, float) or type(end) not in (int, float)
                or not math.isfinite(start) or not math.isfinite(end) or not 0 <= start < end <= 480
                or item.get("topic") not in ("movement", "teaching") or not item.get("observation")):
            continue
        out.append({"start_s": start, "end_s": end, "topic": item["topic"],
                    **{k: str(item.get(k) or "")[:400] for k in ("observation", "viewpoint", "cannot_infer")},
                    "verification": "model_candidate"})
    return out[:6]

def _norm_cue(s):
    return re.sub(r"[^a-z0-9' -]", "", (s or "").lower()).strip()

def _norm_count(s):
    s = "" if str(s or "").strip().lower() in ("null", "none", "n/a", "unknown", "not given") else str(s)   # a model's stand-in for 'nothing' is nothing
    s = s.lower().replace("–", "-").replace("—", "-")
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s[:60]

def wait_days(v):
    """A failed read is usually the model or the day's video quota, not the video: two quick retries, then monthly."""
    return 2 if (v.get("status") == "failed" and int(v.get("attempts") or 1) < 3) else RETRY_DAYS

def keep_or_save(path, rec):
    """Never lose a studied video: when a new attempt fails, the earlier good record stays and only the attempt is noted."""
    prev = jload(path, {}) or {}
    rec["attempts"] = int(prev.get("attempts") or (1 if prev else 0)) + 1
    if rec.get("status") != "ok" and prev.get("status") == "ok":
        prev["attempted_at"], prev["attempts"] = rec["analysed_at"], rec["attempts"]
        jsave(path, prev)
        return "kept"
    jsave(path, rec)
    return rec["status"]

# ------------------------------------------------------------------ candidate selection
# ------------------------------------------------------------------ the steps question: the steps with the teacher's own counts
# The first study of a lesson asks how the teacher teaches, sixteen things in one question, and its list of steps is often
# one line for the whole lesson ("basic step, counts 1-8"). On 30 November 2026, of the 505 dances on the way to the starting
# line 423 lacked the steps with their counts; 57 of those had a studied lesson, and in 42 of them the first study had heard
# the teacher count. This second question asks one thing of such a lesson: the steps, each with the teacher's count and the
# time it is shown. It is asked of two different models, and it counts only when their counts agree.
STEPS_VERSION = 3      # 2, 3 (30 November 2026, after reading the first ten and then fifty answers): what makes two readings agree, see decide()
STEPS_SECONDS = 480
PAIR_SECONDS = 20      # two readings name the same moment of the video when their times are this close (seen live: 1 to 16 seconds apart)
# "what the feet do" that says nothing about the feet (seen live: five "steps" of a knife-spinning lesson, each "not shown")
NOTHING = re.compile(r"(?:not (?:shown|visible|seen|clear|described|in frame)|unclear|unknown|n/?a|none|same(?: as (?:above|before))?|standing(?: still)?|(?:the )?feet (?:are )?(?:not (?:shown|visible)|out of frame))\W*", re.I)
STEPS_SYSTEM = """You are writing down the steps a dance teacher teaches in a public tutorial video, each with the teacher's own count, for a dance encyclopedia. Report only what is seen and heard in the part of the video you are given.
Output a single JSON object:
{"teaches_steps": true|false  (the teacher breaks the dance down into steps; false for a talk, a performance, or a follow-along with no breakdown),
 "counts_aloud": true|false  (while showing the steps the teacher counts or names the rhythm: numbers, "quick, slow", syllables, or counts written on screen),
 "counting": "<how the teacher counts, e.g. 1-2-3 / 5-6-7-8 / quick-quick-slow / and-1-and-2>",
 "steps": [{"t": "m:ss", "name": "<the step as the teacher calls it, or a plain name>",
            "counts": "<the counts this step takes, as the teacher counts them, e.g. 1-2 / 3&4 / slow>",
            "feet": "<what the feet do on these counts: which foot, where it goes, where the weight is>",
            "body": "<arms, turn or direction of travel, when shown>"}],
 "pattern": "<how the steps join into the basic pattern and how it repeats, one or two lines>",
 "cannot_tell": "<what could not be seen or heard: feet out of frame, speed, a language you could not follow>"}
Rules: list the steps in the order the teacher shows them, one entry for each step the teacher shows separately, not one entry for the whole dance.
"t" is the time in the video where the teacher shows that step. Never invent a time.
"counts" is the teacher's own count for that step. If the teacher does not count a step, leave its "counts" empty. Never work counts out from the music yourself.
At most 12 steps. An empty list when the video shows no breakdown. Do not transcribe speech: describe."""
COUNT_TOKEN = re.compile(r"[1-9]|&|\b(?:and|quick|slow|one|two|three|four|five|six|seven|eight)\b", re.I)
WORD_COUNT = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "and": "&"}


def _seconds(t):
    """'m:ss' or 'h:mm:ss' as seconds; None for anything else (a time that cannot be read is no time)."""
    try:
        parts = [int(x) for x in str(t).strip().split(":")]
    except ValueError:
        return None
    if not 2 <= len(parts) <= 3 or any(x < 0 for x in parts) or any(x > 59 for x in parts[1:]):
        return None
    return sum(x * 60 ** i for i, x in enumerate(reversed(parts)))


def steps_window(rec):
    """Where the steps question looks: from a little before the breakdown the first study marked, when it marked one; eight minutes.
    The first study saw only the first eight minutes, so a breakdown that begins late was cut short there."""
    for p in (rec.get("extraction") or {}).get("lesson_structure") or []:
        if isinstance(p, dict) and p.get("segment") in ("breakdown", "count_in", "slow_practice", "layering"):
            s = _seconds(p.get("t"))
            if s is not None:
                return max(0, s - 20), STEPS_SECONDS
    return 0, STEPS_SECONDS


def count_tokens(counts):
    """The counts of one step as a list: '1-2' is 1, 2; '3&4' is 3, &, 4; '5-8' (two numbers more than one apart) is 5, 6, 7, 8."""
    text = str(counts or "").lower()
    m = re.fullmatch(r"\s*([1-9])\s*(?:-|to|through)\s*([1-9])\s*", text)
    if m and int(m.group(2)) > int(m.group(1)) + 1:
        return [str(n) for n in range(int(m.group(1)), int(m.group(2)) + 1)]
    return [WORD_COUNT.get(x.lower(), x.lower()) for x in COUNT_TOKEN.findall(text)]


def read_steps(jd, start, end):
    """One model's answer to the steps question, kept to what can be checked: a step needs what the feet do and a time
    inside the part of the video that was supplied; its counts are kept only when they are counts."""
    if not isinstance(jd, dict):
        return None
    steps = []
    for x in jd.get("steps") or []:
        if not isinstance(x, dict):
            continue
        t, feet = _seconds(x.get("t")), re.sub(r"\s+", " ", str(x.get("feet") or "")).strip()
        if t is None or not start - 5 <= t <= end + 5 or len(feet) < 8 or NOTHING.fullmatch(feet):
            continue
        counts = _norm_count(x.get("counts"))
        steps.append({"t": str(x.get("t")).strip()[:8], "name": str(x.get("name") or "").strip()[:80], "counts": counts if count_tokens(counts) else "",
                      "feet": feet[:200], "body": re.sub(r"\s+", " ", str(x.get("body") or "")).strip()[:160]})
    return {"teaches_steps": jd.get("teaches_steps") is True, "counts_aloud": jd.get("counts_aloud") is True, "counting": _norm_count(jd.get("counting")),
            "steps": steps[:12], "pattern": str(jd.get("pattern") or "")[:300], "cannot_tell": str(jd.get("cannot_tell") or "")[:200]}


def counted(reading):
    return [s for s in (reading or {}).get("steps") or [] if s.get("counts")]


def flat_counts(reading):
    return [tok for s in counted(reading) for tok in count_tokens(s["counts"])]


def _like(x, y):
    return difflib.SequenceMatcher(None, x, y).ratio()


FILLER = {"the", "and", "then", "with", "from", "while", "into", "onto", "are", "is", "both", "each", "one", "other", "slightly", "foot", "feet", "step", "stepp", "that", "this",
          "its", "their", "them", "for", "not", "can", "also", "very", "more", "same", "start", "position", "place", "movement", "move", "basic", "variation", "time"}


def _stem(w):
    if len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
    elif len(w) > 4 and w.endswith("ed"):
        w = w[:-2]
    elif w.endswith(("sses", "shes", "ches", "xes")):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    return w


def _words(*texts):
    """The words of a description that say something about the movement, endings cut so 'shifting' and 'shifts' are one word."""
    return {w for w in (_stem(x) for t in texts for x in re.findall(r"[a-zà-ÿ]{3,}", str(t or "").lower())) if w not in FILLER}


def counts_alike(x, y):
    """Two counts of one step are the same count when they are the same, token for token. A long count may differ a
    little (a twelve-count written out to ten by one reading and to twelve by the other); a short one may not: "1-2" is
    not "1-2-3"."""
    a, b = count_tokens(x), count_tokens(y)
    return bool(a) and (a == b or (min(len(a), len(b)) >= 8 and _like(a, b) >= 0.85))


def _told(step):
    """What one reading says a step is: its name and what the feet do."""
    return _words(step.get("name"), step.get("feet"))


def same_step(x, y, strong=False):
    """Do two readings tell the same step? By what the feet do (two shared movement words), or by the step's name: two
    shared words of the name ("arms cross and open"), or one with one of the feet. What the arms and body do is not
    asked: every reading writes "arms" and "hands", and two readings of different steps then seemed to agree (seen live:
    'right foot steps behind, side, crossed' against 'alternating heel taps', joined only by a skirt and an arm).
    strong: for a step that stands alone - four shared words about the feet, or the name and two."""
    names = _words(x.get("name")) & _words(y.get("name"))
    feet = _words(x.get("feet")) & _words(y.get("feet"))
    if strong:
        return len(feet) >= 4 or (bool(names) and len(feet) >= 2)
    return len(feet) >= 2 or len(names) >= 2 or (bool(names) and bool(feet))


def same_moments(a, b, strong=False):
    """The counted steps both readings saw at the same moment of the video, with the same counts, and told alike
    (same_step): [(step of a, step of b)] in the order of the video, each step used once, the nearest in time first."""
    ca, cb = counted(a), counted(b)
    near = sorted((abs(_seconds(x["t"]) - _seconds(y["t"])), i, j) for i, x in enumerate(ca) for j, y in enumerate(cb)
                  if abs(_seconds(x["t"]) - _seconds(y["t"])) <= PAIR_SECONDS and counts_alike(x["counts"], y["counts"]) and same_step(x, y, strong))
    used_a, used_b, out = set(), set(), []
    for _, i, j in near:
        if i not in used_a and j not in used_b:
            used_a.add(i); used_b.add(j); out.append((ca[i], cb[j]))
    return sorted(out, key=lambda p: _seconds(p[0]["t"]))


def decide(first, second):
    """What two readings of one lesson establish. Returns (status, likeness 0..1, the steps to keep, how they agree).

    Both must have heard the teacher count. Then they agree in one of three ways:
      same_moments - two or more steps that both readings saw at the same moment of the video, with the same counts, and
                     told alike (same_step: by the feet, or by the step's name). Only those steps are kept: what one
                     reading saw and the other did not is left out.
      same_counts  - both found two or more counted steps, the counts in order are nearly the same however each reading cut
                     them into steps, every counted step of the shorter reading stands next to one of the other in the
                     video, and the two tell the same thing. The fuller reading's counted steps are kept.
      one_step     - one step that both readings saw at the same moment, with the same count of two or more counts, and
                     told alike strongly (four shared words about the feet, or the step's name and two). A lesson of
                     a dance that is one step (a kolo's basic step, to the right and back) teaches no second one.
    Read live on 30 November 2026 (fifty lessons): two readings that name the same moments, counts and movement are the
    lesson (pachanga, poco-poco; bankhead bounce, whose feet stay in place, by its named arm movements); the same
    moments and count with two different stories about the feet are a count and not yet steps (alegrias); a reading that
    writes "1-2-3-4" under every step finds no partner in the other (kebyar duduk, condong); one move cut into its four
    counts is not two steps (pogo rock)."""
    ca, cb = counted(first), counted(second)
    aloud = bool(first.get("counts_aloud") and second.get("counts_aloud"))
    if not ca or not cb or not aloud:
        return ("no_counts" if len(ca) < 2 and len(cb) < 2 else "differ"), 0.0, [], None
    varied = lambda pairs, side: (len({p[side]["feet"].lower() for p in pairs}), sum(len(p[side]["feet"]) for p in pairs))
    same = same_moments(first, second)
    share = round(len(same) / max(1, min(len(ca), len(cb))), 2)
    if len(same) >= 2:
        side = 1 if varied(same, 1) > varied(same, 0) else 0          # the reading that tells the steps apart; the first when they are equal
        return "ok", share, [p[side] for p in same], "same_moments"
    fa, fb = flat_counts(first), flat_counts(second)
    like = round(_like(fa, fb), 2) if fa and fb else 0.0
    if len(ca) >= 2 and len(cb) >= 2 and like >= 0.75:
        few, many = (ca, cb) if len(ca) <= len(cb) else (cb, ca)
        if all(any(abs(_seconds(x["t"]) - _seconds(y["t"])) <= PAIR_SECONDS for y in many) for x in few) \
                and len(set().union(*map(_told, few)) & set().union(*map(_told, many))) >= 3:
            return "ok", like, many, "same_counts"
    strong = [p for p in same_moments(first, second, strong=True) if min(len(count_tokens(p[0]["counts"])), len(count_tokens(p[1]["counts"]))) >= 2]
    if strong:
        side = 1 if varied(strong[:1], 1) > varied(strong[:1], 0) else 0
        return "ok", share, [strong[0][side]], "one_step"
    if len(ca) < 2 and len(cb) < 2:
        return "no_counts", 0.0, [], None       # one counted step in each reading, and they are not the same step
    return "differ", max(share, like) if len(ca) >= 2 and len(cb) >= 2 else share, [], None


def settle(rec, study, keep):
    """Write what the readings establish into the lesson's record. On ok the agreed steps replace the first study's short
    list, which is kept beside them; otherwise the first study's list stands (and comes back if an earlier rule had replaced it)."""
    ex = rec.setdefault("extraction", {})
    if study.get("status") == "ok" and keep:
        ex.setdefault("steps_first_study", ex.get("steps_taught") or [])
        ex["steps_taught"] = [{"name": x["name"] or ("counts " + x["counts"] if x["counts"] else "step"), "counts": x["counts"],
                               "description": (x["feet"] + ("; " + x["body"] if x.get("body") else ""))[:200], "t": x["t"]} for x in keep]
        if study.get("agree") == "one_step":     # the one agreed step leads; what else the first study listed stays behind it
            ex["steps_taught"] += [x for x in ex["steps_first_study"] if isinstance(x, dict) and norm(x.get("name") or "") != norm(ex["steps_taught"][0]["name"])]
        counting = next((r.get("counting") for r in study.get("readings") or [] if r.get("counting")), "")
        if not _norm_count(ex.get("counting_scheme")) and counting:
            ex["counting_scheme"] = counting
    elif "steps_first_study" in ex:
        ex["steps_taught"] = ex.pop("steps_first_study")
    rec["steps_study"] = study


def study_steps(rec, dance_name, llm):
    """Ask the steps question of one studied lesson, twice, of two different models. Changes rec in place and returns the status:
    ok (the readings agree: see decide), no_counts (neither reading found counted steps), differ, one_reading (no second
    model to ask today), failed."""
    start, seconds = steps_window(rec)
    end = start + seconds
    user = (f"DANCE: {dance_name}\nVIDEO TITLE: {rec.get('title')}\nCHANNEL: {rec.get('channel')}\n"
            f"You are given the video from {start // 60}:{start % 60:02d} to {end // 60}:{end % 60:02d}. Write down the steps the teacher teaches, as specified.")
    ask = dict(strong=False, temperature=0.1, max_tokens=2500, video_url=rec.get("url") or f"https://www.youtube.com/watch?v={rec.get('youtube_id')}",
               video_seconds=seconds, video_start=start)
    study = {"version": STEPS_VERSION, "asked_at": now_iso(), "window": {"start_s": start, "end_s": end, "resolution": "low"}, "human_verified": False, "readings": []}
    # the flash models are the writer's (twenty answers a day each): this question goes to the flash-lite models only
    writers = {m for m in llm.gemini_models(False) if "lite" not in m}
    first = read_steps(llm.json(STEPS_SYSTEM, user, avoid=writers or None, **ask), start, end)
    model, keep = llm.last_model, []
    if first is None:
        study["status"] = "failed"
    else:
        study["readings"].append(dict(first, model=model))
        second = read_steps(llm.json(STEPS_SYSTEM, user, avoid=writers | {model}, **ask), start, end) if llm.askable(video=True, avoid=writers | {model}) else None
        if second is None:
            study["status"] = "no_counts" if not counted(first) else "one_reading"
        else:
            study["readings"].append(dict(second, model=llm.last_model))
            study["status"], study["likeness"], keep, how = decide(first, second)
            if how:
                study["agree"] = how
    settle(rec, study, keep)
    return study["status"]


def redecide():
    """Lessons whose two readings were weighed under an older rule are weighed again under this one, from the readings as
    they were written down: nobody is asked anything. Returns the number of lessons whose outcome changed."""
    changed = 0
    for f in sorted(glob.glob(os.path.join(VIDEOS_DIR, "*.json"))):
        r = jload(f, {}) or {}
        st = r.get("steps_study") or {}
        if not st or st.get("version") == STEPS_VERSION:
            continue
        before, keep = st.get("status"), None
        if len(st.get("readings") or []) == 2:
            for rd in st["readings"]:
                rd["steps"] = [x for x in rd.get("steps") or [] if not NOTHING.fullmatch(str(x.get("feet") or ""))]
            st["status"], st["likeness"], keep, how = decide(st["readings"][0], st["readings"][1])
            st.pop("agree", None)
            if how:
                st["agree"] = how
        st["version"] = STEPS_VERSION
        if keep is None:
            r["steps_study"] = st       # one reading or none: there is nothing to weigh, what was written down stands
        else:
            settle(r, st, keep)
        jsave(f, r)
        changed += before != st["status"]
        log(f"STEPS weighed again {r.get('slug')} {r.get('youtube_id')}: {before} -> {st['status']}")
    return changed


def pick_step_targets(budget, only=None):
    """Studied lessons whose dance still lacks the steps with their counts. Nearest the starting line first, lessons in
    which the first study heard the teacher count before the others, one lesson a dance a run."""
    from .readiness import _given
    if budget <= 0:
        return []
    line = (load_state("active_ready.json", {}) or {}).get("profiles") or {}
    now, cands = time.time(), []
    for f in sorted(glob.glob(os.path.join(VIDEOS_DIR, "*.json"))):
        r = jload(f, {}) or {}
        slug, p = r.get("slug"), line.get(r.get("slug")) or {}
        if r.get("status") != "ok" or not slug or (only and slug not in only):
            continue
        if p.get("state") != "building" or "footwork_counts" not in (p.get("missing") or []):
            continue
        st = r.get("steps_study") or {}
        if st.get("version") == STEPS_VERSION:
            if st.get("status") in ("ok", "no_counts"):
                continue
            try:
                age = (now - calendar.timegm(time.strptime(str(st.get("asked_at"))[:10], "%Y-%m-%d"))) / 86400      # the date is a UTC date: read it as one, whatever the machine's time zone
            except Exception:
                age = 999
            if age < (1 if st.get("status") in ("one_reading", "failed") else RETRY_DAYS):     # no second reader that day: the next day has one
                continue
        e = r.get("extraction") or {}
        # 31 December 2026: until this day the third place in this order was the figure the lesson search once made from viewers' comments
        cands.append((len(p.get("missing") or []), 0 if _given(e.get("counting_scheme")) else 1, 0.0, slug, f, r))
    cands.sort(key=lambda c: c[:4])
    out, seen = [], set()
    for c in cands:
        if c[3] in seen:
            continue
        seen.add(c[3]); out.append((c[3], c[4], c[5]))
        if len(out) >= budget:
            break
    return out


def shelf_candidates(only=None):
    """Films found on the shelves of the teachers the library holds (pipeline/shelves.py), as (dance, film id, row). Taken only once
    the shelves are part of the night: until then they are a trial, and a trial's candidates are read by name before a night watches
    them (29 December 2026). A dance whose lessons are not looked for gets none, whatever stood in the file."""
    from .run import DAILY
    if "shelves" not in DAILY:
        return []
    from .shelves import the_search, LEVEL_FIRST
    crawler = the_search()
    looked_for = {d.get("slug") for d in (jload("dance_list.json", []) or []) if isinstance(d, dict) and crawler.lessons_looked_for(d)}
    out = []
    for yid, w in sorted(((load_state("shelves.json", {}) or {}).get("waiting") or {}).items()):
        for slug in w.get("slugs") or []:
            if slug in looked_for and not (only and slug not in only):
                out.append((slug, yid, LEVEL_FIRST.get(w.get("level"), 1),
                            {"youtube_id": yid, "title": w.get("title"), "channel": w.get("channel"), "level": w.get("level"), "found_on": "the teacher's shelf"}))
    return out


def pick_targets(budget, only=None):
    if budget <= 0:                                         # a sitting that watches no film (the round's turn for the steps question alone) takes none
        return []
    tut = jload("tutorial_results.json", {}) or {}
    qidx = load_state("qc_index.json", {}) or {}
    ridx = load_state("research_index.json", {}) or {}
    done = {os.path.basename(f)[:-5]: jload(f, {}) or {} for f in glob.glob(os.path.join(VIDEOS_DIR, "*.json"))}
    today = time.time()
    def retry_ok(v):
        if (v.get("status") == "ok" and v.get("evidence_version") == 2) or v.get("status") == "not_a_lesson":
            return False
        t = v.get("attempted_at") or v.get("analysed_at") or ""
        try:
            return today - calendar.timegm(time.strptime(t[:10], "%Y-%m-%d")) >= wait_days(v) * 86400
        except Exception:
            return True
    line = (load_state("active_ready.json", {}) or {}).get("profiles") or {}
    def place(slug):
        pub = (qidx.get(slug) or {}).get("publish_gate") == "publish"
        movie = bool((ridx.get(slug) or {}).get("movie_ready"))
        short = len((line.get(slug) or {}).get("missing") or []) or 99   # how far the page is from active-ready (99 = not measured)
        return (0 if pub else 1), short, (0 if movie else 1)
    # 31 December 2026: the order is made of what the library itself holds, and of nothing viewers gave. Until this day a dance's own finds stood in the
    # order of a figure the lesson search made from comments, likes and views (closed for new films on 22 December, kept in the order here), and a film
    # found on a teacher's shelf came after every one of them. Now, among dances that stand alike: the dance that holds fewer lessons first, so that a
    # first lesson for a dance comes before a fourth for another; then the search's own find before a shelf's; for one dance, a lesson for beginners first.
    from .shelves import LEVEL_FIRST
    holds = Counter(v.get("slug") for v in done.values() if v.get("status") == "ok")
    cands = []                                              # (what it is ordered by, dance, film, row)
    for slug, v in tut.items():
        if only and slug not in only:
            continue
        for l in v.get("lessons") or []:
            yid = l.get("youtube_id")
            if not yid or (yid in done and not retry_ok(done[yid])):
                continue
            cands.append((place(slug) + (min(holds[slug], 5), 0, float(LEVEL_FIRST.get(l.get("level"), 1)), yid), slug, yid, l))
    taken = {c[2] for c in cands}
    for slug, yid, level, l in shelf_candidates(only):
        if yid not in taken and not (yid in done and not retry_ok(done[yid])):
            cands.append((place(slug) + (min(holds[slug], 5), 1, float(level), yid), slug, yid, l))
    cands.sort(key=lambda c: c[0])
    out, seen, films = [], set(), set()
    for _, slug, yid, l in cands:
        if slug in seen or yid in films:            # one film a dance a sitting; and one study a film: a title that names two dances is watched for the first of them
            continue
        seen.add(slug); films.add(yid); out.append((slug, yid, l))
        if len(out) >= budget:
            break
    return out

# ------------------------------------------------------------------ performances: what the dance looks and sounds like
def _records(folder):
    return {os.path.basename(f)[:-5]: jload(f, {}) or {} for f in glob.glob(os.path.join(folder, "*.json"))}

def pick_performances(budget, only=None):
    """Hero videos that passed the vision check, one per dance, never twice: published pages first, then the pages
    closest to active-ready. Sacred or restricted dances are left alone. Most dances have no tutorial on the web;
    their best footage still shows posture, formation, arms, dress and the instruments."""
    if budget <= 0:
        return []
    cat = (jload(os.path.join("public", "catalog", "dances.app.json"), {}) or {}).get("styles") or {}
    qidx = load_state("qc_index.json", {}) or {}
    line = (load_state("active_ready.json", {}) or {}).get("profiles") or {}
    done = _records(PERF_DIR)
    seen_ok = {v.get("slug") for v in done.values() if v.get("status") == "ok"}
    now, cands = time.time(), []
    for slug, st in cat.items():
        yid = (st.get("hero_video_youtube_id") or "").strip()
        if (only and slug not in only) or slug in seen_ok or not re.fullmatch(r"[A-Za-z0-9_-]{11}", yid):
            continue
        if (st.get("hero_qc") or {}).get("verdict") != "pass" or st.get("is_sacred") or st.get("_is_sacred") or st.get("sacred_note"):
            continue
        prev = done.get(yid)
        if prev:
            try:
                if now - calendar.timegm(time.strptime((prev.get("analysed_at") or "")[:10], "%Y-%m-%d")) < wait_days(prev) * 86400:
                    continue
            except Exception:
                pass
        pub = (qidx.get(slug) or {}).get("publish_gate") == "publish"
        cands.append(((0 if pub else 1), len((line.get(slug) or {}).get("missing") or []) or 99, slug, yid))
    cands.sort()
    return [(slug, yid) for *_, slug, yid in cands[:budget]]

def observe(slug, yid, dance_name, llm, about=""):
    """about: what the reader is given about the dance. Since 17 December 2026 the night gives it the dance's names and
    where it belongs (pipeline/identity.py, name_card) and not what the profile says the dance is or how it is danced:
    what is written down here is set beside the profile as a second kind of witness, and a reader that had read the
    profile is none. A film that shows another thing of the same name is taken out afterwards, by the reading of what
    was written down against the whole card (identity.run_block)."""
    url = f"https://www.youtube.com/watch?v={yid}"
    jd = llm.json(PERF_SYSTEM, (about if about.startswith("DANCE: ") else f"DANCE: {dance_name}") + "\nWatch the video (first minutes) and report what is visible and audible, as specified.",
                  strong=False, temperature=0.1, max_tokens=2500, video_url=url, video_seconds=PERF_SECONDS)
    rec = {"youtube_id": yid, "slug": slug, "dance": dance_name, "kind": "performance", "analysed_at": now_iso(), "url": url, "identity_card": identity.tells(about),
           "observation_window": {"start_s": 0, "end_s": PERF_SECONDS, "resolution": "low", "sampling": "provider default; not continuous motion capture", "human_verified": False}}
    if not isinstance(jd, dict):
        rec["status"] = "failed"; return rec
    if jd.get("shows_dance") is not True:
        rec["status"] = "not_the_dance"; return rec
    ob = {k: str(jd.get(k) or "").strip()[:500] for k in PERF_TEXT}
    mh = jd.get("music_heard") if isinstance(jd.get("music_heard"), dict) else {}
    ob["music_heard"] = {"instruments": [str(x)[:60] for x in (mh.get("instruments") or []) if isinstance(x, str) and x.strip()][:10],
                         "vocals": str(mh.get("vocals") or "")[:60], "tempo_feel": str(mh.get("tempo_feel") or "")[:20], "meter_feel": str(mh.get("meter_feel") or "")[:40]}
    ob["signature_moments"] = [{"start_s": m["start_s"], "end_s": m["end_s"], "what": str(m.get("what") or "")[:300]}
                               for m in (jd.get("signature_moments") or []) if isinstance(m, dict) and m.get("what")
                               and type(m.get("start_s")) in (int, float) and type(m.get("end_s")) in (int, float)
                               and 0 <= m["start_s"] < m["end_s"] <= PERF_SECONDS][:6]
    rec["status"], rec["observation"], rec["verification"] = "ok", ob, "model_candidate"
    return rec

# ------------------------------------------------------------------ extraction
def analyse(slug, yid, lesson, dance_name, llm, about=""):
    """about: what the library says the dance is (pipeline/identity.py, card)."""
    url = f"https://www.youtube.com/watch?v={yid}"
    user = ((about if identity.tells(about) else f"DANCE: {dance_name}") + f"\nVIDEO TITLE: {lesson.get('title')}\nCHANNEL: {lesson.get('channel')}\n"
            f"Watch the video (first minutes) and extract how the teacher teaches, as specified.")
    jd = llm.json(EXTRACT_SYSTEM, user, strong=False, temperature=0.1, max_tokens=3000, video_url=url, video_seconds=480)
    rec = {"youtube_id": yid, "slug": slug, "dance": dance_name, "title": lesson.get("title"), "channel": lesson.get("channel"),
           "analysed_at": now_iso(), "url": url, "evidence_version": 2, "identity_card": identity.tells(about),
           "observation_window": {"start_s": 0, "end_s": 480, "resolution": "low",
                                  "sampling": "provider default; not continuous motion capture",
                                  "human_verified": False}}
    if not jd:
        rec["status"] = "failed"; return rec
    if jd.get("dance_confirmed") is False:
        rec["status"] = "not_a_lesson"; rec["extraction"] = {"teacher_style": jd.get("teacher_style")}; return rec
    ex = {}
    ex["teacher_style"] = str(jd.get("teacher_style") or "")[:400]
    ex["language"] = str(jd.get("language") or "")[:40]
    ex["level"] = str(jd.get("level") or "")[:20]
    ex["lesson_structure"] = [{"t": str(x.get("t") or "")[:8], "segment": x.get("segment") if x.get("segment") in SEGMENTS else "other", "note": str(x.get("note") or "")[:160]}
                              for x in (jd.get("lesson_structure") or []) if isinstance(x, dict)][:24]
    ex["counting_scheme"] = _norm_count(jd.get("counting_scheme"))
    ex["cues"] = [str(c)[:80] for c in (jd.get("cues") or []) if isinstance(c, str) and c.strip()][:12]
    ex["metaphors"] = [str(c)[:120] for c in (jd.get("metaphors") or []) if isinstance(c, str) and c.strip()][:8]
    d = jd.get("demonstration") if isinstance(jd.get("demonstration"), dict) else {}
    ex["demonstration"] = {"angles": [a for a in (d.get("angles") or []) if a in ("front", "back", "side", "mirror", "overhead")],
                           "tempo_progression": [a for a in (d.get("tempo_progression") or []) if a in ("slow", "half", "full")],
                           "repetitions_per_step": d.get("repetitions_per_step") if isinstance(d.get("repetitions_per_step"), int) else None}
    ex["common_mistakes"] = [str(c)[:160] for c in (jd.get("common_mistakes") or []) if isinstance(c, str) and c.strip()][:10]
    ex["safety"] = [str(c)[:160] for c in (jd.get("safety") or []) if isinstance(c, str) and c.strip()][:6]
    ex["steps_taught"] = [{"name": str(x.get("name") or "")[:80], "counts": _norm_count(x.get("counts"))[:60], "description": str(x.get("description") or "")[:200]}
                          for x in (jd.get("steps_taught") or []) if isinstance(x, dict) and x.get("name")][:12]
    ab = jd.get("absorbability") if isinstance(jd.get("absorbability"), dict) else {}
    ex["absorbability"] = {"what_works": [str(c)[:160] for c in (ab.get("what_works") or []) if isinstance(c, str)][:6],
                           "what_hinders": [str(c)[:160] for c in (ab.get("what_hinders") or []) if isinstance(c, str)][:6]}
    ex["quotes"] = [{"t": str(q.get("t") or "")[:8], "text": str(q.get("text") or "")[:160]} for q in (jd.get("quotes") or []) if isinstance(q, dict) and q.get("text")][:6]
    ex["evidence_segments"] = evidence_segments(jd.get("evidence_segments"))
    ex["distinctive_method"] = str(jd.get("distinctive_method") or "")[:400]
    rec["status"] = "ok"; rec["extraction"] = ex
    return rec

# ------------------------------------------------------------------ aggregation
def _top(counter, n, min_count=1):
    return [k for k, c in counter.most_common(n) if c >= min_count]

def _segment_order(structs):
    """Canonical order: each segment's average relative position across lessons; segments seen in fewer than 15 % of lessons are dropped."""
    pos, seen = defaultdict(list), Counter()
    for st in structs:
        n = len(st)
        if n < 2:
            continue
        for i, x in enumerate(st):
            pos[x["segment"]].append(i / (n - 1)); seen[x["segment"]] += 1
    total = max(1, len([s for s in structs if len(s) >= 2]))
    order = sorted((sum(v) / len(v), k) for k, v in pos.items() if seen[k] / total >= 0.15 and k != "other")
    return [k for _, k in order]

def _aggregate(records):
    oks = [r for r in records if r.get("status") == "ok" and r.get("extraction")]
    counting = Counter(r["extraction"]["counting_scheme"] for r in oks if r["extraction"].get("counting_scheme"))
    cues = Counter(_norm_cue(c) for r in oks for c in r["extraction"].get("cues") or [] if _norm_cue(c))
    mistakes = Counter(c.strip().rstrip(".").lower() for r in oks for c in r["extraction"].get("common_mistakes") or [])
    works = Counter(c.strip().rstrip(".").lower() for r in oks for c in (r["extraction"].get("absorbability") or {}).get("what_works") or [])
    hinders = Counter(c.strip().rstrip(".").lower() for r in oks for c in (r["extraction"].get("absorbability") or {}).get("what_hinders") or [])
    angles = Counter(a for r in oks for a in (r["extraction"].get("demonstration") or {}).get("angles") or [])
    tempos = Counter(a for r in oks for a in (r["extraction"].get("demonstration") or {}).get("tempo_progression") or [])
    reps = sorted(x for x in ((r["extraction"].get("demonstration") or {}).get("repetitions_per_step") for r in oks) if isinstance(x, int) and 0 < x < 20)
    safety = Counter(c.strip().rstrip(".").lower() for r in oks for c in r["extraction"].get("safety") or [])
    metaphors = [c for r in oks for c in r["extraction"].get("metaphors") or []][:12]
    quotes = [{"dance": r.get("dance"), "t": q.get("t"), "text": q.get("text"), "video": r.get("youtube_id")} for r in oks for q in (r["extraction"].get("quotes") or [])[:2]][:16]
    demo = []
    if angles:
        demo.append("views used by most teachers: " + ", ".join(k for k, _ in angles.most_common(3)))
    if tempos:
        demo.append("tempo progression: " + " → ".join(k for k in ("slow", "half", "full") if tempos.get(k)))
    if reps:
        demo.append(f"repetitions per step: about {reps[len(reps) // 2]}")
    return {"videos": len(oks), "dances": len({r.get("slug") for r in oks}), "counting": counting.most_common(1)[0][0] if counting else None, "counting_all": counting.most_common(6),
            "cues": _top(cues, 12), "mistakes": _top(mistakes, 12), "what_works": _top(works, 10), "what_hinders": _top(hinders, 8), "safety": _top(safety, 8),
            "demonstration": demo, "segment_order": _segment_order([r["extraction"].get("lesson_structure") or [] for r in oks]),
            "metaphors": metaphors, "quotes": quotes}

def aggregate():
    records = [jload(f, {}) or {} for f in glob.glob(os.path.join(VIDEOS_DIR, "*.json"))]
    styles = (jload(os.path.join("public", "catalog", "dances.app.json"), {}) or {}).get("styles") or {}
    # The teaching of a withheld dance is not offered, so its lessons make no pattern of its own: no count, no cue, no
    # step as a teacher taught it (rule 3). Until 26 December 2026 this file carried one for every withheld dance whose
    # lessons had been studied before it was held back (67 dances, 44 of them with their steps), and the episode pack of
    # the dance copied it. The lessons still count in what the teachers of a family, and of the whole atlas, do.
    held = {s for s, v in styles.items() if isinstance(v, dict) and v.get("teaching_held")}
    fam_of = {}
    for r in records:
        s = r.get("slug")
        if s and s not in fam_of:
            rec = jload(os.path.join("research_results", s + ".json"), None)
            fam_of[s] = (rec or {}).get("family") or (styles.get(s) or {}).get("family")
    by_family, by_slug = {}, {}
    for fam in sorted({f for f in fam_of.values() if f}):
        by_family[fam] = _aggregate([r for r in records if fam_of.get(r.get("slug")) == fam])
    left_out = 0
    for slug in sorted({r.get("slug") for r in records if r.get("slug")}):
        if slug in held:
            left_out += 1
            continue
        rs = [r for r in records if r.get("slug") == slug]
        a = _aggregate(rs)
        a["steps_as_taught"] = [x for r in rs if r.get("status") == "ok" for x in (r["extraction"].get("steps_taught") or [])][:10]
        a["videos_list"] = [{"youtube_id": r.get("youtube_id"), "title": r.get("title"), "channel": r.get("channel"), "status": r.get("status")} for r in rs]
        by_slug[slug] = a
    out = {"generated_at": now_iso(), "videos_total": len(records), "videos_ok": sum(1 for r in records if r.get("status") == "ok"),
           "videos_not_lessons": sum(1 for r in records if r.get("status") == "not_a_lesson"), "videos_failed": sum(1 for r in records if r.get("status") == "failed"),
           "withheld_dances_left_out": left_out,
           "global": _aggregate(records), "by_family": by_family, "by_slug": by_slug}
    jsave(PATTERNS, out)
    with open(PLAYBOOK, "w", encoding="utf-8") as f:
        f.write(render_playbook(out))
    return out

def leave_out(held):
    """The build has just held dances back: any of them that still has a pattern of its own in the study's file is taken
    out of it the same night, before the door looks (26 December 2026). The study writes the file again later in the
    night without them (aggregate). Returns how many were taken out; the file is written only when one was."""
    pt = jload(PATTERNS, None)
    if not isinstance(pt, dict) or not isinstance(pt.get("by_slug"), dict):
        return 0
    gone = sorted(s for s in pt["by_slug"] if s in held)
    if not gone:
        return 0
    for s in gone:
        del pt["by_slug"][s]
    pt["withheld_dances_left_out"] = (pt.get("withheld_dances_left_out") or 0) + len(gone)
    jsave(PATTERNS, pt)
    with open(PLAYBOOK, "w", encoding="utf-8") as f:
        f.write(render_playbook(pt))
    return len(gone)

# ------------------------------------------------------------------ the playbook
def render_playbook(pt):
    g = pt.get("global") or {}
    L = ["# THE ULTIMATE TEACHER — how the best online dance teachers teach", "",
         f"*Built by the machine from {pt.get('videos_ok', 0)} tutorial lessons across {g.get('dances', 0)} dances and {len(pt.get('by_family') or {})} dance families "
         f"(studied: {pt.get('videos_total', 0)} videos; {pt.get('videos_not_lessons', 0)} were not lessons; {pt.get('videos_failed', 0)} could not be read). "
         f"Updated {pt.get('generated_at', '')[:10]}. It grows every day. The chapter scripts in `episodes/` follow it. See `MOVIE_PHASE.md`.*", ""]
    if not g.get("videos"):
        L += ["No lesson has been studied yet. Until the first ones land, the scripts use the built-in formula: count out loud, demonstrate front and back,",
              "three slow repetitions before tempo, one correction at a time, then dance it to the music.", ""]
        return "\n".join(L)
    L += ["## The lesson skeleton the best teachers share", ""]
    order = g.get("segment_order") or []
    for i, seg in enumerate(order, 1):
        L.append(f"{i}. **{SEGMENT_LABEL.get(seg, seg)}**")
    L += ["", "## How they count", "", f"Most common: **{g.get('counting')}**" + (" — also: " + "; ".join(f"{k} ({c})" for k, c in (g.get("counting_all") or [])[1:5]) if len(g.get("counting_all") or []) > 1 else ""), ""]
    L += ["## How they demonstrate", ""] + [f"- {d}" for d in (g.get("demonstration") or [])] + [""]
    L += ["## The cues they repeat", ""] + [f"- {c}" for c in (g.get("cues") or [])] + [""]
    if g.get("metaphors"):
        L += ["## Images they use", ""] + [f"- {m}" for m in g["metaphors"][:8]] + [""]
    L += ["## Mistakes they name most", ""] + [f"- {m}" for m in (g.get("mistakes") or [])] + [""]
    if g.get("safety"):
        L += ["## Body and safety advice", ""] + [f"- {m}" for m in g["safety"]] + [""]
    L += ["## What makes a lesson absorbable", ""] + [f"- {w}" for w in (g.get("what_works") or [])] + ["", "## What gets in the way", ""] + [f"- {w}" for w in (g.get("what_hinders") or [])] + [""]
    if g.get("quotes"):
        L += ["## In their words", ""] + [f"- \"{q['text']}\" — {q['dance']} lesson, {q['t']} (youtube {q['video']})" for q in g["quotes"][:10]] + [""]
    fams = sorted(((v.get("videos") or 0, k) for k, v in (pt.get("by_family") or {}).items()), reverse=True)[:8]
    if fams:
        L += ["## By dance family", ""]
        for n, fam in fams:
            v = pt["by_family"][fam]
            L.append(f"**{fam}** ({n} lesson{'s' if n != 1 else ''}): counting {v.get('counting') or '—'}; order: " + " → ".join(SEGMENT_LABEL.get(s, s) for s in (v.get("segment_order") or [])[:8]) + (("; cues: " + ", ".join(v.get("cues")[:5])) if v.get("cues") else ""))
        L.append("")
    L += ["## By dance", ""]
    for slug, v in sorted((pt.get("by_slug") or {}).items()):
        if not v.get("videos"):
            continue
        steps = "; ".join(f"{s.get('name')} ({s.get('counts')})" if s.get("counts") else s.get("name") for s in (v.get("steps_as_taught") or [])[:4])
        L.append(f"- **{slug}** — {v['videos']} lesson{'s' if v['videos'] != 1 else ''}; counting {v.get('counting') or '—'}" + (f"; steps as taught: {steps}" if steps else "") + (f"; mistakes: {', '.join(v['mistakes'][:3])}" if v.get("mistakes") else ""))
    L += ["", "## Method", "", "Each lesson is watched once by a vision-language model (first eight minutes, public YouTube URL, nothing downloaded) and reduced to a fixed form: structure with timestamps, counting, cues, demonstration, mistakes, safety, steps with counts, absorbability, verbatim quotes. The lists above are frequencies across all lessons; a line appears only when at least one teacher did it. Per-video records: `pedagogy/videos/`. Aggregate: `pedagogy/teaching_patterns.json`.", ""]
    return "\n".join(L)

# ------------------------------------------------------------------ run
def run(budget=6, only=None, performances=None, steps=None, checks=None):
    rep = Report("pedagogy")
    os.makedirs(VIDEOS_DIR, exist_ok=True)
    llm = LLM()
    if not llm.gemini_key and not llm.dry:
        rep.note("no GEMINI_API_KEY: video understanding needs Gemini; aggregate only")
        targets = []
    else:
        targets = pick_targets(budget, only=only)
    rep.note(f"lessons to study: {len(targets)} (budget {budget})")
    cat = (jload(os.path.join("public", "catalog", "dances.app.json"), {}) or {}).get("styles") or {}
    # what the library says each dance is: a video found by the dance's name is judged against the dance (pipeline/identity.py)
    about = lambda slug: identity.card(cat.get(slug) or {}, jload(os.path.join("research_results", slug + ".json"), {}) or {})
    deadline = time.time() + 60 * int(os.environ.get("PEDAGOGY_MAX_MINUTES", "60"))   # lessons and performances share it
    misses = 0   # three unreadable videos in a row mean the model or the day's video quota is gone: stop, do not burn attempts
    # 30 December 2026, read from the first night the shelves fed the watcher: 52 films to watch, and at 18:20 the provider was overloaded for
    # some minutes; three films in a row got no answer, the stage stopped with 11 unwatched and 76 of its 90 minutes unspent, and the three
    # were written down as failed readings, which kept them from the next two nights and took them off the shelves' waiting list. A question
    # nobody answered says nothing about the film: nothing is written, the film is asked once more at the end of the night's list, and three
    # in a row are a rest, not the end, while the stage's time lasts.
    rest_seconds = 0 if os.environ.get("DA_SELFTEST") else REST_SECONDS
    queue, rests = [(slug, yid, lesson, False) for slug, yid, lesson in targets], 0
    while queue:
        slug, yid, lesson, again = queue.pop(0)
        name = (cat.get(slug) or {}).get("name") or slug.replace("-", " ")
        if time.time() > deadline:
            rep.inc("stopped_early"); break
        if misses >= 3:
            if rests >= RESTS or time.time() + rest_seconds > deadline:
                rep.inc("stopped_early"); break
            rests += 1; rep.inc("rests_while_no_watcher_answered")
            time.sleep(rest_seconds); misses = 0
        try:
            if llm.dry:
                rep.inc("dry_run"); continue
            unserved = getattr(llm, "unserved", 0)
            rec = analyse(slug, yid, lesson, name, llm, about=about(slug))
            if rec["status"] == "failed" and getattr(llm, "unserved", 0) > unserved:
                rep.inc("video_no_watcher_answered"); misses += 1
                if not again:
                    queue.append((slug, yid, lesson, True))
                continue
            rep.inc("video_" + keep_or_save(os.path.join(VIDEOS_DIR, yid + ".json"), rec))
            misses = misses + 1 if rec["status"] == "failed" else 0
            log(f"PEDAGOGY {slug} {yid}: {rec['status']}" + (f" counting={rec['extraction'].get('counting_scheme')} steps={len(rec['extraction'].get('steps_taught') or [])}" if rec.get("status") == "ok" else ""))
        except Exception as e:
            rep.error(f"pedagogy {slug} {yid}: {e}")
    # the steps question: lessons already studied whose dance still lacks the steps with their counts (STEPS_BUDGET a day)
    from .health import scaled
    again = redecide()
    if again:
        rep.inc("steps_weighed_again_changed", again)
    waiting = pick_step_targets(10 ** 6, only=only)       # one lesson a dance: how long the queue is tells whether STEPS_BUDGET keeps pace
    asks = waiting[:max(0, (scaled("STEPS_BUDGET", 0) if steps is None else steps) if (llm.gemini_key and not llm.dry and misses < 3) else 0)]
    rep.note(f"lessons asked for their steps: {len(asks)} of {len(waiting)} dances waiting")
    rep.inc("dances_waiting_for_the_steps_question", len(waiting))      # counted, not only said: the night's own reading of what waits takes it (pipeline/returns.py)
    for slug, path, rec in asks:
        if time.time() > deadline or misses >= 3:
            rep.inc("stopped_early"); break
        try:
            status = study_steps(rec, (cat.get(slug) or {}).get("name") or slug.replace("-", " "), llm)
            jsave(path, rec)
            rep.inc("steps_" + status)
            misses = misses + 1 if status == "failed" else 0
            log(f"STEPS {slug} {rec.get('youtube_id')}: {status}" + (f" likeness={rec['steps_study'].get('likeness')} {rec['steps_study'].get('agree') or ''} steps={len(rec['extraction'].get('steps_taught') or [])}" if status in ("ok", "differ") else ""))
        except Exception as e:
            rep.error(f"steps {slug} {rec.get('youtube_id')}: {e}")
    # the second mission: observe the hero performance of dances that have no studied lesson (PERFORMANCE_BUDGET a day)
    want = scaled("PERFORMANCE_BUDGET", 0) if performances is None else performances
    shows = pick_performances(want if (llm.gemini_key and not llm.dry and misses < 3) else 0, only=only)
    rep.note(f"performances to observe: {len(shows)}")
    os.makedirs(PERF_DIR, exist_ok=True)
    for slug, yid in shows:
        if time.time() > deadline or misses >= 3:
            rep.inc("stopped_early"); break
        try:
            rec = observe(slug, yid, (cat.get(slug) or {}).get("name") or slug.replace("-", " "), llm,
                          about=identity.name_card(cat.get(slug) or {}, jload(os.path.join("research_results", slug + ".json"), {}) or {}))
            rep.inc("performance_" + keep_or_save(os.path.join(PERF_DIR, yid + ".json"), rec))
            misses = misses + 1 if rec["status"] == "failed" else 0
            log(f"PERFORMANCE {slug} {yid}: {rec['status']}")
        except Exception as e:
            rep.error(f"performance {slug} {yid}: {e}")
    # videos studied before the studies were told what the dance is: read against the dance's description (IDENTITY_BUDGET a day)
    if llm.gemini_key and not llm.dry and misses < 3:
        identity.run_block(llm, rep, scaled("IDENTITY_BUDGET", 0) if checks is None else checks, only=only)
    pt = aggregate()
    llm.record(rep)
    rep.note(f"playbook: {pt.get('videos_ok')} lessons across {(pt.get('global') or {}).get('dances')} dances")
    return rep.finish()
