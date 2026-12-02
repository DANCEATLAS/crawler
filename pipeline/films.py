"""What each film says about itself, and what its learners point to (2 December 2026).

Asked from the video service's own interface, with the keys the pipeline already holds; a night costs a few hundred of
the ten thousand free units a key gets each day, and when the day's units are used up the rest waits for another night.

For every film and lesson the door holds: the day it was published, its length, whether it is still there and may be
shown inside a page, and the chapters its teacher marked in the description (start, end, and a kind by fixed words:
the basic step, the count, common mistakes, practice). For lessons, of the comments read: how many say, by fixed
words, that the learner is stuck and how many that it fell into place, and the moments, in seconds, that comments
point to. These are counts: no comment and no name is kept, and a count by fixed words is not a reading.

Every film is asked about again within three weeks, so nothing here is older than the service lets a copy be.
"""
import re

from .music import _n

AGAIN_DAYS = 20          # a film's own facts are asked again after this many days
STAMP = re.compile(r"(?<![\d:])(?:(\d{1,2}):)?(\d{1,2}):(\d{2})(?![\d:])")
EDGE = " \t-–—:|.·•*#()[]>"
KINDS = (("mistakes", ("mistake", "mistakes", "error", "errors", "errores", "erros", "erreurs", "fix", "fixes", "avoid", "wrong", "problem", "problems", "troubleshooting")),
         ("count", ("count", "counts", "counting", "timing", "rhythm", "ritmo", "tiempo", "tiempos", "musicality", "beat", "beats", "rythme", "compas")),
         ("warmup", ("warm", "warmup", "stretch", "stretching", "calentamiento", "aquecimento", "echauffement")),
         ("basic", ("basic", "basics", "basico", "basicos", "basica", "base", "fundamental", "fundamentals", "footwork", "step", "steps", "paso", "pasos", "passo", "passos", "pas")),
         ("breakdown", ("breakdown", "break", "slow", "slowly", "slower", "explanation", "explained", "technique", "tutorial", "lento", "despacio", "explicacion", "tecnica")),
         ("practice", ("practice", "practise", "drill", "drills", "music", "musica", "musique", "follow", "along", "combo", "combination", "routine", "choreography", "coreografia", "full", "together", "practica", "pratica")),
         ("demo", ("demo", "demonstration", "performance", "showcase", "demostracion")),
         ("intro", ("intro", "introduction", "welcome", "introduccion", "introducao", "bienvenidos", "bienvenue")),
         ("outro", ("outro", "recap", "summary", "subscribe", "thanks", "thank", "conclusion", "ending", "resumen", "despedida")))
# fixed words, whole words only, after lower case and accents removed; English, Spanish, Portuguese and French for now
STUCK = ("can t", "cant", "cannot", "too fast", "so fast", "hard", "difficult", "struggle", "struggling", "confused", "confusing", "lost", "don t get", "dont get", "don t understand",
         "two left feet", "embarrassed", "embarrassing", "shy", "awkward", "frustrated", "frustrating", "impossible", "trouble", "no rhythm", "no coordination", "uncoordinated", "keep messing",
         "no puedo", "dificil", "muy rapido", "me cuesta", "no entiendo", "me pierdo", "verguenza", "no me sale", "nao consigo", "muito rapido", "nao entendo", "vergonha",
         "je n arrive pas", "difficile", "trop vite", "trop rapide", "je ne comprends pas")
CLICKED = ("finally", "now i get", "now i understand", "i understand now", "clicked", "makes sense", "made sense", "so easy", "easy to follow", "easy to understand", "best explanation",
           "best tutorial", "best teacher", "helped me", "helps me", "helped a lot", "i learned", "i learnt", "i can do", "i did it", "got it", "well explained", "clear explanation", "so clear",
           "por fin", "ahora entiendo", "muy claro", "bien explicado", "aprendi", "me ayudo", "muy facil", "finalmente", "agora entendi", "bem explicado", "consegui", "muito facil",
           "enfin", "j ai compris", "bien explique", "tres clair", "j ai appris")


def _sec(m):
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))


def kind_of(title):
    t = " " + _n(title) + " "
    return next((k for k, words in KINDS if any(" " + w + " " in t for w in words)), "other")


