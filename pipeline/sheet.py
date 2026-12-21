"""The atlas's questions: the one list every dance goes through (21 December 2026).

The owner, that day: the goal is "the most comprehensive knowledge in the world about every dance style of which
information exists on the internet"; "is the way to obtain it very specific questions, and then the answer to each";
"it may be that every dance style has to go through a checklist of 1,000 questions, or 200, or 5. That has to be
defined here at the operative level."

What a session read that day about how those who build a growing picture from chips do it is in
`INTELLIGENCE_PICTURE.md` ("Questions, or another way"). In short: by a fixed list of specific questions, of tens and
not thousands, each asked of every source by itself, with short answers that can be compared by rule; and beside the
list an open question, because a fixed list loses whatever it did not ask.

This module only holds the list to its own rules. The list is `pipeline_state/atlas_questions.json`, kept by hand.
Nothing in the night asks these questions yet (`LEDGER.md`, open item 54): a question is tried on sources before it
is asked every night.
"""
import os

FILE = os.path.join("pipeline_state", "atlas_questions.json")
FORMS = ("one", "many", "yes_no", "names", "words", "open")
WITH_ANSWERS = ("one", "many")                # the forms whose answer is chosen from words given
FEWEST, MOST = 30, 80                         # the coding sheets that went round the world had 36 to 51 measures
NOT_AN_ANSWER = ("cannot tell", "other", "unknown", "none of these")      # every question allows them: they are not listed


def problems(sheet):
    """What is wrong with the list itself. An empty list when it can be used."""
    from .dossier import KINDS, SUBJECTS
    kinds = {k for k, _ in KINDS}
    qs = (sheet or {}).get("questions") or []
    families = {f.get("id") for f in (sheet or {}).get("families") or []}
    out, ids = [], [str(x.get("id")) for x in qs]
    if not (FEWEST <= len(qs) <= MOST):
        out.append("the list has %d questions: it is kept between %d and %d" % (len(qs), FEWEST, MOST))
    if len(set(ids)) != len(ids):
        out.append("an id is used twice")
    for x in qs:
        i = str(x.get("id"))
        if x.get("family") not in families:
            out.append("%s: its family is not one of the list's" % i)
        if x.get("form") not in FORMS or len(str(x.get("asks") or "")) < 8 or not str(x.get("subject") or "").strip():
            out.append("%s: a form the list does not know, or no question, or no subject" % i)
        who = x.get("who_can_answer") or []
        if not who or any(k not in kinds for k in who):
            out.append("%s: nobody can answer it, or a kind of source the dossier does not know" % i)
        answers = x.get("answers") or []
        if x.get("form") in WITH_ANSWERS:
            low = [str(a).strip().lower() for a in answers]
            if len(answers) < 2 or len(set(low)) != len(low) or any(len(a.split()) > 6 or a in NOT_AN_ANSWER for a in low):
                out.append("%s: fewer than two answers, an answer twice, an answer of more than six words, or 'cannot tell' listed as an answer" % i)
            if any(a not in answers for a in x.get("answers_most_dances_share") or []):
                out.append("%s: an answer most dances share that is not one of its answers" % i)
        elif answers:
            out.append("%s: answers given for a form that has none" % i)
    asked = {x.get("subject") for x in qs}
    out += ["no question asks about a subject the dossier counts: %s" % k for k, _ in SUBJECTS if k not in asked]
    if sum(1 for x in qs if x.get("form") == "open") != 1:
        out.append("the list has to end with exactly one open question: a fixed list loses whatever it did not ask")
    return out


def by_kind(sheet):
    """{kind of source: [ids of the questions one source of that kind can answer]}: the sheet a coder is given."""
    out = {}
    for x in (sheet or {}).get("questions") or []:
        for k in x.get("who_can_answer") or []:
            out.setdefault(k, []).append(x["id"])
    return out
