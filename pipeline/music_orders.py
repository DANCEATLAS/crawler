"""Orders for teaching music, and the gate for the day they are made (7 December 2026, evening).

The owner, at 17:23 Japan time: "cross ref authentication must - and system ready for activation for mass song production at
'go' moment is must." Both are made here every night, by rule, from the music cards (teaching_music.py). No model and no
service: nothing is made here today and nothing is spent.

AUTHENTICATION, twice (LEDGER.md, rule 12):
  1. An order hands a maker ONLY facts held by two witnesses that do not depend on each other. A fact with one witness is
     not handed over: the order names it as waiting, with what would authenticate it.
  2. A made piece is kept only when a measure that is not its maker's own agrees with its order. What a maker says about its
     own piece is one witness; the measure is the second.

READY FOR THE GO MOMENT:
  An order is `ready` when the three facts nothing can be asked without are authenticated: which music, how fast, how it is
  counted. It is `complete` when the sound itself is authenticated too. The queue holds the ready orders, the dances on the
  starting line first. `produce()` is the line the go moment switches on: order by order and level by level it asks a maker,
  measures the piece, gates it and keeps it. It asks nothing unless three things exist, and none exists today:
    the owner's go, written in pipeline_state/spending_policy.json (music_making: enabled, his words, the most pieces);
    a maker named in MUSIC_MAKER with its adapter, pipeline/makers/<name>.py: make(order, level);
    a measure of our own, pipeline/sound.py: measure(sound) and keep(slug, level, sound).
  What that day still needs is written in AT_GO and in every night's file, so that nothing is found out on the day itself.
"""
import collections
import glob
import importlib
import os
import statistics

from .canon import plain
from .near import save_if_changed
from .teaching_music import BEGIN, FILLS, HELD, MISSING, NEVER, ONE, PARTS
from .tempo import fits

CONTRACT = "da_music_orders_v1"
MUST = BEGIN                                                    # which music, how fast, how it is counted
SOUND = ("instruments", "rhythm_as_a_grid", "feel", "key_and_mode", "harmony", "form")       # the sound itself
PART = {key: part for part, keys in PARTS.items() for key in keys}
APART = 0.04           # two levels closer than this are one level; and how far a made piece may measure from the tempo ordered.
                       # A number chosen on 7 December 2026 with no made piece in hand: it is read against the first real pieces.
MOST_TRIES = 2         # a level is asked of a maker at most twice: a maker costs money
ONE_MODE = 5           # major or minor is asked of a maker only when this many measured recordings agree and none differs: a measure
                       # often takes a minor key for its relative major, and three recordings do not make a style
RESEARCH = "the dance's research"
WHAT_IT_IS = ["slower first, then faster, then full speed", "no singing and no words: the mentor's voice is added over it in the lesson, in the learner's own language",
              "room is left for that voice", "every beat of the made piece is known, so that a spoken or sung word can land on it",
              "original: it leans on no one song and no one voice"]
THE_GATE = {"what_it_is": "A made piece is kept only when a measure that is not its maker's own agrees with its order. The maker's word about its own piece is one witness; the measure is the second.",
            "checked_by_measure": ["its tempo is the tempo ordered, within %d in a hundred" % round(APART * 100), "its tempo lies in the span the style holds",
                                   "the maker's word and the measure agree, when the maker says a tempo", "major or minor as all the style's measured recordings are, when %d or more agree and none differs" % ONE_MODE,
                                   "it has no singing, when the measure can tell"],
            "not_checked_yet": ["its instruments", "how it is counted: where the first count falls", "its feel: straight or swung", "what those who know the style say", "what a listener says"],
            "a_level_is_asked_at_most": MOST_TRIES}
