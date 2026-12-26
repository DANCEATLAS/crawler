"""What a public file of this library never carries (22 December 2026).

A second reader of the library found, on 21 December 2026, things in the open files that were never the library's to
publish: sentences that learners had written under lessons, copied word for word next to 492 lessons; a telephone number
and an address for mail that a teacher had put in the title of a film; and figures made from comments, likes and views.
The video service's rules for developers, read again on 22 December (III.E.4.d, III.E.4.h, III.E.2): what is taken
through its interface may be kept thirty days and is then refreshed or deleted; nothing new may be derived from it, and a
score made of likes and views is the example the rules themselves give; what belongs to different owners is not combined.

So, from this day:
  * No comment is asked for. The three places that asked (the crawl, the mentor's research, the films' own facts) are
    closed in their own files; a test keeps the name of that question out of the code.
  * No sentence a learner wrote stands in a stored file: sweep() takes out what the crawl of earlier days stored.
  * A title is kept without a telephone number or an address for mail: no_contact().
  * The description of a film or a picture from an open archive is kept without an address for mail: no_mail(), from
    26 December 2026, when a reading of the open files found the addresses of five channels in such descriptions.
  * A lesson on a dance's card is its film, title, teacher, level and state, and nothing counted from comments:
    card_lesson(). A film in a dance's stack carries no score.
  * The open door looks at what it published, each night, with found(): a slip in any stage before it is seen that night.

Not done by this file, and said plainly: the counts made from comments (praise, complaints and the ratio of the two) still
stand in the working files of the lesson search and feed the order of teachers in the mentor's research; the themes a
model wrote from comments ("what learners say is hard") still stand in that research. Nothing new is added to either.
Taking them out removes a body of knowledge that cannot lawfully be gathered again, so it waits for the owner's yes.
"""
import glob
import json
import os
import re

MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*\w")
# A telephone number: a plus and eight to fifteen digits, with spaces, dots, brackets or dashes between them, or nine or
# more digits in one run. A date ("2024-05-17", "17.5.2024"), a year, a count ("1-2-3, 5-6-7") and four years in a row are
# none of these and stay.
PHONE = re.compile(r"(?<![\w.])(?:\+\d(?:[\s().-]{0,2}\d){7,14}|\d{9,})(?!\d)")
LEAD = re.compile(r"(?:\b(?:ph|tel|phone|mob|mobile|call|whatsapp|contact)\b\s*[:.\-]?\s*|[☎📞📱]\ufe0f?\s*)$", re.I)
LEARNER = ("evidence", "pos", "neg", "ratio")      # what the crawl stored about a lesson from the comments under it
SCORES = ("viral_score", "crowd_score")            # a score made of likes, views or comments


def no_contact(text):
    """The title as it may be kept: an address for mail or a telephone number in it is taken out, with the word or the
    sign that led to it ("ph-", a telephone sign). Anything that is not text is given back as it came."""
    if not isinstance(text, str) or not text:
        return text
    out, last = [], 0
    for m in sorted(list(MAIL.finditer(text)) + list(PHONE.finditer(text)), key=lambda m: m.start()):
        if m.start() < last:
            continue
        out.append(LEAD.sub("", text[last:m.start()]))
        last = m.end()
    if not out:
        return text
    out.append(text[last:])
    return re.sub(r"\s{2,}", " ", "".join(out)).strip(" -|/,;:")


MAIL_LEAD = re.compile(r"(?:\b(?:e-?mail|mail|correo|contato comercial do canal|contact(?: us)?|catch us)\b\s*[:.\-–]?\s*)+$", re.I)


def no_mail(text):
    """A description as it may be kept (26 December 2026): an address for mail in it is taken out, with the word that led
    to it. The numbers stay: the description of a film or a picture in an open archive carries years and shelf numbers
    that are no telephone. Anything that is not text is given back as it came."""
    if not isinstance(text, str) or not text or not MAIL.search(text):
        return text
    out, last = [], 0
    for m in MAIL.finditer(text):
        out.append(MAIL_LEAD.sub("", text[last:m.start()]))
        last = m.end()
    out.append(text[last:])
    return re.sub(r"\|\s*\|", "|", re.sub(r"\s{2,}", " ", "".join(out))).strip(" -|/,;:")


def sweep_described(rec):
    """One research record: the description of each film and each picture it lists is kept without an address for mail.
    The name a picture's author is credited by stays as the archive gives it, whatever its form: the licence asks for it.
    Returns how many descriptions changed."""
    n = 0
    for key in ("footage", "images"):
        for row in (rec.get(key) or []) if isinstance(rec, dict) else []:
            if isinstance(row, dict) and isinstance(row.get("description"), str) and MAIL.search(row["description"]):
                row["description"] = no_mail(row["description"])
                n += 1
    return n


