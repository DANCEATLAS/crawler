# crawler.py — quality v2 (HD + engagement-health gates across heroes/tutorials/viral; zero extra quota)
import os, re, sys, glob, json, time, unicodedata, urllib.parse, urllib.request, urllib.error
try:
    from pipeline.closed import no_contact     # a title is kept without a telephone number or an address for mail (22 December 2026)
except Exception:                              # run from another folder: the build takes it out the same night (pipeline/closed.py, sweep)
    def no_contact(t): return t
MODE=os.environ.get("MODE","all").lower()
YT_KEYS=[k.strip() for k in os.environ.get("YT_API_KEYS","").split(",") if k.strip()]
OPENAI_KEY=os.environ.get("OPENAI_API_KEY","").strip()
LIST_PATH=os.environ.get("DANCE_LIST","dance_list.json")
B_HERO=int(os.environ.get("BUDGET_HERO","400"))
B_TUT=int(os.environ.get("BUDGET_TUTORIAL","400"))
B_VIRAL=int(os.environ.get("BUDGET_VIRAL","24"))

SACRED=set(json.loads(r'''["bharatanatyam","capoeira","hula","haka","sufi-whirling","odissi","kathakali","manipuri","mohiniyattam","bon-odori","apsara-dance","legong","saman","garba","ring-shout","chhau","danza-de-los-voladores","diablada","baris","kuchipudi","sattriya","kecak","candomble","calusari","gnawa","cham-dance","lakhon-khol","mongolian-tsam","mak-yong","sinulog","tinku","theyyam","ainu-dance","gule-wamkulu","burundi-royal-drum","intore","dhamal-sufi","matachines","padayani","hula-kahiko","mendiani","zinli","ingoma-mapiko","kumina","sakela-sili"]'''))
def lessons_looked_for(d):
    """One ruling (26 December 2026). No lesson is looked for of a dance the catalogue holds back, for any reason (its row
    says ruled "held"). The list above was typed into this file in November, before the catalogue read anything: it still
    stands for a dance nobody has read, and no longer for one that two readers read as open (ruled "open"), which the
    catalogue teaches and which, until this day, could never get a lesson: Capoeira, Kuchipudi, Bon Odori among them."""
    if d.get("is_sacred") or d.get("ruled")=="held": return False
    if d.get("slug") in SACRED and d.get("ruled")!="open": return False
    return True
VIRAL_SEEDS=json.loads(r'''[{"slug":"apt-challenge","name":"APT. challenge","song":"APT. — Rosé ft. Bruno Mars","type":"viral_challenge","platform":"TikTok/YouTube Shorts","origin_year":"2024"},{"slug":"anxiety-dance","name":"Anxiety dance","song":"Anxiety — Doechii","type":"viral_challenge","platform":"TikTok","origin_year":"2025"},{"slug":"espresso-dance","name":"Espresso dance","song":"Espresso — Sabrina Carpenter","type":"viral_challenge","platform":"TikTok","origin_year":"2024"},{"slug":"passinho-do-jamal","name":"Passinho do Jamal","song":"brega funk","type":"viral_challenge","platform":"TikTok","origin_year":"2025"},{"slug":"wednesday-dead-dance-s2","name":"Wednesday Dead Dance (S2)","song":"Lady Gaga (S2 track)","type":"viral_challenge","platform":"Netflix/TikTok","origin_year":"2025"},{"slug":"crank-that","name":"Crank That","song":"Crank That — Soulja Boy","type":"viral_challenge","platform":"MySpace/YouTube","origin_year":"2007"},{"slug":"gangnam-style","name":"Gangnam Style","song":"Gangnam Style — PSY","type":"viral_challenge","platform":"YouTube","origin_year":"2012"},{"slug":"harlem-shake","name":"Harlem Shake","song":"Harlem Shake — Baauer","type":"viral_challenge","platform":"YouTube","origin_year":"2013"},{"slug":"nae-nae","name":"Nae Nae","song":"Drop That NaeNae","type":"viral_challenge","platform":"Vine/YouTube","origin_year":"2013"},{"slug":"whip-nae-nae-watch-me","name":"Whip / Nae Nae (Watch Me)","song":"Watch Me (Whip/Nae Nae) — Silentó","type":"viral_challenge","platform":"SoundCloud/Vine","origin_year":"2015"},{"slug":"running-man-challenge","name":"Running Man Challenge","song":"My Boo — Ghost Town DJ's","type":"viral_challenge","platform":"Vine/Instagram","origin_year":"2016"},{"slug":"floss-dance","name":"Floss dance","song":"various","type":"viral_challenge","platform":"Instagram/SNL","origin_year":"2016"},{"slug":"in-my-feelings-kiki","name":"In My Feelings / Kiki","song":"In My Feelings — Drake","type":"viral_challenge","platform":"Instagram","origin_year":"2018"},{"slug":"the-git-up","name":"The Git Up","song":"The Git Up — Blanco Brown","type":"viral_challenge","platform":"TikTok/YouTube","origin_year":"2019"},{"slug":"renegade","name":"Renegade","song":"Lottery — K Camp","type":"viral_challenge","platform":"Funimate/IG→TikTok","origin_year":"2019"},{"slug":"savage","name":"Savage","song":"Savage — Megan Thee Stallion","type":"viral_challenge","platform":"TikTok","origin_year":"2020"},{"slug":"say-so","name":"Say So","song":"Say So — Doja Cat","type":"viral_challenge","platform":"TikTok","origin_year":"2019"},{"slug":"toosie-slide","name":"Toosie Slide","song":"Toosie Slide — Drake","type":"viral_challenge","platform":"TikTok","origin_year":"2020"},{"slug":"savage-love-laxed","name":"Savage Love / Laxed","song":"Laxed (Siren Beat) — Jawsh 685","type":"viral_challenge","platform":"TikTok","origin_year":"2020"},{"slug":"wap-challenge","name":"WAP challenge","song":"WAP — Cardi B ft. Megan","type":"viral_challenge","platform":"TikTok","origin_year":"2020"},{"slug":"buss-it","name":"Buss It","song":"Buss It — Erica Banks","type":"viral_challenge","platform":"TikTok","origin_year":"2021"},{"slug":"wipe-it-down","name":"Wipe It Down","song":"Wipe It Down — BMW Kenny","type":"viral_challenge","platform":"TikTok","origin_year":"2021"},{"slug":"corvette-corvette","name":"Corvette Corvette","song":"Adderall (Corvette Corvette) — Popp Hunna","type":"viral_challenge","platform":"TikTok","origin_year":"2020"},{"slug":"up-challenge","name":"Up challenge","song":"Up — Cardi B","type":"viral_challenge","platform":"TikTok","origin_year":"2021"},{"slug":"made-you-look","name":"Made You Look","song":"Made You Look — Meghan Trainor","type":"viral_challenge","platform":"TikTok","origin_year":"2022"},{"slug":"wednesday-bloody-mary","name":"Wednesday / Bloody Mary","song":"Bloody Mary — Lady Gaga (fan re-edit)","type":"viral_challenge","platform":"Netflix/TikTok","origin_year":"2022"},{"slug":"cupid-twin-challenge","name":"Cupid Twin Challenge","song":"Cupid (Twin Version) — FIFTY FIFTY","type":"viral_challenge","platform":"TikTok","origin_year":"2023"},{"slug":"apple-dance","name":"Apple dance","song":"Apple — Charli XCX","type":"viral_challenge","platform":"TikTok","origin_year":"2024"},{"slug":"million-dollar-baby","name":"Million Dollar Baby","song":"Million Dollar Baby — Tommy Richman","type":"viral_challenge","platform":"TikTok","origin_year":"2024"},{"slug":"pedro","name":"Pedro","song":"Pedro — Raffaella Carrà (remix)","type":"viral_challenge","platform":"TikTok","origin_year":"2024"},{"slug":"jerusalema-dance-challenge","name":"Jerusalema Dance Challenge","song":"Jerusalema — Master KG ft. Nomcebo","type":"viral_challenge","platform":"TikTok/YouTube","origin_year":"2020"},{"slug":"blinding-lights-challenge","name":"Blinding Lights challenge","song":"Blinding Lights — The Weeknd","type":"viral_challenge","platform":"TikTok","origin_year":"2020"},{"slug":"about-damn-time","name":"About Damn Time","song":"About Damn Time — Lizzo","type":"viral_challenge","platform":"TikTok","origin_year":"2022"},{"slug":"k-pop-point-choreography-challenges","name":"K-pop point-choreography challenges","song":"various K-pop","type":"viral_challenge","platform":"TikTok","origin_year":"2025"}]''')
VIRAL_DISCOVERY=["Renegade","Savage","Say So","WAP","Buss It","Corvette Corvette","Out West","Tap In","Laxed Siren Beat","Cannibal challenge","Up Cardi B","Body Tion Wayne","Wipe It Down","Oh Na Na Na","Jerusalema","Woah","The Git Up","In My Feelings Kiki","Silhouette","Adult Swim","Toosie Slide","Blinding Lights","Don't Rush","Something New"]

