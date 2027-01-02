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


class APolishThatDoesNotNameItsScenes(unittest.TestCase):
    def test_a_scene_the_answer_does_not_name_by_its_code_keeps_the_packs_own_words(self):
        # 31 December 2026: on the night of the 30th a model's answer held a scene with no code and the pack of one dance was an error of the night.
        pack = {"name": "Alegrias", "music_brief": {}, "voice": {"pronunciation": []},
                "episode_1": {"scenes": [{"code": "welcome", "title": "Welcome", "narration": ["Welcome."]}, {"code": "body", "title": "The body", "narration": ["Stand tall."]}]},
                "chapters": [{"chapter": 1, "scenes": [{"code": "count", "title": "The count", "narration": ["Count to twelve."]}]}]}
        rec = {"profile": {"summary": "Alegrias is danced in Cadiz. Stand tall and count to twelve."}}
        answer = {"episode_1": [{"narration": ["A scene with no code."]}, {"code": 7, "narration": ["A code that is not a word."]}, "not a scene",
                                {"code": "body", "narration": ["Stand tall, count to twelve."]}],
                  "chapters": [{"chapter": 1, "scenes": [{"title": "no code here", "narration": ["Count."]}]}, "not a chapter"]}
        self.assertEqual(episodes.verify_polish(pack, answer, rec), 1)
        self.assertEqual(([s["narration"] for s in pack["episode_1"]["scenes"]], pack["chapters"][0]["scenes"][0]["narration"]), ([["Welcome."], ["Stand tall, count to twelve."]], ["Count to twelve."]))
        self.assertEqual(episodes.verify_polish(pack, {"episode_1": "words", "chapters": {"1": []}}, rec), 0)

        class Says:
            def __init__(self, answer):
                self.answer = answer

            def json(self, *a, **k):
                return self.answer
        self.assertEqual([episodes.polish(pack, rec, Says(a)) for a in (None, [], ["a list"], "words")], [0, 0, 0, 0])   # an answer that is not a record polishes nothing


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


class NothingAWriterComposedFromNothing(unittest.TestCase):
    """26 December 2026, J62: a census of every open file found, in the file of every taught dance, a ladder of lessons with
    drills, "a credible instructor" and a seated version for seniors: each asked for by the contract, each taught by no source."""
    STORED = {"episode_brief": {"logline": "A story.", "lesson_ladder": [{"level": "Beginner", "drills": ["weight shifts"]}], "instructor_persona": "An energetic, precise instructor."},
              "adaptations": {"seniors": {"seated_version": "Tap the counts from a sturdy chair.", "tempo_and_range": "Reduce the tempo to 120 BPM."}, "children": {"game_version": "A game."}, "derived": True}}

    def test_a_stored_profile_loses_them_once(self):
        c = json.loads(json.dumps(self.STORED))
        self.assertEqual(research.no_compositions(c), ["lesson_ladder", "instructor_persona", "adaptations"])
        self.assertEqual(c, {"episode_brief": {"logline": "A story.", "lesson_ladder": [], "instructor_persona": ""}, "adaptations": {"withheld": research.WRITER_ALONE, "derived": True}})
        self.assertEqual(research.no_compositions(c), [])
        self.assertEqual(research.no_compositions({"adaptations": {"withheld": "sacred or restricted dance: no teaching adaptations", "derived": True}}), [])
        self.assertEqual(research.no_compositions(None), [])

    def test_the_contract_no_longer_asks_for_them(self):
        for asked in ("credible instructor", "lesson ladder with", "seated_version", "game_version", "instructor_persona", "allowed to go beyond the sources"):
            self.assertNotIn(asked, research.EDITORIAL)
        self.assertIn("NO LADDER OF LESSONS, NO INSTRUCTOR, NO VERSION FOR SENIORS OR CHILDREN", research.EDITORIAL)

    def test_a_dance_held_back_for_any_reason_keeps_no_step_list_in_its_record(self):
        c = {"is_sacred": False, "movement_profile": {"footwork": "Three steps to four beats."}, "teaching": {"basic_steps": ["Step to the side", "Close"]},
             "episode_brief": {"lesson_ladder": [{"level": "Beginner"}], "instructor_persona": "A teacher."}, "adaptations": {"seniors": {"seated_version": "From a chair."}}}
        self.assertEqual(research.keep_to_the_sources(json.loads(json.dumps(c))), [])                        # described and not held: the steps stay
        held = json.loads(json.dumps(c))
        self.assertEqual(research.keep_to_the_sources(held, withheld=True), ["basic_steps", "lesson_ladder", "instructor_persona", "adaptations"])
        self.assertEqual((held["teaching"]["basic_steps"], held["episode_brief"]["instructor_persona"], held["adaptations"]["withheld"][:6]), ([], "", "sacred"))


