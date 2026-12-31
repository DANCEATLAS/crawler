"""The music stage: a named recording is looked up, never invented, and only what was found gets a place to hear it."""
import unittest
from unittest.mock import patch

from . import music


class Rep:
    def __init__(self):
        self.c, self.notes = {}, []

    def inc(self, k, n=1):
        self.c[k] = self.c.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)


def record(recs, claims=()):
    return {"profile": {"music_profile": {"reference_recordings": recs}}, "claims": [{"text": c, "quote": c} for c in claims]}


def catalogue(calls, fail=False):
    def ask(path, params):
        calls.append((path, dict(params)))
        if fail:
            raise RuntimeError("HTTP 503")
        q = params.get("query", "")
        if path == "recording":
            if "Bachata Rosa" in q:
                return {"recordings": [{"id": "rec-1", "score": 100, "title": "Bachata rosa", "first-release-date": "1990-12-11",
                                        "artist-credit": [{"name": "Juan Luis Guerra y 4.40", "artist": {"id": "art-1", "name": "Juan Luis Guerra y 4.40"}}]}]}
            if "Καλαματιανός" in q:
                return {"recordings": [{"id": "rec-2", "score": 96, "title": "Καλαματιανός", "artist-credit": [{"name": "Δόμνα Σαμίου", "artist": {"id": "art-2"}}]}]}
            if "Wrong Song" in q:
                return {"recordings": [{"id": "rec-9", "score": 100, "title": "Another title altogether", "artist-credit": [{"name": "Somebody", "artist": {"id": "art-9"}}]}]}
            return {"recordings": []}
        if path == "artist":
            return {"artists": [{"id": "art-5", "score": 100, "name": "The Lockers"}]} if "Lockers" in q else {"artists": []}
        if path == "artist/art-1":
            return {"name": "Juan Luis Guerra y 4.40", "relations": [
                {"type": "official homepage", "url": {"resource": "https://example.org/jlg"}},
                {"type": "free streaming", "url": {"resource": "https://open.spotify.com/artist/abc"}},
                {"type": "streaming", "url": {"resource": "https://music.apple.com/artist/1"}},
                {"type": "social network", "url": {"resource": "https://example.com/social"}},
                {"type": "youtube", "url": {"resource": "http://www.youtube.com/not-https"}},
                {"type": "free streaming", "ended": True, "url": {"resource": "https://www.deezer.com/artist/gone"}}]}
        return {"relations": []}
    return ask


