import datetime
import os
import urllib.error
import urllib.parse

from insta_search import library
from insta_search.finder import Source, SourceStopped, candidate, iso_date
from insta_search.http_json import request_json
from insta_search.ranker import topic_match, words_in

GRAPH_URL = "https://graph.facebook.com"
TOKEN_VARIABLE = "IG_GRAPH_TOKEN"
USER_VARIABLE = "IG_USER_ID"
VERSION_VARIABLE = "IG_GRAPH_VERSION"
DEFAULT_VERSION = "v27.0"
SETUP_HINT = f"not set up: set {TOKEN_VARIABLE} and {USER_VARIABLE} (see docs/graph-api-setup.md)"
HASHTAG_LIMIT = 30
HASHTAG_WINDOW = datetime.timedelta(days=7)
MAX_HASHTAGS_PER_FIND = 3
MEDIA_PER_PAGE = 50
MEDIA_PER_CREATOR = 25
HASHTAG_MEDIA_FIELDS = "caption,permalink,like_count,comments_count,media_type,timestamp"
CREATOR_MEDIA_FIELDS = "caption,permalink,like_count,comments_count,view_count,media_type,media_product_type,timestamp"
RATE_LIMIT_CODES = {4, 17, 32, 613}
TOKEN_ERROR_CODE = 190


def ledger_path():
    return library_folder() / "graph-hashtags.json"


def creators_path():
    return library_folder() / "creators.txt"


def fields_log_path():
    return library_folder() / "graph-fields.log"


def library_folder():
    folder = library.library_root()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def hashtag_name(text):
    return text.strip().lstrip("#").lower()


def live_ledger(now):
    ledger = library.read_json(ledger_path()) or {}
    return {tag: first_s for tag, first_s in ledger.items() if datetime.datetime.fromisoformat(first_s) + HASHTAG_WINDOW > now}


def check_hashtag_budget(hashtag, now):
    ledger = live_ledger(now)
    if hashtag in ledger or len(ledger) < HASHTAG_LIMIT:
        return
    oldest = min(datetime.datetime.fromisoformat(first_s) for first_s in ledger.values())
    frees_at = (oldest + HASHTAG_WINDOW).astimezone().strftime("%Y-%m-%d %H:%M")
    raise SourceStopped(f"#{hashtag} would be hashtag {HASHTAG_LIMIT + 1} in 7 days (Meta allows {HASHTAG_LIMIT}); the oldest frees up at {frees_at}")


def record_hashtag(hashtag, now):
    ledger = live_ledger(now)
    ledger.setdefault(hashtag, now.isoformat())
    library.write_json(ledger_path(), ledger)


def read_creators():
    path = creators_path()
    if not path.is_file():
        return None
    names = [line.strip().lstrip("@") for line in path.read_text(encoding="utf-8").splitlines()]
    return [name for name in names if name and not name.startswith("#")]


def is_reel(media):
    if media.get("media_product_type"):
        return media["media_product_type"] == "REELS"
    return media.get("media_type") == "VIDEO"


class GraphApi:
    def __init__(self, token, user_id, version, request):
        self.token = token
        self.user_id = user_id
        self.version = version
        self.request = request

    def get(self, path, parameters):
        query = urllib.parse.urlencode({**parameters, "access_token": self.token})
        try:
            status, data = self.request("GET", f"{GRAPH_URL}/{self.version}/{path}?{query}")
        except (urllib.error.URLError, TimeoutError) as error:
            raise SourceStopped(f"network error: {getattr(error, 'reason', error)}") from None
        if status >= 400 or (isinstance(data, dict) and "error" in data):
            error = (data or {}).get("error", {}) if isinstance(data, dict) else {}
            code = error.get("code")
            message = error.get("message") or f"HTTP {status}"
            if code in RATE_LIMIT_CODES or status == 429:
                raise SourceStopped(f"rate limited by Meta (code {code}): {message}")
            if code == TOKEN_ERROR_CODE:
                raise SourceStopped(f"token refused (code 190): {message}; make a new token (docs/graph-api-setup.md)")
            raise SourceStopped(f"Meta error (HTTP {status}, code {code}): {message}")
        return data


class GraphSource(Source):
    def __init__(self, token=None, user_id=None, version=None, request=request_json, now=None):
        self.token = token if token is not None else os.environ.get(TOKEN_VARIABLE, "")
        self.user_id = user_id if user_id is not None else os.environ.get(USER_VARIABLE, "")
        self.api = GraphApi(self.token, self.user_id, version or os.environ.get(VERSION_VARIABLE) or DEFAULT_VERSION, request)
        self.now = now
        self.extra_notes = []

    def current_time(self):
        return self.now or datetime.datetime.now(datetime.timezone.utc)

    def setup_problem(self):
        return None if self.token and self.user_id else SETUP_HINT

    def summary(self, found_count):
        return "; ".join([f"{found_count} reels", *self.extra_notes])


