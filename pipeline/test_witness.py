"""Offline checks for the second witness of a statement made in words (17 December 2026; LEDGER rule 12).

A profile's statement stands on one source. It is read against the other sources gathered for the dance: a reader copies
the sentence that states the same or otherwise, the copy is looked for in that source word for word, and a second model
judges each statement with its sentence without knowing what the first concluded. One statement given is false by
construction, and a reading in which it comes out as stated is thrown away. The encyclopedia in another language is
the same encyclopedia and holds nothing."""
import time
import unittest
from unittest.mock import patch

from . import common, crossref, returns, run as runner, witness as W
from .common import jload
from .test_foundation import TemporaryProject
from .test_steps import TwoModels

EN, ES, BOOK, REG = "https://en.wikipedia.org/wiki/Abaku%C3%A1", "https://es.wikipedia.org/wiki/Abakuá", "https://archive.org/details/cubanfolk", "https://ich.unesco.org/en/RL/1"
EN_TEXT = ("Abakuá is an initiatory fraternity of men in Cuba. It was there, in 1836, that Abakuá was formed in Regla. Its masked dancers are called íremes. " * 6).strip()
ES_TEXT = ("La sociedad Abakuá fue fundada en 1836 en el pueblo de Regla, frente a La Habana. Sus bailarines enmascarados se llaman íremes o diablitos. " * 6).strip()
BOOK_TEXT = ("The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation. The dancers, called iremes, wear a hood and a checked costume. "
             "Some writers place the first lodge in Havana itself and not in Regla. " * 4).strip()


def record(slug="abakua", claims=None, books=True, other=True, code="CU", unesco=None):
    ev = {"sources": [EN], "wikipedia": {"title": "Abakuá", "url": EN}, "wikidata": {"url": "https://www.wikidata.org/wiki/Q1", "aliases": ["Abakua", "Ñañiguismo"]}}
    if other:
        ev["wikipedia_other"] = [{"lang": "es", "title": "Abakuá", "url": ES}]
    if books:
        ev["books"] = [{"identifier": "cubanfolk", "title": "Cuban folk", "url": BOOK}]
    if unesco:
        ev["unesco"] = {"ref": 1, "title": "Abakuá", "url": REG, "description": unesco}
    return {"slug": slug, "name": "Abakuá", "status": "researched", "country_code": code, "evidence": ev, "profile": {"aliases": ["Abakua"]},
            "claims": claims if claims is not None else [
                {"text": "The Abakuá society was founded in 1836 in Regla, Cuba.", "source": EN, "quote": "It was there, in 1836, that Abakuá was formed in Regla.", "supported": True},
                {"text": "Its masked dancers are called íremes.", "source": EN, "quote": "Its masked dancers are called íremes.", "supported": True},
                {"text": "It is danced at every wedding in Havana.", "source": EN, "quote": "nothing", "supported": False}]}


def sources(*kinds):
    by = {"en": {"url": EN, "kind": "encyclopedia", "text": EN_TEXT}, "es": {"url": ES, "kind": "encyclopedia", "text": ES_TEXT}, "book": {"url": BOOK, "kind": "book", "text": BOOK_TEXT}}
    return [dict(by[k]) for k in (kinds or ("en", "es", "book"))]


def place(slug, n):
    """Where the false statement stands among n true ones (1-based), as witness.read places it."""
    import hashlib
    return int(hashlib.sha1(slug.encode("utf-8")).hexdigest()[:6], 16) % (n + 1) + 1


def number(slug, n, i):
    """The number statement i of the record (0-based) carries in the question, once the false one is put in."""
    return i + 1 + (1 if place(slug, n) <= i + 1 else 0)


