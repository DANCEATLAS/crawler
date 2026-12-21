"""Offline checks that read the repository itself for the owner's limits (21 December 2026).

Until that day every test here tried the code on made-up inputs, and none read the real files for a rule they must keep.
A second reader of the project found two limits broken by the mechanism itself: the machine searched YouTube with an outside
downloader (the limit: nothing is scraped against a platform's terms), and an address of the owner stood in a public file
(the limit: his addresses appear in no file). Both had stood for weeks beside a list that marked the limits as kept
(VULNERABILITIES.md, J42 and J43). These tests fail the night's first step if either comes back."""
import os
import re
import unittest
from unittest import mock

from . import hero_qc
from . import teaching

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADER = "yt" + "-" + "dlp"                       # written in two parts so that this file passes its own test
ITS_SEARCH = "yt" + "search"
ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
MAY_STAND = ("users.noreply.github.com", "github.com", "anthropic.com", "example.com", "example.org")   # the names of services, which are nobody's mailbox


def written_by_hand():
    """The files a session writes and the night runs: the code, the workflows and the records at the top of the repository."""
    out = [os.path.join(ROOT, f) for f in sorted(os.listdir(ROOT)) if f.endswith((".md", ".py", ".yml", ".txt"))]
    for folder in ("pipeline", os.path.join(".github", "workflows")):
        d = os.path.join(ROOT, folder)
        out += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith((".py", ".yml", ".md", ".sql"))]
    return out


def read(path):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        return fh.read()


class NothingAgainstAPlatformsTerms(unittest.TestCase):
    def test_no_code_and_no_workflow_names_the_outside_downloader(self):
        me = os.path.abspath(__file__)
        for path in written_by_hand():
            if os.path.abspath(path) == me or not path.endswith((".py", ".yml")):
                continue
            text = read(path)
            self.assertNotIn(DOWNLOADER, text, "%s names the outside downloader: YouTube is read through its own interface only" % os.path.relpath(path, ROOT))
            self.assertNotIn(ITS_SEARCH, text, "%s searches YouTube outside its own interface" % os.path.relpath(path, ROOT))

    def test_the_closed_lanes_call_nothing_even_where_a_downloader_is_installed(self):
        def never(*a, **k):
            raise AssertionError("a closed lane started a program")
        with mock.patch("shutil.which", return_value="/usr/bin/" + DOWNLOADER), mock.patch("subprocess.run", side_effect=never):
            self.assertEqual(teaching.ytdlp_search("how to dance for beginners"), [])
            self.assertIsNone(hero_qc.ytdlp_dims("abcdefghijk"))

    def test_the_old_crawler_asks_only_the_interface(self):
        text = read(os.path.join(ROOT, "crawler.py"))
        body = text[text.index("def _ytdlp_search("):text.index("API_SEARCHES=[0]")]
        self.assertIn("return []", body)
        self.assertNotIn("subprocess", body)


class NoAddressInARecord(unittest.TestCase):
    def test_no_file_written_by_hand_holds_an_address(self):
        for path in written_by_hand():
            for found in ADDRESS.findall(read(path)):
                domain = found.split("@", 1)[1].lower()
                if domain.endswith(MAY_STAND) or re.search(r"\.(png|jpe?g|webp|gif|svg|js|css|py|json|md|yml)$", domain):
                    continue
                self.fail("%s holds an address (not printed here): the owner's addresses, and anybody's, stand in no record" % os.path.relpath(path, ROOT))


if __name__ == "__main__":
    unittest.main()