class GraphHashtagSource(GraphSource):
    name = "instagram-hashtags"

    def __init__(self, hashtags, **options):
        super().__init__(**options)
        self.hashtags = list(dict.fromkeys(hashtag_name(tag) for tag in hashtags if hashtag_name(tag)))

    def setup_problem(self):
        if len(self.hashtags) > MAX_HASHTAGS_PER_FIND:
            return f"at most {MAX_HASHTAGS_PER_FIND} hashtags per find (each new one uses 1 of {HASHTAG_LIMIT} per 7 days); got {len(self.hashtags)}"
        return super().setup_problem()

    def find(self, topic):
        found = []
        for hashtag in self.hashtags:
            try:
                found += self.hashtag_reels(hashtag)
            except SourceStopped as stop:
                raise SourceStopped(str(stop), found) from None
        used = len(live_ledger(self.current_time()))
        self.extra_notes.append(f"{used} of {HASHTAG_LIMIT} hashtags used in the last 7 days (counted by this tool only)")
        return found

    def hashtag_reels(self, hashtag):
        now = self.current_time()
        check_hashtag_budget(hashtag, now)
        search = self.api.get("ig_hashtag_search", {"user_id": self.user_id, "q": hashtag})
        record_hashtag(hashtag, now)
        if not search.get("data"):
            self.extra_notes.append(f"#{hashtag} not found")
            return []
        hashtag_id = search["data"][0]["id"]
        found = []
        for edge in ("top_media", "recent_media"):
            page = self.api.get(f"{hashtag_id}/{edge}", {"user_id": self.user_id, "fields": HASHTAG_MEDIA_FIELDS, "limit": MEDIA_PER_PAGE})
            for media in page.get("data") or []:
                if is_reel(media) and media.get("permalink"):
                    found.append(candidate(
                        media["permalink"], media.get("caption"), self.name,
                        date=iso_date(media.get("timestamp")), likes=media.get("like_count"), comments=media.get("comments_count"),
                    ))
        return found


class GraphCreatorsSource(GraphSource):
    name = "instagram-creators"

    def setup_problem(self):
        problem = super().setup_problem()
        if problem:
            return problem
        creators = read_creators()
        if creators is None:
            return f"no watch list: make {creators_path()} with one username per line"
        if not creators:
            return f"{creators_path()} has no usernames"
        return None

    def find(self, topic):
        topic_words = list(dict.fromkeys(words_in(topic)))
        found = []
        off_topic = 0
        for username in read_creators():
            try:
                media_list = self.creator_media(username)
            except SourceStopped as stop:
                if "rate limited" in str(stop) or "token refused" in str(stop):
                    raise SourceStopped(str(stop), found) from None
                self.extra_notes.append(f"@{username} skipped: {stop}")
                continue
            for media in media_list:
                if not (is_reel(media) and media.get("permalink")):
                    continue
                reel = candidate(
                    media["permalink"], media.get("caption"), self.name, creator=username,
                    date=iso_date(media.get("timestamp")), likes=media.get("like_count"),
                    comments=media.get("comments_count"), views=media.get("view_count"),
                )
                if topic_match(topic_words, reel)[0]:
                    found.append(reel)
                else:
                    off_topic += 1
        if off_topic:
            self.extra_notes.append(f"{off_topic} watch-list reels left out for not mentioning the topic")
        return found

    def creator_media(self, username):
        fields = f"business_discovery.username({username}){{username,media.limit({MEDIA_PER_CREATOR}){{{CREATOR_MEDIA_FIELDS}}}}}"
        data = self.api.get(self.user_id, {"fields": fields})
        media_list = ((data.get("business_discovery") or {}).get("media") or {}).get("data") or []
        returned = sorted({field for media in media_list for field in media})
        missing = sorted(set(CREATOR_MEDIA_FIELDS.split(",")) - set(returned))
        line = f"{self.current_time().isoformat()} @{username}: {len(media_list)} media; fields back: {', '.join(returned) or 'none'}; never back: {', '.join(missing) or 'none'}"
        with fields_log_path().open("a", encoding="utf-8") as log:
            log.write(line + "\n")
        if missing:
            self.extra_notes.append(f"@{username}: fields not returned: {', '.join(missing)}")
        return media_list
