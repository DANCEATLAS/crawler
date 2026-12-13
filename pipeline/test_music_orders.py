"""Orders for teaching music and the gate of the go moment (music_orders.py): only authenticated facts are handed to a maker,
a made piece is kept only when a measure that is not its maker's agrees with its order, and nothing is asked without the owner's go."""
import json
import os
import tempfile
import unittest

from . import music_orders as O

RESEARCH = "the dance's research"


def point(state, value=None, witnesses=None, **more):
    return dict({"state": state, "value": value, "witnesses": witnesses or []}, **more)


def card(slug="salsa", line=True, **change):
    """A music card as teaching_music.py writes it: salsa, with the three first facts held."""
    p = {"danced_to": point("held", "Salsa", ["works that Wikidata files under this name", "performers whom MusicBrainz users tag with it"]),
         "tempo": point("held", "its music runs at 160-220 bpm", [RESEARCH, "a measure of A, X", "a measure of B, Y"], beats_a_minute=[160, 220], measured=[97.4, 109.6, 126.9], say_otherwise=1),
         "counted": point("held", "teachers count it aloud to two, four or eight", ["the teacher A, in a filmed lesson", "the teacher B, in a filmed lesson"], count=7, say_otherwise=0),
         "instruments": point("one witness", ["congas", "piano"], [RESEARCH], would_make_it_held="the instruments credited on the style's recordings in MusicBrainz"),
         "form": point("one witness", "montuno", [RESEARCH]), "belongs_to": point("one witness", "United States, North America", [RESEARCH]),
         "key_and_mode": point("held", {"major": 2, "minor": 1, "keys": {}}, ["a measure of the sound of 3 recordings (AcousticBrainz)"]),
         "length": point("held", {"shortest": 269, "middle": 279, "longest": 306}, ["the length of 3 real recordings"])}
    p.update(change)
    out = {"contract": "da_music_card_v1", "slug": slug, "name": slug.title() + " (dance)", "on_the_starting_line": line, "care": {"the_tradition_is_named": "United States, North America"}}
    for part, keys in O.PARTS.items():
        out[part] = {k: p.get(k) or {"state": "missing"} for k in keys}
    return out


