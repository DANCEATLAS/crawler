"""The music of a style: its songs, its albums and its performers, from the open catalogues (7 December 2026).

The drill of that day showed that the mentor could name a real song for a third of the ready dances and five songs,
enough for a first playlist, for none: recordings were the three a writer named. The owner asked for discovery:
playlists, listening, the culture a music belongs to.

Two open catalogues file music by style, and neither depends on the other. Wikidata holds songs and albums with their
genre, their performers, their year, and the number of Wikipedia editions that have an article on them. MusicBrainz
holds performers that its users tagged with the style. Every night this stage asks both about a dance by its name.

What the live catalogues showed before the first run (rules 2). Ordered by fame alone, the list of salsa began with a
Eurovision entry and two pop hits that carry salsa as one genre of several, and the songs of Celia Cruz and Héctor
Lavoe came after them. So fame does not order the list. A song is as strong as its witnesses:

  2  its performer is tagged with the style in MusicBrainz as well: two catalogues that do not depend on each other;
  1  one catalogue, and the style is the only genre it files the song under;
  0  one catalogue, and the style is one genre of several. Kept in the record, offered to nobody.

A stray tag is not a witness either. MusicBrainz users tagged Dolly Parton with hip hop once and with country
seventeen times, and Nirvana with hip hop once and grunge seventy times. A performer counts as tagged with a style
when that tag is at least a quarter as strong as the performer's strongest tag. And a search answers with names that
only resemble the one asked about ("Kay the Prodigy" for The Prodigy): a performer is the same only when the whole
name, or a whole name inside a joint credit, is the same.

What the first real run showed (7 December, 160 dances; rules 3). The two-witness songs were the right ones: for salsa
"El gran varón", "Quimbara", "Pedro Navaja", "El Cantante". Three things were not right. A song with several
performers was looked up under whichever came first, so "La cumparsita" was found in a pop singer's version: the
performer tagged with the style now stands first. Songs one catalogue alone files under a style are true to the form
and odd to dance to ("Gaston", from a film, under waltz): they are kept, and no longer looked up or offered. And the
performers of a tag were offered with no witness: under "hustle" stood rappers, because the word means something else
there. A tag is taken to mean this music only when two works are held through it; a work's own title that names the
style ("Waltz No. 6", "San Francisco Hustle") is a second witness of its own.

Only a dance whose music carries the dance's own name is found this way (bachata, the tango, the polka). A dance
danced to a music with another name (the lindy hop to swing, hip-hop dance to hip hop) finds nothing here and is
counted as such: that link is a statement about the dance, and it waits for the cross-reference machine.
"""
import os
import re
import urllib.parse

from .music import MB, _n

WD = "https://query.wikidata.org/sparql"
RULES = 3
AGAIN_DAYS = 45
SONGS = ("Q7366", "Q134556", "Q105543609")      # song, single, musical work
ALBUMS = ("Q482994",)
QUERY = ('SELECT ?s ?sLabel (GROUP_CONCAT(DISTINCT ?pl; separator="|") AS ?who) (MIN(?d) AS ?date) ?links (COUNT(DISTINCT ?g2) AS ?genres) WHERE { VALUES ?name { %s } ?g rdfs:label ?name . '
         '?s wdt:P136 ?g ; wikibase:sitelinks ?links ; wdt:P31 ?t . VALUES ?t { %s } ?s wdt:P136 ?g2 . OPTIONAL { ?s wdt:P175 ?p . ?p rdfs:label ?pl . FILTER(LANG(?pl) = "en") } '
         'OPTIONAL { ?s wdt:P577 ?d } SERVICE wikibase:label { bd:serviceParam wikibase:language "en" } } GROUP BY ?s ?sLabel ?links ORDER BY DESC(?links) LIMIT %d')


def plain(name):
    """The name without what a page adds in brackets to tell itself from another page: "Bachata (dance)" is bachata."""
    clean = " ".join(str(name).replace('"', " ").replace("\\", " ").split())
    return re.sub(r"\s*\([^)]*\)\s*$", "", clean).strip() or clean


def labels(name):
    """The ways a catalogue may write the style's name."""
    out = []
    for c in (plain(name), plain(name).replace("-", " ")):
        for v in (c.lower(), c, c.title(), c.lower() + " music"):
            if v and v not in out:
                out.append(v)
    return out


def parts(label):
    """A performer as a catalogue writes it, and the performers inside a joint credit ("Joe Arroyo y La Verdad")."""
    out = []
    for p in [str(label)] + re.split(r"\s+(?:&|and|y|e|et|feat\.?|featuring|with|vs\.?)\s+|\s*[;/]\s*", str(label)):
        p = " ".join(p.replace('"', " ").replace("\\", " ").split())
        if len(_n(p)) >= 3 and p not in out:
            out.append(p)
    return out


def _key(p):
    return re.sub(r"^the ", "", _n(p))


