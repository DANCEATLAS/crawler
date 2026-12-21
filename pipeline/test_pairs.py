"""Offline checks for the reader of pairs (20 December 2026): what two kinds of source say of one subject of a dance, read
side by side by two models without the dance's name; a rule on the words a reader copies; an examination of a hundred
pairs with known answers as its gate; a known pair and a control in every batch."""
import os
import re
import unittest

from . import dossier as D
from . import pairs as P
from . import returns
from .common import jload
from .test_foundation import TemporaryProject

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = "2026-12-20"


def record(**movement):
    return {"name": "Kolo", "profile": {"aliases": ["Kolo dance"],
                                        "sections": {"costume_and_setting": "The Kolo is danced in embroidered vests and wide red sashes.", "occasions_and_meaning": "Not described in sources."},
                                        "teaching": {"basic_steps": ["Step right, close left, step right: counted 1, 2, 3."]}, "music_profile": {"instruments": ["accordion", "tamburica"]},
                                        "movement_profile": dict({"formation_and_space": "Danced in a closed circle that travels to the right, hands held low.", "partnering": "none"}, **movement)}}


def film(told=False, n="1", **seen):
    return {"status": "ok", "slug": "kolo", "youtube_id": "f" + n, "identity_card": told or None,
            "observation": dict({"formation_and_space": "A circle of twelve dancers travelling to the right, hands joined.", "partnering": "none",
                                 "costume_and_props": "White shirts, embroidered vests, red sashes.", "footwork": "Small quick steps to the side, closing the feet on the third count.",
                                 "music_heard": {"instruments": ["accordion", "drum"]}}, **seen)}


def lesson(channel="A teacher", n="1", **taught):
    return {"status": "ok", "slug": "kolo", "youtube_id": "l" + n, "channel": channel,
            "extraction": dict({"steps_taught": [{"name": "basic", "description": "step to the right, close the left foot, step again"}], "common_mistakes": ["Looking down at the feet while travelling."]}, **taught)}


def parse(user):
    """The pairs of one question, read back from its text: [{pair, subject, a, b}]."""
    return [{"pair": int(n), "subject": s, "a": a, "b": b}
            for n, s, a, b in re.findall(r"PAIR (\d+)\. SUBJECT: (.*)\nA \(from [^)]*\): (.*)\nB \(from [^)]*\): (.*)", user)]


def two_words(text):
    return " ".join(text.split()[:2])


def copied(p, verdict):
    """The words a stand-in reader copies: for a 'same', one word the two texts share when they share one (a specific
    'same' has to: the rule of 21 December); else the first two words of each."""
    if verdict == "same":
        for x in sorted(P._words(p["a"])):
            for y in sorted(P._words(p["b"])):
                if P._one_word(x, y):
                    return x, y
    return two_words(p["a"]), two_words(p["b"])


class Readers:
    """Two models, each answering by a rule the test gives. A third name writes profiles and is never asked."""
    enabled = True
    pace_seconds = 0

    def __init__(self, first, second=None, names=("lite-a", "lite-b")):
        self.rules, self.names, self.last_model, self.asked = {names[0]: first, names[-1]: second or first}, names, None, []

    def gemini_models(self, strong=False):
        return ["flash-writer"] + list(self.names)

    def askable(self, avoid=None, **_):
        return [m for m in dict.fromkeys(self.names) if m not in (avoid or ())]

    def json(self, system, user, avoid=None, **_):
        free = self.askable(avoid=avoid)
        self.last_model = free[0] if free else None
        if not free:
            return None
        self.asked.append((self.last_model, avoid, user))
        return {"pairs": self.rules[self.last_model](parse(user))}

    def record(self, rep):
        pass


def stays_same(x):
    """Would a stand-in reader's 'same' of this pair stand as specific under the rule of the shared word?"""
    a, b = copied(x, "same")
    return P.verdict_of({"verdict": "same", "a_words": a, "b_words": b}) == "same"


def by_the_book(exam, default="apart"):
    """A reader that gives every pair of the examination its answer, and `default` to any other pair."""
    known = {(x["a"], x["b"]): (x["answer"], x.get("weight") or "specific") for x in exam["pairs"]}
    def rule(pairs):
        out = []
        for p in pairs:
            v, w = known.get((p["a"], p["b"]), (default, "specific"))
            aw, bw = copied(p, v) if v in ("same", "otherwise") else ("", "")
            out.append({"pair": p["pair"], "verdict": v, "weight": w if v == "same" else "", "a_words": aw, "b_words": bw})
        return out
    return rule


def always(verdict, weight="specific"):
    return lambda pairs: [{"pair": p["pair"], "verdict": verdict, "weight": weight if verdict == "same" else "", "a_words": copied(p, verdict)[0], "b_words": copied(p, verdict)[1]} for p in pairs]


class WhatEachKindSays(unittest.TestCase):
    def test_the_profile_speaks_where_it_says_something_and_a_placeholder_is_not_a_statement(self):
        by = P.texts(record())
        self.assertEqual(sorted(by), ["dress", "formation", "instruments", "steps"])
        self.assertEqual(by["instruments"], [("words", "profile", "accordion, tamburica")])
        self.assertIn("Basic steps: Step right", by["steps"][0][2])
        self.assertNotIn("occasion", by)                                   # "Not described in sources."
        self.assertNotIn("partnering", by)                                 # "none" alone is too short to set beside anything

    def test_a_film_read_by_the_name_alone_speaks_and_a_film_whose_reader_was_told_does_not(self):
        blind, told = P.texts(record(), shows=[film()]), P.texts(record(), shows=[film(told=True)])
        self.assertEqual([k for k, _, _ in blind["formation"]], ["words", "film"])
        self.assertEqual(blind["instruments"][1], ("film", "film:f1", "accordion, drum"))
        self.assertEqual([k for k, _, _ in told["formation"]], ["words"])
        self.assertEqual(len(P.texts(record(), shows=[film(n="1"), film(n="2"), film(n="3")])["formation"]), 3)     # the profile and two films, never a third

    def test_two_lessons_of_one_channel_are_one_teacher_and_a_long_text_is_cut_at_a_sentence(self):
        by = P.texts(record(), lessons=[lesson(n="1"), lesson(n="2"), lesson("Another teacher", n="3"), lesson("A third", n="4")])
        self.assertEqual([w for k, w, _ in by["steps"] if k == "lesson"], ["lesson:l1", "lesson:l3"])
        self.assertEqual([k for k, _, _ in by["mistakes"]], ["lesson", "lesson"])
        long = " ".join(["One sentence of the profile about the formation."] * 40)
        cut = P.texts(record(formation_and_space=long))["formation"][0][2]
        self.assertLessEqual(len(cut.split()), P.MAX_WORDS)
        self.assertTrue(cut.endswith("."))

    def test_the_names_of_the_dance_are_taken_out_of_both_texts(self):
        self.assertEqual(P.mask("The Kolo is a circle dance; kolo dance steps; Kolobok is not it", ["Kolo", "Kolo dance"]), "the dance is a circle dance; the dance steps; Kolobok is not it")
        self.assertEqual(P.mask("The jig of the isle", ["jig"]), "The jig of the isle")                       # three letters: left, it would take out ordinary words

    def test_the_pairs_of_a_dance_are_the_profile_beside_each_other_kind_and_a_lesson_beside_a_film_for_the_steps(self):
        by = P.texts(record(), lessons=[lesson()], shows=[film()])
        ps = P.pairs_of(by, ["Kolo"])
        self.assertEqual(sorted((p["subject"], p["a_kind"], p["b_kind"]) for p in ps),
                         [("dress", "words", "film"), ("formation", "words", "film"), ("instruments", "words", "film"), ("steps", "lesson", "film"), ("steps", "words", "film"), ("steps", "words", "lesson")])
        dress = next(p for p in ps if p["subject"] == "dress")
        self.assertEqual((dress["key"], dress["a"]), ("dress|profile|film:f1", "the dance is danced in embroidered vests and wide red sashes."))
        other = next(p for p in P.pairs_of(P.texts(record(), shows=[film(costume_and_props="Black suits and bow ties for every dancer.")]), ["Kolo"]) if p["subject"] == "dress")
        self.assertNotEqual(dress["sha"], other["sha"])                    # another text is another pair to read


