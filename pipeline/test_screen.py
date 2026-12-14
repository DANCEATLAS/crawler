"""Offline checks for the reading before the writer (14 December 2026): is the candidate a dance, and does the atlas list it
already? Two different models, each copying words of the candidate's own article; a candidate leaves the queue only when
both say the same; a doubt goes to the writer as before; a known dance read as "not a dance" stops the night's removals."""
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from . import research, screen
from .catalog import NameIndex
from .common import jload
from .test_foundation import TemporaryProject
from .test_steps import TwoModels

PAGES = {
    "bhutan": "Bhutan, officially the Kingdom of Bhutan, is a landlocked country in South Asia situated in the Eastern Himalayas.",
    "shumka": "Shumka is a Ukrainian folk dance, lively and playful, danced by couples at weddings and at village feasts.",
    "kolo": "Kolo, traditional folk dance, is a collective dance performed by dancers who are interlinked to form a chain.",
    "alkap": "Alkap is a form of Bengali folk performance popular in the districts of Murshidabad, Malda and Birbhum.",
    "cueca": "The cueca is a family of musical styles and associated dances from Chile, Argentina and Bolivia.",
    "cuba": "Cuba, officially the Republic of Cuba, is an island country comprising the island of Cuba and many smaller islands.",
}
COUNTRY = "is a landlocked country in South Asia situated in the Eastern Himalayas"
FOLK = "Shumka is a Ukrainian folk dance, lively and playful"
CHAIN = "is a collective dance performed by dancers who are interlinked to form a chain"
ISLAND = "is an island country comprising the island of Cuba and many smaller islands"
STYLES = "is a family of musical styles and associated dances from Chile"
CATALOG = [{"slug": "kolo-dance", "name": "Kolo", "aliases": ["Kolo dance"]}, {"slug": "cueca", "name": "Cueca", "aliases": []}]


def cand(slug, name=None, status="queued", **more):
    return dict({"slug": slug, "name": name or slug.title(), "status": status, "wikipedia_url": "https://en.wikipedia.org/wiki/" + slug, "found_at": "2026-12-01"}, **more)


def page(url):
    return {"text": PAGES.get(str(url).rsplit("/", 1)[-1], "")}


def said(subject, quote="", name="", what="", other=()):
    return {"subject": subject, "quote": quote, "name": name, "other_names": list(other), "what": what}


NOT = said("not_a_dance", COUNTRY, what="a country")
DANCE = said("dance", FOLK, "Shumka", "a Ukrainian folk dance")


class ReadingTests(unittest.TestCase):
    def read(self, *answers, slug="bhutan", models=("lite-a", "lite-b")):
        llm = TwoModels(list(answers), models=models)
        with patch.object(screen.S, "wiki_page", side_effect=page):
            return screen.read(cand(slug), llm), llm

    def test_a_candidate_is_called_not_a_dance_only_by_two_readers_each_with_words_of_its_article(self):
        entry, llm = self.read(NOT, NOT)
        self.assertEqual((entry["verdict"], [r["model"] for r in entry["readings"]], [q["avoid"] for q in llm.asked]),
                         ("not_a_dance", ["lite-b", "lite-a"], [{"flash-the-writers", "lite-a"}, {"flash-the-writers", "lite-b"}]))      # two different cheap models, never the writer
        self.assertIn("THE ARTICLE OPENS:\nBhutan, officially", llm.asked[0]["user"])
        self.assertEqual(self.read(NOT, said("dance", COUNTRY, "Bhutan"))[0]["verdict"], "unclear")                              # they read it differently: the writer decides, as before
        self.assertEqual(self.read(NOT, said("not_a_dance", "It is a small kingdom, as everybody knows well."))[0]["verdict"], "unclear")   # words that are not in the article
        entry, llm = self.read(said("unclear"), NOT)
        self.assertEqual((entry["verdict"], len(llm.asked)), ("unclear", 1))                                                    # the first found no words: a second cannot make two
        self.assertEqual((self.read(NOT, models=("lite-a",))[0]["verdict"], self.read(NOT, None)[0]["verdict"], self.read(None)[0]["verdict"], self.read({"subject": "country"})[0]["verdict"]),
                         ("one_reading", "one_reading", "failed", "failed"))
        self.assertEqual(self.read(DANCE, DANCE, slug="shumka")[0]["verdict"], "dance")
        # the first real run (14 December 2026): "is a landlocked country" is 23 letters, and words that short were refused;
        # two readers agreed on Goa, Kerala and Holi and the candidates stayed in doubt. Fifteen letters of the text are enough; fewer are not
        short = lambda q: said("not_a_dance", q, what="a country")
        self.assertEqual((self.read(short("is a landlocked country"), short("a landlocked country in South Asia"))[0]["verdict"], self.read(short("Bhutan"), NOT)[0]["verdict"]), ("not_a_dance", "unclear"))
        # the second real run: a reader copies the sentence and leaves out what stands between ("officially the Kingdom of Bhutan"):
        # its words are not in the text as a whole, and a run of 25 letters of them is; ten letters here and ten there are not
        skipped = short("Bhutan is a landlocked country in South Asia situated in the Eastern Himalayas")
        entry = self.read(NOT, skipped)[0]
        self.assertEqual((entry["verdict"], entry["readings"][1]["quote"]), ("not_a_dance", "is a landlocked country in south asia situated in the eastern himalayas"))
        self.assertEqual(self.read(NOT, short("Bhutan is a country, landlocked, in Asia's south, in the Himalayas of the east"))[0]["verdict"], "unclear")

    def test_a_dance_is_listed_already_only_when_both_readers_names_lead_to_the_same_dance_of_the_atlas(self):
        idx = NameIndex(CATALOG)
        two = lambda a, b: {"readings": [{"names": a}, {"names": b}]}
        self.assertEqual(screen.listed_as(two(["Kolo"], ["Kolo dance", "Oro"]), idx), ("kolo-dance", 1.0))
        self.assertEqual(screen.listed_as(two(["Kolo"], ["Shumka"]), idx), (None, 0.0))                 # one reader's name leads nowhere: it goes to the writer
        self.assertEqual(screen.listed_as(two(["Kolos"], ["Kolos"]), idx), (None, 0.0))                 # alike, not the same: the judge decides after the writer, as before
        self.assertEqual(screen.listed_as(two(["Cueca"], ["Cueca"]), idx, own_slug="cueca"), (None, 0.0))   # a listed dance is not a second page of itself
        self.assertEqual(screen.listed_as({"readings": [{"names": ["Kolo"]}]}, idx), (None, 0.0))


