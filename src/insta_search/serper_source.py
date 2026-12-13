import os
import re
import urllib.error

from insta_search.finder import Source, SourceStopped, candidate, iso_date
from insta_search.http_json import request_json
from insta_search.ranker import words_in

SEARCH_URL = "https://google.serper.dev/search"
KEY_VARIABLE = "SERPER_API_KEY"
RESULTS_PER_QUERY = 10
MAX_QUERIES = 3
PATH_HANDLE_PATTERN = re.compile(r"instagram\.com/(?P<handle>[\w.]+)/(?:reel|reels|p)/")
NOT_HANDLES = {"reel", "reels", "p", "tv", "explore", "stories"}
SETUP_HINT = (
    f"not set up: set {KEY_VARIABLE} (free signup at serper.dev, no card), "
    "or use the DuckDuckGo browser route in the instagram-research skill (free, no key)"
)


def queries_for(topic):
    topic = " ".join(topic.split())
    queries = [f"site:instagram.com/reel {topic}"]
    if "tutorial" not in topic.lower():
        queries.append(f"site:instagram.com/reel {topic} tutorial")
    hashtag = "".join(words_in(topic.replace("#", " ")))
    if hashtag:
        queries.append(f"site:instagram.com/reel #{hashtag}")
    return queries[:MAX_QUERIES]


def candidate_from_result(result, today=None):
    link = result.get("link") or ""
    try:
        candidate(link, "", "serper")
    except ValueError:
        return None
    path_handle = PATH_HANDLE_PATTERN.search(link)
    handle = path_handle["handle"] if path_handle and path_handle["handle"] not in NOT_HANDLES else None
    parts = [(result.get("title") or "").strip(), (result.get("snippet") or "").strip()]
    text = " | ".join(part for part in parts if part)
    return candidate(link, text, "serper", creator=handle, date=iso_date(result.get("date"), today))


class SerperSource(Source):
    name = "serper"

    def __init__(self, api_key=None, request=request_json, today=None):
        self.api_key = api_key if api_key is not None else os.environ.get(KEY_VARIABLE, "")
        self.request = request
        self.today = today
        self.queries_used = 0

    def setup_problem(self):
        return None if self.api_key else SETUP_HINT

    def search(self, query):
        try:
            status, data = self.request("POST", SEARCH_URL, {"X-API-KEY": self.api_key}, {"q": query, "num": RESULTS_PER_QUERY})
        except (urllib.error.URLError, TimeoutError) as error:
            raise SourceStopped(f"network error: {error}") from error
        self.queries_used += 1
        message = (data or {}).get("message", "") if isinstance(data, dict) else ""
        if status in (401, 403):
            raise SourceStopped(f"key refused (HTTP {status}): {message or 'check SERPER_API_KEY'}; free searches may be used up")
        if status == 429:
            raise SourceStopped(f"rate limited or out of searches (HTTP 429): {message}")
        if status >= 400:
            raise SourceStopped(f"HTTP {status}: {message}")
        return data.get("organic") or []

    def find(self, topic):
        found = []
        for query in queries_for(topic):
            try:
                results = self.search(query)
            except SourceStopped as stop:
                raise SourceStopped(str(stop), found) from stop
            found += [reel for reel in (candidate_from_result(result, self.today) for result in results) if reel]
        return found

    def summary(self, found_count):
        return f"{found_count} reel results from {self.queries_used} searches (each uses 1 of your free searches)"
