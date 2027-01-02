"""The count on the beat: a trial, by hand (31 December 2026).

The owner (27 December): "the music mapped with the motion". And on 30 December: music "in notes that runs, and the notes and the rhythm tied to the
movements". The map of a dance is written in counts and its music in beats (LEDGER.md, "The heart of it"): they share one clock only if a count is
tied to a beat. On 31 December it was tied for no dance (the list, A11.27.1; pipeline/inner.py, the_clock).

What can witness the tie is a teacher who counts while the music plays. The first study of a lesson names the second at which the teacher practises
with music; counted that day, 449 lessons of 321 dances hold both a spoken count and such a part, and 79 dances hold them from two teachers. This
trial asks two readers of different models, who hear the film, one question about forty-five seconds from that second: is a count spoken while
music plays; its words; how many counts make the phrase; how long a count is against the pulse of the music; how many beats a bar has; which spoken
word falls on the bar's strong beat; how fast the music runs.

It is a trial, not a stage of the night (pipeline/run.py, BY_HAND; the list, X15.9: a thing is tried before it is built into the night). What two
readers say the same is written down for a session to read by name against what is known of each dance. Nothing here reaches a dance's file or a
learner, and no rule of teaching is made from it. The gate below was written before the first trial was read.

The readers are not told the dance or the film's title: they are to say what they hear, not what they know of a dance by its name. They may still
know the dance when they see it; reading a trial by name is what tells the two apart (a reader that gives the textbook answer for a film in which
nobody counts has not listened).
"""
import glob
import os
import re
import time
from collections import OrderedDict, defaultdict

from .common import LLM, Report, jload, jsave, log, now_iso, today

VIDEOS = os.path.join("pedagogy", "videos")
TRIAL_FILE = os.path.join("pipeline_state", "beat_trial.json")
WINDOW = 45                 # seconds heard, from the second the first study named
LESSONS = 8                 # lessons one trial asks about, each of two readers
A_DANCE = 2                 # lessons of one dance at most, of different teachers: two teachers are what holds a count for a dance
MINUTES = 15
SILENT = 3                  # lessons in a row for which a reader gives nothing: the trial stops and says who
SPEED_WITHIN = 0.10         # two readers' speeds of the music are the same when they differ by no more than this part of the greater
KEPT = 20                   # trials kept in the file
BY_HAND = "a session, by hand"
# 1 January 2027 (the gap G1): the hearing takes a turn of the night's round. Every lesson two readers have heard is kept, with what they heard,
# and is not asked again; the inner film (pipeline/inner.py) ties a dance's count to its music on what is kept.
BY_THE_NIGHT = "the night's round"
HEARD_FILE = os.path.join("pipeline_state", "beat_heard.json")
A_TURN = 30                 # lessons one turn of the round asks about, each of two readers: sixty answers of the day's thousand. Run 195 (31 December): sixteen answers in 48 seconds
DAYS = 3                    # days on which two readers did not both read a lesson: it is set aside, by name, for a session to look at
PARTS = ("music_practice", "follow_along", "full_demo")     # the parts of a lesson in which music is likely to play, in the order they are asked about
HABIT = 3                   # times a reader gives the very same count where the other hears none, before that count is its habit and not a hearing (2 January 2027)
PARTS_A_LESSON = 3          # parts of one lesson heard before it is said that nobody counts over the music in it: 45 seconds of a film are not the film
LENGTHS = ("one beat", "two beats", "half a beat", "uneven", "cannot tell")
GATE = ("A lesson's count is heard on the music when two readers of different models both hear a count spoken over music and give the same number "
        "of counts in a phrase, the same length of a count against the pulse and the same first word. What they say of the beats in a bar and of the "
        "speed is kept beside it and ties nothing: the bar is taken from the dance's written sources and the speed from the music itself. It is held "
        "for a dance when two lessons of different teachers are heard so and say the same. A trial passes when that holds for nine lessons of ten in "
        "which both readers hear a count over music; and before the night takes the question, a session reads a trial by name against what is known of each dance.")
