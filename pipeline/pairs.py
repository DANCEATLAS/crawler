"""The reader of pairs: what two kinds of source say of one subject of a dance, set side by side (20 December 2026).

The owner, 17 December: "it has to be certain that the information held is the right information, and that comes
through cross-references"; "find every bit, cross ref, build from crumbs a big picture". 19 December: "I want to feel
that there is absolute control of the concept of turning crumbs into one piece", "consolidated into one body of
evidence, from which one can go quickly to the next stage: the agent".

Where it stood. The dossier (`pipeline/dossier.py`) counted, on the night of 19 December, 3,332 subjects of a dance of
which two kinds of source speak (the written formation and a film's; the written steps and a teacher's), and 3,284 of
them compared by nothing. A comparison by fixed words had been measured on 17 December and is too loose to be one (the
written formation and the film's named the same kind of formation for 82 of 100 dances, and for 55 of 100 when each
profile was set beside ANOTHER dance's film). "The join has to be made by a reader, slot by slot, with another dance's
film among the pairs as its control."

A mind from outside (another AI the owner carried the brief to, 19 December; `pipeline_state/outside_carried.json`)
said where to begin: with what already lies side by side, before any new source; and before that, "an examination of a
hundred comparisons judged by hand, from twenty dances", among them "pairs that look alike but are not and pairs where
'cannot be known' is the right answer", the reader "counted on false yes, missed yes, and right doubt"
(`LEDGER.md`, open item 52; the list, X1.9.1 and X1.9). This stage is both.

How a pair is read.
  - The two texts are given WITHOUT the dance's name (its names are taken out of both), with the subject. A reader that
    knows a famous dance must not answer from what it knows (`VULNERABILITIES.md`, J33).
  - Two models read every pair, each without the other's answer. One verdict of four: `same` (B states, in its own
    words, a thing A states), `otherwise` (on a specific point both speak of, they cannot both be right), `apart` (each
    is specific, of different things: another setting, moment or detail), `cannot` (one is too short or too uncertain to
    compare). Since 21 December a `same` carries a weight: `specific` when the thing both state would not be true of
    most dances (a named step, a named prop, seated rows), `general` when it would fit many (upright, soft knees, steps
    to the side). A pair both readers call `same` and not both call specific is written `general`: it says the two
    sources agree and does not say the statement tells this dance from another.
  - A rule, not a model: for `same` and `otherwise` the reader copies the words of each text that carry its verdict,
    and they have to stand in the texts. A verdict whose words do not stand is not a reading.
  - A verdict stands for a pair only when both models gave it. Where they differ the pair is written `differed` and
    holds nothing.
  - In every batch sits one pair whose answer is known (from the examination): when the two models together say `same`
    of a known pair that is not (or `otherwise` of one that is not), the whole batch is thrown away. A batch answered by
    a model that did not take the examination is not kept; after three such batches the examination is taken again. And one control: this dance's text beside ANOTHER
    dance's on the same subject. A control is not a trap (two dances can share a circle): what it gives is how often
    the reader says `same` of two texts that were never about one dance, subject by subject. A `same` is worth what
    it is above that.

The gate. The reader runs on the library only after the examination (`pipeline_state/pairs_examination.json`, kept by
hand: a hundred pairs with the answer a session gave by eye) was passed by this question and these models:
  false yes   of the pairs whose answer is not `same`, at most FALSE_YES are read `same`;
  false no    of the pairs whose answer is not `otherwise`, at most FALSE_NO are read `otherwise`;
  missed yes  of the pairs whose answer is `same`, at least FOUND are read `same`.
A false yes is the dear mistake: it writes "held by a second kind of source" under a statement that is not. A missed
yes costs a night. A fourth count does not close the gate and decides what a `same` is worth: of the pairs a session
judged to agree in general words only, at most WEIGHT_FALSE may be read `same` with the weight specific. A reader past
that mark still reads, and every `same` it gives is written `general`. The examination is taken again when the question changes, when a model that answered it is gone,
and every EXAM_DAYS days. It is taken in sittings: every reading a model gives is kept, and the next sitting asks only for
what is missing, because the two models are seldom both free at one hour (the free questions of a day run out; a model
answers "overloaded"). The stage sits twice in a night; the sittings of one day of the free questions share one budget of
batches of the library, and the examination is not counted against it.

What this is not.
  - Proof of the dance. `same` says two kinds of source say one thing; no person who dances has confirmed anything
    (the list, X3). The answers of the examination were given by one session reading both texts: one mind of one
    maker, and it measures the reader, not the dances.
  - Two witnesses of two makers. Both models are small, free and of one maker (X6, X15.10). What is known of the
    mistakes they share is what the examination and the known pair of every batch show.
  - A reading of the film. B is what a machine wrote down of one film of the dance; `otherwise` may mean that the film
    shows another community's way, a stage version, or another dance (X1.10). It is a flag for a session, not a
    correction of the profile.
"""
import hashlib
import os
import re
import unicodedata

from .research import _said, _said_not, _vnorm

VERSION = 3                       # of the question: a new question is a new reader, and takes the examination again
# 1 (20 December 2026, morning): the four verdicts and three rules. Read alone by one small model in its first run, it found 30 of 44 'same' and all
#   11 conflicts, with 4 false yes in 52 and 2 false no in 87. Read by eye, its misses were of one kind: a clear 'same' called 'apart' (an accordion
#   in both lists; a white handkerchief in both hands), and 'rows' beside 'one row' called a conflict.
# 2 (the same day): one specific thing stated by both is enough; alternatives; two languages; ten invented examples. None of the examples is a
#   pair of the examination, and none uses its texts. Examined in full on 21 December by two models: together no false yes in 52, no false no in
#   87, 31 of 44 'same' found, 9 of 11 conflicts found. Passed. Its first 42 pairs of the library were read by eye the same hour. Of 20 'same', 17
#   were right and 3 weak; its one 'otherwise' was wrong (the profile says the dance includes lifts, the one film shows a group that does not
#   touch); of ten controls 3 came out 'same', in words that fit both dances (upright, soft knees; steps to the side). And of the 22 pairs of the
#   examination that a session judged to agree in general words only, it had called 12 'same' although the question said such a pair is 'cannot'.
# 3 (21 December): a 'same' is given a weight, specific or general, and what agrees in general words only is 'same' with the weight general,
#   no longer 'cannot'; a list that leaves nothing out states nothing; 'the dance includes X' beside one film without X is 'apart'; the copied
#   words are the two phrases that say the one thing. Thirteen invented examples. The examination holds four new pairs of the two kinds the
#   library showed, from dances the reading had not touched, and a session's judgment of the weight of every pair where 'same' may be said.
VERDICTS = ("same", "otherwise", "apart", "cannot")
READINGS = VERDICTS + ("general",)          # what one reader's answer comes to for one pair: a 'same' whose weight is not 'specific' is 'general'
WEIGHTS = ("specific", "general")
# The rules that settle a reading are not the question: when one changes, the examination is counted again from the readings that are
# kept, and nothing is asked.
# 1: the words a reader copies stand in the two texts.
# 2 (21 December 2026): a 'same' is specific only when the two phrases the reader copied share a word. The third version's first reading
#   of the library, read by eye: of 9 pairs both models called 'same' and specific, 3 set side by side phrases that do not say one
#   thing ("rapidly flex and release the knees" beside "Oscillating hips alternating sides"). No phrase pair that shared a word was wrong.
#   Counted again on the examination from its kept readings: 20 of 26 found (21 before), 3 of 22 general pairs called specific (4 before).
RULES = 2
SUBJECTS = {"occasion": "when and where it is danced", "dress": "what is worn and held", "formation": "the formation and the use of space",
            "partnering": "who dances with whom, and the hold", "posture": "posture", "arms": "arms and hands", "steps": "what the feet do",
            "instruments": "the instruments", "mistakes": "what goes wrong, and what to avoid"}
