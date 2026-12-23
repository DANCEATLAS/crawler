"""23 December 2026. What is hard for a learner, with nothing taken from what learners wrote under lessons on the video service
(VULNERABILITIES.md, J52): the films themselves show it (a difficulty a teacher names, what a teacher does at a hard moment), and
studies that asked learners are read from the index of education research (ERIC), which the reader of studies did not ask until this day.
Offline: no index and no model is reached."""
import copy
import datetime as dt
import unittest
from unittest.mock import patch
from . import common, teaching
from .test_engine import Project
from .test_teaching import LESSONS, LOOK, METHOD, NOTE, Model

DAY = dt.date(2026, 12, 23)
ABSTRACT = ("Adults who began a dance class were interviewed about what they found hard. Many said that they could not tell left from right when "
            "the teacher faced them, and that the pace of the first lessons was too fast for them. Those who stayed said that a teacher who named the "
            "difficulty before the step, and who showed an easier way without comment, made them come back the week after. Those who left said that "
            "nobody had told them it was normal to be lost in the first month.")
RAW = {"response": {"numFound": 3, "docs": [
    {"id": "EJ1014630", "title": "Barriers to &quot;Dance&quot; Training.", "author": ["Aujla, Imogen J.", "Redding, Emma"], "description": ABSTRACT,
     "source": "British Journal of Special Education", "publicationdateyear": 2013},
    {"id": "EJ2", "title": "Too short to stand on", "author": ["Nobody"], "description": "A short note.", "source": "A Journal", "publicationdateyear": 2020},
    {"id": "", "title": "No address", "description": ABSTRACT, "source": "A Journal", "publicationdateyear": 2021}]}}


def three_teachers(looked=True):
    methods = {}
    for yid, who in (("A1", "Ana Dance"), ("B1", "Bo"), ("C1", "Cy")):
        methods[yid] = {"youtube_id": yid, "status": "ok", "schema": teaching.SCHEMA, "kind": "lesson", "teacher": who, "teacher_key": teaching.channel_key(who), "teacher_score": 50,
                        "slug": "salsa", "dance": "Salsa", "url": "https://www.youtube.com/watch?v=" + yid, "comments_read": 60, "method": teaching.normalise_method(METHOD)}
        if looked:
            teaching.look(methods[yid], Model())
    return methods


def fused(methods, notes=None):
    return teaching.fuse(teaching.build_teachers(LESSONS, {}, methods), methods, notes or {}, family_of={"salsa": "latin"}, today=DAY)


def without_comments(methods):
    bare = copy.deepcopy(methods)
    for m in bare.values():
        m["method"]["learner_voice"] = {k: [] for k in ("struggles", "clicked", "requests", "meant")}
    return bare