# 31 December 2026, the first trial on the real service, read by name (run 195: 8 lessons of 4 dances). The gate as first written asked the two
# readers for the same beats in a bar, and tied a lesson of the Viennese waltz in which both gave six beats in a bar: the dance has three. Each
# reader took the phrase the teacher counts for the bar. And each gave two different films of the bachata one speed (108 and 108; 134 and 136):
# a speed said, not heard. What the two did witness, and what agreed with what is known of both dances, was the phrase, the pulse and the first word.
READERS_DO_NOT_WITNESS = ("beats_in_a_bar", "beats_a_minute")

BEAT_SYSTEM = """You hear and see a part of a dance lesson. Answer ONLY from what you hear and see in this part. Do not answer from what you know of any dance.
Return one JSON object and nothing else:
{"music_plays": true or false,
 "a_count_is_spoken_over_the_music": true or false,
 "words_of_the_count": ["..."],
 "counts_in_a_phrase": integer or null,
 "a_count_lasts": "one beat" or "two beats" or "half a beat" or "uneven" or "cannot tell",
 "uneven_pattern": "..." or null,
 "beats_in_a_bar": integer or null,
 "word_on_the_strong_beat": "..." or null,
 "beats_a_minute": integer or null,
 "heard_at": "m:ss" or null,
 "sure": "yes" or "partly" or "no"}
music_plays: music is audible in this part.
a_count_is_spoken_over_the_music: a voice counts the steps aloud WHILE the music plays (numbers, or words such as quick and slow).
words_of_the_count: the counting words exactly as spoken, in order, for one full phrase of the step, at most 16 words.
counts_in_a_phrase: how many counts are spoken before the count begins again.
a_count_lasts: how long one spoken count is against the steady pulse of the music you hear.
uneven_pattern: when the counts are not all the same length, their lengths in beats, for example "slow slow quick quick: 2 2 1 1".
beats_in_a_bar: the bar of the music as you hear it (2, 3, 4, 6, 7, 9 ...).
word_on_the_strong_beat: the spoken counting word that falls on the first, strongest beat of the bar.
beats_a_minute: the pulse of the music, counted from what you hear.
heard_at: the place in the film where the count over the music is clearest.
If no music plays, or nobody counts while it plays, say so with the two true/false answers and give null for the rest. Never guess."""

NUMBERS = {}
for _n, _words in enumerate(("one uno um un eins ein une uma", "two dos dois deux zwei due duas", "three tres três trois drei tre", "four cuatro quatro quatre vier quattro",
                             "five cinco cinq fünf funf cinque", "six seis sechs sei", "seven siete sete sept sieben sette", "eight ocho oito huit acht otto",
                             "nine nueve nove neuf neun", "ten diez dez dix zehn dieci", "eleven once onze elf undici", "twelve doce doze douze zwölf zwolf dodici"), 1):
    for _w in _words.split():
        NUMBERS[_w] = _n
ANDS = {"and", "&", "y", "e", "et", "und", "a", "+"}


def seconds_of(stamp):
    """"5:06" -> 306, "1:02:03" -> 3723; None when it is no time."""
    parts = str(stamp or "").strip().split(":")
    if not 1 < len(parts) <= 3 or not all(p.isdigit() for p in parts):
        return None
    out = 0
    for p in parts:
        out = out * 60 + int(p)
    return out


def word(said):
    """A counting word as two readers can be compared by: a number in any of the languages listed becomes that number, 'and' in them becomes 'and'."""
    w = re.sub(r"[^\w&+]", "", str(said or "").strip().lower())
    if w.isdigit():
        return str(int(w))
    if w in NUMBERS:
        return str(NUMBERS[w])
    return "and" if w in ANDS else w


def counted(scheme):
    return bool(str(scheme or "").strip()) and str(scheme).strip().lower() not in ("none", "null", "no counting", "n/a", "no count", "unknown")