# A subject both of whose sides are names or numbers is compared by rule elsewhere (the count: crossref; the tempo: crossref;
# the songs: a catalogue's names). This reader takes the subjects on which both sides are prose.
KIND_SAYS = {"words": "written texts about the dance", "film": "what a machine wrote down of one film of the dance being danced",
             "lesson": "what one teacher says and shows in one filmed lesson"}
FALSE_YES, FALSE_NO, FOUND = 0.05, 0.10, 0.50
WEIGHT_FALSE = 0.20               # of the pairs judged to agree in general words only, at most this share read 'same' with the weight specific
EXAM_DAYS = 30
BATCH = 5                         # pairs of the library in one question; a known pair and a control are added to each
EXAM_FILE = os.path.join("pipeline_state", "pairs_examination.json")
EXAMINED = os.path.join("pipeline_state", "pairs_examined.json")
STATE = os.path.join("pipeline_state", "pairs.json")
MAX_WORDS = 90                    # of one side of a pair: a longer text is cut at a sentence
_GENERIC = ("null", "unknown", "n/a", "not described", "not visible", "unclear", "none visible")


def _clip(text, words=MAX_WORDS):
    """One side of a pair: whitespace made single, cut at the last full stop inside the limit (at the limit when there is none)."""
    w = re.sub(r"\s+", " ", str(text or "")).strip().split(" ")
    if len(w) <= words:
        return " ".join(w)
    cut = " ".join(w[:words])
    stop = max(cut.rfind(". "), cut.rfind("; "))
    return cut[:stop + 1] if stop > len(cut) // 2 else cut + " …"


def _short(v):
    """A short field that says something ('none' is what a film shows of partnering; a model's stand-in for nothing is not)."""
    s = str(v or "").strip().lower()
    return len(s) >= 4 and s not in _GENERIC and "not described" not in s and "cannot be" not in s[:40]


def _list(v):
    return ", ".join(str(x).strip() for x in v if str(x).strip()) if isinstance(v, (list, tuple)) else ""


def texts(rec, lessons=(), shows=()):
    """{subject: [(kind, witness, text)]} for one dance: what each kind of source says of each subject, in the library's
    own words. words: the profile; film: a film read with the dance's name alone (a reader that had been told what the
    profile says cannot witness it: `dossier.NOT_A_KIND`); lesson: a lesson a machine studied. At most two films and two
    lessons of different channels, in a fixed order."""
    p = (rec or {}).get("profile") or {}
    secs, teach, mp, mv = (p.get(k) or {} for k in ("sections", "teaching", "music_profile", "movement_profile"))
    out = {k: [] for k in SUBJECTS}

    def put(subject, kind, witness, text, ok=True):
        text = _clip(text)
        if ok and text:
            out[subject].append((kind, witness, text))

    put("occasion", "words", "profile", secs.get("occasions_and_meaning"), _said(secs.get("occasions_and_meaning")))
    put("dress", "words", "profile", secs.get("costume_and_setting"), _said(secs.get("costume_and_setting")))
    form = [str(x).strip() for x in (mv.get("formation_and_space"), teach.get("formation")) if _said(x)]
    put("formation", "words", "profile", " ".join(dict.fromkeys(form)), bool(form))
    put("partnering", "words", "profile", mv.get("partnering"), _short(mv.get("partnering")) and len(str(mv.get("partnering"))) >= 12)
    put("posture", "words", "profile", mv.get("posture"), _said(mv.get("posture")))
    put("arms", "words", "profile", mv.get("arms_and_hands"), _said(mv.get("arms_and_hands")))
    steps = [str(s).strip() for s in (teach.get("basic_steps") or []) if len(str(s).strip()) >= 12 and not _said_not(str(s))]
    foot = str(mv.get("footwork") or "").strip() if _said(mv.get("footwork")) else ""
    put("steps", "words", "profile", " ".join(x for x in (foot, ("Basic steps: " + "; ".join(steps)) if steps else "") if x), bool(foot or steps))
    put("instruments", "words", "profile", _list(mp.get("instruments")), len(mp.get("instruments") or []) >= 1 and isinstance(mp.get("instruments"), list))
    put("mistakes", "words", "profile", mv.get("what_to_avoid"), _said(mv.get("what_to_avoid")))

    blind = sorted((x for x in shows if not x.get("identity_card") and x.get("youtube_id")), key=lambda x: str(x.get("youtube_id")))[:2]
    for x in blind:
        o, w = x.get("observation") or {}, "film:" + str(x["youtube_id"])
        put("occasion", "film", w, o.get("setting"), _said(o.get("setting")))
        put("dress", "film", w, o.get("costume_and_props"), _said(o.get("costume_and_props")))
        put("formation", "film", w, o.get("formation_and_space"), _said(o.get("formation_and_space")))
        put("partnering", "film", w, o.get("partnering"), _short(o.get("partnering")) and len(str(o.get("partnering"))) >= 12)
        put("posture", "film", w, o.get("posture"), _said(o.get("posture")))
        put("arms", "film", w, o.get("arms_and_hands"), _said(o.get("arms_and_hands")))
        put("steps", "film", w, o.get("footwork"), _said(o.get("footwork")))
        heard = (o.get("music_heard") or {}).get("instruments") if isinstance(o.get("music_heard"), dict) else None
        put("instruments", "film", w, _list(heard), isinstance(heard, list) and len(heard) >= 1)

    seen, taken = set(), 0
    for x in sorted((x for x in lessons if x.get("youtube_id")), key=lambda x: str(x.get("youtube_id"))):
        channel = str(x.get("channel") or x["youtube_id"])
        if channel in seen or taken >= 2:
            continue
        e, w = x.get("extraction") or {}, "lesson:" + str(x["youtube_id"])
        taught = "; ".join((str(s.get("name") or "").strip() + ": " + str(s.get("description") or "").strip()).strip(": ")
                           for s in (e.get("steps_taught") or []) if isinstance(s, dict) and (s.get("name") or s.get("description")))
        wrong = "; ".join(str(s).strip() for s in list(e.get("common_mistakes") or []) + list(e.get("safety") or []) if isinstance(s, str) and s.strip())
        if len(taught) >= 25 or len(wrong) >= 25:
            seen.add(channel)
            taken += 1
        put("steps", "lesson", w, taught, len(taught) >= 25)
        put("mistakes", "lesson", w, wrong, len(wrong) >= 25)
    return {k: v for k, v in out.items() if v}


def _fold(text):
    """(folded, index): the text in small letters, without accents, a hyphen as a space; index[i] is where folded[i] stood."""
    out, index = [], []
    for i, ch in enumerate(text):
        for c in unicodedata.normalize("NFKD", ch):
            if unicodedata.category(c) == "Mn":
                continue
            for cc in (" " if c in "-\u2010\u2011\u2013" else c.casefold()):
                out.append(cc)
                index.append(i)
    return "".join(out), index


def names_to_take_out(rec):
    """Every name the library holds for the dance: its name, the name without what stands in brackets after it, and every
    other name the profile and the open data list. A name of fewer than four letters is left (it would take out ordinary words)."""
    p, ev = (rec or {}).get("profile") or {}, (rec or {}).get("evidence") or {}
    out = []
    for n in [(rec or {}).get("name"), p.get("name")] + list(p.get("aliases") or []) + list((ev.get("wikidata") or {}).get("aliases") or []):
        if isinstance(n, str) and n.strip():
            out += [n.strip(), re.sub(r"\s*\([^)]*\)", "", n).strip()]
    return [n for n in dict.fromkeys(out) if len(n) >= 4]


