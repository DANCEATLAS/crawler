"""pipeline/discover.py: the names the profiles themselves give (1 January 2027; the gap G13).

The finder of dances read three catalogues and had found nothing new since 25 December, while the night counted 111 names that two profiles or
more name and the list does not hold. These tests hold the finder to what it now says: such a name is queued as a candidate, a name one profile
gives is not, a name the list holds already is not queued twice, and nothing is written about it before two readers ask whether it is a dance.
"""
import os
import unittest
from unittest.mock import patch

from . import discover as D
from .test_foundation import TemporaryProject


class TheProfilesOwnWords(TemporaryProject):
    def near(self, *rows):
        self.save("public/catalog/near.json", {"missing": {"named_and_not_on_the_list": [{"name": n, "named_by": k} for n, k in rows]}})

    def test_a_name_two_profiles_give_is_taken_and_a_name_one_gives_is_not(self):
        self.near(("Maxixe", 6), ("East Coast Swing", 4), ("Reggae", 3), ("Once Only", 1), ("  ", 5))
        got = D.harvest_profiles(".")
        self.assertEqual([(c["name"], c["via"], c["status"], c["wikipedia_url"]) for c in got],
                         [("Maxixe", ["profiles:6"], "queued", None), ("East Coast Swing", ["profiles:4"], "queued", None), ("Reggae", ["profiles:3"], "queued", None)])
        os.remove("public/catalog/near.json")
        self.assertEqual(D.harvest_profiles("."), [])                       # a night before the count was made takes nothing and stops nothing

    def test_the_finder_queues_it_once_and_never_a_name_the_list_holds(self):
        self.near(("Maxixe", 6), ("Salsa", 9), ("Turkey Trot", 3))
        self.save("pipeline_state/candidates.json", {"turkey-trot": {"name": "Turkey trot", "status": "screened_out"}})
        catalog = [{"slug": "salsa", "name": "Salsa", "wikidata_qid": "Q1"}]
        with patch.object(D, "Supabase"), patch.object(D, "load_catalog", return_value=catalog), patch.object(D, "harvest_wikidata", return_value=[]), \
                patch.object(D, "harvest_wikipedia", return_value=[]), patch.object(D, "harvest_unesco", return_value=[]):
            rec = D.run()
        c = rec["counters"]
        self.assertEqual((c["named_by_the_profiles_and_not_on_the_list"], c["queued_new"], c["queued_from_the_profiles_own_words"], c["already_known"]), (3, 1, 1, 2))
        state = D.load_state("candidates.json", {})
        self.assertEqual((sorted(state), state["maxixe"]["status"], state["maxixe"]["via"], state["turkey-trot"]["status"]),
                         (["maxixe", "turkey-trot"], "queued", ["profiles:6"], "screened_out"))       # what two readers once called no dance is not queued again
        src = open(os.path.join(os.path.dirname(D.__file__), "research.py"), encoding="utf-8").read()
        self.assertIn("is it a dance, and does the atlas list it already", src)                       # read before the writer, like every candidate (pipeline/screen.py)


if __name__ == "__main__":
    unittest.main()
