"""Research: build a source-grounded, citation-verified profile for one dance.

Evidence (Wikipedia en + up to two other languages, Wikidata, UNESCO, Commons)
is fetched first; the model may only write what the evidence supports and must
attach a verbatim quote to every claim.  Quotes are then checked mechanically
against the fetched text, so hallucinated facts are caught before QC.
"""
import re, os, json, glob, hashlib, unicodedata, urllib.parse
from .common import LLM, log, warn, norm, slugify, now_iso, jsave, jload, state_path, sha1, Report, load_state, save_state, Supabase
from .catalog import load_catalog, NameIndex, completeness
from .taxonomy import FAMILIES, REGIONS, country_lookup, sacred_hint
from .discover import move_like
from . import sources as S
from . import screen

RESULTS_DIR = os.environ.get("RESEARCH_DIR", "research_results")
RESEARCH_SCHEMA = 5   # 4 = movie-ready fields (music_profile, movement_profile, episode_brief, connections); 5 = tradition_status, adaptations for seniors and children, reference footage; bump to re-deepen every record
os.makedirs(RESULTS_DIR, exist_ok=True)

EDITORIAL = """You are the senior editor of the Dancing Atlas, an encyclopedia of every living dance tradition, written to the standard of a major documentary studio.
RULES
1. Write ONLY what the provided sources support. Never invent dates, names, places, numbers or claims. If the sources are thin, write less and list the gaps.
2. Every factual sentence must be traceable: produce a `claims` list where each claim carries the source URL and a VERBATIM quote (6-30 words, copied exactly) from that source's text that supports it. Sources may be in other languages and scripts: read them, write the profile in English, and copy each quote exactly as it stands in the source's own language.
3. Honour the culture: describe people and communities with respect and precision; name the people and places; no exoticising, no stereotypes, no "mysterious East" language. Where a dance is sacred or restricted, say so plainly and note what outsiders should not do.
4. Voice: vivid, concrete, documentary. One specific image per paragraph (a person, a place, an object, a year, a sound). Avoid academic filler ("foundational", "codified", "rich heritage", "communal spirit"), hedging adverbs ("arguably", "often") and generic dates without context.
5. The `insight` is the gate: ONE sentence (max 220 characters) carrying one startling fact, contradiction, precise moment or concrete image that makes a stranger want to stay. Not literary criticism.
6. `how_it_is_danced` must be usable for teaching later: formation, who dances, basic footwork or body movement, rhythm/meter, typical tempo, key gestures, how a beginner would start. Only what sources support; if technique is not described in the sources, say "technique not described in sources".
7. Albums: list recordings or artists that the sources name as central to this dance's music. Mark each with the source. Do not guess.
8. Taxonomy: region must be one of {regions}; family one of {families}.
9. ACTIVE PROFILE DEPTH. The goal is an interactive platform, not a movie. Episode briefs remain reusable presentation assets. Capture music and movement as precisely as the sources allow:
   music_profile = what a composer needs to recreate the sound without copying any recording (tempo, meter, rhythm pattern, instruments, vocal style, form, mood, a 2-4 sentence sound description of what makes it recognisable);
   movement_profile = what a choreographer or instructor needs (posture, footwork with counts, arms and hands, hips and torso, formation and spatial path, partnering, tempo feel, named signature moves with one-line descriptions, levels and jumps, difficulty, what to avoid for cultural or safety reasons);
   episode_brief = how a 5-minute introduction episode would run (a title hook, a one-sentence logline, 5-8 ordered story beats that are concrete scenes, visual motifs to show, the music cue the soundtrack must follow);
   connections = named links to other dances with a relation (parent, child, sibling, variant, influence, shares_music, same_region) and a short note.
   Where the sources do not describe a detail, write exactly "not described in sources" for that field rather than inventing it (that exact phrase; never "the provided sources", never a sentence about the sources inside prose). Numbers (tempo, counts) only when a source gives them or the meter makes them unambiguous.
10. LIVING OR HISTORICAL. tradition_status = "living" (practised today by a community), "revived" (reconstructed or kept alive by folklore groups after a break), "historical" (documented but no longer practised) or "unknown" — from the sources, with the deciding sentence quoted in claims.
11. NO LADDER OF LESSONS, NO INSTRUCTOR, NO VERSION FOR SENIORS OR CHILDREN. Do not write a ladder of lessons with drills, an instructor, a seated version or a game. None of your sources teaches them, and what a writer composes from nothing is not knowledge of the dance. How a dance is taught, and to whom, is learned from lessons that were watched, in another place than this profile.
12. INTERACTION PREPARATION. Also return interaction_profile with learning_units[], prerequisites[], feedback_rules[], social_formats[]. Each item is {{description, source}} using an exact URL from the supplied evidence. Learning units identify a movement, objective, counts and source-supported correction; prerequisites name physical/technical demands; feedback rules distinguish visible error from expressive variation and state what a camera cannot establish; social_formats describe supported solo/pair/group roles, spatial formation and shared rhythm. Empty arrays if unsupported. Never invent an optimal method, sensor tolerances, an adaptation, music rights or human validation. These are unreviewed candidates, not activation approval.
13. WHAT YOU MAY NOT FILL. Where the sources do not describe the footwork (movement_profile.footwork is "not described in sources"), teaching.basic_steps is an empty list: a step that no source describes is an invention, and this encyclopedia publishes none. Where the dance is sacred or restricted (is_sacred true), teaching.basic_steps is an empty list whatever the sources describe: a dance that is not taught gets no step list. An empty list here is the right answer, not a gap to close.
Output JSON with keys: name, tagline (<=90 chars), insight (<=220 chars), profile (3-5 sentences), profile_long (600-1200 words of continuous prose using the sections), sections{{origins_and_history, how_it_is_danced, music_and_instruments, costume_and_setting, occasions_and_meaning, notable_figures, regional_variants, lineage}}, era (short, e.g. "19th century"), country, region, family, aliases[], related[] (names of other dances), is_sacred (bool), sacred_note, unesco (bool), teaching{{basic_steps[] (ordered, each one movement), rhythm, formation, level_notes}}, music_profile{{tempo_bpm, meter, rhythm_pattern, instruments[], vocal_style, musical_form, mood_keywords[], reference_recordings[] ({{title, artist}}), sound_description}}, movement_profile{{posture, footwork, arms_and_hands, hips_and_torso, formation_and_space, partnering, tempo_feel, signature_moves[] ({{name, description}}), levels_and_jumps, difficulty (beginner|intermediate|advanced), what_to_avoid}}, episode_brief{{title_hook, logline, beats[], visual_motifs[], music_cue}}, connections[] ({{name, relation, note}}), tradition_status (living|revived|historical|unknown), albums[] ({{title, artist, source}}), claims[] ({{text, source, quote}}), confidence (0-1), gaps[]."""

def _trim(txt, n):
    txt = re.sub(r"\n{3,}", "\n\n", txt or "")
    return txt[:n]

LIST_TITLE = re.compile(r"^(lists? of|category:|index of|outline of|glossary of|timeline of)\b", re.I)

def page_fits(wp, name):
    """A fetched article is evidence for this dance only when it is an article about it: not a disambiguation page,
    not a list/overview page, and the dance's name is in the title or in the opening of the text. (A catalogue entry whose
    wikipedia_url points at 'List of European folk music traditions' used to be 'researched' from that list page.)"""
    if not wp or wp.get("disambiguation") or (wp.get("length") or 0) < 400:
        return False
    title = wp.get("title") or ""
    if LIST_TITLE.search(title.strip()):
        return False
    nn = norm(name)
    if not nn:
        return True
    from .common import similarity
    nt = norm(title)
    if nn in nt or nt in nn or similarity(nt, nn) >= 0.6:
        return True
    head = norm((wp.get("text") or "")[:8000])
    return nn in head or (len(nn.split()) > 1 and nn.split()[0] in head.split() and len(nn.split()[0]) >= 5)

PLACEHOLDER = "not described in sources"
_PH_WHOLE = re.compile(r"^\s*(?:not|no|none|nothing|unknown|n/?a)\b[^.;]{0,90}\b(?:sources?|evidence|texts?|material|documentation|passages?)\b[^.;]{0,40}[.;]?\s*$", re.I)
_PH_PHRASE = re.compile(r"\b(?:based on |in |from |within |according to |per )?the (?:(?:provided|given|available|supplied|cited|above|present) (?:sources?|evidence|texts?|material)|(?:sources?|evidence|texts?|material) (?:provided|given|available|supplied|cited|above))\b", re.I)

def _reduce_source_talk(s):
    """'based on the sources provided' -> 'based on the sources'; 'in the provided evidence' -> 'in the sources'."""
    if not isinstance(s, str) or not s or not re.search(r"source|evidence|text|material", s, re.I):
        return s
    return _PH_PHRASE.sub(lambda m: m.group(0)[:m.group(0).lower().find("the ")] + "the sources", s)

def canon_placeholder(s):
    """The composer is told to write exactly "not described in sources" where the sources are silent; models still write
    "Not detailed in the provided sources." and similar. Whole-field placeholders become the canonical phrase and
    source-talk inside prose ("the provided sources") is reduced to "the sources", so QC's AI-tell gate (which rejects a
    profile that talks about its prompt) is not tripped by an honest gap."""
    if not isinstance(s, str) or not s:
        return s
    if _PH_WHOLE.match(s):
        return PLACEHOLDER
    return _reduce_source_talk(s)

