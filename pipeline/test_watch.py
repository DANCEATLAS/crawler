"""The watch (watch.py): the free model that searches is found by asking and remembered, an answer with no source is not
kept, the round moves only when a question was answered, and the key never reaches a record."""
import json
import os
import tempfile
import unittest

from . import checklist as C
from . import watch as W
from .common import HttpError

FOUND = {"candidates": [{"content": {"parts": [{"text": "A first pair of standalone glasses went on sale in the autumn."}]},
                         "groundingMetadata": {"webSearchQueries": ["augmented reality glasses price 2026"],
                                               "groundingChunks": [{"web": {"uri": "https://example.org/a", "title": "A"}}, {"web": {"uri": "https://example.org/b", "title": "B"}}, {"web": {"uri": "https://example.org/a", "title": "A"}}]}}]}
MEMORY = {"candidates": [{"content": {"parts": [{"text": "As far as I remember, glasses exist."}]}}]}
NEWER = {"steps": [{"type": "google_search_call", "arguments": {"queries": ["dance app retention"]}},
                   {"type": "model_output", "content": [{"type": "text", "text": "Few stay after three months.", "annotations": [{"type": "url_citation", "url": "https://example.org/c", "title": "C"}]}]}]}


class Engine:
    """The provider, as far as the watch sees it: which lite models exist and what each answers to a question with a search."""
    enabled, gemini_key = True, "THE-KEY"

    def __init__(self, answers, names=("gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite")):
        self.answers, self.names, self.asked = answers, names, []

    def gemini_models(self, strong=False):
        return list(self.names)

    def _model_http(self, provider, model, token_key, settings, url, **kw):
        self.asked.append((model, kw["json_body"]["contents"][0]["parts"][0]["text"], kw["json_body"].get("tools")))
        answer = self.answers.get(model)
        if isinstance(answer, list):
            answer = answer.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return 200, json.dumps(answer or {}), {}


class Base(unittest.TestCase):
    def folder(self, **files):
        root = tempfile.mkdtemp()
        for rel, obj in files.items():
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(obj, fh)
        return root

    def read(self, root, *rel):
        with open(os.path.join(root, *rel), encoding="utf-8") as fh:
            return json.load(fh)


