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


class OneBodyIsFollowed(unittest.TestCase):
    @staticmethod
    def marks(x, tall=0.6):
        """A reader's 33 marks for a body standing at x (a part of the picture's width), `tall` of the picture's height from shoulders to ankles."""
        m = [type("M", (), {"x": x, "y": 0.5})() for _ in range(33)]
        for name in ("l_shoulder", "r_shoulder"):
            m[J.POINTS[name]].y = 0.2
        for name in ("l_ankle", "r_ankle"):
            m[J.POINTS[name]].y = 0.2 + tall
        return m

    def test_the_largest_body_is_read_first_and_then_the_one_nearest_to_it(self):
        small, large = self.marks(0.2, 0.3), self.marks(0.7, 0.6)
        marks, last, leapt = J.follow([small, large], 1.0, None)
        self.assertIs(marks, large)
        self.assertFalse(leapt)
        # the reader now names the small one first; the body followed is still the large one, a step to the side
        marks, last, leapt = J.follow([self.marks(0.2, 0.3), self.marks(0.72, 0.6)], 1.0, last)
        self.assertAlmostEqual(marks[J.POINTS["l_hip"]].x, 0.72)
        self.assertFalse(leapt)

    def test_a_body_found_half_its_height_away_is_a_cut_and_not_a_journey(self):
        marks, last, leapt = J.follow([self.marks(0.7)], 1.0, None)
        marks, last, leapt = J.follow([self.marks(0.2)], 1.0, last)
        self.assertTrue(leapt)

    def test_a_cut_between_two_samples_is_not_counted_as_a_step_of_both_feet(self):
        still = [body(i / 10.0) for i in range(30)]
        moved = [body(3 + i / 10.0, l=(0.80, 0.90), r=(1.00, 0.90)) for i in range(30)]
        self.assertEqual(J.measure(still + moved)["steps"], 2)          # read as it came: two feet leap together
        moved[0]["cut"] = True
        got = J.measure(still + moved)
        self.assertEqual((got["steps"], got["cuts_or_another_body"]), (0, 1))

    def test_one_sample_that_jumps_and_comes_back_is_the_readers_tremor(self):
        still = [body(i / 10.0) for i in range(40)]
        still[20] = body(2.0, l=(0.70, 0.90))
        self.assertEqual(J.measure(still)["steps"], 0)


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
                patch.object(J, "renderings", side_effect=lambda url: [("the film itself", url)]), \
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


    def test_the_steps_a_minute_are_counted_at_the_rate_the_film_was_really_read(self):
        films = [{"slug": "salsa", "dance": "Salsa", "film": "File:Salsa", "url": "https://upload.wikimedia.org/a/Salsa.webm", "page": "p", "licence": "CC0", "by": "A", "beside": {}}]
        def fetch(url, into, most=0):
            open(into, "wb").close()
            return 2_000_000
        # the same walk by the clock, sampled 12.5 times a second: a step every half second is still 120 a minute
        quick = []
        for i in range(125):
            t = i / 12.5
            k, part = int(t), t - int(t)
            way, before = (1 if k % 2 == 0 else -1), (0.2 if k % 2 else 0.0)
            quick.append(body(t, l=(0.40 + before + way * 0.2 * min(1.0, part / 0.3), 0.90), r=(0.60 + before + way * 0.2 * min(1.0, max(0.0, (part - 0.5) / 0.3)), 0.90)))
        with tempfile.TemporaryDirectory() as root, patch.object(J, "chosen", return_value=films), patch.object(J, "ensure", return_value=(None, None)), \
                patch.object(J, "renderings", side_effect=lambda url: [("the film itself", url)]), patch.object(J, "fetch", side_effect=fetch), \
                patch.object(J, "read", return_value=(quick, {"samples_a_second": 12.5})), patch.object(J, "Report"):
            J.run(root)
            with open(os.path.join(root, J.FILE), encoding="utf-8") as f:
                doc = json.load(f)
        self.assertEqual(doc["films"][0]["steps_a_minute"], 120.0)
        self.assertIn("6.25 times a second", doc["the_movement_in_numbers"]["what_this_is"])

    def test_a_run_in_which_no_film_was_read_is_an_error(self):
        films = [{"slug": "salsa", "dance": "Salsa", "film": "File:Salsa", "url": "https://upload.wikimedia.org/a/Salsa.webm", "page": "p", "licence": "CC0", "by": "A", "beside": {}}]
        with tempfile.TemporaryDirectory() as root, patch.object(J, "chosen", return_value=films), patch.object(J, "ensure", return_value=(None, None)), \
                patch.object(J, "renderings", return_value=[("the film itself", films[0]["url"])]), patch.object(J, "fetch", return_value=2_000_000), \
                patch.object(J, "read", side_effect=OSError("a library is missing")), patch.object(J, "Report") as report:
            J.run(root)
            self.assertTrue(report.return_value.error.called)
            self.assertIn("a library is missing", report.return_value.error.call_args[0][0])

    def test_a_film_too_large_is_read_from_the_archives_smaller_rendering(self):
        films = [{"slug": "salsa", "dance": "Salsa", "film": "File:Salsa", "url": "https://upload.wikimedia.org/a/Salsa.webm", "page": "p", "licence": "CC0", "by": "A", "beside": {}}]
        asked = []
        def fetch(url, into, most=0):
            asked.append(url)
            if into.endswith("reader.task"):
                return 2_000_000
            if "480p" in url:
                raise ValueError("the film is larger than 90 MB")
            open(into, "wb").close()
            return 3_000_000
        ways = [("480p", "https://upload.wikimedia.org/t/Salsa.webm.480p.vp9.webm"), ("360p", "https://upload.wikimedia.org/t/Salsa.webm.360p.mpeg4.mov"), ("the film itself", films[0]["url"])]
        with tempfile.TemporaryDirectory() as root, patch.object(J, "chosen", return_value=films), patch.object(J, "ensure", return_value=(None, None)), \
                patch.object(J, "renderings", return_value=ways), patch.object(J, "fetch", side_effect=fetch), \
                patch.object(J, "read", return_value=(walk(), {"seconds_of_the_film": 12.0})) as read, patch.object(J, "Report") as report:
            J.run(root)
            with open(os.path.join(root, J.FILE), encoding="utf-8") as f:
                doc = json.load(f)
            self.assertFalse(report.return_value.error.called)
        self.assertEqual(doc["films"][0]["read_from"], "360p")
        self.assertTrue(read.call_args[0][0].endswith(".mov"))
        self.assertEqual([a.rsplit(".", 3)[-3] for a in asked[1:]], ["480p", "360p"])


