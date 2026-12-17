"""The dossier, counted (17 December 2026): which kinds of source speak of each subject of a dance, and what compares them."""
import unittest

from . import dossier as D
from .common import jload
from .test_foundation import TemporaryProject

LONG = "Danced in a closed circle that travels to the right, hands held low."


def record(**movement):
    return {"profile": {"sections": {"origins_and_history": "It rose in the villages of the plain in the nineteenth century.", "costume_and_setting": "Embroidered vests and wide red sashes are worn."},
                        "teaching": {"basic_steps": ["Step right, close left, step right: counted 1, 2, 3."]}, "music_profile": {"tempo_bpm": "120-130", "instruments": ["accordion"]},
                        "movement_profile": dict({"formation_and_space": LONG, "partnering": "none"}, **movement)},
            "claims": [{"text": "It rose in the nineteenth century.", "source": "https://en.wikipedia.org/wiki/Kolo", "supported": True}],
            "evidence": {"wikipedia": {"url": "https://en.wikipedia.org/wiki/Kolo"}}}


def film(told=False, **seen):
    return {"status": "ok", "slug": "kolo", "youtube_id": "f" + str(told), "identity_card": told or None,
            "observation": dict({"formation_and_space": "A circle of twelve dancers travelling to the right, hands joined.", "partnering": "none",
                                 "costume_and_props": "White shirts, embroidered vests, red sashes.", "music_heard": {"instruments": ["accordion", "drum"], "tempo_feel": "fast"}}, **seen)}


def lesson(channel="A teacher", **taught):
    return {"status": "ok", "slug": "kolo", "youtube_id": "l" + channel, "channel": channel,
            "extraction": dict({"counting_scheme": "1-2-3, 1-2-3", "steps_taught": [{"name": "basic", "counts": "1-2-3"}], "common_mistakes": ["Looking down."]}, **taught)}


class Speaking(unittest.TestCase):
    def test_words_alone_speak_of_what_the_profile_says_and_of_nothing_else(self):
        by = D.speaks(record())
        self.assertEqual((by["where_and_when"], by["formation"], by["partnering"], by["count"], by["tempo"], by["instruments"], by["dress"]), (["words"],) * 7)
        self.assertEqual((by["occasion"], by["posture"], by["songs"], by["mistakes"]), ([], [], [], []))
        # a placeholder is not a statement
        self.assertEqual(D.speaks(record(formation_and_space="Not described in sources.", partnering="unknown"))["formation"], [])
        self.assertEqual(D.speaks(record(partnering="unknown"))["partnering"], [])

    def test_a_film_read_by_the_name_alone_is_a_second_kind_and_a_film_whose_reader_was_told_is_not(self):
        blind, told = D.speaks(record(), shows=[film()]), D.speaks(record(), shows=[film(told=True)])
        self.assertEqual((blind["formation"], blind["partnering"], blind["dress"], blind["instruments"], blind["tempo"]), (["words", "film"],) * 5)
        self.assertEqual((told["formation"], told["dress"], told["instruments"]), (["words", "film_told"],) * 3)
        # a film cannot show where a dance comes from; with both films, the one read by the name alone is the one written
        self.assertEqual((blind["where_and_when"], D.speaks(record(), shows=[film(told=True), film()])["formation"]), (["words"], ["words", "film"]))
        e = D.entry(record(), shows=[film(told=True)])
        self.assertEqual((e["kinds"], e["film"]), (["words"], "told"))
        self.assertEqual((D.entry(record(), shows=[film()])["kinds"], D.entry(record(), shows=[film()])["film"]), (["words", "film"], "name_only"))

    def test_lessons_a_measure_and_a_catalogue_speak_of_their_own_subjects(self):
        cross = {"tempo": {"measured": [124.0], "held_by": 2, "against": 0, "held": True}, "counted": {"held_by": 1, "against": 0, "held": False}, "said": {"statements": 1, "held": 0, "read_on": "2026-12-17"}}
        e = D.entry(record(), lessons=[lesson(), lesson("Another")], cross=cross, canon={"songs": [{"title": "A song"}]}, texts=2)
        self.assertEqual((e["subjects"]["steps"], e["subjects"]["count"], e["subjects"]["tempo"], e["subjects"]["songs"], e["subjects"]["mistakes"]),
                         (["words", "lesson"], ["words", "lesson"], ["words", "measure"], ["catalogue"], ["lesson"]))
        self.assertEqual((e["kinds"], e["teachers"], e["texts_of_how_many_families"], e["compared"], e["statements"], e["statements_read"]),
                         (["words", "lesson", "measure", "catalogue"], 2, 2, {"tempo": True}, 1, True))
        # one teacher's count is compared with nothing; two teachers who do not agree are compared and nothing is held
        two = dict(cross, counted={"held_by": 1, "against": 1, "held": False})
        self.assertEqual(D.entry(record(), lessons=[lesson()], cross=two)["compared"], {"tempo": True, "count": False})
        self.assertEqual(D.compared("dress", cross), (False, False))


