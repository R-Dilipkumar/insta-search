import datetime
import re

from insta_search import library, ranker
from insta_search.reel_link import canonical_link, reel_code_from_link
from insta_search.reel_source import ReelUnavailable

DEFAULT_LIMIT = 15
MAX_LIMIT = 50
HASHTAG_PATTERN = re.compile(r"#(\w+)")
RELATIVE_DATE_PATTERN = re.compile(r"(\d+)\s+(minute|hour|day|week|month|year)s?\s+ago", re.IGNORECASE)
DAYS_PER_UNIT = {"minute": 0, "hour": 0, "day": 1, "week": 7, "month": 30, "year": 365}
COUNT_FIELDS = ("likes", "comments", "views")
COMMENTS_FOR_TOP = 5
COMMENTS_SHOWN = 5
COMMENT_PREVIEW_CHARS = 120
STOP_REASONS = ("rate_limited", "login_required")


class SourceStopped(Exception):
    def __init__(self, reason, found=()):
        super().__init__(reason)
        self.found = list(found)


class Source:
    name = "source"

    def setup_problem(self):
        return None

    def find(self, topic):
        raise NotImplementedError

    def summary(self, found_count):
        return f"{found_count} links"


def candidate(link, caption, found_by, creator=None, date=None, likes=None, comments=None, views=None):
    caption = (caption or "").strip()
    return {
        "code": reel_code_from_link(link),
        "link": canonical_link(link),
        "caption": caption,
        "hashtags": sorted({tag.lower() for tag in HASHTAG_PATTERN.findall(caption)}),
        "creator": creator,
        "date": date,
        "likes": likes,
        "comments": comments,
        "views": views,
        "found_by": [found_by],
    }


def iso_date(text, today=None):
    if not text:
        return None
    today = today or datetime.date.today()
    text = text.strip()
    try:
        return datetime.date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        pass
    for date_format in ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.datetime.strptime(text, date_format).date().isoformat()
        except ValueError:
            continue
    relative = RELATIVE_DATE_PATTERN.search(text)
    if relative:
        days = int(relative.group(1)) * DAYS_PER_UNIT[relative.group(2).lower()]
        return (today - datetime.timedelta(days=days)).isoformat()
    return None


def merge(candidates):
    by_code = {}
    for found in candidates:
        kept = by_code.get(found["code"])
        if kept is None:
            by_code[found["code"]] = {**found, "found_by": list(found["found_by"])}
            continue
        if len(found["caption"]) > len(kept["caption"]):
            kept["caption"] = found["caption"]
            kept["hashtags"] = found["hashtags"]
        for field in ("creator", "date", *COUNT_FIELDS):
            if kept[field] is None:
                kept[field] = found[field]
        if "/reel/" in found["link"]:
            kept["link"] = found["link"]
        kept["found_by"] += [name for name in found["found_by"] if name not in kept["found_by"]]
    return list(by_code.values())


def add_top_comments(reels, read_comments):
    notes = []
    for reel in reels[:COMMENTS_FOR_TOP]:
        try:
            comments, comment_count = read_comments(reel["code"])
        except ReelUnavailable as error:
            if any(reason in error.reason for reason in STOP_REASONS):
                notes.append(f"comments stopped at {reel['code']}: {error.reason}; Instagram is limiting logged-out requests")
                break
            notes.append(f"comments for {reel['code']}: {error.reason}")
            continue
        liked_first = sorted(comments, key=lambda comment: comment.get("like_count") or 0, reverse=True)
        reel["top_comments"] = [" ".join((comment.get("text") or "").split())[:COMMENT_PREVIEW_CHARS] for comment in liked_first[:COMMENTS_SHOWN]]
        if reel["comments"] is None:
            reel["comments"] = comment_count
    notes.append(f"comments: a logged-out preview only (Instagram shows about 12 per reel), for the top {min(COMMENTS_FOR_TOP, len(reels))}")
    return notes


def find_reels(topic, sources, limit=DEFAULT_LIMIT, include_read=False, today=None, read_comments=None):
    if not topic.strip():
        raise ValueError("topic is empty")
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit must be 1 to {MAX_LIMIT}, got {limit}")
    notes = []
    found = []
    answered = 0
    for source in sources:
        problem = source.setup_problem()
        if problem:
            notes.append(f"{source.name}: {problem}")
            continue
        try:
            source_candidates = source.find(topic)
        except SourceStopped as stop:
            kept = f" (kept {len(stop.found)} links found before it stopped)" if stop.found else ""
            notes.append(f"{source.name} stopped: {stop}{kept}")
            found += stop.found
            continue
        answered += 1
        notes.append(f"{source.name}: {source.summary(len(source_candidates))}")
        found += source_candidates
    reels = merge(found)
    unread = [reel for reel in reels if not library.was_read(reel["code"])]
    dropped_count = 0 if include_read else len(reels) - len(unread)
    if not include_read:
        reels = unread
    ranked = ranker.rank(topic, reels, today=today)[:limit]
    if read_comments and ranked:
        notes += add_top_comments(ranked, read_comments)
    return {
        "topic": topic,
        "reels": ranked,
        "total_found": len(reels),
        "already_read_dropped": dropped_count,
        "notes": notes,
        "sources_answered": answered,
    }
