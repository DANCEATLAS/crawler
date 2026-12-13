"""The red team (redteam.py): what a chair names is a candidate kept with who named it, the same thing named twice is counted
and not doubled, a known gap said again is dropped, and the team measures itself."""
import json
import os
import tempfile
import unittest

from . import redteam as R


class Models:
    """Two free models that answer what the test gives them, in turn."""

    def __init__(self, *answers, enabled=True, names=("flash-lite-a", "flash-lite-b")):
        self.answers, self.enabled, self.names, self.requests, self.last_model, self.asked = list(answers), enabled, names, 0, None, []

    def askable(self, avoid=None):
        return [n for n in self.names if n not in (avoid or [])]

    def json(self, system, user, temperature=0.2, max_tokens=4000, avoid=None):
        self.requests += 1
        self.asked.append((system, user, tuple(avoid or ())))
        answer = self.answers.pop(0) if self.answers else None
        self.last_model = None if answer is None else self.askable(avoid)[0]
        return answer


def named(*whats, wrong="", chair=""):
    return {"missing": [{"what": w, "why": "it fails a person", "fill": "a free table", "count": "dances with it"} for w in whats], "wrong": wrong, "chair": chair}


class Words(unittest.TestCase):
    def test_two_wordings_of_one_thing_are_one_candidate(self):
        a = R.words("No published energy cost (MET) is held for any dance")
        b = R.words("The energy cost of each dance, as published MET values, is missing")
        self.assertTrue(R.same(a, b))
        self.assertFalse(R.same(a, R.words("Nothing says which dances a pregnant person should avoid")))
        self.assertFalse(R.same(R.words("energy cost"), R.words("energy cost of music")))            # two shared words are not enough
        self.assertEqual(R.words("The dances are missing things for dancing learners"), set())

    def test_the_known_gaps_are_read_from_the_register(self):
        root = tempfile.mkdtemp()
        with open(os.path.join(root, "VULNERABILITIES.md"), "w", encoding="utf-8") as fh:
            fh.write("# x\n\n- **A1. The mentor can rarely name a song.** Has: ...\n- **A1b. Most dances are danced to a music with another name.** x\n  **Not a gap.** y\n- **I3. A friend for a child is a regulated thing.**\n")
        self.assertEqual(R.known(root), ["A1. The mentor can rarely name a song.", "A1b. Most dances are danced to a music with another name.", "I3. A friend for a child is a regulated thing."])
        self.assertEqual(R.known(tempfile.mkdtemp()), [])

    def test_every_chair_meets_every_part(self):
        met = {(R.seats(t)[0][0], R.seats(t)[1][0]) for t in range(len(R.CHAIRS) * len(R.PARTS))}
        self.assertEqual(len(met), len(R.CHAIRS) * len(R.PARTS))
        self.assertEqual((R.seats(0)[0][0], R.seats(0)[1][0], len({c[0] for c in R.CHAIRS})), ("parent_of_a_small_child", "mentor", len(R.CHAIRS)))