class Finding(Base):
    def test_the_model_that_searches_is_found_by_asking_and_asked_first_from_then_on(self):
        refusal = HttpError(400, '{"error": {"message": "Search grounding is not available on the free tier for this model."}}', "https://x/models/m:generateContent?key=THE-KEY")
        llm = Engine({"gemini-2.5-flash-lite": refusal, "gemini-3.5-flash-lite": FOUND})
        root = self.folder()
        rec = W.run(root, llm)
        state = self.read(root, "pipeline_state", "watch.json")
        self.assertEqual([m for m, _, _ in llm.asked], ["gemini-2.5-flash-lite", "gemini-3.5-flash-lite"])        # the older lite model first: the price page gives it the free search; never the flash model
        self.assertEqual(llm.asked[0][2], [{"google_search": {}}])
        self.assertEqual((state["models"]["gemini-2.5-flash-lite"]["searches"], state["models"]["gemini-3.5-flash-lite"]["searches"], state["turn"]), (False, True, 1))
        self.assertIn("not available on the free tier", state["models"]["gemini-2.5-flash-lite"]["said"])
        a = state["answers"][0]
        self.assertEqual((a["subject"], a["model"], [s["url"] for s in a["sources"]], a["searched"]), ("glasses", "gemini-3.5-flash-lite", ["https://example.org/a", "https://example.org/b"], ["augmented reality glasses price 2026"]))
        self.assertEqual((rec["errors"], rec["counters"]["answered"], rec["counters"]["refused_or_failed"], rec["counters"]["models_that_search"]), ([], 1, 1, 1))
        llm = Engine({"gemini-2.5-flash-lite": refusal, "gemini-3.5-flash-lite": FOUND})
        W.run(root, llm)
        self.assertEqual([m for m, _, _ in llm.asked], ["gemini-3.5-flash-lite"])                                # the one that works; the refuser is left alone for a month
        self.assertIn("Voice assistants", llm.asked[0][1])                                                       # the next subject of the round
        out = self.read(root, "public", "catalog", "watch.json")
        self.assertEqual((out["contract"], out["answered"], out["subjects"]["glasses"]["by"], out["subjects"]["funders"]["last_answered"]), ("da_watch_v1", 2, "gemini-3.5-flash-lite", None))

    def test_the_key_never_reaches_a_record(self):
        class Odd(Exception):
            def __str__(self):
                return "could not reach https://x/models/m:generateContent?key=THE-KEY"
        llm = Engine({"gemini-2.5-flash-lite": Odd(), "gemini-3.5-flash-lite": HttpError(403, "denied for key=THE-KEY&alt=json", "https://x?key=THE-KEY")})
        root = self.folder()
        rec = W.run(root, llm)
        with open(os.path.join(root, "pipeline_state", "watch.json"), encoding="utf-8") as fh:
            kept = fh.read()
        self.assertNotIn("THE-KEY", kept + json.dumps(rec))
        self.assertIn("no free model answered with a search tonight", rec["notes"][0])
        self.assertEqual(json.loads(kept)["models"]["gemini-2.5-flash-lite"]["said"], "Odd")

    def test_an_answer_that_names_no_source_is_not_kept_and_the_round_does_not_move(self):
        llm = Engine({"gemini-2.5-flash-lite": MEMORY, "gemini-3.5-flash-lite": MEMORY})
        root = self.folder()
        rec = W.run(root, llm)
        state = self.read(root, "pipeline_state", "watch.json")
        self.assertEqual((state.get("answers"), state.get("turn"), rec["counters"]["answered_with_no_source"], rec["counters"].get("answered")), (None, None, 2, None))
        self.assertEqual(state["models"]["gemini-2.5-flash-lite"]["said"], "it answered and named no source")
        llm = Engine({"gemini-2.5-flash-lite": FOUND})
        W.run(root, llm)
        self.assertEqual(llm.asked, [])                                                                          # both were found not to search; they are asked again in a month

    def test_the_provider_answers_in_either_of_its_two_shapes(self):
        self.assertEqual(W.read_answer(NEWER), ("Few stay after three months.", [{"title": "C", "url": "https://example.org/c"}], ["dance app retention"]))
        self.assertEqual(W.read_answer(MEMORY)[1:], ([], []))
        self.assertEqual(W.read_answer(None), ("", [], []))

    def test_no_model_does_not_fail_and_the_file_says_nothing_was_answered(self):
        llm = Engine({})
        llm.enabled = False
        root = self.folder()
        rec = W.run(root, llm)
        self.assertEqual((rec["errors"], "the watch asked nothing tonight" in rec["notes"][0], self.read(root, "public", "catalog", "watch.json")["answered"]), ([], True, 0))


class Forecasts(Base):
    def test_a_forecast_whose_day_has_come_is_read_once_after_the_nights_subject(self):
        doc = {"items": [{"id": "F5.1", "text": "Glasses under 1,500 dollars are on sale", "forecast": {"by": "2026-01-01", "probability": 0.3, "made": "2025-12-13", "came_true": None}},
                         {"id": "F5.2", "text": "Not due", "forecast": {"by": "2099-01-01", "probability": 0.3, "came_true": None}},
                         {"id": "F5.3", "text": "Scored by a session", "forecast": {"by": "2026-01-01", "probability": 0.3, "came_true": False}}]}
        scored = {"candidates": [{"content": {"parts": [{"text": "No. The cheapest pair found costs more."}]}, "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://example.org/p", "title": "P"}}]}}]}
        llm = Engine({"gemini-2.5-flash-lite": [FOUND, scored]})
        root = self.folder(**{"pipeline_state/checklist.json": doc})
        rec = W.run(root, llm)
        state = self.read(root, "pipeline_state", "watch.json")
        self.assertEqual((list(state["forecasts"]), state["forecasts"]["F5.1"]["reads"], rec["counters"]["forecasts_scored"], len(llm.asked)), (["F5.1"], "no", 1, 2))
        self.assertIn("Glasses under 1,500 dollars are on sale", llm.asked[1][1])
        llm = Engine({"gemini-2.5-flash-lite": [FOUND]})
        W.run(root, llm)
        self.assertEqual(len(llm.asked), 1)                                                                      # read once; a session writes the score into the list


