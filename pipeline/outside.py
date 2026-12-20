"""A mind of another family, asked every night; and the brief any outside mind can read (19 December 2026).

The owner, that day: "it could be that you also need to ... work with other AI platforms, that will give you more
information: where you are missing, where more actions have to happen; and of course you work all the time into the
checklist, so that every AI you connect with understands absolutely what we are looking for ... what I ask is that we
have a way in which you improve yourself: how you understand the philosophy and how another AI understands the
philosophy are different." On 13 December, of another model's quick answer: "they might be wrong, they might be right.
Don't take it as the truth."

The list has held this since 13 December as not working: X8.4 ("an answer from outside, taken as a candidate and never
as the truth"), X15.10 and X6 (every model that reads and writes for the night is of one maker, so a mistake they share
is caught by nobody), X15.15 (everything he said was read by one model in one chat).

What this stage does.
  1. THE BRIEF. It writes `OUTSIDE_BRIEF.md` from the machine's own files, every night: what the product is for in the
     owner's words, the road from crumbs to the agent in four links, the walls, the map of places kind by kind, the
     weakest links of the whole list, and six questions. Any AI or person given its address reads the same thing the
     night's outside mind reads. The owner can carry that one address to any AI platform and bring the answer back.
  2. THE QUESTION. Through the repository's own service (GitHub Models: the workflow's own token, no account, no key,
     no money; rate-limited; `pipeline_state/spending_policy.json`, "outside_minds", allows it and can switch it off) it asks a model that is NOT of the maker the night works with two questions a night:
       - one kind of the map of places: which places are missing, and which of our states is wrong;
       - one part of the product: what is missing there that would make it fail.
     The kinds, the parts and the makers go round by turns, so that in a month every kind and every part was put before
     several makers' models.
  3. WHAT IS KEPT. Every answer is a CANDIDATE: kept in `pipeline_state/outside.json` with the model that gave it and
     the question it answered, and marked as not judged. Nothing an outside mind says changes the map, the list or any
     file. A session looks at each (the place itself, the claim itself) and writes its judgement by hand.

THE SAME DAY, AFTER THE FIRST RUN (atlas_daily 137). The service of step 2 no longer exists: GitHub retired GitHub Models on
30 July 2026, after what the assistant knows by itself ends. Every model "answered" within a second with a plain "OK".
A search made before building had returned the service's own pages as they once were, and one line of one result said
it was retired; that line was read and not followed (VULNERABILITIES.md, J37). Nothing was spent and nothing false
entered the library. Step 1 works and is written every night. Step 2 is switched off in the spending policy and no
token is given to the run; the code and its tests stay for the day a service of another maker is named there (a free
account and its key are the owner's step). Until then the brief is carried to other AI platforms by hand.

THE SAME DAY, 14:13. The owner carried the brief to another AI and pasted its answer back: 49 things named. A session
looked at each (the place's own page, the study's own page) and wrote its judgement in `pipeline_state/outside_carried.json`,
kept by hand so that the night's writing and a session's never meet in one file. This stage counts what waits there
too. An answer the owner carries comes from the largest models, which search the web themselves: it named places and
studies the night could not have found.

What this is not. A judge: tonight the outside mind names what may be missing; it does not yet check the night's own
readings (that is the next use: the second reader of `witness` and the checker of `checklist_work` are still of the
night's own maker). And an answer from outside is no more true than one from inside: on 17 December an abstract's
reader of the night's own family and this one would both have been asked the same wrong question.
"""
import os
import re

from .common import LLM, HttpError, Report, http, jload, jsave, today, warn
from .purpose import PURPOSE