class WhatIsHardOnFilm(unittest.TestCase):
    def test_an_answer_to_a_difficulty_stands_on_what_the_films_show(self):
        s = fused(three_teachers())
        by = {a["tag"]: a for a in s["adjustments"]}
        # met on film first (the count is of teachers), then what learners wrote; among equals by name
        self.assertEqual([(a["tag"], a["teachers"], a["comments"], a["stands_on"]) for a in s["adjustments"]],
                         [("normalise_mistakes", 3, 0, ["film"]), ("regression", 3, 0, ["film"]), ("tempo_ramp", 0, 12, ["comments"])])
        # a difficulty a teacher names when offering another way: each difficulty once, however many teachers named it
        self.assertEqual((by["regression"]["teachers_name"], by["regression"]["teachers_offer"][0]["adjustment"]), (["the turn feels too fast"], "walk it without turning first"))
        # what a teacher does after a mistake: one moment of each teacher, with the link to that moment of the film
        moments = by["normalise_mistakes"]["at_the_hard_moment"]
        self.assertEqual(([x["moment"] for x in moments], sorted(x["teacher"] for x in moments), moments[0]["url"].endswith("&t=250s")), (["after_mistake"] * 3, ["Ana Dance", "Bo", "Cy"], True))
        # where no difficulty was named, what is offered is what the teacher does at the hard moment itself, not an example from elsewhere in a lesson
        self.assertEqual((by["normalise_mistakes"]["teachers_name"], by["normalise_mistakes"]["teachers_offer"][0]["adjustment"]),
                         ([], "Laughs at her own slip and says a mistake means you are learning."))
        # a sentence in the first person is the teacher's own words and is not kept: the hard part met with a mirrored view leaves nothing here
        self.assertNotIn("mirror_view", by)
        self.assertTrue(any(m["moment"] == "before_hard_part" and m["tag"] == "mirror_view" for m in LOOK["moments"]))

    def test_fewer_than_three_teachers_on_film_is_not_an_answer(self):
        two = {k: v for k, v in three_teachers().items() if k != "C1"}
        s = fused(two)
        self.assertEqual([(a["tag"], a["teachers"], a["stands_on"]) for a in s["adjustments"]], [("tempo_ramp", 0, ["comments"])])
        self.assertEqual(s["learner_model"][0]["met_on_film"], [])
        # a difficulty known from comments alone still says how many teachers met it on film, below the three it would need to stand there
        lone = three_teachers(looked=False)
        for m in lone.values():
            m["method"]["learner_voice"]["struggles"] = [{"theme": "falling behind", "tag": "regression", "count": 2}]
        del lone["C1"]
        self.assertEqual([(a["tag"], a["teachers"], a["comments"], a["stands_on"]) for a in fused(lone)["adjustments"]], [("regression", 2, 4, ["comments"])])

    def test_what_stands_when_everything_learners_wrote_is_taken_away(self):
        methods = three_teachers()
        s, bare = fused(methods), fused(without_comments(methods))
        # the answers that stand on film stay; the one known from comments alone goes, and so does what the list of things to remember took from comments
        self.assertEqual(([a["tag"] for a in bare["adjustments"]], bare["learner_model"][0]["met_on_film"], bare["learner_model"][0]["seen_most"], bare["mentor"]["meant_to_learners"]),
                         (["normalise_mistakes", "regression"], [["normalise_mistakes", 3], ["regression", 3]], [], []))
        c = s["counts"]
        self.assertEqual((c["answers_to_a_difficulty"], c["answers_standing_on_film"], c["answers_standing_on_comments_alone"], c["difficulties_named_on_film"], c["hard_moments_on_film"]),
                         (3, 2, 1, 3, 3))
        # a practice says what it rests on without the comments, and a default rule says whether it would stand on teachers and studies alone
        mirror = next(p for p in s["practices"] if p["tag"] == "mirror_view")
        self.assertEqual((mirror["evidence_kinds"], mirror["evidence_without_comments"]), (2, 1))
        self.assertEqual(([(d["tag"], d["stands_without_comments"]) for d in s["dna"]], c["default_rules"], c["default_rules_standing_without_comments"]), ([("mirror_view", False)], 1, 0))
        note = {"mirrors": {"key": "mirrors", "status": "ok", "topic": "mirrors", "tags": ["mirror_view"], "principle": "A mirror view helps copying.", "findings": [], "for_the_teacher": ["Turn your back."],
                            "when_it_does_not_apply": "", "sources": []}}
        with_a_study = fused(methods, note)
        self.assertEqual(([(d["tag"], d["stands_without_comments"]) for d in with_a_study["dna"]], [(d["tag"], d["stands_without_comments"]) for d in fused(without_comments(methods), note)["dna"]]),
                         ([("mirror_view", True)], [("mirror_view", True)]))

    def test_the_written_account_and_the_reading_guide_say_which_witness_an_answer_rests_on(self):
        s = fused(three_teachers())
        page = teaching.render(s)
        page = page if isinstance(page, str) else "\n".join(page)
        self.assertIn("**Regression** (3 teachers on film)", page)
        self.assertIn("- Teachers name it: the turn feels too fast", page)
        self.assertIn("- After a mistake: Laughs at her own slip and says a mistake means you are learning.", page)
        self.assertIn("**Tempo ramp** (0 teachers on film; 12 comments)", page)
        self.assertIn("- Learners wrote: the turn is too fast", page)
        self.assertIn("| Answers to a difficulty that stand on what the films show | 2 of 3 (1 on learners' comments alone) |", page)
        self.assertTrue(any("stands_on" in line and "21 December 2026" in line for line in s["how_to_use"]))


