"""Source fetchers: Wikipedia, Wikidata, Wikimedia Commons, UNESCO ICH, MusicBrainz.

Every fetcher returns plain dicts and never raises on a missing page (returns None).
All fetched text is cached per run under pipeline_state/cache so the QC stage can
verify quotes against exactly what the research stage saw.
"""
import re, json, time, urllib.parse, os
from .common import http, get_json, HttpError, norm, warn, log, jload, jsave, state_path, sha1
from .closed import no_mail          # a description is kept without an address for mail (26 December 2026)

WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKI_REST = "https://en.wikipedia.org/api/rest_v1"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
UNESCO_API = "https://data.unesco.org/api/explore/v2.1/catalog/datasets/ich001/records"
MB_API = "https://musicbrainz.org/ws/2"

CACHE_DIR = state_path("cache")
os.makedirs(CACHE_DIR, exist_ok=True)

def cached(key, fn, ttl_days=14):
    p = os.path.join(CACHE_DIR, sha1(key) + ".json")
    c = jload(p)
    if c and (time.time() - c.get("_t", 0)) < ttl_days * 86400:
        return c.get("v")
    v = fn()
    jsave(p, {"_t": time.time(), "k": key[:200], "v": v})
    return v

def _title_from_url(url):
    if not url:
        return None
    m = re.search(r"wikipedia\.org/wiki/([^#?]+)", url)
    return urllib.parse.unquote(m.group(1)).replace("_", " ") if m else None

# ----------------------------------------------------------------- Wikipedia
def wiki_page(title_or_url):
    """Full plain-text extract + metadata of an English Wikipedia article."""
    title = _title_from_url(title_or_url) or title_or_url
    if not title:
        return None
    def fetch():
        params = {"action": "query", "prop": "extracts|pageprops|categories|info|pageimages", "explaintext": "1",
                  "redirects": "1", "titles": title, "format": "json", "cllimit": "50", "inprop": "url",
                  "piprop": "original", "formatversion": "2"}
        j = get_json(WIKI_API + "?" + urllib.parse.urlencode(params))
        pages = (j.get("query") or {}).get("pages") or []
        if not pages or pages[0].get("missing"):
            return None
        p = pages[0]
        txt = p.get("extract") or ""
        cats = [c.get("title", "").replace("Category:", "") for c in p.get("categories") or []]
        return {"title": p.get("title"), "url": p.get("fullurl") or ("https://en.wikipedia.org/wiki/" + urllib.parse.quote(p.get("title", "").replace(" ", "_"))),
                "pageid": p.get("pageid"), "qid": (p.get("pageprops") or {}).get("wikibase_item"),
                "disambiguation": "disambiguation" in (p.get("pageprops") or {}),
                "text": txt, "categories": cats, "image": (p.get("original") or {}).get("source"),
                "length": len(txt)}
    try:
        return cached("wiki:" + title, fetch)
    except HttpError as e:
        warn("wiki_page", title, e.code)
        return None

def wiki_search(query, limit=5):
    params = {"action": "query", "list": "search", "srsearch": query, "srlimit": str(limit), "format": "json", "formatversion": "2"}
    try:
        j = get_json(WIKI_API + "?" + urllib.parse.urlencode(params))
        return [{"title": r.get("title"), "snippet": re.sub(r"<[^>]+>", "", r.get("snippet", "")), "pageid": r.get("pageid")} for r in (j.get("query") or {}).get("search") or []]
    except Exception as e:
        warn("wiki_search", query, e)
        return []

def wiki_category_members(category, limit=500, cmtype="page"):
    """Titles in a category (follows continuation)."""
    out, cont = [], None
    while len(out) < limit:
        params = {"action": "query", "list": "categorymembers", "cmtitle": "Category:" + category, "cmlimit": "500",
                  "cmtype": cmtype, "format": "json", "formatversion": "2"}
        if cont:
            params["cmcontinue"] = cont
        try:
            j = get_json(WIKI_API + "?" + urllib.parse.urlencode(params))
        except Exception as e:
            warn("wiki_category_members", category, e)
            break
        for m in (j.get("query") or {}).get("categorymembers") or []:
            out.append(m.get("title"))
        cont = (j.get("continue") or {}).get("cmcontinue")
        if not cont:
            break
    return out[:limit]

