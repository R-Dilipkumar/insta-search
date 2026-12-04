import argparse
import json
import re
import subprocess
import time
from pathlib import Path

import yt_dlp
from PIL import Image, ImageDraw


def download_reel(code, reel_dir):
    options = {
        "quiet": True,
        "no_warnings": True,
        "format": "bv*[height<=1280]+ba/b[height<=1280]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(reel_dir / "video.%(ext)s"),
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(f"https://www.instagram.com/reel/{code}/", download=True)
    keep = {key: info.get(key) for key in ("id", "uploader", "channel", "description", "like_count", "comment_count", "upload_date", "duration", "webpage_url")}
    (reel_dir / "meta.json").write_text(json.dumps(keep, ensure_ascii=False, indent=1), encoding="utf-8")
    return keep, reel_dir / "video.mp4"


def probe_duration_s(video_path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video_path)], capture_output=True, text=True, check=True)
    return float(result.stdout.strip())


def extract_audio(video_path, wav_path):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video_path), "-ac", "1", "-ar", "16000", str(wav_path)], check=True)


def load_wav_16k_mono(wav_path):
    import wave
    import numpy
    with wave.open(str(wav_path), "rb") as wav_file:
        frames = wav_file.readframes(wav_file.getnframes())
    return numpy.frombuffer(frames, dtype=numpy.int16).astype(numpy.float32) / 32768.0


def transcribe(wav_path, model_name, device, compute_type):
    from faster_whisper import WhisperModel
    load_started = time.time()
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    load_s = time.time() - load_started
    started = time.time()
    segments, info = model.transcribe(load_wav_16k_mono(wav_path), vad_filter=True, word_timestamps=True, beam_size=5)
    rows = []
    for segment in segments:
        rows.append({
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": segment.text.strip(),
            "words": [{"w": word.word.strip(), "t": round(word.start, 2)} for word in (segment.words or [])],
        })
    return rows, {"language": info.language, "language_probability": round(info.language_probability, 2), "load_s": round(load_s, 1), "transcribe_s": round(time.time() - started, 1)}


def scene_keyframes(video_path, frames_dir, threshold):
    frames_dir.mkdir(exist_ok=True)
    pattern = str(frames_dir / "scene_%03d.jpg")
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", str(video_path), "-vf", f"select='eq(n,0)+gt(scene,{threshold})',showinfo", "-fps_mode", "vfr", "-q:v", "3", pattern],
        capture_output=True, text=True,
    )
    times = [float(match) for match in re.findall(r"pts_time:([0-9.]+)", result.stderr)]
    files = sorted(frames_dir.glob("scene_*.jpg"))
    return list(zip(files, times))


def tiny_signature(image_path):
    return list(Image.open(image_path).convert("L").resize((16, 16)).getdata())


def is_blank(image_path, min_brightness_spread):
    pixels = sorted(Image.open(image_path).convert("L").resize((90, 160)).getdata())
    low = pixels[int(len(pixels) * 0.005)]
    high = pixels[int(len(pixels) * 0.995) - 1]
    return high - low < min_brightness_spread


def drop_near_duplicates(frames, max_mean_diff, min_brightness_spread):
    kept = []
    previous_signature = None
    for path, time_s in frames:
        if is_blank(path, min_brightness_spread):
            continue
        signature = tiny_signature(path)
        if previous_signature is not None:
            mean_diff = sum(abs(a - b) for a, b in zip(signature, previous_signature)) / len(signature)
            if mean_diff < max_mean_diff:
                continue
        kept.append((path, time_s))
        previous_signature = signature
    return kept


def ocr_frames(frames):
    from rapidocr import RapidOCR
    engine = RapidOCR(params={"Global.use_cls": False, "Det.limit_type": "max", "Det.limit_side_len": 960, "Global.log_level": "error"})
    started = time.time()
    results = []
    for path, time_s in frames:
        output = engine(str(path))
        frame_height = Image.open(path).height
        lines = []
        if output is not None and output.txts:
            for box, text, score in zip(output.boxes, output.txts, output.scores):
                box_height = max(point[1] for point in box) - min(point[1] for point in box)
                if score >= 0.6 and box_height >= 0.025 * frame_height:
                    lines.append(text)
        results.append({"file": path.name, "t": round(time_s, 2), "text": " | ".join(lines)})
    return results, round(time.time() - started, 1)


