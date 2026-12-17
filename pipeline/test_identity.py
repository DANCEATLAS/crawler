"""Offline checks for the identity reading (30 November 2026): a video the crawl found by a dance's name is read against
what the library says the dance is; it is taken out only when two different models both say it shows another thing of
that name; and a hero video that failed its check is looked for again. The cases are the ones read by eye that day."""
import os
import time
import unittest
from unittest.mock import Mock, patch

from . import build_catalog, hero_qc, identity, pedagogy, readiness
from .common import jload, jsave
from .test_foundation import TemporaryProject
from .test_steps import TwoModels

FORMATION = {"slug": "formation-dance", "name": "Formation dance", "country": "United Kingdom (origin)", "era": "20th century to present", "aliases": ["formation team"],
             "tagline": "Team ballroom dancing with synchronized choreography and patterns", "profile": "Eight couples dance ballroom or Latin steps in shifting patterns."}
WAKA = {"slug": "waka-waka", "name": "Waka Waka", "country": "Bolivia, Peru", "era": "colonial to present", "tagline": "A satirical Andean bullfight dance with dozens of skirts and lively characters."}
SAID = lambda verdict, shows="": {"verdict": verdict, "shows": shows, "why": "the title names a pop song"}


def lesson(slug="formation-dance", yid="L1", title="\"FORMATION\" - Beyonce Dance TUTORIAL", **more):
    return dict({"youtube_id": yid, "slug": slug, "status": "ok", "title": title, "channel": "DNCR Dance Tutorials",
                 "extraction": {"language": "English", "teacher_style": "Counts a hip-hop routine in eights.", "counting_scheme": "5-6-7-8",
                                "steps_taught": [{"name": "the slay walk", "counts": "1-2", "description": "walk forward with a bounce"}], "quotes": [{"t": "0:10", "text": "okay ladies now let's get in formation"}]}}, **more)


def show(slug="waka-waka", yid="P1", **more):
    return dict({"youtube_id": yid, "slug": slug, "status": "ok", "kind": "performance",
                 "observation": {"setting": "A large paved plaza surrounded by modern buildings", "dancers": "a flash mob of several hundred people in street clothes",
                                 "footwork": "stepping side to side, hopping", "costume_and_props": "jeans and jackets; some hold flags",
                                 "music_heard": {"instruments": ["synthesizer", "electronic beats"], "vocals": "chorus"}, "signature_moments": [{"start_s": 34, "end_s": 42, "what": "everyone hops side to side"}]}}, **more)


class CardTests(unittest.TestCase):
    def test_the_card_says_what_the_dance_is_and_how_it_is_danced(self):
        research = {"profile": {"sections": {"how_it_is_danced": "Couples keep ballroom hold while the team changes from lines to circles."}}}
        self.assertEqual(identity.card(FORMATION, research),
                         "DANCE: Formation dance\nALSO CALLED: formation team\nWHERE AND WHEN: United Kingdom (origin); 20th century to present\n"
                         "WHAT IT IS: Team ballroom dancing with synchronized choreography and patterns Eight couples dance ballroom or Latin steps in shifting patterns.\n"
                         "HOW IT IS DANCED: Couples keep ballroom hold while the team changes from lines to circles.")
        self.assertTrue(identity.tells(identity.card(FORMATION)))
        bare = identity.card({"slug": "x", "name": "Xdance", "country": "France"}, {"profile": {"sections": {"how_it_is_danced": "not described in sources"}}})
        self.assertEqual((bare, identity.tells(bare)), ("DANCE: Xdance\nWHERE AND WHEN: France", False))      # a name and a country cannot tell a dance from its namesake

    def test_what_a_study_wrote_down_is_laid_out_for_the_reader(self):
        self.assertEqual(identity.lesson_text(lesson()).split("\n")[:3], ['VIDEO TITLE: "FORMATION" - Beyonce Dance TUTORIAL', "CHANNEL: DNCR Dance Tutorials", "SPOKEN LANGUAGE: English"])
        self.assertIn("THE TEACHER SAYS: okay ladies now let's get in formation", identity.lesson_text(lesson()))
        text = identity.show_text(show(), title="Waka Waka Biggest flashmob in the Netherlands")
        self.assertEqual((text.split("\n")[0], "MUSIC HEARD: synthesizer, electronic beats; vocals: chorus" in text, "PARTNERING" in text),
                         ("VIDEO TITLE: Waka Waka Biggest flashmob in the Netherlands", True, False))                # an empty line is left out


