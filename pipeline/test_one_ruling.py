"""One dance, one ruling (22 December 2026): offline tests of the rule that decides, for the whole catalogue at once,
whether the teaching of an entry is withheld (pipeline/restriction.py), and of every stage that reads it.

What a second reader of the library found, and what must not come back: a dance withheld under one entry and taught
under another; an entry filed under ritual and sacred counted as ready; two public files giving two answers to the
question "is this dance taught"; the steps of a withheld dance standing in a neighbouring public file."""
import datetime as dt
import json
import os
import tempfile
import unittest

from . import activation, build_catalog, closed, door, episodes, readiness, restriction, run
from .common import jload
from .test_door import DEEP, LESSON, READY, STYLES, library, read
from .test_foundation import TemporaryProject, record

DAY = dt.date(2026, 12, 22)
HELD = restriction.HELD


def style(slug, name, item=None, family=None, **more):
    return dict({"slug": slug, "name": name, "wikidata_qid": item, "family": family}, **more)


class TheName(unittest.TestCase):
    def test_one_spelling_of_a_name(self):
        self.assertEqual(restriction.name_key("Dragon Dance"), "dragon")
        self.assertEqual(restriction.name_key("Hora (Israeli)"), "hora")
        self.assertEqual(restriction.name_key("Mbende Jerusarema dance"), restriction.name_key("Mbende Jerusarema"))
        self.assertEqual(restriction.name_key("Soleá"), "solea")

    def test_a_short_name_joins_nothing(self):
        self.assertEqual(restriction.name_key("Bar"), "")
        self.assertEqual(restriction.name_key("The Dance"), "")
        marks = restriction.one_dance({"a": style("a", "Bar"), "b": style("b", "Bar")})
        self.assertNotEqual(marks["a"], marks["b"])

    def test_entries_of_one_dance_are_found_by_item_or_by_name(self):
        styles = {"kathak": style("kathak", "Kathak", "Q949256"), "kathak-india": style("kathak-india", "Kathak", "Q949256"),
                  "hula": style("hula", "Hula", "Q866636"), "hula-auana": style("hula-auana", "Hula ʻauana", "Q866636"),
                  "tanoura": style("tanoura", "Tanoura", "Q4120716"), "tanoura-dance": style("tanoura-dance", "Tanoura dance", "Q6753460"),
                  "salsa": style("salsa", "Salsa", "Q208239"), "noitem": style("noitem", "Salsa verde", "not an item")}
        m = restriction.one_dance(styles)
        self.assertEqual(m["kathak"], m["kathak-india"])
        self.assertEqual(m["hula"], m["hula-auana"])                # one item, two names
        self.assertEqual(m["tanoura"], m["tanoura-dance"])          # two items, one name
        self.assertEqual(len({m["kathak"], m["hula"], m["tanoura"], m["salsa"], m["noitem"]}), 5)

    def test_a_chain_of_item_and_name_is_one_dance(self):
        styles = {"a": style("a", "Lion Dance", "Q1"), "b": style("b", "Malaysian Lion Dance", "Q1"), "c": style("c", "Malaysian lion dance", "Q2"), "d": style("d", "Other", "Q3")}
        m = restriction.one_dance(styles)
        self.assertEqual(len({m["a"], m["b"], m["c"]}), 1)
        self.assertNotEqual(m["a"], m["d"])