class Order(unittest.TestCase):
    def test_only_authenticated_facts_are_handed_to_a_maker(self):
        o = O.order(card())
        self.assertEqual((o["ready"], o["complete"], sorted(o["authenticated"])), (True, False, ["counted", "danced_to", "key_and_mode", "length", "tempo"]))
        self.assertEqual(o["authenticated"]["tempo"]["witnesses"][0], RESEARCH)                       # every fact keeps its witnesses
        self.assertNotIn("state", o["authenticated"]["tempo"])
        # a fact with one witness is not handed over: it is named as waiting, with what would authenticate it
        self.assertEqual(o["waits_for"]["instruments"], {"has": "one witness", "lacks": "the instruments credited on the style's recordings in MusicBrainz"})
        self.assertEqual(o["waits_for"]["form"], {"has": "one witness", "lacks": "a second witness that does not depend on the first"})
        self.assertEqual((o["waits_for"]["feel"]["has"], o["waits_for"]["feel"]["lacks"]), ("missing", O.FILLS["feel"]))
        self.assertNotIn("congas", json.dumps(o["authenticated"]) + o["asked_of_the_maker"])
        self.assertEqual(o["asked_of_the_maker"], "Teaching music for the dance Salsa. The music: Salsa. Teachers count it aloud to two, four or eight. No singing and no words: a voice is added over it in the lesson. "
                                                  "Room is left for that voice. Original: it leans on no one song and no one voice.")
        # a name on a label is a fact like any other: one witness says whose music it is, so the label does not name it and the piece could not be offered
        self.assertEqual((o["label"], o["the_label_names_its_tradition"], o["waits_for"]["belongs_to"]["has"]), ("Made music, for teaching.", False, "one witness"))
        named = O.order(card(belongs_to=point("held", "Cuba, Caribbean", [RESEARCH, "Wikidata"])))
        self.assertEqual((named["label"], named["the_label_names_its_tradition"], "belongs_to" in named["waits_for"]), ("Made music, for teaching. It learned from the tradition of Cuba, Caribbean.", True, False))

    def test_an_order_is_not_ready_while_one_of_the_three_first_facts_has_one_witness(self):
        o = O.order(card(tempo=point("one witness", "its music runs at 160-220 bpm", [RESEARCH], beats_a_minute=[160, 220], measured=[])))
        self.assertEqual((o["ready"], "levels" in o, "asked_of_the_maker" in o, o["waits_for"]["tempo"]["has"]), (False, False, False, "one witness"))
        self.assertFalse(O.order(card(danced_to=None))["ready"])
        # recordings that agree with each other do not say whether the dance runs at that speed, at half or at double
        o = O.order(card(tempo=point("held", "its music runs at about 104 beats a minute (or half, or double)", ["a measure of A, X", "a measure of B, Y"], beats_a_minute=[96, 112], measured=[103.0, 105.0])))
        self.assertEqual((o["ready"], "tempo" in o["authenticated"], o["waits_for"]["tempo"]["has"]), (False, False, "recordings that agree with each other"))

    def test_the_sound_itself_authenticated_makes_an_order_complete(self):
        full = {k: point("held", "x", ["a", "b"]) for k in ("instruments", "rhythm_as_a_grid", "feel", "harmony", "form")}
        self.assertEqual(O.order(card(danced_to=None, **full))["waits_for"]["danced_to"]["lacks"], O.FILLS["danced_to"])
        self.assertTrue(O.order(card(**full))["complete"])
        self.assertFalse(O.order(card(**dict(full, feel=None)))["complete"])

    def test_levels_are_the_styles_own_tempos(self):
        # 97.4 and 109.6 are salsa read at half its speed; 126.9 lies outside the span at any reading
        self.assertEqual(O.real_tempos([160, 220], [97.4, 109.6, 126.9]), [194.8, 219.2])
        # salsa is counted near 200 and a measure reads it near 100: a maker is handed both numbers
        self.assertEqual(O.levels([160, 220], [97.4, 109.6, 126.9]), [{"level": "slow", "beats_a_minute": 160, "a_measure_reads_about": 80}, {"level": "faster", "beats_a_minute": 184, "a_measure_reads_about": 92},
                                                                      {"level": "full", "beats_a_minute": 207, "a_measure_reads_about": 104}])
        self.assertEqual(O.levels([60, 60], [120.1, 126.0, 153.6]), [{"level": "full", "beats_a_minute": 60, "a_measure_reads_about": 120}])            # bossa nova, the other way
        self.assertEqual(O.levels([100, 160], [125.0, 126.0, 129.0]), [{"level": "slow", "beats_a_minute": 100}, {"level": "faster", "beats_a_minute": 113}, {"level": "full", "beats_a_minute": 126}])
        self.assertEqual(O.levels([100, 160], []), [{"level": "slow", "beats_a_minute": 100}, {"level": "faster", "beats_a_minute": 115}, {"level": "full", "beats_a_minute": 130}])
        self.assertEqual(O.levels([90, 90], [91.0]), [{"level": "full", "beats_a_minute": 90}])           # one tempo is one level
        self.assertEqual(O.levels([100, 108], [106.0]), [{"level": "slow", "beats_a_minute": 100}, {"level": "full", "beats_a_minute": 106}])
        self.assertEqual([l["beats_a_minute"] for l in O.order(card())["levels"]], [160, 184, 207])


