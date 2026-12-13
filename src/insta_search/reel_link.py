import re

REEL_CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{5,}$")
POST_KINDS = {"p", "reel", "reels", "tv"}
NOT_CODES = {"audio"}


def reel_code_from_link(link):
    text = link.strip()
    if REEL_CODE_PATTERN.match(text):
        return text
    path = text.split("?")[0].split("#")[0]
    if "instagram.com" in path:
        parts = [part for part in path.split("/") if part]
        for index, part in enumerate(parts[:-1]):
            code = parts[index + 1]
            if part in POST_KINDS and code not in NOT_CODES and REEL_CODE_PATTERN.match(code):
                return code
    raise ValueError(f"Not an Instagram reel or post link: {link}")


def reel_url(code):
    return f"https://www.instagram.com/reel/{code}/"


def canonical_link(link):
    code = reel_code_from_link(link)
    path_parts = [part for part in link.split("?")[0].split("#")[0].split("/") if part]
    kind = "p" if "p" in path_parts or "tv" in path_parts else "reel"
    return f"https://www.instagram.com/{kind}/{code}/"
