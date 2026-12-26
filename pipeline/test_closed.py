"""What a public file never carries (pipeline/closed.py, 22 December 2026): offline tests.

No number in these tests is a real person's: the telephone numbers and the address are made up."""
import datetime as dt
import inspect
import json
import os
import tempfile
import unittest

import crawler
from . import build_catalog, closed, door, films, teaching
from .common import jload
from .test_door import LESSON, STYLES, library, read
from .test_foundation import TemporaryProject, record

DAY = dt.date(2026, 12, 22)
PHONE, PLUS, MAIL = "9876543210", "+30 691 234 5678", "someone@example.com"


class ATitle(unittest.TestCase):
    def test_a_telephone_number_and_an_address_are_taken_out(self):
        self.assertEqual(closed.no_contact(f"For Online Classes {PHONE} Learn Lavani dance Tutorial : 1"), "For Online Classes Learn Lavani dance Tutorial : 1")
        self.assertEqual(closed.no_contact(f"Zeibekiko lesson aptaliko {PLUS} {MAIL}"), "Zeibekiko lesson aptaliko")
        self.assertEqual(closed.no_contact(f"Dhemsa dance 2023 //band party ph-{PHONE}"), "Dhemsa dance 2023 //band party")
        self.assertEqual(closed.no_contact(f"Boliyan Malwai Giddha | Matru |\u260e\ufe0f{PHONE}"), "Boliyan Malwai Giddha | Matru")
        self.assertEqual(closed.no_contact(f"Wedding dance +37477 12 34 56 Lia"), "Wedding dance Lia")
        self.assertEqual(closed.no_contact(f"Write to {MAIL} for classes"), "Write to for classes")

    def test_a_date_a_year_and_a_count_stay(self):
        for title in ("2024-05-17 Rob & Emma Balboa Fundamentals Class Recap", "Mazurka - Noc na Kacine, 21.5.2016", "Top 10 JumpStyle / Hard Dance 2010 2011 2012 2013",
                      "Salsa basic step 1-2-3, 5-6-7", "Geommu (2019.11.02/KBS)", "Santa Tecla Tarragona (23-09-2018)", "Bachata in 4/4 at 120 bpm", "12345678 views"):
            self.assertEqual(closed.no_contact(title), title)
            self.assertFalse(closed.has_contact(title), title)

    def test_what_is_not_text_comes_back_as_it_came(self):
        self.assertIsNone(closed.no_contact(None))
        self.assertEqual(closed.no_contact(7), 7)
        self.assertEqual(closed.no_contact(""), "")
        self.assertFalse(closed.has_contact(None))

    def test_a_cleaned_title_is_clean(self):
        for title in (f"a {PHONE} b", f"{PLUS} only", f"{MAIL}", f"tel: {PHONE} / {MAIL}"):
            self.assertFalse(closed.has_contact(closed.no_contact(title)), title)


class ARow(unittest.TestCase):
    ROW = {"youtube_id": "x", "title": f"Lavani {PHONE}", "channel": "A teacher", "level": "beginner", "pos": 9, "neg": 1, "ratio": 4.5,
           "evidence": ["this finally made it click for me"], "lesson_status": "in_review"}

    def test_a_lesson_on_a_card_carries_nothing_from_comments(self):
        self.assertEqual(closed.card_lesson(self.ROW), {"youtube_id": "x", "title": "Lavani", "channel": "A teacher", "level": "beginner", "lesson_status": "in_review"})
        self.assertEqual(self.ROW["pos"], 9)                         # the row given is not changed
        self.assertEqual(closed.card_lesson("not a row"), "not a row")

    def test_a_film_of_the_stack_carries_no_score(self):
        self.assertEqual(closed.film({"youtube_id": "h", "role": "hero", "title": f"Chari folk dance {PHONE}", "viral_score": 110505, "crowd_score": 9}),
                         {"youtube_id": "h", "role": "hero", "title": "Chari folk dance"})

    def test_the_stored_search_is_cleaned_of_sentences_and_contacts_and_keeps_its_counts(self):
        store = {"lavani": {"status": "ok", "lessons": [dict(self.ROW), {"youtube_id": "y", "title": "Plain", "pos": 0, "neg": 0, "ratio": 0.5, "evidence": []}]}, "odd": "not a dict"}
        self.assertEqual(closed.sweep_lessons(store), 2)
        a, b = store["lavani"]["lessons"]
        self.assertEqual((a["title"], a["pos"], a["neg"], a["ratio"]), ("Lavani", 9, 1, 4.5))
        self.assertNotIn("evidence", a)
        self.assertNotIn("evidence", b)
        self.assertNotIn("click", json.dumps(store))
        self.assertEqual(closed.sweep_lessons(store), 0)             # a second sweep finds nothing to do

    def test_the_stored_films_are_cleaned_of_contacts(self):
        heroes = {"chari": {"hero_video_youtube_id": "h", "title": f"Chari {PHONE}", "video_stack": [{"youtube_id": "h", "title": f"Chari {PHONE}"}, {"youtube_id": "i", "title": "Chari at the fair, 21.5.2016"}]},
                  "none": {"status": "no_candidates"}, "odd": None}
        self.assertEqual(closed.sweep_stacks(heroes), 2)
        self.assertEqual(heroes["chari"]["title"], "Chari")
        self.assertEqual([v["title"] for v in heroes["chari"]["video_stack"]], ["Chari", "Chari at the fair, 21.5.2016"])
        self.assertEqual(closed.sweep_stacks(heroes), 0)


