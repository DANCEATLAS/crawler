"""Offline checks for the restriction reading (30 November 2026): a profile the keyword check marked, whose writer did
not call the dance sacred, is read by two different models that must quote the profile. Either reader's quoted
restriction withholds teaching; only two quoted "open" readings lift the keyword mark; everything else stays as it was."""
import time
import unittest
from unittest.mock import patch

from . import episodes, qc, readiness, restriction
from .catalog import NameIndex
from .common import PIPELINE_VERSION, jload
from .test_foundation import TemporaryProject
from .test_steps import TwoModels

OPEN_LINE = "Today the Monkey is danced at parties and taught in jazz dance classes across the country."
CLOSED_LINE = "The dance is a restricted court tradition reserved for specific royal ceremonies; outsiders should refrain from performing it."
LONG = ("The dance took shape in the ballrooms of the city in the 1960s and spread through television. " * 20).strip()


def record(slug="monkey", cue=True, sacred=False, note="", occasions=OPEN_LINE, long=LONG):
    return {"slug": slug, "status": "researched", "researched_at": "2026-11-20T00:00:00Z", "sacred_cue_flag": cue, "sacred_cues": ["offering", "monk"] if cue else [],
            "profile": {"name": slug.title(), "country": "United States", "era": "1960s", "is_sacred": sacred, "sacred_note": note, "tradition_status": "living",
                        "sections": {"occasions_and_meaning": occasions, "how_it_is_danced": "Dancers bend the knees and swing the arms like a climbing monkey."}, "profile_long": long}}


said = lambda verdict, *quotes: {"verdict": verdict, "quotes": list(quotes), "why": "the profile says so"}


class ReadingTests(unittest.TestCase):
    def test_a_reader_is_given_the_profiles_own_words_and_a_quote_must_stand_in_them(self):
        text = restriction.text_of(record(note="not applicable"))
        self.assertEqual(text.split("\n")[:3], ["DANCE: Monkey", "WHERE AND WHEN: United States; 1960s", "THE TRADITION TODAY: living"])
        self.assertIn("OCCASIONS AND MEANING:\n" + OPEN_LINE, text)
        closed = restriction.text_of(record("inai", note=CLOSED_LINE))
        self.assertEqual(restriction.in_text([CLOSED_LINE, "the dance is a restricted COURT tradition   reserved for specific royal ceremonies", "“outsiders should refrain from performing it.”",
                                              "Only initiated priests may perform this dance at the shrine.", "royal ceremonies", 7], closed),
                         [CLOSED_LINE, "the dance is a restricted COURT tradition   reserved for specific royal ceremonies", "“outsiders should refrain from performing it.”"])
        self.assertNotEqual(restriction.fingerprint(record()), restriction.fingerprint(record(occasions="It is danced at weddings.")))

    def test_a_quoted_restriction_from_either_reader_withholds_and_only_two_quoted_open_readings_open(self):
        read = lambda *answers, **kw: (lambda llm: (restriction.read(record(note=CLOSED_LINE), llm, **kw), llm))(TwoModels(list(answers)))
        entry, llm = read(said("restricted", CLOSED_LINE))
        self.assertEqual((entry["verdict"], len(llm.asked), entry["readings"][0]["model"], entry["fingerprint"]), ("restricted", 1, "lite-a", restriction.fingerprint(record(note=CLOSED_LINE))))
        self.assertEqual(read(said("open", OPEN_LINE), said("open", OPEN_LINE))[0]["verdict"], "open")
        entry, llm = read(said("open", OPEN_LINE), said("restricted", CLOSED_LINE))
        self.assertEqual((entry["verdict"], [q["avoid"] for q in llm.asked]), ("restricted", [{"flash-the-writers"}, {"flash-the-writers", "lite-a"}]))     # the second reader caught what the first missed
        self.assertEqual(read(said("unclear"), said("open", OPEN_LINE))[0]["verdict"], "unclear")
        self.assertEqual(read(said("open", OPEN_LINE), said("unclear"))[0]["verdict"], "unclear")
        # a verdict whose quote is not in the profile is no verdict
        entry, llm = read(said("restricted", "Only initiated priests may perform this dance at the shrine."), said("open", OPEN_LINE))
        self.assertEqual((entry["verdict"], entry["readings"][0]["quotes"], entry["readings"][0]["quotes_not_in_the_profile"], len(llm.asked)), ("unclear", [], 1, 2))
        self.assertEqual(read(said("open", "Everybody dances it everywhere, all the time, with joy."), said("open", OPEN_LINE))[0]["verdict"], "unclear")
        # no second reader today, or no answer
        self.assertEqual(restriction.read(record(), TwoModels([said("open", OPEN_LINE)], models=("lite-a",)))["verdict"], "one_reading")
        self.assertEqual(read(said("open", OPEN_LINE), None)[0]["verdict"], "one_reading")
        self.assertEqual((read(None)[0]["verdict"], read({"verdict": "perhaps"})[0]["verdict"]), ("failed", "failed"))
        self.assertEqual(read(said("open", OPEN_LINE), said("open", OPEN_LINE), turn=1)[1].asked[0]["avoid"], {"flash-the-writers", "lite-a"})     # the cheap models take turns

    def test_what_the_readings_mean_for_one_profile(self):
        rec = record()
        entry = lambda verdict, of=rec, **more: dict({"version": 1, "verdict": verdict, "fingerprint": restriction.fingerprint(of)}, **more)
        self.assertEqual([restriction.standing(r, e) for r, e in ((record(cue=False), None), (rec, None), (rec, entry("unclear")), (rec, entry("open")), (rec, entry("restricted")),
                                                                 (record(sacred=True), entry("open", record(sacred=True))), (record(cue=False), entry("restricted", record(cue=False))))],
                         ["open", "unread", "unread", "open", "withheld", "withheld", "withheld"])
        rewritten = record(occasions="It is danced at weddings and school fairs.")
        self.assertEqual((restriction.standing(rewritten, entry("open")), restriction.standing(rewritten, entry("restricted"))), ("unread", "withheld"))   # open holds for the text that was read; restricted stands until read again
        self.assertEqual((restriction.standing(rec, entry("restricted", person={"verdict": "open", "by": "an editor"})), restriction.standing(rec, entry("open", person={"verdict": "restricted"}))),
                         ("open", "withheld"))                                              # a person's verdict outranks the readers'


