"""Music written as notes, which a mentor may play by itself at any speed (29 December 2026).

The owner, 29 December: the mentor is to play the music itself, to hold the notes and the speed, to fit notes and
rhythm to the movement, to stay true to the music of the dance, and to harm nobody who made it. A famous recording stays
its owner's, and for it the library says where to hear it (`music.py`, `canon.py`). A free recording may be played
(`free_music.py`), and nobody has listened to one. A tune written as notes is a third kind: a player makes the sound
from the notes at any speed, and every beat and every bar is known without hearing anything.

The first place read is the collection of Irish music printed in Chicago in 1903, 1,850 tunes arranged by kind: double
jigs, slip jigs, reels, hornpipes. Volunteers wrote it out as notes between 1997 and 2000 (the O'Neill's Project). The
project's page says the book has been out of copyright for many years, that the writing-out is its contributors' and is
given under the GNU General Public License, that whoever uses it gives due credit to the transcribers, and that the
whole collection is not to be mirrored without asking. So this stage copies none of the notes. It reads them where a
copy stands in the open, checks each tune by arithmetic (`notation.py`: every bar holds what the metre says), and writes
numbers about each tune, the name of who wrote it out, and where its notes are.

A tune is joined to a dance when three things of different kinds meet: the book's own heading for the tune (a reel, a
hornpipe), the dance's own research naming that kind of tune, and the dance being of Ireland. The metre the dance's
research gives is a fourth thing that can refute: a kind whose metre the dance does not name is not joined.

What this does not know is written into every file: which of these tunes a dance's own teachers play, how fast, and how
a count of the dance sits on the bars. Nobody has heard a tune played from here. What is written about rights is a
reading of what public pages say, and is not legal advice.
"""
import os
import re

from . import notation as abc
from .common import Report, get_bytes, jload, jsave, today

NOT_TAUGHT = ("teaching_withheld", "story_ready_teaching_withheld", "not_published", "listed")

CONTRACT, TABLE_CONTRACT = "da_tunes_v0", "da_tune_table_v0"
COMMIT = "596c8ec7546a39449fe6d51da3a888436c631430"       # the copy read: frozen at one state of the repository that carries it
PLACE = "https://raw.githubusercontent.com/cuthbertLab/music21/" + COMMIT + "/music21/corpus/oneills1850/"
FILES = ("0701-0720", "0721-0730", "0731-0731", "0732-0758_bs", "0732-0758_mh", "0759-0810", "0811-0899", "0900-0950", "0951-0981", "0981-1000",
         "1001-1031", "1031-1115", "1116-1135_mh", "1116-1135_ml", "1136-1175", "1176-1275", "1276-1375", "1376-1475", "1476-1555", "1556-1576",
         "1556-1624", "1577-1624", "1625-1700", "1701-1780", "1710-1750")            # the files that hold the book's dance tunes, 701 to 1780
AGAIN_DAYS = 90                                            # the writing-out was finished in 2000: it is read again four times a year
FOLDER, INDEX, STATE = os.path.join("public", "catalog", "tunes"), os.path.join("public", "catalog", "tunes.json"), os.path.join("pipeline_state", "tunes.json")
OF = "of_ireland"

# The book's sections by the number of the tune. Checked on 29 December 2026 against the kind the transcribers wrote
# beside 893 tunes: inside these four sections one tune of them carries another kind (a slide among the double jigs).
SECTIONS = ((701, 1115, "double jig"), (1116, 1175, "slip jig"), (1176, 1555, "reel"), (1556, 1780, "hornpipe"))
SAID = {"jig": "double jig", "double jig": "double jig", "slipjig": "slip jig", "slip jig": "slip jig", "reel": "reel", "hornpipe": "hornpipe"}
KIND_METRES = {"double jig": {"6/8"}, "slip jig": {"9/8"}, "reel": {"2/4", "4/4", "2/2"}, "hornpipe": {"2/4", "4/4", "2/2"}}
KIND_WORDS = {"slip jig": r"\b(?:slip|hop)[- ]?jigs?\b", "double jig": r"\bjigs?\b", "reel": r"\breels?\b", "hornpipe": r"\bhornpipes?\b"}
OTHER_JIGS = r"\b(?:slip|hop|single)[- ]?jigs?\b"

