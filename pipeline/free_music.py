"""Music that may be played: free recordings, looked for every night (2 December 2026, night).

The owner asked that the question of music rights be worked on every day. A famous recording stays its owner's for
decades, and for it the library can only say where to hear it (`music.py`). What a mentor may play by itself is a
recording under a free licence or in the public domain. Wikimedia Commons holds such recordings, with the licence
written on each file's own page. Every night this stage asks Commons for audio files that name a dance and keeps those
with a free licence, a real length, and the dance's name as a whole word in the title, the description or the
categories. It writes down the file's page, its licence, its author and its length.

What it finds is a candidate. Nothing is offered to a learner from here: a search by name brings other things that
share the name, and nobody has listened. A reading, and a listening, come before a candidate may be played.
"""
import re
import urllib.parse

from .music import _n

AGAIN_DAYS = 30
MIN_SECONDS = 30
MIN_BYTES = 400_000      # where the length is not given: a spoken word is a few kilobytes
NOT_MUSIC = ("pronunciation", "pronounced", "pronunciations", "spoken", "audiobook", "speech", "interview", "podcast", "lecture", "lingua libre", "voice", "reading", "recitation")


def keep(name, page, day):
    """A candidate from one file of the search, or None with nothing said."""
    from .sources import FREE_LICENSES
    ii = (page.get("imageinfo") or [{}])[0]
    em = ii.get("extmetadata") or {}
    val = lambda k: re.sub(r"<[^>]+>", "", str((em.get(k) or {}).get("value") or "")).strip()
    title = str(page.get("title") or "")
    if str(ii.get("mediatype") or "").upper() != "AUDIO" and not str(ii.get("mime") or "").startswith("audio/"):
        return None
    licence = val("LicenseShortName") or val("License")
    if not any(k in licence.lower() for k in FREE_LICENSES):
        return None
    text = " " + _n(" ".join((title.rsplit(".", 1)[0], val("ImageDescription"), val("Categories")))) + " "
    if " " + _n(name) + " " not in text or title.startswith("File:LL-Q") or any(" " + w + " " in text for w in NOT_MUSIC):
        return None
    seconds, size = ii.get("duration"), int(ii.get("size") or 0)
    if (seconds is not None and float(seconds) < MIN_SECONDS) or (seconds is None and size < MIN_BYTES):
        return None
    return {"title": title, "page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")), "file": ii.get("url"), "licence": licence, "licence_url": val("LicenseUrl") or None,
            "author": val("Artist")[:160] or None, "seconds": int(float(seconds)) if seconds is not None else None, "bytes": size, "found_on": day, "read": False}


def search(name, ask, day, limit=6):
    j = ask({"action": "query", "generator": "search", "gsrsearch": '"%s" filetype:audio' % str(name).replace('"', " "), "gsrnamespace": "6", "gsrlimit": "30",
             "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime|mediatype", "format": "json", "formatversion": "2"})
    pages = sorted(((j or {}).get("query") or {}).get("pages") or [], key=lambda p: p.get("index") or 0)
    return [c for c in (keep(name, p, day) for p in pages) if c][:limit]


def _days(a, b):
    import datetime
    try:
        return (datetime.date.fromisoformat(b[:10]) - datetime.date.fromisoformat(a[:10])).days
    except Exception:
        return 10 ** 6


def look(store, dances, ask, day, rep, budget=40):
    """store is changed in place. dances: [(slug, name, on the starting line)], only dances that may be taught."""
    due = sorted(((not ready, bool(store.get(slug)), slug, name) for slug, name, ready in dances if _days((store.get(slug) or {}).get("asked_on") or "", day) >= AGAIN_DAYS))
    silent = 0
    for _, _, slug, name in due[:budget]:
        try:
            found = search(name, ask, day)
        except Exception:
            rep.inc("the_service_did_not_answer")
            silent += 1
            if silent >= 3:
                rep.note("Wikimedia Commons did not answer three times in a row: nothing was marked for the dances not asked about")
                break
            continue
        silent = 0
        before = {c["title"]: c for c in (store.get(slug) or {}).get("candidates") or []}
        store[slug] = {"asked_on": day, "candidates": [before.get(c["title"]) or c for c in found]}       # a candidate already read keeps its reading
        rep.inc("asked")
        rep.inc("with_a_candidate_tonight", 1 if found else 0)
    known = [store[s] for s, _, _ in dances if s in store]
    rep.inc("dances_that_may_be_taught", len(dances))
    rep.inc("asked_so_far", len(known))
    rep.inc("waiting_for_another_night", len(dances) - len(known))
    rep.inc("dances_with_a_candidate_so_far", sum(1 for v in known if v["candidates"]))
    rep.inc("candidates_so_far", sum(len(v["candidates"]) for v in known))
    rep.inc("candidates_read_so_far", sum(1 for v in known for c in v["candidates"] if c.get("read")))
    rep.inc("offered_to_learners", 0)                              # nothing is, from this stage
    return store


def run(budget=40, root="."):
    import os
    from .common import Report, get_json, jload, jsave, today
    from .near import load_docs, WITHHELD
    from .sources import COMMONS_API
    rep = Report("free_music")
    path = os.path.join(root, "music_free.json")
    store = {k: v for k, v in (jload(path, {}) or {}).items() if not k.startswith("_")}
    dances = [(s, d.get("name") or s.replace("-", " "), d.get("state") == "active_ready") for s, d in load_docs(root).items()
              if d.get("profile") and d.get("state") not in WITHHELD + ("not_published",) and not (d.get("card") or {}).get("_is_sacred")]
    look(store, dances, lambda params: get_json(COMMONS_API + "?" + urllib.parse.urlencode(params)), today(), rep, budget)
    jsave(path, dict(store, _about="Audio files on Wikimedia Commons that name a dance and carry a free licence, as their own pages state it. Candidates only: found by name, by rule, and not listened to. Nothing here is offered to a learner until it has been read."))
    return rep.finish()
