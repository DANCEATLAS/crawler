"""The person (person.py): a need is answered by witnesses, a denial is not a mention, what a writer proposed is not a witness,
and a need that nothing answers is counted and said."""
import json
import os
import tempfile
import unittest

from . import person as P


def doc(state="published", formation="", space="", partnering="", jumps="", feel="", difficulty="", avoid="", signature=(), why="", story="", moods=(), era="", unesco=False,
        lessons=(), tutorials=(), tempo=None, adaptations=None):
    profile = {"movement_profile": {"formation_and_space": space, "partnering": partnering, "levels_and_jumps": jumps, "tempo_feel": feel, "difficulty": difficulty, "what_to_avoid": avoid,
                                    "signature_moves": [{"name": n, "description": t} for n, t in signature]},
               "teaching": {"formation": formation}, "music_profile": {"mood_keywords": list(moods), "tempo_bpm": tempo},
               "sections": {"occasions_and_meaning": why, "origins_and_history": story}}
    if adaptations:
        profile["adaptations"] = adaptations
    return {"name": "X", "state": state, "profile": profile, "card": {"era": era, "unesco": unesco, "tutorials": [{"title": t} for t in tutorials]},
            "lessons": [dict({"title": "", "level": "", "steps": [], "cues": []}, **l) for l in lessons]}


def found(d, words=None, cross=None):
    return P.read(P.Dance("x", d, words, cross))


class Readers(unittest.TestCase):
    def test_a_denial_is_not_a_mention(self):
        self.assertTrue(P.mentions("the dancers jump and turn", P.JUMP))
        self.assertFalse(P.mentions("grounded footwork with optional acrobatics and no jumps", P.JUMP))
        self.assertFalse(P.mentions("danced without a partner", P.PARTNER))
        self.assertTrue(P.mentions("no props are used; partners face each other", P.PARTNER))          # the denial is of something else
        self.assertFalse(P.mentions("", P.JUMP))

    def test_two_kinds_of_witness_hold_a_need_and_one_kind_does_not(self):
        f = found(doc(formation="Couples in closed position", lessons=[{"title": "Tango basics", "level": "beginner", "cues": ["leader steps forward"]}], difficulty="beginner"))
        self.assertEqual(f["with_a_partner"], [P.W_RESEARCH, P.W_LESSON])
        self.assertEqual(f["easy_to_begin"], [P.W_RESEARCH, P.W_LESSON])
        self.assertEqual(found(doc(formation="Couples in closed position"))["with_a_partner"], [P.W_RESEARCH])
        self.assertNotIn("with_a_partner", found(doc(formation="Solo; danced without a partner", partnering="None; a solo dance")))
        self.assertEqual(found(doc(formation="Solo; danced without a partner", partnering="None; a solo dance"))["alone"], [P.W_RESEARCH])
        # a step called a circle is not a circle of dancers
        self.assertNotIn("in_a_group", found(doc(formation="Partnered", lessons=[{"title": "Lindy hop", "steps": [{"name": "Lindy circle"}]}])))
        self.assertEqual(found(doc(formation="A closed circle of dancers", lessons=[{"title": "Hora", "cues": ["join hands in a circle"]}]))["in_a_group"], [P.W_RESEARCH, P.W_LESSON])

    def test_the_body_is_read_from_the_research_and_from_the_teachers_words(self):
        f = found(doc(jumps="Grounded footwork with optional acrobatics", signature=[("Hip circle", "the hips trace a circle"), ("Whack", "the forearm and hand drive up")], avoid="bouncing the torso",
                      feel="slow and flowing"), words=["hip", "arm"], cross={"tempo": {"held": True, "beats_a_minute": [60, 90]}})
        self.assertEqual((f["feet_stay_on_the_ground"], f["hips"], f["arms_and_hands"], f["gentle"]), ([P.W_RESEARCH], [P.W_RESEARCH, P.W_WORDS], [P.W_RESEARCH, P.W_WORDS], [P.W_RESEARCH, P.W_MEASURE]))
        self.assertNotIn("jumps_and_leaps", f)
        self.assertNotIn("bounces", found(doc(feel="a bouncing pulse", avoid="bouncing too high")))      # what its teachers warn against is not what it does
        self.assertEqual(found(doc(feel="a light bouncing pulse"), words=["bounce"])["bounces"], [P.W_RESEARCH, P.W_WORDS])
        f = found(doc(jumps="High jumps and leaps", feel="fast and driving"), words=["hop"], cross={"tempo": {"held": False, "beats_a_minute": [150, 190]}})
        self.assertEqual((f["jumps_and_leaps"], f["vigorous"]), ([P.W_RESEARCH, P.W_WORDS], [P.W_RESEARCH]))                     # a tempo no measure agreed with is no witness
        self.assertNotIn("gentle", found(doc(feel="slow at first, then fast")))

    def test_what_for_and_what_kind(self):
        f = found(doc(why="Danced at weddings and village festivals; never at funerals", story="It became the national dance. UNESCO inscribed it in 2019. It was shown in a film.", moods=["festive", "Sensual"],
                      era="1970s Bronx", unesco=True, tutorials=["Wedding first dance tutorial"]))
        self.assertEqual((f["weddings"], f["inscribed_by_unesco"], f["a_national_symbol"], f["modern"], f["made_famous_by_film_tv_or_viral"]),
                         ([P.W_RESEARCH, P.W_LESSON], [P.W_UNESCO, P.W_RESEARCH], [P.W_RESEARCH], [P.W_RESEARCH], [P.W_RESEARCH]))
        self.assertEqual((f["festivals_and_carnival"], f["joyful"], f["sensual_and_romantic"]), ([P.W_RESEARCH], [P.W_RESEARCH], [P.W_RESEARCH]))
        self.assertNotIn("modern", found(doc(era="Traditional; codified late 19th-20th c.; globalized 1994")))
        self.assertNotIn("modern", found(doc(era="18th century")))
        self.assertEqual(found(doc(story="The dance is performed mainly by women at marriages"))["danced_by_women"], [P.W_RESEARCH])

    def test_what_a_writer_proposed_is_not_a_witness(self):
        d = P.Dance("x", doc(adaptations={"children": {"game_version": "a freeze game"}, "seniors": {"seated_version": "tap the feet from a chair"}, "derived": True}))
        self.assertEqual((sorted(d.proposed), d.seated_proposed, P.read(d)), (["children", "seniors"], True, {}))
        self.assertEqual(found(doc(tutorials=["Salsa for kids"]))["young_children"], [P.W_LESSON])
        self.assertEqual(found(doc(tutorials=["Chair salsa for seniors"])).keys() & {"older_people", "seated"}, {"older_people", "seated"})