class WhatAnEntryEarnsAlone(unittest.TestCase):
    def rec(self, **profile):
        r = record("a")
        r["profile"].update(profile)
        return r

    def test_the_writer_the_catalogue_and_a_reading(self):
        self.assertEqual(restriction.own_ruling({}, self.rec(is_sacred=True), {}, None), "own")
        self.assertEqual(restriction.own_ruling({}, self.rec(), {"restriction": "restricted"}, None), "own")
        self.assertEqual(restriction.own_ruling({}, self.rec(), {}, {"verdict": "restricted"}), "own")
        self.assertEqual(restriction.own_ruling({"_is_sacred": True}, self.rec(), {}, None), "own")                      # the original catalogue's mark
        self.assertIsNone(restriction.own_ruling({"_is_sacred": True, "origin": "pipeline"}, self.rec(), {}, None))      # the judging stage's own copy of the keyword mark
        self.assertIsNone(restriction.own_ruling({}, self.rec(), {}, None))

    def test_marked_by_keywords_and_not_read_is_held_until_read(self):
        marked = dict(self.rec(), sacred_cue_flag=True)
        self.assertEqual(restriction.own_ruling({}, marked, {}, None), "unread")
        opened = {"verdict": "open", "fingerprint": restriction.fingerprint(marked)}
        self.assertIsNone(restriction.own_ruling({}, marked, {}, opened))
        self.assertEqual(restriction.own_ruling({}, marked, {}, {"verdict": "open", "fingerprint": "of an older text"}), "unread")

    def test_a_person_outranks_everything(self):
        self.assertIsNone(restriction.own_ruling({"_is_sacred": True}, self.rec(is_sacred=True), {"restriction": "restricted"}, {"person": {"verdict": "open"}}))
        self.assertEqual(restriction.own_ruling({}, self.rec(), {}, {"person": {"verdict": "restricted"}}), "own")
        self.assertIsNone(restriction.person_says({"person": {"verdict": "perhaps"}}))

    def test_an_entry_with_no_finished_research_has_the_catalogues_marks(self):
        self.assertEqual(restriction.own_ruling({"is_sacred": True}, None, None, None), "own")
        self.assertEqual(restriction.own_ruling({"_is_sacred": True}, {"status": "failed"}, None, None), "own")
        self.assertIsNone(restriction.own_ruling({}, None, None, None))


class TheWholeCatalogueAtOnce(unittest.TestCase):
    STYLES = {"kathak": style("kathak", "Kathak", "Q949256", "classical-court"), "kathak-india": style("kathak-india", "Kathak", "Q949256", "classical-court"),
              "straight": style("straight", "Straight dance", "Q7", "ritual-sacred"), "straight-usa": style("straight-usa", "Straight Dance", None, "folk-circle"),
              "marked": style("marked", "Marked", "Q8", "folk-circle"), "salsa": style("salsa", "Salsa", "Q9", "latin-caribbean")}
    OWN = {"kathak": "own", "marked": "unread"}

    def test_the_withholding_wins_among_the_entries_of_one_dance(self):
        h = restriction.holds(self.STYLES, self.OWN)
        self.assertEqual(h["kathak"], {"why": "own"})
        self.assertEqual(h["kathak-india"], {"why": "same_dance", "with": "kathak"})
        self.assertNotIn("salsa", h)

    def test_what_is_filed_under_ritual_and_sacred_is_held_and_carries(self):
        h = restriction.holds(self.STYLES, self.OWN)
        self.assertEqual(h["straight"], {"why": "family"})
        self.assertEqual(h["straight-usa"], {"why": "same_dance", "with": "straight"})        # another family, the same name
        self.assertEqual(h["marked"], {"why": "unread"})
        self.assertEqual(sorted(h), ["kathak", "kathak-india", "marked", "straight", "straight-usa"])

    def test_only_a_person_opens_and_only_the_entry_that_person_read(self):
        readings = {"straight": {"person": {"verdict": "open"}}, "kathak-india": {"person": {"verdict": "open"}}, "marked": {"verdict": "open"}}
        h = restriction.holds(self.STYLES, self.OWN, readings)
        self.assertNotIn("straight", h)                 # a person read it: the family's hold is lifted
        self.assertNotIn("straight-usa", h)             # and nothing carries to its twin any more
        self.assertNotIn("kathak-india", h)             # a person read this entry
        self.assertIn("kathak", h)                      # the entry that earned it keeps it
        self.assertIn("marked", h)                      # what the entry earned alone is settled by own_ruling, not here

    def test_a_reading_ends_the_familys_hold_and_no_other(self):
        # Capoeira and the Polonaise were filed under ritual and sacred: the filing is a mark to be read, like a keyword
        styles = dict(self.STYLES, capoeira=style("capoeira", "Capoeira", "Q10", "ritual-sacred"), **{"capoeira-brazil": style("capoeira-brazil", "Capoeira", "Q10", "latin-caribbean")})
        held = restriction.holds(styles, self.OWN)
        self.assertEqual((held["capoeira"], held["capoeira-brazil"]), ({"why": "family"}, {"why": "same_dance", "with": "capoeira"}))
        opened = restriction.holds(styles, self.OWN, read_open={"capoeira", "kathak", "kathak-india", "marked"})
        self.assertNotIn("capoeira", opened)
        self.assertNotIn("capoeira-brazil", opened)             # nothing carries to its twin any more
        self.assertEqual(opened["kathak"], {"why": "own"})      # the writer's own mark is not opened by a reading
        self.assertEqual(opened["kathak-india"], {"why": "same_dance", "with": "kathak"})
        self.assertEqual(opened["marked"], {"why": "unread"})   # what the entry earned alone is settled by own_ruling
        self.assertEqual(opened["straight"], {"why": "family"})  # filed there and not read as open: held

    def test_the_carrier_is_the_entry_that_earned_it(self):
        styles = {"a": style("a", "Pendet", "Q1", "ritual-sacred"), "b": style("b", "Pendet", "Q1"), "c": style("c", "Pendet", "Q1")}
        h = restriction.holds(styles, {"c": "own"})
        self.assertEqual(h["b"], {"why": "same_dance", "with": "c"})          # the dance's own mark before the family's
        self.assertEqual(h["a"], {"why": "family"})

    def test_the_sentence_a_reader_is_given(self):
        self.assertIn("Kathak", restriction.note({"why": "same_dance", "with": "kathak"}, {"kathak": "Kathak"}))
        self.assertIn("not yet read as open", restriction.note({"why": "family"}))
        self.assertIn("not yet read", restriction.note({"why": "unread"}))
        self.assertEqual(restriction.note(None), restriction.NOTES["own"])
        self.assertIn("another entry", restriction.note({"why": "same_dance"}))

    def test_one_question_for_every_published_file(self):
        self.assertTrue(restriction.withheld({HELD: {"why": "family"}}, "active_ready"))
        self.assertTrue(restriction.withheld({}, "teaching_withheld"))
        self.assertFalse(restriction.withheld({"is_sacred": True}, "building"))      # the measure read the sources and found it teachable; no hold on the entry
        self.assertTrue(restriction.withheld({"_is_sacred": True}, "not_published"))
        self.assertTrue(restriction.withheld({"is_sacred": True}, None))
        self.assertFalse(restriction.withheld({}, None))