class TheArchivesSmallerRenderings(unittest.TestCase):
    ANSWER = {"query": {"pages": [{"title": "File:Salsa Dancing.webm", "videoinfo": [{"derivatives": [
        {"src": "https://upload.wikimedia.org/wikipedia/commons/e/ed/Salsa_Dancing.webm", "type": "video/webm; codecs=vp9", "width": 1920, "height": 1080},
        {"src": "https://upload.wikimedia.org/wikipedia/commons/transcoded/e/ed/Salsa_Dancing.webm/Salsa_Dancing.webm.240p.vp9.webm", "type": "video/webm", "width": 426, "height": 240, "transcodekey": "240p.vp9.webm"},
        {"src": "https://upload.wikimedia.org/wikipedia/commons/transcoded/e/ed/Salsa_Dancing.webm/Salsa_Dancing.webm.480p.vp9.webm", "type": "video/webm", "width": 854, "height": 480, "transcodekey": "480p.vp9.webm"},
        {"src": "https://upload.wikimedia.org/wikipedia/commons/transcoded/e/ed/Salsa_Dancing.webm/Salsa_Dancing.webm.360p.mpeg4.mov", "type": "video/quicktime", "width": 640, "height": 360, "transcodekey": "360p.mpeg4.mov"},
        {"src": "https://upload.wikimedia.org/wikipedia/commons/transcoded/e/ed/Salsa_Dancing.webm/Salsa_Dancing.webm.1080p.vp9.webm", "type": "video/webm", "width": 1920, "height": 1080, "transcodekey": "1080p.vp9.webm"},
        {"src": "https://elsewhere.example/Salsa.480p.webm", "type": "video/webm", "width": 854, "height": 480, "transcodekey": "480p.vp9.webm"},
        {"src": "https://upload.wikimedia.org/wikipedia/commons/transcoded/e/ed/Salsa_Dancing.webm/Salsa_Dancing.webm.ogg", "type": "audio/ogg", "height": 0, "transcodekey": "ogg"}]}]}]}}
    FILM = "https://upload.wikimedia.org/wikipedia/commons/e/ed/Salsa_Dancing.webm"

    def test_the_tallest_of_no_more_than_480_lines_comes_first_and_the_film_itself_last(self):
        with patch.object(J.common, "get_json", return_value=self.ANSWER) as ask:
            ways = J.renderings(self.FILM)
        self.assertEqual([w for w, _ in ways], ["480p", "360p", "240p", "the film itself"])
        self.assertEqual(ways[-1][1], self.FILM)
        self.assertTrue(all("upload.wikimedia.org" in a for _, a in ways))
        self.assertIn("titles=File%3ASalsa_Dancing.webm", ask.call_args[0][0])

    def test_an_archive_that_does_not_answer_leaves_the_film_itself(self):
        with patch.object(J.common, "get_json", side_effect=OSError("no answer")):
            self.assertEqual(J.renderings(self.FILM), [("the film itself", self.FILM)])
        with patch.object(J.common, "get_json", return_value={"query": {"pages": [{"title": "File:x", "missing": True}]}}):
            self.assertEqual(J.renderings(self.FILM), [("the film itself", self.FILM)])

    def test_a_film_whose_stated_size_is_too_large_is_refused_before_a_byte_is_taken(self):
        class Answer:
            headers = {"Content-Length": "200000000"}
            taken = 0
            def read(self, n):
                Answer.taken += 1
                return b""
            def __enter__(self): return self
            def __exit__(self, *a): return False
        with tempfile.TemporaryDirectory() as tmp, patch.object(J.urllib.request, "urlopen", return_value=Answer()):
            with self.assertRaises(ValueError):
                J.fetch(self.FILM, os.path.join(tmp, "f.webm"))
        self.assertEqual(Answer.taken, 0)