def chapters(description, length=0):
    """The chapters a teacher marked: lines that open with a time (or all close with one), two at least, rising. Each
    with its end. A description that writes its times both ways is read the way most of its lines are written, so a
    song's length at the end of a line is not taken for a chapter."""
    opens, closes = [], []
    for line in str(description or "").splitlines():
        line = line.strip()
        found = [m for m in STAMP.finditer(line) if int(m.group(3)) < 60]
        if not found or len(line) > 120:
            continue
        if not line[:found[0].start()].strip(EDGE):
            m, title, rows = found[0], line[found[0].end():], opens          # "1:20 Basic step", "0:00 - 1:20 Intro"
        elif not line[found[-1].end():].strip(EDGE):
            m, title, rows = found[-1], line[:found[-1].start()], closes     # "Basic step 1:20"
        else:
            continue
        title = STAMP.sub(" ", title).strip(EDGE)
        if title:
            rows.append((_sec(m), " ".join(title.split())[:60]))
    rows = opens if len(opens) >= len(closes) else closes
    starts = [s for s, _ in rows]
    if len(rows) < 2 or starts != sorted(set(starts)) or (length and starts[-1] >= length):
        return []                                                  # a list of songs, or moments out of order: not chapters
    out = []
    for i, (s, title) in enumerate(rows):
        e = rows[i + 1][0] if i + 1 < len(rows) else (length or s + 60)
        out.append({"s": s, "e": e, "kind": kind_of(title), "title": title})
    return out


def counted(texts, length=0):
    """What a film's comments say, as counts by fixed words, and the moments they point to."""
    stuck = clicked = 0
    words, at = {}, {}
    for text in texts:
        t = " " + _n(text) + " "
        s_hit = [w for w in STUCK if " " + w + " " in t]
        c_hit = [w for w in CLICKED if " " + w + " " in t]
        stuck += bool(s_hit)
        clicked += bool(c_hit)
        for w in s_hit + c_hit:
            words[w] = words.get(w, 0) + 1
        for sec in {_sec(m) - _sec(m) % 5 for m in STAMP.finditer(str(text)) if int(m.group(3)) < 60}:
            if sec and (not length or sec < length):
                a = at.setdefault(sec, {"s": sec, "n": 0, "stuck": 0, "clicked": 0})
                a["n"] += 1
                a["stuck"] += bool(s_hit)
                a["clicked"] += bool(c_hit)
    return {"comments": len(texts), "stuck": stuck, "clicked": clicked, "words": dict(sorted(words.items(), key=lambda kv: (-kv[1], kv[0]))[:6]),
            "moments": sorted(at.values(), key=lambda a: (-a["n"], a["s"]))[:5]}


def held(docs):
    """film id -> {lesson: it is a lesson, ready: a dance on the starting line holds it}"""
    from .survival import held_now
    out = {}
    for doc in docs.values():
        now, ready = held_now(doc), doc.get("state") == "active_ready"
        for slot in ("film", "lesson"):
            for i in now[slot]:
                o = out.setdefault(i, {"lesson": False, "ready": False})
                o["lesson"] = o["lesson"] or slot == "lesson"
                o["ready"] = o["ready"] or ready
    return out


def _days(a, b):
    import datetime
    try:
        return (datetime.date.fromisoformat(b[:10]) - datetime.date.fromisoformat(a[:10])).days
    except Exception:
        return 10 ** 6


def refused(e):
    """Why the service refused, as one word of ours. Nothing of its answer is written anywhere."""
    full = str(getattr(e, "full", "") or getattr(e, "body", "") or "")
    code = getattr(e, "code", None)
    if "commentsDisabled" in full or "disabled comments" in full:
        return "closed"
    if code == 404 or "videoNotFound" in full:
        return "no_film"
    if code in (403, 429) and ("quota" in full.lower() or "ratelimit" in full.lower()):
        return "quota"
    return "silent"


