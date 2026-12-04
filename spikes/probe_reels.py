import json
import re
import sys
import time
import urllib.request

import yt_dlp

BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"


def fetch_text(url):
    request = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA, "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.geturl(), response.read().decode("utf-8", "replace")
    except Exception as error:
        return None, url, f"ERROR {type(error).__name__}: {error}"


def meta_content(html, prop):
    match = re.search(rf'<meta[^>]+(?:property|name)="{re.escape(prop)}"[^>]+content="([^"]*)"', html)
    return match.group(1)[:300] if match else None


def probe_ytdlp(code):
    options = {"quiet": True, "no_warnings": True, "skip_download": True, "sleep_interval_requests": 1}
    started = time.time()
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(f"https://www.instagram.com/reel/{code}/", download=False)
    except Exception as error:
        return {"ok": False, "error": str(error)[:300], "seconds": round(time.time() - started, 1)}
    formats = info.get("formats") or []
    return {
        "ok": True,
        "seconds": round(time.time() - started, 1),
        "uploader": info.get("uploader") or info.get("channel"),
        "duration_s": info.get("duration"),
        "likes": info.get("like_count"),
        "views": info.get("view_count"),
        "comments": info.get("comment_count"),
        "upload_date": info.get("upload_date"),
        "caption_chars": len(info.get("description") or ""),
        "caption_start": (info.get("description") or "")[:160],
        "subtitles": list((info.get("subtitles") or {}).keys()),
        "auto_captions": list((info.get("automatic_captions") or {}).keys()),
        "format_count": len(formats),
        "has_audio_only": any(f.get("vcodec") == "none" for f in formats),
        "heights": sorted({f.get("height") for f in formats if f.get("height")}),
    }


def probe_pages(code):
    results = {}
    status, final_url, html = fetch_text(f"https://www.instagram.com/reel/{code}/")
    results["page_status"] = status
    results["page_redirected_to_login"] = "accounts/login" in final_url
    results["og_title"] = meta_content(html, "og:title")
    results["og_description"] = meta_content(html, "og:description")
    time.sleep(2)
    status, final_url, html = fetch_text(f"https://www.instagram.com/p/{code}/embed/captioned/")
    caption_block = re.search(r'class="Caption"[^>]*>(.*?)</div>', html, re.S)
    results["embed_status"] = status
    results["embed_caption"] = re.sub(r"<[^>]+>", " ", caption_block.group(1))[:200].strip() if caption_block else None
    return results


if __name__ == "__main__":
    for code in sys.argv[1:]:
        report = {"code": code, "ytdlp": probe_ytdlp(code)}
        time.sleep(3)
        report["pages"] = probe_pages(code)
        print(json.dumps(report, ensure_ascii=False, indent=1), flush=True)
        time.sleep(4)