class TheDoorPassesNoComposition(unittest.TestCase):
    def test_a_deep_profile_that_still_came_with_one_is_counted_refused_and_not_passed(self):
        with tempfile.TemporaryDirectory() as root:
            library(root, STYLES)
            path = os.path.join(root, "public", "catalog", "profiles_v2.json")
            with open(path, encoding="utf-8") as f:
                deep = json.load(f)
            deep["profiles"]["salsa"]["adaptations"] = {"seniors": {"seated_version": "From a chair."}, "derived": True}
            deep["profiles"]["salsa"]["episode_brief"] = {"logline": "A story.", "lesson_ladder": [{"level": "basic"}], "instructor_persona": "An energetic instructor."}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(deep, f)
            closed.set_aside_for_withheld(root, {"holy"})
            out = door.run(root, DAY)
            self.assertEqual(out["counters"]["profiles_that_came_with_a_writers_composition"], 1)
            self.assertIn("a writer composed", out["error"])
            with open(os.path.join(root, "public", "catalog", "d", "salsa.json"), encoding="utf-8") as f:
                prof = json.load(f)["profile"]
            self.assertNotIn("adaptations", prof)
            self.assertEqual(prof["episode_brief"], {"logline": "A story."})
            self.assertEqual(prof["teaching"]["basic_steps"], ["Step forward on one"])             # what the sources describe stays


