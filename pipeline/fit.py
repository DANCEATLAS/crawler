"""How to speak with each person (15 December 2026): what the mentor's research already holds, cut by who the learner is.

The owner, 15 December 2026: "you have a database in which one learns how dance is taught, and there you need to build the
cut, in the most extreme way, of how to communicate with each client according to where he is, his wishes, his needs and
his abilities". The third part of the product, its behaviour fitted to each person, stood at nothing on that day (L0.3).

What this stage does every night, with no model. It takes what the research holds (what learners write under lessons, what
teachers do when something is hard, how teachers answer a feeling, what studies of learning say, what people of the craft
say, which dances answer a need) and places each item under every kind of person that the item's own words name. The four
axes are his: where the person is, what they wish, what they need, what they can do.

It is a cut by words, not by reading. An item is placed where its own text names the kind of person; an item that speaks of
such a person in other words is missed, and a word can mislead. Every placement is written out, so a session can audit it.
Nothing is written here that the research did not already hold: no rule of teaching is made by hand (T13).

What it cannot do, and says in the file: lessons MADE for a kind of person (a class for people of seventy, for children of
five, for people who dance seated) were never searched for; a person is several kinds at once and nothing joins them;
nothing says how BDF learns which kinds a person is.
"""
import os
import re
from collections import OrderedDict

from .near import save_if_changed