AT_GO = [
    "The owner's go, written in pipeline_state/spending_policy.json as music_making: enabled, his own words as the reference, and the most pieces that may ever be asked. Until it is written this line asks nothing.",
    "A maker: a service, or an open model on rented hardware. Its terms are read that day and kept with every piece: who owns what it makes, whether a piece may be used outside the maker's own platform and sold, whether its machine origin must be said, what the maker learned from (VULNERABILITIES.md, A9 and the watch table).",
    "The maker's adapter, one small file: pipeline/makers/<name>.py with make(order, level). It turns one level of one order into the maker's request and hands back the sound and what the maker says about it. The maker's name goes in MUSIC_MAKER.",
    "A measure of our own: pipeline/sound.py with measure(sound) (tempo, every beat, major or minor; later singing or none, and the first count) by an open analysis library, and keep(slug, level, sound). It is tried on the free recordings first. Without it no maker is asked: a piece that nothing of ours measured is not kept.",
    "A place for the sound that is not the public repository. Its address and its cost are the owner's decision.",
    "The first pieces are heard by a person before any is offered to a learner, and the gate's tolerance is read against them.",
    "A piece is offered only with its label: made, for teaching, and the tradition it learned from. The tradition is named only when two witnesses hold whose music it is; today one witness says it for every dance, so no label can name it yet.",
]


def _pt(card, key):
    p = (card.get(PART[key]) or {}).get(key)
    return p if isinstance(p, dict) and p.get("state") in (HELD, ONE) else {"state": MISSING}


def real_tempos(span, measured):
    """The measured tempos that lie in the span, each as the dance runs: a measure reads a tempo as it is, at half or at double."""
    out = []
    for bpm in measured or []:
        how = fits(bpm, span)
        if how == "as measured":
            out.append(bpm)
        elif how == "at half":
            out.append(bpm / 2)
        elif how == "at double":
            out.append(bpm * 2)
    return out


def levels(span, measured):
    """Slow first, then faster, then full speed: as teachers do (the mentor's research, the practice tempo_ramp). The numbers
    are the style's own. Slow is the slowest the style's music is held to run. Full is the middle of its measured recordings,
    or of the held span when none lies in it. Faster is halfway. A level slower than the style itself is not ordered: how slow
    helps a learner, and where a style stops being itself, are not known yet (MUSIC_STRATEGY.md)."""
    lo, hi = float(span[0]), float(span[1])
    real = real_tempos(span, measured)
    full = min(max(statistics.median(real), lo), hi) if real else (lo + hi) / 2
    out = [full]
    for bpm in ((lo + full) / 2, lo):
        if out[-1] - bpm > out[-1] * APART:
            out.append(bpm)
    out.reverse()
    names = {1: ("full",), 2: ("slow", "full"), 3: ("slow", "faster", "full")}[len(out)]
    # The dance is counted at one speed and a measure may read the same sound at half or at double (salsa is counted near 200
    # and measured near 100; bossa nova the other way). A maker thinks as a measure does, so both numbers are handed over.
    how = collections.Counter(fits(bpm, span) for bpm in measured or [] if fits(bpm, span) != "outside").most_common(1)
    reads = {"at double": 0.5, "at half": 2.0}.get(how[0][0] if how else "", 1.0)
    return [dict({"level": name, "beats_a_minute": round(bpm)}, **({"a_measure_reads_about": round(bpm * reads)} if reads != 1.0 else {})) for name, bpm in zip(names, out)]


def one_mode(key_and_mode):
    """The mode all the style's measured recordings share, when ONE_MODE or more were measured and none differs."""
    v = (key_and_mode or {}).get("value") if isinstance(key_and_mode, dict) else None
    if not isinstance(v, dict):
        return None
    major, minor = int(v.get("major") or 0), int(v.get("minor") or 0)
    return "major" if major >= ONE_MODE and not minor else "minor" if minor >= ONE_MODE and not major else None


def brief(o):
    """The plain words handed to a maker with a level: authenticated facts, the owner's requirements, and what is never done."""
    f = o["authenticated"]
    said = str(f["counted"].get("value") or "").strip()
    lines = ["Teaching music for the dance %s." % plain(o["name"] or o["slug"]), "The music: %s." % f["danced_to"]["value"]]
    if said:
        lines.append(said[0].upper() + said[1:] + ".")
    mode = one_mode(f.get("key_and_mode"))
    if mode:
        lines.append("Its measured recordings are all in a %s key." % mode)
    lines += ["No singing and no words: a voice is added over it in the lesson.", "Room is left for that voice.", "Original: it leans on no one song and no one voice."]
    return " ".join(lines)


