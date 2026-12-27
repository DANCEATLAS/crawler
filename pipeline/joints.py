"""Is the movement read as numbers from a film we may hold? A trial, run by hand (27 December 2026).

The owner, that day: every source about a dance joined into one source of how the dance is done, in very high confidence,
as a file the BDF can enter; "the bottleneck", "the highest priority", "the basis of our intelligence" (LEDGER.md, "The
advantage and the wall"; open item 59).

What was known. A film reader of the free kind does not see which foot moves: watched at eight frames a second on the
step's own window, two readers named the same foot on 56 of 106 counts, and half of what differed was left taken for
right (pipeline/deepwatch.py, 22 December). A reader of JOINTS does not turn a picture round in its head: it marks the
body's own left ankle and right ankle in every frame, and which foot moved is then arithmetic. Such a reader is free and
runs on an ordinary processor. It needs the film itself, so it may read only films we may hold: the films under an open
licence at the door (526 from the open media archive on that day). A film of a video service is never fetched.

The trial asks one thing before a stage is built. On a handful of such films, of dances that are taught: is a body found,
are both feet seen, and do steps counted by rule from the ankles give figures a person can set beside what the teachers
of that dance count aloud? Its answer may be no: dance archives defeat such readers by blur and by feet against a floor
of the same tone, and a reader of one body is lost among many dancers.

It is not a stage of the night: `python -m pipeline.run joints` runs it once and writes pipeline_state/joints_trial.json.
Nothing it writes enters a profile. What it measures is a candidate nobody has checked against the screen. The film's
licence and the name of who made it stay beside every number taken from it.
"""
import glob
import math
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

from . import common
from .common import Report, jload, jsave, today

FILE = os.path.join("pipeline_state", "joints_trial.json")
FILMS = 24                 # films of the trial, one for a dance (twelve at first: ten of them showed more than one body)
SECONDS = 40               # of each film
RATE = 10                  # frames a second handed to the reader
MOST_BYTES = 90_000_000    # a film larger than this is left
TALLEST = 480              # lines of the rendering asked of the archive: the reader works on a small picture
ARCHIVE = "https://commons.wikimedia.org/w/api.php"
# What the reader's own library asks of the machine, and the package that brings it. The first run of the trial (27 December) read no film:
# the night's machine has no screen and lacked these two.
SYSTEM_LIBRARIES = (("libEGL.so.1", "libegl1"), ("libGLESv2.so.2", "libgles2"))
MODELS = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task",
          "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task",
          "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task")
FILM_ENDINGS = (".webm", ".ogv", ".ogg", ".mp4", ".mov", ".mpg", ".mpeg", ".m4v")
OPEN_LICENCE = ("cc by", "cc-by", "cc0", "cc 0", "public domain", "pd-", "creativecommons.org/licenses/by", "creativecommons.org/publicdomain")
NOT_TAUGHT = ("teaching_withheld", "story_ready_teaching_withheld", "not_published", "listed")
# the reader's own numbering of the body's points (the same in every version of it)
POINTS = {"l_shoulder": 11, "r_shoulder": 12, "l_wrist": 15, "r_wrist": 16, "l_hip": 23, "r_hip": 24, "l_knee": 25, "r_knee": 26,
          "l_ankle": 27, "r_ankle": 28, "l_heel": 29, "r_heel": 30, "l_toe": 31, "r_toe": 32}
SEEN = 0.5                 # a point is seen when the reader gives it this much
MOVES, RESTS = 0.6, 0.3    # a foot moves above this many body heights a second, and rests below
TRACK_KEPT = 150           # samples of one film's joints kept whole, as the movement in numbers
LEAP = 0.5                 # of the body's own height between two samples: no dancer moves so; the film was cut or another body is read


# ------------------------------------------------------------------ which films
def open_licence(row):
    """A licence that lets anyone reuse the film, also changed: not one that forbids trade (NC) or change (ND), and not an unknown one."""
    text = (str(row.get("license") or "") + " " + str(row.get("license_url") or "")).lower()
    return any(k in text for k in OPEN_LICENCE) and not re.search(r"(?:^|[^a-z])(?:nc|nd)(?:[^a-z]|$)", text)