WIKI_LANGS = ("es", "fr", "pt", "de", "it", "ru", "ja", "id", "tr", "ar", "hi", "pl", "nl", "fa", "zh", "ko", "vi", "th", "el", "he", "uk", "sv", "cs", "ro", "hu", "sw", "ta", "bn")
NATIVE = {}   # ISO country code -> the Wikipedia languages its own writers use
for _row in ("es:MX,AR,ES,CO,PE,CL,CU,VE,BO,EC,DO,PR,UY,PY,GT,PA,CR,HN,NI,SV pt:BR,PT,AO,MZ,CV fr:FR,BE,HT,SN,ML,CI,CM,CD,BF,GN,BJ,TG,MG de:DE,AT,CH it:IT ru:RU,BY,KZ,KG "
             "uk:UA ja:JP id:ID ms:MY tr:TR ar:EG,SA,MA,DZ,TN,IQ,SY,LB,JO,AE,YE,OM,KW,QA,BH,LY,SD,PS hi:IN bn:BD,IN ta:IN,LK te:IN mr:IN ml:IN kn:IN gu:IN pa:IN,PK ur:PK ne:NP si:LK "
             "pl:PL nl:NL,BE,SR fa:IR,AF,TJ zh:CN,TW,HK ko:KR,KP vi:VN th:TH el:GR,CY he:IL sv:SE cs:CZ sk:SK ro:RO,MD hu:HU sw:KE,TZ,UG bg:BG sr:RS,ME,BA hr:HR sl:SI mk:MK sq:AL,XK "
             "lt:LT lv:LV et:EE fi:FI no:NO da:DK is:IS ga:IE ca:ES,AD eu:ES gl:ES ka:GE hy:AM az:AZ kk:KZ uz:UZ mn:MN km:KH lo:LA my:MM tl:PH am:ET ha:NG,NE yo:NG ig:NG zu:ZA af:ZA,NA").split():
    for _code in _row.split(":")[1].split(","):
        NATIVE.setdefault(_code, []).append(_row.split(":")[0])

def lang_order(d, countries=()):
    """Other-language articles to read: the tradition's own languages first (a Hungarian dance is described best in
    Hungarian, a Georgian one in Georgian), then the large Wikipedias, then every other language we know of — when the
    country is unknown (seen live: a Catalan stick dance read in Spanish and French only) the smaller Wikipedias still get a turn."""
    codes = [d.get("country_code")] + [country_lookup(c)[0] for c in [d.get("country")] + list(countries) if isinstance(c, str) and c]
    return list(dict.fromkeys([l for c in codes if c for l in NATIVE.get(c, [])] + list(WIKI_LANGS) + [l for ls in NATIVE.values() for l in ls]))

def gather_evidence(d):
    """d: catalogue entry or candidate. Returns evidence dict with fetched texts."""
    ev = {"fetched_at": now_iso(), "sources": []}
    name = d.get("name") or d.get("slug")
    wp = None
    own_page_rejected = False
    refused = {str(u) for u in (d.get("refused_pages") or []) if u}       # pages, titles and items a profile of this dance was wrongly written from (J63)
    names = [name, str(d.get("slug") or "").replace("-", " ")] + [a for a in (d.get("aliases") or [])[:8] if isinstance(a, str)]
    if d.get("wikipedia_url") and d["wikipedia_url"] in refused:
        own_page_rejected = True
    elif d.get("wikipedia_url"):
        wp = S.wiki_page(d["wikipedia_url"])
        if wp and not about_the_dance(wp, name, names, refused):
            log(f"evidence {d.get('slug')}: own page '{wp.get('title')}' is not an article about the dance; searching instead")
            own_page_rejected, wp = True, None
    if not page_fits(wp, name):
        wp = None
        queries = [name + " dance", name] + [a for a in (d.get("aliases") or [])[:3] if isinstance(a, str) and norm(a) != norm(name)]
        for q in queries:
            for r in S.wiki_search(q, limit=4):
                cand = S.wiki_page(r["title"])
                if about_the_dance(cand, name, names, refused) and re.search(r"danc", (cand.get("text") or "")[:3000], re.I):
                    wp = cand; break
            if wp:
                break
    if wp:
        ev["wikipedia"] = {"title": wp["title"], "url": wp["url"], "qid": wp.get("qid"), "categories": wp.get("categories", [])[:30],
                           "text": _trim(wp["text"], 16000), "image": wp.get("image")}
        ev["sources"].append(wp["url"])
    # the entry's own QID is trusted unless its own page was rejected (then it probably points at the same wrong subject)
    qid = ((wp or {}).get("qid") or d.get("wikidata_qid")) if own_page_rejected else (d.get("wikidata_qid") or (wp or {}).get("qid"))
    if qid and qid in refused:        # the entry's own item is the one a wrong page belonged to
        qid = (wp or {}).get("qid") if (wp or {}).get("qid") not in refused else None
    wd = S.wikidata_entity(qid) if qid else None
    if wd:
        labels = S.wikidata_labels([v for k in ("country_of_origin", "country", "heritage_designation", "instance_of", "subclass_of", "genre", "influenced_by", "location") for v in wd["claims"].get(k, []) if isinstance(v, str)])
        facts = {}
        for k, vals in wd["claims"].items():
            facts[k] = [labels.get(v, v) if isinstance(v, str) else v for v in vals]
        ev["wikidata"] = {"qid": qid, "description": wd.get("description"), "aliases": wd.get("aliases"), "labels": wd.get("labels"), "facts": facts, "url": "https://www.wikidata.org/wiki/" + qid}
        ev["sources"].append(ev["wikidata"]["url"])
        # other-language articles for depth
        extra = []
        for lang in lang_order(d, (facts.get("country_of_origin") or []) + (facts.get("country") or [])):
            t = (wd.get("sitelinks") or {}).get(lang + "wiki")
            if t and len(extra) < 4:
                try:
                    api = f"https://{lang}.wikipedia.org/w/api.php"
                    from urllib.parse import urlencode
                    from .common import get_json
                    j = get_json(api + "?" + urlencode({"action": "query", "prop": "extracts", "explaintext": "1", "titles": t, "format": "json", "formatversion": "2", "redirects": "1"}))
                    p = ((j.get("query") or {}).get("pages") or [{}])[0]
                    if p.get("extract") and len(p["extract"]) > 600:
                        url = f"https://{lang}.wikipedia.org/wiki/" + t.replace(" ", "_")
                        extra.append({"lang": lang, "title": t, "url": url, "text": _trim(p["extract"], 8000)})
                        ev["sources"].append(url)
                except Exception as e:
                    warn("other-lang wiki", lang, t, e)
        if extra:
            ev["wikipedia_other"] = extra
    # UNESCO: exact (or near-exact) title match = the inscription itself; a whole-word hit = related inscription (evidence only)
    try:
        from .common import similarity
        idx = S.unesco_ich_index()
        nn = norm(name)
        best = None
        for e in idx:
            tt = norm(e.get("title"))
            if not tt or not nn:
                continue
            if tt == nn or similarity(tt, nn) >= 0.85:
                best = (e, True); break
            if len(nn) >= 5 and re.search(r"\b" + re.escape(nn) + r"\b", tt) and best is None:
                best = (e, False)
        if best:
            h, exact = best
            ev["unesco"] = {"ref": h.get("ref"), "title": h.get("title"), "countries": h.get("countries"), "year": h.get("year"),
                            "url": h.get("url") or f"https://ich.unesco.org/en/RL/{h.get('ref')}", "description": h.get("description") or "",
                            "type": h.get("type"), "exact": exact}
            ev["sources"].append(ev["unesco"]["url"])
    except Exception as e:
        warn("unesco match", e)
    # digitised books (Internet Archive): passages around the dance's name, for depth beyond the encyclopedias
    try:
        aliases = list(d.get("aliases") or []) + list(((ev.get("wikidata") or {}).get("aliases") or [])[:3])
        books = S.archive_passages(name, aliases=aliases) if len(norm(name)) >= 4 else []
        if books:
            ev["books"] = books
            ev["sources"] += [b["url"] for b in books]
    except Exception as e:
        warn("archive passages", name, e)
    # sources an editor added by hand (pipeline_state/sources_extra.json): {slug: [{url, tier, note}]} — fetched as plain text
    try:
        extra = (load_state("sources_extra.json", {}) or {}).get(d.get("slug") or "", []) or []
        got = []
        for x in extra[:6]:
            u = (x.get("url") or "").strip()
            if not u or not u.startswith("http"):
                continue
            txt = S.page_text(u)
            if txt and len(txt) > 300:
                got.append({"url": u, "tier": (x.get("tier") or "other"), "note": (x.get("note") or "")[:200], "text": txt})
                ev["sources"].append(u)
        if got:
            ev["extra"] = got
    except Exception as e:
        warn("sources_extra", d.get("slug"), e)
    # Commons images (licensed)
    if ev.get("wikipedia"):
        ev["images"] = S.commons_images_for_page(ev["wikipedia"]["title"], limit=12)[:8]
    ev["text_hash"] = sha1(json.dumps([ev.get("wikipedia", {}).get("text", ""), [x["text"] for x in ev.get("wikipedia_other", [])], [b.get("passages") for b in ev.get("books", [])]]))
    return ev

def _source_texts(ev):
    texts = {}
    if ev.get("wikipedia"):
        texts[ev["wikipedia"]["url"]] = ev["wikipedia"]["text"]
    for x in ev.get("wikipedia_other", []):
        texts[x["url"]] = x["text"]
    if ev.get("wikidata"):
        texts[ev["wikidata"]["url"]] = json.dumps(ev["wikidata"]["facts"], ensure_ascii=False) + " " + str(ev["wikidata"].get("description") or "") + " " + " ".join(ev["wikidata"].get("aliases") or [])
    if ev.get("unesco"):
        u = ev["unesco"]
        texts[u["url"]] = " ".join(str(x) for x in (u.get("title"), u.get("countries"), u.get("year"), u.get("type"), u.get("description")) if x)
    for b in ev.get("books", []):
        texts[b["url"]] = "\n".join(b.get("passages") or [])
    for x in ev.get("extra", []):
        texts[x["url"]] = x["text"]
    return texts

