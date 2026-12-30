"""The shelf of a teacher: every film put up by a teacher the library already holds, looked through for lessons (29 December 2026).

The owner, 29 December: the films of the video service are where most of what is known about dances lives, and there
are thousands of them to learn from; they are to be found, catalogued and learned from all the time.

Where it stood that day. The library watches films lawfully: the service's own model is given a public film by its
address, and 1,708 films had been watched that way, 1,157 of them lessons that teach their dance. The watcher may
watch a hundred lessons a night and was given about twenty. What was short was the finding. A lesson was found only by
a search of the service, one question a hundred units of the day's ten thousand, 25 dances a day, three lessons a dance
at most. And the search finds what the service ranks first (the list, X15.11: popularity stands in for worth).

What this does. A teacher whose lesson was watched and found to teach its dance has usually filmed more: other steps of
the same dance, other dances. The service's own interface lists everything a channel has put up, fifty films for one
unit. So the shelf of every such teacher is read, and a film is a candidate when its own title names a dance of the
library and a lesson, by the rule the lesson search uses for a title (`crawler.py`, rule 2) without its ratio of likes
to views. A candidate is shown nowhere: the study that watches lessons decides whether it teaches that dance
(`pedagogy.py`). A teacher few people watch is found this way as surely as a famous one.

What a name is worth, measured twice on 29 December. First on the titles of the 1,157 lessons held. By the search's
rule alone 239 titles named more than two dances: one name belongs to several dances ("rumba" to four), and a common
word is another name of a dance ("step" stood in 68 titles). Then the first run against the service (run 177: 25
shelves, 2,415 titles, 97 candidates kept) was read by name, and six of the 97 named a dance by an accident of letters:
"hair dance" inside "chair dance", "king tut" inside "breaking tutorial", "pateo" inside "zapateo", "step" in "a
step-by-step guide" to something that is no dance. So, as the rule now stands: a name stands in a title only as whole
words; a name inside a longer name that also stands there gives way; a name that stands in the titles of lessons of
eight other dances or more counts only as a dance's own name and only for a teacher held for that dance; a name
several dances share goes to the dance this teacher is held for, else to the dance of a country this teacher is held
for, else to the dance whose own name it is; and of two dances a title still names, the one named by a name no other
dance carries. Measured again on the 1,157 titles, the teacher known: the lesson's own dance and no other for 978,
another dance and not its own for 59 (many of them the library's own doubles), none for 95, more than two for 11. And
the measure that matters: of the 548 films the watcher found to be no lesson of their dance, the title would still
name 453. A title cannot tell; the watcher's verdict does.

What it keeps, and for how long. Of a channel: its address, the day its shelf was read, how far. Of a candidate: the
film's address, its title without a telephone number or an address for mail, the channel's name, its length. Nothing
is asked or counted of what people pressed or wrote under a film (`closed.py`). The service lets a copy of what its
interface gave stand thirty days before it is asked again or deleted: a channel's address is asked again every four
weeks, a waiting candidate's own facts after three, and what could not be asked again within four weeks is dropped.

Not known, and said in the record: how many of the candidates teach the dance their title names. The watcher's verdicts
on them are that measure, and the rule is tightened or kept by it.
"""
import glob
import os
import re

from .common import Report, jload, jsave, today

STATE = os.path.join("pipeline_state", "shelves.json")
RULES = 2                   # 29 December, after the first run was read by name: a name stands as whole words; a teacher's own dances and countries decide between dances
CHANNELS_A_RUN = 300        # shelves opened in one night: the first reading of every shelf takes three nights
PAGES_A_CHANNEL = 3         # fifty films a page: the newest 150 of a shelf in one night, the rest on later nights
TRIAL_CHANNELS, TRIAL_PAGES = 25, 2     # a run by hand
DEEPEST = 2000              # films of one shelf looked at, newest first; a longer shelf is cut there
AGAIN_DAYS = 28             # a finished shelf is looked at again for what is new; what could not be asked again by then is dropped
REFRESH_DAYS = 21           # a waiting candidate's own facts are asked again
WHOLE_AGAIN_DAYS = 84       # a shelf is read whole again: by then the candidates kept from the last reading have been watched
MOST_DANCES = 2             # a title that names more dances than this is a list of dances, not a lesson of one
COMMON = 8                  # a name that stands in the titles of lessons of this many other dances names no dance by itself
WAITING_A_DANCE = 8         # candidates kept waiting for one dance
A_TEACHER = 2               # of them from one teacher, while another teacher has one
MIN_SECONDS, MAX_SECONDS = 120, 3600
LEVEL_FIRST = {"beginner": 0, "general": 1, "intermediate": 2, "advanced": 3}


