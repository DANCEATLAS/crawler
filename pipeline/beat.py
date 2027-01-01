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


def candidates(root="."):
    """Lessons the library holds as teaching their dance, in which the first study heard a count and named a second at which the teacher practises
    with music."""
    rows = []
    for f in sorted(glob.glob(os.path.join(root, VIDEOS, "*.json"))):
        r = jload(f, {}) or {}
        e = r.get("extraction") or {}
        if r.get("status") != "ok" or not r.get("slug") or not r.get("youtube_id") or not counted(e.get("counting_scheme")):
            continue
        starts = [seconds_of(s.get("t")) for s in e.get("lesson_structure") or [] if isinstance(s, dict) and s.get("segment") == "music_practice"]
        starts = [s for s in starts if s is not None]
        if starts:
            rows.append({"slug": r["slug"], "youtube_id": r["youtube_id"], "teacher": r.get("channel") or "", "start_s": starts[0],
                         "the_first_study_heard": str(e.get("counting_scheme"))[:80]})
    return rows


def pick(rows, lessons=LESSONS, only=None):
    """The lessons of a trial: dances that two teachers count over music first (two teachers are what holds a count for a dance), two lessons of a
    dance at most and of different teachers; `only` keeps to the dances named, in the order named."""
    by = defaultdict(list)
    for r in rows:
        by[r["slug"]].append(r)
    names = [s for s in (only or []) if s in by] if only else sorted(by, key=lambda s: (-min(A_DANCE, len({r["teacher"] for r in by[s]})), s))
    out = []
    for slug in names:
        seen = set()
        for r in sorted(by[slug], key=lambda r: r["youtube_id"]):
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


def run(root=".", llm=None, lessons=None, only=None, asked_by=BY_HAND):
    rep, day, began = Report("beat"), today(), time.time()
    rows = pick(candidates(root), int(lessons or LESSONS), only)
    rep.inc("lessons_with_a_count_and_a_part_with_music", len(candidates(root)))
    rep.inc("lessons_of_this_trial", len(rows))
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
        if time.time() - began > MINUTES * 60:
            stopped = "the trial's %d minutes were used" % MINUTES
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
    both = [w for w in windows if len(w["readings"]) == 2]
    heard = [w for w in both if w["agree"]["both_hear_a_count_over_music"]]
    count = lambda k: sum(1 for w in heard if w["agree"][k])
    held = held_for_dances(windows)
    summary = OrderedDict([("lessons_asked", len(windows)), ("read_by_both", len(both)), ("both_hear_a_count_over_music", len(heard)),
                           ("one_hears_it_and_the_other_does_not", sum(1 for w in both if w["agree"]["one_hears_it_and_the_other_does_not"])),
                           ("same_counts_in_a_phrase", count("same_counts_in_a_phrase")), ("same_length_of_a_count", count("same_length_of_a_count")),
                           ("same_beats_in_a_bar", count("same_beats_in_a_bar")), ("same_word_on_the_strong_beat", count("same_word_on_the_strong_beat")),
                           ("speeds_within_a_tenth", count("speeds_within_a_tenth")), ("tied", count("tied")),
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
    rep.note("the trial of the count on the beat (%s; asked by %s): %d lessons asked, %d read by both; in %d both hear a count over music (in %d one does and the other does not); "
             "of those, the same counts in a phrase %d, the same length of a count %d, the same beats in a bar %d, the same word on the strong beat %d, speeds within a tenth %d; "
             "tied %d; dances two teachers hold the same: %d; the gate is %s%s"
             % (", ".join(readers), asked_by, len(windows), len(both), len(heard), summary["one_hears_it_and_the_other_does_not"], summary["same_counts_in_a_phrase"],
                summary["same_length_of_a_count"], summary["same_beats_in_a_bar"], summary["same_word_on_the_strong_beat"], summary["speeds_within_a_tenth"], summary["tied"],
                len(held), "passed" if summary["the_gate_is_passed"] else "not passed", "; stopped: " + stopped if stopped else ""))
    for w in windows:                                        # every lesson by name, in the record itself: a session reads the trial without opening its file
        rep.note("%s (%s, film %s from %d:%02d; the first study heard: %s): %s%s" % (
            w["slug"], w["teacher"][:30], w["youtube_id"], w["start_s"] // 60, w["start_s"] % 60, w["the_first_study_heard"],
            " | ".join("%s: %s" % (m.replace("gemini-", ""), said(w["readings"].get(m))) for m in readers),
            " | tied" if (w.get("agree") or {}).get("tied") else ""))
    llm.record(rep)
    return rep.finish()