API = "https://models.github.ai/inference/chat/completions"         # retired on 30 July 2026: answers "OK" to anything. Kept as the shape of the question; not asked (the spending policy)
CATALOGUE = "https://models.github.ai/catalog/models"
STATE = os.path.join("pipeline_state", "outside.json")
CARRIED = os.path.join("pipeline_state", "outside_carried.json")   # kept by hand: answers of other AIs that the owner carried, each thing named with a session's judgement (19 December 2026)
BRIEF = "OUTSIDE_BRIEF.md"
BRIEF_ADDRESS = "https://raw.githubusercontent.com/DANCEATLAS/crawler/main/OUTSIDE_BRIEF.md"
OWN_MAKER = ("google", "gemini", "gemma")            # the night reads and writes with one maker's models: its second opinion is not a second mind
MAKERS = ("openai", "mistral", "meta", "microsoft", "deepseek", "cohere", "xai", "ai21")    # by turns; a maker not listed here comes after them
KNOWN = ("openai/gpt-4o-mini", "openai/gpt-4.1-mini", "mistral-ai/mistral-small-2503", "meta/llama-3.3-70b-instruct", "microsoft/phi-4")    # asked when the catalogue does not answer
PARTS = ("L0.1", "L0.2", "L0.3", "L0.4")
KEEP, TRIES, ANSWER_TOKENS = 120, 3, 900
SYSTEM = ("You are asked as an outside critic by a small project that is building a healthy AI dance mentor. You were trained apart from the models that built it, and that is why you are asked. "
          "Say only what you have reason to believe; mark a guess as a guess. No praise, no summary of what you were shown. Answer with one JSON object and nothing else.")


def token():
    """The workflow's own token, given to the night under a name of its own (GITHUB_MODELS_TOKEN): no tool that looks for
    GITHUB_TOKEN by habit finds it. It goes into the header of a question and nowhere else: never a record, never a log."""
    return (os.environ.get("GITHUB_MODELS_TOKEN") or "").strip()


def allowed(root="."):
    """The spending policy decides, closed unless it says otherwise: (may an outside mind be asked, questions a night,
    models tried a question, tokens an answer). The service is free and rate-limited for every account, and paid use
    begins only when the repository's owner opts in: the policy is where that is written and switched off."""
    from .spending import ModelAllowance
    policy = jload(os.path.join(root, "pipeline_state", "spending_policy.json"), {}) or {}
    lane = policy.get("outside_minds") if isinstance(policy.get("outside_minds"), dict) else {}
    numbers = [lane.get("questions_a_night"), lane.get("tries_a_question"), lane.get("max_output_tokens_per_request")]
    ok = bool(ModelAllowance(policy)._base_ok() and lane.get("enabled") is True and all(type(n) is int and n > 0 for n in numbers))
    return (ok, min(numbers[0], 2), min(numbers[1], TRIES), min(numbers[2], ANSWER_TOKENS)) if ok else (False, 0, 0, 0)


def maker(model):
    return str(model).split("/")[0].lower().replace("-ai", "").replace("_", "-")


def _headers(tok):
    return {"Authorization": "Bearer " + tok, "Accept": "application/json"}


def models(tok):
    """The models of other makers the service offers for text, cheapest tier first; the short list known on the day this was written when the catalogue does not answer."""
    try:
        _, body, _ = http(CATALOGUE, headers=_headers(tok), timeout=30, retries=0)
        got = LLM.parse_json(body)
    except Exception:
        return list(KNOWN)
    out = []
    for m in got if isinstance(got, list) else []:
        i = str((m or {}).get("id") or "") if isinstance(m, dict) else ""
        outs = [str(x).lower() for x in (m.get("supported_output_modalities") or ["text"])] if isinstance(m, dict) else []
        if "/" in i and "text" in outs and not any(w in i.lower() for w in OWN_MAKER) and "embed" not in i.lower():
            out.append((0 if str(m.get("rate_limit_tier") or "").lower() == "low" else 1, i))
    return [i for _, i in sorted(out)] or list(KNOWN)


def by_turns(ids, turn):
    """One model a maker, the makers in an order that starts one further each night: so that over the nights the same question is put to minds trained apart from each other."""
    first = {}
    for i in ids:
        first.setdefault(maker(i), i)
    order = [m for m in MAKERS if m in first] + sorted(m for m in first if m not in MAKERS)
    if not order:
        return []
    k = turn % len(order)
    return [first[m] for m in order[k:] + order[:k]]


