#!/usr/bin/env python3
"""Render the original 荒野兽人 theme 《赤土长风》. Requires NumPy and FFmpeg."""

import argparse
import subprocess
from pathlib import Path

import numpy as np

from render_main_menu_music import RATE, attack, frequency, release, time_axis


TITLE = "赤土长风"
BPM = 72  # Dotted quarter in 6/8.
BEAT = 60 / BPM
OUTPUT = Path(__file__).resolve().parents[1] / "assets/audio/music/faction_wilderness.ogg"

# Two dotted beats per bar. Open fifths leave room for the Dorian melody.
VOICINGS = {
    "Gm": ("G2", "D3", "G3", "Bb3", "D4"),
    "Gm/D": ("D2", "G3", "Bb3", "D4", "G4"),
    "F": ("F2", "C3", "F3", "A3", "C4"),
    "Bb": ("Bb2", "F3", "Bb3", "D4", "F4"),
    "C": ("C3", "G3", "C4", "E4", "G4"),
    "C/G": ("G2", "E3", "G3", "C4", "E4"),
    "Csus": ("C3", "G3", "C4", "D4", "G4"),
    "Dm": ("D2", "A2", "D3", "F3", "A3"),
}

SCORE = (
    # Heading out across the plain.
    ("Gm", "-:.5 D4:.25 G4:.75 Bb4:.5"),
    ("F", "A4:.5 G4:.75 F4:.75"),
    ("C", "E4:.5 G4:.5 A4:.5 G4:.5"),
    ("Gm", "Bb4:.5 A4:.25 G4:1.25"),
    ("Gm", "D4:.5 G4:.75 A4:.25 Bb4:.5"),
    ("Bb", "F4:.5 Bb4:.75 D5:.75"),
    ("Dm", "C5:.5 A4:.5 F4:.5 E4:.5"),
    ("Gm", "G4:1.5 -:.5"),
    ("Gm", "-:.5 D4:.25 G4:.75 Bb4:.5"),
    ("F", "C5:.75 A4:.25 G4:.5 F4:.5"),
    ("C/G", "E4:.5 G4:1 C5:.5"),
    ("Gm", "D5:.75 Bb4:.75 A4:.5"),
    ("Gm/D", "G4:.75 Bb4:.25 D5:1"),
    ("Bb", "C5:.25 D5:.75 F4:1"),
    ("C", "E4:.5 G4:.75 A4:.75"),
    ("Dm", "F4:.5 A4:.5 D4:.75 -:.25"),
    # The reed opens up while the drumming falls back.
    ("Bb", "Bb4:.5 D5:.75 F5:.75"),
    ("F", "E5:.25 F5:.5 C5:1.25"),
    ("C", "E5:.75 D5:.25 G4:.75 A4:.25"),
    ("Gm", "Bb4:.5 D5:1.25 -:.25"),
    ("Gm/D", "D5:.5 C5:.25 Bb4:.75 G4:.5"),
    ("Bb", "Bb4:.75 F4:.5 D4:.75"),
    ("C", "E4:.5 G4:.75 A4:.25 C5:.5"),
    ("Dm", "A4:1.5 -:.5"),
    ("Bb", "-:.25 Bb4:.25 D5:.5 F5:1"),
    ("F", "C5:.5 A4:1 G4:.5"),
    ("Csus", "G4:.5 C5:.75 D5:.75"),
    ("C", "E5:.75 D5:.5 C5:.75"),
    ("Gm", "D5:.5 Bb4:.5 G4:1"),
    ("Bb", "F4:.5 Bb4:.5 D5:1"),
    ("C", "E5:.5 C5:.75 G4:.75"),
    ("Dm", "A4:.75 F4:.5 D4:.5 -:.25"),
    # Return motif, with a shorter answer and space at the join.
    ("Gm", "-:.5 D4:.25 G4:.75 Bb4:.5"),
    ("F", "A4:.5 G4:.75 F4:.75"),
    ("C", "E4:.5 G4:.5 C5:.5 G4:.5"),
    ("Gm", "Bb4:.5 A4:.25 G4:1.25"),
    ("Gm", "D4:.5 G4:.75 A4:.25 Bb4:.5"),
    ("Bb", "F4:.5 Bb4:.75 D5:.75"),
    ("Dm", "C5:.5 A4:.5 F4:.5 E4:.5"),
    ("Gm", "G4:1.5 -:.5"),
    ("Gm/D", "D4:.5 G4:1 Bb4:.5"),
    ("Bb", "D5:.75 C5:.25 Bb4:1"),
    ("C/G", "E4:.5 G4:.75 A4:.75"),
    ("Gm", "Bb4:.5 A4:.25 G4:1.25"),
    ("Bb", "D4:.5 F4:.75 Bb4:.75"),
    ("C", "A4:.5 G4:.75 E4:.75"),
    ("Dm", "F4:.5 A4:.5 D4:.75 -:.25"),
    ("Gm", "G4:1.25 D4:.5 -:.25"),
)