class TheIndexOfEducation(unittest.TestCase):
    def test_a_record_is_read_as_a_paper_with_its_abstract(self):
        with patch.dict("os.environ", {"DA_SELFTEST": ""}), patch.object(teaching, "get_json", return_value=RAW) as asked:
            got = teaching.eric('dance AND (beginners OR novice)')
        import urllib.parse
        url = asked.call_args[0][0]
        self.assertTrue(url.startswith("https://api.ies.ed.gov/eric/?"))
        # the search goes as it is written, and only peer-reviewed records are asked for
        self.assertEqual(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["search"], ["(dance AND (beginners OR novice)) AND peerreviewed:T"])
        # a record with a short abstract or with no address is left out; the title is read as text
        self.assertEqual([(p["url"], p["kind"], p["title"], p["authors"], p["year"], p["journal"], p["cited_by"]) for p in got],
                         [("https://eric.ed.gov/?id=EJ1014630", "paper", 'Barriers to "Dance" Training', "Aujla, Imogen J.; Redding, Emma", "2013", "British Journal of Special Education", 0)])
        self.assertEqual(got[0]["text"], ABSTRACT)
        with patch.object(teaching, "get_json") as never:
            self.assertEqual(teaching.eric(""), [])
        never.assert_not_called()

    def test_the_subjects_asked_of_it_are_listed_and_the_learners_side_is_asked_of_it_alone(self):
        by_key = {i[0]: i for i in teaching.SCIENCE}
        self.assertEqual(sorted(k for k in teaching.ERIC if k not in by_key), [])
        self.assertEqual(sorted(k for k in teaching.ERIC if k not in teaching.LISTED), [])
        for key, wiki, query, tags in teaching.LEARNER_SCIENCE:
            self.assertEqual((wiki, query, key in teaching.ERIC, key in teaching.ARXIV, bool(tags), all(t in teaching.PRACTICES for t in tags)), ("", "", True, False, True, True), key)
        key = teaching.LEARNER_SCIENCE[0][0]
        with patch.object(teaching, "eric", return_value=[{"url": "https://eric.ed.gov/?id=EJ1", "kind": "paper", "title": "t", "authors": "a", "year": "2013", "journal": "j", "cited_by": 0, "text": ABSTRACT}] * 2) as third, \
                patch.object(teaching, "europe_pmc", return_value=[]) as first, patch.object(teaching, "arxiv") as second:
            src = teaching.science_sources(by_key[key])
        self.assertEqual((len(src), third.call_args[0][0], [c[0][0] for c in first.call_args_list], second.call_count, src.unanswered), (2, teaching.ERIC[key], [""], 0, []))

    def test_a_note_says_which_indexes_it_was_read_from_and_an_index_that_is_away_costs_no_question(self):
        by_key = {i[0]: i for i in teaching.SCIENCE}
        item = by_key[teaching.LEARNER_SCIENCE[0][0]]
        paper = {"url": "https://eric.ed.gov/?id=EJ1", "kind": "paper", "title": "t", "authors": "a", "year": "2013", "journal": "j", "cited_by": 0, "text": ABSTRACT}
        found = dict(NOTE, tags=[], findings=[{"finding": "Learners could not tell left from right when the teacher faced them.", "quote": "they could not tell left from right when the teacher faced them", "source": paper["url"]},
                                               {"finding": "Naming the difficulty before the step brought learners back.", "quote": "a teacher who named the difficulty before the step", "source": paper["url"]}])
        model = Model(note=found)
        with patch.object(teaching, "eric", return_value=[paper, dict(paper, url="https://eric.ed.gov/?id=EJ2")]), patch.object(teaching, "europe_pmc", return_value=[]), patch.object(teaching, "warn"):
            note = teaching.science_note(item, model)
        self.assertEqual((note["status"], note["read_from"], len(note["findings"]), note["tags"], len(model.asked)), ("ok", ["ERIC"], 2, ["regression", "normalise_mistakes"], 1))
        self.assertEqual(note["eric_search"], teaching.ERIC[item[0]])                 # the note says which search it was read with
        away = Model(note=found)
        with patch.object(teaching, "eric", side_effect=TimeoutError()), patch.object(teaching, "europe_pmc", return_value=[]), patch.object(teaching, "warn"):
            left = teaching.science_note(item, away)
        self.assertEqual((left["status"], left["indexes_that_did_not_answer"], left["read_from"], "eric_search" in left, away.asked), ("index_away", ["ERIC"], [], False, []))
        # a paper of the open search is not a listed subject and says nothing about indexes
        with patch.object(teaching, "warn"):
            self.assertNotIn("read_from", teaching.science_note(("paper-x", "", "", []), Model(note=found), sources=[paper], topic="t"))

    def test_a_subject_on_which_nothing_stood_is_read_now_from_the_index_that_holds_its_field(self):
        now = common.now_iso()
        stood = {i[0]: {"key": i[0], "status": "ok", "written_at": now, "question": teaching.QUESTION} for i in teaching.SCIENCE}
        self.assertEqual(teaching.pick_science(stood, len(teaching.SCIENCE), DAY), [])
        # read a week ago from the index of medicine, its sources not about it: without this day's rule it would wait a month
        thin = dict(stood, mentoring=dict(stood["mentoring"], status="thin", said_not_about_it=True), beginners=dict(stood["beginners"], status="thin"))
        self.assertEqual([i[0] for i in teaching.pick_science(thin, len(teaching.SCIENCE), DAY)], ["mentoring"])           # "beginners" is not asked of the new index and keeps its month
        # once it was asked of that index it waits like any other subject, whatever the note says
        asked = dict(thin, mentoring=dict(thin["mentoring"], read_from=["ERIC", "Europe PMC"]))
        self.assertEqual(teaching.pick_science(asked, len(teaching.SCIENCE), DAY), [])
        # the three subjects of the learner's own side were never read: they come before it
        learner = [i[0] for i in teaching.LEARNER_SCIENCE]
        fresh = {k: v for k, v in thin.items() if k not in learner}
        self.assertEqual([i[0] for i in teaching.pick_science(fresh, len(teaching.SCIENCE), DAY)], learner + ["mentoring"])

    def test_a_search_that_was_changed_is_read_again_at_once(self):
        """The first run against the index (23 December 2026) showed that the three searches of the learner's side brought records that
        were not about them; a search tried by hand had been counted, not read. A corrected search must not wait a month for its turn."""
        now, learner = common.now_iso(), [i[0] for i in teaching.LEARNER_SCIENCE]
        stood = {i[0]: {"key": i[0], "status": "ok", "written_at": now, "question": teaching.QUESTION} for i in teaching.SCIENCE}
        # as the notes stood after that first run: read from the index, with no word of which search; one of the three even stood
        first_run = dict(stood, **{k: dict(stood[k], status="thin" if n else "ok", read_from=["ERIC"]) for n, k in enumerate(learner)},
                         mentoring=dict(stood["mentoring"], read_from=["ERIC", "Europe PMC"]))
        self.assertEqual([i[0] for i in teaching.pick_science(first_run, len(teaching.SCIENCE), DAY)], learner)        # all three, and not the subject whose search was not changed
        # read with today's search, each waits its usual time, standing or not
        read = dict(first_run, **{k: dict(first_run[k], eric_search=teaching.ERIC[k]) for k in learner})
        self.assertEqual(teaching.pick_science(read, len(teaching.SCIENCE), DAY), [])
        # and any note read with a search that is no longer the one written is read again, whatever it says
        older = dict(read, mentoring=dict(read["mentoring"], eric_search="dance AND mentor"))
        self.assertEqual([i[0] for i in teaching.pick_science(older, len(teaching.SCIENCE), DAY)], ["mentoring"])
        self.assertEqual((teaching.eric_search_stands("beginners", {"status": "thin"}), teaching.eric_search_stands("mentoring", {"status": "ok"}), teaching.eric_search_stands("mentoring", {"status": "thin"})),
                         (True, True, False))
        # every search of the learner's side is held to the index's own descriptor for dance
        for k in learner:
            self.assertIn('subject:', teaching.ERIC[k]); self.assertIn('Dance', teaching.ERIC[k])