def order(card):
    """One dance's order, from its music card. Only authenticated facts are handed over; the rest is named as waiting."""
    facts, waits = {}, {}
    for key in MUST + SOUND + ("length",):
        p = _pt(card, key)
        if p["state"] == HELD:
            facts[key] = {k: v for k, v in p.items() if k not in ("state", "would_make_it_held")}
        elif key != "length":
            waits[key] = {"has": p["state"], "lacks": p.get("would_make_it_held") or ("a second witness that does not depend on the first" if p["state"] == ONE else FILLS[key])}
    t = facts.get("tempo")
    if t and (RESEARCH not in (t.get("witnesses") or []) or not t.get("beats_a_minute")):
        # recordings agree with each other, and nothing says whether the dance runs at that speed, at half or at double
        waits["tempo"] = {"has": "recordings that agree with each other", "lacks": "the dance's own research saying how fast it runs: a measure cannot tell a tempo from its half or its double"}
        del facts["tempo"]
    ready = all(k in facts for k in MUST)
    out = {"slug": card.get("slug"), "name": card.get("name"), "on_the_starting_line": bool(card.get("on_the_starting_line")),
           "ready": ready, "complete": ready and all(k in facts for k in SOUND), "authenticated": facts, "waits_for": waits}
    if ready:
        out["levels"] = levels(facts["tempo"]["beats_a_minute"], facts["tempo"].get("measured"))
        out["asked_of_the_maker"] = brief(out)
    # the label of a made piece names the tradition it learned from (NEVER), and a name on a label is a fact like any other:
    # it is printed only when two witnesses hold whose music this is
    whose = _pt(card, "belongs_to")
    named = str(whose.get("value") or "").strip() if whose["state"] == HELD else ""
    out["label"] = "Made music, for teaching." + (" It learned from the tradition of %s." % named if named else "")
    out["the_label_names_its_tradition"] = bool(named)
    if not named:
        waits["belongs_to"] = {"has": whose["state"], "lacks": "whose music it is, by a second witness that does not depend on the first: a made piece is not offered before its label can name the tradition it learned from"}
    return out


def gate(o, level, measured, says=None):
    """Is a made piece what was ordered? measured: what a tool that is not the maker's reads in the sound
    ({"bpm", "mode", "sung"}). says: what the maker says about its own piece, if anything."""
    measured, says = measured if isinstance(measured, dict) else {}, says if isinstance(says, dict) else {}
    span, want, bpm = o["authenticated"]["tempo"]["beats_a_minute"], level["beats_a_minute"], measured.get("bpm")
    read = min((bpm, bpm / 2, bpm * 2), key=lambda x: abs(x - want)) if isinstance(bpm, (int, float)) and not isinstance(bpm, bool) and bpm > 0 else None
    near = lambda a, b: a is not None and abs(a - b) <= b * APART
    checks = [{"check": "its tempo is the tempo ordered", "ordered": want, "measured": bpm, "ok": near(read, want)},
              {"check": "its tempo lies in the span the style holds", "span": span, "measured": bpm, "ok": read is not None and fits(read, span) == "as measured"}]
    not_checked = list(THE_GATE["not_checked_yet"])
    told = says.get("bpm")
    if isinstance(told, (int, float)) and not isinstance(told, bool) and told > 0:
        checks.append({"check": "the maker's word and the measure agree", "the_maker_says": told, "measured": bpm, "ok": read is not None and near(min((told, told / 2, told * 2), key=lambda x: abs(x - read)), read)})
    mode = one_mode(o["authenticated"].get("key_and_mode"))
    if mode and measured.get("mode") in ("major", "minor"):
        checks.append({"check": "major or minor as all the style's measured recordings are", "the_style": mode, "measured": measured["mode"], "ok": measured["mode"] == mode})
    elif mode:
        not_checked.append("major or minor: the measure did not say")
    if isinstance(measured.get("sung"), bool):
        checks.append({"check": "it has no singing", "measured": "sung" if measured["sung"] else "not sung", "ok": not measured["sung"]})
    else:
        not_checked.append("that it has no singing: the measure cannot tell yet")
    return {"accepted": all(c["ok"] for c in checks), "checks": checks, "not_checked": not_checked}