def contact_sheet(frames, sheet_path, columns, thumb_width):
    thumbs = []
    for path, time_s in frames:
        image = Image.open(path).convert("RGB")
        scale = thumb_width / image.width
        image = image.resize((thumb_width, int(image.height * scale)))
        draw = ImageDraw.Draw(image)
        label = f"{int(time_s // 60)}:{time_s % 60:04.1f}"
        draw.rectangle([0, 0, 70, 22], fill=(0, 0, 0))
        draw.text((5, 4), label, fill=(255, 255, 0))
        thumbs.append(image)
    rows = (len(thumbs) + columns - 1) // columns
    cell_height = max(thumb.height for thumb in thumbs)
    sheet = Image.new("RGB", (columns * thumb_width, rows * cell_height), (30, 30, 30))
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((index % columns) * thumb_width, (index // columns) * cell_height))
    sheet.save(sheet_path, quality=85)
    return sheet.size


def claude_image_tokens(width, height, max_long_edge_px=2576, max_tokens=4784):
    def patches(w, h):
        return -(-w // 28) * -(-h // 28)
    scale = min(1.0, max_long_edge_px / max(width, height))
    while patches(int(width * scale), int(height * scale)) > max_tokens:
        scale *= 0.99
    return patches(int(width * scale), int(height * scale))


def write_notes(reel_dir, meta, transcript, transcript_stats, ocr_rows):
    lines = [f"# {meta.get('uploader')} - {meta.get('webpage_url')}", "", "## Caption", meta.get("description") or "", "", f"## Transcript ({transcript_stats['language']})"]
    for row in transcript:
        lines.append(f"[{row['start']:.1f}s] {row['text']}")
    lines += ["", "## Keyframes (scene changes) with on-screen text"]
    for row in ocr_rows:
        lines.append(f"[{row['t']:.1f}s] {row['file']}: {row['text'] or '(no text)'}")
    (reel_dir / "notes.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("code")
    parser.add_argument("--out", required=True)
    parser.add_argument("--model", default="small")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--compute-type", default="int8")
    parser.add_argument("--scene-threshold", type=float, default=0.25)
    arguments = parser.parse_args()

    reel_dir = Path(arguments.out) / arguments.code
    reel_dir.mkdir(parents=True, exist_ok=True)
    report = {"code": arguments.code}

    started = time.time()
    meta, video_path = download_reel(arguments.code, reel_dir)
    report["download_s"] = round(time.time() - started, 1)
    report["video_mb"] = round(video_path.stat().st_size / 1e6, 2)
    report["duration_s"] = round(probe_duration_s(video_path), 1)

    wav_path = reel_dir / "audio.wav"
    extract_audio(video_path, wav_path)
    transcript, transcript_stats = transcribe(wav_path, arguments.model, arguments.device, arguments.compute_type)
    report["transcript"] = transcript_stats
    report["transcript_words"] = sum(len(row["words"]) for row in transcript)
    report["realtime_factor"] = round(transcript_stats["transcribe_s"] / report["duration_s"], 2)
    (reel_dir / "transcript.json").write_text(json.dumps(transcript, ensure_ascii=False, indent=1), encoding="utf-8")

    started = time.time()
    scene_frames = scene_keyframes(video_path, reel_dir / "frames", arguments.scene_threshold)
    kept_frames = drop_near_duplicates(scene_frames, max_mean_diff=4, min_brightness_spread=30)
    report["scene_frames"] = len(scene_frames)
    report["kept_frames"] = len(kept_frames)
    report["frame_extract_s"] = round(time.time() - started, 1)

    ocr_rows, ocr_s = ocr_frames(kept_frames)
    report["ocr_s"] = ocr_s
    (reel_dir / "ocr.json").write_text(json.dumps(ocr_rows, ensure_ascii=False, indent=1), encoding="utf-8")

    if kept_frames:
        width, height = Image.open(kept_frames[0][0]).size
        report["frame_size"] = [width, height]
        report["tokens_all_kept_frames"] = claude_image_tokens(width, height) * len(kept_frames)
        report["tokens_every_2s_frames"] = claude_image_tokens(width, height) * int(report["duration_s"] // 2)
        sheet_size = contact_sheet(kept_frames, reel_dir / "contact_sheet.jpg", columns=6, thumb_width=240)
        report["contact_sheet_size"] = list(sheet_size)
        report["tokens_contact_sheet"] = claude_image_tokens(*sheet_size)

    write_notes(reel_dir, meta, transcript, transcript_stats, ocr_rows)
    report["notes_chars"] = len((reel_dir / "notes.md").read_text(encoding="utf-8"))
    print(json.dumps(report, ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