def same_performer(a, b):
    """The whole name, or a whole name inside a joint credit, is the same. A name that only contains the other is not."""
    return bool({_key(p) for p in parts(a)} & {_key(p) for p in parts(b)})


def works(name, kinds, limit, ask_wd):
    j = ask_wd(QUERY % (" ".join('"%s"@en' % l for l in labels(name)), " ".join("wd:" + k for k in kinds), limit))
    out, seen = [], set()
    for b in (((j or {}).get("results") or {}).get("bindings") or []):
        val = lambda k: str((b.get(k) or {}).get("value") or "")
        qid, title = val("s").rsplit("/", 1)[-1], val("sLabel")
        if not title or title == qid or _n(title) in seen:           # an item with no English name is not a title
            continue
        seen.add(_n(title))
        out.append({"title": title, "performers": [p for p in val("who").split("|") if p][:4], "year": val("date")[:4] or None, "articles": int(val("links") or 0),
                    "genres": int(val("genres") or 0) or None, "wikidata": qid})
    return out


def tagged(name, artists):
    """Of the artists a search returned, those tagged with the style, and not by a stray tag."""
    want, out = _n(plain(name)), []
    for a in artists or []:
        counts = [(int(t.get("count") or 0), _n(t.get("name"))) for t in (a.get("tags") or [])]
        n, top = max([c for c, t in counts if t == want] or [0]), max([c for c, _ in counts] or [0])
        if n >= 1 and n * 4 >= top and a.get("name") and a.get("id"):
            out.append({"name": a["name"], "mbid": a["id"], "tagged": n, "strongest_tag": top})
    return sorted(out, key=lambda a: (-a["tagged"], a["name"]))


def performers(name, ask_mb):
    """Performers the MusicBrainz users tagged with the style, the most often tagged first."""
    return tagged(name, (ask_mb("artist", {"query": 'tag:"%s"' % plain(name).lower(), "limit": "100"}) or {}).get("artists"))


def confirm(name, credits, ask_mb, most=60):
    """Which of the performers of these songs MusicBrainz users tagged with the style: one question for twenty names."""
    names = []
    for c in credits:
        for p in parts(c):
            if p not in names:
                names.append(p)
    yes = []
    for i in range(0, len(names[:most]), 20):
        j = ask_mb("artist", {"query": 'tag:"%s" AND (%s)' % (plain(name).lower(), " OR ".join('artist:"%s"' % p for p in names[i:i + 20])), "limit": "100"})
        yes += [a["name"] for a in tagged(name, (j or {}).get("artists"))]
    return yes


def names_the_style(title, name):
    """The work's own title carries the style's name as whole words: "Waltz No. 6", "Mazurkas, Op. 17", "Tango Tzigane"."""
    want, words = _n(plain(name)).split(), _n(title).split()
    if not want:
        return False
    forms = [want, want[:-1] + [want[-1] + "s"], want[:-1] + [want[-1] + "es"]]
    return any(words[i:i + len(f)] == f for f in forms for i in range(len(words) - len(f) + 1))


def weigh(items, tagged_names, name=""):
    """Each song or album with its witnesses, the strongest first: among works with two witnesses, the ones filed
    under this style alone, then the most written about. The performers tagged with the style stand first in a work."""
    for s in items:
        is_tagged = lambda c: any(same_performer(c, t) for t in tagged_names)
        s["performers"] = sorted(s["performers"], key=lambda c: not is_tagged(c))            # a stable sort: tagged first, the rest as they came
        s["witnesses"] = (["its performer is tagged with the style in MusicBrainz"] if any(is_tagged(c) for c in s["performers"]) else []) + \
                         (["its own title names the style"] if names_the_style(s["title"], name) else [])
        s["strength"] = 2 if s["witnesses"] else 1 if s.get("genres") == 1 else 0
        s["two_sources"] = s["strength"] == 2
    return sorted(items, key=lambda s: (-s["strength"], s.get("genres") != 1, -s["articles"], s["title"]))


def weigh_performers(who, works):
    """A tag is taken to mean this music only when two works are held through a performer who carries it. Then every
    performer with the tag is of the style (1), and the ones who made such a work are held twice (2). Otherwise 0:
    kept in the record and offered to nobody."""
    through = [s for s in works if "its performer is tagged with the style in MusicBrainz" in (s.get("witnesses") or [])]
    holds = len(through) >= 2
    for w in who:
        made = any(same_performer(c, w["name"]) for s in through for c in s["performers"])
        w["strength"] = 2 if made else 1 if holds else 0
    return sorted(who, key=lambda w: (-w["strength"], -w["tagged"], w["name"])), holds


