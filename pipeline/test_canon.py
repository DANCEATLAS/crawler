"""The music of a style from two open catalogues, and the beat of a recording: by rule, with stand-ins for the services."""
import unittest

from . import canon, music, tempo


def row(qid, title, who, year, links):
    return {"s": {"value": "http://www.wikidata.org/entity/" + qid}, "sLabel": {"value": title}, "who": {"value": who}, "date": {"value": year + "-01-01T00:00:00Z" if year else ""}, "links": {"value": str(links)}}


class Rep:
    def __init__(self):
        self.counters, self.notes = {}, []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)


class Refusal(Exception):
    def __init__(self, code):
        super().__init__("refused")
        self.code = code


class Canon(unittest.TestCase):
    def test_songs_by_how_much_is_written_about_them_and_a_song_two_catalogues_file_under_the_style(self):
        asked = []

        def ask_wd(q):
            asked.append(q)
            if "wd:Q482994" in q:
                return {"results": {"bindings": [row("Q9", "Bachata Rosa (album)", "Juan Luis Guerra", "1990", 12)]}}
            return {"results": {"bindings": [row("Q1", "La Fama", "Rosalía|The Weeknd", "2021", 8), row("Q2", "Obsesión", "Aventura", "2001", 8), row("Q3", "Q3", "", "", 7),
                                             row("Q4", "Bachata Rosa", "Juan Luis Guerra 4.40", "1990", 5), row("Q5", "la fama", "Rosalía", "2021", 1)]}}

        def ask_mb(path, params):
            asked.append(params["query"])
            return {"artists": [{"name": "Aventura", "id": "a1", "tags": [{"name": "bachata", "count": 2}, {"name": "latin", "count": 2}]}, {"name": "Juan Luis Guerra", "id": "a2", "tags": [{"name": "Bachata", "count": 3}]},
                                {"name": "Somebody", "id": "a3", "tags": [{"name": "bachata urbana", "count": 4}]}]}

        store, rep = {}, Rep()
        canon.gather(store, [("bachata", "Bachata", True)], ask_wd, ask_mb, "2026-12-07", rep)
        got = store["bachata"]
        self.assertEqual([(s["title"], s["year"], s["articles"], s["two_sources"]) for s in got["songs"]], [("La Fama", "2021", 8, False), ("Obsesión", "2001", 8, True), ("Bachata Rosa", "1990", 5, True)])
        self.assertEqual(got["songs"][0]["performers"], ["Rosalía", "The Weeknd"])
        self.assertEqual([(a["name"], a["tagged"]) for a in got["performers"]], [("Juan Luis Guerra", 3), ("Aventura", 2)])      # "bachata urbana" is another tag
        self.assertEqual(got["albums"][0]["title"], "Bachata Rosa (album)")
        self.assertIn('"bachata"@en "Bachata"@en "bachata music"@en', asked[0])
        self.assertEqual(asked[2], 'tag:"bachata"')
        self.assertEqual((rep.counters["dances_with_a_song"], rep.counters["dances_with_five_songs"], rep.counters["songs_held_by_two_sources"]), (1, 0, 2))

    def test_a_dance_whose_music_has_another_name_is_counted_and_silence_marks_nothing(self):
        store, rep = {}, Rep()
        canon.gather(store, [("lindy-hop", "Lindy Hop", True)], lambda q: {"results": {"bindings": []}}, lambda p, q: {"artists": []}, "2026-12-07", rep)
        self.assertEqual((store["lindy-hop"]["songs"], rep.counters["dances_whose_music_has_another_name_or_none"]), ([], 1))

        def silent(*a):
            raise OSError("no answer")

        store, rep = {}, Rep()
        canon.gather(store, [(s, s, True) for s in "abcd"], silent, silent, "2026-12-07", rep)
        self.assertEqual((store, rep.counters["a_catalogue_did_not_answer"]), ({}, 3))

    def test_the_music_stage_looks_up_the_styles_own_songs_after_the_ones_its_research_names(self):
        rec = {"profile": {"music_profile": {"reference_recordings": [{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}]}},
               "_canon": [{"title": "Obsesión", "artist": "Aventura"}, {"title": "bachata rosa", "artist": "Juan Luis Guerra"}, {"title": "No performer", "artist": ""}]}
        self.assertEqual(music.recordings_of(rec), [{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}, {"title": "Obsesión", "artist": "Aventura"}])


class Tempo(unittest.TestCase):
    ANSWER = {"rhythm": {"bpm": 116.576, "beats_position": [0.6153, 1.1726, 1.7182]}, "tonal": {"key_key": "G", "key_scale": "major"}, "metadata": {"audio_properties": {"length": 258.7}}}

    def test_the_tempo_and_every_beat_are_kept_and_a_recording_is_asked_about_once(self):
        asked, saved = [], {}

        def ask(mbid):
            asked.append(mbid)
            if mbid == "none":
                raise Refusal(404)
            return self.ANSWER

        store, rep = {}, Rep()
        tempo.take(store, [("rec-1", [100, 160], True), ("none", None, False), ("rec-1", [100, 160], True)], ask, saved.__setitem__, "2026-12-07", rep)
        self.assertEqual(asked, ["rec-1", "none"])
        self.assertEqual(store["rec-1"], {"bpm": 116.6, "beats": 3, "first_beat": 0.62, "key": "G major", "seconds": 258, "asked_on": "2026-12-07", "measured": True})
        self.assertEqual(saved["rec-1"]["beats"], [0.62, 1.17, 1.72])
        self.assertEqual(store["none"], {"asked_on": "2026-12-07", "measured": False})
        self.assertEqual((rep.counters["taken"], rep.counters["not_measured_by_anyone"], rep.counters["fits_the_dance_as_measured"], rep.counters["with_a_tempo_so_far"]), (1, 1, 1, 1))
        tempo.take(store, [("rec-1", [100, 160], True), ("none", None, False)], ask, saved.__setitem__, "2027-06-01", Rep())
        self.assertEqual(len(asked), 2)                                # the data is frozen: nothing is asked twice

    def test_a_measured_tempo_is_read_against_the_tempo_the_dance_gives(self):
        self.assertEqual([tempo.fits(b, [100, 130]) for b in (116.6, 232.0, 58.0, 170.0)], ["as measured", "at half", "at double", "outside"])
        self.assertIsNone(tempo.fits(116.6, None))
        self.assertEqual(tempo.dance_tempo("100-160 bpm"), [100, 160])
        self.assertIsNone(tempo.dance_tempo("not described in sources"))

    def test_a_silent_service_marks_nothing(self):
        def ask(mbid):
            raise OSError("no answer")

        store, rep = {}, Rep()
        tempo.take(store, [(m, None, True) for m in "abcde"], ask, lambda *a: None, "2026-12-07", rep)
        self.assertEqual((store, rep.counters["the_service_did_not_answer"]), ({}, 3))


if __name__ == "__main__":
    unittest.main()
