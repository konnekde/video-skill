"""Quiet background music that steps back while the narrator speaks.

Styles: "none", "pad" (soft sustained chords), "clave" (Latin 3-2 rhythm with bass), or a path to an audio file.
"""
import numpy as np

from common import decode_audio


def pad(n, rate):
    out = np.zeros(n)
    for start in range(0, n, 8 * rate):
        chord = [(110, 164.8, 220, 277.2), (92.5, 138.6, 185, 277.2), (73.4, 146.8, 220, 293.7), (82.4, 123.5, 207.7, 246.9)]
        size = min(10 * rate, n - start)  # 2 s overlap makes the chords melt into each other
        x = np.arange(size) / rate
        fade = np.clip(x / 2, 0, 1) * np.clip((10 - x) / 2, 0, 1)
        out[start:start + size] += sum(np.sin(2 * np.pi * f * x) for f in chord[start // (8 * rate) % 4]) * fade * 0.018
    return out


def clave(n, rate):
    out = np.zeros(n + 10 * rate)
    x = np.arange(int(0.35 * rate)) / rate
    beat = 60 / 176

    def add(at, tone):
        i = int(at * rate)
        out[i:i + len(tone)] += tone[:max(0, len(out) - i)]

    # Low pitch and a soft attack: a realistic clave at 2500 Hz is shrill under speech.
    wood = (np.sin(2 * np.pi * 520 * x) + 0.25 * np.sin(2 * np.pi * 810 * x) * np.exp(-x * 40))
    wood *= 0.05 * np.exp(-x * 38) * (1 - np.exp(-x * 450))
    bar = 0.0
    while bar < n / rate - 1.2:
        for i in (0, 1.5, 3, 5, 6):
            add(bar + i * beat, wood)
        for i, f, gain in ((3, 98, 0.15), (7, 82, 0.18), (7.5, 82, 0.11)):
            add(bar + i * beat, gain * np.sin(2 * np.pi * (f * x + 8 * np.exp(-x * 30) / 30)) * np.exp(-x * 11))
        bar += 8 * beat
    return out[:n]


def bed(settings, folder, voice, timeline, rate):
    style, n = settings["style"], len(voice)
    if style == "none":
        return np.zeros(n)
    if style in ("pad", "clave"):
        tone = (pad if style == "pad" else clave)(n, rate)
    else:
        source = decode_audio(folder / style, rate)
        tone = np.resize(source, n) * 0.05 / max(1e-6, np.sqrt(np.mean(source ** 2)))
    kernel = np.ones(int(0.4 * rate)) / int(0.4 * rate)
    speaking = np.clip(np.convolve((abs(voice) > 0.02).astype(float), kernel, "same") * 2, 0, 1)
    level = 1 - 0.6 * speaking
    if len(timeline) > 3:  # in a long talk the music is a frame: full at the start and end, faint in between
        a, b = timeline[2]["end"], timeline[-1]["start"]
        level *= np.interp(np.arange(n) / rate, [0, a, a + 4, max(a + 4, b - 2), max(a + 8, b + 2)], [1, 1, 0.3, 0.3, 1])
    return tone * level * settings.get("gain", 1.0)