def wiki_links_from_page(title):
    """All wiki links of a page (used for 'List of ... dances' pages)."""
    out, cont = [], None
    while True:
        params = {"action": "query", "prop": "links", "titles": title, "pllimit": "500", "plnamespace": "0", "format": "json", "formatversion": "2"}
        if cont:
            params["plcontinue"] = cont
        try:
            j = get_json(WIKI_API + "?" + urllib.parse.urlencode(params))
        except Exception as e:
            warn("wiki_links", title, e)
            break
        for p in (j.get("query") or {}).get("pages") or []:
            out += [l.get("title") for l in p.get("links") or []]
        cont = (j.get("continue") or {}).get("plcontinue")
        if not cont:
            break
    return out

# ----------------------------------------------------------------- Wikidata
PROPS = {"P31": "instance_of", "P279": "subclass_of", "P495": "country_of_origin", "P17": "country", "P571": "inception",
         "P18": "image", "P373": "commons_category", "P1435": "heritage_designation", "P2578": "studies", "P136": "genre",
         "P1705": "native_label", "P1449": "nickname", "P460": "said_to_be_the_same_as", "P737": "influenced_by",
         "P941": "inspired_by", "P2283": "uses", "P1535": "used_by", "P276": "location", "P625": "coordinates", "P910": "main_category"}

