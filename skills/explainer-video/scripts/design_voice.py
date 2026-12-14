"""Designs synthetic voices from the descriptions in voices.json.  design_voice.py <project> [--only name] [--seed 11]

Voices come from a written description, so no real person is imitated. Output: voice/<name>.wav
"""
import argparse

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

from common import load_project, read_json

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project")
parser.add_argument("--only")
parser.add_argument("--seed", type=int, default=11)
args = parser.parse_args()

folder, config = load_project(args.project)
voices = read_json(folder / "voices.json")
cuda = torch.cuda.is_available()
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
                                      device_map="cuda:0" if cuda else "cpu",
                                      dtype=torch.bfloat16 if cuda else torch.float32)
(folder / "voice").mkdir(exist_ok=True)
for name, description in voices["designs"].items():
    if args.only and name != args.only:
        continue
    torch.manual_seed(args.seed)
    audio, rate = model.generate_voice_design(text=voices["text"], language=config["language"], instruct=description)
    sf.write(folder / "voice" / f"{name}.wav", audio[0], rate)
    print(f"voice/{name}.wav  {len(audio[0]) / rate:.1f} s", flush=True)