class Map(unittest.TestCase):
    def dances(self):
        tango = doc(state="active_ready", formation="Couples in closed position", difficulty="beginner", lessons=[{"title": "Tango for beginners", "level": "beginner", "cues": ["the leader walks"]}],
                    adaptations={"children": {"game_version": "x"}, "derived": True})
        hora = doc(formation="A circle of dancers holding hands", moods=["festive"])
        return [P.Dance("tango", tango), P.Dance("hora", hora), P.Dance("nothing", doc())]

    def test_the_map_counts_what_is_held_what_has_one_witness_and_what_nothing_answers(self):
        out = P.compute(self.dances())
        n, m = out["needs"], out["meter"]
        self.assertEqual((n["with_a_partner"]["dances_held"], n["with_a_partner"]["held_on_the_starting_line"], n["in_a_group"]["dances_with_one_witness"], n["joyful"]["a_second_witness_is_possible"]), (1, 1, 1, False))
        self.assertEqual(out["by_need"]["with_a_partner"], {"held": [{"dance": "tango", "ready": True, "witnesses": [P.W_RESEARCH, P.W_LESSON]}], "one witness": []})
        self.assertEqual(out["by_need"]["in_a_group"]["one witness"], ["hora"])
        self.assertEqual((n["young_children"]["dances_held"], n["young_children"]["proposed_by_the_writer_and_checked_against_nothing"]), (0, 1))
        self.assertEqual((m["dances"], m["on_the_starting_line"], m["needs"], m["needs_with_a_reader"], m["needs_no_reader_exists_for"], m["dances_that_answer_no_need"]), (3, 1, len(P.NEEDS) + len(P.NO_READER), len(P.NEEDS), 6, 1))
        self.assertEqual((m["needs_held_for_some_dance"], m["needs_with_one_witness_only"]), (2, 3))                # a circle; and "festive" is read twice: a mood, and a festival
        self.assertIn("BDF never prescribes", out["nothing_answers"]["for_an_ailment"]["what_would_answer_it"])
        # every need stands in one group, and every phrase of the owner's leads to needs that exist
        self.assertEqual(sorted(x for g in out["groups"] for x in g["needs"]), sorted(list(P.NEEDS) + list(P.NO_READER)))
        self.assertTrue(all(x in P.NEEDS or x in P.NO_READER for _, ids in P.THE_OWNER_ASKED for x in ids))
        asked = {a["his_words"]: a for a in out["the_owner_asked"]}
        self.assertEqual((asked["duo dancing"]["dances_held"], asked["duo dancing"]["nothing_answers"], asked["physical ailments: blood circulation, back pain; strengthen the legs"]["nothing_answers"]),
                         (1, ["alone_at_home_for_a_dance_of_two_or_of_many"], ["for_an_ailment"]))
        self.assertEqual(json.loads(json.dumps(out)), out)                                               # nothing in it that a file would change

    def test_a_night_writes_the_map_and_leaves_out_what_is_never_taught(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "public", "catalog"))
        os.makedirs(os.path.join(root, "pipeline_state"))
        from . import near
        real, docs = near.load_docs, {"tango": doc(formation="Couples"), "secret": dict(doc(formation="Couples"), card={"_is_sacred": True}), "raw": dict(doc(formation="Couples"), profile=None)}
        near.load_docs = lambda r: docs
        try:
            rec = P.run(root=root)
            with open(os.path.join(root, "public", "catalog", "person.json"), encoding="utf-8") as fh:
                out = json.load(fh)
            self.assertEqual((rec["errors"], out["contract"], out["meter"]["dances"], rec["counters"]["needs_with_one_witness_only"], out["by_need"]["with_a_partner"]["one witness"]), ([], "da_person_v1", 1, 1, ["tango"]))
            day = out["updated"]
            P.run(root=root)
            with open(os.path.join(root, "public", "catalog", "person.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["updated"], day)
        finally:
            near.load_docs = real