class CheckTests(unittest.TestCase):
    def test_one_reading_confirms(self):
        rec, llm = lesson(), TwoModels([SAID("this_dance")])
        self.assertEqual(identity.check(rec, "lesson", identity.card(FORMATION), llm), "this_dance")
        self.assertEqual((rec["status"], len(llm.asked), rec["identity"]["readings"][0]["model"], "status_before_identity" in rec), ("ok", 1, "lite-b", False))
        self.assertIn("WHAT THE LIBRARY SAYS THE DANCE IS\nDANCE: Formation dance", llm.asked[0]["user"])
        self.assertIn("VIDEO TITLE: \"FORMATION\" - Beyonce Dance TUTORIAL", llm.asked[0]["user"])

    def test_a_video_is_taken_out_only_when_two_models_both_say_another(self):
        rec, llm = lesson(), TwoModels([SAID("another", "choreography to Beyonce's song Formation"), SAID("another", "a pop song routine")])
        self.assertEqual(identity.check(rec, "lesson", identity.card(FORMATION), llm), "another")
        self.assertEqual((rec["status"], rec["status_before_identity"], [r["model"] for r in rec["identity"]["readings"]]), ("not_a_lesson", "ok", ["lite-b", "lite-a"]))
        self.assertEqual([q["avoid"] for q in llm.asked], [{"flash-the-writers", "lite-a"}, {"flash-the-writers", "lite-b"}])     # the second reader is another model; neither is the writer's
        seen = show()
        self.assertEqual(identity.check(seen, "performance", identity.card(WAKA), TwoModels([SAID("another"), SAID("another")])), "another")
        self.assertEqual(seen["status"], "not_the_dance")

    def test_the_first_reading_goes_to_the_model_the_other_stages_do_not_ask_first(self):
        # each cheap model answers 500 questions a day and the other stages ask the first of them: its day is kept for them and for second readings
        first = lambda models=("lite-a", "lite-b"): (lambda llm: (identity.check(lesson(), "lesson", identity.card(FORMATION), llm), llm.asked[0]["avoid"]))(TwoModels([SAID("this_dance")], models=models))
        self.assertEqual((first(), first()), (("this_dance", {"flash-the-writers", "lite-a"}), ("this_dance", {"flash-the-writers", "lite-a"})))
        self.assertEqual(first(models=("lite-a",)), ("this_dance", {"flash-the-writers"}))            # one model left: it is asked
        self.assertEqual(first(models=("lite-b",)), ("this_dance", {"flash-the-writers"}))

    def test_anything_less_leaves_the_record_standing_and_says_so(self):
        for answers, models, verdict, asked in (([SAID("another"), SAID("this_dance")], ("lite-a", "lite-b"), "unsure", 2), ([SAID("another"), SAID("unsure")], ("lite-a", "lite-b"), "unsure", 2),
                                                ([SAID("unsure")], ("lite-a", "lite-b"), "unsure", 1), ([SAID("another")], ("lite-a",), "one_reading", 1),
                                                ([SAID("another"), None], ("lite-a", "lite-b"), "one_reading", 2), ([None], ("lite-a", "lite-b"), "failed", 1),
                                                ([{"verdict": "maybe"}], ("lite-a", "lite-b"), "failed", 1)):
            rec, llm = lesson(), TwoModels(list(answers), models=models)
            self.assertEqual((identity.check(rec, "lesson", identity.card(FORMATION), llm), rec["status"], len(llm.asked)), (verdict, "ok", asked), answers)