class ARuleOnWhatAReaderCopies(unittest.TestCase):
    PAIR = {"subject": "formation", "a_kind": "words", "b_kind": "film", "a": "Danced in a closed circle that travels to the right.", "b": "A circle of twelve dancers travelling to the right."}

    def test_the_question_names_no_dance_and_tells_the_reader_what_each_text_is(self):
        q = P.question([self.PAIR])
        self.assertIn("PAIR 1. SUBJECT: the formation and the use of space", q)
        self.assertIn("A (from written texts about the dance): Danced in a closed circle", q)
        self.assertIn("B (from what a machine wrote down of one film of the dance being danced): A circle of twelve", q)
        self.assertIn("Do not guess which dance it is", P.READ)
        self.assertEqual(parse(q)[0]["b"], self.PAIR["b"])

    def test_a_same_whose_words_do_not_stand_in_the_texts_is_no_reading(self):
        said = lambda **kw: P.reading({"pairs": [dict({"pair": 1}, **kw)]}, [self.PAIR])[0]
        self.assertEqual(said(verdict="same", weight="specific", a_words="a closed circle", b_words="A circle of twelve")["verdict"], "same")
        self.assertEqual(said(verdict="Same", weight=" Specific", a_words="CLOSED CIRCLE,", b_words="circle of twelve dancers")["verdict"], "same")   # letter case and punctuation aside
        # a 'same' carries a weight; one that is general, or given no weight, is written 'general': the doubt goes to the weaker claim
        self.assertEqual(said(verdict="same", weight="general", a_words="a closed circle", b_words="A circle of twelve")["verdict"], "general")
        self.assertEqual(said(verdict="same", a_words="a closed circle", b_words="A circle of twelve"), {"verdict": "general", "a_words": "a closed circle", "b_words": "A circle of twelve"})
        self.assertEqual(said(verdict="otherwise", weight="specific", a_words="a closed circle", b_words="A circle of twelve")["verdict"], "otherwise")   # a weight is of a 'same' only
        self.assertIsNone(said(verdict="same", a_words="a closed circle", b_words="two straight lines")["verdict"])                  # not in B
        self.assertIsNone(said(verdict="otherwise", a_words="", b_words="A circle")["verdict"])
        self.assertEqual(said(verdict="apart"), {"verdict": "apart"})                                                                # no words are asked of a doubt
        # a reading that is refused is kept with what the reader copied, for a session to read
        self.assertEqual(said(verdict="same", weight="specific", a_words="closed circle, to the right", b_words="A circle"),
                         {"verdict": None, "why": "the words it copied do not stand in the texts", "said": "same", "a_words": "closed circle, to the right", "b_words": "A circle"})
        self.assertIsNone(said(verdict="identical", a_words="a closed circle", b_words="A circle"))                                   # not one of the four
        self.assertEqual(P.reading(None, [self.PAIR]), [None])
        self.assertEqual(P.reading({"pairs": [{"pair": 7, "verdict": "same"}, {"pair": "x"}, "junk"]}, [self.PAIR]), [None])

    def test_a_same_is_specific_only_when_the_two_copied_phrases_share_a_word(self):
        """21 December: of the 9 pairs of the library both models called 'same' and specific, 3 set side by side phrases that do not say one thing."""
        v = lambda a, b: P.verdict_of({"verdict": "same", "a_words": a, "b_words": b})
        self.assertEqual(v("rapidly flex and release the knees", "Oscillating hips alternating sides"), "general")
        self.assertEqual(v("Vigorous leg kicks", "Hop on one foot while lifting the other knee"), "general")
        self.assertEqual(v("Open cortege procession advancing forward", "moves in a line, side by side"), "general")
        self.assertEqual(v("Pas simples (ss): Two steps taken in sequence", "pas simple: stepping on one and four"), "same")       # an ending aside
        self.assertEqual((v("top hats", "top hat"), v("bandoneon", "bandoneon"), v("manipulate the large skirt", "holding and manipulating skirts")), ("same", "same", "same"))
        self.assertEqual(v("the dancers move", "dancers moving in steps"), "general")                                             # words every text about a dance has are no shared word
        # a phrase in another language shares no word and may say the same thing: no rule here compares the two, and the readers' weight stands
        self.assertEqual((v("look down", "no mires al suelo"), v("Avoid rigid knees", "relajar las rodillas"), v("the closed circle", "\u043a\u0440\u0443\u0433")), ("same", "same", "same"))
        # the rule is of a 'same' only, and it is applied where two readings are settled: readings kept from before it are settled again by it
        self.assertEqual(P.verdict_of({"verdict": "otherwise", "a_words": "men only", "b_words": "Mixed couples"}), "otherwise")
        self.assertEqual((P.verdict_of({"verdict": "general", "a_words": "x", "b_words": "y"}), P.verdict_of({"verdict": None, "why": "w"}), P.verdict_of(None)), ("general", None, None))
        one, other = {"verdict": "same", "a_words": "white handkerchief", "b_words": "white handkerchiefs"}, {"verdict": "same", "a_words": "flowered dresses", "b_words": "floral skirt"}
        self.assertEqual((P.settle(one, one), P.settle(one, other), P.settle(other, {"verdict": "cannot"})), ("same", "general", "cannot"))

    def test_a_verdict_stands_only_when_both_readers_gave_it(self):
        v = lambda x: dict({"verdict": x}, **({"a_words": "a closed circle", "b_words": "A circle of twelve"} if x == "same" else {}))
        self.assertEqual(P.settle(v("same"), v("same")), "same")
        self.assertEqual(P.settle(v("same"), v("apart")), "differed")
        self.assertEqual(P.settle(v("otherwise"), v("same")), "differed")
        self.assertEqual(P.settle(v("apart"), v("cannot")), "cannot")                    # both say nothing is confirmed and nothing conflicts
        self.assertEqual(P.settle(v("same"), v("general")), "general")                   # both say the texts agree; not both say on a specific thing
        self.assertEqual(P.settle(v("general"), v("general")), "general")
        self.assertEqual((P.settle(v("general"), v("cannot")), P.settle(v("apart"), v("general"))), ("cannot", "cannot"))     # nothing specific is confirmed
        self.assertEqual(P.settle(v("general"), v("otherwise")), "differed")
        self.assertEqual(P.settle(v("same"), None), "one_reading")
        self.assertEqual(P.settle({"verdict": None, "why": "words"}, v("same")), "one_reading")
        self.assertEqual(P.settle(None, None), "unread")

    def test_the_second_reader_is_not_the_first_and_neither_writes_profiles(self):
        llm = Readers(always("same"), always("apart"))
        verdicts, readings, models = P.ask(llm, [dict(self.PAIR)])
        self.assertEqual((verdicts, models), (["differed"], ("lite-a", "lite-b")))
        self.assertEqual([(m, sorted(avoid)) for m, avoid, _ in llm.asked], [("lite-a", ["flash-writer"]), ("lite-b", ["flash-writer", "lite-a"])])
        alone = Readers(always("same"), names=("lite-a",))
        self.assertEqual(P.ask(alone, [dict(self.PAIR)])[0], ["one_reading"])           # no second model: nothing stands


