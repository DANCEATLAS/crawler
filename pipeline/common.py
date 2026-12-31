"""Shared helpers for the Dancing Atlas pipeline (stdlib only).

Everything network-related lives here: HTTP with retries, the Supabase REST
client, the LLM clients (OpenAI / Gemini) and the run report.  Secrets are
read from the environment only; nothing is ever written to disk.
"""
import os, re, sys, json, time, unicodedata, urllib.parse, urllib.request, urllib.error, base64, hashlib
from datetime import datetime, timezone

PIPELINE_VERSION = "v3.3"   # bump when QC gates change: every researched record is then re-judged with the new gates
UA = "DancingAtlasPipeline/3.0 (https://github.com/DANCEATLAS/crawler; research pipeline)"
STATE_DIR = os.environ.get("PIPELINE_STATE_DIR", "pipeline_state")
os.makedirs(STATE_DIR, exist_ok=True)

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")

def log(*a):
    print(*a, flush=True)

def warn(*a):
    print("WARN", *a, file=sys.stderr, flush=True)

# ----------------------------------------------------------------- text utils
def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if unicodedata.category(c) != "Mn")

def norm(s):
    """lowercase, accent-free, alphanumeric words joined by single spaces."""
    s = strip_accents(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()

def slugify(s, maxlen=60):
    s = norm(s).replace(" ", "-")
    return s[:maxlen].strip("-")

def words(s):
    return norm(s).split()

def similarity(a, b):
    import difflib
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()

def sha1(s):
    return hashlib.sha1(str(s).encode("utf-8")).hexdigest()[:12]

# ----------------------------------------------------------------- json files
def jload(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except Exception as e:
        warn("jload failed", path, e)
        return default

def jsave(path, obj):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=False)
    os.replace(tmp, path)

def state_path(name):
    return os.path.join(STATE_DIR, name)

def load_state(name, default):
    return jload(state_path(name), default)

def save_state(name, obj):
    jsave(state_path(name), obj)

# ----------------------------------------------------------------- HTTP
class HttpError(Exception):
    def __init__(self, code, body, url, full=None):
        short = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body or "")).strip()[:160]
        safe_url = urllib.parse.urlsplit(url)._replace(query="", fragment="").geturl()
        super().__init__(f"HTTP {code} {safe_url} :: {short}")
        self.code, self.body, self.url = code, body, url
        self.full = body if full is None else full   # a longer copy of the answer, for the run record only (see quota_said)

def quota_said(text):
    """What a 429 says about itself, for the run record: the name and limit of each quota it names, and the wait it asks for.
    Only names, digits and a duration leave this function: nothing else of the provider's answer is written anywhere."""
    names, wait = [], ""
    try:
        for d in (json.loads(text).get("error") or {}).get("details") or []:
            for v in d.get("violations") or []:
                name = re.sub(r"[^\w.\-]", "", str(v.get("quotaId") or str(v.get("quotaMetric") or "").rsplit("/", 1)[-1]))[:80]
                limit = re.sub(r"\D", "", str(v.get("quotaValue") or ""))[:12]
                if name:
                    names.append(name + (f" limit {limit}" if limit else ""))
            wait = wait or str(d.get("retryDelay") or "")
    except Exception:
        pass   # an answer cut short is not JSON: read it as text
    if not names:
        names = re.findall(r'"quotaId":\s*"([\w.\-]{1,80})"', text, re.I)
    if not names:
        names = [f"{m.rsplit('/', 1)[-1][:80]} limit {n}" for m, n in re.findall(r"metric:\s*([\w./\-]+),\s*limit:\s*(\d{1,12})", text, re.I)]
    if not wait:
        m = re.search(r'"retryDelay":\s*"([\d.]+s?)', text, re.I) or re.search(r"retry in ([\d.]+\s*s)", text, re.I)
        wait = m.group(1) if m else ""
    wait = re.sub(r"[^\d.s]", "", wait)[:8]
    return ", ".join(dict.fromkeys(names))[:200] + (f"{', ' if names else ''}retry in {wait}" if wait else "")

SELFTEST_REACHED = []   # the hosts a test reached with no stand-in (23 December 2026); the self-test fails when this is not empty
_URLOPEN = urllib.request.urlopen


def refuse_in_selftest(url):
    """The night's first step reaches no network. A test that forgot a stand-in passes where there is no network and can fail on the
    night's machine, where the service answers; a failing self-test stops the whole night. Found on 23 December 2026, the day an index
    of studies was added: two older tests reached for it. Under the self-test a request that would really leave the machine (the
    opener is the real one, not a test's stand-in) is refused here and its host is named; pipeline/selftest.py fails on the name."""
    if os.environ.get("DA_SELFTEST") and urllib.request.urlopen is _URLOPEN:
        host = urllib.parse.urlsplit(url).netloc
        SELFTEST_REACHED.append(host)
        raise OSError("the self-test reached %s with no stand-in" % host)


