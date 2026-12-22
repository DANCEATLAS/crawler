"""Near, survival, films and the bundle: made by rule from the door's files; only `films` asks a service, and here it is a fake one."""
import json
import os
import tempfile
import unittest

from . import bundle, films, near, survival


def doc(slug, name, state="active_ready", country="Dominican Republic", how="Lead-and-follow partner connection", tempo="100-160 bpm", instruments=("Requinto (lead guitar)", "Bongos", "Güira"),
        connections=(), tutorials=(), lessons=(), difficulty="beginner", sacred=False, profile=True, related=()):
    card = {"name": name, "country": country, "region": "Caribbean", "family": "latin-caribbean", "tagline": name + " in one line.", "insight": "Why " + name + " matters.", "aliases": [],
            "hero_video_youtube_id": "hero-" + slug, "video_stack": [{"youtube_id": "hero-" + slug}, {"youtube_id": "alt-" + slug}], "tutorials": list(tutorials), "images": [{"url": "https://example.org/" + slug + ".jpg"}],
            "_is_sacred": sacred, "related_slugs": list(related)}
    prof = {"teaching": {"basic_steps": ["Step left on count 1", "Close on count 2", "Step left on count 3", "Tap on count 4"], "rhythm": "four beats"},
            "movement_profile": {"partnering": how, "difficulty": difficulty, "what_to_avoid": "Stiff knees."}, "music_profile": {"meter": "4/4", "tempo_bpm": tempo, "instruments": list(instruments)},
            "episode_brief": {"logline": "A third way to open."}, "connections": list(connections), "sections": {"occasions_and_meaning": "Danced at family celebrations."}, "tradition_status": "living"} if profile else {}
    return {"slug": slug, "name": name, "state": state, "note": "Not reviewed by a person.", "card": card, "profile": prof, "lessons": list(lessons)}


LESSON = {"youtube_id": "les-1", "title": "Bachata for beginners", "level": "beginner", "steps": [{"name": "Side basic", "counts": "1-2-3-tap"}, {"name": "Turn", "counts": "null"}], "what_hinders": ["No spoken count."],
          "parts": [{"seconds": 0, "segment": "intro", "note": "hello"}, {"seconds": 11, "segment": "full_demo", "note": "the whole step"}, {"seconds": 95, "segment": "breakdown", "note": "slowly"}, {"seconds": 110, "segment": "mistakes", "note": "stepping on four"}]}
TUTORIAL = {"youtube_id": "les-1", "title": "Bachata for beginners", "level": "beginner"}
DOCS = {"bachata": doc("bachata", "Bachata", connections=[{"name": "Bolero", "relation": "parent"}, {"name": "Merengue", "relation": "influence"}, {"name": "Macedonian oro", "relation": "related"}], tutorials=[TUTORIAL], lessons=[LESSON]),
        "merengue": doc("merengue", "Merengue", instruments=("Tambora", "Güira"), tempo="120-160 bpm", connections=[{"name": "Macedonian Oro", "relation": "related"}]),
        "bolero": doc("bolero", "Bolero", state="listed", country="Cuba", profile=False),
        "salsa": doc("salsa", "Salsa", state="building", country="Cuba", instruments=("Congas",), connections=[{"name": "Son cubano", "relation": "parent"}, {"name": "Kathak", "relation": "contrast"}]),
        "son-cubano": doc("son-cubano", "Son cubano", state="building", country="Cuba", instruments=("Tres",)),
        "kathak": doc("kathak", "Kathak", state="listed", country="India", profile=False),
        "kathak-india": doc("kathak-india", "Kathak", country="India", how="None; a solo dance", instruments=("Tabla",), tempo="60-80 bpm", difficulty="advanced"),
        "gumboot": doc("gumboot", "Gumboot", state="listed", country="South Africa", profile=False),
        "gumboot-dance": doc("gumboot-dance", "Gumboot dance", state="building", country="South Africa", instruments=("Boots",)),
        "rite": doc("rite", "A rite", state="story_ready_teaching_withheld", sacred=True),
        "quiet": doc("quiet", "Quiet", state="building", country="Nowhere", how="not described in sources", instruments=("Drum",), tempo="", difficulty="not described in sources")}


