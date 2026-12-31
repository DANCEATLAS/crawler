"""The shelf of a teacher: read through the video service's own interface, a film is a candidate by its own title, and nothing is kept longer than the service lets a copy be."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from . import run as R, shelves as S


class Rep:
    def __init__(self, name=None):
        self.counters, self.notes = {}, []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)

    def finish(self):
        return {"counters": self.counters, "notes": self.notes}


DANCES = [{"slug": "odzemek", "name": "Odzemek", "country": "Slovakia", "aliases": ["Odzemok"]},
          {"slug": "verbunk", "name": "Verbunk", "country": "Czech Republic", "aliases": []},
          {"slug": "karicka", "name": "Karicka", "country": "Slovakia", "aliases": []},
          {"slug": "held-back", "name": "Heldback", "country": "Slovakia", "aliases": [], "ruled": "held"}]
SHELF = [("f-new", "Odzemok tutorial: the basic step"), ("f-held", "Odzemek lesson for beginners"), ("f-show", "Odzemek at the festival"),
         ("f-other", "Verbunk: how to dance it, step by step"), ("f-list", "Learn Odzemok, Verbunk and Karicka: tutorial"), ("f-long", "Verbunk tutorial, the whole course"),
         ("f-song", "Verbunk lesson (Official Video)"), ("f-closed", "Heldback tutorial"), ("f-mail", "Karicka tutorial - book at teacher@example.org")]
FACTS = {"f-long": 7200}


def world(root):
    P = lambda *a: os.path.join(root, *a)
    os.makedirs(P("pedagogy", "videos"))
    os.makedirs(P("pipeline_state"))
    json.dump(DANCES, open(P("dance_list.json"), "w"))
    json.dump({"odzemek": {"lessons": []}}, open(P("tutorial_results.json"), "w"))
    json.dump({"youtube_id": "f-held", "slug": "odzemek", "status": "ok"}, open(P("pedagogy", "videos", "f-held.json"), "w"))
    json.dump({"youtube_id": "f-not", "slug": "karicka", "status": "not_a_lesson"}, open(P("pedagogy", "videos", "f-not.json"), "w"))
    return P


def service(asked, pages=None, fail_at=None, gone=()):
    def ask(path, params):
        asked.append((path, dict(params)))
        if fail_at and len(asked) >= fail_at:
            raise OSError("quotaExceeded")
        if path == "videos":
            return {"items": [{"id": i, "snippet": {"channelId": "UC-teacher", "channelTitle": "A teacher of the hills", "title": dict(SHELF).get(i, ""), "categoryId": "26"},
                               "contentDetails": {"duration": "PT%dS" % FACTS.get(i, 300)}, "status": {"embeddable": True, "privacyStatus": "public"}}
                              for i in params["id"].split(",") if i != "f-not" and i not in gone]}
        if path == "channels":
            return {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU-teacher"}}}]}
        if path == "playlistItems":
            rows = (pages or {None: (SHELF, None)})[params.get("pageToken")]
            return {"items": [{"snippet": {"title": t}, "contentDetails": {"videoId": i, "videoPublishedAt": "2026-12-01T00:00:00Z"}} for i, t in rows[0]], "nextPageToken": rows[1]}
        raise AssertionError(path)
    return ask


class TheShelf(unittest.TestCase):
    def test_a_film_is_a_candidate_by_its_own_title_and_the_rest_of_the_shelf_is_left(self):
        with tempfile.TemporaryDirectory() as root, patch.object(S, "Report", Rep), patch.object(S, "today", return_value="2026-12-29"):
            P, asked = world(root), []
            got = S.run(root, ask=service(asked), trial=True)
            st = json.load(open(P(S.STATE), encoding="utf-8"))
            self.assertEqual([p for p, _ in asked], ["videos", "channels", "playlistItems", "videos"])         # whose shelf, where it is, the shelf itself, the candidates' own facts: four units
            self.assertTrue(all("statistics" not in q.get("part", "") for _, q in asked))                        # what people pressed under a film is not asked for
            self.assertEqual(sorted(st["waiting"]), ["f-mail", "f-new", "f-other"])
            self.assertEqual((st["waiting"]["f-new"]["slugs"], st["waiting"]["f-other"]["slugs"], st["waiting"]["f-new"]["seconds"], st["waiting"]["f-new"]["level"]), (["odzemek"], ["verbunk"], 300, "general"))
            self.assertNotIn("@", json.dumps(st))                                                                # a title is kept without an address for mail
            c = got["counters"]
            self.assertEqual((c["films_looked_at"], c["titles_that_name_a_dance_and_a_lesson"], c["titles_that_name_a_list_of_dances"], c["already_watched_or_found_by_the_search"]), (9, 7, 1, 1))     # seven titles name a dance and a lesson; the festival film and the dance held back do not
            self.assertEqual((c["left_out_too_short_or_too_long"], c["left_out_a_song_or_a_film"], c["new_candidates"]), (1, 1, 3))
            self.assertEqual((st["counts"]["teachers"], st["counts"]["dances_they_are_for"], st["counts"]["of_them_dances_with_no_lesson_held"], st["channels"]["UC-teacher"]["to_the_end"]), (1, 3, 2, True))
            kept = json.dumps({k: st[k] for k in ("channel_of", "channels", "waiting", "counts")})
            for word in ("likes", "views", "comment"):                                                           # nothing is kept or counted from likes, views or comments
                self.assertNotIn(word, kept)

    def test_a_dance_whose_lessons_are_not_looked_for_is_named_by_no_title(self):
        names = S.names_of(DANCES, {})
        self.assertNotIn("held-back", names)
        self.assertEqual(S.dances_named("Heldback tutorial", names), [])
        self.assertEqual(S.dances_named("Odzemok tutorial", names), ["odzemek"])
        self.assertEqual(S.dances_named("Odzemok at the festival", names), [])                                   # no word of a lesson in the title
        self.assertEqual(S.level_of("Verbunk for beginners"), "beginner")

    def test_a_shared_name_and_a_common_word_do_not_name_a_dance_by_themselves(self):
        # Measured on the library's own 1,157 watched lessons on 29 December 2026: by the lesson search's rule alone 239 titles named more
        # than two dances ("Learn 7 Rumba Steps" named four rumbas and "stepping"), and "step" named a dance in 68 titles.
        dances = [{"slug": "rumba", "name": "Rumba", "aliases": []}, {"slug": "cuban-rumba", "name": "Cuban rumba", "aliases": ["Rumba"]},
                  {"slug": "catalan-rumba", "name": "Catalan rumba", "aliases": ["Rumba"]}, {"slug": "stepping", "name": "Stepping", "aliases": ["Step"]}]
        names = S.names_of(dances, {})
        primary = {d["slug"]: d["name"].lower() for d in dances}
        self.assertEqual(S.dances_named("Learn 7 Rumba moves, tutorial", names, primary), ["rumba"])                 # the dance whose own name it is
        self.assertEqual(S.dances_named("Cuban Rumba tutorial", names, primary), ["cuban-rumba"])                    # the longer name wins over the name inside it
        two = {k: v for k, v in names.items() if k != "rumba"}
        self.assertEqual(S.dances_named("Rumba tutorial", two, primary), [])                                         # one name, two dances, neither its own: none
        self.assertEqual(S.dances_named("Rumba tutorial", two, primary, here={"catalan-rumba"}), ["catalan-rumba"])   # the one this teacher is held for
        held = [("d%d" % i, "Lesson %d: the basic step, tutorial" % i) for i in range(S.COMMON)]
        common = S.common_names(held, names)
        self.assertEqual(common, {"step"})                                                                           # counted from the lessons held, not listed by hand
        self.assertEqual(S.dances_named("Basic step tutorial", names, primary, common=common), [])
        self.assertEqual(S.dances_named("Basic step tutorial", names, primary, here={"stepping"}, common=common), [])    # another name of the dance, and common: for nobody
        swing = S.names_of([{"slug": "swing", "name": "Swing", "aliases": []}], {})
        self.assertEqual(S.dances_named("Swing tutorial", swing, {"swing": "swing"}, common={"swing"}), [])
        self.assertEqual(S.dances_named("Swing tutorial", swing, {"swing": "swing"}, here={"swing"}, common={"swing"}), ["swing"])   # the dance's own name, for a teacher held for it

    def test_a_name_stands_as_whole_words_and_a_teachers_own_field_decides_between_two_dances(self):
        # What the first run against the service showed when its 97 candidates were read by name (29 December 2026, run 177).
        dances = [{"slug": "khaleegy", "name": "Khaleegy", "aliases": ["Hair dance"], "country": "Gulf states"},
                  {"slug": "tutting", "name": "Tutting", "aliases": ["King Tut"], "country": "United States"},
                  {"slug": "pogo", "name": "Pogo", "aliases": ["pateo"], "country": "United Kingdom"},
                  {"slug": "kopacka", "name": "Kopachka", "aliases": [], "country": "North Macedonia"},
                  {"slug": "horo-bulgaria", "name": "Horo", "aliases": [], "country": "Bulgaria"},
                  {"slug": "hora-romania", "name": "Hora", "aliases": ["Horo"], "country": "Romania"},
                  {"slug": "pravo-horo", "name": "Pravo horo", "aliases": [], "country": "Bulgaria"},
                  {"slug": "straight-dance", "name": "Straight dance", "aliases": [], "country": "United States"},
                  {"slug": "daychovo", "name": "Daychovo", "aliases": [], "country": "Bulgaria"}]
        names = S.names_of(dances, {})
        primary = {d["slug"]: d["name"].lower() for d in dances}
        country = {d["slug"]: d["country"].lower() for d in dances}
        named = lambda title, here=(): S.dances_named(title, names, primary, here, (), country)
        self.assertEqual(named("Burlesque Chair Dance for Beginners"), [])                                           # "hair dance" inside "chair dance"
        self.assertEqual(named("Hair dance tutorial"), ["khaleegy"])
        self.assertEqual(named("Beginner Breaking Tutorial"), [])                                                    # "king tut" inside "breaking tutorial"
        self.assertEqual(named("Tutorial zapateo criollo"), [])                                                      # "pateo" inside "zapateo"
        self.assertTrue(S.stands_in("урок: право хоро!", "право хоро"))                                              # whole words in any alphabet
        self.assertFalse(S.stands_in("правохороводи", "право хоро"))
        bulgarian = {"daychovo"}                                                                                     # a teacher held for a dance of Bulgaria
        self.assertEqual(named("Horo tutorial", bulgarian), ["horo-bulgaria"])                                        # a shared name: the dance of the teacher's country
        self.assertEqual(named("Horo tutorial"), ["horo-bulgaria"])                                                  # nobody's country: the dance whose own name it is
        self.assertEqual(named("Kopachka horo tutorial", bulgarian), ["kopacka"])                                    # a name no other dance carries, before the shared one
        self.assertEqual(named("Pravo horo / Straight dance tutorial", bulgarian), ["pravo-horo"])                    # two such names: the teacher's country
        self.assertEqual(named("Pravo horo / Straight dance tutorial"), ["pravo-horo", "straight-dance"])            # nothing known of the teacher: both

    def test_a_long_shelf_is_read_over_several_nights_and_what_the_service_gave_is_asked_again_or_dropped(self):
        with tempfile.TemporaryDirectory() as root, patch.object(S, "Report", Rep):
            P, asked = world(root), []
            pages = {None: (SHELF[:3], "p2"), "p2": (SHELF[3:6], "p3"), "p3": (SHELF[6:], None)}
            def night(day, **kw):
                del asked[:]
                with patch.object(S, "today", return_value=day):
                    return S.run(root, ask=service(asked, pages, **kw), trial=True), json.load(open(P(S.STATE), encoding="utf-8"))
            _, st = night("2026-12-29")                                                                          # a trial reads two pages
            c = st["channels"]["UC-teacher"]
            self.assertEqual((c["next"], c["to_the_end"], c["films_looked_at"], sorted(st["waiting"])), ("p3", False, 6, ["f-new", "f-other"]))
            _, st = night("2026-12-30")
            c = st["channels"]["UC-teacher"]
            self.assertEqual((c["to_the_end"], c["films_looked_at"], c["whole_on"], "next" in c, sorted(st["waiting"])), (True, 9, "2026-12-30", False, ["f-mail", "f-new", "f-other"]))
            night("2026-12-31")
            self.assertEqual(asked, [])                                                                          # read to its end a day ago and nothing stale: nothing is asked
            got, st = night("2027-01-19")                                                                        # three weeks on: the facts of the two that waited longest are asked again
            self.assertEqual([(p, q["id"]) for p, q in asked], [("videos", "f-new,f-other")])
            self.assertEqual((got["counters"]["candidates_asked_again"], st["waiting"]["f-new"]["seen_on"], st["waiting"]["f-mail"]["seen_on"]), (2, "2027-01-19", "2026-12-30"))
            got, st = night("2027-01-28", gone=("f-mail",))                                                      # four weeks on: every channel's address, the top of the shelf, and a film that is gone leaves
            self.assertEqual([p for p, _ in asked], ["videos", "channels", "playlistItems", "videos"])
            self.assertEqual((sorted(st["waiting"]), got["counters"]["candidates_gone_or_changed_when_asked_again"], st["channels_asked_on"]), (["f-new", "f-other"], 1, "2027-01-28"))
            got, st = night("2027-03-01", fail_at=1)                                                             # the service does not answer for weeks: what could not be asked again is dropped
            self.assertEqual((st["waiting"], got["counters"]["candidates_dropped_after_four_weeks"]), ({}, 2))
            self.assertTrue(any("stopped early" in n for n in got["notes"]))
            _, st = night("2027-03-25")                                                                          # twelve weeks after it was read whole, the shelf is read whole again, its address asked first
            self.assertEqual((st["channels"]["UC-teacher"]["films_looked_at"], st["channels"]["UC-teacher"]["to_the_end"]), (6, False))
            self.assertEqual([p for p, _ in asked][:4], ["videos", "channels", "playlistItems", "playlistItems"])

    def test_a_shelf_that_is_not_there_does_not_stop_the_others_and_a_dance_keeps_only_its_share(self):
        class Gone(Exception):
            code = 404
        with tempfile.TemporaryDirectory() as root, patch.object(S, "Report", Rep), patch.object(S, "today", return_value="2026-12-29"):
            P, asked = world(root), []
            inner = service(asked)
            def ask(path, params):
                if path == "playlistItems":
                    asked.append((path, dict(params)))
                    raise Gone()
                return inner(path, params)
            got = S.run(root, ask=ask, trial=True)
            st = json.load(open(P(S.STATE)))
            self.assertEqual((got["counters"]["shelves_that_are_not_there"], got["counters"]["shelves_read"], st["channels"]["UC-teacher"]["to_the_end"]), (1, 1, True))
            self.assertFalse(any("stopped early" in n for n in got["notes"]))
        waiting = {"a%02d" % i: {"slugs": ["odzemek"], "channel_id": "UC-one", "level": "general"} for i in range(12)}
        waiting.update({"b1": {"slugs": ["odzemek"], "channel_id": "UC-two", "level": "advanced"}, "b2": {"slugs": ["odzemek"], "channel_id": "UC-two", "level": "beginner"},
                        "c1": {"slugs": ["odzemek", "verbunk"], "channel_id": "UC-one", "level": "general"}})
        over = S.share(waiting)
        kept = sorted(set(waiting) - over)
        self.assertEqual(len([y for y in kept if "odzemek" in waiting[y]["slugs"] and y != "c1"]), S.WAITING_A_DANCE)
        self.assertIn("b1", kept)                                                                                # the second teacher's films are kept though the first has twelve
        self.assertIn("b2", kept)
        self.assertIn("c1", kept)                                                                                # over one dance's share, kept for the other dance it names

    def test_a_film_the_study_has_watched_leaves_the_waiting_and_a_service_that_stops_is_said(self):
        with tempfile.TemporaryDirectory() as root, patch.object(S, "Report", Rep), patch.object(S, "today", return_value="2026-12-29"):
            P, asked = world(root), []
            S.run(root, ask=service(asked), trial=True)
            json.dump({"youtube_id": "f-new", "slug": "odzemek", "status": "ok"}, open(P("pedagogy", "videos", "f-new.json"), "w"))
            got = S.run(root, ask=service(asked), trial=True)
            self.assertNotIn("f-new", json.load(open(P(S.STATE)))["waiting"])
            self.assertEqual(got["counters"]["candidates_watched_since"], 1)
            json.dump({"youtube_id": "f-other", "slug": "verbunk", "status": "failed"}, open(P("pedagogy", "videos", "f-other.json"), "w"))
            got = S.run(root, ask=service(asked), trial=True)                                                    # a watching that failed is no answer: the film waits on
            self.assertIn("f-other", json.load(open(P(S.STATE)))["waiting"])
            self.assertIsNone(got["counters"].get("candidates_watched_since"))
        with tempfile.TemporaryDirectory() as root, patch.object(S, "Report", Rep), patch.object(S, "today", return_value="2026-12-29"):
            P, asked = world(root), []
            got = S.run(root, ask=service(asked, fail_at=3), trial=True)
            self.assertTrue(any("stopped early" in n and "OSError" in n for n in got["notes"]))                  # the kind of failure is said, never an address with a key in it
            self.assertFalse(json.load(open(P(S.STATE)))["channels"]["UC-teacher"].get("read_on"))              # a shelf that was not read is not marked read

    def test_the_watcher_takes_the_shelves_candidates_only_once_the_shelves_are_part_of_the_night(self):
        from . import pedagogy as PED
        before = os.getcwd()
        with tempfile.TemporaryDirectory() as root:
            P = world(root)
            json.dump({"odzemek": {"lessons": [{"youtube_id": "s-found", "title": "Odzemek lesson", "ratio": 0.5}]}}, open(P("tutorial_results.json"), "w"))
            json.dump({"rules": 1, "waiting": {"f-adv": {"slugs": ["verbunk"], "title": "Verbunk advanced tutorial", "channel": "A teacher", "level": "advanced"},
                                              "f-beg": {"slugs": ["verbunk"], "title": "Verbunk for beginners", "channel": "A teacher", "level": "beginner"},
                                              "f-two": {"slugs": ["odzemek", "karicka"], "title": "Odzemek and Karicka tutorial", "channel": "A teacher", "level": "general"},
                                              "f-not": {"slugs": ["karicka"], "title": "Karicka tutorial", "channel": "A teacher", "level": "general"},
                                              "f-closed": {"slugs": ["held-back"], "title": "Heldback tutorial", "channel": "A teacher", "level": "general"}}},
                      open(P("pipeline_state", "shelves.json"), "w"))
            os.chdir(root)
            try:
                with patch.object(R, "DAILY", [s for s in R.DAILY if s != "shelves"]):                           # while the shelves were a trial, its candidates were not watched
                    self.assertEqual(PED.shelf_candidates(), [])
                    self.assertEqual([(s, y) for s, y, _ in PED.pick_targets(100)], [("odzemek", "s-found")])
                got = PED.pick_targets(100)
                json.dump({"rules": 2, "waiting": {"f-pair": {"slugs": ["verbunk", "karicka"], "title": "Verbunk and Karicka tutorial", "channel": "A teacher", "level": "general"}}},
                          open(P("pipeline_state", "shelves.json"), "w"))
                pair = PED.pick_targets(100)
            finally:
                os.chdir(before)
            self.assertEqual(sorted(y for _, y, _ in pair), ["f-pair", "s-found"])                                   # a film whose title names two dances is studied once, not once for each
            # one film a dance a night: the search's own find before the shelf's; a lesson for beginners before an advanced one;
            # a film the study already answered (f-not) and a dance whose lessons are not looked for (held-back) are left
            self.assertEqual(sorted((s, y) for s, y, _ in got), [("karicka", "f-two"), ("odzemek", "s-found"), ("verbunk", "f-beg")])
            row = next(l for s, y, l in got if y == "f-beg")
            self.assertEqual((row["title"], row["channel"], row.get("ratio")), ("Verbunk for beginners", "A teacher", None))   # no figure of the viewers comes with it

    def test_the_watcher_s_order_is_made_of_what_the_library_holds_and_of_nothing_viewers_gave(self):
        # 31 December 2026: until this day a dance's own finds stood in the order of a figure made from comments, likes and views, the first four of a
        # dance's list were the only ones ever looked at, and a film from a teacher's shelf came after every find of the search.
        from . import pedagogy as PED
        before = os.getcwd()
        with tempfile.TemporaryDirectory() as root:
            P = world(root)
            json.dump({"odzemek": {"lessons": [{"youtube_id": "o-praised", "title": "Odzemek tutorial for advanced dancers", "level": "advanced", "pos": 40, "neg": 0, "ratio": 40.0},
                                               {"youtube_id": "o-held", "title": "Odzemek lesson", "level": "general", "ratio": 9.0},
                                               {"youtube_id": "o-plain", "title": "Odzemek lesson 2", "level": "general", "ratio": 0.25},
                                               {"youtube_id": "o-b", "title": "Odzemek lesson 3", "level": "general"}, {"youtube_id": "o-c", "title": "Odzemek lesson 4", "level": "general"},
                                               {"youtube_id": "o-first", "title": "Odzemek for beginners", "level": "beginner"}]},      # the sixth in the list: once never looked at
                       "karicka": {"lessons": [{"youtube_id": "k-praised", "title": "Karicka tutorial", "level": "general", "pos": 90, "neg": 1, "ratio": 45.0}]},
                       "verbunk": {"lessons": []}}, open(P("tutorial_results.json"), "w"))
            json.dump({"rules": 2, "waiting": {"v-shelf": {"slugs": ["verbunk"], "title": "Verbunk tutorial", "channel": "A teacher", "level": "general"},
                                              "k-shelf": {"slugs": ["karicka"], "title": "Karicka for beginners", "channel": "A teacher", "level": "beginner"}}},
                      open(P("pipeline_state", "shelves.json"), "w"))
            os.makedirs(P("pedagogy", "videos"), exist_ok=True)
            for yid, slug in (("o-held", "odzemek"), ("k-held1", "karicka"), ("k-held2", "karicka")):                      # lessons the library already holds that teach
                json.dump({"youtube_id": yid, "slug": slug, "status": "ok", "evidence_version": 2}, open(P("pedagogy", "videos", yid + ".json"), "w"))
            os.chdir(root)
            try:
                got = [(s, y) for s, y, _ in PED.pick_targets(100)]
                one = [(s, y) for s, y, _ in PED.pick_targets(1)]
            finally:
                os.chdir(before)
        # the dance that holds no lesson first, though its film is a shelf's and nobody praised it; then the dance that holds one; then the dance that holds two.
        # For one dance: the search's own find before the shelf's, and a lesson for beginners before any other, wherever it stood in the list.
        self.assertEqual(got, [("verbunk", "v-shelf"), ("odzemek", "o-first"), ("karicka", "k-praised")])
        self.assertEqual(one, [("verbunk", "v-shelf")])
        import inspect
        for word in ('"ratio"', "viewer_ratio", '"pos"', '"neg"'):
            self.assertNotIn(word, inspect.getsource(PED.pick_targets) + inspect.getsource(PED.analyse))                    # and a new study copies no such figure

    def test_a_film_no_watcher_answered_about_is_not_written_down_and_three_in_a_row_are_a_rest(self):
        # The first night the shelves fed the watcher (29 December 2026): the provider was overloaded for some minutes, three films in a row got no
        # answer, the stage stopped with 11 unwatched, and the three were recorded as failed readings.
        from unittest.mock import Mock
        from . import pedagogy as PED
        before = os.getcwd()
        with tempfile.TemporaryDirectory() as root:
            os.chdir(root)
            try:
                os.makedirs("pipeline_state")
                films = ["a", "b", "c", "d", "e"]
                served = {"a": "ok", "b": None, "c": None, "d": None, "e": "not_a_lesson"}       # b, c, d: no watcher answers the first time
                llm, asked = Mock(dry=False, gemini_key="k", unserved=0), []

                def analyse(slug, yid, lesson, name, llm_, about=""):
                    asked.append(yid)
                    status = served[yid] if asked.count(yid) == 1 else "ok"                         # asked again at the end of the list, the provider answers
                    if status is None:
                        llm.unserved += 1
                    return {"youtube_id": yid, "slug": slug, "status": status or "failed", "analysed_at": "2026-12-30T00:00:00Z", "extraction": {}}

                with patch.object(PED, "LLM", return_value=llm), patch.object(PED, "pick_targets", return_value=[("d-" + y, y, {"title": y}) for y in films]), \
                        patch.object(PED, "analyse", side_effect=analyse), patch.object(PED, "pick_step_targets", return_value=[]), \
                        patch.object(PED, "pick_performances", return_value=[]), patch.object(PED, "redecide", return_value=0), \
                        patch.object(PED.identity, "run_block"), patch.object(PED, "aggregate", return_value={}), patch.object(PED.time, "sleep") as slept:
                    got = PED.run(budget=5)
                c = got["counters"]
                self.assertEqual(asked, ["a", "b", "c", "d", "e", "b", "c", "d"])                    # after three in a row the watching rests and goes on; the three are asked once more
                self.assertEqual((c["video_no_watcher_answered"], c["rests_while_no_watcher_answered"], c.get("stopped_early"), slept.call_count), (3, 1, None, 1))
                self.assertEqual(sorted(os.listdir(os.path.join("pedagogy", "videos"))), ["a.json", "b.json", "c.json", "d.json", "e.json"])
                self.assertEqual(json.load(open(os.path.join("pedagogy", "videos", "b.json")))["status"], "ok")     # nothing was written of the unanswered asking
            finally:
                os.chdir(before)

    def test_the_shelves_are_read_every_night_after_the_nights_other_questions_to_the_service(self):
        self.assertIn("shelves", R.DAILY)                                                                        # since 29 December 2026, after runs 177 and 178 were read by name
        self.assertNotIn("shelves", R.BY_HAND)
        self.assertGreater(R.DAILY.index("shelves"), R.DAILY.index("films"))                                     # it takes what the others leave of the day's units
        self.assertGreater(R.DAILY.index("shelves"), R.DAILY.index("hero_qc"))
        self.assertGreater(R.DAILY.index("shelves"), R.DAILY.index("pedagogy"))                                  # a night's finds are watched the night after
        src = open(S.__file__, encoding="utf-8").read()
        self.assertNotIn("comment" + "Threads", src)                                                             # no comment is asked for
        self.assertNotIn("statistics", src)                                                                      # nor a count of likes or views


if __name__ == "__main__":
    unittest.main()
