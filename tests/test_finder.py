import datetime
import json
import os
import tempfile
import unittest
from pathlib import Path

from insta_search import finder, ranker, report
from insta_search.reel_link import canonical_link
from insta_search.reel_source import ReelUnavailable
from insta_search.serper_source import SerperSource, queries_for

SAMPLES = Path(__file__).parent / "samples"
TODAY = datetime.date(2026, 12, 14)


def sample(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


class FakeSerper:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        return self.responses.pop(0)


class LibraryTestCase(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.previous_home = os.environ.get("INSTA_SEARCH_HOME")
        os.environ["INSTA_SEARCH_HOME"] = self.home.name

    def tearDown(self):
        if self.previous_home is None:
            os.environ.pop("INSTA_SEARCH_HOME", None)
        else:
            os.environ["INSTA_SEARCH_HOME"] = self.previous_home
        self.home.cleanup()

    def mark_read(self, code):
        folder = Path(self.home.name) / "reels" / code
        folder.mkdir(parents=True)
        (folder / "details.json").write_text("{}", encoding="utf-8")


class LinkTests(unittest.TestCase):
    def test_canonical_links(self):
        self.assertEqual(canonical_link("https://www.instagram.com/someone/reel/AbC_d-123/?igsh=x"), "https://www.instagram.com/reel/AbC_d-123/")
        self.assertEqual(canonical_link("https://instagram.com/reels/AbC_d-123"), "https://www.instagram.com/reel/AbC_d-123/")
        self.assertEqual(canonical_link("https://www.instagram.com/tv/AbC_d-123/"), "https://www.instagram.com/p/AbC_d-123/")
        self.assertEqual(canonical_link("https://www.instagram.com/p/AbC_d-123/#x"), "https://www.instagram.com/p/AbC_d-123/")
        with self.assertRaises(ValueError):
            canonical_link("https://www.instagram.com/explore/tags/css/")

    def test_merge_dedupes_by_code_and_keeps_known_fields(self):
        first = finder.candidate("https://www.instagram.com/p/AAAAA11111/", "short", "serper")
        second = finder.candidate("https://www.instagram.com/x/reel/AAAAA11111/", "longer caption #CSS", "graph", likes=5, date="2026-01-01")
        merged = finder.merge([first, second])
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["link"], "https://www.instagram.com/reel/AAAAA11111/")
        self.assertEqual(merged[0]["caption"], "longer caption #CSS")
        self.assertEqual(merged[0]["hashtags"], ["css"])
        self.assertEqual((merged[0]["likes"], merged[0]["date"]), (5, "2026-01-01"))
        self.assertEqual(merged[0]["found_by"], ["serper", "graph"])

    def test_dates(self):
        self.assertEqual(finder.iso_date("Mar 5, 2026", TODAY), "2026-03-05")
        self.assertEqual(finder.iso_date("March 5, 2026", TODAY), "2026-03-05")
        self.assertEqual(finder.iso_date("2026-03-05T10:00:00+0000", TODAY), "2026-03-05")
        self.assertEqual(finder.iso_date("3 days ago", TODAY), "2026-12-11")
        self.assertIsNone(finder.iso_date("someday", TODAY))


class SerperTests(LibraryTestCase):
    def test_no_key_gives_setup_message_and_no_calls(self):
        fake = FakeSerper([])
        finds = finder.find_reels("css scroll animation", [SerperSource(api_key="", request=fake)], today=TODAY)
        self.assertEqual(finds["reels"], [])
        self.assertIn("SERPER_API_KEY", finds["notes"][0])
        self.assertIn("DuckDuckGo", finds["notes"][0])
        self.assertEqual(fake.calls, [])
        self.assertEqual(finds["sources_answered"], 0)

    def test_queries_stay_within_three(self):
        self.assertEqual(queries_for("css scroll animation"), [
            "site:instagram.com/reel css scroll animation",
            "site:instagram.com/reel css scroll animation tutorial",
            "site:instagram.com/reel #cssscrollanimation",
        ])
        self.assertEqual(len(queries_for("gsap tutorial")), 2)

    def find(self, responses, **options):
        fake = FakeSerper(responses)
        source = SerperSource(api_key="test-key", request=fake, today=TODAY)
        return finder.find_reels("css scroll animation", [source], today=TODAY, **options), fake

    def test_find_on_a_real_response_dedupes_and_ranks(self):
        finds, fake = self.find([
            (200, sample("serper_real_css_scroll_animation.json")),
            (200, sample("serper_scroll_animation_tutorial.json")),
            (200, {"organic": []}),
        ])
        self.assertEqual(len(fake.calls), 3)
        method, url, headers, body = fake.calls[0]
        self.assertEqual((method, url, headers["X-API-KEY"], body["num"]), ("POST", "https://google.serper.dev/search", "test-key", 10))
        codes = [reel["code"] for reel in finds["reels"]]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(codes), 9)
        merged = next(reel for reel in finds["reels"] if reel["code"] == "DfDwafPh6XP")
        self.assertEqual(merged["link"], "https://www.instagram.com/reel/DfDwafPh6XP/")
        self.assertIn("Smooth animated letters", merged["caption"])
        no_snippet = next(reel for reel in finds["reels"] if reel["code"] == "DbV49H8Mc3D")
        self.assertFalse(no_snippet["caption"].endswith("|"))
        self.assertEqual((no_snippet["creator"], no_snippet["date"], no_snippet["likes"]), (None, None, None))
        bait = next(reel for reel in finds["reels"] if reel["code"] == "AAAAA11111")
        self.assertEqual((bait["creator"], bait["date"]), ("someone.codes", "2022-06-01"))
        self.assertIn("comment bait", bait["why"])
        self.assertIn("matches css, scroll, animation", finds["reels"][0]["why"])
        self.assertIn("10 reel results from 3 searches", finds["notes"][0])
        text = report.finds_text(finds)
        self.assertIn("https://www.instagram.com/reel/Dgj7OBbBdCI/", text)
        self.assertIn("nothing was downloaded", text)

    def test_already_read_reels_are_dropped_unless_asked(self):
        self.mark_read("AAAAA11111")
        responses = [(200, sample("serper_scroll_animation_tutorial.json")), (200, {"organic": []}), (200, {"organic": []})]
        finds, _ = self.find(list(responses))
        self.assertNotIn("AAAAA11111", [reel["code"] for reel in finds["reels"]])
        self.assertEqual(finds["already_read_dropped"], 1)
        finds, _ = self.find(list(responses), include_read=True)
        self.assertIn("AAAAA11111", [reel["code"] for reel in finds["reels"]])

    def test_429_stops_the_source_and_keeps_earlier_links(self):
        finds, fake = self.find([(200, sample("serper_real_css_scroll_animation.json")), (429, sample("serper_error_429.json"))])
        self.assertEqual(len(fake.calls), 2)
        self.assertIn("serper stopped: rate limited or out of searches (HTTP 429)", finds["notes"][0])
        self.assertIn("kept 8 links", finds["notes"][0])
        self.assertEqual(finds["total_found"], 8)

    def test_bad_key_stops(self):
        finds, _ = self.find([(403, {"message": "Unauthorized."})])
        self.assertIn("key refused (HTTP 403)", finds["notes"][0])
        self.assertEqual(finds["reels"], [])

    def test_limit_is_checked(self):
        with self.assertRaises(ValueError):
            finder.find_reels("css", [], limit=0)