def the_search():
    """The lesson search's own module (`crawler.py`, at the repository's root): its rules for a name, a lesson and a level are used, not copied."""
    import sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)
    import crawler
    return crawler


def _days(a, b):
    import datetime
    try:
        return (datetime.date.fromisoformat(str(b)[:10]) - datetime.date.fromisoformat(str(a)[:10])).days
    except Exception:
        return 10 ** 6


def names_of(dances, native):
    """{slug: [names as the lesson search compares them]} for every dance a lesson may be looked for of."""
    crawler = the_search()
    out = {}
    for d in dances:
        if not isinstance(d, dict) or not d.get("slug") or not crawler.lessons_looked_for(d):
            continue
        own = ((native or {}).get(d["slug"]) or {}).get("names")
        own = own if isinstance(own, dict) and crawler.own_article(d, own) else {}       # the names of a wider article are not this dance's names
        names = [crawler.norm(d.get("name") or d["slug"])] + [crawler.norm(a) for a in d.get("aliases") or []] + [crawler.norm(v) for v in own.values()]
        names = list(dict.fromkeys(x for x in names if x and (len(x) >= 3 or crawler.UNSPACED.search(x))))
        if names:
            out[d["slug"]] = names
    return out


def stands_in(text, nm):
    """Does a name stand in a text as whole words? The lesson search asks only that a name of five letters or more be somewhere inside
    the text, and it could afford to: it had asked the service for that dance. On a shelf nobody asked for a dance, and the first run
    (29 December, read by name) showed what the looser rule finds: "hair dance" inside "chair dance", "king tut" inside "breaking
    tutorial", "ballo" inside a tag, "pateo" inside "zapateo". A name in a script written without spaces may stand anywhere."""
    if nm not in text:
        return False
    if the_search().UNSPACED.search(nm):
        return True
    return re.search(r"(?<!\w)" + re.escape(nm) + r"(?!\w)", text) is not None


def matched(text, names):
    """The longest of a dance's names that stands in a text; None when none does."""
    best = None
    for nm in names:
        if (best is None or len(nm) > len(best)) and stands_in(text, nm):
            best = nm
    return best


def common_names(held_titles, names, among=COMMON):
    """Names too common to name a dance by themselves: a name that stands in the titles of lessons of `among` other dances or more.
    Measured on the library's own watched lessons, not listed by hand: "step", "swing", "footwork" come out of the count."""
    crawler = the_search()
    seen = {}
    for slug, title in held_titles:
        t = crawler.norm(title)
        for s, ns in names.items():
            if s == slug:
                continue
            for nm in ns:
                if stands_in(t, nm):
                    seen.setdefault(nm, set()).add(slug)
    return {nm for nm, others in seen.items() if len(others) >= among}