CONTRACT = "da_fit_v1"
SHOWN = {"learners_say": 12, "teachers_do": 15, "studies_say": 8, "the_craft_says": 8}        # the most items written out under one kind; the counts are of all
R = lambda words: re.compile(r"(?<![a-z])(?:%s)" % words, re.I)
# axis -> kind -> (what it means, the words that name it). The axes are the owner's (15 December 2026); the kinds come from his own
# examples of 13 December, from the lines of the checklist under P, and from what learners themselves write under lessons.
KINDS = OrderedDict((
    ("where_they_are", OrderedDict((
        ("first_time", ("has never danced, or believes they cannot", R(r"never danced|first time|no (?:dance )?experience|absolute beginner|complete beginner|total beginner|two left feet|no rhythm|can'?t dance|cannot dance|no dance background|novice"))),
        ("coming_back", ("danced once and comes back after years", R(r"returning|coming back|came back|used to dance|long break|years ago|after \w+ years|rusty"))),
        ("experienced", ("dances already and wants more", R(r"advanced (?:dancer|student|learner|level)|experienced (?:dancer|learner)|intermediate (?:dancer|level)|for professionals"))),
    ))),
    ("what_they_wish", OrderedDict((
        ("a_wedding", ("a wedding or one great occasion", R(r"wedding|first dance|bride|groom|quincea"))),
        ("an_evening_out", ("to dance with others: a party, a club, a school dance", R(r"party|parties|club|social danc|prom(?![a-z])|school dance|night out|dance floor"))),
        ("fitness", ("to move for the body's sake", R(r"fitness|workout|work out|cardio|lose weight|weight loss|get in shape|(?:as|for) exercise"))),
        ("roots", ("their own roots, or a people's tradition", R(r"heritage|my roots|ancestr|homeland|native (?:culture|heritage|tradition)|my culture|our culture|grandmother'?s|grandfather'?s|where (?:i|my family) (?:come|came) from"))),
        ("a_stage", ("a stage, an audition, a competition", R(r"on stage|audition|recital|showcase|competition|performing (?:for|in front)|stage fright|performance anxiety"))),
        ("ease_of_mind", ("calm, joy, relief", R(r"stress relief|reliev\w* stress|dealing with stress|anxiety|depress|therap|mental health|panic|feel\w* (?:calm|happy|joy)|lift\w* (?:my|the|their) mood|well-?being"))),
    ))),
    ("what_they_need", OrderedDict((
        ("afraid_of_being_seen", ("afraid of looking foolish, shy, unsure of themselves", R(r"shy|embarrass|self[- ]?conscious|judg|nervous|insecure|self[- ]doubt|being watched|fear of|feel\w* awkward|look\w* (?:awkward|silly|stupid|foolish|terrible)|(?:lack of|no|low|self-?) ?confidence"))),
        ("overwhelmed", ("it is too fast or too much at once", R(r"overwhelm|too fast|too much|confus|lost|keep up|can'?t follow|hard to follow"))),
        ("discouraged", ("close to giving up", R(r"frustrat|give up|giving up|gave up|discourag|hopeless|never (?:get|be able)|can'?t get it|not getting it"))),
        ("attention_and_memory", ("attention wanders, or the steps do not stay", R(r"adhd|attention (?:deficit|span)|distract|can'?t remember|hard to remember|forget\w* (?:the )?(?:steps|moves|sequence|choreo)|memori[sz]\w*|remembering (?:the )?(?:steps|moves|sequence|choreo)"))),
        ("mood_low_or_heavy", ("grief, heaviness, a hard time", R(r"grief|griev|lonel|ptsd|trauma|depress"))),
    ))),
    ("what_they_can_do", OrderedDict((
        ("a_child", ("a child", R(r"kids?(?![a-z])|child|toddler|preschool|kindergarten|little ones|year[- ]olds?|my (?:son|daughter)"))),
        ("a_teenager", ("a teenager", R(r"teen|high school|school dance|prom(?![a-z])"))),
        ("an_older_person", ("an older person", R(r"senior|elder|older (?:adult|people|person|learner|dancer)|(?:50|60|70|80)s|retire|age-related|my age|grandm|grandp|aging|ageing"))),
        ("pain_or_injury", ("pain, an injury, an operation", R(r"injur|surger|knee (?:pain|problem|issue|replacement)|bad knees?|back pain|hip (?:pain|replacement)|joint (?:pain|stress|problem|crack)|arthrit|sciatic|(?<![a-z])pain(?:s|ful)?(?![a-z])|hurts?(?![a-z])|recovering from"))),
        ("limited_movement", ("limited movement: seated, a chair, balance", R(r"wheelchair|seated|chair|disab|mobility|balance (?:issue|problem)|poor balance|inflexib|lack of flexibility|limited (?:range|movement|mobility)|physical limitation"))),
        ("a_heavier_or_unfit_body", ("a heavier body, or out of breath", R(r"overweight|plus[- ]size|out of shape|unfit|out of breath|breathless|bigger bod"))),
        ("pregnancy", ("pregnancy", R(r"pregnan|prenatal|postpartum"))),
        ("hearing_or_sight", ("a learner who does not hear, or does not see", R(r"deaf|hard of hearing|hearing (?:loss|impair)|blind|visually impaired|low vision|sight loss"))),
    ))),
))
AXES = OrderedDict((("where_they_are", "where the person is"), ("what_they_wish", "what they wish"), ("what_they_need", "what they need"), ("what_they_can_do", "what they can do")))
FEELING = {"frustrated": "discouraged", "awkward": "afraid_of_being_seen", "afraid_of_looking_silly": "afraid_of_being_seen", "self_doubt": "afraid_of_being_seen", "overwhelmed": "overwhelmed"}
NEED = {"young_children": "a_child", "older_people": "an_older_person", "seated": "limited_movement", "weddings": "a_wedding", "social_evenings": "an_evening_out", "a_workout": "fitness",
        "calm_and_meditative": "ease_of_mind", "joyful": "ease_of_mind", "easy_to_begin": "first_time", "for_the_experienced": "experienced", "competitive": "a_stage"}
NOT_DONE = ["Lessons made for a kind of person (a class for people of seventy, for children of five, for people who dance seated) were never searched for: what a teacher does differently for them is read from nothing.",
            "A person is several kinds at once (older, a first time, afraid of being seen). Nothing joins the kinds.",
            "Nothing says how BDF learns which kinds a person is without questioning them (P2).",
            "The cut is by words. An item that speaks of a kind of person in other words is under no kind; a word can also place an item wrongly. Read by eye on 15 December: the first words placed 'heavy landings' under a heavier body and 'keep the arms relaxed' under ease of mind; they were narrowed. A reading of each item by two models is the next form."]


