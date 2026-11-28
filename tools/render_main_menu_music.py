#!/usr/bin/env python3
"""Render the original Kingdom Arena menu cue. Requires NumPy and FFmpeg."""

import argparse
import re
import subprocess
from pathlib import Path

import numpy as np


RATE = 48_000
BPM = 76
BEAT = 60 / BPM
TITLE = "暮色王庭"
ROOT = Path(__file__).resolve().parents[1]

# Bass, then a four-note lute voicing. Melody bars below use note:beats and - for rests.
CHORDS = {
    "Dm": ("D2", "D3", "A3", "D4", "F4"),
    "Bbmaj7": ("Bb2", "F3", "A3", "D4", "F4"),
    "F": ("F2", "C3", "A3", "C4", "F4"),
    "F/A": ("A2", "F3", "A3", "C4", "F4"),
    "C/E": ("E2", "C3", "G3", "C4", "E4"),
    "C": ("C3", "E3", "G3", "C4", "D4"),
    "Gm": ("G2", "D3", "G3", "Bb3", "D4"),
    "Dm/F": ("F2", "D3", "A3", "D4", "F4"),
    "Dm/A": ("A2", "D3", "A3", "D4", "F4"),
    "Bb": ("Bb2", "F3", "Bb3", "D4", "F4"),
    "Bb/D": ("D2", "F3", "Bb3", "D4", "F4"),
    "Gm/Bb": ("Bb2", "D3", "G3", "Bb3", "D4"),
    "A": ("A2", "E3", "A3", "C#4", "E4"),
}
SCORE = (
    ("Dm",     "-:.5 A4:.5 D5:1 F5:1"),
    ("Bbmaj7", "E5:.5 D5:1 A4:1.5"),
    ("F",      "C5:1 A4:.5 G4:.5 F4:1"),
    ("C/E",    "G4:1 E4:1 -:1"),
    ("Gm",     "-:.5 G4:.5 Bb4:1 D5:1"),
    ("Dm/F",   "A4:1.5 F4:.5 A4:1"),
    ("Bb",     "Bb4:1 A4:.5 F4:1.5"),
    ("A",      "E4:1.5 -:.5 A4:1"),
    ("Dm",     "D5:1 F5:.5 E5:.5 D5:1"),
    ("Bbmaj7", "A4:1 Bb4:.5 C5:.5 D5:1"),
    ("F/A",    "C5:1.5 A4:.5 F4:1"),
    ("C",      "G4:1.25 E4:.75 -:1"),
    ("Gm",     "Bb4:1 D5:1 G5:1"),
    ("Dm/F",   "F5:1.5 E5:.5 D5:1"),
    ("Bb",     "C5:.5 Bb4:1 F4:1.5"),
    ("A",      "E4:1 A4:1 C#5:.5 -:.5"),
    ("Bb",     "D5:1 F5:1 A5:1"),
    ("F/A",    "G5:.5 F5:1 C5:1.5"),
    ("Gm",     "D5:1 G5:1 F5:1"),
    ("Dm/F",   "E5:.5 D5:1 A4:1.5"),
    ("Gm/Bb",  "-:.5 Bb4:.5 D5:1 G5:1"),
    ("Bb/D",   "F5:1.5 D5:.5 Bb4:1"),
    ("Gm",     "D5:1 Bb4:1 A4:.5 G4:.5"),
    ("A",      "A4:1.5 E5:1 -:.5"),
    ("Dm",     "-:.5 A4:.5 D5:1 F5:1"),
    ("Bbmaj7", "E5:.5 D5:1 A4:1.5"),
    ("F",      "C5:1 A4:1 G4:.5 F4:.5"),
    ("C/E",    "G4:1.5 E4:.75 -:.75"),
    ("Gm",     "Bb4:1 A4:.5 G4:.5 D5:1"),
    ("Dm/A",   "A4:1.5 F4:1 -:.5"),
    ("Bb",     "F4:1 Bb4:.5 D5:1.5"),
    ("A",      "C#5:.5 B4:.5 A4:1 -:1"),
)


def frequency(note):
    pitch, accidental, octave = re.fullmatch(r"([A-G])([#b]?)(\d)", note).groups()
    chromatic = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    midi = (int(octave) + 1) * 12 + chromatic[pitch] + {"": 0, "#": 1, "b": -1}[accidental]
    return 440 * 2 ** ((midi - 69) / 12)


def time_axis(seconds):
    return np.arange(round(RATE * seconds)) / RATE


def attack(t, seconds):
    return np.sin(np.pi / 2 * np.minimum(t / seconds, 1)) ** 2


def release(t, held, tail):
    return np.cos(np.pi / 2 * np.clip((t - held) / tail, 0, 1)) ** 2


def lute(note, held, rng):
    t = time_axis(held + 0.42)
    phase = 2 * np.pi * frequency(note) * t
    string = sum(
        np.sin(phase * harmonic * (1 + 0.00008 * harmonic**2) + rng.uniform(-0.2, 0.2))
        * level * np.exp(-t * damping)
        for harmonic, level, damping in (
            (1, 0.70, 1.9), (2, 0.38, 2.7), (3, 0.28, 4.1),
            (4, 0.096, 5.7), (5, 0.11, 8.0), (7, 0.045, 11.0), (9, 0.025, 15.0),
        )
    )
    pick = np.sin(2 * np.pi * 620 * t) * 0.045 * np.exp(-t * 41)
    return (string + pick) * attack(t, 0.017) * release(t, held, 0.42)


