"""Picks the best take per scene, measures word times, adds music.  mix_audio.py <project> [--sample N] [--take s03=101]

Writes audio.wav, timings.json (drives the animation) and subtitles.srt to build/<full|sample>/<landscape|portrait>/.
"""
import argparse
import difflib
import wave

import numpy as np

import music
from common import (build_dir, decode_audio, differences, load_project, load_scenes, load_takes, normalise, recognise,
                    recogniser, write_json)
from platforms import FORMATS, print_verdicts, safe_area

RATE = 24000
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("project")
parser.add_argument("--sample", type=int, default=0)
parser.add_argument("--take", action="append", default=[], help="force a take, e.g. --take s03=101 for s03_101.wav")
args = parser.parse_args()


def measure(words, sentences):
    """Match score and, per sentence, the times of its words. Words the recogniser missed are interpolated."""
    heard = "".join(normalise(w.word) for w in words)
    owner = [w for w in words for _ in normalise(w.word)]
    script = "".join(normalise(s["say"]) for s in sentences)
    matcher = difflib.SequenceMatcher(None, script, heard, autojunk=False)
    position = {a + i: b + i for a, b, size in matcher.get_matching_blocks() for i in range(size)}
    if not position:
        return 0.0, None
    known = sorted(position)
    starts = np.interp(range(len(script)), known, [owner[position[k]].start for k in known])
    ends = np.interp(range(len(script)), known, [owner[position[k]].end for k in known])
    result, offset = [], 0
    for sentence in sentences:
        length = max(1, len(normalise(sentence["say"])))
        begin, finish = starts[offset], ends[offset + length - 1]
        tokens = [t for t in sentence["text"].split() if normalise(t)]
        if sentence["say"] == sentence["text"]:
            spots, o = [], offset
            for token in tokens:
                spots.append(starts[o])
                o += len(normalise(token))
        else:  # spoken form differs from the shown text: spread the shown words by length
            sizes = np.cumsum([0] + [len(normalise(t)) for t in tokens])
            spots = begin + (finish - begin) * sizes[:-1] / max(1, sizes[-1])
        result.append((float(begin), float(finish), [(t, float(s)) for t, s in zip(tokens, spots)]))
        offset += length
    return matcher.ratio(), result


folder, config = load_project(args.project)
scenes = load_scenes(folder, args.sample)
index = load_takes(folder)
forced = dict(item.split("=") for item in args.take)
pace = config["pace"]
count_words = config["language"] not in ("Chinese", "Japanese")  # no spaces, so words per minute means nothing
model = recogniser()
chosen = []
for scene in scenes:
    if scene["id"] not in index:
        raise SystemExit(f"{scene['id']} has no takes: {'call record_scenes' if config['voice_engine'] == 'mistral' else 'run speak.py'}")
    candidates = []
    for name in index[scene["id"]]["files"]:
        path = folder / "takes" / name
        words = recognise(model, path, config["language"])
        score, times = measure(words, scene["sentences"])
        unlike = differences(" ".join(s["say"] for s in scene["sentences"]), "".join(w.word for w in words))
        seconds = len(decode_audio(path, RATE)) / RATE
        wpm = sum(len(s["say"].split()) for s in scene["sentences"]) / seconds * 60 if count_words else pace["target"]
        print(f"{name}  match {score:.2f}  {wpm:.0f} words/min" + (f"  heard differently: {'; '.join(unlike)}" if unlike else ""))
        if times and (scene["id"] not in forced or path.stem == f"{scene['id']}_{forced[scene['id']]}"):
            candidates.append((round(score, 2), -abs(wpm - pace["target"]), wpm, path, times))
    if not candidates:
        raise SystemExit(f"{scene['id']}: no usable take; record more: " + (
            f"record_scenes with only=[\"{scene['id']}\"] and force=true" if config["voice_engine"] == "mistral"
            else f"speak.py --only {scene['id']} --force --seed 200"))
    score, _, wpm, path, times = max(candidates, key=lambda c: c[:2])
    tempo = float(np.clip(pace["max"] / wpm, 0.88, 1))  # slow down rushed takes; below 0.88 it becomes audible
    print(f"  -> {path.name}, tempo {tempo:.2f}" + ("   CHECK: low match, listen to it" if score < 0.9 else ""))
    chosen.append((scene, path, times, tempo))


def assemble(form):
    """Writes sound, timings and subtitles of one format. project.json > adjust can shorten it."""
    adjust = config.get("adjust", {}).get(form, {})
    intro, gap, outro = (adjust.get(k, config[k]) for k in ("intro", "gap", "outro"))
    clock, parts, timeline = intro, [], []
    for scene, path, times, tempo in chosen:
        if scene["id"] in adjust.get("skip", []):
            continue
        speed = tempo * adjust.get("speed", 1)
        audio = decode_audio(path, RATE, speed)
        loud = np.flatnonzero(abs(audio) > 0.01)
        first = max(0, loud[0] - 480)
        audio = audio[first:loud[-1] + 2400].copy()
        audio[-1200:] *= np.linspace(1, 0, 1200)
        audio *= 0.12 / np.sqrt(np.mean(audio[abs(audio) > 0.02] ** 2))  # same loudness in every scene
        length = len(audio) / RATE

        def place(x):
            return round(min(clock + length, max(clock, clock + x / speed - first / RATE)), 3)

        timeline.append(dict(id=scene["id"], title=scene["title"], start=round(clock, 3), end=round(clock + length, 3),
                             sentences=[dict(text=s["text"], start=place(b), end=place(e),
                                             words=[dict(text=w, start=place(x)) for w, x in words])
                                        for s, (b, e, words) in zip(scene["sentences"], times)]))
        parts.append((clock, audio))
        clock += length + gap
    total = clock - gap + outro

    voice = np.zeros(int(total * RATE))
    for start, audio in parts:
        i = int(start * RATE)
        voice[i:i + len(audio)] += audio
    voice = np.tanh(voice * 1.1) * 0.8
    mix = voice + music.bed(config["music"], folder, voice, timeline, RATE)
    mix *= np.clip((total - np.arange(len(mix)) / RATE) / 1.5, 0, 1)

    out = build_dir(folder, args.sample, form)
    with wave.open(str(out / "audio.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    width, height = FORMATS[form]
    write_json(out / "timings.json", dict(duration=round(total, 3), format=form, width=width, height=height,
                                          fps=config["fps"], safe=safe_area(config["platforms"], form), scenes=timeline))
    sentences = [s for scene in timeline for s in scene["sentences"]]
    (out / "subtitles.srt").write_text("\n".join(
        f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text']}\n" for i, s in enumerate(sentences, 1)),
        encoding="utf-8")
    print(f"\n{form}: {total:.1f} s -> {out}")
    if not args.sample:
        print_verdicts(config["platforms"], form, total)
    return sentences


def stamp(x):
    ms = round(x * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


for form in FORMATS:
    sentences = assemble(form)
print("\nSentences (portrait):")
for s in sentences:
    print(f"{s['start']:7.2f} {s['end']:7.2f}  {s['text']}")
