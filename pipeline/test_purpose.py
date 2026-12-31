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
                                         "how_bdf_comes_to_know_a_person", "how_bdf_is_with_a_person", "the_feed", "how_it_is_worked_on", "what_comes_first", "the_breakthrough", "the_machine_finished", "what_this_asks", "read_more"])
        # 30 December 2026: the bottlenecks stand where every AI reads first, in his words: the films seen, understood and turned into code; music of our own fitted to the
        # moves; not for profit. Money as he set it at 14:30 that day: only what solves a named bottleneck on the day it is paid, the how, the confidence and the sum first
        through = " ".join(PURPOSE["the_breakthrough"])
        self.assertTrue(all(words in through for words in ("there is no business here", "see all the films of all the dances", "understand what is seen", "code that a platform can understand",
                                                           "original, with no problem of rights", "authentic to its source", "slowed and sped", "solves a named bottleneck on the day it is paid", "the confidence and the sum said first", "free for people everywhere")))
        self.assertNotIn("very low payment", through)
        # 31 December 2026: what the machine finished is, in his words and as five things that can each be checked, stands where every AI reads first
        done = " ".join(PURPOSE["the_machine_finished"])
        self.assertTrue(all(words in done for words in ("what the machine finished would look like", "tell me ready", "highest IQ of resource allocation", "I need the machine to work",
                                                        "runs alone and whole", "spends all its free questions and minutes on what waits, by itself", "a wall with a name",
                                                        "says the day one falls", "written in order", "ready, or what is next", "LEDGER.md, 'The machine, finished'")))
        # 19 December 2026, 12:18: BDF leads, as one reel passes to the next, and passes to something else when the person moves; control of the whole road from crumbs to
        # the agent; other minds say where the work misses; an answer he can steer by. And what his words ask: the pull of a reel without what in a reel harms
        feed = " ".join(PURPOSE["the_feed"])
        self.assertTrue(all(words in feed for words in ("does not require the client to be the one who starts it", "exactly as the reel passes to the next reel", "exactly as the reel repeats itself",
                                                        "makes a movement, it passes to something else", "where the person is in fact interested", "something that is healthy")))
        self.assertTrue(any("absolute control of the concept of turning crumbs into one piece" in line and "one body of evidence" in line for line in PURPOSE["what_comes_first"]))
        self.assertTrue(any("a way in which you improve yourself" in line for line in PURPOSE["how_it_is_worked_on"]) and any("one he can steer by" in line for line in PURPOSE["how_it_is_worked_on"]))
        self.assertTrue(any("What in a reel harms has to be named and left out" in line for line in PURPOSE["what_this_asks"]) and any("does not rest on it" in line for line in PURPOSE["what_this_asks"]))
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
