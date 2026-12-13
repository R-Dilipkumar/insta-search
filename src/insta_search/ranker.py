import datetime
import math
import re
import statistics

WORD_PATTERN = re.compile(r"[a-z0-9][a-z0-9+#]*")
STOP_WORDS = {"a", "an", "and", "the", "of", "to", "in", "on", "for", "with", "how", "is", "it", "my", "your", "this", "that", "reel", "reels", "instagram"}
TEACHING_PATTERNS = {
    "how to": re.compile(r"\bhow to\b"),
    "step": re.compile(r"\bsteps?\b|\bstep[- ]by[- ]step\b"),
    "tutorial": re.compile(r"\btutorials?\b"),
    "prompt": re.compile(r"\bprompts?\b"),
    "code": re.compile(r"\bcode\b|\bsource code\b"),
    "css": re.compile(r"\bcss\b"),
    "save this": re.compile(r"\bsave (this|it|for later)\b"),
}
COMMENT_BAIT_PATTERNS = (
    re.compile(r"\bcomment\s+[\"'“”‘’]?[\w-]+[\"'“”‘’]?\s+(for|to get|and i('|’)?ll|& i('|’)?ll|to receive)\b"),
    re.compile(r"\bdm me\b|\bi('|’)?ll (dm|send) you\b|\bsend you the link\b"),
)
TOPIC_WEIGHT = 3.0
TEACHING_BOOST_EACH = 0.4
TEACHING_BOOST_MAX = 1.2
COMMENT_BAIT_CUT = 1.0
ENGAGEMENT_BOOST_MAX = 0.6
FRESH_DAYS = 90
FRESH_BOOST = 0.3
RECENT_DAYS = 365
RECENT_BOOST = 0.15


def words_in(text):
    return [word for word in WORD_PATTERN.findall(text.lower()) if word not in STOP_WORDS]


def topic_match(topic_words, reel):
    caption_words = set(words_in(reel["caption"]))
    hashtags = reel["hashtags"]
    matched = [word for word in topic_words if word in caption_words or any(word in tag for tag in hashtags)]
    return matched, len(matched) / len(topic_words) if topic_words else 0.0


def engagement(reel):
    if reel["likes"] is None and reel["comments"] is None:
        return None
    return (reel["likes"] or 0) + (reel["comments"] or 0)


def creator_medians(reels):
    by_creator = {}
    for reel in reels:
        if reel["creator"] and engagement(reel) is not None:
            by_creator.setdefault(reel["creator"].lower(), []).append(engagement(reel))
    return {creator: statistics.median(counts) for creator, counts in by_creator.items() if len(counts) >= 2}


def age_days(reel, today):
    if not reel["date"]:
        return None
    return (today - datetime.date.fromisoformat(reel["date"])).days


def score_reel(reel, topic_words, medians, today):
    caption = reel["caption"].lower()
    reasons = []
    matched, match_share = topic_match(topic_words, reel)
    score = TOPIC_WEIGHT * match_share
    reasons.append(f"matches {', '.join(matched)}" if matched else "no topic words in caption")

    teaching = [name for name, pattern in TEACHING_PATTERNS.items() if name not in topic_words and pattern.search(caption)]
    if teaching:
        score += min(TEACHING_BOOST_EACH * len(teaching), TEACHING_BOOST_MAX)
        reasons.append(f"teaching words: {', '.join(teaching)}")

    if any(pattern.search(caption) for pattern in COMMENT_BAIT_PATTERNS):
        score -= COMMENT_BAIT_CUT
        reasons.append("comment bait (link held back)")

    median = medians.get((reel["creator"] or "").lower())
    count = engagement(reel)
    if median and count is not None:
        ratio = count / median
        boost_share = max(min(math.log2(ratio), 1.0), -1.0) if ratio > 0 else -1.0
        score += boost_share * ENGAGEMENT_BOOST_MAX
        reasons.append(f"{ratio:.1f}x this creator's usual likes and comments")

    days = age_days(reel, today)
    if days is not None:
        if days <= FRESH_DAYS:
            score += FRESH_BOOST
        elif days <= RECENT_DAYS:
            score += RECENT_BOOST
        reasons.append(f"{days} days old")
    return round(score, 2), "; ".join(reasons)


def rank(topic, reels, today=None):
    today = today or datetime.date.today()
    topic_words = list(dict.fromkeys(words_in(topic)))
    medians = creator_medians(reels)
    ranked = []
    for reel in reels:
        score, why = score_reel(reel, topic_words, medians, today)
        ranked.append({**reel, "score": score, "why": why})
    return sorted(ranked, key=lambda reel: reel["score"], reverse=True)