def candidates(root=".", wide=False):
    """Lessons the library holds as teaching their dance, in which the first study heard a count and named a second at which the teacher practises
    with music. wide (the night): where the first study names no such part, the part danced along with the teacher, or else the whole dance shown;
    the readers say whether music plays there and whether anybody counts over it."""
    rows = []
    for f in sorted(glob.glob(os.path.join(root, VIDEOS, "*.json"))):
        r = jload(f, {}) or {}
        e = r.get("extraction") or {}
        if r.get("status") != "ok" or not r.get("slug") or not r.get("youtube_id") or not counted(e.get("counting_scheme")):
            continue
        found = []
        for part in PARTS if wide else PARTS[:1]:
            for seg in e.get("lesson_structure") or []:
                at = seconds_of(seg.get("t")) if isinstance(seg, dict) and seg.get("segment") == part else None
                if at is not None and at not in [x[1] for x in found]:
                    found.append((part, at))
        if found:
            rows.append(dict({"slug": r["slug"], "youtube_id": r["youtube_id"], "teacher": r.get("channel") or "", "start_s": found[0][1],
                              "the_first_study_heard": str(e.get("counting_scheme"))[:80]}, **({"part": found[0][0], "parts": found[:PARTS_A_LESSON]} if wide else {})))
    return rows


def heard_so_far(root="."):
    """(lessons, not_read): every lesson two readers have heard, by its film, and the lessons two readers did not both read, with the days it was
    tried. The trials a session ran by hand are read in under the store's own entries: a lesson is heard once, whoever asked."""
    doc = jload(os.path.join(root, HEARD_FILE), {}) or {}
    lessons = {}
    for trial in (jload(os.path.join(root, TRIAL_FILE), {}) or {}).get("trials") or []:
        for w in (trial.get("windows") or []) if isinstance(trial, dict) else []:
            if isinstance(w, dict) and w.get("youtube_id") and len(w.get("readings") or {}) == 2:
                keep(lessons, w, trial.get("on"))
    lessons.update({k: v for k, v in (doc.get("lessons") or {}).items() if isinstance(v, dict)})
    return lessons, {k: v for k, v in (doc.get("not_read") or {}).items() if isinstance(v, dict) and k not in lessons}


def kept(w, day):
    """One lesson as the store keeps it: what two readers heard the same, and nothing they do not witness (READERS_DO_NOT_WITNESS)."""
    a = w.get("agree") or {}
    first = next(iter(w["readings"].values()))
    both, tied = bool(a.get("both_hear_a_count_over_music")), bool(a.get("tied"))
    return OrderedDict([("slug", w.get("slug")), ("teacher", w.get("teacher")), ("from_second", w.get("start_s")), ("part", w.get("part") or PARTS[0]), ("on", day),
                        ("readers", sorted(w["readings"])), ("hears", "both" if both else "one" if a.get("one_hears_it_and_the_other_does_not") else "neither"), ("tied", tied),
                        ("counts_in_a_phrase", first.get("counts_in_a_phrase") if tied else None), ("a_count_lasts", first.get("a_count_lasts") if tied else None),
                        ("word_on_the_strong_beat", first.get("word_on_the_strong_beat") if tied else None)])


def keep(store, w, day):
    """One part heard by both readers into the lesson's record: a part heard tied is the lesson's word and stays it; every part heard is listed."""
    one, was = kept(w, day), store.get(w["youtube_id"]) or {}
    parts = [p for p in (was.get("parts") or ([{"from_second": was.get("from_second"), "part": was.get("part"), "hears": was.get("hears"), "tied": bool(was.get("tied")), "on": was.get("on")}] if was else []))
             if p.get("from_second") != one["from_second"]]
    parts.append(OrderedDict([("from_second", one["from_second"]), ("part", one["part"]), ("hears", one["hears"]), ("tied", one["tied"]), ("on", day)]))
    if was.get("tied") and not one["tied"]:
        one = OrderedDict(was)
    one["parts"] = parts
    store[w["youtube_id"]] = one