def wikidata_entity(qid):
    if not qid:
        return None
    def fetch():
        j = get_json(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json")
        ent = (j.get("entities") or {}).get(qid)
        if not ent:
            return None
        out = {"qid": qid, "labels": {k: v.get("value") for k, v in (ent.get("labels") or {}).items() if k in ("en", "es", "fr", "pt", "de", "it", "ar", "hi", "ja", "zh", "ru")},
               "aliases": [a.get("value") for a in (ent.get("aliases") or {}).get("en", [])],
               "description": ((ent.get("descriptions") or {}).get("en") or {}).get("value"),
               "sitelinks": {k: v.get("title") for k, v in (ent.get("sitelinks") or {}).items() if k.endswith("wiki") and k in ("enwiki", "eswiki", "frwiki", "ptwiki", "dewiki", "itwiki")},
               "claims": {}}
        for pid, name in PROPS.items():
            vals = []
            for c in (ent.get("claims") or {}).get(pid, []):
                dv = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if dv is None:
                    continue
                if isinstance(dv, dict):
                    if "id" in dv:
                        vals.append(dv["id"])
                    elif "time" in dv:
                        vals.append(dv["time"])
                    elif "latitude" in dv:
                        vals.append({"lat": dv["latitude"], "lng": dv["longitude"]})
                    elif "text" in dv:
                        vals.append(dv["text"])
                else:
                    vals.append(dv)
            if vals:
                out["claims"][name] = vals
        return out
    try:
        return cached("wd:" + qid, fetch)
    except HttpError as e:
        warn("wikidata_entity", qid, e.code)
        return None

def wikidata_labels(qids):
    """Batch labels for QIDs (en)."""
    qids = [q for q in dict.fromkeys(qids) if q and re.match(r"^Q\d+$", q)]
    out = {}
    for i in range(0, len(qids), 50):
        batch = qids[i:i + 50]
        params = {"action": "wbgetentities", "ids": "|".join(batch), "props": "labels", "languages": "en", "format": "json"}
        try:
            j = get_json(WIKIDATA_API + "?" + urllib.parse.urlencode(params))
            for q, e in (j.get("entities") or {}).items():
                out[q] = ((e.get("labels") or {}).get("en") or {}).get("value")
        except Exception as e:
            warn("wikidata_labels", e)
    return out

def sparql(query):
    u = WIKIDATA_SPARQL + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    j = get_json(u, headers={"Accept": "application/sparql-results+json"}, timeout=120)
    rows = []
    for b in (j.get("results") or {}).get("bindings") or []:
        rows.append({k: v.get("value") for k, v in b.items()})
    return rows

DANCE_CLASS_LABELS = ("dance style", "folk dance", "dance genre", "social dance", "ritual dance", "traditional dance",
                      "ceremonial dance", "partner dance", "street dance", "circle dance", "line dance", "couple dance",
                      "war dance", "sword dance", "court dance", "classical dance", "type of dance", "dance form", "group dance",
                      "solo dance", "ballroom dance", "religious dance", "national dance", "regional dance",
                      "Latin dance", "African dance", "folk dance of India", "Indian classical dance", "masked dance", "fan dance")

def wikidata_dance_classes():
    """QIDs of the classes dances are usually instances of (looked up by English label, cached for the run)."""
    def fetch():
        out = {}
        for label in DANCE_CLASS_LABELS:
            params = {"action": "wbsearchentities", "search": label, "language": "en", "type": "item", "limit": "5", "format": "json"}
            try:
                j = get_json(WIKIDATA_API + "?" + urllib.parse.urlencode(params))
            except Exception as e:
                warn("wikidata class search", label, e)
                continue
            hits = j.get("search") or []
            exact = [h for h in hits if (h.get("label") or "").lower() == label.lower()]
            for h in (exact or hits[:1]):
                if h.get("id"):
                    out[h["id"]] = h.get("label")
        return out
    try:
        return cached("wd:dance-classes", fetch, ttl_days=30) or {}
    except Exception as e:
        warn("wikidata_dance_classes", e)
        return {}

def wikidata_dances(limit=5000):
    """Items that are a kind of dance with an English Wikipedia article.

    Pass 1: instances of the usual dance classes (dance style, folk dance, social dance, ...; class ids looked up by label;
    'dance move' is deliberately not among them - moves, steps and figures are vocabulary, not Atlas entries).
    The item description travels with each row so discovery can drop "dance move"/"ballet step" items by description.
    Pass 2: the strict subclass walk from 'dance' (Q11639). A global label scan over all classes was tried first
    and times out on the query service (504), so the class list is bounded on purpose."""
    classes = wikidata_dance_classes()
    rows, seen = [], set()
    queries = []
    if classes:
        values = " ".join("wd:" + q for q in classes)
        queries.append(("classes", f"""
    SELECT DISTINCT ?item ?itemLabel ?itemDescription ?article ?countryLabel WHERE {{
      VALUES ?cls {{ {values} }}
      ?item wdt:P31 ?cls .
      ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> .
      OPTIONAL {{ ?item wdt:P495 ?country . }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }} LIMIT {int(limit)}"""))
    queries.append(("strict", f"""
    SELECT DISTINCT ?item ?itemLabel ?itemDescription ?article ?countryLabel WHERE {{
      ?item wdt:P31/wdt:P279* wd:Q11639 .
      ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> .
      OPTIONAL {{ ?item wdt:P495 ?country . }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }} LIMIT {int(limit)}"""))
    for name, q in queries:
        try:
            got = sparql(q)
            log(f"wikidata_dances: {name} query -> {len(got)} rows (classes={len(classes)})")
        except Exception as e:
            warn("wikidata_dances", name, e)
            continue
        for r in got:
            k = r.get("item")
            if k and k not in seen:
                seen.add(k); rows.append(r)
    return rows[:limit]

# ----------------------------------------------------------------- any web page (editor-supplied extra sources)
SOURCE_TIERS = ("scholarly", "archive", "practitioner", "press", "other")

def page_text(url, max_chars=12000):
    """Plain text of an arbitrary HTML page (or a PDF's text when the server sends text), for sources an editor adds in
    pipeline_state/sources_extra.json. Scripts, styles and navigation are dropped; whitespace is collapsed. Cached 14 days."""
    def fetch():
        from html.parser import HTMLParser
        from .common import http
        st, body, hdrs = http(url, headers={"Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5"}, timeout=40, retries=2)
        if not body:
            return ""
        ctype = str((hdrs or {}).get("Content-Type") or "")
        if "html" not in ctype and "<html" not in body[:2000].lower():
            return re.sub(r"\s+", " ", body)[:max_chars]
        class _T(HTMLParser):
            def __init__(self):
                super().__init__(); self.out = []; self.skip = 0
            def handle_starttag(self, tag, attrs):
                if tag in ("script", "style", "noscript", "nav", "header", "footer", "svg", "form"):
                    self.skip += 1
                elif tag in ("p", "br", "div", "li", "h1", "h2", "h3", "h4", "tr", "section", "article"):
                    self.out.append("\n")
            def handle_endtag(self, tag):
                if tag in ("script", "style", "noscript", "nav", "header", "footer", "svg", "form") and self.skip:
                    self.skip -= 1
            def handle_data(self, data):
                if not self.skip:
                    self.out.append(data)
        t = _T()
        try:
            t.feed(body)
        except Exception:
            pass
        txt = re.sub(r"[ \t]+", " ", "".join(t.out))
        txt = re.sub(r"\n\s*\n+", "\n", txt).strip()
        return txt[:max_chars]
    try:
        return cached("page:" + url, fetch, ttl_days=14) or ""
    except Exception as e:
        warn("page_text", url, e)
        return ""

# ----------------------------------------------------------------- Wikimedia Commons (licensed images)
FREE_LICENSES = ("cc0", "cc by", "cc-by", "public domain", "pd-", "pd ", "gfdl", "attribution")

def commons_images_for_page(wiki_title, limit=12):
    """Images used on the Wikipedia article, with license metadata. Keeps only free licenses."""
    if not wiki_title:
        return []
    def fetch():
        params = {"action": "query", "prop": "images", "titles": wiki_title, "imlimit": "50", "format": "json", "formatversion": "2", "redirects": "1"}
        j = get_json(WIKI_API + "?" + urllib.parse.urlencode(params))
        files = []
        for p in (j.get("query") or {}).get("pages") or []:
            files += [im.get("title") for im in p.get("images") or []]
        files = [f for f in files if re.search(r"\.(jpe?g|png|webp)$", f or "", re.I) and not re.search(r"(icon|logo|flag of|map of|wiki|symbol|commons-|edit-|question|ambox|padlock|stub|crystal|nuvola|speaker)", f, re.I)]
        return commons_file_info(files[:limit])
    try:
        return cached("commons:" + wiki_title, fetch)
    except Exception as e:
        warn("commons_images_for_page", wiki_title, e)
        return []

def commons_file_info(file_titles, categories=False, strict=False):
    out = []
    for i in range(0, len(file_titles), 20):
        batch = file_titles[i:i + 20]
        params = {"action": "query", "prop": "imageinfo", "titles": "|".join(batch), "iiprop": "url|extmetadata|size|mime",
                  "iiurlwidth": "1280", "format": "json", "formatversion": "2"}
        try:
            j = get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
        except Exception as e:
            if strict:   # the caller must be able to tell "Commons was down" from "no free picture"
                raise
            warn("commons_file_info", e)
            continue
        for p in (j.get("query") or {}).get("pages") or []:
            ii = (p.get("imageinfo") or [{}])[0]
            em = ii.get("extmetadata") or {}
            lic = (em.get("LicenseShortName") or {}).get("value") or (em.get("License") or {}).get("value") or ""
            if not any(k in lic.lower() for k in FREE_LICENSES):
                continue
            w, h = ii.get("width") or 0, ii.get("height") or 0
            if w < 600 or h < 400:
                continue
            artist = re.sub(r"<[^>]+>", "", (em.get("Artist") or {}).get("value") or "").strip()
            desc = re.sub(r"<[^>]+>", "", (em.get("ImageDescription") or {}).get("value") or "").strip()
            out.append({"title": p.get("title"), "url": ii.get("url"), "thumb": ii.get("thumburl") or ii.get("url"),
                        "width": w, "height": h, "license": lic, "license_url": (em.get("LicenseUrl") or {}).get("value"),
                        "artist": artist[:200], "description": no_mail(desc)[:400],
                        "source_page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote((p.get("title") or "").replace(" ", "_")),
                        "attribution": (artist + " / Wikimedia Commons / " + lic).strip(" /")})
            if categories:   # for a reader who has to tell what the picture shows (pipeline/pictures.py)
                out[-1]["categories"] = re.sub(r"\s*\|\s*", "; ", str((em.get("Categories") or {}).get("value") or ""))[:300]
    return out

# ----------------------------------------------------------------- more places a licensed picture of a dance may be (pipeline/pictures.py)
NOT_A_PICTURE = r"(icon|logo|flag of|map of|wiki|symbol|commons-|edit-|question|ambox|padlock|stub|crystal|nuvola|speaker)"

def picture_titles(titles):
    """The file titles that can be a picture of a dance: a photograph or a scan (jpg, png, webp), not an interface icon.
    A title from another language's Wikipedia carries that language's word for "File" and is given Commons' own."""
    out = []
    for t in titles or []:
        t = str(t or "")
        t = "File:" + t.split(":", 1)[1] if ":" in t else t
        if re.search(r"\.(jpe?g|png|webp)$", t, re.I) and not re.search(NOT_A_PICTURE, t, re.I) and t not in out:
            out.append(t)
    return out

def wiki_images_in(lang, title, limit=10):
    """Free-licence pictures used on the article about the dance in another language's Wikipedia (those kept on Commons)."""
    if not (title and re.match(r"^[a-z][a-z\-]{1,11}$", str(lang or ""))):
        return []
    def fetch():
        params = {"action": "query", "prop": "images", "titles": title, "imlimit": "50", "format": "json", "formatversion": "2", "redirects": "1"}
        j = get_json(f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params))
        files = []
        for pg in (j.get("query") or {}).get("pages") or []:
            files += [im.get("title") for im in pg.get("images") or []]
        return commons_file_info(picture_titles(files)[:limit], categories=True, strict=True)
    return cached(f"wiki-images:{lang}:{title}", fetch) or []   # an unreachable source raises: the caller must not take that for an empty one