class Near(unittest.TestCase):
    def test_a_named_link_and_a_measured_link_carry_their_reasons(self):
        n, _ = near.compute(DOCS)
        row = {r["slug"]: r for r in n["bachata"]["near"]}["merengue"]
        self.assertEqual(row["why"][:2], ["one influenced the other", "same country"])
        self.assertTrue(any(w.startswith("shared instruments: guira") for w in row["why"]))
        self.assertTrue(row["ready"])
        self.assertGreaterEqual(row["score"], 4)
        self.assertIn("one influenced the other", {r["slug"]: r for r in n["merengue"]["near"]}["bachata"]["why"])
        self.assertIn("Salsa grew out of it", {r["slug"]: r for r in n["salsa"]["near"]}["son-cubano"]["why"])
        self.assertIn("it grew out of Son cubano", {r["slug"]: r for r in n["son-cubano"]["near"]}["salsa"]["why"])
        self.assertEqual(n["bachata"]["named"][0], {"name": "Bolero", "relation": "parent", "slug": "bolero", "state": "listed"})

    def test_reading_the_names_shows_what_is_missing(self):
        n, missing = near.compute(DOCS)
        self.assertEqual(missing["named_and_never_researched"], [{"slug": "bolero", "name": "Bolero", "named_by": 1}])      # and not kathak: its other page is researched
        self.assertEqual(missing["named_and_not_on_the_list"], [{"name": "Macedonian oro", "named_by": 2}])
        self.assertEqual(missing["pages_that_look_like_one_dance"], [[{"slug": "gumboot", "state": "listed"}, {"slug": "gumboot-dance", "state": "building"}],
                                                                     [{"slug": "kathak", "state": "listed"}, {"slug": "kathak-india", "state": "active_ready"}]])
        self.assertEqual(n["salsa"]["named"][1]["slug"], "kathak-india")             # of two pages with one name, the researched one

    def test_a_dance_that_is_not_taught_is_never_a_next_dance_and_has_no_entry_measure(self):
        n, _ = near.compute(DOCS)
        self.assertFalse({r["slug"] for v in n.values() for r in v["near"]} & {"rite", "bolero", "kathak"})
        self.assertIsNone(n["rite"]["entry"])
        self.assertNotIn("bolero", n)
        self.assertIsNone(n["quiet"]["entry"])                                       # nothing is known of it: no measure, not a low one

    def test_the_entry_measure_says_why(self):
        n, _ = near.compute(DOCS)
        e = n["bachata"]["entry"]
        self.assertEqual(e["score"], 25 + 5 + 15 + 10 + 15 + 10)
        self.assertEqual(e["because"][:2], ["its profile says of its difficulty: beginner", "its music can be as slow as 100 beats a minute"])
        self.assertIn("a lesson is made for beginners", e["because"])
        self.assertIn("not tested with learners", e["measure"])
        self.assertEqual(n["kathak-india"]["entry"]["because"][:2], ["its profile says of its difficulty: advanced", "no partner is needed"])

    def test_how_a_dance_is_danced_is_read_by_whole_words_and_left_open_when_the_profile_says_both(self):
        how = lambda p, f=None: near.how_danced({"partnering": p, "formation_and_space": f})
        self.assertEqual(how("Lead-and-follow; the man establishes pace.", "Couple, line, or square formations."), "pair")
        self.assertEqual(how("Closed position, man leads, woman follows."), "pair")
        self.assertEqual(how("Not a partner dance; performed individually within a group."), "no_partner")
        self.assertEqual(how("None; purely individualistic solo dance", "Solo, with no partner interaction necessary"), "alone")
        self.assertEqual(how("none", "solo, no physical contact"), "alone")
        self.assertEqual(how("Belt hold connecting adjacent dancers in a continuous line."), "group")
        self.assertEqual(how("not described in sources", "Two rows with men on one side and women on the other"), "group")
        self.assertEqual(how("Facing a partner, but no physical contact required."), "pair")
        self.assertEqual(how("Lead and follower connect via open-handed holds."), "pair")
        self.assertIsNone(how("Can be danced as a group line or adapted for couples/partners."))
        self.assertIsNone(how("not described in sources", "linear geometry found in adavu technique"))
        self.assertIsNone(how("Continuous physical contact, exchanging body weight.", "often inside a circle"))
        self.assertIsNone(how(None, None))