class Rules(unittest.TestCase):
    def test_the_encyclopedia_is_one_family_in_every_language_and_each_book_is_its_own(self):
        self.assertEqual([W.kind(u) for u in (EN, ES, "https://www.wikidata.org/wiki/Q1", REG, BOOK, "https://www.folkdance.example/kolo")], ["encyclopedia"] * 3 + ["register", "book", "site"])
        self.assertEqual((W.family(EN), W.family(ES), W.family("https://www.wikidata.org/wiki/Q1")), ("encyclopedia",) * 3)
        self.assertNotEqual(W.family(BOOK), W.family("https://archive.org/details/another"))
        self.assertEqual((W.family(REG), W.family("https://www.folkdance.example/kolo")), ("ich.unesco.org", "folkdance.example"))
        # a work of scholarship is a kind of its own, and each work is its own witness
        self.assertEqual((W.kind("https://doi.org/10.1000/a"), W.kind("https://openalex.org/W1"), W.family("https://doi.org/10.1000/a") != W.family("https://doi.org/10.1000/b")), ("study", "study", True))
        self.assertEqual(W.canon("https://en.wikipedia.org/wiki/Abaku%C3%A1/"), "https://en.wikipedia.org/wiki/Abakuá")

    def test_only_statements_found_in_their_source_are_read_and_the_table_of_facts_is_not_a_text(self):
        rec = record(unesco="The society's masked dancers perform at its ceremonies.")
        self.assertEqual(([c["text"][:12] for c in W.claims(rec)], [(s["kind"], s["url"]) for s in W.listed(rec)]),
                         (["The Abakuá s", "Its masked d"], [("encyclopedia", EN), ("encyclopedia", ES), ("register", REG), ("book", BOOK)]))
        one = record(books=False, other=False)
        self.assertEqual((W.readable(W.claims(one), W.listed(one)), W.readable(W.claims(rec), W.listed(rec))), (False, True))      # researched from one text: nothing to be read against
        same = record(books=False)
        self.assertEqual((W.readable(W.claims(same), W.listed(same)), W.can_hold(W.claims(same), W.listed(same)), W.can_hold(W.claims(rec), W.listed(rec))), (True, False, True))
        # a statement that stands on a book can be held by the encyclopedia: the two are of different kinds
        on_book = record(books=True, other=False, claims=[{"text": "The first lodge was founded at Regla.", "source": BOOK, "supported": True}])
        self.assertTrue(W.can_hold(W.claims(on_book), W.listed(on_book)))
        # a reading holds for the statements and the sources it read
        self.assertNotEqual(W.fingerprint(rec), W.fingerprint(same))
        self.assertEqual(W.fingerprint(rec), W.fingerprint(dict(rec, researched_at="later")))

    def test_the_false_statement_is_made_by_changing_a_year_and_otherwise_taken_from_a_far_dance(self):
        cl = W.claims(record())
        c = W.control(cl, ["A statement of another dance."])
        self.assertEqual((c["text"], c["how"], c["of"]), ("The Abakuá society was founded in 1873 in Regla, Cuba.", "a statement of this dance with its year changed", 0))
        self.assertEqual(W.control([{"text": "It spread in the 1960s from Santo Domingo."}])["text"], "It spread in the 2000s from Santo Domingo.")           # a decade stays a decade
        self.assertEqual(W.control([{"text": "It was revived in 1998 by a folklore group."}])["text"], "It was revived in 1961 by a folklore group.")       # never a year that has not come
        two_years = [{"text": "Between 1830 and 1840 it spread."}, {"text": "It has no fixed steps."}]
        self.assertEqual((W.control(two_years, ["Far away, in 1700."])["how"], W.control(two_years, ["Far away, in 1700."])["of"], W.control(two_years)), ("a statement of another dance", None, None))
        pool = [("abakua", "CU", "its own"), ("rumba", "CU", "same country"), ("kolo", "RS", "The kolo is danced in a ring."), ("hora", "RO", "The hora is danced at weddings.")]
        far = W.others_for("abakua", {"country_code": "CU"}, pool)
        self.assertEqual((sorted(far), far == W.others_for("abakua", {"country_code": "CU"}, pool)), (["The hora is danced at weddings.", "The kolo is danced in a ring."], True))

    def test_a_copied_sentence_stands_only_word_for_word(self):
        t = W._vnorm(ES_TEXT)
        self.assertTrue(W.stands_in("La sociedad Abakuá fue fundada en 1836 en el pueblo de Regla, frente a La Habana.", t))
        self.assertTrue(W.stands_in("la sociedad abakua fue fundada en 1836 en el pueblo de regla", t))                    # letter case, accents, punctuation aside
        self.assertFalse(W.stands_in("La sociedad Abakuá fue fundada en 1873 en el pueblo de Regla, frente a La Habana.", t))   # one year changed: not in the source
        self.assertFalse(W.stands_in("La sociedad Abakuá fue fundada en Regla", t))                                        # a word left out: not the source's sentence
        self.assertFalse(W.stands_in("fundada en 1836", t))                                                               # too short to be a sentence
        # a book read by a machine: the reader mends a broken word as it copies, and the sentence still stands; a number that is not in the book does not
        book = W._vnorm("The first lodge of the Abakua was fonnded at Regla in the year 1836 by men of the Carabali nation, who kept it secret for many years.")
        mended = "The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation, who kept it secret for many years."
        self.assertEqual((W.stands_in(mended, book), W.stands_in(mended, book, loose=True), W.stands_in(mended.replace("1836", "1873"), book, loose=True)), (False, True, False))
        # in the same words: most of its runs of five words, or one run of eight words; a sentence in its own words is not
        own = W._vnorm("Hand, shoulder and leg movements express aspects of Mongol herders' everyday lifestyle such as milking the cow, cooking and hunting.")
        self.assertEqual([W.same_words(s, own) for s in (
            "Hand, shoulder and leg movements express aspects of Mongol lifestyle including household labour, customs and traditions, as well as spiritual characteristics tied to different ethnic groups.",
            "The dancers show the daily work of herders with their hands, shoulders and legs.",
            "Movements express aspects of Mongol herders' everyday lifestyle.")], [True, False, True])
        self.assertFalse(W.same_words("Any sentence at all.", ""))
        ja = W._vnorm("阿波踊りは徳島県を発祥とする盆踊りである。四百年の歴史がある。")
        self.assertEqual((W.stands_in("阿波踊りは徳島県を発祥とする盆踊りである", ja), W.stands_in("阿波踊りは高知県を発祥とする盆踊りである", ja)), (True, False))