class Sitting(unittest.TestCase):
    def setUp(self):
        self.chair, self.part = R.CHAIRS[2], R.PARTS[3]                                                # the physiotherapist, before "the person"
        self.gaps = ["B3. Nothing tells a camera what to look for.", "E4. Children and the camera"]

    def test_the_sheet_shows_a_chair_what_the_library_holds(self):
        drill = {"library": {"listed": 1611, "published": 1103, "may_be_taught": 849, "on_the_starting_line": 170},
                 "lines": [{"part": "people", "the_mentor": "offers a seated version", "state": "not made yet"}, {"part": "music", "the_mentor": "names a song", "state": "counted", "in_the_library": {"have": 220, "of": 849}}]}
        person = {"needs": {"gentle": {"says": "it is slow or gentle", "dances_held": 1, "dances_with_one_witness": 113}}, "nothing_answers": {"for_an_ailment": {"a_person_asks": "a dance for back pain"}}}
        lines = R.sheet(self.part, drill, {}, {}, person)
        self.assertEqual(lines, ["The road of a dance: 1611 listed, 1103 published, 849 may be taught, 170 on the starting line (every line there).", "- The mentor offers a seated version: nobody makes this yet",
                                 "- A person asks for 'it is slow or gentle': held by two witnesses for 1 dances, by one witness for 113", "- A person asks for 'a dance for back pain': nothing in the library answers"])
        music = R.sheet(R.PARTS[1], drill, {"points": {"tempo": {"held": 25, "one_witness": 200, "missing": 618}}}, {"meter": {"ready": 6, "dances": 843}}, person)
        self.assertEqual(music[1:], ["- The mentor names a song: 220 of 849 dances", "- Music, tempo: held by two witnesses for 25 dances, by one for 200, by none for 618",
                                     "- Orders for teaching music that hold only authenticated facts: 6 ready of 843; none was ever made."])

    def test_two_models_are_asked_and_neither_is_believed(self):
        llm = Models(named("No published energy cost is held for any dance", "Nothing tells a camera what it should look for in the learner"),
                     named("The published energy cost of each kind of dance is not held", "Nothing says which dances a pregnant person should avoid", wrong="The seated versions were written by a model and nobody checked them", chair="A midwife"))
        answers = R.ask(llm, self.chair, self.part, ["- x"], self.gaps, ["an old candidate"])
        self.assertEqual(([m for m, _ in answers], llm.requests, llm.asked[0][2], llm.asked[1][2]), (["flash-lite-a", "flash-lite-b"], 2, (), ("flash-lite-a",)))
        self.assertIn("YOUR CHAIR: a physiotherapist", llm.asked[0][0])
        self.assertIn("- B3. Nothing tells a camera what to look for.", llm.asked[0][1])
        self.assertIn("- an old candidate", llm.asked[0][1])
        state = {}
        n = R.take(state, answers, self.chair, self.part, self.gaps, "2026-12-13")
        self.assertEqual(n, {"named": 4, "new": 2, "named_again": 1, "said_again_what_is_known": 1})
        first, second = state["candidates"]
        self.assertEqual((first["id"], first["what"], [(b["chair"], b["model"]) for b in first["named_by"]]), ("R1", "No published energy cost is held for any dance", [("physiotherapist", "flash-lite-a"), ("physiotherapist", "flash-lite-b")]))
        self.assertEqual((second["id"], second["named_by"][0]["part"], state["said_to_be_wrong"][0]["says"][:24], state["chairs_named_as_missing"][0]["who"]), ("R2", "person", "The seated versions were", "A midwife"))
        # another night, another chair names the same thing: counted, not doubled; the same chair and model again: not counted twice
        n = R.take(state, [("flash-lite-a", named("Energy cost per dance as published is not held anywhere"))], R.CHAIRS[3], self.part, self.gaps, "2026-12-14")
        self.assertEqual((n["named_again"], len(state["candidates"]), len(state["candidates"][0]["named_by"])), (1, 2, 3))
        self.assertEqual(R.take(state, [("flash-lite-a", named("Energy cost per dance as published is not held anywhere"))], R.CHAIRS[3], self.part, self.gaps, "2026-12-15")["named_again"], 0)
        # an answer that is not what was asked for is not filed
        self.assertEqual(R.take(state, [("m", {"missing": "nothing"}), ("m", {"missing": [{"what": "x"}, "y", None]})], self.chair, self.part, self.gaps, "d")["named"], 0)

    def test_one_model_alone_still_sits_and_nobody_is_nobody(self):
        only = Models(named("Nothing says how much floor a dance needs"), names=("flash-lite-a",))
        self.assertEqual((len(R.ask(only, self.chair, self.part, [], [], [])), only.requests), (1, 1))
        silent = Models(None)
        self.assertEqual((R.ask(silent, self.chair, self.part, [], [], []), silent.requests), ([], 1))

    def test_the_team_measures_itself(self):
        state = {"candidates": [{"id": "R1", "what": "a", "named_by": [{"chair": "physiotherapist", "model": "m1"}, {"chair": "older_beginner", "model": "m2"}]},
                                {"id": "R2", "what": "b", "named_by": [{"chair": "physiotherapist", "model": "m1"}]}, {"id": "R3", "what": "c", "named_by": [{"chair": "larger_rival", "model": "m1"}]}],
                 "sat": {"physiotherapist": 3, "older_beginner": 1, "larger_rival": 3}}
        chairs, models = R.score(state, {"R1": {"verdict": "confirmed", "as": "I2"}, "R3": {"verdict": "dismissed", "why": "not a gap"}})
        self.assertEqual(chairs["physiotherapist"], {"named": 2, "confirmed": 1, "already_known": 0, "dismissed": 0, "waiting": 1, "sat": 3, "to_replace": False})
        self.assertEqual((chairs["larger_rival"]["to_replace"], chairs["older_beginner"]["confirmed"], models["m1"]["named"], models["m1"]["confirmed"], models["m2"]["named"]), (True, 1, 3, 1, 1))
        self.assertFalse(R.score(state, {})[0]["larger_rival"]["to_replace"])                           # nothing was judged yet: nobody is replaced on silence