class TheExamination(unittest.TestCase):
    def setUp(self):
        self.exam = jload(os.path.join(ROOT, P.EXAM_FILE))
        self.items = self.exam["pairs"]

    def test_the_file_kept_by_hand_can_be_used(self):
        self.assertEqual(P.problems(self.exam), [])
        self.assertEqual(len(self.items), 104)
        by = {v: sum(1 for x in self.items if x["answer"] == v) for v in P.VERDICTS}
        self.assertEqual(sum(by.values()), 104)
        self.assertTrue(all(n >= 10 for n in by.values()), by)
        drawn = [x for x in self.items if x["id"].startswith("n")]
        dances = {}
        for x in drawn:
            dances.setdefault(x["dance"], []).append(x["subject"])
        self.assertEqual((len(drawn), len(dances), {len(v) for v in dances.values()}), (80, 20, {4}))
        self.assertTrue(all(len(set(v)) == 4 for v in dances.values()))                  # a subject not twice in one dance
        self.assertEqual({k: sum(1 for x in drawn if x["drawn_as"] == k) for k in {x["drawn_as"] for x in drawn}},
                         {"well documented": 20, "thinly documented": 20, "a disputed origin": 20, "regional variants": 20})

    def test_a_twin_is_its_pair_with_another_b_and_its_answer_is_otherwise(self):
        by = {x["id"]: x for x in self.items}
        twins = [x for x in self.items if x.get("twin_of")]
        self.assertEqual(len(twins), 10)
        for t in twins:
            o = by[t["twin_of"]]
            self.assertEqual((t["a"], t["subject"], o["answer"], t["answer"]), (o["a"], o["subject"], "same", "otherwise"))
            self.assertNotEqual(t["b"], o["b"])
        for b in P.batches(self.items):
            ids = {x["id"] for x in b}
            self.assertFalse([x["id"] for x in b if x.get("twin_of") in ids])            # a reader never sees a pair and its twin in one question
        self.assertEqual(sorted(x["id"] for b in P.batches(self.items) for x in b), sorted(by))

    def test_no_pair_names_its_dance(self):
        for x in self.items:
            word = x["dance"] if "-" not in x["dance"] else None
            if word and len(word) >= 5:
                self.assertNotIn(word, (x["a"] + " " + x["b"]).lower(), x["id"])

    def test_no_example_of_the_question_is_a_text_of_the_examination(self):
        examples = re.findall(r"A: (.*?)\. B: (.*?)\. -> ", P.READ)
        self.assertEqual(len(examples), 13)
        texts = {t.strip().strip(".").lower() for x in self.items for t in (x["a"], x["b"])}
        for a, b in examples:
            self.assertNotIn(a.lower(), texts)
            self.assertNotIn(b.lower(), texts)                                            # a reader taught the examination's own pairs is not examined by them

    def test_the_file_says_what_cannot_be_said_of_it(self):
        self.assertIn("one mind of one maker", self.exam["judged_by"])
        self.assertIn("none was set aside after being read", " ".join(self.exam["how_the_pairs_were_drawn"]))

    def test_problems_are_found_in_a_file_that_cannot_be_used(self):
        short = dict(self.exam, pairs=self.items[:99])
        self.assertTrue(any("fewer than a hundred" in p for p in P.problems(short)))
        wrong = dict(self.exam, pairs=[dict(self.items[0], answer="yes")] + self.items[1:])
        self.assertTrue(any("not one of the four" in p for p in P.problems(wrong)))
        orphan = dict(self.exam, pairs=[dict(x, twin_of="n99x") if x.get("twin_of") else x for x in self.items])
        self.assertTrue(any("its twin is not in the file" in p for p in P.problems(orphan)))
        self.assertTrue(any("fewer than ten" in p for p in P.problems(dict(self.exam, pairs=[dict(x, answer="same", **({"or": None} if x.get("or") == "same" else {})) for x in self.items]))))

    def test_a_false_yes_is_counted_only_where_no_careful_reader_may_say_same(self):
        perfect = {x["id"]: ("general" if x["answer"] == "same" and x.get("weight") == "general" else x["answer"]) for x in self.items}
        s = P.score(self.items, perfect)
        self.assertEqual((s["false_yes"], s["false_no"], s["yes_found"], s["of_pairs_that_are_same"], s["yes_missed"], s["conflicts_found"], s["passed"]), (0, 0, 44, 44, 0, 11, True))
        self.assertEqual((s["of_pairs_that_are_not_same"], s["right_doubt"], s["of_pairs_where_doubt_is_right"]), (56, 49, 49))
        # the 'same' that have to be found are those a session did not judge general: 16 specific and 10 left without a weight
        self.assertEqual((s["firm_yes_found"], s["of_pairs_that_are_same_and_not_general"], s["of_pairs_that_agree_in_general_words"], s["of_pairs_that_agree_on_a_specific_thing"]), (26, 26, 22, 16))
        self.assertEqual((s["general_called_specific"], s["specific_found"], s["specific_called_general"], s["weighs"]), (0, 16, 0, True))
        # the second verdict the session held defensible is not a mistake: 'same' where the file says "or": "same"
        lenient = dict(perfect, **{x["id"]: x["or"] for x in self.items if x.get("or")})
        self.assertEqual((P.score(self.items, lenient)["false_yes"], P.score(self.items, lenient)["false_no"]), (0, 0))
        yes_to_all = P.score(self.items, {x["id"]: "same" for x in self.items})
        self.assertEqual((yes_to_all["false_yes"], yes_to_all["passed"]), (56, False))
        # three false yes of 56 is past the mark of five in a hundred
        three = dict(perfect, **{i: "same" for i in [x["id"] for x in self.items if "same" not in P.right(x)][:3]})
        self.assertEqual((P.score(self.items, three)["false_yes"], P.score(self.items, three)["passed"]), (3, False))
        two = dict(perfect, **{i: "same" for i in [x["id"] for x in self.items if "same" not in P.right(x)][:2]})
        self.assertTrue(P.score(self.items, two)["passed"])
        # a reader that doubts everything makes no false yes and finds nothing: it does not pass
        doubt = P.score(self.items, {x["id"]: "cannot" for x in self.items})
        self.assertEqual((doubt["false_yes"], doubt["yes_found"], doubt["passed"]), (0, 0, False))

    def test_the_weight_of_a_same_is_counted_by_itself_and_does_not_close_the_gate(self):
        """21 December: the second version called 12 of 22 pairs that agree in general words only 'same'; and 3 of its first 10 controls."""
        key = {x["id"]: x["answer"] for x in self.items}
        # a reader that calls every agreement specific: it passes, and it does not weigh
        loud = P.score(self.items, key)
        self.assertEqual((loud["passed"], loud["weighs"], loud["general_called_specific"], loud["of_pairs_that_agree_in_general_words"]), (True, False, 18, 22))
        # four of twenty-two is within the mark of one in five; five is past it
        careful = lambda n: dict({x["id"]: ("general" if x["answer"] == "same" and x.get("weight") == "general" else x["answer"]) for x in self.items},
                                 **{i: "same" for i in [x["id"] for x in self.items if x["answer"] == "same" and x.get("weight") == "general"][:n]})
        self.assertEqual((P.score(self.items, careful(4))["weighs"], P.score(self.items, careful(5))["weighs"]), (True, False))
        # a reader that calls every agreement general claims nothing of any dance: no false yes, and it does not pass
        quiet = P.score(self.items, {i: ("general" if v == "same" else v) for i, v in key.items()})
        self.assertEqual((quiet["false_yes"], quiet["firm_yes_found"], quiet["specific_called_general"], quiet["passed"]), (0, 10, 16, False))
        # a 'general' where 'same' may not be said is not a false yes; it is counted for a session to see
        vague = P.score(self.items, dict(careful(0), **{i: "general" for i in [x["id"] for x in self.items if "same" not in P.right(x)][:6]}))
        self.assertEqual((vague["false_yes"], vague["general_where_same_may_not_be_said"], vague["passed"]), (0, 6, True))
        # the four pairs added on 21 December: neither 'same' nor 'otherwise' may be said of any
        added = [x for x in self.items if x["id"].startswith("e")]
        self.assertEqual((len(added), {v for x in added for v in P.right(x)}), (4, {"apart", "cannot"}))
        self.assertTrue(any("a weight that is not one of the two" in p for p in P.problems(dict(self.exam, pairs=[dict(added[0], weight="general")] + self.items))))

    def test_the_reader_takes_the_examination_and_its_misses_are_written(self):
        good = P.examine(Readers(by_the_book(self.exam)), self.exam, DAY)
        self.assertEqual((good["passed"], good["models"], good["together"]["false_yes"], good["got_wrong"], good["version"], good["on"]), (True, ["lite-a", "lite-b"], 0, [], P.VERSION, DAY))
        self.assertEqual((good["weighs"], good["rules"], good["said"]["n44"], good["said"]["n48"]), (True, P.RULES, ["general", "general", "general"], ["same", "same", "same"]))
        # what the rule of the shared word costs: one pair a session judged specific whose two texts say it in other words (a lion's head dancer and tail dancer; two dancers in each costume)
        self.assertEqual(good["weighed_otherwise"], [{"id": "n73", "subject": "partnering", "judged": "specific", "said": "general", "first": "general", "second": "general"}])
        bad = P.examine(Readers(always("same")), self.exam, DAY)
        loud = sum(1 for x in self.items if "same" not in P.right(x) and stays_same(x))      # where the two texts share no word, even this reader's 'same' is written general
        self.assertEqual((bad["passed"], bad["weighs"], bad["together"]["false_yes"], loud > 20), (False, False, loud, True))
        self.assertEqual({(w["judged"], w["said"]) for w in bad["weighed_otherwise"]}, {("general", "specific"), ("specific", "general")})
        self.assertIn({"id": "n03", "subject": "formation", "judged": "general", "said": "specific", "first": "same", "second": "same"}, bad["weighed_otherwise"])
        self.assertEqual({w["said"] for w in bad["got_wrong"]}, {"same", "general"})         # a conflict it called 'general' is a miss too
        # one model says yes to everything and the other reads well: they differ, nothing false stands, and nothing is found either
        mixed = P.examine(Readers(always("same"), by_the_book(self.exam)), self.exam, DAY)
        self.assertEqual((mixed["together"]["false_yes"], mixed["first_reader_alone"]["false_yes"], mixed["second_reader_alone"]["false_yes"]), (0, loud, 0))
        self.assertEqual(mixed["together"]["yes_found"], 44)                             # where both say 'same' it stands
        # every pair is kept with the verdict that stands and what each reader said: a first run is read by eye from this
        self.assertEqual((len(mixed["said"]), mixed["said"]["n13"]), (104, ["differed", "same", "cannot"]))
        self.assertEqual(good["said"]["t01"], ["otherwise", "otherwise", "otherwise"])
        # a single model cannot pass: nothing it says is confirmed by another. What it read is kept
        alone = Readers(by_the_book(self.exam), names=("lite-a",))
        one = P.examine(alone, self.exam, DAY)
        self.assertEqual((one["passed"], one["weighs"], one["complete"], len(alone.asked), one["together"]["read_by_one_reader_only"], one["batches_with_two_readings"], one["batches"]), (False, False, False, 21, 104, 0, 21))
        self.assertEqual(P.due_for_examination(one, DAY, self.exam), "the examination is not finished: 0 of 21 batches have two readings")

    def test_the_examination_is_taken_in_sittings_and_every_reading_is_kept(self):
        # the first sitting: one model has no questions left; the other reads all hundred pairs
        first = P.examine(Readers(by_the_book(self.exam), names=("lite-a",)), self.exam, "2026-12-20")
        self.assertTrue(P.resumable(first, "2026-12-21", self.exam))
        # the second sitting, a day later: only the model that has not read is asked, and only once for each batch
        both = Readers(by_the_book(self.exam))
        second = P.examine(both, self.exam, "2026-12-21", first)
        self.assertEqual(({m for m, _, _ in both.asked}, len(both.asked)), ({"lite-b"}, 21))
        self.assertEqual((second["complete"], second["passed"], second["sittings"], second["began"], second["on"], second["models"], second["questions_asked_at_this_sitting"]),
                         (True, True, 2, "2026-12-20", "2026-12-21", ["lite-a", "lite-b"], 21))
        self.assertEqual((second["together"]["false_yes"], second["together"]["yes_found"], second["by_model"]["lite-b"]["yes_found"]), (0, 44, 44))
        self.assertIsNone(P.due_for_examination(second, "2026-12-21", self.exam))        # it stands
        self.assertFalse(P.resumable(second, "2026-12-21", self.exam))                    # and a finished examination is not gone on with
        # a third sitting that would begin again asks nothing of what stands
        again = Readers(by_the_book(self.exam))
        P.examine(again, self.exam, "2026-12-21", dict(second, complete=False))
        self.assertEqual(again.asked, [])
        # half-way: a sitting that got through seven batches before the models fell silent
        half = dict(first, readings={k: (v if int(k) < 7 else {}) for k, v in first["readings"].items()})
        third = Readers(by_the_book(self.exam))
        got = P.examine(third, self.exam, "2026-12-21", half)
        self.assertEqual((len(third.asked), got["complete"]), (7 + 14 * 2, True))        # one reading for seven batches, two for fourteen

    def test_when_a_rule_changes_the_examination_is_counted_again_from_its_readings_and_nothing_is_asked(self):
        done = P.examine(Readers(by_the_book(self.exam)), self.exam, "2026-12-21")
        self.assertIsNone(P.due_for_examination(done, "2026-12-21", self.exam))
        old = dict(done, rules=P.RULES - 1)
        self.assertEqual(P.due_for_examination(old, "2026-12-25", self.exam), "the rules that settle a reading changed: it is counted again from the readings that are kept")
        self.assertEqual((P.may_be_counted_again(old, self.exam), P.may_be_counted_again(done, self.exam), P.may_be_counted_again(dict(old, complete=False), self.exam),
                          P.may_be_counted_again(dict(old, version=P.VERSION - 1), self.exam)), (True, False, False, False))
        nobody = Readers(by_the_book(self.exam))
        again = P.examine(nobody, self.exam, "2026-12-25", old)
        self.assertEqual((nobody.asked, again["questions_asked_at_this_sitting"], again["rules"], again["passed"], again["readings"] == done["readings"]), ([], 0, P.RULES, True, True))

    def test_a_sitting_stops_when_no_model_answers_and_what_was_read_is_not_lost(self):
        class Nobody:
            pace_seconds = 0
            enabled, last_model = True, None
            def gemini_models(self, strong=False): return []
            def askable(self, avoid=None, **_): return []
            def json(self, *a, **k): return None
        first = P.examine(Readers(by_the_book(self.exam), names=("lite-a",)), self.exam, DAY)
        silent = P.examine(Nobody(), self.exam, DAY, first)
        self.assertEqual((silent["stopped"], silent["questions_asked_at_this_sitting"], silent["complete"]), ("no model gave a reading of 3 batches in a row: the rest was not asked at this sitting", 0, False))
        self.assertEqual(silent["readings"], first["readings"])                           # nothing read before was thrown away
        self.assertEqual(silent["together"]["read_by_one_reader_only"], 104)

    def test_readings_are_kept_only_for_the_same_question_and_the_same_texts(self):
        first = P.examine(Readers(by_the_book(self.exam), names=("lite-a",)), self.exam, DAY)
        other_texts = dict(self.exam, pairs=[dict(self.items[0], b=self.items[0]["b"] + " And a drum.")] + self.items[1:])
        self.assertFalse(P.resumable(first, DAY, other_texts))
        self.assertEqual(P.due_for_examination(first, DAY, other_texts), "the texts of the examination are not the ones that were read")
        self.assertFalse(P.resumable(first, "2026-12-30", self.exam))                    # begun more than a week ago: begun again
        self.assertFalse(P.resumable(dict(first, version=P.VERSION + 1), DAY, self.exam))
        self.assertFalse(P.resumable({}, DAY, self.exam))
        # an answer a session corrects in the file changes the score of the readings, not the readings
        corrected = dict(self.exam, pairs=[dict(self.items[0], answer="cannot" if self.items[0]["answer"] != "cannot" else "apart")] + self.items[1:])
        self.assertEqual(P.fingerprint(corrected), P.fingerprint(self.exam))
        self.assertTrue(P.resumable(first, DAY, corrected))

    def test_when_the_examination_is_due(self):
        ok = {"version": P.VERSION, "rules": P.RULES, "on": "2026-12-01", "passed": True, "complete": True}
        self.assertIsNone(P.due_for_examination(ok, DAY))
        self.assertIn("has not taken", P.due_for_examination({}, DAY))
        self.assertIn("has not taken", P.due_for_examination(dict(ok, version=P.VERSION + 1), DAY))
        self.assertIn("days old", P.due_for_examination(dict(ok, on="2026-11-01"), DAY))
        self.assertIn("had not taken the examination", P.due_for_examination(dict(ok, retake=DAY), DAY))
        # a failed examination stands until the question changes; one that is not finished goes on
        self.assertIsNone(P.due_for_examination(dict(ok, passed=False), DAY))
        self.assertEqual(P.due_for_examination(dict(ok, passed=False, complete=False, batches_with_two_readings=7, batches=20), DAY), "the examination is not finished: 7 of 20 batches have two readings")