RIGHTS = {"the_tunes": "printed in Chicago in 1903 in O'Neill's Music of Ireland; the page of the project that wrote them out says the book has been out of copyright for many years",
          "the_writing_out": "by the contributors to the O'Neill's Project, 1997 to 2000, who keep its copyright and give it under the GNU General Public License, version 2 or any later one",
          "asked_of_whoever_uses_it": "due credit to the transcribers; the whole collection is not mirrored without asking the one who keeps it",
          "what_this_library_does": "reads the notes where a copy stands in the open, copies none of them, and publishes numbers about each tune, who wrote it out, and where its notes are",
          "what_a_player_does": "takes the notes of one tune from where they stand, plays them, and names the transcriber and the project",
          "read_on_the_pages": ["https://trillian.mit.edu/~jc/music/book/ONeills/_1850/Copyright.html", "https://trillian.mit.edu/~jc/music/book/ONeills/_1850/"],
          "read_by_a_session_on": "2026-12-29", "this_is": "a reading of what public pages say, not legal advice"}
WHAT = ("Tunes written as notes that a mentor may play by itself in a lesson of this dance, at any speed. A tune is here because the book of 1903 prints it under a kind of tune "
        "that this dance's own research names, and the dance is of Ireland. Every bar of every tune listed holds what its metre says: the notes were read and added up. "
        "The notes themselves are not in this file: beside each kind is the file of its tunes, and in that file, beside each tune, where its notes stand. Nobody has heard one played from here.")
TABLE_WHAT = ("The tunes of one kind from O'Neill's Music of Ireland (Chicago, 1903), with what the notes of each say about themselves: the metre, the beats in a bar, the bars of each part, "
              "the upbeat. Only tunes in which every bar adds up to its metre are listed. The notes are not here: `the_notes_are_at` and the tune's `file` give the address, and in that file "
              "the tune is the one whose line X: carries its number.")


def kind_of(number):
    return next((k for a, b, k in SECTIONS if a <= number <= b), None)


CREDIT = re.compile(r"(?i)transcri(?:bed|ption)\s*b[ye]\s*([A-Za-z][A-Za-z.' ]*)")


def credit(lines):
    """The name of whoever wrote the tune out, from the tune's own lines, with no address of theirs. None where no line names a person."""
    for z in lines:
        m = CREDIT.search(re.sub(r"\S*@\S*", " ", str(z or "").replace('"', " ")))
        name = re.sub(r"\s+", " ", m.group(1).replace(".", ". ")).strip(" .'") if m else ""
        if len(name) >= 4:
            return " ".join(w.capitalize() if w.isupper() and len(w) > 2 else w for w in name.split())
    return None


def credits(names):
    """{name as written: name to print or None}. A name cut short is given whole where the collection writes it whole more often; a name the
    collection writes fewer than three times is as likely a slip of the keys as a person, and the project's contributors are named in its place."""
    seen = {}
    for n in names:
        if n:
            seen[n] = seen.get(n, 0) + 1
    out = {}
    for n, c in seen.items():
        longer = [m for m, k in seen.items() if m != n and k > c and len(n) >= 8 and m.startswith(n)]
        whole = max(longer, key=lambda m: seen[m]) if longer else n
        out[n] = whole if seen[whole] + (c if whole != n else 0) >= 3 else None
    return out


def title(t):
    """The tune's name as a reader would say it: 'Greencastle Hornpipe., The' is The Greencastle Hornpipe."""
    s = re.sub(r"\s+", " ", str(t or "")).strip().strip(".").strip()
    m = re.match(r"^(.*?)\.?,\s*(The|A|An)\.?$", s, flags=re.I)
    if m:
        s = m.group(2).capitalize() + " " + m.group(1).strip()
    if s.isupper():
        s = " ".join(w.capitalize() for w in s.split())
        s = re.sub(r"\bO'([a-z])", lambda x: "O'" + x.group(1).upper(), s)
    return s[:90]


def _plain(s):
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9/ ]", " ", str(s or "").lower().replace("'", "").replace("\u2019", ""))).strip() + " "