class Reading(unittest.TestCase):
    def ask(self, *answers, rec=None, src=None, models=("lite-a", "lite-b"), others=()):
        rec = rec or record()
        cl = W.claims(rec)
        llm = TwoModels(list(answers), models=models)
        return W.read(rec["slug"], rec, cl, src or sources(), [], W.control(cl, others), llm), llm

    def test_a_statement_is_seconded_only_by_a_sentence_of_another_source_that_a_second_model_judges(self):
        n1, n2, nf = number("abakua", 2, 0), number("abakua", 2, 1), place("abakua", 2)
        found = {"found": [
            {"statement": n1, "source": "S3", "says": "same", "quote": "The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation."},
            {"statement": n1, "source": "[S2]", "says": "same", "quote": "La sociedad Abakuá fue fundada en 1836 en el pueblo de Regla, frente a La Habana."},
            {"statement": n1, "source": "S1", "says": "same", "quote": "It was there, in 1836, that Abakuá was formed in Regla."},                  # its own source
            {"statement": n2, "source": BOOK, "says": "same", "quote": "The dancers, called iremes, wear a mask of gold and silver."},              # not in the book
            {"statement": n2, "source": "S9", "says": "same", "quote": "Sus bailarines enmascarados se llaman íremes o diablitos."},                 # a tag that names nothing
            {"statement": n2, "source": "S2", "says": "same", "quote": "Sus bailarines enmascarados se llaman íremes o diablitos."},
            {"statement": n1, "source": "S3", "says": "otherwise", "quote": "Some writers place the first lodge in Havana itself and not in Regla."}]}   # a third entry for one statement
        # the second model sees four pairs: three that stand and the false statement beside a sentence copied for the true one. It is told nothing of the first's verdicts.
        entry, llm = self.ask(found, {"pairs": [{"pair": n, "says": "otherwise" if "1873" in line else "same"} for n, line in enumerate(self.pairs(found, n1, n2, nf), 1)]})
        self.assertEqual((entry["verdict"], entry["readers"], entry["human_verified"], entry["control"]), ("read", ["lite-b", "lite-a"], False, {"how": "a statement of this dance with its year changed", "came_out": "not stated by any source"}))
        self.assertEqual([q["avoid"] for q in llm.asked], [{"flash-the-writers", "lite-a"}, {"flash-the-writers", "lite-b"}])
        first, second = entry["statements"]
        self.assertEqual([(w["kind"], w["the_same_encyclopedia"]) for w in first["said_too"]], [("book", False), ("encyclopedia", True)])
        self.assertEqual(([(w["source"], w["the_same_encyclopedia"]) for w in second["said_too"]], first["said_otherwise"], second["said_otherwise"]), ([(ES, True)], [], []))
        t = entry["tally"]
        self.assertEqual((t["offered"], t["from_its_own_source"], t["not_in_the_source"], t["names_nothing"], t["reached_the_second_reader"], t["same"]), (7, 1, 1, 1, 4, 3))
        # what the second model was given: the statements and the sentences, and no word of what the first concluded
        self.assertIn("The Abakuá society was founded in 1873 in Regla, Cuba.", llm.asked[1]["user"])
        self.assertNotIn("otherwise", llm.asked[1]["user"])
        # the first question marks each statement with the source it stands on, and gives the false one a place among them
        q = llm.asked[0]["user"]
        self.assertIn("%d. The Abakuá society was founded in 1873 in Regla, Cuba. [stands on S1]" % nf, q)
        self.assertIn("[S3] a digitised book (passages around the dance's name): " + BOOK, q)

    def pairs(self, found, n1, n2, nf):
        """The pairs in the order witness.read gives them to the second model, as lines of text (the test's own reckoning)."""
        import hashlib
        kept = ["%d|%s" % (f["statement"], f["quote"]) for f in found["found"] if f["quote"].startswith(("The first lodge", "La sociedad", "Sus bailarines")) and f["source"] != "S9"]
        lines = [k.split("|", 1)[1] + (" [1836]" if k.startswith(str(n1)) else "") for k in kept]
        lines.insert(int(hashlib.sha1(b"abakua/pair").hexdigest()[:6], 16) % (len(lines) + 1), "1873")
        return lines

    def test_a_reading_in_which_the_false_statement_comes_out_as_stated_is_thrown_away(self):
        n1 = number("abakua", 2, 0)
        found = {"found": [{"statement": n1, "source": "S3", "says": "same", "quote": "The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation."}]}
        yes_to_all = {"pairs": [{"pair": 1, "says": "same"}, {"pair": 2, "says": "same"}]}
        entry, _ = self.ask(found, yes_to_all)
        self.assertEqual((entry["verdict"], entry["statements"], entry["control"]["came_out"]), ("control_failed", [], "stated by a source: the reading is thrown away"))
        # the reader itself may offer a sentence for the false statement: it fails only when the second model says the sentence states it
        nf = place("abakua", 2)
        both = {"found": found["found"] + [{"statement": nf, "source": "S3", "says": "otherwise", "quote": "The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation."}]}
        entry, llm = self.ask(both, {"pairs": [{"pair": n, "says": "otherwise" if "1873" in block else "same"} for n, block in enumerate(self.blocks(both, llm=None), 1)]})
        self.assertEqual((entry["verdict"], [len(s["said_too"]) for s in entry["statements"]]), ("read", [1, 0]))

    def blocks(self, found, llm):
        """One text for each pair the second model will see, in order: the statement of that pair."""
        rec = record()
        cl = W.claims(rec)
        probe = TwoModels([found, {"pairs": []}])
        W.read("abakua", rec, cl, sources(), [], W.control(cl), probe)
        return [b for b in probe.asked[1]["user"].split("\n") if "STATEMENT:" in b]

    def test_the_two_readers_must_agree_and_a_part_is_not_the_whole(self):
        n1, n2 = number("abakua", 2, 0), number("abakua", 2, 1)
        found = {"found": [{"statement": n1, "source": "S3", "says": "same", "quote": "Some writers place the first lodge in Havana itself and not in Regla."},
                           {"statement": n2, "source": "S3", "says": "same", "quote": "The dancers, called iremes, wear a hood and a checked costume."}]}
        say = lambda a, b: {"pairs": [{"pair": n, "says": ("no" if "1873" in block else (a if "1836" in block else b))} for n, block in enumerate(self.blocks(found, None), 1)]}
        entry, _ = self.ask(found, say("otherwise", "part"))            # the first said "same" and the second "otherwise": they differ, nothing is kept; a part is not the whole
        self.assertEqual(([s["said_too"] + s["said_otherwise"] for s in entry["statements"]], entry["tally"]["the_two_differed"], entry["tally"]["part"], entry["verdict"]), ([[], []], 1, 1, "read"))
        against = {"found": [dict(found["found"][0], says="otherwise")]}
        entry, _ = self.ask(against, {"pairs": [{"pair": n, "says": "no" if "1873" in block else "otherwise"} for n, block in enumerate(self.blocks(against, None), 1)]})
        self.assertEqual([(w["kind"], w["quote"][:12]) for w in entry["statements"][0]["said_otherwise"]], [("book", "Some writers")])     # a source that states it otherwise is named, with its sentence

    def test_no_answer_no_second_reader_and_nothing_found(self):
        n1 = number("abakua", 2, 0)
        found = {"found": [{"statement": n1, "source": "S3", "says": "same", "quote": "The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation."}]}
        self.assertEqual([self.ask(*a, **k)[0]["verdict"] for a, k in (((None,), {}), (({"answer": "none"},), {}), ((found,), {"models": ("lite-a",)}), ((found, None), {}), ((found, {"pairs": "none"}), {}))],
                         ["failed", "failed", "one_reading", "one_reading", "one_reading"])
        entry, llm = self.ask({"found": []})
        self.assertEqual((entry["verdict"], len(llm.asked), [s["said_too"] for s in entry["statements"]], entry["control"]["came_out"]), ("read", 1, [[], []], "no sentence that stands was offered for any statement"))
        # a false statement taken from another dance stands on no source given
        rec = record(claims=[{"text": "Its masked dancers are called íremes.", "source": EN, "supported": True}])
        entry, llm = self.ask({"found": []}, rec=rec, others=["The kolo is danced in a ring."])
        self.assertIn("The kolo is danced in a ring. [stands on a source not given here]", llm.asked[0]["user"])
        self.assertEqual(entry["control"]["how"], "a statement of another dance")


