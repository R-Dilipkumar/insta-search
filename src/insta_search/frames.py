import re
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from insta_search.media import frame_size_px, run_ffmpeg

MAX_LONG_EDGE_PX = 2576
MAX_IMAGE_TOKENS = 4784
MAX_STRIP_FRAMES = 16
MAX_OVERVIEW_FRAMES = 40
MAX_COLUMNS = 8
MIN_FRAME_WIDTH_PX = 96


def image_tokens(width_px, height_px):
    return -(-width_px // 28) * -(-height_px // 28)


def grid_for(count):
    rows = 1 if count <= 6 else max(2, -(-count // MAX_COLUMNS))
    columns = -(-count // rows)
    return columns, rows


def fitted_frame_width_px(columns, rows, wanted_width_px, height_per_width):
    width_px = min(wanted_width_px, MAX_LONG_EDGE_PX // columns)
    while width_px > MIN_FRAME_WIDTH_PX:
        height_px = round(width_px * height_per_width)
        fits_edge = height_px * rows <= MAX_LONG_EDGE_PX
        fits_tokens = image_tokens(width_px * columns, height_px * rows) <= MAX_IMAGE_TOKENS
        if fits_edge and fits_tokens:
            break
        width_px -= 8
    return width_px - width_px % 2


def extract_frame(video_path, time_s, width_px, out_path):
    run_ffmpeg(["-y", "-ss", f"{time_s:.3f}", "-i", str(video_path), "-frames:v", "1", "-vf", f"scale={width_px}:-2", "-q:v", "3", str(out_path)])
    if not out_path.is_file():
        raise RuntimeError(f"ffmpeg made no frame at {time_s:.2f} s from {video_path}")
    return out_path


def tile(frame_paths, times_s, columns, out_path):
    images = [Image.open(path).convert("RGB") for path in frame_paths]
    cell_width_px, cell_height_px = images[0].size
    rows = -(-len(images) // columns)
    sheet = Image.new("RGB", (cell_width_px * columns, cell_height_px * rows), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=max(12, cell_width_px // 12))
    for index, (image, time_s) in enumerate(zip(images, times_s)):
        left_px = (index % columns) * cell_width_px
        top_px = (index // columns) * cell_height_px
        sheet.paste(image.resize((cell_width_px, cell_height_px)), (left_px, top_px))
        label = f"{time_s:.1f}s"
        label_box = draw.textbbox((0, 0), label, font=font)
        draw.rectangle([left_px, top_px, left_px + label_box[2] + 8, top_px + label_box[3] + 6], fill=(0, 0, 0))
        draw.text((left_px + 4, top_px + 2), label, fill=(255, 230, 0), font=font)
    sheet.save(out_path, quality=85)
    return sheet.size


def build_sheet(video_path, times_s, wanted_width_px, out_path):
    video_width_px, video_height_px = frame_size_px(video_path)
    columns, rows = grid_for(len(times_s))
    frame_width_px = fitted_frame_width_px(columns, rows, wanted_width_px, video_height_px / video_width_px)
    with tempfile.TemporaryDirectory() as work_folder:
        frame_paths = [
            extract_frame(video_path, time_s, frame_width_px, Path(work_folder) / f"frame_{index:03d}.jpg")
            for index, time_s in enumerate(times_s)
        ]
        size_px = tile(frame_paths, times_s, columns, out_path)
    return {
        "path": str(out_path),
        "times_s": [round(time_s, 2) for time_s in times_s],
        "size_px": list(size_px),
        "tokens": image_tokens(*size_px),
    }


def scene_cut_times_s(video_path, threshold=0.25):
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-i", str(video_path), "-vf", f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg scene detection failed on {video_path}: {result.stderr[-300:]}")
    return [round(float(match), 2) for match in re.findall(r"pts_time:([0-9.]+)", result.stderr)]