def pair(subject, n, a="Danced in a closed circle that travels to the right.", b="A circle of twelve dancers travelling to the right."):
    return {"key": "%s|profile|film:f%d" % (subject, n), "subject": subject, "a_kind": "words", "a": a, "b_kind": "film", "b_witness": "film:f%d" % n, "b": b, "sha": P.sha(a, b)}


class TheNight(unittest.TestCase):
    def setUp(self):
        self.exam = jload(os.path.join(ROOT, P.EXAM_FILE))
        self.lib = {"kolo": {"ready": False, "pairs": [pair("formation", 1), pair("dress", 1, "Embroidered vests and red sashes.", "White shirts, embroidered vests, red sashes.")]},
                    "hora": {"ready": True, "pairs": [pair("formation", 2, "A closed circle, arms on shoulders.", "Dancers in a ring with arms on each other's shoulders.")]},
                    "polka": {"ready": False, "pairs": [pair("formation", 3, "Couples turning in a circle around the room.", "Couples spin in a circle as they travel round the hall.")]}}
        self.examined = {"version": P.VERSION, "on": DAY, "passed": True, "weighs": True, "models": ["lite-a", "lite-b"]}

    def test_the_ready_dances_come_first_and_what_was_read_does_not_wait(self):
        self.assertEqual([s for s, _ in P.waiting(self.lib, {})], ["hora", "kolo", "kolo", "polka"])
        p = self.lib["hora"]["pairs"][0]
        read = {"dances": {"hora": {p["key"]: {"sha": p["sha"], "version": P.VERSION, "verdict": "same"}}}}
        self.assertEqual([s for s, _ in P.waiting(self.lib, read)], ["kolo", "kolo", "polka"])
        read["dances"]["hora"][p["key"]]["sha"] = "another text"                          # the text changed: it waits again
        self.assertEqual(len(P.waiting(self.lib, read)), 4)
        once = {"dances": {"hora": {p["key"]: {"sha": p["sha"], "version": P.VERSION, "verdict": "one_reading", "tries": 1}}}}
        self.assertEqual(len(P.waiting(self.lib, once)), 4)                               # asked again once
        once["dances"]["hora"][p["key"]]["tries"] = P.TRIES
        self.assertEqual(len(P.waiting(self.lib, once)), 3)                               # and then left
        self.assertEqual(len(P.waiting(self.lib, {"dances": {"hora": {p["key"]: {"sha": p["sha"], "version": P.VERSION - 1, "verdict": "same"}}}})), 4)   # an older question's reading is not this one's

    def test_a_control_is_this_dance_beside_another_dance_on_the_same_subject(self):
        batch = [("hora", self.lib["hora"]["pairs"][0])]
        c = P.control(batch, self.lib, DAY)
        self.assertEqual((c["subject"], c["a"], c["of"]), ("formation", "A closed circle, arms on shoulders.", "hora"))
        self.assertIn(c["b_from"], ("kolo", "polka"))
        self.assertNotEqual(c["b"], self.lib["hora"]["pairs"][0]["b"])
        self.assertIsNone(P.control([("kolo", self.lib["kolo"]["pairs"][1])], self.lib, DAY))                 # no other dance speaks of dress

    def test_a_night_writes_what_two_readers_agreed_and_tallies_the_control_apart(self):
        state = {}
        with unittest.mock.patch.object(P, "BATCH", 2):                                  # two batches: hora and kolo; kolo and polka
            n = P.night(Readers(by_the_book(self.exam, default="same")), self.lib, state, self.exam, self.examined, DAY, budget=5)
        self.assertEqual((n["batches"], n["read"], n["same"], n["known_asked"], n["known_right"], n["batches_thrown_away_for_a_known_pair"]), (2, 4, 4, 2, 2, 0))
        e = state["dances"]["hora"]["formation|profile|film:f2"]
        self.assertEqual((e["verdict"], e["readers"], e["on"], e["a_words"], e["b_words"]), ("same", ["lite-a", "lite-b"], DAY, "arms", "arms"))
        self.assertEqual(sorted(state["dances"]), ["hora", "kolo", "polka"])             # the known pair and the control are written under no dance
        # the first batch has a control (hora's text beside polka's film); the second begins with the dress, of which no other dance speaks
        self.assertEqual((state["controls"], n["controls_read"], n["controls_same"]), ({"formation": {"read": 1, "same": 1, "general": 0, "otherwise": 0}}, 1, 1))
        # the control is kept with its words for a session to read: a control that comes out 'same' is the reader's own false yes on the library
        self.assertEqual(state["controls_read"], [{"on": DAY, "subject": "formation", "a_of": "hora", "b_of": state["controls_read"][0]["b_of"], "verdict": "same", "a_words": "circle", "b_words": "circle"}])
        self.assertIn(state["controls_read"][0]["b_of"], ("kolo", "polka"))
        self.assertEqual(state["known_not_right"], [])
        self.assertEqual(state["known"], {"asked": 2, "right": 2, "batches_thrown_away": 0})
        self.assertEqual(P.standing(state, "kolo"), {"formation": ["same"], "dress": ["same"]})
        self.assertEqual(P.waiting(self.lib, state), [])
        t = P.tally(state, self.lib)
        self.assertEqual((t["all"]["in_the_library"], t["all"]["read"], t["all"]["waiting"], t["by_subject"]["formation"]["same"]), (4, 4, 0, 3))

    def test_a_same_in_general_words_is_written_general_and_so_is_every_same_of_a_reader_that_does_not_weigh(self):
        state = {}
        with unittest.mock.patch.object(P, "BATCH", 2):
            n = P.night(Readers(by_the_book(self.exam, default="same"), always("same", weight="general")), self.lib, state, self.exam, self.examined, DAY, budget=5)
        self.assertEqual((n["read"], n["same"], n["general"], n["controls_same"], n["controls_general"]), (4, 0, 4, 0, 1))
        e = state["dances"]["hora"]["formation|profile|film:f2"]
        self.assertEqual((e["verdict"], e["a_words"], e["b_words"]), ("general", "arms", "arms"))
        self.assertEqual((P.standing(state, "kolo"), P.held(["general", "apart"]), P.held(["general", "same"])), ({"formation": ["general"], "dress": ["general"]}, "general", "held"))
        self.assertEqual(P.tally(state, self.lib)["by_subject"]["formation"]["general"], 3)
        self.assertEqual(P.waiting(self.lib, state), [])                                  # a pair read 'general' is read
        # a reader whose examination did not show that it tells the two apart: both models say 'specific', and it is written general all the same
        state = {}
        with unittest.mock.patch.object(P, "BATCH", 2):
            n = P.night(Readers(by_the_book(self.exam, default="same")), self.lib, state, self.exam, dict(self.examined, weighs=False), DAY, budget=5)
        self.assertEqual((n["same"], n["general"], {e["verdict"] for d in state["dances"].values() for e in d.values()}), (0, 4, {"general"}))

    def test_a_known_pair_that_comes_out_wrong_is_kept_for_a_session_to_read(self):
        import hashlib
        known_of = lambda day: self.exam["pairs"][int(hashlib.sha1(day.encode("utf-8")).hexdigest()[:8], 16) % len(self.exam["pairs"])]
        day = next(d for d in ("2026-12-%02d" % n for n in range(1, 29)) if known_of(d)["answer"] == "same" and not known_of(d).get("or"))
        state = {}
        n = P.night(Readers(always("apart")), self.lib, state, self.exam, self.examined, day, budget=5)      # a known 'same' called 'apart': a miss, not a reason to throw the batch away
        self.assertEqual((n["known_asked"], n["known_right"], n["batches_thrown_away_for_a_known_pair"], n["read"]), (1, 0, 0, 4))
        self.assertEqual(state["known_not_right"], [{"on": day, "id": known_of(day)["id"], "answer": "same", "said": "apart"}])

    def test_a_batch_whose_known_pair_comes_out_as_a_false_yes_is_thrown_away(self):
        import hashlib
        known_of = lambda day: self.exam["pairs"][int(hashlib.sha1(day.encode("utf-8")).hexdigest()[:8], 16) % len(self.exam["pairs"])]
        day = next(d for d in ("2026-12-%02d" % n for n in range(1, 29)) if "same" not in P.right(known_of(d)) and stays_same(known_of(d)))     # a day whose known pair no careful reader calls 'same'
        state = {}
        n = P.night(Readers(always("same")), self.lib, state, self.exam, self.examined, day, budget=5)
        self.assertEqual((n["batches_thrown_away_for_a_known_pair"], n["read"], state["dances"], state["known"]["batches_thrown_away"]), (1, 0, {}, 1))
        self.assertEqual(len(P.waiting(self.lib, state)), 4)                              # everything still waits
        # and a known 'same' that comes out 'otherwise' throws the batch away as well
        day = next(d for d in ("2026-12-%02d" % n for n in range(1, 29)) if known_of(d)["answer"] == "same" and not known_of(d).get("or"))
        n = P.night(Readers(always("otherwise")), self.lib, {}, self.exam, self.examined, day, budget=5)
        self.assertEqual((n["batches_thrown_away_for_a_known_pair"], n["read"]), (1, 0))

    def test_a_model_that_did_not_take_the_examination_stops_the_night(self):
        state, examined = {}, dict(self.examined, models=["lite-a", "an-older-model"])
        n = P.night(Readers(by_the_book(self.exam, default="same")), self.lib, state, self.exam, examined, DAY, budget=5)
        self.assertEqual((n["batches_of_a_model_that_was_not_examined"], n["read"], state["dances"], examined.get("retake")), (1, 0, {}, None))      # its batch is not kept
        with unittest.mock.patch.object(P, "BATCH", 1):                                  # four batches of one pair: after three the night stops and the examination is due again
            n = P.night(Readers(by_the_book(self.exam, default="same")), self.lib, state, self.exam, examined, DAY, budget=5)
        self.assertEqual((n["batches"], n["batches_of_a_model_that_was_not_examined"], n["read"], state["dances"], examined.get("retake")), (3, 3, 0, {}, DAY))
        self.assertIn("had not taken the examination", P.due_for_examination(dict(examined, version=P.VERSION), DAY))

    def test_a_batch_no_second_model_answered_is_not_written_and_after_two_the_night_stops(self):
        state = {}
        with unittest.mock.patch.object(P, "BATCH", 1):
            alone = Readers(by_the_book(self.exam, default="same"), names=("lite-a",))
            n = P.night(alone, self.lib, state, self.exam, self.examined, DAY, budget=5)
        self.assertEqual((n["batches"], n["batches_no_second_reader_answered"], n["read"], n["one_reading"], state["dances"]), (2, 2, 0, 0, {}))
        self.assertEqual(len(P.waiting(self.lib, state)), 4)                              # nothing was marked as tried: the pairs wait for a night with two readers

    def test_a_pair_that_lost_a_reading_keeps_what_the_reader_copied(self):
        wrong = lambda pairs: [{"pair": p["pair"], "verdict": "same", "weight": "specific", "a_words": "a ring of dancers holding hands", "b_words": two_words(p["b"])} for p in pairs]
        state = {}
        P.night(Readers(by_the_book(self.exam, default="same"), wrong), self.lib, state, self.exam, self.examined, DAY, budget=5)
        e = state["dances"]["polka"]["formation|profile|film:f3"]
        self.assertEqual((e["verdict"], e["tries"]), ("one_reading", 1))
        self.assertEqual(e["refused"], [{"said": "same", "a_words": "a ring of dancers holding hands", "b_words": "Couples spin"}])      # the words are not in text A
        self.assertEqual(len(P.waiting(self.lib, state)), 4)                              # asked again once

    def test_where_the_readers_differ_nothing_stands_and_what_each_said_is_kept(self):
        state = {}
        P.night(Readers(by_the_book(self.exam, default="same"), by_the_book(self.exam, default="apart")), self.lib, state, self.exam, self.examined, DAY, budget=5)
        e = state["dances"]["polka"]["formation|profile|film:f3"]
        self.assertEqual((e["verdict"], e["said"]), ("differed", ["same", "apart"]))
        self.assertEqual(P.standing(state, "polka"), {"formation": ["differed"]})
        self.assertIsNone(P.held(["differed", "apart"]))
        self.assertEqual((P.held(["same", "cannot"]), P.held(["same", "otherwise"])), ("held", "otherwise"))


