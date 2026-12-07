"""The music of a style from two open catalogues, and the beat of a recording: by rule, with stand-ins for the services."""
import unittest

from . import canon, music, tempo


def row(qid, title, who, year, links, genres=1):
    return {"s": {"value": "http://www.wikidata.org/entity/" + qid}, "sLabel": {"value": title}, "who": {"value": who}, "date": {"value": year + "-01-01T00:00:00Z" if year else ""}, "links": {"value": str(links)},
            "genres": {"value": str(genres)}}


def artist(name, mbid, **tags):
    return {"name": name, "id": mbid, "tags": [{"name": k.replace("_", " "), "count": v} for k, v in tags.items()]}


class Rep:
    def __init__(self):
        self.counters, self.notes = {}, []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)


class Refusal(Exception):
    def __init__(self, code):
        super().__init__("refused")
        self.code = code


class Canon(unittest.TestCase):
    SALSA = [row("Q1", "I Wanna", "Marija Naumova", "2002", 26, 2), row("Q2", "Hips Don't Lie", "", "2006", 26, 3), row("Q3", "Let's Get Loud", "Jennifer Lopez", "2000", 22, 1),
             row("Q4", "No Me Ames", "Jennifer Lopez|Marc Anthony", "1999", 19, 2), row("Q5", "Q5", "", "", 7), row("Q6", "Quimbara", "Celia Cruz", "1974", 4, 1),
             row("Q7", "Pedro Navaja", "Willie Colón & Rubén Blades", "1978", 4, 1), row("Q8", "quimbara", "Celia Cruz", "1974", 1, 1), row("Q9", "La Rebelión", "", "", 2, 1)]

    def catalogues(self, asked):
        def ask_wd(q):
            asked.append(q)
            return {"results": {"bindings": [row("Q20", "Siembra", "Willie Colón & Rubén Blades", "1978", 7), row("Q21", "A pop album", "Somebody Else", "2010", 30, 4)] if "wd:Q482994" in q else self.SALSA}}

        def ask_mb(path, params):
            asked.append(params["query"])
            if " AND (" in params["query"]:                            # the performers of these songs: which of them are tagged with the style
                return {"artists": [artist("Marc Anthony", "a1", salsa=3, latin=2), artist("Celia Cruz", "a2", Salsa=1), artist("Willie Colón", "a3", salsa=7), artist("Jennifer Lopez", "a4", pop=36, salsa=1),
                                    artist("Marija Naumova Tribute Band", "a5", salsa=1)]}
            return {"artists": [artist("Héctor Lavoe", "b1", salsa=2), artist("Willie Colón", "a3", salsa=7), artist("Somebody", "b3", salsa_romantica=4)]}
        return ask_wd, ask_mb

    def test_a_song_is_as_strong_as_its_witnesses_and_fame_alone_does_not_put_it_first(self):
        asked, store, rep = [], {}, Rep()
        canon.gather(store, [("salsa", "Salsa (dance)", True)], *self.catalogues(asked), "2026-12-07", rep)
        got = store["salsa"]
        self.assertEqual([(s["title"], s["strength"], s["two_sources"]) for s in got["songs"]],
                         [("Pedro Navaja", 2, True), ("Quimbara", 2, True),                                   # two witnesses, and salsa is the only genre the song is filed under
                          ("No Me Ames", 2, True),                                                             # two witnesses; one genre of two
                          ("Let's Get Loud", 1, False), ("La Rebelión", 1, False),                              # one catalogue, and salsa is the only genre it gives the song
                          ("Hips Don't Lie", 0, False), ("I Wanna", 0, False)])                                # the most written about, and salsa is one genre of several
        no_me_ames = got["songs"][2]
        self.assertEqual((no_me_ames["performers"], no_me_ames["year"], no_me_ames["articles"], no_me_ames["genres"]), (["Marc Anthony", "Jennifer Lopez"], "1999", 19, 2))      # the performer tagged with the style stands first
        self.assertEqual(no_me_ames["witnesses"], ["its performer is tagged with the style in MusicBrainz"])
        self.assertEqual([(a["name"], a["tagged"], a["strength"]) for a in got["performers"]], [("Willie Colón", 7, 2), ("Héctor Lavoe", 2, 1)])       # "salsa romantica" is another tag
        self.assertEqual((got["second_catalogue"], got["the_tag_means_this_music"]), (True, True))
        self.assertEqual([(a["title"], a["strength"]) for a in got["albums"]], [("Siembra", 2), ("A pop album", 0)])
        self.assertEqual((got["rules"], got["asked_as"], got["asked_on"]), (canon.RULES, "Salsa", "2026-12-07"))
        self.assertIn('"salsa"@en "Salsa"@en "salsa music"@en', asked[0])                                      # what the page adds in brackets is not the style's name
        self.assertEqual(asked[2], 'tag:"salsa"')
        self.assertTrue(asked[3].startswith('tag:"salsa" AND (artist:"Marija Naumova" OR artist:"Jennifer Lopez" OR artist:"Marc Anthony" OR artist:"Celia Cruz" OR artist:"Willie Colón & Rubén Blades" OR artist:"Willie Colón" OR artist:"Rubén Blades"'))
        c = rep.counters
        self.assertEqual((c["dances_with_a_song"], c["dances_with_five_songs"], c["songs_held_by_two_sources"], c["songs_one_catalogue_files_under_the_style_alone"], c["songs_kept_and_not_offered"]), (1, 0, 3, 2, 2))

    def test_a_works_own_title_is_a_witness_and_a_tag_with_no_work_behind_it_is_not(self):
        hustle = [row("Q1", "San Francisco Hustle", "Silver Convention", "1976", 0, 2), row("Q2", "Disco Inferno", "The Trammps", "1976", 30, 3), row("Q3", "Waltzes, Op. 34", "", "1838", 6, 1)]
        ask_wd = lambda q: {"results": {"bindings": [] if "wd:Q482994" in q else hustle}}
        ask_mb = lambda path, params: {"artists": [] if " AND (" in params["query"] else [artist("A rapper", "r1", hustle=2, rap=5), artist("Another", "r2", hustle=1)]}
        store, rep = {}, Rep()
        canon.gather(store, [("hustle", "Hustle", True)], ask_wd, ask_mb, "2026-12-07", rep)
        got = store["hustle"]
        self.assertEqual([(s["title"], s["strength"], s["witnesses"]) for s in got["songs"]],
                         [("San Francisco Hustle", 2, ["its own title names the style"]), ("Waltzes, Op. 34", 1, []), ("Disco Inferno", 0, [])])
        self.assertEqual(([w["strength"] for w in got["performers"]], got["the_tag_means_this_music"]), ([0, 0], False))       # under this tag stand people for whom the word means something else
        self.assertEqual((rep.counters["dances_with_three_performers"], rep.counters["dances_whose_tag_is_not_shown_to_mean_their_music"]), (0, 1))
        self.assertTrue(canon.names_the_style("Waltzes, Op. 34", "Waltz") and canon.names_the_style("Jalousie 'Tango Tzigane'", "Tango (dance)") and canon.names_the_style("Mazurkas, Op. 17", "Mazurka"))
        self.assertFalse(canon.names_the_style("Tangled Up in Blue", "Tango") or canon.names_the_style("Salsation", "Salsa") or canon.names_the_style("Anything", ""))      # whole words only

    def test_the_names_a_catalogue_may_use_and_the_performers_inside_a_joint_credit(self):
        self.assertEqual(canon.labels("Cha-cha-cha (dance)"), ["cha-cha-cha", "Cha-cha-cha", "Cha-Cha-Cha", "cha-cha-cha music", "cha cha cha", "Cha cha cha", "Cha Cha Cha", "cha cha cha music"])
        self.assertEqual(canon.plain('Hora "big" (dance)'), "Hora big")
        self.assertEqual(canon.parts("Willie Colón & Rubén Blades"), ["Willie Colón & Rubén Blades", "Willie Colón", "Rubén Blades"])
        self.assertEqual(canon.parts("India"), ["India"])
        self.assertTrue(canon.same_performer("Joe Arroyo", "Joe Arroyo y La Verdad"))
        self.assertTrue(canon.same_performer("Andrews Sisters", "The Andrews Sisters"))
        self.assertFalse(canon.same_performer("India", "India Arie"))
        self.assertFalse(canon.same_performer("The Prodigy", "Kay the Prodigy"))                               # a search answers with names that only resemble the one asked about
        self.assertFalse(canon.same_performer("Frankie Ruiz", "Frankie Ruiz, Jr."))

    def test_a_stray_tag_is_not_a_witness(self):
        got = canon.tagged("Hip hop", [artist("Dolly Parton", "d", country=17, hip_hop=1), artist("Public Enemy", "p", hip_hop=5, political=2), artist("Tito Puente", "t", jazz=4, hip_hop=1),
                                       artist("Jay Sean", "j", hip_hop=0), artist("Various Artists", "v", hip_hop=-6)])
        self.assertEqual([(a["name"], a["tagged"], a["strongest_tag"]) for a in got], [("Public Enemy", 5, 5), ("Tito Puente", 1, 4)])

    def test_when_the_second_catalogue_is_silent_songs_keep_the_strength_one_gives_and_the_dance_is_asked_again(self):
        asked, store, rep = [], {}, Rep()
        ask_wd, ask_mb = self.catalogues(asked)

        def busy(path, params):
            raise OSError("busy")

        canon.gather(store, [("salsa", "Salsa", True)], ask_wd, busy, "2026-12-07", rep)
        got = store["salsa"]
        self.assertEqual((got["second_catalogue"], got["performers"], max(s["strength"] for s in got["songs"]), rep.counters["the_second_catalogue_did_not_answer"]), (False, [], 1, 1))
        self.assertEqual(got["songs"][0]["title"], "Let's Get Loud")
        canon.gather(store, [("salsa", "Salsa", True)], ask_wd, ask_mb, "2026-12-08", Rep())                    # the next night it answers
        self.assertEqual((store["salsa"]["second_catalogue"], store["salsa"]["songs"][0]["title"], store["salsa"]["songs"][0]["strength"]), (True, "Pedro Navaja", 2))

    def test_the_stage_stops_at_its_time(self):
        store, rep = {}, Rep()
        canon.gather(store, [("a", "A", True), ("b", "B", True)], *self.catalogues([]), "2026-12-07", rep, out_of_time=lambda: bool(store))
        self.assertEqual((sorted(store), rep.counters["waiting_for_another_night"]), (["a"], 1))

    def test_two_pages_of_one_dance_are_one_question_and_a_changed_rule_asks_again(self):
        asked, store, rep = [], {"old": {"asked_on": "2026-12-06", "songs": [], "albums": [], "performers": []}}, Rep()
        canon.gather(store, [("jig", "Jig", True), ("jig-2", "Jig (dance)", True), ("old", "Salsa", False)], *self.catalogues(asked), "2026-12-07", rep)
        self.assertEqual(sum(1 for q in asked if q.startswith("SELECT")), 4)                                     # songs and albums, for "jig" once and for "salsa" once
        self.assertEqual(store["jig"]["songs"], store["jig-2"]["songs"])
        self.assertEqual((store["old"]["rules"], rep.counters["asked"]), (canon.RULES, 3))                       # what an earlier rule wrote is asked again
        before = len(asked)
        canon.gather(store, [("jig", "Jig", True), ("old", "Salsa", False)], *self.catalogues(asked), "2026-12-20", Rep())
        self.assertEqual(len(asked), before)                                                                   # and then left alone for 45 days

    def test_a_dance_whose_music_has_another_name_is_counted_and_silence_marks_nothing(self):
        store, rep = {}, Rep()
        canon.gather(store, [("lindy-hop", "Lindy Hop", True)], lambda q: {"results": {"bindings": []}}, lambda p, q: {"artists": []}, "2026-12-07", rep)
        self.assertEqual((store["lindy-hop"]["songs"], rep.counters["dances_whose_music_has_another_name_or_none"]), ([], 1))

        def silent(*a):
            raise OSError("no answer")

        store, rep = {}, Rep()
        canon.gather(store, [(s, s, True) for s in "abcd"], silent, silent, "2026-12-07", rep)
        self.assertEqual((store, rep.counters["a_catalogue_did_not_answer"]), ({}, 3))

    def test_the_music_stage_looks_up_only_songs_with_two_witnesses_after_the_ones_the_research_names(self):
        entry = {"songs": [{"title": "Obsesión", "performers": ["Aventura"], "strength": 2, "two_sources": True}, {"title": "bachata rosa", "performers": ["Juan Luis Guerra"], "strength": 2},
                           {"title": "Filed under bachata alone", "performers": ["Somebody"], "strength": 1}, {"title": "A pop hit", "performers": ["Somebody"], "strength": 0}, {"title": "No performer", "performers": [], "strength": 2}]}
        rec = {"profile": {"music_profile": {"reference_recordings": [{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}]}}, "_canon": music.canon_songs(entry)}
        self.assertEqual(music.recordings_of(rec), [{"title": "Bachata Rosa", "artist": "Juan Luis Guerra"}, {"title": "Obsesión", "artist": "Aventura", "named_by": "catalogues", "two_sources": True}])
        self.assertEqual(music.canon_songs(None), [])

    def test_a_found_recording_is_offered_when_the_research_named_it_or_two_witnesses_hold_it(self):
        found = lambda **named: {"status": "found", "named": dict({"title": "t", "artist": "a"}, **named)}
        self.assertEqual([music.offered(r) for r in (found(), found(named_by="catalogues", two_sources=True), found(named_by="catalogues", two_sources=False), {"status": "not_found", "named": {}})], [True, True, False, False])