def wanted_first(root, lessons):
    """Where a hearing closes something, from the inner films the night wrote: 0 for a dance whose count two teachers hold and is set on the bars of
    the metre its sources name, and that waits only for the pulse to be heard (the gap G1 is closed by these); 1 for a dance set on its bars on one
    teacher's count. The rest are heard after them, and kept for the day their bar is known. A dance a lesson was already heard tied for waits no more."""
    done = {v.get("slug") for v in lessons.values() if v.get("tied")}
    rank = {}
    for path in glob.glob(os.path.join(root, "public", "catalog", "inner", "*.json")):
        doc = jload(path, None)
        if not isinstance(doc, dict) or not doc.get("slug") or doc["slug"] in done:
            continue
        bar = ((doc.get("the_clock") or {}).get("the_count_on_the_bars")) or {}
        if bar.get("tied") and not bar.get("held"):
            rank[doc["slug"]] = 0 if (doc.get("the_count") or {}).get("held") else 1
    return rank


def pick(rows, lessons=LESSONS, only=None, rank=None, tried=None):
    """The lessons of a trial: dances that two teachers count over music first (two teachers are what holds a count for a dance), two lessons of a
    dance at most and of different teachers; `only` keeps to the dances named, in the order named.
    In the night (`rank` given, and `rows` without the lessons already heard or set aside): the dances a hearing closes come first, a lesson never
    tried before one that two readers did not both read, and the part the first study called practice with music before the others."""
    by = defaultdict(list)
    for r in rows:
        by[r["slug"]].append(r)
    names = [s for s in (only or []) if s in by] if only else sorted(by, key=lambda s: ((rank or {}).get(s, 2), -min(A_DANCE, len({r["teacher"] for r in by[s]})), s))
    out = []
    for slug in names:
        seen = set()
        for r in sorted(by[slug], key=lambda r: (len((tried or {}).get(r["youtube_id"]) or ()), r.get("parts_heard") or 0, PARTS.index(r.get("part") or PARTS[0]), r["youtube_id"])):
            if r["teacher"] in seen or len(seen) >= A_DANCE:
                continue
            seen.add(r["teacher"])
            out.append(r)
            if len(out) >= lessons:
                return out
    return out


def tidy(jd):
    """A reader's answer as it is kept: each field of the kind asked for, or None. An answer that is no record is no reading."""
    if not isinstance(jd, dict):
        return None
    num = lambda v, lo, hi: int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi else None
    words = [str(w)[:20] for w in jd.get("words_of_the_count") or [] if isinstance(w, (str, int)) and str(w).strip()][:16] if isinstance(jd.get("words_of_the_count"), list) else []
    return OrderedDict([("music_plays", jd.get("music_plays") is True), ("a_count_is_spoken_over_the_music", jd.get("a_count_is_spoken_over_the_music") is True),
                        ("words_of_the_count", words), ("counts_in_a_phrase", num(jd.get("counts_in_a_phrase"), 1, 64)),
                        ("a_count_lasts", jd.get("a_count_lasts") if jd.get("a_count_lasts") in LENGTHS else None),
                        ("uneven_pattern", str(jd["uneven_pattern"])[:60] if isinstance(jd.get("uneven_pattern"), str) and jd["uneven_pattern"].strip() else None),
                        ("beats_in_a_bar", num(jd.get("beats_in_a_bar"), 1, 16)),
                        ("word_on_the_strong_beat", str(jd["word_on_the_strong_beat"])[:20] if isinstance(jd.get("word_on_the_strong_beat"), (str, int)) and str(jd["word_on_the_strong_beat"]).strip() else None),
                        ("beats_a_minute", num(jd.get("beats_a_minute"), 30, 320)),
                        ("heard_at", str(jd["heard_at"])[:8] if isinstance(jd.get("heard_at"), str) and seconds_of(jd["heard_at"]) is not None else None),
                        ("sure", jd.get("sure") if jd.get("sure") in ("yes", "partly", "no") else None)])


def hears(r):
    return bool(r and r["music_plays"] and r["a_count_is_spoken_over_the_music"])