def chosen(root=".", films=FILMS):
    """Films of the trial: from the open media archive, under an open licence, of dances that are taught, one for a dance;
    first the dances whose count two teachers hold, so there is a figure to set beside. The same list every time."""
    index = jload(os.path.join(root, "public", "catalog", "index.json"), {}) or {}
    rows = index.get("dances") or []
    state = {r.get("slug"): r.get("state") for r in rows if isinstance(r, dict)} if isinstance(rows, list) else {s: (r or {}).get("state") for s, r in rows.items()}
    counted = (jload(os.path.join(root, "public", "catalog", "crossref.json"), {}) or {}).get("dances") or {}
    out = []
    for path in sorted(glob.glob(os.path.join(root, "public", "catalog", "d", "*.json"))):
        doc = jload(path, {}) or {}
        slug = doc.get("slug") or os.path.basename(path)[:-5]
        if state.get(slug) in NOT_TAUGHT or state.get(slug) is None:
            continue
        for row in ((doc.get("profile") or {}).get("footage") or []):
            url = str(row.get("url") or "")
            if row.get("source") == "commons" and open_licence(row) and url.split("?")[0].lower().endswith(FILM_ENDINGS) and "upload.wikimedia.org" in url:
                c = (counted.get(slug) or {}).get("counted") or {}
                out.append({"slug": slug, "dance": doc.get("name") or slug, "film": row.get("title"), "url": url, "page": row.get("source_page"),
                            "licence": row.get("license"), "by": row.get("attribution"),
                            "beside": {"teachers_count": c.get("says"), "count": c.get("count"), "held_by": c.get("held_by") or 0}})
                break
    out.sort(key=lambda f: (-(f["beside"]["held_by"] or 0), f["slug"]))
    return out[:films]


# ------------------------------------------------------------------ the arithmetic (no library, no network)
def _mid(a, b):
    return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)