class ANoteThatStoodAndASearchThatWasChanged(Project):
    def test_the_note_is_kept_says_so_and_is_not_asked_again_every_night(self):
        """atlas_daily 153, 23 December 2026: 'what learners say helped' stood on its first search, was read again with the corrected one, did
        not stand, and was kept without a word, so that it stayed first in the night's order for good."""
        import os
        from .common import jload, jsave
        key = teaching.LEARNER_SCIENCE[1][0]
        jsave("tutorial_results.json", LESSONS)
        jsave("pedagogy/research_state.json", {"paper_first": len(teaching.FIRST_QUERIES), "paper_search": 5})
        for i in teaching.SCIENCE:                               # every subject stands and is fresh, so that only the one whose search changed is due
            jsave("pedagogy/science/%s.json" % i[0], {"key": i[0], "status": "ok", "written_at": common.now_iso(), "question": teaching.QUESTION, "tags": ["imagery"],
                                                       "principle": "p", "findings": [], "for_the_teacher": [], "sources": [], "topic": i[0]})
        stood = dict(jload("pedagogy/science/%s.json" % key), read_from=["ERIC"], principle="what the first search gave")
        jsave("pedagogy/science/%s.json" % key, stood)
        paper = {"url": "https://eric.ed.gov/?id=EJ9", "kind": "paper", "title": "t", "authors": "a", "year": "2016", "journal": "j", "cited_by": 0, "text": ABSTRACT}
        model = Model(note=dict(NOTE, tags=[], findings=[], relevant=False))          # the reader finds the new records not about the subject
        def night():
            with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "ytdlp_search", return_value=[]), patch.object(teaching, "europe_pmc", return_value=[]), \
                    patch.object(teaching, "arxiv", return_value=[]), patch.object(teaching, "eric", return_value=[paper, dict(paper, url="https://eric.ed.gov/?id=EJ10")]), \
                    patch("pipeline.sources.wiki_page", return_value=None), patch.object(common, "log"), patch.object(common, "warn"), patch.object(teaching, "warn"):
                return teaching.run(budget=0, science=3)
        c = night()["counters"]
        kept = jload("pedagogy/science/%s.json" % key)
        self.assertEqual((c.get("science_kept"), c.get("science_kept_and_its_newer_search_did_not_stand"), kept["status"], kept["principle"], kept["eric_search"] == teaching.ERIC[key]),
                         (1, 1, "ok", "what the first search gave", True))
        self.assertEqual((kept["newer_search_did_not_stand"]["status"], kept["newer_search_did_not_stand"]["said_not_about_it"], kept["newer_search_did_not_stand"]["sources"]),
                         ("thin", True, ["https://eric.ed.gov/?id=EJ9", "https://eric.ed.gov/?id=EJ10"]))
        # the next night does not ask about it again
        asked = len(model.asked)
        c2 = night()["counters"]
        self.assertEqual((len(model.asked) - asked, c2.get("science_kept")), (0, None))