def flute(note, held, rng):
    tail = 0.22
    t = time_axis(held + tail)
    pitch = frequency(note)
    drift = 0.017 * np.exp(-t * 23) * (1 - np.exp(-t * 80))
    vibrato = 0.14 * np.sin(2 * np.pi * rng.uniform(4.3, 4.8) * t) * attack(t, 0.32)
    phase = 2 * np.pi * pitch * t - drift * pitch * 0.09 + vibrato
    breath = rng.normal(0, 1, len(t))
    breath[2:] = (breath[2:] + 2 * breath[1:-1] + breath[:-2]) * 0.25
    tone = (np.sin(phase) + 0.17 * np.sin(phase * 2 + 0.2)
            + 0.064 * np.sin(phase * 3) + 0.024 * np.sin(phase * 4 + 0.6))
    breath *= 0.013 + 0.024 * np.exp(-t * 18)
    shape = 0.86 + 0.1 * np.sin(np.pi * np.minimum(t / max(held, 0.1), 1))
    return (tone * shape + breath) * attack(t, min(0.13, held * 0.3)) * release(t, held, tail)


def bowed_string(note, held, rng):
    tail = 0.52
    t = time_axis(held + tail)
    oscillation = 2 * np.pi * frequency(note) * t
    bend = 0.18 * np.sin(2 * np.pi * rng.uniform(3.6, 4.1) * t + 0.5)
    phase = oscillation + bend * attack(t, 0.35)
    tone = (np.sin(phase) + 0.33 * np.sin(phase * 2 + 0.4)
            + 0.22 * np.sin(phase * 3 + 0.9) + 0.10 * np.sin(phase * 4))
    return tone * attack(t, 0.24) * release(t, held, tail)


def render():
    rng = np.random.default_rng(3971)
    mix = np.zeros((round(len(SCORE) * 3 * BEAT * RATE), 2), dtype=np.float32)

    def play(voice, note, start, length, gain, pan):
        samples = voice(note, length * BEAT, rng) * gain
        position = round(start * BEAT * RATE) % len(mix)
        pan_angle = (pan + 1) * np.pi / 4
        stereo = samples[:, None] * (np.cos(pan_angle), np.sin(pan_angle))
        direct = min(len(stereo), len(mix) - position)
        mix[position:position + direct] += stereo[:direct]
        # Wrap the last notes and room tails into the start of the loop.
        mix[:len(stereo) - direct] += stereo[direct:]

    accompaniment = (
        (0, 0.00, 1.38, 0.092), (2, 0.49, 0.76, 0.066),
        (3, 0.99, 0.94, 0.074), (4, 1.51, 0.78, 0.059),
        (2, 1.99, 0.69, 0.062), (1, 2.48, 0.64, 0.052),
    )
    for bar, (chord, phrase) in enumerate(SCORE):
        notes = CHORDS[chord]
        start = bar * 3
        bridge = 16 <= bar < 24
        play(bowed_string, notes[0], start + 0.02, 2.78, 0.075, 0.13)
        if bar >= 8 and bar % 4 != 3:
            play(bowed_string, notes[1], start + 0.36, 2.24, 0.035, 0.32)
        for index, offset, length, volume in accompaniment:
            shade = 0.83 if bridge else 1.0
            play(lute, notes[index], start + offset + rng.uniform(0, 0.026), length,
                 volume * shade * rng.uniform(0.90, 1.08), -0.35)

        cursor = start
        for event in phrase.split():
            note, beats = event.split(":")
            duration = float(beats)
            if note != "-":
                play(flute, note, cursor + rng.uniform(0.012, 0.034), duration * 0.88,
                     (0.115 if bridge else 0.10) * rng.uniform(0.87, 1.10), 0.12)
            cursor += duration
        assert abs(cursor - start - 3) < 0.001, f"Invalid length in bar {bar + 1}"
        if bar % 4 in (1, 3):
            play(lute, notes[4], start + 2.30, 0.64, 0.034, 0.40)

    dry = mix.copy()
    for delay, left, right in (
        (0.043, 0.083, 0.042), (0.071, 0.046, 0.078), (0.113, 0.059, 0.031),
        (0.167, 0.037, 0.053), (0.241, 0.047, 0.033), (0.324, 0.029, 0.037),
        (0.411, 0.020, 0.027), (0.566, 0.018, 0.013), (0.731, 0.010, 0.008),
    ):
        mix += np.roll(dry[:, ::-1], round(RATE * delay), axis=0) * (left, right)
    mix -= mix.mean(axis=0)
    return mix * (0.225 / np.max(np.abs(mix)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, nargs="?", default=ROOT / "assets/audio/music/evening_court.ogg"
    )
    args = parser.parse_args()
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le",
            "-ar", str(RATE), "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "5",
            "-metadata", f"title={TITLE}", str(args.output),
        ],
        input=render().astype("<f4").tobytes(),
        check=True,
    )


if __name__ == "__main__":
    main()