def dances_named(title, names, primary=None, here=(), common=(), country=None):
    """The dances a title names; [] when the title names no lesson.
    A name inside a longer name that also stands there gives way ("rumba" inside "cuban rumba"). A name too common to name a dance by
    itself counts only when it is the dance's own name and this teacher is held for that dance ("step" is another name of stepping
    and stands in every "step by step"). When one name belongs to several dances: the one this teacher is held for; else the one of a
    country this teacher is held for a dance of; else the dance whose own name it is. When the title still names two dances: the one
    named by a name no other dance carries ("kopachka" beside "horo"); else the teacher's own dance; else the teacher's country. A film
    is studied for one dance, so a second dance that only shares a word with the title would spend the film."""
    crawler = the_search()
    if not title or not crawler.TUT_WORD.search(title):
        return []
    primary, country = primary or {}, country or {}
    lands = {country.get(s) for s in here if country.get(s)}
    t = crawler.norm(title)
    found = {}
    for s, ns in names.items():
        m = matched(t, ns)
        if m and (m not in common or (s in here and primary.get(s) == m)):
            found[s] = m
    found = {s: n for s, n in found.items() if not any(n != m and n in m for m in found.values())}

    def one_of(slugs, name=None):
        for rule in (lambda s: s in here, lambda s: country.get(s) in lands, lambda s: name is not None and primary.get(s) == name):
            got = [s for s in slugs if rule(s)]
            if len(got) == 1:
                return got
        return None

    by_name = {}
    for s, n in found.items():
        by_name.setdefault(n, []).append(s)
    out, own_name = [], []
    for n, slugs in by_name.items():
        if len(slugs) == 1:
            out += slugs
            own_name += slugs                       # a name no other dance carries: "kopachka" beside "horo", which three dances carry
        else:
            out += one_of(slugs, n) or []
    if len(out) == 2:
        out = (own_name if len(own_name) == 1 else None) or one_of(out) or out
    return sorted(out)


def level_of(title):
    crawler = the_search()
    low = str(title or "").lower()
    return next((nm for nm, rx in crawler.LEVELS if rx.search(low)), "general")


def why_not(m):
    """Why a film is no candidate by its own facts, None when it is one: the lesson search's rule for a film found by its title
    (`crawler.py`, rule 2), without the ratio of likes to views."""
    crawler = the_search()
    text = m["title"] + " " + m["channel"]
    if not (MIN_SECONDS <= m["seconds"] <= MAX_SECONDS):
        return "left_out_too_short_or_too_long"
    if not m["embeddable"] or m["privacy"] not in (None, "public"):
        return "left_out_may_not_be_shown_inside_a_page"
    if m["category"] == "10" or crawler.SONGHARD.search(text) or crawler.MOVIE.search(text):
        return "left_out_a_song_or_a_film"
    return None


def lessons_held(root="."):
    """{film id: slug} for every lesson the study watched and found to teach its dance; every film id the study has an answer for;
    and the titles of the lessons held, each with its dance. An answer is a verdict: the film teaches its dance, or it is no lesson
    of it. A watching that failed is no answer (30 December 2026: on the first night three films the provider could not serve were
    written as failed, counted here as watched, and left the waiting list for good)."""
    ok, seen, titles = {}, set(), []
    for path in sorted(glob.glob(os.path.join(root, "pedagogy", "videos", "*.json"))):
        rec = jload(path, {}) or {}
        yid = rec.get("youtube_id") or os.path.basename(path)[:-5]
        if rec.get("status") in ("ok", "not_a_lesson"):
            seen.add(yid)
        if rec.get("status") == "ok" and rec.get("slug"):
            ok[yid] = rec["slug"]
            titles.append((rec["slug"], str(rec.get("title") or "")))
    return ok, seen, titles


