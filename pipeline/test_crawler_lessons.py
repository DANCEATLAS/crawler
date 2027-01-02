"""Offline checks for the lesson search of 24 November 2026 (crawler.py, rule 2): a video whose own title names the dance
and a lesson is a candidate even when few people watched it, and the dances that found nothing under the older rule are
looked for once more, a bounded number a day, those nearest the starting line first."""
import io
import json
import os
import sys
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import crawler  # noqa: E402  (the crawler lives at the repository's root)

from .common import jload  # noqa: E402
from .test_foundation import TemporaryProject  # noqa: E402


def video(vid, title, seconds=300, views=40, likes=1, comments=0, description="", category="26", embeddable=True, channel="A teacher"):
    return {"id": vid, "snippet": {"title": title, "description": description, "channelTitle": channel, "categoryId": category},
            "statistics": {"viewCount": str(views), "likeCount": str(likes), "commentCount": str(comments)},
            "contentDetails": {"duration": f"PT{seconds // 60}M{seconds % 60}S", "definition": "hd"}, "status": {"embeddable": embeddable}}


class LessonRuleTests(unittest.TestCase):
    DANCE = {"slug": "odzemek", "name": "Odzemek", "country": "Slovakia", "aliases": ["Odzemok"]}

    def find(self, items, said=None):
        with patch.object(crawler, "search_ids", return_value=[i["id"] for i in items]), patch.object(crawler, "search_own", return_value=[]), \
                patch.object(crawler, "videos", return_value=items), patch.object(crawler, "comments", side_effect=lambda vid, keys, n=100: (said or {}).get(vid, [])):
            return crawler.lesson_eval(self.DANCE, None)

    def test_a_lesson_named_in_its_title_is_a_candidate_though_few_watched_and_nobody_commented(self):
        out = self.find([video("a", "Odzemek dance tutorial - basic steps")])
        self.assertEqual(out, [{"youtube_id": "a", "title": "Odzemek dance tutorial - basic steps", "channel": "A teacher", "level": "general", "lesson_status": "candidate"}])

    def test_no_comment_is_asked_for_whatever_a_film_has(self):
        asked = []
        items = [video("a", "Odzemek dance tutorial - basic steps"), video("b", "Odzemek dance tutorial for beginners", comments=7)]
        with patch.object(crawler, "search_ids", return_value=["a", "b"]), patch.object(crawler, "search_own", return_value=[]), \
                patch.object(crawler, "videos", return_value=items), patch.object(crawler, "comments", side_effect=lambda vid, keys, n=100: asked.append(vid) or []):
            out = crawler.lesson_eval(self.DANCE, None)
        self.assertEqual(asked, [])                                                        # 22 December 2026: the question is closed; 31 December: this search no longer calls it
        self.assertEqual([l["youtube_id"] for l in out], ["b", "a"])                       # both are candidates; the lesson for beginners first

    def test_the_title_has_to_name_both_the_dance_and_a_lesson(self):
        self.assertEqual(self.find([video("a", "Folk dance tutorial", description="We learn the Odzemek today")]), [])      # the dance only in the description
        self.assertEqual(self.find([video("b", "Odzemek at the festival in Detva")]), [])                                    # no lesson in the title
        self.assertEqual(len(self.find([video("c", "Odzemok - how to dance, step by step")])), 1)                             # another name of the dance counts

    def test_music_films_clips_that_cannot_be_embedded_and_snippets_stay_out(self):
        for item in (video("a", "Odzemek tutorial", category="10"), video("b", "Odzemek tutorial (official video)"), video("c", "Odzemek tutorial - movie scene"),
                     video("d", "Odzemek tutorial", embeddable=False), video("e", "Odzemek tutorial", seconds=45), video("f", "Odzemek tutorial", seconds=2 * 3600)):
            self.assertEqual(self.find([item]), [], item["snippet"]["title"])

    def test_nothing_the_viewers_gave_lets_a_film_in_keeps_it_out_or_puts_it_in_order(self):
        # 31 December 2026. The owner's rule of 22 December and the video service's rules for developers: no figure is made from likes, views or comments.
        # Until this day a film widely watched and hardly liked was left out, a film was let in by the number of its comments, the candidates stood in
        # the order of comments and likes, and what viewers wrote decided between them (that last question has been closed since 22 December).
        said = {"loved": ["Finally clicked, thank you so much!", "Best teacher, so clear and easy to follow"], "scolded": ["this is wrong", "confusing and too fast"]}
        items = [video("unloved", "Odzemek tutorial part 1", views=50000, likes=10), video("scolded", "Odzemek tutorial part 2", comments=3),
                 video("advanced", "Odzemek tutorial for advanced dancers", views=90000, likes=9000, comments=400), video("loved", "Learn the Odzemek", views=9000, likes=400, comments=30),
                 video("first", "Odzemek for beginners, lesson 1"), video("described", "A folk dance class", description="Odzemek tutorial, step by step", views=9000, likes=400, comments=30)]
        out = self.find(items, said)
        # a lesson for beginners first, then the searches' own order; three at most; the film that names the dance only in its description is none of them
        self.assertEqual([(l["youtube_id"], l["level"], l["lesson_status"]) for l in out], [("first", "beginner", "candidate"), ("unloved", "general", "candidate"), ("scolded", "general", "candidate")])
        self.assertEqual(len(out), crawler.LESSONS_A_SEARCH)
        for l in out:
            self.assertEqual(sorted(l), ["channel", "lesson_status", "level", "title", "youtube_id"])        # no praise, no complaint, no ratio comes with a film
        figures = lambda views, likes, comments: [video(v, "Odzemek tutorial %s" % v, views=views, likes=likes, comments=comments) for v in ("x", "y", "z", "w")]
        self.assertEqual(self.find(figures(0, 0, 0)), self.find(figures(10 ** 7, 3, 10 ** 5)))               # the same films with other figures: the same answer
        import inspect
        body = inspect.getsource(crawler.lesson_eval)
        for word in ("likeCount", "viewCount", "commentCount", "statistics", "comments("):
            self.assertNotIn(word, body)
        from . import shelves
        self.assertEqual(crawler.LEVEL_FIRST, shelves.LEVEL_FIRST)                                           # one order of levels, in the search and on the shelves


