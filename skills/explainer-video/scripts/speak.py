"""Records every scene in the chosen voice.  speak.py <project> [--sample N] [--only s03,s08] [--takes 3] [--seed 100] [--force]

Each scene is spoken in one go: sentence-by-sentence recording with fixed pauses sounds mechanical.
Scenes whose text and voice are unchanged keep their existing takes. --force with a new --seed adds further takes.
Files: takes/<scene>_<seed>.wav. With "voice_engine": "mistral", use the record_scenes tool of mistral-voice instead.
"""
import argparse
import hashlib

from common import add_takes, load_project, read_json, scenes_to_record

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project")
parser.add_argument("--sample", type=int, default=0)
parser.add_argument("--only", default="")
parser.add_argument("--takes", type=int, default=3)
parser.add_argument("--seed", type=int, default=100, help="number of the first take; a new one gives new takes")
parser.add_argument("--force", action="store_true")
args = parser.parse_args()

folder, config = load_project(args.project)
if config["voice_engine"] == "mistral":
    raise SystemExit('project.json has "voice_engine": "mistral": record with the record_scenes tool of mistral-voice')
voices = read_json(folder / "voices.json")
reference = folder / "voice" / f"{config['voice']}.wav"
if not reference.exists():
    raise SystemExit(f"{reference} is missing: run design_voice.py and set \"voice\" in project.json")
reference_text = voices.get("recordings", {}).get(config["voice"], voices["text"])
reference_id = hashlib.sha256(reference.read_bytes() + reference_text.encode()).hexdigest()
todo = scenes_to_record(folder, config, reference_id, args.sample, list(filter(None, args.only.split(","))), args.force)
if not todo:
    raise SystemExit("All takes are up to date")

import soundfile as sf  # noqa: E402  loaded late: slow, and not there after "setup.sh --mistral"
import torch  # noqa: E402
from qwen_tts import Qwen3TTSModel  # noqa: E402

(folder / "takes").mkdir(exist_ok=True)
cuda = torch.cuda.is_available()
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base",
                                      device_map="cuda:0" if cuda else "cpu",
                                      dtype=torch.bfloat16 if cuda else torch.float32)
prompt = model.create_voice_clone_prompt(ref_audio=str(reference), ref_text=reference_text)
for scene_id, text, key in todo:
    names = []
    for k in range(args.takes):
        torch.manual_seed(args.seed + k)
        audio, rate = model.generate_voice_clone(text=text, language=config["language"], voice_clone_prompt=prompt)
        names.append(f"{scene_id}_{args.seed + k}.wav")
        sf.write(folder / "takes" / names[-1], audio[0], rate)
        print(f"{names[-1]}  {len(audio[0]) / rate:.1f} s", flush=True)
    add_takes(folder, scene_id, key, names)  # after every scene, so an interrupted run can resume
