"""Limits of the supported platforms. The numbers are in platforms.json, their sources in references/platforms.md."""
import json
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "platforms.json").read_text(encoding="utf-8"))
CHECKED = DATA.pop("checked")
NAMES = list(DATA)
FORMATS = {"landscape": (1920, 1080), "portrait": (1080, 1920)}


def safe_area(platforms, form):
    """Box in pixels that no chosen platform covers with buttons or captions."""
    width, height = FORMATS[form]
    edges = dict(top=0.05, bottom=0.05, left=0.05, right=0.05)
    for name in platforms:
        for edge, share in DATA[name][form].get("safe", {}).items():
            edges[edge] = max(edges[edge], share)
    x, y = round(width * edges["left"]), round(height * edges["top"])
    return dict(x=x, y=y, w=round(width * (1 - edges["right"])) - x, h=round(height * (1 - edges["bottom"])) - y)


def verdicts(platforms, form, seconds, megabytes=0):
    """[(level, text)] for every platform; level is 'ok', 'note' or 'CHECK'."""
    result = []
    for name in platforms:
        rule = DATA[name][form]
        level, remarks = "ok", []
        if seconds > rule.get("advise_seconds", seconds):
            level = "note"
            remarks.append(rule["advise"])
        if megabytes > rule.get("advise_mb", megabytes):
            level = "note"
            remarks.append(f"over {rule['advise_mb']} MB: {rule['advise_mb_why']}")
        if seconds > rule.get("max_seconds", seconds):
            level = "CHECK"
            remarks.append(f"too long, maximum {rule['max_seconds'] / 60:.0f} min")
        if seconds < rule.get("min_seconds", 0):
            level = "CHECK"
            remarks.append(f"too short, minimum {rule['min_seconds']} s")
        if megabytes > rule.get("max_mb", megabytes):
            level = "CHECK"
            remarks.append(f"file too large, maximum {rule['max_mb']} MB")
        result.append((level, f"{rule['name']}" + (f": {'; '.join(remarks)}" if remarks else "")))
    return result


def print_verdicts(platforms, form, seconds, megabytes=0):
    """Prints one line per platform and returns the number of broken limits."""
    lines = verdicts(platforms, form, seconds, megabytes)
    for level, text in lines:
        print(f"{level:5} {text}")
    return sum(level == "CHECK" for level, _ in lines)