def allowed(policy, made):
    """How many pieces may still be asked. The go moment is the owner's, and it is written where his direction on models is:
    spending_policy.json, music_making = {"enabled": true, "authorization_reference": his words, "most_pieces": a number}."""
    go = (policy or {}).get("music_making") if isinstance((policy or {}).get("music_making"), dict) else {}
    if go.get("enabled") is not True or not str(go.get("authorization_reference") or "").strip():
        return 0
    try:
        most = int(go.get("most_pieces") or 0)
    except (TypeError, ValueError):
        return 0
    asked = sum(int(r.get("tries") or 0) for r in (made or {}).values() if isinstance(r, dict))
    return max(0, most - asked)


def produce(queue, make, measure, keep, made=None, budget=0, day=None):
    """The line the go moment switches on. For each ready order and each of its levels not kept yet: ask the maker, measure the
    piece with a tool that is not the maker's, gate it, keep it or say why not. make(order, level) -> {"sound", "says",
    "maker", "terms"}; measure(sound) -> {"bpm", "beats", "mode", "sung"}; keep(slug, level, sound) -> where it is kept.
    Returns (the record of every piece asked, how many were asked now). With no budget nothing is asked."""
    made, asked = dict(made or {}), 0
    for o in queue:
        for level in o.get("levels") or []:
            key = "%s/%s" % (o["slug"], level["level"])
            old = made.get(key) if isinstance(made.get(key), dict) else {}
            if old.get("accepted") or int(old.get("tries") or 0) >= MOST_TRIES:
                continue
            if asked >= budget:
                return made, asked
            asked += 1
            rec = {"dance": o["slug"], "level": level["level"], "ordered": level["beats_a_minute"], "tries": int(old.get("tries") or 0) + 1, "on": day, "accepted": False}
            try:
                piece = make(o, level)
            except Exception as e:
                piece, rec["why"] = None, "the maker did not answer: " + type(e).__name__
            if isinstance(piece, dict) and piece.get("sound"):
                rec.update({"maker": piece.get("maker"), "terms": piece.get("terms"), "the_maker_says": piece.get("says")})
                try:
                    heard = measure(piece["sound"])
                except Exception as e:
                    heard, rec["why"] = None, "the measure failed: " + type(e).__name__
                if isinstance(heard, dict):
                    verdict = gate(o, level, heard, piece.get("says"))
                    rec.update({"accepted": verdict["accepted"], "checks": verdict["checks"], "not_checked": verdict["not_checked"], "measured": {k: heard[k] for k in ("bpm", "mode", "sung", "seconds") if k in heard}})
                    if verdict["accepted"]:
                        rec.update({"kept_at": keep(o["slug"], level["level"], piece["sound"]), "beats": heard.get("beats"), "label": o.get("label"),
                                    "the_label_names_its_tradition": bool(o.get("the_label_names_its_tradition")), "heard_by_a_person": False})
                    else:
                        rec["why"] = "; ".join(c["check"] for c in verdict["checks"] if not c["ok"])
            elif "why" not in rec:
                rec["why"] = "the maker returned no sound"
            made[key] = rec
    return made, asked


