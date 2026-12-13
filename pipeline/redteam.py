"""The red team: every night it looks for what nobody has named yet (13 December 2026).

The owner, that day: "the biggest issues that there are for this vision [are the] countless elements that I have not even
discovered that are missing ... what I'm most interested in is finding a process that will continuously develop better
understanding how to uncover these elements that we are not aware of yet ... this needs to be an ongoing mission, just
like it's an ongoing mission to find out how teaching dancing happens." And of a quick answer another model had given
him: "they might be wrong, they might be right. Don't take it as the truth."

How it hunts (REDTEAM.md is the charter):
  * A CHAIR is someone who would see what we do not: the parent of a four-year-old, a physiotherapist, an engineer of
    display glasses, the keeper of a tradition, a grant officer, a learner nobody thought of. Each night the next chair
    is seated before the next PART of the vision, shown what the library holds there (figures counted that night by
    rule) and the gaps the register already names (VULNERABILITIES.md), and asked for what is missing and is NOT on
    that list.
  * The question goes to two different free models. Neither is believed: what a chair names is a CANDIDATE, kept with
    who named it. The same thing named again by another chair or another model is counted, not doubled.
  * A candidate is judged in a working session: confirmed (with a figure, and entered in the register), already known,
    or dismissed with the reason. The judgements are a file kept by hand: pipeline_state/redteam_judged.json.
  * The red team measures itself. For every chair and every model: how many of its candidates were confirmed. A chair
    that sat three times, was judged, and brought nothing confirmed is marked for replacing; and every chair may name a
    chair that is missing.
Nothing a chair says reaches a learner. Nothing is spent: two questions a night to the free models.
"""
import os
import re

from .near import save_if_changed

CONTRACT = "da_redteam_v1"
MOST = 6               # candidates one model may name in one sitting
SAME = 0.6             # two wordings are one candidate when this share of the shorter one's words is in the other, and at least three words
SHOWN = 40             # candidates waiting for a judgement that the public file shows, the most named first
CHAIRS = [
    ("parent_of_a_small_child", "the parent of a four-year-old who wants to dance with the child at home, ten minutes at a time"),
    ("kindergarten_teacher", "a kindergarten teacher with twenty children, one room and fifteen minutes"),
    ("physiotherapist", "a physiotherapist whose patients ask whether they may follow this mentor"),
    ("older_beginner", "a beginner of seventy with a new hip, who lives alone and has never danced"),
    ("wheelchair_dancer", "a dancer who uses a wheelchair"),
    ("deaf_learner", "a learner who is deaf"),
    ("blind_learner", "a learner who is blind"),
    ("keeper_of_a_tradition", "an elder who keeps the dance of her people and hears that a machine now teaches it"),
    ("musician_of_the_style", "a musician who has played one style all his life and listens for what is false"),
    ("ethnomusicologist", "a scholar of music and dance who knows what a summary flattens: variants, disputes, who may speak"),
    ("competitive_dancer", "a competitive dancer who wants to be corrected precisely, not praised"),
    ("teacher_of_thirty_years", "a dance teacher of thirty years who has seen every way a beginner fails and leaves"),
    ("glasses_engineer", "an engineer who builds display glasses: what the sensors see, the field of view, the battery, the delay"),
    ("motion_engineer", "an engineer who makes a figure move from words and music"),
    ("voice_agent_engineer", "an engineer of voice agents: interruptions, silence, delay, memory, a room with other people in it"),
    ("childrens_safety_regulator", "a regulator of children's safety online and of machines that befriend children"),
    ("rights_lawyer", "a lawyer of music, film and choreography rights in several countries"),
    ("privacy_officer", "a privacy officer: cameras, microphones, bodies and homes"),
    ("grant_officer", "a grant officer of a culture or health foundation who must justify every payment with evidence"),
    ("learning_scientist", "a scientist of how skills of the body are learned, kept and lost"),
    ("game_designer", "a designer of games that people return to without being trapped"),
    ("bride_in_six_weeks", "a bride with six weeks to her first dance and a partner who says he cannot dance"),
    ("grandchild_of_emigrants", "a grandchild of emigrants who wants the dances of a country never visited"),
    ("sceptical_journalist", "a journalist writing, two years from now, the story of how this failed"),
    ("larger_rival", "the product lead of a large company building the same thing with a thousand times the money"),
    ("dj_who_reads_a_floor", "a DJ of thirty years who reads a floor and knows which record moves which people"),
    ("someone_nobody_thought_of", "someone this project has not thought of at all: say first, in your answer, who you are"),
]
# part -> (its name, what the vision says of it, the parts of the nightly drill it is shown, whether the music card / the needs of a person are shown)
PARTS = [
    ("mentor", "The mentor: how dancing is taught", "The mentor teaches anyone to dance so that it rewards at once; it adapts to each person, speaks their language, offers without being asked and notices silence.", ("teaching", "movement"), False, False),
    ("music", "The music school", "The mentor knows the music of every style as its best musicians do, teaches the music itself, plays or names real recordings, and one day asks for original teaching music.", ("music",), True, False),
    ("worlds", "The worlds", "When the mentor teaches a dance, the place, the dress, the people and the sound of that dance's world appear around the learner, true to the people it belongs to.", ("world",), False, False),
    ("person", "The person", "Every person is different: age, body, mind, mood, reason, level. The mentor finds what fits this person and changes with them.", ("people",), False, True),
    ("body_and_eyes", "The mentor's body and eyes", "The mentor shows every move with a body of its own and sees how the learner moves, on display glasses and whatever comes after them.", ("movement",), False, False),
    ("ground", "The ground", "Rights, law, safety, money from grants and no investors, no single point of failure, and a library no platform can take away.", (), False, False),
]
STOP = set("a an and any are as at be been being but by can could do does each every for from had has have how if in into is it its may more most must no nor not of on one or other "
           "over own per so some such than that the their them then there these they this those to too under up very was were what when where which who whom why will with would yet "
           "dance dances dancer dancers dancing mentor library data learner learners person people need needs missing lack lacks held holds hold thing things".split())


