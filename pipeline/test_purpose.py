"""What BDF is for, in the owner's words of 16 December 2026: the door of the library and the mentor's brief carry it, so
that an agent that reads only the open files reads it too."""
import json
import unittest

from . import door
from .purpose import PURPOSE, SAID_ON


class Purpose(unittest.TestCase):
    def test_the_purpose_says_what_bdf_is_and_what_it_is_not(self):
        self.assertEqual(SAID_ON, "2026-12-16")
        self.assertEqual(list(PURPOSE), ["said_by", "it_is_not", "the_time_it_is_made_for", "what_bdf_is", "what_one_process_does", "why_dance", "what_dancing_does_in_his_words",
                                         "how_bdf_comes_to_know_a_person", "how_bdf_is_with_a_person", "how_it_is_worked_on", "what_comes_first", "what_this_asks", "read_more"])
        # 17 December 2026, 11:54: what is human comes first (the dance styles and the knowledge around them; teaching: a positive image, a specific dance), joined into a view of
        # the world and made certain by cross-references; the active conversation leans on the field and goes on only where it takes no resources
        first = " ".join(PURPOSE["what_comes_first"])
        self.assertTrue(all(words in first for words in ("what is human", "to build a positive image", "to teach a specific dance", "a view of the world", "through cross-references", "takes no resources", "pass to an agent")))
        # 17 December 2026, 16:50: the crumbs are of every kind and from every edge; the picture is made sure of by getting the same again from other sources or in other
        # ways; the research into how is critical; every source of knowledge; in the future the people of a culture help to represent it
        self.assertTrue(all(words in first for words in ("pictures, texts, different languages, influencers", "from every edge of the material online", "from additional sources or in other ways",
                                                         "The research into how this is done is critical", "every source of knowledge", "people who represent cultures")))
        self.assertTrue(any("had been told what the first source says" in line for line in PURPOSE["what_this_asks"]))
        # 16 December 2026, 12:52: a layer between a person and the harmful effects of AI; one process that makes a person long to come back and builds them;
        # and whoever takes up the work reads the vision and the list in full, with the owner not asked what is missing
        self.assertTrue(any("layer between a person and the harmful effects of AI" in line for line in PURPOSE["what_one_process_does"]))
        self.assertTrue(any("reads them in full" in line for line in PURPOSE["how_it_is_worked_on"]) and any("not asked what is missing" in line for line in PURPOSE["how_it_is_worked_on"]))
        self.assertTrue(any("told apart from being held" in line for line in PURPOSE["what_this_asks"]))
        self.assertIn("online dance workshop", PURPOSE["it_is_not"])
        self.assertIn("no ability to harm", PURPOSE["what_bdf_is"])
        self.assertTrue(any("change direction" in line for line in PURPOSE["how_bdf_comes_to_know_a_person"]))
        self.assertTrue(any("No pressure" in line for line in PURPOSE["how_bdf_is_with_a_person"]))
        # his claims are marked as his, and what they ask of the work is said: that it cannot harm is shown, not assumed
        self.assertTrue(PURPOSE["what_dancing_does_in_his_words"] and any("says it is a machine" in line for line in PURPOSE["what_this_asks"]))
        self.assertTrue(any("not given by dancing being good" in line for line in PURPOSE["what_this_asks"]))
        json.dumps(PURPOSE)

    def test_the_mentors_brief_carries_it(self):
        brief = door.mentor_brief({"dna": [{"theme": "See it", "do": "Show the whole thing once before breaking it down.", "evidence_kinds": 2}], "mentor": {}, "counts": {}})
        self.assertEqual(brief["what_it_is_for"]["what_bdf_is"], PURPOSE["what_bdf_is"])


if __name__ == "__main__":
    unittest.main()
