"""Shared helpers: project files, audio decoding, text normalisation, speech recognition."""
import difflib
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from platforms import FORMATS, NAMES

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
LANGUAGES = {  # names used by the voice model -> codes used by the speech recogniser
    "English": "en", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it",
    "Portuguese": "pt", "Russian": "ru", "Chinese": "zh", "Japanese": "ja", "Korean": "ko",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_project(folder):
    folder = Path(folder).resolve()
    config = read_json(folder / "project.json")
    if config["language"] not in LANGUAGES:
        raise SystemExit(f"project.json: language must be one of {', '.join(LANGUAGES)}")
    if unknown := set(config["platforms"]) - set(NAMES):
        raise SystemExit(f"project.json: unknown platform {', '.join(unknown)}; use {', '.join(NAMES)}")
    if unknown := set(config.get("adjust", {})) - set(FORMATS):
        raise SystemExit(f"project.json: adjust knows only {', '.join(FORMATS)}, not {', '.join(unknown)}")
    return folder, config


def load_scenes(folder, sample=0):
    """Scenes from script.md: [{id, title, sentences: [{text, say}]}]. sample=N keeps the first N."""
    scenes = []
    for raw in (folder / "script.md").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if heading := re.match(r"##\s+(s\d+)\s*[:.-]\s*(.+)", line):
            scenes.append(dict(id=heading[1], title=heading[2], sentences=[]))
        elif line.startswith("- ") and scenes:
            text = re.sub(r"\s*\[added\]", "", line[2:]).strip()
            say = re.search(r"\s*\{say:\s*(.+?)\}", text)
            shown = re.sub(r"\s*\{say:.+?\}", "", text).strip()
            scenes[-1]["sentences"].append(dict(text=shown, say=say[1].strip() if say else shown))
    ids = [s["id"] for s in scenes]
    if not scenes or len(set(ids)) != len(ids):
        raise SystemExit("script.md: needs unique headings like '## s01: Title'")
    if empty := [s["id"] for s in scenes if not s["sentences"]]:
        raise SystemExit(f"script.md: no '- sentence' lines in {', '.join(empty)}")
    return scenes[:sample] if sample else scenes


def build_dir(folder, sample, form):
    path = folder / "build" / ("sample" if sample else "full") / form
    path.mkdir(parents=True, exist_ok=True)
    return path


def decode_audio(path, rate, tempo=1.0):
    """Mono float samples. ffmpeg does the decoding because the recogniser's own loader is fragile."""
    cmd = [FFMPEG, "-loglevel", "error", "-i", str(path), "-vn", "-af", f"atempo={tempo:.3f}",
           "-f", "f32le", "-ac", "1", "-ar", str(rate), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, "<f4")


def normalise(text):
    return re.sub(r"[\W_]+", "", text.lower())


def differences(script, heard):
    """Passages the recogniser heard differently: ['Fäulnis -> Vollnis']. Word borders and case are ignored."""
    a, b = ([w for w in text.split() if normalise(w)] for text in (script, heard))
    matcher = difflib.SequenceMatcher(None, [normalise(w) for w in a], [normalise(w) for w in b], autojunk=False)
    pairs = [(" ".join(a[i:j]), " ".join(b[k:m])) for op, i, j, k, m in matcher.get_opcodes() if op != "equal"]
    return [f"{x or '(nothing)'} -> {y or '(nothing)'}" for x, y in pairs if normalise(x) != normalise(y)]


def recogniser():
    from faster_whisper import WhisperModel
    return WhisperModel("small", device="cpu", compute_type="int8")


def recognise(model, path, language):
    """Recognised words with start and end times."""
    segments, _ = model.transcribe(decode_audio(path, 16000), language=LANGUAGES[language], word_timestamps=True)
    return [word for segment in segments for word in segment.words]