def kinds_of(text):
    """Every kind of person that a text names, as (axis, kind)."""
    t = " ".join(str(text or "").split())
    return [(axis, kind) for axis, kinds in KINDS.items() for kind, (_, words) in kinds.items() if words.search(t)]


def empty():
    out = OrderedDict()
    for axis, kinds in KINDS.items():
        for kind, (says, _) in kinds.items():
            out[kind] = OrderedDict((("axis", axis), ("kind", kind), ("says", says), ("learners_say", []), ("teachers_do", []), ("studies_say", []), ("the_craft_says", []), ("dances_that_answer", None)))
    return out


def cut(system, person=None, craft=None):
    """-> (cards by kind, what was placed and what was not, by source)."""
    cards, placed = empty(), OrderedDict()

    def put(source, where, text, item, also=()):
        got = set(k for _, k in kinds_of(text)) | set(also)
        tally = placed.setdefault(source, {"items": 0, "under_a_kind": 0})
        tally["items"] += 1
        tally["under_a_kind"] += 1 if got else 0
        for k in got:
            if item not in cards[k][where]:
                cards[k][where].append(item)

    for a in system.get("adjustments") or []:
        for theme in a.get("learners_say") or []:
            put("what learners write under lessons", "learners_say", theme, OrderedDict((("says", theme), ("comments", a.get("comments")), ("about", a.get("tag")))))
        for o in a.get("teachers_offer") or []:
            put("what teachers do when something is hard", "teachers_do", "%s %s" % (o.get("difficulty") or "", o.get("adjustment") or ""),
                OrderedDict((("when", o.get("difficulty") or None), ("does", o.get("adjustment")), ("teacher", o.get("teacher")), ("dance", o.get("dance")), ("url", o.get("url")))))
    for s in system.get("struggles") or []:
        put("what learners write under lessons", "learners_say", s.get("theme"), OrderedDict((("says", s.get("theme")), ("comments", s.get("count")), ("about", s.get("tag")))))
    for o in system.get("adaptations") or []:
        put("what teachers do when something is hard", "teachers_do", "%s %s" % (o.get("difficulty") or "", o.get("adjustment") or ""),
            OrderedDict((("when", o.get("difficulty") or None), ("does", o.get("adjustment")), ("teacher", o.get("teacher")), ("dance", o.get("dance")), ("url", o.get("url")))))
    for f in ((system.get("mentor") or {}).get("feelings") or []):
        kind = FEELING.get(f.get("feeling"))
        for r in f.get("responses") or []:
            put("how teachers answer a feeling", "teachers_do", r.get("response"),
                OrderedDict((("when", "the learner is %s" % str(f.get("feeling") or "").replace("_", " ")), ("does", r.get("response")), ("teacher", r.get("teacher")), ("dance", r.get("dance")), ("url", r.get("url")))),
                also=[kind] if kind else ())
    for x in list(system.get("science") or []) + list(system.get("papers") or []):
        for f in x.get("findings") or []:
            put("what studies of learning say", "studies_say", "%s %s" % (x.get("topic") or "", f.get("finding") or ""), OrderedDict((("finding", f.get("finding")), ("topic", x.get("topic")), ("key", x.get("key")))))
    for kind_of_move, moves in ((craft or {}).get("by_kind") or {}).items():
        for m in moves:
            put("what people of the craft of movement say", "the_craft_says", m.get("says"), OrderedDict((("says", m.get("says")), ("who", m.get("who")), ("talk", m.get("talk")), ("t", m.get("t")))),
                also=["first_time"] if kind_of_move == "no_dance_background" else ())
    for need, kind in NEED.items():
        n = ((person or {}).get("needs") or {}).get(need)
        if n:
            got = cards[kind]["dances_that_answer"] or {"needs": [], "dances_held_by_two_witnesses": 0, "dances_with_one_witness": 0}
            got["needs"].append(need)
            got["dances_held_by_two_witnesses"] += int(n.get("dances_held") or 0)
            got["dances_with_one_witness"] += int(n.get("dances_with_one_witness") or 0)
            cards[kind]["dances_that_answer"] = got
    return cards, placed