class Counting(TemporaryProject):
    def lay(self):
        door = lambda slug, state: self.save(f"public/catalog/d/{slug}.json", {"slug": slug, "name": slug.title(), "state": state})
        for slug, state in (("kolo", "active_ready"), ("alone", "building"), ("withheld", "story_ready_teaching_withheld"), ("listed", "listed"), ("retired", "not_published")):
            door(slug, state)
            self.save(f"research_results/{slug}.json", dict(record(), slug=slug))
        self.save("pedagogy/performances/a.json", film())
        self.save("pedagogy/performances/b.json", dict(film(told=True), slug="withheld"))
        self.save("pedagogy/videos/a.json", lesson())
        self.save("pedagogy/videos/b.json", lesson("Another"))
        self.save("pedagogy/videos/c.json", dict(lesson(), status="not_the_dance"))
        self.save("public/catalog/crossref.json", {"dances": {"kolo": {"counted": {"held_by": 2, "against": 0, "held": True}, "tempo": {"measured": [], "held_by": 1, "against": 0, "held": False},
                                                                     "said": {"statements": 1, "held": 0, "waits": "to be read"}}}})

    def test_the_stage_counts_the_published_dances_and_what_nothing_compares(self):
        self.lay()
        counters = D.run()["counters"]
        obj = jload(D.OUT)
        self.assertEqual(sorted(obj["dances"]), ["alone", "kolo", "withheld"])                       # a dance only listed, and one not published, have no profile to count
        c = obj["counts"]
        self.assertEqual((c["dances"], c["dances_by_how_many_kinds_speak_of_them"], c["dances_known_by_words_alone"], c["of_them_with_texts_of_one_family_only"]), (3, {"1": 2, "3": 1}, 2, 2))
        self.assertEqual((c["dances_with_a_film_read_by_the_name_alone"], c["dances_whose_only_film_was_read_by_a_reader_told_what_the_profile_says"]), (1, 1))
        # kolo: formation, partnering, dress, instruments and tempo by words and a film; steps and count by words and a lesson: seven subjects of two kinds, and only
        # the count is compared (by two teachers). The film of "withheld" was read by a reader that had been told: it makes no second kind anywhere
        self.assertEqual((c["subjects_of_a_dance_two_kinds_or_more_speak_of"], c["of_those_nothing_compares"], c["subjects_of_a_dance_whose_witnesses_are_compared"], c["of_those_held"]), (7, 6, 1, 1))
        f = obj["by_subject"]["formation"]
        self.assertEqual((f["two_kinds_or_more"], f["one_kind"], f["the_second_is_only_a_film_whose_reader_was_told"], f["two_kinds_and_nothing_compares_them"]), (1, 2, 1, 1))
        self.assertEqual((obj["known_by_words_alone"], obj["dances"]["kolo"]["compared"], obj["dances"]["kolo"]["state"]), (["alone", "withheld"], {"count": True}, "active_ready"))
        self.assertEqual((counters["dances"], counters["of_those_nothing_compares"], counters["file_rewritten"]), (3, 6, 1))
        self.assertEqual(D.run()["counters"]["file_rewritten"], 0)                                    # the same library: the file is not written again
        # every subject of every dance is counted once
        self.assertEqual(sum(sum(b[k] for k in ("nothing_speaks_of_it", "one_kind", "two_kinds_or_more")) for b in obj["by_subject"].values()), 3 * len(D.SUBJECTS))


if __name__ == "__main__":
    unittest.main()
