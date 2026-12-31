"""Music a dance can be heard by (owner, 1 and 2 December 2026).

He asked that the mentor know the music of every style and be able to say to a learner: "do you want me to send you
links to listen?", on whichever service the learner uses. This stage is the first tool for that, and it costs nothing.

What it does, and only this. Every recording that a profile names is looked up in MusicBrainz, the open catalogue of
recordings. A recording that is found keeps its identity there (title, performer, first release) and gets places to
hear it: a search address on each service people listen on, and the performer's own pages as the catalogue lists them.
Nothing is played, copied or downloaded here: the mentor hands a learner an address, and the learner listens on a
service that holds the rights.

What it is careful about. A recording that is not found is kept as "not found" and asked about again in a month; it is
never called non-existent. When the catalogue does not answer, nothing is marked at all. A dance whose teaching is
withheld is checked like any other and nothing of it is offered. And this stage does not decide which recordings
matter: `named_in_sources` says whether the title stands in one of the dance's own checked claims; the others were
named by the writer alone and stay marked so.
"""
import datetime
import difflib
import os
import re
import time
import urllib.parse

from .common import strip_accents

RESULTS = "music_results.json"
MB = "https://musicbrainz.org/ws/2/"
AGAIN_DAYS = 30        # a recording the catalogue did not hold is asked about again after a month
ARTIST_DAYS = 90       # a performer's pages are read again after three months
WITHHELD = ("teaching_withheld", "story_ready_teaching_withheld")
HOSTS = {"open.spotify.com": "spotify", "music.apple.com": "apple_music", "www.deezer.com": "deezer", "deezer.com": "deezer", "www.youtube.com": "youtube",
         "youtube.com": "youtube", "music.youtube.com": "youtube_music", "soundcloud.com": "soundcloud", "tidal.com": "tidal", "listen.tidal.com": "tidal"}


def _n(s):
    """Lower case, no accents, words of any script joined by single spaces (a Greek or a Japanese title keeps its letters)."""
    return re.sub(r"[\W_]+", " ", strip_accents(s).lower()).strip()


def same(a, b, floor=0.82):
    a, b = _n(a), _n(b)
    if not a or not b:
        return False
    if a == b or (len(a) >= 5 and len(b) >= 5 and (a in b or b in a)):
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= floor


def share(a, b):
    """A performer named loosely: every word of the shorter name stands in the longer one, or two words are shared."""
    x, y = set(_n(a).split()), set(_n(b).split())
    common, small = x & y, (x if len(x) <= len(y) else y)
    return bool(common) and (common == small or len(common) >= 2)


def quoted(s):
    return '"' + re.sub(r'([+\-!(){}\[\]^"~*?:\\/]|&&|\|\|)', r"\\\1", str(s or "").strip()) + '"'


def older(day, today, days):
    try:
        return (datetime.date.fromisoformat(str(today)[:10]) - datetime.date.fromisoformat(str(day)[:10])).days >= days
    except Exception:
        return True


def recordings_of(rec):
    out, seen = [], set()
    for r in (((rec.get("profile") or {}).get("music_profile") or {}).get("reference_recordings") or []):
        if not isinstance(r, dict):
            continue
        t, a = str(r.get("title") or "").strip(), str(r.get("artist") or "").strip()
        k = (_n(t), _n(a))
        if len(k[0]) < 2 or not k[1] or k in seen:
            continue
        seen.add(k)
        out.append({"title": t, "artist": a})
    for r in rec.get("_canon") or []:                              # the songs the open catalogues file under the style (canon.py), after the ones its research names
        t, a = str(r.get("title") or "").strip(), str(r.get("artist") or "").strip()
        k = (_n(t), _n(a))
        if len(k[0]) >= 2 and k[1] and k not in seen:
            seen.add(k)
            out.append({"title": t, "artist": a, "named_by": "catalogues", "two_sources": bool(r.get("two_sources"))})
    return out


def canon_songs(entry, most=12):
    """The style's songs that are looked up: those with two witnesses (canon.py, strength 2), under the performer the
    second catalogue files under the style. A song one catalogue alone files under the style is true to the form and
    may be odd to dance to; it is not looked up."""
    return [{"title": x.get("title"), "artist": (x.get("performers") or [""])[0], "two_sources": True}
            for x in ((entry or {}).get("songs") or []) if isinstance(x, dict) and x.get("performers") and x.get("strength") == 2][:most]


def offered(row):
    """A found recording that may be put before a person: named by the dance's research, or held by two witnesses."""
    named = row.get("named") or {}
    return isinstance(row, dict) and row.get("status") == "found" and (named.get("named_by") != "catalogues" or bool(named.get("two_sources")))


