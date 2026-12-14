"""Shared helpers: audio decoding, text normalisation, speech recognition, and the project files from project_files.py."""
import difflib
import re
import subprocess

import imageio_ffmpeg
import numpy as np

from project_files import (ENGINES, LANGUAGES, add_takes, load_project, load_scenes, load_takes,  # noqa: F401
                           read_json, scenes_to_record, write_json)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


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