class MusicStage(unittest.TestCase):
    def test_a_recording_found_keeps_its_identity_and_gets_places_to_hear_it(self):
        calls, rep = [], Rep()
        recs = {"bachata": record([{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}], ["The album Bachata Rosa of 1990 carried it abroad."])}
        out = music.check(recs, {}, {"bachata": {"state": "active_ready"}}, catalogue(calls), 20, "2026-12-02", rep)
        row = out["bachata"]["recordings"][0]
        self.assertEqual(row["status"], "found")
        self.assertTrue(row["named_in_sources"])
        self.assertEqual(row["catalogue"]["id"], "rec-1")
        self.assertEqual(row["catalogue"]["first_release"], "1990-12-11")
        self.assertTrue(row["listen"]["search"]["spotify"].startswith("https://open.spotify.com/search/Juan%20Luis%20Guerra"))
        self.assertEqual(row["listen"]["performer"], {"official": "https://example.org/jlg", "spotify": "https://open.spotify.com/artist/abc", "apple_music": "https://music.apple.com/artist/1"})
        self.assertTrue(out["bachata"]["offer"])
        self.assertEqual(rep.c["found"], 1)
        self.assertEqual(rep.c["dances_with_a_recording_to_hear_so_far"], 1)

    def test_a_title_in_another_script_is_matched_by_its_own_letters(self):
        out = music.check({"kalamatianos": record([{"title": "Καλαματιανός", "artist": "Δόμνα Σαμίου"}])}, {}, {}, catalogue([]), 20, "2026-12-02", Rep())
        self.assertEqual(out["kalamatianos"]["recordings"][0]["status"], "found")
        self.assertFalse(out["kalamatianos"]["recordings"][0]["named_in_sources"])

    def test_what_the_catalogue_does_not_hold_gets_no_place_to_hear_and_is_not_called_non_existent(self):
        rep = Rep()
        recs = {"x": record([{"title": "A song nobody catalogued", "artist": "Nobody at all"}, {"title": "Wrong Song", "artist": "Somebody"}, {"title": "The Campbellock", "artist": "The Lockers"}])}
        out = music.check(recs, {}, {}, catalogue([]), 20, "2026-12-02", rep)
        st = [r["status"] for r in out["x"]["recordings"]]
        self.assertEqual(st, ["not_found", "not_found", "performer_only"])
        self.assertTrue(all("listen" not in r for r in out["x"]["recordings"]))
        self.assertIn("not that it does not exist", out["_about"]["what"])

    def test_a_dance_whose_teaching_is_withheld_is_checked_and_nothing_of_it_is_offered(self):
        rep = Rep()
        out = music.check({"rite": record([{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}])}, {}, {"rite": {"state": "story_ready_teaching_withheld"}}, catalogue([]), 20, "2026-12-02", rep)
        self.assertFalse(out["rite"]["offer"])
        self.assertEqual(rep.c["withheld_dances_not_offered"], 1)
        self.assertEqual(rep.c.get("dances_with_a_recording_to_hear_so_far"), 0)

    def test_a_catalogue_that_does_not_answer_marks_nothing(self):
        rep, calls = Rep(), []
        recs = {s: record([{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}]) for s in ("a", "b", "c", "d", "e")}
        out = music.check(recs, {}, {}, catalogue(calls, fail=True), 50, "2026-12-02", rep)
        self.assertEqual([k for k in out if not k.startswith("_")], [])
        self.assertEqual(len(calls), 3)                             # three silences in a row, then it stops asking
        self.assertEqual(rep.c["catalogue_did_not_answer"], 3)
        self.assertEqual(rep.c["waiting_for_another_night"], 2)

    def test_the_budget_is_kept_and_a_second_night_asks_only_what_is_left(self):
        recs = {"a": record([{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}, {"title": "A song nobody catalogued", "artist": "Nobody at all"}])}
        calls, rep = [], Rep()
        out = music.check(recs, {}, {}, catalogue(calls), 2, "2026-12-02", rep)      # one search and the performer's pages: the budget is spent
        self.assertEqual(len(out["a"]["recordings"]), 1)
        self.assertEqual(rep.c["waiting_for_another_night"], 1)
        calls2 = []
        out = music.check(recs, out, {}, catalogue(calls2), 20, "2026-12-03", Rep())
        self.assertEqual([p for p, _ in calls2], ["recording", "artist"])           # the found one is not asked again
        self.assertEqual([r["status"] for r in out["a"]["recordings"]], ["found", "not_found"])
        calls3 = []
        music.check(recs, out, {}, catalogue(calls3), 20, "2026-12-20", Rep())
        self.assertEqual(calls3, [])                                                 # a "not found" waits a month
        calls4 = []
        music.check(recs, out, {}, catalogue(calls4), 20, "2027-01-05", Rep())
        self.assertEqual([p for p, _ in calls4], ["recording", "artist"])

    def test_a_busy_catalogue_is_asked_again_after_a_wait_and_the_stage_has_a_clock(self):
        # 31 December 2026: for a week the catalogue said "busy" to the night's shared address, the stage took three of those in a row for an absence, and it
        # asked 0 to 21 recordings a night while 269 dances waited.
        from .common import HttpError
        busy = lambda: HttpError(503, "The MusicBrainz web server is currently busy.", "https://musicbrainz.org/ws/2/recording?query=x")
        waits, answers = [], [busy(), busy(), {"recordings": []}]

        def get():
            a = answers.pop(0)
            if isinstance(a, Exception):
                raise a
            return a
        self.assertEqual((music.patient(get, sleep=waits.append), waits), ({"recordings": []}, list(music.BUSY_WAITS[:2])))
        waits, answers = [], [busy() for _ in range(9)]
        self.assertRaises(HttpError, music.patient, get, waits.append)                              # a busy that outlasts the waits is the caller's: it counts as not answered
        self.assertEqual((waits, len(answers)), (list(music.BUSY_WAITS), 9 - len(music.BUSY_WAITS) - 1))
        waits, answers = [], [HttpError(400, "bad query", "https://musicbrainz.org/ws/2/recording?query=x")]
        self.assertRaises(HttpError, music.patient, get, waits.append)                              # any other refusal is not waited on
        self.assertEqual(waits, [])
        calls, rep = [], Rep()
        records = {"bachata": record([{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}]), "sirtaki": record([{"title": "Zorba's Dance", "artist": "Mikis Theodorakis"}])}
        with patch.object(music.time, "time", return_value=1000.0):
            out = music.check(records, {}, {}, catalogue(calls), 120, "2026-12-31", rep, until=999.0)   # the stage's clock is over: nothing is asked, and what waits is counted
        self.assertEqual((calls, rep.c.get("waiting_for_another_night"), rep.c.get("asked")), ([], 2, None))
        self.assertNotIn("bachata", out)

    def test_a_query_cannot_be_broken_by_a_title(self):
        self.assertEqual(music.quoted('What "is" this? (live) [a/b]'), '"What \\"is\\" this\\? \\(live\\) \\[a\\/b\\]"')
        self.assertEqual(music.recordings_of(record([{"title": "A", "artist": "x"}, {"title": "Song", "artist": ""}, "junk", {"title": "Song", "artist": "X"}, {"title": "song", "artist": "x"}])), [{"title": "Song", "artist": "X"}])


if __name__ == "__main__":
    unittest.main()