def in_sources(title, rec):
    t = _n(title)
    if len(t) < 4:
        return False
    return t in " ".join(_n((c.get("text") or "") + " " + (c.get("quote") or "")) for c in (rec.get("claims") or []) if isinstance(c, dict))


def search_links(title, artist):
    q = urllib.parse.quote((str(artist or "") + " " + str(title or "")).strip())
    return {"spotify": "https://open.spotify.com/search/" + q, "apple_music": "https://music.apple.com/search?term=" + q, "youtube_music": "https://music.youtube.com/search?q=" + q,
            "youtube": "https://www.youtube.com/results?search_query=" + q, "deezer": "https://www.deezer.com/search/" + q}


def find_recording(named, ask):
    """("found" | "performer_only" | "not_found", what the catalogue holds). Raises when the catalogue does not answer."""
    d = ask("recording", {"query": "recording:%s AND artist:%s" % (quoted(named["title"]), quoted(named["artist"])), "limit": 5}) or {}
    for r in d.get("recordings") or []:
        credits = [c for c in (r.get("artist-credit") or []) if isinstance(c, dict)]
        names = [c.get("name") or (c.get("artist") or {}).get("name") or "" for c in credits]
        if int(r.get("score") or 0) >= 85 and same(named["title"], r.get("title")) and any(same(named["artist"], n, 0.7) or share(named["artist"], n) for n in names if n):
            return "found", {"id": r.get("id"), "title": r.get("title"), "artist": " & ".join(n for n in names if n),
                             "artist_ids": [(c.get("artist") or {}).get("id") for c in credits if (c.get("artist") or {}).get("id")][:3],
                             "first_release": str(r.get("first-release-date") or "")[:10]}
    d = ask("artist", {"query": "artist:%s" % quoted(named["artist"]), "limit": 3}) or {}
    for a in d.get("artists") or []:
        if int(a.get("score") or 0) >= 90 and same(named["artist"], a.get("name"), 0.8):
            return "performer_only", {"artist": a.get("name"), "artist_ids": [a.get("id")]}
    return "not_found", None


def performer_pages(aid, ask):
    d = ask("artist/" + aid, {"inc": "url-rels"}) or {}
    pages = {}
    for r in d.get("relations") or []:
        if not isinstance(r, dict) or r.get("ended"):
            continue
        url, typ = str((r.get("url") or {}).get("resource") or "").strip(), str(r.get("type") or "").lower()
        if not url.startswith("https://"):
            continue
        host = urllib.parse.urlsplit(url).netloc.lower()
        k = "official" if typ == "official homepage" else "wikidata" if typ == "wikidata" else HOSTS.get(host) or ("bandcamp" if host.endswith(".bandcamp.com") else None)
        if k and k not in pages:
            pages[k] = url
    return {"name": d.get("name"), "pages": pages}