class CommentsTests(LibraryTestCase):
    def reels(self):
        return [finder.candidate(f"https://www.instagram.com/reel/CODE{index}xxxx/", f"scroll animation {index}", "test") for index in range(7)]

    def fake_source(self, reels):
        source = finder.Source()
        source.find = lambda topic: reels
        return source

    def test_comments_only_for_top_five_most_liked_first(self):
        asked = []

        def read_comments(code):
            asked.append(code)
            return [{"text": "nice", "like_count": 1}, {"text": "where is   the code?", "like_count": 9}], 107

        finds = finder.find_reels("scroll animation", [self.fake_source(self.reels())], today=TODAY, read_comments=read_comments)
        self.assertEqual(len(asked), 5)
        self.assertEqual(finds["reels"][0]["top_comments"], ["where is the code?", "nice"])
        self.assertEqual(finds["reels"][0]["comments"], 107)
        self.assertNotIn("top_comments", finds["reels"][5])
        self.assertIn("top comments: where is the code? | nice", report.finds_text(finds))

    def test_rate_limit_stops_comment_reading(self):
        asked = []

        def read_comments(code):
            asked.append(code)
            raise ReelUnavailable("login_required_or_rate_limited", "429")

        finds = finder.find_reels("scroll animation", [self.fake_source(self.reels())], today=TODAY, read_comments=read_comments)
        self.assertEqual(len(asked), 1)
        self.assertTrue(any("comments stopped" in note for note in finds["notes"]))


class RankerTests(unittest.TestCase):
    def reel(self, caption, **fields):
        return {**finder.candidate("https://www.instagram.com/reel/ZZZZZ00000/", caption, "test"), **fields}

    def test_teaching_beats_bait_on_equal_match(self):
        teaching = self.reel("How to make a scroll animation, step by step #css")
        bait = self.reel("Scroll animation #css. Comment CODE for the link")
        ranked = ranker.rank("css scroll animation", [bait, teaching], today=TODAY)
        self.assertIn("How to", ranked[0]["caption"])
        self.assertIn("comment bait", ranked[1]["why"])

    def test_newer_reel_gets_small_boost(self):
        new = self.reel("scroll animation", date="2026-12-01")
        old = self.reel("scroll animation", date="2023-01-01")
        ranked = ranker.rank("scroll animation", [old, new], today=TODAY)
        self.assertEqual(ranked[0]["date"], "2026-12-01")

    def test_likes_are_compared_with_the_same_creator(self):
        strong = self.reel("scroll animation", creator="pixel.lab", likes=9000, comments=100)
        usual = [self.reel("scroll animation", creator="pixel.lab", likes=1000, comments=10) for _ in range(2)]
        ranked = ranker.rank("scroll animation", [*usual, strong], today=TODAY)
        self.assertEqual(ranked[0]["likes"], 9000)
        self.assertIn("this creator's usual", ranked[0]["why"])

    def test_hashtag_counts_as_match(self):
        ranked = ranker.rank("scroll animation", [self.reel("#scrollanimation")], today=TODAY)
        self.assertIn("matches scroll, animation", ranked[0]["why"])


if __name__ == "__main__":
    unittest.main()