def index(orders):
    """The queue, and the meter of the go moment: how many orders are ready, and which one witness would open the most."""
    queue = sorted((o for o in orders.values() if o["ready"]), key=lambda o: (not o["on_the_starting_line"], o["slug"]))
    lacking, away, groups = collections.Counter(), collections.defaultdict(list), collections.Counter()
    for slug, o in sorted(orders.items()):
        miss = [k for k in MUST if k in o["waits_for"]]
        for k in miss:
            lacking[k] += 1
        if len(miss) == 1:
            away[miss[0]].append({"dance": slug, "has": o["waits_for"][miss[0]]["has"]})
        if miss:
            groups[" + ".join(miss)] += 1
    sound = {k: {"authenticated": sum(1 for o in orders.values() if k in o["authenticated"]), "one_witness": sum(1 for o in orders.values() if (o["waits_for"].get(k) or {}).get("has") == ONE)} for k in SOUND}
    return {"contract": CONTRACT,
            "what_this_is": "Orders for teaching music: what would be handed to a maker of music on the day the owner says go, and the gate a made piece must pass. An order holds only facts authenticated by two witnesses that do not depend on each other (the music cards, m/<slug>.json, name the witnesses). Nothing is made today and nothing is spent.",
            "what_teaching_music_is": WHAT_IT_IS,
            "meter": {"dances": len(orders), "ready": len(queue), "ready_on_the_starting_line": sum(1 for o in queue if o["on_the_starting_line"]), "complete": sum(1 for o in queue if o["complete"]),
                      "ready_with_a_label_that_names_its_tradition": sum(1 for o in queue if o["the_label_names_its_tradition"]),
                      "pieces_wanted": sum(len(o["levels"]) for o in queue),
                      "one_fact_away": {k: away.get(k, []) for k in MUST}, "lacking": {k: lacking.get(k, 0) for k in MUST}, "lacking_together": dict(sorted(groups.items(), key=lambda kv: -kv[1])),
                      "the_sound": sound},
            "queue": queue,
            "the_gate": THE_GATE,
            "at_go": AT_GO,
            "never": NEVER}


def run(root=".", make=None, measure=None, keep=None):
    from .common import Report, jload, jsave, today
    rep = Report("music_orders")
    cat, day = os.path.join(root, "public", "catalog"), today()
    orders = {}
    for f in sorted(glob.glob(os.path.join(cat, "m", "*.json"))):
        card = jload(f, None)
        if isinstance(card, dict) and card.get("slug") and all(isinstance(card.get(part), dict) for part in PARTS):
            orders[card["slug"]] = order(card)
    idx = index(orders)
    made_path = os.path.join(root, "pipeline_state", "music_made.json")
    made = jload(made_path, {}) or {}
    policy = jload(os.path.join(root, "pipeline_state", "spending_policy.json"), {}) or {}
    may = allowed(policy, made)
    name = os.environ.get("MUSIC_MAKER", "").strip()
    if may and name and make is None:
        if not name.isidentifier():
            rep.error("MUSIC_MAKER is not the plain name of an adapter")
        else:
            try:
                make = importlib.import_module(__package__ + ".makers." + name).make
                sound = importlib.import_module(__package__ + ".sound")
                measure, keep = sound.measure, sound.keep
            except (ImportError, AttributeError) as e:
                make = None
                rep.error("the go is written and the line cannot run: %s (%s)" % (type(e).__name__, str(e)[:120]))
    if may and make and measure and keep:
        try:
            tonight = min(may, int(os.environ.get("MUSIC_BUDGET") or may))
        except ValueError:
            tonight = 0
        made, asked = produce(idx["queue"], make, measure, keep, made=made, budget=max(0, tonight), day=day)
        if asked:
            jsave(made_path, made)
            may = allowed(policy, made)
        rep.inc("pieces_asked", asked)
    kept = [r for r in made.values() if isinstance(r, dict) and r.get("accepted")]
    go = policy.get("music_making") if isinstance(policy.get("music_making"), dict) else {}
    idx["the_line"] = {"go_is_written": go.get("enabled") is True, "pieces_that_may_still_be_asked": may, "maker": name or None,
                       "pieces_kept": len(kept), "pieces_refused": sum(1 for r in made.values() if isinstance(r, dict) and not r.get("accepted")),
                       "kept_and_not_heard_by_a_person": sum(1 for r in kept if not r.get("heard_by_a_person"))}
    save_if_changed(os.path.join(cat, "music_orders.json"), idx, day)
    m = idx["meter"]
    for key in ("dances", "ready", "ready_on_the_starting_line", "complete", "ready_with_a_label_that_names_its_tradition", "pieces_wanted"):
        rep.inc("orders_" + key if key != "pieces_wanted" else key, m[key])
    for key in MUST:
        rep.inc("one_fact_away_" + key, len(m["one_fact_away"][key]))
        rep.inc("lacking_" + key, m["lacking"][key])
    rep.inc("pieces_kept", len(kept))
    if not may:
        rep.note("no go is written in the spending policy: nothing is asked of any maker")
    return rep.finish()