class WhatMustNeverBeTrueOfTheList(unittest.TestCase):
    def test_a_split_dance_and_an_open_ritual_entry_are_seen(self):
        index = {"kathak": {"state": "teaching_withheld", "is_sacred": True, "wikidata_qid": "Q1", "name": "Kathak"},
                 "kathak-india": {"state": "active_ready", "wikidata_qid": "Q1", "name": "Kathak"},
                 "rite": {"state": "building", "family": "ritual-sacred", "name": "Rite of spring"},
                 "listed": {"state": "listed", "family": "ritual-sacred", "name": "Listed rite"},
                 "salsa": {"state": "active_ready", "name": "Salsa"}}
        seen = restriction.contradictions(index)
        self.assertEqual(seen["one_dance_two_rulings"], [["kathak", "kathak-india"]])
        self.assertEqual(seen["ritual_and_sacred_not_withheld"], ["listed", "rite"])
        self.assertEqual(restriction.contradictions(index, freed={"kathak-india", "rite", "listed"}), {"one_dance_two_rulings": [], "ritual_and_sacred_not_withheld": []})

    def test_an_entry_filed_under_ritual_and_sacred_and_read_as_open_is_not_a_slip(self):
        index = {"capoeira": {"state": "active_ready", "family": "ritual-sacred", "read_open": True, "name": "Capoeira"},
                 "rite": {"state": "building", "family": "ritual-sacred", "name": "Rite of spring"}}
        self.assertEqual(restriction.contradictions(index)["ritual_and_sacred_not_withheld"], ["rite"])

    def test_a_list_that_keeps_the_rule(self):
        index = {"kathak": {"state": "teaching_withheld", "is_sacred": True, "wikidata_qid": "Q1", "name": "Kathak"},
                 "kathak-india": {"state": "story_ready_teaching_withheld", "is_sacred": True, "wikidata_qid": "Q1", "name": "Kathak"},
                 "rite": {"state": "listed", "is_sacred": True, "family": "ritual-sacred", "name": "Rite"}, "salsa": {"state": "building", "name": "Salsa"}}
        self.assertEqual(restriction.contradictions(index), {"one_dance_two_rulings": [], "ritual_and_sacred_not_withheld": []})


