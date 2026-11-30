"""Offline checks for the steps question (30 November 2026): a studied lesson is asked for its steps with the teacher's
own counts, of two different models, and the answer counts only when the two readings agree. The readings in these tests
are shaped like the first ten answers that came back from the real service that day."""
import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch
from . import common, door, pedagogy, readiness, spending
from .common import jload, jsave
from .test_engine import LISTED, free_policy


class TwoModels:
    """A stand-in for the engine with two models. Each answer is a dict, or None for a question nobody answered."""
    gemini_key, dry = "fixture", False

    def __init__(self, answers, models=("lite-a", "lite-b")):
        self.answers, self.models, self.last_model, self.asked = list(answers), list(models), None, []

    def gemini_models(self, strong=False):
        return list(self.models) + ["flash-the-writers"]

    def askable(self, strong=False, video=False, avoid=None):
        return [m for m in self.gemini_models() if m not in (avoid or ())]

    def json(self, system, user, avoid=None, **kw):
        free = self.askable(avoid=avoid)
        self.asked.append({"avoid": set(avoid or ()), "start": kw.get("video_start"), "seconds": kw.get("video_seconds"), "url": kw.get("video_url"), "user": user})
        self.last_model = None
        answer = self.answers.pop(0) if (free and self.answers) else None
        if answer is not None:
            self.last_model = free[0]
        return answer


def lesson(slug="uzicko-kolo", yid="vid1", scheme="1-2-3", steps=None, structure=None, ratio=0.5, **more):
    return dict({"youtube_id": yid, "slug": slug, "dance": slug, "title": "TUTORIAL: " + slug, "channel": "a teacher", "status": "ok",
                 "url": "https://www.youtube.com/watch?v=" + yid, "viewer_ratio": ratio,
                 "extraction": {"counting_scheme": scheme, "lesson_structure": structure or [],
                                "steps_taught": steps if steps is not None else [{"name": "basic step", "counts": "1-8", "description": "the whole dance"}]}}, **more)


def step(t, counts, feet="right foot steps to the side and takes the weight", name="", body=""):
    return {"t": t, "name": name, "counts": counts, "feet": feet, "body": body}


def answer(steps, aloud=True, counting="1-2-3-4"):
    return {"teaches_steps": True, "counts_aloud": aloud, "counting": counting, "steps": steps, "pattern": "the four steps repeat to the left", "cannot_tell": ""}


FOUR = [step("1:10", "1-2"), step("1:40", "3-4"), step("2:15", "5-6", name="cross"), step("2:50", "7-8")]
TWO = [step("1:12", "1-4"), step("2:20", "5-8")]


