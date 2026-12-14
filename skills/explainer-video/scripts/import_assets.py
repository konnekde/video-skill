"""Copies the user's pictures and clips into the project and makes an overview to look at.

import_assets.py <project> <folder>

The originals stay untouched. Copies get plain names that work in scenes.js. Writes assets/overview-1.png, ...
(three frames per clip) and assets/index.json. Texts in the folder are listed, because they may be the source text.
"""
import argparse
import io
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from common import FFMPEG, load_project, read_json, write_json

PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
CLIPS = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
SOUNDS = {".mp3", ".wav", ".m4a", ".flac", ".ogg"}
TEXTS = {".txt", ".md", ".pdf", ".docx", ".odt", ".pptx", ".rtf", ".html"}
COLUMNS, PER_SHEET, CELL_W, CELL_H, LABEL_H = 4, 12, 480, 500, 36


def frame(clip, second):
    data = subprocess.run([FFMPEG, "-loglevel", "error", "-ss", f"{second:.2f}", "-i", str(clip), "-frames:v", "1",
                           "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGB") if data else None


def clip_seconds(clip):
    log = subprocess.run([FFMPEG, "-hide_banner", "-i", str(clip)], capture_output=True, text=True, errors="replace").stderr
    length = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log)
    return int(length[1]) * 3600 + int(length[2]) * 60 + float(length[3]) if length else None


def plain_name(path, index, target):
    """Same original -> same name on every import. Taken names, also of files added by hand, get -2, -3, ..."""
    stem = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")[:40] or "file"
    name, n = f"{stem}{path.suffix.lower()}", 2
    while index[name]["original"] != str(path) if name in index else (target / name).exists():
        name, n = f"{stem}-{n}{path.suffix.lower()}", n + 1
    return name


def examine(path):
    """(entry for index.json, [(label, picture)] for the overview), or None if the file cannot be used."""
    kind = path.suffix.lower()
    if kind in SOUNDS:
        return dict(kind="sound"), []
    if kind in PICTURES:
        try:
            picture = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except OSError:
            return None
        return dict(kind="picture", width=picture.width, height=picture.height), [(f"{picture.width}x{picture.height}", picture)]
    seconds, first = clip_seconds(path), frame(path, 0)
    if not seconds or not first:
        return None
    moments = [seconds * share for share in (0.1, 0.5, 0.9)]
    shots = [(f"{t:.1f} of {seconds:.1f} s", shot) for t in moments if (shot := frame(path, t))]
    return dict(kind="clip", width=first.width, height=first.height, seconds=round(seconds, 1)), shots


def overview(tiles, target):
    for old in target.glob("overview-*.png"):
        old.unlink()
    for start in range(0, len(tiles), PER_SHEET):
        part = tiles[start:start + PER_SHEET]
        sheet = Image.new("RGB", (COLUMNS * CELL_W, -(-len(part) // COLUMNS) * CELL_H), "#222222")
        for i, (label, picture) in enumerate(part):
            picture.thumbnail((CELL_W - 10, CELL_H - LABEL_H - 9))
            x, y = i % COLUMNS * CELL_W, i // COLUMNS * CELL_H
            sheet.paste(picture, (x + (CELL_W - picture.width) // 2, y + LABEL_H))
            ImageDraw.Draw(sheet).text((x + 6, y + 6), label[:46], fill="white", font_size=18)
        name = target / f"overview-{start // PER_SHEET + 1}.png"
        sheet.save(name)
        print("Overview:", name)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    parser.add_argument("folder")
    args = parser.parse_args()
    project, _ = load_project(args.project)
    source, target = Path(args.folder).expanduser().resolve(), project / "assets"
    if not source.is_dir():
        parser.error(f"{source} is not a folder")
    if source == target or target in source.parents:
        parser.error("this is the project's own assets folder; give the folder with the originals")
    target.mkdir(exist_ok=True)
    index = read_json(target / "index.json") if (target / "index.json").exists() else {}

    tiles, texts, skipped = [], [], []
    for path in sorted(source.rglob("*")):
        hidden = any(part.startswith(".") for part in path.relative_to(source).parts)
        if not path.is_file() or hidden or project in path.parents:
            continue
        if path.suffix.lower() in TEXTS:
            texts.append(path)
            continue
        result = examine(path) if path.suffix.lower() in PICTURES | CLIPS | SOUNDS else None
        if not result:
            skipped.append(path)
            continue
        entry, shots = result
        name = plain_name(path, index, target)
        shutil.copyfile(path, target / name)
        index[name] = dict(original=str(path), **entry)
        tiles += [(f"{name}  {label}", shot) for label, shot in shots]
        size = f"  {entry['width']}x{entry['height']}" if "width" in entry else ""
        length = f"  {entry['seconds']} s" if "seconds" in entry else ""
        print(f"{entry['kind']:8} assets/{name}{size}{length}  <- {path.relative_to(source)}")

    write_json(target / "index.json", index)
    if tiles:
        overview(tiles, target)
    for path in texts:
        print("Text, maybe the source:", path)
    for path in skipped:
        print("SKIPPED, convert it or tell the user:", path)
    if not index:
        print("No pictures, clips or sounds found")


if __name__ == "__main__":
    main()
