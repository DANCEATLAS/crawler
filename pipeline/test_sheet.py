"""Offline checks for the atlas's questions (21 December 2026): the list every dance goes through is kept by hand, and
these hold it to its own rules."""
import os
import unittest

from . import dossier as D
from . import sheet as S
from .common import jload

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TheList(unittest.TestCase):
    def setUp(self):
        self.sheet = jload(os.path.join(ROOT, S.FILE))
        self.qs = self.sheet["questions"]

    def test_the_file_kept_by_hand_can_be_used(self):
        self.assertEqual(S.problems(self.sheet), [])
        self.assertEqual((len(self.qs), self.sheet["version"]), (46, 0))                  # tens, not thousands
        self.assertEqual([f["id"] for f in self.sheet["families"]], list("ABCDEFG"))
        self.assertEqual((self.qs[-1]["id"], self.qs[-1]["form"]), ("G1", "open"))       # the last question is the one nobody asked

    def test_every_subject_the_dossier_counts_is_asked_about_and_more(self):
        asked = {x["subject"] for x in self.qs}
        self.assertTrue({k for k, _ in D.SUBJECTS} <= asked)
        self.assertTrue({"people", "setting", "energy", "levels", "body", "voice", "living", "restriction"} <= asked)     # what the thirteen subjects did not ask

    def test_a_question_is_of_one_source_and_says_which_kinds_can_answer_it(self):
        sheets = S.by_kind(self.sheet)
        self.assertEqual(set(sheets), {"film", "lesson", "words", "picture", "measure", "catalogue"})
        self.assertGreater(len(sheets["film"]), 30)                                       # most of it can be seen
        self.assertIn("F4", sheets["lesson"])
        self.assertNotIn("F4", sheets["film"])                                            # what is taught first is said by a teacher, not seen in a performance
        self.assertNotIn("A8", sheets["film"])                                            # that a dance is sacred is said, not seen

    def test_the_rules_say_how_an_answer_is_kept(self):
        rules = " ".join(self.sheet["the_rules"])
        for words in ("One source at a time", "cannot tell", "Two coders", "side by side", "counted from the sheets", "open question", "sacred or restricted"):
            self.assertIn(words, rules)
        self.assertIn("Not tried on any source", self.sheet["written_by"])

    def test_problems_are_found_in_a_list_that_cannot_be_used(self):
        short = dict(self.sheet, questions=self.qs[:20] + self.qs[-1:])
        self.assertTrue(any("kept between" in p for p in S.problems(short)))
        self.assertTrue(any("no question asks about a subject the dossier counts" in p for p in S.problems(short)))
        closed = dict(self.sheet, questions=self.qs[:-1] + [dict(self.qs[0], id="Z1")])
        self.assertTrue(any("exactly one open question" in p for p in S.problems(closed)))
        guess = dict(self.sheet, questions=[dict(self.qs[0], answers=self.qs[0]["answers"] + ["cannot tell"])] + self.qs[1:])
        self.assertTrue(any("'cannot tell' listed as an answer" in p for p in S.problems(guess)))
        nobody = dict(self.sheet, questions=[dict(self.qs[0], who_can_answer=["a dancer"])] + self.qs[1:])
        self.assertTrue(any("a kind of source the dossier does not know" in p for p in S.problems(nobody)))