def http(url, method="GET", data=None, headers=None, timeout=60, retries=3, json_body=None, ok=(200, 201, 202, 204, 206)):
    """Minimal HTTP client with retries on 429/5xx. Returns (status, body_text, headers)."""
    refuse_in_selftest(url)
    h = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        h.update(headers)
    body = None
    if json_body is not None:
        body = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
        h.setdefault("Content-Type", "application/json")
    elif data is not None:
        body = data if isinstance(data, bytes) else str(data).encode("utf-8")
    last = None
    wikimedia = any(x in url for x in ("wikipedia.org", "wikimedia.org", "wikidata.org"))
    if wikimedia:
        retries = max(retries, 5)  # Wikimedia throttles cloud runners with 429/503 bursts; wait them out politely
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=body, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                txt = raw.decode("utf-8", "replace") if raw else ""
                return r.status, txt, dict(r.headers)
        except urllib.error.HTTPError as e:
            txt = ""
            try:
                txt = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            last = HttpError(e.code, txt[:400], url, txt[:6000])
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                ra = e.headers.get("Retry-After") if e.headers else None
                wait = float(ra) if (ra and ra.isdigit()) else ((5.0 * (2 ** attempt)) if wikimedia else 2.0 * (attempt + 1))
                time.sleep(min(90, wait))
                continue
            raise last
        except Exception as e:  # network blips
            last = e
            if attempt < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise last

def get_json(url, headers=None, timeout=60, retries=3):
    st, txt, _ = http(url, headers=headers, timeout=timeout, retries=retries)
    return json.loads(txt) if txt else None

def get_bytes(url, headers=None, timeout=60):
    refuse_in_selftest(url)
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", "")

# ----------------------------------------------------------------- Supabase REST
class Supabase:
    """Tiny PostgREST client. Uses the service key from the environment (GitHub secret)."""
    def __init__(self):
        self.url = os.environ.get("SUPABASE_URL", "").rstrip("/")
        self.key = os.environ.get("SUPABASE_SERVICE_KEY", "")
        self.enabled = bool(self.url and self.key)
        self._columns = None

    def _h(self, extra=None):
        h = {"apikey": self.key, "Authorization": "Bearer " + self.key}
        if extra:
            h.update(extra)
        return h

    def rest(self, path, params=None):
        u = self.url + "/rest/v1/" + path.lstrip("/")
        if params:
            u += ("&" if "?" in u else "?") + urllib.parse.urlencode(params, safe=",.*()=:")
        return u

    def select(self, table, select="*", filters=None, order=None, limit=None, page=1000):
        """Return all rows (paginated)."""
        if not self.enabled:
            return []
        rows, offset = [], 0
        while True:
            params = {"select": select, "limit": str(page if limit is None else min(page, limit - len(rows))), "offset": str(offset)}
            if order:
                params["order"] = order
            u = self.rest(table, params)
            if filters:
                u += "&" + "&".join(filters)
            st, txt, _ = http(u, headers=self._h())
            batch = json.loads(txt) if txt else []
            rows.extend(batch)
            if len(batch) < page or (limit is not None and len(rows) >= limit):
                break
            offset += page
        return rows

    def columns(self, table):
        """Column names from the OpenAPI spec (cached)."""
        if self._columns is None:
            self._columns = {}
            if self.enabled:
                try:
                    st, txt, _ = http(self.url + "/rest/v1/", headers=self._h())
                    spec = json.loads(txt)
                    for name, d in (spec.get("definitions") or {}).items():
                        self._columns[name] = {k: (v.get("format") or v.get("type") or "") for k, v in (d.get("properties") or {}).items()}
                except Exception as e:
                    warn("openapi fetch failed", e)
        return self._columns.get(table, {})

    def safe_select(self, table, wanted):
        """Comma list of the wanted columns that exist (all of them when the schema is unknown)."""
        cols = self.columns(table)
        want = [c.strip() for c in wanted.split(",") if c.strip()]
        return ",".join([c for c in want if (not cols or c in cols)]) or "*"

    def filter_columns(self, table, row):
        cols = self.columns(table)
        if not cols:
            return dict(row)
        return {k: v for k, v in row.items() if k in cols}

    def upsert(self, table, rows, on_conflict="slug", chunk=200):
        if not self.enabled or not rows:
            return 0
        n = 0
        for i in range(0, len(rows), chunk):
            batch = [self.filter_columns(table, r) for r in rows[i:i + chunk]]
            u = self.rest(table, {"on_conflict": on_conflict})
            http(u, method="POST", json_body=batch, headers=self._h({"Prefer": "resolution=merge-duplicates,return=minimal"}))
            n += len(batch)
        return n

    def insert(self, table, rows, chunk=200, ignore_duplicates=False):
        if not self.enabled or not rows:
            return 0
        n = 0
        prefer = "return=minimal" + (",resolution=ignore-duplicates" if ignore_duplicates else "")
        for i in range(0, len(rows), chunk):
            batch = [self.filter_columns(table, r) for r in rows[i:i + chunk]]
            http(self.rest(table), method="POST", json_body=batch, headers=self._h({"Prefer": prefer}))
            n += len(batch)
        return n

    def patch(self, table, match, payload):
        """match: dict of eq filters. Returns number of rows updated."""
        if not self.enabled:
            return 0
        payload = self.filter_columns(table, payload)
        if not payload:
            return 0
        u = self.rest(table) + "?" + "&".join(f"{k}=eq.{urllib.parse.quote(str(v))}" for k, v in match.items())
        st, txt, _ = http(u, method="PATCH", json_body=payload, headers=self._h({"Prefer": "return=representation"}))
        try:
            return len(json.loads(txt))
        except Exception:
            return 0

    def rpc(self, fn, args=None):
        st, txt, _ = http(self.rest("rpc/" + fn), method="POST", json_body=args or {}, headers=self._h())
        return json.loads(txt) if txt else None

