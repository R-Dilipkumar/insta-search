import datetime
import json
import urllib.parse
from pathlib import Path

from test_finder import LibraryTestCase, TODAY, sample

from insta_search import finder, graph_source, sources
from insta_search.graph_source import GraphCreatorsSource, GraphHashtagSource

NOW = datetime.datetime(2026, 12, 14, 12, 0, tzinfo=datetime.timezone.utc)


class FakeGraph:
    def __init__(self, responses):
        self.responses = list(responses)
        self.urls = []

    def __call__(self, method, url):
        self.urls.append(url)
        return self.responses.pop(0)


def query_of(url):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))


class GraphTests(LibraryTestCase):
    def hashtag_source(self, responses, hashtags=("cssanimation",)):
        fake = FakeGraph(responses)
        return GraphHashtagSource(hashtags, token="test-token", user_id="1784", version="v27.0", request=fake, now=NOW), fake

    def test_off_unless_token_and_user_are_set(self):
        source = GraphHashtagSource(["css"], token="", user_id="", request=FakeGraph([]))
        self.assertIn("IG_GRAPH_TOKEN", source.setup_problem())
        self.assertEqual([type(source).__name__ for source in sources.finder_sources()], ["SerperSource"])

    def test_hashtag_search_keeps_videos_only(self):
        source, fake = self.hashtag_source([
            (200, sample("graph_hashtag_search.json")),
            (200, sample("graph_top_media.json")),
            (200, sample("graph_recent_media.json")),
        ])
        finds = finder.find_reels("css scroll animation", [source], today=TODAY)
        self.assertEqual(sorted(reel["code"] for reel in finds["reels"]), ["GGGGG77777", "JJJJJ00000"])
        top = next(reel for reel in finds["reels"] if reel["code"] == "GGGGG77777")
        self.assertEqual((top["likes"], top["comments"], top["date"], top["creator"]), (4200, 88, "2026-12-01", None))
        self.assertEqual(urllib.parse.urlsplit(fake.urls[0]).path, "/v27.0/ig_hashtag_search")
        self.assertEqual(query_of(fake.urls[0])["q"], "cssanimation")
        self.assertEqual(query_of(fake.urls[1])["fields"], "caption,permalink,like_count,comments_count,media_type,timestamp")
        self.assertTrue(fake.urls[2].split("?")[0].endswith("/17843857450040591/recent_media"))
        self.assertIn("1 of 30 hashtags used", finds["notes"][0])

    def test_ledger_refuses_hashtag_31_and_says_when_one_frees_up(self):
        ledger = {f"tag{index}": (NOW - datetime.timedelta(days=6, minutes=index)).isoformat() for index in range(30)}
        ledger["expired"] = (NOW - datetime.timedelta(days=8)).isoformat()
        graph_source.ledger_path().write_text(json.dumps(ledger), encoding="utf-8")
        source, fake = self.hashtag_source([])
        finds = finder.find_reels("css", [source], today=TODAY)
        self.assertEqual(fake.urls, [])
        self.assertIn("would be hashtag 31", finds["notes"][0])
        self.assertIn("the oldest frees up at", finds["notes"][0])

    def test_reused_hashtag_does_not_need_a_new_slot(self):
        ledger = {f"tag{index}": NOW.isoformat() for index in range(29)}
        ledger["cssanimation"] = NOW.isoformat()
        graph_source.ledger_path().write_text(json.dumps(ledger), encoding="utf-8")
        source, fake = self.hashtag_source([(200, {"data": []})])
        finder.find_reels("css", [source], today=TODAY)
        self.assertEqual(len(fake.urls), 1)

    def test_rate_limit_stops_the_source(self):
        source, _ = self.hashtag_source([(400, sample("graph_error_rate_limit.json"))])
        finds = finder.find_reels("css", [source], today=TODAY)
        self.assertIn("instagram-hashtags stopped: rate limited by Meta (code 4)", finds["notes"][0])

    def test_token_is_never_in_the_notes(self):
        source, _ = self.hashtag_source([(400, sample("graph_error_token.json"))])
        finds = finder.find_reels("css", [source], today=TODAY)
        self.assertIn("token refused (code 190)", finds["notes"][0])
        self.assertNotIn("test-token", json.dumps(finds))

    def test_too_many_hashtags_in_one_find(self):
        source, fake = self.hashtag_source([], hashtags=["a", "b", "c", "d"])
        finds = finder.find_reels("css", [source], today=TODAY)
        self.assertIn("at most 3 hashtags", finds["notes"][0])
        self.assertEqual(fake.urls, [])

    def test_creators_watch_list(self):
        graph_source.creators_path().write_text("@pixel.lab\n\n# a comment\n", encoding="utf-8")
        fake = FakeGraph([(200, sample("graph_business_discovery.json"))])
        source = GraphCreatorsSource(token="test-token", user_id="1784", version="v27.0", request=fake, now=NOW)
        finds = finder.find_reels("css scroll animation", [source], today=TODAY)
        self.assertEqual([reel["code"] for reel in finds["reels"]], ["AAAAA11111"])
        self.assertEqual((finds["reels"][0]["views"], finds["reels"][0]["creator"]), (250000, "pixel.lab"))
        self.assertIn("business_discovery.username(pixel.lab){username,media.limit(25){", query_of(fake.urls[0])["fields"])
        self.assertIn("1 watch-list reels left out", finds["notes"][0])
        log = graph_source.fields_log_path().read_text(encoding="utf-8")
        self.assertIn("@pixel.lab: 3 media; fields back:", log)
        self.assertIn("view_count", log)

    def test_creators_needs_a_watch_list(self):
        source = GraphCreatorsSource(token="test-token", user_id="1784", request=FakeGraph([]))
        self.assertIn("creators.txt", source.setup_problem())
