"""The person: who is asking, and what fits them (13 December 2026).

The owner, that day: "there needs to be some sort of also structures for the dance that we talk to the client to understand
their needs", and he named some as examples, not as a final list: kids, kindergarten, a viral challenge, dancing alone,
duo dancing, relaxed and meditative, simple moves to begin, competitive, femininity and masculinity, modern, sacred,
ceremonial, national, made famous by films or television, expert only, a mood or a state, physical ailments, "we want to
bounce", "we want to stay with our feet to the ground all the time". "Every person is different."

This stage writes, every night and by rule (no model), the map of such needs and what the library can answer for each:

  * a NEED is something a person may ask for. Each need has readers: fixed rules that look for it in what the library holds
    about a dance. A reader is one KIND of witness: the dance's research (a writer's text, read by rule), a teacher's
    filmed lesson (its title, its level, its words), the words its teachers use for steps, UNESCO's list, a measure.
  * a dance ANSWERS a need when a reader finds it. Held = two kinds of witness that do not depend on each other
    (LEDGER.md, rule 12); one witness = one kind. BDF may be told only what is held.
  * a need that no reader can find for any dance, or that has no reader at all, is counted as such, with what would
    answer it. That count is the point: it shows what a person will ask and the library cannot say.

What a writer proposed by itself (the "adaptations" for children and older people, marked derived) is not a witness about
a dance: it is counted apart, as proposed. Nothing here is medical: a need about an ailment has no reader, on purpose.
"""
import collections
import os
import re

from .near import save_if_changed
from .tempo import dance_tempo

CONTRACT = "da_person_v1"
HELD, ONE = "held", "one witness"
W_RESEARCH, W_LESSON, W_WORDS, W_UNESCO, W_MEASURE = ("the dance's research, read by rule", "a teacher's filmed lesson", "the words its teachers use for steps",
                                                      "UNESCO's list", "a measure of its recordings")
NEGATOR = re.compile(r"\b(?:no|not|never|without|non|nor|rarely|seldom|avoid\w*|lack\w*|minimal|absent|absence|optional\w*|occasional\w*|sometimes|instead of|rather than|except)\b")


def mentions(text, pattern):
    """True when the text names the thing and does not deny it: a match with no word of denial in the four words before it,
    inside its own clause (a denial does not cross a full stop, a semicolon or a colon)."""
    for m in re.finditer(pattern, text or ""):
        clause = re.split(r"[.;:]", text[max(0, m.start() - 60):m.start()])[-1]
        before = " ".join(re.findall(r"[\w'-]+", clause)[-4:])
        if not NEGATOR.search(before):
            return True
    return False


class Dance:
    """What the readers may look at, for one dance: its research as lower-case text by field, its lessons, its teachers' words."""

    def __init__(self, slug, doc, words=None, cross=None):
        p, card = doc.get("profile") or {}, doc.get("card") or {}
        low = lambda v: " ".join(str(v or "").split()).lower()
        mv, tc, mu, sec = p.get("movement_profile") or {}, p.get("teaching") or {}, p.get("music_profile") or {}, p.get("sections") or {}
        self.slug, self.name, self.ready = slug, doc.get("name") or card.get("name") or slug, doc.get("state") == "active_ready"
        self.form = low(tc.get("formation")) + " . " + low(mv.get("formation_and_space"))
        self.partnering, self.jumps, self.feel, self.avoid = low(mv.get("partnering")), low(mv.get("levels_and_jumps")), low(mv.get("tempo_feel")), low(mv.get("what_to_avoid"))
        self.difficulty = low(mv.get("difficulty"))
        self.body = " . ".join(low(mv.get(k)) for k in ("posture", "footwork", "arms_and_hands", "hips_and_torso"))
        self.signature = " . ".join(low(m.get("name")) + ": " + low(m.get("description")) for m in (mv.get("signature_moves") or []) if isinstance(m, dict))
        self.why = low(sec.get("occasions_and_meaning"))
        self.story = " . ".join(low(sec.get(k)) for k in ("occasions_and_meaning", "origins_and_history", "how_it_is_danced"))
        self.moods = {low(k) for k in (mu.get("mood_keywords") or []) if isinstance(k, str)}
        self.era, self.unesco = low(card.get("era")), bool(card.get("unesco"))
        lessons = [l for l in (doc.get("lessons") or []) if isinstance(l, dict)]
        self.titles = [low(l.get("title")) for l in lessons + [t for t in (card.get("tutorials") or []) if isinstance(t, dict)]]
        self.levels = {low(l.get("level")) for l in lessons}
        self.taught = " . ".join(low(l.get("title")) + " " + " ".join(low(s.get("name")) for s in (l.get("steps") or []) if isinstance(s, dict)) + " " + " ".join(low(c) for c in (l.get("cues") or []) if isinstance(c, str)) for l in lessons)
        self.words = set(words or [])
        t = (cross or {}).get("tempo") or {}
        self.measured = t.get("beats_a_minute") if t.get("held") else None                      # a tempo a measure agreed with
        self.span = dance_tempo(mu.get("tempo_bpm"), mu.get("meter"))
        self.proposed = {k for k in ("children", "seniors") if isinstance((p.get("adaptations") or {}).get(k), dict) and (p.get("adaptations") or {}).get(k)}
        self.seated_proposed = bool(((p.get("adaptations") or {}).get("seniors") or {}).get("seated_version")) if isinstance((p.get("adaptations") or {}).get("seniors"), dict) else False