def words(text):
    """The words that carry a candidate's meaning: lower case, no small words, plain endings cut."""
    out = set()
    for w in re.findall(r"[a-z]+", str(text or "").lower()):
        if w in STOP or len(w) < 3:
            continue
        for end in ("ings", "ing", "ies", "ed", "es", "s"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[:len(w) - len(end)]
                break
        out.add(w)
    return out


def same(a, b):
    """Two wordings name one thing: most of the shorter one's words are in the other."""
    both = len(a & b)
    return both >= 3 and both >= SAME * min(len(a), len(b))


def known(root):
    """The gaps the register already names: 'A1. The mentor can rarely name a song.' One line each."""
    try:
        with open(os.path.join(root, "VULNERABILITIES.md"), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return []
    return [" ".join(m.split()) for m in re.findall(r"^- \*\*([A-Z]\d+[a-z]?\. [^*\n]{4,160}?)\*\*", text, re.M)]


def sheet(part, drill, cards, orders, person):
    """What the library holds today for one part of the vision, as lines a chair can read."""
    _, _, _, drill_parts, with_card, with_needs = part
    lib = (drill or {}).get("library") or {}
    lines = ["The road of a dance: %s listed, %s published, %s may be taught, %s on the starting line (every line there)." % tuple(lib.get(k, "?") for k in ("listed", "published", "may_be_taught", "on_the_starting_line"))]
    for l in (drill or {}).get("lines") or []:
        if l.get("part") in drill_parts:
            got = l.get("in_the_library") or {}
            lines.append("- The mentor %s: %s" % (l.get("the_mentor"), "nobody makes this yet" if l.get("state") != "counted" else "%s of %s dances" % (got.get("have"), got.get("of"))))
    if with_card:
        for key, p in ((cards or {}).get("points") or {}).items():
            lines.append("- Music, %s: held by two witnesses for %s dances, by one for %s, by none for %s" % (key.replace("_", " "), p.get("held"), p.get("one_witness"), p.get("missing")))
        m = (orders or {}).get("meter") or {}
        if m:
            lines.append("- Orders for teaching music that hold only authenticated facts: %s ready of %s; none was ever made." % (m.get("ready"), m.get("dances")))
    if part[0] == "ground":
        go = (orders or {}).get("the_line") or {}
        lines += ["- Everything is made at night by free services; nothing is paid for, and no investor is taken.",
                  "- The whole library is plain files in one public repository; one free family of models does the reading and the writing.",
                  "- Music of our own: the owner's go is %s; %s pieces were ever made." % ("written" if go.get("go_is_written") else "not written", go.get("pieces_kept", 0))]
    if with_needs:
        for need, v in ((person or {}).get("needs") or {}).items():
            lines.append("- A person asks for '%s': held by two witnesses for %s dances, by one witness for %s" % (v.get("says"), v.get("dances_held"), v.get("dances_with_one_witness")))
        for need, v in ((person or {}).get("nothing_answers") or {}).items():
            lines.append("- A person asks for '%s': nothing in the library answers" % v.get("a_person_asks"))
    return lines


SYSTEM = """You are one member of a red team. A small project is building, for free and by machine, the knowledge that an AI dance mentor will need. The mentor will teach every dance of the world, in conversation, on display glasses and whatever comes after them, to any person, in their own language, with the dance's own music and its world. Nothing is launched yet: only the knowledge is being gathered, so that nothing is found missing on the day the technology is ready.
The project's owner is sure that the most dangerous gaps are the ones nobody has named. Your work is to name them.
You sit in one chair and speak only from it. YOUR CHAIR: %s.
You are shown one part of the vision, what the library holds for it today (figures counted last night), the gaps the project already knows, and what other chairs have already named.
Name what is missing and is NOT on those lists: what would make the mentor fail the person in your chair, or fail on the day the technology arrives because a kind of data, a rule or a proof was never gathered. Each must be concrete enough to be counted. Do not praise. Do not say a listed gap again in other words. If little that is new comes to you, name less: an empty list is an honest answer.
Return JSON: {"missing": [{"what": "the thing that is missing, at most 25 words", "why": "how it fails a real person or the launch, at most 30 words", "fill": "a free source, a measure or a rule that would fill it, at most 30 words", "count": "the figure that would show it filled, at most 15 words"}], "wrong": "a listed gap or a figure you think is mistaken, and why, at most 30 words, or an empty string", "chair": "someone who should sit on this team and is not described by your chair, at most 20 words, or an empty string"}. At most %d items in missing."""


def ask(llm, chair, part, lines, gaps, waiting):
    """One sitting: the same question to one model, then to another. Returns [(model, answer)] for those that answered."""
    user = ("THE PART OF THE VISION: %s. %s\n\nWHAT THE LIBRARY HOLDS TODAY:\n%s\n\nGAPS THE PROJECT ALREADY KNOWS (do not say these again):\n%s\n\nNAMED BY OTHER CHAIRS, NOT YET JUDGED (do not say these again):\n%s"
            % (part[1], part[2], "\n".join(lines), "\n".join("- " + g for g in gaps) or "- none", "\n".join("- " + w for w in waiting) or "- none"))
    system, out, avoid = SYSTEM % (chair[1], MOST), [], []
    for _ in range(2):
        if avoid and not llm.askable(avoid=avoid):
            break
        answer = llm.json(system, user, temperature=0.8, max_tokens=2500, avoid=avoid or None)
        model = getattr(llm, "last_model", None) or "a model"
        if isinstance(answer, dict):
            out.append((model, answer))
        if not getattr(llm, "last_model", None):
            break                                     # nobody answered: the second question would go to nobody else
        avoid.append(model)
    return out


def clean(value, most=300):
    return " ".join(str(value or "").split())[:most]


def take(state, answers, chair, part, gaps, day):
    """File what one sitting named. Returns counters: named, new, said again by another, said again what is known."""
    cands = state.setdefault("candidates", [])
    gap_words = [words(g) for g in gaps]
    n = {"named": 0, "new": 0, "named_again": 0, "said_again_what_is_known": 0}
    for model, answer in answers:
        for item in (answer.get("missing") if isinstance(answer.get("missing"), list) else [])[:MOST]:
            what = clean(item.get("what") if isinstance(item, dict) else "")
            w = words(what)
            if len(w) < 3:
                continue
            n["named"] += 1
            if any(same(w, g) for g in gap_words):
                n["said_again_what_is_known"] += 1
                continue
            by = {"chair": chair[0], "part": part[0], "model": model, "on": day}
            old = next((c for c in cands if same(w, words(c["what"]))), None)
            if old:
                if not any(b["chair"] == by["chair"] and b["model"] == by["model"] for b in old["named_by"]):
                    old["named_by"].append(by)
                    n["named_again"] += 1
                continue
            state["last_id"] = int(state.get("last_id") or 0) + 1
            cands.append({"id": "R%d" % state["last_id"], "what": what, "why": clean(item.get("why")), "fill": clean(item.get("fill")), "count": clean(item.get("count"), 160), "named_by": [by]})
            n["new"] += 1
        wrong, missing_chair = clean(answer.get("wrong")), clean(answer.get("chair"), 200)
        if len(words(wrong)) >= 3:
            state.setdefault("said_to_be_wrong", []).append({"chair": chair[0], "model": model, "on": day, "says": wrong})
        if len(missing_chair) >= 4:
            state.setdefault("chairs_named_as_missing", []).append({"by": chair[0], "model": model, "on": day, "who": missing_chair})
    state["said_to_be_wrong"], state["chairs_named_as_missing"] = (state.get("said_to_be_wrong") or [])[-60:], (state.get("chairs_named_as_missing") or [])[-60:]
    return n


def score(state, judged):
    """The red team's own scoreboard: per chair and per model, what it named and what became of it."""
    chairs, models = {}, {}
    row = lambda: {"named": 0, "confirmed": 0, "already_known": 0, "dismissed": 0, "waiting": 0}
    for c in state.get("candidates") or []:
        verdict = (judged.get(c["id"]) or {}).get("verdict") if isinstance(judged.get(c["id"]), dict) else None
        key = {"confirmed": "confirmed", "known": "already_known", "dismissed": "dismissed"}.get(verdict, "waiting")
        for kind, table in (("chair", chairs), ("model", models)):
            for name in {b[kind] for b in c["named_by"]}:
                r = table.setdefault(name, row())
                r["named"] += 1
                r[key] += 1
    sat = state.get("sat") or {}
    for name, r in chairs.items():
        r["sat"] = int(sat.get(name) or 0)
        # judged at all, sat three times, and nothing it named was confirmed: another chair may see more
        r["to_replace"] = r["sat"] >= 3 and r["confirmed"] == 0 and r["waiting"] < r["named"]
    return chairs, models


def public(state, judged, tonight, day_next):
    cands = state.get("candidates") or []
    verdict = lambda c: (judged.get(c["id"]) or {}).get("verdict") if isinstance(judged.get(c["id"]), dict) else None
    waiting = [c for c in cands if verdict(c) not in ("confirmed", "known", "dismissed")]
    namers = lambda c: len({(b["chair"], b["model"]) for b in c["named_by"]})
    waiting.sort(key=lambda c: (-len({b["chair"] for b in c["named_by"]}), -namers(c), int(c["id"][1:])))
    chairs, models = score(state, judged)
    return {"contract": CONTRACT,
            "what_this_is": "The red team's nightly hunt for what nobody has named. Each night one chair (someone who would see what we do not) is seated before one part of the vision, shown what the library holds there and the gaps already known, and asked by two different free models what is missing. What a chair names is a candidate: it is not believed until a working session confirms it with a figure and enters it in the register (VULNERABILITIES.md). Nothing here reaches a learner.",
            "nights": int(state.get("turn") or 0), "tonight": tonight, "next": day_next,
            "candidates": {"named_so_far": len(cands), "waiting_for_a_judgement": len(waiting), "confirmed": sum(1 for c in cands if verdict(c) == "confirmed"), "already_known": sum(1 for c in cands if verdict(c) == "known"),
                           "dismissed": sum(1 for c in cands if verdict(c) == "dismissed"), "named_by_two_chairs": sum(1 for c in waiting if len({b["chair"] for b in c["named_by"]}) >= 2),
                           "named_by_two_models": sum(1 for c in waiting if len({b["model"] for b in c["named_by"]}) >= 2)},
            "waiting": [{"id": c["id"], "what": c["what"], "why": c["why"], "fill": c["fill"], "count": c["count"], "chairs": sorted({b["chair"] for b in c["named_by"]}), "models": sorted({b["model"] for b in c["named_by"]})} for c in waiting[:SHOWN]],
            "the_team_measures_itself": {"chairs": chairs, "models": models, "chairs_to_replace": sorted(k for k, v in chairs.items() if v.get("to_replace"))},
            "chairs_named_as_missing": (state.get("chairs_named_as_missing") or [])[-12:], "said_to_be_wrong": (state.get("said_to_be_wrong") or [])[-12:]}


def seats(turn):
    """Who sits tonight, and before which part. Every chair meets every part in turn."""
    return CHAIRS[turn % len(CHAIRS)], PARTS[(turn % len(CHAIRS) + turn // len(CHAIRS)) % len(PARTS)]


def run(root=".", llm=None):
    from .common import Report, jload, jsave, today
    rep = Report("redteam")
    cat, st = os.path.join(root, "public", "catalog"), os.path.join(root, "pipeline_state")
    state = jload(os.path.join(st, "redteam.json"), {}) or {}
    judged = jload(os.path.join(st, "redteam_judged.json"), {}) or {}
    day, tonight = today(), {"sat": False}
    if llm is None:
        from .common import LLM
        llm = LLM()
    try:
        sittings = max(0, int(os.environ.get("RED_TEAM_CHAIRS") or 1))
    except ValueError:
        sittings = 1
    if not getattr(llm, "enabled", False):
        rep.note("no model can be asked: the red team did not sit tonight")
        sittings = 0
    gaps = known(root)
    drill, cards = jload(os.path.join(cat, "experience.json"), {}) or {}, jload(os.path.join(cat, "music_cards.json"), {}) or {}
    orders, person = jload(os.path.join(cat, "music_orders.json"), {}) or {}, jload(os.path.join(cat, "person.json"), {}) or {}
    for _ in range(sittings):
        turn = int(state.get("turn") or 0)
        chair, part = seats(turn)
        waiting = [c["what"] for c in state.get("candidates") or [] if not isinstance(judged.get(c["id"]), dict)][-30:]
        before = int(getattr(llm, "requests", 0) or 0)
        answers = ask(llm, chair, part, sheet(part, drill, cards, orders, person), gaps, waiting)
        rep.inc("questions", int(getattr(llm, "requests", 0) or 0) - before)
        if not answers:
            rep.inc("sittings_nobody_answered")
            break                                       # the same chair sits tomorrow
        n = take(state, answers, chair, part, gaps, day)
        state["turn"] = turn + 1
        state.setdefault("sat", {})[chair[0]] = int((state.get("sat") or {}).get(chair[0]) or 0) + 1
        tonight = dict({"sat": True, "chair": chair[0], "who": chair[1], "part": part[0], "models": [m for m, _ in answers]}, **n)
        rep.inc("sittings")
        for key, value in n.items():
            rep.inc(key, value)
        if len(answers) < 2:
            rep.inc("sittings_with_one_model_only")
    if tonight["sat"]:
        jsave(os.path.join(st, "redteam.json"), state)
    chair, part = seats(int(state.get("turn") or 0))
    out = public(state, judged, tonight, {"chair": chair[0], "part": part[0]})
    save_if_changed(os.path.join(cat, "redteam.json"), out, day)
    for key in ("named_so_far", "waiting_for_a_judgement", "confirmed", "named_by_two_chairs", "named_by_two_models"):
        rep.inc("candidates_" + key, out["candidates"][key])
    rep.inc("gaps_the_register_names", len(gaps))
    return rep.finish()