SONGHARD=re.compile(r"(official\s*(video|audio|music)|\blyric|orquesta|orchestra|symphony|philharmon|\brieu\b|monti|shostakovich|tchaikovsky|strauss|ao\s*vivo|en\s*vivo|en\s*directo|\bviolin|vevo|-\s*topic|\bremix\b|karaoke|instrumental|full\s*song|\bcover\b|prod\.|\bft\.|feat\.)",re.I)
MOVIE=re.compile(r"(movieclips|netflix|\bmovie\b|\bfilm\b|trailer|scene\s*\(|\(20\d\d\)|full\s*episode|cartoon|pencilmation)",re.I)
STRONG=re.compile(r"(choreo|coreograf|baile|danza|dance|dancing|folklor|tradition|festival|ballet|competition|championship|ensemble|troupe|performance)",re.I)
DANCE_OK=re.compile(r"(danc|choreo|coreograf|footwork|\bmoves\b|performance|beautiful|tradition|culture|heritage|proud|\bfolk\b|costume|steps)",re.I)
SONG_SIG=re.compile(r"(\bsong\b|\blyric|\baudio\b|on\s*repeat|spotify|apple\s*music|great\s*song|love\s*this\s*song)",re.I)
TUT_WORD=re.compile(r"(tutorial|lesson|how\s*to|learn|beginner|step[\s-]*by[\s-]*step|basics|class|breakdown|easy|paso\s*a\s*paso|aprend|c[oó]mo\s*bailar|pasos\s*b[aá]sicos|passo\s*a\s*passo|como\s*dan[cç]ar|tutoriel|apprendre|cours\s*de|lernen|grundschritt|lezione|imparare|урок|обучение|как\s*танцевать|öğren|dersi|belajar|cara\s*menari|教学|教程|踊り方|レッスン|배우기|강좌|μάθημα|nauka|kroki|सीखें|تعليم|تعلم|βήματα|μαθήματα|стъпки|чекори|кораци|koraci|уроки?|навчання|як\s*танцювати|как\s*се\s*играе|како\s*се\s*игра|kako\s*se\s*igra|kako\s*plesati|pa[sș]i\b|cum\s*se\s*dans|[iî]nva[tț][aă]|lépések|tánctanítás|oktatás|آموزش|سیکھ|สอน|ท่ารำ|ฝึก|hướng\s*dẫn|\bdạy\b|học\s*múa|học\s*nhảy|לימוד|הדרכה|צעדים|שיעור|გაკვეთილი|სწავლ|dərs|öyrən|դաս|ուսուց|सिक|शिका|सिखें|kucheza|jifunze|lär\s*dig|\blær\b|\bsteg\b|\btrinn?\b|\bleren\b|\bpassen\b|askele|opettele|\bkroky\b|jak\s*tan[cč]it|ako\s*tancova|žingsniai|kaip\s*šokti|\bsoļi\b|kā\s*dejot|sammud|\bhapat\b|শেখ|শিখ|கற்று|பயிற்சி|నేర్చు|പഠി|શીખ|ਸਿੱਖ|ಕಲಿ|រៀន|заах|сурах|\bpaano\b|教學|入门|入門|講座|따라하기)",re.I)
# the same search in the tradition's own language: most teachers of a regional dance do not title their lessons in English
TUT_LOCAL={"es":["como bailar {n} paso a paso","aprender {n} pasos basicos"],"pt":["como dançar {n} passo a passo","aula de {n} para iniciantes"],"fr":["apprendre {n} danse tutoriel","cours de {n} débutant"],
           "de":["{n} tanz lernen","{n} grundschritt tutorial"],"it":["imparare {n} ballo tutorial","lezione di {n} passi base"],"ru":["{n} танец обучение","как танцевать {n}"],"tr":["{n} oyunu öğren","{n} dersi"],
           "id":["belajar tari {n}","tutorial tari {n}"],"ja":["{n} 踊り方","{n} レッスン"],"ko":["{n} 배우기","{n} 강좌"],"zh":["{n} 教学","{n} 教程"],"hi":["{n} dance sikhe","{n} नृत्य सीखें"],
           "ar":["تعلم رقصة {n}","تعليم {n}"],"el":["{n} χορός μάθημα","{n} βήματα"],"pl":["{n} taniec nauka kroków","{n} kroki podstawowe"]}
TUT_LOCAL.update({"bg":["{n} стъпки","как се играе {n}"],"mk":["{n} чекори","како се игра {n}"],"sr":["{n} кораци","kako se igra {n}"],"hr":["{n} koraci","kako plesati {n}"],
           "bs":["{n} koraci","kako se igra {n}"],"uk":["як танцювати {n}","{n} танець урок"],"ro":["{n} pași","cum se dansează {n}"],"hu":["{n} lépések","{n} tánctanítás"],
           "fa":["آموزش رقص {n}"],"th":["สอนรำ {n}","ท่ารำ {n}"],"vi":["hướng dẫn múa {n}","dạy múa {n}"],"he":["{n} לימוד ריקוד","{n} הדרכה"],"ka":["{n} ცეკვის გაკვეთილი"],
           "az":["{n} rəqs dərsi"],"hy":["{n} պարի դաս"],"ne":["{n} नाच सिक्ने"],"sw":["jinsi ya kucheza {n}"],"sv":["lär dig dansa {n}","{n} steg"],"no":["lær å danse {n}","{n} trinn"],
           "da":["lær at danse {n}","{n} trin"],"fi":["{n} askeleet"],"nl":["{n} leren dansen","{n} passen"],"cs":["{n} kroky","jak tančit {n}"],"sk":["{n} kroky","ako tancovať {n}"],
           "lt":["{n} žingsniai","kaip šokti {n}"],"lv":["{n} soļi","kā dejot {n}"],"et":["{n} sammud"],"sq":["{n} hapat"],"ur":["{n} رقص سیکھیں"],"bn":["{n} নাচ শেখা"],
           "ta":["{n} கற்றுக்கொள்ள"],"te":["{n} నేర్చుకోండి"],"ml":["{n} പഠിക്കാം"],"mr":["{n} नृत्य शिका"],"gu":["{n} શીખો"],"pa":["{n} ਸਿੱਖੋ"],"kn":["{n} ಕಲಿಯಿರಿ"],"km":["រៀនរាំ {n}"],
           "mn":["{n} бүжиг заах"],"tl":["paano sumayaw ng {n}"],"ms":["belajar tarian {n}","tutorial tarian {n}"],"or":[],"as":[],"si":[],"my":[],"lo":[]})