class AFileGoesWithWhatItWasMadeFrom(unittest.TestCase):
    def test_a_translation_stands_only_for_the_master_it_was_made_from(self):
        from . import translate
        with tempfile.TemporaryDirectory() as root:
            def put(rel, obj):
                path = os.path.join(root, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(obj, f)
            put("episodes/salsa.json", {"slug": "salsa", "built_at": "2026-12-26T07:57:20Z"})
            put("episodes/i18n/es/salsa.json", {"slug": "salsa", "master_built_at": "2026-12-26T07:57:20Z", "scenes": []})
            put("episodes/i18n/fr/salsa.json", {"slug": "salsa", "master_built_at": "2026-12-25T18:06:03Z", "scenes": [{"narration": ["Drill: walk"]}]})
            put("episodes/i18n/es/gone.json", {"slug": "gone", "master_built_at": "2026-12-02T05:13:39Z"})
            self.assertEqual([os.path.relpath(f, root).replace(os.sep, "/") for f in translate.stale(root)], ["episodes/i18n/es/gone.json", "episodes/i18n/fr/salsa.json"])
            self.assertEqual((translate.drop_stale(root), translate.drop_stale(root)), (2, 0))
            self.assertTrue(os.path.exists(os.path.join(root, "episodes/i18n/es/salsa.json")))

    def test_the_door_counts_one_and_fails(self):
        with tempfile.TemporaryDirectory() as root:
            library(root, STYLES)
            closed.set_aside_for_withheld(root, {"holy"})
            os.makedirs(os.path.join(root, "episodes", "i18n", "fr"))
            with open(os.path.join(root, "episodes", "i18n", "fr", "salsa.json"), "w", encoding="utf-8") as f:
                json.dump({"slug": "salsa", "master_built_at": "2026-12-01T00:00:00Z"}, f)
            out = door.run(root, DAY)
            self.assertEqual(out["counters"]["translations_of_a_pack_that_changed"], 1)
            self.assertIn("translations stand for a pack that changed", out["error"])

    def test_an_active_profile_goes_with_its_entry(self):
        from . import activation
        with tempfile.TemporaryDirectory() as root:
            library(root, STYLES)
            os.makedirs(os.path.join(root, "active_profiles", "atlas"), exist_ok=True)
            stale = os.path.join(root, "active_profiles", "atlas", "left-the-list.json")
            with open(stale, "w", encoding="utf-8") as f:
                json.dump({"slug": "left-the-list", "candidate_material": {"adaptations": {"seniors": {"seated_version": "From a chair."}}}}, f)
            out = activation.run(root, DAY)
            self.assertEqual(out["counters"]["files_of_entries_that_left_removed"], 1)
            self.assertFalse(os.path.exists(stale))
            self.assertTrue(os.path.exists(os.path.join(root, "active_profiles", "atlas", "salsa.json")))
            self.assertEqual(activation.run(root, DAY)["counters"]["files_of_entries_that_left_removed"], 0)


class WhatTheRepositoryHoldsOfAWithheldDance(unittest.TestCase):
    def test_its_lesson_studies_are_set_aside_and_listed_and_its_found_lessons_emptied(self):
        with tempfile.TemporaryDirectory() as root:
            def put(rel, obj):
                path = os.path.join(root, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(obj, f)
            put("pedagogy/videos/L1.json", lesson("L1", "held"))
            put("pedagogy/videos/L2.json", lesson("L2", "open"))
            put("tutorial_results.json", {"held": {"lessons": [{"youtube_id": "L1"}]}, "open": {"lessons": [{"youtube_id": "L2"}]}})
            put("research_results/held.json", {"slug": "held", "profile": {"teaching": {"basic_steps": ["Step to the side"]}}})
            put("public/catalog/crossref.json", {"dances": {"held": {"counted": {"count": 8}}, "open": {"counted": {"count": 8}}}})
            self.assertEqual(closed.withheld_holds(root, {"held"}), {"records_with_steps": 1, "lesson_studies": 1, "found_lessons": 1, "counts_set_side_by_side": 1, "inner_films": 0, "tunes_for_a_lesson": 0})
            self.assertEqual(closed.set_aside_for_withheld(root, {"held"}), {"lesson_studies_set_aside": 1, "dances_whose_found_lessons_were_emptied": 1, "counts_no_longer_set_side_by_side": 1})
            self.assertFalse(os.path.exists(os.path.join(root, "pedagogy/videos/L1.json")))
            self.assertTrue(os.path.exists(os.path.join(root, "pedagogy/videos/L2.json")))
            with open(os.path.join(root, "pipeline_state/set_aside.json"), encoding="utf-8") as f:
                self.assertEqual(list(json.load(f)), ["pedagogy/videos/L1.json"])
            with open(os.path.join(root, "tutorial_results.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"held": {"lessons": []}, "open": {"lessons": [{"youtube_id": "L2"}]}})
            with open(os.path.join(root, "public/catalog/crossref.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"dances": {"held": {}, "open": {"counted": {"count": 8}}}})
            self.assertEqual(closed.withheld_holds(root, {"held"}), {"records_with_steps": 1, "lesson_studies": 0, "found_lessons": 0, "counts_set_side_by_side": 0, "inner_films": 0, "tunes_for_a_lesson": 0})   # the record is the build's own to clean
            self.assertEqual(closed.set_aside_for_withheld(root, {"held"}), {"lesson_studies_set_aside": 0, "dances_whose_found_lessons_were_emptied": 0, "counts_no_longer_set_side_by_side": 0})   # a second night changes nothing
            self.assertEqual(closed.withheld_holds(root, set()), {"records_with_steps": 0, "lesson_studies": 0, "found_lessons": 0, "counts_set_side_by_side": 0, "inner_films": 0, "tunes_for_a_lesson": 0})


class APageAboutSomethingElse(unittest.TestCase):
    def rec(self, name, title, kinds=(), says="", aliases=(), cats=(), page_item=None, item="Q1"):
        return {"slug": name.lower().replace(" ", "-"), "name": name, "profile": {"aliases": list(aliases)},
                "evidence": {"wikipedia": {"title": title, "url": "https://en.wikipedia.org/wiki/" + title.replace(" ", "_"), "qid": page_item or item, "categories": list(cats)},
                             "wikidata": {"qid": item, "description": says, "facts": {"instance_of": list(kinds)}}}}

    def test_a_person_a_song_an_album_an_award_are_named(self):
        for name, title, kinds, says in (("Gagá", "Just Dance (song)", ["single", "song"], "2008 song by Lady Gaga"), ("Makaya", "Grammy Award for Best Alternative Jazz Album", [], "award presented by the Recording Academy"),
                                         ("Katrilli", "Värttinä (album)", ["album"], "album by Värttinä"), ("Akogo", "James Makubuya", ["human"], "Ugandan musician"),
                                         ("Danza Prima", "Dance First", ["film"], "2023 film by James Marsh"), ("Galala dance", "Dina (belly dancer)", [], "Egyptian belly dancer")):
            found = research.wrong_page(self.rec(name, title, kinds, says))
            self.assertTrue(found and found["title"] == title and found["qid"] == "Q1", (name, found))

    def test_the_articles_own_categories_name_it_when_the_facts_kept_are_of_another_item(self):
        # the record of Pryvit keeps the facts of the dance's own item ("type of dance") beside the article of a choreographer
        virsky = self.rec("Pryvit", "Pavlo Virsky", [], "type of dance", cats=["1905 births", "1975 deaths", "Ballet choreographers"], page_item="Q2")
        self.assertIn("a person", research.wrong_page(virsky)["is"])
        self.assertIn("singles", research.wrong_page(self.rec("Shmoney dance", "Hot Nigga", cats=["2014 debut singles", "Internet memes"]))["is"])
        self.assertIn("football clubs", research.wrong_page(self.rec("Çayda Çıra", "Elazığspor", cats=["Football clubs in Turkey"]))["is"])
        # and facts of another item are not read as facts of the article
        self.assertIsNone(research.wrong_page(self.rec("Kaerajaan", "Folk dances of Estonia", ["human"], "Estonian folklorist", cats=["Estonian dances"], page_item="Q2")))

    def test_a_wider_article_about_dance_and_an_article_that_shares_the_name_are_not(self):
        for name, title, kinds, says, aliases, cats in (("Soeng", "Dance in Thailand", [], "main dramatic art form in Thailand", (), ["Dance in Thailand", "Thai culture"]),
                                                        ("Acharuli", "Georgian dance", [], "type of dance", (), ["Georgian dances"]),
                                                        ("Macarena", "Macarena (song)", ["single", "song"], "1993 song by Los del Río", (), ["1993 singles", "Novelty and fad dances"]),
                                                        ("Sipi Tau", "Kailao", [], "Tongan war dance", (), ["Tongan dances"]),
                                                        ("Rock and Roll dance", "Rock and Roll (dance)", [], "dance style", (), []),
                                                        ("Hustle", "Do the Hustle", ["song"], "song", ("Do the Hustle",), ["1975 songs"]),
                                                        ("Monkey", "Twist (dance)", [], "dance", (), ["Dance crazes"])):       # another dance: a reading can tell, this rule cannot
            self.assertIsNone(research.wrong_page(self.rec(name, title, kinds, says, aliases, cats)), name)
        self.assertIsNone(research.wrong_page({"slug": "x", "name": "X"}))
        self.assertIsNone(research.wrong_page(None))

    def test_one_shared_word_does_not_excuse_an_article_and_an_accent_does_not_accuse_one(self):
        rhythm = self.rec("American Rhythm", "Rhythm Is a Dancer", ["single", "song"], "1992 single by Snap!", aliases=("Rhythm", "American Style Latin"), cats=["1992 singles"])
        self.assertIn("singles", research.wrong_page(rhythm)["is"])                               # the case the rule was written for
        self.assertIn("singles", research.wrong_page(self.rec("Pony", "Pony Time", cats=["1961 singles", "Chubby Checker songs"]))["is"])
        self.assertIsNone(research.wrong_page(self.rec("Soran Bushi", "Sōran Bushi", [], "Japanese folk song and dance", cats=["Japanese folk songs", "Japanese dances"])))
        self.assertIsNone(research.wrong_page(self.rec("Hutsulka", "Kolomyika", cats=["Ukrainian folk dances", "Ukrainian folk songs"])))      # a dance's article: a reading's to judge
        self.assertIsNone(research.wrong_page(self.rec("Bollywood", "Hindi dance music", cats=["Indian dance films", "Music of India"])))
        self.assertIsNone(research.wrong_page(self.rec("Raut Nacha", "Raut (caste)", ["family name"], "family name", cats=["Social groups of Chhattisgarh"])))

    def test_a_page_is_looked_at_when_it_is_fetched(self):
        long = "Kalela is a dance of the Copperbelt. " * 30
        page = lambda title, cats, qid="Q9": {"title": title, "url": "https://en.wikipedia.org/wiki/" + title.replace(" ", "_"), "qid": qid, "categories": cats, "text": long, "length": len(long)}
        names = ["Kalela", "kalela"]
        with patch.object(research.S, "wikidata_entity", side_effect=AssertionError("the item is asked for only when the categories do not say")):
            self.assertTrue(research.about_the_dance(page("Kalela dance", ["Zambian dances"]), "Kalela", names))
            self.assertFalse(research.about_the_dance(page("J. Clyde Mitchell", ["1918 births", "British sociologists"]), "Kalela", names))
            self.assertFalse(research.about_the_dance(page("Kalela dance", ["Zambian dances"]), "Kalela", names, refused={"https://en.wikipedia.org/wiki/Kalela_dance"}))
            self.assertFalse(research.about_the_dance(page("Kalela dance", ["Zambian dances"]), "Kalela", names, refused={"Q9"}))
        with patch.object(research.S, "wikidata_entity", return_value={"claims": {"instance_of": ["Q5"]}, "description": "British anthropologist"}), \
                patch.object(research.S, "wikidata_labels", return_value={"Q5": "human"}):
            self.assertFalse(research.about_the_dance(page("J. Clyde Mitchell", []), "Kalela", names))
        with patch.object(research.S, "wikidata_entity", return_value={"claims": {"instance_of": ["Q1"]}, "description": "dances of the Copperbelt"}), \
                patch.object(research.S, "wikidata_labels", return_value={"Q1": "type of dance"}):
            self.assertTrue(research.about_the_dance(page("Dances of the Copperbelt", []), "Kalela", names))
        with patch.object(research.S, "wikidata_entity", side_effect=OSError("no answer")):            # a lookup that did not answer names nothing
            self.assertTrue(research.about_the_dance(page("Dances of the Copperbelt", []), "Kalela", names))


class TheBuildLooksAtEveryRecord(TemporaryProject):
    def test_compositions_leave_every_record_and_a_page_about_a_person_closes_the_gate(self):
        from . import build_catalog
        self.save("app_catalog.json", {"styles": {s: {"slug": s, "name": s.title(), "tagline": "The old catalogue's own line."} for s in ("kalela", "salsa")}})
        q = {"publish_gate": "publish", "qc_score": 9}
        self.save("pipeline_state/qc_index.json", {"kalela": q, "salsa": q})
        for slug, title, cats in (("kalela", "J. Clyde Mitchell", ["1918 births"]), ("salsa", "Salsa (dance)", ["Salsa"]), ("unjudged", "Dances of the Copperbelt", ["Zambian dances"])):
            r = record(slug)
            r["profile"].update(name=slug.title(), movement_profile={"footwork": "Three steps to four beats, the weight changing on one, two and three."},
                                teaching={"basic_steps": ["Step to the side on count one"]}, sections={"how_in_is_danced": "In a line.", "origins_and_history": "Old."},
                                episode_brief={"logline": "A story.", "lesson_ladder": [{"level": "Beginner", "drills": ["walk"]}], "instructor_persona": "An energetic instructor."},
                                adaptations={"seniors": {"seated_version": "From a chair."}, "derived": True})
            r["evidence"] = {"wikipedia": {"title": title, "url": "https://en.wikipedia.org/wiki/" + title.replace(" ", "_"), "qid": "Q" + str(len(slug)), "categories": cats}}
            self.save(f"research_results/{slug}.json", r)
            if slug != "unjudged":
                self.save(f"qc_results/{slug}.json", dict(q, is_sacred=False))
        build_catalog.run()
        counters = jload("public/catalog/stats.json")["counters"]
        self.assertEqual((counters["records_whose_compositions_were_taken_out"], counters["written_from_a_page_about_something_else"], counters["pages_a_rule_cannot_judge_waiting_for_a_reading"]), (3, 1, 1))
        # 1 January 2027 (the gap G26): a reading decides what the rule cannot. A page read as wider no longer waits; a page read as another subject's
        # closes the gate and is refused, like a person's page; and a reading of another address says nothing of this one.
        copperbelt = "https://en.wikipedia.org/wiki/Dances_of_the_Copperbelt"
        for says, url, expect in (("wider", copperbelt, (1, 0, 0)), ("something_else", copperbelt, (2, 0, 1)), ("something_else", copperbelt + "_(old)", (1, 1, 0))):
            self.save("pipeline_state/" + build_catalog.PAGES_READ, {"pages": {"unjudged": {"says": says, "url": url, "is": "a festival", "read_by": "a session, by name"}}})
            build_catalog.run()
            counters = jload("public/catalog/stats.json")["counters"]
            self.assertEqual((counters["written_from_a_page_about_something_else"], counters["pages_a_rule_cannot_judge_waiting_for_a_reading"],
                              counters.get("written_from_a_page_a_reading_called_another_subject", 0)), expect, says)
            if says == "something_else" and url == copperbelt:
                self.assertEqual((jload("pipeline_state/wrong_pages.json")["unjudged"]["is"], "Dances of the Copperbelt" in jload("pipeline_state/refused_pages.json")["unjudged"]), ("a festival", True))
        os.remove("pipeline_state/" + build_catalog.PAGES_READ)                                   # the readings of this test are taken back, so that what follows reads the rule alone
        self.save("pipeline_state/refused_pages.json", {k: v for k, v in jload("pipeline_state/refused_pages.json").items() if k != "unjudged"})
        build_catalog.run()
        counters = jload("public/catalog/stats.json")["counters"]
        for slug in ("kalela", "salsa", "unjudged"):          # every record, judged or not
            p = jload(f"research_results/{slug}.json")["profile"]
            self.assertEqual((p["episode_brief"], p["adaptations"]), ({"logline": "A story.", "lesson_ladder": [], "instructor_persona": ""}, {"withheld": research.WRITER_ALONE, "derived": True}))
            self.assertEqual(p["teaching"]["basic_steps"], ["Step to the side on count one"])
        deep = jload("public/catalog/profiles_v2.json")["profiles"]
        self.assertEqual(list(deep), ["salsa"])                                                   # the profile written from a person's article is not published
        self.assertEqual((deep["salsa"]["episode_brief"], "adaptations" in deep["salsa"]), ({"logline": "A story."}, False))
        self.assertEqual(sorted(deep["salsa"]["sections"]), ["how_it_is_danced", "origins_and_history"])       # a misspelt section name is put under its own
        styles = jload("public/catalog/dances.app.json")["styles"]
        self.assertEqual((styles["kalela"]["research_gate"], styles["kalela"]["tagline"]), ("reject", "The old catalogue's own line."))
        self.assertEqual(jload("pipeline_state/wrong_pages.json")["kalela"]["title"], "J. Clyde Mitchell")
        self.assertEqual(jload("pipeline_state/refused_pages.json"), {"kalela": ["https://en.wikipedia.org/wiki/J._Clyde_Mitchell", "J. Clyde Mitchell", "Q6"]})
        self.assertEqual(list(jload("pipeline_state/pages_to_read.json")["pages"]), ["unjudged"])
        qi = jload("pipeline_state/qc_index.json")
        self.assertEqual((qi["kalela"]["publish_gate"], qi["kalela"]["gate_before"], qi["salsa"]["publish_gate"]), ("reject", "publish", "publish"))
        # written again from an article of its own: the judge's gate stands again, and the page stays refused for this dance
        r = jload("research_results/kalela.json")
        r["evidence"]["wikipedia"] = {"title": "Kalela dance", "url": "https://en.wikipedia.org/wiki/Kalela_dance", "qid": "Q77", "categories": ["Zambian dances"]}
        self.save("research_results/kalela.json", r)
        build_catalog.run()
        self.assertEqual(jload("pipeline_state/qc_index.json")["kalela"], q)
        self.assertEqual((jload("pipeline_state/wrong_pages.json"), sorted(jload("public/catalog/profiles_v2.json")["profiles"])), ({}, ["kalela", "salsa"]))
        self.assertEqual(list(jload("pipeline_state/refused_pages.json")), ["kalela"])
        self.assertNotIn("records_whose_compositions_were_taken_out", jload("public/catalog/stats.json")["counters"])      # a second build finds nothing to take out


class ATelephoneNumberInADescription(unittest.TestCase):
    def test_a_number_a_word_leads_to_goes_and_other_numbers_stay(self):
        self.assertEqual(closed.no_contact_in_a_description("Vogue class in the studio. Tel: +7 495 123-45-67 Join us"), "Vogue class in the studio. Join us")
        self.assertEqual(closed.no_contact_in_a_description("Call 0812 3456 7890 for the band"), "for the band")
        self.assertEqual(closed.no_contact_in_a_description("Site: example.tv +44 20 7946 0958 more"), "Site: example.tv more")
        for same in ("A film of 1987, reel 0012345678, 24 frames", "Filmed 1960-1965 at the festival (3,000 dancers)", "Filmed at +37.774929 -122.419416 in the park", "", None):
            self.assertEqual(closed.no_contact_in_a_description(same), same)
        rec = {"footage": [{"license": "cc", "description": "Studio. Phone: +7 495 123-45-67"}]}
        self.assertEqual((closed.found(rec)["described"], closed.sweep_described(rec), closed.found(rec)["described"]), (1, 1, 0))

    def test_the_sweep_finds_it_in_a_stored_record_where_a_new_line_stands_before_the_word(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "research_results"))
            path = os.path.join(root, "research_results", "voguing.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"slug": "voguing", "footage": [{"license": "cc", "source": "commons", "description": "Official Website: example.ru\nTel: 8 (312) 291-25-16\nJoin the studio"}]}, f)
            self.assertEqual(closed.sweep(root)["research_results"], 1)
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["footage"][0]["description"], "Official Website: example.ru Join the studio")
            self.assertEqual(closed.sweep(root)["research_results"], 0)


if __name__ == "__main__":
    unittest.main()