class ReadingTests(unittest.TestCase):
    def test_a_time_that_cannot_be_read_is_no_time(self):
        self.assertEqual([pedagogy._seconds(t) for t in ("2:05", "1:02:03", "0:00", "abc", "2:75", "", None, "125")], [125, 3723, 0, None, None, None, None, None])

    def test_the_question_looks_from_the_breakdown_the_first_study_marked(self):
        marked = lesson(structure=[{"t": "0:00", "segment": "intro"}, {"t": "2:00", "segment": "breakdown"}, {"t": "5:00", "segment": "slow_practice"}])
        self.assertEqual(pedagogy.steps_window(marked), (100, 480))
        self.assertEqual(pedagogy.steps_window(lesson(structure=[{"t": "0:05", "segment": "count_in"}])), (0, 480))
        self.assertEqual(pedagogy.steps_window(lesson(structure=[{"t": "soon", "segment": "breakdown"}])), (0, 480))
        self.assertEqual(pedagogy.steps_window(lesson()), (0, 480))

    def test_counts_are_read_the_same_however_they_are_written(self):
        tokens = pedagogy.count_tokens
        self.assertEqual([tokens(c) for c in ("1-2", "3&4", "5-8", "1 to 4", "one and two", "quick quick slow", "1-2-3", "throughout the song", "", None)],
                         [["1", "2"], ["3", "&", "4"], ["5", "6", "7", "8"], ["1", "2", "3", "4"], ["1", "&", "2"], ["quick", "quick", "slow"], ["1", "2", "3"], [], [], []])

    def test_a_reading_keeps_only_what_can_be_checked(self):
        raw = answer([step("1:10", "1-2"), step("9:59", "3-4"),                       # a time outside the eight minutes supplied
                      step("soon", "5-6"), step("2:00", "7-8", feet="steps"),       # a time that is no time; feet that say nothing
                      step("2:05", "1", feet="not shown"), step("2:06", "2", feet="Feet are out of frame."), step("2:07", "3", feet="standing still"),
                      step("2:30", "all through the music"), "not a step"] + [step("3:%02d" % i, "1-2") for i in range(20)])
        r = pedagogy.read_steps(raw, 0, 480)
        self.assertEqual([(s["t"], s["counts"]) for s in r["steps"][:2]], [("1:10", "1-2"), ("2:30", "")])     # a step the teacher did not count stays, uncounted
        self.assertEqual((len(r["steps"]), r["counts_aloud"], r["teaches_steps"]), (12, True, True))
        self.assertIsNone(pedagogy.read_steps("the model answered with a sentence", 0, 480))
        self.assertEqual(pedagogy.read_steps(dict(raw, counts_aloud="yes"), 0, 480)["counts_aloud"], False)    # true means true

    def weigh(self, a, b, aloud=(True, True)):
        read = lambda steps, heard: pedagogy.read_steps(answer(steps, aloud=heard), 0, 480)
        status, like, keep, how = pedagogy.decide(read(a, aloud[0]), read(b, aloud[1]))
        return status, how, [(s["t"], s["counts"]) for s in keep]

    def test_two_readings_agree_when_they_saw_the_same_moments_with_the_same_counts(self):
        # a salsa footwork lesson: three steps in one reading, four in the other, a few seconds apart, the same count
        count = "and-1-and-3-and-5-and-7"
        a = [step("0:48", count, "weight shifting back and forth from right to left"), step("2:11", count, "weight shifting, feet together"), step("4:32", count, "left foot open and back, right foot open and back")]
        b = [step("0:59", count, "weight shifts from right to left and back, knees bent"), step("2:18", count, "weight shifts from right to left, feet stay close"),
             step("4:37", count, "start with left, open right foot, then left, then right"), step("5:57", count, "stay on right foot, move left heel then toe")]
        self.assertEqual(self.weigh(a, b), ("ok", "same_moments", [("0:59", count), ("2:18", count), ("4:37", count)]))    # what only one reading saw is left out
        # a twelve-count flamenco lesson: one reading stops the count at ten, the other at twelve, and they cut the lesson differently
        ten, twelve = "12-1-2-3-4-5-6-7-8-9-10", "12-1-2-3-4-5-6-7-8-9-10-11-12"
        a = [step("2:10", ten, "alternating heel taps, weight on the left"), step("3:29", ten, "heel then toe of the right foot"), step("5:10", ten, "heel taps travelling to the right"), step("7:25", ten, "stamp, heel, heel")]
        b = [step("0:44", twelve, "standing in place, clapping"), step("2:11", twelve, "heel taps alternating right and left"), step("3:01", twelve, "standing in place, arms only"),
             step("3:28", twelve, "right heel, then right toe"), step("5:11", twelve, "heel taps moving to the right side"), step("7:19", twelve, "both arms rise, small walking")]
        self.assertEqual(self.weigh(a, b), ("ok", "same_moments", [("2:10", ten), ("3:29", ten), ("5:10", ten)]))

    def test_the_same_moment_and_count_with_another_story_about_the_feet_is_not_yet_a_step(self):
        ten, twelve = "12-1-2-3-4-5-6-7-8-9-10", "12-1-2-3-4-5-6-7-8-9-10-11-12"                    # the flamenco lesson as it really came back
        a = [step(t, ten, "weight on left foot, right foot steps behind, side, crossed, turning", name="Basic step variation %d" % i, body="arms rise with the skirt") for i, t in enumerate(("2:10", "3:29", "5:10", "7:25"))]
        b = [step("2:11", twelve, "alternating heel taps", name="footwork", body="arms rise"), step("3:28", twelve, "alternating heel taps", name="combination", body="arms and skirt"),
             step("5:11", twelve, "alternating heel taps", name="skirt work", body="the skirt is lifted"), step("7:19", twelve, "alternating heel taps", name="two-arm movement", body="both arms rise")]
        self.assertEqual(self.weigh(a, b)[0], "differ")                    # arms and skirt in both readings do not make the feet agree
        self.assertEqual(pedagogy._words("Weight shifting back and forth; the feet stay close", "She crosses and steps"), {"weight", "shift", "back", "forth", "stay", "close", "she", "cross"})
        alike = pedagogy.counts_alike
        self.assertEqual((alike("1-2", "1 and 2"), alike("1-2", "1-2-3"), alike("1-2-3", "1-2-3-4"), alike("5-8", "5-6-7-8"), alike(ten, twelve), alike("", ""), alike("slow", "slow")),
                         (False, False, False, True, True, False, True))

    def test_two_readings_can_agree_on_a_step_by_the_name_the_teacher_gives_it(self):
        eight = "1-2-3-4-5-6-7-8"                                          # a hip-hop groove whose feet stay in place, as it really came back
        a = [step("0:34", eight, "Feet apart in place, knees bouncing with the body", name="Shoulder bounce"), step("1:03", eight, "Feet apart in place, continuous bounce", name="Arms cross and open")]
        b = [step("0:33", eight, "Feet are planted shoulder-width apart, knees slightly bent", name="Shoulder bounce"), step("1:03", eight, "Feet are planted shoulder-width apart, knees slightly bent", name="Arm cross and open")]
        self.assertEqual(self.weigh(a, b)[:2], ("ok", "same_moments"))
        same = lambda x, y, **kw: pedagogy.same_step(step("1:00", "1-2", x[1], name=x[0]), step("1:00", "1-2", y[1], name=y[0]), **kw)
        self.assertEqual((same(("Hand action", "feet planted in place"), ("Hand action", "weight on both feet")),               # two words of the name
                          same(("Circle", "skip-change steps in a circle"), ("Circle clockwise", "stepping around in a circle")),  # one of the name, one of the feet
                          same(("Apache", "the follower turns outside"), ("Apache step 1", "cross left over right in place")),    # the lesson's own title word is not a step
                          same(("Basic step", "step right then left"), ("Basic step", "small jumps on both heels"))),             # "basic step" names nothing
                         (True, True, False, False))

    def test_a_dance_that_is_one_step_can_agree_on_that_one_step(self):
        kolo = "1-2-3 / 2-2-3 / 3-2-3 / 4-2-3"                              # a Serbian kolo's basic step, as it really came back
        a = [step("0:44", kolo, "Right foot steps to the right, left foot crosses behind, right foot steps to the right, left foot lifts in front", name="Basic step"),
             step("3:35", kolo, "Left foot steps to the left, right foot crosses behind, left foot steps to the left, right foot lifts in front", name="Basic step to the left")]
        b = [step("0:44", kolo, "Right foot steps to the side, left foot crosses behind, right foot steps to the side, left foot lifts", name="Basic step"), step("6:25", "1-2-3-4", "Right foot steps to the side, left foot closes", name="Simplified step")]
        self.assertEqual(self.weigh(a, b), ("ok", "one_step", [("0:44", kolo)]))
        weak = [step("0:44", "1-2-3-4", "step right, then left", name="Basic step")]
        self.assertEqual(self.weigh(weak, [step("0:50", "1-2-3-4", "step to the right and to the left", name="Basic step")])[0], "no_counts")   # two shared words do not carry a step that stands alone
        self.assertEqual(self.weigh([step("0:44", "1", "Right foot steps to the right, left foot crosses behind and lifts")], [step("0:44", "1", "Right foot steps right, left crosses behind, then lifts")])[0], "no_counts")   # one count is no count

    def test_the_same_counts_cut_differently_agree_only_side_by_side_in_the_video(self):
        self.assertEqual(self.weigh(FOUR, TWO), ("ok", "same_counts", [("1:10", "1-2"), ("1:40", "3-4"), ("2:15", "5-6"), ("2:50", "7-8")]))
        elsewhere = [step("5:12", "1-4"), step("6:20", "5-8")]
        self.assertEqual(self.weigh(FOUR, elsewhere)[0], "differ")          # "1 to 8" is what a reader writes when it has heard nothing

    def test_what_one_reading_made_up_finds_no_partner_in_the_other(self):
        made_up = [step("0:%02d" % (9 + 11 * i), "1-2-3-4", "kneeling on the floor, weight on both knees") for i in range(5)]
        syllables = [step("0:20", "", "kneeling on the floor, shifting weight side to side"), step("0:47", "", "kneeling, quick foot weight shifts")]
        self.assertEqual(self.weigh(syllables, made_up)[0], "differ")       # a seated Balinese lesson counted in drum syllables
        named = [step("1:03", "1-2-3-4-5-6", "stepping right and left, knees bent"), step("1:33", "1-6", "feet together, knees bent"), step("1:41", "1-2", "weight shifts, toes up")]
        once = [step("1:19", "1-2-3-4-5-6", "step forward with right foot, then left"), step("1:35", "", "feet stay in place, knees bent"), step("1:41", "", "step right foot to the side")]
        self.assertEqual(self.weigh(named, once)[0], "differ")              # the same eight movements, counts heard by one reading only
        waltz = [step("1:10", "1-2-3"), step("1:50", "1-2-3")]
        self.assertEqual(self.weigh(FOUR, waltz)[0], "differ")
        self.assertEqual(self.weigh(FOUR, FOUR, aloud=(True, False))[0], "differ")      # one of them heard no counting

    def test_one_move_cut_into_its_counts_is_not_two_steps(self):
        whole = [step("1:04", "1-2-3-4", "start lying on the back, push up on count one, land, roll back down")]
        cut = [step("1:04", "1", "start on back, one leg bent"), step("1:06", "2", "push off the floor, lifting hips"), step("1:07", "3", "land on the floor with one foot"), step("1:11", "4", "return to the start")]
        self.assertEqual(self.weigh(whole, cut)[0], "differ")
        self.assertEqual(self.weigh(whole, [step("1:10", "1-8")])[0], "no_counts")     # neither reading found two counted steps


