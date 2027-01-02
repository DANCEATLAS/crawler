"""The order of teaching, taken from a dance's own teachers (2 January 2027; the gap G8).

The owner, 30 December 2026: the music and the moves are taught 'simple moves first, then more complex'. Until this
day no dance held an order of teaching taken from its own teachers: which step comes first, which comes after which.
The lessons were already studied, each by itself: every study lists the steps its teacher teaches, in the order they
are taught. This stage sets the lessons of one dance side by side and counts, with no model and no service:

  * THE SAME STEP. Two teachers teach the same step when the names they give it hold the same words, once the words
    every step shares (step, move, part ...) and the dance's own name are taken away. A name that says 'basic', or
    the dance's own name, with nothing more than a direction ('side basic', 'basic in place', 'salsa basic', and the
    step called 'cabbage patch' in the dance of that name) is the dance's basic step: which
    basic a teacher means is not told apart here. 'Basic turn' is a turn. A name made only of shared words is too
    vague to match. A word is not a movement: two teachers who both say 'turn'
    are counted as naming one step, and the record says by which word.
  * AN ORDER THAT IS HELD. A step comes before another when lessons of two teachers or more teach it first and no
    lesson teaches it second. Where lessons go both ways the pair is written as taught both ways, and is not an order.
  * THE FIRST STEP. The step that two teachers or more teach first of all.
  * WHAT GROWS FROM WHAT. A step whose name holds the whole name of another step and more ('cabbage patch',
    'cabbage patch with the arms'), and that no lesson teaches before it, is written as a longer form of it. It is
    read from the names alone.

Every dance with steps from the lessons of two teachers gets one of four words: an order two teachers hold; a first
step two teachers share, and no more; taught in different orders; or no order to read, with the reason (its teachers
name no step alike, or one step only).
Nothing here is an instruction to a learner: it is what the dance's teachers do, counted.
"""
import os
from collections import Counter, OrderedDict, defaultdict

from .moves import FUNCTION, GENERIC, base, read_studies, tokens
from .near import save_if_changed

CONTRACT = "da_order_v1"
BASIC = frozenset(("basic", "basico", "basica", "basics", "base", "basique", "grundschritt"))
DIRECTION = frozenset(("side", "forward", "forwards", "back", "backward", "backwards", "front", "left", "right", "place", "open", "closed", "close", "rotating", "travelling",
                       "traveling", "progressive", "lateral", "adelante", "atras", "lado", "frente", "slow", "simple", "first", "fwd", "bwd", "footwork", "timing",
                       "rhythm", "count", "weight", "beginner"))
HELD, FIRST, BOTH_WAYS, NOTHING = "an order two teachers hold", "a first step two teachers share", "taught in different orders", "no order to read"
SHOWN = 14             # steps of one dance's order that the file writes


def key_of(name, known, own=()):
    """The words by which a step's name is matched: its own words without the ones every step shares and without the
    dance's own name (`own`). ('basic',) for a name that says basic and no more than a direction; None for a name too
    vague to match."""
    ws = [base(w, known) for w in tokens(name) if w not in FUNCTION]
    ws = [w[:-1] if w.endswith("s") and (w[:-1] in GENERIC or w[:-1] in BASIC or w[:-1] in DIRECTION) else w for w in ws]      # 'steps', 'basics', 'counts'
    core = sorted({w for w in ws if w not in GENERIC and w not in BASIC and w not in own})
    if all(w in DIRECTION for w in core) and any(w in BASIC or w in own for w in ws):
        return ("basic",)                                                 # 'side basic', 'salsa basic', and the step that carries the dance's own name
    return tuple(core) if core else None


