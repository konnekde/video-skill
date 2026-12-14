"""Checks the finished video.  check_video.py <project> <video> [--sample]

Compares what is actually spoken in the file with the script, and looks for black gaps, silence and bad levels.
"""
import argparse
import difflib
import re
import subprocess

from common import FFMPEG, build_dir, differences, load_project, load_scenes, normalise, read_json, recognise, recogniser

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project")
parser.add_argument("video")
parser.add_argument("--sample", action="store_true")
args = parser.parse_args()

folder, config = load_project(args.project)
video = folder / args.video
timings_file = build_dir(folder, args.sample) / "timings.json"
if not timings_file.exists():
    raise SystemExit(f"{timings_file} is missing. Add --sample for a sample, leave it out for the full video.")
timings = read_json(timings_file)
log = subprocess.run([FFMPEG, "-hide_banner", "-i", str(video), "-vf", "blackdetect=d=0.4:pix_th=0.05",
                      "-af", "volumedetect,silencedetect=n=-45dB:d=2.5", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
problems = 0


def report(ok, text):
    global problems
    problems += not ok
    print("ok   " if ok else "CHECK", text)


h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", log).groups()
duration = int(h) * 3600 + int(m) * 60 + float(s)
report(abs(duration - timings["duration"]) < 0.5, f"duration {duration:.1f} s, expected {timings['duration']:.1f} s")
size = re.search(r"Video: .*?, (\d+x\d+)", log)[1]
report(size == f"{config['width']}x{config['height']}", f"picture size {size}")
peak, mean = (float(re.search(rf"{k}_volume: (-?[\d.]+) dB", log)[1]) for k in ("max", "mean"))
report(-6 < peak < -0.1 and -26 < mean < -12, f"level: mean {mean} dB, peak {peak} dB")
black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
report(not black, f"black passages: {black or 'none'}")
end_of_speech = timings["scenes"][-1]["end"]
silent = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log) if float(x) < end_of_speech - 0.5]
report(not silent, f"silence over 2.5 s during the talk: {silent or 'none'}")

words = recognise(recogniser(), video, config["language"])
for scene, timing in zip(load_scenes(folder), timings["scenes"]):
    said = " ".join(x["say"] for x in scene["sentences"])
    heard = "".join(w.word for w in words if timing["start"] - 0.4 <= (w.start + w.end) / 2 <= timing["end"] + 0.4).strip()
    score = difflib.SequenceMatcher(None, normalise(said), normalise(heard), autojunk=False).ratio()
    unlike = differences(said, heard) if config["language"] not in ("Chinese", "Japanese") else []
    report(score > 0.9, f"{scene['id']} spoken text matches {score:.0%}")
    for passage in unlike:
        print(f"      LISTEN around {timing['start']:.0f}-{timing['end']:.0f} s: {passage}")
print(f"{problems} point(s) to check")
raise SystemExit(bool(problems))
