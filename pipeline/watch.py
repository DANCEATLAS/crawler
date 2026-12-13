"""The watch (13 December 2026): one question a night about the world outside, asked of a free model that searches the web.

The owner, 13 December: the list has to foresee where the technology and the market are going, and to go on doing so when
nobody opens an AI for half a year. Until that day the watch was a table sessions filled by hand and a file of six entries
nobody had checked again since 11 November (the register, J1).

What a machine can do here for nothing depends on the provider. Its price page, read on 13 December 2026, says the search
tool is free for one older model of the lite family (500 requests a day) and "not available" on the free tier for the newer
ones. So this stage finds out by asking: it tries the lite models it may use, remembers which one answered WITH SOURCES and
which refused and what it said, and from then on asks the one that works. A refusal costs nothing: no billing is attached
to the key. An answer that names no source is not kept: it may be the model's memory.

Each night: the next subject in a fixed round (glasses, assistants, makers of motion, makers of music, children and the
law, rights in a dance, funders, the market, why people stay), and any forecast of the checklist whose day has come.

What is kept is ONE MODEL'S READING OF WHAT IT FOUND, with the addresses it found it at: one witness, read by no session.
It is shown as that (public/catalog/watch.json; the checklist's lines of foresight) and it changes no line's state.
The stage fails no night: when no free model searches, it says which were tried and what each said.
"""
import json
import os
import re
import urllib.parse
from collections import OrderedDict

from .near import save_if_changed

CONTRACT = "da_watch_v1"
SUBJECTS = OrderedDict((
    ("glasses", "Augmented-reality glasses and headsets sold to the public: which devices show a figure standing in the room, at what price and with what field of view, how many are sold, and from what age a child may use them."),
    ("assistants", "Voice assistants on glasses, phones and headsets: which makers let another company's agent speak, see through the camera and remember a person."),
    ("makers_of_motion", "AI models that make a human figure dance from words or from music: which dances they can dance, what they were trained on, and what they still get wrong."),
    ("makers_of_music", "AI makers of music and the rights in what they make: licences with the record labels, whether a made piece may be used outside the maker's own platform, and open models anyone may run."),
    ("children_and_the_law", "Laws on AI companions and chatbots for children and teenagers: what is in force, what was passed and where, and what duties they set."),
    ("rights_in_a_dance", "Rights in choreography and in dances that spread online: court decisions and registrations about who owns a dance."),
    ("funders", "Grants for projects that teach dance or keep dance heritage with technology: which funders give them and what proof they ask for."),
    ("the_market", "Products that teach dance with AI, on phones, headsets, glasses or screens: who launched what, at what price, and what is known about how many people stay."),
    ("why_people_stay", "What is measured about why people keep using, or stop using, apps that teach movement (dance, fitness): how many are still there after months, and why."),
))
SYSTEM = ("You answer only from what a web search finds today, not from memory. Name nothing you did not find. Use your own words and do not copy sentences. "
          "Plain sentences, no advice, no headings, no lists.")
ASK = "Today is %s. %s Say what is known as of today and what changed in the last six months, with dates. At most 150 words. Where you are not sure, say so."
SCORE = ("Today is %s. On %s this forecast was written: \"%s\" It was to happen by %s. Did it happen by that day? Begin with one word: yes, no or unclear. "
         "Then at most 80 words on what you found, with dates.")
TRIES_A_NIGHT, ASK_A_REFUSER_AGAIN_AFTER, KEPT = 3, 30, 300
FRESH_FOR = 45                                          # days a subject's reading counts as current: the round of nine takes nine nights


def days_between(a, b):
    from datetime import date
    try:
        return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days
    except Exception:
        return None