def ask_about(name, ask_wd, ask_mb):
    """What the first catalogue files under the style, weighed with what the second says; second_catalogue False when
    the second did not answer: the songs are kept at the strength one catalogue gives, and the dance is asked again."""
    songs, albums = works(name, SONGS, 60, ask_wd), works(name, ALBUMS, 30, ask_wd)
    who, names, second = [], [], ask_mb is not None
    if ask_mb:
        try:
            who = performers(name, ask_mb)
            credits = [c for s in songs + albums for c in s["performers"]]
            names = [w["name"] for w in who] + (confirm(name, credits, ask_mb) if credits else [])
        except Exception:
            who, names, second = [], [], False
    songs, albums = weigh(songs, names, name), weigh(albums, names, name)
    who, holds = weigh_performers(who, songs + albums)
    return {"songs": songs[:25], "albums": albums[:10], "performers": who[:15], "the_tag_means_this_music": holds, "second_catalogue": second}


def _days(a, b):
    import datetime
    try:
        return (datetime.date.fromisoformat(b[:10]) - datetime.date.fromisoformat(a[:10])).days
    except Exception:
        return 10 ** 6


def due(entry, day):
    return not entry or entry.get("rules") != RULES or entry.get("second_catalogue") is False or _days(entry.get("asked_on") or "", day) >= AGAIN_DAYS


def gather(store, dances, ask_wd, ask_mb, day, rep, budget=60, out_of_time=None):
    """store is changed in place. dances: [(slug, name, on the starting line)], only dances that may be taught."""
    todo = sorted((not ready, bool(store.get(slug)), slug, name) for slug, name, ready in dances if due(store.get(slug), day))
    silent, second_silent, memo = 0, 0, {}
    for _, _, slug, name in todo[:budget]:
        if out_of_time and out_of_time():
            rep.note("the stage reached its time for this run; the dances not asked about wait for another night")
            break
        key = _n(plain(name))
        if key not in memo:                                           # two pages of one dance are one question
            try:
                memo[key] = ask_about(name, ask_wd, ask_mb if second_silent < 3 else None)
            except Exception:
                rep.inc("a_catalogue_did_not_answer")
                silent += 1
                if silent >= 3:
                    rep.note("the open catalogues did not answer three times in a row: nothing was marked for the dances not asked about")
                    break
                continue
            silent = 0
            second_silent = 0 if memo[key]["second_catalogue"] else second_silent + 1
            if second_silent == 3:
                rep.note("the second catalogue did not answer three times in a row: the rest of this run keeps songs at the strength one catalogue gives, and these dances are asked again")
        if not memo[key]["second_catalogue"]:
            rep.inc("the_second_catalogue_did_not_answer")
        store[slug] = dict(memo[key], asked_on=day, rules=RULES, asked_as=plain(name))
        rep.inc("asked")
    known = [store[s] for s, _, _ in dances if s in store and store[s].get("rules") == RULES]
    strong = lambda v: [s for s in v["songs"] if s.get("strength") == 2]
    rep.inc("dances_that_may_be_taught", len(dances))
    rep.inc("asked_so_far", len(known))
    rep.inc("waiting_for_another_night", len(dances) - len(known))
    rep.inc("dances_with_a_song", sum(1 for v in known if strong(v)))
    rep.inc("dances_with_five_songs", sum(1 for v in known if len(strong(v)) >= 5))
    rep.inc("dances_with_ten_songs", sum(1 for v in known if len(strong(v)) >= 10))
    rep.inc("dances_with_three_performers", sum(1 for v in known if sum(1 for w in v["performers"] if w.get("strength")) >= 3))
    rep.inc("dances_whose_tag_is_not_shown_to_mean_their_music", sum(1 for v in known if v["performers"] and not v.get("the_tag_means_this_music")))
    rep.inc("dances_whose_music_has_another_name_or_none", sum(1 for v in known if not v["songs"] and not v["performers"]))
    rep.inc("songs_held_by_two_sources", sum(1 for v in known for s in v["songs"] if s.get("strength") == 2))
    rep.inc("songs_one_catalogue_files_under_the_style_alone", sum(1 for v in known for s in v["songs"] if s.get("strength") == 1))
    rep.inc("songs_kept_and_not_offered", sum(1 for v in known for s in v["songs"] if not s.get("strength")))
    rep.inc("albums_held_by_two_witnesses", sum(1 for v in known for s in v["albums"] if s.get("strength") == 2))
    return store


def run(budget=60, root=".", minutes=20):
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
        return get_json(MB + pathname + "?" + urllib.parse.urlencode(dict(params, fmt="json")), timeout=30, retries=3)

    began = time.time()
    gather(store, dances, ask_wd, ask_mb, today(), rep, budget, lambda: time.time() - began > minutes * 60)
    jsave(path, dict(store, _about="For each dance whose music carries its name: songs and albums that Wikidata files under the style, and performers that MusicBrainz users tagged with it. strength 2 (two_sources): two witnesses, named under witnesses: the work's performer is tagged with the style in MusicBrainz too (not by a stray tag), or the work's own title names the style. Only these are looked up and offered. strength 1: one catalogue, and the style is the work's only genre. strength 0: one genre of several. A performer: 2 made a work held through the tag; 1 carries a tag that two works show to mean this music; 0 the tag is not shown to mean this music, offered to nobody. Made by rule; nobody listened."))
    return rep.finish()