class Scholarship(unittest.TestCase):
    """The open indexes of scholarship, each asked one question a dance (17 December 2026: "find every bit, cross ref"; the same day, 16:50:
    "everything that is found in academic research ... in every source of knowledge")."""
    LONG = staticmethod(lambda start: (start + " " + "and the study goes on with more words about method and findings " * 6).strip())

    def openalex(self, *works):
        inverted = lambda text: {w: [n for n, x in enumerate(text.split()) if x == w] for w in set(text.split())}
        return {"meta": {"count": len(works)}, "results": [dict(w, abstract_inverted_index=inverted(w["abstract"]) if w.get("abstract") else None) for w in works]}

    def ask(self, by_host, key="", away=None, rec=None):
        """studies_of with each index answering what by_host gives for its host (a dict, or an exception to raise)."""
        asked = []
        def index(url, timeout=0, retries=0):
            asked.append(url)
            host = url.split("/")[2]
            if isinstance(by_host.get(host), Exception):
                raise by_host[host]
            return by_host.get(host) or {}
        with patch.object(W, "get_json", side_effect=index), patch.dict("os.environ", {"OPENALEX_API_KEY": key}), patch.object(W, "warn") as said:
            return W.studies_of(rec or record(), away if away is not None else set()), asked, said

    def test_a_work_is_kept_when_its_title_and_abstract_name_the_dance_and_speak_of_dancing(self):
        long = self.LONG
        j = self.openalex({"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1000/abakua", "title": "Masked dancers of the Abakuá", "abstract": long("The Abakuá society was founded in Regla in 1836 and its masked dancers, the íremes, dance at its ceremonies.")},
                          {"id": "https://openalex.org/W2", "doi": None, "title": "Abakuá lodges and the port of Havana", "abstract": long("The Abakuá lodges controlled the hiring of dock workers in Havana.")},          # names it, no word of dancing
                          {"id": "https://openalex.org/W3", "doi": None, "title": "Ritual dance in Cuba", "abstract": long("Dances of the Lucumí are described and the dance of each orisha is set out.")},             # speaks of dancing, another subject
                          {"id": "https://openalex.org/W4", "doi": None, "title": "The dance of the Abakuá", "abstract": "The Abakuá dance."},                                                               # no abstract to speak of
                          {"id": "https://openalex.org/W5", "doi": None, "title": "Abakua dance and the body", "abstract": long("Abakua dancing is read here as a record of the body in the dance of the ireme.")})
        (found, answered, gave), asked, said = self.ask({"api.openalex.org": j}, key="a-secret-key")
        self.assertEqual((answered, [(s["url"], s["kind"], s["index"]) for s in found]), (True, [("https://doi.org/10.1000/abakua", "study", "openalex"), ("https://openalex.org/W5", "study", "openalex")]))
        self.assertTrue(found[0]["text"].startswith("Masked dancers of the Abakuá. The Abakuá society was founded in Regla in 1836"))       # the abstract is put back in its order
        # every index is asked one question: the name as a phrase with a word for dancing. The key goes with the question of the index that asks for it, and reaches no
        # other index, no record and no word of the log
        self.assertEqual((gave, [u.split("/")[2] for u in asked]), ({"openalex": 2, "doaj": 0, "hal": 0, "eric": 0}, ["api.openalex.org", "doaj.org", "api.archives-ouvertes.fr", "api.ies.ed.gov"]))
        self.assertEqual(("%22Abaku%C3%A1%22+AND+%28dance+OR" in asked[0], "api_key=a-secret-key" in asked[0], [("a-secret-key" in u) for u in asked[1:]], "a-secret-key" in repr(found) + repr(gave) + repr(said.call_args_list)),
                         (True, True, [False, False, False], False))
        self.assertEqual(("%22Abaku%C3%A1%22%20AND%20%28dance%20OR%20danza" in asked[1], "tari" in asked[1], "q=%22Abaku%C3%A1%22+AND+%28dance+OR" in asked[2], "search=%22Abaku%C3%A1%22+AND+%28dance+OR+dancing%29" in asked[3]), (True,) * 4)
        # by rule: the dance named with a word for dancing, in any of its names; a text about what shares the name is not kept
        self.assertEqual([W.speaks_of(t, ["Bolero"]) for t in ("Ravel wrote his Bolero in 1928 for orchestra", "Le boléro est une danse espagnole à trois temps", "The bolero jacket and the dance of fashion")], [False, True, True])
        # 19 December 2026: in French "dans" is "in". A French work that names something called like a dance is not a work on the dance (a paper on a web server was kept for
        # "apache"); a French work on a dance says "danse"; and in Dutch "dans" is the dance. The indexes are no longer asked for "dans" at all
        self.assertEqual([W.speaks_of(t, ["Apache"]) for t in ("Nous mesurons la charge du serveur Apache dans une grappe et les temps de réponse pour les requêtes",
                                                               "La danse apache est née dans les bals de Paris", "De apache is een dans uit Parijs")], [False, True, True])
        self.assertNotIn("dans", W.STUDY_WORDS)

    def test_each_index_is_read_in_its_own_shape_and_the_works_are_taken_one_from_each_in_turn(self):
        long = self.LONG
        doaj = {"total": 3, "results": [
            {"id": "d1", "bibjson": {"title": "Tari Abakuá dalam masyarakat", "abstract": long("Penelitian ini membahas tari Abakuá sebagai tarian topeng yang ditarikan para íreme."),
                                     "identifier": [{"type": "eissn", "id": "2503-3883"}, {"type": "doi", "id": "https://doi.org/10.1000/Tari"}], "link": [{"type": "fulltext", "url": "https://journal.example.ac.id/article/1"}]}},
            {"id": "d2", "bibjson": {"title": "Abakuá: danza y sociedad", "abstract": long("La danza de los íremes de la sociedad Abakuá se describe en sus ceremonias."), "link": [{"type": "fulltext", "url": "https://revista.example.cu/abakua"}]}},
            {"id": "d3", "bibjson": {"title": "Masked dancers of the Abakuá", "abstract": long("The Abakuá society and its masked dancers, who dance at ceremonies, are described."), "identifier": [{"type": "doi", "id": "10.1000/ABAKUA"}]}}]}
        hal = {"response": {"numFound": 1, "docs": [{"uri_s": "https://hal.science/hal-01", "title_s": ["Les danses masquées des Abakuá", "Masked dances"],
                                                      "abstract_s": [long("Cette thèse décrit la danse des íremes de la société Abakuá à Regla."), "An English abstract of the same thesis on the Abakuá dance."]}]}}
        eric = {"response": {"numFound": 2, "docs": [{"id": "ED100", "title": "Teaching the Abakuá dance in schools", "description": long("A unit of dance lessons on the Abakuá and its dancing is set out for teachers.")},
                                                      {"id": "ED101", "title": "Dance in Cuba", "description": long("Cuban dance in the curriculum.")}]}}       # does not name the dance
        oa = self.openalex({"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1000/abakua", "title": "Masked dancers of the Abakuá", "abstract": long("The Abakuá society was founded in Regla in 1836 and its masked dancers dance.")})
        (found, answered, gave), asked, _ = self.ask({"api.openalex.org": oa, "doaj.org": doaj, "api.archives-ouvertes.fr": hal, "api.ies.ed.gov": eric}, key="k")
        # one from each index in turn; the work two indexes hold (one address, however it is written; or one title) is one work; five works a dance at most
        self.assertEqual([(s["index"], s["url"]) for s in found], [("openalex", "https://doi.org/10.1000/abakua"), ("doaj", "https://doi.org/10.1000/Tari"), ("hal", "https://hal.science/hal-01"),
                                                                    ("eric", "https://eric.ed.gov/?id=ED100"), ("doaj", "https://revista.example.cu/abakua")])
        self.assertEqual((gave, answered, W.STUDIES_A_DANCE, all(s["kind"] == "study" for s in found), found[3]["title"]), ({"openalex": 1, "doaj": 3, "hal": 1, "eric": 1}, True, 5, True, "Teaching the Abakuá dance in schools"))
        self.assertTrue(found[2]["text"].startswith("Les danses masquées des Abakuá / Masked dances. Cette thèse décrit"))                  # every abstract a record carries is read
        # a work of scholarship is its own family whatever host it stands on: two works of one archive are two witnesses, and neither is the encyclopedia
        self.assertEqual(W.family("https://hal.science/hal-01") == W.family(EN), False)

    def test_an_index_that_refuses_is_not_asked_again_that_night_and_the_others_still_are(self):
        away = set()
        spent = common.HttpError(429, '{"reason": "daily_budget"}', "https://doaj.org/api/search/articles/x")
        hosts = {"doaj.org": spent, "api.archives-ouvertes.fr": {"response": {"docs": []}}, "api.ies.ed.gov": {"response": {"docs": []}}}
        (found, answered, gave), asked, said = self.ask(hosts, away=away)
        (_, answered2, gave2), asked2, _ = self.ask(hosts, away=away, rec=record("kolo"))
        # with no key the index that asks for one is not asked at all; the one that refused is put away for the night; the two others answered, with nothing
        self.assertEqual((found, answered, gave), ([], True, {"openalex": "not asked: it answers only with a key, and none is set", "doaj": "did not answer: HTTP 429", "hal": 0, "eric": 0}))
        self.assertEqual((away, [u.split("/")[2] for u in asked], [u.split("/")[2] for u in asked2], gave2["doaj"], said.call_args_list[0].args[-1]),
                         ({"doaj"}, ["doaj.org", "api.archives-ouvertes.fr", "api.ies.ed.gov"], ["api.archives-ouvertes.fr", "api.ies.ed.gov"], "not asked: it did not answer earlier in this run", "HTTP 429"))
        # a reading is the whole of what scholarship says only when every index that can be asked now has answered: one made while an index was away, or before a key
        # was set, is made again after a month and not after half a year
        self.assertEqual((W.settled(gave), W.settled({"doaj": 0, "hal": 2, "eric": 0}), W.settled({}), W.settled({n: W.TOO_SHORT for n, _ in W.INDEXES})), (False, True, False, True))
        stamp = lambda days: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - days * 86400))
        entry = lambda days, gave: {"version": W.VERSION, "fingerprint": "f", "verdict": "read", "asked_at": stamp(days), "scholarship_asked": True, "scholarship": gave}
        whole = {"doaj": 0, "hal": 2, "eric": 0}
        with patch.dict("os.environ", {"OPENALEX_API_KEY": ""}):
            self.assertEqual([W.due(entry(31, whole), "f", time.time()), W.due(entry(29, gave), "f", time.time()), W.due(entry(31, gave), "f", time.time())], [False, False, True])
        with patch.dict("os.environ", {"OPENALEX_API_KEY": "a-key-set-later"}):                         # the key came after the reading: the dance is read again within a month
            self.assertEqual((W.askable(), W.due(entry(31, whole), "f", time.time()), W.due(entry(31, dict(whole, openalex=1)), "f", time.time())), (["openalex", "doaj", "hal", "eric"], True, False))
        # when no index answers, nothing of scholarship was asked
        down = common.HttpError(503, "", "https://x")
        (_, answered3, gave3), _, _ = self.ask({"doaj.org": down, "api.archives-ouvertes.fr": down, "api.ies.ed.gov": down})
        self.assertEqual((answered3, sorted(set(gave3.values()))), (False, ["did not answer: HTTP 503", "not asked: it answers only with a key, and none is set"]))

    def test_the_works_found_are_read_as_sources_and_a_sentence_in_the_words_of_its_own_source_holds_nothing(self):
        rec = record(unesco="Abakuá is an initiatory fraternity of men in Cuba. It was there, in 1836, that Abakuá was formed in Regla. " * 3)
        study = {"url": "https://doi.org/10.1000/abakua", "kind": "study", "index": "doaj", "title": "Masked dancers of the Abakuá",
                 "text": "Masked dancers of the Abakuá. The first Abakuá lodge was founded at Regla in 1836, and its masked dancers are the íremes. " * 3}
        with patch.object(W, "wiki_text", side_effect=lambda url, limit: {EN: EN_TEXT, ES: ES_TEXT}[url]), patch.object(W, "book_text", return_value=BOOK_TEXT), patch.object(W, "studies_of", return_value=([study], True, {"doaj": 1, "hal": 0, "eric": 0})):
            sources, lost, answered, gave = W.fetch(rec, set())
        self.assertEqual(([s["kind"] for s in sources], lost, answered, gave["doaj"]), (["encyclopedia", "encyclopedia", "register", "book", "study"], [], True, 1))
        cl, n1 = W.claims(rec), number("abakua", 2, 0)
        found = {"found": [{"statement": n1, "source": "S3", "says": "same", "quote": "It was there, in 1836, that Abakuá was formed in Regla."},                       # the register, in the encyclopedia's own words
                           {"statement": n1, "source": "S5", "says": "same", "quote": "The first Abakuá lodge was founded at Regla in 1836, and its masked dancers are the íremes."},
                           {"statement": number("abakua", 2, 1), "source": "S4", "says": "same", "quote": "The dancers, called iremes, wear a hood and a checked costume."}]}
        probe = TwoModels([found, {"pairs": []}])
        W.read("abakua", rec, cl, sources, [], W.control(cl), probe)
        blocks = [b for b in probe.asked[1]["user"].split("\n") if "STATEMENT:" in b]
        llm = TwoModels([found, {"pairs": [{"pair": n, "says": "otherwise" if "1873" in b else ("part" if "called íremes" in b else "same")} for n, b in enumerate(blocks, 1)]}])
        entry = W.read("abakua", rec, cl, sources, [], W.control(cl), llm)
        first = entry["statements"][0]["said_too"]
        self.assertEqual([(w["kind"], bool(w.get("in_the_same_words"))) for w in first], [("register", True), ("study", False)])
        # a reading keeps, for each work of scholarship it read against, the index it came from and its title: a night's readings can then be read by eye
        self.assertEqual([(r.get("index"), r.get("title")) for r in entry["read_against"]], [(None, None)] * 4 + [("doaj", "Masked dancers of the Abakuá")])
        self.assertEqual((entry["tally"]["in_the_same_words"], entry["tally"]["part"], [(r["statement"], r["why"]) for r in entry["refused"]], "a work of scholarship (its title and abstract)" in llm.asked[0]["user"]), (1, 1, [(1, "part")], True))
        # the comparison by rule: held by the work of scholarship, which says it in its own words; the register's sentence is counted as copied
        s = crossref.said(cl, W.listed(rec), dict(entry, asked_at="2026-12-17T09:00:00Z"), W.fingerprint(rec))
        self.assertEqual((s["held"], [len(f["witnesses"]) for f in s["found"]], [len(f["in_the_same_words"]) for f in s["found"]]), (1, [1], [1]))
        # what the reader copied that is not in the source is written down too, for the eye
        entry, _ = Reading().ask({"found": [{"statement": n1, "source": "S3", "says": "same", "quote": "The first lodge of the Abakua was founded at Regla in the year 1873 by men of the Carabali nation."}]})
        self.assertEqual([(r["statement"], r["why"]) for r in entry["refused"]], [(0, "not in the source word for word")])