class TheStage(TemporaryProject):
    def world(self):
        self.save(P.EXAM_FILE, jload(os.path.join(ROOT, P.EXAM_FILE)))
        self.save("pipeline_state/qc_index.json", {})
        self.save("public/catalog/index.json", {"dances": [{"slug": "kolo", "name": "Kolo", "state": "active_ready"}]})

    def test_a_file_that_cannot_be_used_is_an_error_and_nothing_is_read(self):
        self.save(P.EXAM_FILE, {"pairs": []})
        r = P.run(llm=Readers(always("same")))
        self.assertTrue(r["errors"] and "fewer than a hundred" in r["errors"][0])

    def test_the_reader_reads_nothing_of_the_library_until_it_has_passed(self):
        self.world()
        with unittest.mock.patch.object(P, "library", return_value={"kolo": {"ready": True, "pairs": [pair("formation", 1)]}}):
            r = P.run(llm=Readers(always("same")))
            self.assertEqual((r["counters"]["examination_sittings"], r["counters"]["examination_passed"], r["counters"]["pairs_read"], r["counters"]["pairs_waiting"]), (1, 0, 0, 1))
            self.assertTrue(any("did not pass its examination" in n for n in r["notes"]))
            self.assertFalse(jload(P.EXAMINED)["passed"])
            # the same question the next night: the examination is not taken again while its record is fresh, and still nothing is read
            r = P.run(llm=Readers(always("same")))
            self.assertEqual((r["counters"].get("examination_sittings", 0), r["counters"]["pairs_read"]), (0, 0))

    def test_a_reader_that_passed_reads_the_library_and_a_second_night_finds_nothing_waiting(self):
        self.world()
        exam = jload(P.EXAM_FILE)
        lib = {"kolo": {"ready": True, "pairs": [pair("formation", 1), pair("dress", 1, "Embroidered vests and red sashes.", "White shirts, embroidered vests, red sashes.")]}}
        with unittest.mock.patch.object(P, "library", return_value=lib):
            r = P.run(llm=Readers(by_the_book(exam, default="same")), budget=30)
            c = r["counters"]
            self.assertEqual((r["errors"], c["examination_sittings"], c["examination_passed"], c["tonight_read"], c["pairs_read"], c["pairs_same"], c["pairs_waiting"], c["ready_dances_all_of_whose_pairs_are_read"]),
                             ([], 1, 1, 2, 2, 2, 0, 1))
            self.assertEqual((c["examination_questions_asked"], c["examination_batches_with_two_readings"], c["examination_batches"]), (42, 21, 21))
            self.assertEqual((c["examination_weighs"], c["examination_general_called_specific"], c["examination_specific_found"], c["examination_firm_yes_found"]), (1, 0, 15, 25))
            state = jload(P.STATE)
            self.assertEqual((state["version"], state["updated"] is not None, len(state["nights"]), state["counts"]["all"]["read"]), (P.VERSION, True, 1, 2))
            self.assertEqual((state["nights"][0]["on"], state["nights"][0]["questions_day"], state["nights"][0]["batches"]), (jload(P.EXAMINED)["on"], P.questions_day(), 1))
            again = P.run(llm=Readers(by_the_book(exam, default="same")), budget=30)
            self.assertEqual((again["counters"].get("examination_sittings", 0), again["counters"]["tonight_read"], again["counters"]["pairs_read"]), (0, 0, 2))
            # a text of the profile changes: that pair is no longer read, and waits
            lib["kolo"]["pairs"][0] = pair("formation", 1, a="Danced in two straight lines facing each other.")
            third = P.run(llm=Readers(by_the_book(exam, default="apart")), budget=30)
            self.assertEqual((third["counters"]["tonight_read"], third["counters"]["pairs_same"], third["counters"]["pairs_apart"]), (1, 1, 1))

    def test_the_examination_is_not_counted_against_the_batches_of_the_library_a_day_may_read(self):
        """21 December: a sitting by hand in the morning took the examination and read ten batches, and the day's budget stood used up."""
        self.world()
        exam = jload(P.EXAM_FILE)
        lib = {"kolo": {"ready": True, "pairs": [pair("formation", i) for i in range(1, 13)]}}            # twelve pairs: three batches
        with unittest.mock.patch.object(P, "library", return_value=lib):
            first = P.run(llm=Readers(by_the_book(exam, default="same")), budget=2)
            self.assertEqual((first["counters"]["examination_questions_asked"], first["counters"]["tonight_batches"], first["counters"]["pairs_read"]), (42, 2, 10))
            second = P.run(llm=Readers(by_the_book(exam, default="same")), budget=2)                    # the same day: its two batches are read
            self.assertEqual((second["counters"]["tonight_batches"], second["counters"]["pairs_read"]), (0, 10))
            third = P.run(llm=Readers(by_the_book(exam, default="same")), budget=3)                     # a day that may read three reads the third
            self.assertEqual((third["counters"]["tonight_batches"], third["counters"]["pairs_read"], third["counters"]["pairs_waiting"]), (1, 12, 0))
            self.assertNotIn("asked", jload(P.STATE))

    def test_the_batches_are_counted_by_the_day_of_the_free_questions(self):
        import datetime
        utc = datetime.timezone.utc
        self.assertEqual(P.questions_day(datetime.datetime(2026, 12, 21, 3, 20, tzinfo=utc)), "2026-12-20")       # a sitting by hand in the morning: the night before's day
        self.assertEqual(P.questions_day(datetime.datetime(2026, 12, 21, 15, 0, tzinfo=utc)), "2026-12-21")       # the night
        self.assertEqual(P.questions_day(datetime.datetime(2026, 12, 21, 7, 59, tzinfo=utc)), "2026-12-20")
        self.assertEqual(P.questions_day(datetime.datetime(2026, 12, 21, 8, 0, tzinfo=utc)), "2026-12-21")
        self.world()
        exam = jload(P.EXAM_FILE)
        lib = {"kolo": {"ready": True, "pairs": [pair("formation", i) for i in range(1, 13)]}}
        with unittest.mock.patch.object(P, "library", return_value=lib):
            with unittest.mock.patch.object(P, "questions_day", return_value="2026-12-20"):
                morning = P.run(llm=Readers(by_the_book(exam, default="same")), budget=2)
            with unittest.mock.patch.object(P, "questions_day", return_value="2026-12-21"):
                night = P.run(llm=Readers(by_the_book(exam, default="same")), budget=2)                   # the night asks from another day: what the morning read is not counted against it
            self.assertEqual((morning["counters"]["tonight_batches"], night["counters"]["tonight_batches"], night["counters"]["pairs_read"]), (2, 1, 12))

    def test_the_reader_does_not_ask_faster_than_a_model_answers_in_a_minute(self):
        class Slow:
            pace_seconds = 5
        import time
        with unittest.mock.patch.object(time, "sleep") as sleep:
            P._pace(Slow(), time.time() - 2)                                                            # two seconds since the last batch began: three to wait
            P._pace(Slow(), time.time() - 9)                                                            # nine: none
            P._pace(Readers(always("same")), 0.0)
        self.assertEqual(len(sleep.call_args_list), 1)
        self.assertTrue(2.5 < sleep.call_args_list[0][0][0] <= 3.0)
        self.assertTrue(P.PACE * 15 >= 60)                                                              # no more than a model's fifteen in a minute

    def test_readings_settled_under_an_older_rule_are_settled_again_and_nothing_is_asked(self):
        """21 December: the rule of the shared word came after the third version had been examined and had read 55 pairs."""
        self.world()
        exam = jload(P.EXAM_FILE)
        lib = {"kolo": {"ready": True, "pairs": [pair("formation", 1), pair("steps", 1, "Rapidly flex and release the knees.", "Oscillating hips alternating sides.")]}}
        with unittest.mock.patch.object(P, "library", return_value=lib):
            P.run(llm=Readers(by_the_book(exam, default="same")), budget=30)
            state, examined = jload(P.STATE), jload(P.EXAMINED)
            self.assertEqual((state["rules"], examined["rules"], state["dances"]["kolo"]["steps|profile|film:f1"]["verdict"]), (P.RULES, P.RULES, "general"))
            # the files as a night before the rule left them: that pair 'same' on the readers' word alone, and no rule named
            state["dances"]["kolo"]["steps|profile|film:f1"].update(verdict="same", a_words="flex and release the knees", b_words="Oscillating hips")
            del state["rules"], examined["rules"]
            examined["on"] = "2026-12-01"
            self.save(P.STATE, state)
            self.save(P.EXAMINED, examined)
            nobody = Readers(by_the_book(exam, default="same"))
            r = P.run(llm=nobody, budget=30)
            self.assertEqual((nobody.asked, r["counters"]["examination_sittings"], r["counters"]["examination_questions_asked"], r["counters"]["examination_passed"]), ([], 1, 0, 1))
            self.assertTrue(any("the rules that settle a reading changed" in n for n in r["notes"]))
            state, examined = jload(P.STATE), jload(P.EXAMINED)
            e = state["dances"]["kolo"]["steps|profile|film:f1"]
            self.assertEqual((e["verdict"], e["by_rule"], state["dances"]["kolo"]["formation|profile|film:f1"]["verdict"], state["rules"]), ("general", "the two phrases share no word", "same", P.RULES))
            self.assertEqual((examined["rules"], examined["on"], examined["sittings"]), (P.RULES, "2026-12-01", 2))      # counted again, not taken again: its day stays
            self.assertEqual((r["counters"]["pairs_same"], r["counters"]["pairs_general"]), (1, 1))

    def test_an_examination_that_was_not_answered_in_full_is_said_so_and_taken_again(self):
        self.world()
        exam = jload(P.EXAM_FILE)
        with unittest.mock.patch.object(P, "library", return_value={"kolo": {"ready": True, "pairs": [pair("formation", 1)]}}):
            r = P.run(llm=Readers(by_the_book(exam, default="same"), names=("lite-a",)))
            self.assertEqual((r["counters"]["examination_sittings"], r["counters"]["examination_passed"], r["counters"]["examination_not_answered_in_full"], r["counters"]["pairs_read"]), (1, 0, 1, 0))
            self.assertEqual((r["counters"]["examination_batches_with_two_readings"], r["counters"]["examination_questions_asked"]), (0, 21))
            self.assertTrue(any("is not finished and says nothing of the reader yet: 0 of 21 batches have two readings" in n for n in r["notes"]))
            both = Readers(by_the_book(exam, default="same"))
            again = P.run(llm=both)                                                       # the second sitting: only the other model is asked, and the library is read at once
            self.assertEqual((again["counters"]["examination_sittings"], again["counters"]["examination_questions_asked"], again["counters"]["examination_passed"], again["counters"]["pairs_read"]), (1, 21, 1, 1))
            self.assertEqual({m for m, _, u in both.asked[:21]}, {"lite-b"})
            self.assertEqual(jload(P.EXAMINED)["sittings"], 2)

    def test_with_no_model_nothing_is_read_and_it_is_said(self):
        self.world()
        class Nobody(Readers):
            enabled = False
        with unittest.mock.patch.object(P, "library", return_value={}):
            r = P.run(llm=Nobody(always("same")))
        self.assertTrue(any("no model can be asked" in n for n in r["notes"]))
        self.assertEqual(r["counters"]["examination_passed"], 0)