class OwnLanguageTests(unittest.TestCase):
    """Lesson rule 3 (30 November 2026): the dance's name in the languages of its country."""

    def wikipedia(self, pages):
        asked = []

        def urlopen(req, timeout=30):
            asked.append((req.full_url, req.get_header("User-agent")))
            answer = pages.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(json.dumps(answer).encode())
        return patch.object(crawler.urllib.request, "urlopen", side_effect=urlopen), asked

    def test_the_names_are_the_titles_of_the_dances_article_in_the_languages_we_can_search_in(self):
        links = lambda *pairs: [{"lang": l, "*": title} for l, title in pairs]
        net, asked = self.wikipedia([{"query": {"pages": {"1": {"langlinks": links(("ko", "검무 (춤)"), ("ja", "剣舞"), ("simple", "Geommu"), ("eo", "Geomuo"))}}}, "continue": {"llcontinue": "1|fr"}},
                                     {"query": {"pages": {"1": {"langlinks": links(("fr", "Geommu (danse)"), ("zh", "劍舞"))}}}}])
        with net:
            self.assertEqual(crawler.other_names("https://en.wikipedia.org/wiki/Geommu_(dance)"), {"ko": "검무", "ja": "剣舞", "fr": "Geommu", "zh": "劍舞"})
        self.assertEqual(len(asked), 2)
        self.assertIn("titles=Geommu+%28dance%29", asked[0][0])
        self.assertTrue(asked[0][0].startswith("https://en.wikipedia.org/w/api.php?") and "llcontinue=1%7Cfr" in asked[1][0] and "DancingAtlasCrawler" in asked[0][1])
        self.assertEqual(crawler.other_names(""), {})                                        # no article: no names, and nobody is asked
        net, _ = self.wikipedia([urllib.error.URLError("no route")])
        with net, self.assertRaises(urllib.error.URLError):                                  # no answer is not "no name"
            crawler.other_names("https://en.wikipedia.org/wiki/Geommu")

    def test_a_dance_is_looked_for_in_the_languages_of_its_country_in_which_it_has_a_name(self):
        langs = crawler.lesson_languages
        self.assertEqual((langs("South Korea", {"ko": "검무", "ja": "剣舞"}), langs("Greece", {"el": "Καλαματιανός"}), langs("Greece", {"ru": "Каламатьянос"}), langs("United States", {"es": "x"})),
                         (["ko"], ["el"], [], []))
        self.assertEqual((langs("India", {"hi": "ओयिलाट्टम", "ta": "ஒயிலாட்டம்", "ml": "ഒയിലാട്ടം", "bn": "x"}), langs("United Kingdom (origin)", {}), langs("Bolivia, Peru", {"es": "Waka waka"}), langs(None, None)),
                         (["ta", "ml"], [], ["es"], []))                                     # the regional languages before Hindi, two at most
        self.assertEqual(sorted(l for ls in crawler.TUT_LANGS.values() for l in ls if l not in crawler.TUT_LOCAL), [])      # every language of a country can be searched in

    def find(self, dance, items, native, by_query):
        asked = []

        def ytdlp(q, n=20):
            asked.append(q)
            return list(by_query.get(q, []))
        with patch.object(crawler, "search_ids", side_effect=lambda q, keys, n=14: asked.append(q) or list(by_query.get(q, []))), patch.object(crawler, "search_own", side_effect=lambda q, keys, n=20: ytdlp(q, n)), \
                patch.object(crawler, "videos", side_effect=lambda ids, keys: [i for i in items if i["id"] in ids]), patch.object(crawler, "comments", return_value=[]):
            return crawler.lesson_eval(dance, None, native=native), asked

    def test_a_lesson_titled_in_the_dances_own_script_is_asked_for_and_recognised(self):
        greek = {"slug": "kalamatianos", "name": "Kalamatianos", "country": "Greece", "aliases": []}
        items = [video("gr", "Καλαματιανός βήματα για αρχάριους"), video("perf", "Καλαματιανός - παράσταση"), video("other", "Τσάμικος βήματα")]
        lessons, asked = self.find(greek, items, {"el": "Καλαματιανός"}, {"Καλαματιανός βήματα": ["gr", "perf", "other"]})
        self.assertEqual(([l["youtube_id"] for l in lessons], lessons[0]["lesson_status"]), (["gr"], "candidate"))     # the title names the dance and a lesson, in Greek
        self.assertEqual(asked, ["Kalamatianos dance tutorial", "Kalamatianos dance for beginners", "learn Kalamatianos dance", "Καλαματιανός χορός μάθημα", "Καλαματιανός βήματα", "Καλαματιανός tutorial"])
        # without the Greek name the same video cannot be recognised: its title does not hold the name the atlas has
        self.assertEqual(self.find(greek, items, None, {"Kalamatianos βήματα": ["gr"]})[0], [])
        self.assertEqual(self.find(greek, items, None, {"Kalamatianos dance tutorial": ["perf"]})[1][3:], ["Kalamatianos χορός μάθημα", "Kalamatianos βήματα"])     # no name in the language known: the old searches
        # a two-letter Korean name, written into a title without spaces
        korean = {"slug": "geommu", "name": "Geommu", "country": "South Korea"}
        lessons, asked = self.find(korean, [video("ko", "한국무용 검무배우기 1강"), video("song", "검무 공연 영상")], {"ko": "검무"}, {"검무 배우기": ["ko", "song"]})
        self.assertEqual(([l["youtube_id"] for l in lessons], asked[3:]), (["ko"], ["검무 배우기", "검무 강좌", "검무 tutorial"]))
        self.assertEqual((crawler.name_in("전통검무배우기", ["검무"]), crawler.name_in("a polka for you", ["olka"]), crawler.name_in("the hora step", ["hora"])), (True, False, True))

    def test_a_search_in_a_dances_own_language_is_asked_through_the_services_own_interface_and_counted(self):
        asked = []

        def api(path, params, keys):
            asked.append((path, params.get("q"), params.get("type"), params.get("maxResults")))
            if params.get("q") == "broken":
                raise RuntimeError("all keys exhausted (quota)")
            return {"items": [{"id": {"videoId": "g1"}}, {"id": {}}, {"id": {"videoId": "g2"}}]} if params.get("q") != "nothing" else {"items": []}
        with patch.object(crawler, "api", side_effect=api), patch.object(crawler, "API_SEARCHES", [0]), patch.object(crawler, "API_SEARCH_MAX", 3), \
                patch.object(crawler, "_ytdlp_search", side_effect=AssertionError("the outside downloader stays closed")):
            self.assertEqual((crawler.search_own("Καλαματιανός βήματα", None), crawler.search_own("nothing", None)), (["g1", "g2"], []))    # an empty list is the service's answer
            self.assertEqual((asked[0], crawler.API_SEARCHES[0]), (("search", "Καλαματιανός βήματα", "video", "20"), 2))
            with self.assertRaises(RuntimeError):                                              # a key that is spent is not 'nothing found'
                crawler.search_own("broken", None)
            with self.assertRaises(crawler.SearchesUsed):                                      # nor is a search that was not asked
                crawler.search_own("Καλαματιανός tutorial", None)
            self.assertEqual((len(asked), crawler.API_SEARCHES[0]), (3, 3))
        self.assertTrue(issubclass(crawler.SearchesUsed, LookupError) and 0 < crawler.API_SEARCH_MAX <= 80)
        # the words asked: the dance's name in the languages of its country; with no such name, the words of its country's language around the atlas's name
        greek = {"slug": "kalamatianos", "name": "Kalamatianos", "country": "Greece"}
        self.assertEqual(crawler.own_queries(greek, {"el": "Καλαματιανός"}), ["Καλαματιανός χορός μάθημα", "Καλαματιανός βήματα", "Καλαματιανός tutorial"])
        self.assertEqual(crawler.own_queries(greek), ["Kalamatianos χορός μάθημα", "Kalamatianos βήματα"])
        self.assertEqual(crawler.own_queries({"slug": "x", "name": "X", "country": "Atlantis"}), [])
        twice = crawler.own_queries({"slug": "dangdut", "name": "Dangdut", "country": "Indonesia"}, {"id": "Dangdut", "ms": "Dangdut"})
        self.assertEqual((twice.count("Dangdut tutorial"), len(twice), len(set(twice))), (1, 5, 5))       # one name in two languages: the shared words are asked once
        # asked in its own language only: the English words are not asked, and an answer of nothing is 'nothing by these words', not a search that broke
        items = [video("gr", "Καλαματιανός βήματα για αρχάριους")]
        said = []
        with patch.object(crawler, "search_ids", side_effect=AssertionError("the English words are not asked")), patch.object(crawler, "search_own", side_effect=lambda q, keys, n=20: said.append(q) or ["gr"]), \
                patch.object(crawler, "videos", side_effect=lambda ids, keys: [i for i in items if i["id"] in ids]):
            self.assertEqual([l["youtube_id"] for l in crawler.lesson_eval(greek, None, native={"el": "Καλαματιανός"}, plain=False)], ["gr"])
        self.assertEqual(said, crawler.own_queries(greek, {"el": "Καλαματιανός"}))
        with patch.object(crawler, "search_ids", side_effect=AssertionError("the English words are not asked")), patch.object(crawler, "search_own", return_value=[]), patch.object(crawler, "videos", return_value=[]):
            self.assertEqual(crawler.lesson_eval(greek, None, native={"el": "Καλαματιανός"}, plain=False), [])
            self.assertEqual(crawler.lesson_eval({"slug": "x", "name": "X", "country": "Atlantis"}, None, plain=False), [])      # nothing to ask: nothing asked, nothing found
        with patch.object(crawler, "search_ids", return_value=[]), patch.object(crawler, "search_own", return_value=[]), self.assertRaises(LookupError):
            crawler.lesson_eval(greek, None, native={"el": "Καλαματιανός"})                    # with the English words asked, nothing at all is still a search that did not answer

    def test_the_own_language_finds_go_first_and_one_question_carries_fifty_videos(self):
        dance = {"slug": "kalamatianos", "name": "Kalamatianos", "country": "Greece"}
        english, own = ["e%d" % i for i in range(60)], ["g%d" % i for i in range(40)]
        seen = []
        with patch.object(crawler, "search_ids", return_value=english), patch.object(crawler, "search_own", return_value=own), \
                patch.object(crawler, "videos", side_effect=lambda ids, keys: seen.extend(ids) or []), patch.object(crawler, "comments", return_value=[]):
            crawler.lesson_eval(dance, None, skip={"g0"}, native={"el": "Καλαματιανός"})
        self.assertEqual((len(seen), seen[:2], seen[24:26], "g0" in seen), (50, ["g1", "g2"], ["g25", "e0"], False))

    def test_at_the_days_cap_a_search_says_so_and_what_the_days_last_searches_found_is_kept(self):
        # 1 January 2027, found in the sweep for gaps: at the cap the English search answered "no video" without asking. The short films' loop took
        # that for an answer and marked its seed as looked at; the lessons' loop counted five "broken" searches and stopped for the wrong reason.
        with patch.object(crawler, "API_SEARCHES", [3]), patch.object(crawler, "API_SEARCH_MAX", 3), patch.object(crawler, "api", side_effect=AssertionError("nothing is asked past the cap")), \
                self.assertRaises(crawler.SearchesUsed):
            crawler.search_ids("salsa dance tutorial", None)
        dance = {"slug": "kalamatianos", "name": "Kalamatianos", "country": "Greece"}
        used = crawler.SearchesUsed("the day's searches of the video service are used")
        seen = []
        videos = lambda ids, keys: seen.extend(ids) or []
        with patch.object(crawler, "search_ids", side_effect=[["e1", "e2"], used]), patch.object(crawler, "search_own", side_effect=used), patch.object(crawler, "videos", side_effect=videos):
            crawler.lesson_eval(dance, None, native={"el": "Καλαματιανός"})                 # the first search found two and the cap came at the second: the two are looked at
        self.assertEqual(seen, ["e1", "e2"])
        with patch.object(crawler, "search_ids", side_effect=used), patch.object(crawler, "search_own", side_effect=AssertionError("not reached")), self.assertRaises(crawler.SearchesUsed):
            crawler.lesson_eval(dance, None, native={"el": "Καλαματιανός"})                 # nothing was asked for this dance: it waits for tomorrow, and is not written as having no lesson
        with patch.object(crawler, "search_ids", return_value=[]), patch.object(crawler, "search_own", side_effect=used), self.assertRaises(crawler.SearchesUsed):
            crawler.lesson_eval(dance, None, native={"el": "Καλαματιανός"})                 # three English searches answered nothing and the cap came before its own language: the same
        src = open(crawler.__file__, encoding="utf-8").read()
        loop = src[src.index("try: r=viral_eval(s,keys); done+=1"):src.index("vcache[s[\"slug\"]]=True")]
        self.assertIn('except SearchesUsed as e: stopped("viral",str(e)+"; the rest wait for tomorrow"); break', loop)       # the short films' loop stops, and marks no seed it did not ask
        self.assertIn("continue", loop.split("except Exception as e:")[1])

    def test_lesson_words_of_many_languages_are_known(self):
        for title in ("Пайдушко хоро стъпки", "Ужичко коло кораци", "як танцювати гопак", "Căluşarii pași de bază", "csárdás lépések kezdőknek", "آموزش رقص بندری", "สอนรำไทย รำวงมาตรฐาน",
                      "hướng dẫn múa sạp", "הורה לימוד ריקוד", "ქართული ცეკვის გაკვეთილი", "Yallı rəqs dərsi", "Քոչարի պարի դաս", "jinsi ya kucheza chakacha", "hambo steg för steg", "halling trinn",
                      "polka kroky", "ভরতনাট্যম নাচ শেখা", "ஒயிலாட்டம் கற்றுக்கொள்ள", "秧歌教學", "阿波踊り 講座", "탈춤 따라하기"):
            self.assertTrue(crawler.TUT_WORD.search(title), title)
        for title in ("Kalamatianos - Greek festival 2019", "Пайдушко хоро - ансамбъл Пирин", "秧歌表演", "a string quartet in Trinidad"):
            self.assertFalse(crawler.TUT_WORD.search(title), title)