class Stage(TemporaryProject):
    def lay(self):
        recs = {"abakua": record(), "one-text": record("one-text", books=False, other=False), "same-enc": record("same-enc", books=False), "review": record("review"), "second-page": record("second-page"), "retired": record("retired"),
                "kolo": record("kolo", code="RS", books=False, claims=[{"text": "The kolo is danced in a ring.", "source": EN, "supported": True}])}
        for slug, rec in recs.items():
            self.save(f"research_results/{slug}.json", rec)
        self.save("pipeline_state/research_index.json", {s: {"status": "researched"} for s in recs})
        self.save("pipeline_state/qc_index.json", {s: {"publish_gate": "review" if s == "review" else "publish"} for s in recs})
        # "second-page" passed the judge and is not shown at the door; "retired" is not at the door at all: neither is read
        self.save("pipeline_state/active_ready.json", {"profiles": {"same-enc": {"state": "active_ready", "missing": []}, "abakua": {"state": "building", "missing": ["picture"]},
                                                                    "kolo": {"state": "story_ready_teaching_withheld", "missing": []}, "one-text": {"state": "building", "missing": ["picture", "story"]},
                                                                    "second-page": {"state": "not_published", "missing": ["published"]}}})
        return recs

    def test_the_dances_a_reading_could_make_held_go_first_and_a_dance_of_one_text_goes_last(self):
        recs = self.lay()
        todo, pool, waiting = W.targets(10)
        # published only; a source of another kind goes before a place on the line; a dance researched from one text goes last: only the index of
        # scholarship can bring something for it, and it does not count among those that wait to be read against what was gathered
        self.assertEqual(([s for s, _ in todo], waiting, sorted(s for s, _, _ in pool)), (["abakua", "same-enc", "kolo", "one-text"], 3, ["abakua", "kolo", "one-text", "same-enc"]))
        self.assertEqual(([s for s, _ in W.targets(1)[0]], [s for s, _ in W.targets(10, only=["kolo"])[0]]), (["abakua"], ["kolo"]))
        stamp = lambda hours: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - hours * 3600))
        fp = W.fingerprint(recs["abakua"])
        due = lambda **e: (self.save("research_witness/abakua.json", dict({"version": W.VERSION, "fingerprint": fp}, **e)), "abakua" in [s for s, _ in W.targets(10)[0]])[1]
        self.assertEqual([due(verdict="read", asked_at=stamp(24)), due(verdict="read", asked_at=stamp(24 * 181)), due(verdict="read", asked_at=stamp(1), fingerprint="older statements"),
                          due(verdict="control_failed", asked_at=stamp(24)), due(verdict="control_failed", asked_at=stamp(24 * 8)), due(verdict="one_reading", asked_at=stamp(1)), due(verdict="failed", asked_at=stamp(7)),
                          due(verdict="read", asked_at=stamp(1), version=0)], [False, True, True, False, True, False, True, True])
        # read on a day the index of scholarship was away: again after a month; nothing to be read against: asked again after two months
        self.assertEqual([due(verdict="read", asked_at=stamp(24 * 29), scholarship_asked=False), due(verdict="read", asked_at=stamp(24 * 31), scholarship_asked=False),
                          due(verdict="nothing_to_read_against", asked_at=stamp(24 * 59)), due(verdict="nothing_to_read_against", asked_at=stamp(24 * 61)), due(verdict="read", asked_at=stamp(1), version=1)],
                         [False, True, False, True, True])
        # a dance asked an hour ago with no second reader is not taken again yet, and is still unread
        self.save("research_witness/abakua.json", {"version": W.VERSION, "fingerprint": fp, "verdict": "one_reading", "asked_at": stamp(1)})
        self.assertEqual((["abakua" in [s for s, _ in W.targets(10)[0]]], W.targets(10)[2]), ([False], 3))
        self.save("research_witness/abakua.json", {"version": W.VERSION, "fingerprint": fp, "verdict": "read", "asked_at": stamp(1)})
        self.assertEqual(W.targets(10)[2], 2)

    def test_a_night_reads_writes_and_counts_and_writes_nothing_when_the_sources_do_not_come(self):
        self.lay()
        n1 = number("abakua", 2, 0)
        found = {"found": [{"statement": n1, "source": "S3", "says": "same", "quote": "The first lodge of the Abakua was founded at Regla in the year 1836 by men of the Carabali nation."}]}
        judged = {"pairs": [{"pair": 1, "says": "same"}, {"pair": 2, "says": "same"}]}
        judged["pairs"][int(__import__("hashlib").sha1(b"abakua/pair").hexdigest()[:6], 16) % 2]["says"] = "otherwise"       # the false pair, wherever it stands
        llm = TwoModels([found, judged, {"found": []}])
        llm.enabled, llm.record = True, lambda rep: None
        texts = {EN: EN_TEXT, ES: ES_TEXT}
        def page(url, limit):
            if "same-enc" in page.now:
                raise common.HttpError(503, "", url)             # tonight this dance's articles do not come
            return texts[url]
        page.now = ""
        def fetch(rec, away=None):
            page.now = rec["slug"]
            return real_fetch(rec, away)
        real_fetch = W.fetch
        with patch.object(W, "LLM", return_value=llm), patch.object(W, "wiki_text", side_effect=page), patch.object(W, "book_text", return_value=BOOK_TEXT), patch.object(W, "fetch", side_effect=fetch), \
                patch.object(W, "studies_of", return_value=([], True, {"doaj": 0, "hal": 0, "eric": 0})) as index, patch.object(common, "log"), patch.object(common, "warn"), patch.object(W, "warn"), patch.object(W, "log"):
            rec = W.run(budget=10)
        c = rec["counters"]
        self.assertEqual((rec["errors"], c["dances_waiting_to_be_read"], c["verdict_read"], c["left_for_a_day_its_sources_answer"], c["sources_that_did_not_come"]), ([], 1, 2, 1, 2))      # counted after the night: one still waits
        self.assertEqual((c["dances_read_so_far"], c["statements_read_so_far"], c["stated_too_by_a_source_of_another_kind_so_far"], c["false_statement_made_by_changing_a_year"], c["false_statement_taken_from_another_dance"]), (2, 3, 1, 1, 1))
        # the dance of one text: the index of scholarship was asked and had nothing that speaks of it. That is written, so that it is not asked every night; no model was asked about it
        self.assertEqual((index.call_count, c["verdict_nothing_to_read_against"], c["dances_the_index_of_scholarship_was_asked_about"], len(llm.asked)), (4, 1, 4, 3))
        self.assertEqual((sorted(__import__("os").listdir("research_witness")), jload("research_witness/abakua.json")["statements"][0]["said_too"][0]["kind"], jload("research_witness/one-text.json")["verdict"],
                          jload("research_witness/abakua.json")["scholarship_asked"], jload("research_witness/abakua.json")["scholarship"], c["dances_doaj_answered_for"], c["works_read_from_hal"]),
                         (["abakua.json", "kolo.json", "one-text.json"], "book", "nothing_to_read_against", True, {"doaj": 0, "hal": 0, "eric": 0}, 4, 0))
        # the comparison by rule: held by a source of another kind; the rest on one source; the dance of one text is counted as such
        self.save("public/catalog/d/abakua.json", {"slug": "abakua", "name": "Abakuá", "state": "building"})
        self.save("public/catalog/d/one-text.json", {"slug": "one-text", "name": "One", "state": "story_ready_teaching_withheld"})
        self.save("public/catalog/d/same-enc.json", {"slug": "same-enc", "name": "Same", "state": "active_ready"})
        self.save("public/catalog/d/review.json", {"slug": "review", "name": "Review", "state": "not_published"})
        with patch.object(common, "log"):
            cr = crossref.run()
        k = cr["counters"]
        self.assertEqual((k["statements_the_profiles_make_in_words"], k["statements_held_by_a_second_source_of_another_kind"], k["statements_on_one_source"], k["dances_read_for_a_second_witness"],
                          k["dances_waiting_to_be_read_for_one"], k["dances_researched_from_one_text"]), (6, 1, 5, 1, 1, 1))
        said = jload("public/catalog/crossref.json")["dances"]
        self.assertEqual((said["abakua"]["said"]["found"][0]["held"], said["abakua"]["said"]["found"][0]["witnesses"][0]["kind"], said["one-text"]["said"]["waits"][:24], "review" in said), (True, "book", "nothing was gathered to ", False))
        # and the machine's own account says it, marked weak while most statements stand on one source
        self.save("pipeline_state/runs.json", [cr, rec])
        m = returns.measure(".")["stages"]
        self.assertTrue(m["crossref"]["weak"])
        self.assertTrue(m["witness"]["weak"] is False and m["witness"]["says"].startswith("2 dances are read against the other sources gathered for them and 1 wait"))
        self.assertIn("of 6 statements the profiles make in words, 1 are held by a second source of another kind in its own words, 0 more are said by another kind of source in the same words", m["crossref"]["says"])

    def test_with_the_engine_off_nothing_is_fetched_or_asked(self):
        self.lay()
        llm = TwoModels([])
        llm.enabled = False
        with patch.object(W, "LLM", return_value=llm), patch.object(W, "fetch", side_effect=AssertionError("no network when off")), patch.object(W, "studies_of", side_effect=AssertionError("no index when off")), patch.object(common, "log"):
            rec = W.run(budget=5)
        self.assertEqual((rec["counters"], llm.asked), ({"engine_off": 1}, []))


