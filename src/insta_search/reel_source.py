import re

import yt_dlp

from insta_search.reel_link import reel_url

VIDEO_FORMAT = "bv*[height<=1280]+ba/b[height<=1280]/b"
RATE_LIMIT_PATTERN = re.compile(r"rate.?limit|\b429\b|too many requests")


class ReelUnavailable(Exception):
    def __init__(self, reason, detail):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


def reason_for(message):
    text = message.lower()
    if "no video" in text:
        return "no_video"
    needs_login = "login" in text or "cookies" in text
    limited = bool(RATE_LIMIT_PATTERN.search(text))
    if needs_login and limited:
        return "login_required_or_rate_limited"
    if needs_login:
        return "login_required"
    if limited:
        return "rate_limited"
    if "404" in text or "not found" in text or "not available" in text or "unavailable" in text:
        return "not_found"
    return "download_failed"


def fetch_video(code, folder):
    options = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "format": VIDEO_FORMAT,
        "merge_output_format": "mp4",
        "outtmpl": str(folder / "video.%(ext)s"),
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(reel_url(code), download=True)
    except yt_dlp.utils.DownloadError as error:
        raise ReelUnavailable(reason_for(str(error)), str(error)) from error
    video_path = folder / "video.mp4"
    if not video_path.is_file():
        raise ReelUnavailable("download_failed", f"yt-dlp finished but {video_path} is missing")
    return details_from(info, code), video_path


def fetch_comments(code):
    options = {"quiet": True, "no_warnings": True, "skip_download": True, "getcomments": True}
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(reel_url(code), download=False)
    except yt_dlp.utils.DownloadError as error:
        raise ReelUnavailable(reason_for(str(error)), str(error)) from error
    return info.get("comments") or [], info.get("comment_count")


def details_from(info, code):
    upload_date = info.get("upload_date")
    return {
        "code": code,
        "link": reel_url(code),
        "creator": info.get("uploader") or info.get("channel"),
        "handle": info.get("channel"),
        "date": f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:]}" if upload_date else None,
        "likes": info.get("like_count"),
        "comments": info.get("comment_count"),
        "caption": info.get("description") or "",
    }