class WhatTheDoorMustNotHold(unittest.TestCase):
    def test_counted_in_a_file_as_it_was_written(self):
        doc = {"card": {"tutorials": [{"youtube_id": "a", "title": f"Lesson {PHONE}", "pos": 3}, {"youtube_id": "b", "title": "Plain", "evidence": ["a learner's sentence"]}],
                        "video_stack": [{"youtube_id": "h", "title": "Hero", "viral_score": 5}]},
               "lessons": [{"youtube_id": "a", "title": "Lesson", "evidence": [{"start_s": 3, "end_s": 9, "observation": "Shows the step."}]}]}
        self.assertEqual(closed.found(doc), {"contact": 1, "learners": 2, "scores": 1, "described": 0})

    def test_the_name_of_a_pictures_file_is_not_a_film_with_a_telephone_number(self):
        doc = {"profile": {"images": [{"title": "File:KOCIS Korea Morning Gukak 20140705 05 (14420489920).jpg", "url": "u"}], "footage": [{"title": "VID 20190817101112"}]}}
        self.assertEqual(closed.found(doc), {"contact": 0, "learners": 0, "scores": 0, "described": 0})

    def test_the_readers_own_moments_of_a_film_are_not_a_learners_sentence(self):
        doc = {"lessons": [{"youtube_id": "a", "title": "Lesson", "evidence": [{"start_s": 3, "end_s": 9}]}], "card": {"tutorials": [{"youtube_id": "a", "title": "Lesson", "level": "beginner"}]}}
        self.assertEqual(closed.found(doc), {"contact": 0, "learners": 0, "scores": 0, "described": 0})


class NoCommentIsAskedFor(unittest.TestCase):
    QUESTION = "comment" + "Threads"

    def test_the_three_places_that_asked_are_closed(self):
        self.assertEqual(crawler.comments("any", None), [])
        self.assertEqual(teaching.fetch_comments("any"), [])
        for fn in (crawler.comments, teaching.fetch_comments, films.check):
            src = inspect.getsource(fn)
            self.assertNotIn(self.QUESTION, src, fn.__name__)
        self.assertNotIn("api(", inspect.getsource(crawler.comments).split('"""')[-1])
        self.assertNotIn("_api(", inspect.getsource(teaching.fetch_comments).split('"""')[-1])

    def test_no_stage_names_the_question(self):
        here = os.path.dirname(os.path.abspath(__file__))
        named = []
        for name in sorted(os.listdir(here)):
            if name.endswith(".py") and not name.startswith("test_"):
                with open(os.path.join(here, name), encoding="utf-8") as f:
                    if self.QUESTION in f.read():
                        named.append(name)
        self.assertEqual(named, [])
        # the crawl keeps one line that names it: how a refusal of that question was read, in the function that asks any question
        with open(os.path.join(os.path.dirname(here), "crawler.py"), encoding="utf-8") as f:
            self.assertEqual(f.read().count(self.QUESTION), 1)

    def test_the_films_own_facts_are_still_asked_and_no_comment_with_them(self):
        asked = []

        def ask(path, params):
            asked.append(path)
            return {"items": [{"id": i, "snippet": {"publishedAt": "2019-05-02T10:00:00Z", "description": ""}, "contentDetails": {"duration": "PT5M"}, "status": {"embeddable": True}} for i in params["id"].split(",")]}

        class Rep:
            def __init__(self): self.counters = {}
            def inc(self, k, n=1): self.counters[k] = self.counters.get(k, 0) + n
            def note(self, *a): pass

        rep, store = Rep(), {}
        films.check(store, {"les-1": {"lesson": True, "ready": True}}, ask, "2026-12-22", rep)
        self.assertEqual(asked, ["videos"])
        self.assertEqual(rep.counters["lessons_whose_comments_wait_unread"], 1)
        self.assertNotIn("comments", store["les-1"])