class Tempo(unittest.TestCase):
    ANSWER = {"rhythm": {"bpm": 116.576, "beats_position": [0.6153, 1.1726, 1.7182]}, "tonal": {"key_key": "G", "key_scale": "major"}, "metadata": {"audio_properties": {"length": 258.7}}}

    def test_the_tempo_and_every_beat_are_kept_and_a_recording_is_asked_about_once(self):
        asked, saved = [], {}

        def ask(mbid):
            asked.append(mbid)
            if mbid == "none":
                raise Refusal(404)
            return self.ANSWER

        store, rep = {}, Rep()
        tempo.take(store, [("rec-1", [100, 160], True), ("none", None, False), ("rec-1", [100, 160], True)], ask, saved.__setitem__, "2026-12-07", rep)
        self.assertEqual(asked, ["rec-1", "none"])
        self.assertEqual(store["rec-1"], {"bpm": 116.6, "beats": 3, "first_beat": 0.62, "key": "G major", "seconds": 258, "asked_on": "2026-12-07", "measured": True})
        self.assertEqual(saved["rec-1"]["beats"], [0.62, 1.17, 1.72])
        self.assertEqual(store["none"], {"asked_on": "2026-12-07", "measured": False})
        self.assertEqual((rep.counters["taken"], rep.counters["not_measured_by_anyone"], rep.counters["fits_the_dance_as_measured"], rep.counters["with_a_tempo_so_far"]), (1, 1, 1, 1))
        tempo.take(store, [("rec-1", [100, 160], True), ("none", None, False)], ask, saved.__setitem__, "2027-06-01", Rep())
        self.assertEqual(len(asked), 2)                                # the data is frozen: nothing is asked twice

    def test_a_measured_tempo_is_read_against_the_tempo_the_dance_gives(self):
        self.assertEqual([tempo.fits(b, [100, 130]) for b in (116.6, 232.0, 58.0, 170.0)], ["as measured", "at half", "at double", "outside"])
        self.assertIsNone(tempo.fits(116.6, None))
        self.assertEqual(tempo.dance_tempo("100-160 bpm"), [100, 160])
        self.assertIsNone(tempo.dance_tempo("not described in sources"))
        self.assertEqual(tempo.dance_tempo("28-52 mpm (measures per minute)", "4/4"), [112, 208])              # measures are turned into beats by the dance's meter
        self.assertEqual(tempo.dance_tempo("28-30 bars per minute", "3/4"), [84, 90])
        self.assertEqual(tempo.dance_tempo("48-52 bars per minute (96-104 BPM in 2/4 time)"), [48, 104])        # a text that gives both is left as written

    def test_a_silent_service_marks_nothing(self):
        def ask(mbid):
            raise OSError("no answer")

        store, rep = {}, Rep()
        tempo.take(store, [(m, None, True) for m in "abcde"], ask, lambda *a: None, "2026-12-07", rep)
        self.assertEqual((store, rep.counters["the_service_did_not_answer"]), ({}, 3))


if __name__ == "__main__":
    unittest.main()
