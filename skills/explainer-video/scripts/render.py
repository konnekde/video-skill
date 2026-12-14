"""Draws the film.

render.py <project> --stills auto            contact sheets (end of each sentence) and layout check
render.py <project> --stills 3,12.5,27       stills at chosen seconds
render.py <project> --out talk               talk_landscape.mp4 and talk_portrait.mp4; never overwrites
Both formats are drawn unless --format names one. Add --sample for the sample built with mix_audio.py --sample N.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from common import FFMPEG, build_dir, load_project, read_json
from platforms import FORMATS


def shoot(job):
    """Draws the given moments in one browser. Returns layout findings."""
    folder, timings, frames, target, inspect = job
    errors, findings = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None,
                                    args=["--allow-file-access-from-files"])
        page = browser.new_page(viewport=dict(width=timings["width"], height=timings["height"]))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto((folder / "film.html").as_uri())
        clips = folder / "build/clips/index.json"
        page.evaluate("c => { window.CLIPS = c }", read_json(clips) if clips.exists() else {})
        page.evaluate("z => init(z)", timings)
        for n, t in frames:
            page.evaluate("t => draw(t)", t)
            if inspect:
                findings += [(t, f) for f in page.evaluate("t => inspect(t)", t)]
            if target:
                page.screenshot(path=f"{target}/{n:06d}.jpg", type="jpeg", quality=96)
        browser.close()
    if errors:
        raise RuntimeError("; ".join(errors))
    return findings


def stills(folder, timings, build, choice):
    if choice == "auto":  # shortly before the end of each sentence its picture is complete
        times = [max(s["start"], s["end"] - 0.25) for scene in timings["scenes"] for s in scene["sentences"]]
        times.append(timings["duration"] - 1.6)
    else:
        times = [float(x) for x in choice.split(",")]
    target = build / "stills"
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir()
    shoot((folder, timings, list(enumerate(times)), target, False))

    files = sorted(target.glob("*.jpg"))
    columns, width = (3, 640) if timings["width"] > timings["height"] else (6, 320)
    height = round(width * timings["height"] / timings["width"])
    for page in range(0, len(files), 12):
        part = files[page:page + 12]
        sheet = Image.new("RGB", (columns * (width + 8), -(-len(part) // columns) * (height + 8)), "white")
        for i, file in enumerate(part):
            x, y = i % columns * (width + 8), i // columns * (height + 8)
            sheet.paste(Image.open(file).resize((width, height)), (x, y))
            ImageDraw.Draw(sheet).text((x + 6, y + 4), f"{times[page + i]:.1f} s", fill="red", font_size=22)
        name = target / f"sheet-{page // 12 + 1}.png"
        sheet.save(name)
        print("Contact sheet:", name)


def check_layout(folder, timings, workers):
    times = [(i, i / 4) for i in range(int(timings["duration"] * 4))]  # four looks per second
    with ProcessPoolExecutor(workers) as pool:
        found = sum(pool.map(shoot, [(folder, timings, times[i::workers], None, True) for i in range(workers)]), [])
    spans = {}
    for t, finding in sorted(found):
        spans.setdefault(finding, []).append(t)
    spans = {f: at for f, at in spans.items() if len(at) > 1}  # a single hit is just a quick change of text
    for finding, at in spans.items():
        print(f"LAYOUT {at[0]:.2f}-{at[-1]:.2f} s  {finding}")
    print(f"Layout check: {len(spans)} finding(s)")


def video(folder, timings, build, out, workers):
    fps = timings["fps"]
    count = round(timings["duration"] * fps)
    frames = [(i, i / fps) for i in range(count)]
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        with ProcessPoolExecutor(workers) as pool:
            list(pool.map(shoot, [(folder, timings, frames[i::workers], tmp, False) for i in range(workers)]))
        if len(list(Path(tmp).glob("*.jpg"))) != count:
            raise SystemExit("Some frames are missing; nothing was written")
        subprocess.run([
            FFMPEG, "-n", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/%06d.jpg",
            "-i", str(build / "audio.wav"), "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000",
            "-c:v", "libx264", "-crf", "18", "-preset", "slow",
            # Screenshots are full-range; players expect limited range and would show washed-out colours.
            "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-color_range", "tv",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(out)], check=True)
    print("Video:", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--format", choices=FORMATS)
    parser.add_argument("--stills")
    parser.add_argument("--out")
    parser.add_argument("--workers", type=int, default=max(1, min(14, (os.cpu_count() or 4) - 2)))
    args = parser.parse_args()
    if bool(args.stills) == bool(args.out):
        parser.error("give either --stills or --out")
    project, _ = load_project(args.project)
    jobs = []
    for form in [args.format] if args.format else FORMATS:
        build = build_dir(project, args.sample, form)
        if not (build / "timings.json").exists():
            sys.exit(f"No timings for {form}: run mix_audio.py first" + (" with --sample N" if args.sample else ""))
        out = (project / f"{(args.out or '').removesuffix('.mp4')}_{form}.mp4").resolve()
        if args.out and out.exists():
            sys.exit(f"{out} exists; choose a new name so the earlier version is kept")
        jobs.append((build, read_json(build / "timings.json"), out))
    for build, data, out in jobs:
        print(f"== {data['format']}, {data['width']}x{data['height']}", flush=True)
        if args.stills:
            stills(project, data, build, args.stills)
            check_layout(project, data, min(args.workers, 6))
        else:
            video(project, data, build, out, args.workers)
