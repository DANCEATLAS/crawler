"""The beat of a recording, taken while it is still given (7 December 2026).

To dance or to count on a real song a mentor needs its tempo and where its beats fall. The services that knew this
closed it: Spotify shut its audio analysis to new apps in November 2024. AcousticBrainz measured millions of
recordings by their MusicBrainz identifiers and gave the data to the public domain; it stopped collecting in 2022 and
keeps its site and its interface up "for now". This stage asks it, once, about every recording the music stage found,
and keeps the tempo, the key, the length and every beat.

A machine measured these, on somebody's copy of the recording: a tempo may be twice or half the one a dancer feels,
and the first beat may fall a little earlier or later on another copy. So the tempo is read against the tempo the
dance's own research gives, and the record says whether it fits as measured, at half, at double, or not at all.
"""
import os
import re

AB = "https://acousticbrainz.org/api/v1/"


def dance_tempo(text, meter=None):
    """The tempo the dance's research gives, in beats a minute. The text is free: when it counts measures ("28-52
    measures per minute", "mpm", "bars per minute") the numbers are turned into beats by the dance's meter."""
    t = str(text or "").lower()
    nums = [int(x) for x in re.findall(r"\d{2,3}", t) if 20 <= int(x) <= 300]
    if not nums:
        return None
    if re.search(r"measures? per minute|bars? per minute|\bmpm\b", t) and "bpm" not in t:
        beats = 3 if re.search(r"\b[36]/[48]\b", str(meter or "") + " " + t) else 2 if "2/4" in str(meter or "") + " " + t else 4
        nums = [n * beats for n in nums]
    nums = [n for n in nums if 30 <= n <= 320]
    return [min(nums), max(nums)] if nums else None


def fits(bpm, span):
    """How the measured tempo sits in the tempo the dance's research gives."""
    if not span or not bpm:
        return None
    lo, hi = span[0] * 0.92, span[1] * 1.08
    return "as measured" if lo <= bpm <= hi else "at half" if lo <= bpm / 2 <= hi else "at double" if lo <= bpm * 2 <= hi else "outside"


def read(j):
    """What is kept of one answer: the summary, and the beats."""
    rh, tonal = (j or {}).get("rhythm") or {}, (j or {}).get("tonal") or {}
    beats = [round(float(x), 2) for x in (rh.get("beats_position") or []) if isinstance(x, (int, float))]
    bpm = round(float(rh["bpm"]), 1) if isinstance(rh.get("bpm"), (int, float)) and rh["bpm"] > 0 else None
    if not bpm:
        return None, []
    key = " ".join(str(x) for x in (tonal.get("key_key"), tonal.get("key_scale")) if x) or None
    length = (((j.get("metadata") or {}).get("audio_properties") or {}).get("length"))
    return {"bpm": bpm, "beats": len(beats), "first_beat": beats[0] if beats else None, "key": key, "seconds": int(length) if isinstance(length, (int, float)) else None}, beats


def take(store, wanted, ask, save_beats, day, rep, budget=200):
    """store is changed in place. wanted: [(recording id, the dance's tempo span or None, on the starting line)]. A recording is asked about once: the data is frozen."""
    todo = sorted({(not ready, mbid) for mbid, _, ready in wanted if mbid not in store})
    silent = 0
    for _, mbid in todo[:budget]:
        try:
            j = ask(mbid)
        except Exception as e:
            if getattr(e, "code", None) == 404:
                store[mbid] = {"asked_on": day, "measured": False}
                rep.inc("not_measured_by_anyone")
                silent = 0
                continue
            rep.inc("the_service_did_not_answer")
            silent += 1
            if silent >= 3:
                rep.note("AcousticBrainz did not answer three times in a row: nothing was marked for the recordings not asked about")
                break
            continue
        silent = 0
        row, beats = read(j)
        if not row:
            store[mbid] = {"asked_on": day, "measured": False}
            rep.inc("not_measured_by_anyone")
            continue
        store[mbid] = dict(row, asked_on=day, measured=True)
        if beats:
            save_beats(mbid, {"recording": mbid, "bpm": row["bpm"], "beats": beats, "from": "AcousticBrainz, public domain; measured by a machine on one copy of the recording"})
        rep.inc("taken")
    how = {}
    for mbid, span, _ in wanted:
        r = store.get(mbid) or {}
        if r.get("measured"):
            k = fits(r.get("bpm"), span)
            how[(mbid, tuple(span or ()))] = k
    for k in ("as measured", "at half", "at double", "outside"):
        rep.inc("fits_the_dance_" + k.replace(" ", "_"), sum(1 for v in how.values() if v == k))
    rep.inc("measured_for_a_dance_with_no_tempo_in_its_research", sum(1 for v in how.values() if v is None))
    ids = {m for m, _, _ in wanted}
    rep.inc("recordings_found_by_the_music_stage", len(ids))
    rep.inc("asked_so_far", sum(1 for m in ids if m in store))
    rep.inc("with_a_tempo_so_far", sum(1 for m in ids if (store.get(m) or {}).get("measured")))
    rep.inc("waiting_for_another_night", sum(1 for m in ids if m not in store))
    return store


def run(budget=200, root="."):
    import time
    from .common import Report, get_json, jload, jsave, today
    from .music import offered
    from .research import RESULTS_DIR
    rep = Report("tempo")
    music = jload(os.path.join(root, "music_results.json"), {}) or {}
    ready = {s for s, v in ((jload(os.path.join(root, "pipeline_state", "active_ready.json"), {}) or {}).get("profiles") or {}).items() if v.get("state") == "active_ready"}
    wanted = []
    for slug, v in music.items():
        if slug.startswith("_") or not isinstance(v, dict) or not v.get("offer", True):
            continue
        mp = (((jload(os.path.join(RESULTS_DIR, slug + ".json"), {}) or {}).get("profile") or {}).get("music_profile") or {})
        span = dance_tempo(mp.get("tempo_bpm"), mp.get("meter"))
        for r in v.get("recordings") or []:
            if isinstance(r, dict) and offered(r) and (r.get("catalogue") or {}).get("id"):
                wanted.append((r["catalogue"]["id"], span, slug in ready))
    path = os.path.join(root, "music_tempo.json")
    store = {k: v for k, v in (jload(path, {}) or {}).items() if not k.startswith("_")}

    def ask(mbid):
        time.sleep(1.0)
        return get_json(AB + mbid + "/low-level", timeout=30, retries=1)

    def save_beats(mbid, obj):
        os.makedirs(os.path.join(root, "music_beats"), exist_ok=True)
        jsave(os.path.join(root, "music_beats", mbid + ".json"), obj)

    take(store, wanted, ask, save_beats, today(), rep, budget)
    jsave(path, dict(store, _about="The tempo, key and length of each recording the music stage found, as AcousticBrainz measured them (public domain; frozen since 2022). The beats are in music_beats/<recording>.json. A machine measured one copy: a tempo can be double or half the one a dancer feels."))
    return rep.finish()