class VideoServiceTests(unittest.TestCase):
    """The crawl of 24 November 2026: a video with its comments turned off answers 403; read as a spent key, it retired every
    key in turn on that one video, the lesson search ended after two dances and the viral search found nothing."""

    @staticmethod
    def refused(reason, code=403):
        body = json.dumps({"error": {"code": code, "errors": [{"reason": reason}]}}).encode() if reason is not None else b"not json"
        return urllib.error.HTTPError("https://video.invalid/", code, "refused", None, io.BytesIO(body))

    def service(self, answers):
        """answers: key -> a reason for refusing, or a dict to answer with."""
        asked = []
        def urlopen(url, timeout=30):
            key = url.split("key=")[1].split("&")[0]; asked.append(key); a = answers[key]
            if isinstance(a, dict): return io.BytesIO(json.dumps(a).encode())
            raise self.refused(a)
        return patch.object(crawler.urllib.request, "urlopen", side_effect=urlopen), asked

    def test_comments_turned_off_is_an_answer_about_the_video_and_no_key_is_retired(self):
        for reason in ("commentsDisabled", "forbidden", None):                             # None: a refusal that cannot be read
            keys = crawler.Keys(["k1", "k2"]); net, asked = self.service({"k1": reason, "k2": reason})
            with net:
                with self.assertRaises(LookupError):
                    crawler.api("commentThreads", {"videoId": "x"}, keys)
                self.assertEqual(crawler.comments("x", keys), [])                          # closed on 22 December 2026: the crawl asks for no comment at all
            self.assertEqual((asked, keys.dead, keys.cur()), (["k1"], set(), "k1"), reason)

    def test_a_spent_key_is_retired_and_the_next_one_is_asked(self):
        keys = crawler.Keys(["k1", "k2"]); net, asked = self.service({"k1": "quotaExceeded", "k2": {"items": [{"id": "v"}]}})
        with net:
            self.assertEqual(crawler.videos(["v"], keys), [{"id": "v"}])
            self.assertEqual(crawler.api("commentThreads", {"videoId": "v"}, keys), {"items": [{"id": "v"}]})
        self.assertEqual((asked, keys.dead, keys.cur()), (["k1", "k2", "k2"], {0}, "k2"))

    def test_when_every_key_is_spent_the_run_is_told_so(self):
        keys = crawler.Keys(["k1", "k2"]); net, asked = self.service({"k1": "quotaExceeded", "k2": "dailyLimitExceeded"})
        with net, self.assertRaises(RuntimeError):
            crawler.videos(["v"], keys)
        self.assertEqual((asked, keys.cur()), (["k1", "k2"], None))
        keys = crawler.Keys(["k1"]); net, asked = self.service({"k1": "quotaExceeded"})   # a spent key is a spent key on the comments question too
        with net, self.assertRaises(RuntimeError):
            crawler.api("commentThreads", {"videoId": "x"}, keys)


