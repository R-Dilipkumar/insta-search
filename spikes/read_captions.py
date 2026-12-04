import json
import sys
import time

import yt_dlp


def read_caption(code):
    options = {"quiet": True, "no_warnings": True, "skip_download": True}
    started = time.time()
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(f"https://www.instagram.com/reel/{code}/", download=False)
    except Exception as error:
        return {"code": code, "ok": False, "error": str(error)[:300], "seconds": round(time.time() - started, 1)}
    formats = info.get("formats") or []
    return {
        "code": code,
        "ok": True,
        "seconds": round(time.time() - started, 1),
        "uploader": info.get("uploader") or info.get("channel"),
        "duration_s": info.get("duration"),
        "upload_date": info.get("upload_date"),
        "likes": info.get("like_count"),
        "has_audio_only": any(f.get("vcodec") == "none" for f in formats),
        "caption": info.get("description") or "",
    }


if __name__ == "__main__":
    results = []
    for index, code in enumerate(sys.argv[1:]):
        if index:
            time.sleep(4)
        result = read_caption(code)
        results.append(result)
        print(json.dumps(result, ensure_ascii=False, indent=1), flush=True)