class Gate(unittest.TestCase):
    def setUp(self):
        self.o = O.order(card())
        self.slow, self.full = self.o["levels"][0], self.o["levels"][-1]

    def test_a_piece_is_kept_only_when_a_measure_agrees_with_its_order(self):
        ok = O.gate(self.o, self.slow, {"bpm": 161.0})
        self.assertEqual((ok["accepted"], [c["ok"] for c in ok["checks"]]), (True, [True, True]))
        self.assertTrue(O.gate(self.o, self.slow, {"bpm": 80.4})["accepted"])                           # a measure reads a tempo at half as well
        slow = O.gate(self.o, self.slow, {"bpm": 172.0})                                                # in the style's span, and not the tempo ordered
        self.assertEqual((slow["accepted"], [c["ok"] for c in slow["checks"]]), (False, [False, True]))
        self.assertFalse(O.gate(self.o, self.full, {"bpm": 300.0})["accepted"])
        self.assertFalse(O.gate(self.o, self.slow, {})["accepted"])                                     # nothing measured: nothing kept
        self.assertFalse(O.gate(self.o, self.slow, None)["accepted"])

    def test_the_makers_word_is_one_witness_and_the_measure_is_the_second(self):
        self.assertTrue(O.gate(self.o, self.slow, {"bpm": 160.5}, {"bpm": 160})["accepted"])
        lie = O.gate(self.o, self.slow, {"bpm": 161.0}, {"bpm": 120})
        self.assertEqual((lie["accepted"], lie["checks"][-1]["check"], lie["checks"][-1]["ok"]), (False, "the maker's word and the measure agree", False))
        self.assertTrue(O.gate(self.o, self.slow, {"bpm": 161.0}, {"bpm": "fast"})["accepted"])         # a word that is no number is not a witness

    def test_what_a_measure_cannot_tell_is_said(self):
        v = O.gate(self.o, self.slow, {"bpm": 160.0})
        self.assertIn("its instruments", v["not_checked"])
        self.assertIn("that it has no singing: the measure cannot tell yet", v["not_checked"])
        sung = O.gate(self.o, self.slow, {"bpm": 160.0, "sung": True})
        self.assertEqual((sung["accepted"], sung["checks"][-1]["check"]), (False, "it has no singing"))
        self.assertTrue(O.gate(self.o, self.slow, {"bpm": 160.0, "sung": False})["accepted"])
        # salsa's measured recordings are two major and one minor: no mode is asked. Three that agree do not make a style; five do.
        self.assertIsNone(O.one_mode(self.o["authenticated"]["key_and_mode"]))
        self.assertIsNone(O.one_mode(point("held", {"major": 3, "minor": 0})))
        self.assertIsNone(O.one_mode(point("held", {"major": 1, "minor": 6})))
        minor = O.order(card(key_and_mode=point("held", {"major": 0, "minor": 5, "keys": {}}, ["a measure"])))
        self.assertIn("Its measured recordings are all in a minor key.", minor["asked_of_the_maker"])
        self.assertFalse(O.gate(minor, minor["levels"][0], {"bpm": 160.0, "mode": "major"})["accepted"])
        self.assertTrue(O.gate(minor, minor["levels"][0], {"bpm": 160.0, "mode": "minor"})["accepted"])
        self.assertIn("major or minor: the measure did not say", O.gate(minor, minor["levels"][0], {"bpm": 160.0})["not_checked"])


