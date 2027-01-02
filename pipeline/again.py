"""The night goes back to what waits (31 December 2026).

The owner, that morning: "update all parameters of machine … to work better, faster, deeper"; and then: what matters is what the machine finished would
look like, that it is done completely, and that the machine works. Read that day from the night of 30 December, stage by stage:

  the night took 133 of its 310 minutes and its models gave 283 answers, 262 of them from the two cheap models, whose free day is 500 each;
  1,101 films of lessons waited, found on the teachers' shelves, and the watcher's budget was 100: it watched 100;
  3,813 pairs of sources waited to be set side by side and 18 were read: twice a sitting found the second reader busy and stopped for the night;
  269 dances waited for the catalogue of recordings and one was asked: the catalogue said "busy" three times;
  the trial of the whole body found one reader at the night's seventh minute and was not read.

Every budget and every rule of stopping had been set by a session, for a day scarcer than this one, and a stage that is cut short does not come back.
A machine left alone for months works at the numbers a session last typed. So when the night's own stages are done it goes back to what waits, by
turns, in a written order of importance, until its clock ends, or nothing waits, or nobody answers, or the day's free questions are down to what
is left aside. No budget is typed for it: a stage with nothing waiting takes no turn, and its time goes to the next. A stage whose turn gave nothing
rests some minutes and is asked again, since a busy hour passes; after three such turns in a row it is left for the night.

A turn is the stage's own function, with the stage's own rules. Its record is folded into this round's one record ("again") and is not written beside
the stage's record of the night, so whatever reads "the newest record of a stage" still reads the night's own (the daily reading, the health stage,
the list). What a turn makes (a lesson watched, a pair read) is in the files that night; the files made from them (the door, the inner film) take it
the next night.

It asks nothing new of anybody: the same free lanes, the same services, the same questions.
"""
import os, re, time, datetime
from .common import Report, load_state, jload, log, today

UNTIL_MINUTE = 270          # of the night: no turn begins after it. The step may take 310; the stages after the round took five minutes on 30 December, and a turn may run over.
                            # 265 until 1 January 2027; the stages after the round took two minutes on the first night that ran it
OWN_MINUTES = 200           # the round's own most, for a night that comes early to it. 170 until 1 January 2027: on the first night (31 December) the night came to its round
                            # at minute 85 and this clock ended the round at minute 252 with four stages still taking turns and 58 minutes of the night unused.
                            # What the night still leaves of the day's answers (some 430 of 1,000 that night) is spent by a round at dawn, started by the watchdog
                            # (.github/workflows/watchdog.yml) between midnight and 06:00 UTC, before the readers' day begins again at 08:00
AT_DAWN_MINUTES = 75        # that round's length: the number the watchdog gives as its word
BY_HAND_MINUTES = 20          # a run by hand has no night before it: this long, or the number given as its word
DAY_BEGINS_UTC = 8            # the provider's free day begins again at midnight on its own coast
A_CHEAP_MODEL_ANSWERS = 500   # a day, each (measured 24 and 30 November and 21 December 2026; the forecast F5.7 watches it)
LEFT_FOR_THE_DAY = 100        # of each cheap model's day the round leaves this: a session's own runs before the day begins again, and what nobody foresaw
WATCH_A_TURN, WATCH_MINUTES = 40, 22
# The question of counted steps has a turn of its own. In the watcher's stage it comes after the films and shares their clock and their count of
# misses: on 30 December 32 dances waited for it; the first was asked at the provider's busy hour and failed, that was the stage's third miss in a row,
# and the stage stopped with none read. Counted steps are the item most dances on the way to the line lack (674 of 901 that day, and the only item 52
# of them lack).
COUNTS_A_TURN, COUNTS_MINUTES = 12, 12
PAIRS_A_DAY, PAIRS_MINUTES = 90, 8        # batches of five pairs; the night's own two sittings share thirty
WITNESS_A_TURN, WITNESS_MINUTES = 25, 12
MUSIC_A_TURN, MUSIC_MINUTES = 60, 6
BEAT_A_TURN, BEAT_MINUTES = 30, 8       # lessons heard for how the teacher's count sits on the music, each by two readers (pipeline/beat.py; 1 January 2027, the gap G1)
IDLE = 3                    # turns in a row in which a stage did nothing: it is left for the night
REST_MINUTES = 12           # after such a turn the stage rests this long before its next: the provider's busy hour passes, and the round has other work
LEAST = 3                     # minutes: with less than this left no turn is begun
ORDER = ("body", "watch", "counts", "beat", "pairs", "watch", "witness", "music")     # one cycle. The watcher twice: what it watches is what nothing else can make
# what a turn counts is added over the turns; every other number a stage writes states the whole as the turn left it (pairs waiting, dances read so far)
ADDED_BY_ITS_FIRST_WORDS = ("tonight_", "llm_", "video_", "steps_", "stopped_", "rests_", "verdict_", "works_", "false_statement_", "sources_that_did_not_come")
ADDED_BY_NAME = frozenset(("asked", "found", "not_found", "performer_only", "catalogue_did_not_answer", "requests", "dry_run", "questions"))
ANSWERED = re.compile(r"(gemini-[a-z0-9.\-]+) (\d+)")
TROUBLE = re.compile(r"([a-z_]+) (\d+)")