class TheRule(unittest.TestCase):
    def test_held_needs_a_source_of_another_kind_and_dissent_is_counted_against_it(self):
        rec = record()
        cl, src, fp = W.claims(rec), W.listed(rec), W.fingerprint(rec)
        w = lambda kind, same: {"source": BOOK if kind == "book" else ES, "kind": kind, "the_same_encyclopedia": same, "quote": "q" * 400}
        reading = lambda a, b: {"version": W.VERSION, "verdict": "read", "fingerprint": fp, "asked_at": "2026-12-17T05:00:00Z",
                                "statements": [dict({"text": cl[0]["text"], "stands_on": EN, "said_too": [], "said_otherwise": []}, **a), dict({"text": cl[1]["text"], "stands_on": EN, "said_too": [], "said_otherwise": []}, **b)]}
        s = crossref.said(cl, src, reading({"said_too": [w("book", False)]}, {"said_too": [w("encyclopedia", True)]}), fp)
        self.assertEqual((s["statements"], s["held"], s["the_same_encyclopedia_says_it_too"], s["on_one_source"], s["read_on"], [f["held"] for f in s["found"]], len(s["found"][0]["witnesses"][0]["quote"])), (2, 1, 1, 0, "2026-12-17", [True, False], 240))
        # another kind of source that says it in the words of the statement's own source: one was copied from the other. Counted on its own; it holds nothing
        # (atlas_daily 131: the two statements that came out as held by the heritage register were the register's own sentences in the encyclopedia)
        s = crossref.said(cl, src, reading({"said_too": [dict(w("book", False), in_the_same_words=True)]}, {"said_too": [dict(w("book", False), in_the_same_words=True), w("encyclopedia", True)]}), fp)
        self.assertEqual((s["held"], s["another_kind_says_it_in_the_same_words"], s["the_same_encyclopedia_says_it_too"], s["on_one_source"], [f["held"] for f in s["found"]], len(s["found"][0]["in_the_same_words"])), (0, 2, 0, 0, [False, False], 1))
        s = crossref.said(cl, src, reading({"said_too": [dict(w("book", False), in_the_same_words=True), w("book", False)]}, {}), fp)
        self.assertEqual((s["held"], s["another_kind_says_it_in_the_same_words"]), (1, 0))                # a second source in its own words holds it, whatever else copies
        # one source of another kind against one that says otherwise: two agree (its own and the book) and one dissents, it is held and the dissent is named
        s = crossref.said(cl, src, reading({"said_too": [w("book", False)], "said_otherwise": [w("encyclopedia", True)]}, {"said_otherwise": [w("book", False)]}), fp)
        self.assertEqual((s["held"], s["a_source_says_otherwise"], s["on_one_source"], [bool(f["say_otherwise"]) for f in s["found"]]), (1, 2, 1, [True, True]))
        s = crossref.said(cl, src, reading({"said_too": [w("book", False)], "said_otherwise": [w("encyclopedia", True), w("book", False)]}, {}), fp)
        self.assertEqual(s["held"], 0)                                   # two agree and two say otherwise: nothing is held
        # a reading of older statements, a reading thrown away and no reading are all "waits"
        for r in (None, dict(reading({}, {}), fingerprint="older"), dict(reading({}, {}), verdict="control_failed"), dict(reading({}, {}), version=0)):
            self.assertEqual(crossref.said(cl, src, r, fp)["waits"], "to be read against the other sources gathered for it")
        alone = record(books=False, other=False)
        self.assertTrue(crossref.said(W.claims(alone), W.listed(alone), None, W.fingerprint(alone))["waits"].startswith("nothing was gathered to read it against"))

    def test_the_stage_runs_in_the_night_before_the_comparison_by_rule(self):
        self.assertLess(runner.DAILY.index("witness"), runner.DAILY.index("crossref"))
        self.assertEqual(runner.stages_of("witness,crossref"), ["witness", "crossref"])


if __name__ == "__main__":
    unittest.main()