def _title(d, pattern):
    return any(re.search(pattern, t) for t in d.titles)


def _mood(d, *names):
    return bool(d.moods & set(names))


PARTNER = r"\bpartner(?:ed|s|ing)?\b|\bcouples?\b|\blead(?:er)?s? and follow(?:er)?s?\b|\bduets?\b|\bin pairs\b|\bpairs of\b|\bclosed (?:position|hold)\b"
GROUP = r"\bcircles?\b|\bcircular\b|\bin (?:a |two |parallel |long )?lines?\b|\bline dance\b|\bchains?\b|\bgroups?\b|\bensembles?\b|\brows\b|\bprocession\w*\b|\bsets? of\b|\bring\b"
SOLO = r"\bsolo\b|\bsoloists?\b|\bindividual(?:ly)?\b|\bsingle dancer\b|\balone\b"
SPOT = r"\bon the spot\b|\bin place\b|\bstationary\b|\bsmall (?:space|area)\b|\bconfined space\b|\bwithin a (?:small|tight)\b"
TRAVEL = r"\btravel\w*\b|\bprogress(?:es|ive|ing)\b|\baround the (?:room|floor|hall|fire|circle)\b|\bline of dance\b|\bcounter-?clockwise\b|\banti-?clockwise\b|\bclockwise\b|\bprocession\w*\b|\bacross the (?:floor|stage|space)\b"
JUMP = r"\bjump\w*\b|\bleap\w*\b|\bhop(?:s|ping|ped)?\b|\bairborne\b|\baerial\w*\b|\bbound(?:s|ing)\b|\bspring(?:s|ing)\b"
GROUNDED = r"\bgrounded\b|\bearth-?bound\b|\bclose to the (?:ground|floor|earth)\b|\blow to the (?:ground|floor)\b|\bfeet (?:stay|remain|are kept|kept) \w* ?(?:on|close to|near) the (?:ground|floor)\b|\bflat-?footed\b"
GENTLE = r"\bslow\b|\bgentle\b|\bcalm\b|\bflowing\b|\bgraceful\b|\brelaxed\b|\bstately\b|\bsmooth\b|\bsoft\b|\bfluid\b|\bserene\b|\bunhurried\b|\bmeditative\b"
VIGOROUS = r"\bfast\b|\bvigorous\b|\benergetic\b|\bdriving\b|\bexplosive\b|\bathletic\b|\bhigh-?energy\b|\brapid\b|\bfrenetic\b|\bbrisk\b|\bquick\b"