def _vnorm(s):
    """Quote matching for every script: case-folded, accent-free, letters and digits of ANY alphabet kept.
    norm() keeps a-z0-9 only, so a quote from a Russian, Japanese, Hindi or Arabic article could never be verified."""
    s = unicodedata.normalize("NFKD", str(s or "")).casefold()
    return re.sub(r"[\W_]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip()

def _quote_in(q, t):
    """q, t normalised the same way. Words when the script has spaces; characters when it does not (Chinese, Japanese, Thai)."""
    w = q.split()
    if len(w) >= 4:
        if q in t:
            return True
        grams = [" ".join(w[i:i + 5]) for i in range(max(1, len(w) - 4))]   # fuzzy: 5-gram overlap
        return sum(1 for g in grams if g in t) / max(1, len(grams)) >= 0.6
    qq, tt = q.replace(" ", ""), t.replace(" ", "")
    if len(qq) < 12 or qq.isascii():
        return False
    if qq in tt:
        return True
    grams = [qq[i:i + 8] for i in range(max(1, len(qq) - 7))]
    return sum(1 for g in grams if g in tt) / max(1, len(grams)) >= 0.6

def verify_claims(claims, ev):
    """Check each claim's quote against the fetched source text. Returns (verified_claims, stats)."""
    raw = _source_texts(ev)
    texts = {u: norm(t) for u, t in raw.items()}
    wide = {}
    out, ok = [], 0
    for c in claims or []:
        q = norm(c.get("quote") or "")
        src = c.get("source") or ""
        key = src if src in texts else None
        if key is None:  # tolerate URL variants (mobile, trailing slash)
            for u in texts:
                if src and (u.rstrip("/") == src.rstrip("/") or norm(u) == norm(src)):
                    key = u; break
        t = texts.get(key)
        supported = bool(t and len(q.split()) >= 4 and _quote_in(q, t))
        if not supported and key and not str(c.get("quote") or "").isascii():
            if key not in wide:
                wide[key] = _vnorm(raw[key])
            supported = _quote_in(_vnorm(c.get("quote")), wide[key])
        c = dict(c, supported=supported)
        ok += 1 if supported else 0
        out.append(c)
    n = len(out)
    return out, {"claims": n, "supported": ok, "rate": round(ok / n, 3) if n else 0.0}

def verify_albums(albums, max_n=8):
    verified, unverified = [], []
    for a in (albums or [])[:max_n]:
        t, ar = (a.get("title") or "").strip(), (a.get("artist") or "").strip()
        if not t or not ar:
            continue
        rg = S.mb_search_release_group(ar, t)
        if rg:
            verified.append({"title": rg["title"], "artist": rg["artist"] or ar, "year": (rg.get("first_release_date") or "")[:4] or None,
                             "mbid": rg["mbid"], "musicbrainz_url": rg["url"], "type": rg.get("type"), "source": a.get("source"), "verified": True})
        else:
            unverified.append(dict(a, verified=False))
    return verified, unverified

def _s(v, sep="\n\n"):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return sep.join(_s(x, sep) for x in v if x not in (None, ""))
    if isinstance(v, dict):
        return sep.join(f"{k}: {_s(x, sep)}" for k, x in v.items())
    return str(v)

def normalize(comp):
    """Coerce the model output into the shapes the rest of the pipeline expects."""
    if not isinstance(comp, dict):
        return None
    c = dict(comp)
    for k in ("name", "tagline", "insight", "profile", "profile_long", "era", "country", "region", "family", "sacred_note"):
        c[k] = _s(c.get(k), " ").strip() if k != "profile_long" else _s(c.get(k)).strip()
    secs = c.get("sections") if isinstance(c.get("sections"), dict) else {}
    c["sections"] = {k: _s(v).strip() for k, v in secs.items()}
    if not c["profile_long"] and c["sections"]:
        c["profile_long"] = "\n\n".join(v for v in c["sections"].values() if v)
    for k in ("aliases", "related", "gaps"):
        v = c.get(k)
        c[k] = [str(x).strip() for x in v if str(x).strip()] if isinstance(v, list) else ([str(v).strip()] if v else [])
    c["claims"] = [x for x in (c.get("claims") or []) if isinstance(x, dict)]
    c["albums"] = [x for x in (c.get("albums") or []) if isinstance(x, dict)]
    t = c.get("teaching") if isinstance(c.get("teaching"), dict) else {}
    steps = t.get("basic_steps")
    t["basic_steps"] = [str(x).strip() for x in steps if str(x).strip()] if isinstance(steps, list) else ([str(steps)] if steps else [])
    for k in ("rhythm", "formation", "level_notes"):
        t[k] = _s(t.get(k), " ").strip()
    c["teaching"] = t
    ip = c.get("interaction_profile") if isinstance(c.get("interaction_profile"), dict) else {}
    c["interaction_profile"] = {k: [{"description": str(x.get("description") or "")[:1200], "source": str(x.get("source") or "")[:1000]} for x in (ip.get(k) or []) if isinstance(x, dict) and x.get("description") and x.get("source")] if isinstance(ip.get(k), list) else [] for k in ("learning_units", "prerequisites", "feedback_rules", "social_formats")}
    # legacy presentation structures: keep dicts/lists in a predictable shape, strings trimmed, nothing invented
    mp = c.get("music_profile") if isinstance(c.get("music_profile"), dict) else {}
    for k in ("tempo_bpm", "meter", "rhythm_pattern", "vocal_style", "musical_form", "sound_description"):
        mp[k] = _s(mp.get(k), " ").strip()
    for k in ("instruments", "mood_keywords"):
        v = mp.get(k); mp[k] = [str(x).strip() for x in v if str(x).strip()] if isinstance(v, list) else ([str(v).strip()] if v else [])
    mp["reference_recordings"] = [x for x in (mp.get("reference_recordings") or []) if isinstance(x, dict)]
    c["music_profile"] = mp
    mv = c.get("movement_profile") if isinstance(c.get("movement_profile"), dict) else {}
    for k in ("posture", "footwork", "arms_and_hands", "hips_and_torso", "formation_and_space", "partnering", "tempo_feel", "levels_and_jumps", "difficulty", "what_to_avoid"):
        mv[k] = _s(mv.get(k), " ").strip()
    mv["signature_moves"] = [x for x in (mv.get("signature_moves") or []) if isinstance(x, dict)]
    c["movement_profile"] = mv
    eb = c.get("episode_brief") if isinstance(c.get("episode_brief"), dict) else {}
    for k in ("title_hook", "logline", "instructor_persona", "music_cue"):
        eb[k] = _s(eb.get(k), " ").strip()
    for k in ("beats", "visual_motifs"):
        v = eb.get(k); eb[k] = [str(x).strip() for x in v if str(x).strip()] if isinstance(v, list) else ([str(v).strip()] if v else [])
    eb["lesson_ladder"] = [x for x in (eb.get("lesson_ladder") or []) if isinstance(x, dict)]
    c["episode_brief"] = eb
    c["connections"] = [x for x in (c.get("connections") or []) if isinstance(x, dict) and x.get("name")]
    c["is_sacred"] = bool(c.get("is_sacred"))
    c["unesco"] = bool(c.get("unesco"))
    try:
        c["confidence"] = float(c.get("confidence") or 0)
    except Exception:
        c["confidence"] = 0.0
    # honest gaps in one canonical wording, everywhere a string can carry prose
    for k in ("tagline", "insight", "profile", "profile_long", "sacred_note"):
        c[k] = canon_placeholder(c[k])
    c["sections"] = {k: canon_placeholder(v) for k, v in c["sections"].items()}
    for k in ("rhythm", "formation", "level_notes"):
        t[k] = canon_placeholder(t[k])
    t["basic_steps"] = [canon_placeholder(x) for x in t["basic_steps"]]
    def _clean_list(v):
        out = []
        for x in v:
            if isinstance(x, str):
                x = canon_placeholder(x)
                if x and x != PLACEHOLDER:
                    out.append(x)
            elif isinstance(x, dict):
                x = {kk: canon_placeholder(vv) if isinstance(vv, str) else vv for kk, vv in x.items()}
                if (x.get("name") or x.get("title") or x.get("level") or "x") != PLACEHOLDER:
                    out.append(x)
            else:
                out.append(x)
        return out
    for dct in (mp, mv, eb):
        for k, v in list(dct.items()):
            if isinstance(v, str):
                dct[k] = canon_placeholder(v)
            elif isinstance(v, list):
                dct[k] = _clean_list(v)
    c["connections"] = _clean_list(c["connections"])
    c["gaps"] = [_reduce_source_talk(x) for x in c["gaps"]]   # gaps keep their wording (they steer the next pass)
    ts = str(c.get("tradition_status") or "").strip().lower()
    c["tradition_status"] = ts if ts in ("living", "revived", "historical", "unknown") else "unknown"
    ad = c.get("adaptations") if isinstance(c.get("adaptations"), dict) else {}
    out_ad = {}
    for who, keys in (("seniors", ("seated_version", "standing_version", "tempo_and_range", "counts")), ("children", ("game_version", "duration_minutes", "counts"))):
        sub = ad.get(who) if isinstance(ad.get(who), dict) else {}
        o = {k: canon_placeholder(_s(sub.get(k), " ").strip()) for k in keys}
        o["avoid"] = _clean_list(sub.get("avoid") or []) if isinstance(sub.get("avoid"), list) else ([str(sub.get("avoid")).strip()] if sub.get("avoid") else [])
        out_ad[who] = o
    out_ad["derived"] = True   # teaching material derived from the movement profile, not a fact about the dance
    if c["is_sacred"]:
        out_ad = {"withheld": "sacred or restricted dance: no teaching adaptations", "derived": True}
    c["adaptations"] = out_ad
    keep_to_the_sources(c)
    no_compositions(c)
    return c


SILENT = "the sources do not describe the footwork: no version for older people or for children is derived"


def keep_to_the_sources(c, withheld=False):
    """What the writer may not fill, taken out of a profile in place (22 December 2026; VULNERABILITIES.md, J45 and J51).

    A second reader of the library found 203 profiles that list "basic steps" while their own movement section says the
    footwork is "not described in sources", and found steps, drills, a seated version, a children's game and an instructor
    written for dances the writer itself called sacred. The contract asked for a ladder of lessons with drills and a
    credible instructor for every dance, and a model asked for a thing writes it. The contract now says what may not be
    filled (rule 13), and this function holds every profile to it, new or stored, because a contract a model is given is
    not a rule that is kept. Returns the names of what it took out; an empty list when the profile already keeps the rule."""
    if not isinstance(c, dict):
        return []
    mv = c.get("movement_profile") if isinstance(c.get("movement_profile"), dict) else {}
    teach, eb, ad = c.get("teaching"), c.get("episode_brief"), c.get("adaptations")
    # withheld: the catalogue holds this dance back for any reason (its own mark, a reading, its family, its twin): the
    # working record of such a dance keeps no step list either (26 December 2026, J61: 36 records did)
    sacred, silent = bool(c.get("is_sacred")) or bool(withheld), _said_not(mv.get("footwork"))
    if not (sacred or silent):
        return []
    took = []
    if isinstance(teach, dict) and teach.get("basic_steps"):
        teach["basic_steps"] = []
        took.append("basic_steps")
    if sacred and isinstance(teach, dict) and isinstance(teach.get("level_notes"), str) and not _said_not(teach.get("level_notes")):
        teach["level_notes"] = ""             # "Beginners should focus on the landing before attempting maximum height": advice to a learner of a dance that is not taught
        took.append("level_notes")
    if isinstance(eb, dict) and eb.get("lesson_ladder"):
        eb["lesson_ladder"] = []
        took.append("lesson_ladder")
    if sacred and isinstance(eb, dict) and str(eb.get("instructor_persona") or "").strip() and not _said_not(eb.get("instructor_persona")):
        eb["instructor_persona"] = ""
        took.append("instructor_persona")
    if isinstance(ad, dict) and not ad.get("withheld") and any(isinstance(ad.get(who), dict) and any(v for v in ad[who].values()) for who in ("seniors", "children")):
        c["adaptations"] = {"withheld": "sacred or restricted dance: no teaching adaptations" if sacred else SILENT, "derived": True}
        took.append("adaptations")
    return took

WRITER_ALONE = "not written: nothing in the sources teaches it"


def no_compositions(c):
    """What a writer composed from nothing, taken out of a profile in place (26 December 2026; VULNERABILITIES.md, J62).

    The contract asked every profile for a ladder of lessons with drills, "a credible instructor" and versions for seniors
    and for children that "are allowed to go beyond the sources". On 22 December these were taken out where the sources
    do not describe the footwork. They stood in the open file of every other dance: an instructor nobody met, drills no
    teacher gave, a seated version with a tempo, each marked "derived" and offered beside what the sources say. The
    contract no longer asks for them and a profile written from now carries none. Returns what it took out."""
    if not isinstance(c, dict):
        return []
    took = []
    eb, ad = c.get("episode_brief"), c.get("adaptations")
    if isinstance(eb, dict):
        if eb.get("lesson_ladder"):
            eb["lesson_ladder"] = []
            took.append("lesson_ladder")
        if str(eb.get("instructor_persona") or "").strip():
            eb["instructor_persona"] = ""
            took.append("instructor_persona")
    if isinstance(ad, dict) and not ad.get("withheld"):
        c["adaptations"] = {"withheld": WRITER_ALONE, "derived": True}
        took.append("adaptations")
    return took


NOT_A_DANCE = re.compile(r"\b(song|single|album|extended play|EP|remix|band|musical group|music group|girl group|boy band|duo|film|movie|television|tv series|"
                         r"video game|award|prize|school|university|college|football|sports? club|given name|"
                         r"singer|musician|rapper|composer|actor|actress|dancer|choreographer|anthropologist|kickboxer|skater|politician|writer|model)\b", re.I)
PERSON_OR_WORK = {"human", "song", "single", "album", "extended play", "remix album", "musical group", "band", "film", "video game", "award", "given name",
                  "school", "high school", "association football club", "television series", "musical duo", "studio album", "live album", "compilation album"}
PERSON_CATEGORY = re.compile(r"^(?:\d{3,4}s? (?:BC )?births|\d{3,4}s? (?:BC )?deaths|living people|possibly living people|year of (?:birth|death) (?:missing|unknown|uncertain).*)$", re.I)
# a work is named by a category that begins with its year ("2008 songs", "1950s songs", "1952 Italian-language films"): "Ukrainian
# folk songs" and "Indian dance films" also stand on articles about a dance and about its music
WORK_CATEGORY = re.compile(r"^\d{4}s? (?:.* )?(songs|singles|albums|EPs|films|video games)$|\b(television (?:series|shows|programmes|programs)|awards|award categories|"
                           r"football clubs|high schools|musical groups|music groups|musical duos|given names|surnames)\b", re.I)
NAME_WORDS_LEFT_OUT = {"dance", "dances", "the", "of", "in", "and", "de", "la", "el", "folk", "style", "a", "du", "des", "le"}


def _name_words(text):
    text = urllib.parse.unquote(str(text or "")).replace("_", " ").lower()
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))       # Sōran is Soran
    text = re.sub(r"\([^)]*\)", " ", text)
    return {w for w in re.sub(r"[^\w ]+", " ", text).split() if w not in NAME_WORDS_LEFT_OUT}