class Survival(unittest.TestCase):
    def test_the_clock_starts_once_and_a_thing_that_goes_is_marked_with_the_day(self):
        st = {}
        per, n = survival.update(st, DOCS, {"bachata": {"offer": True, "recordings": [{"status": "found", "catalogue": {"id": "rec-1"}}, {"status": "not_found"}]}}, "2026-12-02")
        self.assertEqual(st["started"], "2026-12-02")
        self.assertEqual(per["bachata"]["film"]["held"], 2)
        self.assertEqual(per["bachata"]["lesson"], {"held": 1, "oldest_since": "2026-12-02"})
        self.assertEqual(per["bachata"]["recording"]["held"], 1)
        self.assertEqual(n["lost"], 0)
        later = dict(DOCS, bachata=doc("bachata", "Bachata", tutorials=[]))
        per, n = survival.update(st, later, {}, "2026-12-09")
        self.assertEqual(st["started"], "2026-12-02")
        self.assertEqual(st["items"]["lesson:bachata:les-1"], {"first": "2026-12-02", "lost": "2026-12-09"})
        self.assertEqual(n["lost"], 2)                                 # the lesson and the recording
        per, n = survival.update(st, DOCS, {}, "2026-12-20")
        self.assertEqual(st["items"]["lesson:bachata:les-1"], {"first": "2026-12-02", "back": "2026-12-20"})
        self.assertEqual(per["bachata"]["film"]["oldest_since"], "2026-12-02")


class Refusal(Exception):
    def __init__(self, code, full):
        super().__init__("refused")
        self.code, self.full = code, full


class Rep:
    def __init__(self):
        self.counters, self.notes = {}, []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)


DESCRIPTION = "Learn bachata with us!\n0:00 Intro\n0:39 Basic step\n2:10 Common mistakes\n(3:05) Practice with music\nSong: La Bachata 3:41\nhttps://example.org"


class Films(unittest.TestCase):
    def test_the_chapters_a_teacher_marked_each_with_its_end_and_a_kind_by_fixed_words(self):
        self.assertEqual(films.chapters(DESCRIPTION, 300),                                                          # the song's length at the end of a line is not a chapter
                         [{"s": 0, "e": 39, "kind": "intro", "title": "Intro"}, {"s": 39, "e": 130, "kind": "basic", "title": "Basic step"},
                          {"s": 130, "e": 185, "kind": "mistakes", "title": "Common mistakes"}, {"s": 185, "e": 300, "kind": "practice", "title": "Practice with music"}])
        self.assertEqual([(c["s"], c["title"]) for c in films.chapters("Intro - 0:00\nEl paso básico 1:20\n", 200)], [(0, "Intro"), (80, "El paso básico")])
        self.assertEqual(films.chapters("Intro - 0:00\nEl paso básico 1:20\n", 200)[1]["kind"], "basic")
        self.assertEqual(films.chapters("Songs:\n3:41 La Bachata\n2:58 Propuesta Indecente\n", 600), [])        # lengths of songs, not rising: not chapters
        self.assertEqual(films.chapters("See 2:30 for the turn.\nOnly one: 0:10 here", 300), [])
        self.assertEqual(films.chapters("0:00 Intro\n9:00 Late", 300), [])                                       # a chapter after the film's end
        self.assertEqual([films.kind_of(t) for t in ("Cross Body Lead with Turn Steps", "Demo with music", "Practice with music", "First 16 Counts", "Jazz Walks")], ["other", "demo", "practice", "count", "other"])

    def test_comments_become_counts_and_moments_and_nothing_else(self):
        got = films.counted(["I can't get the turn at 2:10, too fast", "Finally it clicked at 2:12!", "2:11 helped me so much", "nice video", "I can't wait to try this, you work hard! 9:59"], 300)
        self.assertEqual(got, {"comments": 5, "stuck": 1, "clicked": 2, "words": {"can t get the": 1, "helped me": 1, "i can t get": 1, "it clicked": 1, "too fast": 1},
                               "moments": [{"s": 130, "n": 3, "stuck": 1, "clicked": 2}]})          # "can't wait" and "work hard" are praise, not a learner who is stuck

    def test_a_film_that_is_gone_is_marked_with_the_day_and_nothing_is_asked_twice_within_three_weeks(self):
        asked = []

        def ask(path, params):
            asked.append((path, params.get("id") or params.get("videoId")))
            if path == "videos":
                return {"items": [{"id": i, "snippet": {"publishedAt": "2019-05-02T10:00:00Z", "description": DESCRIPTION}, "contentDetails": {"duration": "PT5M"}, "status": {"embeddable": True}} for i in params["id"].split(",") if i != "hero-gone"]}
            if params["videoId"] == "les-closed":
                raise Refusal(403, '{"error": {"errors": [{"reason": "commentsDisabled"}]}}')
            return {"items": [{"snippet": {"topLevelComment": {"snippet": {"textDisplay": t}}}} for t in ("Finally got it at 0:45", "0:47 is where it made sense")]}

        ids = {"les-1": {"lesson": True, "ready": True}, "les-closed": {"lesson": True, "ready": False}, "hero-gone": {"lesson": False, "ready": False}}
        store, rep = {"left-the-door": {"read_on": "2026-11-30", "there": True}}, Rep()
        films.check(store, ids, ask, "2026-12-02", rep)
        self.assertEqual(asked, [("videos", "les-1,hero-gone,les-closed")])       # the films' own facts in one question; no comment is asked for (closed on 22 December 2026, pipeline/closed.py)
        self.assertEqual(store["hero-gone"], {"read_on": "2026-12-02", "rules": films.RULES, "there": False, "gone_since": "2026-12-02"})
        self.assertEqual((store["les-1"]["published"], store["les-1"]["seconds"], store["les-1"]["embeddable"], len(store["les-1"]["chapters"])), ("2019-05-02", 300, True, 4))
        for film in ("les-1", "les-closed"):
            for key in ("comments", "clicked", "stuck", "moments", "comments_read_on"):
                self.assertNotIn(key, store[film])
        self.assertEqual(rep.counters["lessons_whose_comments_wait_unread"], 2)
        self.assertNotIn("left-the-door", store)
        self.assertEqual((rep.counters["gone_and_still_in_the_door"], rep.counters["three_years_old_or_more"], rep.counters["with_chapters"]), (1, 2, 2))
        self.assertNotIn("Finally", json.dumps(store))                               # no comment is kept
        films.check(store, ids, ask, "2026-12-10", Rep())
        self.assertEqual(len(asked), 1)
        films.check(store, ids, ask, "2026-12-23", Rep())
        self.assertEqual(len(asked), 2)
        self.assertEqual(store["hero-gone"]["gone_since"], "2026-12-02")
        store["les-1"]["rules"] = films.RULES - 1                                                                 # read under older words: read again
        films.check(store, ids, ask, "2026-12-24", Rep())
        self.assertEqual(asked[2:], [("videos", "les-1")])

    def test_a_hero_that_is_gone_goes_to_the_front_of_the_hero_check_once(self):
        from . import hero_qc
        hq = {"gone": {"checked_at": "2026-11-20T10:00:00Z"}, "looked-since": {"checked_at": "2026-12-03T10:00:00Z"}, "fine": {"checked_at": "2026-11-20T10:00:00Z"}}
        heroes = {s: {"hero_video_youtube_id": "v-" + s} for s in hq}
        gone = {"there": False, "gone_since": "2026-12-02"}
        self.assertEqual(hero_qc.requeue_gone(hq, heroes, {"v-gone": gone, "v-looked-since": gone, "v-fine": {"there": True}}), 1)
        self.assertEqual([hq[s]["checked_at"][:10] for s in ("gone", "looked-since", "fine")], ["", "2026-12-03", "2026-11-20"])

    def test_when_the_days_units_are_used_up_nothing_is_marked(self):
        def ask(path, params):
            raise Refusal(403, '{"error": {"errors": [{"reason": "quotaExceeded"}]}}')

        store, rep = {}, Rep()
        films.check(store, {"les-1": {"lesson": True, "ready": True}}, ask, "2026-12-02", rep)
        self.assertEqual(store, {})
        self.assertEqual(rep.counters["waiting_for_another_night"], 1)
        self.assertIn("used up", rep.notes[0])