class StudyTests(unittest.TestCase):
    def test_two_readings_that_agree_replace_the_first_studys_short_list(self):
        rec = lesson(structure=[{"t": "1:00", "segment": "breakdown"}])
        llm = TwoModels([answer(TWO), answer(FOUR)])
        self.assertEqual(pedagogy.study_steps(rec, "Užičko kolo", llm), "ok")
        ex, st = rec["extraction"], rec["steps_study"]
        self.assertEqual([(s["t"], s["counts"], s["name"]) for s in ex["steps_taught"]], [("1:10", "1-2", "counts 1-2"), ("1:40", "3-4", "counts 3-4"), ("2:15", "5-6", "cross"), ("2:50", "7-8", "counts 7-8")])
        self.assertEqual(ex["steps_first_study"], [{"name": "basic step", "counts": "1-8", "description": "the whole dance"}])     # nothing is lost
        self.assertEqual((st["status"], st["agree"], st["likeness"], [r["model"] for r in st["readings"]], st["window"]["start_s"], st["window"]["end_s"], st["human_verified"], st["version"]),
                         ("ok", "same_counts", 1.0, ["lite-a", "lite-b"], 40, 520, False, pedagogy.STEPS_VERSION))
        self.assertEqual([(q["avoid"], q["start"], q["seconds"]) for q in llm.asked],                                              # the second reading is another model's,
                         [({"flash-the-writers"}, 40, 480), ({"flash-the-writers", "lite-a"}, 40, 480)])                           # and neither is the writer's
        self.assertIn("from 0:40 to 8:40", llm.asked[0]["user"])
        # the standard reads it as it reads any lesson: two or more steps with counts the teacher gave
        published = ({}, {"status": "researched", "profile": {}}, {"publish_gate": "publish"})
        self.assertIn("footwork_counts", readiness.evaluate(*published, lessons=[lesson()])["missing"])
        after = readiness.evaluate(*published, lessons=[rec])
        self.assertEqual(("footwork_counts" in after["missing"], after["via"]["footwork_counts"]), (False, "lesson"))
        # and the open file says where each step is shown and how the steps were read
        shown = door.lesson(rec)
        self.assertEqual((shown["steps"][0]["t"], shown["steps"][0]["seconds"], shown["steps_read"]["readings"], shown["steps_read"]["counts_alike"], shown["steps_read"]["checked_by_a_person"]),
                         ("1:10", 70, 2, 1.0, False))
        self.assertNotIn("steps_read", door.lesson(lesson()))

    def test_one_agreed_step_leads_the_first_studys_list_and_counts_on_the_line(self):
        kolo = "1-2-3 / 2-2-3 / 3-2-3 / 4-2-3"
        feet = "Right foot steps to the right, left foot crosses behind, right foot steps to the right, left foot lifts in front"
        first = [{"name": "Basic step", "counts": "", "description": "the kolo's step"}, {"name": "Turn under the arm", "counts": "", "description": "a variation"}, {"name": "Stamp", "counts": "", "description": "an accent"}]
        rec = lesson(steps=first, structure=[{"t": "0:30", "segment": "breakdown"}, {"t": "3:00", "segment": "slow_practice"}, {"t": "6:00", "segment": "music_practice"}])
        llm = TwoModels([answer([step("0:44", kolo, feet, name="Basic step")]), answer([step("0:44", kolo, feet.replace("to the right", "to the side"), name="Basic step")])])
        self.assertEqual((pedagogy.study_steps(rec, "Užičko kolo", llm), rec["steps_study"]["agree"]), ("ok", "one_step"))
        self.assertEqual([(s["name"], s["counts"]) for s in rec["extraction"]["steps_taught"]], [("Basic step", kolo), ("Turn under the arm", ""), ("Stamp", "")])   # nothing the first study listed is lost
        published = ({}, {"status": "researched", "profile": {}}, {"publish_gate": "publish"})
        before, after = readiness.evaluate(*published, lessons=[lesson(steps=first)]), readiness.evaluate(*published, lessons=[rec])
        self.assertEqual(("footwork_counts" in before["missing"], "footwork_counts" in after["missing"], after["via"]["footwork_counts"]), (True, False, "lesson"))
        # one counted step that the readers did not agree on is still one step short of two
        alone = lesson(steps=[{"name": "Basic step", "counts": kolo, "description": "x"}])
        self.assertIn("footwork_counts", readiness.evaluate(*published, lessons=[alone])["missing"])

    def test_readings_that_differ_change_nothing(self):
        rec = lesson()
        waltz = [step("1:10", "1-2-3"), step("1:50", "1-2-3")]
        self.assertEqual(pedagogy.study_steps(rec, "x", TwoModels([answer(FOUR), answer(waltz)])), "differ")
        self.assertEqual((rec["extraction"]["steps_taught"], "steps_first_study" in rec["extraction"], rec["steps_study"]["status"]),
                         ([{"name": "basic step", "counts": "1-8", "description": "the whole dance"}], False, "differ"))

    def test_a_teacher_who_does_not_count_is_written_down_as_that(self):
        rec = lesson(scheme="")
        uncounted = [step("1:10", ""), step("1:50", "")]
        self.assertEqual(pedagogy.study_steps(rec, "x", TwoModels([answer(uncounted, aloud=False), answer(uncounted, aloud=False)])), "no_counts")
        self.assertEqual(pedagogy.study_steps(lesson(), "x", TwoModels([answer([]), answer([step("1:10", "1-8")])])), "no_counts")

    def test_one_reading_alone_does_not_count_and_is_not_a_lost_question(self):
        rec, llm = lesson(), TwoModels([answer(FOUR)], models=("lite-a",))
        self.assertEqual(pedagogy.study_steps(rec, "x", llm), "one_reading")
        self.assertEqual((len(llm.asked), len(rec["steps_study"]["readings"]), rec["extraction"]["steps_taught"][0]["counts"]), (1, 1, "1-8"))
        rec, llm = lesson(), TwoModels([answer(FOUR), None])                          # the other model was asked and did not answer
        self.assertEqual((pedagogy.study_steps(rec, "x", llm), len(llm.asked)), ("one_reading", 2))
        self.assertEqual(pedagogy.study_steps(lesson(), "x", TwoModels([None])), "failed")


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cwd = os.getcwd()
        self.addCleanup(os.chdir, self.cwd)
        os.chdir(self.tmp.name)
        os.makedirs(pedagogy.VIDEOS_DIR)
        os.makedirs("pipeline_state")

    def test_the_question_goes_to_lessons_whose_dance_still_lacks_counted_steps(self):
        days_ago = lambda n: time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime(time.time() - n * 86400))
        line = {"near": {"state": "building", "missing": ["footwork_counts"]}, "far": {"state": "building", "missing": ["footwork_counts", "mistakes", "picture"]},
                "ready": {"state": "active_ready", "missing": []}, "other": {"state": "building", "missing": ["picture"]},
                "withheld": {"state": "teaching_withheld", "missing": ["footwork_counts"]}, "done": {"state": "building", "missing": ["footwork_counts"]},
                "silent": {"state": "building", "missing": ["footwork_counts"]}, "again": {"state": "building", "missing": ["footwork_counts", "mistakes"]},
                "wait": {"state": "building", "missing": ["footwork_counts"]}}
        jsave(os.path.join("pipeline_state", "active_ready.json"), {"profiles": line})
        recs = [lesson("near", "n1", scheme=""), lesson("near", "n2", scheme="1-2-3"), lesson("far", "f1"), lesson("ready", "r1"), lesson("other", "o1"), lesson("withheld", "w1"),
                lesson("done", "d1", steps_study={"version": pedagogy.STEPS_VERSION, "status": "ok", "asked_at": days_ago(40)}),
                lesson("silent", "s1", steps_study={"version": pedagogy.STEPS_VERSION, "status": "no_counts", "asked_at": days_ago(40)}),
                lesson("again", "a1", steps_study={"version": pedagogy.STEPS_VERSION, "status": "failed", "asked_at": days_ago(2)}),
                lesson("wait", "x1", steps_study={"version": pedagogy.STEPS_VERSION, "status": "one_reading", "asked_at": days_ago(0)}),      # no second reader today: tomorrow
                dict(lesson("near", "n3"), status="not_a_lesson")]
        for r in recs:
            jsave(os.path.join(pedagogy.VIDEOS_DIR, r["youtube_id"] + ".json"), r)
        picked = pedagogy.pick_step_targets(10)
        # nearest the line first; of a dance's lessons the one whose teacher was heard counting; one lesson a dance; nothing asked twice
        self.assertEqual([(slug, rec["youtube_id"]) for slug, path, rec in picked], [("near", "n2"), ("again", "a1"), ("far", "f1")])
        self.assertEqual([slug for slug, path, rec in pedagogy.pick_step_targets(1)], ["near"])
        self.assertEqual((pedagogy.pick_step_targets(0), len(pedagogy.pick_step_targets(10 ** 6))), ([], 3))        # none means none; the whole queue, for the stage's note
        self.assertEqual([slug for slug, path, rec in pedagogy.pick_step_targets(10, only={"far"})], ["far"])
        # a differing pair is asked again after a month, not before
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "f1.json"), lesson("far", "f1", steps_study={"version": pedagogy.STEPS_VERSION, "status": "differ", "asked_at": days_ago(10)}))
        self.assertNotIn("far", [slug for slug, path, rec in pedagogy.pick_step_targets(10)])
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "f1.json"), lesson("far", "f1", steps_study={"version": pedagogy.STEPS_VERSION, "status": "differ", "asked_at": days_ago(31)}))
        self.assertIn("far", [slug for slug, path, rec in pedagogy.pick_step_targets(10)])


    def test_readings_weighed_under_an_older_rule_are_weighed_again_and_nobody_is_asked(self):
        ten, twelve = "12-1-2-3-4-5-6-7-8-9-10", "12-1-2-3-4-5-6-7-8-9-10-11-12"
        read = lambda steps, model: dict(pedagogy.read_steps(answer(steps), 0, 600), model=model)
        a = read([step("2:10", ten, "alternating heel taps, weight on the left"), step("3:29", ten, "heel then toe of the right foot")], "lite-a")
        b = read([step("2:11", twelve, "heel taps alternating right and left"), step("3:28", twelve, "right heel, then right toe")], "lite-b")
        old = lambda status, readings, **more: dict({"version": 1, "asked_at": "2026-11-30T03:05:00Z", "status": status, "readings": readings}, **more)
        first = [{"name": "basic step", "counts": "1-8", "description": "the whole dance"}]
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "differed.json"), lesson("alegrias", "differed", steps_study=old("differ", [a, b], likeness=0.54)))
        spin = read([step("1:58", "1-2-3-4-5", "turning on the spot with the knife")], "lite-a")
        unseen = dict(read([], "lite-b"), steps=[{"t": "1:57", "name": "1", "counts": "1", "feet": "not shown", "body": ""}, {"t": "2:05", "name": "2", "counts": "2", "feet": "not shown", "body": ""}])
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "knife.json"), lesson("siva-afi", "knife", steps_study=old("differ", [spin, unseen])))
        was_ok = lesson("x", "wasok", steps=[{"name": "invented", "counts": "1-2", "description": "from the fuller reading", "t": "1:00"}],
                        steps_study=old("ok", [read([step("1:00", "1-2"), step("1:30", "3-4")], "lite-a"), read([step("5:00", "1-2"), step("5:30", "3-4")], "lite-b")], likeness=1.0))
        was_ok["extraction"]["steps_first_study"] = first
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "wasok.json"), was_ok)
        jsave(os.path.join(pedagogy.VIDEOS_DIR, "single.json"), lesson("y", "single", steps_study=old("one_reading", [a])))
        self.assertEqual(pedagogy.redecide(), 3)
        got = {k: jload(os.path.join(pedagogy.VIDEOS_DIR, k + ".json")) for k in ("differed", "knife", "wasok", "single")}
        now = pedagogy.STEPS_VERSION
        self.assertEqual({k: (v["steps_study"]["status"], v["steps_study"]["version"]) for k, v in got.items()},
                         {"differed": ("ok", now), "knife": ("no_counts", now), "wasok": ("differ", now), "single": ("one_reading", now)})
        self.assertEqual(([s["t"] for s in got["differed"]["extraction"]["steps_taught"]], got["differed"]["extraction"]["steps_first_study"], got["differed"]["steps_study"]["agree"]),
                         (["2:10", "3:29"], first, "same_moments"))
        self.assertEqual((got["wasok"]["extraction"]["steps_taught"], "steps_first_study" in got["wasok"]["extraction"]), (first, False))   # the first study's list comes back
        self.assertEqual(pedagogy.redecide(), 0)                                             # once