def read_answer(j):
    """(the text, the sources, the searches) out of what the provider returned, in either of the two shapes its documentation has shown."""
    text, sources, queries = [], [], []
    cand = ((j or {}).get("candidates") or [{}])[0] if isinstance(j, dict) else {}
    for p in ((cand.get("content") or {}).get("parts") or []):
        if p.get("text") and not p.get("thought"):
            text.append(p["text"])
    meta = cand.get("groundingMetadata") or {}
    queries += [q for q in meta.get("webSearchQueries") or [] if isinstance(q, str)]
    for c in meta.get("groundingChunks") or []:
        web = (c or {}).get("web") or {}
        if web.get("uri"):
            sources.append({"title": str(web.get("title") or "")[:120], "url": web["uri"]})
    for step in (j.get("steps") or []) if isinstance(j, dict) else []:                 # the newer shape: steps of a search and of the model's words
        if step.get("type") == "google_search_call":
            queries += [q for q in ((step.get("arguments") or {}).get("queries") or []) if isinstance(q, str)]
        for block in step.get("content") or []:
            if isinstance(block, dict) and block.get("text"):
                text.append(block["text"])
                for a in block.get("annotations") or []:
                    if a.get("type") == "url_citation" and a.get("url"):
                        sources.append({"title": str(a.get("title") or "")[:120], "url": a["url"]})
    seen, unique = set(), []
    for s in sources:
        if s["url"] not in seen:
            seen.add(s["url"])
            unique.append(s)
    return " ".join(" ".join(text).split()), unique[:10], queries[:8]


def what_it_said(e):
    """What a refusal said, from the provider's own answer only. Never the exception's own text: that can hold the address asked, and the address holds the key."""
    said = " ".join(str(getattr(e, "body", "") or "").split())
    said = re.sub(r"key=[^&\s\"']+", "key=...", said)[:240]
    return ("%s %s" % (getattr(e, "code", "") or "", said)).strip() or type(e).__name__


def search(llm, model, question):
    """One question to one model with the search tool. (text, sources, queries); raises what the provider raised."""
    gen = {"temperature": 0.2, "maxOutputTokens": 1500}
    body = {"system_instruction": {"parts": [{"text": SYSTEM}]}, "contents": [{"role": "user", "parts": [{"text": question}]}], "tools": [{"google_search": {}}], "generationConfig": gen}
    u = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s" % (model, urllib.parse.quote(llm.gemini_key))
    _, txt, _ = llm._model_http("gemini", model, "maxOutputTokens", gen, u, method="POST", json_body=body, timeout=120)
    return read_answer(json.loads(txt))


def candidates(llm, state, day):
    """The models to ask tonight, in order: one that searched before; then the lite models never tried or refused long ago, the oldest family first
    (the price page gives the free search to the older one)."""
    known = state.get("models") or {}
    try:
        names = [m for m in llm.gemini_models() if "lite" in m]
    except Exception:
        names = []
    works = [m for m in names if (known.get(m) or {}).get("searches")]
    rest = [m for m in names if m not in works and (m not in known or (days_between(known[m].get("on") or day, day) or 0) >= ASK_A_REFUSER_AGAIN_AFTER)]
    rest.sort(key=lambda m: (0 if "2.5" in m else 1, m))
    return works + rest


def ask(llm, state, question, day, rep):
    """The question, to the first model that answers with sources. (model, text, sources, queries) or None."""
    tried = 0
    for model in candidates(llm, state, day):
        if tried >= TRIES_A_NIGHT:
            break
        tried += 1
        rep.inc("questions")
        try:
            text, sources, queries = search(llm, model, question)
        except Exception as e:
            state.setdefault("models", {})[model] = {"searches": False, "said": what_it_said(e), "on": day}
            rep.inc("refused_or_failed")
            continue
        if text and sources:
            state.setdefault("models", {})[model] = {"searches": True, "on": day}
            return model, text[:1200], sources, queries
        state.setdefault("models", {})[model] = {"searches": False, "said": "it answered and named no source" if text else "it answered nothing", "on": day}
        rep.inc("answered_with_no_source")
    return None