def _far(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _angle(a, b, c):
    """The angle at b, in degrees."""
    v, w = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
    n = math.hypot(*v) * math.hypot(*w)
    return None if not n else math.degrees(math.acos(max(-1.0, min(1.0, (v[0] * w[0] + v[1] * w[1]) / n))))


def _median(xs):
    xs = sorted(xs)
    return None if not xs else xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2.0


def _seen(sample, *names):
    return all((sample.get(n) or (0, 0, 0))[2] >= SEEN for n in names)


def measure(samples, rate=RATE):
    """What a film's joints say, by rule. samples: [{"t": seconds, "bodies": n, "<point>": (x, y, seen)}] with x and y in
    the picture, both divided by the picture's height (x grows to the picture's right, y grows downward); a frame with no
    body has only "t". Lengths come out in the dancer's own height (shoulders to ankles), so a dancer near the camera and
    a dancer far from it give the same figures. A step is one foot's journey between two rests. "left" and "right" are the
    dancer's own, as the reader marks the body."""
    out = {"frames": len(samples), "with_a_body": sum(1 for s in samples if "l_hip" in s), "with_two_bodies": sum(1 for s in samples if (s.get("bodies") or 0) > 1),
           "cuts_or_another_body": sum(1 for s in samples if s.get("cut"))}
    feet = [s for s in samples if _seen(s, "l_ankle", "r_ankle", "l_shoulder", "r_shoulder")]
    out["with_both_feet"] = len(feet)
    height = _median([_far(_mid(s["l_shoulder"], s["r_shoulder"]), _mid(s["l_ankle"], s["r_ankle"])) for s in feet])
    if len(feet) < 2 * rate or not height or height < 0.05:
        return dict(out, read=False, why="both feet were seen in too few frames" if len(feet) < 2 * rate else "the body is too small in the picture")
    steps = []
    for side in ("l", "r"):
        # One sample that jumps and comes back is the reader's tremor, not a foot: each place is the middle one of three neighbours.
        raw = [(s["t"], s[side + "_ankle"][0], s[side + "_ankle"][1], bool(s.get("cut"))) for s in feet]
        calm = []
        for i, (t, x, y, cut) in enumerate(raw):
            near = i and i + 1 < len(raw) and not cut and not raw[i + 1][3] and t - raw[i - 1][0] <= 2.5 / rate and raw[i + 1][0] - t <= 2.5 / rate
            calm.append((t, sorted((raw[i - 1][1], x, raw[i + 1][1]))[1], sorted((raw[i - 1][2], y, raw[i + 1][2]))[1], cut) if near else (t, x, y, cut))
        run, last = [], None
        for s in calm + [None]:
            here = None if s is None else s[:3]
            if s is not None and s[3]:
                last = None                 # the film was cut here, or another body is read: what lies between is not a foot's journey
            speed = None
            if here and last and 0 < here[0] - last[0] <= 2.5 / rate:
                speed = _far(here[1:], last[1:]) / height / (here[0] - last[0])
            if speed is not None and (speed >= MOVES or (run and speed >= RESTS)):
                run.append((last, here, speed))
            else:
                if len(run) >= 2 or (run and max(r[2] for r in run) >= 2 * MOVES):
                    a, b = run[0][0], run[-1][1]
                    steps.append({"t": round((a[0] + b[0]) / 2.0, 2), "foot": "left" if side == "l" else "right",
                                  "dx": round((b[1] - a[1]) / height, 2), "dy": round((b[2] - a[2]) / height, 2), "lasts": round(b[0] - a[0], 2)})
                run = []
            last = here
    steps.sort(key=lambda x: x["t"])
    seconds = len(feet) / float(rate)
    hips = [_mid(s["l_hip"], s["r_hip"]) for s in feet if _seen(s, "l_hip", "r_hip")]
    ys = sorted(h[1] for h in hips)
    knees = [a for a in (_angle(s[k + "_hip"][:2], s[k + "_knee"][:2], s[k + "_ankle"][:2]) for s in feet for k in ("l", "r") if _seen(s, k + "_hip", k + "_knee")) if a is not None]
    arms = [s for s in feet if _seen(s, "l_wrist", "r_wrist")]
    out.update(read=True, seconds_with_both_feet=round(seconds, 1), body_height_in_the_picture=round(height, 3), steps=len(steps),
               steps_a_minute=round(len(steps) / seconds * 60.0, 1), left=sum(1 for x in steps if x["foot"] == "left"), right=sum(1 for x in steps if x["foot"] == "right"),
               feet_take_turns=round(sum(1 for a, b in zip(steps, steps[1:]) if a["foot"] != b["foot"]) / float(len(steps) - 1), 2) if len(steps) > 1 else None,
               rise_and_fall=round((ys[int(len(ys) * 0.95) - 1] - ys[int(len(ys) * 0.05)]) / height, 2) if len(ys) >= 20 else None,
               travel_across_the_picture=round((max(h[0] for h in hips) - min(h[0] for h in hips)) / height, 2) if hips else None,
               a_hand_above_its_shoulder=round(sum(1 for s in arms if s["l_wrist"][1] < s["l_shoulder"][1] or s["r_wrist"][1] < s["r_shoulder"][1]) / float(len(arms)), 2) if arms else None,
               knee_most_bent=round(sorted(knees)[int(len(knees) * 0.05)]) if knees else None, knee_usual=round(_median(knees)) if knees else None, first_steps=steps[:24])
    return out


def track(samples, keep=TRACK_KEPT):
    """The joints of one film as numbers, thinned to five a second: what a plain figure would be moved by."""
    out = []
    for s in [x for x in samples if "l_hip" in x][::2][:keep]:
        out.append({"t": s["t"], **{k: [round(s[k][0], 3), round(s[k][1], 3)] for k in POINTS if k in s and s[k][2] >= SEEN}})
    return out


def follow(bodies, wide, last):
    """The body to read in this frame. The reader names the bodies of a frame in no lasting order: read as they come, the feet of
    two dancers become one dancer's (the first run that read films, 27 December: both ankles leapt together in film after film).
    So: at the start the largest body, afterwards the one nearest to where the body read last was. bodies: for each, the reader's
    marks (each with x and y, parts of the picture's width and height); wide: the picture's width divided by its height;
    last: (where, tall) of the body read last, or None. Returns (marks, (where, tall), leapt)."""
    def place(m):
        mid = lambda a, b: ((m[POINTS[a]].x + m[POINTS[b]].x) / 2.0 * wide, (m[POINTS[a]].y + m[POINTS[b]].y) / 2.0)
        return mid("l_hip", "r_hip"), _far(mid("l_shoulder", "r_shoulder"), mid("l_ankle", "r_ankle"))
    at = [place(m) + (m,) for m in bodies]
    if last is None:
        where, tall, marks = max(at, key=lambda b: b[1])
        return marks, (where, tall), False
    where, tall, marks = min(at, key=lambda b: _far(b[0], last[0]))
    return marks, (where, tall), _far(where, last[0]) > LEAP * max(last[1], 0.05)


# ------------------------------------------------------------------ the film and the reader (network and a library: the night's machine only)
def lacking():
    """The packages of the system the reader's library asks for and this machine does not have."""
    import ctypes
    out = []
    for name, package in SYSTEM_LIBRARIES:
        try:
            ctypes.CDLL(name)
        except OSError:
            out.append(package)
    return out


def ensure():
    """The reader's library, installed for this run when the machine does not have it. Returns (cv2, mediapipe)."""
    try:
        import cv2, mediapipe          # noqa: E401
    except ImportError:
        for extra in ([], ["--break-system-packages"]):
            if subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *extra, "mediapipe", "opencv-python-headless"], capture_output=True).returncode == 0:
                break
        import cv2, mediapipe          # noqa: E401
    need = lacking()
    if need and os.environ.get("GITHUB_ACTIONS") == "true":
        # The night's machine is made anew for every run: what is put on it here is gone with the run.
        put = ["sudo", "-n", "apt-get", "install", "-y", "-qq", "--no-install-recommends", *need]
        if subprocess.run(put, capture_output=True, timeout=300).returncode != 0:
            subprocess.run(["sudo", "-n", "apt-get", "update", "-qq"], capture_output=True, timeout=300)
            subprocess.run(put, capture_output=True, timeout=300)
        need = lacking()
    if need:
        raise OSError("this machine lacks %s, which the reader's library asks for" % ", ".join(need))
    return cv2, mediapipe