# need -> (group, what it says in plain words, readers: [(kind of witness, rule)])
NEEDS = collections.OrderedDict([
    ("young_children", ("who", "a teacher made a lesson of it for children", [(W_LESSON, lambda d: _title(d, r"\bkids?\b|\bchildren\b|\btoddlers?\b|\bpreschool\w*\b|\bkindergarten\b"))])),
    ("older_people", ("who", "a teacher made a lesson of it for older people", [(W_LESSON, lambda d: _title(d, r"\bseniors?\b|\bolder adults?\b|\belderly\b|\bover (?:50|60|70)\b"))])),
    ("seated", ("who", "a teacher made a lesson of it for a seated dancer", [(W_LESSON, lambda d: _title(d, r"\bchair\b|\bseated\b|\bsitting\b|\bwheelchair\b"))])),
    ("alone", ("with_whom", "it is danced alone", [(W_RESEARCH, lambda d: mentions(d.form, SOLO) or bool(re.match(r"(?:none|no |not |solo)", d.partnering))), (W_LESSON, lambda d: _title(d, r"\bsolo\b|\bno partner\b|\bwithout a partner\b"))])),
    ("with_a_partner", ("with_whom", "it is danced by two", [(W_RESEARCH, lambda d: mentions(d.form, PARTNER)), (W_LESSON, lambda d: bool(re.search(r"\bpartner\w*\b|\bleaders?\b|\bfollowers?\b|\blead and follow\b|\bcouples?\b", d.taught)))])),
    ("in_a_group", ("with_whom", "it is danced in a circle, a line or a set", [(W_RESEARCH, lambda d: mentions(d.form, GROUP)), (W_LESSON, lambda d: bool(re.search(r"\bin a circle\b|\bform(?:ing)? a circle\b|\bline dance\b|\bin a line\b|\bhold(?:ing)? hands\b|\bjoin hands\b", d.taught)))])),
    ("on_the_spot", ("where", "it needs little room: it is danced on the spot", [(W_RESEARCH, lambda d: mentions(d.form, SPOT))])),
    ("travels_across_the_floor", ("where", "it travels: it needs a floor to cross", [(W_RESEARCH, lambda d: mentions(d.form, TRAVEL)), (W_WORDS, lambda d: bool(d.words & {"travel", "walk", "grapevine", "chasse", "skip"}))])),
    ("feet_stay_on_the_ground", ("body", "the feet stay on the ground", [(W_RESEARCH, lambda d: mentions(d.jumps, GROUNDED) and not mentions(d.jumps, JUMP))])),
    ("jumps_and_leaps", ("body", "it jumps, hops or leaps", [(W_RESEARCH, lambda d: mentions(d.jumps, JUMP)), (W_WORDS, lambda d: bool(d.words & {"jump", "hop", "skip", "jack"}))])),
    ("bounces", ("body", "it bounces", [(W_RESEARCH, lambda d: mentions(d.body + " . " + d.feel, r"\bbounc\w*\b") and not re.search(r"\bbounc", d.avoid)), (W_WORDS, lambda d: "bounce" in d.words)])),
    ("turns_and_spins", ("body", "it turns and spins", [(W_RESEARCH, lambda d: mentions(d.signature, r"\bturns?\b|\bspins?\b|\bspinning\b|\bpirouettes?\b|\bwhirl\w*\b|\bpivots?\b")), (W_WORDS, lambda d: bool(d.words & {"turn", "spin", "pivot"}))])),
    ("hips", ("body", "the hips lead", [(W_RESEARCH, lambda d: mentions(d.signature, r"\bhips?\b|\bpelvi\w*\b")), (W_WORDS, lambda d: "hip" in d.words)])),
    ("shoulders_and_chest", ("body", "the shoulders and the chest lead", [(W_RESEARCH, lambda d: mentions(d.signature, r"\bshoulders?\b|\bchest\b|\bshimm\w*\b|\btorso\b")), (W_WORDS, lambda d: bool(d.words & {"shoulder", "chest"}))])),
    ("arms_and_hands", ("body", "the arms and the hands lead", [(W_RESEARCH, lambda d: mentions(d.signature, r"\barms?\b|\bhands?\b|\bfingers?\b|\bwrists?\b|\bclap\w*\b|\bgestur\w*\b")), (W_WORDS, lambda d: bool(d.words & {"arm", "hand", "clap", "finger"}))])),
    ("fast_feet", ("body", "the feet do the work: heels, toes, stamps", [(W_RESEARCH, lambda d: mentions(d.signature, r"\bfootwork\b|\bheels?\b|\btoes?\b|\bstamp\w*\b|\bstomp\w*\b|\btap(?:s|ping)?\b|\bshuffl\w*\b|\bzapate\w*\b")), (W_WORDS, lambda d: bool(d.words & {"footwork", "heel", "toe", "shuffle", "tap", "zapateo", "ball"}))])),
    ("gentle", ("body", "it is slow or gentle", [(W_RESEARCH, lambda d: mentions(d.feel, GENTLE) and not mentions(d.feel, VIGOROUS)), (W_MEASURE, lambda d: bool(d.measured) and d.measured[1] <= 100)])),
    ("vigorous", ("body", "it is fast or vigorous", [(W_RESEARCH, lambda d: mentions(d.feel, VIGOROUS) and not mentions(d.feel, GENTLE)), (W_MEASURE, lambda d: bool(d.measured) and d.measured[0] >= 140)])),
    ("easy_to_begin", ("level", "a beginner can start it", [(W_RESEARCH, lambda d: d.difficulty.startswith("beginner") or d.difficulty.startswith("easy")), (W_LESSON, lambda d: "beginner" in d.levels or _title(d, r"\bbeginners?\b|\bbasics?\b|\beasy\b|\bfirst steps?\b|\bstep by step\b"))])),
    ("for_the_experienced", ("level", "it asks for experience", [(W_RESEARCH, lambda d: d.difficulty.startswith("advanced") or d.difficulty.startswith("expert")), (W_LESSON, lambda d: "advanced" in d.levels)])),
    ("competitive", ("level", "it is danced in competition", [(W_RESEARCH, lambda d: mentions(d.story, r"\bcompetit\w*\b|\bdancesport\b|\bchampionships?\b|\bbattles?\b|\bcontests?\b") or _mood(d, "competitive")), (W_LESSON, lambda d: _title(d, r"\bcompetit\w*\b|\bchampion\w*\b|\bbattle\b"))])),
    ("weddings", ("why", "it is danced at weddings", [(W_RESEARCH, lambda d: mentions(d.why, r"\bweddings?\b|\bbridal\b|\bmarriages?\b|\bnuptial\w*\b")), (W_LESSON, lambda d: _title(d, r"\bwedding\b|\bfirst dance\b"))])),
    ("festivals_and_carnival", ("why", "it is danced at festivals or carnival", [(W_RESEARCH, lambda d: mentions(d.why, r"\bfestivals?\b|\bcarnivals?\b|\bfiestas?\b|\bfairs?\b") or _mood(d, "festive", "carnivalesque"))])),
    ("social_evenings", ("why", "it is danced socially: parties, clubs, dance halls", [(W_RESEARCH, lambda d: mentions(d.why, r"\bsocial danc\w*\b|\bsocial gatherings?\b|\bnightclubs?\b|\bclubs?\b|\bpart(?:y|ies)\b|\bdance halls?\b|\bballrooms?\b") or _mood(d, "social"))])),
    ("ceremony_that_may_be_taught", ("why", "it comes from a ceremony, and it may be taught", [(W_RESEARCH, lambda d: mentions(d.why, r"\bceremon\w*\b|\brituals?\b|\breligious\b") or _mood(d, "ceremonial", "ritualistic", "devotional"))])),
    ("a_national_symbol", ("why", "it is called a national dance", [(W_RESEARCH, lambda d: mentions(d.story, r"\bnational dance\b|\bnational (?:symbol|identity|emblem|treasure|pride)\b"))])),
    ("inscribed_by_unesco", ("why", "UNESCO inscribed it as living heritage", [(W_UNESCO, lambda d: d.unesco), (W_RESEARCH, lambda d: mentions(d.story, r"\bunesco\b"))])),
    ("a_workout", ("why", "it is danced as exercise", [(W_RESEARCH, lambda d: mentions(d.story, r"\bfitness\b|\baerobic\w*\b|\bworkouts?\b|\bcardio\w*\b|\bexercise class\w*\b")), (W_LESSON, lambda d: _title(d, r"\bworkout\b|\bfitness\b|\bcardio\b|\bzumba\b"))])),
    ("joyful", ("mood", "its music is joyful", [(W_RESEARCH, lambda d: _mood(d, "joyful", "joyous", "festive", "celebratory", "lively", "cheerful", "exuberant", "upbeat", "spirited", "vibrant", "happy"))])),
    ("calm_and_meditative", ("mood", "its music is calm", [(W_RESEARCH, lambda d: _mood(d, "calm", "meditative", "serene", "contemplative", "peaceful", "tranquil", "soothing", "hypnotic", "gentle", "lyrical", "dreamy"))])),
    ("sensual_and_romantic", ("mood", "its music is sensual or romantic", [(W_RESEARCH, lambda d: _mood(d, "sensual", "romantic", "intimate", "passionate", "flirtatious"))])),
    ("powerful", ("mood", "its music is powerful", [(W_RESEARCH, lambda d: _mood(d, "powerful", "fierce", "aggressive", "intense", "martial", "defiant", "proud", "heroic", "warlike"))])),
    ("melancholic", ("mood", "its music is melancholic", [(W_RESEARCH, lambda d: _mood(d, "melancholic", "sad", "nostalgic", "mournful", "longing", "plaintive", "sorrowful"))])),
    ("playful_and_humorous", ("mood", "it is playful", [(W_RESEARCH, lambda d: _mood(d, "playful", "humorous", "satirical", "comic", "comedic", "teasing", "mischievous"))])),
    ("made_famous_by_film_tv_or_viral", ("kind", "films, television or the internet made it famous", [(W_RESEARCH, lambda d: mentions(d.story, r"\bfilms?\b|\bmovies?\b|\btelevision\b|\btv\b|\btiktok\b|\bviral\b|\bmusic videos?\b|\bhollywood\b|\bbollywood\b|\byoutube\b"))])),
    ("danced_by_women", ("kind", "it is a dance of women", [(W_RESEARCH, lambda d: mentions(d.story + " . " + d.form, r"\b(?:performed|danced) (?:\w+ )?by (?:\w+ )?(?:women|girls)\b|\bwomen's dance\b|\bfemale dancers\b|\bfeminin\w*\b|\ball-female\b"))])),
    ("danced_by_men", ("kind", "it is a dance of men", [(W_RESEARCH, lambda d: mentions(d.story + " . " + d.form, r"\b(?:performed|danced) (?:\w+ )?by (?:\w+ )?(?:men|boys)\b|\bmen's dance\b|\bmale dancers\b|\bmasculin\w*\b|\ball-male\b|\bwarriors?\b|\bvirility\b"))])),
    ("modern", ("kind", "it was born after 1950", [(W_RESEARCH, lambda d: bool(re.findall(r"\b(?:1[0-9]|20)\d\d", d.era)) and min(int(y) for y in re.findall(r"\b((?:1[0-9]|20)\d\d)", d.era)) >= 1950 and not re.search(r"\bcentur|\b\d{1,2}(?:st|nd|rd|th)\b|\btradition\w*\b|\bancient\b|\bmedieval\b|\bpre-", d.era))])),
])
# what a person will ask and no reader exists for: said, with what would answer it
NO_READER = collections.OrderedDict([
    ("for_an_ailment", ("care", "a dance for back pain, for the circulation, to strengthen the legs",
                        "published evidence for a kind of dance and a condition, held by two sources; how hard each dance is on the body (the published table of energy cost by kind of dance is a first witness); what each dance asks of knees, hips, back and balance; a short list of questions asked before moving. BDF never prescribes.")),
    ("for_a_state_of_mind", ("care", "a dance to feel bliss, or to move through pain",
                             "what the music measures as its mood, beside what the research says of it; what is published on dance and mood; and the rules of care for a person in distress, which come before any dance")),
    ("by_the_age_of_a_child", ("who", "what a child of three, five or eight can do",
                               "what is published on the movements a child masters at each age, and lessons that teachers made for each age; the lesson search has never asked for them")),
    ("a_date_to_be_ready_for", ("why", "a wedding in six weeks, a trip in a month",
                                "how long each dance's first steps take a beginner (the length and number of its beginners' lessons is a first measure), and a plan counted back from a date")),
    ("the_dances_of_my_own_people", ("why", "the dances of a person's own country or family",
                                     "the country of each dance held by two witnesses (today the research alone says it), and the names of each dance in the person's language")),
    ("alone_at_home_for_a_dance_of_two_or_of_many", ("with_whom", "learning a partner dance or a circle dance alone at home",
                                                     "for each step who does it (the one who leads, the one who follows, everyone), what of the dance can be practised alone, and the shape of the circle or line: its direction, its hold, its spacing")),
])
THE_OWNER_ASKED = [("kids; kindergarten", ["young_children", "by_the_age_of_a_child"]), ("people wanting a viral challenge", ["made_famous_by_film_tv_or_viral"]),
                   ("dancing on their own, nobody touching them", ["alone"]), ("with a group", ["in_a_group"]), ("duo dancing", ["with_a_partner", "alone_at_home_for_a_dance_of_two_or_of_many"]),
                   ("relaxed and meditative", ["calm_and_meditative", "gentle"]), ("simple moves for beginning", ["easy_to_begin"]),
                   ("different parts of the body being activated", ["hips", "shoulders_and_chest", "arms_and_hands", "fast_feet"]), ("dance competitive", ["competitive"]),
                   ("dances that celebrate femininity, masculinity", ["danced_by_women", "danced_by_men"]), ("modern", ["modern"]), ("ceremonial", ["ceremony_that_may_be_taught"]),
                   ("national", ["a_national_symbol", "inscribed_by_unesco"]), ("made famous by movies or viral or TV", ["made_famous_by_film_tv_or_viral"]),
                   ("reserved to expert level only", ["for_the_experienced"]), ("a specific mood or state: bliss, overcoming pain", ["joyful", "powerful", "melancholic", "for_a_state_of_mind"]),
                   ("physical ailments: blood circulation, back pain; strengthen the legs", ["for_an_ailment"]), ("we want to move fast", ["vigorous"]), ("we want to bounce", ["bounces"]),
                   ("we want to stay with our feet to the ground all the time", ["feet_stay_on_the_ground"])]