def mask(text, names):
    """The text without the dance's names: each is replaced by 'the dance'. Letter case, accents and hyphens aside
    ('Tāmūrē', 'tamure'; 'Poco-poco', 'poco poco'); the longest name first; only where the name stands as a word."""
    text = str(text or "")
    folded, index = _fold(text)
    taken = []
    for n in sorted({_fold(str(n))[0].strip() for n in names}, key=len, reverse=True):
        if len(n) < 4:
            continue
        for m in re.finditer(r"(?<![^\W\d_])" + r"\s+".join(re.escape(w) for w in n.split()) + r"(?![^\W\d_])", folded):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
    for a, b in sorted(taken, reverse=True):
        text = text[:index[a]] + "the dance" + text[index[b - 1] + 1:]
    return re.sub(r"\b(?:the|The) the dance\b", "the dance", text)


def sha(a, b):
    return hashlib.sha1((VERSION.__str__() + "\n" + a + "\n" + b).encode("utf-8")).hexdigest()[:12]


def pairs_of(by, names=()):
    """The pairs of one dance: for each subject, the profile's words beside each film and each lesson, and a lesson
    beside a film where both speak of the steps. [{key, subject, a_kind, a, b_kind, b_witness, b, sha}], names taken out."""
    out = []
    for subject, said in by.items():
        words = [x for x in said if x[0] == "words"]
        others = [x for x in said if x[0] != "words"]
        sides = [(w, o) for w in words for o in others]
        if subject == "steps":
            sides += [(l, f) for l in others if l[0] == "lesson" for f in others if f[0] == "film"]
        for (ak, aw, at), (bk, bw, bt) in sides:
            a, b = mask(at, names), mask(bt, names)
            out.append({"key": "%s|%s|%s" % (subject, aw, bw), "subject": subject, "a_kind": ak, "a": a, "b_kind": bk, "b_witness": bw, "b": b, "sha": sha(a, b)})
    return out


# ----------------------------------------------------------------- the question, and the rule
READ = """You compare two short texts about ONE subject of a dance. Text A and text B were written separately, from different sources, and neither writer saw the other's text. The dance's name was taken out of both ("the dance"). Do not guess which dance it is and do not use anything you know about any dance: judge only from the words of the two texts.

For each pair give one verdict:
"same": B states, in its own words, a thing that A states about this subject. With "same" give a weight:
   "specific" when the thing both state would not be true of most dances: a named step or figure, a named instrument, a named garment or an object held, a counted pattern, a particular arrangement (two facing lines, seated rows, one dancer inside a ring).
   "general" when it would fit many dances: an upright posture, soft or bent knees, shifting weight, steps to the side, walking steps, holding hands, couples on a dance floor, dancing as a group, a circle, drums or percussion, traditional or colourful dress, weddings and festivals.
"otherwise": on a specific point that BOTH texts speak of, they cannot both be right (A: two lines facing each other, B: one closed circle; A: no contact between partners, B: a close embrace).
"apart": each text says specific things, but of different things: another setting, another moment, another part of the body, another detail. Neither confirms the other, and they do not conflict.
"cannot": one of the texts is too short or too uncertain to compare, says that the thing could not be seen, or states nothing that the other could confirm.

Rules for the hard cases:
- B does not have to state everything A states. ONE thing stated by both is enough for "same", even when B also says things A does not mention: one named instrument that is in both lists; the same object held in the hand; the same arrangement of the dancers. The weight is that of the thing they share, not of the rest of either text.
- When A offers alternatives ("a line or a circle", "in rows or a semicircle") and B shows one of them, that is "same". One row where A says rows is a small difference, not a conflict. But a list that leaves nothing out ("solo, in pairs or in groups", "fast or slow", "indoors or outdoors") states nothing: when that is all A says of what B shows, the verdict is "cannot".
- A text that says "often", "typically", "traditionally", "usually", "may" or "primarily" leaves room. When B shows something different from what such a text says, the verdict is "apart", not "otherwise".
- B is one film or one lesson. When A says the dance includes, can include or sometimes has something, and B does not show it or says there is none, the verdict is "apart": one film does not show everything a dance has. "otherwise" needs A to say always, only or never, or to describe the same thing differently.
- A small difference in a detail, beside a clear agreement on the main thing, is still "same". When the main thing each text says about the subject conflicts, the verdict is "otherwise", whatever else agrees.
- The two texts may be in different languages: judge what they say.
- When all that the two texts share is general, the verdict is "same" with the weight "general", however alike they sound. In doubt between the two weights, say "general".

Examples (invented; they are about no dance you will be given):
SUBJECT the instruments. A: fiddle, bagpipe, frame drum. B: bagpipe, clapping. -> "same", weight "specific" (a_words "bagpipe", b_words "bagpipe")
SUBJECT the instruments. A: kora, balafon, djembe. B: a live band with rhythm instruments. -> "cannot"
SUBJECT the formation and the use of space. A: A line or an open circle of dancers linked by the arms. B: Eight dancers side by side in one row, arms linked. -> "same", weight "specific" (a_words "linked by the arms", b_words "arms linked")
SUBJECT posture. A: Upright, with a lifted chest. B: Upright torso, relaxed shoulders. -> "same", weight "general" (a_words "Upright", b_words "Upright torso")
SUBJECT what the feet do. A: Small steps from side to side, the weight changing on each beat. B: Stepping side to side in time with the music. -> "same", weight "general" (a_words "steps from side to side", b_words "Stepping side to side")
SUBJECT what is worn and held. A: Dancers typically wear embroidered festival costumes. B: Jeans and T-shirts in a rehearsal room. -> "apart"
SUBJECT arms and hands. A: Each dancer balances a lit candle on the palm. B: The dancers hold candles in their open hands. -> "same", weight "specific" (a_words "a lit candle on the palm", b_words "hold candles in their open hands")
SUBJECT who dances with whom, and the hold. A: Danced by men only, with no contact. B: Mixed couples in a closed hold. -> "otherwise" (a_words "men only", b_words "Mixed couples")
SUBJECT when and where it is danced. A: Danced at weddings and harvest feasts. B: A studio with mirrors; a class in progress. -> "apart"
SUBJECT what goes wrong, and what to avoid. A: Do not look down at the feet. B: no mires al suelo mientras giras. -> "same", weight "general" (a_words "look down", b_words "no mires al suelo")
SUBJECT what the feet do. A: A basic step of three counts with a hop on the third. B: Fast footwork; the exact steps cannot be seen under the long skirts. -> "cannot"
SUBJECT the formation and the use of space. A: Danced solo, in pairs or in groups. B: Six dancers in two rows. -> "cannot"
SUBJECT what is worn and held. A: Some groups dance it with fans or scarves. B: The dancers' hands are empty throughout. -> "apart"

For "same" and "otherwise" copy the words that carry your verdict: a_words from text A and b_words from text B, each copied exactly as written, between 1 and 12 words. They are the two phrases that say the one thing (for "same") or that cannot both be right (for "otherwise"). For "apart" and "cannot" leave both empty, and leave the weight empty for every verdict but "same".
Answer as JSON: {"pairs": [{"pair": 1, "verdict": "same", "weight": "specific", "a_words": "...", "b_words": "..."}, {"pair": 2, "verdict": "cannot", "weight": "", "a_words": "", "b_words": ""}]}"""


