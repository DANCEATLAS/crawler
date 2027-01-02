"""pipeline/health.py: the repository's size, read every night (1 January 2027; the gap G28).

The ledger said in November that one gigabyte was ten months away; on 1 January the last 300 commits alone packed to 850 MiB and nothing had
measured it since. These tests hold the measure to what it says: the size as the host counts it is kept by day, the pace is the growth of the
last thirty days, the months left are to the five gigabytes the host asks to stay under, and a night on which the size could not be read keeps
what was kept and stops nothing.
"""
import os
import unittest
from unittest.mock import patch

from . import health as H
from .test_foundation import TemporaryProject

GB = 1024 * 1024


class TheRepositorysSize(TemporaryProject):
    def test_the_pace_is_the_last_thirty_days_and_the_months_are_to_what_the_host_asks(self):
        kept = {"by_day": [{"on": "2026-11-15", "kb": 1 * GB}, {"on": "2026-12-02", "kb": int(1.2 * GB)}, {"on": "2026-12-20", "kb": int(1.4 * GB)}]}
        doc, said = H.repository(int(1.5 * GB), "2027-01-01", kept)
        self.assertEqual((said["megabytes"], said["megabytes_grown_in_30_days"], said["months_to_the_size_its_host_asks_to_stay_under"], said["read_tonight"]), (1536, 307, 11, True))   # from 2 December: 30 days
        self.assertEqual([r["on"] for r in doc["by_day"]], ["2026-11-15", "2026-12-02", "2026-12-20", "2027-01-01"])
        again, _ = H.repository(int(1.6 * GB), "2027-01-01", doc)                                    # a second reading of one day stands over the first
        self.assertEqual(([r["on"] for r in again["by_day"]].count("2027-01-01"), again["by_day"][-1]["kb"]), (1, int(1.6 * GB)))
        first, said = H.repository(GB, "2027-01-01", {})                                             # the first night: a size, and no pace yet
        self.assertEqual((said["megabytes"], said["megabytes_grown_in_30_days"], said["months_to_the_size_its_host_asks_to_stay_under"]), (1024, None, None))
        young, said = H.repository(GB + 10 * 1024, "2027-01-03", first)                              # two days later the pace is taken from what there is
        self.assertEqual((said["megabytes_grown_in_30_days"], said["months_to_the_size_its_host_asks_to_stay_under"]), (150, 27))
        _, shrunk = H.repository(GB - 1, "2027-01-04", young)                                        # a repository that did not grow has no months to count
        self.assertIsNone(shrunk["months_to_the_size_its_host_asks_to_stay_under"])
        self.assertEqual(len(H.repository(GB, "2030-01-01", {"by_day": [{"on": "2028-%02d-%02d" % (1 + i // 28, 1 + i % 28), "kb": GB} for i in range(330)] * 2})[0]["by_day"]), H.SIZES_KEPT)

    def test_a_night_that_could_not_read_the_size_keeps_what_was_kept_and_says_so(self):
        _, said = H.repository(None, "2027-01-02", {"by_day": [{"on": "2027-01-01", "kb": 2 * GB}]})
        self.assertEqual((said["megabytes"], said["read_tonight"]), (2048, False))
        self.assertEqual(H.repository(None, "2027-01-02", {})[1]["megabytes"], None)
        with patch.dict(os.environ, {"REPO_SIZE_KB": ""}), patch.object(H, "tune", return_value={"reason": "r", "alerts": [], "scale": 1.0}), \
                patch.object(H, "lessons", return_value={"qc_records_considered": 0, "gate_failures": [], "episode_gaps_top": []}):
            rec = H.run()
        self.assertEqual((rec["counters"]["repository_size_read_tonight"], rec["notes"][0], rec["errors"]), (0, "the repository: its size was not read tonight", []))
        self.assertFalse(os.path.exists(os.path.join("pipeline_state", H.SIZE_FILE)))

    def test_the_night_says_the_size_and_warns_while_there_is_time(self):
        self.save(os.path.join("pipeline_state", H.SIZE_FILE), {"by_day": [{"on": "2026-12-02", "kb": 3 * GB}]})
        with patch.dict(os.environ, {"REPO_SIZE_KB": str(int(4.5 * GB))}), patch.object(H, "today_iso", return_value="2027-01-01"), \
                patch.object(H, "tune", return_value={"reason": "r", "alerts": [], "scale": 1.0}), patch.object(H, "lessons", return_value={"qc_records_considered": 0, "gate_failures": [], "episode_gaps_top": []}):
            rec = H.run()
        c = rec["counters"]
        self.assertEqual((c["repository_megabytes"], c["repository_megabytes_grown_in_30_days"], c["repository_months_to_the_size_its_host_asks_to_stay_under"], c["repository_size_read_tonight"]), (4608, 1536, 0, 1))
        self.assertEqual(rec["notes"][0], "the repository: 4608 MB as its host counts it; it grew 1536 MB in thirty days; at this pace it reaches the five gigabytes its host asks to stay under in 0 months")
        self.assertTrue(rec["notes"][1].startswith("ALERT the repository reaches the size its host asks to stay under in 0 months"))
        workflow = open(os.path.join(os.path.dirname(H.__file__), "..", ".github", "workflows", "atlas_daily.yml"), encoding="utf-8").read()
        self.assertIn('echo "REPO_SIZE_KB=$(gh api "repos/${{ github.repository }}" --jq .size 2>/dev/null || true)" >> "$GITHUB_ENV"', workflow)
        self.assertLess(workflow.index("REPO_SIZE_KB="), workflow.index("- name: Run pipeline"))     # read before the night's stages, so that `health` holds it
        self.assertEqual(H.THE_HOST_ASKS_TO_STAY_UNDER_KB, 5 * GB)


if __name__ == "__main__":
    unittest.main()