class WhereItStandsInTheNight(unittest.TestCase):
    def test_the_reader_runs_at_the_start_of_the_night_and_the_dossier_and_the_small_files_after_it(self):
        from .run import DAILY
        self.assertLess(DAILY.index("pairs"), DAILY.index("research"))                    # before the stages that spend the day's free questions
        self.assertLess(DAILY.index("pairs"), DAILY.index("dossier"))
        second = len(DAILY) - 1 - DAILY[::-1].index("pairs")                              # a second sitting, later in the night, before the dossier is counted
        self.assertEqual(DAILY.count("pairs"), 2)
        self.assertLess(DAILY.index("crossref"), second)
        self.assertLess(second, DAILY.index("dossier"))
        self.assertLess(DAILY.index("dossier"), DAILY.index("bundle"))
        self.assertLess(DAILY.index("bundle"), DAILY.index("places"))


class WhatTheDossierAndTheReturnsSay(unittest.TestCase):
    def test_a_subject_read_by_the_reader_is_compared_and_held_only_when_a_second_kind_says_the_same(self):
        self.assertEqual(D.compared("dress", {}), (False, False))
        self.assertEqual(D.compared("dress", {}, {"dress": ["same", "cannot"]}), (True, True))
        self.assertEqual(D.compared("dress", {}, {"dress": ["apart"]}), (True, False))
        self.assertEqual(D.compared("dress", {}, {"dress": ["same", "otherwise"]}), (True, False))
        rec = {"profile": {"sections": {"costume_and_setting": "Embroidered vests and wide red sashes are worn."}, "movement_profile": {"formation_and_space": "Danced in a closed circle that travels to the right."}}}
        show = {"status": "ok", "youtube_id": "f1", "observation": {"costume_and_props": "White shirts, embroidered vests, red sashes.", "formation_and_space": "A circle of twelve dancers travelling to the right."}}
        e = D.entry(rec, shows=[show], read={"dress": ["same"], "formation": ["otherwise"]})
        self.assertEqual((e["compared"], e["a_second_kind_says_otherwise"]), ({"dress": True, "formation": False}, ["formation"]))
        c = D.compute({"kolo": ("Kolo", "active_ready", e)})["counts"]
        self.assertEqual((c["subjects_of_a_dance_two_kinds_or_more_speak_of"], c["of_those_nothing_compares"], c["of_those_held"], c["subjects_of_a_dance_on_which_a_second_kind_says_otherwise"]), (2, 0, 1, 1))
        self.assertNotIn("a_second_kind_says_otherwise", D.entry(rec, shows=[show]))
        # two kinds that agree in general words only: compared, not held, and said so
        self.assertEqual(D.compared("dress", {}, {"dress": ["general", "cannot"]}), (True, False))
        g = D.entry(rec, shows=[show], read={"dress": ["general"], "formation": ["same", "general"]})
        self.assertEqual((g["compared"], g["agree_in_general_words"]), ({"dress": False, "formation": True}, ["dress"]))
        self.assertEqual(D.compute({"kolo": ("Kolo", "active_ready", g)})["counts"]["subjects_of_a_dance_on_which_two_kinds_agree_in_general_words_only"], 1)
        self.assertNotIn("agree_in_general_words", e)


    def test_the_small_ready_file_says_subject_by_subject_what_stands_behind_it(self):
        from . import bundle as B
        e = {"subjects": {"where_and_when": ["words"], "formation": ["words", "film"], "dress": ["words", "film"], "steps": ["words", "lesson"], "posture": ["words", "film"], "arms": ["words", "film_told"], "tempo": ["words", "measure"]},
             "compared": {"formation": True, "dress": False, "posture": False, "tempo": True, "partnering": False}, "a_second_kind_says_otherwise": ["dress"], "agree_in_general_words": ["partnering"]}
        e["subjects"]["partnering"] = ["words", "film"]
        read = {"formation|profile|film:f1": {"verdict": "same", "a_words": "a closed circle", "b_words": "A circle of twelve"}, "dress|profile|film:f1": {"verdict": "otherwise", "a_words": "red sashes", "b_words": "black suits"},
                "posture|profile|film:f1": {"verdict": "cannot"}, "partnering|profile|film:f1": {"verdict": "general", "a_words": "holding hands", "b_words": "hands joined"}}
        g = B.grades_of(e, read)
        self.assertEqual({k: v["grade"] for k, v in g["subjects"].items()},
                         {"where_and_when": "one", "formation": "held", "dress": "otherwise", "steps": "not_compared", "posture": "read", "arms": "one", "tempo": "held", "partnering": "general"})
        self.assertEqual(g["counts"], {"held": 2, "general": 1, "otherwise": 1, "read": 1, "not_compared": 1, "one": 2})
        self.assertEqual(g["subjects"]["partnering"]["in_their_words"], {"first": "holding hands", "second": "hands joined"})
        self.assertIn("general: two kinds agree, in words that fit many dances", g["what_this_is"])
        self.assertEqual(g["subjects"]["formation"]["in_their_words"], {"first": "a closed circle", "second": "A circle of twelve"})
        self.assertEqual(g["subjects"]["dress"]["in_their_words"], {"first": "red sashes", "second": "black suits"})
        self.assertEqual((g["subjects"]["arms"]["kinds"], g["subjects"]["steps"]["grades"]), (["words"], ["core.basic_steps"]))      # a film whose reader was told is no second kind
        self.assertNotIn("in_their_words", g["subjects"]["tempo"])                       # held by a measure, not by a reading of words
        self.assertIn("It does not say that a statement teaches well, may be taught, or is safe for a body", g["what_this_is"])
        self.assertIsNone(B.grades_of(None))
        doc = {"slug": "kolo", "name": "Kolo", "state": "active_ready", "card": {}, "profile": {}}
        self.assertNotIn("grades", B.make(doc))
        self.assertEqual(B.make(doc, grades=g)["grades"]["counts"]["held"], 2)