def question(batch):
    """The user's part of one question: the pairs, numbered, each with its subject and what kind of source each text is."""
    out = []
    for n, p in enumerate(batch, 1):
        out.append("PAIR %d. SUBJECT: %s\nA (from %s): %s\nB (from %s): %s" % (n, SUBJECTS[p["subject"]], KIND_SAYS[p["a_kind"]], p["a"], KIND_SAYS[p["b_kind"]], p["b"]))
    return "\n\n".join(out)


def stands(words, text):
    """By rule: are the copied words in the text? Letter case, accents and punctuation aside; one to fourteen words."""
    w, t = _vnorm(words), " " + _vnorm(text) + " "
    return 1 <= len(w.split()) <= 14 and (" " + w + " ") in t


_NO_WORD = frozenset("""with that this from their them they each other another while into onto over under about around between during through both same
very more most some such than then also only just when where which whose there here have has having been being were was are the and for not but all any one
two three four his her its our your who what how why can may will would should could must does did done make made makes dance dances dancer dancers dancing
danced move moves moving movement movements perform performs performed performing performance style styles often usually typically traditionally sometimes
basic step steps stepping""".split())
# a phrase in another language shares no word with one in English and may say the same thing: no rule here can compare the two
_OTHER_TONGUE = frozenset("de la el los las que con para del al lo le en una por sin les du et une der das und mit il gli della uma nao y".split())


def _words(phrase):
    out = set()
    for w in re.split(r"[^0-9A-Za-z\u00c0-\u024f]+", str(phrase or "")):
        w = "".join(c for c in unicodedata.normalize("NFKD", w.lower()) if not unicodedata.combining(c))
        if len(w) >= 3 and w not in _NO_WORD:
            out.add(w)
    return out


def _one_word(x, y):
    """Are two words one word, a plural or an ending aside? (hat, hats; simple, simples; manipulate, manipulating)"""
    if x == y or x.rstrip("s") == y.rstrip("s"):
        return True
    n = 0
    while n < min(len(x), len(y)) and x[n] == y[n]:
        n += 1
    return n >= 4 and len(x) - n <= 3 and len(y) - n <= 3


def share_a_word(a, b):
    return any(_one_word(x, y) for x in _words(a) for y in _words(b))


def another_language(phrase):
    p = str(phrase or "")
    return any(ord(c) > 127 and c.isalpha() for c in p) or any(w in _OTHER_TONGUE for w in re.split(r"[^a-z]+", p.lower()))


def verdict_of(r):
    """What one reading comes to under the rules: its verdict, and `general` for a `same` whose two copied phrases share
    no word (unless one of them is in another language, which no rule here can compare). None for no reading."""
    v = (r or {}).get("verdict")
    if v == "same":
        a, b = r.get("a_words") or "", r.get("b_words") or ""
        if not (share_a_word(a, b) or another_language(a) or another_language(b)):
            return "general"
    return v


def reading(jd, batch):
    """What one model said of a batch: [{verdict, a_words, b_words} or None], one for each pair, in order. A verdict that
    is not one of the four is no reading; a `same` or an `otherwise` whose words do not stand in the two texts is no reading.
    A `same` whose weight is not given as specific is written `general`: the doubt goes to the weaker claim."""
    out = [None] * len(batch)
    for item in (jd.get("pairs") if isinstance(jd, dict) and isinstance(jd.get("pairs"), list) else []):
        try:
            n, v = int(item.get("pair")) - 1, str(item.get("verdict") or "").strip().lower()
        except (AttributeError, TypeError, ValueError):
            continue
        if not (0 <= n < len(batch)) or v not in VERDICTS or out[n] is not None:
            continue
        if v in ("same", "otherwise"):
            aw, bw = str(item.get("a_words") or "").strip(), str(item.get("b_words") or "").strip()
            if not (stands(aw, batch[n]["a"]) and stands(bw, batch[n]["b"])):
                # kept with the words it copied, for a session to read: on 21 December three of five such losses in the examination
                # were lists of instruments, and nothing said what the reader had written
                out[n] = {"verdict": None, "why": "the words it copied do not stand in the texts", "said": v, "a_words": aw[:160], "b_words": bw[:160]}
                continue
            if v == "same" and str(item.get("weight") or "").strip().lower() != "specific":
                v = "general"
            out[n] = {"verdict": v, "a_words": aw[:160], "b_words": bw[:160]}
        else:
            out[n] = {"verdict": v}
    return out


def settle(first, second):
    """One pair, two readings (each a dict from `reading`, or None). The verdict that stands, and why when none does."""
    v1, v2 = (verdict_of(r) for r in (first, second))
    if v1 is None and v2 is None:
        return "unread"
    if v1 is None or v2 is None:
        return "one_reading"
    if v1 == v2:
        return v1
    if {v1, v2} == {"same", "general"}:
        return "general"                      # both say the two texts agree; one of them says in words that fit many dances
    if {v1, v2} <= {"apart", "cannot", "general"}:
        return "cannot"                       # both say nothing specific is confirmed and nothing conflicts
    return "differed"


def read_once(llm, batch, avoid=()):
    """One model reads one batch: (its reading, the model), or (None, None) when no model outside `avoid` answered.
    A model that writes profiles is never asked (`witness.read` does the same)."""
    block = {m for m in llm.gemini_models(False) if "lite" not in m} | set(avoid)
    if not llm.askable(avoid=block):
        return None, None
    jd = llm.json(READ, question(batch), avoid=block, strong=False, temperature=0.0, max_tokens=1600)
    model = llm.last_model
    return (reading(jd, batch), model) if model else (None, None)


def ask(llm, batch):
    """Two models read one batch, neither seeing the other's answer. Returns (standing verdicts, readings, the two models).
    The second is not the first; without a second, nothing stands."""
    one, m1 = read_once(llm, batch)
    two, m2 = read_once(llm, batch, avoid={m1}) if m1 else (None, None)
    one, two = one or [None] * len(batch), two or [None] * len(batch)
    return [settle(x, y) for x, y in zip(one, two)], list(zip(one, two)), (m1, m2)


# ----------------------------------------------------------------- the examination
def right(item):
    """The verdicts a careful reader may give for a pair of the examination: the answer given by eye, and a second one
    where the session that judged it held two defensible."""
    return {item["answer"]} | ({item["or"]} if item.get("or") else set())


def problems(exam):
    """What is wrong with the examination file itself. An empty list when it can be used."""
    items = (exam or {}).get("pairs") or []
    out, ids = [], [str(x.get("id")) for x in items]
    if len(items) < 100:
        out.append("fewer than a hundred pairs: %d" % len(items))
    if len(set(ids)) != len(ids):
        out.append("an id is used twice")
    for x in items:
        i = str(x.get("id"))
        if x.get("subject") not in SUBJECTS or x.get("a_kind") not in KIND_SAYS or x.get("b_kind") not in KIND_SAYS:
            out.append("%s: a subject or a kind that the reader does not know" % i)
        if x.get("answer") not in VERDICTS or (x.get("or") is not None and (x.get("or") not in VERDICTS or x.get("or") == x.get("answer"))):
            out.append("%s: its answer is not one of the four verdicts" % i)
        if len(str(x.get("a") or "")) < 4 or len(str(x.get("b") or "")) < 4 or not str(x.get("why") or "").strip():
            out.append("%s: a text or the reason for its answer is missing" % i)
        if x.get("twin_of") is not None and str(x["twin_of"]) not in ids:
            out.append("%s: its twin is not in the file" % i)
        if x.get("weight") is not None and (x["weight"] not in WEIGHTS or "same" not in right(x)):
            out.append("%s: a weight that is not one of the two, or on a pair of which 'same' may not be said" % i)
    by = {v: sum(1 for x in items if x.get("answer") == v) for v in VERDICTS}
    out += ["fewer than ten pairs whose answer is '%s': %d" % (v, n) for v, n in by.items() if n < 10]
    for w in WEIGHTS:
        n = sum(1 for x in items if x.get("weight") == w)
        if n < 10:
            out.append("fewer than ten pairs judged to agree in a %s thing: %d" % (w, n))
    return out


