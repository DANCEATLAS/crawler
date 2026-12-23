"""Offline checks for 17 November 2026: a patient model client (the first full night's lesson) and the teaching research mission."""
import datetime as dt
import json
import os
import unittest
from unittest.mock import patch
from . import common, spending, teaching
from .common import jload, jsave
from .test_engine import LISTED, Project, free_policy

ANSWER = (200, json.dumps({"candidates": [{"content": {"parts": [{"text": "{\"ok\": true}"}]}}]}), {})
EMPTY = (200, json.dumps({"candidates": [{"finishReason": "OTHER"}]}), {})
BUSY = common.HttpError(503, '{"error": {"status": "UNAVAILABLE", "message": "high demand"}}', "https://example.org")
ONE_MODEL = {"models": [{"name": "models/gemini-3.5-flash-lite", "supportedGenerationMethods": ["generateContent"]}]}


class PatientClientTests(unittest.TestCase):
    def setUp(self):
        common.LLM.WAITED = 0.0
        common.LLM.SPENT_UNTIL = {}
        self.clock = [1000.0]

    def llm(self):
        with patch.object(spending, "_ALLOWANCE", spending.ModelAllowance(free_policy())), patch.dict("os.environ", {"GEMINI_API_KEY": "fixture"}):
            return common.LLM()

    def running(self, listed, answers, env=None):
        """The provider's model list, its answers in order, and a clock that only moves when the client sleeps."""
        return (patch.object(common, "get_json", return_value=listed), patch.object(common, "http", side_effect=answers),
                patch.object(common.time, "time", side_effect=lambda: self.clock[0]),
                patch.object(common.time, "sleep", side_effect=lambda s: self.clock.__setitem__(0, self.clock[0] + s)),
                patch.dict("os.environ", env or {}))

    def test_a_question_waits_for_the_resting_model_instead_of_being_dropped(self):
        llm = self.llm()
        a, b, c, d, e = self.running(ONE_MODEL, [BUSY, ANSWER])
        with a, b as http, c, d, e:
            self.assertEqual(llm.json("system", "user"), {"ok": True})
            self.assertEqual(http.call_count, 2)
        self.assertEqual((llm.unanswered, llm.why.get("overloaded")), (0, 1))
        self.assertTrue(40 <= common.LLM.WAITED <= 60, common.LLM.WAITED)        # the first rest is short: 45 seconds
        self.assertNotIn("gemini-3.5-flash-lite", llm.dead)

    def test_the_waiting_is_bounded_for_the_whole_run(self):
        llm = self.llm()
        a, b, c, d, e = self.running(ONE_MODEL, [BUSY, ANSWER], {"LLM_WAIT_BUDGET_SECONDS": "30"})
        with a, b as http, c, d, e:
            self.assertIsNone(llm.json("system", "user"))
            self.assertEqual(http.call_count, 1)
        self.assertEqual((llm.unanswered, common.LLM.WAITED), (1, 0.0))

    def test_one_stage_cannot_use_up_the_waiting_of_the_stages_after_it(self):
        # the night of 23 November 2026: the research stage waited 2,346 of the night's 2,400 seconds; the judge found nobody to ask
        first = self.llm()
        a, b, c, d, e = self.running(ONE_MODEL, [BUSY, ANSWER, BUSY, ANSWER], {"LLM_WAIT_STAGE_SECONDS": "30"})
        with a, b as http, c, d, e:
            self.assertIsNone(first.json("system", "user"))          # its own share (30 s) does not cover the 46-second wait
            self.assertEqual((http.call_count, first.unanswered, first.waited, common.LLM.WAITED), (1, 1, 0.0, 0.0))
            self.assertEqual(first.unserved, 1)                      # no model gave any answer: the provider's side
        nxt = self.llm()                                             # the next stage of the same night has its own share
        a, b, c, d, e = self.running(ONE_MODEL, [BUSY, ANSWER], {"LLM_WAIT_STAGE_SECONDS": "900"})
        with a, b, c, d, e:
            self.assertEqual(nxt.json("system", "user"), {"ok": True})
        self.assertTrue(40 <= nxt.waited == common.LLM.WAITED <= 60, (nxt.waited, common.LLM.WAITED))

    def test_an_answer_nobody_can_use_is_the_questions_side_not_the_providers(self):
        llm = self.llm()
        a, b, c, d, e = self.running(ONE_MODEL, [EMPTY, EMPTY, EMPTY, EMPTY])
        with a, b, c, d, e, patch.object(common, "warn"):
            self.assertIsNone(llm.json("system", "user"))
        self.assertEqual((llm.unanswered, llm.unserved), (1, 0))     # the model answered each time, with nothing usable
        self.assertGreaterEqual(llm.why.get("unusable_answer", 0), 1)

    def test_a_model_whose_day_is_spent_is_not_asked_again_by_the_later_stages_of_the_night(self):
        whole = self.refusal("GenerateRequestsPerDayPerProjectPerModel-FreeTier", 20, 19153)
        spent_day = common.HttpError(429, whole[:400], "https://example.org", whole)
        first = self.llm()
        a, b, c, d, e = self.running(LISTED, [spent_day, ANSWER])
        with a, b, c, d, e, patch.object(common, "warn"):
            self.assertEqual(first.json("system", "user"), {"ok": True})
        self.assertEqual(sorted(common.LLM.SPENT_UNTIL), ["gemini-3.5-flash-lite"])
        nxt = self.llm()                                             # the next stage: a new client, the same night
        a, b, c, d, e = self.running(LISTED, [ANSWER, ANSWER])
        with a, b as http, c, d, e, patch.object(common, "warn"):
            self.assertEqual(nxt.json("system", "user"), {"ok": True})
            self.assertEqual(http.call_args_list[0].args[0].split("/models/")[1].split(":")[0], "gemini-3.1-flash-lite")
            self.assertEqual((nxt.failures, nxt.why), (0, {}))       # no refused call, nothing to report
            self.clock[0] += 20000                                   # the day's quota is back
            later = self.llm()
            self.assertEqual(later.json("system", "user"), {"ok": True})
            self.assertEqual(http.call_args_list[1].args[0].split("/models/")[1].split(":")[0], "gemini-3.5-flash-lite")

    def test_a_model_that_stays_overloaded_rests_longer_each_time_up_to_the_cap(self):
        llm = self.llm()
        a, b, c, d, e = self.running(ONE_MODEL, [BUSY, BUSY, BUSY, ANSWER], {"LLM_REST_SECONDS": "100"})
        with a, b, c, d, e:
            self.assertIsNone(llm.json("system", "user"))         # 45 s, 90 s: two waits, then the question is given up
            rests = llm._rest["gemini-3.5-flash-lite"] - self.clock[0]
            self.assertEqual(rests, 100)                           # the third rest is capped
            self.clock[0] += 101
            self.assertEqual(llm.json("system", "user"), {"ok": True})
        self.assertEqual(llm._busy["gemini-3.5-flash-lite"], 0)

    def test_an_unreadable_video_costs_two_calls_and_no_model(self):
        llm = self.llm()
        a, b, c, d, e = self.running(LISTED, [EMPTY, EMPTY, ANSWER])
        with a, b as http, c, d, e:
            self.assertIsNone(llm.json("system", "user", video_url="https://www.youtube.com/watch?v=private"))
            self.assertEqual(http.call_count, 2)
            self.assertEqual((llm.dead, [m for m, t in llm._rest.items() if t > self.clock[0]], llm.why.get("unusable_answer")), (set(), [], 2))
            self.assertEqual(llm.json("system", "user"), {"ok": True})

    def test_two_timeouts_rest_a_model_they_do_not_retire_it(self):
        llm = self.llm()
        a, b, c, d, e = self.running(LISTED, [TimeoutError("slow"), ANSWER, TimeoutError("slow"), ANSWER])
        with a, b, c, d, e:
            self.assertEqual(llm.json("system", "user"), {"ok": True})
            self.assertEqual(llm.json("system", "user"), {"ok": True})
        self.assertNotIn("gemini-3.5-flash-lite", llm.dead)
        self.assertEqual(llm._rest["gemini-3.5-flash-lite"] - self.clock[0], 600)

    def test_a_minute_limit_is_not_mistaken_for_a_spent_day(self):
        llm = self.llm()
        minute = common.HttpError(429, '{"error": {"message": "You exceeded your current quota, please check your plan and billing details.", "details": [{"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]}}', "https://example.org")
        a, b, c, d, e = self.running(LISTED, [minute, minute, ANSWER])
        with a, b, c, d, e:
            self.assertEqual(llm.json("system", "user"), {"ok": True})
        self.assertEqual((llm.dead, llm.why.get("rate_limited")), (set(), 1))

    def test_the_run_record_says_what_went_wrong_without_the_log(self):
        llm = self.llm()
        a, b, c, d, e = self.running(LISTED, [BUSY, ANSWER])
        with a, b, c, d, e:
            llm.json("system", "user")
        rep = common.Report("fixture")
        with patch.object(common, "log"):
            llm.record(rep)
        self.assertEqual(rep.notes, ["model trouble: overloaded 1", "answered by: gemini-3.1-flash-lite 1"])

    def test_the_run_record_says_which_quota_refused_which_model_and_on_what_kind_of_question(self):
        # the night of 21 November 2026 said only "day_quota_used_up 1": which model, which quota and what kind of question were in the log alone
        llm = self.llm()
        day = common.HttpError(429, '{"error": {"message": "You exceeded your current quota.", "details": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}}', "https://example.org")
        a, b, c, d, e = self.running(LISTED, [day, ANSWER])
        with a, b, c, d, e, patch.object(common, "warn"):
            self.assertEqual(llm.json("system", "user", video_url="https://www.youtube.com/watch?v=x"), {"ok": True})
        rep = common.Report("fixture")
        with patch.object(common, "log"):
            llm.record(rep)
        self.assertEqual(rep.notes, ["model trouble: day_quota_used_up 1", "refused for quota: gemini-3.5-flash-lite (GenerateRequestsPerDayPerProjectPerModel-FreeTier, on a video question)",
                                     "answered by: gemini-3.1-flash-lite 1"])

    def refusal(self, quota, limit, wait, metric="generate_content_free_tier_requests"):
        """A 429 as Gemini's free tier sends it: a long message, then the quota's name, its limit and the wait, all past the 400th character."""
        return json.dumps({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                 "message": "You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://ai.google.dev/gemini-api/docs/rate-limits. To monitor your current usage, head to: https://ai.dev/usage?tab=rate-limit. \n* Quota exceeded for metric: generativelanguage.googleapis.com/" + metric + ", limit: " + str(limit) + ", model: gemini-3.5-flash-lite\nPlease retry in " + str(wait) + ".6s.",
                 "details": [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaMetric": "generativelanguage.googleapis.com/" + metric, "quotaId": quota, "quotaDimensions": {"location": "global", "model": "gemini-3.5-flash-lite"}, "quotaValue": str(limit)}]},
                             {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": str(wait) + "s"}]}}, indent=2)

    def test_what_a_refusal_says_is_read_from_the_whole_answer(self):
        whole = self.refusal("GenerateContentInputTokensPerModelPerMinute-FreeTier", 250000, 39, "generate_content_free_tier_input_token_count")
        self.assertNotIn("quotaId", whole[:400])
        self.assertEqual(common.quota_said(whole), "GenerateContentInputTokensPerModelPerMinute-FreeTier limit 250000, retry in 39s")
        self.assertEqual(common.quota_said(whole[:400]), "")                       # all the rule saw until 23 November 2026: no name, no wait
        self.assertEqual(common.quota_said(whole[:700]), "generate_content_free_tier_input_token_count limit 250000, retry in 39.6s")   # cut short: read as text
        self.assertEqual(common.quota_said('{"error": {"details": [{"violations": [{"quotaId": "<script>x</script> y"}]}]}}'), "scriptxscripty")

    def test_a_limit_by_the_minute_named_past_the_400th_character_is_waited_out_and_the_same_model_answers(self):
        # the run of 23 November 2026: flash-lite, 250,000 tokens a minute, "retry in 11s"; until then such a model was retired for the stage
        whole = self.refusal("GenerateContentInputTokensPerModelPerMinute-FreeTier", 250000, 11, "generate_content_free_tier_input_token_count")
        llm = self.llm()
        a, b, c, d, e = self.running(LISTED, [common.HttpError(429, whole[:400], "https://example.org", whole), ANSWER])
        with a, b as http, c, d, e, patch.object(common, "warn"):
            self.assertEqual(llm.json("system", "user", video_url="https://www.youtube.com/watch?v=x"), {"ok": True})
            self.assertEqual([call.args[0].split("/models/")[1].split(":")[0] for call in http.call_args_list], ["gemini-3.5-flash-lite", "gemini-3.5-flash-lite"])
        self.assertEqual((llm.dead, llm.why, llm.unanswered, common.LLM.WAITED), (set(), {"waited_seconds": 13}, 0, 13))
        rep = common.Report("fixture")
        with patch.object(common, "log"):
            llm.record(rep)
        self.assertEqual(rep.notes, ["model trouble: waited_seconds 13",
                                     "refused for quota: gemini-3.5-flash-lite (GenerateContentInputTokensPerModelPerMinute-FreeTier limit 250000, retry in 11s, on a video question)",
                                     "answered by: gemini-3.5-flash-lite 1"])

    def test_a_limit_by_the_day_named_past_the_400th_character_retires_the_model_for_the_run(self):
        # the same run: each flash model, 20 requests a day, "retry in 19153s"
        whole = self.refusal("GenerateRequestsPerDayPerProjectPerModel-FreeTier", 20, 19153)
        llm = self.llm()
        a, b, c, d, e = self.running(LISTED, [common.HttpError(429, whole[:400], "https://example.org", whole), ANSWER])
        with a, b as http, c, d, e, patch.object(common, "warn"):
            self.assertEqual(llm.json("system", "user"), {"ok": True})
            self.assertEqual(http.call_count, 2)
        self.assertEqual((llm.dead, llm.why, common.LLM.WAITED), ({"gemini-3.5-flash-lite"}, {"day_quota_used_up": 1}, 0))

    def test_when_the_nights_waiting_is_used_up_a_minute_limit_moves_the_question_to_the_next_model(self):
        whole = self.refusal("GenerateContentInputTokensPerModelPerMinute-FreeTier", 250000, 11, "generate_content_free_tier_input_token_count")
        llm = self.llm()
        common.LLM.WAITED = 1795.0
        a, b, c, d, e = self.running(LISTED, [common.HttpError(429, whole[:400], "https://example.org", whole), ANSWER])
        with a, b as http, c, d, e, patch.object(common, "warn"):
            self.assertEqual(llm.json("system", "user"), {"ok": True})
            self.assertEqual([call.args[0].split("/models/")[1].split(":")[0] for call in http.call_args_list], ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"])
        self.assertEqual((llm.dead, llm.why, common.LLM.WAITED), (set(), {"rate_limited": 1}, 1795.0))
        self.assertEqual(llm._rest["gemini-3.5-flash-lite"] - self.clock[0], 30)

    def test_the_helper_that_fetches_keeps_a_longer_copy_of_a_refused_answer_for_the_record(self):
        import io, urllib.error
        body = ("x" * 500 + '"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"').encode()
        refused = urllib.error.HTTPError("https://example.org?key=private-key", 429, "Too Many Requests", {}, io.BytesIO(body))
        with patch.object(common.urllib.request, "urlopen", side_effect=refused):
            with self.assertRaises(common.HttpError) as caught:
                common.http("https://example.org?key=private-key", retries=0)
        e = caught.exception
        self.assertEqual((len(e.body), "quotaId" in e.body, common.quota_said(e.full)), (400, False, "GenerateRequestsPerDayPerProjectPerModel-FreeTier"))
        self.assertNotIn("private-key", str(e))


LESSONS = {"salsa": {"lessons": [{"youtube_id": "A1", "channel": "Ana Dance", "title": "Salsa basics", "pos": 30, "neg": 1},
                                 {"youtube_id": "B1", "channel": "Bo", "title": "Salsa in ten minutes", "pos": 3, "neg": 0}]},
           "bachata": {"lessons": [{"youtube_id": "A2", "channel": "Ana Dance", "title": "Bachata basics", "pos": 25, "neg": 0},
                                   {"youtube_id": "C1", "channel": "Cy", "title": "Bachata", "pos": 2, "neg": 6},
                                   {"youtube_id": "X9", "channel": "Clips", "title": "Bachata show", "pos": 9, "neg": 0}]}}
METHOD = {"is_lesson": True, "kind": "lesson",
          "mentor": {"voice": ["warm", "playful", "robotic"],
                     "beliefs": [{"t": "0:05", "belief": "Anyone who can walk can dance."}, {"t": "", "belief": "no timestamp, dropped"}],
                     "feelings": [{"t": "2:40", "feeling": "awkward", "response": "Says she felt silly in her first class too, and laughs with the camera."},
                                  {"t": "3:00", "feeling": "hungry", "response": "not a feeling in the list"}]},
          "teacher_system": "Shows the whole step, then three small pieces, then the music.", "signature": "Counts in the rhythm's own words.",
          "screen": {"views": ["mirror", "feet_closeup", "hologram"], "on_screen": ["counts"], "editing": ["slow_motion"]},
          "practices": [{"tag": "mirror_view", "t": "0:20", "what": "turns her back so learners copy directly"},
                        {"tag": "chunking", "t": "1:05", "what": "three pieces, one at a time"},
                        {"tag": "made_up_tag", "t": "2:00", "what": "not in the vocabulary"},
                        {"tag": "tempo_ramp", "t": "soon", "what": "no real time given"}],
          "adaptations": [{"t": "3:10", "difficulty": "the turn feels too fast", "adjustment": "walk it without turning first", "kind": "easier"},
                          {"t": "", "difficulty": "no timestamp", "adjustment": "dropped", "kind": "easier"}],
          "entry_points": ["feet_first", "by_magic"], "pace": {"talk_vs_move": "balanced", "seconds_before_first_movement": 40, "pieces_taught": 3},
          "learner_voice": {"struggles": [{"theme": "The turn is too fast", "tag": "tempo_ramp", "count": 4}],
                            "clicked": [{"theme": "the back view", "tag": "mirror_view", "count": 6, "author": "someone"}],
                            "requests": [{"theme": "a slower version", "tag": "nonsense", "count": 2}],
                            "meant": [{"theme": "First time I felt I could dance", "tag": "quick_win", "count": 5}]},
          "limits": "the feet leave the frame"}
LOOK = {"voice": ["patient", "robotic"],
        "moments": [{"t": "0:03", "moment": "opening", "says": "Welcomes the learner and promises one step they will dance today.", "tag": "quick_win"},
                    {"t": "4:10", "moment": "after_mistake", "says": "Laughs at her own slip and says a mistake means you are learning.", "tag": "normalise_mistakes"},
                    {"t": "2:00", "moment": "before_hard_part", "says": "I will mirror this for you, so my left leg is your right leg.", "tag": "mirror_view"},
                    {"t": "", "moment": "closing", "says": "no real time given"}, {"t": "5:00", "moment": "halftime", "says": "not a listed moment"}],
        "beliefs": [{"t": "0:07", "about": "who_can_dance", "belief": "Anyone who can walk can dance."}, {"t": "1:00", "about": "a_step_or_technique", "belief": "Keep the knees soft."}],
        "feelings": [{"t": "6:00", "feeling": "frustrated", "response": "Says to breathe and try the slow version."}],
        "what_stays": "A learner leaves feeling they already are a dancer."}
PAPER = {"url": "https://europepmc.org/article/MED/1", "kind": "paper", "title": "Focus of attention", "authors": "W", "year": "2001", "journal": "J", "cited_by": 5,
         "text": "Learners who directed attention to the effect of the movement learned the skill faster than learners who attended to their own limbs. "
                 "The advantage remained in a retention test one day later."}
NOTE = {"relevant": True, "principle": "Attending to the effect of a movement helps learning.",
        "findings": [{"finding": "An outward focus speeds learning.", "quote": "directed attention to the effect of the movement learned the skill faster", "source": PAPER["url"]},
                     {"finding": "The gain lasts.", "quote": "The advantage remained in a retention test one day later", "source": PAPER["url"]},
                     {"finding": "Invented.", "quote": "dancers improved by forty percent in every study ever made", "source": PAPER["url"]}],
        "for_the_teacher": ["Give an image for the foot, not a muscle to tense."], "when_it_does_not_apply": ""}


class Model:
    """Stands in for the model client: answers by the kind of question, counts the questions."""
    def __init__(self, enabled=True, method=METHOD, note=NOTE, look=LOOK):
        self.enabled, self.gemini_key, self.method, self.note, self.look, self.asked = enabled, "fixture" if enabled else "", method, note, look, []

    def json(self, system, user, **kw):
        kind = "look" if system == teaching.MENTOR_SYSTEM else ("method" if kw.get("video_url") else "science")
        self.asked.append(kind)
        return {"look": self.look, "method": self.method, "science": self.note}[kind]

    def record(self, rep):
        pass


class TeachingResearchTests(Project):
    def test_teachers_are_ranked_by_learners_words_and_a_clip_that_is_not_a_lesson_is_left_out(self):
        t = teaching.build_teachers(LESSONS, studied={"X9": {"status": "not_a_lesson"}})
        self.assertEqual([x["teacher"] for x in t], ["Ana Dance", "Bo", "Cy"])
        self.assertEqual([x["rank"] for x in t], [1, 2, 3])
        self.assertTrue(t[0]["score"] > t[1]["score"] > t[2]["score"] >= 0)
        self.assertEqual((t[0]["praise"], t[0]["complaints"], t[0]["dances"]), (55, 1, ["bachata", "salsa"]))
        self.assertGreater(teaching.wilson(90, 100), teaching.wilson(9, 10))

    def test_breadth_before_depth_and_a_studied_or_recently_failed_video_is_not_asked_again(self):
        today = dt.date(2026, 11, 17)
        pick = lambda methods, n: [l["youtube_id"] for _, l in teaching.pick_methods(teaching.build_teachers(LESSONS, {"X9": {"status": "not_a_lesson"}}, methods), methods, n, today=today)]
        self.assertEqual(pick({}, 4), ["A1", "B1", "C1", "A2"])
        done = {"A1": {"status": "ok", "schema": teaching.SCHEMA, "teacher_key": "ana-dance", "method": teaching.normalise_method(METHOD)},
                "B1": {"status": "failed", "analysed_at": "2026-11-16T22:00:00Z", "attempts": 1}}
        self.assertEqual(pick(done, 4), ["C1", "A2"])
        done["B1"]["analysed_at"] = "2026-11-14T22:00:00Z"
        self.assertEqual(pick(done, 4), ["B1", "C1", "A2"])
        self.assertFalse(teaching._due({"status": "not_a_lesson", "analysed_at": "2020-01-01T00:00:00Z"}, today))
        # a lesson watched before the mentor reading existed is watched once more, in its teacher's turn
        before = {"A1": {"status": "ok", "teacher_key": "ana-dance", "method": teaching.normalise_method(METHOD)}}
        self.assertEqual(pick(before, 2), ["A1", "B1"])

    def test_lessons_read_before_the_practices_were_widened_are_read_once_more_a_few_a_night(self):
        widened = dt.date.fromisoformat(teaching.WIDENED)
        today, day = widened + dt.timedelta(days=3), lambda n: (widened + dt.timedelta(days=n)).isoformat()
        ok = lambda day, **more: dict({"status": "ok", "schema": teaching.SCHEMA, "analysed_at": day + "T20:00:00Z", "method": teaching.normalise_method(METHOD)}, **more)
        methods = {"A1": ok(day(-3), youtube_id="A1"), "B1": ok(day(-4), youtube_id="B1"), "C1": ok(day(1), youtube_id="C1"),
                   "A2": ok(day(-2), youtube_id="A2", attempted_at=day(2) + "T20:00:00Z"),        # its second reading failed last night
                   "GONE": ok("2026-11-17", youtube_id="GONE"), "X9": {"status": "not_a_lesson", "analysed_at": "2026-11-17T20:00:00Z", "youtube_id": "X9"}}
        teachers = teaching.build_teachers(LESSONS, {}, methods)
        ids = lambda picked: [l["youtube_id"] for _, l in picked]
        self.assertEqual(ids(teaching.refresh(teachers, methods, 3, today=today)), ["B1", "A1"])            # the oldest reading first; not the one read since, not last night's failure
        self.assertEqual(ids(teaching.refresh(teachers, methods, 1, today=today)), ["B1"])
        self.assertEqual(ids(teaching.refresh(teachers, methods, 3, skip={"B1"}, today=today)), ["A1"])     # already among tonight's lessons
        self.assertEqual(ids(teaching.refresh(teachers, methods, 3, today=widened + dt.timedelta(days=17))), ["B1", "A1", "A2"])   # two weeks on, the failed one is tried again
        self.assertEqual(teaching.refresh(teachers, methods, 0, today=today), [])

    def test_a_teachers_talk_is_studied_first_each_night_when_one_is_waiting(self):
        today, out = dt.date(2026, 11, 17), {"X9": {"status": "not_a_lesson"}}
        lessons = dict(LESSONS, **{teaching.BASICS + "first-steps": {"lessons": [{"youtube_id": "F1", "channel": "Ana Dance", "title": "Your first steps", "pos": 20, "neg": 0}]},
                                   teaching.BASICS + teaching.TALKS: {"lessons": [{"youtube_id": "T1", "channel": "Quiet Teacher", "title": "How I teach adults", "pos": 2, "neg": 0}]}})
        ids = lambda r: [l["youtube_id"] for _, l in r[0]]
        got = teaching.tonight(teaching.build_teachers(lessons, out, {}), {}, 4, today=today)
        # the talk first although its teacher ranks low, then the basics, then the dances
        self.assertEqual((ids(got), got[1], got[2]), (["T1", "F1", "A1", "B1"], 2, 1))
        done = {"T1": {"status": "ok", "schema": teaching.SCHEMA, "teacher_key": teaching.channel_key("Quiet Teacher"), "method": teaching.normalise_method(METHOD)}}
        again = teaching.tonight(teaching.build_teachers(lessons, out, done), done, 4, today=today)
        # no talk waiting: its place goes back to the basics and the dances
        self.assertEqual((ids(again), again[1], again[2]), (["F1", "A1", "B1", "C1"], 1, 0))
        # 30 November 2026: a movement director's talk is studied beside the teacher's talk when one is waiting, kept on its title alone
        directors = dict(lessons, **{teaching.BASICS + teaching.MOVEMENT_TALKS: {"lessons": [
            {"youtube_id": "M1", "channel": "Stage Talks", "title": "Movement director Polly Bennett on how an actor becomes Elvis", "pos": 0, "neg": 0},
            {"youtube_id": "M9", "channel": "Studio", "title": "ELVIS | Official Trailer", "pos": 0, "neg": 0}]}})
        got = teaching.tonight(teaching.build_teachers(directors, out, {}), {}, 4, today=today)
        self.assertEqual((ids(got), got[1], got[2]), (["T1", "M1", "F1", "A1"], 3, 2))
        heard = dict(done, M1={"status": "ok", "schema": teaching.SCHEMA, "teacher_key": teaching.channel_key("Stage Talks"), "kind": "movement_talk", "method": teaching.normalise_method(METHOD)})
        self.assertEqual(ids(teaching.tonight(teaching.build_teachers(directors, out, heard), heard, 4, today=today)), ["F1", "A1", "B1", "C1"])
        # a stored video under the talk topic whose title is not about teaching or learning does not get the talk's place,
        # and a video the study found not to be a lesson no longer counts for its channel
        fans = dict(lessons, **{teaching.BASICS + teaching.TALKS: {"lessons": [{"youtube_id": "S1", "channel": "Star Fans", "title": "STAR IS A DANCE TEACHER 2022", "pos": 90, "neg": 0}]}})
        got = teaching.tonight(teaching.build_teachers(fans, out, {}), {}, 2, today=today)
        self.assertEqual((got[2], "Star Fans" in [t["teacher"] for t in teaching.build_teachers(fans, out, {"S1": {"status": "not_a_lesson"}})]), (0, False))
        for title, kept in (("Why Counting Rhythms Doesn't Teach Rhythm", True), ("How to teach rhythm to someone with no rhythm", True), ("What makes a great dance teacher", True),
                            ("Teaching dance to shy beginners", True), ("Viral Kid Dancer and Her Teacher Show Off Their Moves", False), ("Dance Teacher Mode On", False),
                            ("TAP DANCE BASICS - 5 Steps EVERY Beginner should Master", False),
                            # the night of 21 November 2026 kept two step lessons as talks: "improve" and "secrets" are not enough
                            ("Dancing With Your Feet (Improve Your Footwork!) | STEEZY.CO", False), ("Pirouette Tutorial: Ballet Beginner Secrets", False),
                            ("How To Choreograph a Dance Routine | Dance Tips | STEEZY.CO", False), ("How To Find the Beat and Dance on Rhythm (Follow Along!)", False),
                            ("How To Improve Dance Execution More Effectively | Back To Basics", True), ("learning how to dance as an adult | dance progress vlog + advice", True),
                            ("How to Quickly Improve Kpop Dance Skills | Top 5 Tips for Beginners/Self-taught", True), ("How I teach adults who think they cannot dance", True),
                            ("Tips for dance teachers: the first class", True), ("Why adults struggle to learn to dance", True)):
            self.assertEqual(teaching.is_talk(title), kept, title)
        # a lesson read before beliefs were kept apart from step technique is read once more
        self.assertTrue(teaching._due(dict(done["T1"], schema=2), today))

    def test_the_mentor_look_adds_to_a_lesson_and_nothing_learned_is_lost(self):
        os.makedirs(teaching.METHODS_DIR, exist_ok=True)
        teachers = teaching.build_teachers(LESSONS)
        ana = teachers[0]
        rec = teaching.study(ana, ana["lessons"][0], "Salsa", Model())
        self.assertTrue(teaching._look_due(rec))
        self.assertEqual(teaching.look(rec, Model()), "ok")
        mt = rec["method"]["mentor"]
        # the look adds moments and a sorted belief; the feeling found by the first reading stays; a step technique is not a belief
        self.assertEqual(([x["moment"] for x in mt["moments"]], mt["voice"], [(b["belief"], b.get("about")) for b in mt["beliefs"]], [f["feeling"] for f in mt["feelings"]]),
                         (["opening", "after_mistake"], ["warm", "playful", "patient"], [("Anyone who can walk can dance.", "who_can_dance")], ["awkward", "frustrated"]))
        self.assertEqual((rec["mentor_look"]["status"], rec["mentor_look"]["moments"], teaching._look_due(rec)), ("ok", 2, False))
        # a look that fails changes nothing and is tried again two days later
        other = teaching.study(ana, ana["lessons"][0], "Salsa", Model())
        self.assertEqual((teaching.look(other, Model(look=None)), other["method"]["mentor"].get("moments"), teaching._look_due(other, dt.date.today())), ("failed", None, False))
        self.assertTrue(teaching._look_due(other, dt.date.today() + dt.timedelta(days=2)))
        # read once more (a new record version), the lesson keeps what the look found and what the first reading found
        teaching.save_method(rec)
        teaching.save_method(teaching.study(ana, ana["lessons"][0], "Salsa", Model(method=dict(METHOD, mentor={"voice": ["calm"], "beliefs": [], "feelings": []}))))
        kept = jload("pedagogy/methods/A1.json")
        self.assertEqual(([x["moment"] for x in kept["method"]["mentor"]["moments"]], [f["feeling"] for f in kept["method"]["mentor"]["feelings"]], kept["mentor_look"]["status"]),
                         (["opening", "after_mistake"], ["awkward", "frustrated"], "ok"))
        # the best-ranked teacher's lessons get the look first, one lesson of each teacher before a second; a lesson that has it is not asked again
        b1 = json.loads(json.dumps(other)); b1.update(youtube_id="B1", teacher="Bo", teacher_key=teachers[1]["key"]); b1.pop("mentor_look")
        a2 = json.loads(json.dumps(b1)); a2.update(youtube_id="A2", teacher="Ana Dance", teacher_key=ana["key"])
        a3 = json.loads(json.dumps(a2)); a3["youtube_id"] = "A3"
        self.assertEqual([m["youtube_id"] for m in teaching.pick_looks(teachers, {"A1": kept, "B1": b1, "A3": a3, "A2": a2}, 5)], ["A2", "B1", "A3"])
        # the first reading sorts its beliefs too: a step technique is dropped, a sorted belief keeps its heading
        m = teaching.normalise_method(dict(METHOD, mentor={"beliefs": [{"t": "0:10", "about": "a_step_or_technique", "belief": "Turns must be tight."},
                                                                      {"t": "0:20", "about": "how_people_learn", "belief": "People learn by doing a little, often."}]}))
        self.assertEqual(m["mentor"]["beliefs"], [{"t": "0:20", "belief": "People learn by doing a little, often.", "about": "how_people_learn"}])

    def test_the_page_shows_what_teachers_say_at_the_moments_that_matter_and_what_they_believe(self):
        methods = {}
        for yid, who in (("A1", "Ana Dance"), ("B1", "Bo"), ("C1", "Cy")):
            methods[yid] = {"youtube_id": yid, "status": "ok", "schema": teaching.SCHEMA, "kind": "lesson", "teacher": who, "teacher_key": teaching.channel_key(who), "teacher_score": 50,
                            "slug": "salsa", "dance": "Salsa", "url": "https://www.youtube.com/watch?v=" + yid, "comments_read": 60, "method": teaching.normalise_method(METHOD)}
        methods["C1"]["method"]["mentor"]["beliefs"][0]["belief"] = "Dancing is older than walking."
        teaching.look(methods["A1"], Model()); teaching.look(methods["B1"], Model())
        s = teaching.fuse(teaching.build_teachers(LESSONS, {}, methods), methods, {}, family_of={"salsa": "latin"}, today=dt.date(2026, 11, 17))
        mentor, c = s["mentor"], s["counts"]
        opening = next(x for x in mentor["moments"] if x["moment"] == "opening")
        self.assertEqual((opening["seen"], opening["teachers"], opening["examples"][0]["teacher"], c["lessons_with_mentor_look"], c["mentor_moments"]), (2, 2, "Ana Dance", 2, 4))
        creed = next(x for x in mentor["creed"] if x["about"] == "who_can_dance")
        self.assertEqual((creed["teachers"], [b["belief"] for b in creed["beliefs"]]), (2, ["Anyone who can walk can dance."]))
        # a moment that shows a practice is evidence for it: two teachers get the learner dancing something real at once
        quick = next(p for p in s["practices"] if p["tag"] == "quick_win")
        self.assertEqual((quick["teachers"], quick["examples"][0]["t"]), (2, "0:03"))
        page = teaching.render(s)
        for must in ("**How they open** (seen 2 times with 2 teachers)", "**After a mistake**", "**Who can dance** (2 teachers)", "A learner leaves feeling they already are a dancer.",
                     "A second, narrower look at the mentor alone has been taken at 2 lessons.", "A teacher's belief: Dancing is older than walking."):
            self.assertIn(must, page)
        self.assertEqual(len(s["how_to_use"]), 5)

    def test_only_the_vocabulary_real_timestamps_and_nameless_themes_are_kept(self):
        m = teaching.normalise_method(METHOD)
        self.assertEqual(m["screen"]["views"], ["mirror", "feet_closeup"])
        self.assertEqual([p["tag"] for p in m["practices"]], ["mirror_view", "chunking"])
        self.assertEqual([a["adjustment"] for a in m["adaptations"]], ["walk it without turning first"])
        self.assertEqual(m["entry_points"], ["feet_first"])
        self.assertEqual(m["learner_voice"]["clicked"], [{"theme": "the back view", "tag": "mirror_view", "count": 6}])
        self.assertEqual(m["learner_voice"]["requests"][0]["tag"], "other")
        # the mentor reading: only listed voices and feelings, only beliefs and feelings with a real moment in the video
        self.assertEqual((m["mentor"]["voice"], [b["belief"] for b in m["mentor"]["beliefs"]], [f["feeling"] for f in m["mentor"]["feelings"]]),
                         (["warm", "playful"], ["Anyone who can walk can dance."], ["awkward"]))
        self.assertEqual(m["learner_voice"]["meant"], [{"theme": "First time I felt I could dance", "tag": "quick_win", "count": 5}])
        self.assertEqual((teaching._secs("1:05"), teaching._secs("1:02:03"), teaching._secs("soon")), (65, 3723, None))

    def test_a_research_note_stands_only_on_quotes_that_are_in_the_source(self):
        item = teaching.SCIENCE[0]
        note = teaching.science_note(item, Model(), sources=[PAPER])
        self.assertEqual((note["status"], len(note["findings"]), note["quotes_offered"]), ("ok", 2, 3))
        self.assertNotIn("text", note["sources"][0])
        thin = teaching.science_note(item, Model(note=dict(NOTE, findings=NOTE["findings"][1:])), sources=[PAPER])
        self.assertEqual((thin["status"], len(thin["findings"])), ("thin", 1))
        self.assertEqual(teaching.science_note(item, Model(), sources=[])["status"], "no_sources")
        self.assertEqual(teaching.science_note(item, Model(note=None), sources=[PAPER])["status"], "failed")
        for key, _, _, tags in teaching.SCIENCE:
            self.assertTrue(tags and all(t in teaching.PRACTICES for t in tags), key)
        self.assertEqual(len({s[0] for s in teaching.SCIENCE}), len(teaching.SCIENCE))

    def test_three_kinds_of_evidence_are_joined_per_practice(self):
        methods = {}
        for yid, who in (("A1", "Ana Dance"), ("B1", "Bo"), ("C1", "Cy")):
            methods[yid] = {"youtube_id": yid, "status": "ok", "schema": teaching.SCHEMA, "kind": "teacher_talk" if yid == "C1" else "lesson",
                            "teacher": who, "teacher_key": teaching.channel_key(who), "teacher_score": 50, "slug": "salsa", "dance": "Salsa",
                            "url": "https://www.youtube.com/watch?v=" + yid, "comments_read": 60, "method": teaching.normalise_method(METHOD)}
        notes = {"mirrors_in_dance": {"key": "mirrors_in_dance", "status": "ok", "topic": "mirrors in dance", "tags": ["mirror_view"], "principle": "A mirror view helps copying.",
                                      "findings": [{"finding": "f", "quote": "q", "source": PAPER["url"]}], "for_the_teacher": ["Turn your back."], "when_it_does_not_apply": "",
                                      "sources": [{"url": PAPER["url"], "title": "t", "authors": "a", "year": "2001", "journal": "j"}]}}
        s = teaching.fuse(teaching.build_teachers(LESSONS, {}, methods), methods, notes, family_of={"salsa": "latin"}, today=dt.date(2026, 11, 17))
        first = s["practices"][0]
        self.assertEqual((first["tag"], first["evidence_kinds"], first["teachers"], first["families"], first["learner_voice"]["clicked"]), ("mirror_view", 3, 3, 1, 18))
        # the DNA is only what two or more kinds of evidence agree on; the adjustment table starts from what learners find hard
        self.assertEqual([(d["theme"], d["tag"]) for d in s["dna"]], [("See it", "mirror_view")])
        # 23 December 2026: an answer to a difficulty stands first on what the films show (three teachers name a difficulty when they offer an
        # easier way), then on what learners wrote under lessons until 21 December
        self.assertEqual([(a["tag"], a["teachers"], a["comments"], a["stands_on"]) for a in s["adjustments"]], [("regression", 3, 0, ["film"]), ("tempo_ramp", 0, 12, ["comments"])])
        self.assertEqual((s["adjustments"][0]["teachers_name"], s["adjustments"][1]["learners_say"]), (["the turn feels too fast"], ["the turn is too fast"]))
        self.assertEqual(set(t for _, tags in teaching.THEMES for t in tags), set(teaching.PRACTICES))
        # two teachers show the practice in a lesson, one says it in a talk
        self.assertEqual((first["show_it"], first["say_it"], first["lessons"], first["talks"], s["counts"]["talks_studied"]), (2, 1, 2, 1, 1))
        # 30 November 2026: a movement director's talk is said, not shown, like a teacher's talk, and counted by its own name too
        talk = next(k for k, m in methods.items() if m.get("kind") == "teacher_talk")
        as_director = dict(methods, **{talk: dict(methods[talk], kind="movement_talk")})
        s2 = teaching.fuse(teaching.build_teachers(LESSONS, {}, as_director), as_director, notes, family_of={"salsa": "latin"}, today=dt.date(2026, 11, 17))
        self.assertEqual((s2["practices"][0]["say_it"], s2["practices"][0]["talks"], s2["counts"]["talks_studied"], s2["counts"]["movement_talks_studied"], s["counts"]["movement_talks_studied"]), (1, 1, 1, 1, 0))
        ana = teaching.build_teachers(LESSONS)[0]
        self.assertEqual([teaching.study(ana, ana["lessons"][0], "Salsa", Model(method=dict(METHOD, kind=k)))["kind"] for k in ("movement_talk", "teacher_talk", "lesson", "something else")],
                         ["movement_talk", "teacher_talk", "lesson", "lesson"])
        self.assertTrue("movement director or movement coach" in teaching.METHOD_SYSTEM and "lesson|teacher_talk|movement_talk" in teaching.METHOD_SYSTEM and "movement coach" in teaching.MENTOR_SYSTEM)
        # the mentor: voice, beliefs (said once, kept once), feelings met, what the lessons meant; and what to remember about a learner
        mentor = s["mentor"]
        self.assertEqual((dict(mentor["voice"]), len(mentor["beliefs"]), mentor["feelings"][0]["feeling"], mentor["feelings"][0]["seen"]), ({"warm": 3, "playful": 3}, 1, "awkward", 3))
        self.assertEqual(mentor["meant_to_learners"][0], {"theme": "first time i felt i could dance", "count": 15})
        self.assertEqual((s["learner_model"][0]["seen_most"], s["learner_model"][1]["seen_most"], s["learner_model"][2]["seen_most"]), ([("tempo_ramp", 12)], [("mirror_view", 18)], [["awkward", 3]]))
        self.assertEqual((s["counts"]["feelings_answered"], s["counts"]["lessons_with_mentor_reading"], len(s["how_to_use"])), (3, 3, 5))
        # a feeling that is named and answered counts as evidence for the practice of naming the feeling
        named = next(p for p in s["practices"] if p["tag"] == "names_the_feeling")
        self.assertEqual((named["teachers"], named["examples"][0]["t"]), (3, "2:40"))
        self.assertEqual(next(p for p in s["practices"] if p["tag"] == "chunking")["evidence_kinds"], 1)
        self.assertEqual((s["counts"]["lessons_studied_for_method"], s["counts"]["adaptations_seen"], s["counts"]["practices_with_two_or_more_kinds"]), (3, 3, 1))
        self.assertEqual(s["struggles"][0], {"tag": "tempo_ramp", "theme": "the turn is too fast", "count": 12})
        page = teaching.render(s)
        for must in ("### Mirror view ●●●", "&t=20s", "walk it without turning first", "Turn your back.", "## The teachers studied so far",
                     "## The teaching DNA so far", "Show the step from behind or mirrored, so it can be copied directly. ●●●", "## How the Best Dance Friend adjusts",
                     "## The mentor: voice, beliefs and how feelings are met", "When the learner feels **awkward** (met 3 times)", "Anyone who can walk can dance.",
                     "## What the Best Dance Friend should remember about each learner", "# The evidence", "1 teacher say it in talks"):
            self.assertIn(must, page)
        self.assertNotIn("someone", json.dumps(s))
        # a lesson watched before the mentor reading existed still counts as evidence and breaks nothing
        early = json.loads(json.dumps(methods["A1"]))
        early.update(youtube_id="Z9", teacher="Zed", teacher_key="zed"); early.pop("schema"); early.pop("kind"); early["method"].pop("mentor"); early["method"]["learner_voice"].pop("meant")
        s2 = teaching.fuse(teaching.build_teachers(LESSONS, {}, methods), dict(methods, Z9=early), notes)
        self.assertEqual((s2["counts"]["lessons_studied_for_method"], s2["counts"]["lessons_with_mentor_reading"]), (4, 3))
        self.assertIn("the earlier ones are watched once more", teaching.render(s2))

    def test_the_stage_studies_writes_the_page_and_never_loses_a_studied_lesson(self):
        jsave("tutorial_results.json", LESSONS)
        model = Model()
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "fetch_comments", return_value=["the back view finally made it click"]), \
                patch.object(teaching, "science_sources", return_value=[PAPER]), patch.object(teaching, "ytdlp_search", return_value=[]), patch.object(common, "log"):
            rec = teaching.run(budget=2, science=1)
        # the research note first (the owner's order of 21 November), then two lessons studied, then the mentor look at both
        self.assertEqual((rec["counters"].get("method_ok"), rec["counters"].get("mentor_look_ok"), rec["counters"].get("science_ok"), model.asked),
                         (2, 2, 1, ["science", "method", "method", "look", "look"]))
        self.assertEqual([jload("pedagogy/methods/A1.json")[k] for k in ("comments_read", "schema", "kind")], [1, teaching.SCHEMA, "lesson"])
        self.assertEqual(jload("public/catalog/bdf_teaching_system.json")["contract"], "da_bdf_teaching_v1")
        with open("BDF_TEACHING_SYSTEM.md", encoding="utf-8") as f:
            self.assertIn("Ana Dance", f.read())
        self.assertEqual(jload("pedagogy/teachers.json")["teachers"][0]["methods_studied"], 1)
        broken = Model(method=None, note=None)
        with patch.object(teaching, "LLM", return_value=broken), patch.object(teaching, "fetch_comments", return_value=[]), patch.object(teaching, "ytdlp_search", return_value=[]), \
                patch.object(teaching, "science_sources", return_value=[PAPER]), patch.object(common, "log"), patch.object(common, "warn"):
            rec = teaching.run(budget=5, science=2)
        self.assertEqual(jload("pedagogy/methods/A1.json")["status"], "ok")
        # two topics without an answer are marked for another try; three unreadable videos in a row stop the videos; what was studied is kept
        self.assertEqual((rec["counters"].get("science_unanswered"), rec["counters"].get("method_failed"), broken.asked), (2, 3, ["science"] * 2 + ["method"] * 3))
        self.assertEqual(jload("pedagogy/bdf_system.json")["counts"]["lessons_studied_for_method"], 2)

    def test_basics_lessons_come_from_a_free_search_and_stay_only_when_learners_praise_them(self):
        store, state = {}, {"foundation_first": 99}        # the owner's topics of 21 November have had their first searches: the ordinary turn
        facts = [{"youtube_id": "F1", "title": "How to find the beat", "channel": "Beat Coach", "comments": 90}, {"youtube_id": "F2", "title": "Rhythm", "channel": "Other", "comments": 50}]
        said = {"F1": ["This finally clicked for me", "Best teacher ever, so clear"], "F2": ["too fast", "confusing"]}
        with patch.object(teaching, "ytdlp_search", return_value=["F1", "F2"]), patch.object(teaching, "video_facts", return_value=facts), \
                patch.object(teaching, "fetch_comments", side_effect=lambda yid, n=60: said[yid]):
            self.assertEqual(teaching.discover_foundations(store, state, 1, today=dt.date(2026, 11, 17)), 1)
            self.assertEqual(teaching.discover_foundations(store, state, 1), 0)          # the same videos are never judged twice
        self.assertEqual((state["foundation_search"], [l["channel"] for l in store["topics"]["first-steps"]["lessons"]]), (2, ["Beat Coach"]))
        lessons = teaching.all_lessons(LESSONS, store)
        teachers = teaching.build_teachers(lessons)
        self.assertIn("Beat Coach", [t["teacher"] for t in teachers])
        basics = teaching.pick_methods(teachers, {}, 3, want=lambda l: l["slug"].startswith(teaching.BASICS))
        self.assertEqual([(l["youtube_id"], l["slug"]) for _, l in basics], [("F1", "basics-first-steps")])
        self.assertEqual(teaching.basics_name("basics-first-steps"), "First steps (basics)")
        self.assertEqual(teaching.praise(["Muchas gracias, easy to follow", "trop vite"]), (2, 1))
        # with two or more searches a night, the last one looks for a teacher explaining how they teach
        asked, state2 = [], {"foundation_first": 99}
        with patch.object(teaching, "ytdlp_search", side_effect=lambda q, n=15: asked.append(q) or []):
            teaching.discover_foundations({}, state2, 3)
        talk_phrases = [q for slug, _, qs in teaching.FOUNDATIONS if slug == teaching.TALKS for q in qs]
        movement = [q for slug, _, qs in teaching.FOUNDATIONS if slug == teaching.MOVEMENT_TALKS for q in qs]
        # 30 November 2026: the talks of movement directors are searched once each before the talk searches take their turns
        self.assertEqual((asked[2], asked[0] in talk_phrases + movement, state2["foundation_search"], state2["talk_first"], "talk_search" in state2), (movement[0], False, 2, 1, False))
        asked.clear(); state2["talk_first"] = len(movement)
        with patch.object(teaching, "ytdlp_search", side_effect=lambda q, n=15: asked.append(q) or []):
            teaching.discover_foundations({}, state2, 3)
        self.assertEqual((asked[2], state2["talk_search"]), (talk_phrases[0], 1))
        # a talk is kept only when its title speaks of teaching or learning: the search also returns ordinary step lessons
        store3 = {}
        found = [{"youtube_id": "T1", "title": "5 steps every beginner should know", "channel": "Steps", "comments": 80},
                 {"youtube_id": "T2", "title": "How I teach adults who think they cannot dance", "channel": "Quiet Teacher", "comments": 70}]
        with patch.object(teaching, "ytdlp_search", side_effect=lambda q, n=15: ["T1", "T2"] if q in talk_phrases else []), patch.object(teaching, "video_facts", return_value=found), \
                patch.object(teaching, "fetch_comments", return_value=said["F1"]):
            teaching.discover_foundations(store3, {"talk_first": 99}, 2)
        self.assertEqual([l["youtube_id"] for l in store3["topics"][teaching.TALKS]["lessons"]], ["T2"])
        # a movement director's talk is kept on what its title says, praised or not; a trailer and a step lesson are not such talks
        store4 = {}
        found = [{"youtube_id": "M1", "title": "ELVIS | Official Trailer", "channel": "Studio", "comments": 900},
                 {"youtube_id": "M2", "title": "Movement director Polly Bennett on how an actor becomes Elvis", "channel": "Stage Talks", "comments": 4},
                 {"youtube_id": "M3", "title": "Laban efforts tutorial part 1", "channel": "Drills", "comments": 30},
                 {"youtube_id": "M4", "title": "What does a movement director do?", "channel": "Theatre School", "comments": 0}]
        with patch.object(teaching, "ytdlp_search", side_effect=lambda q, n=15: ["M1", "M2", "M3", "M4"] if q in movement else []), patch.object(teaching, "video_facts", return_value=found), \
                patch.object(teaching, "fetch_comments", return_value=[]):
            teaching.discover_foundations(store4, {}, 2)
        self.assertEqual([(l["youtube_id"], l["pos"], l["found_by"]) for l in store4["topics"][teaching.MOVEMENT_TALKS]["lessons"]], [("M2", 0, movement[0]), ("M4", 0, movement[0])])
        self.assertEqual([teaching.is_movement_talk(t) for t in ("Polly Bennett: channeling Freddie Mercury", "Movement coach breaks down the scene", "Director of Movement in conversation",
                                                                 "Bohemian Rhapsody full movie", "Movement direction showreel 2025", "A choreographer's vlog")], [True, True, True, False, False, False])

    def test_talks_the_owner_named_are_added_once_and_studied_first(self):
        # 30 November 2026: the owner's brief named a demonstration, a panel and a long interview; each address was looked up that day
        named = list(teaching.NAMED_TALKS[teaching.MOVEMENT_TALKS])
        self.assertEqual((len(named), len(set(named)), teaching.NAMED), (3, 3, frozenset(named)))
        item = lambda yid, title, ch="Dance Umbrella", secs="PT1H31M", views=900, comments=0: {
            "id": yid, "snippet": {"title": title, "channelTitle": ch, "categoryId": "24"}, "statistics": {"viewCount": str(views), "commentCount": str(comments)},
            "contentDetails": {"duration": secs}, "status": {"embeddable": True}}
        answers = {"items": [item(named[0], "Meet the coach who taught Austin Butler how to dance like Elvis", "TODAY"), item(named[1], "What is the role of a movement director? | Panel discussion")]}
        store, state, asked = {}, {}, []
        with patch("pipeline.hero_qc._api", side_effect=lambda what, q: asked.append(q["id"]) or answers):
            self.assertEqual(teaching.discover_named(store, state, today=dt.date(2026, 11, 30)), 2)
            # the address that did not come back is asked again, alone; what was added is not added twice
            self.assertEqual((teaching.discover_named(store, state), state["named_talks"], asked), (0, sorted(named[:2]), [",".join(named), named[2]]))
            answers["items"].append(item(named[2], "Polly Bennett, SALTBURN choreographer and ELVIS movement coach", "The Betoota Advocate"))
            self.assertEqual((teaching.discover_named(store, state), teaching.discover_named(store, state), len(asked)), (1, 0, 3))      # all three in: nothing more is asked
        got = store["topics"][teaching.MOVEMENT_TALKS]["lessons"]
        self.assertEqual(([l["youtube_id"] for l in got], {l["found_by"] for l in got}, got[-1]["found_at"]), ([named[2], named[1], named[0]], {teaching.NAMED_BY}, "2026-11-30"))
        # nothing is asked of the video service when it gives nothing (no key, or it is down): the talks wait
        with patch("pipeline.hero_qc._api", return_value=None):
            self.assertEqual((teaching.discover_named({}, {}), teaching.named_facts(named)), (0, []))
        # the night studies a named talk first among the movement directors' talks, whatever its title says; it is nobody's stray
        today, out = dt.date(2026, 11, 30), {}
        lessons = dict(LESSONS, **{teaching.BASICS + teaching.MOVEMENT_TALKS: {"lessons": [
            {"youtube_id": "M1", "channel": "Stage Talks", "title": "Movement director Polly Bennett on how an actor becomes Elvis", "pos": 0, "neg": 0},
            {"youtube_id": named[0], "channel": "TODAY", "title": "Meet the coach who taught Austin Butler how to dance like Elvis", "pos": 0, "neg": 0}]}})
        ids = lambda r: [l["youtube_id"] for _, l in r[0]]
        first = teaching.tonight(teaching.build_teachers(lessons, out, {}), {}, 4, today=today)
        self.assertEqual((ids(first)[0], first[2]), (named[0], 1))
        heard = {named[0]: {"status": "ok", "schema": teaching.SCHEMA, "teacher_key": teaching.channel_key("TODAY"), "kind": "movement_talk", "analysed_at": "2026-11-30T20:00:00Z",
                            "method": teaching.normalise_method(METHOD)}}
        self.assertEqual(ids(teaching.tonight(teaching.build_teachers(lessons, out, heard), heard, 4, today=today))[0], "M1")
        # a movement director's talk found by a search may be long, little watched and without comments; a lesson may not
        found = {"items": [item("L1", "Movement direction masterclass", secs="PT2H10M", views=450), item("L2", "Movement direction masterclass", secs="PT4H", views=450),
                           item("L3", "Movement direction masterclass", secs="PT20M", views=120), item("L4", "Movement direction masterclass", secs="PT20M", views=5000, comments=12)]}
        with patch("pipeline.hero_qc._api", return_value=found):
            self.assertEqual(([c["youtube_id"] for c in teaching.video_facts(["L1", "L2", "L3", "L4"], talk=True)], [c["youtube_id"] for c in teaching.video_facts(["L1", "L2", "L3", "L4"])]),
                             (["L4", "L1"], ["L4"]))
        seen = []
        with patch.object(teaching, "ytdlp_search", side_effect=lambda q, n=15: [q]), patch.object(teaching, "fetch_comments", return_value=[]), \
                patch.object(teaching, "video_facts", side_effect=lambda ids, talk=False: seen.append(talk) or []):
            teaching.discover_foundations({}, {}, 2)                                    # one ordinary search, then the first movement directors' search
            teaching.discover_foundations({}, {"talk_first": 99, "videos_seen": []}, 2)   # one ordinary search, then a teacher's-talk search
        self.assertEqual(seen, [False, True, False, False])
        # three more things looked for in every lesson from that day, each in one theme
        self.assertTrue(all(tag in teaching.PRACTICES and sum(tag in tags for _, tags in teaching.THEMES) == 1
                            for tag in ("what_prepares_the_move", "from_what_you_already_do", "same_thing_new_situation")))

    def test_the_owners_direction_is_read_before_everything_that_was_waiting(self):
        today = dt.date(2026, 11, 21)
        keys = [item[0] for item in teaching.SCIENCE]
        self.assertTrue(all(k in keys for k in teaching.FIRST_TOPICS) and len(set(teaching.FIRST_TOPICS)) == len(teaching.FIRST_TOPICS))
        self.assertTrue(all(q in teaching.PAPER_QUERIES for q in teaching.FIRST_QUERIES))
        self.assertTrue(all(any(slug == x for slug, _, _ in teaching.FOUNDATIONS) for x in teaching.FIRST_FOUNDATIONS))
        # research topics: the owner's first, in the order given; then the list as it stood; a note due for a fresh reading comes last
        self.assertEqual([i[0] for i in teaching.pick_science({}, 3, today)], list(teaching.FIRST_TOPICS[:3]))
        read = {k: {"status": "ok", "written_at": "2026-11-21T20:00:00Z"} for k in teaching.FIRST_TOPICS}
        self.assertEqual([i[0] for i in teaching.pick_science(read, 2, today)], [k for k in keys if k not in read][:2])
        # 30 November 2026: the owner's new topics (movement directors) come before everything that was still waiting, in the order given
        before = {k: {"status": "ok", "written_at": "2026-11-21T20:00:00Z"} for k in teaching.FIRST_TOPICS if k not in teaching.MOVEMENT_TOPICS}
        self.assertEqual([i[0] for i in teaching.pick_science(before, 3, dt.date(2026, 11, 30))], list(teaching.MOVEMENT_TOPICS[:3]))
        self.assertEqual(([k for _, _, ks in teaching.STRANDS for k in ks if k in teaching.MOVEMENT_TOPICS], teaching.STRANDS[3][0]), (list(teaching.MOVEMENT_TOPICS), "embody"))
        # 7 December 2026: music as a teaching instrument comes before everything that was still waiting, after the topics of 30 November
        before7 = {k: {"status": "ok", "written_at": "2026-11-30T20:00:00Z"} for k in teaching.FIRST_TOPICS if k not in teaching.MUSIC_TOPICS}
        self.assertEqual([i[0] for i in teaching.pick_science(before7, 3, dt.date(2026, 12, 7))], list(teaching.MUSIC_TOPICS[:3]))
        self.assertEqual((teaching.STRANDS[4][0], list(teaching.STRANDS[4][2])), ("music", list(teaching.MUSIC_TOPICS)))
        # 16 December 2026: how BDF comes to know its client, a machine that does a person good, what dancing does to a person: read first, after the others
        before16 = {k: {"status": "ok", "written_at": "2026-12-07T20:00:00Z"} for k in teaching.FIRST_TOPICS if k not in teaching.PERSON_TOPICS}
        self.assertEqual([i[0] for i in teaching.pick_science(before16, 3, dt.date(2026, 12, 16))], [k for k in teaching.PERSON_TOPICS if k not in teaching.LEANS_ON_THE_FIELD][:3])
        # 17 December 2026, 11:54: what leans on the field of human-like AI "is not that critical right now" and goes on only where it takes no
        # resources: its subjects are read last, after everything about the person that is not of that field
        order16 = [i[0] for i in teaching.pick_science(before16, len(teaching.SCIENCE), dt.date(2026, 12, 16))]
        self.assertEqual((order16[:20], order16[-12:], len(teaching.LEANS_ON_THE_FIELD)),
                         ([k for k in teaching.PERSON_READ_IN if k not in teaching.LEANS_ON_THE_FIELD], [k for k in teaching.PERSON_READ_IN if k in teaching.LEANS_ON_THE_FIELD], 12))
        # between them: every subject of the older strands that was never read (teaching a dance comes before the field of machines)
        self.assertTrue(order16[20:-12] and not any(k in teaching.PERSON_TOPICS for k in order16[20:-12]))
        self.assertEqual((teaching.STRANDS[-1][0], list(teaching.STRANDS[-1][2]), len(teaching.PERSON_TOPICS)), ("person", list(teaching.PERSON_TOPICS), 32))
        # the same day, 12:52: the links of the one process he named, the layer between a person and a screen that holds, and how a talk with a machine is begun
        for key in ("dance_and_the_muscles", "dance_and_the_brain", "dance_and_good_mood", "moving_in_place_of_a_screen_that_holds", "when_moving_itself_becomes_a_compulsion",
                    "how_a_talk_with_a_machine_is_begun", "a_machine_that_speaks_first", "taking_turns_with_a_machine"):
            self.assertIn(key, teaching.PERSON_TOPICS)
        self.assertTrue(all(query and tags and all(t in teaching.PRACTICES for t in tags) for _, _, query, tags in teaching.PERSON_SCIENCE))
        # they are read three a night: after the first night's three, what a machine that talks does to a person and what tells a longing to come back from being held
        self.assertEqual((tuple(teaching.PERSON_TOPICS), len(set(teaching.PERSON_READ_IN))), (teaching.PERSON_READ_IN, 32))
        self.assertEqual(teaching.PERSON_TOPICS[3:8], ("machines_that_befriend_and_loneliness", "dependence_on_a_machine_that_talks", "moving_in_place_of_a_screen_that_holds",
                                                       "a_passion_that_is_good_and_one_that_holds", "when_moving_itself_becomes_a_compulsion"))
        # the same evening: the voice of the lesson follows the music; a topic with no search stands on its article alone
        before8 = {k: {"status": "ok", "written_at": "2026-12-07T20:00:00Z"} for k in teaching.FIRST_TOPICS if k not in teaching.VOICE_TOPICS}
        self.assertEqual([i[0] for i in teaching.pick_science(before8, 3, dt.date(2026, 12, 8))], list(teaching.VOICE_TOPICS[:3]))
        self.assertEqual((teaching.STRANDS[5][0], list(teaching.STRANDS[5][2]), len(teaching.VOICE_TOPICS)), ("voice", list(teaching.VOICE_TOPICS), 14))
        by_key = {i[0]: i for i in teaching.SCIENCE}
        self.assertTrue(all(by_key[k][1] or by_key[k][2] for k in teaching.VOICE_TOPICS) and all(set(by_key[k][3]) <= set(teaching.PRACTICES) for k in teaching.VOICE_TOPICS))
        self.assertEqual(teaching.europe_pmc(by_key["the_caller"][2]), [])
        # his searches of that day follow those of 21 November: the count of first searches done is kept, so none is asked twice
        asked30, state30 = [], {"paper_first": 10, "paper_search": 4}
        with patch.object(teaching, "europe_pmc", side_effect=lambda q, n=20: asked30.append(q) or []):
            teaching.discover_papers(state30, {}, 2)
        self.assertEqual((asked30, state30["paper_first"], state30["paper_search"]), ([teaching.FIRST_QUERIES[10]], 11, 4))
        self.assertEqual((len(teaching.FIRST_QUERIES), "ABSTRACT:Laban AND ABSTRACT:movement" in teaching.FIRST_QUERIES[10:]), (18, True))
        # the three practices looked for from that day stand in the vocabulary, each in one theme
        new = ("reason_for_the_movement", "character_and_attitude", "watch_the_masters")
        self.assertTrue(all(sum(tag in tags for _, tags in teaching.THEMES) == 1 and tag in teaching.PRACTICES for tag in new))
        self.assertEqual(sorted(tag for _, tags in teaching.THEMES for tag in tags), sorted(teaching.PRACTICE))
        old = {k: {"status": "ok", "written_at": "2025-01-01T00:00:00Z"} for k in keys}
        old.pop(teaching.FIRST_TOPICS[5]); old.pop(keys[0])
        self.assertEqual([i[0] for i in teaching.pick_science(old, 3, today)], [teaching.FIRST_TOPICS[5], keys[0], keys[1]])
        # a topic for which no source was found is searched again after a week (no question was spent); a thin note waits its month
        waiting = dict(read, **{k: {"status": "ok", "written_at": "2026-11-21T20:00:00Z"} for k in keys})
        waiting[keys[3]] = {"status": "no_sources", "written_at": "2026-11-12T20:00:00Z", "question": teaching.QUESTION}
        waiting[keys[4]] = {"status": "thin", "written_at": "2026-11-12T20:00:00Z", "question": teaching.QUESTION}
        self.assertEqual([i[0] for i in teaching.pick_science(waiting, 5, today)], [keys[3]])
        # a topic whose own search finds fewer than two papers gets one wider search; a topic that finds enough is not searched twice
        self.assertTrue(all(k in keys for k in teaching.WIDER))
        narrow = next(item for item in teaching.SCIENCE if item[0] == "peer_tutoring_of_movement")
        calls = []
        found = lambda q, n=4: calls.append(q) or ([] if q == narrow[2] else [dict(PAPER, url="https://europepmc.org/article/MED/%d" % i) for i in (7, 8)])
        with patch.object(teaching, "europe_pmc", side_effect=found), patch.object(teaching, "eric", return_value=[]), patch("pipeline.sources.wiki_page", return_value=None):
            got = teaching.science_sources(narrow)          # (23 December 2026: this subject is asked of the index of education too, which here holds nothing)
            self.assertEqual((len(got), calls), (2, [narrow[2], teaching.WIDER[narrow[0]]]))
            calls.clear()
            plain = next(item for item in teaching.SCIENCE if item[0] not in teaching.WIDER)
            teaching.science_sources(plain)
            self.assertEqual(calls, [plain[2]])
        # the open paper search: the owner's searches once each, then the turn goes on exactly where it stood
        asked, state = [], {"paper_search": 8}
        search = lambda q, n=20: asked.append(q) or []
        for _ in range(len(teaching.FIRST_QUERIES) + 2):
            teaching.discover_papers(state, {}, 2, search=search)
        self.assertEqual(asked, teaching.FIRST_QUERIES + teaching.PAPER_QUERIES[8:10])
        self.assertEqual((state["paper_first"], state["paper_search"]), (len(teaching.FIRST_QUERIES), 10))
        # the basics searches: the owner's two topics first, then the turn goes on where it stood; the talk search keeps its place
        first = [q for slug, _, qs in teaching.FOUNDATIONS if slug in teaching.FIRST_FOUNDATIONS for q in qs]
        flat = [q for slug, _, qs in teaching.FOUNDATIONS if slug not in teaching.TALK_TOPICS for q in qs]
        talks = [q for slug, _, qs in teaching.FOUNDATIONS if slug in teaching.TALK_TOPICS for q in qs]
        asked2, state2 = [], {"foundation_search": 18, "talk_search": 6, "talk_first": 99}
        with patch.object(teaching, "ytdlp_search", side_effect=lambda q, n=15: asked2.append(q) or []):
            for _ in range(len(first) // 2 + 1):
                teaching.discover_foundations({}, state2, 3)
        nights = [asked2[i:i + 3] for i in range(0, len(asked2), 3)]
        self.assertEqual([q for night in nights for q in night[:2]], first + [flat[18 % len(flat)], flat[19 % len(flat)]])
        self.assertEqual([night[2] for night in nights], [talks[(6 + i) % len(talks)] for i in range(len(nights))])
        self.assertEqual((state2["foundation_first"], state2["foundation_search"]), (len(first), 20))
        # tonight's lessons: after a teacher's talk, one waiting lesson on arriving at ease or on teaching someone else, then the other basics
        lessons = dict(LESSONS, **{teaching.BASICS + "first-steps": {"lessons": [{"youtube_id": "F1", "channel": "Ana Dance", "title": "Your first steps", "pos": 20, "neg": 0}]},
                                   teaching.BASICS + "teaching-others": {"lessons": [{"youtube_id": "P1", "channel": "Quiet Teacher", "title": "Show a friend their first step", "pos": 2, "neg": 0},
                                                                                     {"youtube_id": "P2", "channel": "Slow Steps", "title": "Teach your partner to turn", "pos": 2, "neg": 0}]},
                                   teaching.BASICS + teaching.TALKS: {"lessons": [{"youtube_id": "T1", "channel": "Talker", "title": "How I teach adults", "pos": 2, "neg": 0}]}})
        got = teaching.tonight(teaching.build_teachers(lessons, {}, {}), {}, 5, today=today)
        self.assertEqual(([l["youtube_id"] for _, l in got[0]][:3], got[1], got[2]), (["T1", "P1", "F1"], 3, 1))

    def test_the_open_search_never_reads_a_paper_twice_and_the_model_proposes_its_tags(self):
        papers = [dict(PAPER, url="https://europepmc.org/article/MED/%d" % i, title="Paper %d" % i) for i in (1, 2, 3)]
        state, search = {"paper_first": len(teaching.FIRST_QUERIES)}, (lambda q, n=20: papers)       # the owner's searches are done: the ordinary turn
        self.assertEqual([teaching.paper_key(p) for p in teaching.discover_papers(state, {}, 2, search=search)], ["paper-med-1", "paper-med-2"])
        self.assertEqual([teaching.paper_key(p) for p in teaching.discover_papers(state, {}, 2, search=search)], ["paper-med-3"])
        self.assertEqual((teaching.discover_papers(state, {}, 2, search=search), state["paper_search"]), ([], 3))
        # the research does not end: the second turn through the queries looks 20 papers further down, the cap is years away
        asked, deep = [], (lambda q, n=20: asked.append(n) or [])
        for turn in (0, 1, 2, 40):
            state["paper_search"] = turn * len(teaching.PAPER_QUERIES)
            teaching.discover_papers(state, {}, 2, search=deep)
        self.assertEqual(asked, [20, 40, 60, teaching.PAPER_DEPTH_MAX])
        urls = []
        with patch.object(teaching, "get_json", side_effect=lambda u, **kw: urls.append(u) or {}):
            teaching.europe_pmc('ABSTRACT:"external focus"', n=teaching.PAPER_DEPTH_MAX)
        self.assertIn("pageSize=%d" % (3 * teaching.PAPER_DEPTH_MAX), urls[0])
        item = (teaching.paper_key(papers[0]), "", "", [])
        note = teaching.science_note(item, Model(note=dict(NOTE, tags=["imagery", "nonsense", "quick_win"])), sources=[papers[0]], topic=papers[0]["title"])
        self.assertEqual((note["status"], note["tags"], note["topic"]), ("ok", ["imagery", "quick_win"], "Paper 1"))
        self.assertEqual(teaching.science_note(item, Model(), sources=[papers[0]])["status"], "thin")       # no practice named: it cannot be joined
        self.assertEqual(len(set(teaching.PAPER_QUERIES)), len(teaching.PAPER_QUERIES))
        # in a paper database "dance" is also the honeybee's dance: a dance query is kept on people, other queries are left alone
        asked = []
        with patch.object(teaching, "get_json", side_effect=lambda u, **kw: asked.append(u) or {}):
            teaching.europe_pmc('ABSTRACT:dance AND ABSTRACT:learning'); teaching.europe_pmc('ABSTRACT:"external focus"')
        self.assertEqual(["honeybee" in u and "participants" in u for u in asked], [True, False])

    def test_a_night_of_reading_topic_notes_and_papers_from_the_open_search(self):
        jsave("tutorial_results.json", LESSONS)
        papers = [dict(PAPER, url="https://europepmc.org/article/MED/%d" % i, title="Paper %d" % i) for i in (1, 2)]
        model = Model(note=dict(NOTE, tags=["imagery"]))
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "ytdlp_search", return_value=[]), patch.object(teaching, "science_sources", return_value=[PAPER]), \
                patch.object(teaching, "europe_pmc", return_value=papers), patch.object(common, "log"):
            rec = teaching.run(budget=0)
        # three topics and two papers; the second paper's quotes are not in its own abstract, so its note is not used
        self.assertEqual((rec["counters"].get("science_ok"), rec["counters"].get("paper_ok"), rec["counters"].get("paper_thin"), model.asked), (3, 1, 1, ["science"] * 5))
        counts = jload("pedagogy/bdf_system.json")["counts"]
        self.assertEqual((counts["science_notes"], counts["paper_notes"], counts["practices_total"]), (3, 1, len(teaching.PRACTICE)))
        with open("BDF_TEACHING_SYSTEM.md", encoding="utf-8") as f:
            self.assertIn("## Papers found by the open search (1;", f.read())

    def test_when_the_days_free_quota_is_gone_no_lesson_is_blamed_and_the_stage_stops_asking(self):
        jsave("tutorial_results.json", LESSONS)

        class Spent(Model):
            why = {}

            def json(self, system, user, **kw):
                self.asked.append("asked")
                self.why = {"no_model_available": self.why.get("no_model_available", 0) + 1}
                return None

        spent = Spent()
        with patch.object(teaching, "LLM", return_value=spent), patch.object(teaching, "fetch_comments", return_value=[]), patch.object(teaching, "ytdlp_search", return_value=[]), \
                patch.object(teaching, "science_sources", return_value=[PAPER]), patch.object(common, "log"), patch.object(common, "warn"):
            rec = teaching.run(budget=5, science=2)
        # one question shows that no model can be asked: nothing is written against the topic or a lesson, and nothing else is asked
        self.assertEqual((spent.asked, rec["counters"].get("method_failed"), rec["counters"].get("stopped_early"), os.path.exists("pedagogy/methods/A1.json")), (["asked"], None, 1, False))
        self.assertEqual((os.listdir("pedagogy/science"), rec["errors"]), ([], []))
        # the mentor's own words are described, never kept: a sentence in the first person is dropped
        self.assertEqual((teaching._described("The teacher laughs at her own slip."), teaching._described("I will mirror this for you."), teaching._described("Let's try it once more.")), (True, False, False))

    def test_when_a_models_day_quota_ends_the_research_is_read_and_no_lesson_is_blamed(self):
        """The night of 21 November 2026: one model's day quota ended during the tenth lesson, the next models gave nothing usable for
        that video, and the stage read it as "nobody can be asked": no mentor look, and not one research topic read."""
        jsave("tutorial_results.json", LESSONS)

        class NoVideo(Model):   # every video question meets a spent day quota and comes back without an answer
            why = {}

            def json(self, system, user, **kw):
                if kw.get("video_url"):
                    self.asked.append("video")
                    self.why = {"day_quota_used_up": self.why.get("day_quota_used_up", 0) + 1}
                    return None
                return super().json(system, user, **kw)

        model = NoVideo()
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "fetch_comments", return_value=[]), patch.object(teaching, "ytdlp_search", return_value=[]), \
                patch.object(teaching, "science_sources", return_value=[PAPER]), patch.object(common, "log"), patch.object(common, "warn"):
            rec = teaching.run(budget=5, science=2)
        # the research is read first; then three videos in a row without a reading stop the videos, and nothing is written against a lesson
        c = rec["counters"]
        self.assertEqual((model.asked, c.get("science_ok"), c.get("method_unanswered"), c.get("method_failed"), c.get("stopped_early")), (["science", "science", "video", "video", "video"], 2, 3, None, 1))
        self.assertEqual((os.listdir("pedagogy/methods") if os.path.isdir("pedagogy/methods") else [], jload("pedagogy/bdf_system.json")["counts"]["science_notes"]), ([], 2))

    def test_one_question_lost_to_a_spent_quota_does_not_end_the_night(self):
        """The night of 22 November 2026 did the same work whole: when one model's quota ends, the next models answer the next question."""
        jsave("tutorial_results.json", LESSONS)

        class OneLost(Model):
            why, lost = {}, False

            def json(self, system, user, **kw):
                if kw.get("video_url") and not self.lost:
                    self.lost = True
                    self.asked.append("lost")
                    self.why = {"day_quota_used_up": 1}
                    return None
                return super().json(system, user, **kw)

        model = OneLost()
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "fetch_comments", return_value=[]), patch.object(teaching, "ytdlp_search", return_value=[]), \
                patch.object(teaching, "science_sources", return_value=[PAPER]), patch.object(common, "log"), patch.object(common, "warn"):
            rec = teaching.run(budget=3, looks=2, science=1)
        c = rec["counters"]
        self.assertEqual((model.asked, c.get("method_unanswered"), c.get("method_ok"), c.get("mentor_look_ok"), c.get("stopped_early")), (["science", "lost", "method", "method", "look", "look"], 1, 2, 2, None))
        self.assertEqual(len(os.listdir("pedagogy/methods")), 2)   # the lesson that met the spent quota has no record: it is studied another night

    def test_a_topic_the_model_did_not_answer_about_is_asked_again_after_two_days_not_a_month(self):
        today = dt.date(2026, 11, 23)
        read = {item[0]: {"status": "ok", "written_at": "2026-11-22T19:00:00Z"} for item in teaching.SCIENCE}
        key = teaching.SCIENCE[0][0]
        waits = dict(read, **{key: {"status": "failed", "written_at": "2026-11-22T19:00:00Z"}})
        again = dict(read, **{key: {"status": "failed", "written_at": "2026-11-21T19:00:00Z"}})
        thin = dict(read, **{key: {"status": "thin", "written_at": "2026-11-21T19:00:00Z", "question": teaching.QUESTION}})
        self.assertEqual(([i[0] for i in teaching.pick_science(waits, 3, today)], [i[0] for i in teaching.pick_science(again, 3, today)], [i[0] for i in teaching.pick_science(thin, 3, today)]), ([], [key], []))

    def test_a_subject_is_judged_against_itself_and_one_about_the_person_is_asked_its_own_question(self):
        # 17 December 2026: twelve subjects about the person had a record and not one finding. Their sources had been asked whether
        # they were about teaching movement.
        asked = []
        class Listens(Model):
            def json(self, system, user, **kw):
                asked.append((system, user))
                return Model.json(self, system, user, **kw)
        self.assertEqual((set(teaching.ASKS), all(len(q.split()) >= 6 for q in teaching.ASKS.values())), (set(teaching.PERSON_TOPICS), True))
        by_key = {i[0]: i for i in teaching.SCIENCE}
        person, older, paper = by_key["machines_that_befriend_and_loneliness"], by_key["external_focus"], ("paper-med-1", "", "", [])
        notes = [teaching.science_note(item, Listens(note=dict(NOTE, tags=["imagery"])), sources=[PAPER]) for item in (person, older, paper)]
        self.assertEqual([system for system, _ in asked], [teaching.PERSON_SYSTEM, teaching.TOPIC_SYSTEM, teaching.SCIENCE_SYSTEM])
        self.assertEqual(["QUESTION: " + teaching.ASKS[person[0]] in asked[0][1], "QUESTION:" in asked[1][1], "QUESTION:" in asked[2][1]], [True, False, False])
        self.assertEqual([(n["status"], n["question"]) for n in notes], [("ok", teaching.QUESTION)] * 3)
        self.assertEqual(len({teaching.PERSON_SYSTEM, teaching.TOPIC_SYSTEM, teaching.SCIENCE_SYSTEM}), 3)
        self.assertIn("about learning or teaching movement", teaching.SCIENCE_SYSTEM)                   # the open search is asked what it was always asked
        self.assertTrue(all("about learning or teaching movement" not in q and "says anything about the TOPIC" in q + teaching.TOPIC_SYSTEM for q in (teaching.TOPIC_SYSTEM, teaching.PERSON_SYSTEM)))
        self.assertTrue(all(word in teaching.PERSON_SYSTEM for word in ("any part of the QUESTION", "preprint", "against what the designers hope for")))
        # a reader that says the sources are not about the subject is recorded as having said so
        said_no = teaching.science_note(person, Model(note=dict(NOTE, relevant=False)), sources=[PAPER])
        self.assertEqual((said_no["status"], said_no.get("said_not_about_it"), notes[0].get("said_not_about_it")), ("thin", True, None))
        # what stood as "thin" or "no sources" under the older question was never really read: it is asked again now, the subjects
        # about the person first and in the order they are read in; a note that stood stays as it is
        today = dt.date(2026, 12, 17)
        stood = {k: {"status": "ok", "written_at": "2026-12-01T20:00:00Z"} for k in by_key if k not in teaching.PERSON_TOPICS}
        stood["virtual_coaches"] = {"status": "thin", "written_at": "2026-11-28T20:00:00Z"}
        for k in teaching.PERSON_READ_IN[:3]:
            stood[k] = {"status": "thin", "written_at": "2026-12-16T06:07:00Z"}
        stood[teaching.PERSON_READ_IN[6]] = {"status": "no_sources", "written_at": "2026-12-16T21:11:00Z"}
        comes_first = [k for k in teaching.PERSON_READ_IN if k not in teaching.LEANS_ON_THE_FIELD]
        self.assertEqual([i[0] for i in teaching.pick_science(stood, 8, today)], comes_first[:8])
        # the older strands' subject that is asked again comes before what leans on the field, and after the rest about the person
        whole = [i[0] for i in teaching.pick_science(stood, len(teaching.SCIENCE), today)]
        self.assertEqual((whole[:20], whole[20], whole[21:]), (comes_first, "virtual_coaches", [k for k in teaching.PERSON_READ_IN if k in teaching.LEANS_ON_THE_FIELD]))
        after = dict(stood, **{k: {"status": "ok", "written_at": "2026-12-17T20:00:00Z", "question": teaching.QUESTION} for k in teaching.PERSON_TOPICS})
        self.assertEqual([i[0] for i in teaching.pick_science(after, 8, today)], ["virtual_coaches"])
        again = dict(after, virtual_coaches={"status": "thin", "written_at": "2026-12-17T20:00:00Z", "question": teaching.QUESTION})
        self.assertEqual(teaching.pick_science(again, 8, today), [])
        # a note that stands on one index while the other was away is read again after a week, with both; not after half a year
        one_index = dict(again, a_machine_that_speaks_first={"status": "ok", "written_at": "2026-12-17T20:00:00Z", "question": teaching.QUESTION, "indexes_that_did_not_answer": ["Europe PMC"]})
        self.assertEqual(([i[0] for i in teaching.pick_science(one_index, 8, dt.date(2026, 12, 23))], [i[0] for i in teaching.pick_science(one_index, 8, dt.date(2026, 12, 25))]),
                         ([], ["a_machine_that_speaks_first"]))

    def test_what_a_note_about_the_person_tells_the_figure_to_do_is_not_joined_until_it_is_checked(self):
        # Read by eye on 17 December 2026 (atlas_daily 128): the first five notes about the person quoted their sources word for word,
        # and one told the figure to stay with a person in distress and not send them on, where its source only described what machines do.
        note = lambda key, tag, do: {"key": key, "status": "ok", "topic": key.replace("_", " "), "tags": [tag], "principle": "p", "for_the_teacher": [do], "when_it_does_not_apply": "",
                                     "findings": [{"finding": "f", "quote": "q", "source": PAPER["url"]}], "sources": [{"url": PAPER["url"], "title": "t", "authors": "a", "year": "2001", "journal": "j"}]}
        notes = {"mirrors_in_dance": note("mirrors_in_dance", "social_connection", "Turn your back."),
                 "machines_that_befriend_and_loneliness": note("machines_that_befriend_and_loneliness", "social_connection", "Stay with a person in distress.")}
        s = teaching.fuse([], {}, notes, today=dt.date(2026, 12, 17))
        joined = {n["key"]: n for p in s["practices"] if p["tag"] == "social_connection" for n in p["science"]}
        self.assertEqual((joined["mirrors_in_dance"]["for_the_teacher"], joined["machines_that_befriend_and_loneliness"]["for_the_teacher"], joined["machines_that_befriend_and_loneliness"]["principle"]),
                         (["Turn your back."], [], "p"))
        listed = {n["key"]: n for n in s["science"]}
        self.assertEqual((listed["machines_that_befriend_and_loneliness"]["for_the_teacher"], listed["machines_that_befriend_and_loneliness"].get("instructions_held"), len(listed["machines_that_befriend_and_loneliness"]["findings"]),
                          listed["mirrors_in_dance"]["for_the_teacher"], "instructions_held" in listed["mirrors_in_dance"]), ([], 1, 1, ["Turn your back."], False))
        self.assertNotIn("Stay with a person in distress.", json.dumps(s) + teaching.render(s))
        self.assertEqual(notes["machines_that_befriend_and_loneliness"]["for_the_teacher"], ["Stay with a person in distress."])      # the note itself is left as it was written

    def test_the_second_index_gives_the_papers_of_the_field_of_machines_and_says_they_are_preprints(self):
        long = "Participants who talked with the companion every day reported less loneliness after one week. " * 6
        feed = """<?xml version='1.0' encoding='UTF-8'?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
  <title>arXiv Query</title><opensearch:totalResults>3</opensearch:totalResults>
  <entry><id>http://arxiv.org/abs/2501.00001v2</id><published>2025-01-02T10:00:00Z</published><title>Companions   and
     loneliness.</title><summary>  %s </summary><author><name>A. One</name></author><author><name>B. Two</name></author></entry>
  <entry><id>http://arxiv.org/abs/2502.00002v1</id><published>2025-02-03T10:00:00Z</published><title>Too short to read</title><summary>short</summary><author><name>C</name></author></entry>
  <entry><id>http://arxiv.org/abs/cs/0501003v1</id><published>2005-01-03T10:00:00Z</published><title>An old one</title><summary>%s</summary><author><name>D</name></author></entry>
</feed>""" % (long, long)
        urls = []
        with patch.object(teaching, "ARXIV_EVERY", 0), patch.object(teaching, "http", side_effect=lambda u, **kw: urls.append((u, kw)) or (200, feed, {})):
            got = teaching.arxiv('abs:"AI companion" AND abs:loneliness')
            teaching.arxiv('abs:"AI companion"', n=5, newest=True)
            self.assertEqual(teaching.arxiv(""), [])
        self.assertEqual([(p["url"], p["kind"], p["year"], p["published"], p["title"], p["authors"]) for p in got],
                         [("https://arxiv.org/abs/2501.00001", "preprint", "2025", "2025-01-02", "Companions and loneliness", "A. One, B. Two"),
                          ("https://arxiv.org/abs/cs/0501003", "preprint", "2005", "2005-01-03", "An old one", "D")])
        self.assertTrue(all("preprint" in p["journal"] and len(p["text"]) >= 400 and "  " not in p["text"] for p in got))
        self.assertEqual((len(urls), urls[0][0].startswith("https://export.arxiv.org/api/query?"), "sortBy=relevance" in urls[0][0], "sortBy=submittedDate" in urls[1][0], "max_results=10" in urls[1][0]),
                         (2, True, True, True, True))
        self.assertIn("abs%3A%22AI+companion%22+AND+abs%3Aloneliness", urls[0][0])
        # a question the index cannot read is answered with an entry that is an error: it is not taken for a paper
        wrong = feed.replace("http://arxiv.org/abs/2501.00001v2", "http://arxiv.org/api/errors#incorrect_id_format")
        with patch.object(teaching, "ARXIV_EVERY", 0), patch.object(teaching, "http", return_value=(200, wrong, {})):
            with self.assertRaises(ValueError):
                teaching.arxiv('abs:"AI companion"')
        # its terms: no more than one request every three seconds
        naps, clock = [], [100.0]
        with patch.object(teaching.time, "sleep", side_effect=lambda t: naps.append(round(t, 1)) or clock.__setitem__(0, clock[0] + t)), \
                patch.object(teaching.time, "time", side_effect=lambda: clock[0]), patch.object(teaching, "http", return_value=(200, feed, {})):
            teaching._arxiv_asked[0] = 0.0
            teaching.arxiv("abs:a"); teaching.arxiv("abs:b")
            clock[0] += 60
            teaching.arxiv("abs:c")
        self.assertEqual(naps, [teaching.ARXIV_EVERY])
        # every subject it is asked about is a subject of the list, asked of abstracts only, and the first index is still asked about it
        by_key = {i[0]: i for i in teaching.SCIENCE}
        self.assertTrue(all(k in by_key and by_key[k][2] and "abs:" in q and "ABSTRACT:" not in q for k, q in teaching.ARXIV.items()))
        subject, calls = by_key["taking_turns_with_a_machine"], []
        with patch.object(teaching, "arxiv", side_effect=lambda q, **kw: calls.append(("second", q)) or got), \
                patch.object(teaching, "europe_pmc", side_effect=lambda q, n=4: calls.append(("first", q)) or [PAPER]), patch("pipeline.sources.wiki_page", return_value=None):
            found = teaching.science_sources(subject)
            calls_plain = len(calls)
            teaching.science_sources(by_key["dance_and_sleep"])
        self.assertEqual(([s["kind"] for s in found], found.unanswered, calls[:2], [c[0] for c in calls[calls_plain:]]),
                         (["preprint", "preprint", "paper"], [], [("second", teaching.ARXIV[subject[0]]), ("first", subject[2])], ["first"]))

    def test_an_index_that_does_not_answer_writes_nothing_against_a_subject(self):
        # The night of 16 December 2026: the index of papers answered 503 for hours. Five subjects were written "thin" from an encyclopedia
        # page alone and one "no sources", each to wait a month or a week; and the stage was marked with an error that was not ours.
        down = common.HttpError(503, '{"errMsg": "Search service is temporarily unavailable"}', "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=x")
        page = {"url": "https://en.wikipedia.org/wiki/Loneliness", "title": "Loneliness", "text": "Loneliness is an unpleasant emotional response to perceived isolation. " * 20}
        by_key = {i[0]: i for i in teaching.SCIENCE}
        only_first, both = by_key["dancing_and_feeling_less_alone"], by_key["machines_that_befriend_and_loneliness"]
        preprints = [dict(PAPER, url="https://arxiv.org/abs/2501.0000%d" % i, kind="preprint", journal="arXiv (a preprint: not reviewed)") for i in (1, 2, 3)]
        self.assertEqual((teaching.index_away(down), teaching.index_away(TimeoutError()), teaching.index_away(ValueError("bad json")), teaching.index_away(common.HttpError(400, "", "https://example.org"))),
                         (True, True, False, False))
        with patch.object(teaching, "europe_pmc", side_effect=down), patch.object(teaching, "arxiv", return_value=preprints), patch("pipeline.sources.wiki_page", return_value=page), patch.object(common, "warn"), \
                patch.object(teaching, "warn"):
            found = teaching.science_sources(only_first)
            self.assertEqual(([s["kind"] for s in found], found.unanswered), (["encyclopedia"], ["Europe PMC"]))
            model = Model(note=dict(NOTE, tags=["imagery"]))
            note = teaching.science_note(only_first, model)
            self.assertEqual((note["status"], note["indexes_that_did_not_answer"], model.asked), ("index_away", ["Europe PMC"], []))      # no question is spent
            # a subject whose papers are in the second index is read from it: a note that stands is kept and says which index was away
            stands = teaching.science_note(both, Model(note=dict(NOTE, tags=["imagery"], findings=[dict(f, source=preprints[0]["url"]) for f in NOTE["findings"]])))
            self.assertEqual((stands["status"], stands["indexes_that_did_not_answer"], [s["kind"] for s in stands["sources"]]), ("ok", ["Europe PMC"], ["encyclopedia", "preprint", "preprint", "preprint"]))
            # and one that does not stand is not written "thin": the papers it lacked may be the ones that did not come
            weak = teaching.science_note(both, Model(note=dict(NOTE, tags=["imagery"], findings=[])))
            self.assertEqual(weak["status"], "index_away")
        # a whole night with the indexes away: nothing is written, nothing is an error, the open search keeps its turn. (Fifteen subjects
        # are read from an encyclopedia page alone and ask no index; here they stand already, so that every subject due needs an index.)
        jsave("tutorial_results.json", LESSONS)
        jsave("pedagogy/research_state.json", {"paper_first": len(teaching.FIRST_QUERIES), "paper_search": 5})
        of_no_index = sorted(i[0] for i in teaching.SCIENCE if not i[2] and i[0] not in teaching.ARXIV and i[0] not in teaching.ERIC)
        for key in of_no_index:
            jsave("pedagogy/science/%s.json" % key, {"key": key, "status": "ok", "written_at": common.now_iso(), "question": teaching.QUESTION})
        model, asked_of_the_index = Model(note=dict(NOTE, tags=["imagery"])), []
        def away(q, n=4):
            if not q:                                          # as the index itself: a subject with no question for it is not asked of it
                return []
            asked_of_the_index.append(q)
            raise down
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "ytdlp_search", return_value=[]), patch.object(teaching, "europe_pmc", side_effect=away), \
                patch.object(teaching, "arxiv", side_effect=TimeoutError()) as second, patch.object(teaching, "eric", side_effect=TimeoutError()) as third, \
                patch("pipeline.sources.wiki_page", return_value=page) as pages, patch.object(common, "log"), patch.object(common, "warn"), patch.object(teaching, "warn"):
            rec = teaching.run(budget=0, science=None)
        c = rec["counters"]
        # found away once each: the first index by the open search, the second and the third (23 December 2026, the index of education) by the
        # first subject that asked them. None is asked again for every subject of the night, and no encyclopedia page is fetched for a subject that is
        # left: the two pages are those of the two subjects that found an index away
        self.assertEqual((len(asked_of_the_index), second.call_count, third.call_count, pages.call_count, len(of_no_index)), (1, 1, 1, 2, 15))
        self.assertEqual((rec["errors"], c.get("science_left_for_a_night_the_index_answers"), c.get("open_paper_search_not_answered"), c.get("science_thin"), c.get("science_no_sources"), model.asked),
                         ([], len(teaching.SCIENCE) - 15, 1, None, None, []))            # every subject due is taken in order; none could be read
        self.assertEqual((sorted(f[:-5] for f in os.listdir("pedagogy/science")), jload("pedagogy/research_state.json")["paper_search"]), (of_no_index, 5))
        self.assertTrue(any("did not answer tonight (ERIC, Europe PMC" in n and "subjects left unread" in n for n in rec["notes"]))

    def test_a_subject_left_for_an_index_that_is_away_does_not_stand_in_the_way_of_the_next(self):
        # 17 December 2026 (atlas_daily 129): the first index had been away since the evening before. The six subjects due were five that only it holds and one
        # that did not stand without it; behind them stood eight that the second index could have given, and the night read nothing.
        down = common.HttpError(503, '{"errMsg": "Search service is temporarily unavailable"}', "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=x")
        stands = {"status": "ok", "written_at": "2026-12-17T03:29:00Z", "question": teaching.QUESTION}
        for key, _, _, _ in teaching.SCIENCE:
            if key not in teaching.PERSON_TOPICS or key in teaching.PERSON_READ_IN[:5]:
                jsave("pedagogy/science/%s.json" % key, dict(stands, key=key))
        due = [i[0] for i in teaching.pick_science(teaching._records(teaching.SCIENCE_DIR), len(teaching.SCIENCE), dt.date(2026, 12, 17))]
        only_the_first = [k for k in due if k not in teaching.ARXIV]
        # what comes first is held by the first index only (18 subjects); the second index holds what leans on the field, read last (9 not yet read)
        self.assertEqual((len(due), due[:18] == only_the_first, all(k in teaching.LEANS_ON_THE_FIELD for k in due[18:]), len(only_the_first)), (27, True, True, 18))
        jsave("tutorial_results.json", LESSONS)
        jsave("pedagogy/research_state.json", {"paper_first": len(teaching.FIRST_QUERIES), "paper_search": 5})
        preprints = [dict(PAPER, url="https://arxiv.org/abs/2501.0000%d" % i, kind="preprint", journal="arXiv (a preprint: not reviewed)") for i in (1, 2, 3)]
        good = dict(NOTE, tags=["imagery"], findings=[dict(f, source=preprints[0]["url"]) for f in NOTE["findings"]])

        class SecondDoesNotStand(Model):          # the first subject the second index gives finds nothing to stand on; the two after it stand
            def json(self, system, user, **kw):
                Model.json(self, system, user, **kw)
                return dict(good, findings=[]) if len(self.asked) == 1 else good
        model = SecondDoesNotStand()

        def away(q, n=4):
            raise down
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "ytdlp_search", return_value=[]), patch.object(teaching, "europe_pmc", side_effect=away), \
                patch.object(teaching, "eric", side_effect=away), \
                patch.object(teaching, "arxiv", return_value=preprints), patch("pipeline.sources.wiki_page", return_value=None), patch.object(common, "log"), patch.object(common, "warn"), patch.object(teaching, "warn"):
            rec = teaching.run(budget=0, science=2)
        c = rec["counters"]
        written = sorted(k for k in due if os.path.exists("pedagogy/science/%s.json" % k))
        # eighteen were left at no cost, the nineteenth was asked about and did not stand (nothing is written against it), the twentieth stood: two questions, the night's number
        self.assertEqual((rec["errors"], model.asked, c.get("science_ok"), c.get("science_left_for_a_night_the_index_answers"), c.get("science_asked_and_did_not_stand_with_an_index_away"), written),
                         ([], ["science", "science"], 1, 19, 1, [due[19]]))
        self.assertEqual(jload("pedagogy/science/%s.json" % due[19])["indexes_that_did_not_answer"], ["Europe PMC"])
        # nothing is written against the one that fell, so the night's own note says why it fell
        self.assertTrue(any(n.startswith("asked about and did not stand while an index was away, nothing written: %s (0 of 0 quotes found in 3 sources)" % due[18]) for n in rec["notes"]))

    def test_with_the_engine_off_nothing_is_asked_and_the_tables_are_still_rebuilt(self):
        jsave("tutorial_results.json", LESSONS)
        model = Model(enabled=False)
        with patch.object(teaching, "LLM", return_value=model), patch.object(teaching, "fetch_comments", side_effect=AssertionError("no network when off")), \
                patch.object(teaching, "ytdlp_search", side_effect=AssertionError("no network when off")), patch.object(teaching, "europe_pmc", side_effect=AssertionError("no network when off")), \
                patch.object(teaching, "science_sources", side_effect=AssertionError("no network when off")), patch.object(common, "log"):
            rec = teaching.run(budget=5, science=3)
        self.assertEqual((model.asked, rec["errors"]), ([], []))
        self.assertEqual(len(jload("pedagogy/teachers.json")["teachers"]), 4)
        self.assertTrue(os.path.exists("BDF_TEACHING_SYSTEM.md"))


if __name__ == "__main__":
    unittest.main()
