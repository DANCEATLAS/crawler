"""The music of a style: its songs, its albums and its performers, from the open catalogues (7 December 2026).

The drill of that day showed that the mentor could name a real song for a third of the ready dances and five songs,
enough for a first playlist, for none: recordings were the three a writer named. The owner asked for discovery:
playlists, listening, the culture a music belongs to.

Two open catalogues file music by style, and neither depends on the other. Wikidata holds songs and albums with their
genre, their performers, their year, and the number of Wikipedia editions that have an article on them, which is an
open measure of how much a song matters. MusicBrainz holds performers that its users tagged with the style. Every
night this stage asks both about a dance by its name. A song whose performer the other catalogue also files under the
style is held by two sources, and says so.

Only a dance whose music carries the dance's own name is found this way (bachata, the tango, the polka). A dance
danced to a music with another name (the lindy hop to swing) finds nothing here and is counted as such.
"""
import os
import urllib.parse

from .music import MB, _n

WD = "https://query.wikidata.org/sparql"
AGAIN_DAYS = 45
SONGS = ("Q7366", "Q134556", "Q105543609")      # song, single, musical work
ALBUMS = ("Q482994",)
QUERY = ('SELECT ?s ?sLabel (GROUP_CONCAT(DISTINCT ?pl; separator="|") AS ?who) (MIN(?d) AS ?date) ?links WHERE { VALUES ?name { %s } ?g rdfs:label ?name . '
         '?s wdt:P136 ?g ; wikibase:sitelinks ?links ; wdt:P31 ?t . VALUES ?t { %s } OPTIONAL { ?s wdt:P175 ?p . ?p rdfs:label ?pl . FILTER(LANG(?pl) = "en") } '
         'OPTIONAL { ?s wdt:P577 ?d } SERVICE wikibase:label { bd:serviceParam wikibase:language "en" } } GROUP BY ?s ?sLabel ?links ORDER BY DESC(?links) LIMIT %d')


def labels(name):
    """The ways a catalogue may write the style's name."""
    clean = " ".join(str(name).replace('"', " ").replace("\\", " ").split())
    out = []
    for v in (clean.lower(), clean, clean.title(), clean.lower() + " music"):
        if v and v not in out:
            out.append(v)
    return out


def same_performer(a, b):
    na, nb = _n(a), _n(b)
    return bool(na) and (na == nb or (min(len(na.split()), len(nb.split())) >= 2 and (na in nb or nb in na)))


def works(name, kinds, limit, ask_wd):
    j = ask_wd(QUERY % (" ".join('"%s"@en' % l for l in labels(name)), " ".join("wd:" + k for k in kinds), limit))
    out, seen = [], set()
    for b in (((j or {}).get("results") or {}).get("bindings") or []):
        val = lambda k: str((b.get(k) or {}).get("value") or "")
        qid, title = val("s").rsplit("/", 1)[-1], val("sLabel")
        if not title or title == qid or _n(title) in seen:           # an item with no English name is not a title
            continue
        seen.add(_n(title))
        out.append({"title": title, "performers": [p for p in val("who").split("|") if p][:4], "year": val("date")[:4] or None, "articles": int(val("links") or 0), "wikidata": qid})
    return out


def performers(name, ask_mb, limit=15):
    """Performers the MusicBrainz users tagged with the style, the most often tagged first."""
    j = ask_mb("artist", {"query": 'tag:"%s"' % " ".join(str(name).lower().replace('"', " ").split()), "limit": "40"})
    out = []
    for a in (j or {}).get("artists") or []:
        n = max([int(t.get("count") or 0) for t in (a.get("tags") or []) if _n(t.get("name")) == _n(name)] or [0])
        if n >= 1 and a.get("name") and a.get("id"):
            out.append({"name": a["name"], "mbid": a["id"], "tagged": n})
    return sorted(out, key=lambda a: (-a["tagged"], a["name"]))[:limit]


def _days(a, b):
    import datetime
    try:
        return (datetime.date.fromisoformat(b[:10]) - datetime.date.fromisoformat(a[:10])).days
    except Exception:
        return 10 ** 6


def gather(store, dances, ask_wd, ask_mb, day, rep, budget=60):
    """store is changed in place. dances: [(slug, name, on the starting line)], only dances that may be taught."""
    due = sorted((not ready, bool(store.get(slug)), slug, name) for slug, name, ready in dances if _days((store.get(slug) or {}).get("asked_on") or "", day) >= AGAIN_DAYS)
    silent = 0
    for _, _, slug, name in due[:budget]:
        try:
            songs, albums, who = works(name, SONGS, 25, ask_wd), works(name, ALBUMS, 10, ask_wd), performers(name, ask_mb)
        except Exception:
            rep.inc("a_catalogue_did_not_answer")
            silent += 1
            if silent >= 3:
                rep.note("the open catalogues did not answer three times in a row: nothing was marked for the dances not asked about")
                break
            continue
        silent = 0
        for s in songs + albums:
            s["two_sources"] = any(same_performer(p, w["name"]) for p in s["performers"] for w in who)
        store[slug] = {"asked_on": day, "songs": songs, "albums": albums, "performers": who}
        rep.inc("asked")
    known = [store[s] for s, _, _ in dances if s in store]
    rep.inc("dances_that_may_be_taught", len(dances))
    rep.inc("asked_so_far", len(known))
    rep.inc("waiting_for_another_night", len(dances) - len(known))
    rep.inc("dances_with_a_song", sum(1 for v in known if v["songs"]))
    rep.inc("dances_with_five_songs", sum(1 for v in known if len(v["songs"]) >= 5))
    rep.inc("dances_with_three_performers", sum(1 for v in known if len(v["performers"]) >= 3))
    rep.inc("dances_whose_music_has_another_name_or_none", sum(1 for v in known if not v["songs"] and not v["performers"]))
    rep.inc("songs_so_far", sum(len(v["songs"]) for v in known))
    rep.inc("songs_held_by_two_sources", sum(1 for v in known for s in v["songs"] if s.get("two_sources")))
    rep.inc("albums_so_far", sum(len(v["albums"]) for v in known))
    return store


def run(budget=60, root="."):
    import time
    from .common import Report, get_json, jload, jsave, today
    from .near import load_docs, WITHHELD
    rep = Report("canon")
    path = os.path.join(root, "music_canon.json")
    store = {k: v for k, v in (jload(path, {}) or {}).items() if not k.startswith("_")}
    dances = [(s, d.get("name") or s.replace("-", " "), d.get("state") == "active_ready") for s, d in load_docs(root).items()
              if d.get("profile") and d.get("state") not in WITHHELD + ("not_published",) and not (d.get("card") or {}).get("_is_sacred")]

    def ask_wd(query):
        time.sleep(1.0)
        return get_json(WD + "?" + urllib.parse.urlencode({"format": "json", "query": query}), timeout=70, retries=2)

    def ask_mb(pathname, params):
        time.sleep(1.1)                                            # the catalogue asks for at most one request a second
        return get_json(MB + pathname + "?" + urllib.parse.urlencode(dict(params, fmt="json")), timeout=30, retries=2)

    gather(store, dances, ask_wd, ask_mb, today(), rep, budget)
    jsave(path, dict(store, _about="For each dance whose music carries its name: songs and albums that Wikidata files under the style, the most written about first, and performers that MusicBrainz users tagged with it. two_sources: the song's performer is filed under the style by the other catalogue too. Made by rule; nobody listened."))
    return rep.finish()
