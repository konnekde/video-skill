"""Turns a video clip into numbered pictures the animation can place.

prepare_clip.py <project> <video> <name> [--start 12.5] [--length 8] [--crop W:H:X:Y] [--width 1280]
Use --crop to cut away overlays, captions and platform logos. Then: s.clip('<name>', {...}) in scenes.js.
"""
import argparse
import re
import shutil
import subprocess

from PIL import Image

from common import FFMPEG, load_project, read_json, write_json

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("project")
parser.add_argument("video")
parser.add_argument("name")
parser.add_argument("--start", type=float, default=0)
parser.add_argument("--length", type=float, default=10)
parser.add_argument("--crop", help="width:height:x:y in pixels of the source")
parser.add_argument("--width", type=int, default=1280)
args = parser.parse_args()
if not re.fullmatch(r"[a-z0-9_-]+", args.name):
    raise SystemExit("name: lowercase letters, digits, - and _ only")

folder, config = load_project(args.project)
clips = folder / "build/clips"
target = clips / args.name
if target.exists():
    shutil.rmtree(target)
target.mkdir(parents=True)
filters = ([f"crop={args.crop}"] if args.crop else []) + [f"fps={config['fps']}", f"scale={args.width}:-2"]
subprocess.run([FFMPEG, "-loglevel", "error", "-ss", str(args.start), "-t", str(args.length), "-i", args.video,
                "-vf", ",".join(filters), "-q:v", "2", str(target / "%05d.jpg")], check=True)
frames = sorted(target.glob("*.jpg"))
if not frames:
    raise SystemExit("No frames: --start is probably after the end of the video")
width, height = Image.open(frames[0]).size
index = read_json(clips / "index.json") if (clips / "index.json").exists() else {}
index[args.name] = dict(frames=len(frames), fps=config["fps"], width=width, height=height)
write_json(clips / "index.json", index)
print(f"{args.name}: {len(frames)} frames, {width}x{height}, {len(frames) / config['fps']:.1f} s")