def _key(s):
    """A tune's name for finding it in a text: no article, no signs."""
    return re.sub(r"^(?:the|a|an) ", "", _plain(title(s)).strip())


def table(texts):
    """{kind: [tunes]} and what was counted, from the files' texts {name: text}. A number written out twice keeps the reading that adds up."""
    counts = {"tunes_in_the_book's_dance_sections": sum(b - a + 1 for a, b, _ in SECTIONS), "written_out": 0, "written_out_twice": 0,
              "every_bar_adds_up": 0, "a_bar_does_not_add_up": 0, "the_transcriber_names_another_kind": 0, "not_read": 0}
    best = {}
    for name in sorted(texts):
        for t in abc.tunes_in(texts[name]):
            n = int(t["fields"]["X"])
            kind = kind_of(n)
            if not kind:
                continue
            r = abc.read(t)
            f = t["fields"]
            said = SAID.get(re.sub(r"\s+", " ", str(f.get("R") or "").strip().lower()), None if not str(f.get("R") or "").strip() else "other")
            rec = {"number": n, "title": title(f.get("T")), "kind": kind, "said": said, "file": name + ".abc", "key": str(f.get("K") or "").strip()[:14] or None,
                   "written_out_by": credit([v for k, v in t.get("lines") or [] if k == "Z"]), "read": r}
            old = best.get(n)
            counts["written_out_twice"] += 1 if old else 0
            if not old or (not old["read"].get("adds_up") and r.get("adds_up")):
                best[n] = rec
    kinds = {k: [] for _, _, k in SECTIONS}
    whole = credits([rec["written_out_by"] for rec in best.values()])
    for n in sorted(best):
        rec = best[n]
        rec["written_out_by"] = whole.get(rec["written_out_by"])
        r = rec["read"]
        counts["written_out"] += 1
        if r.get("not_read"):
            counts["not_read"] += 1
        elif rec["said"] not in (None, rec["kind"]):
            counts["the_transcriber_names_another_kind"] += 1
        elif not r.get("adds_up") or not r.get("parts"):
            counts["a_bar_does_not_add_up"] += 1
        else:
            counts["every_bar_adds_up"] += 1
            kinds[rec["kind"]].append({"number": n, "title": rec["title"], "metre": r["metre"], "beats_in_a_bar": r["beats_in_a_bar"], "key": rec["key"],
                                       "parts_in_bars": r["parts"], "parts_marked_to_repeat": r["parts_marked_to_repeat"],
                                       "bars_once_through": r["bars_once_through"], "bars_with_the_repeats": r["bars_with_the_repeats"],
                                       "upbeat_in_beats": r["upbeat_in_beats"], "notes": r["notes"], "written_out_by": rec["written_out_by"], "file": rec["file"]})
    return kinds, counts


def metres_in(text):
    """The metres a text names: {'6/8', '4/4'}. Common time and cut time are named by their numbers."""
    t = _plain(text)
    out = {"%d/%d" % (int(a), int(b)) for a, b in re.findall(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])", t) if int(b) in (2, 4, 8, 16) and 1 < int(a) <= 12}
    if " common time " in t:
        out.add("4/4")
    if " cut time " in t:
        out.add("2/2")
    return out


def tie(doc):
    """What joins a dance to kinds of tune, from its own research: {'of_ireland', 'kinds': {kind: metre agrees (True, False, None)}, 'metres', 'text'}."""
    card, prof = doc.get("card") or {}, doc.get("profile") or {}
    mp, secs = prof.get("music_profile") or {}, prof.get("sections") or {}
    music = " ".join(str(x) for x in (mp.get("meter"), mp.get("rhythm_pattern"), mp.get("musical_form"), secs.get("music_and_instruments")) if x and "not described" not in str(x).lower())
    text = _plain(str(doc.get("name") or "") + " . " + music)
    metres = metres_in(str(mp.get("meter") or "") + " " + str(secs.get("music_and_instruments") or ""))
    named = {}
    for kind, pat in KIND_WORDS.items():
        where = re.sub(OTHER_JIGS, " ", text) if kind == "double jig" else text
        if re.search(pat, where):
            named[kind] = bool(metres & KIND_METRES[kind]) if metres else None
    return {"of_ireland": " ireland " in _plain(card.get("country")), "country": str(card.get("country") or "").strip()[:60], "kinds": named, "metres": sorted(metres), "text": _plain(music)}


