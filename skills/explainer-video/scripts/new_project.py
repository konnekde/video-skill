"""Creates a video project from the template.  new_project.py <folder> [--title T] [--language German] [--size 1920x1080]"""
import argparse
import shutil
from pathlib import Path

from common import LANGUAGES, read_json, write_json

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder")
parser.add_argument("--title")
parser.add_argument("--language", default="English", choices=LANGUAGES)
parser.add_argument("--size", default="1920x1080", help="1920x1080 landscape, 1080x1920 portrait, 1080x1080 square")
args = parser.parse_args()

folder = Path(args.folder)
if folder.exists() and any(folder.iterdir()):
    raise SystemExit(f"{folder} is not empty; choose a new folder")
shutil.copytree(Path(__file__).parent.parent / "assets/template", folder, dirs_exist_ok=True)
config = read_json(folder / "project.json")
config["width"], config["height"] = (int(n) // 2 * 2 for n in args.size.split("x"))
config["language"] = args.language
config["title"] = args.title or folder.name
write_json(folder / "project.json", config)
voices = read_json(folder / "voices.json")
voices["designs"] = {n: d.replace("A native", f"A native {args.language}", 1) for n, d in voices["designs"].items()}
write_json(folder / "voices.json", voices)
print(f"Created {folder.resolve()} - next: write script.md, voices.json and scenes.js")