def day_began(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    start = now.replace(hour=DAY_BEGINS_UTC, minute=0, second=0, microsecond=0)
    return start if now >= start else start - datetime.timedelta(days=1)


def answered_in(rec):
    """model -> answers, from a record's own note of who answered."""
    out = {}
    for n in (rec or {}).get("notes") or []:
        if str(n).startswith("answered by:"):
            for m, k in ANSWERED.findall(str(n)):
                out[m] = out.get(m, 0) + int(k)
    return out


def asked_today(runs, now=None):
    """What each model answered since the free day began, by every record of that day: the night's stages, and a session's runs by hand."""
    since = day_began(now).strftime("%Y-%m-%dT%H:%M:%SZ")
    used = {}
    for r in runs or []:
        if isinstance(r, dict) and str(r.get("started") or "") >= since:
            for m, k in answered_in(r).items():
                used[m] = used.get(m, 0) + k
    return used


def readers_with_room(used):
    """How many cheap models still have room under what is left aside. A model that has answered nothing that day is not known here, so with fewer
    than two cheap models on the day's record there is taken to be room for two: a stage that finds nobody to ask stops by itself."""
    cheap = [n for m, n in used.items() if "flash-lite" in m]
    return sum(1 for n in cheap if n < A_CHEAP_MODEL_ANSWERS - LEFT_FOR_THE_DAY) + max(0, 2 - len(cheap))


def _answers(rec):
    c = (rec or {}).get("counters") or {}
    return int(c.get("llm_requests") or 0) - int(c.get("llm_unanswered") or 0)


def _watch(minutes, films=True):
    """The watcher's own stage for one turn: films of lessons, or (films=False) the question of counted steps alone. The stage reads its minutes from the
    environment, so they are set for the call and put back."""
    from . import pedagogy
    was = os.environ.get("PEDAGOGY_MAX_MINUTES")
    os.environ["PEDAGOGY_MAX_MINUTES"] = str(max(1, int(minutes)))
    try:
        return pedagogy.run(budget=WATCH_A_TURN if films else 0, performances=0, steps=0 if films else COUNTS_A_TURN, checks=0)
    finally:
        if was is None:
            os.environ.pop("PEDAGOGY_MAX_MINUTES", None)
        else:
            os.environ["PEDAGOGY_MAX_MINUTES"] = was


def _counts(minutes):
    return _watch(minutes, films=False)


def _pairs(minutes):
    from . import pairs
    return pairs.run(budget=PAIRS_A_DAY, minutes=max(1, int(minutes)))


def _witness(minutes):
    from . import witness
    return witness.run(budget=WITNESS_A_TURN, minutes=max(1, int(minutes)))


def _music(minutes):
    from . import music
    return music.run(budget=MUSIC_A_TURN, minutes=max(1, int(minutes)))


def _beat(minutes):
    from . import beat
    return beat.run(lessons=BEAT_A_TURN, asked_by=beat.BY_THE_NIGHT, minutes=max(1, int(minutes)))


def body_read_tonight(root, day):
    from . import body, deepwatch
    trials = (jload(os.path.join(root, body.BODY_FILE), {}) or {}).get("trials") or []
    return any(t.get("on") == day and t.get("asked_by") == deepwatch.BY_THE_NIGHT and t.get("windows_read_by_two") for t in trials)


# key -> (what it is called, the turn, its minutes, readers it needs with room, did the turn do anything)
STAGES = {
    "watch": ("the watcher of lessons", _watch, WATCH_MINUTES, 1, lambda rec: _answers(rec) > 0),
    "counts": ("the question of counted steps", _counts, COUNTS_MINUTES, 2, lambda rec: _answers(rec) > 0),
    "beat": ("the hearing of the count on the music", _beat, BEAT_MINUTES, 2, lambda rec: int(((rec or {}).get("counters") or {}).get("questions") or 0) > 0),
    "pairs": ("the reader of pairs", _pairs, PAIRS_MINUTES, 2, lambda rec: int(((rec or {}).get("counters") or {}).get("tonight_read") or 0) > 0),
    "witness": ("the second witness", _witness, WITNESS_MINUTES, 2, lambda rec: _answers(rec) > 0),
    "music": ("the catalogue of recordings", _music, MUSIC_MINUTES, 0, lambda rec: int(((rec or {}).get("counters") or {}).get("asked") or 0) > 0),
}


def fold(rep, key, rec, trouble):
    """A turn's record into the round's: what a turn counted is added, what it states of the whole (pairs waiting, dances read so far) is kept as the
    last turn left it."""
    rep.inc("turns_" + key)
    for k, v in ((rec or {}).get("counters") or {}).items():
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            continue
        name = key + "_" + k
        if k in ADDED_BY_NAME or k.startswith(ADDED_BY_ITS_FIRST_WORDS):
            rep.inc(name, v)
        else:
            rep.counters[name] = v
    for n in (rec or {}).get("notes") or []:
        if str(n).startswith("model trouble:"):
            for kind, k in TROUBLE.findall(str(n)[len("model trouble:"):]):
                trouble[kind] = trouble.get(kind, 0) + int(k)
    for e in (rec or {}).get("errors") or []:
        rep.error("%s: %s" % (STAGES[key][0], e))


def run(night_began=None, minutes=None, root="."):
    rep, day, began = Report("again"), today(), time.time()
    own = OWN_MINUTES if night_began else (minutes or BY_HAND_MINUTES)
    until = min(began + own * 60, night_began + UNTIL_MINUTE * 60) if night_began else began + own * 60
    used = asked_today(load_state("runs.json", []) or [])
    answered, trouble, idle, left_out, rests = {}, {}, {k: 0 for k in STAGES}, {}, {}
    order = [k for k in ORDER]
    Report.HOLD = []
    try:
        if "body" in order:                                     # once, first: its second reader has some twenty questions a day and no other stage's
            order = [k for k in order if k != "body"]
            try:                                                # in the night only: by hand the whole body has a word of its own (stage points), and a trial a
                                                                # session started is not written down as the night's
                if night_began and not body_read_tonight(root, day) and (until - time.time()) / 60 >= LEAST:
                    from . import body
                    body.night(rep, day, root)
                    rep.inc("turns_body")
            except Exception as e:                              # noqa: BLE001 (a turn never stops the round)
                rep.note("the whole body's turn stopped on a fault of its own: %s: %s" % (type(e).__name__, str(e)[:160]))
        while order and (until - time.time()) / 60 >= LEAST:
            took = False
            for key in list(order):
                now = time.time()
                left = (until - now) / 60
                if left < LEAST:
                    break
                if key not in order or rests.get(key, 0) > now:  # left for the night at its first place in this cycle, or resting after a turn that gave nothing
                    continue
                name, turn, most, readers, did = STAGES[key]
                if readers and readers_with_room(dict(used)) < readers:
                    left_out[key] = "the day's free questions are down to what is left aside"
                    order = [k for k in order if k != key]
                    continue
                took = True
                del Report.HOLD[:]
                try:
                    rec = turn(min(most, left))
                except Exception as e:                          # noqa: BLE001
                    left_out[key] = "a fault of its own: %s: %s" % (type(e).__name__, str(e)[:160])
                    order = [k for k in order if k != key]
                    continue
                fold(rep, key, rec, trouble)
                for m, k in answered_in(rec).items():
                    answered[m] = answered.get(m, 0) + k
                    used[m] = used.get(m, 0) + k
                if did(rec):
                    idle[key] = 0
                    continue
                idle[key] += 1
                rep.inc("turns_that_gave_nothing")
                if idle[key] >= IDLE:
                    left_out[key] = "nothing waited, or nobody answered, %d turns in a row" % IDLE
                    order = [k for k in order if k != key]
                else:
                    rests[key] = time.time() + REST_MINUTES * 60
            if not took:                                        # every stage still in the round is resting: wait for the first of them, if the clock allows it a turn
                due = min([rests[k] for k in order if rests.get(k, 0) > time.time()] or [until])
                if due > until - LEAST * 60:
                    break
                rep.inc("seconds_waited_for_a_resting_stage", int(max(1.0, due - time.time())))
                time.sleep(max(1.0, due - time.time()))
    finally:
        Report.HOLD = None
    c = rep.counters
    rep.inc("minutes", int(round((time.time() - began) / 60)))
    if c.get("turns_watch"):
        rep.note("the watcher of lessons: %d turns more; %d films watched, %d teach and %d are not a lesson; %d found nobody to answer"
                 % (c["turns_watch"], c.get("watch_video_ok", 0) + c.get("watch_video_not_a_lesson", 0), c.get("watch_video_ok", 0), c.get("watch_video_not_a_lesson", 0),
                    c.get("watch_video_no_watcher_answered", 0)))
    if c.get("turns_counts"):
        rep.note("the question of counted steps: %d turns more; counted steps for %d dances, %d teachers do not count aloud, the two readers differed for %d, one reading or none for %d; %s wait"
                 % (c["turns_counts"], c.get("counts_steps_ok", 0), c.get("counts_steps_no_counts", 0), c.get("counts_steps_differ", 0),
                    c.get("counts_steps_one_reading", 0) + c.get("counts_steps_failed", 0), c.get("counts_dances_waiting_for_the_steps_question", "not counted")))
    if c.get("turns_beat"):
        rep.note("the hearing of the count on the music: %d turns; %d lessons heard by two readers, in %d of them the count is tied to the pulse; %s heard so far, %s wait, %s set aside"
                 % (c["turns_beat"], c.get("beat_tonight_lessons_heard_by_both", 0), c.get("beat_tonight_lessons_tied", 0), c.get("beat_lessons_heard_so_far", "not counted"),
                    c.get("beat_lessons_waiting_to_be_heard", "not counted"), c.get("beat_lessons_set_aside_after_3_days", 0)))
    if c.get("turns_pairs"):
        rep.note("the reader of pairs: %d sittings more; %d pairs read in %d batches; %s wait" % (c["turns_pairs"], c.get("pairs_tonight_read", 0), c.get("pairs_tonight_batches", 0), c.get("pairs_pairs_waiting", "not counted")))
    if c.get("turns_witness"):
        rep.note("the second witness: %d turns more; %d dances read; %s wait" % (c["turns_witness"], c.get("witness_verdict_read", 0), c.get("witness_dances_waiting_to_be_read", "not counted")))
    if c.get("turns_music"):
        rep.note("the catalogue of recordings: %d sittings more; %d recordings asked; %s wait" % (c["turns_music"], c.get("music_asked", 0), c.get("music_waiting_for_another_night", "not counted")))
    for key, why in left_out.items():
        rep.note("%s was left for the night: %s" % (STAGES[key][0], why))
    if order:
        rep.note("the round's clock ended with turns still to take: %s" % ", ".join(STAGES[k][0] for k in dict.fromkeys(order)))
    elif not any(c.get("turns_" + k) for k in list(STAGES) + ["body"]):
        rep.note("the round took no turn")
    if trouble:
        rep.note("model trouble: " + ", ".join("%s %d" % (k, v) for k, v in sorted(trouble.items(), key=lambda kv: -kv[1])))
    if answered:                                                # in the engine's own words, so that the day's count (asked_today) and a reader of the record find them
        rep.note("answered by: " + ", ".join("%s %d" % (m, n) for m, n in sorted(answered.items(), key=lambda kv: (-kv[1], kv[0]))))
    return rep.finish()
