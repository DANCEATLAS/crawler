"""What a withheld dance carries nowhere, and what a pack does not copy (26 December 2026).

Found by reading the files the night writes, on the day the owner asked that everything pending from the second reader's
analysis be mended:

  * The episode pack of every withheld dance carried a teaching formula: a count, cues, the views teachers use, and for 44
    of them the steps as teachers taught them on film. The open door's file of a withheld dance names that pack. The same
    stood in the working file of the study of lessons (67 withheld dances). Rule 3: what is withheld is not taught.
  * Every pack carried a sentence about its instructor typed in the code, and typed lists of cues and views wherever no
    lesson had been studied. The owner's limit: rules of teaching are never written by hand.
  * Every pack copied its family's numbers, so a night in which one lesson of a family was studied rewrote every pack of
    the family: about a thousand packs a night, half of what a night added to the repository's history.
  * Research records kept the address for mail a channel had put in the description of a film in an open archive.
  * 439 profiles stated a tempo in figures; three read against their article that day stated one the article does not give.
"""
import datetime as dt
import json
import os
import tempfile
import unittest

from unittest.mock import patch

from . import closed, door, episodes, pedagogy, research
from .common import Report
from .common import jload
from .test_door import STYLES, library
from .test_foundation import TemporaryProject, record

DAY = dt.date(2026, 12, 26)
HELD = {"teaching_held": {"why": "own"}}
OWN = {"by_slug": {"a": {"videos": 2, "counting": "1-2-3", "cues": ["step, together"], "mistakes": ["looking down"], "demonstration": ["views used by most teachers: front"],
                         "segment_order": ["intro", "breakdown"], "steps_as_taught": ["step to the side", "close"]}},
       "by_family": {"fam": {"videos": 40, "cues": ["one two three"], "demonstration": ["tempo progression: slow → full"], "segment_order": ["intro"]}},
       "global": {"videos": 400, "cues": ["and one"], "demonstration": [], "segment_order": []}}


def lesson(yid, slug):
    return {"youtube_id": yid, "slug": slug, "dance": slug, "status": "ok", "title": "How to dance " + slug, "channel": "A teacher",
            "extraction": {"counting_scheme": "1-2-3", "cues": ["step, together"], "steps_taught": [{"name": "step to the side", "counts": "1-2"}, {"name": "close", "counts": "3"}]}}