class OnTheList(Base):
    def test_a_subject_of_the_watch_is_a_line_with_the_day_it_was_last_answered(self):
        root = self.folder(**{"public/catalog/watch.json": {"subjects": {"glasses": {"last_answered": "2026-12-13", "current": True, "by": "gemini-2.5-flash-lite", "found_at": [{}, {}]},
                                                                               "funders": {"last_answered": None}, "the_market": {"last_answered": "2026-06-01", "current": False, "by": "m", "found_at": []}}}})
        world = C.World(root)
        self.assertEqual(world.resolve("watch", "glasses")[1:], ("partial", "last answered on 2026-12-13 by gemini-2.5-flash-lite, with 2 addresses; one model's reading, read by no session"))
        self.assertEqual((world.resolve("watch", "funders")[1], world.resolve("watch", "the_market")[1], world.resolve("watch", "no_such_subject")), ("nothing", "paper", None))
        self.assertEqual(world.everything("watch"), list(W.SUBJECTS))


# ------------------------------------------------------------------ the studies (13 December 2026): what reaches the list from outside with no search
import re
from unittest import mock

from .test_checklist_work import Models, source

ABSTRACT = ("Background: adults who begin a dance class often stop within weeks, and little is known about what keeps them. Methods: two hundred and forty beginners were followed for six months "
            "in weekly classes that either kept one partner for the whole course or changed partners every week. Results: by the sixth week about half of all the beginners had stopped coming; "
            "those who kept one partner stayed for longer than those who changed. Conclusions: who a beginner dances with matters to whether the beginner stays. Study number %d.")


def study(n, published=None, text=None):
    return {"address": "https://europepmc.org/article/MED/%d" % n, "title": "A study of beginners, number %d" % n, "published": published or "2026-11-%02d" % (20 - n), "journal": "A journal", "text": text or ABSTRACT % n}


def index_of(*papers):
    def index(query, day):
        index.asked.append(query)
        return list(papers), True
    index.asked = []
    return index


def claims(user):
    return re.findall(r"^ITEM (\d+)\nABSTRACT: .*\nCLAIM: (.+)$", user, re.M)


def a_checker(*fragments, bears=True):
    """A second model that says the abstract said a claim only when the claim holds one of these words. The false claim holds none of them."""
    def answer(system, user):
        return {"verdicts": [{"n": int(n), "said": any(f in c for f in fragments), "bears": bears, "why": "read"} for n, c in claims(user)]}
    return answer


def yes_to_every_claim(system, user):
    return {"verdicts": [{"n": int(n), "said": True, "bears": True, "why": "fine"} for n, _ in claims(user)]}


READING = {"studies": [{"n": 1, "says": "Roughly one beginner in two had left by week six, and beginners with a fixed partner lasted longer.", "touches": "T2", "how": "against", "why": "leaving is early and tied to the partner"},
                       {"n": 2, "nothing": True},
                       {"n": 3, "says": "Beginners with one partner lasted longer.", "touches": "Z9", "how": "supports", "why": "no such line"},
                       {"n": 4, "says": "By the sixth week about half of all the beginners had stopped coming.", "touches": "T1", "how": "supports", "why": "the abstract's own sentence"}]}