def stands(card):
    """By how many kinds of witness a kind of person is spoken to: learners themselves, teachers, studies, people of the craft."""
    kinds = [w for w in ("learners_say", "teachers_do", "studies_say", "the_craft_says") if card[w]]
    return ("two kinds of witness or more" if len(kinds) >= 2 else "one kind of witness" if kinds else "nothing"), kinds


def build(system, person=None, craft=None):
    cards, placed = cut(system, person, craft)
    out_cards, by_state = [], OrderedDict((("two kinds of witness or more", []), ("one kind of witness", []), ("nothing", [])))
    for kind, card in cards.items():
        state, kinds = stands(card)
        by_state[state].append(kind)
        teachers = {t.get("teacher") for t in card["teachers_do"] if t.get("teacher")}
        card["stands_on"] = state
        card["witnesses"] = OrderedDict((("things_learners_say", len(card["learners_say"])), ("comments_behind_them", sum(int(x.get("comments") or 0) for x in card["learners_say"])),
                                         ("things_teachers_do", len(card["teachers_do"])), ("teachers", len(teachers)), ("findings_of_studies", len(card["studies_say"])),
                                         ("things_the_craft_says", len(card["the_craft_says"]))))
        card["learners_say"].sort(key=lambda x: -int(x.get("comments") or 0))
        for where, most in SHOWN.items():
            card[where] = card[where][:most]
        out_cards.append(card)
    out = OrderedDict()
    out["contract"] = CONTRACT
    out["what_this_is"] = ("What the mentor's research holds, cut by who the learner is: for each kind of person, what such learners write under lessons, what teachers do for them, what studies say, "
                           "what people of the craft of movement say, and how many dances answer them. Cut by the words of each item, with no model: a first form, to be audited.")
    out["asked_by"] = "the owner, 15 December 2026: the cut of how to communicate with each client, by where he is, his wishes, his needs and his abilities"
    out["axes"] = AXES
    out["counts"] = OrderedDict((("kinds_of_person", len(cards)), ("spoken_to_by_two_kinds_of_witness_or_more", len(by_state["two kinds of witness or more"])),
                                 ("spoken_to_by_one_kind_of_witness", len(by_state["one kind of witness"])), ("spoken_to_by_nothing", len(by_state["nothing"])),
                                 ("lessons_made_for_a_kind_of_person", 0)))
    out["spoken_to_by_nothing"] = by_state["nothing"]
    out["spoken_to_by_one_kind_of_witness"] = by_state["one kind of witness"]
    out["what_was_placed"] = OrderedDict((source, OrderedDict((("items", t["items"]), ("under_a_kind_of_person", t["under_a_kind"])))) for source, t in placed.items())
    out["not_done"] = NOT_DONE
    out["kinds"] = out_cards
    return out


def run(root="."):
    from .common import Report, jload, today
    rep, day = Report("fit"), today()
    system = jload(os.path.join(root, "pedagogy", "bdf_system.json"), None)
    if not isinstance(system, dict):
        rep.note("the mentor's research is not written yet: nothing to cut")
        return rep.finish()
    out = build(system, jload(os.path.join(root, "public", "catalog", "person.json"), {}) or {}, jload(os.path.join(root, "public", "catalog", "craft.json"), {}) or {})
    save_if_changed(os.path.join(root, "public", "catalog", "fit.json"), out, day)
    for k, v in out["counts"].items():
        rep.inc(k, v)
    rep.inc("items_of_the_research", sum(t["items"] for t in out["what_was_placed"].values()))
    rep.inc("items_under_a_kind_of_person", sum(t["under_a_kind_of_person"] for t in out["what_was_placed"].values()))
    c = out["counts"]
    rep.note("the cut by person: of %d kinds, %d are spoken to by two kinds of witness, %d by one, %d by nothing (%s)" % (
        c["kinds_of_person"], c["spoken_to_by_two_kinds_of_witness_or_more"], c["spoken_to_by_one_kind_of_witness"], c["spoken_to_by_nothing"], ", ".join(out["spoken_to_by_nothing"]) or "none"))
    return rep.finish()