def title_is_the_name(title, names):
    """The article's title and one of the dance's names are the same words: "Macarena (song)" for Macarena, "Sōran Bushi"
    for Soran Bushi. A shared word is not enough: the profile of American Rhythm, the ballroom category, was written whole
    from "Rhythm Is a Dancer", a single of 1992, and one of its other names is Rhythm (26 December 2026)."""
    tw = _name_words(title)
    return bool(tw) and any(_name_words(n) == tw for n in names or [])


def other_subject(title, names, categories=(), kinds=(), said=""):
    """What an article is about, when it is not about the dance: a person, a song, an album, a band, a film, an award, a
    school, a club. None when its title is one of the dance's names (title_is_the_name), or when nothing says so.

    categories: the article's own categories ("1918 births", "2008 songs"). kinds and said: what the article's own item
    says it is, when the caller has them. An article about a wider subject (Dance in Thailand) or about another dance is
    not named here: a rule cannot tell those from the right article, a reading can."""
    if not title or title_is_the_name(title, names):
        return None
    for c in categories or []:
        c = str(c)
        if PERSON_CATEGORY.match(c.strip()):
            return "a person (category: %s)" % c
        m = WORK_CATEGORY.search(c.strip())
        if m:
            return "%s (category: %s)" % ((m.group(1) or m.group(2)).lower(), c)
    hit = sorted({str(k).lower() for k in (kinds or [])} & PERSON_OR_WORK)
    said = str(said or "")
    if hit:
        return ", ".join(hit) + (": " + said if said else "")
    m = NOT_A_DANCE.search(said)
    if not m or (re.search(r"\bdances?\b", said, re.I) and m.group(0).lower() not in ("dancer", "choreographer")):
        return None
    return m.group(0).lower() + ": " + said


def wrong_page(rec):
    """The article a profile was written from is about something else: a person, a song, an album, a band, a film, an award,
    a school (26 December 2026; VULNERABILITIES.md, J63).

    Found when the place of a tempo was kept: the 124 of American Rhythm stood in the article of a song. A count of every
    researched record found 305 whose article's title shares no word with the dance's name; read by name, most are wider
    articles that speak of the dance (Dance in Thailand, Georgian dance), and some are not about a dance at all: Gagá of
    the Dominican Republic was written from the article of a Lady Gaga song, Makaya from a Grammy award, Katrilli from an
    album, Kalela from the article of the anthropologist who studied it. The test that let them in (page_fits) takes any
    article that says the name in its opening. This rule names only what the record itself can show: the article's own
    categories, and what the article's own item says it is. Returns {"title", "url", "qid", "is"} or None."""
    if not isinstance(rec, dict):
        return None
    ev = rec.get("evidence") if isinstance(rec.get("evidence"), dict) else {}
    wp = ev.get("wikipedia") if isinstance(ev.get("wikipedia"), dict) else {}
    title = wp.get("title") or ""
    if not title:
        return None
    prof = rec.get("profile") if isinstance(rec.get("profile"), dict) else {}
    names = [rec.get("name"), str(rec.get("slug") or "").replace("-", " ")] + [a for a in (prof.get("aliases") or rec.get("aliases") or []) if isinstance(a, str)][:8]
    wd = ev.get("wikidata") if isinstance(ev.get("wikidata"), dict) else {}
    own_item = bool(wd) and (not wp.get("qid") or not wd.get("qid") or wp.get("qid") == wd.get("qid"))       # the facts kept are of the article's own item
    what = other_subject(title, names, wp.get("categories") or [], ((wd.get("facts") or {}).get("instance_of") or []) if own_item else (), wd.get("description") if own_item else "")
    return {"title": title, "url": wp.get("url"), "qid": wp.get("qid"), "is": what} if what else None