class TheSelfTestReachesNoNetwork(unittest.TestCase):
    def test_under_the_self_test_the_network_is_refused_and_the_host_is_named(self):
        """A subject of study is asked of an index over the network. A test that forgets the stand-in passes on a machine with no network and
        can fail on the night's machine, where the index answers, and a failing self-test stops the whole night. Found on 23 December 2026, the
        day the index of education was added: two older tests reached for it."""
        import os
        from unittest.mock import MagicMock
        kept, net = list(common.SELFTEST_REACHED), MagicMock(side_effect=AssertionError("the network"))
        try:
            # the opener is "the real one" here: the same object the module kept when it was loaded
            with patch.dict(os.environ, {"DA_SELFTEST": "1"}), patch("urllib.request.urlopen", net), patch.object(common, "_URLOPEN", net):
                with self.assertRaises(OSError):
                    common.http("https://api.ies.ed.gov/eric/?search=dance")
                # a reader of an index that is reached with no stand-in finds the index away, as on a night it does not answer
                with patch.object(teaching, "warn"):
                    left = teaching.science_note(next(i for i in teaching.SCIENCE if i[0] == teaching.LEARNER_SCIENCE[0][0]), Model())
            net.assert_not_called()
            self.assertEqual((common.SELFTEST_REACHED[len(kept):], left["status"], left["indexes_that_did_not_answer"]), (["api.ies.ed.gov", "api.ies.ed.gov"], "index_away", ["ERIC"]))
        finally:
            common.SELFTEST_REACHED[:] = kept

    def test_a_test_that_gives_the_opener_a_stand_in_is_not_refused_and_neither_is_the_night(self):
        import os
        # under the self-test, with a stand-in for the opener: the request goes to the stand-in
        with patch.dict(os.environ, {"DA_SELFTEST": "1"}), patch("urllib.request.urlopen", side_effect=TimeoutError("as if the service were slow")) as stand_in, patch.object(common.time, "sleep"):
            with self.assertRaises(Exception) as caught:
                common.http("https://api.ies.ed.gov/eric/?search=dance", retries=0)
        self.assertEqual((stand_in.call_count, "stand-in" in str(caught.exception)), (1, False))
        # outside the self-test nothing is refused, whatever the opener is
        with patch.dict(os.environ, {"DA_SELFTEST": ""}):
            self.assertIsNone(common.refuse_in_selftest("https://api.ies.ed.gov/eric/"))


if __name__ == "__main__":
    unittest.main()