class AWithheldDanceCarriesNoTeaching(TemporaryProject):
    def test_its_pack_has_no_formula_and_no_instructor(self):
        pack = episodes.build_pack(record("a"), {}, dict(HELD), episodes.patterns_for("a", "fam", OWN))
        self.assertEqual((pack["status"], pack["teaching_formula"], pack["voice"]["instructor"], pack["chapters"]), ("withheld-chapters", None, None, []))
        text = json.dumps(pack) + episodes.render_md(pack)
        for word in ("step to the side", "1-2-3", "looking down", "step, together"):
            self.assertNotIn(word, text)
        self.assertIn("the teaching of this dance is withheld", episodes.render_md(pack))
        # the other two ways a dance is withheld: the sources' own verdict, and a restriction read in the profile
        sacred = record("a"); sacred["profile"]["is_sacred"] = True
        self.assertIsNone(episodes.build_pack(sacred, {}, {}, OWN["by_slug"]["a"])["teaching_formula"])
        self.assertIsNone(episodes.build_pack(record("a"), {"restriction": "restricted"}, {}, OWN["by_slug"]["a"])["teaching_formula"])
        self.assertTrue(episodes.withheld(record("a"), {}, HELD) and not episodes.withheld(record("a"), {"restriction": "open"}, {}))

    def test_the_run_gives_a_withheld_dance_nothing_from_the_study_of_lessons(self):
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": "publish"} for s in ("a", "b")})
        self.save("public/catalog/dances.app.json", {"styles": {"a": dict(HELD), "b": {}}})
        for s in ("a", "b"):
            self.save(f"research_results/{s}.json", dict(record(s), family="fam"))
        self.save("pedagogy/teaching_patterns.json", dict(OWN, by_slug={"a": OWN["by_slug"]["a"], "b": OWN["by_slug"]["a"]}))
        episodes.run(polish_budget=0)
        self.assertIsNone(jload("episodes/a.json")["teaching_formula"])
        self.assertEqual(jload("episodes/b.json")["teaching_formula"]["steps_as_taught"], ["step to the side", "close"])
        before = jload("episodes/a.json")["built_at"], jload("episodes/a.json")["input_fingerprint"]
        changed = json.loads(json.dumps(OWN)); changed["by_slug"]["a"]["videos"] = 9; changed["by_slug"]["b"] = OWN["by_slug"]["a"]
        self.save("pedagogy/teaching_patterns.json", changed)
        episodes.run(polish_budget=0)
        self.assertEqual(before, (jload("episodes/a.json")["built_at"], jload("episodes/a.json")["input_fingerprint"]))     # a lesson studied does not move it

    def test_the_file_of_a_pack_no_longer_published_goes(self):
        self.save("pipeline_state/qc_index.json", {"a": {"publish_gate": "publish"}, "b": {"publish_gate": "publish"}})
        self.save("public/catalog/dances.app.json", {"styles": {"a": {}, "b": {}}})
        for s in ("a", "b"):
            self.save(f"research_results/{s}.json", record(s))
        episodes.run(polish_budget=0)
        self.assertTrue(os.path.exists("episodes/b.json") and os.path.exists("episodes/b.md"))
        self.save("pipeline_state/qc_index.json", {"a": {"publish_gate": "publish"}, "b": {"publish_gate": "review"}})
        episodes.run(polish_budget=0, only=["a"])                     # a build of one dance removes nothing
        self.assertTrue(os.path.exists("episodes/b.json"))
        out = episodes.run(polish_budget=0)
        self.assertFalse(os.path.exists("episodes/b.json") or os.path.exists("episodes/b.md"))
        self.assertTrue(os.path.exists("episodes/a.json"))
        self.assertEqual(sorted(jload("public/catalog/episodes.json")["packs"]), ["a"])

    def test_the_study_of_lessons_makes_it_no_pattern_of_its_own(self):
        self.save("public/catalog/dances.app.json", {"styles": {"held": dict(HELD, family="fam"), "open": {"family": "fam"}}})
        self.save("pedagogy/videos/L1.json", lesson("L1", "held"))
        self.save("pedagogy/videos/L2.json", lesson("L2", "open"))
        out = pedagogy.aggregate()
        self.assertEqual((sorted(out["by_slug"]), out["withheld_dances_left_out"]), (["open"], 1))
        self.assertEqual((out["by_family"]["fam"]["videos"], out["global"]["videos"]), (2, 2))       # what teachers of the family do still counts both
        self.assertNotIn("held", json.dumps(jload("pedagogy/teaching_patterns.json")["by_slug"]))


class TheBuildTakesANewlyHeldDanceOutOfThePatterns(TemporaryProject):
    def test_the_same_night_and_only_when_there_is_one(self):
        self.save("pedagogy/teaching_patterns.json", {"videos_total": 3, "global": {"videos": 3}, "by_family": {}, "by_slug": {"held": {"videos": 2, "steps_as_taught": [{"name": "a step"}]}, "open": {"videos": 1}}})
        self.assertEqual(pedagogy.leave_out({"held", "another"}), 1)
        kept = jload("pedagogy/teaching_patterns.json")
        self.assertEqual((sorted(kept["by_slug"]), kept["withheld_dances_left_out"]), (["open"], 1))
        self.assertNotIn("a step", open(pedagogy.PLAYBOOK, encoding="utf-8").read())
        before = os.path.getmtime("pedagogy/teaching_patterns.json")
        self.assertEqual(pedagogy.leave_out({"held"}), 0)                    # nothing to take: the file is not written again
        self.assertEqual(before, os.path.getmtime("pedagogy/teaching_patterns.json"))
        os.remove("pedagogy/teaching_patterns.json")
        self.assertEqual(pedagogy.leave_out({"held"}), 0)                    # no file: nothing to do