class TheStagesReadTheRuling(unittest.TestCase):
    def test_the_starting_line_withholds_a_held_entry(self):
        out = readiness.evaluate({HELD: {"why": "same_dance", "with": "kathak"}}, record("a"), {"publish_gate": "publish"})
        self.assertEqual(out["state"], "teaching_withheld")
        self.assertEqual(out["withheld_because"], "same_dance")
        self.assertEqual(out["of"], len(readiness.STORY))
        own = readiness.evaluate({HELD: {"why": "own"}}, record("a"), {"publish_gate": "publish"})
        self.assertEqual(own["state"], "teaching_withheld")
        self.assertNotIn("withheld_because", own)
        self.assertEqual(readiness.evaluate({}, record("a"), {"publish_gate": "publish"})["state"], "building")

    def test_the_older_file_of_states_gives_the_doors_answer(self):
        research = dict(record("a"), sacred_cue_flag=True, claims=[])
        build = lambda ruling: activation.build_profile("atlas", "a", {"name": "a"}, research, [], {}, [], DAY, ruling=ruling)["state"]
        self.assertEqual(build(True), "teaching_withheld")
        self.assertNotEqual(build(False), "teaching_withheld")          # the bare keyword mark no longer gives this file an answer of its own
        self.assertEqual(activation.build_profile("viral", "a", {"name": "a"}, research, [], {}, [], DAY)["state"], "teaching_withheld")   # no ruling given: the old rule
        self.assertEqual(activation.build_profile("atlas", "a", {"name": "a"}, research, [], {"teaching_withheld": True}, [], DAY, ruling=False)["state"], "teaching_withheld")

    def test_a_held_entry_gets_no_teaching_chapters(self):
        rec = record("a")
        self.assertEqual(episodes.build_pack(rec, {}, {HELD: {"why": "family"}}, {})["status"], "withheld-chapters")
        self.assertNotEqual(episodes.build_pack(rec, {}, {}, {})["status"], "withheld-chapters")
        plain, held = episodes.input_fingerprint(rec, {}, {}, {}), episodes.input_fingerprint(rec, {}, {HELD: {"why": "family"}}, {})
        self.assertNotEqual(plain, held)                                # the pack is built again the night its dance is held back
        self.assertEqual(plain, episodes.input_fingerprint(rec, {}, {HELD: None}, {}))   # and no other pack moves

    def test_a_held_entry_keeps_no_lesson_on_its_card(self):
        st = {"tutorials": [{"youtube_id": "bundled"}], HELD: {"why": "family"}}
        build_catalog.attach_media("a", st, {}, {}, {"a": {"lessons": [{"youtube_id": "x", "lesson_status": "in_review"}]}})
        self.assertNotIn("tutorials", st)

    def test_the_older_file_is_written_after_the_starting_line_and_before_the_door(self):
        d = run.DAILY
        self.assertLess(d.index("build"), d.index("episodes"))
        self.assertLess(d.index("build"), d.index("readiness"))
        self.assertLess(d.index("readiness"), d.index("activation"))
        self.assertLess(d.index("activation"), d.index("door"))
        self.assertLess(d.index("door"), d.index("bundle"))