def agree(a, b):
    """What two readings of one part say the same. None where one of them did not say."""
    both = hears(a) and hears(b)
    same = lambda k, no=(): None if not both or a[k] is None or b[k] is None or a[k] in no or b[k] in no else a[k] == b[k]
    out = OrderedDict([("both_hear_a_count_over_music", both), ("one_hears_it_and_the_other_does_not", hears(a) != hears(b)),
                       ("same_counts_in_a_phrase", same("counts_in_a_phrase")), ("same_length_of_a_count", same("a_count_lasts", ("cannot tell",))),
                       ("same_beats_in_a_bar", same("beats_in_a_bar")), ("same_word_on_the_strong_beat", None), ("speeds_within_a_tenth", None), ("one_speed_is_twice_the_other", None)])
    if both and a["word_on_the_strong_beat"] and b["word_on_the_strong_beat"]:
        out["same_word_on_the_strong_beat"] = word(a["word_on_the_strong_beat"]) == word(b["word_on_the_strong_beat"])
    if both and a["beats_a_minute"] and b["beats_a_minute"]:
        lo, hi = sorted((a["beats_a_minute"], b["beats_a_minute"]))
        out["speeds_within_a_tenth"] = (hi - lo) <= SPEED_WITHIN * hi
        out["one_speed_is_twice_the_other"] = abs(hi - 2 * lo) <= SPEED_WITHIN * hi
    out["tied"] = bool(both and out["same_counts_in_a_phrase"] and out["same_length_of_a_count"] and out["same_word_on_the_strong_beat"] is not False)       # not the bar: READERS_DO_NOT_WITNESS
    return out


# 2 January 2027, read by name in the first run by the night's rules (atlas_daily 198) and the trial before it: where one reader heard no count,
# the other claimed one in 8 lessons of 11, and in 5 of them with the very same answer: "one two three four five six seven eight", eight counts,
# one to a beat, some 116 a minute whatever the film. That answer is also the commonest true one, so when the first reader hears a plain count of
# eight the second's agreement adds nothing: the tie would stand on one reader. A reader's habit is learned from what it says where the other hears
# nothing, and an answer that is its habit does not tie a lesson. The six ties held until that day were read by name: in each, both readers gave
# words that are no habit ("un dos tres marca", "quick quick slow", "five six seven and one").
def habit_key(r):
    """A count as a habit is known by: its first eight words as numbers, the counts in a phrase, and the length of a count."""
    return "%s|%s|%s" % (" ".join(word(x) or str(x).lower() for x in (r.get("words_of_the_count") or [])[:8]), r.get("counts_in_a_phrase"), r.get("a_count_lasts"))


def habits_of(windows, known=None):
    """{reader: {count: times}}: what each reader says where the other hears no count, added to what is known."""
    out = {m: dict(v) for m, v in (known or {}).items() if isinstance(v, dict)}
    for w in windows:
        rs = list((w.get("readings") or {}).items())
        if len(rs) != 2:
            continue
        for (m, mine), (_, other) in (rs, rs[::-1]):
            if hears(mine) and not hears(other):
                out.setdefault(m, {})[habit_key(mine)] = out.get(m, {}).get(habit_key(mine), 0) + 1
    return out


def habits_so_far(root="."):
    """The habits kept with the lessons heard; before any were kept, those of the trials already run."""
    kept_ = (jload(os.path.join(root, HEARD_FILE), {}) or {}).get("habits")
    if isinstance(kept_, dict):
        return kept_
    return habits_of([w for t in (jload(os.path.join(root, TRIAL_FILE), {}) or {}).get("trials") or [] if isinstance(t, dict) for w in t.get("windows") or [] if isinstance(w, dict)])


def said(r):
    """One reading in a line, for the record that a session reads by name."""
    if r is None:
        return "gave nothing"
    if not r["music_plays"]:
        return "hears no music"
    if not r["a_count_is_spoken_over_the_music"]:
        return "hears music and no count over it"
    return "%s counts (%s), a count lasts %s%s, %s in a bar, '%s' on the strong beat, %s a minute, sure: %s" % (
        r["counts_in_a_phrase"] if r["counts_in_a_phrase"] is not None else "?", " ".join(r["words_of_the_count"][:12]) or "no words given", r["a_count_lasts"] or "?",
        " (%s)" % r["uneven_pattern"] if r["uneven_pattern"] else "", r["beats_in_a_bar"] if r["beats_in_a_bar"] is not None else "?", r["word_on_the_strong_beat"] or "?",
        r["beats_a_minute"] if r["beats_a_minute"] is not None else "?", r["sure"] or "?")