def say(tok, model, system, user, max_tokens=ANSWER_TOKENS):
    """One question to one model. The answer's text, or an exception. The token goes in a header and nowhere else."""
    _, body, _ = http(API, method="POST", headers=_headers(tok), timeout=90, retries=0,
                      json_body={"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "max_tokens": max_tokens, "temperature": 0.4})
    j = LLM.parse_json(body)
    return str((((j.get("choices") or [{}])[0].get("message") or {}).get("content")) or "")


def ask(tok, ids, system, user, away, tries=TRIES, max_tokens=ANSWER_TOKENS):
    """(what was answered as an object, the model, [what each model that did not answer gave back]). Up to three models of
    three makers are tried; a model that refused tonight is not asked again tonight."""
    refused = []
    for model in [i for i in ids if i not in away][:tries]:
        try:
            text = say(tok, model, system, user, max_tokens)
            got = LLM.parse_json(text)
            if isinstance(got, dict) and got:
                return got, model, refused
            refused.append("%s: an answer that is not an object" % model)
        except HttpError as e:
            away.add(model)
            refused.append("%s: HTTP %s" % (model, e.code))
        except Exception as e:
            refused.append("%s: %s" % (model, type(e).__name__))
    return None, None, refused


def short(v, n=300):
    return " ".join(str(v or "").split())[:n]


def the_vision():
    """What the product is for, in the owner's words, short enough to be read in a minute."""
    keys = ("it_is_not", "what_bdf_is", "what_one_process_does", "how_bdf_comes_to_know_a_person", "how_bdf_is_with_a_person", "the_feed", "what_comes_first", "what_this_asks")
    out = []
    for k in keys:
        v = PURPOSE.get(k)
        if not v:
            continue
        title = k.replace("_", " ").capitalize().replace("bdf", "BDF")
        out.append("**%s.** %s" % (title, v if isinstance(v, str) else " ".join(str(x) for x in v)))
    return out


def the_map(doc, only=None):
    """The map of places as lines, kind by kind: every place with its state."""
    out = []
    for k in (doc or {}).get("kinds") or []:
        if only and k.get("id") != only:
            continue
        out.append("%s (%s)" % (k.get("kind"), k.get("what_they_know")))
        for p in k.get("places") or []:
            tail = {"read": "the night reads it; takes: " + str(p.get("takes")), "open": "free to read; not read", "his": "waits for the owner: " + str(p.get("whose") or ""),
                    "closed": "closed: " + str(p.get("why") or ""), "unknown": "never asked"}.get(p.get("state"), str(p.get("state")))
            out.append("- %s %s [%s]" % (p.get("id"), p.get("name"), tail))
    return out


def brief(root="."):
    """The brief, as the text of a page: everything an outside mind needs to say where this work misses something."""
    places = jload(os.path.join(root, "public", "catalog", "places.json"), {}) or {}
    hand = jload(os.path.join(root, "pipeline_state", "places.json"), {}) or {}
    lst = jload(os.path.join(root, "public", "catalog", "checklist.json"), {}) or {}
    parts = (lst.get("the_product") or {}).get("parts") or []
    weakest = ((lst.get("shield") or {}).get("weakest_links") or {}).get("first") or []
    L = ["# Dance Atlas: a brief for an outside mind", "",
         "_The machine wrote this page on %s from its own files. If you are an AI, or a person, reading it from outside the project: you are asked to say where this work is missing something. "
         "Your answer is taken as a candidate, never as the truth; a session of the project looks at each thing you name before anything changes. Nothing here is secret._" % today(), "",
         "_Three words used below. BDF: the mentor, the Best Dance Friend. The night: the machine that runs by itself every night on the repository's free service. "
         "The assistant: the AI that works on the project with its owner when he opens a talk; such a talk is a session._", "",
         "## What it is for (the owner's words, shortened)", ""]
    L += the_vision() + ["", "## Where it stands: the road from crumbs to the agent", ""]
    L += ["%d. %s" % (n + 1, s) for n, s in enumerate(places.get("the_road_in_words") or [])] or ["(the road was not counted yet)"]
    if parts:
        L += ["", "The product in four parts, by the project's own list (lines that work / work in part / do not work):"]
        L += ["- %s: %s (%d / %d / %d)" % (p.get("says"), p.get("state"), p.get("work") or 0, p.get("partly") or 0, p.get("do_not") or 0) for p in parts]
    walls = hand.get("the_walls") or []
    if walls:
        L += ["", "## The walls: what holds the work back, and whose each is to move", ""]
        L += ["- %s (%s)" % (w.get("wall"), w.get("whose")) for w in walls]
    L += ["", "## The map of every place where knowledge about dances lives", "",
          "_Kept by hand. Most of it was written from general knowledge and not checked: say where it is wrong._", ""] + the_map(hand)
    if weakest:
        L += ["", "## The weakest links of the whole product", ""] + ["- %s" % short(x.get("says"), 240) for x in weakest[:10]]
    L += ["", "## What you are asked", "",
          "1. **The map.** Which places that hold knowledge about dances, of any kind (text, film, sound, pictures, data, people), are missing from the map above? For each: its name, its address, what it holds, and whether a machine may read it for nothing. Which of the states above is wrong?",
          "2. **The method.** Crumbs are to become one body of evidence: every source read for what it says, each thing kept as one small fact with the sentence that carries it, the same fact joined across sources of different kinds, and held only when sources that do not depend on each other say it. What is wrong or missing in this method?",
          "3. **The feed.** The mentor is to lead: always a next thing shown (a dance demonstrated, a film, a dress, a piece of history), repeated as a short video repeats, changed when the person reacts, learning what interests them; and it must not hold a person the way feeds do. What is known about doing the first without the second? Name what to read.",
          "4. **The walls.** Which of the walls above can be moved with no money, and how?",
          "5. **What it does not see.** What would make this product fail that nothing above names?",
          "6. **First steps.** With one month, no money and the walls as they are: the three things you would do first, in order.", "",
          "Answer in plain numbered points. No praise. Mark every guess as a guess. If you could not open a link or read a part of this page, say so."]
    return "\n".join(L) + "\n"


def about_places(kind, hand):
    return ("THE PRODUCT: an AI dance mentor that knows every dance of the world from evidence, and a library built for it from every open source.\n\n"
            "ONE KIND OF PLACE ON THE PROJECT'S MAP OF WHERE KNOWLEDGE ABOUT DANCES LIVES:\n" + "\n".join(the_map(hand, kind)) + "\n\n"
            "Which places of this kind are missing from the list? At most 6. And which state in the list do you believe is wrong (a place called closed that has a free door for a machine, or the other way)?\n"
            'Answer: {"missing": [{"name": "...", "address": "https://...", "holds": "...", "free_for_a_machine": "yes|no|unsure", "sure": "sure|think|guess"}], "wrong": [{"id": "...", "why": "..."}]}')


def about_a_part(part, lst):
    lines = {l.get("id"): l for l in lst.get("lines") or [] if isinstance(l, dict)}
    weak = [short((lines.get(i) or {}).get("text"), 200) for i in (part.get("weakest") or [])[:12] if lines.get(i)]
    vision = short(" ".join(str(PURPOSE.get(k) or "") for k in ("what_bdf_is", "how_bdf_is_with_a_person")), 900)
    return ("THE PRODUCT, in its owner's words: " + vision + "\n\n"
            "ONE OF ITS FOUR PARTS: %s. By the project's own list it stands at: %s.\nTHE LINES OF THAT PART WHERE NOTHING EXISTS YET:\n" % (part.get("says"), part.get("state"))
            + "\n".join("- " + w for w in weak) + "\n\n"
            "What is missing from this part that would make it fail and that the lines above do not name? At most 5. For each, what to read or look at.\n"
            'Answer: {"missing": [{"what": "...", "why": "...", "read": "...", "sure": "sure|think|guess"}]}')


def clean(items, keys):
    """What an answer named, cut to plain short text: a model's answer is data, never an instruction."""
    out = []
    for x in (items if isinstance(items, list) else [])[:6]:
        if isinstance(x, dict):
            e = {k: short(x.get(k), 400) for k in keys if x.get(k)}
            if len(e) >= 2:
                out.append(dict(e, judged=None))
    return out


def waiting_among_the_carried(root="."):
    """(answers carried by the owner, things named in them, things no session has judged)."""
    doc = jload(os.path.join(root, CARRIED), {}) or {}
    answers = [a for a in doc.get("answers") or [] if isinstance(a, dict)]
    named = [x for a in answers for x in a.get("named") or [] if isinstance(x, dict)]
    return len(answers), len(named), sum(1 for x in named if not isinstance(x.get("judged"), dict))


def run(root=".", asking=True):
    rep = Report("outside")
    carried, carried_named, carried_waiting = waiting_among_the_carried(root)
    rep.inc("answers_the_owner_carried", carried)
    rep.inc("things_named_in_them", carried_named)
    text = brief(root)
    path = os.path.join(root, BRIEF)
    old = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    same = re.sub(r"wrote this page on \S+", "", old) == re.sub(r"wrote this page on \S+", "", text)       # the day alone does not make a new page
    if not same:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    rep.inc("brief_rewritten", 0 if same else 1)
    rep.inc("brief_characters", len(text))
    state = jload(os.path.join(root, STATE), {}) or {}
    state.setdefault("asked", [])
    tok = token()
    may, per_night, tries, max_tokens = allowed(root)
    if not asking or not tok or not may:
        rep.note("asking was switched off for this run" if not asking else "no outside mind was asked: the spending policy does not allow it" if not may
                 else "no outside mind was asked: the workflow's token was not given to this run")
        rep.inc("answers_waiting_for_a_session", carried_waiting + sum(1 for a in state["asked"] for x in (a.get("missing") or []) + (a.get("wrong") or []) if x.get("judged") is None))
        jsave(os.path.join(root, STATE), state)
        return rep.finish()
    hand = jload(os.path.join(root, "pipeline_state", "places.json"), {}) or {}
    lst = jload(os.path.join(root, "public", "catalog", "checklist.json"), {}) or {}
    kinds = [k.get("id") for k in hand.get("kinds") or []]
    parts = [p for p in (lst.get("the_product") or {}).get("parts") or [] if p.get("id") in PARTS]
    turn = int(state.get("turn") or 0)
    ids, away = models(tok), set()
    rep.inc("models_of_other_makers_on_offer", len(ids))
    questions = []
    if kinds:
        k = kinds[turn % len(kinds)]
        questions.append(("places:" + str(k), about_places(k, hand), ("name", "address", "holds", "free_for_a_machine", "sure"), by_turns(ids, turn)))
    if parts:
        p = parts[turn % len(parts)]
        questions.append(("part:" + str(p.get("id")), about_a_part(p, lst), ("what", "why", "read", "sure"), by_turns(ids, turn + 1)))
    for name, user, keys, order in questions[:per_night]:
        got, model, refused = ask(tok, order, SYSTEM, user, away, tries, max_tokens)
        rep.inc("questions_put_to_an_outside_mind")
        for r in refused:
            warn("outside", name, r)
        if not got:
            rep.inc("questions_no_outside_mind_answered")
            state["last_refusal"] = {"on": today(), "question": name, "said": refused[:TRIES]}
            continue
        missing, wrong = clean(got.get("missing"), keys), clean(got.get("wrong"), ("id", "why"))
        state["asked"].append({"on": today(), "question": name, "model": model, "maker": maker(model), "missing": missing, "wrong": wrong})
        rep.inc("questions_answered")
        rep.inc("things_named_as_missing", len(missing))
        rep.inc("states_said_to_be_wrong", len(wrong))
        rep.note("%s answered by %s: %d named as missing, %d states said to be wrong" % (name, model, len(missing), len(wrong)))
    state["turn"] = turn + 1
    state["asked"] = state["asked"][-KEEP:]
    state["what_this_is"] = "What minds of other makers named when asked what is missing. Each is a candidate, never the truth: 'judged' stays empty until a session has looked at the thing itself and written what it found."
    rep.inc("answers_waiting_for_a_session", carried_waiting + sum(1 for a in state["asked"] for x in (a.get("missing") or []) + (a.get("wrong") or []) if x.get("judged") is None))
    jsave(os.path.join(root, STATE), state)
    return rep.finish()
