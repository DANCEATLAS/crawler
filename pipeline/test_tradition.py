"""Offline checks for the reading that gives an older profile the word living, revived or historical (30 November 2026):
two different models, each quoting the profile; the word is written only when both say the same."""
import unittest
from unittest.mock import Mock, patch

from . import readiness, tradition
from .common import jload
from .test_foundation import TemporaryProject
from .test_steps import TwoModels

NOW = "Today the courante is danced by historical-dance societies who reconstructed it from the manuals."
PAST = "The dance left the ballroom before 1750 and was no longer taught."
LONG = ("The courante was the dance Louis XIV loved best, and he practised it for hours every day. " * 12).strip()


def record(slug="courante", word=None, occasions=NOW + " " + PAST):
    profile = {"name": slug.title(), "country": "France", "era": "17th century", "sections": {"occasions_and_meaning": occasions}, "profile_long": LONG}
    if word:
        profile["tradition_status"] = word
    return {"slug": slug, "status": "researched", "schema": 4, "profile": profile}


said = lambda status, quote="": {"status": status, "quote": quote, "why": "the profile says so"}


class ReadingTests(unittest.TestCase):
    def test_the_word_is_given_only_when_two_readers_say_the_same_each_with_a_sentence_of_the_profile(self):
        read = lambda *answers: (lambda llm: (tradition.read(record(), llm), llm))(TwoModels(list(answers)))
        entry, llm = read(said("revived", NOW), said("revived", NOW))
        self.assertEqual((entry["verdict"], [r["model"] for r in entry["readings"]], [q["avoid"] for q in llm.asked]), ("revived", ["lite-b", "lite-a"], [{"flash-the-writers", "lite-a"}, {"flash-the-writers", "lite-b"}]))
        self.assertEqual(read(said("revived", NOW), said("historical", PAST))[0]["verdict"], "unknown")               # they read it differently
        self.assertEqual(read(said("revived", NOW), said("revived", "It is danced everywhere today, by everybody."))[0]["verdict"], "unknown")      # a sentence that is not in the profile
        entry, llm = read(said("unknown"), said("revived", NOW))
        self.assertEqual((entry["verdict"], len(llm.asked)), ("unknown", 1))                                              # the first found no sentence: a second cannot make two
        self.assertEqual(read(said("living", "People dance it all the time, as everyone knows well."))[0]["verdict"], "unknown")
        self.assertEqual((tradition.read(record(), TwoModels([said("revived", NOW)], models=("lite-a",)))["verdict"], read(said("revived", NOW), None)[0]["verdict"], read(None)[0]["verdict"],
                          read({"status": "extinct"})[0]["verdict"]), ("one_reading", "one_reading", "failed", "failed"))
        self.assertEqual((tradition.lacks(record()), tradition.lacks(record(word="unknown")), tradition.lacks(record(word="living")), tradition.lacks({"status": "no_sources"})), (True, True, False, False))


class StageTests(TemporaryProject):
    def test_the_word_is_written_into_the_profile_and_counts_on_the_line(self):
        recs = {"courante": record(), "far": record("far"), "has": record("has", word="living"), "review": record("review"), "asked": record("asked")}
        for slug, rec in recs.items():
            self.save(f"research_results/{slug}.json", rec)
        self.save("pipeline_state/research_index.json", {s: {"status": "researched", "tradition_status": r["profile"].get("tradition_status")} for s, r in recs.items()})
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": "review" if s == "review" else "publish"} for s in recs})
        self.save("pipeline_state/active_ready.json", {"profiles": {"courante": {"state": "building", "missing": ["status"]}, "far": {"state": "building", "missing": ["status", "picture"]}}})
        self.save("pipeline_state/tradition_readings.json", {"asked": {"version": 1, "fingerprint": tradition.fingerprint(recs["asked"]), "verdict": "unknown", "asked_at": "2026-11-29T20:00:00Z"}})
        self.assertEqual([slug for slug, path, rec in tradition.targets(10)], ["courante", "far"])                    # published, without the word, not asked before; nearest the line first
        llm, rep = TwoModels([said("revived", NOW), said("revived", NOW), said("living", NOW), said("historical", PAST)]), Mock()
        with patch("builtins.print"):
            tradition.run_block(llm, rep, 10)
        got = jload("research_results/courante.json")
        self.assertEqual((got["profile"]["tradition_status"], got["tradition_status_read"]["by"], got["tradition_status_read"]["quote"], got["tradition_status_read"]["human_verified"], got["schema"]),
                         ("revived", ["lite-b", "lite-a"], NOW, False, 4))
        self.assertEqual((jload("pipeline_state/research_index.json")["courante"]["tradition_status"], "tradition_status" in jload("research_results/far.json")["profile"],
                          jload("pipeline_state/tradition_readings.json")["far"]["verdict"]), ("revived", False, "unknown"))
        self.assertEqual(sorted(c.args[0] for c in rep.inc.call_args_list), ["tradition_read", "tradition_unknown"])
        self.assertIn("courante: revived", rep.note.call_args_list[-1].args[0])
        published = ({}, got, {"publish_gate": "publish"})
        self.assertEqual(("status" in readiness.evaluate({}, recs["courante"], {"publish_gate": "publish"})["missing"], "status" in readiness.evaluate(*published)["missing"]), (True, False))
        self.assertEqual(tradition.targets(10), [])                                                               # nobody is asked twice about the same text


if __name__ == "__main__":
    unittest.main()