def check(records, out, line, ask, budget, day, rep, until=None):
    """records: slug -> research record. out: what earlier nights found (changed in place and returned). ask(path, params) -> the catalogue's answer.
    until: the clock's time after which nothing more is asked (none: the budget alone bounds it)."""
    spent, silent = [0], 0

    def asked(path, params):
        spent[0] += 1
        return ask(path, params)

    performers = out.setdefault("_performers", {})
    order = sorted(records, key=lambda s: (0 if (line.get(s) or {}).get("state") == "active_ready" else 1, 0 if s not in out else 1, s))
    for slug in order:
        rec, named = records[slug], recordings_of(records[slug])
        if not named:
            continue
        rep.inc("dances_that_name_recordings")
        rep.inc("recordings_named", len(named))
        entry = out.get(slug) if isinstance(out.get(slug), dict) else {}
        old = {(_n(r["named"].get("title")), _n(r["named"].get("artist"))): r for r in (entry.get("recordings") or []) if isinstance(r, dict) and isinstance(r.get("named"), dict)}
        rows = []
        for nm in named:
            row = old.get((_n(nm["title"]), _n(nm["artist"])))
            if row and (row.get("status") in ("found", "performer_only") or not older(row.get("asked_on"), day, AGAIN_DAYS)):
                row["named"] = nm                                  # who names it, and with how many witnesses, is today's answer
                rows.append(row)                                   # known already; a "not found" waits a month
                continue
            if spent[0] >= budget or silent >= 3 or (until is not None and time.time() > until):
                if row:
                    rows.append(row)
                rep.inc("waiting_for_another_night")
                continue
            try:
                status, cat = find_recording(nm, asked)
                silent = 0
            except Exception as e:
                silent += 1
                rep.inc("catalogue_did_not_answer")
                if silent == 1:
                    rep.note("The catalogue did not answer for a recording of %s (%s). Nothing was marked; it is asked again another night." % (slug, str(e)[:120]))
                if row:
                    rows.append(row)
                continue
            row = {"named": nm, "named_in_sources": in_sources(nm["title"], rec), "status": status, "asked_on": day}
            if cat:
                row["catalogue"] = cat
            if status == "found":
                row["listen"] = {"search": search_links(cat["title"], cat["artist"])}
                aid = (cat.get("artist_ids") or [None])[0]
                if aid:
                    p = performers.get(aid)
                    if (not p or older(p.get("read_on"), day, ARTIST_DAYS)) and spent[0] < budget:
                        try:
                            p = dict(performer_pages(aid, asked), read_on=day)
                            performers[aid] = p
                        except Exception:
                            rep.inc("catalogue_did_not_answer")
                    if p and p.get("pages"):
                        row["listen"]["performer"] = p["pages"]
            rep.inc("asked")
            rep.inc(status)
            rows.append(row)
        if rows:
            withheld = (line.get(slug) or {}).get("state") in WITHHELD
            out[slug] = {"checked_on": day, "offer": not withheld, "recordings": rows}
    if silent >= 3:
        rep.note("The catalogue did not answer three times in a row; the stage stopped asking for this night.")
    found = hear = held = 0
    for slug, e in out.items():
        if slug.startswith("_") or not isinstance(e, dict):
            continue
        n = sum(1 for r in e.get("recordings") or [] if offered(r))
        found += n
        hear += 1 if n and e.get("offer") else 0
        held += 1 if n and not e.get("offer") else 0
    rep.inc("requests", spent[0])
    rep.inc("found_so_far", found)
    rep.inc("dances_with_a_recording_to_hear_so_far", hear)
    rep.inc("withheld_dances_not_offered", held)
    out["_about"] = {"updated": day, "what": "Recordings named in the profiles, looked up in MusicBrainz. 'found' has places to hear it; 'not_found' means the catalogue did not hold it when asked, not that it does not exist; 'named_in_sources' false means the writer alone named it. A recording whose 'named' says named_by catalogues was not named by a writer: the open catalogues file it under the style (music_canon.json), and two_sources there means two catalogues do."}
    return out


BUSY_WAITS = (5, 15, 40)    # seconds. 31 December 2026: for a week the catalogue answered "busy" (503) to the night's shared address and the stage, which took
                            # three of those in a row for an absence, asked 0 to 21 recordings a night while 237 and then 269 dances waited. Busy is
                            # asked again after a wait, as the catalogue itself asks; only what stays busy through these waits counts as not answered.
MAX_MINUTES = 15            # the stage's own clock


def patient(get, sleep=time.sleep):
    """get() asked again after each wait while the catalogue says it is busy; any other failure, and a busy that outlasts the waits, is the caller's."""
    from .common import HttpError
    for wait in BUSY_WAITS + (None,):
        try:
            return get()
        except HttpError as e:
            if e.code != 503 or wait is None:
                raise
            sleep(wait)


def run(budget=120, only=None, minutes=None):
    from .common import Report, get_json, jload, jsave, load_state, today
    from .research import RESULTS_DIR
    rep = Report("music")
    path = os.path.join(os.path.dirname(os.path.abspath(RESULTS_DIR)), RESULTS)
    out = jload(path, {}) or {}
    line = (load_state("active_ready.json", {}) or {}).get("profiles") or {}
    names = [f[:-5] for f in sorted(os.listdir(RESULTS_DIR)) if f.endswith(".json")] if os.path.isdir(RESULTS_DIR) else []
    if only:
        names = [n for n in names if n in set(only)]
    records = {n: (jload(os.path.join(RESULTS_DIR, n + ".json"), {}) or {}) for n in names}
    canon = jload(os.path.join(os.path.dirname(os.path.abspath(RESULTS_DIR)), "music_canon.json"), {}) or {}
    for n, rec in records.items():                                 # 7 December 2026: a style's own songs are looked up too, the most written about first
        rec["_canon"] = canon_songs(canon.get(n))

    def ask(pathname, params):
        time.sleep(1.1)                                            # the catalogue asks for at most one request a second
        return patient(lambda: get_json(MB + pathname + "?" + urllib.parse.urlencode(dict(params, fmt="json")), timeout=30, retries=0))

    check(records, out, line, ask, budget, today(), rep, until=time.time() + 60 * int(minutes or os.environ.get("MUSIC_MAX_MINUTES", "") or MAX_MINUTES))
    jsave(path, out)
    return rep.finish()