class WhatTheReturnsSay(TemporaryProject):
    def test_the_returns_say_it_and_call_it_weak_until_the_examination_is_passed_and_while_more_wait_than_are_read(self):
        night = lambda **c: self.save("pipeline_state/runs.json", [{"stage": "pairs", "started": "2026-12-20T01:00:00Z", "finished": "2026-12-20T01:10:00Z", "counters": c, "errors": []}])
        night(pairs_in_the_library=3677, examination_passed=0)
        m = returns.measure(".", today=DAY)["stages"]["pairs"]
        self.assertEqual((m["weak"], m["says"]), (True, "the reader of pairs has not passed its examination and reads nothing; 3677 pairs lie side by side in the library"))
        night(pairs_in_the_library=3677, examination_passed=0, examination_not_answered_in_full=1, examination_batches_with_two_readings=7, examination_batches=20)
        m = returns.measure(".", today=DAY)["stages"]["pairs"]
        self.assertTrue(m["weak"])
        self.assertTrue(m["says"].startswith("the examination of the reader of pairs is not finished: 7 of 20 batches have two readings (the two models are seldom both free at one hour); nothing is known of the reader yet"))
        night(pairs_in_the_library=3677, pairs_read=150, pairs_waiting=3527, pairs_same=60, pairs_otherwise=2, pairs_apart=50, pairs_cannot=30, pairs_differed=8, examination_passed=1, examination_false_yes=1,
              tonight_read=150, tonight_batches_thrown_away_for_a_known_pair=1, ready_dances_with_pairs=206, ready_dances_all_of_whose_pairs_are_read=25, tonight_controls_read=30, tonight_controls_same=1,
              pairs_general=40, tonight_controls_general=8, examination_weighs=1)
        m = returns.measure(".", today=DAY)["stages"]["pairs"]
        self.assertTrue(m["weak"])                                                        # far more wait than are read
        self.assertIn("of 3677 pairs that lie side by side in the library, 150 are read and 3527 wait; of those read, a second kind of source says the same specific thing in 60, agrees in general words only in 40, says otherwise in 2", m["says"])
        self.assertIn("of 30 pairs that were never about one dance the reader said 'same' of a specific thing in 1 and of a general one in 8; all the pairs of 25 of 206 ready dances are read; in its examination the reader made 1 false yes", m["says"])
        self.assertTrue(m["says"].endswith("made 1 false yes"))
        night(pairs_in_the_library=3677, pairs_read=3000, pairs_waiting=677, examination_passed=1, examination_weighs=0)
        self.assertTrue(returns.measure(".", today=DAY)["stages"]["pairs"]["says"].endswith("did not show that it tells a specific 'same' from a general one: every 'same' is written general"))
        night(pairs_in_the_library=3677, pairs_read=3000, pairs_waiting=677, examination_passed=1)
        self.assertFalse(returns.measure(".", today=DAY)["stages"]["pairs"]["weak"])


import unittest.mock  # noqa: E402  (used by the classes above)
