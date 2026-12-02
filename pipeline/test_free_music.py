"""Free recordings are looked for by name and kept as candidates; nothing is offered from the search."""
import unittest

from . import free_music


def page(title, licence="CC BY-SA 4.0", seconds=180, size=3_000_000, description="", categories="", mediatype="AUDIO", index=1):
    ii = {"url": "https://upload.wikimedia.org/x/" + title[5:], "mime": "application/ogg", "mediatype": mediatype, "size": size,
          "extmetadata": {"LicenseShortName": {"value": licence}, "Artist": {"value": '<a href="x">A player</a>'}, "ImageDescription": {"value": description}, "Categories": {"value": categories}}}
    if seconds is not None:
        ii["duration"] = seconds
    return {"title": title, "index": index, "imageinfo": [ii]}


class Rep:
    def __init__(self):
        self.counters, self.notes = {}, []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)


class FreeMusic(unittest.TestCase):
    def test_a_free_recording_that_names_the_dance_is_kept_with_its_licence_and_the_rest_is_not(self):
        pages = [page("File:Kolo from Serbia, village band.ogg", index=1),
                 page("File:Sr-kolo.ogg", seconds=1, size=9_000, index=2),                                    # the word, spoken
                 page("File:LL-Q9299 (srp)-Kolo.wav", seconds=40, index=3),                                   # a pronunciation project
                 page("File:Kolo interview with a dancer.ogg", index=4),
                 page("File:Kolonial march.ogg", index=5),                                                    # the name is not a whole word here
                 page("File:Dance of the valley.ogg", categories="Folk music of Serbia|Kolo", seconds=None, size=900_000, index=6),
                 page("File:Kolo radio hit.ogg", licence="All rights reserved", index=7),
                 page("File:Kolo.jpg", mediatype="BITMAP", index=8)]
        got = free_music.search("Kolo", lambda params: {"query": {"pages": list(reversed(pages))}}, "2026-12-02")
        self.assertEqual([c["title"] for c in got], ["File:Kolo from Serbia, village band.ogg", "File:Dance of the valley.ogg"])
        self.assertEqual({k: got[0][k] for k in ("page", "licence", "author", "seconds", "read")},
                         {"page": "https://commons.wikimedia.org/wiki/File%3AKolo_from_Serbia%2C_village_band.ogg", "licence": "CC BY-SA 4.0", "author": "A player", "seconds": 180, "read": False})

    def test_a_night_asks_within_its_budget_the_ready_dances_first_and_nothing_twice_within_a_month(self):
        asked = []

        def ask(params):
            asked.append(params["gsrsearch"])
            return {"query": {"pages": [page("File:Kolo from Serbia.ogg")]}} if "Kolo" in params["gsrsearch"] else {}

        dances = [("polka", "Polka", False), ("kolo", "Kolo", True), ("waltz", "Waltz", False)]
        store, rep = {}, Rep()
        free_music.look(store, dances, ask, "2026-12-02", rep, budget=2)
        self.assertEqual(asked, ['"Kolo" filetype:audio', '"Polka" filetype:audio'])
        self.assertEqual((len(store["kolo"]["candidates"]), store["polka"]["candidates"]), (1, []))
        self.assertEqual((rep.counters["waiting_for_another_night"], rep.counters["dances_with_a_candidate_so_far"], rep.counters["offered_to_learners"]), (1, 1, 0))
        store["kolo"]["candidates"][0]["read"] = "music of this dance"
        free_music.look(store, dances, ask, "2026-12-03", Rep(), budget=2)
        self.assertEqual(asked[2:], ['"Waltz" filetype:audio'])
        free_music.look(store, dances, ask, "2027-01-01", Rep(), budget=5)                                  # thirty days after the first two, twenty-nine after the third
        self.assertEqual(sorted(asked[3:]), ['"Kolo" filetype:audio', '"Polka" filetype:audio'])
        self.assertEqual(store["kolo"]["candidates"][0]["read"], "music of this dance")                       # a candidate already read keeps its reading

    def test_a_silent_service_marks_nothing(self):
        def ask(params):
            raise OSError("no answer")

        store, rep = {}, Rep()
        free_music.look(store, [(s, s, True) for s in "abcde"], ask, "2026-12-02", rep, budget=5)
        self.assertEqual((store, rep.counters["the_service_did_not_answer"], rep.counters["asked_so_far"]), ({}, 3, 0))
        self.assertIn("did not answer", rep.notes[0])


if __name__ == "__main__":
    unittest.main()