class StageTests(TemporaryProject):
    def block(self, cands, answers, budget=10, day="2026-12-14", qc=None):
        self.save("pipeline_state/qc_index.json", qc or {})
        llm, rep = TwoModels(list(answers)), Mock(counters={})
        rep.inc.side_effect = lambda k, n=1: rep.counters.__setitem__(k, rep.counters.get(k, 0) + n)
        queued = [c for c in cands.values() if c["status"] == "queued"]
        with patch.object(screen.S, "wiki_page", side_effect=page), patch("builtins.print"):
            screen.run_block(llm, rep, cands, NameIndex(CATALOG), queued, budget, day=day)
        return llm, rep

    def test_a_reading_made_under_an_older_rule_is_made_again(self):
        cands = {"alkap": dict(cand("alkap"), screen={"version": 1, "verdict": "unclear", "asked_at": "2026-12-14T02:45:00Z"})}
        self.assertEqual((screen.settled(cands["alkap"]), screen.waits(cands["alkap"])), (False, True))
        self.assertTrue(screen.settled(dict(cand("shumka"), screen={"version": 1, "verdict": "dance"})))       # a dance two readers read with words of the text is not read again: later rules ask for less
        llm, rep = self.block(cands, [DANCE, DANCE])                      # asked again the same day: the hours of waiting are for a reading that found no reader
        self.assertEqual((len(llm.asked), cands["alkap"]["screen"]["version"]), (1, screen.VERSION))

    def test_what_two_readers_agree_on_leaves_the_queue_and_a_doubt_stays_for_the_writer(self):
        cands = {s: cand(s) for s in ("bhutan", "kolo", "shumka", "alkap", "cuba")}
        chain = said("dance", CHAIN, "Kolo", "a chain dance")
        llm, rep = self.block(cands, [NOT, NOT, chain, chain, DANCE, DANCE, said("unclear")], budget=4)
        self.assertEqual((cands["bhutan"]["status"], cands["bhutan"]["screened_out"], bool(cands["bhutan"]["screened_at"])), ("screened_out", "not a dance: a country", True))
        self.assertEqual((cands["kolo"]["status"], cands["kolo"]["duplicate_of"], cands["kolo"]["score"]), ("duplicate_of", "kolo-dance", 1.0))
        self.assertEqual((cands["shumka"]["status"], cands["shumka"]["screen"]["verdict"], screen.waits(cands["shumka"])), ("queued", "dance", False))
        self.assertEqual((cands["alkap"]["status"], cands["alkap"]["screen"]["verdict"], screen.waits(cands["alkap"])), ("queued", "unclear", False))       # a doubt: researched as before
        self.assertEqual(("screen" in cands["cuba"], screen.waits(cands["cuba"]), len(llm.asked)), (False, True, 7))                                     # past tonight's budget: it waits, unread
        self.assertEqual(rep.counters, {"screen_not_a_dance": 1, "screen_dance": 2, "screen_listed_already": 1, "screen_unclear": 1})
        notes = " | ".join(c.args[0] for c in rep.note.call_args_list)
        self.assertIn("to read before the writer (is it a dance, is it listed already): 4 of 5 unread", notes)
        self.assertIn("two readers say it is not a dance: Bhutan (a country)", notes)
        self.assertIn("the atlas lists it already: Kolo = kolo-dance", notes)
        self.assertEqual(jload("pipeline_state/screen.json")["totals"]["screen_not_a_dance"], 1)

    def test_two_known_cases_are_read_first_and_a_known_dance_read_wrongly_stops_the_removals(self):
        qc = {"cueca": {"publish_gate": "publish"}, "cuba": {"publish_gate": "reject", "reasons": ["not_a_dance", "judge_score=2"]}}
        known = {"cueca": cand("cueca", status="researched"), "cuba": cand("cuba", status="researched")}
        fine = said("dance", STYLES, "Cueca"), said("not_a_dance", ISLAND, what="a country")
        cands = dict(known, bhutan=cand("bhutan"))
        llm, rep = self.block(cands, [fine[0], fine[0], fine[1], fine[1], NOT, NOT], qc=qc)
        self.assertEqual((cands["bhutan"]["status"], rep.counters.get("control_right")), ("screened_out", 2))
        self.assertEqual([(c["slug"], c["expected"], c["got"]) for c in jload("pipeline_state/screen.json")["controls"]], [("cueca", "dance", "dance"), ("cuba", "not_a_dance", "not_a_dance")])
        # the readers call the published dance "not a dance": tonight nothing is taken out, and the candidate is read again
        wrong = said("not_a_dance", STYLES, what="a music style")
        cands = dict(known, bhutan=cand("bhutan"))
        llm, rep = self.block(cands, [wrong, wrong, fine[1], fine[1], NOT, NOT], qc=qc)
        self.assertEqual((cands["bhutan"]["status"], cands["bhutan"]["screen"]["verdict"], cands["bhutan"]["screen"]["tries"], screen.waits(cands["bhutan"])), ("queued", "held", 1, True))
        self.assertEqual((rep.counters.get("control_wrong"), rep.counters.get("screen_held")), (1, 1))
        self.assertIn("called a published dance (cueca) not a dance", " | ".join(c.args[0] for c in rep.note.call_args_list))
        # read within the last hours: not asked again in the same night; on the third night without a reading that stands, the writer decides
        llm, rep = self.block(cands, [wrong, wrong, fine[1], fine[1], NOT, NOT], qc=qc)
        self.assertEqual(len(llm.asked), 0)
        cands["bhutan"]["screen"].update(asked_at="2026-12-01T00:00:00Z", tries=2)
        llm, rep = self.block(cands, [wrong, wrong, fine[1], fine[1], NOT, NOT], qc=qc)
        self.assertEqual((cands["bhutan"]["status"], cands["bhutan"]["screen"]["verdict"], screen.waits(cands["bhutan"])), ("queued", "researched_unread", False))

    def night(self, env, answers):
        cands = {s: cand(s, found_at=f"2026-12-{i + 1:02d}", description="x") for i, s in enumerate(("bhutan", "shumka", "alkap"))}
        self.save("pipeline_state/candidates.json", cands)
        self.save("pipeline_state/qc_index.json", {})
        llm = TwoModels(list(answers))
        llm.enabled, llm.why, llm.unserved, llm.record = True, {}, 0, Mock()
        tried = []
        one = lambda d, llm_, sb: tried.append(d["slug"]) or {"slug": d["slug"], "researched_at": "2026-12-14T00:00:00Z", "status": "researched"}
        with patch.object(research, "LLM", return_value=llm), patch.object(research, "Supabase"), patch.object(research, "load_catalog", return_value=CATALOG), \
                patch.object(research, "pick_enrichment_targets", return_value=[]) as listed, patch.object(research, "research_one", side_effect=one), \
                patch.object(screen.S, "wiki_page", side_effect=page), patch.object(research.S, "wikidata_entity", return_value=None), \
                patch.dict("os.environ", env), patch("builtins.print"):
            result = research.run(budget_new=3, budget_enrich=5)
        return tried, json.loads(Path("pipeline_state/candidates.json").read_text()), result, listed

    def test_the_writer_is_not_asked_about_what_is_not_a_dance_and_its_place_goes_to_a_listed_dance(self):
        tried, cands, result, listed = self.night({"SCREEN_BUDGET": "2"}, [NOT, NOT, DANCE, DANCE])
        self.assertEqual((tried, cands["bhutan"]["status"], cands["shumka"]["status"], cands["alkap"]["status"]), (["shumka"], "screened_out", "researched", "queued"))
        self.assertEqual((result["counters"].get("waiting_to_be_read"), result["counters"].get("places_given_to_listed_dances")), (1, 2))      # alkap waits for its reading; two places were free
        self.assertEqual(listed.call_args.args[1], 7)                                                                                         # five for the listed dances, and the two
        # without the reading (the default, and every test written before it): the queue goes to the writer as it did
        tried, cands, result, listed = self.night({}, [])
        self.assertEqual((tried, listed.call_args.args[1], result["counters"].get("places_given_to_listed_dances")), (["bhutan", "shumka", "alkap"], 5, None))


if __name__ == "__main__":
    unittest.main()
