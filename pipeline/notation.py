"""Reading a tune written as notes in ABC: what the notes say about themselves (29 December 2026).

A tune written in ABC is a line of letters, with every bar line written. From it the length of every note is known,
so the length of every bar is known, and a reading can be checked without hearing anything: in a tune read rightly,
every bar holds as much as the metre says, except a short bar at the edge of a part (the upbeat, and the bar that
completes it). A tune in which one bar in the middle holds more or less was either written wrong or read wrong, and
this reader cannot tell which, so it is not counted as read.

Nothing here plays, and nothing here copies the notes: what comes out is numbers about the tune.
"""
import re
from fractions import Fraction as F

FIELD = re.compile(r"^([A-Za-z]):\s*(.*?)\s*$")
BAR = re.compile(r":*\|[\|\]]*:*|\[\|:*|::+")
NOTE = re.compile(r"(?:\^\^|\^|__|_|=)?[A-Ga-g][,']*(\d*)(/*)(\d*)")
REST = re.compile(r"[zx](\d*)(/*)(\d*)")
TUPLET = re.compile(r"\((\d)(?::(\d?))?(?::(\d?))?")
INLINE = re.compile(r"\[([A-Za-z]):([^\]]*)\]")
ENDING = re.compile(r"\[?(\d)(?:[,-]\d)*")
COMPOUND = (6, 9, 12)


def tunes_in(text):
    """The tunes of one file: [{'fields': {letter: first value}, 'lines': [(letter, value)], 'body': [lines]}]. A tune begins at its X: line."""
    out, cur = [], None
    for line in str(text or "").replace("\r", "").split("\n"):
        if re.match(r"^X:\s*\d+", line):
            cur = {"fields": {"X": re.match(r"^X:\s*(\d+)", line).group(1)}, "lines": [], "body": [], "in_body": False}
            out.append(cur)
            continue
        if cur is None:
            continue
        if not cur["in_body"]:
            m = FIELD.match(line)
            if m:
                cur["fields"].setdefault(m.group(1), m.group(2))
                cur["lines"].append((m.group(1), m.group(2)))
                if m.group(1) == "K":
                    cur["in_body"] = True
        elif not line.strip():
            cur = None
        else:
            cur["body"].append(line)
    for t in out:
        t.pop("in_body", None)
    return out


def metre(text):
    """(the length of a bar as a part of a whole note, the metre as written, beats felt in a bar) or None."""
    t = str(text or "").strip()
    if t in ("C", "c"):
        return F(1), "C", 4
    if t in ("C|", "c|"):
        return F(1), "C|", 2
    m = re.match(r"^(\d+)\s*/\s*(\d+)$", t)
    if not m or int(m.group(2)) not in (1, 2, 4, 8, 16) or not 1 <= int(m.group(1)) <= 16:
        return None
    n, d = int(m.group(1)), int(m.group(2))
    return F(n, d), "%d/%d" % (n, d), n // 3 if d == 8 and n in COMPOUND else n


def unit(text, bar):
    """The length one letter stands for. Where the tune does not say, the rule of the notation: a sixteenth under three quarters of a whole note to a bar, an eighth otherwise."""
    m = re.match(r"^1\s*/\s*(\d+)$", str(text or "").strip())
    if m and int(m.group(1)) in (1, 2, 4, 8, 16, 32):
        return F(1, int(m.group(1)))
    return F(1, 16) if bar is not None and bar < F(3, 4) else F(1, 8)


def _length(digits, slashes, under, one):
    n = F(int(digits)) if digits else F(1)
    if slashes:
        n = n / (int(under) if under else 2 ** len(slashes))
    return one * n


