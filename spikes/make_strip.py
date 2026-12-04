import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def extract_frames(clip, out_dir, fps, width):
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("f_*.jpg"):
        old.unlink()
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(clip), "-vf", f"fps={fps},scale={width}:-2", "-q:v", "3", str(out_dir / "f_%03d.jpg")],
        check=True,
    )
    return sorted(out_dir.glob("f_*.jpg"))


def tile(frames, columns, start, fps, out_path):
    images = [Image.open(frame) for frame in frames]
    width, height = images[0].size
    rows = (len(images) + columns - 1) // columns
    sheet = Image.new("RGB", (width * columns, height * rows), "black")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("arial.ttf", max(14, width // 14))
    for index, image in enumerate(images):
        x, y = (index % columns) * width, (index // columns) * height
        sheet.paste(image, (x, y))
        draw.rectangle([x, y, x + width // 3, y + width // 10], fill="black")
        draw.text((x + 4, y + 2), f"{start + index / fps:.2f}s", fill="yellow", font=font)
    sheet.save(out_path, quality=85)
    tokens = -(-sheet.width // 28) * -(-sheet.height // 28)
    return sheet.size, tokens


if __name__ == "__main__":
    clip, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    fps, width, columns, start = float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
    frames = extract_frames(clip, out_dir, fps, width)[: int(sys.argv[7])]
    size, tokens = tile(frames, columns, start, fps, out_dir / "strip.jpg")
    print({"frames": len(frames), "strip_size": size, "tokens": tokens})