class TheCatalogueAndTheDoor(TemporaryProject):
    def test_the_build_cleans_the_stored_files_and_the_card(self):
        self.save("app_catalog.json", {"styles": {"lavani": {"slug": "lavani", "name": "Lavani", "video_stack": [{"youtube_id": "old", "role": "hero", "title": "Lavani on stage", "viral_score": 110505}],
                                                             "tutorials": [{"youtube_id": "bundled", "title": f"Bundled {PHONE}", "pos": 4, "evidence": ["so helpful"]}]},
                                                  "chari": {"slug": "chari", "name": "Chari"}}})
        q = {"publish_gate": "publish", "qc_score": 9}
        self.save("pipeline_state/qc_index.json", {"chari": q})
        self.save("research_results/chari.json", record("chari"))
        self.save("qc_results/chari.json", dict(q, is_sacred=False))
        self.save("tutorial_results.json", {"chari": {"lessons": [{"youtube_id": "les", "title": f"Learn Chari {PHONE}", "channel": "A teacher", "level": "general", "pos": 5, "neg": 0, "ratio": 5.0,
                                                                   "evidence": ["this finally made it click for me"], "lesson_status": "in_review"}]}})
        self.save("hero_results.json", {"chari": {"hero_video_youtube_id": "h", "status": "ok", "title": f"Chari {PHONE}", "video_stack": [{"youtube_id": "h", "role": "hero", "title": f"Chari {PHONE} {MAIL}"}]}})
        self.save("pedagogy/videos/les.json", dict(LESSON, youtube_id="les", slug="chari", title=f"Learn Chari {PHONE}"))
        build_catalog.run()
        kept = jload("tutorial_results.json")["chari"]["lessons"][0]
        self.assertEqual((kept["title"], kept["pos"]), ("Learn Chari", 5))
        self.assertNotIn("evidence", kept)
        self.assertEqual(jload("pedagogy/videos/les.json")["title"], "Learn Chari")
        self.assertEqual(jload("hero_results.json")["chari"]["video_stack"][0]["title"], "Chari")
        styles = jload("public/catalog/dances.app.json")["styles"]
        self.assertEqual(styles["chari"]["tutorials"], [{"youtube_id": "les", "title": "Learn Chari", "channel": "A teacher", "level": "general", "lesson_status": "in_review"}])
        self.assertEqual(styles["chari"]["video_stack"], [{"youtube_id": "h", "role": "hero", "title": "Chari"}])
        self.assertEqual(styles["lavani"]["tutorials"], [{"youtube_id": "bundled", "title": "Bundled"}])
        self.assertEqual(styles["lavani"]["video_stack"], [{"youtube_id": "old", "role": "hero", "title": "Lavani on stage"}])
        whole = "".join(open(p, encoding="utf-8").read() for p in ("tutorial_results.json", "hero_results.json", "public/catalog/dances.app.json", "pedagogy/videos/les.json"))
        for gone in (PHONE, MAIL, "made it click", "so helpful", "viral_score"):
            self.assertNotIn(gone, whole)
        counters = jload("public/catalog/stats.json")["counters"]
        self.assertEqual((counters["cleaned_rows_tutorial_results"], counters["cleaned_rows_hero_results"], counters["cleaned_rows_pedagogy"]), (1, 2, 1))


class TheLastGate(unittest.TestCase):
    def test_the_door_writes_none_of_it_whatever_the_build_left(self):
        with tempfile.TemporaryDirectory() as root:
            styles = json.loads(json.dumps(STYLES))
            styles["salsa"]["tutorials"] = [{"youtube_id": "LESSON1", "title": f"Salsa basics {PHONE}", "pos": 9, "neg": 0, "ratio": 9.0, "evidence": ["a learner's sentence"]}]
            styles["salsa"]["video_stack"] = [{"youtube_id": "HERO1", "role": "hero", "title": f"Salsa {MAIL}", "viral_score": 7}]
            library(root, styles)
            with open(os.path.join(root, "pedagogy", "videos", "LESSON1.json"), "w", encoding="utf-8") as f:
                json.dump(dict(LESSON, title=f"Salsa basics {PHONE}", channel=f"A teacher {MAIL}"), f)
            out = door.run(root, DAY)
            self.assertNotIn("error", out)
            self.assertEqual((out["counters"]["titles_with_a_contact"], out["counters"]["rows_with_something_from_comments"], out["counters"]["films_with_a_score"]), (0, 0, 0))
            d = read(root, "d/salsa.json")
            self.assertEqual(d["card"]["tutorials"], [{"youtube_id": "LESSON1", "title": "Salsa basics"}])
            self.assertEqual(d["card"]["video_stack"], [{"youtube_id": "HERO1", "role": "hero", "title": "Salsa"}])
            self.assertEqual((d["lessons"][0]["title"], d["lessons"][0]["channel"]), ("Salsa basics", "A teacher"))
            text = json.dumps(d)
            for gone in (PHONE, MAIL, "a learner's sentence", "viral_score"):
                self.assertNotIn(gone, text)


if __name__ == "__main__":
    unittest.main()