class LookedForAgainTests(TemporaryProject):
    def crawl(self, dances, cache, results, env=None, found=None, line=None, names=None, articles=None):
        """articles: the title of a dance's Wikipedia address when it is not the dance's own name ({"khevsuruli": "Georgian_dance"})."""
        self.save("dance_list.json", [dict({"publish": True, "wikipedia": "https://en.wikipedia.org/wiki/" + (articles or {}).get(s, s)}, slug=s, name=s) for s in dances])
        self.save("tutorial_cache.json", cache)
        self.save("tutorial_results.json", results)
        if line:
            self.save("pipeline_state/active_ready.json", {"profiles": line})
        tried = []
        self.skipped = {}

        self.named = {}

        self.plain = {}

        def lesson_eval(d, keys, skip=(), native=None, plain=True):
            tried.append(d["slug"])
            self.skipped[d["slug"]] = set(skip)
            self.named[d["slug"]] = native
            self.plain[d["slug"]] = plain
            answer = (found or {}).get(d["slug"], [])
            if isinstance(answer, Exception):
                raise answer
            return answer
        asked = self.wikipedia = []

        def other_names(url):
            asked.append(url)
            if isinstance(names, Exception):
                raise names
            return dict(names or {})
        with patch.object(crawler, "YT_KEYS", ["k"]), patch.object(crawler, "MODE", "tutorial"), patch.object(crawler, "lesson_eval", side_effect=lesson_eval), \
                patch.object(crawler, "other_names", side_effect=other_names), patch.dict("os.environ", env or {}), patch("builtins.print"):
            crawler.main()
        return tried, jload("tutorial_cache.json"), jload("tutorial_results.json")

    def test_a_dance_that_found_nothing_under_the_older_rule_is_looked_for_once_more(self):
        today = crawler.time.strftime("%Y-%m-%d")
        lesson = [{"youtube_id": "v", "lesson_status": "candidate"}]
        tried, cache, results = self.crawl(["has", "empty-old", "empty-new", "never"],
                                           {"has": {"n": 1}, "empty-old": {"n": 0, "at": today}, "empty-new": {"n": 0, "at": today, "v": crawler.TUT_RULE}},
                                           {"has": {"lessons": lesson, "status": "in_review"}}, found={"empty-old": lesson})
        self.assertEqual(tried, ["never", "empty-old"])                                   # never tried first; not the one that has a lesson, not the one this rule already tried
        self.assertEqual((cache["empty-old"]["n"], cache["empty-old"]["v"], cache["never"]["v"]), (1, crawler.TUT_RULE, crawler.TUT_RULE))
        self.assertEqual(sorted(results), ["empty-old", "has"])

    def test_a_bounded_number_a_day_and_the_dances_nearest_the_line_first(self):
        old = {s: {"n": 0, "at": "2026-11-20"} for s in ("far", "near", "nearest", "unknown")}
        line = {"far": {"state": "building", "missing": ["footwork_counts", "mistakes", "posture", "arms"]}, "near": {"state": "building", "missing": ["footwork_counts", "mistakes"]},
                "nearest": {"state": "building", "missing": ["footwork_counts"]}}
        tried, cache, _ = self.crawl(["far", "near", "nearest", "unknown"], old, {}, env={"TUT_WAVE": "2"}, line=line)
        self.assertEqual(tried, ["nearest", "near"])
        self.assertEqual([cache[s].get("v") for s in ("nearest", "near", "far", "unknown")], [crawler.TUT_RULE, crawler.TUT_RULE, None, None])

    def test_a_search_that_broke_is_not_written_down_as_no_lesson(self):
        tried, cache, _ = self.crawl(["a", "b"], {}, {}, found={"a": ValueError("the video service answered with an error")})
        self.assertEqual((tried, sorted(cache)), (["a", "b"], ["b"]))                     # "a" is looked for again tomorrow

    def test_searches_that_gave_no_video_at_all_are_not_no_lesson_and_five_in_a_row_stop_the_day(self):
        with patch.object(crawler, "search_ids", return_value=[]), patch.object(crawler, "search_own", return_value=[]), patch.object(crawler, "videos", return_value=[]):
            with self.assertRaises(LookupError):                                          # blocked, timed out or over the day's cap: nothing was looked at
                crawler.lesson_eval({"slug": "x", "name": "Xdance"}, ["k"])
        silent = LookupError("no search gave any video")
        names = ["d%d" % i for i in range(8)]
        tried, cache, _ = self.crawl(names, {}, {}, found={n: silent for n in names})
        self.assertEqual((len(tried), cache), (5, {}))                                    # the day stops after five; nothing is written down, all are looked for again
        tried, cache, _ = self.crawl(names, {}, {}, found={n: silent for n in names[:4]})
        self.assertEqual((len(tried), sorted(cache)), (8, names[4:]))                     # four broke, then the search answered: the day goes on

    def test_a_dance_whose_every_lesson_the_study_rejected_is_looked_for_again(self):
        # 30 November 2026: 29 dances had only lessons the video study had rejected; they counted as "found" and were never looked for again
        today = crawler.time.strftime("%Y-%m-%d")
        for vid, slug, status in (("bad1", "all-rejected", "not_a_lesson"), ("bad2", "all-rejected", "not_a_lesson"), ("bad3", "one-left", "not_a_lesson"), ("good", "one-left", "ok")):
            self.save(f"pedagogy/videos/{vid}.json", {"youtube_id": vid, "slug": slug, "status": status})
        found = lambda *ids: {"lessons": [{"youtube_id": i, "lesson_status": "candidate"} for i in ids], "status": "in_review"}
        cache = {s: {"n": 2, "at": today, "v": crawler.TUT_RULE} for s in ("all-rejected", "one-left", "unstudied")}
        results = {"all-rejected": found("bad1", "bad2"), "one-left": found("bad3", "good"), "unstudied": found("u1", "u2")}
        tried, cache, results = self.crawl(["all-rejected", "one-left", "unstudied"], cache, results, found={"all-rejected": [{"youtube_id": "new", "lesson_status": "candidate"}]})
        self.assertEqual((tried, self.skipped), (["all-rejected"], {"all-rejected": {"bad1", "bad2"}}))       # the videos already rejected are not offered again
        self.assertEqual((cache["all-rejected"], [l["youtube_id"] for l in results["all-rejected"]["lessons"]]), ({"n": 1, "at": today, "v": crawler.TUT_RULE, "na": 1, "rej": True}, ["new"]))
        tried, cache, results = self.crawl(["all-rejected", "one-left", "unstudied"], cache, results)
        self.assertEqual(tried, [])                                                                    # it has a lesson again
        # when the second look finds nothing, the dance waits the usual interval like any dance without a lesson
        stale = {"empty": {"n": 2, "at": today, "v": crawler.TUT_RULE}}
        self.save("pedagogy/videos/e1.json", {"youtube_id": "e1", "slug": "empty", "status": "not_a_lesson"})
        tried, cache, _ = self.crawl(["empty"], stale, {"empty": found("e1")})
        self.assertEqual((tried, cache["empty"]), (["empty"], {"n": 0, "at": today, "v": crawler.TUT_RULE, "na": 1, "rej": True}))
        self.assertEqual(self.crawl(["empty"], cache, {"empty": found("e1")})[0], [])

    def test_a_dance_whose_lessons_did_not_give_what_it_lacks_is_looked_for_once_more(self):
        # 30 November 2026: half of the studied lessons name no mistake; of 50 lessons asked for their steps 28 had no counting and in 10 the
        # readers differed. 53 dances had only such lessons, 19 of them one item from the starting line, and none was ever looked for again
        today = crawler.time.strftime("%Y-%m-%d")
        studied = lambda vid, slug, status="ok", steps=None: self.save(f"pedagogy/videos/{vid}.json", dict({"youtube_id": vid, "slug": slug, "status": status}, **({"steps_study": {"status": steps}} if steps else {})))
        for vid, slug, status, steps in (("a1", "stuck", "ok", "no_counts"), ("a2", "stuck", "ok", "differ"), ("p1", "not-asked-yet", "ok", None), ("w1", "second-reader-awaited", "ok", "one_reading"),
                                         ("b1", "one-unwatched", "ok", "no_counts"), ("c1", "mixed", "not_a_lesson", None), ("c2", "mixed", "ok", "no_counts"),
                                         ("d1", "has-what-a-lesson-gives", "ok", "no_counts"), ("e1", "nothing-more", "ok", "no_counts"),
                                         ("m1", "no-mistake-named", "ok", None), ("q1", "mistakes-and-steps", "ok", "one_reading"), ("r1", "mistakes-one-unwatched", "ok", None),
                                         ("s1", "at-the-line", "ok", None)) + tuple((f"f{i}", "long-list", "ok", "no_counts") for i in range(1, 5)):
            studied(vid, slug, status, steps)
        found = lambda *ids: {"lessons": [{"youtube_id": i, "lesson_status": "candidate"} for i in ids], "status": "in_review"}
        results = {"stuck": found("a1", "a2"), "not-asked-yet": found("p1"), "second-reader-awaited": found("w1"), "one-unwatched": found("b1", "b2"), "mixed": found("c1", "c2"),
                   "has-what-a-lesson-gives": found("d1"), "nothing-more": found("e1"), "long-list": found("f1", "f2", "f3", "f4", "f5"),
                   "no-mistake-named": found("m1"), "mistakes-and-steps": found("q1"), "mistakes-one-unwatched": found("r1", "r2"), "at-the-line": found("s1")}
        lacks = lambda *items: {"state": "building", "missing": list(items)}
        line = dict({s: lacks("footwork_counts") for s in results}, **{"has-what-a-lesson-gives": lacks("picture", "hero_video"), "no-mistake-named": lacks("mistakes"),
                                                                     "mistakes-and-steps": lacks("footwork_counts", "mistakes"), "mistakes-one-unwatched": lacks("lesson_plan"),
                                                                     "at-the-line": {"state": "active_ready", "missing": []}})
        cache = {s: {"n": len(v["lessons"]), "at": today, "v": crawler.TUT_RULE} for s, v in results.items()}
        new = lambda *ids: [{"youtube_id": i, "lesson_status": "candidate"} for i in ids]
        tried, cache, results = self.crawl(list(results), cache, results, line=line, found={"stuck": new("n1", "a2"), "mixed": new("n2"), "long-list": new("f5"), "no-mistake-named": new("n3")})
        # counted steps alone: only when the steps question has answered for every lesson. A mistake or a lesson plan: as soon as every lesson was watched.
        self.assertEqual(sorted(tried), ["long-list", "mistakes-and-steps", "mixed", "no-mistake-named", "nothing-more", "stuck"])
        self.assertEqual((self.skipped["stuck"], self.skipped["mixed"], self.skipped["long-list"], self.skipped["no-mistake-named"]),
                         ({"a1", "a2"}, {"c1", "c2"}, {"f1", "f2", "f3", "f4"}, {"m1"}))                              # what was watched is not offered again
        self.assertEqual([[l["youtube_id"] for l in results[s]["lessons"]] for s in ("stuck", "mixed", "long-list", "nothing-more", "no-mistake-named")],
                         [["n1", "a2", "a1"], ["n2", "c2"], ["f5", "f1", "f2", "f3", "f4"], ["e1"], ["n3", "m1"]])      # the new ones in front; a rejected one is not kept; nothing found, nothing lost
        self.assertEqual((cache["stuck"], cache["nothing-more"], cache["mixed"]), ({"n": 3, "at": today, "v": crawler.TUT_RULE, "na": 1, "more": True}, {"n": 0, "at": today, "v": crawler.TUT_RULE, "na": 1, "more": True},
                                                                                  {"n": 2, "at": today, "v": crawler.TUT_RULE, "na": 1, "rej": True, "more": True}))
        self.assertEqual(jload("pipeline_state/crawl_report.json")["lessons"]["one_more_lesson"], 6)
        # once: the new lesson is watched first; if it does not give it either, the dance waits the usual interval
        self.assertEqual(self.crawl(list(results), cache, results, line=line)[0], [])
        studied("n1", "stuck", steps="no_counts"); studied("n2", "mixed", steps="differ"); studied("f5", "long-list", steps="no_counts"); studied("n3", "no-mistake-named")
        self.assertEqual(self.crawl(list(results), cache, results, line=line)[0], [])
        long_ago = dict(cache, stuck=dict(cache["stuck"], at="2026-01-01"))
        self.assertEqual(self.crawl(list(results), long_ago, results, line=line)[0], ["stuck"])

    def test_videos_the_study_rejected_are_left_out_of_a_new_search(self):
        items = [video("old", "Odzemek dance tutorial for beginners"), video("new", "Learn Odzemek - lesson 1")]
        with patch.object(crawler, "search_ids", return_value=["old", "new"]), patch.object(crawler, "search_own", return_value=[]), \
                patch.object(crawler, "videos", side_effect=lambda ids, keys: [i for i in items if i["id"] in ids]), patch.object(crawler, "comments", return_value=[]):
            self.assertEqual([l["youtube_id"] for l in crawler.lesson_eval(LessonRuleTests.DANCE, None, skip={"old"})], ["new"])
            self.assertEqual(crawler.lesson_eval(LessonRuleTests.DANCE, None, skip={"old", "new"}), [])      # the search answered; everything it gave was already rejected

    def test_after_a_namesake_the_hero_search_names_the_country_first(self):
        asked = []
        def search_own(q, keys, n=20):                                         # 1 January 2027: every search for a film is asked through the service's own interface and counted
            asked.append(q); return ["x"]
        dance = {"slug": "waka-waka", "name": "Waka Waka", "country": "Bolivia"}
        with patch.object(crawler, "search_own", side_effect=search_own), patch.object(crawler, "evaluate", return_value=[]):
            with patch.object(crawler, "HERO_BLOCKLIST", {"waka-waka": {"P1": {"reason": "another_dance: a flash mob to a pop song"}}}):
                crawler.pick_hero(dance, None)
            with patch.object(crawler, "HERO_BLOCKLIST", {"waka-waka": {"P1": {"reason": "not_poster"}}}):
                crawler.pick_hero(dance, None)
        self.assertEqual(asked, ["Waka Waka Bolivia dance", "Waka Waka dance performance", "Waka Waka dance performance", "Waka Waka Bolivia dance"])

    def test_a_dances_other_names_are_asked_of_wikipedia_once_and_no_answer_is_not_no_lesson(self):
        today = crawler.time.strftime("%Y-%m-%d")
        tried, cache, _ = self.crawl(["a", "b"], {}, {}, names={"el": "Αλφα"})
        self.assertEqual((tried, self.named, self.wikipedia, jload("native_names.json")), (["a", "b"], {"a": {"el": "Αλφα"}, "b": {"el": "Αλφα"}}, ["https://en.wikipedia.org/wiki/a", "https://en.wikipedia.org/wiki/b"],
                                                                                         {s: {"at": today, "names": {"el": "Αλφα"}} for s in ("a", "b")}))
        tried, cache, _ = self.crawl(["a", "c"], {}, {}, names={"el": "Γάμμα"})
        self.assertEqual((self.named["a"], len(self.wikipedia)), ({"el": "Αλφα"}, 1))                 # "a" was asked before: its names are kept
        self.save("native_names.json", {"old": {"at": "2026-01-01", "names": {"el": "Παλιό"}}})
        self.crawl(["old"], {}, {}, names={"el": "Νέο"})
        self.assertEqual(self.named["old"], {"el": "Νέο"})                                           # after half a year the names are asked for again
        names = ["d%d" % i for i in range(8)]
        tried, cache, _ = self.crawl(names, {}, {}, names=urllib.error.URLError("Wikipedia did not answer"))
        self.assertEqual((tried, cache, len(self.wikipedia)), ([], {}, 5))                           # nobody was looked for; nothing is written down; the day stops after five

    def test_the_names_of_a_wider_article_are_not_the_dances_names(self):
        # 30 November 2026, the first crawl under rule 3: 22 of the 150 dances asked had an address that leads to a wider article
        own = lambda name, article, names=None, aliases=(): crawler.own_article({"name": name, "aliases": list(aliases), "wikipedia": "https://en.wikipedia.org/wiki/" + article}, names or {})
        self.assertEqual([own("Khevsuruli", "Georgian_dance", {"fr": "Danse traditionnelle géorgienne"}), own("Cacak", "Serbian_dances", {"sr": "Српска народна кола"}),
                          own("Akdağmadeni halay", "Halay", {"tr": "Halay", "el": "Χαλάι"}, aliases=["Khalái", "Χαλάι"]),     # an other name that itself came from the wider article
                          own("Samba de Gafieira", "Samba"), own("Sneak-Up Dance", "Homework_(Remixes)"), own("No address", "")],
                         [False, False, False, False, False, False])
        self.assertEqual([own("Čačak", "Cacak_(dance)"), own("Paso Doble", "Pasodoble"), own("The Frug", "Frug_(dance)"), own("Javanese dance", "Javanese_dances"),
                          own("Danza de la Botella", "Paraguayan_bottle_dance", {"es": "Danza de la botella"}), own("Verbunk", "Verbunkos", aliases=["Verbunkos"]),
                          own("Geommu", "%EA%B2%80%EB%AC%B4", aliases=["검무"])], [True] * 7)             # an address in the dance's own language: its title is one of the dance's other names
        self.assertFalse(crawler.own_article({"name": "X"}, {"fr": "X"}))                                     # no address at all
        # the wider article's names are not handed to the search; the dance's own are
        today = crawler.time.strftime("%Y-%m-%d")
        tried, cache, _ = self.crawl(["khevsuruli", "a"], {}, {}, names={"fr": "Danse traditionnelle géorgienne"}, articles={"khevsuruli": "Georgian_dance"})
        self.assertEqual((self.named, cache["khevsuruli"]), ({"khevsuruli": {}, "a": {"fr": "Danse traditionnelle géorgienne"}}, {"n": 0, "at": today, "v": crawler.TUT_RULE, "na": 1}))
        # a dance looked for before the correction with a wider article's names is looked for once more without them: what
        # those names brought leaves, a lesson the study watched and accepted stays, and nobody is looked for a third time
        self.save("native_names.json", {"town-halay": {"at": today, "names": {"tr": "Halay"}}, "kolo": {"at": today, "names": {"sr": "Српска народна кола"}},
                                        "own": {"at": today, "names": {"tr": "own"}}, "none": {"at": today, "names": {}}})
        self.save("pedagogy/videos/kolo-good.json", {"slug": "kolo", "youtube_id": "good", "status": "ok"})
        self.save("native_names.json", dict(jload("native_names.json"), **{"earlier": {"at": today, "names": {"fr": "Bal folk"}}}))
        before = {"town-halay": {"n": 2, "at": today, "v": 3}, "kolo": {"n": 3, "at": today, "v": 3}, "own": {"n": 1, "at": today, "v": 3}, "none": {"n": 1, "at": today, "v": 3},
                  "earlier": {"n": 0, "at": today, "v": 3}}
        results = {"town-halay": {"lessons": [{"youtube_id": "other-halay", "title": "Cida halayi nasil oynanir"}, {"youtube_id": "another", "title": "Agir halay egitim"}]},
                   "kolo": {"lessons": [{"youtube_id": "family", "title": "Srpska narodna kola - Moravac"}, {"youtube_id": "good", "title": "Moravac"}, {"youtube_id": "named", "title": "Kolo koraci za pocetnike"}]},
                   "own": {"lessons": [{"youtube_id": "o"}]}, "none": {"lessons": [{"youtube_id": "n"}]},
                   "earlier": {"lessons": [{"youtube_id": "from-an-earlier-look", "title": "A lesson"}]}}
        wide = {"town-halay": "Halay", "kolo": "Serbian_dances", "none": "Something_else", "earlier": "Balfolk"}
        tried, cache, out = self.crawl(["town-halay", "kolo", "own", "none", "earlier"], before, results, articles=wide, found={"kolo": [{"youtube_id": "new"}]})
        # "good" was watched and accepted by the study; "named" names the dance in its own title; "family" came through the wider name only.
        # The look that kept nothing brought nothing: what an earlier look had found for that dance stays.
        self.assertEqual((sorted(tried), "town-halay" in out, [l["youtube_id"] for l in out["kolo"]["lessons"]], out["own"], out["none"], out["earlier"]),
                         (["earlier", "kolo", "town-halay"], False, ["new", "good", "named"], results["own"], results["none"], results["earlier"]))
        self.assertEqual((cache["town-halay"], cache["kolo"], cache["own"], jload("pipeline_state/crawl_report.json")["lessons"]["without_a_wider_articles_names"]),
                         ({"n": 0, "at": today, "v": crawler.TUT_RULE, "na": 1}, {"n": 3, "at": today, "v": crawler.TUT_RULE, "na": 1}, before["own"], 3))
        self.assertEqual((crawler.WIDER_RULE, self.plain), (3, {"town-halay": True, "kolo": True, "earlier": True}))     # a look without the wider names asks every search, the English words too
        again, _, _ = self.crawl(["town-halay", "kolo", "own", "none", "earlier"], cache, out, articles=wide)
        self.assertEqual(again, [])

    def test_the_dances_that_found_nothing_under_an_older_rule_are_looked_for_again_under_the_newest(self):
        tried, cache, _ = self.crawl(["was-empty", "has"], {"was-empty": {"n": 0, "at": crawler.time.strftime("%Y-%m-%d"), "v": 2}, "has": {"n": 1, "v": 2}}, {"has": {"lessons": [{"youtube_id": "v"}]}})
        self.assertEqual((crawler.TUT_RULE, tried, cache["was-empty"]["v"]), (4, ["was-empty"], 4))

    def test_a_dance_asked_the_english_words_lately_is_asked_in_its_own_language_only_and_the_days_searches_end_the_part(self):
        # Rule 4, 31 December 2026. The searches in a dance's own language were asked by an outside downloader until 21 December and by nothing since;
        # the owner had called lessons in every language critical. Read that day: the crawl asked 3 of the 80 searches it may ask of the video service.
        today = crawler.time.strftime("%Y-%m-%d")
        long_ago = crawler.time.strftime("%Y-%m-%d", crawler.time.gmtime(crawler.time.time() - 90 * 86400))
        before = {"lately": {"n": 0, "at": today, "v": 3, "na": 1}, "long-ago": {"n": 0, "at": long_ago, "v": 3, "na": 1}, "has": {"n": 2, "at": today, "v": 3, "na": 1}}
        tried, cache, _ = self.crawl(["never", "lately", "long-ago", "has"], before, {"has": {"lessons": [{"youtube_id": "v"}]}})
        self.assertEqual((sorted(tried), self.plain), (["lately", "long-ago", "never"], {"never": True, "lately": False, "long-ago": True}))
        self.assertEqual((cache["lately"], jload("pipeline_state/crawl_report.json")["lessons"]["asked_in_their_own_language_only"]), ({"n": 0, "at": today, "v": 4, "na": 1}, 1))
        again, _, _ = self.crawl(["never", "lately", "long-ago", "has"], cache, {"has": {"lessons": [{"youtube_id": "v"}]}})
        self.assertEqual(again, [])                                                        # asked under the newest rule: not again before its forty-five days
        # the day's searches are used: the part ends with its own words, and the dance that was not asked is kept as due, not as 'nothing found'
        tried, cache, _ = self.crawl(["a", "b", "c"], {"a": {"n": 0, "at": today, "v": 3, "na": 1}, "b": {"n": 0, "at": today, "v": 3, "na": 1}}, {},
                                     found={"b": crawler.SearchesUsed("the day's searches of the video service are used")})
        report = jload("pipeline_state/crawl_report.json")
        self.assertEqual((tried, cache["a"]["v"], cache["b"]["v"], report["stops"]), (["c", "a", "b"], 4, 3, ["tut stop: the day's searches of the video service are used; the rest wait for tomorrow"]))

    def test_the_crawl_writes_down_what_it_did_and_every_part_that_ended_early(self):
        lesson = [{"youtube_id": "v", "lesson_status": "candidate"}]
        self.crawl(["a", "b", "c"], {"c": {"n": 0, "at": "2026-01-01"}}, {}, found={"a": lesson})
        report = jload("pipeline_state/crawl_report.json")
        self.assertEqual((report["lessons"], report["stops"], report["mode"]), ({"due": 3, "looked_at": 3, "found": 1, "second_looks": 1, "one_more_lesson": 0, "without_a_wider_articles_names": 0, "asked_in_their_own_language_only": 0}, [], "tutorial"))
        self.assertRegex(report["at"], r"^20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(report["searches"], {"asked": crawler.API_SEARCHES[0], "it_may_ask": crawler.API_SEARCH_MAX})   # 31 December 2026: counted against what the crawl may ask
        self.crawl(["a", "b", "c"], {}, {}, found={"b": RuntimeError("all keys exhausted (quota)")})
        report = jload("pipeline_state/crawl_report.json")                                 # the crawl of 24 November 2026, as it would have been written
        self.assertEqual((report["lessons"]["looked_at"], report["stops"]), (1, ["tut stop: all keys exhausted (quota)"]))


class HeroRuleTests(TemporaryProject):
    """The search for a dance's own film (crawler.py, HERO_RULE). 14 December 2026, rule 2: 410 dances stood at "all filtered", the same English
    words every three weeks, the reason written nowhere, and the name in a language of the dance's country on file and unused.
    1 January 2027, rule 3: no figure of likes, views or comments is read (the owner's rule of 22 December; kept for lessons from 31 December and
    not here). A film is a candidate by what it says of itself, and it is held until the check that looks at it has passed it."""
    DANCE = {"slug": "geommu", "name": "Geommu", "country": "South Korea", "aliases": [], "wikipedia": "https://en.wikipedia.org/wiki/Geommu"}

    def test_a_film_is_a_candidate_by_its_own_title_and_kind_and_every_other_is_counted_by_its_reason(self):
        items = [video("small", "Geommu - sword dance at the village feast", likes=2), video("plain", "Geommu, filmed by a visitor", likes=0),
                 video("other", "A feast in Jinju", likes=900, comments=40), video("song", "Geommu (official music video)", likes=900, comments=40, category="10"),
                 video("shut", "Geommu on stage", likes=900, comments=40, embeddable=False), video("long", "Geommu, the whole festival", seconds=2400, likes=900, comments=40),
                 video("told", "A sword dance of Korea", likes=900, comments=40, description="This is geommu, as danced in Jinju.")]
        left = {}
        with patch.object(crawler, "videos", return_value=items):
            out = crawler.evaluate([i["id"] for i in items], ["geommu"], None, left)
        self.assertEqual([c["id"] for c in out], ["small", "plain"])                       # a title that also speaks of dancing first; then the search's own order
        self.assertEqual(left, {"its title and description do not name the dance": 1, "a music video, a song or a film": 1, "may not be shown inside a page": 1, "too short or too long": 1,
                                "its description names the dance and its title does not": 1})
        self.assertTrue(all(set(c) == {"id", "title", "channel", "own", "hd", "speaks_of_dancing", "place"} for c in out))     # no score and no figure is kept beside a candidate

    def test_no_figure_of_likes_views_or_comments_changes_what_is_chosen_and_none_is_asked_for(self):
        def pick(**figures):
            items = [video("first", "Geommu at the village feast", **figures.get("first", {})), video("second", "Geommu in the evening", **figures.get("second", {}))]
            with patch.object(crawler, "HERO_BLOCKLIST", {}), patch.object(crawler, "search_own", return_value=["first", "second"]), patch.object(crawler, "videos", return_value=items):
                return crawler.pick_hero(self.DANCE, None)
        quiet, loud = pick(), pick(second={"likes": 90000, "comments": 4000, "views": 5000000}, first={"likes": 0, "comments": 0, "views": 3})
        self.assertEqual((quiet["hero_video_youtube_id"], loud["hero_video_youtube_id"], quiet["status"], quiet["challengers"]), ("first", "first", "named_in_its_title", ["second"]))
        self.assertNotIn("crowd_score", quiet)
        asked = []
        with patch.object(crawler, "api", side_effect=lambda path, params, keys: asked.append((path, params["part"])) or {"items": []}):
            crawler.videos(["a"], None)
        self.assertEqual(asked, [("videos", "snippet,contentDetails,status")])            # the part that holds likes, views and the number of comments is not asked for
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("crawler.py", os.path.join("pipeline", "hero_qc.py")):
            with open(os.path.join(here, name), encoding="utf-8") as fh:
                src = fh.read()
            for word in ("likeCount", "viewCount", "commentCount", "statistics"):
                self.assertNotIn(word, src, "%s reads %s" % (name, word))

    def test_a_dance_is_looked_for_by_its_own_language_name_only_when_the_first_searches_gave_nothing_and_every_search_is_counted(self):
        korean, plain = video("k", "진주 검무 공연"), video("e", "A festival evening")
        asked = []
        def search(q, keys, n=20):
            asked.append(q); return ["k"] if q == "검무" else ["e"]
        with patch.object(crawler, "HERO_BLOCKLIST", {}), patch.object(crawler, "search_own", side_effect=search), \
                patch.object(crawler, "videos", side_effect=lambda ids, keys: [v for v in (korean, plain) if v["id"] in ids]):
            found = crawler.pick_hero(self.DANCE, None, {"ko": "검무"})
            none = crawler.pick_hero(self.DANCE, None)                           # no name in a language of its country: the atlas's names only
        self.assertEqual((found["hero_video_youtube_id"], found["status"], found["own_language_names"], asked[:3]),
                         ("k", "named_in_its_title", ["검무"], ["Geommu dance performance", "Geommu South Korea dance", "검무"]))
        self.assertEqual((none["status"], none["reason"], none["left_out"], none["asked"]),
                         ("blank", "all_filtered", {"its title and description do not name the dance": 2}, ["Geommu dance performance", "Geommu South Korea dance"]))
        # a search that was not asked is not "no film exists": it raises, and the loop writes nothing for the dance
        with patch.object(crawler, "HERO_BLOCKLIST", {}), patch.object(crawler, "API_SEARCHES", [crawler.API_SEARCH_MAX]), patch.object(crawler, "videos", return_value=[]):
            with self.assertRaises(crawler.SearchesUsed):
                crawler.pick_hero(self.DANCE, None)

    def test_the_dances_that_found_nothing_under_the_older_search_are_looked_for_once_more_nearest_the_line_first(self):
        today = crawler.time.strftime("%Y-%m-%d")
        slugs = ["far", "near", "nearest", "has", "done", "new"]
        self.save("dance_list.json", [dict(slug=s, name=s, publish=True, has_hero=(s == "has"), wikipedia="https://en.wikipedia.org/wiki/" + ("Dances_of_a_region" if s == "far" else s)) for s in slugs])
        blank = {"status": "blank", "reason": "all_filtered", "tried_at": today}
        self.save("crawler_cache.json", {"far": blank, "near": blank, "nearest": blank, "done": dict(blank, rule=crawler.HERO_RULE)})
        self.save("hero_results.json", {"has": {"hero_video_youtube_id": "old", "status": "crowd_wisdom_confident", "crowd_score": 4411}})
        self.save("native_names.json", {"near": {"at": today, "names": {"ko": "near"}}, "far": {"at": today, "names": {"ko": "a wider thing"}}})
        self.save("pipeline_state/active_ready.json", {"profiles": {"far": {"missing": ["a", "b", "c"]}, "near": {"missing": ["a", "b"]}, "nearest": {"missing": ["hero_video"]}}})
        tried = []
        def pick_hero(d, keys, native=None):
            tried.append((d["slug"], native))
            return {"status": "named_in_its_title", "hero_video_youtube_id": "v-" + d["slug"]} if d["slug"] == "nearest" else {"status": "blank", "reason": "all_filtered", "left_out": {"too short or too long": 2}}
        with patch.object(crawler, "YT_KEYS", ["k"]), patch.object(crawler, "MODE", "hero"), patch.object(crawler, "pick_hero", side_effect=pick_hero), patch.object(crawler, "API_SEARCHES", [0]), \
                patch.dict("os.environ", {"HERO_WAVE": "2"}), patch("builtins.print"):
            crawler.main()
        self.assertEqual(tried, [("new", {}), ("nearest", {}), ("near", {"ko": "near"})])       # the dance never tried, then two of the wave, one item from the line first; "done" was looked for under this rule already
        cache, report = jload("crawler_cache.json"), jload("pipeline_state/crawl_report.json")["hero"]
        self.assertEqual((cache["near"]["rule"], cache["near"]["tried_at"], cache["far"].get("rule"), cache["nearest"]["hero_video_youtube_id"], cache["nearest"]["rule"]), (crawler.HERO_RULE, today, None, "v-nearest", crawler.HERO_RULE))
        self.assertEqual((report["tried"], report["found"], report["once_more_under_the_new_search"], report["still_waiting_for_it"], report["looked_for_with_a_name_in_its_own_language"],
                          report["searches_it_may_ask"], report["videos_left_out_by_reason"]), (3, 1, 2, 1, 1, crawler.HERO_SEARCHES, {"too short or too long": 4}))
        self.assertNotIn("crowd_score", jload("hero_results.json")["has"])                   # the score kept beside a film chosen under the older rules leaves the stored file
        with patch.object(crawler, "YT_KEYS", ["k"]), patch.object(crawler, "MODE", "hero"), patch.object(crawler, "pick_hero", side_effect=pick_hero), patch.object(crawler, "API_SEARCHES", [0]), patch("builtins.print"):
            crawler.main()
        self.assertEqual(tried[3:], [("far", {})])                # the one left of the wave; its address is a wider article, whose names are not the dance's; nobody is asked twice under one rule

    def test_what_the_first_crawl_under_the_rule_showed_by_name(self):
        # 1 January 2027, the first crawl under rule 3 (twelve dances, five films), read by name; rule 4 the same day.
        dance = {"slug": "kumha-pyakhan-dance", "name": "Kumha Pyakhan dance", "country": "Nepal, India", "aliases": []}
        asked = []
        def search(q, keys, n=20):
            asked.append(q); return ["plain", "named", "said"]
        items = [video("plain", "Kumha Pyakhan at the palace square"), video("named", "Kumha Pyakhan: a masked dance of the valley"), video("said", "The Kumha Pyakhan dance, filmed whole")]
        with patch.object(crawler, "HERO_BLOCKLIST", {}), patch.object(crawler, "search_own", side_effect=search), patch.object(crawler, "videos", return_value=items):
            got = crawler.pick_hero(dance, None)
        self.assertEqual(asked, ["Kumha Pyakhan dance performance"])                       # the word dance once, and the first of its countries would come next
        self.assertEqual([v["youtube_id"] for v in got["video_stack"]], ["named", "said"])  # the name without the word counts only in a title that speaks of dancing
        self.assertEqual((crawler.without_the_word_dance("Kumha Pyakhan dance"), crawler.without_the_word_dance("Eisa"), crawler.without_the_word_dance("Hat dance")), ("kumha pyakhan", None, None))
        with patch.object(crawler, "HERO_BLOCKLIST", {}), patch.object(crawler, "search_own", return_value=[]), patch.object(crawler, "videos", return_value=[]):
            asked.clear()
            with patch.object(crawler, "search_own", side_effect=lambda q, keys, n=20: asked.append(q) or []):
                crawler.pick_hero({"slug": "maya-dance", "name": "Maya dance", "country": "Guatemala, Mexico, Belize, Honduras"}, None)
        self.assertEqual(asked, ["Maya dance performance", "Maya Guatemala dance"])
        # the film the rule gave the Hungarian dance: a man reacting to a piece by Brahms. A reaction, and a work of music named by its number or its key, is no film of a dance
        left = {}
        music = [video("react", "Hip-Hop Fan Reacts to Johannes Brahms -- Hungarian Dance No.5"), video("piece", "Hungarian Dance No 5 in G Minor"), video("dance", "Hungarian dance: the csardas of a village ensemble")]
        with patch.object(crawler, "videos", return_value=music):
            out = crawler.evaluate(["react", "piece", "dance"], ["hungarian dance"], None, left)
        self.assertEqual(([c["id"] for c in out], left), (["dance"], {"a music video, a song or a film": 2}))

    def test_the_films_have_a_share_of_the_days_searches_and_a_search_that_broke_writes_nothing(self):
        self.assertEqual((crawler.HERO_RULE, crawler.HERO_SEARCHES, crawler.API_SEARCH_MAX), (4, 20, 80))       # the lessons keep sixty of the day's eighty
        self.save("dance_list.json", [dict(slug=s, name=s, publish=True, has_hero=False, wikipedia="https://en.wikipedia.org/wiki/" + s) for s in ("a", "b", "c", "d")])
        self.save("crawler_cache.json", {}); self.save("hero_results.json", {})
        counter = [0]
        def pick_hero(d, keys, native=None):
            if d["slug"] == "a":
                raise OSError("the service did not answer")
            counter[0] += 12
            return {"status": "blank", "reason": "all_filtered", "left_out": {}}
        with patch.object(crawler, "YT_KEYS", ["k"]), patch.object(crawler, "MODE", "hero"), patch.object(crawler, "pick_hero", side_effect=pick_hero), patch.object(crawler, "API_SEARCHES", counter), patch("builtins.print"):
            crawler.main()
        cache, report = jload("crawler_cache.json"), jload("pipeline_state/crawl_report.json")
        self.assertEqual(sorted(cache), ["b", "c"])                                          # "a" broke: nothing is written, it is looked for tomorrow; "d" was not asked: the share was used
        self.assertEqual(report["stops"], ["hero stop: its share of the day's searches is used (20 of 80); the rest wait for tomorrow"])
        self.assertEqual((report["hero"]["tried"], report["hero"]["searches_it_asked"]), (2, 24))

    def test_a_short_film_is_chosen_by_what_it_says_of_itself_in_the_searchs_own_order(self):
        items = [video("loud", "Everyone is dancing", views=90000000, likes=4000000, comments=90000), video("named", "Sample Step challenge, the first one", views=12, likes=0),
                 video("lyric", "Sample Step (lyric video)", views=90000000, likes=4000000)]
        with patch.object(crawler, "search_ids", return_value=["loud", "named", "lyric"]), patch.object(crawler, "videos", return_value=items):
            got = crawler.viral_eval({"slug": "sample-step", "name": "Sample Step"}, None)
        self.assertEqual((got["hero_video_youtube_id"], [v["youtube_id"] for v in got["video_stack"]], got["status"]), ("named", ["named"], "crawled"))
        self.assertTrue("views" not in got and all("views" not in v for v in got["video_stack"]))


class AFilmChosenByItsTitleIsHeldUntilItIsLookedAt(unittest.TestCase):
    """pipeline/build_catalog.py, film_is_held (1 January 2027). A film was shown as soon as the crawl chose it and looked at afterwards; its likes
    stood for the look. With no figure read, the look comes first."""
    def test_a_film_of_the_new_rule_is_shown_only_when_the_check_passed_that_film_with_a_picture_seen(self):
        from . import build_catalog as B
        new, old = {"hero_video_youtube_id": "n", "rule": 3, "status": "named_in_its_title", "video_stack": [{"youtube_id": "n"}]}, {"hero_video_youtube_id": "o", "rule": 2, "status": "crowd_wisdom_confident"}
        seen = {"hero": "n", "verdict": "pass", "vision": {"dance_visible": True}, "checked_at": "2027-01-02"}
        self.assertEqual([B.film_is_held(new, e) for e in ({}, dict(seen, vision=None), dict(seen, verdict="weak"), dict(seen, hero="another"), seen)], [True, True, True, True, False])
        self.assertEqual([B.film_is_held(old, {}), B.film_is_held({}, {}), B.film_is_held({"hero_video_youtube_id": "x"}, {}), B.film_is_held({"hero_video_youtube_id": "x", "rule": "three"}, {})], [False, False, False, False])
        waits, shown, before = {"name": "A", "hero_video_youtube_id": "bundled"}, {"name": "A"}, {"name": "A"}
        B.attach_media("a", waits, {"a": new}, {}, {})
        B.attach_media("a", shown, {"a": new}, {"a": seen}, {})
        B.attach_media("a", before, {"a": old}, {}, {})
        self.assertEqual((waits.get("hero_video_youtube_id"), waits.get("hero_source"), "hero_qc" in waits), ("bundled", None, False))       # the dance keeps what it had
        self.assertEqual((shown["hero_video_youtube_id"], shown["hero_source"], shown["hero_qc"]["verdict"]), ("n", "crawler:named_in_its_title", "pass"))
        self.assertEqual(before["hero_video_youtube_id"], "o")                                   # a film chosen under the older rules was on the page already


class OneRulingForTheCrawl(unittest.TestCase):
    def test_a_held_dance_is_not_looked_for_and_a_dance_read_as_open_is(self):
        look = crawler.lessons_looked_for
        self.assertIn("capoeira", crawler.SACRED)
        self.assertFalse(look({"slug": "capoeira"}))                                   # on the typed list and nobody has read it
        self.assertTrue(look({"slug": "capoeira", "ruled": "open"}))                   # two readers read it as open: the catalogue teaches it
        self.assertFalse(look({"slug": "capoeira", "ruled": "held"}))
        self.assertFalse(look({"slug": "salsa", "ruled": "held"}))                     # held for its family, its twin or unread: not on the typed list, not looked for
        self.assertFalse(look({"slug": "salsa", "is_sacred": True, "ruled": "open"}))
        self.assertTrue(look({"slug": "salsa"}))


if __name__ == "__main__":
    unittest.main()
