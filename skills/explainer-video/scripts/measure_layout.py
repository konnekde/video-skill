"""Measures the layout of both versions and finds what a viewer would stumble over.

measure_layout.py <project> [--sample] [--format portrait] [--platforms tiktok,youtube]

  outside     text leaves the picture or lies where a platform shows buttons or captions (with pixels and platform)
  overlap     text lies on other text
  edge        text runs over the edge of a picture
  covered     something is in front of the text
  contrast    text is hard to read against what is really behind it at that moment
  small       text is too small for a phone
  short       text disappears before it can be read
  empty       nothing is visible while the narrator speaks

Writes layout/report.json and one marked picture per finding to build/<full|sample>/<format>/. Exit code 1 if there are findings.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from common import build_dir, load_project, read_json, write_json
from platforms import DATA, FORMATS, safe_area

STEP = 0.25          # seconds between two looks
MIN_CONTRAST = 3.0   # WCAG value for large text
MIN_SIZE = 34        # pixels at 1080 pixels picture width or height
WORDS_PER_SECOND = 3.5


def fingerprint(folder, build):
    """Changes whenever something changes that can move the layout."""
    digest = hashlib.sha256()
    for path in [build / "timings.json", *(folder / n for n in ("scenes.js", "stage.js", "film.html", "fonts/fonts.css"))]:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def open_film(playwright, folder, timings):
    browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None,
                                         args=["--allow-file-access-from-files"])
    page = browser.new_page(viewport=dict(width=timings["width"], height=timings["height"]))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((folder / "film.html").as_uri())
    clips = folder / "build/clips/index.json"
    page.evaluate("c => { window.CLIPS = c }", read_json(clips) if clips.exists() else {})
    page.evaluate("z => init(z)", timings)
    if errors:
        raise RuntimeError("; ".join(errors))
    return browser, page


def luminance(rgb):
    c = np.asarray(rgb, dtype=float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c @ np.array([0.2126, 0.7152, 0.0722])


def contrasts(page, t):
    """Compares each visible piece of text with the pixels behind it, the text itself being hidden."""
    pieces = page.evaluate("t => textPieces(t)", t)
    if not pieces:
        return []
    page.evaluate("document.body.classList.add('no-ink')")
    picture = np.asarray(Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB"))
    page.evaluate("document.body.classList.remove('no-ink')")
    found = []
    for piece in pieces:
        x, y, right, bottom = (max(0, round(v)) for v in piece["box"])
        behind = picture[y:bottom:2, x:right:2]
        if not behind.size:
            continue
        ink, ground = luminance(piece["color"]), luminance(behind.reshape(-1, 3))
        ratio = (np.maximum(ink, ground) + 0.05) / (np.minimum(ink, ground) + 0.05)
        worst = float(np.percentile(ratio, 15))  # a word is lost when a sixth of it is lost
        if worst < MIN_CONTRAST:
            found.append(dict(kind="contrast", text=piece["text"], box=piece["box"], value=round(worst, 1)))
    return found


def look(job):
    folder, timings, times = job
    found = []
    with sync_playwright() as p:
        browser, page = open_film(p, folder, timings)
        for t in times:
            page.evaluate("t => draw(t)", t)
            for item in page.evaluate("t => inspect(t)", t) + contrasts(page, t):
                found.append(dict(item, t=t))
        browser.close()
    return found


def margins(box, area):
    """How far a box sticks out of an area, per side."""
    left, top, right, bottom = box
    out = {"left": area["x"] - left, "top": area["y"] - top,
           "right": right - area["x"] - area["w"], "bottom": bottom - area["y"] - area["h"]}
    return {side: round(v) for side, v in out.items() if v > 2}


def outside_text(box, timings, platforms):
    """Names the platforms whose buttons or captions would cover the text."""
    form, parts = timings["format"], []
    for name in platforms:
        if DATA[name][form].get("safe") and (over := margins(box, safe_area([name], form))):
            parts.append(f"{DATA[name][form]['name']} " + ", ".join(f"{v} px {side}" for side, v in over.items()))
    if not parts:
        parts = ["margin " + ", ".join(f"{v} px {side}" for side, v in margins(box, timings["safe"]).items())]
    return "; ".join(parts)


def describe(f, timings, platforms):
    name = f'"{f.get("text", "")}"'
    if f["kind"] == "outside":
        return f"{name} sticks out: {outside_text(f['box'], timings, platforms)}"
    return {
        "overlap": f'{name} overlaps "{f.get("other")}"',
        "edge": f"{name} runs over the edge of a picture",
        "covered": f"{name} is covered by something in front of it",
        "contrast": f"{name} is hard to read, contrast {f.get('value')} (at least {MIN_CONTRAST})",
        "small": f"{name} is only {f.get('value')} px high (at least {MIN_SIZE})",
        "short": f"{name} is shown for {f.get('value')} s, needs about {f.get('other')} s",
        "empty": "nothing is visible while the narrator speaks",
    }[f["kind"]]


def group(found):
    """One entry per problem with its time span; a single hit is just a quick change of text."""
    spans = {}
    for f in found:
        spans.setdefault((f["scene"], f["kind"], f.get("text"), f.get("other")), []).append(f)
    result = []
    for hits in spans.values():
        if len(hits) < 2 and hits[0]["kind"] != "short":
            continue
        times = sorted(h["t"] for h in hits)
        if hits[0]["kind"] == "outside":   # the moment at which it sticks out most
            worst = max(hits, key=lambda h: sum(abs(v) for v in h["over"]))
        elif hits[0]["kind"] == "contrast":
            worst = min(hits, key=lambda h: h["value"])
        else:
            worst = hits[len(hits) // 2]
        result.append(dict(worst, first=times[0], last=times[-1]))
    return sorted(result, key=lambda f: f["first"])


def mark(folder, timings, findings, target):
    with sync_playwright() as p:
        browser, page = open_film(p, folder, timings)
        safe = timings["safe"]
        for n, f in enumerate(findings, 1):
            page.evaluate("t => draw(t)", f["t"])
            picture = Image.open(io.BytesIO(page.screenshot(type="png"))).convert("RGB")
            pen = ImageDraw.Draw(picture)
            pen.rectangle((safe["x"], safe["y"], safe["x"] + safe["w"], safe["y"] + safe["h"]), outline="#00e0ff", width=3)
            if f.get("box"):
                x, y, right, bottom = f["box"]
                pen.rectangle((min(x, right) - 6, min(y, bottom) - 6, right + 6, bottom + 6), outline="red", width=6)
            pen.text((20, 20), f"{n}: {f['kind']}  {f['t']:.2f} s", fill="red", font_size=40)
            picture.thumbnail((900, 900))
            f["picture"] = f"{n:02d}-{f['scene']}-{f['kind']}.png"
            picture.save(target / f["picture"])
        browser.close()


def measure(folder, timings, build, platforms, workers):
    """Measures one version, prints and stores the findings, returns their number."""
    timings = dict(timings, safe=safe_area(platforms, timings["format"]))
    times = [i * STEP for i in range(int(timings["duration"] / STEP))]
    with ProcessPoolExecutor(workers) as pool:
        found = sum(pool.map(look, [(folder, timings, times[i::workers]) for i in range(workers)]), [])
    scene_of = {t: next((s["id"] for s in reversed(timings["scenes"]) if t >= s["start"] - 0.7), timings["scenes"][0]["id"])
                for t in times}
    for f in found:
        f.setdefault("scene", scene_of[f["t"]])
    with sync_playwright() as p:
        browser, page = open_film(p, folder, timings)
        found += page.evaluate("rate => shortTexts(rate)", WORDS_PER_SECOND)
        browser.close()

    findings = group(found)
    target = build / "layout"
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir()
    if findings:
        mark(folder, timings, findings, target)
    for n, f in enumerate(findings, 1):
        f["message"] = describe(f, timings, platforms)
        print(f"LAYOUT {n:2} {f['first']:.2f}-{f['last']:.2f} s  {f['scene']}  {f['kind']}: {f['message']}")
    write_json(target / "report.json", dict(format=timings["format"], platforms=platforms, safe=timings["safe"],
                                            fingerprint=fingerprint(folder, build), findings=findings))
    print(f"Layout check {timings['format']}: {len(findings)} finding(s)" + (f", marked pictures in {target}" if findings else ""))
    return len(findings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--format", choices=FORMATS)
    parser.add_argument("--platforms", help="measure for these platforms instead of those in project.json")
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 2)))
    args = parser.parse_args()
    project, config = load_project(args.project)
    chosen = args.platforms.lower().split(",") if args.platforms else config["platforms"]
    if set(chosen) - set(DATA):
        parser.error(f"--platforms: choose from {', '.join(DATA)}")
    total = 0
    for form in [args.format] if args.format else FORMATS:
        place = build_dir(project, args.sample, form)
        if not (place / "timings.json").exists():
            sys.exit(f"No timings for {form}: run mix_audio.py first" + (" with --sample N" if args.sample else ""))
        total += measure(project, json.loads((place / "timings.json").read_text(encoding="utf-8")), place, chosen, args.workers)
    sys.exit(bool(total))