class TheDoor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def styles(self):
        s = json.loads(json.dumps(STYLES))
        s["salsa"]["wikidata_qid"] = "Q208239"
        s["salsa-cuba"] = dict(json.loads(json.dumps(STYLES["salsa"])), slug="salsa-cuba", wikidata_qid="Q208239")
        return s

    def test_a_dance_held_for_another_entry_keeps_its_story_and_nothing_that_teaches(self):
        s = self.styles()
        s["salsa"][HELD] = {"why": "same_dance", "with": "holy"}
        s["salsa-cuba"][HELD] = {"why": "same_dance", "with": "holy"}
        library(self.root, s)
        before = door.run(self.root, DAY)                                                     # before the build has set its lessons aside, the door refuses
        self.assertEqual(before["counters"]["withheld_and_a_lesson_of_it_is_studied"], 1)
        self.assertIn("still carries teaching", before["error"])
        closed.set_aside_for_withheld(self.root, {"salsa", "salsa-cuba", "holy"})            # what the build does the same night
        out = door.run(self.root, DAY)
        self.assertNotIn("error", out)
        d = read(self.root, "d/salsa.json")
        self.assertIn("Holy dance", d["teaching_withheld"])
        self.assertNotIn("lessons", d)
        self.assertNotIn("performances", d)
        self.assertNotIn("tutorials", d["card"])
        for k in ("teaching", "movement_profile", "adaptations"):
            self.assertNotIn(k, d["profile"])
        self.assertNotIn("lesson_ladder", d["profile"]["episode_brief"])
        e = read(self.root, "index.json")["dances"]["salsa"]
        self.assertTrue(e["is_sacred"])
        self.assertNotIn("lessons", e)
        self.assertEqual(read(self.root, "d/holy.json")["teaching_withheld"], "Danced only inside the rite.")     # a dance's own note is kept
        self.assertEqual((out["counters"]["one_dance_two_rulings"], out["counters"]["ritual_and_sacred_not_withheld"], out["counters"]["teaching_withheld"]), (0, 0, 3))

    def test_the_night_sees_a_rule_that_does_not_hold_in_what_it_published(self):
        s = self.styles()
        s["salsa"][HELD] = {"why": "own"}                    # one entry of the dance held, its twin left open: a slip in a stage before the door
        s["newcomer"]["family"] = "ritual-sacred"            # and an entry filed under ritual and sacred with no hold on it
        library(self.root, s)
        out = door.run(self.root, DAY)
        self.assertEqual(out["counters"]["one_dance_two_rulings"], 1)
        self.assertEqual(out["counters"]["ritual_and_sacred_not_withheld"], 1)
        self.assertIn("salsa-cuba", out["error"])
        self.assertIn("newcomer", out["error"])
        self.assertTrue(os.path.exists(os.path.join(self.root, "public", "catalog", "index.json")))     # everything was written; the run is marked failed

    def test_a_dance_that_is_taught_is_not_shown_under_ritual_and_sacred(self):
        # 23 December 2026: the page prints the family "ritual and sacred" as the one word "sacred", and showed it on the Polonaise, Capoeira
        # and Sega, which the same page taught. A dance filed there and read as open carries read_open and no family in the open files.
        s = self.styles()
        for slug in ("salsa", "salsa-cuba"):
            s[slug].update(family="ritual-sacred", read_open=True)
        s["holy"]["family"] = "ritual-sacred"                # withheld: it keeps the family it is filed under
        s["newcomer"]["family"] = "folk-circle"              # another family is not touched
        library(self.root, s)
        out = door.run(self.root, DAY)
        self.assertNotIn("error", out)
        index, card = read(self.root, "index.json"), read(self.root, "d/salsa.json")["card"]
        self.assertEqual(("family" in index["dances"]["salsa"], "family" in card, card["read_open"]), (False, False, True))
        self.assertEqual((index["dances"]["holy"]["family"], read(self.root, "d/holy.json")["card"]["family"], index["dances"]["newcomer"]["family"]), ("ritual-sacred", "ritual-sacred", "folk-circle"))
        self.assertEqual((index["families"]["ritual-sacred"]["dances"], index["no_family"]), (1, 2))          # the list of families counts what is shown
        self.assertEqual((out["counters"]["taught_and_shown_as_sacred"], out["counters"]["read_as_open_and_family_not_shown"]), (0, 2))
        self.assertEqual((door.shown_family({"family": "ritual-sacred"}), door.shown_family({"family": "ritual-sacred", "read_open": True}), door.shown_family({"family": "folk-circle", "read_open": True})),
                         ("ritual-sacred", None, "folk-circle"))

    def test_a_taught_dance_shown_as_sacred_fails_the_night(self):
        s = self.styles()
        s["newcomer"]["family"] = "ritual-sacred"            # filed there, not held and not read: a slip in a stage before the door
        library(self.root, s)
        out = door.run(self.root, DAY)
        self.assertEqual(out["counters"]["taught_and_shown_as_sacred"], 1)
        self.assertIn("a dance that is taught is shown under the family ritual and sacred", out["error"])

    def test_a_person_who_read_an_entry_as_open_is_not_a_fault(self):
        s = self.styles()
        s["salsa"][HELD] = {"why": "own"}
        library(self.root, s)
        os.makedirs(os.path.join(self.root, "pipeline_state"), exist_ok=True)
        with open(os.path.join(self.root, "pipeline_state", restriction.STATE), "w", encoding="utf-8") as f:
            json.dump({"salsa-cuba": {"person": {"verdict": "open"}}}, f)
        closed.set_aside_for_withheld(self.root, {"salsa"})                                 # what the build does the same night
        self.assertNotIn("error", door.run(self.root, DAY))


