"""Creates a video project from the template.  new_project.py <folder> [--title T] [--language German] [--platforms youtube,instagram]"""
import argparse
import shutil
from pathlib import Path

from common import LANGUAGES, read_json, write_json
from platforms import NAMES

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder")
parser.add_argument("--title")
parser.add_argument("--language", default="English", choices=LANGUAGES)
parser.add_argument("--platforms", default=",".join(NAMES), help="where the video will be posted; default: all of them")
args = parser.parse_args()
platforms = args.platforms.lower().split(",")
if set(platforms) - set(NAMES):
    parser.error(f"--platforms: choose from {', '.join(NAMES)}")

folder = Path(args.folder)
if folder.exists() and any(folder.iterdir()):
    raise SystemExit(f"{folder} is not empty; choose a new folder")
shutil.copytree(Path(__file__).parent.parent / "assets/template", folder, dirs_exist_ok=True)
config = read_json(folder / "project.json")
config["platforms"] = platforms
config["language"] = args.language
config["title"] = args.title or folder.name
write_json(folder / "project.json", config)
voices = read_json(folder / "voices.json")
voices["designs"] = {n: d.replace("A native", f"A native {args.language}", 1) for n, d in voices["designs"].items()}
write_json(folder / "voices.json", voices)
print(f"Created {folder.resolve()} - next: fill in source and video_licence in project.json, run get_fonts.py,\nthen write script.md, voices.json and scenes.js")