def share(waiting):
    """The film ids over every dance's share. WAITING_A_DANCE candidates are kept waiting for a dance: teachers take turns, and a
    lesson for beginners stands before an advanced one. Nothing in the order is a figure of the service: it goes by the title's own
    word for its level and by the film's address."""
    by_dance = {}
    for yid, w in waiting.items():
        for s in w.get("slugs") or []:
            by_dance.setdefault(s, []).append(yid)
    kept = set()
    for s, ids in by_dance.items():
        turn = {}
        for yid in sorted(ids, key=lambda y: (LEVEL_FIRST.get(waiting[y].get("level"), 1), y)):
            turn.setdefault(waiting[yid].get("channel_id") or "", []).append(yid)
        order = sorted((i // A_TEACHER, c, i, yid) for c, lst in turn.items() for i, yid in enumerate(lst))
        kept.update(y for _, _, _, y in order[:WAITING_A_DANCE])
    return set(waiting) - kept


def run(root=".", ask=None, trial=False):
    """`ask(path, params)` is the video service's own interface (hero_qc._api). A run by hand is a trial: fewer shelves, the same record."""
    crawler = the_search()
    from .closed import no_contact
    rep, day = Report("shelves"), today()
    if ask is None:
        from . import hero_qc
        ask = hero_qc._api
    P = lambda *a: os.path.join(root, *a)
    state = jload(P(STATE), {}) or {}
    if state.get("rules") != RULES:
        state = {"rules": RULES}
    channel_of, channels = state.setdefault("channel_of", {}), state.setdefault("channels", {})
    waiting, to_ask = state.setdefault("waiting", {}), state.setdefault("to_ask", {})
    held, answered, titles = lessons_held(root)
    listed = jload(P("dance_list.json"), []) or []
    names = names_of(listed, jload(P("native_names.json"), {}) or {})
    primary = {d["slug"]: crawler.norm(d.get("name") or d["slug"]) for d in listed if isinstance(d, dict) and d.get("slug")}
    country = {d["slug"]: str(d.get("country") or "").split(",")[0].strip().lower() for d in listed if isinstance(d, dict) and d.get("slug")}
    common = common_names(titles, names)
    found_by_search = {l.get("youtube_id") for v in (jload(P("tutorial_results.json"), {}) or {}).values() if isinstance(v, dict) for l in v.get("lessons") or [] if isinstance(l, dict)}
    rep.inc("lessons_held_that_teach_their_dance", len(held))
    rep.inc("dances_a_lesson_is_looked_for_of", len(names))
    rep.inc("names_too_common_to_name_a_dance_by_themselves", len(common))
    stopped = None

    def asked(path, params):
        nonlocal stopped
        if stopped:
            return None
        rep.inc("units_of_the_service_spent")
        try:
            return ask(path, params) or {}
        except Exception as e:                      # noqa: BLE001
            code = getattr(e, "code", None)
            if code in (400, 404) and path != "videos":
                return {"not_there": code}          # this shelf, or this place in it, is not there: the other shelves are still read
            stopped = "%s answered %s" % (path, code or type(e).__name__)   # the day's units are used up, or the service does not answer: the rest waits for another night
            return None

    def facts_of(ids):
        """A film's own facts, and the ids the service answered about (an id answered about and not given is a film that is gone)."""
        got, came = {}, set()
        for i in range(0, len(ids), 50):
            j = asked("videos", {"part": "snippet,contentDetails,status", "id": ",".join(ids[i:i + 50]), "maxResults": "50"})
            if j is None:
                break
            came.update(ids[i:i + 50])
            for it in j.get("items") or []:
                sn, cd, st = it.get("snippet") or {}, it.get("contentDetails") or {}, it.get("status") or {}
                got[it.get("id")] = {"title": str(sn.get("title") or ""), "channel": str(sn.get("channelTitle") or ""), "channel_id": sn.get("channelId") or "",
                                     "category": str(sn.get("categoryId") or ""), "seconds": crawler.isodur(cd.get("duration")),
                                     "embeddable": bool(st.get("embeddable")), "privacy": st.get("privacyStatus")}
        return got, came

    # 1. whose shelf: the channel of every lesson held, asked once and again every four weeks
    again_all = _days(state.get("channels_asked_on") or "", day) >= AGAIN_DAYS
    todo = sorted(held) if again_all else sorted(y for y in held if y not in channel_of)
    got, came = facts_of(todo)
    for y in todo:
        if y in came:
            m = got.get(y) or {}
            channel_of[y] = m.get("channel_id") or ""              # "": the film is gone
            if m.get("channel_id"):
                channels.setdefault(m["channel_id"], {})["name"] = no_contact(m["channel"])[:80]
    if again_all and not stopped:
        state["channels_asked_on"] = day
    for y in [y for y in channel_of if y not in held]:
        del channel_of[y]
    held_for = {}                                    # the dances each teacher is held for
    for y, cid in channel_of.items():
        if cid:
            held_for.setdefault(cid, set()).add(held[y])
    for cid in [c for c in channels if c not in held_for]:
        del channels[cid]
    for cid, c in channels.items():
        c["lessons_held"] = sum(1 for x in channel_of.values() if x == cid)
        if c.get("to_the_end") and _days(c.get("whole_on") or "", day) >= WHOLE_AGAIN_DAYS:     # read whole again
            c["to_the_end"], c["films_looked_at"] = False, 0
            c.pop("next", None)
    rep.inc("teachers_whose_lesson_is_held", len(channels))

    # 2. the shelves due tonight: never read first, then the ones not read to their end, then the oldest reading; a teacher with more lessons held first
    due = [cid for cid, c in channels.items() if not c.get("read_on") or not c.get("to_the_end") or _days(c["read_on"], day) >= AGAIN_DAYS]
    due.sort(key=lambda cid: (bool(channels[cid].get("read_on")), bool(channels[cid].get("to_the_end")), channels[cid].get("read_on") or "", -channels[cid]["lessons_held"], cid))
    rep.inc("shelves_due", len(due))
    new, looked, titled = {}, 0, 0
    for cid in due[:TRIAL_CHANNELS if trial else CHANNELS_A_RUN]:
        if stopped:
            break
        c = channels[cid]
        again = bool(c.get("to_the_end"))               # read to its end before: only what is new since is looked for, from the top
        if not c.get("uploads") or not c.get("next"):  # asked whenever a reading begins at the top of the shelf, so the address of the shelf is never older than four weeks
            j = asked("channels", {"part": "contentDetails", "id": cid})
            if j is None:
                break
            c["uploads"] = ((((j.get("items") or [{}])[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")) or ""
        if not c["uploads"]:
            c.update(read_on=day, to_the_end=True, whole_on=day)
            rep.inc("shelves_that_are_not_there")
            continue
        token, before = (None if again else c.get("next")), c.get("read_on") or ""
        count, cut = (0 if again else int(c.get("films_looked_at") or 0)), False
        for _ in range(TRIAL_PAGES if trial else PAGES_A_CHANNEL):
            params = {"part": "snippet,contentDetails", "playlistId": c["uploads"], "maxResults": "50"}
            if token:
                params["pageToken"] = token
            j = asked("playlistItems", params)
            if j is None:
                cut = True
                break
            if j.get("not_there"):
                token = None
                rep.inc("shelves_that_are_not_there")
                break
            items = j.get("items") or []
            for it in items:
                sn = it.get("snippet") or {}
                yid = (it.get("contentDetails") or {}).get("videoId") or ((sn.get("resourceId") or {}).get("videoId"))
                title = str(sn.get("title") or "")
                if not yid:
                    continue
                looked += 1
                if yid in waiting:
                    waiting[yid].update(seen_on=day, title=no_contact(title)[:140])
                    continue
                if yid in to_ask or yid in new:
                    continue
                slugs = dances_named(title, names, primary, held_for.get(cid, ()), common, country)
                if not slugs:
                    continue
                titled += 1
                if len(slugs) > MOST_DANCES:
                    rep.inc("titles_that_name_a_list_of_dances")
                    continue
                if yid in answered or yid in found_by_search:
                    rep.inc("already_watched_or_found_by_the_search")
                    continue
                new[yid] = {"slugs": slugs, "title": no_contact(title)[:140], "channel": c.get("name") or "", "channel_id": cid, "seen_on": day, "level": level_of(title)}
            count += len(items)
            token = j.get("nextPageToken")
            last = items[-1] if items else {}
            put_up = str((last.get("contentDetails") or {}).get("videoPublishedAt") or (last.get("snippet") or {}).get("publishedAt") or "")[:10]
            if not token or (again and put_up < before):          # a look for what is new ends at the first page that ends before the last reading
                break
        if cut:
            break
        c["read_on"] = day
        if not again:
            if token and count >= DEEPEST:
                token = None
                c["cut_at_its_newest"] = count
                rep.inc("shelves_cut_at_their_newest_%d" % DEEPEST)
            c["films_looked_at"], c["to_the_end"] = count, not token
            if token:
                c["next"] = token
            else:
                c.pop("next", None)
                c["whole_on"] = day
        rep.inc("shelves_read")
    rep.inc("films_looked_at", looked)
    rep.inc("titles_that_name_a_dance_and_a_lesson", titled)

    # 3. a candidate's own facts (its length, whether it may be shown inside a page, that it is no song and no film of a cinema);
    #    and the facts of the candidates that have waited three weeks, asked again
    to_ask.update(new)
    stale = sorted(y for y, w in waiting.items() if y not in answered and y not in to_ask and _days(w.get("seen_on") or "", day) >= REFRESH_DAYS)
    got, came = facts_of(sorted(to_ask) + stale)
    for yid in sorted(to_ask):
        if yid not in came:
            continue                                  # not answered tonight: asked on another night
        row, m = to_ask.pop(yid), got.get(yid)
        why = why_not(m) if m else "candidates_gone_from_the_service"
        if why:
            rep.inc(why)
            continue
        waiting[yid] = dict(row, title=no_contact(m["title"])[:140], channel=no_contact(m["channel"])[:80], seconds=m["seconds"], seen_on=day)
        rep.inc("new_candidates")
    for yid in stale:
        if yid not in came:
            continue
        m = got.get(yid)
        if not m or why_not(m):
            del waiting[yid]
            rep.inc("candidates_gone_or_changed_when_asked_again")
            continue
        waiting[yid].update(title=no_contact(m["title"])[:140], channel=no_contact(m["channel"])[:80], seconds=m["seconds"], seen_on=day)
        rep.inc("candidates_asked_again")

    # 4. what leaves: a film the study has since answered; a dance's candidates over its share; what could not be asked again within four weeks
    for store in (waiting, to_ask):
        for yid in [y for y, w in store.items() if y in answered or _days(w.get("seen_on") or "", day) > AGAIN_DAYS]:
            rep.inc("candidates_watched_since" if yid in answered else "candidates_dropped_after_four_weeks")
            del store[yid]
    for yid in share(waiting):
        del waiting[yid]
        rep.inc("candidates_over_a_dance_s_share")
    with_lesson = set(held.values())
    waiting_for = {s for w in waiting.values() for s in w["slugs"]}
    state["counts"] = {"on": day, "teachers": len(channels),
                       "shelves_read_at_least_once": sum(1 for c in channels.values() if c.get("read_on")),
                       "shelves_read_to_their_end": sum(1 for c in channels.values() if c.get("to_the_end")),
                       "candidates_waiting_for_the_study": len(waiting), "dances_they_are_for": len(waiting_for),
                       "of_them_dances_with_no_lesson_held": len(waiting_for - with_lesson)}
    state["_about"] = ("The shelves of the teachers whose lessons the library holds (pipeline/shelves.py): which were read and how far, and the films whose own title names "
                       "a dance of the library and a lesson. A candidate is shown nowhere until the study that watches lessons has watched it. Nothing here is asked or counted "
                       "of what people pressed or wrote under a film. What the video service gave is asked again within four weeks or dropped.")
    jsave(P(STATE), state)
    for k in ("candidates_waiting_for_the_study", "dances_they_are_for", "of_them_dances_with_no_lesson_held", "shelves_read_at_least_once", "shelves_read_to_their_end"):
        rep.inc(k, state["counts"][k])
    if stopped:
        rep.note("the shelves stopped early: %s; the rest waits for another night" % stopped)
    rep.note("shelves: %d teachers; %d shelves read tonight, %d films looked at; %d titles name a dance and a lesson; %d new candidates; waiting for the study: %d films for %d dances, %d of them dances with no lesson held"
             % (len(channels), rep.counters.get("shelves_read", 0), looked, titled, rep.counters.get("new_candidates", 0),
                len(waiting), len(waiting_for), len(waiting_for - with_lesson)))
    return rep.finish()
