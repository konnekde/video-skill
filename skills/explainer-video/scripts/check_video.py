"""Checks the finished videos.  check_video.py <project> <name> [--sample] [--format portrait]

Compares what is actually spoken in the files with the script, looks for black gaps, silence and bad levels,
and compares length and size with the limits of the chosen platforms. <name> is the name given to render.py --out.
"""
import argparse
import difflib
import re
import subprocess

from common import FFMPEG, build_dir, differences, load_project, load_scenes, normalise, read_json, recognise, recogniser
from measure_layout import fingerprint
from platforms import CHECKED, FORMATS, print_verdicts

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project")
parser.add_argument("video")
parser.add_argument("--sample", action="store_true")
parser.add_argument("--format", choices=FORMATS)
args = parser.parse_args()

folder, config = load_project(args.project)
problems = 0


def report(ok, text):
    global problems
    problems += not ok
    print("ok   " if ok else "CHECK", text)


def check(video, timings, model):
    global problems
    log = subprocess.run([FFMPEG, "-hide_banner", "-i", str(video), "-vf", "blackdetect=d=0.4:pix_th=0.05",
                          "-af", "volumedetect,silencedetect=n=-45dB:d=2.5", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log).groups()
    duration = int(h) * 3600 + int(m) * 60 + float(s)
    report(abs(duration - timings["duration"]) < 0.5, f"duration {duration:.1f} s, expected {timings['duration']:.1f} s")
    size = re.search(r"Video: .*?, (\d+x\d+)", log)[1]
    report(size == f"{timings['width']}x{timings['height']}", f"picture size {size}")
    peak, mean = (float(re.search(rf"{k}_volume: (-?[\d.]+) dB", log)[1]) for k in ("max", "mean"))
    report(-6 < peak < -0.1 and -26 < mean < -12, f"level: mean {mean} dB, peak {peak} dB")
    black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    report(not black, f"black passages: {black or 'none'}")
    end_of_speech = timings["scenes"][-1]["end"]
    silent = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log) if float(x) < end_of_speech - 0.5]
    report(not silent, f"silence over 2.5 s during the talk: {silent or 'none'}")

    words = recognise(model, video, config["language"])
    script = {scene["id"]: scene for scene in load_scenes(folder)}
    for timing in timings["scenes"]:
        said = " ".join(x["say"] for x in script[timing["id"]]["sentences"])
        heard = "".join(w.word for w in words
                        if timing["start"] - 0.4 <= (w.start + w.end) / 2 <= timing["end"] + 0.4).strip()
        score = difflib.SequenceMatcher(None, normalise(said), normalise(heard), autojunk=False).ratio()
        report(score > 0.9, f"{timing['id']} spoken text matches {score:.0%}")
        for passage in differences(said, heard) if config["language"] not in ("Chinese", "Japanese") else []:
            print(f"      LISTEN around {timing['start']:.0f}-{timing['end']:.0f} s: {passage}")
    build = build_dir(folder, args.sample, timings["format"])
    report_file = build / "layout/report.json"
    layout = read_json(report_file) if report_file.exists() else None
    if not layout or layout["fingerprint"] != fingerprint(folder, build) or layout["platforms"] != config["platforms"]:
        report(False, "layout was not measured since the last change: run measure_layout.py")
    else:
        report(not layout["findings"], f"layout: {len(layout['findings'])} finding(s)")
    megabytes = video.stat().st_size / 1e6
    print(f"Platform limits, {duration:.0f} s and {megabytes:.0f} MB (last checked {CHECKED}):")
    problems += print_verdicts(config["platforms"], timings["format"], duration, megabytes)


jobs = []
for form in [args.format] if args.format else FORMATS:
    video = folder / f"{args.video.removesuffix('.mp4')}_{form}.mp4"
    timings = build_dir(folder, args.sample, form) / "timings.json"
    if not video.exists():
        raise SystemExit(f"{video} is missing. Give the name used with render.py --out, e.g. talk")
    if not timings.exists():
        raise SystemExit(f"{timings} is missing. Add --sample for a sample, leave it out for the full video.")
    jobs.append((video, read_json(timings)))
model = recogniser()
for video, timings in jobs:
    print("==", video.name)
    check(video, timings, model)
missing = [label for label, value in (("source.text", config["source"]["text"]), ("source.licence", config["source"]["licence"]),
                                      ("video_licence", config["video_licence"])) if not value]
report(not missing, f"licences recorded in project.json: {'missing ' + ', '.join(missing) + ' - ask the user' if missing else 'yes'}")
print(f"{problems} point(s) to check")
raise SystemExit(bool(problems))