def due_forecasts(root, state, day):
    doc = None
    try:
        with open(os.path.join(root, "pipeline_state", "checklist.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return []
    out = []
    for item in (doc or {}).get("items") or []:
        f = item.get("forecast") or {}
        if f.get("by") and f["by"] <= day and f.get("came_true") is None and item.get("id") not in (state.get("forecasts") or {}):
            out.append((item["id"], item.get("text") or "", f))
    return out


def public(state, day):
    subjects = OrderedDict()
    for key, asks in SUBJECTS.items():
        last = next((a for a in reversed(state.get("answers") or []) if a.get("subject") == key), None)
        subjects[key] = OrderedDict((("asks", asks), ("last_answered", last.get("on") if last else None), ("current", bool(last and (days_between(last["on"], day) or 0) <= FRESH_FOR)),
                                     ("by", last.get("model") if last else None), ("reading", last.get("says") if last else None), ("found_at", last.get("sources") if last else [])))
    return OrderedDict((("contract", CONTRACT),
                        ("what_this_is", "The watch: one question a night about the world outside the library, asked of a free model that searches the web. Each reading is ONE MODEL'S READING of what it found, "
                                         "with the addresses it found it at: one witness, read by no session. It is a lead, never a fact, and it changes the state of no line."),
                        ("subjects", subjects),
                        ("forecasts_it_scored", state.get("forecasts") or {}),
                        ("models", state.get("models") or {}),
                        ("answered", sum(1 for s in subjects.values() if s["last_answered"])), ("current", sum(1 for s in subjects.values() if s["current"]))))


def run(root=".", llm=None):
    from .common import Report, jload, jsave, today
    rep, day = Report("watch"), today()
    path = os.path.join(root, "pipeline_state", "watch.json")
    state = jload(path, {}) or {}
    before = json.dumps(state, sort_keys=True)
    if llm is None:
        from .common import LLM
        llm = LLM()
    if not getattr(llm, "enabled", False) or not getattr(llm, "gemini_key", ""):
        rep.note("no model can be asked: the watch asked nothing tonight")
    else:
        turn = int(state.get("turn") or 0)
        key = list(SUBJECTS)[turn % len(SUBJECTS)]
        got = ask(llm, state, ASK % (day, SUBJECTS[key]), day, rep)
        if got:
            model, text, sources, queries = got
            state["answers"] = (list(state.get("answers") or []) + [{"on": day, "subject": key, "model": model, "says": text, "sources": sources, "searched": queries}])[-KEPT:]
            state["turn"] = turn + 1
            rep.inc("answered")
            for id_, text_, f in due_forecasts(root, state, day)[:1]:
                scored = ask(llm, state, SCORE % (day, f.get("made") or "an earlier day", text_, f["by"]), day, rep)
                if scored:
                    model, says, sources, _ = scored
                    first = (says.split() or [""])[0].strip(".,:;").lower()
                    state.setdefault("forecasts", {})[id_] = {"on": day, "model": model, "reads": first if first in ("yes", "no") else "unclear", "says": says, "sources": sources}
                    rep.inc("forecasts_scored")
        else:
            said = "; ".join("%s: %s" % (m, (v.get("said") or "")[:90]) for m, v in (state.get("models") or {}).items() if not v.get("searches"))
            rep.note("no free model answered with a search tonight" + (" (" + said + ")" if said else ""))
    if json.dumps(state, sort_keys=True) != before:
        jsave(path, state)
    out = public(state, day)
    save_if_changed(os.path.join(root, "public", "catalog", "watch.json"), out, day)
    rep.inc("subjects", len(SUBJECTS))
    rep.inc("subjects_answered_so_far", out["answered"])
    rep.inc("subjects_current", out["current"])
    rep.inc("models_that_search", sum(1 for v in (state.get("models") or {}).values() if v.get("searches")))
    return rep.finish()