class Line(unittest.TestCase):
    def setUp(self):
        self.o = O.order(card())
        self.kept = []
        self.keep = lambda slug, level, sound: self.kept.append((slug, level)) or "store/%s-%s" % (slug, level)

    def test_nothing_is_asked_without_the_owners_go(self):
        self.assertEqual(O.allowed({}, {}), 0)
        self.assertEqual(O.allowed({"music_making": {"enabled": True, "most_pieces": 10}}, {}), 0)       # no words of his: no go
        self.assertEqual(O.allowed({"music_making": {"enabled": "yes", "authorization_reference": "go", "most_pieces": 10}}, {}), 0)
        go = {"music_making": {"enabled": True, "authorization_reference": "Owner, on the day: go", "most_pieces": 10}}
        self.assertEqual((O.allowed(go, {}), O.allowed(go, {"a/slow": {"tries": 2}, "a/full": {"tries": 1}}), O.allowed(go, {"a": {"tries": 30}})), (10, 7, 0))
        made, asked = O.produce([self.o], lambda o, l: self.fail("asked with no budget"), None, None, budget=0)
        self.assertEqual((made, asked), ({}, 0))

    def test_the_line_asks_measures_gates_and_keeps(self):
        make = lambda o, l: {"sound": b"x" * l["beats_a_minute"], "says": {"bpm": l["beats_a_minute"]}, "maker": "stand-in 1", "terms": "read on the day"}
        measure = lambda sound: {"bpm": float(len(sound)) + (30 if len(sound) == 184 else 0), "beats": [0.0, 0.4], "sung": False}       # the middle level comes back too fast
        made, asked = O.produce([self.o], make, measure, self.keep, budget=2, day="2027-01-01")
        self.assertEqual((asked, sorted(made), self.kept), (2, ["salsa/faster", "salsa/slow"], [("salsa", "slow")]))                      # the budget is the budget
        slow, faster = made["salsa/slow"], made["salsa/faster"]
        self.assertEqual((slow["accepted"], slow["kept_at"], slow["label"], slow["the_label_names_its_tradition"], slow["heard_by_a_person"], slow["maker"], slow["terms"], slow["beats"]),
                         (True, "store/salsa-slow", "Made music, for teaching.", False, False, "stand-in 1", "read on the day", [0.0, 0.4]))
        self.assertEqual((faster["accepted"], "kept_at" in faster, faster["tries"]), (False, False, 1))
        self.assertIn("its tempo is the tempo ordered", faster["why"])
        # the next night: what is kept is not asked again; a refused level is asked once more and then left
        made, asked = O.produce([self.o], make, measure, self.keep, made=made, budget=9, day="2027-01-02")
        self.assertEqual((asked, made["salsa/faster"]["tries"], made["salsa/full"]["accepted"], made["salsa/slow"]["on"]), (2, 2, True, "2027-01-01"))
        self.assertEqual(O.produce([self.o], make, measure, self.keep, made=made, budget=9)[1], 0)

    def test_a_maker_that_fails_keeps_nothing(self):
        def broken(o, l):
            raise TimeoutError("no answer")
        made, _ = O.produce([self.o], broken, lambda s: {"bpm": 160.0}, self.keep, budget=1)
        self.assertEqual((made["salsa/slow"]["accepted"], made["salsa/slow"]["why"], self.kept), (False, "the maker did not answer: TimeoutError", []))
        made, _ = O.produce([self.o], lambda o, l: {}, lambda s: {"bpm": 160.0}, self.keep, budget=1)
        self.assertEqual(made["salsa/slow"]["why"], "the maker returned no sound")
        def deaf(sound):
            raise ValueError("cannot read")
        made, _ = O.produce([self.o], lambda o, l: {"sound": b"x"}, deaf, self.keep, budget=1)
        self.assertEqual((made["salsa/slow"]["accepted"], made["salsa/slow"]["why"], self.kept), (False, "the measure failed: ValueError", []))