def renderings(url, tallest=TALLEST):
    """The archive keeps smaller renderings of a film beside the film itself. The addresses to try, in order: the tallest rendering of
    no more than `tallest` lines, the smaller ones after it, and last the film itself. Five of the trial's first twelve films were
    larger than a run may fetch; their renderings are not."""
    name = urllib.parse.unquote(url.split("?")[0].rsplit("/", 1)[-1])
    out = []
    try:
        ask = ARCHIVE + "?" + urllib.parse.urlencode({"action": "query", "titles": "File:" + name, "prop": "videoinfo", "viprop": "derivatives",
                                                      "format": "json", "formatversion": "2"})
        pages = ((common.get_json(ask) or {}).get("query") or {}).get("pages") or []
        made = [d for d in (((pages[0] if pages else {}).get("videoinfo") or [{}])[0].get("derivatives") or [])
                if d.get("transcodekey") and str(d.get("type") or "").startswith("video/") and 0 < int(d.get("height") or 0) <= tallest
                and "upload.wikimedia.org" in str(d.get("src") or "")]
        made.sort(key=lambda d: (-int(d["height"]), 0 if "webm" in str(d.get("type")) else 1))
        out = [("%sp" % d["height"], str(d["src"])) for d in made]
    except Exception:                               # noqa: BLE001 (the archive did not answer: the film itself is tried)
        out = []
    return out + [("the film itself", url)]