def _kinds_of(qid):
    """What an article's own item says it is: (names of what it is an instance of, its description). ([], "") when the
    item cannot be read: a lookup that did not answer names nothing."""
    try:
        wd = S.wikidata_entity(qid) if qid else None
        if not wd:
            return [], ""
        ids = [v for v in ((wd.get("claims") or {}).get("instance_of") or []) if isinstance(v, str)]
        labels = S.wikidata_labels(ids) if ids else {}
        return [labels.get(v, v) for v in ids], wd.get("description") or ""
    except Exception:
        return [], ""


def about_the_dance(cand, name, names, refused=()):
    """A fetched article may be the one a dance is researched from: it fits (page_fits), it was not refused for this dance
    before, and it is not the article of a person or a work that happens to say the name in its opening."""
    if not cand or not page_fits(cand, name):
        return False
    if cand.get("url") in refused or cand.get("title") in refused or (cand.get("qid") and cand.get("qid") in refused):
        return False
    if title_is_the_name(cand.get("title"), names):
        return True
    if other_subject(cand.get("title"), names, cand.get("categories") or []):
        return False
    kinds, said = _kinds_of(cand.get("qid"))
    return not other_subject(cand.get("title"), names, (), kinds, said)


TEMPO_FIGURE = re.compile(r"(?<!\d)(\d{2,3})(?!\d)")
TEMPO_WORD = re.compile(r"per minute|bpm|b\.p\.m|tempo|mpm|m\.p\.m|beats|bars|metronom|minut|мин|拍|分钟", re.I)
NO_TEMPO = "not described in sources"


def tempo_where(tempo, texts):
    """Where a figure of the stated tempo stands in a text the writer was given, beside a word of tempo: the address of the
    text and the words around the figure, so that a reader can see it for himself. `texts` is {address: text}, or a list of
    texts. None when no figure stands anywhere; {} when the tempo is given without a figure (nothing to look for)."""
    figures = TEMPO_FIGURE.findall(str(tempo or ""))
    if not figures:
        return {}
    pairs = texts.items() if isinstance(texts, dict) else enumerate(texts)
    for address, text in pairs:
        text = str(text or "")
        for n in sorted(set(figures)):
            for m in re.finditer(r"(?<!\d)%s(?!\d)" % n, text):
                if TEMPO_WORD.search(text[max(0, m.start() - 80): m.end() + 80]):
                    return {"in": address if isinstance(address, str) else None, "words": re.sub(r"\s+", " ", text[max(0, m.start() - 60): m.end() + 60]).strip()}
    return None


def tempo_stands(tempo, texts):
    """True when a figure of the stated tempo stands in a text the writer was given, beside a word of tempo; True also
    when the tempo is given without a figure, since there is then no figure to look for."""
    return tempo_where(tempo, texts) is not None


def keep_tempo_to_the_sources(c, texts):
    """A tempo no source gives is not kept (26 December 2026; VULNERABILITIES.md, J59).

    The contract asks the writer for a tempo "a composer needs", and a model asked for a figure writes one. On 26 December
    439 profiles stated a tempo in figures. Three were read against their article that day (Madison "30-44", the Pony
    "115-130", the Ländler "60 to 180 beats per minute"): none of the three articles gives any tempo. Of the 83 dances for
    which a free recording had been measured, the measure said otherwise than the profile for 23. Such a figure would go
    into a music order as if a source had given it. Returns the tempo that was taken out, or None."""
    mp = c.get("music_profile") if isinstance(c, dict) and isinstance(c.get("music_profile"), dict) else None
    if not mp or _said_not(mp.get("tempo_bpm")) or tempo_stands(mp.get("tempo_bpm"), texts):
        return None
    was = mp["tempo_bpm"]
    mp["tempo_bpm"] = NO_TEMPO
    return was


def tempo_pass(rep, by, budget, results_dir=None):
    """The stored profiles, a few each night: the texts of each are fetched again (no model is asked) and its tempo is held
    to them. A record is looked at once; what was written is kept beside the verdict (tempo_check), not in the profile."""
    import datetime as _dt
    results_dir = results_dir or RESULTS_DIR
    week_ago = (_dt.date.fromisoformat(now_iso()[:10]) - _dt.timedelta(days=7)).isoformat()
    done = 0
    for path in sorted(glob.glob(os.path.join(results_dir, "*.json"))):
        if done >= budget:
            break
        rec = jload(path, None)
        if not isinstance(rec, dict) or rec.get("status") != "researched":
            continue
        seen = rec.get("tempo_check")
        # looked at already, unless its figure was let stand before the place of a figure was kept (the first sixty, 26 December)
        if isinstance(seen, dict) and not (seen.get("stands_in_the_sources") and "where" not in seen):
            continue
        if str(rec.get("tempo_asked") or "") > week_ago:      # its texts were not reached this week: the others are not kept waiting behind it
            continue
        mp = (rec.get("profile") or {}).get("music_profile") or {}
        if _said_not(mp.get("tempo_bpm")) or not TEMPO_FIGURE.search(str(mp.get("tempo_bpm") or "")):
            continue
        slug = rec.get("slug") or os.path.basename(path)[:-5]
        try:
            ev = gather_evidence(dict(by.get(slug) or {}, slug=slug, name=rec.get("name") or slug, wikipedia_url=rec.get("wikipedia_url") or (by.get(slug) or {}).get("wikipedia_url")))
            texts = _source_texts(ev)
        except Exception as e:
            warn("tempo check", slug, e)
            texts = {}
        done += 1
        if not any(str(t or "").strip() for t in texts.values()):
            rep.inc("tempo_texts_not_reached")          # nothing was read: nothing is concluded, and the record is asked again in a week
            rec["tempo_asked"] = now_iso()[:10]
            jsave(path, rec)
            continue
        rec.pop("tempo_asked", None)
        where = tempo_where(mp.get("tempo_bpm"), texts)          # the place is kept with the verdict: a reader can see the figure for himself
        was = keep_tempo_to_the_sources(rec["profile"], texts)
        rec["tempo_check"] = {"on": now_iso()[:10], "stands_in_the_sources": was is None, **({"was": was} if was is not None else {"where": where or {}})}
        jsave(path, rec)
        rep.inc("tempo_stands_in_the_sources" if was is None else "tempo_taken_out")
    return done


def compose(d, ev, llm, prev_gaps=None):
    """Ask the model for the structured profile. Returns dict or None."""
    src_blocks = []
    if ev.get("wikipedia"):
        src_blocks.append(f"SOURCE: {ev['wikipedia']['url']}\n{ev['wikipedia']['text']}")
    for x in ev.get("wikipedia_other", []):
        src_blocks.append(f"SOURCE: {x['url']} (language: {x['lang']})\n{x['text']}")
    if ev.get("wikidata"):
        src_blocks.append(f"SOURCE: {ev['wikidata']['url']}\nWikidata facts: {json.dumps(ev['wikidata']['facts'], ensure_ascii=False)}\nDescription: {ev['wikidata'].get('description')}\nAliases: {ev['wikidata'].get('aliases')}")
    if ev.get("unesco"):
        u = ev["unesco"]
        kind = "this dance's own inscription" if u.get("exact") else "a RELATED inscription (not this dance itself; do not claim this dance is inscribed)"
        src_blocks.append(f"SOURCE: {u['url']}\nUNESCO Intangible Cultural Heritage, {kind}: {u.get('title')} ({u.get('countries')}, {u.get('year')}, {u.get('type')})\n{u.get('description')}")
    for b in ev.get("books", []):
        head = f"SOURCE: {b['url']}\nDigitised book: {b.get('title')} ({b.get('year') or 'year unknown'}); passages that mention the dance (quote only from these passages):"
        src_blocks.append(head + "\n" + "\n[...]\n".join(b.get("passages") or []))
    for x in ev.get("extra", []):
        tier = x.get("tier") or "other"
        trust = {"scholarly": "peer-reviewed or academic: trust for facts and history", "archive": "museum, library or archive: trust for facts and history",
                 "practitioner": "a teacher's or dance school's page: best for technique, counts, music and feel; weigh its history claims against the encyclopedias",
                 "press": "journalism: good for people, dates and events; weigh its technique claims"}.get(tier, "unverified web page: use with care")
        src_blocks.append(f"SOURCE: {x['url']}\nAdded by the editor ({tier} — {trust}). {x.get('note') or ''}\n{x['text']}")
    if not src_blocks:
        return None
    existing = {k: d.get(k) for k in ("name", "country", "region", "era", "tagline", "insight", "profile", "aliases", "related") if d.get(k)}
    gaps_note = ""
    lessons = (load_state("lessons_learned.json", {}) or {}).get("avoid") or []
    if lessons:
        gaps_note = "\nFAULTS THE QC JUDGE FOUND MOST OFTEN IN RECENT PAGES (avoid them): " + "; ".join(str(x) for x in lessons[:5])
    if prev_gaps:
        gaps_note = (gaps_note if lessons else "") + "\nGAPS LEFT BY THE PREVIOUS PASS (fill them if, and only if, the sources now allow it): " + "; ".join(str(g) for g in prev_gaps[:12])
    note = ((load_state("editor_notes.json", {}) or {}).get(d.get("slug") or "") or {}).get("note")
    if note:
        gaps_note += "\nEDITOR'S NOTE ON THE PREVIOUS VERSION (correct this; it overrides the existing entry): " + str(note)[:800]
    user = (f"DANCE: {d.get('name') or d.get('slug')}\nSLUG: {d.get('slug')}\nEXISTING CATALOGUE ENTRY (may be thin or partly wrong; prefer the sources): {json.dumps(existing, ensure_ascii=False)[:1500]}{gaps_note}\n\n"
            + "\n\n".join(src_blocks))
    system = EDITORIAL.format(regions=", ".join(REGIONS), families=", ".join(FAMILIES.keys()))
    system += """\nCONTINUING REQUIREMENTS RESEARCH: Ask what else this specific dance needs before excellent interactive teaching is possible, including needs absent from today's schema. Return activation_questions (at most 4), each {domain: research|video|rights|review|platform, question, why_needed, next_evidence, source}. The source must be an exact supplied evidence URL. Identify a concrete unanswered question and the evidence or experiment needed, not generic boilerplate or an invented answer. Consider competing methods/variants, hidden mechanics, learner outcomes, language/access, music, human partners and delivery limits where the source gives a reason. Empty list if no grounded new question. These are unreviewed research candidates, never permissions or approval. Keep all existing output limits."""
    return normalize(llm.json(system, user, strong=True, temperature=0.3, max_tokens=9000))