SACRED = "A sacred or restricted dance is never taught, so no need leads to one: he named sacred, and the answer to that word is the dance's story, not its steps."
GROUPS = [("who", "Who is dancing"), ("with_whom", "With whom"), ("where", "Where, and how much room"), ("body", "What the body does"), ("level", "How far along"),
          ("why", "What for"), ("mood", "What mood"), ("kind", "What kind of dance"), ("care", "Where care comes first")]


def read(d):
    """{need: [kinds of witness that found it]} for one dance."""
    out = {}
    for need, (_, _, readers) in NEEDS.items():
        kinds = []
        for kind, rule in readers:
            try:
                found = rule(d)
            except (TypeError, ValueError, IndexError):
                found = False
            if found and kind not in kinds:
                kinds.append(kind)
        if kinds:
            out[need] = kinds
    return out


def compute(dances):
    """dances: [Dance]. The map, the reverse index (need -> dances) and the meter."""
    by_need = {need: {HELD: [], ONE: []} for need in NEEDS}
    answered, proposed = collections.Counter(), collections.Counter()
    for d in dances:
        found = read(d)
        answered[len(found)] += 1
        for need, kinds in found.items():
            by_need[need][HELD if len(kinds) >= 2 else ONE].append({"dance": d.slug, "ready": d.ready, "witnesses": kinds} if len(kinds) >= 2 else d.slug)
        for k in d.proposed:
            proposed[k] += 1
        if d.seated_proposed:
            proposed["seated"] += 1
    ready = {d.slug for d in dances if d.ready}
    needs = collections.OrderedDict()
    for need, (group, says, readers) in NEEDS.items():
        held, one = by_need[need][HELD], by_need[need][ONE]
        needs[need] = {"group": group, "says": says, "read_from": [kind for kind, _ in readers], "a_second_witness_is_possible": len({kind for kind, _ in readers}) >= 2,
                       "dances_held": len(held), "dances_with_one_witness": len(one), "held_on_the_starting_line": sum(1 for h in held if h["ready"]),
                       "one_witness_on_the_starting_line": sum(1 for s in one if s in ready)}
    needs["young_children"]["proposed_by_the_writer_and_checked_against_nothing"] = proposed.get("children", 0)
    needs["older_people"]["proposed_by_the_writer_and_checked_against_nothing"] = proposed.get("seniors", 0)
    needs["seated"]["proposed_by_the_writer_and_checked_against_nothing"] = proposed.get("seated", 0)
    nothing = collections.OrderedDict((need, {"group": group, "a_person_asks": asks, "what_would_answer_it": fills}) for need, (group, asks, fills) in NO_READER.items())
    count = lambda ids, key: sum(needs[n][key] for n in ids if n in needs)
    asked = [{"his_words": words, "needs": ids, "dances_held": count(ids, "dances_held"), "dances_with_one_witness": count(ids, "dances_with_one_witness"),
              "nothing_answers": [n for n in ids if n in NO_READER]} for words, ids in THE_OWNER_ASKED]
    meter = {"dances": len(dances), "on_the_starting_line": len(ready), "needs": len(NEEDS) + len(NO_READER), "needs_with_a_reader": len(NEEDS), "needs_no_reader_exists_for": len(NO_READER),
             "needs_held_for_some_dance": sum(1 for n in needs.values() if n["dances_held"]), "needs_with_one_witness_only": sum(1 for n in needs.values() if not n["dances_held"] and n["dances_with_one_witness"]),
             "needs_that_find_no_dance": sum(1 for n in needs.values() if not n["dances_held"] and not n["dances_with_one_witness"]),
             "needs_where_no_second_witness_can_exist_yet": sum(1 for n in needs.values() if not n["a_second_witness_is_possible"]),
             "dances_that_answer_no_need": answered.get(0, 0), "of_his_twenty_phrases_held_for_some_dance": sum(1 for a in asked if a["dances_held"]),
             "of_his_twenty_phrases_nothing_or_one_witness_only": sum(1 for a in asked if not a["dances_held"])}
    return {"contract": CONTRACT,
            "what_this_is": "The person: the needs someone may bring to the mentor, and for each need the dances that answer it, by witnesses. Made by rule from what the library holds; no model. Held = two kinds of witness that do not depend on each other; BDF may be told only what is held. A need that nothing answers is listed with what would answer it. Nothing here is medical advice, and a sacred or restricted dance is never among the answers.",
            "groups": [{"key": key, "name": name, "needs": [n for n, v in needs.items() if v["group"] == key] + [n for n, v in nothing.items() if v["group"] == key]} for key, name in GROUPS],
            "needs": needs, "nothing_answers": nothing, "the_owner_asked": asked, "sacred": SACRED, "meter": meter, "by_need": by_need}


def run(root="."):
    from .common import Report, jload, today
    from .near import load_docs, WITHHELD
    rep = Report("person")
    cat = os.path.join(root, "public", "catalog")
    words = (jload(os.path.join(cat, "moves.json"), {}) or {}).get("dances") or {}
    cross = (jload(os.path.join(cat, "crossref.json"), {}) or {}).get("dances") or {}
    dances = [Dance(slug, doc, (words.get(slug) or {}).get("words"), cross.get(slug)) for slug, doc in sorted(load_docs(root).items())
              if doc.get("profile") and doc.get("state") not in WITHHELD + ("not_published",) and not (doc.get("card") or {}).get("_is_sacred")]
    out = compute(dances)
    save_if_changed(os.path.join(cat, "person.json"), out, today())
    for key, value in out["meter"].items():
        rep.inc(key, value)
    return rep.finish()