def cedar_string(note, duration, rng):
    """Plucked gut string with a low wooden body resonance."""
    tail = 0.38
    t = time_axis(duration + tail)
    phase = 2 * np.pi * frequency(note) * t
    sound = sum(
        gain * np.sin(phase * partial * (1 + partial**2 * 0.00011) + rng.uniform(-0.35, 0.35))
        * np.exp(-decay * t)
        for partial, gain, decay in (
            (1, 0.79, 2.4), (2, 0.34, 3.7), (3, 0.33, 4.9), (4, 0.10, 6.4),
            (5, 0.14, 8.2), (7, 0.075, 11.5), (9, 0.026, 16.0),
        )
    )
    body = 0.054 * np.sin(2 * np.pi * 197 * t) * np.exp(-t * 21)
    return (sound + body) * attack(t, 0.013) * release(t, duration, tail)


def low_reed(note, duration, rng):
    tail = 0.22
    t = time_axis(duration + tail)
    f = frequency(note)
    scoop = 0.008 * f * (1 - np.exp(-t * 19)) * np.exp(-t * 9)
    vibrato = 0.18 * np.sin(2 * np.pi * rng.uniform(4.0, 4.6) * t) * attack(t, 0.32)
    phase = 2 * np.pi * f * t - scoop + vibrato
    tone = (np.sin(phase) + 0.10 * np.sin(2 * phase + 0.25) + 0.29 * np.sin(3 * phase)
            + 0.07 * np.sin(4 * phase + 0.19) + 0.078 * np.sin(5 * phase))
    noise = rng.normal(0, 1, len(t))
    noise[2:] = (noise[2:] + 2 * noise[1:-1] + noise[:-2]) * 0.25
    breath = noise * (0.016 + 0.041 * np.exp(-t * 31))
    shape = (0.92 + 0.08 * np.sin(2 * np.pi * 1.15 * t))
    return (tone * shape + breath) * attack(t, min(0.12, duration * 0.32)) * release(t, duration, tail)


def low_string(note, duration, rng):
    tail = 0.48
    t = time_axis(duration + tail)
    f = frequency(note)
    phase = 2 * np.pi * f * t + 0.22 * np.sin(2 * np.pi * rng.uniform(3, 3.4) * t)
    tone = np.sin(phase) + 0.27 * np.sin(2 * phase + 0.31) + 0.09 * np.sin(3 * phase + 0.48)
    return tone * attack(t, 0.25) * release(t, duration, tail)


def frame_drum(stroke, _duration, rng):
    """Create skin and rim hits with inharmonic membrane and shell modes."""
    rim = stroke == "rim"
    t = time_axis(0.46)
    root = rng.uniform(119, 126) if rim else rng.uniform(72, 79)
    phase = 2 * np.pi * root * t + 0.53 * (1 - np.exp(-t * 47))
    modes = (
        np.sin(phase) * np.exp(-t * 14)
        + 0.28 * np.sin(1.596 * phase + 0.31) * np.exp(-t * 24)
        + 0.22 * np.sin(2.14 * phase + 0.75) * np.exp(-t * 34)
        + 0.13 * np.sin(2.30 * phase) * np.exp(-t * 41)
    )
    skin = rng.normal(0, 1, len(t))
    skin[2:] = (skin[2:] + 2 * skin[1:-1] + skin[:-2]) * 0.25
    skin *= np.exp(-t * (120 if rim else 165))
    return (modes * (0.55 if rim else 1.0) + skin * (0.26 if rim else 0.10)) * attack(t, 0.008)