def fetch(url, into, most=MOST_BYTES):
    """A file brought to this machine, never more than `most` bytes. Returns its size."""
    common.refuse_in_selftest(url)
    req = urllib.request.Request(url, headers={"User-Agent": common.UA})
    size = 0
    with urllib.request.urlopen(req, timeout=120) as r, open(into, "wb") as f:
        stated = str(getattr(r, "headers", None) and r.headers.get("Content-Length") or "")
        if stated.isdigit() and int(stated) > most:
            raise ValueError("the film is larger than %d MB" % (most // 1_000_000))
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            size += len(chunk)
            if size > most:
                raise ValueError("the film is larger than %d MB" % (most // 1_000_000))
            f.write(chunk)
    return size


def read(path, model_path, seconds=SECONDS, rate=RATE):
    """The film's joints, `rate` times a second for `seconds`, from a little after its beginning. Returns (samples, about)."""
    cv2, mp = ensure()
    from mediapipe.tasks import python as tasks
    from mediapipe.tasks.python import vision
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError("the film could not be opened")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    fps = fps if 5 <= fps <= 120 else 25.0
    total = max(0.0, cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
    long = total / fps if total else 0
    start = min(5.0, long / 10.0) if long else 0.0
    every = max(1, int(round(fps / rate)))
    reader = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=tasks.BaseOptions(model_asset_path=model_path), running_mode=vision.RunningMode.VIDEO, num_poses=2))
    followed, unseen = None, 0
    samples, n, last_ms, about = [], 0, -1, {"frames_a_second_of_the_film": round(fps, 2), "seconds_of_the_film": round(long, 1), "read_from_second": round(start, 1)}
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            at = cap.get(cv2.CAP_PROP_POS_MSEC)     # the film's own clock, where the file states it
            t = at / 1000.0 if at and at > 0 else n / fps
            n += 1
            if t < start or (n - 1) % every:
                continue
            if t > start + seconds:
                break
            h, w = frame.shape[:2]
            if max(h, w) > 720:
                k = 720.0 / max(h, w)
                frame = cv2.resize(frame, (int(w * k), int(h * k)))
                h, w = frame.shape[:2]
            last_ms = max(int(t * 1000), last_ms + 1)   # the reader refuses a clock that does not go forward
            found = reader.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), last_ms)
            bodies = getattr(found, "pose_landmarks", None) or []
            s = {"t": round(t - start, 2), "bodies": len(bodies)}
            if not bodies:
                unseen += 1
                if unseen > rate:               # a second with no body: whoever is found next is read from the start
                    followed = None
            if bodies:
                marks, followed, leapt = follow(bodies, w / float(h), followed)
                unseen = 0
                if leapt:
                    s["cut"] = True
                for name, i in POINTS.items():
                    m = marks[i]
                    seen = getattr(m, "visibility", None)
                    if seen is None:                # a version of the reader that does not say how well a point is seen
                        seen = getattr(m, "presence", None)
                    if seen is None:
                        seen = 1.0 if 0.0 <= m.x <= 1.0 and 0.0 <= m.y <= 1.0 else 0.0
                    s[name] = (m.x * w / float(h), m.y, float(seen))
            samples.append(s)
    finally:
        cap.release()
        reader.close()
    about["picture"] = [w, h] if samples else None
    # A film of 25 frames a second read every second frame is read 12.5 times a second, not 10: the arithmetic is given the true figure.
    span = samples[-1]["t"] - samples[0]["t"] if len(samples) > 1 else 0
    about["samples_a_second"] = round((len(samples) - 1) / span, 2) if span > 0 else round(fps / every, 2)
    return samples, about


def run(root=".", films=FILMS):
    rep = Report("joints")
    todo = chosen(root, films)
    rep.inc("films_chosen", len(todo))
    doc = {"what_this_is": "A trial by hand (27 December 2026): the joints of a few films under an open licence, read by an open reader on this machine, and what "
                           "they say by rule: is a body found, are both feet seen, how many steps a minute, which foot, how far. Set beside what the teachers of "
                           "the same dance count aloud. Nothing here has entered a profile and nobody has checked a figure against the screen.",
           "on": today(), "frames_a_second": RATE, "seconds_of_each_film": SECONDS, "films": [], "summary": {}}
    with tempfile.TemporaryDirectory() as tmp:
        model, why = None, None
        if todo:
            try:
                ensure()
                for i, url in enumerate(MODELS):
                    try:
                        model = os.path.join(tmp, "reader.task")
                        if fetch(url, model, 60_000_000) > 1_000_000:
                            doc["reader"] = url.rsplit("/", 1)[-1]
                            break
                        model = None
                    except Exception as e:          # noqa: BLE001 (the next address is tried, the last reason is kept)
                        model, why = None, "%s: %s" % (type(e).__name__, str(e)[:160])
            except Exception as e:                  # noqa: BLE001
                why = "%s: %s" % (type(e).__name__, str(e)[:200])
        if todo and not model:
            rep.error("the reader of joints could not be made ready: %s" % why)
        best = -9.0
        for n, film in enumerate(todo if model else []):
            row = dict(film)
            try:
                path, last = None, None
                for which, address in renderings(film["url"]):
                    path = os.path.join(tmp, "film%d%s" % (n, os.path.splitext(address.split("?")[0])[1] or ".webm"))
                    try:
                        row["bytes"], row["read_from"] = fetch(address, path), which
                        break
                    except Exception as e:          # noqa: BLE001 (the next rendering is tried)
                        path, last = None, e
                if not path:
                    raise last
                samples, about = read(path, model)
                row.update(about)
                rate = about.get("samples_a_second") or RATE
                row.update(measure(samples, rate))
                share = lambda k: row.get(k, 0) / float(max(1, row.get("frames", 1)))
                clear = share("with_both_feet") - share("with_two_bodies") - 5 * share("cuts_or_another_body")
                if row.get("read") and share("with_both_feet") >= 0.6 and clear > best:
                    # One film's joints are kept whole: the film where the feet are seen most and one dancer is alone most.
                    best = clear
                    doc["the_movement_in_numbers"] = {"dance": film["dance"], "film": film["film"], "page": film["page"], "licence": film["licence"], "by": film["by"],
                                                      "what_this_is": "the joints of this film %s times a second, each as [x, y] in the picture divided by its height: what a plain figure would be moved by" % round(rate / 2.0, 2),
                                                      "read_from": row.get("read_from"), "t_is_seconds_after_second": about.get("read_from_second"),
                                                      "the_steps_counted": row.get("first_steps"), "joints": track(samples)}
                os.remove(path)
                rep.inc("films_read")
                rep.inc("films_where_the_steps_were_counted" if row.get("read") else "films_where_the_feet_were_not_seen")
            except Exception as e:                  # noqa: BLE001 (one film that fails is written down and the next is read)
                row["error"] = "%s: %s" % (type(e).__name__, str(e)[:200])
                rep.inc("films_that_failed")
            doc["films"].append(row)
    good = [f for f in doc["films"] if f.get("read")]
    doc["summary"] = {"films": len(doc["films"]), "read": len(good), "failed": sum(1 for f in doc["films"] if f.get("error")),
                      "a_body_in_nine_frames_of_ten": sum(1 for f in doc["films"] if f.get("frames") and f.get("with_a_body", 0) >= 0.9 * f["frames"]),
                      "both_feet_in_six_frames_of_ten": sum(1 for f in doc["films"] if f.get("frames") and f.get("with_both_feet", 0) >= 0.6 * f["frames"]),
                      "more_than_one_body_seen": sum(1 for f in doc["films"] if f.get("with_two_bodies")),
                      "one_body_alone_in_nine_frames_of_ten": sum(1 for f in doc["films"] if f.get("frames") and f.get("with_two_bodies", 0) <= 0.1 * f["frames"]),
                      "steps_a_minute": sorted(f["steps_a_minute"] for f in good),
                      "feet_take_turns": sorted(f["feet_take_turns"] for f in good if f.get("feet_take_turns") is not None),
                      "one_film_kept_as_numbers": bool(doc.get("the_movement_in_numbers"))}
    os.makedirs(os.path.dirname(os.path.join(root, FILE)), exist_ok=True)
    jsave(os.path.join(root, FILE), doc)
    if doc["films"] and all(f.get("error") for f in doc["films"]):
        # A run in which no film was read is not a run that passed (the first run of 27 December was green and had read nothing).
        rep.error("no film of the trial could be read; the first reason: %s" % doc["films"][0]["error"])
    rep.note("joints trial: %d films chosen, %d read, steps counted in %d" % (len(todo), len([f for f in doc["films"] if "error" not in f]), len(good)))
    return rep.finish()