# The languages a country's lessons are titled in, the likeliest first. A dance is searched in a language only when its
# Wikipedia article exists in that language: that article's title is the dance's name in the language (lesson rule 3).
TUT_LANGS={}
for _l,_cs in {"es":"mexico,argentina,spain,colombia,peru,chile,cuba,venezuela,bolivia,ecuador,dominican republic,puerto rico,uruguay,paraguay,guatemala,panama,costa rica,honduras,nicaragua,el salvador",
               "pt":"brazil,portugal,angola,mozambique,cape verde","fr":"france,haiti,senegal,mali,ivory coast,côte d'ivoire,cameroon,guinea,martinique,guadeloupe,réunion,belgium,switzerland","de":"germany,austria,switzerland","it":"italy,switzerland",
               "ru":"russia,belarus,kazakhstan","tr":"turkey,türkiye","id":"indonesia","ms":"malaysia,brunei,indonesia","ja":"japan","ko":"south korea,korea,republic of korea,north korea","zh":"china,taiwan,people's republic of china,hong kong",
               "ta":"india,sri lanka","te":"india","ml":"india","bn":"india,bangladesh","mr":"india","gu":"india","pa":"india,pakistan","kn":"india","or":"india","as":"india","hi":"india","ur":"pakistan","si":"sri lanka","ne":"nepal",
               "ar":"egypt,saudi arabia,morocco,algeria,tunisia,iraq,syria,lebanon,jordan,united arab emirates,yemen,oman,palestine,sudan,libya,kuwait,qatar,bahrain",
               "el":"greece,cyprus","pl":"poland","bg":"bulgaria","mk":"north macedonia,macedonia","sr":"serbia,montenegro,bosnia and herzegovina","hr":"croatia","bs":"bosnia and herzegovina","uk":"ukraine","ro":"romania,moldova",
               "hu":"hungary","fa":"iran,afghanistan,tajikistan","th":"thailand","vi":"vietnam","he":"israel","ka":"georgia","az":"azerbaijan","hy":"armenia","sw":"kenya,tanzania","sv":"sweden","no":"norway","da":"denmark",
               "fi":"finland","nl":"netherlands,belgium","cs":"czech republic,czechia","sk":"slovakia","lt":"lithuania","lv":"latvia","et":"estonia","sq":"albania,kosovo","km":"cambodia","mn":"mongolia","tl":"philippines","my":"myanmar","lo":"laos"}.items():
    for _c in _cs.split(","): TUT_LANGS.setdefault(_c,[]).append(_l)
# the country's main language: its searches are made with the name the atlas has when the dance has no name in a language of its country
TUT_MAIN={"india":"hi","pakistan":"ur","sri lanka":"si","switzerland":"de","belgium":"nl","bosnia and herzegovina":"bs"}
TUT_LANG={_c:TUT_MAIN.get(_c,_ls[0]) for _c,_ls in TUT_LANGS.items()}
TUT_POS=["finally clicked","best teacher","so clear","i learned so much","wish i had this earlier","made it simple","thank you so much","understand now","perfect breakdown","amazing instructor","patient teacher","easy to follow","changed my life","this works","helped me a lot","great teacher","well explained","makes sense now"]
TUT_NEG=["too fast","confusing","wrong","misleading","inappropriate","cultural appropriation","incorrect","misrepresents","hard to follow","can't keep up"]
TUT_HARD=["cultural appropriation","misrepresents","inappropriate","disrespectful"]
# The rule a dance was looked for under. 2 (24 November 2026): a video whose own title names the dance and a lesson is a
# candidate even when few people watched or praised it. Under rule 1 a lesson needed two praising comments in English or
# 1,500 views, and 277 of the 312 published dances that lack "the steps with their counts" had no lesson found at all,
# while the nightly video study (40 lessons a night) had one lesson left to watch. A candidate is not shown anywhere until
# that study has watched it and found that it teaches this dance (pipeline/pedagogy.py, build_catalog.attach_media).
# 3 (30 November 2026): the dance's name in its own language. Under rule 2 every search and every title check used the
# name the atlas has, which for most dances is an English transliteration: a Greek lesson titled "Καλαματιανός βήματα" or
# a Korean one titled "검무 배우기" could neither be asked for nor recognised. A lesson was found for 70 in 100 dances of
# English- and Spanish-speaking countries, 33 in 100 of Greece, 31 of Turkey, 1 of Georgia's 14, none of Nepal's 18. The
# name comes from the title of the dance's Wikipedia article in the languages of its country (other_names).
TUT_RULE=4   # 4 (31 December 2026): the searches in a dance's own language are asked through the video service's own interface (search_own); an outside downloader asked them until 21 December and nothing since. 3 (30 November): the dance's name in the languages of its country
WIDER_RULE=3   # the rule under which a wider article's names were once taken for a dance's own (see _wider)
HERO_RULE=4   # the film search: 1 until 14 December 2026 (the atlas's names, English words, 50 likes and a comment); 2 adds the dance's own-language name and the small film whose title names the dance
# 3 (1 January 2027): no figure of likes, views or comments is asked for or read. The owner's rule of 22 December 2026 (and the video service's rules for
# developers: nothing is derived from what its interface gives) was kept for lessons from 31 December and not here: a film of a dance was let in by fifty
# likes and a comment, or by five likes, left out by a ratio of likes to views, and put in order by a score of all three, which was kept beside the film.
# 237 listed dances had no film, and 272 films whose own title names the dance had been left out for fewer than five likes. Now a film is a candidate by
# what it says of itself: its own title names the dance, it is not a music video, a song or a film, it may be shown inside a page, and it is between
# fifteen seconds and thirty-three minutes long. The order is the search's own, a title that also speaks of dancing first. Nothing here judges what
# the film shows: a film chosen under this rule is held until the check that looks at it has passed it (pipeline/build_catalog.py, attach_media).
# 4 (the same day, from the first crawl under rule 3, read by name: twelve dances, five films). Three things it showed. A dance the atlas calls
# "Kumha Pyakhan dance" was asked for as "Kumha Pyakhan dance dance performance" and found only in titles that say the word dance after its name:
# it is asked for by its name, and a title that names it without that word counts when the title itself speaks of dancing. A dance of four countries
# was asked for with all four in the search: the first is asked. And the Hungarian dance was given a film of a man reacting to a piece by Brahms:
# a reaction, and a work of music named by its number or its key, is not a film of a dance. (That film was never shown: it waited for the check.)
NOT_A_DANCE_FILM=re.compile(r"(\breact(s|ed|ing|ions?)?\b|\b(op|opus|no)\.?\s*\d+\b|\bin [a-g](\s|-)?(sharp|flat)?\s*(minor|major)\b|\bconcerto\b|\bsonata\b|\bbrahms\b)",re.I)
def without_the_word_dance(name):
    """"Kumha Pyakhan dance" -> "kumha pyakhan"; None when nothing of a name is left."""
    core=re.sub(r"\s+dances?$","",norm(name)).strip()
    return core if core and core!=norm(name) and (len(core)>=4 or UNSPACED.search(core)) else None
HERO_SEARCHES=int(os.environ.get("HERO_SEARCHES","20"))   # of the day's searches (API_SEARCH_MAX), the share the films of dances may ask; the lessons have the rest
LEVELS=[("advanced",re.compile(r"\badvanced\b|\bpro\b|\bexpert\b",re.I)),("intermediate",re.compile(r"intermediate|level\s*2|improver",re.I)),("beginner",re.compile(r"beginner|basics|for\s*beginners|level\s*1|\bintro\b|\beasy\b|first\s*lesson",re.I))]

def norm(s): return str(s or "").lower()
def slugify(s):
    s=re.sub(r"[^a-z0-9]+","-",str(s or "").lower()).strip("-"); return s[:60]