class WhereItReachesTests(TemporaryProject):
    def gate(self, rec, entry):
        gates, _, sacred = qc.deterministic_gates(rec, NameIndex([]), {rec["slug"]: {}}, entry)
        return sacred, next(g["ok"] for g in gates if g["gate"] == "sacred_handled")

    def test_the_judges_gate_the_starting_line_and_the_lesson_pack_follow_the_reading(self):
        rec = record()
        entry = lambda verdict, of=rec: {"version": 1, "verdict": verdict, "fingerprint": restriction.fingerprint(of), "asked_at": "2026-11-30T05:00:00Z"}
        # (marked as sacred for the pipeline, the "sacred dance has a sacred note" gate passes)
        self.assertEqual([self.gate(rec, e) for e in (None, entry("unclear"), entry("open"), entry("restricted"))], [(True, False), (True, False), (False, True), (True, True)])
        self.assertEqual((self.gate(record(cue=False), None), self.gate(record(sacred=True, note="Only for initiates."), entry("open", record(sacred=True, note="Only for initiates.")))), ((False, True), (True, True)))
        published = {"publish_gate": "publish"}
        line = lambda q: readiness.evaluate({"origin": "pipeline", "_is_sacred": True}, rec, q)
        self.assertEqual((line(published)["state"], line(published).get("ritual_context"), line(dict(published, restriction="open"))["state"], line(dict(published, restriction="restricted"))["state"]),
                         ("building", True, "building", "teaching_withheld"))
        self.assertEqual((episodes.build_pack(rec, {"restriction": "restricted"}, {}, {})["status"], episodes.build_pack(rec, {"restriction": "open"}, {}, {})["status"] == "withheld-chapters"), ("withheld-chapters", False))

    def test_profiles_marked_by_keywords_alone_are_read_published_and_nearest_first_and_once(self):
        days_ago = lambda n: time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(time.time() - n * 86400))
        recs = {"ready": record("ready"), "near": record("near"), "far": record("far"), "review": record("review"), "rejected": record("rejected"), "plain": record("plain", cue=False),
                "writer": record("writer", sacred=True), "done": record("done"), "rewritten": record("rewritten"), "waits": record("waits"), "again": record("again"), "person": record("person")}
        for slug, rec in recs.items():
            self.save(f"research_results/{slug}.json", rec)
        self.save("pipeline_state/research_index.json", dict({s: {"status": "researched"} for s in recs}, queued={"status": "queued"}))
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": "review" if s == "review" else "reject" if s == "rejected" else "publish"} for s in recs})
        self.save("pipeline_state/active_ready.json", {"profiles": {"ready": {"state": "active_ready", "missing": []}, "near": {"state": "building", "missing": ["picture"]}, "far": {"state": "building", "missing": ["picture", "mistakes", "posture"]}}})
        mark = lambda slug, verdict, days=0, **more: dict({"version": 1, "verdict": verdict, "fingerprint": restriction.fingerprint(recs[slug]), "asked_at": days_ago(days)}, **more)
        self.save("pipeline_state/restriction_readings.json", {"done": mark("done", "open"), "rewritten": dict(mark("rewritten", "open"), fingerprint="of-an-older-text"), "waits": mark("waits", "one_reading", 1),
                                                                "again": mark("again", "failed", 4), "person": mark("person", "unclear", person={"verdict": "open", "by": "an editor"})})
        self.assertEqual([slug for slug, rec in restriction.targets(20)], ["ready", "near", "far", "again", "rewritten", "review"])
        self.assertEqual(([slug for slug, rec in restriction.targets(2)], [slug for slug, rec in restriction.targets(20, only={"far", "plain"})]), (["ready", "near"], ["far"]))

    def test_the_stage_reads_then_decides_again_only_what_was_read_and_asks_no_judge_for_it(self):
        judged = {"accuracy": 9, "respect": 9, "specificity": 9, "teaching_value": 8, "insight_ok": True, "verdict": "publish", "factual_doubt": []}
        for slug in ("monkey", "inai", "untouched"):
            rec = record(slug, note=CLOSED_LINE if slug == "inai" else "")
            self.save(f"research_results/{slug}.json", rec)
            self.save(f"qc_results/{slug}.json", {"slug": slug, "judge": judged, "judge_version": qc.JUDGE_VERSION, "researched_at": rec["researched_at"], "is_sacred": True, "publish_gate": "review"})
        self.save("pipeline_state/research_index.json", {s: {"status": "researched", "researched_at": "2026-11-20T00:00:00Z"} for s in ("monkey", "inai", "untouched")})
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": "review", "researched_at": "2026-11-20T00:00:00Z", "version": PIPELINE_VERSION, "qc_score": 8.8} for s in ("monkey", "inai", "untouched")})
        llm = TwoModels([said("restricted", CLOSED_LINE), said("open", OPEN_LINE), said("open", OPEN_LINE)])        # inai is read first (by name), then monkey, twice
        llm.enabled, llm.record = True, lambda rep: None
        with patch.object(qc, "LLM", return_value=llm), patch.object(qc, "judge", side_effect=AssertionError("the judge is not asked again for the same research")), patch("builtins.print"):
            qc.run(only={"monkey", "inai"}, readings=10)
        index, readings = jload("pipeline_state/qc_index.json"), jload("pipeline_state/restriction_readings.json")
        self.assertEqual((readings["monkey"]["verdict"], readings["inai"]["verdict"], sorted(readings)), ("open", "restricted", ["inai", "monkey"]))
        self.assertEqual({s: (jload(f"qc_results/{s}.json")["is_sacred"], jload(f"qc_results/{s}.json").get("restriction"), index[s].get("restriction")) for s in ("monkey", "inai", "untouched")},
                         {"monkey": (False, "open", "open"), "inai": (True, "restricted", "restricted"), "untouched": (True, None, None)})
        self.assertEqual(index["monkey"]["restriction_read"], readings["monkey"]["asked_at"])
        with patch.object(qc, "LLM", return_value=llm), patch.object(qc, "qc_one", side_effect=AssertionError("nothing new was read: nothing is decided again")), patch("builtins.print"):
            qc.run(readings=0)


if __name__ == "__main__":
    unittest.main()