def check(films, ids, ask, day, rep, budget=40, comments=250):
    """films is changed in place. ask(path, params) is the service; it raises when it refuses."""
    from .hero_qc import _isodur
    order = lambda i: (not ids[i]["ready"], bool(films.get(i)), (films.get(i) or {}).get("read_on") or "", i)
    due = sorted((i for i in ids if _days((films.get(i) or {}).get("read_on") or "", day) >= AGAIN_DAYS), key=order)
    silent = 0
    for n in range(0, min(len(due), budget * 50), 50):
        batch = due[n:n + 50]
        try:
            j = ask("videos", {"part": "snippet,contentDetails,status", "id": ",".join(batch), "maxResults": "50"})
        except Exception as e:
            why = refused(e)
            rep.inc("the_service_did_not_answer")
            if why == "quota":
                rep.note("the day's free units are used up: the films not asked about wait for another night")
                break
            silent += 1
            if silent >= 3:
                rep.note("the video service did not answer three times in a row: nothing was marked for the films not asked about")
                break
            continue
        silent = 0
        rep.inc("requests")
        got = {it.get("id"): it for it in (j or {}).get("items") or []}
        for i in batch:
            old, it = films.get(i) or {}, got.get(i)
            if it is None:                                         # the service knows no such film any more
                films[i] = {"read_on": day, "there": False, "gone_since": old.get("gone_since") or day}
                rep.inc("gone")
                continue
            sn, length = it.get("snippet") or {}, _isodur((it.get("contentDetails") or {}).get("duration"))
            rec = {k: v for k, v in old.items() if k in ("comments_read_on", "comments", "stuck", "clicked", "words", "moments")}
            rec.update({"read_on": day, "there": True, "published": str(sn.get("publishedAt") or "")[:10], "seconds": length, "embeddable": bool((it.get("status") or {}).get("embeddable")),
                        "chapters": chapters(sn.get("description"), length)})
            films[i] = rec
            rep.inc("asked")
    todo = sorted((i for i in ids if ids[i]["lesson"] and (films.get(i) or {}).get("there") and _days(films[i].get("comments_read_on") or "", day) >= AGAIN_DAYS),
                  key=lambda i: (not ids[i]["ready"], films[i].get("comments_read_on") or "", i))
    silent = 0
    for i in todo[:comments]:
        try:
            j = ask("commentThreads", {"part": "snippet", "videoId": i, "maxResults": "100", "order": "relevance", "textFormat": "plainText"})
        except Exception as e:
            why = refused(e)
            if why in ("closed", "no_film"):
                for k in ("stuck", "clicked", "words", "moments"):
                    films[i].pop(k, None)
                films[i].update({"comments_read_on": day, "comments": why})
                rep.inc("comments_" + why)
                silent = 0
                continue
            rep.inc("the_service_did_not_answer")
            if why == "quota":
                rep.note("the day's free units are used up: the comments not read wait for another night")
                break
            silent += 1
            if silent >= 3:
                rep.note("the video service did not answer three times in a row: nothing was marked for the comments not read")
                break
            continue
        silent = 0
        rep.inc("requests")
        texts = [str((((it.get("snippet") or {}).get("topLevelComment") or {}).get("snippet") or {}).get("textDisplay") or "") for it in (j or {}).get("items") or []]
        films[i].update(counted(texts, films[i].get("seconds") or 0), comments_read_on=day)
        rep.inc("comments_read_for")
    for gone in [i for i in films if i not in ids]:
        del films[gone]                                            # the door no longer holds it: its copy is not kept
    known = [films[i] for i in ids if i in films]
    rep.inc("films_the_door_holds", len(ids))
    rep.inc("known_so_far", len(known))
    rep.inc("waiting_for_another_night", len(ids) - len(known))
    rep.inc("gone_and_still_in_the_door", sum(1 for f in known if not f.get("there")))
    rep.inc("may_not_be_shown_inside_a_page", sum(1 for f in known if f.get("there") and not f.get("embeddable")))
    rep.inc("three_years_old_or_more", sum(1 for f in known if f.get("published") and _days(f["published"], day) >= 3 * 365))
    rep.inc("with_chapters", sum(1 for f in known if f.get("chapters")))
    rep.inc("lessons_with_comments_read", sum(1 for f in known if isinstance(f.get("comments"), int)))
    rep.inc("lessons_where_learners_point_to_a_moment", sum(1 for f in known if f.get("moments")))
    return films


def run(budget=40, comments=250, root="."):
    from .common import Report, load_state, save_state, today
    from .near import load_docs
    from . import hero_qc
    rep = Report("films")
    if not hero_qc.YT_KEYS:
        rep.note("no key for the video service in this run: nothing was asked and nothing was changed")
        rep.inc("no_key")
        return rep.finish()
    state = load_state("films.json", {}) or {}
    films = state.get("films") or {}
    check(films, held(load_docs(root)), hero_qc._api, today(), rep, budget, comments)
    save_state("films.json", {"_about": "What each film the door holds says about itself (published, length, still there, the teacher's chapters) and, for lessons, counts by fixed words of what its comments say and the moments they point to. No comment and no name is kept. Each film is asked about again within %d days." % AGAIN_DAYS, "films": films})
    return rep.finish()