def render():
    rng = np.random.default_rng(7116)
    mix = np.zeros((round(len(SCORE) * 2 * BEAT * RATE), 2), dtype=np.float32)

    def play(voice, note, start, length, gain, pan):
        sound = voice(note, length * BEAT, rng) * gain
        angle = (pan + 1) * np.pi / 4
        stereo = sound[:, None] * (np.cos(angle), np.sin(angle))
        start_sample = round(start * BEAT * RATE) % len(mix)
        before_wrap = min(len(stereo), len(mix) - start_sample)
        mix[start_sample:start_sample + before_wrap] += stereo[:before_wrap]
        mix[:len(stereo) - before_wrap] += stereo[before_wrap:]

    low_arp = ((0, 0.0, 0.75, 0.087), (2, 0.335, 0.69, 0.044), (3, 0.68, 0.6, 0.059),
               (1, 1.01, 0.72, 0.069), (4, 1.37, 0.48, 0.050), (2, 1.68, 0.45, 0.039))
    open_arp = ((1, 0.0, 1.05, 0.067), (3, 0.66, 0.65, 0.051),
                (2, 1.0, 0.70, 0.057), (4, 1.66, 0.55, 0.039))
    for bar, (chord, phrase) in enumerate(SCORE):
        start = bar * 2
        notes = VOICINGS[chord]
        bridge = 16 <= bar < 32
        play(low_string, notes[0], start + 0.025, 1.92, 0.068, 0.09)
        if bridge or 32 <= bar < 40:
            play(low_string, notes[1], start + 0.29, 1.70, 0.027, 0.33)
        for index, offset, length, gain in (open_arp if bridge else low_arp):
            play(cedar_string, notes[index], start + offset + rng.uniform(-0.014, 0.024), length,
                 gain * rng.uniform(0.89, 1.09), -0.36)
        drum_pattern = (
            ((0.02, "skin", 0.055), (1.34, "rim", 0.028)) if bridge else
            ((0.02, "skin", 0.102), (0.69, "rim", 0.036), (1.01, "skin", 0.074), (1.69, "rim", 0.026))
        )
        for offset, stroke, gain in drum_pattern:
            strength = 0.79 if bar % 8 == 7 else 1.0
            play(frame_drum, stroke, start + offset + rng.uniform(-0.012, 0.019), 0.0,
                 gain * strength * rng.uniform(0.82, 1.08), -0.12 if stroke == "skin" else 0.31)

        elapsed = 0.0
        for item in phrase.split():
            note, beats = item.split(":")
            length = float(beats)
            if note != "-":
                play(low_reed, note, start + elapsed + rng.uniform(0.009, 0.027), length * 0.87,
                     (0.122 if bridge else 0.105) * rng.uniform(0.91, 1.07), 0.12)
            elapsed += length
        if abs(elapsed - 2.0) > 0.001:
            raise ValueError(f"Invalid length in bar {bar + 1}")
        if bar % 8 == 7:
            play(cedar_string, notes[4], start + 1.57, 0.56, 0.037, 0.45)

    # Short, offset crossfeed delays provide a room tail across the loop point.
    dry = mix.copy()
    for delay, left, right in (
        (0.038, 0.075, 0.036), (0.061, 0.031, 0.070), (0.091, 0.047, 0.026),
        (0.139, 0.028, 0.038), (0.216, 0.030, 0.015), (0.314, 0.013, 0.022),
        (0.458, 0.012, 0.009), (0.622, 0.006, 0.008),
    ):
        mix += np.roll(dry[:, ::-1], round(RATE * delay), axis=0) * (left, right)
    mix -= mix.mean(axis=0)
    return mix * (0.26 / np.max(np.abs(mix)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=OUTPUT)
    args = parser.parse_args()
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le",
            "-ar", str(RATE), "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "7",
            "-metadata", f"title={TITLE}", "-metadata", "genre=Game Soundtrack", str(args.output),
        ],
        input=render().astype("<f4").tobytes(),
        check=True,
    )


if __name__ == "__main__":
    main()
