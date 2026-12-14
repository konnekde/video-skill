"""Records every scene in the chosen voice.  speak.py <project> [--sample N] [--only s03,s08] [--takes 3] [--seed 100] [--force]

Each scene is spoken in one go: sentence-by-sentence recording with fixed pauses sounds mechanical.
Scenes whose text and voice are unchanged keep their existing takes. --force with a new --seed adds further takes.
Files: takes/<scene>_<seed>.wav
"""
import argparse
import hashlib

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

from common import load_project, load_scenes, read_json, write_json

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project")
parser.add_argument("--sample", type=int, default=0)
parser.add_argument("--only", default="")
parser.add_argument("--takes", type=int, default=3)
parser.add_argument("--seed", type=int, default=100, help="number of the first take; a new one gives new takes")
parser.add_argument("--force", action="store_true")
args = parser.parse_args()

folder, config = load_project(args.project)
voices = read_json(folder / "voices.json")
reference = folder / "voice" / f"{config['voice']}.wav"
if not reference.exists():
    raise SystemExit(f"{reference} is missing: run design_voice.py and set \"voice\" in project.json")
reference_text = voices.get("recordings", {}).get(config["voice"], voices["text"])
reference_id = hashlib.sha256(reference.read_bytes() + reference_text.encode()).hexdigest()

takes = folder / "takes"
takes.mkdir(exist_ok=True)
index = read_json(takes / "index.json") if (takes / "index.json").exists() else {}
only = set(filter(None, args.only.split(",")))
todo = []
for scene in load_scenes(folder, args.sample):
    text = " ".join(s["say"] for s in scene["sentences"])
    key = hashlib.sha256(f"{reference_id}|{config['language']}|{text}".encode()).hexdigest()[:16]
    current = index.get(scene["id"], {}).get("key") == key
    if (not only or scene["id"] in only) and (args.force or not current):
        todo.append((scene["id"], text, key))
if not todo:
    raise SystemExit("All takes are up to date")

cuda = torch.cuda.is_available()
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base",
                                      device_map="cuda:0" if cuda else "cpu",
                                      dtype=torch.bfloat16 if cuda else torch.float32)
prompt = model.create_voice_clone_prompt(ref_audio=str(reference), ref_text=reference_text)
for scene_id, text, key in todo:
    files = index[scene_id]["files"] if index.get(scene_id, {}).get("key") == key else []
    for k in range(args.takes):
        torch.manual_seed(args.seed + k)
        audio, rate = model.generate_voice_clone(text=text, language=config["language"], voice_clone_prompt=prompt)
        name = f"{scene_id}_{args.seed + k}.wav"
        sf.write(takes / name, audio[0], rate)
        files = [f for f in files if f != name] + [name]
        print(f"{name}  {len(audio[0]) / rate:.1f} s", flush=True)
    index[scene_id] = dict(key=key, files=files)
    write_json(takes / "index.json", index)  # after every scene, so an interrupted run can resume