# ----------------------------------------------------------------- LLM clients
class LLM:
    """JSON model calls require the repository spending policy; no automatic upgrades."""
    GEMINI_SKIP = ("image", "tts", "live", "audio", "embedding", "thinking", "exp", "dialog", "computer-use", "robotics",
                   "deep-research", "veo", "imagen", "learnlm", "gemma", "aqa", "nano", "vision", "8b")

    def __init__(self):
        from .spending import allowance
        self.allowance = allowance()
        self.openai_key = os.environ.get("OPENAI_API_KEY", "").strip() if self.allowance.permitted("openai") else ""
        self.gemini_key = os.environ.get("GEMINI_API_KEY", "").strip() if self.allowance.permitted("gemini") else ""
        self.cfg_openai = [m.strip() for m in os.environ.get("OPENAI_MODELS", "").split(",") if m.strip()]
        self.cfg_openai_strong = [m.strip() for m in os.environ.get("OPENAI_STRONG_MODELS", "").split(",") if m.strip()]
        self.cfg_gemini = [m.strip() for m in os.environ.get("GEMINI_MODELS", "").split(",") if m.strip()]
        self.cfg_gemini_strong = [m.strip() for m in os.environ.get("GEMINI_STRONG_MODELS", "").split(",") if m.strip()]
        self._gemini_avail = None
        self._openai_avail = None
        self._list_tries, self._lane_logged, self._last_call, self._rest = 0, False, {}, {}
        self.dead = set()
        self.last_model = None      # the model that answered the last question (None when nobody did)
        self.waited = 0.0          # seconds THIS stage has waited: its own share of the night's waiting (see _may_wait)
        self.unserved = 0          # questions that ended with no answer of any kind from any model (overloaded, limited, spent,
                                   # unreachable, nobody to ask): the provider's side. An unusable answer is the question's side.
        self.strikes = {}          # model -> consecutive timeouts / dropped connections; MAX_STRIKES in a row rest the model
        self._busy, self._unusable = {}, {}   # model -> consecutive "overloaded" answers / consecutive unusable answers
        self.why = {}              # what went wrong this stage, by kind — written into the run record (no log reading needed)
        self.spent = []            # (model, what the 429 said, was it a video question) for every question refused for quota this stage
        self.answered = {}         # model -> questions it answered this stage. Each cheap model answers 500 a day and a reading by two
                                   # needs both: until 21 December 2026 no record said how a night's questions fall between them.
        self.MAX_STRIKES = int(os.environ.get("LLM_MAX_STRIKES", "2"))
        self.timeout_fast = int(os.environ.get("LLM_TIMEOUT_FAST", "120"))
        self.timeout_strong = int(os.environ.get("LLM_TIMEOUT_STRONG", "420"))
        self.think_fast = int(os.environ.get("GEMINI_THINKING_FAST", "0"))        # judge / classification calls: no thinking
        self.think_strong = int(os.environ.get("GEMINI_THINKING_STRONG", "2048"))  # research composer: bounded thinking
        self.no_thinking_cfg = set()
        self.calls = 0             # attempts (every model tried counts)
        self.failures = 0          # failed attempts (a fallback that then succeeded still counts here)
        self.requests = 0          # questions asked
        self.unanswered = 0        # questions no model could answer — the outcome the health stage tunes on
        self.dry = os.environ.get("PIPELINE_DRY_RUN") == "1"

    @property
    def enabled(self):
        return bool(self.openai_key or self.gemini_key) and not self.dry

    # ---- model discovery
    @staticmethod
    def _ver(name):
        m = re.search(r"-(\d+)(?:\.(\d+))?-", name + "-")
        return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)

    def _gemini_free_lane(self):
        """Policy schema 2: read the provider's model list (no generation call) and keep only the allowed free-tier
        families — stable before preview, newest first, a few per family — so a retired model name never stops the run."""
        fams = self.allowance.families("gemini")
        if not fams or not self.gemini_key:
            return {}
        if not self._gemini_avail and self._list_tries < 3:
            self._list_tries += 1
            try:
                j = get_json("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000&key=" + urllib.parse.quote(self.gemini_key), timeout=60, retries=2)
                self._gemini_avail = [(m.get("name") or "").replace("models/", "") for m in (j or {}).get("models") or []
                                      if "generateContent" in (m.get("supportedGenerationMethods") or [])]
            except Exception as e:
                warn("gemini model list failed:", str(e)[:120])
        from .spending import family_of
        per = int(os.environ.get("GEMINI_MODELS_PER_FAMILY", "6"))   # some listed models have no free quota: each costs one refused call a run
        out = {}
        for fam in fams:
            names = [n for n in (self._gemini_avail or []) if family_of(n) == fam]
            names.sort(key=lambda n: (("preview" in n) or bool(re.search(r"-\d{2}-\d{2,4}$", n)), len(n)))
            best = {}   # one name per version: an alias and its dated twin share one day quota
            for n in names:
                best.setdefault(self._ver(n), n)
            out[fam] = [best[v] for v in sorted(best, reverse=True)[:per]]
        if out and not self._lane_logged:
            self._lane_logged = True
            log("gemini free lane:", json.dumps(out))
        return out

    def gemini_models(self, strong=False):
        lane = self._gemini_free_lane()
        # the composer (strong) gets the scarce flash quota first; judges and classifiers start on flash-lite so they do not burn it
        order = ("flash", "flash-lite") if strong else ("flash-lite", "flash")
        names = self.allowance.models("gemini") + [m for fam in order for m in lane.get(fam, [])]
        return [m for m in dict.fromkeys(names) if m not in self.dead]

    def pointing_models(self):
        """The provider's models made for pointing at places in a picture (30 December 2026), when the guard of spending lists their family.
        They stand in no question's ordinary order: a question reaches them only with prefer="pointing" (the trial of points)."""
        from .spending import POINTING
        return [m for m in self._gemini_free_lane().get(POINTING, []) if m not in self.dead]

    def _pace(self, model):
        """Stay under the free tier's per-minute limits (flash 5 a minute, flash-lite 15) instead of collecting 429s."""
        from .spending import family_of
        gap = {"flash": 12.5, "flash-lite": 4.2, "robotics-er": 12.5}.get(family_of(model), 0)
        wait = self._last_call.get(model, 0) + gap - time.time()
        if 0 < wait <= 15:
            time.sleep(wait)
        self._last_call[model] = time.time()

    def openai_models(self, strong=False):
        return [m for m in self.allowance.models("openai") if m not in self.dead]

    def _model_http(self, provider, model, token_key, settings, url, **kwargs):
        from .spending import SpendingBlocked
        if self.dry:
            raise SpendingBlocked("Dry run blocks model requests")
        settings[token_key] = self.allowance.reserve(provider, model, settings[token_key])
        if provider == "gemini":
            self._pace(model)
        self.calls += 1
        return http(url, retries=0, **kwargs)

    # ---- providers
    def _openai(self, model, system, user, temperature=0.2, max_tokens=4000, image_b64=None, timeout=240):
        content = [{"type": "text", "text": user}]
        if image_b64:
            content.append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image_b64, "detail": "low"}})
        body = {"model": model, "temperature": temperature, "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
        try:
            st, txt, _ = self._model_http("openai", model, "max_tokens", body, "https://api.openai.com/v1/chat/completions", method="POST", json_body=body,
                              headers={"Authorization": "Bearer " + self.openai_key}, timeout=timeout)
        except HttpError as e:
            if e.code == 400 and ("max_tokens" in e.body or "temperature" in e.body):
                body.pop("max_tokens", None); body.pop("temperature", None); body["max_completion_tokens"] = max_tokens
                st, txt, _ = self._model_http("openai", model, "max_completion_tokens", body, "https://api.openai.com/v1/chat/completions", method="POST", json_body=body,
                                  headers={"Authorization": "Bearer " + self.openai_key}, timeout=timeout)
            else:
                raise
        j = json.loads(txt)
        return j["choices"][0]["message"]["content"]

    def _gemini(self, model, system, user, temperature=0.2, max_tokens=4000, image_b64=None, timeout=300, strong=False, video_url=None, video_seconds=480, video_start=0,
                video_fps=None, video_detail=False, video_itself=False):
        parts = [{"text": user}]
        if image_b64:
            # the picture's kind is told from its first bytes: a PNG or WebP sent under the name of a JPEG is not always read
            kind = "image/png" if image_b64.startswith("iVBORw0K") else "image/webp" if image_b64.startswith("UklGR") else "image/jpeg"
            parts.append({"inline_data": {"mime_type": kind, "data": image_b64}})
        if video_url:
            # a public YouTube URL is read by Gemini itself (nothing is downloaded here); video_seconds of it from video_start, low resolution.
            # 21 December 2026: the service shows a model ONE frame a second unless told otherwise, and at low resolution a frame is 66 tokens.
            # A step is hardly on such a film. video_fps asks for more frames a second and video_detail for the full frame (258 tokens):
            # for a short window only, since every frame is paid for in tokens (pipeline/deepwatch.py)
            meta = {"start_offset": f"{int(video_start)}s", "end_offset": f"{int(video_start) + int(video_seconds)}s"}
            if video_fps:
                meta["fps"] = float(video_fps)
            if video_itself:
                # 27 December 2026: the service's other way of watching, in which the model moves along the film itself and chooses its frames
                # and their detail. It is asked for on the film's own part, beside the address; a window and a frame rate cannot be asked with it.
                # The first time it was asked (27 December) the service refused the request and said why: "mime_type must be set when media_processing is specified".
                parts.append({"file_data": {"file_uri": video_url, "mime_type": "video/mp4"}, "media_processing": "AGENTIC"})
            else:
                parts.append({"file_data": {"file_uri": video_url}, "video_metadata": meta})
        gen = {"temperature": temperature, "maxOutputTokens": max_tokens, "responseMimeType": "application/json"}
        if video_url and not video_detail and not video_itself:
            gen["mediaResolution"] = "MEDIA_RESOLUTION_LOW"
        # Bound the "thinking" phase: unbounded thinking is what made 12-item judge calls exceed the socket timeout.
        # Models that reject the field (or a zero budget) are remembered and called without it.
        if model not in self.no_thinking_cfg:
            gen["thinkingConfig"] = {"thinkingBudget": self.think_strong if strong else self.think_fast}
        body = {"system_instruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": parts}], "generationConfig": gen}
        u = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(self.gemini_key)}"
        try:
            st, txt, _ = self._model_http("gemini", model, "maxOutputTokens", gen, u, method="POST", json_body=body, timeout=timeout)
        except HttpError as e:
            if e.code == 400 and "thinkingConfig" in gen:  # e.g. flash-lite answers a bare "invalid argument" for thinkingBudget
                warn(f"llm gemini/{model}: 400 with thinkingConfig, retrying without it")
                self.no_thinking_cfg.add(model)
                gen.pop("thinkingConfig", None)
                st, txt, _ = self._model_http("gemini", model, "maxOutputTokens", gen, u, method="POST", json_body=body, timeout=timeout)
            else:
                raise
        j = json.loads(txt)
        cand = (j.get("candidates") or [{}])[0]
        texts = [p.get("text") for p in ((cand.get("content") or {}).get("parts") or []) if p.get("text") and not p.get("thought")]
        if not texts:
            raise RuntimeError(f"gemini empty answer (finishReason={cand.get('finishReason')}, block={(j.get('promptFeedback') or {}).get('blockReason')})")
        return "".join(texts)

    @staticmethod
    def parse_json(txt):
        """Tolerant JSON: code fences, text around the object, trailing commas, // comments."""
        t = (txt or "").strip()
        if t.startswith("```"):
            t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S).strip()
        for attempt in range(4):
            try:
                return json.loads(t)
            except Exception:
                pass
            if attempt == 0:
                a, b = t.find("{"), t.rfind("}")
                if a >= 0 and b > a:
                    t = t[a:b + 1]
            elif attempt == 1:
                t = re.sub(r",\s*([}\]])", r"\1", t)
            elif attempt == 2:
                t = LLM._strip_comments(t)
                t = re.sub(r",\s*([}\]])", r"\1", t)
        return json.loads(t)  # raises with the real error

    @staticmethod
    def _strip_comments(t):
        """Drop // comments that sit outside string literals (keeps URLs inside strings intact)."""
        out, i, n, in_str, esc = [], 0, len(t), False, False
        while i < n:
            c = t[i]
            if in_str:
                out.append(c)
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True; out.append(c)
                elif c == "/" and i + 1 < n and t[i + 1] == "/":
                    while i < n and t[i] != "\n":
                        i += 1
                    continue
                else:
                    out.append(c)
            i += 1
        return "".join(out)

    WAITED = 0.0   # seconds this PROCESS has spent waiting for a resting model, all stages together
    SPENT_UNTIL = {}   # model -> when its DAY quota comes back, as the provider said: the later stages of a night do not ask it again

    def _may_wait(self, wait):
        """A wait is taken only while two budgets hold: the night's (LLM_WAIT_BUDGET_SECONDS, all stages together) and this
        stage's own share of it (LLM_WAIT_STAGE_SECONDS). On the night of 23 November 2026 the provider was overloaded for
        hours: the research stage alone waited 2,346 of the night's 2,400 seconds, and the judge, both video studies and
        the mentor's looks then found nobody to ask and no waiting left (59 of 221 questions went unanswered). Five stages ask
        many questions (research, the judge, the hero check, the mentor's study, the lesson study): twelve minutes each is
        the night's hour, so the last of them is not left without its share."""
        return (LLM.WAITED + wait <= float(os.environ.get("LLM_WAIT_BUDGET_SECONDS", "1800"))
                and self.waited + wait <= float(os.environ.get("LLM_WAIT_STAGE_SECONDS", "720")))

    def _note_wait(self, wait):
        LLM.WAITED += wait
        self.waited += wait
        self._why("waited_seconds", int(wait))

    def _why(self, kind, n=1):
        self.why[kind] = self.why.get(kind, 0) + n

    def _strike(self, model):
        """A timeout, a dropped connection or an unexpected HTTP answer. Two in a row rest the model for ten minutes.
        (It used to be retired for the whole run: on a night with one or two usable models that emptied the lane.)"""
        self.failures += 1
        self.strikes[model] = self.strikes.get(model, 0) + 1
        if self.strikes[model] >= self.MAX_STRIKES:
            self.strikes[model] = 0
            self._rest[model] = time.time() + int(os.environ.get("LLM_STRIKE_REST_SECONDS", "600"))
            warn(f"llm: {model} rests after {self.MAX_STRIKES} failures in a row")

    def _wait_for_rested(self, order):
        """Every usable model is resting (overloaded or rate limited). Wait for the first one to come back instead of
        dropping the question. Bounded twice: one wait is at most LLM_WAIT_MAX_SECONDS, and the whole process waits at
        most LLM_WAIT_BUDGET_SECONDS, of which one stage takes at most LLM_WAIT_STAGE_SECONDS, so an outage costs minutes,
        never the run, and one stage cannot use up the waiting of the stages after it."""
        now = time.time()
        wakes = [self._rest[m] for p, m in order if m not in self.dead and self.allowance.permitted(p) and self._rest.get(m, 0) > now]
        if not wakes:
            return False
        wait = min(wakes) - now + 1
        if wait > float(os.environ.get("LLM_WAIT_MAX_SECONDS", "330")) or not self._may_wait(wait):
            return False
        self._note_wait(wait)
        log(f"llm: every usable model is resting; waiting {wait:.0f}s ({self.waited:.0f}s this stage, {LLM.WAITED:.0f}s this run)")
        time.sleep(wait)
        return True

    def _order(self, strong=False, video=False, prefer=None, avoid=None):
        order = []
        if self.gemini_key:
            order += [("gemini", m) for m in self.gemini_models(strong)]
        if self.openai_key and not video:
            order += [("openai", m) for m in self.openai_models(strong)]
        if prefer == "openai":
            order = [o for o in order if o[0] == "openai"] + [o for o in order if o[0] != "openai"]
        if prefer == "pointing":                     # this question is for the models made for pointing and for no other
            order = [("gemini", m) for m in self.pointing_models()] if self.gemini_key else []
        return [o for o in order if o[1] not in (avoid or ())]

    def askable(self, strong=False, video=False, avoid=None):
        """The models a question could go to now: not retired for the run, not resting, permitted. A second reading that
        must come from another model is asked only when this is not empty, so a missing second reader is not a lost question."""
        if not self.enabled:
            return []
        self.dead.update(m for m, back in LLM.SPENT_UNTIL.items() if back > time.time())
        return [m for p, m in self._order(strong, video, avoid=avoid)
                if m not in self.dead and self._rest.get(m, 0) <= time.time() and self.allowance.permitted(p)]

    def alive(self, strong=False, video=False, avoid=None):
        """The models a question could still go to in this run: the resting ones too, the retired ones not."""
        if not self.enabled:
            return []
        self.dead.update(m for m, back in LLM.SPENT_UNTIL.items() if back > time.time())
        return [m for p, m in self._order(strong, video, avoid=avoid) if m not in self.dead and self.allowance.permitted(p)]

    def wait_until_askable(self, strong=False, video=False, avoid=None):
        """The models a question could go to now, after waiting for one that only rests (the bounded wait of json itself).
        16 December 2026: a second reader that rested for a minute was taken for a missing one, and 6 of 15 stretches of the
        first reading of lessons made for a kind of person were lost after their first question had been asked."""
        able = self.askable(strong, video, avoid)
        if able or not self.enabled:
            return able
        if self._wait_for_rested(self._order(strong, video, avoid=avoid)):
            return self.askable(strong, video, avoid)
        return []

    def json(self, system, user, strong=False, temperature=0.2, max_tokens=4000, image_b64=None, prefer=None, video_url=None, video_seconds=480,
             video_start=0, avoid=None, video_fps=None, video_detail=False):
        """Return parsed JSON from the first provider/model that works. None if all fail.
        video_url: a public YouTube URL to be watched (Gemini only; OpenAI models are skipped for that call); video_seconds of
        it are supplied, from video_start. avoid: models this question must not go to (a second, independent reading).
        The model that answered is left in self.last_model."""
        self.last_model = None
        if not self.enabled:
            return None
        from .spending import SpendingBlocked
        order = self._order(strong, bool(video_url), prefer, avoid)
        if avoid and not order:
            return None          # nobody else to ask: not a question that went unanswered
        self.requests += 1
        system = system + "\nRespond with a single JSON object only."
        timeout = self.timeout_strong if strong else self.timeout_fast
        # a model whose day quota an earlier stage of this night found spent is not asked again (it cost one refused call a stage)
        self.dead.update(m for m, back in LLM.SPENT_UNTIL.items() if back > time.time())
        # The first full night on the free lane (16 Nov 2026) left 71 of 312 questions unanswered: one model carried most
        # of the work, answered "overloaded" now and then, and every question that arrived while it rested was dropped at
        # once; one unreadable video also put a strike on every model in a row. So: a question waits for a resting model
        # (bounded), and an answer nobody can use is the question's fault, not the model's.
        bad, bad_limit, tried = 0, (2 if video_url else 3), 0
        for _round in range(3):   # at most two waits per question
            for prov, model in order:
                if model in self.dead or self._rest.get(model, 0) > time.time() or not self.allowance.permitted(prov):
                    continue
                tried += 1
                for attempt in (0, 1):
                    try:
                        t0 = time.time()
                        txt = (self._openai(model, system, user, temperature, max_tokens, image_b64, timeout) if prov == "openai"
                               else self._gemini(model, system, user, temperature, max_tokens, image_b64, timeout, strong, video_url, video_seconds,
                                                 **dict({"video_start": video_start} if video_start else {},
                                                        **({"video_fps": video_fps, "video_detail": video_detail} if (video_fps or video_detail) else {}))))
                        out = self.parse_json(txt)
                        self.strikes[model] = self._busy[model] = self._unusable[model] = 0
                        self.last_model = model
                        self.answered[model] = self.answered.get(model, 0) + 1
                        return out
                    except SpendingBlocked:
                        self.unanswered += 1
                        return None
                    except HttpError as e:
                        low = (e.body or "").lower()
                        short = re.sub(r"\s+", " ", e.body or "")[:200]
                        if e.code == 429:
                            # A quota refused the question. Which kind is read from the longer copy of the answer: Gemini's message
                            # runs past 400 characters before it names the quota and the wait, so until 23 November 2026 this rule
                            # never saw either and took every 429 for a spent day. The run record of that day showed two kinds:
                            #   a limit by the DAY ("GenerateRequestsPerDayPerProjectPerModel-FreeTier", 20 requests for each flash
                            #   model, retry in five hours): gone for the run, the model is retired and the next has its own quota;
                            #   a limit by the MINUTE ("GenerateContentInputTokensPerModelPerMinute-FreeTier", 250,000 tokens for
                            #   flash-lite, retry in 11 seconds): wait as long as it asks, once, and ask the same model again.
                            low = (getattr(e, "full", None) or e.body or "").lower()
                            m = re.search(r'"retrydelay":\s*"(\d+)', low) or re.search(r"retry in (\d+)", low)
                            delay = int(m.group(1)) if m else 0
                            said = quota_said(getattr(e, "full", None) or e.body or "")
                            per_minute = "perminute" in low or "per_minute" in low
                            self.spent.append((model, said, bool(video_url)))   # for the run record: which model, which quota, what kind of question
                            if "perday" in low or "per_day" in low or "insufficient_quota" in low or ("billing" in low and not delay and not per_minute):
                                self.dead.add(model); self.failures += 1; self._why("day_quota_used_up")
                                if delay:   # the provider said when the day's quota comes back: no later stage of this night asks before then
                                    LLM.SPENT_UNTIL[model] = time.time() + delay
                                if prov == "openai":   # one account-wide balance; a Gemini free-tier day quota belongs to ONE model
                                    self.allowance.stopped.add(prov)
                                warn(f"llm {prov}/{model}: quota exhausted, retired for this run ({said or 'no quota named'}): {short[:120]}")
                                break
                            wait = min(delay + 2, 60) if delay else 20
                            if attempt == 0 and self._may_wait(wait):
                                # the same budgets as the wait for resting models: the night's, and this stage's share of it
                                self._note_wait(wait)
                                warn(f"llm {prov}/{model}: limited by the minute ({said or 'no quota named'}), waiting {wait}s and asking once more")
                                time.sleep(wait)
                                continue
                            # still limited after the wait, or the night's waiting is used up: a short rest, the question moves to the next model
                            self._rest[model] = time.time() + min(max(delay, 30), 120)
                            self.failures += 1; self._why("rate_limited")
                        elif e.code in (500, 502, 503, 504):
                            # the provider is overloaded ("high demand"): a short rest that doubles while it stays overloaded
                            # (45 s, 90 s … at most LLM_REST_SECONDS); a spike lasts seconds to minutes, not the whole run
                            n = self._busy[model] = self._busy.get(model, 0) + 1
                            first = int(os.environ.get("LLM_REST_FIRST_SECONDS", "45"))
                            self._rest[model] = time.time() + min(int(os.environ.get("LLM_REST_SECONDS", "300")), first * 2 ** (n - 1))
                            self.failures += 1; self._why("overloaded")
                        elif e.code == 404 or (e.code == 400 and ("not found" in low or "no longer available" in low or "not supported" in low)):
                            self.dead.add(model)  # missing model: never again this run
                            self.failures += 1; self._why("model_gone")
                        elif e.code in (401, 403):
                            self.dead.add(model)  # the key is refused for this model: asking again cannot help
                            self.failures += 1; self._why("key_refused")
                        else:
                            self._strike(model); self._why("http_other")
                        warn(f"llm {prov}/{model} http {e.code} after {time.time() - t0:.0f}s: {short}")
                        break
                    except (RuntimeError, ValueError) as e:
                        # the model answered with nothing usable (empty or blocked answer, broken JSON). Usually the question:
                        # a private video is unreadable for every model. No strike; after bad_limit such answers the question is dropped.
                        bad += 1; self.failures += 1; self._why("unusable_answer")
                        n = self._unusable[model] = self._unusable.get(model, 0) + 1
                        if n >= 4:   # four in a row from one model: it is the model after all — rest it
                            self._unusable[model] = 0
                            self._rest[model] = time.time() + int(os.environ.get("LLM_STRIKE_REST_SECONDS", "600"))
                        warn(f"llm {prov}/{model} unusable answer after {time.time() - t0:.0f}s: {type(e).__name__}" + (f" {str(e)[:90]}" if type(e) is RuntimeError else ""))
                        break
                    except Exception as e:
                        self._strike(model); self._why("timeout_or_network")
                        warn(f"llm {prov}/{model} failed after {time.time() - t0:.0f}s: {type(e).__name__}")
                        break
                if bad >= bad_limit:
                    break
            if bad >= bad_limit or _round == 2 or not self._wait_for_rested(order):   # no wait after the last round
                break
        if not tried:
            self._why("no_model_available")
        if not bad:   # no model gave any answer at all: what failed is the provider's night, not this question
            self.unserved += 1
        self.unanswered += 1
        return None

    def record(self, rep):
        """Write this LLM's counters into a stage Report (attempts, failed attempts, questions, unanswered questions)."""
        rep.inc("llm_calls", self.calls); rep.inc("llm_failures", self.failures)
        rep.inc("llm_requests", self.requests); rep.inc("llm_unanswered", self.unanswered)
        if self.unserved:   # of the unanswered: those no model answered at all (the rest got answers nobody could use)
            rep.inc("llm_unserved", self.unserved)
        if self.why:
            rep.note("model trouble: " + ", ".join(f"{k} {v}" for k, v in sorted(self.why.items(), key=lambda kv: -kv[1])))
        if self.spent:   # which model, which quota, what kind of question: the night of 21 November 2026 could not be read without the log
            seen = {}
            for key in self.spent:
                seen[key] = seen.get(key, 0) + 1
            rep.note("refused for quota: " + "; ".join(f"{m} ({q or 'no quota named'}{', on a video question' if v else ''}){f' x{n}' if n > 1 else ''}"
                                                       for (m, q, v), n in list(seen.items())[:10]))
        if self.answered:   # who answered: the last note, so that what went wrong is read first
            rep.note("answered by: " + ", ".join(f"{m} {n}" for m, n in sorted(self.answered.items(), key=lambda kv: (-kv[1], kv[0]))))

# ----------------------------------------------------------------- run report
class Report:
    HOLD = None    # a list while the night takes further turns of its stages (pipeline/again.py): a turn's record is handed to the round, which folds it into its
                   # own, and is not written beside the stage's record of the night. Readers of "the newest record of a stage" go on reading the night's own.

    def __init__(self, stage):
        self.stage = stage
        self.started = now_iso()
        self.counters = {}
        self.notes = []
        self.errors = []

    def inc(self, k, n=1):
        self.counters[k] = self.counters.get(k, 0) + n

    def note(self, s):
        self.notes.append(s)
        log("NOTE", s)

    def error(self, s):
        self.errors.append(str(s)[:300])
        warn(s)

    def finish(self):
        rec = {"stage": self.stage, "started": self.started, "finished": now_iso(), "counters": self.counters,
               "notes": self.notes[:50], "errors": self.errors[:50], "version": PIPELINE_VERSION}
        if Report.HOLD is not None:
            Report.HOLD.append(rec)
            log("TURN", json.dumps(rec, ensure_ascii=False))
            return rec
        hist = load_state("runs.json", [])
        hist.append(rec)
        save_state("runs.json", hist[-400:])
        log("RUN", json.dumps(rec, ensure_ascii=False))
        return rec
