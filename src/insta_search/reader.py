from insta_search import frames, library, media, reel_source, speech
from insta_search.reel_link import reel_code_from_link

DEFAULT_STRIP_FRAMES = 12
DEFAULT_STRIP_WIDTH_PX = 360
OVERVIEW_WIDTH_PX = 240
SCENE_OFFSET_S = 0.1
END_MARGIN_S = 0.05


def ensure_video(code):
    folder = library.reel_folder(code)
    details = library.read_json(folder / "details.json")
    video_path = folder / "video.mp4"
    if details is None or not video_path.is_file():
        details, video_path = reel_source.fetch_video(code, folder)
        details["duration_s"] = round(media.duration_s(video_path), 2)
        library.write_json(folder / "details.json", details)
    return folder, details, video_path


def read_reel(link, with_overview=False):
    code = reel_code_from_link(link)
    folder, details, video_path = ensure_video(code)
    transcript = library.read_json(folder / "transcript.json")
    if transcript is None:
        transcript = speech.transcribe(media.speech_samples(video_path))
        library.write_json(folder / "transcript.json", transcript)
    reading = {"details": details, "transcript": transcript}
    if with_overview:
        reading["overview"] = overview_sheet(folder, details, video_path)
    return reading


def overview_sheet(folder, details, video_path):
    sheet_path = folder / "overview.jpg"
    cached = library.read_json(folder / "overview.json")
    if cached and sheet_path.is_file():
        return cached
    cuts_s = frames.scene_cut_times_s(video_path)
    last_s = max(details["duration_s"] - END_MARGIN_S, 0.0)
    times_s = [0.0] + [min(cut_s + SCENE_OFFSET_S, last_s) for cut_s in cuts_s]
    if len(times_s) > frames.MAX_OVERVIEW_FRAMES:
        step = len(times_s) / frames.MAX_OVERVIEW_FRAMES
        times_s = [times_s[int(index * step)] for index in range(frames.MAX_OVERVIEW_FRAMES)]
    sheet = frames.build_sheet(video_path, times_s, OVERVIEW_WIDTH_PX, sheet_path)
    sheet["scene_cuts_s"] = cuts_s
    library.write_json(folder / "overview.json", sheet)
    return sheet


def get_frames(link, start_s, end_s, count=DEFAULT_STRIP_FRAMES, width_px=DEFAULT_STRIP_WIDTH_PX):
    if not 1 <= count <= frames.MAX_STRIP_FRAMES:
        raise ValueError(f"count must be 1 to {frames.MAX_STRIP_FRAMES}, got {count}")
    if start_s < 0 or end_s < start_s:
        raise ValueError(f"need 0 <= start_s <= end_s, got {start_s} and {end_s}")
    code = reel_code_from_link(link)
    folder, details, video_path = ensure_video(code)
    last_s = max(details["duration_s"] - END_MARGIN_S, 0.0)
    if start_s > last_s:
        raise ValueError(f"start_s {start_s} is past the end of the reel ({details['duration_s']} s)")
    end_used_s = min(end_s, last_s)
    if end_used_s == start_s:
        count = 1
    times_s = [start_s] if count == 1 else [start_s + (end_used_s - start_s) * index / (count - 1) for index in range(count)]
    strips_folder = folder / "strips"
    strips_folder.mkdir(exist_ok=True)
    strip_path = strips_folder / f"{code}-{start_s:.1f}s-{end_used_s:.1f}s-{count}.jpg"
    strip = frames.build_sheet(video_path, times_s, width_px, strip_path)
    strip.update({"code": code, "start_s": round(start_s, 2), "end_s": round(end_used_s, 2), "duration_s": details["duration_s"]})
    return strip
