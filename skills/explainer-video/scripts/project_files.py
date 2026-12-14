"""Reading projects and keeping track of takes. Standard library only: the Mistral voice server runs without setup.sh."""
import hashlib
import json
import re
from pathlib import Path

from platforms import FORMATS, NAMES

LANGUAGES = {  # names used by the voice model -> codes used by the speech recogniser
    "English": "en", "German": "de", "French": "fr", "Spanish": "es", "Italian": "it",
    "Portuguese": "pt", "Russian": "ru", "Chinese": "zh", "Japanese": "ja", "Korean": "ko",
}
ENGINES = {  # who can speak -> how to record; references/voice.md explains how to add another one
    "local": "run speak.py",
    "mistral": "call record_scenes of the mistral-voice server",
}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_project(folder):
    folder = Path(folder).expanduser().resolve()
    if not (folder / "project.json").exists():
        raise SystemExit(f"{folder} is not a video project: it has no project.json")
    config = read_json(folder / "project.json")
    if config["language"] not in LANGUAGES:
        raise SystemExit(f"project.json: language must be one of {', '.join(LANGUAGES)}")
    if config.setdefault("voice_engine", "local") not in ENGINES:
        raise SystemExit(f"project.json: voice_engine must be one of {', '.join(ENGINES)}")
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


def load_takes(folder):
    """takes/index.json: {scene: {key, files}}. The key changes with text, language and voice."""
    path = folder / "takes/index.json"
    return read_json(path) if path.exists() else {}


def scenes_to_record(folder, config, voice_id, sample=0, only=(), force=False):
    """[(scene id, text, key)] of the scenes that have no takes for this text and voice."""
    index, todo = load_takes(folder), []
    scenes = load_scenes(folder, sample)
    if unknown := set(only) - {s["id"] for s in scenes}:
        raise SystemExit(f"script.md has no scene {', '.join(sorted(unknown))}" + (" in the sample" if sample else ""))
    for scene in scenes:
        text = " ".join(s["say"] for s in scene["sentences"])
        key = hashlib.sha256(f"{voice_id}|{config['language']}|{text}".encode()).hexdigest()[:16]
        current = index.get(scene["id"], {}).get("key") == key
        if (not only or scene["id"] in only) and (force or not current):
            todo.append((scene["id"], text, key))
    return todo


def add_takes(folder, scene_id, key, names):
    """Adds recorded files to the index. Takes of another text or voice are dropped from it, but stay on disk."""
    index = load_takes(folder)
    old = index[scene_id]["files"] if index.get(scene_id, {}).get("key") == key else []
    index[scene_id] = dict(key=key, files=[f for f in old if f not in names] + list(names))
    write_json(folder / "takes/index.json", index)