def read(tune):
    """What the notes of one tune say: {'metre', 'beats_in_a_bar', 'bars', 'parts', 'upbeat', 'notes', 'adds_up', ...}
    or {'not_read': why}. `tune` is one of tunes_in()."""
    f = tune.get("fields") or {}
    mt = metre(f.get("M"))
    if not mt:
        return {"not_read": "no metre this reader knows: %s" % str(f.get("M"))[:20]}
    bar, written, beats = mt
    one = unit(f.get("L"), bar)
    lines = []
    for line in tune.get("body") or []:
        m = FIELD.match(line)
        if m:                                                          # a field in the middle of the tune
            lines.append("[%s:%s]" % (m.group(1), m.group(2)))
            continue
        lines.append(re.sub(r"%.*$", "", line))
    s = " ".join(lines)
    s = re.sub(r'"[^"]*"', "", s)                                      # chord names and written words
    s = re.sub(r"\+((?:(?:\^\^|\^|__|_|=)?[A-Ga-g][,']*\d*/*\d*)+)\+", r"[\1]", s)   # the older way of writing a chord
    s = re.sub(r"![A-Za-z0-9.()<>]+!|\+[A-Za-z0-9.()<>]+\+", "", s)     # named ornaments
    s = re.sub(r"\{[^}]*\}", "", s)                                    # grace notes take no time
    bars, cur, notes = [], [], 0                                       # cur: the lengths in the bar now open
    opened, ending, i, changed = "start", 0, 0, False
    tuplet, factor, wait = 0, F(1), None                               # wait: what a broken rhythm owes the next note

    def close(by):
        nonlocal cur, opened
        if cur:
            bars.append({"length": sum(cur, F(0)), "of": bar, "opened": opened, "closed": by, "other_ending": ending >= 2})
        cur, opened = [], by

    def put(length):
        nonlocal tuplet, wait
        if tuplet:
            length, tuplet = length * factor, tuplet - 1
        if wait is not None:
            length, wait = length * wait, None
        cur.append(length)

    while i < len(s):
        c = s[i]
        m = INLINE.match(s, i)
        if m:
            if m.group(1) == "M" and metre(m.group(2)):
                close("metre")
                bar, written2, beats2 = metre(m.group(2))
                changed = changed or written2 != written
            elif m.group(1) == "L":
                one = unit(m.group(2), bar)
            i = m.end()
            continue
        m = BAR.match(s, i)
        if m:
            tok = m.group(0)
            kind = "repeat" if ":" in tok else "double" if len(tok) > 1 else "bar"
            close(kind)
            if kind != "bar":
                ending = 0
            i = m.end()
            e = ENDING.match(s, i) if i < len(s) and (s[i].isdigit() or s[i] == "[") else None
            if e and not INLINE.match(s, i):
                ending, opened, i = int(e.group(1)), "ending", e.end()
            continue
        if c == "[":
            e = re.match(r"\[(\d)(?:[,-]\d)*", s[i:])
            if e:                                                      # an ending written after a space
                close("ending")
                ending, opened, i = int(e.group(1)), "ending", i + e.end()
                continue
            j = s.find("]", i)
            if j < 0:
                return {"not_read": "a chord that does not close"}
            inner = NOTE.match(s, i + 1)
            tail = re.match(r"(\d*)(/*)(\d*)", s[j + 1:])
            if not inner:
                return {"not_read": "a bracket this reader does not know"}
            first = _length(inner.group(1), inner.group(2), inner.group(3), one)
            put(first * _length(tail.group(1), tail.group(2), tail.group(3), F(1)))
            notes += 1
            i = j + 1 + tail.end()
            continue
        m = TUPLET.match(s, i)
        if m:
            p = int(m.group(1))
            q = int(m.group(2)) if m.group(2) else {2: 3, 3: 2, 4: 3, 6: 2, 8: 3}.get(p, 3 if written in ("6/8", "9/8", "12/8") else 2)
            r = int(m.group(3)) if m.group(3) else p
            if p < 2:
                return {"not_read": "a group of notes this reader does not know"}
            tuplet, factor, i = r, F(q, p), m.end()
            continue
        m = NOTE.match(s, i)
        if m:
            put(_length(m.group(1), m.group(2), m.group(3), one))
            notes += 1
            i = m.end()
            continue
        m = REST.match(s, i)
        if m:
            put(_length(m.group(1), m.group(2), m.group(3), one))
            i = m.end()
            continue
        if c == "Z":
            m = re.match(r"Z(\d*)", s[i:])
            for _ in range(int(m.group(1) or 1)):
                close("bar")
                cur.append(bar)
                close("bar")
            i += m.end()
            continue
        if c in "><":
            k = len(re.match(r"[><]+", s[i:]).group(0))
            if cur and len(set(s[i:i + k])) == 1:
                small = F(1, 2 ** k)
                first, second = (2 - small, small) if c == ">" else (small, 2 - small)
                cur[-1], wait = cur[-1] * first, second
            i += k
            continue
        i += 1                                                         # an ornament, a slur, a tie, a space
    close("end")
    if not bars or not notes:
        return {"not_read": "no notes"}
    edge = ("start", "repeat", "double", "ending", "metre")
    wrong = 0
    for n, b in enumerate(bars):
        if b["length"] == b["of"]:
            continue
        after = bars[n + 1]["opened"] if n + 1 < len(bars) else "end"
        short_at_an_edge = b["length"] < b["of"] and (b["opened"] in edge or b["closed"] in edge + ("end",) or after == "ending")
        wrong += 0 if short_at_an_edge else 1
    parts, run, repeated = [], F(0), []
    for b in bars:
        if not b["other_ending"]:
            run += b["length"] / b["of"]
        if b["closed"] in ("repeat", "double", "end") and run:
            parts.append(run)
            repeated.append(b["closed"] == "repeat")
            run = F(0)
    if run:
        parts.append(run)
        repeated.append(False)
    # A part is counted in bars to the nearest bar: an upbeat written before a part, or a last bar left short for the next
    # part's upbeat, is not a bar. A part that ends half way between two bars is not counted at all.
    near = [int(p + F(1, 2)) for p in parts]
    clear = wrong == 0 and all(abs(p - n) < F(1, 2) for p, n in zip(parts, near))
    kept = [(n, r) for n, r in zip(near, repeated) if n] if clear else []
    first = bars[0]
    return {"metre": written, "beats_in_a_bar": beats, "the_metre_changes": changed, "notes": notes,
            "bars_written": len(bars), "bars_that_do_not_add_up": wrong, "adds_up": wrong == 0,
            "parts": [n for n, _ in kept] or None, "parts_marked_to_repeat": [r for _, r in kept] or None,
            "bars_once_through": sum(n for n, _ in kept) or None, "bars_with_the_repeats": sum(n * (2 if r else 1) for n, r in kept) or None,
            "upbeat_in_beats": round(float(first["length"] / first["of"] * beats), 2) if first["length"] < first["of"] else 0}