def batches(items, size=BATCH):
    """The pairs in a fixed order that is not the file's (by a hash of each id), in batches; a pair made by changing a
    detail of another never sits in one batch with it: a reader that sees both is comparing the two B's."""
    order = sorted(items, key=lambda x: hashlib.sha1(str(x["id"]).encode("utf-8")).hexdigest())
    out = [order[i:i + size] for i in range(0, len(order), size)]
    for n, b in enumerate(out):
        ids = {str(x["id"]) for x in b}
        for k, x in enumerate(b):
            if x.get("twin_of") is not None and str(x["twin_of"]) in ids:
                other = out[(n + 1) % len(out)]
                for j, y in enumerate(other):
                    if str(y.get("twin_of")) not in ids and str(y["id"]) != str(x["twin_of"]) and y.get("twin_of") is None:
                        b[k], other[j] = y, x
                        break
    return out


def score(items, said):
    """The examination, counted. items: its pairs; said: {id: the verdict that was given, or a word for none}.
    A `same` counts as a false yes only where no careful reader may say `same`; likewise `otherwise`. A `general` (the
    readers say the texts agree, in words that fit many dances) is never a false yes: it claims nothing of this dance.
    The `same` that have to be found are those a session did not judge general; and the weight is counted by itself."""
    n = lambda test: sum(1 for x in items if test(x, said.get(str(x["id"]))))
    label = lambda x: x.get("weight") if "same" in right(x) else None
    not_same = n(lambda x, v: "same" not in right(x))
    not_other = n(lambda x, v: "otherwise" not in right(x))
    yes = n(lambda x, v: x["answer"] == "same")
    firm = n(lambda x, v: x["answer"] == "same" and label(x) != "general")
    general = n(lambda x, v: label(x) == "general")
    specific = n(lambda x, v: label(x) == "specific")
    conflict = n(lambda x, v: x["answer"] == "otherwise")
    doubt = n(lambda x, v: x["answer"] in ("apart", "cannot"))
    out = {"pairs": len(items), "given_a_verdict_by_both_readers": n(lambda x, v: v in READINGS),
           "false_yes": n(lambda x, v: v == "same" and "same" not in right(x)), "of_pairs_that_are_not_same": not_same,
           "false_no": n(lambda x, v: v == "otherwise" and "otherwise" not in right(x)), "of_pairs_that_are_not_otherwise": not_other,
           "yes_found": n(lambda x, v: x["answer"] == "same" and v in ("same", "general")), "of_pairs_that_are_same": yes,
           "firm_yes_found": n(lambda x, v: x["answer"] == "same" and label(x) != "general" and (v == "same" or (v == "general" and label(x) is None))),
           "of_pairs_that_are_same_and_not_general": firm,
           "yes_missed": n(lambda x, v: x["answer"] == "same" and v not in right(x) and v != "general"),
           "conflicts_found": n(lambda x, v: x["answer"] == "otherwise" and v == "otherwise"), "of_pairs_that_conflict": conflict,
           "right_doubt": n(lambda x, v: x["answer"] in ("apart", "cannot") and v not in ("same", "otherwise")), "of_pairs_where_doubt_is_right": doubt,
           "general_where_same_may_not_be_said": n(lambda x, v: v == "general" and "same" not in right(x)),
           "general_called_specific": n(lambda x, v: label(x) == "general" and v == "same"), "of_pairs_that_agree_in_general_words": general,
           "specific_found": n(lambda x, v: label(x) == "specific" and v == "same"), "specific_called_general": n(lambda x, v: label(x) == "specific" and v == "general"),
           "of_pairs_that_agree_on_a_specific_thing": specific,
           "the_two_readers_differed": n(lambda x, v: v == "differed"), "read_by_one_reader_only": n(lambda x, v: v in ("one_reading", "unread"))}
    out["passed"] = bool(len(items) >= 100 and out["false_yes"] <= FALSE_YES * not_same and out["false_no"] <= FALSE_NO * not_other and out["firm_yes_found"] >= FOUND * firm)
    # does the reader tell a specific 'same' from a general one? Not a gate: a reader that does not still reads, and every 'same' it gives is written general
    out["weighs"] = bool(general >= 10 and specific >= 10 and out["general_called_specific"] <= WEIGHT_FALSE * general)
    return out


UNFINISHED_DAYS = 7                # an examination begun and not finished within these days is begun again
SILENT = 3                         # batches in a row from which no model gave a reading before a sitting stops asking


def fingerprint(exam):
    """Of what the readers are given: the question's version, the size of a batch and the texts of every pair. The answers
    are not in it: an answer corrected by a session changes the score of the readings, not the readings."""
    h = hashlib.sha1(("%d|%d" % (VERSION, BATCH)).encode("utf-8"))
    for x in (exam or {}).get("pairs") or []:
        h.update(("\n%s\t%s\t%s" % (x.get("id"), x.get("a"), x.get("b"))).encode("utf-8"))
    return h.hexdigest()[:12]


def _days(a, b):
    from datetime import date
    try:
        return (date.fromisoformat(str(b)) - date.fromisoformat(str(a))).days
    except ValueError:
        return None


def may_be_counted_again(examined, exam):
    """A finished examination of this question and these texts, settled under an older rule: its readings are kept, and it
    is counted again without asking anything."""
    return bool(examined) and examined.get("version") == VERSION and examined.get("exam") == fingerprint(exam) and bool(examined.get("complete")) \
        and not examined.get("retake") and isinstance(examined.get("readings"), dict) and int(examined.get("rules") or 1) != RULES


def resumable(examined, day, exam):
    """May the readings of an earlier sitting be kept? The same question, the same texts, not finished, and begun
    within UNFINISHED_DAYS."""
    age = _days((examined or {}).get("began"), day)
    return bool(examined) and examined.get("version") == VERSION and examined.get("exam") == fingerprint(exam) and not examined.get("complete") \
        and not examined.get("retake") and age is not None and 0 <= age <= UNFINISHED_DAYS and isinstance(examined.get("readings"), dict)


