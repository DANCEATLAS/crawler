"""Near, survival and the bundle: made by rule from the door's files, with no model and no service."""
import json
import os
import tempfile
import unittest

from . import bundle, near, survival


def doc(slug, name, state="active_ready", country="Dominican Republic", how="Lead-and-follow partner connection", tempo="100-160 bpm", instruments=("Requinto (lead guitar)", "Bongos", "Güira"),
        connections=(), tutorials=(), lessons=(), difficulty="beginner", sacred=False, profile=True):
    card = {"name": name, "country": country, "region": "Caribbean", "family": "latin-caribbean", "tagline": name + " in one line.", "insight": "Why " + name + " matters.", "aliases": [],
            "hero_video_youtube_id": "hero-" + slug, "video_stack": [{"youtube_id": "hero-" + slug}, {"youtube_id": "alt-" + slug}], "tutorials": list(tutorials), "images": [{"url": "https://example.org/" + slug + ".jpg"}], "_is_sacred": sacred}
    prof = {"teaching": {"basic_steps": ["Step left on count 1", "Close on count 2", "Step left on count 3", "Tap on count 4"], "rhythm": "four beats"},
            "movement_profile": {"partnering": how, "difficulty": difficulty, "what_to_avoid": "Stiff knees."}, "music_profile": {"meter": "4/4", "tempo_bpm": tempo, "instruments": list(instruments)},
            "episode_brief": {"logline": "A third way to open."}, "connections": list(connections), "sections": {"occasions_and_meaning": "Danced at family celebrations."}, "tradition_status": "living"} if profile else {}
    return {"slug": slug, "name": name, "state": state, "note": "Not reviewed by a person.", "card": card, "profile": prof, "lessons": list(lessons)}


LESSON = {"youtube_id": "les-1", "title": "Bachata for beginners", "level": "beginner", "steps": [{"name": "Side basic", "counts": "1-2-3-tap"}],
          "parts": [{"seconds": 0, "segment": "intro", "note": "hello"}, {"seconds": 11, "segment": "full_demo", "note": "the whole step"}, {"seconds": 95, "segment": "breakdown", "note": "slowly"}, {"seconds": 110, "segment": "mistakes", "note": "stepping on four"}]}
DOCS = {"bachata": doc("bachata", "Bachata", connections=[{"name": "Bolero", "relation": "parent"}, {"name": "Merengue", "relation": "influence"}], tutorials=[{"youtube_id": "les-1", "title": "Bachata for beginners", "level": "beginner"}], lessons=[LESSON]),
        "merengue": doc("merengue", "Merengue", instruments=("Tambora", "Güira"), tempo="120-160 bpm"),
        "bolero": doc("bolero", "Bolero", state="building", country="Cuba", tempo="80-100 bpm", instruments=("Guitar",)),
        "rite": doc("rite", "A rite", state="story_ready_teaching_withheld", sacred=True),
        "haka-solo": doc("haka-solo", "Solo thing", state="building", country="Nowhere", how="A solo dance, performed alone", instruments=("Drum",), tempo="60-80 bpm"),
        "unknown": doc("unknown", "Unknown", state="building", profile=False)}


class Near(unittest.TestCase):
    def test_a_named_link_and_a_measured_link_carry_their_reasons(self):
        n = near.compute(DOCS)
        rows = {r["slug"]: r for r in n["bachata"]["near"]}
        self.assertIn("it grew out of this dance", rows["bolero"]["why"])
        self.assertIn("it was influenced by this dance", rows["merengue"]["why"])
        self.assertIn("same country", rows["merengue"]["why"])
        self.assertTrue(any(w.startswith("shared instruments: guira") for w in rows["merengue"]["why"]))
        self.assertIn("the other dance's profile names it", {r["slug"]: r for r in n["bolero"]["near"]}["bachata"]["why"])
        self.assertGreater(rows["bolero"]["score"], 3)

    def test_a_dance_that_is_not_taught_is_never_a_next_dance_and_has_no_entry_measure(self):
        n = near.compute(DOCS)
        self.assertTrue(all(r["slug"] not in ("rite", "unknown") for v in n.values() for r in v["near"]))
        self.assertIsNone(n["rite"]["entry"])
        self.assertNotIn("unknown", n)

    def test_the_entry_measure_says_why(self):
        n = near.compute(DOCS)
        e = n["bachata"]["entry"]
        self.assertEqual(e["score"], 25 + 15 + 10 + 15 + 5 + 10)
        self.assertIn("a lesson is made for beginners", e["because"])
        self.assertIn("not tested with learners", e["measure"])
        self.assertIn("no partner is needed", n["haka-solo"]["entry"]["because"])
        self.assertEqual(near.how_danced({"partnering": "Lead-and-follow partner connection"}), "pair")
        self.assertEqual(near.how_danced({"formation_and_space": "Dancers hold hands in an open circle"}), "group")
        self.assertIsNone(near.how_danced({}))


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


class Bundle(unittest.TestCase):
    def test_only_a_dance_on_the_line_gets_one_and_it_is_small(self):
        st = {}
        survival.update(st, DOCS, {}, "2026-12-02")
        music = {"bachata": {"offer": True, "recordings": [{"status": "found", "named_in_sources": True, "catalogue": {"id": "rec-1", "title": "Bachata rosa", "artist": "Juan Luis Guerra"}, "listen": {"search": {"spotify": "https://open.spotify.com/search/x"}}}]},
                 "merengue": {"offer": False, "recordings": [{"status": "found", "catalogue": {"id": "r", "title": "t", "artist": "a"}}]}}
        b = bundle.build(DOCS, near.compute(DOCS), music, st)
        self.assertEqual(sorted(b), ["bachata", "merengue"])
        x = b["bachata"]
        self.assertEqual(len(x["open_with"]), 3)
        self.assertEqual([(m["what"], m["start"], m["end"]) for m in x["show"]], [("full_demo", 11, 51), ("breakdown", 95, 110), ("mistakes", 110, 150)])
        self.assertEqual(x["core"]["counted_steps_from_lessons"], [{"name": "Side basic", "counts": "1-2-3-tap", "from_lesson": "les-1"}])
        self.assertEqual(x["hear"][0]["artist"], "Juan Luis Guerra")
        self.assertEqual(b["merengue"]["hear"], [])
        self.assertEqual(x["held"]["film"], {"held": 2, "oldest_since": "2026-12-02"})
        self.assertEqual(x["held"]["clock_started"], "2026-12-02")
        self.assertEqual(x["next"]["near"][0]["slug"], "merengue")
        self.assertLess(len(json.dumps(x, ensure_ascii=False).encode()), 6000)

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