class TheCatalogueIsBuiltWithTheRuling(TemporaryProject):
    """The build on a small library: two entries of one dance, one of them sacred by its writer; an entry filed under
    ritual and sacred; an open dance. Then the starting line, the older file and the door, as the night runs them."""

    def build(self, readings=None):
        names = {"kathak": ("Kathak", "Q949256", "classical-court", True), "kathak-india": ("Kathak", "Q949256", "classical-court", False),
                 "rite": ("Rite dance", "Q5", "ritual-sacred", False), "salsa": ("Salsa", "Q9", "latin-caribbean", False)}
        self.save("app_catalog.json", {"styles": {s: {"slug": s, "name": n, "wikidata_qid": q, "family": f} for s, (n, q, f, _) in names.items()}})
        q = {"publish_gate": "publish", "qc_score": 9}
        self.save("pipeline_state/qc_index.json", {s: q for s in names})
        self.save("pipeline_state/research_index.json", {s: {"status": "researched"} for s in names})
        for s, (n, item, fam, sacred) in names.items():
            r = record(s)
            r["profile"].update(name=n, is_sacred=sacred, teaching={"basic_steps": ["Step to the side on count one"]},
                                movement_profile={"posture": "upright", "footwork": "A step to the side on each count of four, the feet closing on two and four"},
                                adaptations={"seniors": {"seated_version": "seated"}}, episode_brief={"logline": "A story.", "lesson_ladder": [{"level": "basic"}], "instructor_persona": "x"})
            r.update(wikidata_qid=item, family=fam)
            self.save(f"research_results/{s}.json", r)
            self.save(f"qc_results/{s}.json", dict(q, is_sacred=sacred))
        self.save("tutorial_results.json", {s: {"lessons": [{"youtube_id": s + "-lesson", "lesson_status": "in_review"}]} for s in names})
        if readings:
            self.save("pipeline_state/" + restriction.STATE, readings)
        build_catalog.run()
        return jload("public/catalog/dances.app.json")["styles"]

    def test_the_build_writes_the_ruling_on_every_entry_it_holds(self):
        styles = self.build()
        self.assertEqual(styles["kathak"][HELD], {"why": "own"})
        self.assertEqual(styles["kathak-india"][HELD], {"why": "same_dance", "with": "kathak"})
        self.assertEqual(styles["rite"][HELD], {"why": "family"})
        self.assertNotIn(HELD, styles["salsa"])
        for s in ("kathak", "kathak-india", "rite"):
            self.assertNotIn("tutorials", styles[s])
        self.assertEqual(styles["salsa"]["tutorials"][0]["youtube_id"], "salsa-lesson")
        counters = jload("public/catalog/stats.json")["counters"]
        self.assertEqual((counters["teaching_held_own"], counters["teaching_held_family"], counters["teaching_held_same_dance"], counters["teaching_held_unread"]), (1, 1, 1, 0))

    def test_the_file_of_deep_profiles_carries_no_step_of_a_withheld_dance(self):
        self.build()
        deep = jload("public/catalog/profiles_v2.json")["profiles"]
        for s in ("kathak", "kathak-india", "rite"):
            for k in ("teaching", "movement_profile", "adaptations"):
                self.assertNotIn(k, deep[s], (s, k))
            self.assertEqual(deep[s]["episode_brief"], {"logline": "A story."})
        self.assertEqual(deep["salsa"]["teaching"]["basic_steps"], ["Step to the side on count one"])
        self.assertNotIn("lesson_ladder", deep["salsa"]["episode_brief"])        # the writer's ladder is shown for no dance (26 December 2026)
        self.assertNotIn("Step to the side", json.dumps({s: deep[s] for s in ("kathak", "kathak-india", "rite")}))

    def test_a_profile_filed_under_ritual_and_sacred_and_read_as_open_is_taught_again(self):
        self.build()
        rec = jload("research_results/rite.json")
        styles = self.build({"rite": {"version": restriction.VERSION, "verdict": "open", "fingerprint": restriction.fingerprint(rec)}})
        self.assertNotIn(HELD, styles["rite"])
        self.assertTrue(styles["rite"]["read_open"])
        self.assertIn("tutorials", styles["rite"])
        self.assertEqual(jload("public/catalog/stats.json")["counters"]["ritual_and_sacred_read_as_open"], 1)
        readiness.run(".", DAY)
        activation.run(".", DAY)
        out = door.run(".", DAY)
        self.assertNotIn("error", out)                                      # read as open: the door's own count does not take it for a slip
        self.assertEqual(jload("public/catalog/index.json")["dances"]["rite"]["state"], "building")
        # a reading of an older text opens nothing: the profile was written again since
        styles = self.build({"rite": {"version": restriction.VERSION, "verdict": "open", "fingerprint": "of an older text"}})
        self.assertEqual(styles["rite"][HELD], {"why": "family"})
        self.assertNotIn("read_open", styles["rite"])
        # and a reading that found a restriction makes it the dance's own mark
        styles = self.build({"rite": {"version": restriction.VERSION, "verdict": "restricted", "fingerprint": restriction.fingerprint(rec)}})
        self.assertEqual(styles["rite"][HELD], {"why": "own"})

    def test_the_profiles_filed_under_ritual_and_sacred_are_read(self):
        self.build()
        todo = [slug for slug, _ in restriction.targets(10)]
        self.assertEqual(todo, ["rite"])                                    # kathak is the writer's own mark: not read again; the others are not filed there and carry no keyword mark
        rec = jload("research_results/rite.json")
        self.save("pipeline_state/" + restriction.STATE, {"rite": {"version": restriction.VERSION, "verdict": "open", "fingerprint": restriction.fingerprint(rec)}})
        self.assertEqual(restriction.targets(10), [])                       # read: not read again while the profile stands

    def test_a_hold_that_ends_leaves_no_mark_behind(self):
        self.build()
        styles = self.build({"rite": {"person": {"verdict": "open"}}})
        self.assertNotIn(HELD, styles["rite"])
        self.assertIn("tutorials", styles["rite"])

    def test_the_night_in_its_order_gives_one_answer_everywhere(self):
        self.build()
        readiness.run(".", DAY)
        activation.run(".", DAY)
        out = door.run(".", DAY)
        self.assertNotIn("error", out)
        line = jload("pipeline_state/active_ready.json")["profiles"]
        older = jload("public/catalog/active_profiles.json")["profiles"]
        index = jload("public/catalog/index.json")["dances"]
        for s in ("kathak", "kathak-india", "rite"):
            self.assertIn(line[s]["state"], ("teaching_withheld", "story_ready_teaching_withheld"), s)
            self.assertEqual(older["atlas:" + s]["state"], "teaching_withheld", s)
            self.assertTrue(index[s]["is_sacred"], s)
            doc = jload(f"public/catalog/d/{s}.json")
            self.assertNotIn("teaching", doc.get("profile") or {})
            self.assertTrue(doc["teaching_withheld"])
        self.assertEqual(line["salsa"]["state"], "building")
        self.assertNotEqual(older["atlas:salsa"]["state"], "teaching_withheld")
        self.assertNotIn("is_sacred", index["salsa"])
        self.assertEqual((out["counters"]["teaching_withheld"], out["counters"]["one_dance_two_rulings"]), (3, 0))


if __name__ == "__main__":
    unittest.main()