def dance_file(slug, name, t, kinds, day):
    """One dance's file, or None when no kind of tune is joined to it."""
    joined = [k for k, agrees in t["kinds"].items() if agrees is not False and kinds.get(k)]
    if not (t["of_ireland"] and joined):
        return None
    slugs = lambda k: k.replace(" ", "-")
    named = []
    for k in kinds:
        for tune in kinds[k]:
            key = _key(tune["title"])
            if len(key) >= 10 and len(key.split()) >= 2 and " " + key + " " in t["text"]:
                named.append({"title": tune["title"], "number": tune["number"], "kind": k, "file": "tunes/%s/%s.json" % (OF, slugs(k))})
    rows = [{"kind": k, "tunes": len(kinds[k]), "metres_of_the_tunes": {m: sum(1 for x in kinds[k] if x["metre"] == m) for m in sorted({x["metre"] for x in kinds[k]})},
             "the_dance's_own_metre_agrees": t["kinds"][k], "file": "tunes/%s/%s.json" % (OF, slugs(k))} for k in sorted(joined)]
    missing = ["which of these tunes this dance's own teachers play: the tunes are joined by their kind" + ("" if not named else ", except those its research names")]
    if any(r["the_dance's_own_metre_agrees"] is None for r in rows):
        missing.append("whether the metre agrees: this dance's research gives no metre to set against the tunes'")
    missing += ["how fast to play: notes carry no speed of their own; where two witnesses hold the dance's speed it is in its inner film",
                "how a count of the dance sits on the bars of a tune: which bar and which beat is the one",
                "the sound of the dance's own instruments and players: a player makes the sound from the notes, and nobody has heard it"]
    return {"contract": CONTRACT, "slug": slug, "name": name, "updated": day, "what_this_is": WHAT,
            "why_these_tunes": {"the_dance_is_of": t["country"], "its_own_research_names": sorted(t["kinds"]), "the_metres_its_research_gives": t["metres"],
                                "kinds_left_out_because_the_metre_differs": sorted(k for k, a in t["kinds"].items() if a is False)},
            "kinds": rows, "tunes": sum(r["tunes"] for r in rows), "tunes_its_own_research_names": named,
            "a_player_needs": "the file of a kind, one tune of it, and the notes from the address beside the tune; then any speed, with every beat and every bar known from the metre",
            "rights": RIGHTS, "played_to_a_learner": 0, "not_known_yet": missing}


def _days(a, b):
    import datetime
    try:
        return (datetime.date.fromisoformat(str(b)[:10]) - datetime.date.fromisoformat(str(a)[:10])).days
    except Exception:
        return 10 ** 6