def examine(llm, exam, day, before=None):
    """One sitting of the examination. Every pair is to be read by two models, in fixed batches of BATCH; each reading a
    model gives is kept, and a later sitting asks only for the readings still missing (`before`: the record of the
    earlier sittings, when `resumable`). The first sittings (20 December 2026) each began again from nothing: one found a
    model with no free questions left for the day, the next found it overloaded, and both threw away what the other
    model had read. Returns the record that is written: `complete` when every batch has two readings; the score of the
    two together, of each in the order they came, and of each model; every pair with what was said of it."""
    items, bs = exam["pairs"], batches(exam["pairs"])
    kept = (before or {}).get("readings") if before else None
    readings = {str(n): dict(kept.get(str(n)) or {}) for n in range(len(bs))} if isinstance(kept, dict) else {str(n): {} for n in range(len(bs))}
    import time
    asked, silent, stopped, last = 0, 0, None, 0.0
    for n, b in enumerate(bs):
        have = readings[str(n)]
        if len(have) >= 2:
            continue
        if silent >= SILENT:
            stopped = "no model gave a reading of %d batches in a row: the rest was not asked at this sitting" % silent
            break
        _pace(llm, last)
        last, got = time.time(), 0
        while len(have) < 2:
            r, model = read_once(llm, [dict(x) for x in b], avoid=set(have))
            if not model:
                break
            asked += 1
            if not any(r):                                     # it answered, and nothing in its answer could be used: not kept, asked again another time
                break
            have[model] = r
            got += 1
        silent = 0 if got else silent + 1
    said, wrong, weighed, models = {}, [], [], []
    alone, by_model = ({}, {}), {}
    for n, b in enumerate(bs):
        two = list(readings[str(n)].items())[:2]
        for m, _ in two:
            if m not in models:
                models.append(m)
        for k, x in enumerate(b):
            i = str(x["id"])
            each = [(verdict_of(r[k]) or "unread") if k < len(r) else "unread" for _, r in two] + ["unread", "unread"]
            alone[0][i], alone[1][i] = each[0], each[1]
            said[i] = settle(*[r[k] if k < len(r) else None for _, r in two]) if len(two) == 2 else ("one_reading" if two else "unread")
            for (m, _), v in zip(two, each):
                by_model.setdefault(m, {})[i] = v
            fine = (said[i] in right(x) or (said[i] == "general" and "same" in right(x))
                    or (x["answer"] in ("apart", "cannot") and said[i] in ("apart", "cannot", "general", "differed", "one_reading", "unread")))
            if not fine:
                wrong.append({"id": i, "subject": x["subject"], "answer": x["answer"], "said": said[i], "first": each[0], "second": each[1]})
            if "same" in right(x) and x.get("weight") in WEIGHTS and said[i] in ("same", "general") and said[i] != {"specific": "same", "general": "general"}[x["weight"]]:
                weighed.append({"id": i, "subject": x["subject"], "judged": x["weight"], "said": "specific" if said[i] == "same" else "general", "first": each[0], "second": each[1]})
    done = sum(1 for n in range(len(bs)) if len(readings[str(n)]) >= 2)
    together = score(items, said)
    out = {"version": VERSION, "rules": RULES, "exam": fingerprint(exam), "began": (before or {}).get("began") or day, "on": day,
           "complete": done == len(bs), "batches": len(bs), "batches_with_two_readings": done, "questions_asked_at_this_sitting": asked,
           "sittings": int((before or {}).get("sittings") or 0) + 1, "models": models,
           "together": together, "first_reader_alone": score(items, alone[0]), "second_reader_alone": score(items, alone[1]),
           "by_model": {m: score(items, {str(x["id"]): v.get(str(x["id"]), "unread") for x in items}) for m, v in by_model.items()},
           "the_marks": {"false_yes_at_most": FALSE_YES, "false_no_at_most": FALSE_NO, "yes_found_at_least": FOUND, "general_called_specific_at_most": WEIGHT_FALSE},
           "passed": bool(done == len(bs) and together["passed"] and len(models) >= 2), "got_wrong": wrong[:60],
           # the pairs whose weight the readers gave otherwise than the session that judged them: for a session to read
           "weighed_otherwise": weighed[:60], "weighs": bool(done == len(bs) and together["weighs"] and len(models) >= 2),
           # every pair: the verdict that stands, what the first model to read it said and what the second said. The first run
           # (20 December) kept only the pairs whose standing verdict was wrong, and one reader's false yes could not be read (J39)
           "said": {str(x["id"]): [said[str(x["id"])], alone[0][str(x["id"])], alone[1][str(x["id"])]] for x in items},
           "readings": readings}
    if stopped:
        out["stopped"] = stopped
    return out


def due_for_examination(examined, day, exam=None):
    """Why the reader has to sit the examination now, or None when its record stands (passed, or failed in full)."""
    if not examined or examined.get("version") != VERSION:
        return "this question has not taken the examination"
    if exam is not None and examined.get("exam") != fingerprint(exam):
        return "the texts of the examination are not the ones that were read"
    age = _days(examined.get("on"), day)
    if age is None:
        return "the day of the last examination cannot be read"
    if examined.get("retake"):
        return "a model that had not taken the examination answered on %s" % examined["retake"]
    if examined.get("complete") and int(examined.get("rules") or 1) != RULES:
        return "the rules that settle a reading changed: it is counted again from the readings that are kept"
    if not examined.get("complete"):
        return "the examination is not finished: %s of %s batches have two readings" % (examined.get("batches_with_two_readings", 0), examined.get("batches", "its"))
    if age > EXAM_DAYS or age < 0:
        return "the last examination is %d days old" % age
    return None


STANDING = ("same", "general") + VERDICTS[1:] + ("differed",)      # a pair that was read: a verdict of two readers, or their disagreement
KEPT_FOR_THE_EYE = 80                     # controls, and known pairs that came out wrong, kept with their words for a session to read
TRIES = 2                                 # a pair of which one reading could not be used is asked again once
NO_SECOND = 2                             # batches no second model answered before a sitting of the night stops asking
# Batches of the library a day may read. Every batch is one question to each of the two cheap models, and a model answers 500 a day.
# Counted on 21 December from the run records: the nights of 16 to 20 December asked 531 to 767 questions in all, and after the night
# of 767 the model that stands first had fewer than 25 left. How a night's questions fall between the two models was not written
# anywhere until that day (each stage's record now says who answered). The number stays where it was until that is known.
BATCHES_A_DAY = 30
# Seconds from one batch to the next. A model refuses a sixteenth question in one minute; twelve a minute leaves the night's
# share of waiting to the other stages (on 21 December thirty-one questions in three minutes cost a wait of 59 seconds).
PACE = 5.0


def questions_day(now=None):
    """The day the batches are counted by is the day of the free questions: it begins at 08:00 UTC (midnight where the provider
    counts them; 07:00 in its summer). A sitting by hand at 03:00 UTC still asks from the day of the night before it."""
    import datetime
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return (now - datetime.timedelta(hours=8)).strftime("%Y-%m-%d")


def _pace(llm, since):
    """Wait until PACE seconds have passed since the last batch began (a stand-in reader in a test sets its own pace)."""
    import time
    wait = float(getattr(llm, "pace_seconds", PACE)) - (time.time() - since)
    if wait > 0:
        time.sleep(wait)


def library(root="."):
    """Every pair of the library as it lies tonight: {slug: {"ready": bool, "pairs": [...]}} for the dances shown at the door."""
    from .common import jload
    from .dossier import SHOWN
    from .near import load_docs
    from .readiness import _by_slug
    from .research import RESULTS_DIR
    docs = load_docs(root)
    lessons, shows = _by_slug(os.path.join(root, "pedagogy", "videos")), _by_slug(os.path.join(root, "pedagogy", "performances"))
    out = {}
    for slug, d in sorted(docs.items()):
        if d.get("state") not in SHOWN:
            continue
        rec = jload(os.path.join(root, RESULTS_DIR, slug + ".json"), {}) or {}
        ps = pairs_of(texts(rec, lessons.get(slug) or (), shows.get(slug) or ()), names_to_take_out(rec) + [d.get("name") or ""])
        if ps:
            out[slug] = {"ready": d.get("state") == "active_ready", "pairs": ps}
    return out


def is_read(entry, pair=None):
    """Was this pair read by this question, with the texts as they are now?"""
    return bool(entry) and entry.get("version") == VERSION and entry.get("verdict") in STANDING and (pair is None or entry.get("sha") == pair["sha"])