KEPT = {}   # slug -> why this run kept the existing profile instead of writing a new one (read by run())

def research_one(d, llm, sb=None):
    slug = d.get("slug") or slugify(d.get("name"))
    out_path = os.path.join(RESULTS_DIR, slug + ".json")
    ev = gather_evidence(d)
    prev = jload(out_path) or {}
    evidence_fingerprint = hashlib.sha256(json.dumps(_source_texts(ev), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    if d.get("_completion_retry"):
        followups = load_state("completion_followups.json", {}) or {}
        followups[slug] = {"checked_at": now_iso(), "evidence_fingerprint": evidence_fingerprint}
        save_state("completion_followups.json", followups)
        if (prev.get("status") == "researched" and prev.get("schema") == RESEARCH_SCHEMA
                and prev.get("evidence_fingerprint") == evidence_fingerprint
                and prev.get("readiness_question_revision") == 1):
            log(f"RESEARCH completion {slug}: evidence unchanged; no model call")
            return prev
    rec = {"slug": slug, "name": d.get("name"), "researched_at": now_iso(), "evidence": {k: v for k, v in ev.items() if k not in ("images",)},
           "images": ev.get("images", []), "status": "no_sources", "evidence_fingerprint": evidence_fingerprint}
    # keep the evidence texts out of the committed result (they are in the cache) but keep hashes + urls
    for k in ("wikipedia", "wikipedia_other"):
        if k in rec["evidence"]:
            if k == "wikipedia":
                rec["evidence"][k] = {kk: vv for kk, vv in rec["evidence"][k].items() if kk != "text"}
            else:
                rec["evidence"][k] = [{kk: vv for kk, vv in x.items() if kk != "text"} for x in rec["evidence"][k]]
    if "books" in rec["evidence"]:
        rec["evidence"]["books"] = [{kk: vv for kk, vv in b.items() if kk != "passages"} for b in rec["evidence"]["books"]]
    if "extra" in rec["evidence"]:
        rec["evidence"]["extra"] = [{kk: vv for kk, vv in x.items() if kk != "text"} for x in rec["evidence"]["extra"]]
    if not ev.get("wikipedia") and not ev.get("wikidata"):
        if prev.get("status") == "researched":   # a source outage must never erase a written profile
            warn("completion refresh found no sources; keeping existing research", slug)
            KEPT[slug] = "no_sources"
            return prev
        jsave(out_path, rec)
        return rec
    prev_gaps = list(((prev.get("profile") or {}).get("gaps") or [])[:8]) + [("class is missing: " + m) for m in ((prev.get("class_checklist") or {}).get("missing") or []) if m in CHECKLIST][:8]
    active_gaps = (((load_state("activation_gaps.json", {}) or {}).get("profiles") or {}).get("atlas:" + slug) or {}).get("gaps") or {}
    new_questions = [g for g in active_gaps.get("research", []) if g.startswith("Investigate:")]
    known_needs = [g for g in active_gaps.get("research", []) if not g.startswith("Investigate:")]
    # The composer accepts 12 hints. New questions must not disappear behind
    # the legacy field checklist before reaching the model.
    line = (((load_state("active_ready.json", {}) or {}).get("profiles") or {}).get(slug) or {}).get("missing") or []
    prev_gaps = ((["to be ACTIVE-READY this page still needs: " + ", ".join(line[:8])] if line else [])
                 + ["Active Profile needs: " + g for g in new_questions[:4] + known_needs[:2]]
                 + prev_gaps[:6])
    # what the episode pack could not fill (pipeline/episodes.py) is asked for too — the script layer tells research what it needs
    prev_gaps += [("the episode script is missing: " + g) for g in ((load_state("episode_gaps.json", {}) or {}).get(slug) or [])[:6] if isinstance(g, str)]
    comp = compose(d, ev, llm, prev_gaps=prev_gaps)
    if not comp:
        if prev.get("status") == "researched":   # a failed or switched-off writer must never erase a written profile
            warn("completion refresh failed; keeping existing research", slug)
            KEPT[slug] = "llm_failed"
            return prev
        rec["status"] = "llm_failed" if llm.enabled else "dry_run"
        if llm.enabled:
            jsave(out_path, rec)
        return rec
    claims, cstats = verify_claims(comp.get("claims"), ev)
    tempo_place = tempo_where(((comp.get("music_profile") or {}) if isinstance(comp.get("music_profile"), dict) else {}).get("tempo_bpm"), _source_texts(ev))
    tempo_was = keep_tempo_to_the_sources(comp, _source_texts(ev))      # a figure no source gives is not kept
    from .readiness_research import questions, REVISION
    questions_reviewed = isinstance(comp.get("activation_questions"), list)
    comp["activation_questions"] = questions(comp.get("activation_questions"), allowed_sources=set(ev.get("sources") or []), limit=4)
    verified_albums, unverified_albums = verify_albums(comp.get("albums"))
    try:   # licensed reference footage for the future generator (links only; nothing is downloaded)
        footage = S.footage_for(comp.get("name") or d.get("name") or slug, aliases=(comp.get("aliases") or [])[:3])
    except Exception as e:
        warn("footage", slug, e); footage = []
    iso, region_guess = country_lookup(comp.get("country") or d.get("country") or "")
    region = comp.get("region") if comp.get("region") in REGIONS else (region_guess or d.get("region"))
    fam = comp.get("family") if comp.get("family") in FAMILIES else None
    sacred_cue, cues = sacred_hint((comp.get("profile_long") or "") + " " + json.dumps(comp.get("sections") or {}))
    # the UNESCO flag needs the inscription itself or a verified claim that says so
    unesco_exact = bool((ev.get("unesco") or {}).get("exact"))
    comp["unesco"] = unesco_exact or (bool(comp.get("unesco")) and any(c.get("supported") and "unesco" in norm(c.get("text") or "") for c in claims))
    rec.update({
        "status": "researched",
        "profile": {k: comp.get(k) for k in ("name", "tagline", "insight", "profile", "profile_long", "sections", "era", "country", "aliases", "related", "is_sacred", "sacred_note", "unesco", "teaching",
                                             "music_profile", "movement_profile", "interaction_profile", "activation_questions", "episode_brief", "connections", "tradition_status", "adaptations", "confidence", "gaps")},
        "readiness_question_revision": REVISION if questions_reviewed else 0,
        "footage": footage,
        "schema": RESEARCH_SCHEMA, "movie_ready": movie_ready(comp), "class_checklist": class_checklist(comp, ev.get("images", []), verified_albums, footage),
        "books": [{k: b.get(k) for k in ("identifier", "title", "year", "url")} for b in ev.get("books", [])],
        "country_code": iso or d.get("country_code"), "region": region, "family": fam,
        "claims": claims, "citation": cstats,
        "albums": verified_albums, "album_candidates": unverified_albums,
        "sources": list(dict.fromkeys(ev.get("sources", []))),
        "sacred_cues": cues, "sacred_cue_flag": sacred_cue,
        "wikipedia_url": (ev.get("wikipedia") or {}).get("url") or d.get("wikipedia_url"),
        "wikidata_qid": (ev.get("wikidata") or {}).get("qid") or d.get("wikidata_qid"),
        "unesco_ref": (ev.get("unesco") or {}).get("ref") if (ev.get("unesco") or {}).get("exact") else None,
        "unesco_related": None if (ev.get("unesco") or {}).get("exact", True) else {k: (ev.get("unesco") or {}).get(k) for k in ("ref", "title", "url")},
        "coords": next(iter((ev.get("wikidata") or {}).get("facts", {}).get("coordinates", [])), None),
        "llm_calls": llm.calls,
        "tempo_check": {"on": now_iso()[:10], "stands_in_the_sources": tempo_was is None, **({"was": tempo_was} if tempo_was is not None else {"where": tempo_place or {}})},
    })
    jsave(out_path, rec)
    return rec

CHECKLIST = ("footwork_with_counts", "posture", "arms_and_hands", "formation", "tempo_or_meter", "instruments", "sound_description",
             "signature_moves", "story_beats", "hooks", "costume", "occasions", "notable_figures", "recordings", "images", "connections", "footage")
# 26 December 2026 (J62): "lesson_ladder" was an item of this list. No source teaches a ladder of lessons: the item asked the
# writer for one at every deepening pass ("class is missing: lesson_ladder") and counted a composition as something the class has.

def has_count_sequence(text):
    """A conservative structural check, not proof of pedagogical correctness.

    Require at least two explicit counts. Mere mentions of steps, beats or
    counting cannot satisfy this field. Non-counted traditions remain gaps for
    a future source-backed applicability rule rather than receiving invented counts.
    """
    if not isinstance(text, str) or _said_not(text):
        return False
    token = r"(?:[1-8]|one|two|three|four|five|six|seven|eight)"
    if re.search(rf"\b{token}\b(?:\s*[-–,&]\s*|\s+and\s+)\b{token}\b", text, re.I):
        return True
    return len(set(re.findall(rf"\b(?:count|beat)\s+({token})\b", text, re.I))) >= 2

def class_checklist(comp, rec_images=(), albums=(), footage=()):
    """What a fun, teachable class still lacks for this dance. Missing items steer the next deepening pass."""
    mp, mv, eb = comp.get("music_profile") or {}, comp.get("movement_profile") or {}, comp.get("episode_brief") or {}
    secs = comp.get("sections") or {}
    have = {
        "footwork_with_counts": _said(mv.get("footwork")) and has_count_sequence(mv.get("footwork")),
        "posture": _said(mv.get("posture")), "arms_and_hands": _said(mv.get("arms_and_hands")), "formation": _said(mv.get("formation_and_space")),
        "tempo_or_meter": (not _said_not(mp.get("tempo_bpm"))) or (not _said_not(mp.get("meter"))),
        "instruments": bool(mp.get("instruments")), "sound_description": _said(mp.get("sound_description")),
        "signature_moves": bool(mv.get("signature_moves")),
        "story_beats": len(eb.get("beats") or []) >= 5, "hooks": _said(comp.get("insight")) and _said(eb.get("title_hook")),
        "costume": _said(secs.get("costume_and_setting")), "occasions": _said(secs.get("occasions_and_meaning")),
        "notable_figures": _said(secs.get("notable_figures")), "recordings": bool(albums),
        "images": len(rec_images or []) >= 3, "connections": bool(comp.get("connections")), "footage": bool(footage),
    }
    missing = [k for k in CHECKLIST if not have.get(k)]
    return {"have": sum(1 for k in CHECKLIST if have.get(k)), "of": len(CHECKLIST), "missing": missing}

def _said_not(v):
    s = (v or "").strip().lower()
    return "not described" in s or "not in sources" in s or s in ("", "null", "none", "unknown")

def _said(v):
    """True when a movie-ready field carries real content rather than a 'not described' placeholder."""
    s = (v or "").strip().lower()
    return len(s) >= 25 and "not described" not in s and "not in sources" not in s

def movie_ready(comp):
    """A profile can drive an episode and a lesson when the music and movement DNA are both described from sources."""
    mp, mv, eb = comp.get("music_profile") or {}, comp.get("movement_profile") or {}, comp.get("episode_brief") or {}
    music = _said(mp.get("sound_description")) and (bool(mp.get("instruments")) or _said(mp.get("rhythm_pattern")))
    move = _said(mv.get("footwork")) and (_said(mv.get("posture")) or _said(mv.get("arms_and_hands")) or bool(mv.get("signature_moves")))
    story = len(eb.get("beats") or []) >= 5          # the writer's ladder of lessons is no part of it (26 December 2026, J62)
    return bool(music and move and story)

def pick_enrichment_targets(catalog, n):
    """Keep broad enrichment; reserve at most a third for published pack gaps.

    Explicit editorial work takes priority. Completion retries wait seven days,
    diversify by region, and consume the existing enrichment budget. Unchanged
    evidence is detected before composition, so retries need not spend model calls.
    """
    if n <= 0:
        return []
    done = load_state("research_index.json", {})
    gone = {k for k, v in load_state("audit.json", {}).items() if v.get("decision") in ("retire", "merge")}
    notes = load_state("editor_notes.json", {}) or {}
    extra = load_state("sources_extra.json", {}) or {}
    gaps = load_state("episode_gaps.json", {}) or {}
    active = (load_state("activation_gaps.json", {}) or {}).get("profiles") or {}
    qc = load_state("qc_index.json", {}) or {}
    followups = load_state("completion_followups.json", {}) or {}
    line = (load_state("active_ready.json", {}) or {}).get("profiles") or {}
    # The public export includes discoveries that may not yet be in Supabase.
    published = (jload("public/catalog/dances.app.json", {}) or {}).get("styles") or {}
    by_slug = {d["slug"]: d for d in catalog}
    for slug, d in published.items():
        by_slug.setdefault(slug, d)
    def flagged(slug):
        """An open editor note, or an extra source added after the last research pass, puts a page first in the queue."""
        prev = done.get(slug) or {}
        last = prev.get("researched_at", "")
        n = notes.get(slug) or {}
        if n.get("note") and not n.get("done_at"):
            return True
        return any((x.get("added") or "") > last[:10] for x in (extra.get(slug) or []) if isinstance(x, dict))
    scored, priority, finish = [], [], []
    media_only = {"a hero video", "the hero video's vision check", "licensed images (3 needed)", "licensed reference footage"}
    for d in by_slug.values():
        if d["slug"] in gone:
            continue
        prev = done.get(d["slug"]) or {}
        last = prev.get("researched_at", "")
        if flagged(d["slug"]):
            priority.append(d); continue
        if (prev.get("attempted_at") or "")[:10] >= _days_ago(7):
            continue   # the writer failed on this page within the week: the next runs go elsewhere
        checked = max(last, (followups.get(d["slug"]) or {}).get("checked_at") or "")
        research_gaps = [g for g in gaps.get(d["slug"], []) if g not in media_only]
        research_gaps += ((active.get("atlas:" + d["slug"]) or {}).get("gaps") or {}).get("research", [])
        if (prev.get("status") == "researched" and (qc.get(d["slug"]) or {}).get("publish_gate") == "publish"
                and research_gaps and checked[:10] < _days_ago(7)):
            finish.append((len((line.get(d["slug"]) or {}).get("missing") or []) or 99,
                           0 if any(g.startswith("Investigate:") for g in research_gaps) else 1,
                           -(prev.get("class_have") or 0), len(research_gaps), checked, d["slug"], d))
        if last and last[:10] >= _days_ago(60) and int(prev.get("schema") or 0) >= RESEARCH_SCHEMA:
            continue
        if prev.get("status") == "no_sources" and last and last[:10] >= _days_ago(60):
            continue   # nothing to read yet; try again in two months
        scored.append((completeness(d), d))
    # The dances people most want to learn go first (30 November 2026). 549 pages of the list had never been researched,
    # among them the best-known dances of the world (salsa, bachata, the tango, ballet, hip-hop): their older pages are
    # the fullest, so "the least complete first" kept them last, and a page without a research record cannot reach the
    # starting line. A page never researched for which the crawl found two or more lessons goes before the others: the
    # most lessons first, then the most praise from learners; after them the old order.
    lessons = jload("tutorial_results.json", {}) or {}
    def taught(d):
        if (done.get(d["slug"]) or {}).get("researched_at"):
            return (0, 0)
        ls = [l for l in ((lessons.get(d["slug"]) or {}).get("lessons") or []) if isinstance(l, dict)]
        return (len(ls), sum(int(l.get("pos") or 0) for l in ls))
    # Then the dances that researched pages name (2 December 2026). Flamenco, kizomba, the polka and some 280 other
    # pages of the list are named by the profiles of their neighbours and were never researched, so a mentor cannot
    # lead a learner from a dance to the one it grew out of. `near.py` counts them each night; the most named first.
    named = {r.get("slug"): int(r.get("named_by") or 0) for r in (((jload("public/catalog/near.json", {}) or {}).get("missing") or {}).get("named_and_never_researched") or []) if isinstance(r, dict)}
    def order(item):
        n_lessons, praise = taught(item[1])
        if n_lessons >= 2:
            return (0, -n_lessons, -praise, item[0])
        k = 0 if (done.get(item[1]["slug"]) or {}).get("researched_at") else named.get(item[1]["slug"], 0)
        return (1, -k, 0, item[0]) if k else (2, 0, 0, item[0])
    scored.sort(key=order)
    picked = priority[:n]
    finish.sort(key=lambda x: x[:-1])
    slots = min(int(os.environ.get("RESEARCH_COMPLETION_MAX", "5")), n // 3, n - len(picked))
    regions = set()
    # First cover different regions, then fill any remaining reserved slots.
    for diverse in (True, False):
        for *_, d in finish:
            if slots <= 0:
                break
            if any(p["slug"] == d["slug"] for p in picked):
                continue
            region = d.get("region") or "unknown"
            if diverse and region in regions:
                continue
            picked.append(dict(d, _completion_retry=True))
            regions.add(region)
            slots -= 1
    seen = {d["slug"] for d in picked}
    picked.extend(d for _, d in scored if d["slug"] not in seen)
    return picked[:n]

def _days_ago(n):
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=n)).strftime("%Y-%m-%d")

LOST_IN_A_ROW = 3   # research stops for the night after this many dances in a row were lost to the provider

def lost_to_provider(status, kept, unserved_before, unserved_after):
    """True when a dance was not written (or not deepened: the writer failed and the existing profile was kept) while a
    question of its writing got no answer of any kind from any model: all of them overloaded, limited, spent or
    unreachable, and the stage's waiting used up (LLM.unserved). That is the provider's night, not the dance's: the
    failed write is not counted against the candidate, and after LOST_IN_A_ROW such dances the stage stops, so the
    queue keeps its place and the night's time goes to the stages after it. A writer that answered and whose profile
    could not be used is the other case, and is counted as before. (On the night of 23 November 2026 the provider was
    overloaded for hours and seven candidates were charged a failed write that was not theirs.)"""
    return unserved_after > unserved_before and (bool(kept) or status == "llm_failed")

def run(budget_new=20, budget_enrich=20, only=None):
    rep = Report("research")
    llm = LLM()
    if not llm.enabled:
        rep.note("ENGINE OFF: no model is permitted (pipeline_state/spending_policy.json, or the key is missing). Nothing was researched and nothing was changed.")
        rep.inc("engine_off")
        return rep.finish()
    sb = Supabase()
    catalog = load_catalog(sb)
    index = load_state("research_index.json", {})
    cands = load_state("candidates.json", {})
    targets = []
    if only:
        by = {d["slug"]: d for d in catalog}
        for s in only:
            targets.append(("enrich", by.get(s) or cands.get(s) or {"slug": s, "name": s.replace("-", " ")}))
    else:
        queued = [c for c in cands.values() if c.get("status") == "queued"]
        queued.sort(key=lambda c: (0 if c.get("wikidata_qid") else 1, c.get("found_at", "")))
        # Before the writer: is it a dance, and does the atlas list it already? (14 December 2026, pipeline/screen.py.) From
        # 6 to 13 December the writer researched 258 new candidates and 43 were published; the others were not dances
        # (Colombia, Dance costume) or second pages of listed dances. Two cheap models read the candidate's own article;
        # SCREEN_BUDGET candidates a night, 0 = no reading and the queue goes to the writer as it did before.
        screen_budget = int(os.environ.get("SCREEN_BUDGET", "0") or 0)
        if screen_budget > 0:
            try:
                screen.run_block(llm, rep, cands, NameIndex(catalog), queued, screen_budget)
            except Exception as e:
                rep.error(f"screen: {e}")
                screen_budget = 0          # the reading broke: tonight the queue goes to the writer as before
            save_state("candidates.json", cands)
        picked = []
        for c in queued:
            if len(picked) >= budget_new:
                break
            if c.get("status") != "queued":
                continue                   # the reading took it out of the queue
            # screen: a dance move/step/figure (by article disambiguator or Wikidata description) is not researched
            desc = c.get("description")
            if not desc and c.get("wikidata_qid"):
                try:
                    desc = (S.wikidata_entity(c["wikidata_qid"]) or {}).get("description")
                except Exception as e:
                    warn("screen wikidata", c.get("slug"), e)
            lead = None
            if not move_like(c.get("name") or "", c.get("wikipedia_url"), desc) and c.get("wikipedia_url"):
                try:   # the article is fetched anyway for research (cached); its first sentence settles most of the rest
                    lead = ((S.wiki_page(c["wikipedia_url"]) or {}).get("text") or "")[:600]
                except Exception as e:
                    warn("screen wiki lead", c.get("slug"), e)
            if move_like(c.get("name") or "", c.get("wikipedia_url"), desc, lead):
                c["status"], c["screened_out"], c["screened_at"] = "screened_out", "dance move/step/figure: " + str(desc or (lead or "")[:100] or c.get("wikipedia_url"))[:120], now_iso()
                rep.inc("screened_out_move")
                log(f"RESEARCH screen {c.get('slug')}: not researched ({c['screened_out']})")
                continue
            if screen_budget > 0 and screen.waits(c):
                rep.inc("waiting_to_be_read")      # not handed to the writer unread: its reading comes on a later night
                continue
            picked.append(c)
        save_state("candidates.json", cands)
        targets += [("new", c) for c in picked]
        # The places the new candidates did not take go to the dances of the list (14 December 2026): a listed dance that
        # was never researched cannot reach the starting line, and 254 of them waited that day at about twenty a night.
        spare = max(0, budget_new - len(picked)) if budget_enrich > 0 else 0
        if spare:
            rep.inc("places_given_to_listed_dances", spare)
        targets += [("enrich", d) for d in pick_enrichment_targets(catalog, budget_enrich + spare)]
        # a profile written from a page about something else is written again first, with that page refused (J63)
        wrong = load_state("wrong_pages.json", {}) or {}
        if wrong and budget_enrich > 0:
            by_slug = {d["slug"]: d for d in catalog if isinstance(d, dict) and d.get("slug")}
            redo = [dict(by_slug.get(s) or {"slug": s, "name": (w.get("name") or s.replace("-", " "))})
                    for s, w in sorted(wrong.items(), key=lambda kv: (str((kv[1] or {}).get("found")), kv[0])) if isinstance(w, dict)][:min(10, budget_enrich)]
            again = {d["slug"] for d in redo}
            targets = [("enrich", d) for d in redo] + [t for t in targets if t[1].get("slug") not in again]
            rep.inc("written_again_with_a_page_refused", len(redo))
    # the pages a profile of a dance was wrongly written from are refused for that dance from then on, whoever researches it
    refused_pages = load_state("refused_pages.json", {}) or {}
    targets = [(kind, dict(d, refused_pages=refused_pages[d["slug"]]) if isinstance(d, dict) and refused_pages.get(d.get("slug")) else d) for kind, d in targets]
    rep.note(f"targets: {len(targets)} (llm enabled={llm.enabled})")
    import time
    deadline = time.time() + 60 * int(os.environ.get("RESEARCH_MAX_MINUTES", "180"))
    lost = 0   # dances in a row whose write got no answer from any model
    for kind, d in targets:
        slug = d.get("slug")
        if time.time() > deadline:   # slow models must not eat the run: the judge, the build and the report still have to happen today
            rep.note(f"time budget reached: {rep.counters.get('researched_researched', 0)} written, the rest wait for the next run")
            rep.inc("time_budget_reached")
            break
        if lost >= LOST_IN_A_ROW:   # the stage's waiting is used up and the models still do not answer: gathering sources for more dances would be thrown away
            rep.note(f"no model answered for {lost} dances in a row: {rep.counters.get('researched_researched', 0)} written, the rest wait for the next run")
            rep.inc("stopped_early")
            break
        unserved = llm.unserved
        try:
            KEPT.pop(slug, None)
            rec = research_one(d, llm, sb)
            unasked = lost_to_provider(rec["status"], KEPT.get(slug) == "llm_failed", unserved, llm.unserved)
            lost = lost + 1 if unasked else 0
            if slug in KEPT:   # the existing profile stands; remember the attempt so the queue moves on
                index[slug] = dict(index.get(slug) or {}, attempted_at=now_iso(), attempt=KEPT[slug])
                rep.inc("kept_existing")
                save_state("research_index.json", index)
                continue
            index[slug] = {"researched_at": rec["researched_at"], "status": rec["status"], "kind": kind, "schema": rec.get("schema"), "movie_ready": rec.get("movie_ready"),
                           "class_have": (rec.get("class_checklist") or {}).get("have"), "class_of": (rec.get("class_checklist") or {}).get("of"), "class_missing": (rec.get("class_checklist") or {}).get("missing"),
                           "tradition_status": (rec.get("profile") or {}).get("tradition_status"), "footage": len(rec.get("footage") or []),
                           "citation_rate": (rec.get("citation") or {}).get("rate"), "albums": len(rec.get("albums") or []), "images": len(rec.get("images") or [])}
            rep.inc("researched_" + rec["status"])
            if rec["status"] == "researched":
                notes = load_state("editor_notes.json", {}) or {}
                if (notes.get(slug) or {}).get("note") and not (notes.get(slug) or {}).get("done_at"):
                    notes[slug]["done_at"] = rec["researched_at"]
                    save_state("editor_notes.json", notes)
            if kind == "new" and slug in cands:
                cands[slug]["status"] = "researched" if rec["status"] == "researched" else ("no_sources" if rec["status"] == "no_sources" else "queued")
                # three failed writes and the candidate leaves the queue (listed for a person, not retried daily for ever);
                # a write that failed because no model answered at all is the provider's night, not the candidate's, and is not counted
                if rec["status"] == "llm_failed" and not unasked:
                    cands[slug]["attempts"] = int(cands[slug].get("attempts") or 0) + 1
                    if cands[slug]["attempts"] >= 3:
                        cands[slug]["status"] = "writer_failed"
                cands[slug]["researched_at"] = rec["researched_at"]
            log(f"RESEARCH {kind} {slug}: {rec['status']} claims={(rec.get('citation') or {}).get('claims')} rate={(rec.get('citation') or {}).get('rate')} albums={len(rec.get('albums') or [])} images={len(rec.get('images') or [])} movie_ready={rec.get('movie_ready')}")
        except Exception as e:
            rep.error(f"{slug}: {e}")
            index[slug] = {"researched_at": now_iso(), "status": "error", "error": str(e)[:200]}
        save_state("research_index.json", index)
        save_state("candidates.json", cands)
    if not only:        # the stored profiles are held to their texts too, a few each night; no model is asked (26 December 2026, J59)
        # a run that was asked for no research (both budgets at zero) does only this, so it does all of it
        budget_tempo = int(os.environ.get("TEMPO_CHECK", "500" if (budget_new == 0 and budget_enrich == 0) else "60") or 0)
        if budget_tempo > 0:
            try:
                tempo_pass(rep, {d["slug"]: d for d in catalog if isinstance(d, dict) and d.get("slug")}, budget_tempo)
            except Exception as e:
                rep.error(f"tempo check: {e}")
    llm.record(rep)
    return rep.finish()
