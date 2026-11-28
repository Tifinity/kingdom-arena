#!/usr/bin/env python3
"""Render 长夜回声, an original looping theme for the undead faction."""

import argparse
import subprocess
from pathlib import Path

import numpy as np

from render_main_menu_music import RATE, attack, frequency, release, time_axis

BPM = 64
BEAT = 60 / BPM
TITLE = "长夜回声"
OUTPUT = Path(__file__).resolve().parents[1] / "assets/audio/music/faction_undead.ogg"

# The low note is the pedal. The rest of each voicing belongs to the distant organ.
VOICINGS = {
    "Em": ("E2", "B2", "G3", "F#4"),
    "C": ("C2", "G2", "E3", "B3"),
    "Am": ("A2", "E3", "C4", "B4"),
    "B7": ("B2", "F#3", "A3", "D#4"),
    "G": ("G2", "D3", "B3", "A4"),
    "D": ("D2", "A2", "F#3", "E4"),
    "F#m7b5": ("F#2", "C3", "E3", "A3"),
}
# Note:duration in beats. The rests let the room answer the melody.
SCORE = (
    ("Em",    "-:1 B4:.5 E5:1 G5:1.5"),
    ("C",     "F#5:.5 E5:1 B4:1 -:1.5"),
    ("Am",    "-:.5 C5:.5 A4:1 E5:2"),
    ("B7",    "D#5:1 F#4:1 B4:1 -:1"),
    ("Em",    "G4:1 B4:1 E5:1 F#5:1"),
    ("C",     "G5:1 E5:1 D5:.5 B4:1.5"),
    ("Am",    "C5:1.5 A4:1 B4:.5 C5:1"),
    ("B7",    "D#5:1.5 B4:.5 A4:1 -:1"),
    ("G",     "B4:1 D5:1 G5:2"),
    ("D",     "F#5:1 E5:.5 D5:.5 A4:2"),
    ("C",     "-:.5 B4:.5 E5:1 G5:1 B5:1"),
    ("B7",    "A5:1 F#5:1 D#5:1 -:1"),
    ("Em",    "-:1 B4:.5 E5:1 G5:1.5"),
    ("C",     "F#5:.5 E5:1 B4:1 G4:1.5"),
    ("Am",    "A4:1 C5:1 E5:1 B4:1"),
    ("F#m7b5","C5:1 A4:1 F#4:1 -:1"),
    ("Em",    "G4:1 B4:1 E5:2"),
    ("C",     "G5:1.5 E5:1 B4:.5 G4:1"),
    ("Am",    "A4:1 E5:1 C5:1 -:1"),
    ("B7",    "D#5:1 F#4:1 B4:1 -:1"),
)


def organ(note, seconds):
    tail = 0.85
    t = time_axis(seconds + tail)
    p = 2 * np.pi * frequency(note) * t
    tremor = 0.07 * np.sin(2 * np.pi * 3.1 * t)
    signal = (0.78 * np.sin(p) + 0.24 * np.sin(2 * p + tremor)
              + 0.10 * np.sin(p * 2.004 + 0.37) + 0.069 * np.sin(3 * p)
              + 0.027 * np.sin(5 * p))
    return signal * attack(t, 0.41) * release(t, seconds, tail)


def glass(note, seconds):
    tail = 0.58
    t = time_axis(seconds + tail)
    p = 2 * np.pi * frequency(note) * t
    signal = np.sin(p) * np.exp(-1.8 * t)
    signal += 0.23 * np.sin(p * 2.002 + 0.2) * np.exp(-4.1 * t)
    signal += 0.13 * np.sin(p * 2.756) * np.exp(-6.7 * t)
    signal += 0.11 * np.sin(p * 4.003 + 0.5) * np.exp(-12.7 * t)
    return signal * attack(t, 0.026) * release(t, seconds, tail)


def bowed(note, seconds):
    tail = 0.47
    t = time_axis(seconds + tail)
    p = 2 * np.pi * frequency(note) * t + 0.24 * np.sin(2 * np.pi * 4.2 * t)
    tone = (np.sin(p) + 0.49 * np.sin(2 * p + 0.8) + 0.20 * np.sin(3 * p + 0.1)
            + 0.08 * np.sin(4 * p + 1.1))
    return tone * attack(t, 0.24) * release(t, seconds, tail)


def render():
    rng = np.random.default_rng(1234)
    mix = np.zeros((round(len(SCORE) * 4 * BEAT * RATE), 2), dtype=np.float32)

    def add(instrument, note, beat, duration, volume, pan):
        angle = (pan + 1) * np.pi / 4
        signal = instrument(note, duration * BEAT)[:, None] * (np.cos(angle), np.sin(angle)) * volume
        start = round(beat * BEAT * RATE)
        direct = min(len(signal), len(mix) - start)
        mix[start:start + direct] += signal[:direct]
        mix[:len(signal) - direct] += signal[direct:]

    for bar, (chord, measure) in enumerate(SCORE):
        start = 4 * bar
        pedal, *voicing = VOICINGS[chord]
        add(organ, pedal, start, 3.5, 0.073, 0.03)
        add(organ, voicing[0], start + 0.06, 3.24, 0.043, -0.22)
        add(organ, voicing[1], start + 0.29, 3.39, 0.031, 0.27)
        if bar % 4 != 3:
            add(organ, voicing[2], start + 1.10, 2.3, 0.022, 0.43)
        if bar % 4 in (0, 2):
            add(glass, voicing[0], start + 2.58, 0.77, 0.034, 0.43)

        cursor = start
        for token in measure.split():
            note, duration_text = token.split(":")
            duration = float(duration_text)
            if note != "-":
                accent = rng.uniform(0.87, 1.13)
                offset = rng.uniform(0.006, 0.024)
                add(glass, note, cursor + offset, duration * 0.87, accent * 0.098, -0.13)
                if duration >= 1.5 and bar >= 4:
                    add(bowed, note, cursor + 0.22, duration * 0.73, accent * 0.035, 0.24)
            cursor += duration
        if abs(cursor - start - 4) > 0.001:
            raise ValueError(f"Invalid duration in bar {bar + 1}")

    # Soft cross-channel room reflections. Roll keeps the acoustic tail across the seam.
    dry = mix.copy()
    for delay, left, right in (
        (0.032, 0.07, 0.02), (0.058, 0.036, 0.075), (0.092, 0.08, 0.045),
        (0.139, 0.03, 0.064), (0.191, 0.068, 0.035), (0.248, 0.031, 0.050),
        (0.319, 0.055, 0.028), (0.394, 0.021, 0.042), (0.492, 0.035, 0.019),
        (0.602, 0.018, 0.031), (0.747, 0.024, 0.013), (0.921, 0.012, 0.018),
    ):
        mix += np.roll(dry[:, ::-1], round(delay * RATE), axis=0) * (left, right)
    mix -= mix.mean(axis=0)
    return mix * (0.34 / np.max(np.abs(mix)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=OUTPUT)
    path = parser.parse_args().output
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le",
         "-ar", str(RATE), "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis",
         "-q:a", "5", "-metadata", f"title={TITLE}", str(path)],
        input=render().astype("<f4").tobytes(), check=True,
    )


if __name__ == "__main__":
    main()