def commons_category_images(category, limit=10):
    """Free-licence pictures in a Commons category (the one a dance's Wikidata item names)."""
    if not category:
        return []
    def fetch():
        params = {"action": "query", "list": "categorymembers", "cmtitle": "Category:" + str(category), "cmtype": "file", "cmlimit": "50", "format": "json", "formatversion": "2"}
        j = get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
        files = [m.get("title") for m in (j.get("query") or {}).get("categorymembers") or []]
        return commons_file_info(picture_titles(files)[:limit], categories=True, strict=True)
    return cached("commons-category:" + str(category), fetch) or []   # an unreachable source raises: the caller must not take that for an empty one

def wikidata_sitelinks(qid):
    """Every Wikipedia article about the item: {"es": "Rueda de casino", ...} (wikidata_entity keeps six languages)."""
    if not re.match(r"^Q\d+$", str(qid or "")):
        return {}
    def fetch():
        j = get_json(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json")
        links = ((j.get("entities") or {}).get(qid) or {}).get("sitelinks") or {}
        return {k[:-4].replace("_", "-"): v.get("title") for k, v in links.items()
                if k.endswith("wiki") and k not in ("commonswiki", "specieswiki", "metawiki", "wikidatawiki", "mediawikiwiki", "sourceswiki", "foundationwiki") and v.get("title")}
    return cached("wd-sitelinks:" + qid, fetch) or {}   # an unreachable source raises: the caller must not take that for an empty one

def commons_images_search(name, limit=8):
    """Free-licence pictures on Wikimedia Commons whose page mentions the dance's name. Found by a name: read before use."""
    if len(norm(name)) < 4:
        return []
    def fetch():
        params = {"action": "query", "list": "search", "srsearch": f'"{name}" filetype:bitmap', "srnamespace": "6", "srlimit": str(limit * 2), "format": "json", "formatversion": "2"}
        j = get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
        files = [m.get("title") for m in (j.get("query") or {}).get("search") or []]
        return commons_file_info(picture_titles(files)[:limit], categories=True, strict=True)
    return cached("commons-image-search:" + norm(name), fetch) or []   # an unreachable source raises: the caller must not take that for an empty one

# ----------------------------------------------------------------- Openverse (openly licensed photographs, most of them on Flickr)
OPENVERSE_API = "https://api.openverse.org/v1/images/"
# Licences that allow reuse and change, with or without a share-alike condition: what Commons accepts too. The
# non-commercial and no-derivatives licences Openverse also lists are left out.
OPENVERSE_LICENCES = {"by": "CC BY", "by-sa": "CC BY-SA", "cc0": "CC0", "pdm": "Public Domain Mark"}
_OPENVERSE = {"asked": 0, "last": 0.0}

def openverse_images(name, limit=8):
    """Openly licensed photographs that Openverse lists for the dance's name (30 November 2026: 186 dances on the way to
    the starting line lacked a licensed picture after every Wikimedia place had been searched, most of them social and
    popular dances that Commons hardly holds and Flickr does). Only the licences above, only pictures of at least
    600 x 400. Found by a name: read before use (pipeline/pictures.py).
    The API is used without a key, so sparingly: one question at a time, at least 3.5 seconds apart, and at most
    OPENVERSE_MAX a run (its published description names no numbers for use without a key; a refusal is waited out once).
    Past that, and whenever Openverse does not answer with a list, this raises like any source that cannot be reached."""
    if len(norm(name)) < 4:
        return []

    def one(q):
        if _OPENVERSE["asked"] >= int(os.environ.get("OPENVERSE_MAX", "100")):
            raise RuntimeError("the run's questions to Openverse are used up")
        wait = _OPENVERSE["last"] + 3.5 - time.time()
        if 0 < wait <= 10:
            time.sleep(wait)
        _OPENVERSE["asked"] += 1
        _OPENVERSE["last"] = time.time()
        j = get_json(OPENVERSE_API + "?" + urllib.parse.urlencode({"q": q, "license": ",".join(OPENVERSE_LICENCES), "page_size": "20"}), retries=1)
        if not isinstance(j, dict) or not isinstance(j.get("results"), list):
            raise ValueError("Openverse answered without a list of results")
        return j["results"]

    def fetch():
        # the name as a phrase, with the word "dance" unless the name says it: a pony, a jerk and a skank are other things too
        word = "" if re.search(r"\b(dance|dances|dancing|danse|danza|baile|tanz)\b", norm(name)) else " dance"
        rows = one(f'"{name}"{word}')
        if not rows and word:
            rows = one(f'"{name}"')
        out = []
        for r in rows:
            if not isinstance(r, dict):
                continue
            lic = OPENVERSE_LICENCES.get(str(r.get("license") or "").lower())
            w, h = r.get("width") or 0, r.get("height") or 0
            if not lic or r.get("mature") or w < 600 or h < 400 or not str(r.get("url") or "").startswith("https://") or not str(r.get("foreign_landing_url") or "").startswith("http"):
                continue
            lic = (lic + " " + str(r.get("license_version") or "")).strip()
            creator, provider = str(r.get("creator") or "").strip(), str(r.get("provider") or r.get("source") or "").strip()
            tags = [str(t.get("name") or "").strip() for t in (r.get("tags") or []) if isinstance(t, dict)]
            out.append({"title": str(r.get("title") or "").strip()[:200], "url": r["url"], "thumb": r["url"], "width": w, "height": h,
                        "license": lic, "license_url": r.get("license_url"), "artist": creator[:200], "description": "",
                        "source_page": r["foreign_landing_url"],
                        # the credit as Openverse words it (title, creator, licence and the licence's address), and the page the
                        # photograph is on: a credit shown as plain text then still says where the work is
                        "attribution": ((str(r.get("attribution") or "").strip()[:400] or " / ".join(x for x in (creator, provider, lic) if x)) + " Source: " + r["foreign_landing_url"]).strip(),
                        "categories": "; ".join(t for t in tags if t)[:300],
                        # for the look at the picture (pipeline/pictures.py): a photograph hosted elsewhere at its own address;
                        # Openverse's rendering only where the address is not an image host known to serve a modest size
                        "preview": None if re.match(r"https://(live\.staticflickr\.com|upload\.wikimedia\.org)/", r["url"]) else (r.get("thumbnail") or None)})
        return out[:limit]
    return cached("openverse:" + norm(name), fetch) or []   # an unreachable source raises: the caller must not take that for an empty one

# ----------------------------------------------------------------- reference footage (licensed video, for the future generator)
def footage_relevant(name, title, desc):
    """A film counts as reference footage when the dance is in its title, or the item is about dancing and names the dance
    in its description — never because the style is merely listed in a concert's notes."""
    nn, nt, nd = norm(name), norm(title or ""), norm(desc or "")
    return bool(nn) and (nn in nt or (nn in nd and bool(re.search(r"danc|tanz|danza|baile|danse|tanec|taniec", nt + " " + nd[:400]))))

def commons_videos(name, limit=6):
    """Video files on Wikimedia Commons whose name or description mentions the dance, with free licences only."""
    def fetch():
        params = {"action": "query", "generator": "search", "gsrsearch": f'"{name}" filetype:video', "gsrnamespace": "6", "gsrlimit": str(limit * 3),
                  "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "format": "json", "formatversion": "2"}
        j = get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
        out = []
        for pg in (j.get("query") or {}).get("pages") or []:
            ii = (pg.get("imageinfo") or [{}])[0]
            if not str(ii.get("mime") or "").startswith("video/"):
                continue
            em = ii.get("extmetadata") or {}
            lic = (em.get("LicenseShortName") or {}).get("value") or (em.get("License") or {}).get("value") or ""
            if not any(k in lic.lower() for k in FREE_LICENSES):
                continue
            desc = re.sub(r"<[^>]+>", "", (em.get("ImageDescription") or {}).get("value") or "").strip()
            if not footage_relevant(name, pg.get("title"), desc):
                continue
            artist = re.sub(r"<[^>]+>", "", (em.get("Artist") or {}).get("value") or "").strip()
            out.append({"title": pg.get("title"), "url": ii.get("url"), "license": lic, "license_url": (em.get("LicenseUrl") or {}).get("value"),
                        "attribution": (artist + " / Wikimedia Commons / " + lic).strip(" /"), "description": no_mail(desc)[:300],
                        "source_page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote((pg.get("title") or "").replace(" ", "_")), "source": "commons"})
            if len(out) >= limit:
                break
        return out
    try:
        return cached("commons-video:" + norm(name), fetch) or []
    except Exception as e:
        warn("commons_videos", name, e)
        return []

def archive_films(name, limit=6):
    """Films on the Internet Archive that mention the dance in their metadata. Licence is recorded when the item declares one
    (licenseurl); otherwise it is 'unknown (Internet Archive)' - a lead for the future generator to clear, not a licence."""
    def fetch():
        q = f'("{name}") AND (dance OR danse OR danza OR baile OR tanz OR folk) AND mediatype:movies'
        params = {"q": q, "fl[]": ["identifier", "title", "year", "licenseurl", "description"], "rows": str(limit * 2), "sort[]": "downloads desc", "output": "json"}
        j = get_json(ARCHIVE_SEARCH + "?" + urllib.parse.urlencode(params, doseq=True), timeout=40, retries=1)
        out = []
        for d in ((j or {}).get("response") or {}).get("docs") or []:
            ident = d.get("identifier")
            if not ident:
                continue
            desc = d.get("description")
            desc = " ".join(desc) if isinstance(desc, list) else str(desc or "")
            title = str(d.get("title") or ident)
            if not footage_relevant(name, title, desc):   # a concert that merely lists the style in its notes is not reference footage
                continue
            lic = d.get("licenseurl") or ""
            out.append({"title": title[:200], "url": f"https://archive.org/details/{ident}", "year": d.get("year"),
                        "license": lic or "unknown (Internet Archive)", "license_url": lic or None, "attribution": "Internet Archive",
                        "description": no_mail(re.sub(r"\s+", " ", desc))[:300], "source": "archive"})
            if len(out) >= limit:
                break
        return out
    try:
        return cached("ia-film:" + norm(name), fetch) or []
    except Exception as e:
        warn("archive films", name, e)
        return []

def footage_for(name, aliases=(), limit=8):
    """Reference footage links for one dance: Commons videos (free licences) first, then Internet Archive films."""
    if len(norm(name)) < 4:
        return []
    seen, out = set(), []
    for n in [name] + [a for a in (aliases or []) if isinstance(a, str) and len(a) >= 4][:2]:
        for f in commons_videos(n) + archive_films(n):
            if f.get("url") and f["url"] not in seen:
                seen.add(f["url"]); out.append(f)
        if len(out) >= limit:
            break
    return out[:limit]

# ----------------------------------------------------------------- UNESCO ICH
# Field names verified against the live dataset (data.unesco.org, dataset ich001, Oct 2026):
# uuid, ich_public_ref, inscription_year, title_en, description_en, type_of_element_en, type_acronym,
# countries (ISO-2 list), http_url_en, concepts_primary_names, main_image_url, ...
UNESCO_FIELDS = "ich_public_ref,inscription_year,title_en,description_en,type_of_element_en,type_acronym,countries,http_url_en,concepts_primary_names"

def _iso_names():
    from .taxonomy import COUNTRIES
    out = {}
    for name, (iso, _) in COUNTRIES.items():
        out.setdefault(iso, name.title().replace("'S", "'s"))
    return out

def unesco_ich_index():
    """Every ICH inscription: ref, title, countries (names), year, url, description, type, concepts."""
    def fetch():
        idx, off, iso = [], 0, _iso_names()
        while True:
            u = UNESCO_API + "?" + urllib.parse.urlencode({"limit": "100", "offset": str(off), "select": UNESCO_FIELDS})
            try:
                d = get_json(u)
            except Exception as e:
                warn("unesco", e)
                break
            res = d.get("results") or []
            if not res:
                break
            for r in res:
                cs = r.get("countries") or []
                if isinstance(cs, str):
                    cs = [c.strip() for c in cs.split(",") if c.strip()]
                names = [iso.get(c, c) for c in cs]
                idx.append({"ref": r.get("ich_public_ref"), "title": r.get("title_en"), "countries": ", ".join(names), "country_codes": cs,
                            "year": r.get("inscription_year"), "url": r.get("http_url_en") or f"https://ich.unesco.org/en/RL/{r.get('ich_public_ref')}",
                            "description": r.get("description_en") or "", "type": r.get("type_of_element_en"), "list": r.get("type_acronym"),
                            "concepts": r.get("concepts_primary_names") or []})
            off += 100
            if off >= (d.get("total_count") or 0) or off > 5000:
                break
        if not idx:
            raise RuntimeError("UNESCO index empty (API unreachable?)")
        return idx
    try:
        return cached("unesco:index", fetch, ttl_days=30) or []
    except Exception as e:
        warn("unesco_ich_index", e)
        return []

# ----------------------------------------------------------------- MusicBrainz (album verification)
ARCHIVE_SEARCH = "https://archive.org/advancedsearch.php"

def _passages(text, name, window=1100, max_n=4):
    """Windows of text around mentions of the dance name (whole word, case-insensitive), deduplicated."""
    out, last_end = [], -1
    for m in re.finditer(r"(?i)(?<![A-Za-z])" + re.escape(name) + r"(?![A-Za-z])", text):
        if m.start() < last_end:
            continue
        a, b = max(0, m.start() - window // 2), min(len(text), m.end() + window // 2)
        seg = re.sub(r"[ \t]+", " ", re.sub(r"-\n(?=[a-z])", "", text[a:b])).strip()
        seg = re.sub(r"\n{2,}", "\n", seg)
        out.append(seg); last_end = b
        if len(out) >= max_n:
            break
    return out

def archive_passages(name, aliases=(), max_books=3):
    """Passages from digitised books on the Internet Archive that mention the dance (public texts only).

    Metadata search first (title/description mentions the dance and a dance word), then the OCR text of
    the best matches; only the windows around the dance's name are kept, so the quote check has the exact
    text the model saw. Books under controlled lending have no public OCR and are skipped."""
    key = "ia:" + norm(name)
    def fetch():
        q = f'("{name}") AND (dance OR danse OR danza OR baile OR tanz OR folk) AND mediatype:texts'
        params = {"q": q, "fl[]": ["identifier", "title", "year", "language"], "rows": "12", "sort[]": "downloads desc", "output": "json"}
        url = ARCHIVE_SEARCH + "?" + urllib.parse.urlencode(params, doseq=True)
        try:
            j = get_json(url, timeout=40, retries=1)
        except Exception as e:
            warn("archive search", name, e)
            return []
        docs = ((j or {}).get("response") or {}).get("docs") or []
        found = []
        names = [name] + [a for a in aliases if a and len(a) >= 4][:3]
        for d in docs:
            ident = d.get("identifier")
            if not ident or len(found) >= max_books:
                continue
            txt_url = f"https://archive.org/download/{ident}/{ident}_djvu.txt"
            try:
                st, txt, _ = http(txt_url, headers={"Accept": "text/plain"}, timeout=60, retries=1)
            except Exception as e:
                continue   # no public OCR (lending-only) or a dead item
            if not txt or len(txt) < 2000:
                continue
            txt = txt[:3_000_000]
            segs = []
            for n in names:
                segs += _passages(txt, n)
                if len(segs) >= 4:
                    break
            if not segs:
                continue
            found.append({"identifier": ident, "title": d.get("title"), "year": d.get("year"), "language": d.get("language"),
                          "url": f"https://archive.org/details/{ident}", "passages": segs[:4]})
        return found
    try:
        return cached(key, fetch, ttl_days=30) or []
    except Exception as e:
        warn("archive_passages", name, e)
        return []

def mb_search_release_group(artist, title):
    """Return the best-matching release group (album) or None. Respects MB rate limit (1 req/s)."""
    q = f'releasegroup:"{title}" AND artist:"{artist}"'
    u = MB_API + "/release-group/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": "5"})
    def fetch():
        time.sleep(1.05)
        j = get_json(u)        # the project's own header (common.UA); until 27 December 2026 this request carried a personal-looking contact of its own
        best = None
        for rg in j.get("release-groups") or []:
            score = rg.get("score") or 0
            arts = ", ".join(a.get("name", "") for a in [c.get("artist", {}) for c in rg.get("artist-credit") or []])
            if score >= 85 and (norm(title) in norm(rg.get("title", "")) or norm(rg.get("title", "")) in norm(title)):
                cand = {"mbid": rg.get("id"), "title": rg.get("title"), "artist": arts, "type": rg.get("primary-type"),
                        "first_release_date": rg.get("first-release-date"), "score": score,
                        "url": "https://musicbrainz.org/release-group/" + str(rg.get("id"))}
                if best is None or score > best["score"]:
                    best = cand
        return best
    try:
        return cached("mb:" + norm(artist) + "|" + norm(title), fetch, ttl_days=60)
    except Exception as e:
        warn("mb_search", artist, title, e)
        return None

def mb_search_recording(artist, title):
    q = f'recording:"{title}" AND artist:"{artist}"'
    u = MB_API + "/recording/?" + urllib.parse.urlencode({"query": q, "fmt": "json", "limit": "3"})
    try:
        time.sleep(1.05)
        j = get_json(u)
        for r in j.get("recordings") or []:
            if (r.get("score") or 0) >= 85:
                return {"mbid": r.get("id"), "title": r.get("title"), "url": "https://musicbrainz.org/recording/" + str(r.get("id"))}
    except Exception as e:
        warn("mb_search_recording", e)
    return None