def waiting(lib, state):
    """[(slug, pair)]: the pairs this question has not read, or whose texts changed since. The dances with a small ready
    file first (they are the ones that go to an agent), then the rest; a dance's pairs together."""
    read = (state or {}).get("dances") or {}
    out = []
    for ready in (True, False):
        for slug in sorted(lib):
            if lib[slug]["ready"] != ready:
                continue
            for p in lib[slug]["pairs"]:
                e = (read.get(slug) or {}).get(p["key"])
                if is_read(e, p) or (e and e.get("version") == VERSION and e.get("sha") == p["sha"] and int(e.get("tries") or 0) >= TRIES):
                    continue
                out.append((slug, p))
    return out


def control(batch, lib, day):
    """One pair that was never about one dance: the A of the batch's first pair beside the B another dance has on the
    same subject, from the same kind of source. None when no other dance has one."""
    slug, p = batch[0]
    here = {s for s, _ in batch}
    donors = [(s, q) for s in sorted(lib) if s not in here for q in lib[s]["pairs"] if q["subject"] == p["subject"] and q["b_kind"] == p["b_kind"] and q["a_kind"] == p["a_kind"]]
    if not donors:
        return None
    s, q = donors[int(hashlib.sha1((day + p["key"] + slug).encode("utf-8")).hexdigest()[:8], 16) % len(donors)]
    return {"subject": p["subject"], "a_kind": p["a_kind"], "a": p["a"], "b_kind": q["b_kind"], "b": q["b"], "of": slug, "b_from": s}


def standing(state, slug):
    """{subject: [the verdicts that stand for this dance's pairs on it]} from the state file, this question's readings only."""
    out = {}
    for key, e in (((state or {}).get("dances") or {}).get(slug) or {}).items():
        if is_read(e):
            out.setdefault(key.split("|", 1)[0], []).append(e["verdict"])
    return out


def held(verdicts):
    """A subject of a dance, from the verdicts of its pairs: 'held' when a second kind of source says the same specific
    thing and none says otherwise; 'general' when they agree in words that fit many dances; 'otherwise' when one says
    otherwise; else None (read, and nothing confirmed)."""
    if "otherwise" in verdicts:
        return "otherwise"
    return "held" if "same" in verdicts else "general" if "general" in verdicts else None


def tally(state, lib=None):
    """What stands, by subject: pairs read and each verdict; with lib, also how many pairs lie in the library and wait."""
    by = {k: dict({v: 0 for v in STANDING}, read=0) for k in SUBJECTS}
    for slug, entries in ((state or {}).get("dances") or {}).items():
        for key, e in entries.items():
            subject = key.split("|", 1)[0]
            if subject in by and is_read(e) and (lib is None or any(p["key"] == key and p["sha"] == e.get("sha") for p in (lib.get(slug) or {}).get("pairs") or [])):
                by[subject]["read"] += 1
                by[subject][e["verdict"]] += 1
    total = {k: sum(b[k] for b in by.values()) for k in ("read",) + STANDING}
    if lib is not None:
        total["in_the_library"] = sum(len(d["pairs"]) for d in lib.values())
        total["waiting"] = total["in_the_library"] - total["read"]
    return {"by_subject": by, "all": total}


