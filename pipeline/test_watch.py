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