class EngineTests(unittest.TestCase):
    """The two things the steps question asks of the engine: a part of the video that need not begin at its start,
    and a second answer from a model other than the first."""

    def llm(self):
        with patch.object(spending, "_ALLOWANCE", spending.ModelAllowance(free_policy())), patch.dict("os.environ", {"GEMINI_API_KEY": "fixture"}):
            return common.LLM()

    def test_a_second_reading_is_another_models_and_the_part_of_the_video_is_named(self):
        llm, sent = self.llm(), []
        def http(url, **kw):
            sent.append((url.split("/models/")[1].split(":")[0], kw.get("json_body") or {}))
            return 200, json.dumps({"candidates": [{"content": {"parts": [{"text": "{\"ok\": true}"}]}}]}), {}
        with patch.object(common, "get_json", return_value=LISTED), patch.object(common, "http", side_effect=http), patch.object(common.time, "sleep"):
            self.assertEqual(llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", video_seconds=480, video_start=100), {"ok": True})
            first = llm.last_model
            self.assertEqual(llm.askable(video=True, avoid={first})[0], "gemini-3.1-flash-lite")
            self.assertEqual(llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", avoid={first}), {"ok": True})
            self.assertEqual((first, llm.last_model), ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"))
            meta = [[p["video_metadata"] for p in body["contents"][0]["parts"] if "video_metadata" in p][0] for model, body in sent]
            self.assertEqual(meta, [{"start_offset": "100s", "end_offset": "580s"}, {"start_offset": "0s", "end_offset": "480s"}])
            # nobody else to ask is not a question that went unanswered
            asked = llm.requests
            self.assertIsNone(llm.json("s", "u", video_url="https://www.youtube.com/watch?v=x", avoid=set(llm.gemini_models(False))))
            self.assertEqual((llm.requests, llm.unanswered, llm.last_model, len(sent)), (asked, 0, None, 2))


if __name__ == "__main__":
    unittest.main()
