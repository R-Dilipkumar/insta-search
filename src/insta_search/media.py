import subprocess

import numpy

SPEECH_SAMPLE_RATE_HZ = 16000


def run_ffmpeg(arguments):
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", *arguments], capture_output=True)
    if result.returncode != 0:
        error_tail = result.stderr.decode("utf-8", "replace")[-500:]
        raise RuntimeError(f"ffmpeg failed ({' '.join(arguments)}): {error_tail}")
    return result


def probe(video_path, entries, stream=None):
    command = ["ffprobe", "-v", "error"]
    if stream:
        command += ["-select_streams", stream]
    command += ["-show_entries", entries, "-of", "default=nw=1:nk=1", str(video_path)]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {video_path}: {result.stderr[-300:]}")
    return result.stdout.split()


def duration_s(video_path):
    return float(probe(video_path, "format=duration")[0])


def frame_size_px(video_path):
    width_px, height_px = probe(video_path, "stream=width,height", stream="v:0")[:2]
    return int(width_px), int(height_px)


def has_audio(video_path):
    return bool(probe(video_path, "stream=codec_type", stream="a"))


def speech_samples(video_path):
    if not has_audio(video_path):
        return numpy.zeros(0, dtype=numpy.float32)
    result = run_ffmpeg(["-i", str(video_path), "-vn", "-ac", "1", "-ar", str(SPEECH_SAMPLE_RATE_HZ), "-f", "f32le", "-"])
    return numpy.frombuffer(result.stdout, dtype=numpy.float32)