def of_a_dance(lessons, dance=""):
    """lessons: [(lesson id, teacher, [step names in the order taught])] of one dance. The record of its order."""
    known = {w for _, _, names in lessons for n in names for w in tokens(n)}
    own = frozenset(tokens(dance))
    rows, said = [], defaultdict(Counter)
    for vid, teacher, names in lessons:
        seq = []
        for n in names:
            k = key_of(n, known, own)
            if k and k not in seq:
                seq.append(k)
            if k:
                said[k][" ".join(str(n).split())[:70]] += 1
        if seq:
            rows.append((vid, teacher or vid, seq))
    teachers = {t for _, t, _ in rows}
    by = defaultdict(set)
    for _, t, seq in rows:
        for k in seq:
            by[k].add(t)
    shared = {k for k, ts in by.items() if len(ts) >= 2}
    name = lambda k: sorted(said[k].items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]
    out = OrderedDict([("lessons", len(rows)), ("teachers", len(teachers)), ("steps_two_teachers_name_alike", len(shared))])
    if len(teachers) < 2:
        return None
    first = Counter()
    for t in teachers:
        for k in {seq[0] for _, tt, seq in rows if tt == t}:
            first[k] += 1
    begin = [k for k, n in first.most_common() if n >= 2]
    before, after = defaultdict(set), defaultdict(set)
    for _, t, seq in rows:
        mine = [k for k in seq if k in shared]
        for i, a in enumerate(mine):
            for b in mine[i + 1:]:
                before[(a, b)].add(t)
    held = sorted((a, b) for (a, b), ts in before.items() if len(ts) >= 2 and not before.get((b, a)))
    both = sorted({tuple(sorted((a, b))) for (a, b) in before if before.get((b, a))})
    place = {}
    for k in shared:
        at = [seq.index(k) / max(1, len(seq) - 1) for _, _, seq in rows if k in seq]
        place[k] = sum(at) / len(at)
    rank = {k: sum(1 for a, b in held if b == k) for k in shared}              # how many steps are held to come before it
    chain = sorted(shared, key=lambda k: (rank[k], place[k], k))
    plain = lambda k: " ".join(name(k).lower().split())
    taught_before = lambda b, a: any(b in seq and a in seq and seq.index(b) < seq.index(a) for _, _, seq in rows)
    grows = sorted((a, b) for a in by for b in by if a != b and len(plain(a)) >= 4 and plain(a) != plain(b) and plain(a) in plain(b) and not taught_before(b, a))
    if held:
        word, why = HELD, None
    elif begin:
        word, why = FIRST, None
    elif both:
        word, why = BOTH_WAYS, None
    else:
        word, why = NOTHING, ("its teachers name no step alike" if not shared else "its teachers name one step alike and nothing to set it against" if len(shared) == 1
                              else "the steps its teachers name alike are never taught in one lesson by two of them")
    out["says"] = word
    if why:
        out["because"] = why
    if begin:
        out["two_teachers_begin_with"] = name(begin[0])
    if shared:
        out["the_steps_in_the_order_held"] = [OrderedDict([("step", name(k)), ("matched_by", " ".join(k)), ("teachers", len(by[k])),
                                                           ("steps_held_to_come_before_it", rank[k])]) for k in chain[:SHOWN]]
    if held:
        out["pairs_held"] = len(held)
    if both:
        out["taught_both_ways"] = [[name(a), name(b)] for a, b in both[:6]]
        out["pairs_taught_both_ways"] = len(both)
    if grows:
        out["longer_forms"] = [OrderedDict([("of", name(a)), ("is", name(b))]) for a, b in grows[:6]]
    return out


def compute(studies, names):
    per = defaultdict(list)
    for slug, vid, channel, ex in studies:
        steps = [str(s.get("name")) for s in (ex.get("steps_taught") or []) if isinstance(s, dict) and str(s.get("name") or "").strip()]
        if steps:
            per[slug].append((vid, " ".join(str(channel or "").split()).lower(), steps))
    dances, c = OrderedDict(), Counter()
    c["dances_with_steps_from_a_lesson"] = len(per)
    for slug in sorted(per):
        one = of_a_dance(per[slug], str(names.get(slug) or slug).replace("-", " "))
        if one is None:
            c["of_them_with_one_teacher"] += 1
            continue
        c["dances_with_steps_from_two_teachers"] += 1
        c[{HELD: "with_an_order_two_teachers_hold", FIRST: "with_a_first_step_two_teachers_share_and_no_more", BOTH_WAYS: "taught_in_different_orders",
           NOTHING: "with_no_order_to_read"}[one["says"]]] += 1
        c["whose_first_step_two_teachers_share"] += 1 if one.get("two_teachers_begin_with") else 0
        c["pairs_of_steps_held_in_one_order"] += one.get("pairs_held", 0)
        c["whose_teachers_name_no_step_alike"] += 1 if one.get("because", "").startswith("its teachers name no step") else 0
        dances[slug] = OrderedDict([("name", names.get(slug) or slug)] + list(one.items()))
    for k in ("of_them_with_one_teacher", "dances_with_steps_from_two_teachers", "with_an_order_two_teachers_hold", "with_a_first_step_two_teachers_share_and_no_more",
              "taught_in_different_orders", "with_no_order_to_read",
              "whose_first_step_two_teachers_share", "pairs_of_steps_held_in_one_order", "whose_teachers_name_no_step_alike"):
        c[k] += 0
    return OrderedDict([("contract", CONTRACT),
                        ("what_this_is", "For each dance whose lessons by two teachers or more name steps: the order in which its own teachers teach them, counted from the "
                                         "studies of the lessons with no model. A step is matched by the words of its name; an order is held when two teachers teach it so and no "
                                         "lesson the other way. It is what the teachers do, not an instruction, and nobody who dances has confirmed it."),
                        ("counts", OrderedDict(sorted(c.items()))), ("dances", dances)])


def run(root="."):
    from .common import Report, today
    from .near import load_docs, WITHHELD
    rep = Report("order")
    docs = load_docs(root)
    may = {s for s, d in docs.items() if d.get("state") not in WITHHELD and not (d.get("card") or {}).get("_is_sacred")}
    obj = compute(read_studies(root, may), {s: d.get("name") or s for s, d in docs.items()})
    for k, v in obj["counts"].items():
        rep.inc(k, v)
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, "public", "catalog", "order.json"), obj, today()) else 0)
    return rep.finish()