UNSPACED=re.compile(r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")   # Thai, Lao, Burmese, Khmer, Japanese, Chinese, Korean
def name_in(text,names):
    for nm in names:
        if len(nm)<=4 and not UNSPACED.search(nm):
            if re.search(r"\b"+re.escape(nm)+r"\b",text): return True
        elif nm in text: return True   # a short name in a script written without spaces between words cannot be asked to stand between two spaces
    return False

WIKI_UA="DancingAtlasCrawler/1.0 (https://github.com/DANCEATLAS/crawler; lesson search)"
def other_names(wiki_url):
    """The dance's name in other languages: the title of its Wikipedia article in each language we can search in, without
    a bracketed note ("검무 (춤)" is "검무"). Raises when Wikipedia does not answer, so "no answer" is never kept as "no name"."""
    m=re.match(r"https?://([a-z\-]+)\.wikipedia\.org/wiki/(.+)$",wiki_url or "")
    if not m: return {}
    lang,title=m.group(1),urllib.parse.unquote(m.group(2)).replace("_"," ")
    found,more={lang:title},{}
    for _ in range(3):
        q=dict({"action":"query","prop":"langlinks","lllimit":"500","redirects":"1","format":"json","titles":title},**more)
        req=urllib.request.Request("https://"+lang+".wikipedia.org/w/api.php?"+urllib.parse.urlencode(q),headers={"User-Agent":WIKI_UA})
        with urllib.request.urlopen(req,timeout=30) as r: j=json.loads(r.read().decode())
        for page in ((j.get("query") or {}).get("pages") or {}).values():
            for l in page.get("langlinks") or []:
                if l.get("lang") and l.get("*"): found[l["lang"]]=l["*"]
        more=j.get("continue") or {}
        if not more: break
    return {k:re.sub(r"\s*\([^)]*\)\s*$","",v).strip() for k,v in found.items() if k in TUT_LOCAL and k!="en" and v.strip()}

def fold(s):
    """A name as names are compared: no bracketed note, lower case, no accents, no spaces or punctuation, no leading
    "the" and no closing "dance" ("The Frug" is "Frug (dance)", "Paso Doble" is "Pasodoble")."""
    s=unicodedata.normalize("NFKD",re.sub(r"\s*\([^)]*\)\s*"," ",str(s or "")).lower())
    s=re.sub(r"[\W_]+"," ","".join(c for c in s if not unicodedata.combining(c))).strip()
    return re.sub(r"^the | dances?$| dancing$","",s).replace(" ","")
def own_article(dance,names):
    """Is the article at the dance's Wikipedia address about this dance itself? Yes when the article's own title is the
    dance's name or one of its other names, or its title in another language is the dance's name. By this rule 122 of the 1,235
    addresses lead to a wider article ("Georgian dance" for khevsuruli, "Halay" for the halay of one town, "Serbian
    dances" for cacak): the names of the wider thing are not this dance's names, and on 30 November 2026 lessons of other
    halays were kept for the halay of Akdagmadeni through them. (Other names are not trusted for the other languages:
    some were themselves taken from the wider article.)"""
    m=re.match(r"https?://[a-z\-]+\.wikipedia\.org/wiki/(.+)$",dance.get("wikipedia") or "")
    if not m: return False
    name=fold(dance.get("name") or dance.get("slug")); title=fold(urllib.parse.unquote(m.group(1)).replace("_"," "))
    if title and (title==name or title in {fold(a) for a in dance.get("aliases") or []}): return True
    return bool(name) and any(fold(v)==name for v in (names or {}).values())
def lesson_languages(country,native):
    """The languages to look for a dance's lessons in: those of its country in which the dance has a name. At most two."""
    c=re.sub(r"\s*\([^)]*\)","",norm((country or "").split(",")[0])).strip()
    return [l for l in TUT_LANGS.get(c,[]) if (native or {}).get(l)][:2]
def isodur(s):
    m=re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",s or "")
    if not m: return 0
    h,mi,se=(int(x) if x else 0 for x in m.groups()); return h*3600+mi*60+se

class Keys:
    def __init__(s,ks): s.ks=ks; s.i=0; s.dead=set(); s.n=0
    def cur(s):
        if len(s.dead)>=len(s.ks): return None
        while s.i in s.dead: s.i=(s.i+1)%len(s.ks)
        return s.ks[s.i]
    def rot(s): s.dead.add(s.i); s.i=(s.i+1)%len(s.ks)

KEY_SPENT={"quotaExceeded","dailyLimitExceeded","rateLimitExceeded","userRateLimitExceeded"}   # the refusals that are about the key
def refusal(e):
    """Why the video service refused: the first reason in the error it sent back, or "" when it cannot be read."""
    try:
        err=(json.loads(e.read().decode("utf-8","replace")) or {}).get("error") or {}
        return str(((err.get("errors") or [{}])[0] or {}).get("reason") or err.get("status") or "")
    except Exception: return ""

def api(path,params,keys):
    tries=0
    while True:
        k=keys.cur()
        if not k: raise RuntimeError("all keys exhausted (quota)")
        params["key"]=k
        url="https://www.googleapis.com/youtube/v3/"+path+"?"+urllib.parse.urlencode(params)
        try:
            with urllib.request.urlopen(url,timeout=30) as r: return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (403,429):
                # A video whose comments are turned off answers 403 too. That is an answer about the video, not about the key.
                # Read as a spent key it retired every key in turn on one video, and the rest of the run had none
                # (the crawl of 24 November 2026: the lesson search ended after two dances, the viral search found nothing).
                why=refusal(e)
                if path=="commentThreads" and why not in KEY_SPENT: raise LookupError("comments not to be read: "+(why or "no reason given"))
                keys.rot(); continue
            if e.code>=500 and tries<3: tries+=1; time.sleep(2*tries); continue
            raise
        except Exception:
            if tries<3: tries+=1; time.sleep(2*tries); continue
            raise

def _ytdlp_search(q,n=20):
    # 21 December 2026: closed. A second reader of the project found that the machine searched YouTube with an outside downloader so as to spend no search quota. YouTube's terms allow automated access only through its own interface, and the owner's limit is that nothing is scraped against a platform's terms (VULNERABILITIES.md, J43). Nothing here reaches YouTube any more: every search goes through the API below, inside its cap.
    return []

# 70, not 80, since 31 December 2026: a search costs 100 of the service's 10,000 units a day, and the night after the crawl reads the teachers' shelves
# through the same key (about 1,000 units, pipeline/shelves.py). Until that day the crawl asked a handful of its eighty.
# 80 again since 1 January 2027, read from three nights' records: the shelves spent 1,073, 1,011 and 990 units and the night's two other searches 200,
# so eighty searches leave some 750 of the day's units. Twenty of the eighty are the films' share (HERO_SEARCHES); the lessons keep sixty.
API_SEARCHES=[0]; API_SEARCH_MAX=int(os.environ.get("API_SEARCH_MAX","80"))
class SearchesUsed(LookupError):
    """The day's searches of the video service are used: what was not asked waits for tomorrow."""
def search_own(q,keys,n=20):
    """A search in a dance's own language, asked through the video service's own interface and counted against the day's searches. An empty list is
    the service's own answer: nothing by these words. A search that was not asked (SearchesUsed) or that did not answer raises, so that 'nobody was
    asked' is never kept as 'no lesson exists': the dance is looked for again tomorrow."""
    if API_SEARCHES[0]>=API_SEARCH_MAX: raise SearchesUsed("the day's searches of the video service are used")
    API_SEARCHES[0]+=1
    sj=api("search",{"part":"snippet","type":"video","videoEmbeddable":"true","maxResults":str(min(n,50)),"q":q},keys)
    return [it["id"]["videoId"] for it in sj.get("items",[]) if it.get("id",{}).get("videoId")]
def search_ids(q,keys,n=14):
    ids=_ytdlp_search(q,n=max(n,20))
    if ids: return ids[:max(n,20)]
    # 1 January 2027: at the day's cap this said "no video" without asking, and a caller could take a search that was never made for an answer
    # (the short films' loop marked its seed as looked at). It says what happened, as search_own does; the caller decides what waits for tomorrow.
    if API_SEARCHES[0]>=API_SEARCH_MAX: raise SearchesUsed("the day's searches of the video service are used")
    API_SEARCHES[0]+=1
    try:
        sj=api("search",{"part":"snippet","type":"video","videoEmbeddable":"true","maxResults":str(min(n,50)),"q":q},keys)
        return [it["id"]["videoId"] for it in sj.get("items",[]) if it.get("id",{}).get("videoId")]
    except Exception: return []

def videos(ids,keys):
    if not ids: return []
    return api("videos",{"part":"snippet,contentDetails,status","id":",".join(ids)},keys).get("items",[])   # 1 January 2027: the part that holds likes, views and the number of comments is not asked for

def comments(vid,keys,n=100):
    """22 December 2026: closed. Until this day the crawl asked the video service for the comments under a lesson, counted
    words of praise and of complaint in them and kept up to three of the sentences beside the lesson, in a public file.
    The service's rules for developers let nothing new be derived from what its interface gives, and a learner's sentence
    was never the library's to publish. No comment is asked for; a lesson comes in by what its own title says, and the
    study that watches the film decides whether it teaches the dance (pipeline/closed.py)."""
    return []

def evaluate(ids,names,keys,left=None,loose=()):
    """The candidates for a dance's own film, by what each film says of itself (rule 3 of the film search, 1 January 2027). Nothing of likes, views or
    comments is read. left: a dict that counts, by its first reason, each video left out: until 14 December 2026 the reason was written nowhere, and
    410 dances stood at "all filtered" with nobody able to say by which filter.
    A film whose description names the dance and whose title does not is left out: only its popularity had let it in, and nothing of its own says
    what it shows. The order is the search's own; a title that also speaks of dancing comes first, and among equals a sharp picture.
    loose: the dance's names without the word "dance" (rule 4): such a name counts only in a title that itself speaks of dancing."""
    out=[]; place={v:n for n,v in enumerate(ids)}
    def no(why):
        if left is not None: left[why]=left.get(why,0)+1
    for it in videos(ids,keys):
        sn=it.get("snippet",{}); cd=it.get("contentDetails",{})
        t=sn.get("title",""); desc=sn.get("description",""); ch=sn.get("channelTitle",""); cat=str(sn.get("categoryId",""))
        D=isodur(cd.get("duration")); emb=bool(it.get("status",{}).get("embeddable")); hd=(cd.get("definition")=="hd")
        nt=norm(t); own=name_in(nt,names) or (bool(loose) and bool(STRONG.search(t)) and name_in(nt,list(loose)))
        if not own: no("its description names the dance and its title does not" if name_in(norm(desc),names) else "its title and description do not name the dance")
        elif cat=="10" or MOVIE.search(t+" "+ch) or SONGHARD.search(t+" "+ch) or NOT_A_DANCE_FILM.search(t): no("a music video, a song or a film")
        elif not emb: no("may not be shown inside a page")
        elif not 15<=D<=2000: no("too short or too long")
        else: out.append({"id":it["id"],"title":t,"channel":ch,"own":True,"hd":hd,"speaks_of_dancing":bool(STRONG.search(t)),"place":place.get(it["id"],len(place))})
    out.sort(key=lambda c:(0 if c["speaks_of_dancing"] else 1,0 if c["hd"] else 1,c["place"])); return out

HERO_BLOCKLIST=None

def pick_hero(dance,keys,native=None):
    """native: the dance's name in other languages, {"ko": "검무"}, when the article they come from is the dance's own
    (own_article); None when it was not asked for. Since 14 December 2026 a film may name the dance in its own language,
    and a dance for which the first searches gave nothing that passes is looked for by that name (as lessons are since
    rule 3): 410 dances stood at "all filtered" that day, looked for by the same English words every three weeks, and
    the name in a language of their country was on file for 275 of them."""
    global HERO_BLOCKLIST
    if HERO_BLOCKLIST is None:
        HERO_BLOCKLIST=jload("hero_blocklist.json",{}) or {}
    name=dance.get("name") or dance.get("slug")
    native=native or {}
    names=[norm(name)]+[norm(a) for a in dance.get("aliases",[])]+[norm(v) for v in native.values()]
    names=list(dict.fromkeys(x for x in names if x and (len(x)>=3 or UNSPACED.search(x))))
    blocked=set((HERO_BLOCKLIST.get(dance.get("slug")) or {}).keys())  # videos rejected by hero QC (pipeline/hero_qc.py)
    # a video taken down because it showed another thing of the same name (a pop song, a drill): the name alone finds the
    # namesake again, so the search that names the country goes first
    namesake=any("another_dance" in str((v or {}).get("reason") or "") for v in (HERO_BLOCKLIST.get(dance.get("slug")) or {}).values() if isinstance(v,dict))
    said=re.sub(r"\s+dances?$","",name,flags=re.I).strip() or name   # the name as it is asked for: the search adds the word dance once
    loose=[x for x in dict.fromkeys(without_the_word_dance(n) for n in names) if x and x not in names]
    country=(dance.get("country") or "").split(",")[0].strip()      # a dance of several countries is asked for with the first
    qs=[said+" dance performance"]
    if country: qs=([said+" "+country+" dance"]+qs) if namesake else (qs+[said+" "+country+" dance"])
    cands=[]; left={}; asked=[]
    def look(ids): return [c for c in evaluate(ids,names,keys,left,loose) if c["id"] not in blocked]
    # every search here is asked through the service's own interface and counted (search_own): one that was not asked, or did not answer, raises,
    # so that "nobody was asked" is never kept as "no film exists" (until 1 January 2027 such a dance was written as all filtered and waited three weeks)
    for q in qs:
        asked.append(q); cands=look(search_own(q,keys,25))
        if cands: break
    if not cands:
        for l in lesson_languages(dance.get("country"),native):   # the dance's own name, in the languages of its country
            asked.append(native[l]); cands=look(search_own(native[l],keys,25))
            if cands: break
    if cands:
        c=cands[0]
        video_stack=[{"youtube_id":x["id"],"role":("hero" if i==0 else "rendition"),"title":no_contact(x["title"])[:140],"channel":x["channel"],"hd":x.get("hd",False)} for i,x in enumerate(cands[:4])]
        return dict({"status":"named_in_its_title","hero_video_youtube_id":c["id"],"title":no_contact(c["title"]),"channel":c["channel"],"video_stack":video_stack,"challengers":[x["id"] for x in cands[1:3]]},
                    **({"own_language_names":list(dict.fromkeys(native.values()))[:6]} if native else {}))   # the check that looks at the film reads its title against these too (pipeline/hero_qc.py)
    return {"status":"blank","reason":"all_filtered","left_out":left,"asked":asked[:6]}

LEVEL_FIRST={"beginner":0,"general":1,"intermediate":2,"advanced":3}   # for one dance a lesson for beginners first (the same order as pipeline/shelves.py; a test holds the two together)
LESSONS_A_SEARCH=3   # candidates one search of a dance may bring: the study watches each before anything is shown
def own_queries(dance,native=None):
    """The searches for a dance's lessons in its own language: its name in the languages of its country, with those languages' words for a lesson;
    or, when no such name is known, the words of its country's language with the name the atlas has. None when that language has no words here."""
    name=dance.get("name") or dance.get("slug"); native=native or {}
    langs=lesson_languages(dance.get("country"),native)
    if langs: qs=[t.replace("{n}",native[l]) for l in langs for t in TUT_LOCAL.get(l,[])[:2]+["{n} tutorial"]]
    else: qs=[t.replace("{n}",name) for t in TUT_LOCAL.get(TUT_LANG.get(re.sub(r"\s*\([^)]*\)","",norm((dance.get("country") or "").split(",")[0])).strip()),[])]
    return list(dict.fromkeys(qs))   # one name in two languages asks "<name> tutorial" once: a search is a hundredth of the day's units

def lesson_eval(dance,keys,skip=(),native=None,plain=True):
    """skip: videos the study already watched for this dance and found not to teach it; they are not offered again.
    native: the dance's name in other languages, {"ko": "검무"} (other_names); None when it was not asked for.
    plain: the three searches in English words are asked too. Not for a dance that was asked them lately and found nothing: its own language is all
    that is new to ask (rule 4)."""
    name=dance.get("name") or dance.get("slug")
    native=native or {}
    names=[norm(name)]+[norm(a) for a in dance.get("aliases",[])]+[norm(v) for v in native.values()]
    names=list(dict.fromkeys(x for x in names if x and (len(x)>=3 or UNSPACED.search(x))))
    ids=[]; own=[]
    if plain:
        for q in [name+" dance tutorial", name+" dance for beginners", "learn "+name+" dance"]:
            try: ids+=search_ids(q,keys,12)
            except SearchesUsed:
                if not ids: raise   # nothing was asked for this dance: it waits for tomorrow
                break               # what the day's last searches found is kept: each cost a hundredth of the day
    for q in own_queries(dance,native):   # in the dance's own language, through the service's own interface since 31 December 2026 (search_own)
        try: own+=search_own(q,keys,20)
        except SearchesUsed:
            if not (ids or own): raise
            break
    found=bool(ids or own)
    own=[i for i in dict.fromkeys(own) if i not in skip][:25]
    ids=[i for i in dict.fromkeys(own+ids) if i not in skip][:50]   # the own-language finds first: one question to the video service takes fifty
    if plain and not found: raise LookupError("no search gave any video")   # three plain searches with nothing at all: the search did not answer (blocked, timed out, the day's cap); that is not "this dance has no lesson"
    if not found: return []   # asked in its own language only, and the service answered each time: nothing by these words
    # 31 December 2026: nothing here is made from likes, views or the number of comments any more. No comment is read since 22 December (the owner's rule,
    # and the video service's rules for developers: no figure is derived from what its interface gives, and a score of likes is the example those rules
    # give); yet a film was still left out by a ratio of likes to views, let in by the number of its comments, and put in order by comments and likes.
    # A film is a candidate by what its own title says and by what kind of film it is; the study that watches it decides whether it teaches the dance,
    # and nothing is shown to a learner before that (pipeline/build_catalog.py). The order is the searches' own, the dance's own-language finds first;
    # for one dance a lesson for beginners first, as on the teachers' shelves (pipeline/shelves.py).
    place={i:n for n,i in enumerate(ids)}
    cands=[]
    for it in videos(ids,keys):
        sn=it.get("snippet",{}); cd=it.get("contentDetails",{})
        t=sn.get("title",""); ch=sn.get("channelTitle",""); cat=str(sn.get("categoryId",""))
        D=isodur(cd.get("duration")); emb=bool(it.get("status",{}).get("embeddable"))
        clean=cat!="10" and not SONGHARD.search(t+" "+ch) and not MOVIE.search(t+" "+ch) and emb
        titled=name_in(norm(t),names) and bool(TUT_WORD.search(t)) and 120<=D<=3600   # the title itself names the dance and a lesson
        if not (titled and clean): continue
        lvl="general"
        for nm,rx in LEVELS:
            if rx.search(t.lower()): lvl=nm; break
        cands.append({"id":it["id"],"title":t,"channel":ch,"level":lvl})
    cands.sort(key=lambda c:(LEVEL_FIRST.get(c["level"],1),place.get(c["id"],len(place))))
    return [{"youtube_id":c["id"],"title":no_contact(c["title"])[:140],"channel":c["channel"],"level":c["level"],"lesson_status":"candidate"} for c in cands[:LESSONS_A_SEARCH]]

def viral_eval(seed,keys):
    name=seed.get("name") or seed.get("slug"); song=seed.get("song") or ""
    qs=[name+" dance challenge"]
    if song: qs.append(song+" dance")
    ids=[]
    for q in qs[:2]: ids+=search_ids(q,keys,12)
    ids=list(dict.fromkeys(ids))[:24]
    cands=[]; place={v:n for n,v in enumerate(ids)}
    for it in videos(ids,keys):   # 1 January 2027: by what the film says of itself, in the search's own order; no figure of views, likes or comments is read or kept
        sn=it.get("snippet",{}); cd=it.get("contentDetails",{})
        t=sn.get("title",""); ch=sn.get("channelTitle","")
        D=isodur(cd.get("duration")); emb=bool(it.get("status",{}).get("embeddable"))
        nt=norm(t)
        rel=(norm(name) in nt) or bool(song and norm(song) in nt)
        bad=re.search(r"(\blyric|audio\s*only|karaoke|official\s*music\s*video|sped\s*up|slowed|reverb)",t,re.I)
        if rel and emb and not bad and 6<=D<=900: cands.append({"id":it["id"],"title":t[:140],"channel":ch,"place":place.get(it["id"],len(place))})
    cands.sort(key=lambda c:c["place"])
    if not cands: return None
    top=cands[0]
    return {"hero_video_youtube_id":top["id"],"hero_brief":top["title"],"channel":top["channel"],
            "video_stack":[{"youtube_id":c["id"],"role":("hero" if i==0 else "rendition"),"title":no_contact(c["title"]),"channel":c["channel"]} for i,c in enumerate(cands[:4])],
            "status":"crawled"}

def jload(p,d):
    return json.load(open(p,encoding="utf-8")) if os.path.exists(p) else d
def jsave(p,o):
    json.dump(o,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=1)

# The crawl's own report (pipeline_state/crawl_report.json): what each part looked for and found, and every part that ended
# before its work was done. The machine's page shows the stops with the notes of the night (pipeline/door.py). On 24 November
# 2026 the lesson search ended after two dances and the run was green all the same: nothing but its log said so.
REPORT={"stops":[]}
def stopped(part,why):
    print(part+" stop: "+why); REPORT["stops"].append(part+" stop: "+str(why)[:140])
def report_saved():
    REPORT["at"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()); REPORT["mode"]=MODE
    # 31 December 2026: the searches asked of the video service against those the crawl may ask. Read that day: the crawl asked a handful of its
    # eighty a day (its waves were spent) while lessons in a dance's own language had not been looked for since 21 December. Nothing counted it.
    REPORT["searches"]={"asked":API_SEARCHES[0],"it_may_ask":API_SEARCH_MAX}
    os.makedirs("pipeline_state",exist_ok=True); jsave(os.path.join("pipeline_state","crawl_report.json"),REPORT)

def fetch_viral_targets():
    url=os.environ.get("SUPABASE_URL","").rstrip("/"); key=os.environ.get("SUPABASE_SERVICE_KEY","")
    if not url or not key: return []
    try:
        q=url+"/rest/v1/viral_challenges?select=slug,name,song&hero_video_youtube_id=is.null"
        req=urllib.request.Request(q, headers={"apikey":key,"Authorization":"Bearer "+key})
        with urllib.request.urlopen(req,timeout=30) as r: return json.loads(r.read().decode())
    except Exception as e:
        sys.stderr.write("viral targets fetch fail: "+str(e)+"\n"); return []

def main():
    if not YT_KEYS: print("ERROR: set YT_API_KEYS"); sys.exit(1)
    keys=Keys(YT_KEYS)
    REPORT.clear(); REPORT["stops"]=[]
    dances=jload(LIST_PATH,[])
    print("MODE="+MODE+" | dances="+str(len(dances))+" | keys="+str(len(YT_KEYS)))

    if MODE in ("all","hero"):
        cache=jload("crawler_cache.json",{}); out=jload("hero_results.json",{}); done=0; wrote=0
        RETRY_DAYS=21   # a dance whose candidates were all filtered is tried again after three weeks, not every day:
        today=time.strftime("%Y-%m-%d")   # daily retries of ~100 known failures burned the YouTube quota before never-tried dances got a turn
        def _retry(d):
            c=cache.get(d.get("slug"))
            if c is None: return True
            if not isinstance(c,dict) or c.get("hero_video_youtube_id"): return False
            t=c.get("tried_at")
            if not t: return True
            try:
                return (time.mktime(time.strptime(today,"%Y-%m-%d"))-time.mktime(time.strptime(t,"%Y-%m-%d")))/86400.0>=RETRY_DAYS
            except Exception:
                return True
        todo=[d for d in dances if d.get("publish") and not d.get("has_hero") and _retry(d) and d.get("wikipedia")]
        todo+=[d for d in dances if d.get("publish") and not d.get("has_hero") and _retry(d) and not d.get("wikipedia")]
        todo+=[d for d in dances if not d.get("publish") and not d.get("has_hero") and _retry(d)]
        todo.sort(key=lambda d: 0 if cache.get(d.get("slug")) is None else 1)   # never-tried dances first
        # The search of 14 December 2026 (HERO_RULE 2: the dance's own-language name, and the small film whose title names
        # the dance). The dances that found nothing under the older search are looked for once more under this one,
        # HERO_WAVE a day and those nearest the starting line first; before, each waited three weeks to be asked the same
        # English words again. After its look under this rule a dance waits the three weeks as before.
        HERO_WAVE=int(os.environ.get("HERO_WAVE","60")); hline=(jload(os.path.join("pipeline_state","active_ready.json"),{}) or {}).get("profiles") or {}
        due={d.get("slug") for d in todo}
        wave=[d for d in dances if d.get("publish") and not d.get("has_hero") and d.get("slug") not in due and isinstance(cache.get(d.get("slug")),dict)
              and not cache[d["slug"]].get("hero_video_youtube_id") and cache[d["slug"]].get("rule")!=HERO_RULE]
        wave.sort(key=lambda d: (len((hline.get(d.get("slug")) or {}).get("missing") or []) or 99, d.get("slug") or ""))
        todo+=wave[:HERO_WAVE]
        hnames=jload("native_names.json",{}) or {}
        def _hnative(d):
            """The dance's names in other languages as the lesson search wrote them down, when the article they come from is
            the dance's own. Nothing is asked of Wikipedia here: a dance without a record is looked for by the names the atlas has."""
            names=(hnames.get(d.get("slug")) or {}).get("names") or {}
            return names if (isinstance(names,dict) and own_article(d,names)) else {}
        print("hero: "+str(len(todo))+" to try ("+str(sum(1 for d in todo if cache.get(d.get('slug')) is None))+" never tried, "+str(len(wave[:HERO_WAVE]))+" once more under rule "+str(HERO_RULE)+" of "+str(len(wave))+" waiting)")
        left_all={}; own_asked=0; hbroke=0; h_start=time.time(); HERO_MINUTES=int(os.environ.get("HERO_MAX_MINUTES","45"))
        for kept in list(out.values())+list(cache.values()):   # the score of likes, views and comments kept beside a film chosen under the older rules
            if isinstance(kept,dict): kept.pop("crowd_score",None)
        for d in todo:
            if done>=B_HERO: break
            if time.time()-h_start>HERO_MINUTES*60: stopped("hero",str(HERO_MINUTES)+" minutes used, the rest wait for tomorrow"); break   # the night waits for the crawl to end
            if API_SEARCHES[0]>=HERO_SEARCHES: stopped("hero","its share of the day's searches is used ("+str(HERO_SEARCHES)+" of "+str(API_SEARCH_MAX)+"); the rest wait for tomorrow"); break
            try: res=pick_hero(d,keys,_hnative(d)); done+=1; hbroke=0
            except RuntimeError as e: stopped("hero",str(e)); break
            except SearchesUsed as e: stopped("hero",str(e)+"; the rest wait for tomorrow"); break
            except Exception as e:   # a search that broke or did not answer is not "no film exists": nothing is written, and the dance is looked for again tomorrow
                print("hero err "+str(d.get("slug"))+" "+str(e)[:60]); hbroke+=1
                if hbroke>=5: stopped("hero","five searches in a row broke or gave nothing; the rest wait for tomorrow"); break
                continue
            if isinstance(res,dict):
                res["tried_at"]=today; res["rule"]=HERO_RULE
                for k,v in (res.get("left_out") or {}).items(): left_all[k]=left_all.get(k,0)+v
                own_asked+=1 if _hnative(d) else 0
            cache[d["slug"]]=res
            if res.get("hero_video_youtube_id"): out[d["slug"]]=res; wrote+=1; print("HERO ok "+d["slug"]+" "+res["hero_video_youtube_id"])
            jsave("crawler_cache.json",cache); jsave("hero_results.json",out)
        print("hero: +"+str(wrote)+" ("+str(len(out))+" total)")
        REPORT["hero"]={"to_try":len(todo),"tried":done,"found":wrote,"once_more_under_the_new_search":len(wave[:HERO_WAVE]),"still_waiting_for_it":max(0,len(wave)-HERO_WAVE),
                        "looked_for_with_a_name_in_its_own_language":own_asked,"searches_it_asked":API_SEARCHES[0],"searches_it_may_ask":HERO_SEARCHES,"videos_left_out_by_reason":left_all}

    if MODE in ("all","tutorial"):
        tcache=jload("tutorial_cache.json",{}); tout=jload("tutorial_results.json",{}); done=0; wrote=0; skipped=0
        TUT_RETRY=int(os.environ.get("TUT_RETRY_DAYS","45")); tday=time.strftime("%Y-%m-%d")
        TUT_WAVE=int(os.environ.get("TUT_WAVE","100")); TUT_MINUTES=int(os.environ.get("TUT_MAX_MINUTES","100")); t_start=time.time(); redo=0; broke=0; again=0; unwidened=0; own_only=0
        line=(jload(os.path.join("pipeline_state","active_ready.json"),{}) or {}).get("profiles") or {}
        # What the video study said about each lesson it watched. A dance whose every lesson was rejected (not a lesson, or a
        # lesson for another thing of the same name) has no lesson, yet until 30 November 2026 it counted as "found" and was
        # never looked for again (29 dances that day). It is looked for once more now, then at the usual interval.
        # A lesson can be a real lesson of the dance and still not give what the dance lacks. Half of the 462 lessons studied
        # by 30 November 2026 name no mistake and no safety point; of the first 50 asked for their steps, 28 had no counting
        # at all and in 10 the two readers did not agree. A dance whose lessons were all watched, and that still lacks its
        # counted steps, its common mistakes or its lesson plan, also counted as "found" for good: 53 dances that day, 19 of
        # them one item from the starting line. It is looked for once more as well: the lessons already watched are not
        # offered again, and what is found goes in front of them.
        rejected={}; watched={}; uncounted={}
        for f in glob.glob(os.path.join("pedagogy","videos","*.json")):
            v=jload(f,{}) or {}
            if not (v.get("slug") and v.get("youtube_id")): continue
            if v.get("status")=="not_a_lesson": rejected.setdefault(v["slug"],set()).add(v["youtube_id"])
            elif v.get("status")=="ok":
                watched.setdefault(v["slug"],set()).add(v["youtube_id"])
                if (v.get("steps_study") or {}).get("status") in ("no_counts","differ"): uncounted.setdefault(v["slug"],set()).add(v["youtube_id"])
        ncache=jload("native_names.json",{}) or {}
        def _native(d):
            """The dance's name in other languages (rule 3): asked of Wikipedia once, and again after half a year. When
            Wikipedia does not answer this raises, and the dance is looked for again tomorrow like after any broken search."""
            c=ncache.get(d["slug"])
            if isinstance(c,dict):
                try:
                    if (time.mktime(time.strptime(tday,"%Y-%m-%d"))-time.mktime(time.strptime(c.get("at") or "","%Y-%m-%d")))/86400.0<180: return c.get("names") or {}
                except Exception: pass
            names=other_names(d.get("wikipedia"))
            ncache[d["slug"]]={"at":tday,"names":names}; jsave("native_names.json",ncache)
            return names
        def _own(d):
            """The dance's names in other languages, when the article they come from is the dance's own (own_article);
            none when it is a wider article: the dance is then looked for in its country's language under the name the atlas has."""
            names=_native(d)
            return names if own_article(d,names) else {}
        bys={d.get("slug"):d for d in dances}
        def _wider(slug):
            """Looked for under this rule before 30 November's correction, with the names of a wider article taken for
            the dance's own: it is looked for once more without them."""
            c=tcache.get(slug); nc=ncache.get(slug)
            return (isinstance(c,dict) and c.get("v")==WIDER_RULE and not c.get("na") and isinstance(nc,dict) and bool(nc.get("names"))
                    and slug in bys and not own_article(bys[slug],nc.get("names")))
        def _none_left(slug):
            ls=[l.get("youtube_id") for l in ((tout.get(slug) or {}).get("lessons") or []) if isinstance(l,dict)]
            return bool(ls) and all(i in rejected.get(slug,()) for i in ls)
        def _wants_more(slug):
            """The dance still lacks something a lesson gives (its counted steps, its common mistakes, its lesson plan), and
            every lesson of it that the study will watch (the first four of its list: pipeline/pedagogy.py, pick_targets)
            was watched and did not give it. When the counted steps are all it lacks from a lesson, the steps question has
            to have been asked of each lesson first: its two readers may still agree."""
            v=line.get(slug) or {}
            lacks={"footwork_counts","mistakes","lesson_plan"} & set(v.get("missing") or [])
            if v.get("state")!="building" or not lacks: return False
            ls=[l.get("youtube_id") for l in ((tout.get(slug) or {}).get("lessons") or []) if isinstance(l,dict)][:4]
            if not any(i in watched.get(slug,()) for i in ls) or not all(i in watched.get(slug,()) or i in rejected.get(slug,()) for i in ls): return False
            return lacks!={"footwork_counts"} or all(i in uncounted.get(slug,()) or i in rejected.get(slug,()) for i in ls)
        def _old_rule(slug):
            c=tcache.get(slug); return isinstance(c,dict) and not c.get("n") and c.get("v")!=TUT_RULE
        def _asked_lately(slug):
            """Asked the English words within TUT_RETRY days: they are not asked again so soon."""
            c=tcache.get(slug)
            try: return isinstance(c,dict) and (time.mktime(time.strptime(tday,"%Y-%m-%d"))-time.mktime(time.strptime(c.get("at") or "","%Y-%m-%d")))/86400.0<TUT_RETRY
            except Exception: return False
        def _need(slug):
            """0 for a published dance on the way to the starting line that lacks what only a lesson gives; then the fewest items missing."""
            v=line.get(slug) or {}; miss=v.get("missing") or []
            return (0 if v.get("state")=="building" and {"footwork_counts","study_video","mistakes","lesson_plan"} & set(miss) else 1, len(miss))
        def _tut_due(slug):
            """Never tried; or found nothing under an older rule (once more under this one, TUT_WAVE dances a day); or
            tried and found nothing at least TUT_RETRY days ago (lessons appear on the web all the time)."""
            c=tcache.get(slug)
            if c is None: return True
            if not isinstance(c,dict): return False
            if _wider(slug): return True
            if c.get("n"):
                if _none_left(slug):
                    if not c.get("rej"): return True   # not yet looked for again since its lessons were rejected
                elif _wants_more(slug):
                    if not c.get("more"): return True   # not yet looked for again since its lessons did not give what it lacks
                else: return False
            if c.get("v")!=TUT_RULE: return True
            try: return (time.mktime(time.strptime(tday,"%Y-%m-%d"))-time.mktime(time.strptime(c.get("at") or "2026-01-01","%Y-%m-%d")))/86400.0>=TUT_RETRY
            except Exception: return True
        elig=[d for d in dances if d.get("publish") and lessons_looked_for(d) and _tut_due(d.get("slug")) and d.get("wikipedia")]
        elig.sort(key=lambda d: (0 if d.get("slug") not in tcache else 1,)+_need(d.get("slug")))   # never-tried dances first, then those nearest the line
        for d in elig:
            if done>=B_TUT: break
            if time.time()-t_start>TUT_MINUTES*60: stopped("tut",str(TUT_MINUTES)+" minutes used, the rest wait for tomorrow"); break
            if _old_rule(d.get("slug")):
                if redo>=TUT_WAVE: continue
                redo+=1
            more=_wants_more(d.get("slug"))   # it has lessons, and none of them gave what it lacks: one more is looked for
            wider=_wider(d.get("slug"))        # it was looked for with a wider article's names: once more without them
            brought=wider and bool((tcache.get(d.get("slug")) or {}).get("n"))   # and that look kept lessons
            # rule 4: a dance that found nothing under an older rule and was asked the English words lately is asked in its own language only
            plain=not (_old_rule(d.get("slug")) and _asked_lately(d.get("slug")) and not more and not wider)
            try: lessons=lesson_eval(d,keys,set(rejected.get(d.get("slug"),()))|(watched.get(d.get("slug"),set()) if more else set()),_own(d),plain); done+=1; broke=0; own_only+=0 if plain else 1
            except RuntimeError as e: stopped("tut",str(e)); break
            except SearchesUsed as e: stopped("tut",str(e)+"; the rest wait for tomorrow"); break
            except Exception as e:   # a search that broke or gave nothing at all is not "no lesson exists": the dance is looked for again tomorrow
                print("tut err "+d["slug"]+" "+str(e)[:60]); broke+=1
                if broke>=5: stopped("tut","five searches in a row broke or gave nothing; the rest wait for tomorrow"); break
                continue
            if more:
                again+=1
                if lessons:   # the new lessons in front, the watched ones behind them: the study watches the first four of a dance's list
                    new={l.get("youtube_id") for l in lessons}
                    lessons=lessons+[l for l in ((tout.get(d["slug"]) or {}).get("lessons") or []) if isinstance(l,dict) and l.get("youtube_id") in watched.get(d["slug"],()) and l.get("youtube_id") not in new]
            if wider:
                unwidened+=1
                if brought and not more:
                    # what the wider names brought leaves. A lesson stays when the study watched and accepted it, or when
                    # its own title names the dance by the dance's own names (the search need not find it a second time).
                    mine=[x for x in dict.fromkeys([norm(d.get("name") or d["slug"])]+[norm(a) for a in d.get("aliases",[])]) if x and (len(x)>=3 or UNSPACED.search(x))]
                    new={l.get("youtube_id") for l in lessons}
                    lessons=lessons+[l for l in ((tout.get(d["slug"]) or {}).get("lessons") or []) if isinstance(l,dict) and l.get("youtube_id") not in new
                                     and (l.get("youtube_id") in watched.get(d["slug"],()) or name_in(norm(l.get("title")),mine))]
                    if not lessons and d["slug"] in tout: tout.pop(d["slug"]); print("TUT -- "+d["slug"]+" what a wider article's names had brought is taken out")
            tcache[d["slug"]]={"n":len(lessons),"at":tday,"v":TUT_RULE,"na":1}
            if d["slug"] in rejected: tcache[d["slug"]]["rej"]=True   # looked for again after the study rejected what was found before
            if more: tcache[d["slug"]]["more"]=True                   # looked for again after its lessons did not give what it lacks
            if lessons: tout[d["slug"]]={"lessons":lessons,"status":"in_review"}; wrote+=1; print("TUT ok "+d["slug"]+" lessons="+str(len(lessons)))
            else: print("TUT -- "+d["slug"]+" none")
            jsave("tutorial_cache.json",tcache); jsave("tutorial_results.json",tout)
        print("tutorial: +"+str(wrote)+" ("+str(len(tout))+" total); looked for again under rule "+str(TUT_RULE)+": "+str(redo)+"; sacred auto-skipped")
        REPORT["lessons"]={"due":len(elig),"looked_at":done,"found":wrote,"second_looks":redo,"one_more_lesson":again,"without_a_wider_articles_names":unwidened,"asked_in_their_own_language_only":own_only}

    if MODE in ("all","viral"):
        vcache=jload("viral_cache.json",{}); vout=jload("viral_results.json",{}); done=0; wrote=0
        seeds=list(VIRAL_SEEDS)
        seen={s.get("slug") for s in seeds}
        for nm in VIRAL_DISCOVERY:
            sl=slugify(nm)
            if sl not in seen: seeds.append({"slug":sl,"name":nm,"type":"challenge","platform":"tiktok","song":"","status":"discovered"}); seen.add(sl)
        for t in fetch_viral_targets():
            sl=t.get("slug")
            if sl and sl not in seen: seeds.append({"slug":sl,"name":t.get("name") or sl,"song":t.get("song") or "","type":"challenge","platform":"tiktok","status":"db"}); seen.add(sl)
        todo=[s for s in seeds if s.get("slug") not in vcache]
        for s in todo:
            if done>=B_VIRAL: break
            try: r=viral_eval(s,keys); done+=1
            except RuntimeError as e: stopped("viral",str(e)); break
            except SearchesUsed as e: stopped("viral",str(e)+"; the rest wait for tomorrow"); break
            except Exception as e: print("viral err "+str(s.get("slug"))+" "+str(e)[:60]); continue   # a search that broke is not "nothing by this name": the seed is asked again
            vcache[s["slug"]]=True
            if r:
                entry=dict(s); entry.update(r); entry["collection"]="viral_challenges"; vout[s["slug"]]=entry; wrote+=1; print("VIRAL ok "+s["slug"]+" "+r["hero_video_youtube_id"]+" views="+str(r["views"]))
            else: print("VIRAL -- "+s["slug"]+" none")
            jsave("viral_cache.json",vcache); jsave("viral_results.json",vout)
        print("viral: +"+str(wrote)+" ("+str(len(vout))+" total)")
        REPORT["viral"]={"found":wrote}

    report_saved()
    print("RUN COMPLETE | searches used="+str(keys.n))

if __name__=="__main__":
    main()