def night(llm, lib, state, exam, examined, day, budget, deadline=None):
    """The library's pairs, read in batches until the budget or the clock runs out. Writes the readings into state and
    returns the night's counts. A batch is kept only when both readers took the examination and the pair whose answer is
    known did not come out as a false yes or a false no."""
    import time
    work = waiting(lib, state)
    known_all = exam["pairs"]
    dances, known_state, controls = state.setdefault("dances", {}), state.setdefault("known", {"asked": 0, "right": 0, "batches_thrown_away": 0}), state.setdefault("controls", {})
    n = {k: 0 for k in ("batches", "batches_thrown_away_for_a_known_pair", "batches_of_a_model_that_was_not_examined", "batches_nobody_answered", "batches_no_second_reader_answered", "read", "controls_read", "controls_same",
                        "controls_general", "known_asked", "known_right") + STANDING + ("one_reading", "unread")}
    weighs = bool(examined.get("weighs"))                 # a reader that did not show it tells a specific 'same' from a general one: its 'same' is written general
    eye_controls, eye_known = state.setdefault("controls_read", []), state.setdefault("known_not_right", [])
    seed = int(hashlib.sha1(day.encode("utf-8")).hexdigest()[:8], 16)
    last = 0.0
    for b in range(min(budget, (len(work) + BATCH - 1) // BATCH)):
        if deadline and time.time() > deadline:
            break
        _pace(llm, last)
        last = time.time()
        batch = work[b * BATCH:(b + 1) * BATCH]
        known = known_all[(seed + b) % len(known_all)]
        ctrl = control(batch, lib, day)
        asked = [dict(p, _slug=slug) for slug, p in batch]
        asked.insert((seed + b) % (len(asked) + 1), dict(known, _known=True))
        if ctrl:
            asked.insert((seed // 7 + b) % (len(asked) + 1), dict(ctrl, _control=True))
        verdicts, readings, (m1, m2) = ask(llm, asked)
        n["batches"] += 1
        if not m1:
            n["batches_nobody_answered"] += 1
            if n["batches_nobody_answered"] >= 3:
                break
            continue
        if not m2:                                        # one reading is no reading: nothing of the batch is written, and its pairs wait
            n["batches_no_second_reader_answered"] += 1
            if n["batches_no_second_reader_answered"] >= NO_SECOND:
                break                                     # the second model has no questions left tonight
            continue
        if any(m and m not in (examined.get("models") or []) for m in (m1, m2)):
            n["batches_of_a_model_that_was_not_examined"] += 1       # its batch is not kept: nothing is known of how that model reads
            if n["batches_of_a_model_that_was_not_examined"] >= 3:
                examined["retake"] = day                  # the lane changed: the examination is taken again before anything more is read
                break
            continue
        kv = next(v for x, v in zip(asked, verdicts) if x.get("_known"))
        n["known_asked"] += 1
        known_state["asked"] += 1
        ok = kv in right(known) or (kv == "general" and "same" in right(known)) or (known["answer"] in ("apart", "cannot") and kv not in ("same", "otherwise"))
        if not ok:
            eye_known.append({"on": day, "id": known["id"], "answer": known["answer"], "said": kv})
            del eye_known[:-KEPT_FOR_THE_EYE]
        if (kv == "same" and "same" not in right(known)) or (kv == "otherwise" and "otherwise" not in right(known)):
            n["batches_thrown_away_for_a_known_pair"] += 1
            known_state["batches_thrown_away"] += 1
            continue
        n["known_right"] += 1 if ok else 0
        known_state["right"] += 1 if ok else 0
        for x, v, (r1, r2) in zip(asked, verdicts, readings):
            if x.get("_known"):
                continue
            if v == "same" and not weighs:
                v = "general"
            if x.get("_control"):
                if v in STANDING:
                    c = controls.setdefault(x["subject"], {"read": 0, "same": 0, "general": 0, "otherwise": 0})
                    c["read"] += 1
                    for k in ("same", "general", "otherwise"):
                        c[k] = int(c.get(k) or 0) + (1 if v == k else 0)
                    n["controls_read"] += 1
                    n["controls_same"] += 1 if v == "same" else 0
                    n["controls_general"] += 1 if v == "general" else 0
                    # kept with its words: a control that comes out 'same' is the reader's own false yes on the library, and a session reads it
                    eye_controls.append(dict({"on": day, "subject": x["subject"], "a_of": x["of"], "b_of": x["b_from"], "verdict": v},
                                             **({"a_words": r1.get("a_words"), "b_words": r1.get("b_words")} if v in ("same", "general", "otherwise") else {})))
                    del eye_controls[:-KEPT_FOR_THE_EYE]
                continue
            old = (dances.get(x["_slug"]) or {}).get(x["key"]) or {}
            e = {"sha": x["sha"], "version": VERSION, "verdict": v, "on": day, "readers": [m for m in (m1, m2) if m]}
            if v in ("same", "general", "otherwise"):
                e.update(a_words=r1["a_words"], b_words=r1["b_words"])
            elif v == "differed":
                e["said"] = [verdict_of(r1), verdict_of(r2)]
            if v not in STANDING:
                e["tries"] = (int(old.get("tries") or 0) + 1) if old.get("sha") == x["sha"] and old.get("version") == VERSION else 1
                # what a reader copied when its reading was refused, for a session to read: on 21 December five pairs were asked
                # twice, lost a reading both times and were left, and nothing said what the readers had written
                refused = [{"said": r.get("said"), "a_words": r.get("a_words"), "b_words": r.get("b_words")} for r in (r1, r2) if r and r.get("verdict") is None and r.get("said")]
                if refused:
                    e["refused"] = refused
            dances.setdefault(x["_slug"], {})[x["key"]] = e
            n[v] += 1
            n["read"] += 1 if v in STANDING else 0
    return n


def run(root=".", llm=None, budget=None, minutes=None):
    import time
    from .common import LLM, Report, jload, jsave, today
    from .near import save_if_changed
    rep = Report("pairs")
    day = today()
    exam = jload(os.path.join(root, EXAM_FILE), {}) or {}
    bad = problems(exam)
    if bad:
        for b in bad[:6]:
            rep.error("the examination cannot be used: " + b)
        return rep.finish()
    lib = library(root)
    state = jload(os.path.join(root, STATE), {}) or {}
    state.pop("updated", None)                                                        # the day `save_if_changed` writes: not part of what the file says
    if state.get("version") != VERSION:
        state = {"version": VERSION, "rules": RULES, "dances": {}, "controls": {}, "known": {"asked": 0, "right": 0, "batches_thrown_away": 0}, "nights": []}
    for slug in [s for s in state["dances"] if s not in lib]:                         # a dance no longer shown, or with nothing side by side
        del state["dances"][slug]
    for slug, entries in state["dances"].items():                                     # a pair whose texts changed is no longer a reading of them
        now = {p["key"]: p["sha"] for p in lib[slug]["pairs"]}
        for key in [k for k, e in entries.items() if now.get(k) != e.get("sha")]:
            del entries[key]
    if int(state.get("rules") or 1) != RULES:                                         # readings settled under an older rule are settled again, from the words kept
        for entries in state["dances"].values():
            for e in entries.values():
                if e.get("verdict") == "same" and verdict_of(e) == "general":
                    e.update(verdict="general", by_rule="the two phrases share no word")
        state["rules"] = RULES
    examined = jload(os.path.join(root, EXAMINED), {}) or {}
    llm = llm or LLM()
    # The stage sits twice in a night (at its start, and before the dossier is counted): what one sitting could not ask, because a
    # model was overloaded or had no questions left, the other may. The sittings of one day of the free questions, a run by hand
    # among them, share one budget of batches of the LIBRARY. The examination is not counted against it: on 21 December a sitting
    # by hand in the morning took the examination and read ten batches, and the day's budget stood used up for the night to come,
    # which asks from another day's questions.
    state.pop("asked", None)
    qday = questions_day()
    used = sum(int(n.get("batches") or 0) for n in state.get("nights") or [] if n.get("questions_day") == qday)
    budget = max(0, int(budget or os.environ.get("PAIRS_BATCHES", "") or BATCHES_A_DAY) - used)
    deadline = time.time() + 60 * int(minutes or os.environ.get("PAIRS_MAX_MINUTES", "25") or 25)
    why = due_for_examination(examined, day, exam)
    if not llm.enabled:
        rep.note("no model can be asked: nothing was read")
    else:
        if why:
            rep.note("the examination is taken: " + why)
            again, was = may_be_counted_again(examined, exam), examined.get("on")
            examined = examine(llm, exam, day, examined if (again or resumable(examined, day, exam)) else None)
            if again:
                examined["on"] = was                      # counted again, not taken again: its day stays the day its last reading was given
            jsave(os.path.join(root, EXAMINED), examined)
            rep.inc("examination_sittings", 1)
            rep.inc("examination_questions_asked", examined["questions_asked_at_this_sitting"])
            why = due_for_examination(examined, day, exam)
        if examined.get("passed") and not why:
            n = night(llm, lib, state, exam, examined, day, budget, deadline)
            for k, v in n.items():
                rep.inc("tonight_" + k, v)
            if examined.get("retake"):
                jsave(os.path.join(root, EXAMINED), examined)
                rep.note("a model that had not taken the examination answered: nothing more is read until the examination is taken again")
            state["nights"] = (state.get("nights") or [])[-29:] + [dict(n, on=day, questions_day=qday)]
        elif why:
            rep.inc("examination_not_answered_in_full", 1)
            rep.note("the examination is not finished and says nothing of the reader yet: %s of %s batches have two readings%s; it goes on at the next sitting" % (
                examined.get("batches_with_two_readings", 0), examined.get("batches", len(batches(exam["pairs"]))), ("; " + examined["stopped"]) if examined.get("stopped") else ""))
        else:
            t = examined.get("together") or {}
            rep.note("the reader did not pass its examination and reads nothing of the library: false yes %s of %s, false no %s of %s, yes found %s of %s, models %s" % (
                t.get("false_yes"), t.get("of_pairs_that_are_not_same"), t.get("false_no"), t.get("of_pairs_that_are_not_otherwise"), t.get("firm_yes_found"), t.get("of_pairs_that_are_same_and_not_general"),
                ", ".join(examined.get("models") or []) or "none"))
        llm.record(rep)
    t = tally(state, lib)
    state["counts"] = t
    for k, v in t["all"].items():
        rep.inc("pairs_" + k, v)
    rep.inc("dances_with_pairs", len(lib))
    rep.inc("ready_dances_with_pairs", sum(1 for d in lib.values() if d["ready"]))
    rep.inc("ready_dances_all_of_whose_pairs_are_read", sum(1 for s, d in lib.items() if d["ready"] and all(is_read((state["dances"].get(s) or {}).get(p["key"]), p) for p in d["pairs"])))
    rep.inc("examination_passed", 1 if examined.get("passed") else 0)
    rep.inc("examination_batches_with_two_readings", int(examined.get("batches_with_two_readings") or 0))
    rep.inc("examination_batches", int(examined.get("batches") or len(batches(exam["pairs"]))))
    tg = examined.get("together") or {}
    for k in ("false_yes", "false_no", "yes_found", "firm_yes_found", "right_doubt", "conflicts_found", "general_called_specific", "specific_found"):
        if k in tg:
            rep.inc("examination_" + k, int(tg[k]))
    rep.inc("examination_weighs", 1 if examined.get("weighs") else 0)
    if examined.get("passed") and not examined.get("weighs"):
        rep.note("the reader does not tell a specific 'same' from a general one (of %s pairs judged general it called %s specific): every 'same' it gives is written general" % (
            tg.get("of_pairs_that_agree_in_general_words"), tg.get("general_called_specific")))
    rep.inc("file_rewritten", 1 if save_if_changed(os.path.join(root, STATE), state, day) else 0)
    return rep.finish()