class StageTests(TemporaryProject):
    def setUp(self):
        super().setUp()
        self.save("public/catalog/dances.app.json", {"styles": {"formation-dance": FORMATION, "waka-waka": WAKA, "bare": {"slug": "bare", "name": "Bare"}}})
        self.save("pipeline_state/active_ready.json", {"profiles": {"formation-dance": {"state": "active_ready", "missing": []}, "waka-waka": {"state": "building", "missing": ["mistakes"]},
                                                                      "far": {"state": "building", "missing": ["mistakes", "picture", "posture"]}}})
        self.save("hero_results.json", {"waka-waka": {"hero_video_youtube_id": "P1", "title": "Waka Waka Biggest flashmob in the Netherlands", "status": "crowd_wisdom_confident",
                                                      "video_stack": [{"youtube_id": "P1", "role": "hero"}, {"youtube_id": "P2", "role": "rendition"}]}})
        self.save("crawler_cache.json", {"waka-waka": {"hero_video_youtube_id": "P1"}, "other": {"hero_video_youtube_id": "Z"}})
        self.save("pipeline_state/hero_qc.json", {"waka-waka": {"checked_at": "2026-11-17T21:10:16Z", "hero": "P1", "verdict": "pass", "vision": {"dance_visible": True}}})

    def put(self, kind, rec):
        self.save(os.path.join("pedagogy", "videos" if kind == "lesson" else "performances", rec["youtube_id"] + ".json"), rec)

    def test_the_dances_at_the_line_are_read_first_and_nothing_is_read_twice(self):
        hours_ago = lambda n: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - n * 3600))
        read = lambda verdict, hours=0, version=identity.VERSION: {"version": version, "verdict": verdict, "asked_at": hours_ago(hours)}
        self.put("lesson", lesson(yid="L1")); self.put("performance", show(yid="P1")); self.put("lesson", lesson("far", "L2")); self.put("lesson", lesson("unlisted", "L3"))
        self.put("lesson", lesson("far", "L4", identity=read("this_dance"))); self.put("lesson", lesson("far", "L5", identity=read("unsure")))
        self.put("lesson", lesson("far", "L6", identity=read("failed", 2))); self.put("lesson", lesson("far", "L7", identity=read("one_reading", 21)))      # no second reader yesterday: today
        self.put("lesson", lesson("far", "L8", identity_card=True)); self.put("lesson", dict(lesson("far", "L9"), status="not_a_lesson"))                  # its own study rejected it
        self.assertEqual([(slug, kind, rec["youtube_id"]) for kind, path, rec, slug in identity.targets(10)],          # the one that waits for its second reader first
                         [("far", "lesson", "L7"), ("formation-dance", "lesson", "L1"), ("waka-waka", "performance", "P1"), ("far", "lesson", "L2"), ("unlisted", "lesson", "L3")])
        self.assertEqual([slug for *_, slug in identity.targets(2)], ["far", "formation-dance"])
        self.assertEqual([slug for *_, slug in identity.targets(10, only={"waka-waka"})], ["waka-waka"])

    def test_what_the_first_looser_question_took_out_or_doubted_is_read_again_first(self):
        old = lambda verdict: {"version": 1, "verdict": verdict, "asked_at": "2026-11-30T04:10:00Z"}
        self.put("lesson", lesson(yid="L1")); self.put("lesson", lesson("far", "OUT", identity=old("another"), status="not_a_lesson", status_before_identity="ok"))
        self.put("performance", show("far", "DOUBT", identity=old("one_reading"))); self.put("lesson", lesson("far", "FINE", identity=old("this_dance"))); self.put("lesson", lesson("far", "STOOD", identity=old("unsure")))
        self.assertEqual([rec["youtube_id"] for kind, path, rec, slug in identity.targets(10)], ["OUT", "DOUBT", "L1"])

    def test_a_record_taken_out_stands_again_when_the_stricter_question_does_not_confirm_it(self):
        mat = "performed entirely on a small floral mat"
        out = lambda **more: dict(show("waka-waka", "P1", status="not_the_dance", status_before_identity="ok", identity={"version": 1, "verdict": "another", "readings": [{"why": "no " + mat}]}), **more)
        rec = out()
        self.assertEqual((identity.check(rec, "performance", identity.card(WAKA), TwoModels([SAID("this_dance")])), rec["status"], "status_before_identity" in rec, rec["identity"]["restored"]), ("this_dance", "ok", False, True))
        rec = out()
        self.assertEqual((identity.check(rec, "performance", identity.card(WAKA), TwoModels([SAID("unsure")])), rec["status"]), ("unsure", "ok"))
        for answers, models, verdict in (([SAID("another"), SAID("another")], ("lite-a", "lite-b"), "another"), ([SAID("another")], ("lite-a",), "one_reading"), ([None], ("lite-a", "lite-b"), "failed"),
                                         ([SAID("another"), SAID("this_dance")], ("lite-a", "lite-b"), "unsure")):
            rec = out()
            got = identity.check(rec, "performance", identity.card(WAKA), TwoModels(list(answers), models=models))
            self.assertEqual((got, rec["status"], rec.get("status_before_identity")), (verdict, "ok" if verdict == "unsure" else "not_the_dance", None if verdict == "unsure" else "ok"), answers)
        self.assertIn("Never answer \"another\" because something in the description is missing", identity.SYSTEM)
        # a lesson its own study had rejected is not the identity reading's to put back
        self.assertFalse(identity.taken_out(dict(lesson(), status="not_a_lesson")))

    def test_a_hero_wrongly_taken_down_is_put_back(self):
        self.put("performance", show(yid="P1"))
        with patch("builtins.print"):
            identity.run_block(TwoModels([SAID("another", "no mat is seen"), SAID("another", "a stage, not a mat")]), Mock(), 10)
            self.assertEqual((jload("hero_results.json")["waka-waka"]["hero_video_youtube_id"], jload("pedagogy/performances/P1.json")["status"]), (None, "not_the_dance"))
            rec = jload("pedagogy/performances/P1.json"); rec["identity"]["version"] = 1; self.put("performance", rec)       # as the first question left it
            llm, rep = TwoModels([SAID("this_dance", "the court dance, on a stage")]), Mock()
            identity.run_block(llm, rep, 10)
        hero, check = jload("hero_results.json")["waka-waka"], jload("pipeline_state/hero_qc.json")["waka-waka"]
        self.assertEqual((hero["hero_video_youtube_id"], "failed_hero" in hero, hero["status"], [v["youtube_id"] for v in hero["video_stack"]]), ("P1", False, "restored", ["P1"]))
        self.assertEqual((check["verdict"], check["checked_at"], check["vision"], check.get("remove_from_db"), check["history"][-1]["put_back"]), ("pass", "", {"dance_visible": True}, None, "P1"))
        self.assertEqual((jload("hero_blocklist.json"), jload("pedagogy/performances/P1.json")["status"]), ({}, "ok"))
        self.assertIn("VIDEO TITLE: Waka Waka Biggest flashmob in the Netherlands", llm.asked[0]["user"])            # the title is still given while the hero is down
        self.assertEqual(sorted(c.args[0] for c in rep.inc.call_args_list), ["identity_hero_put_back", "identity_stands_again", "identity_this_dance"])
        # when the crawl has found another video meanwhile, that one stays
        self.save("hero_results.json", {"waka-waka": {"hero_video_youtube_id": "NEW", "failed_hero": "P1"}})
        self.assertFalse(hero_qc.restore_identity("waka-waka", "P1"))
        self.assertEqual(jload("hero_results.json")["waka-waka"]["hero_video_youtube_id"], "NEW")

    def test_a_hero_that_shows_a_namesake_comes_off_the_page_and_the_crawl_looks_again(self):
        self.put("lesson", lesson(yid="L1")); self.put("performance", show(yid="P1")); self.put("lesson", lesson("bare", "L3"))
        llm, rep = TwoModels([SAID("another", "a Beyonce routine"), SAID("another", "pop choreography"), SAID("another", "a flash mob to Shakira's song"), SAID("another", "a pop flash mob")]), Mock()
        with patch("builtins.print"):
            identity.run_block(llm, rep, 10)
        self.assertEqual((jload("pedagogy/videos/L1.json")["status"], jload("pedagogy/performances/P1.json")["status"], jload("pedagogy/videos/L3.json")["status"], len(llm.asked)),
                         ("not_a_lesson", "not_the_dance", "ok", 4))                       # "bare" has no description to read against: nobody was asked
        self.assertIn("VIDEO TITLE: Waka Waka Biggest flashmob in the Netherlands", llm.asked[2]["user"])           # the hero's title, from the crawl's results
        hero, check = jload("hero_results.json")["waka-waka"], jload("pipeline_state/hero_qc.json")["waka-waka"]
        self.assertEqual((hero["hero_video_youtube_id"], hero["failed_hero"], hero["video_stack"], hero["status"]), (None, "P1", [], "qc_failed_pending_recrawl"))
        self.assertEqual((check["verdict"], check["hard_fail"], check["remove_from_db"], check["namesake"], check["hero"]), ("fail", ["another_dance"], True, True, "P1"))
        self.assertTrue(jload("hero_blocklist.json")["waka-waka"]["P1"]["reason"].startswith("another_dance: a flash mob to Shakira"))
        self.assertEqual(sorted(jload("crawler_cache.json")), ["other"])
        self.assertEqual(sorted(c.args[0] for c in rep.inc.call_args_list), ["identity_another", "identity_another", "identity_hero_taken_down", "identity_no_description"])
        self.assertIn("formation-dance (lesson): a Beyonce routine; pop choreography", rep.note.call_args_list[-1].args[0])
        # the starting line no longer counts either record, and the page loses the namesake's stack
        self.assertEqual((readiness._by_slug(os.path.join("pedagogy", "videos")), readiness._by_slug(os.path.join("pedagogy", "performances"))), ({"bare": [jload("pedagogy/videos/L3.json")]}, {}))
        style = {"hero_video_youtube_id": "P1", "video_stack": [{"youtube_id": "P2"}]}
        build_catalog.attach_media("waka-waka", style, jload("hero_results.json"), jload("pipeline_state/hero_qc.json"), {})
        self.assertEqual((style["hero_video_youtube_id"], "video_stack" in style, style["hero_qc"]["verdict"]), (None, False, "fail"))
        # a performance that is not the dance's hero is only blocked for that dance
        self.assertFalse(hero_qc.fail_identity("formation-dance", "Q9", "a school drill"))
        self.assertEqual((sorted(jload("hero_blocklist.json")), "formation-dance" in jload("pipeline_state/hero_qc.json")), (["formation-dance", "waka-waka"], False))

    def test_the_two_video_studies_are_told_what_the_dance_is(self):
        about = identity.card(FORMATION)
        llm = TwoModels([{"dance_confirmed": False, "teacher_style": "teaches a pop routine"}, {"shows_dance": False}, {"dance_confirmed": False}])
        rec = pedagogy.analyse("formation-dance", "L1", {"title": "FORMATION - Beyonce", "channel": "c"}, "Formation dance", llm, about=about)
        seen = pedagogy.observe("formation-dance", "P9", "Formation dance", llm, about=about)
        self.assertEqual((rec["status"], rec["identity_card"], seen["status"], seen["identity_card"]), ("not_a_lesson", True, "not_the_dance", True))
        self.assertTrue(all(q["user"].startswith("DANCE: Formation dance\nALSO CALLED: formation team\nWHERE AND WHEN:") and "WHAT IT IS: Team ballroom dancing" in q["user"] for q in llm.asked[:2]))
        bare = pedagogy.analyse("bare", "L2", {"title": "t", "channel": "c"}, "Bare", llm)                   # nothing known about the dance yet: the name, as before
        self.assertEqual((bare["identity_card"], llm.asked[2]["user"].split("\n")[0]), (False, "DANCE: Bare"))
        # 17 December 2026: the night gives a film's reader the dance's names and where it belongs, and nothing of what the profile says the dance is or how it is
        # danced: what it writes down is then a second kind of witness of the profile. Such a record is read against the whole card afterwards
        names = identity.name_card(FORMATION, {"profile": {"sections": {"how_it_is_danced": "Couples keep ballroom hold while the team changes from lines to circles."}}})
        self.assertEqual((names, identity.tells(names)), ("DANCE: Formation dance\nALSO CALLED: formation team\nWHERE AND WHEN: United Kingdom (origin); 20th century to present", False))
        blind = pedagogy.observe("formation-dance", "P8", "Formation dance", TwoModels([{"shows_dance": True, "formation_and_space": "eight couples in lines"}]), about=names)
        asked = TwoModels([{"shows_dance": True}]); pedagogy.observe("formation-dance", "P8", "Formation dance", asked, about=names)
        self.assertEqual((blind["status"], blind["identity_card"], asked.asked[0]["user"].startswith(names + "\nWatch the video"), "WHAT IT IS" in asked.asked[0]["user"] or "HOW IT IS DANCED" in asked.asked[0]["user"]),
                         ("ok", False, True, False))
        self.assertIn("described under DANCE", pedagogy.EXTRACT_SYSTEM)
        self.assertIn("described under DANCE", pedagogy.PERF_SYSTEM)


