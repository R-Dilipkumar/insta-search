import functools
import re

from faster_whisper import WhisperModel

SOUND_LABEL = re.compile(r"^[\[(♪].*[\])♪]$")


@functools.cache
def whisper_model(model_name, device, compute_type):
    return WhisperModel(model_name, device=device, compute_type=compute_type)


def transcribe(samples, model_name="small", device="cpu", compute_type="int8"):
    if samples.size == 0:
        return {"language": None, "segments": []}
    segments, info = whisper_model(model_name, device, compute_type).transcribe(
        samples, vad_filter=True, word_timestamps=True, beam_size=5
    )
    rows = []
    for segment in segments:
        text = segment.text.strip()
        if not text or SOUND_LABEL.match(text):
            continue
        rows.append({
            "start_s": round(segment.start, 2),
            "end_s": round(segment.end, 2),
            "text": text,
            "words": [{"word": word.word.strip(), "start_s": round(word.start, 2)} for word in (segment.words or [])],
        })
    return {"language": info.language, "segments": rows}