def ask(llm, model, row):
    """One part of one lesson asked of the one model named. The reader is told the seconds and nothing of the dance."""
    start = int(row["start_s"])
    user = "THE PART OF THE LESSON: from %d:%02d to %d:%02d of the film." % (start // 60, start % 60, (start + WINDOW) // 60, (start + WINDOW) % 60)
    jd = llm.json(BEAT_SYSTEM, user, strong=False, temperature=0.0, max_tokens=900, video_url="https://www.youtube.com/watch?v=%s" % row["youtube_id"],
                  video_seconds=WINDOW, video_start=start, avoid={m for m in llm.gemini_models(False) if m != model})
    return tidy(jd) if llm.last_model == model else None


def held_for_dances(windows):
    """Dances of the trial for which two lessons of different teachers are tied and say the same: counts in a phrase and the length of a count (not the bar)."""
    by = defaultdict(list)
    for w in windows:
        if (w.get("agree") or {}).get("tied"):
            a = list(w["readings"].values())[0]
            by[w["slug"]].append((w["teacher"], (a["counts_in_a_phrase"], a["a_count_lasts"])))
    return sorted(s for s, rows in by.items() if len({t for t, _ in rows}) >= 2 and len({what for _, what in rows}) == 1)


def waiting(root="."):
    """(lessons still to hear, lessons set aside, every lesson the night may hear, the store): read by the stage itself and by the inner film."""
    store, not_read = heard_so_far(root)
    every = candidates(root, wide=True)
    aside = {v for v, t in not_read.items() if len(t.get("days") or ()) >= DAYS}
    left = []
    for r in every:
        st = store.get(r["youtube_id"])
        if r["youtube_id"] in aside or (st or {}).get("tied"):
            continue
        if st is None:
            left.append(r)
            continue
        done = {x.get("from_second") for x in st.get("parts") or [st]}            # a lesson heard with no count over the music: its next part, up to PARTS_A_LESSON
        more = [(part, at) for part, at in r.get("parts") or [] if at not in done]
        if more and len(done) < PARTS_A_LESSON:
            left.append(dict(r, part=more[0][0], start_s=more[0][1], parts_heard=len(done)))
    return left, aside, every, store, not_read


def run(root=".", llm=None, lessons=None, only=None, asked_by=BY_HAND, minutes=None):
    rep, day, began = Report("beat"), today(), time.time()
    night = asked_by == BY_THE_NIGHT
    if night:
        left, aside, every, store, not_read = waiting(root)
        today_s = {v for v, t in not_read.items() if day in (t.get("days") or ())}          # tried today already: asked again another day, not another turn
        rows = pick([r for r in left if r["youtube_id"] not in today_s], int(lessons or A_TURN), only, rank=wanted_first(root, store), tried={v: t.get("days") for v, t in not_read.items()})
        rep.inc("lessons_the_night_may_hear", len(every))
    else:
        store, not_read = heard_so_far(root)
        every = candidates(root)
        rows = pick(every, int(lessons or LESSONS), only)
    rep.inc("lessons_with_a_count_and_a_part_with_music", len(candidates(root)))
    rep.inc("lessons_of_this_trial", len(rows))
    if night and not rows:
        rep.inc("lessons_heard_so_far", len(store))
        rep.inc("lessons_waiting_to_be_heard", len(left))
        rep.inc("lessons_set_aside_after_%d_days" % DAYS, len(aside))
        rep.note("the %d lessons that wait were tried today and two readers did not both read them: they are asked again another day" % len(left) if left
                 else "every lesson the night may hear has been heard by two readers or set aside: nothing was asked")
        return rep.finish()
    llm = llm or LLM()
    if not getattr(llm, "gemini_key", None) or getattr(llm, "dry", False):
        rep.note("no reader that hears a film can be asked: nothing was read")
        return rep.finish()
    readers = [m for m in llm.gemini_models(False) if "lite" in m][:2]
    if len(readers) < 2:
        rep.note("fewer than two readers of different models: a trial of one reader says nothing, and none was run")
        llm.record(rep)
        return rep.finish()
    windows, silent, stopped = [], {m: 0 for m in readers}, None
    for row in rows:
        if time.time() - began > (minutes or MINUTES) * 60:
            stopped = "the trial's %d minutes were used" % (minutes or MINUTES)
            break
        w = OrderedDict(row, seconds=WINDOW, readings=OrderedDict())
        for m in readers:
            try:
                got = ask(llm, m, row)
            except Exception as e:                           # noqa: BLE001 (a reader's fault is a reading that was not given)
                got = None
                log("BEAT %s %s: %s: %s" % (row["slug"], m, type(e).__name__, str(e)[:120]))
            rep.inc("questions")
            silent[m] = 0 if got else silent[m] + 1
            if got:
                w["readings"][m] = got
        if len(w["readings"]) == 2:
            w["agree"] = agree(*w["readings"].values())
        windows.append(w)
        quiet = [m for m in readers if silent[m] >= SILENT]
        if quiet:
            stopped = "%s gave nothing for %d lessons in a row" % (" and ".join(quiet), SILENT)
            break
    habits = habits_of(windows, habits_so_far(root))
    for w in windows:                                        # an answer that is a reader's habit does not tie a lesson: the tie would stand on the other reader alone
        by = [m for m, r in w["readings"].items() if hears(r) and habits.get(m, {}).get(habit_key(r), 0) >= HABIT] if len(w["readings"]) == 2 else []
        if by and w["agree"]["tied"]:
            w["agree"]["tied"] = False
            w["agree"]["tied_by_a_habit_of"] = by
    both = [w for w in windows if len(w["readings"]) == 2]
    heard = [w for w in both if w["agree"]["both_hear_a_count_over_music"]]
    count = lambda k: sum(1 for w in heard if w["agree"].get(k))
    held = held_for_dances(windows)
    summary = OrderedDict([("lessons_asked", len(windows)), ("read_by_both", len(both)), ("both_hear_a_count_over_music", len(heard)),
                           ("one_hears_it_and_the_other_does_not", sum(1 for w in both if w["agree"]["one_hears_it_and_the_other_does_not"])),
                           ("same_counts_in_a_phrase", count("same_counts_in_a_phrase")), ("same_length_of_a_count", count("same_length_of_a_count")),
                           ("same_beats_in_a_bar", count("same_beats_in_a_bar")), ("same_word_on_the_strong_beat", count("same_word_on_the_strong_beat")),
                           ("speeds_within_a_tenth", count("speeds_within_a_tenth")), ("tied", count("tied")), ("tied_by_one_reader_and_a_habit", count("tied_by_a_habit_of")),
                           ("dances_held_by_two_teachers", len(held)), ("the_gate_is_passed", bool(len(heard) >= 10 and count("tied") * 10 >= len(heard) * 9))])
    for k, v in summary.items():
        if not isinstance(v, bool):
            rep.inc(k, v)
    trial = OrderedDict([("on", day), ("at", now_iso()), ("asked_by", asked_by), ("the_readers_are", readers), ("seconds_heard", WINDOW), ("stopped", stopped),
                         ("said", summary), ("dances_held_by_two_teachers", held), ("windows", windows)])
    path = os.path.join(root, TRIAL_FILE)
    doc = jload(path, {}) or {}
    doc = OrderedDict([("contract", "da_beat_trial_v1"),
                       ("what_this_is", "Trials of the count on the beat (pipeline/beat.py): two readers of different models hear the part of a lesson in which the teacher "
                                        "practises with music and say how the count sits on it. A trial is read by name by a session; nothing here reaches a dance's file or a learner."),
                       ("the_gate", GATE), ("trials", ([t for t in doc.get("trials") or [] if isinstance(t, dict)] + [trial])[-KEPT:])])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    jsave(path, doc)
    # Every lesson read by both is kept, whoever asked. One that two readers did not both read is kept by the days it was tried: after DAYS days it
    # is set aside by name, so that a film that is gone, or that one reader never reads, does not stand at the head of the queue for ever. A turn
    # that stopped because a reader went silent marks nothing: that is the reader's night, not the lesson's.
    for w in both:
        keep(store, w, day)
        not_read.pop(w["youtube_id"], None)
    quiet_turn = bool(stopped and "gave nothing" in stopped)
    for w in windows:
        if len(w["readings"]) < 2 and not quiet_turn:
            t = not_read.setdefault(w["youtube_id"], OrderedDict([("slug", w["slug"]), ("days", [])]))
            t["days"] = sorted(set(list(t.get("days") or []) + [day]))
            t["last"] = "; ".join("%s: %s" % (m.replace("gemini-", ""), "read it" if m in w["readings"] else "gave nothing") for m in readers)
    if windows:
        jsave(os.path.join(root, HEARD_FILE), OrderedDict([
            ("contract", "da_beat_heard_v1"),
            ("what_this_is", "Lessons in which two readers of different models heard a part where music is likely to play (pipeline/beat.py), each with what both "
                             "heard the same: the counts in a phrase, the length of a count against the pulse and the first word. The beats in a bar and the speed are "
                             "not kept: the readers do not witness them. The inner film (pipeline/inner.py) ties a dance's count to its music on these and on the metre "
                             "its written sources name. not_read: lessons two readers did not both read, by the days they were tried; after %d days one is set aside." % DAYS),
            ("updated", now_iso()), ("lessons", OrderedDict(sorted(store.items()))), ("not_read", OrderedDict(sorted(not_read.items()))),
            ("habits", OrderedDict((m, OrderedDict(sorted(v.items(), key=lambda kv: (-kv[1], kv[0])))) for m, v in sorted(habits.items())))]))
    for m, v in sorted(habits.items()):
        for k, n in sorted(v.items(), key=lambda kv: -kv[1]):
            if n >= HABIT:
                rep.note("a habit of %s: it gave '%s' %d times where the other reader heard no count; such an answer does not tie a lesson" % (m.replace("gemini-", ""), k, n))
    rep.inc("tonight_lessons_heard_by_both", len(both))
    rep.inc("tonight_lessons_tied", count("tied"))
    rep.inc("lessons_heard_so_far", len(store))
    rep.inc("lessons_heard_and_tied_so_far", sum(1 for v in store.values() if v.get("tied")))
    if night:
        left, aside = waiting(root)[:2]
        rep.inc("lessons_waiting_to_be_heard", len(left))
        rep.inc("lessons_set_aside_after_%d_days" % DAYS, len(aside))
    rep.note("the trial of the count on the beat (%s; asked by %s): %d lessons asked, %d read by both; in %d both hear a count over music (in %d one does and the other does not); "
             "of those, the same counts in a phrase %d, the same length of a count %d, the same beats in a bar %d, the same word on the strong beat %d, speeds within a tenth %d; "
             "tied %d; dances two teachers hold the same: %d; the gate is %s%s"
             % (", ".join(readers), asked_by, len(windows), len(both), len(heard), summary["one_hears_it_and_the_other_does_not"], summary["same_counts_in_a_phrase"],
                summary["same_length_of_a_count"], summary["same_beats_in_a_bar"], summary["same_word_on_the_strong_beat"], summary["speeds_within_a_tenth"], summary["tied"],
                len(held), "passed" if summary["the_gate_is_passed"] else "not passed", "; stopped: " + stopped if stopped else ""))
    for w in windows:                                        # every lesson by name, in the record itself: a session reads the trial without opening its file
        rep.note("%s (%s, film %s from %d:%02d%s; the first study heard: %s): %s%s" % (
            w["slug"], w["teacher"][:30], w["youtube_id"], w["start_s"] // 60, w["start_s"] % 60, ", the part " + w["part"] if w.get("part") else "", w["the_first_study_heard"],
            " | ".join("%s: %s" % (m.replace("gemini-", ""), said(w["readings"].get(m))) for m in readers),
            " | tied" if (w.get("agree") or {}).get("tied") else ""))
    llm.record(rep)
    return rep.finish()