class Night(unittest.TestCase):
    def folder(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "public", "catalog", "m"))
        os.makedirs(os.path.join(root, "pipeline_state"))
        cards = {"salsa": card("salsa"), "bachata": card("bachata", line=False), "samba": card("samba", tempo=point("one witness", "100 bpm", [RESEARCH], beats_a_minute=[100, 100], measured=[])),
                 "mambo": card("mambo", tempo=None), "polka": card("polka", tempo=None, counted=None), "hora": card("hora", danced_to=None, tempo=None, counted=None)}
        for slug, c in cards.items():
            with open(os.path.join(root, "public", "catalog", "m", slug + ".json"), "w", encoding="utf-8") as fh:
                json.dump(c, fh)
        return root

    def read(self, root, *path):
        with open(os.path.join(root, *path), encoding="utf-8") as fh:
            return json.load(fh)

    def test_the_meter_of_the_go_moment(self):
        idx = O.index({c["slug"]: O.order(c) for c in (card("salsa", line=False), card("bachata"), card("samba", tempo=point("one witness", "x", [RESEARCH])), card("mambo", tempo=None), card("hora", danced_to=None, tempo=None, counted=None))})
        m = idx["meter"]
        self.assertEqual((m["dances"], m["ready"], m["ready_on_the_starting_line"], m["complete"], m["pieces_wanted"]), (5, 2, 1, 0, 6))
        self.assertEqual([o["slug"] for o in idx["queue"]], ["bachata", "salsa"])                        # the dances on the starting line first
        self.assertEqual(m["one_fact_away"], {"danced_to": [], "tempo": [{"dance": "mambo", "has": "missing"}, {"dance": "samba", "has": "one witness"}], "counted": []})
        self.assertEqual((m["lacking"], m["lacking_together"]), ({"danced_to": 1, "tempo": 3, "counted": 1}, {"tempo": 2, "danced_to + tempo + counted": 1}))
        self.assertEqual((m["the_sound"]["instruments"], m["the_sound"]["feel"]), ({"authenticated": 0, "one_witness": 5}, {"authenticated": 0, "one_witness": 0}))
        self.assertEqual((len(idx["at_go"]), idx["never"], m["ready_with_a_label_that_names_its_tradition"]), (7, O.NEVER, 0))

    def test_a_night_writes_the_orders_and_asks_no_maker(self):
        root = self.folder()
        called = []
        make = lambda o, l: called.append(1) or {"sound": b"x"}
        rec = O.run(root=root, make=make, measure=lambda s: {"bpm": 160.0}, keep=lambda *a: "kept")
        idx = self.read(root, "public", "catalog", "music_orders.json")
        self.assertEqual((called, rec["errors"], idx["contract"], idx["meter"]["ready"], idx["meter"]["pieces_wanted"], [o["slug"] for o in idx["queue"]]), ([], [], "da_music_orders_v1", 2, 6, ["salsa", "bachata"]))
        self.assertEqual(idx["the_line"], {"go_is_written": False, "pieces_that_may_still_be_asked": 0, "maker": None, "pieces_kept": 0, "pieces_refused": 0, "kept_and_not_heard_by_a_person": 0})
        self.assertFalse(os.path.exists(os.path.join(root, "pipeline_state", "music_made.json")))
        c = rec["counters"]
        self.assertEqual((c["orders_dances"], c["orders_ready"], c["pieces_wanted"], c["one_fact_away_tempo"], c["lacking_tempo"], c.get("pieces_asked")), (6, 2, 6, 2, 4, None))
        self.assertIn("no go is written", rec["notes"][0])
        day = idx["updated"]
        O.run(root=root)                                                                                 # a second night that changes nothing does not move the day
        self.assertEqual(self.read(root, "public", "catalog", "music_orders.json")["updated"], day)

    def test_the_go_moment_is_a_switch(self):
        root = self.folder()
        with open(os.path.join(root, "pipeline_state", "spending_policy.json"), "w", encoding="utf-8") as fh:
            json.dump({"music_making": {"enabled": True, "authorization_reference": "Owner, on the day: go", "most_pieces": 4}}, fh)
        make = lambda o, l: {"sound": b"x" * l["beats_a_minute"], "says": {"bpm": l["beats_a_minute"]}, "maker": "stand-in 1"}
        rec = O.run(root=root, make=make, measure=lambda s: {"bpm": float(len(s)), "sung": False}, keep=lambda slug, level, s: "store/%s-%s" % (slug, level))
        made, idx = self.read(root, "pipeline_state", "music_made.json"), self.read(root, "public", "catalog", "music_orders.json")
        self.assertEqual((rec["errors"], rec["counters"]["pieces_asked"], sorted(made), all(r["accepted"] for r in made.values())), ([], 4, ["bachata/slow", "salsa/faster", "salsa/full", "salsa/slow"], True))
        self.assertEqual(idx["the_line"], {"go_is_written": True, "pieces_that_may_still_be_asked": 0, "maker": None, "pieces_kept": 4, "pieces_refused": 0, "kept_and_not_heard_by_a_person": 4})
        rec = O.run(root=root, make=make, measure=lambda s: {"bpm": float(len(s))}, keep=lambda *a: "kept")   # the most pieces he allowed are asked: nothing more
        self.assertEqual((rec["counters"].get("pieces_asked"), len(self.read(root, "pipeline_state", "music_made.json"))), (None, 4))
        # the go written and a maker named with no adapter: the night says so and asks nothing
        root, old = self.folder(), os.environ.get("MUSIC_MAKER")
        with open(os.path.join(root, "pipeline_state", "spending_policy.json"), "w", encoding="utf-8") as fh:
            json.dump({"music_making": {"enabled": True, "authorization_reference": "Owner, on the day: go", "most_pieces": 4}}, fh)
        try:
            os.environ["MUSIC_MAKER"] = "a_maker_nobody_wrote"
            rec = O.run(root=root)
            self.assertEqual((len(rec["errors"]), "cannot run" in rec["errors"][0], os.path.exists(os.path.join(root, "pipeline_state", "music_made.json"))), (1, True, False))
            os.environ["MUSIC_MAKER"] = "../etc"
            self.assertIn("not the plain name", O.run(root=root)["errors"][0])
        finally:
            if old is None:
                os.environ.pop("MUSIC_MAKER", None)
            else:
                os.environ["MUSIC_MAKER"] = old