class Bundle(unittest.TestCase):
    FILMS = {"les-1": {"there": True, "published": "2019-05-02", "seconds": 300, "comments": 40, "stuck": 3, "clicked": 9,
                       "chapters": [{"s": 0, "e": 39, "kind": "intro", "title": "Intro"}, {"s": 39, "e": 130, "kind": "basic", "title": "Basic step"}, {"s": 130, "e": 200, "kind": "other", "title": "Right turn"},
                                    {"s": 200, "e": 300, "kind": "other", "title": "Hammerlock"}],
                       "moments": [{"s": 130, "n": 3, "stuck": 1, "clicked": 2}, {"s": 20, "n": 1, "stuck": 0, "clicked": 0}]}, "hero-bachata": {"there": True, "published": "2015-01-09", "seconds": 200}}
    STUDIES = {"les-1": {"common_mistakes": ["Stepping on four"], "cues": ["Tap, do not step"], "metaphors": [], "safety": None}}

    def test_only_a_dance_on_the_line_gets_one_and_it_is_small(self):
        st = {}
        survival.update(st, DOCS, {}, "2026-12-02")
        music = {"bachata": {"offer": True, "recordings": [{"status": "found", "named_in_sources": True, "catalogue": {"id": "rec-1", "title": "Bachata rosa", "artist": "Juan Luis Guerra"}, "listen": {"search": {"spotify": "https://open.spotify.com/search/x"}}}]},
                 "merengue": {"offer": False, "recordings": [{"status": "found", "catalogue": {"id": "r", "title": "t", "artist": "a"}}]}}
        canon = {"bachata": {"songs": [{"title": "Obsesión", "performers": ["Aventura"], "year": "2001", "two_sources": True, "strength": 2}, {"title": "A pop hit", "performers": ["Somebody"], "year": "2020", "strength": 0}],
                             "albums": [{"title": "An album of several genres", "performers": ["Somebody"], "strength": 0}], "performers": [{"name": "Aventura", "mbid": "a1", "tagged": 2, "strength": 2}, {"name": "Somebody with the tag", "mbid": "a9", "tagged": 1, "strength": 0}]}}
        b = bundle.build(DOCS, near.compute(DOCS)[0], music, st, self.FILMS, self.STUDIES, canon)
        self.assertEqual(sorted(b), ["bachata", "kathak-india", "merengue"])
        x = b["bachata"]
        self.assertEqual(len(x["open_with"]), 3)
        self.assertEqual([(m["what"], m["start"], m["end"], m.get("part_ends"), m["from"]) for m in x["show"]],
                         [("demo", 11, 51, 95, "the lesson study"), ("basic", 39, 79, 130, "the teacher's chapters"), ("breakdown", 95, 110, None, "the lesson study"),
                          ("mistakes", 110, 150, None, "the lesson study"), ("learners_point_here", 130, 170, None, "comments, counted")])
        self.assertEqual(x["lesson_map"], {"youtube_id": "les-1", "from": "the teacher's chapters", "parts": [{"start": 39, "end": 130, "title": "Basic step"}, {"start": 130, "end": 200, "title": "Right turn"},
                                                                                                      {"start": 200, "end": 300, "title": "Hammerlock"}]})
        self.assertNotIn("lesson_map", b["merengue"])
        self.assertEqual(x["core"]["counted_steps_from_lessons"], [{"name": "Side basic", "counts": "1-2-3-tap", "from_lesson": "les-1"}])
        self.assertEqual((x["teach"]["what_goes_wrong"], x["teach"]["what_teachers_say"], x["teach"]["care"]), (["Stepping on four"], ["Tap, do not step"], []))
        self.assertEqual(x["watch"]["lessons"], [{"youtube_id": "les-1", "title": "Bachata for beginners", "level": "beginner", "published": "2019-05-02", "minutes": 5, "hinders": "No spoken count.",
                                                  "learners": {"comments_read": 40, "say_they_are_stuck": 3, "say_it_fell_into_place": 9}}])
        self.assertEqual(x["watch"]["film_published"], "2015-01-09")
        self.assertEqual(x["hear"][0]["artist"], "Juan Luis Guerra")
        self.assertEqual(b["merengue"]["hear"], [])
        self.assertEqual((x["discover"]["performers"], x["discover"]["songs"]), (["Aventura"], [{"title": "Obsesión", "by": "Aventura", "year": "2001", "two_sources": True}]))
        self.assertEqual(b["merengue"]["discover"]["songs"], [])
        self.assertEqual((x["discover"]["albums"], x["hear"][0]["named_by"], x["hear"][0]["two_sources"]), ([], "the dance's research", None))      # a song the style is one genre of is offered to nobody
        self.assertEqual(x["held"]["film"], {"held": 2, "oldest_since": "2026-12-02"})
        self.assertEqual(x["held"]["clock_started"], "2026-12-02")
        self.assertEqual((x["next"]["near"][0]["slug"], x["next"]["near"][0]["ready"]), ("merengue", True))
        self.assertLess(len(json.dumps(x, ensure_ascii=False).encode()), 7000)

    def test_a_lesson_the_service_no_longer_knows_is_not_shown(self):
        b = bundle.build(DOCS, {}, {}, {}, {"les-1": {"there": False, "gone_since": "2026-12-01"}}, {})
        self.assertEqual(b["bachata"]["show"], [])
        self.assertIs(b["bachata"]["watch"]["lessons"][0]["there"], False)

    def test_a_file_is_rewritten_only_when_what_it_says_changed(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "b", "x.json")
            self.assertTrue(near.save_if_changed(p, {"a": 1}, "2026-12-02"))
            self.assertFalse(near.save_if_changed(p, {"a": 1}, "2026-12-03"))
            with open(p, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["updated"], "2026-12-02")
            self.assertTrue(near.save_if_changed(p, {"a": 2}, "2026-12-04"))


if __name__ == "__main__":
    unittest.main()