def has_contact(text):
    return isinstance(text, str) and bool(MAIL.search(text) or PHONE.search(text))


def card_lesson(row):
    """A lesson as a dance's card may show it."""
    if not isinstance(row, dict):
        return row
    out = {k: v for k, v in row.items() if k not in LEARNER}
    for k in ("title", "channel"):
        if k in out:
            out[k] = no_contact(out[k])
    return out


def film(row):
    """A film of a dance's stack as the catalogue may show it: no score, no contact in its title."""
    if not isinstance(row, dict):
        return row
    out = {k: v for k, v in row.items() if k not in SCORES}
    for k in ("title", "channel"):
        if k in out:
            out[k] = no_contact(out[k])
    return out


def _titles(row):
    """Take the contact out of a row's title and channel, in place. True when the row changed."""
    changed = False
    for k in ("title", "channel"):
        if isinstance(row, dict) and has_contact(row.get(k)):
            row[k] = no_contact(row[k])
            changed = True
    return changed


def sweep_lessons(tutorials):
    """The stored results of the lesson search, in place: no sentence a learner wrote, no contact in a title. The counts
    stay (see the head of this file). Returns how many rows changed."""
    n = 0
    for v in (tutorials or {}).values():
        for row in (v.get("lessons") if isinstance(v, dict) else None) or []:
            if not isinstance(row, dict):
                continue
            changed = _titles(row)
            if "evidence" in row:
                del row["evidence"]
                changed = True
            n += changed
    return n


def sweep_stacks(heroes):
    """The stored results of the search for a dance's films, in place: no contact in a title. Returns the rows changed."""
    n = 0
    for v in (heroes or {}).values():
        if not isinstance(v, dict):
            continue
        n += _titles(v)
        for row in v.get("video_stack") or []:
            n += _titles(row)
    return n


def sweep(root="."):
    """Before the catalogue is built: the files it is built from are cleaned of what the crawl of earlier days stored.
    Each file is written only when something in it changed. Returns the counts, by file."""
    P = lambda *a: os.path.join(root, *a)
    out = {}

    def load(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def save(path, obj, indent):                    # the form the crawl and the stages write these files in
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=indent)
        os.replace(tmp, path)

    for name, clean in (("tutorial_results.json", sweep_lessons), ("hero_results.json", sweep_stacks), ("viral_results.json", sweep_stacks)):
        data = load(P(name))
        if isinstance(data, dict):
            n = clean(data)
            if n:
                save(P(name), data, 1)
            out[name] = n
    n = 0
    for folder in ("videos", "performances", "methods"):
        for path in sorted(glob.glob(P("pedagogy", folder, "*.json"))):
            rec = load(path)
            if isinstance(rec, dict) and _titles(rec):
                save(path, rec, 1)
                n += 1
    out["pedagogy"] = n
    n = 0
    for path in sorted(glob.glob(P("research_results", "*.json"))):     # an address a channel put in a film's description
        try:
            with open(path, encoding="utf-8") as f:
                raw = f.read()
        except OSError:
            continue
        if "@" not in raw:
            continue
        rec = load(path)
        if isinstance(rec, dict) and sweep_described(rec):
            save(path, rec, 1)
            n += 1
    out["research_results"] = n
    return out


def found(doc):
    """What the open door must not hold, counted in one dance's file as it was written: {"contact": films whose title or
    channel carries a telephone number or an address, "learners": films that carry something counted or copied from
    comments, "scores": films that carry a score}."""
    seen = {"contact": 0, "learners": 0, "scores": 0, "described": 0}

    def walk(o):
        if isinstance(o, dict):
            # a film's row only: the name of a picture's file in an open archive carries long numbers that are no telephone
            if o.get("youtube_id") and (has_contact(o.get("title")) or has_contact(o.get("channel"))):
                seen["contact"] += 1
            if o.get("youtube_id") and any(k in o for k in LEARNER if k != "evidence" or not _segments(o.get("evidence"))):
                seen["learners"] += 1
            if o.get("youtube_id") and any(k in o for k in SCORES):
                seen["scores"] += 1
            # a film or a picture of an open archive: its description, never the name its author is credited by
            if isinstance(o.get("description"), str) and ("license" in o or "source" in o) and MAIL.search(o["description"]):
                seen["described"] += 1
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(doc)
    return seen


def _segments(value):
    """A lesson at the door has "evidence" of another kind: the moments of the film the reader points to (dicts with
    seconds), written by the library's own reader of the film. That is not a learner's sentence."""
    return isinstance(value, list) and all(isinstance(x, dict) for x in value)
