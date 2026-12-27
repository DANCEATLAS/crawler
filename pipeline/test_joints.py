"""The trial of joints (27 December 2026): the arithmetic of a step, which films may be read, and that a test fetches nothing."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from . import joints as J, run as R


def body(t, l=(0.40, 0.90), r=(0.60, 0.90), seen=0.9, hip_y=0.50, bodies=1):
    s = {"t": t, "bodies": bodies}
    points = {"l_shoulder": (0.42, 0.20), "r_shoulder": (0.58, 0.20), "l_wrist": (0.38, 0.45), "r_wrist": (0.62, 0.10), "l_hip": (0.45, hip_y), "r_hip": (0.55, hip_y),
              "l_knee": (l[0], 0.70), "r_knee": (r[0], 0.70), "l_ankle": l, "r_ankle": r, "l_heel": l, "r_heel": r, "l_toe": l, "r_toe": r}
    for k, (x, y) in points.items():
        s[k] = (x, y, seen)
    return s


def walk(seconds=10, rate=10, **more):
    """A dancer who steps left, rests, steps right, rests: a step every half second, each a fifth of the picture's height, there and back."""
    out, lx, rx = [], 0.40, 0.60
    for i in range(seconds * rate):
        phase, way = i % 10, (1 if (i // 10) % 2 == 0 else -1)
        if phase in (0, 1, 2):
            lx += way * 0.2 / 3
        if phase in (5, 6, 7):
            rx += way * 0.2 / 3
        out.append(body(i / float(rate), l=(lx, 0.90), r=(rx, 0.90), **more))
    return out


class TheArithmeticOfAStep(unittest.TestCase):
    def test_a_walk_is_counted_foot_by_foot(self):
        m = J.measure(walk())
        self.assertTrue(m["read"])
        self.assertEqual((m["steps"], m["left"], m["right"], m["feet_take_turns"]), (20, 10, 10, 1.0))
        self.assertEqual(m["steps_a_minute"], 120.0)
        self.assertEqual([s["foot"] for s in m["first_steps"][:4]], ["left", "right", "left", "right"])
        self.assertEqual(m["first_steps"][1]["dx"], 0.28)           # a length is told in the dancer's own height: a fifth of the picture, for a body seven tenths of it tall
        self.assertEqual((m["frames"], m["with_a_body"], m["with_both_feet"], m["with_two_bodies"]), (100, 100, 100, 0))
        self.assertEqual(m["a_hand_above_its_shoulder"], 1.0)                              # the right hand is held above the shoulder in every frame
        self.assertTrue(140 <= m["knee_usual"] <= 180 and m["knee_most_bent"] <= m["knee_usual"])

    def test_a_dancer_near_the_camera_and_one_far_give_the_same_figures(self):
        small = [{k: (v if k in ("t", "bodies") else (v[0] / 2.0, v[1] / 2.0, v[2])) for k, v in s.items()} for s in walk()]
        a, b = J.measure(walk()), J.measure(small)
        self.assertEqual((a["steps"], a["steps_a_minute"], a["first_steps"][1]["dx"]), (b["steps"], b["steps_a_minute"], b["first_steps"][1]["dx"]))

    def test_a_body_that_stands_takes_no_step(self):
        m = J.measure([body(i / 10.0) for i in range(100)])
        self.assertEqual((m["read"], m["steps"], m["steps_a_minute"], m["feet_take_turns"]), (True, 0, 0.0, None))

    def test_feet_that_are_not_seen_are_not_guessed(self):
        m = J.measure(walk(seen=0.2))
        self.assertEqual((m["read"], m["with_a_body"], m["with_both_feet"]), (False, 100, 0))
        self.assertIn("too few frames", m["why"])
        self.assertNotIn("steps", m)
        empty = J.measure([{"t": i / 10.0, "bodies": 0} for i in range(50)])
        self.assertEqual((empty["read"], empty["with_a_body"]), (False, 0))

    def test_two_bodies_are_said(self):
        self.assertEqual(J.measure(walk(bodies=2))["with_two_bodies"], 100)

    def test_the_movement_in_numbers_is_thinned_and_keeps_only_what_was_seen(self):
        t = J.track(walk())
        self.assertEqual(len(t), 50)
        self.assertEqual(sorted(t[0]), sorted(["t"] + list(J.POINTS)))
        self.assertEqual(J.track(walk(seen=0.2))[0], {"t": 0.0})


class WhichFilmsMayBeRead(unittest.TestCase):
    def test_only_open_films_of_the_open_archive_of_dances_that_are_taught(self):
        film = lambda name, licence="CC BY-SA 4.0", source="commons", ending=".webm": {
            "title": "File:" + name, "url": "https://upload.wikimedia.org/wikipedia/commons/a/ab/" + name + ending + "?utm_source=x", "license": licence, "source": source,
            "source_page": "https://commons.wikimedia.org/wiki/File:" + name, "attribution": "A maker / Wikimedia Commons"}
        with tempfile.TemporaryDirectory() as root:
            cat = os.path.join(root, "public", "catalog")
            os.makedirs(os.path.join(cat, "d"))
            dances = {"adowa": ("building", [film("Adowa")]), "salsa": ("active_ready", [film("Old", "unknown (Internet Archive)", "archive"), film("Salsa")]),
                      "holy": ("teaching_withheld", [film("Holy")]), "closed": ("building", [film("NonCommercial", "CC BY-NC 4.0")]),
                      "picture": ("building", [film("Photo", ending=".jpg")]), "waltz": ("building", [film("Waltz", "Public domain")])}
            for slug, (state, rows) in dances.items():
                with open(os.path.join(cat, "d", slug + ".json"), "w", encoding="utf-8") as f:
                    json.dump({"slug": slug, "name": slug.title(), "profile": {"footage": rows}}, f)
            with open(os.path.join(cat, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"dances": [{"slug": s, "state": st} for s, (st, _) in dances.items()]}, f)
            with open(os.path.join(cat, "crossref.json"), "w", encoding="utf-8") as f:
                json.dump({"dances": {"salsa": {"counted": {"says": "teachers count it aloud to eight", "count": 8, "held_by": 2}}}}, f)
            got = J.chosen(root)
            self.assertEqual([g["slug"] for g in got], ["salsa", "adowa", "waltz"])               # the dance two teachers count comes first
            self.assertEqual((got[0]["film"], got[0]["licence"], got[0]["beside"]["count"]), ("File:Salsa", "CC BY-SA 4.0", 8))
            self.assertEqual(len(J.chosen(root, films=1)), 1)

    def test_a_licence_that_forbids_trade_or_change_is_not_open(self):
        for licence, is_open in (("CC BY-SA 4.0", True), ("CC BY 3.0", True), ("CC0", True), ("Public domain", True), ("CC BY-NC-SA 4.0", False), ("CC BY-ND 2.0", False),
                                 ("unknown (Internet Archive)", False), ("", False)):
            self.assertEqual(J.open_licence({"license": licence}), is_open, licence)
        self.assertTrue(J.open_licence({"license": "see page", "license_url": "https://creativecommons.org/licenses/by-sa/4.0"}))


class TheTrialByHand(unittest.TestCase):
    def test_it_is_run_by_hand_and_never_by_the_night(self):
        self.assertIn("joints", R.BY_HAND)
        self.assertNotIn("joints", R.DAILY)

    def test_a_run_writes_what_was_measured_and_a_film_that_fails_is_written_down(self):
        films = [{"slug": "salsa", "dance": "Salsa", "film": "File:Salsa", "url": "https://upload.wikimedia.org/a/Salsa.webm", "page": "p", "licence": "CC BY-SA 4.0", "by": "A maker",
                  "beside": {"teachers_count": "to eight", "count": 8, "held_by": 2}},
                 {"slug": "waltz", "dance": "Waltz", "film": "File:Waltz", "url": "https://upload.wikimedia.org/a/Waltz.ogv", "page": "p", "licence": "CC0", "by": "B", "beside": {}}]
        def fetch(url, into, most=0):
            open(into, "wb").close()
            return 2_000_000
        def read(path, model):
            if path.endswith(".ogv"):
                raise ValueError("the film could not be opened")
            return walk(), {"seconds_of_the_film": 12.0}
        with tempfile.TemporaryDirectory() as root, patch.object(J, "chosen", return_value=films), patch.object(J, "ensure", return_value=(None, None)), \
                patch.object(J, "fetch", side_effect=fetch), patch.object(J, "read", side_effect=read), patch.object(J, "Report") as report:
            J.run(root)
            with open(os.path.join(root, J.FILE), encoding="utf-8") as f:
                doc = json.load(f)
            self.assertFalse(report.return_value.error.called)
        self.assertEqual(doc["summary"]["films"], 2)
        self.assertEqual((doc["summary"]["read"], doc["summary"]["failed"], doc["summary"]["steps_a_minute"], doc["summary"]["one_film_kept_as_numbers"]), (1, 1, [120.0], True))
        self.assertEqual((doc["films"][0]["steps"], doc["films"][0]["beside"]["count"], doc["films"][0]["licence"]), (20, 8, "CC BY-SA 4.0"))
        self.assertIn("could not be opened", doc["films"][1]["error"])
        kept = doc["the_movement_in_numbers"]
        self.assertEqual((kept["dance"], kept["licence"], kept["by"], len(kept["joints"])), ("Salsa", "CC BY-SA 4.0", "A maker", 50))

    def test_a_reader_that_cannot_be_made_ready_is_an_error_and_no_film_is_fetched(self):
        with tempfile.TemporaryDirectory() as root, patch.object(J, "chosen", return_value=[{"slug": "salsa", "dance": "Salsa", "url": "https://upload.wikimedia.org/a/S.webm", "beside": {}}]), \
                patch.object(J, "ensure", side_effect=ImportError("no reader")), patch.object(J, "fetch") as fetch, patch.object(J, "Report") as report:
            J.run(root)
            self.assertTrue(report.return_value.error.called)
            self.assertFalse(fetch.called)
            with open(os.path.join(root, J.FILE), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["films"], [])


if __name__ == "__main__":
    unittest.main()