def run(root=".", fetch=None):
    from . import restriction
    from .near import load_docs
    rep, day = Report("tunes"), today()
    P = lambda *a: os.path.join(root, *a)
    slugs = lambda k: k.replace(" ", "-")
    state = jload(P(STATE), {}) or {}
    files = {k: P(FOLDER, OF, slugs(k) + ".json") for _, _, k in SECTIONS}
    have = {k: (jload(path, {}) or {}).get("tunes") for k, path in files.items()}
    kinds, counts = (have, state.get("counts") or {}) if all(isinstance(v, list) for v in have.values()) else (None, {})
    if kinds is None or state.get("place") != PLACE or _days(state.get("read_on") or "", day) >= AGAIN_DAYS:
        texts = {}
        for name in FILES:
            try:
                body, _ = (fetch or get_bytes)(PLACE + name + ".abc")
                texts[name] = body.decode("utf-8", "replace") if isinstance(body, (bytes, bytearray)) else str(body)
            except Exception:
                rep.inc("files_the_place_did_not_give")
        if len(texts) < len(FILES):
            rep.note("the place of the notes gave %d of %d files: nothing was changed" % (len(texts), len(FILES)) + ("" if kinds else "; no tune is held yet"))
            if kinds is None:
                return rep.finish()
        else:
            kinds, counts = table(texts)
            for k, path in files.items():
                before = jload(path, None)
                doc = {"contract": TABLE_CONTRACT, "kind": k, "of": "Ireland", "updated": day, "what_this_is": TABLE_WHAT, "the_notes_are_at": PLACE,
                       "the_book": "O'Neill's Music of Ireland, Chicago, 1903", "rights": RIGHTS, "tunes": kinds[k]}
                if not isinstance(before, dict) or dict(before, updated=None) != dict(doc, updated=None):
                    jsave(path, doc)
                    rep.inc("tables_written")
            state = {"read_on": day, "place": PLACE, "files": len(FILES), "counts": counts}
            jsave(P(STATE), state)
            rep.inc("files_read", len(texts))
    for k, v in counts.items():
        rep.inc(k, v)
    styles = (jload(P("public", "catalog", "dances.app.json"), {}) or {}).get("styles") or {}
    held = {s for s, v in styles.items() if isinstance(v, dict) and v.get(restriction.HELD)}       # the door's own word for a withheld dance, beside the list's state
    dances = {s: d for s, d in load_docs(root).items() if d.get("profile") and d.get("state") and d.get("state") not in NOT_TAUGHT and s not in held
              and not (d.get("card") or {}).get("_is_sacred")}       # music for a lesson is teaching: none is joined to a dance whose teaching is withheld
    index, made = {}, set()
    rep.inc("dances_that_may_be_taught", len(dances))
    for slug in sorted(dances):
        d = dances[slug]
        t = tie(d)
        rep.inc("dances_of_ireland", 1 if t["of_ireland"] else 0)
        if t["of_ireland"] and t["kinds"]:
            rep.inc("of_them_whose_research_names_a_kind_of_tune")
        doc = dance_file(slug, d.get("name") or slug.replace("-", " "), t, kinds, day)
        if not doc:
            continue
        path = P(FOLDER, slug + ".json")
        before = jload(path, None)
        if not isinstance(before, dict) or dict(before, updated=None) != dict(doc, updated=None):
            jsave(path, doc)                    # a file whose content did not change keeps its day
            rep.inc("files_written")
        made.add(slug)
        index[slug] = {"name": doc["name"], "kinds": [r["kind"] for r in doc["kinds"]], "tunes": doc["tunes"],
                       "the_metre_agrees_for_every_kind": all(r["the_dance's_own_metre_agrees"] is True for r in doc["kinds"]),
                       "tunes_its_own_research_names": len(doc["tunes_its_own_research_names"])}
        rep.inc("dances_with_tunes_written_as_notes")
        rep.inc("of_them_the_metre_agrees_for_every_kind", 1 if index[slug]["the_metre_agrees_for_every_kind"] else 0)
        rep.inc("tunes_a_dance's_own_research_names", index[slug]["tunes_its_own_research_names"])
    if os.path.isdir(P(FOLDER)):
        for name in os.listdir(P(FOLDER)):       # a dance that left the list, or whose teaching is now withheld, keeps no file
            if name.endswith(".json") and name[:-5] not in made:
                os.remove(P(FOLDER, name))
                rep.inc("files_of_dances_that_left_removed")
    rep.inc("played_to_a_learner", 0)
    jsave(P(INDEX), {"contract": CONTRACT, "updated": day, "what_this_is": WHAT, "file": "tunes/{slug}.json", "rights": RIGHTS, "read_on": state.get("read_on"),
                     "the_tunes": {k: {"tunes": len(v), "file": "tunes/%s/%s.json" % (OF, slugs(k))} for k, v in kinds.items()}, "counts": counts, "dances": index})
    rep.note("tunes written as notes: %d of the book's %d dance tunes were written out, and every bar adds up in %d (%s); joined to %d dances of %d of Ireland; a dance's own research names %d of the tunes; played to a learner: 0"
             % (counts.get("written_out", 0), counts.get("tunes_in_the_book's_dance_sections", 0), counts.get("every_bar_adds_up", 0),
                ", ".join("%s %d" % (k, len(v)) for k, v in kinds.items()), len(index), rep.counters.get("dances_of_ireland", 0), rep.counters.get("tunes_a_dance's_own_research_names", 0)))
    return rep.finish()