class Studies(Base):
    def root(self, **files):
        return self.folder(**dict({"pipeline_state/checklist.json": source()}, **files))

    def test_a_night_reads_one_subjects_newest_studies_and_keeps_what_a_second_model_confirms(self):
        llm, index, root = Models(READING, a_checker("one beginner in two")), index_of(study(1), study(2), study(3), study(4)), self.root()
        rec = W.run(root, llm, index)
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        subject = list(W.STUDIES)[0]
        self.assertEqual((index.asked, st["turn"], len(st["seen"][subject]), st["read"][subject], st["kept"][subject]), ([W.STUDIES[subject]], 1, 4, 4, 1))
        kept = st["found"][0]
        self.assertEqual((kept["subject"], kept["touches"], kept["how"], kept["by"], kept["address"]), (subject, "T2", "against", {"read": "lite-a", "confirmed": "lite-b"}, "https://europepmc.org/article/MED/1"))
        c = rec["counters"]
        self.assertEqual((rec["errors"], c["studies_new"], c["studies_read"], c["readings_made"], c["readings_kept"], c["readings_dropped_as_copied"], c["readings_dropped_as_unplaced"], c["questions_about_studies"]),
                         ([], 4, 4, 1, 1, 1, 1, 2))                                                               # the reading that names no line of the index and the one that repeats the abstract never reach the checker
        shown = claims(llm.asked[1][1])
        self.assertEqual((llm.asked[1][2], len(shown)), (("lite-a",), 2))                                          # a different model checks; it is shown the reading and one false claim
        self.assertIn(W.false_claim(C.read_lines(source(), C.World(root))[0], subject, kept["on"])[0], [c for _, c in shown])
        out = self.read(root, "public", "catalog", "watch.json")
        self.assertEqual((out["subjects"][subject]["studies"], out["readings_kept"], out["read_outside"][0]["says"], len(out["subjects_no_open_index_answers"])),
                         ({"index": W.indexes_of(subject), "last_read": kept["on"], "current": True, "read": 4, "kept": 1}, 1, kept["says"], len(W.SUBJECTS) - len(W.STUDIES)))
        world = C.World(root)
        self.assertEqual((world.resolve("watch", subject)[1], world.resolve("watch", "glasses")[1]), ("partial", "nothing"))
        self.assertIn("no open index of studies answers what it asks", world.resolve("watch", "glasses")[2])
        self.assertIn("4 new studies read", world.resolve("watch", subject)[2])

    def test_a_checker_that_says_a_study_reported_the_false_claim_keeps_nothing(self):
        llm, root = Models(READING, yes_to_every_claim), self.root()
        rec = W.run(root, llm, index_of(study(1), study(2), study(3), study(4)))
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        self.assertEqual((st["found"], st["seen"], st["turn"], rec["counters"]["studies_control_failed"], rec["counters"].get("readings_kept")), ([], {}, 1, 1, None))   # not marked as read: they come again in the subject's next turn
        self.assertIn("nothing was kept", rec["notes"][-1])

    def test_one_model_alone_keeps_nothing_and_the_round_waits(self):
        llm, root = Models(READING, names=("lite-a",)), self.root()
        rec = W.run(root, llm, index_of(study(1)))
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        self.assertEqual((st["found"], st["seen"], st.get("turn"), rec["counters"]["studies_no_second_model"], rec["errors"]), ([], {}, None, 1, []))

    def test_an_index_that_does_not_answer_fails_no_night_and_its_address_reaches_no_record(self):
        def index(query, day):
            raise RuntimeError("could not reach https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" + query)
        llm, root = Models(), self.root()
        rec = W.run(root, llm, index)
        self.assertEqual((rec["errors"], rec["counters"]["the_index_of_studies_did_not_answer"], llm.asked), ([], 1, []))
        self.assertNotIn("ebi.ac.uk", json.dumps(rec))
        self.assertEqual(self.read(root, "pipeline_state", "watch.json")["studies"].get("turn"), None)

    def test_the_second_index_is_read_with_the_first_and_one_of_them_away_does_not_stop_the_night(self):
        # 17 December 2026: the first index is one of the life sciences, and it had been away for hours. The makers of motion and of music
        # and the builders of talking machines post their newest work as preprints in another (the list's line F8.1.4).
        subject = list(W.STUDIES)[0]
        self.assertIn(subject, W.ALSO_ASKED)
        self.assertTrue(all(k in W.STUDIES and "abs:" in q and "ABSTRACT:" not in q for k, q in W.ALSO_ASKED.items()))
        self.assertEqual((W.indexes_of(subject), W.indexes_of("why_people_stay"), W.indexes_of("glasses")), ("Europe PMC and arXiv (preprints)", "Europe PMC", None))
        preprint = lambda n, published: {"address": "https://arxiv.org/abs/2612.0000%d" % n, "title": "A preprint, number %d" % n, "published": published,
                                         "journal": "arXiv (a preprint: not reviewed)", "text": ABSTRACT % n}

        def second(query, day):
            second.asked.append(query)
            return [preprint(7, "2026-12-10"), preprint(8, "2026-11-01")]
        second.asked = []
        nothing = {"studies": [{"n": k, "nothing": True} for k in range(1, 6)]}
        # both answer: the newest of the two together are read, newest first, and the reader is told which is a preprint
        llm, root = Models(nothing), self.root()
        rec = W.run(root, llm, index_of(study(1), study(2)), second)
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        self.assertEqual((second.asked, st["nights"][-1]["from_the_second_index"], st["nights"][-1]["in_the_index"], st["seen"][subject][0], rec["counters"]["studies_new"]),
                         ([W.ALSO_ASKED[subject]], 2, 4, "https://arxiv.org/abs/2612.00007", 4))
        self.assertIn("arXiv (a preprint: not reviewed)", llm.asked[0][1])

        # the first index away: the subject is read from the second, and the night is no error
        def down(query, day):
            raise HttpError(503, '{"errMsg": "Search service is temporarily unavailable"}', "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=x")
        llm, root = Models(nothing), self.root()
        rec = W.run(root, llm, down, second)
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        self.assertEqual((rec["errors"], rec["counters"].get("one_index_of_studies_did_not_answer"), rec["counters"].get("the_index_of_studies_did_not_answer"), st["turn"], st["nights"][-1]["index_away"], len(st["seen"][subject])),
                         ([], 1, None, 1, "Europe PMC", 2))

        # both away: nothing is read, no model is asked, and the same subject waits for tomorrow
        def also_down(query, day):
            raise TimeoutError()
        llm, root = Models(nothing), self.root()
        rec = W.run(root, llm, down, also_down)
        self.assertEqual((rec["errors"], rec["counters"]["the_index_of_studies_did_not_answer"], llm.asked, self.read(root, "pipeline_state", "watch.json")["studies"].get("turn")), ([], 1, [], None))
        self.assertNotIn("ebi.ac.uk", json.dumps(rec))
        # an index that answers with a page of markup said nothing worth keeping: the record keeps the code only
        page = HttpError(500, '<!doctype html> <html lang="en"> <head> <script> // Detect if JS is on </script>', "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=x")
        self.assertEqual((W.what_it_said(page), W.what_it_said(HttpError(503, '{"errMsg": "Search service is temporarily unavailable"}', "https://example.org"))),
                         ("500", '503 {"errMsg": "Search service is temporarily unavailable"}'))
        # a subject whose field is not in the second index never asks it
        llm, root, second.asked = Models(nothing), self.root(**{"pipeline_state/watch.json": {"studies": {"turn": 1}}}), []
        W.run(root, llm, index_of(study(1)), second)
        self.assertEqual((second.asked, list(W.STUDIES)[1] in W.ALSO_ASKED), ([], False))

    def test_a_study_is_read_once_and_the_round_goes_to_the_next_subject(self):
        index, root = index_of(study(1), study(2)), self.root()
        W.run(root, Models({"studies": [{"n": 1, "nothing": True}, {"n": 2, "nothing": True}]}), index)
        llm = Models({"studies": [{"n": 1, "nothing": True}, {"n": 2, "nothing": True}]})
        W.run(root, llm, index)
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        first, second = list(W.STUDIES)[:2]
        self.assertEqual((index.asked, st["turn"], sorted(st["last_read"]), [n["how"] for n in st["nights"]]), ([W.STUDIES[first], W.STUDIES[second]], 2, sorted([first, second]), ["nothing for the list", "nothing for the list"]))
        for _ in range(len(W.STUDIES) - 1):                       # the round comes back to the first subject: nothing there is new, and no model is asked
            llm = Models({"studies": []})
            W.run(root, llm, index)
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        self.assertEqual((st["nights"][-1]["subject"], st["nights"][-1]["how"], llm.asked, st["read"][first]), (first, "nothing new", [], 2))

    def test_the_index_is_asked_for_the_newest_and_what_is_old_or_has_no_abstract_is_left(self):
        def result(id_, day, text):
            return {"id": id_, "source": "MED", "title": "Title %s." % id_, "firstPublicationDate": day, "abstractText": text, "journalInfo": {"journal": {"title": "J"}}}
        long = "<h4>Background</h4> " + "word " * 120
        answer = {"resultList": {"result": [result("1", "2026-10-01", long), result("2", "2026-12-01", long), result("3", "2026-11-01", "too short"), result("4", "2019-01-01", long),
                                            {"id": "5", "source": "PPR", "title": "A preprint", "firstPublicationDate": "2026-12-05", "abstractText": long}]}}
        asked = []

        def get_json(url, **kw):
            asked.append(url)
            return answer
        with mock.patch("pipeline.common.get_json", get_json):
            papers, newest_first = W.newest_studies('ABSTRACT:dance', "2026-12-13")
        self.assertEqual(([p["address"].rsplit("/", 2)[1:] for p in papers], newest_first, papers[0]["journal"], "<" in papers[0]["text"]), ([["PPR", "5"], ["MED", "2"], ["MED", "1"]], False, "a preprint", False))
        self.assertTrue("P_PDATE_D" in asked[0] and "FIRST_PDATE" in asked[0] and "2024-12-13" in asked[0] and "key" not in asked[0])
        calls = []

        def refuses_the_order(url, **kw):
            calls.append(url)
            if "sort=" in url:
                raise HttpError(400, "bad sort", url)
            return answer
        with mock.patch("pipeline.common.get_json", refuses_the_order):
            papers, _ = W.newest_studies('ABSTRACT:dance', "2026-12-13")
        self.assertEqual((len(calls), "sort=" in calls[1], len(papers)), (2, False, 3))                             # asked again without the order, and ordered here

    def test_a_reading_that_repeats_the_abstracts_words_is_not_in_its_own_words(self):
        self.assertFalse(W.in_its_own_words("By the sixth week about half of all the beginners had stopped coming.", ABSTRACT % 1))
        self.assertTrue(W.in_its_own_words("Roughly one beginner in two had left by week six.", ABSTRACT % 1))

    def test_the_list_shows_what_was_read_outside_and_counts_what_speaks_against_a_line(self):
        root = self.root()
        W.run(root, Models(READING, a_checker("one beginner in two")), index_of(study(1), study(2), study(3), study(4)))
        C.run(root)
        pic = self.read(root, "public", "catalog", "checklist.json")["picture"]["read_outside"]
        self.assertEqual((pic["readings_kept"], pic["against_a_line"], pic["lines_a_reading_bears_on"], pic["read_in_studies"], pic["answered_by_a_search"]), (1, 1, 1, 1, 0))
        with open(os.path.join(root, "CHECKLIST.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("## What the watch read outside (1 readings of studies", text)
        self.assertIn("**against T2** · Roughly one beginner in two had left by week six", text)


class EverySubjectHasARoute(Base):
    """29 December 2026. On 27 December five subjects of what the owner calls the heart of the product were added to the round of the search only,
    the half no free model has ever answered, and the ledger said the night asks them. The list's page said "nothing" beside each, and no session read it."""

    def root(self, **files):
        return self.folder(**dict({"pipeline_state/checklist.json": source()}, **files))

    def test_a_subject_is_read_from_an_index_or_is_named_as_one_only_a_search_answers(self):
        both = [k for k in W.SUBJECTS if k in W.STUDIES and k in W.ONLY_A_SEARCH_ANSWERS]
        neither = [k for k in W.SUBJECTS if k not in W.STUDIES and k not in W.ONLY_A_SEARCH_ANSWERS]
        self.assertEqual((both, neither, [k for k in list(W.STUDIES) + list(W.ONLY_A_SEARCH_ANSWERS) if k not in W.SUBJECTS]), ([], [], []))
        self.assertTrue(all(W.STUDIES[k] or k in W.ALSO_ASKED for k in W.STUDIES))                               # a subject of studies has at least one index that is asked
        for k in ("eyes_for_movement", "joints_from_one_camera", "music_that_follows_the_dancer", "movement_and_music_together"):
            self.assertIn(k, W.STUDIES)                                                                           # the heart of the product is asked of an index that answers
        self.assertEqual((W.indexes_of("eyes_for_movement"), W.indexes_of("doors_of_the_video_platforms")), ("arXiv (preprints)", None))

    def test_the_public_file_names_the_subjects_nothing_answers_at_night_and_where_each_is_read_instead(self):
        root = self.root()
        rec = W.run(root, Models(), index_of())
        out = self.read(root, "public", "catalog", "watch.json")["subjects_nothing_answers_at_night"]
        self.assertEqual((list(out), out["doors_of_the_video_platforms"], out["funders"]), (list(W.ONLY_A_SEARCH_ANSWERS), "the monthly check of the web, part g", "nowhere"))
        c = rec["counters"]
        self.assertEqual((c["subjects_an_index_of_studies_is_asked_about"], c["subjects_nothing_answers_at_night"], c["of_them_read_nowhere_else"]), (len(W.STUDIES), 7, 3))
        answered = {"answers": [{"on": rec["started"][:10], "subject": "funders", "model": "m", "says": "s", "sources": [{"url": "https://example.org"}], "searched": []}]}
        root = self.root(**{"pipeline_state/watch.json": answered})                                              # the day a model searches, a subject it answered leaves this list by itself
        W.run(root, Models(), index_of())
        self.assertNotIn("funders", self.read(root, "public", "catalog", "watch.json")["subjects_nothing_answers_at_night"])

    def test_a_subject_whose_field_is_in_the_second_index_only_is_read_from_it_alone(self):
        subject = "eyes_for_movement"
        self.assertIsNone(W.STUDIES[subject])
        at = list(W.STUDIES).index(subject)
        preprint = lambda n: {"address": "https://arxiv.org/abs/2612.1000%d" % n, "title": "A test of motion in video, number %d" % n, "published": "2026-12-1%d" % n,
                              "journal": "arXiv (a preprint: not reviewed)", "text": ABSTRACT % n}

        def second(query, day):
            second.asked.append(query)
            return [preprint(1), preprint(2)]
        second.asked = []
        first = index_of(study(1))
        root = self.root(**{"pipeline_state/watch.json": {"studies": {"turn": at}}})
        rec = W.run(root, Models({"studies": [{"n": 1, "nothing": True}, {"n": 2, "nothing": True}]}), first, second)
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        night = st["nights"][-1]
        self.assertEqual((first.asked, second.asked, st["turn"], night["subject"], night["in_the_index"], night["from_the_second_index"], night["given_newest_first"], rec["errors"]),
                         ([], [W.ALSO_ASKED[subject]], at + 1, subject, 2, 2, True, []))
        # the second index away: nothing is read, the subject waits, and the night is no error
        def down(query, day):
            raise TimeoutError()
        root = self.root(**{"pipeline_state/watch.json": {"studies": {"turn": at}}})
        rec = W.run(root, Models(), first, down)
        self.assertEqual((rec["errors"], rec["counters"]["the_index_of_studies_did_not_answer"], self.read(root, "pipeline_state", "watch.json")["studies"]["turn"]), ([], 1, at))

    def test_by_hand_a_named_subject_is_read_now_with_its_titles_kept_and_the_round_keeps_its_place(self):
        subject = "joints_from_one_camera"

        def second(query, day):
            second.asked.append(query)
            return [{"address": "https://arxiv.org/abs/2612.20001", "title": "A whole body from one camera", "published": "2026-12-20", "journal": "arXiv (a preprint: not reviewed)", "text": ABSTRACT % 9}]
        second.asked = []
        first = index_of(study(1), study(2))
        root = self.root(**{"pipeline_state/watch.json": {"studies": {"turn": 3}}})
        llm = Models({"studies": [{"n": k, "nothing": True} for k in (1, 2, 3)]})
        rec = W.run(root, llm, first, second, only=[subject, "glasses"])
        st = self.read(root, "pipeline_state", "watch.json")["studies"]
        night = st["nights"][-1]
        self.assertEqual((first.asked, second.asked, st["turn"], len(st["nights"]), night["by_hand"], night["subject"], st["last_read"][subject], rec["counters"]["subjects_read_by_hand"]),
                         ([W.STUDIES[subject]], [W.ALSO_ASKED[subject]], 3, 1, True, subject, night["day"], 1))  # the round's own subject is not read, and its turn is where it was
        self.assertEqual(night["titles_the_indexes_gave"], ["A whole body from one camera (2026-12-20)", "A study of beginners, number 1 (2026-11-19)", "A study of beginners, number 2 (2026-11-18)"])
        self.assertTrue(any("glasses is not a subject an index of studies is asked about" in n for n in rec["notes"]))
        self.assertEqual(len(llm.asked), 1)                                                                      # one reader for the one subject; nothing new to check, so no second


if __name__ == "__main__":
    unittest.main()