class HeroTests(TemporaryProject):
    def test_a_failed_video_is_not_a_hero_for_the_crawl(self):
        ok = {"publish_gate": "publish", "hero_video_youtube_id": "v"}
        self.save("public/catalog/dances.app.json", {"styles": {"passed": dict(ok, hero_qc={"verdict": "pass"}), "failed": dict(ok, hero_qc={"verdict": "fail"}),
                                                                 "unchecked": dict(ok), "none": {"publish_gate": "publish"}}})
        with patch("builtins.print"):
            build_catalog.regen_dance_list()
        self.assertEqual({d["slug"]: d["has_hero"] for d in jload("dance_list.json")}, {"passed": True, "failed": False, "unchecked": True, "none": False})

    def test_a_video_the_crawl_found_after_a_failure_is_looked_at_the_same_night(self):
        recent = time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(time.time() - 86400))
        self.save("hero_results.json", {"again": {"hero_video_youtube_id": "NEW"}, "same": {"hero_video_youtube_id": "S"}})
        self.save("pipeline_state/hero_qc.json", {"again": {"checked_at": recent, "hero": "OLD", "verdict": "fail"}, "same": {"checked_at": recent, "hero": "S", "verdict": "pass", "vision": {"dance_visible": True}}})
        self.save("dance_list.json", [{"slug": "again", "name": "Again"}, {"slug": "same", "name": "Same"}])
        self.save("public/catalog/dances.app.json", {"styles": {"again": {"tagline": "A harvest dance of the valley"}}})
        looked = []
        def check_video(vid, dance, meta, llm, use_vision):
            looked.append((vid, dance.get("tagline")))
            return {"verdict": "pass", "checks": {}, "vision": {"dance_visible": True}}
        with patch.object(hero_qc, "YT_KEYS", ["k"]), patch.object(hero_qc, "LLM", return_value=Mock(enabled=True)), patch.object(hero_qc, "video_meta", return_value={}), \
                patch.object(hero_qc, "check_video", side_effect=check_video), patch("builtins.print"):
            hero_qc.run()
        self.assertEqual(looked, [("NEW", "A harvest dance of the valley")])                # not "same": its check is a check of the video that stands
        self.assertEqual((jload("pipeline_state/hero_qc.json")["again"]["hero"], jload("pipeline_state/hero_qc.json")["again"]["verdict"]), ("NEW", "pass"))
        asked = hero_qc.VISION_PROMPT.format(name="Again", country="Peru", title="t", what=" What it is: A harvest dance of the valley.")
        self.assertIn('Dance: "Again" (Peru). What it is: A harvest dance of the valley. Video title: "t".', asked)

    def test_a_film_whose_own_words_show_another_thing_of_the_name_is_failed_only_by_two_readers(self):
        # 14 December 2026: the wider film search found, for the dance Apu Inka, a band of that name; the picture shows people on a stage
        dance = {"slug": "apu-inka", "name": "Apu Inka", "country": "Peru", "tagline": "A dance drama of the Andes that plays out the capture of the Inca"}
        film = {"title": "Apu Inka band introduces Peruvian traditional music to Vietnam", "channel": "Vietnam Today", "desc": "The band Apu Inka plays in Hanoi.", "tags": ["music"]}
        another, this = {"verdict": "another", "shows": "a band called Apu Inka", "why": "the title says band"}, {"verdict": "this_dance", "shows": "the dance", "why": "fits"}
        read = lambda answers, d=dance, models=("lite-a", "lite-b"): (lambda llm: (hero_qc.reads_as_another(d, film, llm), llm))(TwoModels(list(answers), models=models))
        got, llm = read([another, another])
        self.assertEqual((got, [q["avoid"] for q in llm.asked]), ((True, "a band called Apu Inka"), [{"flash-the-writers"}, {"flash-the-writers", "lite-a"}]))
        self.assertIn("WHAT IT IS: A dance drama of the Andes", llm.asked[0]["user"])
        self.assertIn("title: Apu Inka band introduces Peruvian traditional music to Vietnam\nchannel: Vietnam Today", llm.asked[0]["user"])
        got, llm = read([this, another])
        self.assertEqual((got, len(llm.asked)), ((False, ""), 1))                                   # the first reader sees the dance: nobody else is asked
        self.assertEqual([read(a)[0][0] for a in ([another, this], [another, {"verdict": "unsure"}], [another, None], [None])], [False, False, False, False])
        self.assertEqual(read([another], models=("lite-a",))[0], (False, ""))                       # one voice takes no film out
        got, llm = read([another, another], d={"slug": "x", "name": "X"})
        self.assertEqual((got, len(llm.asked)), ((False, ""), 0))                                   # the library does not say what the dance is: nothing to read the film against
        # in the check itself: the film fails as a namesake, by the word the crawl's next search looks for ("another_dance": it then names the country first)
        llm = TwoModels([another, another])
        llm.enabled = True
        meta = {"v": dict(film, category="22", live="none", duration=200, hd=True, embeddable=True, privacy="public", views=900, likes=12)}
        with patch.object(hero_qc, "thumbnail_b64", return_value=(None, None)):
            res = hero_qc.check_video("v", dance, meta, llm)
        self.assertEqual((res["verdict"], res["hard_fail"], res["checks"]["another_thing_of_the_name"], "another_dance" in ",".join(res["hard_fail"])), ("fail", ["not_another_dance"], "a band called Apu Inka", True))
        llm = TwoModels([this])
        llm.enabled = True
        with patch.object(hero_qc, "thumbnail_b64", return_value=(None, None)):
            self.assertEqual(hero_qc.check_video("v", dance, meta, llm)["hard_fail"], [])


if __name__ == "__main__":
    unittest.main()