class TheDoorLooksAtThePackItNames(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def pack(self, slug, formula):
        path = os.path.join(self.root, "episodes", slug + ".json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"slug": slug, "status": "withheld-chapters", "teaching_formula": formula}, f)

    def test_a_formula_in_the_pack_of_a_withheld_dance_fails_the_night(self):
        s = json.loads(json.dumps(STYLES))
        held = sorted(k for k, v in s.items() if v.get("is_sacred") or v.get("_is_sacred") or v.get("teaching_held"))
        self.assertTrue(held)                                 # the small library has a withheld dance
        library(self.root, s)
        self.pack(held[0], None)
        out = door.run(self.root, DAY)
        self.assertEqual(out["counters"]["withheld_with_a_teaching_formula"], 0)
        self.assertNotIn("teaching formula", out.get("error", ""))
        self.pack(held[0], {"basis": "this dance", "steps_as_taught": ["step to the side"]})
        out = door.run(self.root, DAY)
        self.assertEqual(out["counters"]["withheld_with_a_teaching_formula"], 1)
        self.assertIn(held[0], out["error"])

    def test_a_pattern_of_its_own_in_the_study_of_lessons_fails_the_night(self):
        s = json.loads(json.dumps(STYLES))
        s["holy"]["teaching_held"] = {"why": "own"}
        library(self.root, s)
        path = os.path.join(self.root, "pedagogy", "teaching_patterns.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"by_slug": {"salsa": {"videos": 2}}}, f)
        out = door.run(self.root, DAY)
        self.assertEqual(out["counters"]["withheld_with_a_pattern_of_its_own"], 0)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"by_slug": {"salsa": {"videos": 2}, "holy": {"videos": 1, "steps_as_taught": [{"name": "a secret step"}]}}}, f)
        out = door.run(self.root, DAY)
        self.assertEqual(out["counters"]["withheld_with_a_pattern_of_its_own"], 1)
        self.assertIn("holy", out["error"])


class APackCopiesNothingThatMovesEveryNight(TemporaryProject):
    def test_a_pack_that_leans_on_its_family_carries_none_of_its_numbers(self):
        lean = episodes.patterns_for("z", "fam", OWN)
        self.assertEqual(lean, {"basis": "family", "family": "fam", "counting": None})
        more = json.loads(json.dumps(OWN)); more["by_family"]["fam"].update(videos=41, cues=["scissors"]); more["global"]["videos"] = 401
        self.assertEqual(lean, episodes.patterns_for("z", "fam", more))
        self.assertEqual(episodes.patterns_for("z", "another", OWN), {"basis": "atlas", "counting": None})
        self.assertEqual(episodes.patterns_for("z", "another", more), {"basis": "atlas", "counting": None})
        self.assertEqual(episodes.patterns_for("z", "fam", {}), {})
        formula = episodes.build_pack(dict(record("z"), family="fam"), {}, {}, lean)["teaching_formula"]
        self.assertEqual((formula["basis"], formula["steps_as_taught"], formula["common_mistakes"]), ("family", [], []))
        self.assertIn("pedagogy/teaching_patterns.json", formula["source"])
        for key in ("videos_studied", "cues", "demonstration", "segment_order"):
            self.assertNotIn(key, formula)
        self.assertEqual(episodes.build_pack(record("z"), {}, {}, {})["teaching_formula"]["basis"], "none")

    def test_a_lesson_studied_in_the_family_moves_no_pack_but_the_dances_own(self):
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": "publish"} for s in ("a", "z")})
        self.save("public/catalog/dances.app.json", {"styles": {"a": {}, "z": {}}})
        for s in ("a", "z"):
            self.save(f"research_results/{s}.json", dict(record(s), family="fam"))
        self.save("pedagogy/teaching_patterns.json", OWN)
        first = episodes.run(polish_budget=0)
        stamp = lambda s: (jload(f"episodes/{s}.json")["built_at"], jload(f"episodes/{s}.json")["input_fingerprint"])
        a, z = stamp("a"), stamp("z")
        more = json.loads(json.dumps(OWN)); more["by_family"]["fam"].update(videos=41, cues=["scissors"]); more["global"]["videos"] = 401
        self.save("pedagogy/teaching_patterns.json", more)
        episodes.run(polish_budget=0)
        self.assertEqual((a, z), (stamp("a"), stamp("z")))                       # the family grew: no pack moved
        more["by_slug"]["a"]["steps_as_taught"] = ["step to the side", "close", "turn"]
        self.save("pedagogy/teaching_patterns.json", more)
        episodes.run(polish_budget=0)
        self.assertNotEqual(a[1], stamp("a")[1])                                  # its own lessons changed: its pack moved
        self.assertEqual(z, stamp("z"))
        self.assertEqual(jload("episodes/a.json")["teaching_formula"]["steps_as_taught"][-1], "turn")

    def test_no_rule_of_teaching_is_typed_into_a_pack(self):
        for patterns in ({}, episodes.patterns_for("z", "fam", OWN), episodes.patterns_for("a", "fam", OWN)):
            pack = episodes.build_pack(dict(record("a"), family="fam"), {}, {}, patterns)
            text = json.dumps(pack["voice"]["instructor"]) + json.dumps(pack["teaching_formula"])
            for typed in ("counts out loud", "three slow repetitions", "say the count before the move", "name the body part", "one correction at a time", "front view, then back view"):
                self.assertNotIn(typed, text)
            self.assertIn("bdf_teaching_system.json", pack["voice"]["instructor"]["how_it_teaches"])
            self.assertIsInstance(episodes.render_md(pack), str)
        self.assertFalse(hasattr(episodes, "INSTRUCTOR_DEFAULT"))


class ADescriptionIsKeptWithoutAnAddress(unittest.TestCase):
    ADDRESS = "someone" + "@" + "example.org"

    def test_the_address_goes_and_the_numbers_stay(self):
        self.assertEqual(closed.no_mail("Presented by a teacher: " + self.ADDRESS + " Photography, 1987, reel 0012345678"), "Presented by a teacher: Photography, 1987, reel 0012345678")
        self.assertEqual(closed.no_mail("www.example.tv | " + self.ADDRESS + " | The eighth episode"), "www.example.tv | The eighth episode")
        self.assertEqual(closed.no_mail("Just record your move. Catch us: Email - " + self.ADDRESS + " Facebook - a page"), "Just record your move. Facebook - a page")
        self.assertEqual(closed.no_mail("Contato comercial do canal :" + self.ADDRESS + " Descendo a serra"), "Descendo a serra")
        for same in ("A film of 1987, reel 0012345678", "", None, 7):
            self.assertEqual(closed.no_mail(same), same)

    def test_a_stored_record_is_cleaned_once_and_the_authors_credit_stays(self):
        rec = {"slug": "a", "footage": [{"title": "A film", "url": "https://archive.org/details/x", "license": "cc", "description": "Contact: " + self.ADDRESS + " A film of the dance"}],
               "images": [{"title": "A picture", "license": "CC BY-SA 3.0", "artist": self.ADDRESS, "attribution": self.ADDRESS + " / Wikimedia Commons / CC BY-SA 3.0", "description": "The dance"}]}
        self.assertEqual(closed.found(rec)["described"], 1)
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "research_results"))
            path = os.path.join(root, "research_results", "a.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rec, f)
            with open(os.path.join(root, "research_results", "b.json"), "w", encoding="utf-8") as f:
                json.dump({"slug": "b", "footage": [{"description": "nothing to take out"}]}, f)
            self.assertEqual(closed.sweep(root)["research_results"], 1)
            with open(path, encoding="utf-8") as f:
                kept = json.load(f)
            self.assertEqual(kept["footage"][0]["description"], "A film of the dance")
            self.assertEqual((kept["images"][0]["artist"], kept["images"][0]["attribution"]), (self.ADDRESS, self.ADDRESS + " / Wikimedia Commons / CC BY-SA 3.0"))   # the licence asks for the name as given
            self.assertEqual(closed.found(kept)["described"], 0)
            self.assertEqual(closed.sweep(root)["research_results"], 0)          # a second night changes nothing


class ATempoNoSourceGivesIsNotKept(TemporaryProject):
    ARTICLE = "The Madison is a novelty dance that was popular in the late 1950s to mid-1960s. In 1960 about 120 dancers took part."

    def test_a_figure_counts_only_beside_a_word_of_tempo(self):
        self.assertFalse(research.tempo_stands("30-44", [self.ARTICLE]))
        self.assertFalse(research.tempo_stands("about 120 BPM", [self.ARTICLE]))                # 120 stands there, as a number of dancers
        self.assertTrue(research.tempo_stands("120-128 BPM (30-32 bars per minute)", ["It is danced at 30 to 32 bars per minute."]))
        self.assertTrue(research.tempo_stands("112", ["nothing here", "El tempo es de 112 pulsaciones por minuto."]))
        self.assertTrue(research.tempo_stands("moderate, walking pace", [self.ARTICLE]))        # no figure: nothing to look for
        self.assertTrue(research.tempo_stands(None, []))

    def test_the_figure_is_taken_out_and_what_was_written_is_given_back(self):
        c = {"music_profile": {"tempo_bpm": "30-44", "meter": "4/4"}}
        self.assertEqual(research.keep_tempo_to_the_sources(c, [self.ARTICLE]), "30-44")
        self.assertEqual(c["music_profile"], {"tempo_bpm": research.NO_TEMPO, "meter": "4/4"})
        self.assertIsNone(research.keep_tempo_to_the_sources(c, [self.ARTICLE]))                # already silent: nothing to take
        kept = {"music_profile": {"tempo_bpm": "30-32 bars per minute"}}
        self.assertIsNone(research.keep_tempo_to_the_sources(kept, ["danced at 30-32 bars per minute"]))
        self.assertEqual(kept["music_profile"]["tempo_bpm"], "30-32 bars per minute")
        self.assertIsNone(research.keep_tempo_to_the_sources({"name": "no music profile"}, [self.ARTICLE]))

    def test_the_stored_profiles_are_held_to_their_texts_once_each(self):
        def stored(slug, tempo):
            self.save(f"research_results/{slug}.json", dict(record(slug), wikipedia_url="https://en.wikipedia.org/wiki/" + slug,
                                                            profile=dict(record(slug)["profile"], music_profile={"tempo_bpm": tempo})))
        stored("invented", "30-44"); stored("given", "30-32 bars per minute"); stored("unreached", "88"); stored("silent", "not described in sources")
        texts = {"invented": self.ARTICLE, "given": "It is danced at 30-32 bars per minute.", "unreached": ""}

        def gather(d):
            return {"wikipedia": {"url": d["wikipedia_url"], "text": texts[d["slug"]]}} if texts[d["slug"]] else {}
        rep = Report("research")
        with patch.object(research, "gather_evidence", side_effect=gather):
            self.assertEqual(research.tempo_pass(rep, {}, 10, "research_results"), 3)           # the silent one is not looked at
            self.assertEqual(jload("research_results/invented.json")["tempo_check"], {"on": jload("research_results/invented.json")["tempo_check"]["on"], "stands_in_the_sources": False, "was": "30-44"})
            self.assertEqual(jload("research_results/invented.json")["profile"]["music_profile"]["tempo_bpm"], research.NO_TEMPO)
            given = jload("research_results/given.json")["tempo_check"]
            self.assertTrue(given["stands_in_the_sources"])
            self.assertEqual(given["where"], {"in": "https://en.wikipedia.org/wiki/given", "words": "It is danced at 30-32 bars per minute."})      # the place is kept with the verdict
            self.assertEqual(jload("research_results/given.json")["profile"]["music_profile"]["tempo_bpm"], "30-32 bars per minute")
            self.assertNotIn("tempo_check", jload("research_results/unreached.json"))            # nothing was read: nothing is concluded
            self.assertEqual(jload("research_results/unreached.json")["profile"]["music_profile"]["tempo_bpm"], "88")
            self.assertEqual(research.tempo_pass(rep, {}, 10, "research_results"), 0)           # the same week: the one not reached does not keep the others waiting
            rec = jload("research_results/unreached.json"); rec["tempo_asked"] = "2026-01-01"; self.save("research_results/unreached.json", rec)
            texts["unreached"] = "Its tempo is about 88 beats per minute."
            self.assertEqual(research.tempo_pass(rep, {}, 10, "research_results"), 1)           # a later week it is asked again, and now it is read
            self.assertEqual((jload("research_results/unreached.json")["tempo_check"]["stands_in_the_sources"], "tempo_asked" in jload("research_results/unreached.json")), (True, False))
        self.assertEqual((rep.counters.get("tempo_taken_out"), rep.counters.get("tempo_stands_in_the_sources"), rep.counters.get("tempo_texts_not_reached")), (1, 2, 1))

    def test_a_figure_let_stand_before_its_place_was_kept_is_read_once_more(self):
        rec = dict(record("early"), wikipedia_url="https://en.wikipedia.org/wiki/early", tempo_check={"on": "2026-12-26", "stands_in_the_sources": True},
                   profile=dict(record("early")["profile"], music_profile={"tempo_bpm": "90"}))
        self.save("research_results/early.json", rec)
        self.save("research_results/out.json", dict(record("out"), tempo_check={"on": "2026-12-26", "stands_in_the_sources": False, "was": "120"},
                                                    profile=dict(record("out")["profile"], music_profile={"tempo_bpm": research.NO_TEMPO})))
        rep = Report("research")
        with patch.object(research, "gather_evidence", return_value={"wikipedia": {"url": "https://en.wikipedia.org/wiki/early", "text": "A chain dance in 4/4. Ninety people danced."}}):
            self.assertEqual(research.tempo_pass(rep, {}, 10, "research_results"), 1)           # only the one that stood without a place
            self.assertEqual(jload("research_results/early.json")["tempo_check"], {"on": jload("research_results/early.json")["tempo_check"]["on"], "stands_in_the_sources": False, "was": "90"})
            self.assertEqual(research.tempo_pass(rep, {}, 10, "research_results"), 0)
        self.assertEqual(research.tempo_where("moderate", {"a": "text"}), {})
        self.assertIsNone(research.tempo_where("90", {"a": "Ninety people danced in 1990."}))


if __name__ == "__main__":
    unittest.main()
