import json
import os
from pathlib import Path


def library_root():
    override = os.environ.get("INSTA_SEARCH_HOME")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "insta-search"


def reel_folder(code):
    folder = library_root() / "reels" / code
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def was_read(code):
    return (library_root() / "reels" / code / "details.json").is_file()


def read_json(path):
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    temporary_path.replace(path)