class WhatTheMachineLacks(unittest.TestCase):
    def test_a_machine_that_lacks_the_readers_libraries_is_named_and_nothing_is_installed_outside_the_nights_machine(self):
        with patch.object(J, "lacking", return_value=["libegl1"]), patch.object(J.subprocess, "run") as ran, patch.dict(os.environ, {"GITHUB_ACTIONS": ""}), \
                patch.dict("sys.modules", {"cv2": object(), "mediapipe": object()}):
            with self.assertRaises(OSError) as e:
                J.ensure()
        self.assertIn("libegl1", str(e.exception))
        self.assertFalse(ran.called)

    def test_on_the_nights_machine_they_are_put_there_for_the_run(self):
        state = {"lacking": ["libegl1", "libgles2"]}
        def run(cmd, **more):
            if "install" in cmd:
                state["lacking"] = []
            return type("R", (), {"returncode": 0})()
        with patch.object(J, "lacking", side_effect=lambda: list(state["lacking"])), patch.object(J.subprocess, "run", side_effect=run) as ran, \
                patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), patch.dict("sys.modules", {"cv2": object(), "mediapipe": object()}):
            J.ensure()
        self.assertEqual(ran.call_args_list[0][0][0][:4], ["sudo", "-n", "apt-get", "install"])
        self.assertEqual(ran.call_args_list[0][0][0][-2:], ["libegl1", "libgles2"])

if __name__ == "__main__":
    unittest.main()