class Night(unittest.TestCase):
    def folder(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "public", "catalog"))
        os.makedirs(os.path.join(root, "pipeline_state"))
        with open(os.path.join(root, "VULNERABILITIES.md"), "w", encoding="utf-8") as fh:
            fh.write("- **B3. Nothing tells a camera what to look for.** x\n")
        return root

    def read(self, root, *path):
        with open(os.path.join(root, *path), encoding="utf-8") as fh:
            return json.load(fh)

    def test_a_night_seats_one_chair_and_files_what_it_named(self):
        root = self.folder()
        rec = R.run(root=root, llm=Models(named("Nothing says how long a small child can keep at one game"), named("How long a small child keeps at one game is not said anywhere", "No rule says when the mentor must stop for a tired child")))
        out, state = self.read(root, "public", "catalog", "redteam.json"), self.read(root, "pipeline_state", "redteam.json")
        self.assertEqual((rec["errors"], rec["counters"]["sittings"], rec["counters"]["questions"], rec["counters"]["new"], rec["counters"]["named_again"], rec["counters"]["gaps_the_register_names"]), ([], 1, 2, 2, 1, 1))
        self.assertEqual((out["contract"], out["nights"], out["tonight"]["chair"], out["tonight"]["part"], out["next"], out["candidates"]["waiting_for_a_judgement"], out["candidates"]["named_by_two_models"]),
                         ("da_redteam_v1", 1, "parent_of_a_small_child", "mentor", {"chair": "kindergarten_teacher", "part": "music"}, 2, 1))
        self.assertEqual((out["waiting"][0]["id"], out["waiting"][0]["models"], state["turn"], state["sat"]), ("R1", ["flash-lite-a", "flash-lite-b"], 1, {"parent_of_a_small_child": 1}))
        # a judgement written by hand in a session takes the candidate out of the waiting list and into the score
        with open(os.path.join(root, "pipeline_state", "redteam_judged.json"), "w", encoding="utf-8") as fh:
            json.dump({"R1": {"verdict": "confirmed", "as": "I9", "on": "2026-12-14"}}, fh)
        R.run(root=root, llm=Models(named("Nothing says how long a small child can keep at one game")))
        out = self.read(root, "public", "catalog", "redteam.json")
        self.assertEqual((out["nights"], out["candidates"]["confirmed"], [c["id"] for c in out["waiting"]], out["the_team_measures_itself"]["chairs"]["parent_of_a_small_child"]["confirmed"]), (2, 1, ["R2"], 1))

    def test_a_night_with_no_model_does_not_sit_and_does_not_fail(self):
        root = self.folder()
        rec = R.run(root=root, llm=Models(enabled=False))
        self.assertEqual((rec["errors"], rec["counters"].get("sittings"), "did not sit" in rec["notes"][0], self.read(root, "public", "catalog", "redteam.json")["tonight"]), ([], None, True, {"sat": False}))
        self.assertFalse(os.path.exists(os.path.join(root, "pipeline_state", "redteam.json")))
        rec = R.run(root=root, llm=Models(None))                                                         # asked, and nobody answered: the same chair sits tomorrow
        self.assertEqual((rec["counters"]["sittings_nobody_answered"], self.read(root, "public", "catalog", "redteam.json")["next"]["chair"]), (1, "parent_of_a_small_child"))
