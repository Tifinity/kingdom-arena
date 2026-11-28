#!/usr/bin/env python3
"""Render the original 晨曦王庭 faction theme. Requires NumPy and FFmpeg."""

import argparse
import subprocess

import numpy as np

from render_main_menu_music import ROOT, RATE, attack, bowed_string, frequency, release, time_axis


TITLE = "曙光颂"
BPM = 80
BEAT = 60 / BPM
BEATS_PER_BAR = 4

# Bass, inner string voice, then the notes available to the harp.
CHORDS = {
    "G": ("G2", "D3", "B3", "D4", "G4"),
    "G/B": ("B2", "D3", "G3", "B3", "D4"),
    "G/D": ("D2", "G3", "B3", "D4", "G4"),
    "C": ("C3", "E3", "G3", "C4", "E4"),
    "Cmaj7": ("C3", "G3", "B3", "E4", "G4"),
    "Em": ("E2", "B2", "G3", "B3", "E4"),
    "Am": ("A2", "E3", "A3", "C4", "E4"),
    "Bm": ("B2", "F#3", "A3", "B3", "D4"),
    "F": ("F2", "C3", "A3", "C4", "F4"),
    "D": ("D2", "A2", "F#3", "A3", "D4"),
    "D/F#": ("F#2", "D3", "A3", "D4", "F#4"),
}

# Each phrase is one bar, written as note:length_in_beats. A dash is a rest.
SCORE = (
    ("G",     "D4:1 G4:1 B4:1.5 A4:.5"),
    ("Cmaj7", "G4:1 E4:1 G4:1 -:1"),
    ("Em",    "B4:1.5 A4:.5 G4:1 E4:1"),
    ("D/F#",  "F#4:2 A4:1 -:1"),
    ("C",     "E4:.5 G4:.5 C5:1 B4:1 G4:1"),
    ("G/B",   "D5:1 B4:1 A4:1 G4:1"),
    ("Am",    "E4:1 A4:1 C5:2"),
    ("D",     "B4:.5 A4:1.5 F#4:1 -:1"),
    ("Em",    "G4:1 B4:1 E5:1.5 D5:.5"),
    ("Bm",    "B4:2 F#4:1 A4:1"),
    ("C",     "C5:1 D5:.5 E5:1.5 G4:1"),
    ("G/D",   "B4:2 A4:1 G4:1"),
    ("F",     "A4:1 C5:1 F5:1.5 E5:.5"),
    ("C",     "E5:1 D5:1 C5:1 G4:1"),
    ("Am",    "A4:1 C5:1 E5:2"),
    ("D",     "D5:1 B4:.5 A4:1 F#4:1.5"),
    ("G",     "D4:1 G4:1 B4:1.5 A4:.5"),
    ("Cmaj7", "G4:1 E4:1 G4:1 -:1"),
    ("Em",    "B4:1.5 D5:.5 E5:1 B4:1"),
    ("D/F#",  "A4:2 F#4:1 -:1"),
    ("C",     "G4:1 C5:1 E5:1.5 D5:.5"),
    ("G/B",   "B4:1 G4:1 D5:1 B4:1"),
    ("Am",    "C5:1 A4:1 E4:1 G4:1"),
    ("D",     "F#4:1.5 A4:.5 D4:1 -:1"),
)

HARP_FIGURES = (
    ((1, 0.00), (2, 0.52), (3, 1.02), (4, 1.63), (2, 2.52), (3, 3.02)),
    ((2, 0.24), (3, 0.56), (4, 0.90), (2, 1.55), (3, 2.48), (1, 3.28)),
    ((1, 0.00), (2, 0.62), (3, 1.25), (4, 1.75), (3, 2.50), (4, 3.10)),
    ((1, 0.00), (3, 0.49), (2, 1.25), (4, 2.03)),
)


def concert_horn(note, held, rng):
    tail = 0.27
    t = time_axis(held + tail)
    pitch = frequency(note)
    envelope = attack(t, min(0.14, held * 0.40))
    vibrato = 0.24 * attack(t, 0.45) * np.sin(
        2 * np.pi * rng.uniform(4.1, 4.7) * t + rng.uniform(0, np.pi)
    )
    # A small sharpening at the start softens into the held note.
    breath_bend = 0.38 * (1 - np.exp(-t * 21)) * np.exp(-t * 3.8)
    phase = 2 * np.pi * pitch * t + vibrato + breath_bend
    body = np.sin(phase) + 0.30 * np.sin(2 * phase - 0.3)
    upper = 0.22 * np.sin(3 * phase) + 0.105 * np.sin(4 * phase + 0.3)
    upper += 0.046 * np.sin(5 * phase - 0.2) + 0.023 * np.sin(6 * phase + 0.4)
    swell = 0.84 + 0.16 * np.sin(np.pi * np.minimum(t / held, 1))
    return (body + upper * envelope * swell) * swell * envelope * release(t, held, tail)


def harp(note, held, rng):
    tail = 0.59
    t = time_axis(held + tail)
    phase = 2 * np.pi * frequency(note) * t
    modes = (
        (1, 0.63, 2.6), (2, 0.28, 3.7), (3, 0.17, 5.8),
        (4, 0.078, 7.8), (5, 0.037, 11.1), (7, 0.019, 14.0),
    )
    string = sum(
        level * np.sin(phase * mode * (1 + 0.00007 * mode**2) + rng.uniform(-0.14, 0.14))
        * np.exp(-t * damping)
        for mode, level, damping in modes
    )
    shimmer = 0.066 * np.sin(phase * 1.005) * np.exp(-t * 4.3)
    return (string + shimmer) * attack(t, 0.012) * release(t, held, tail)


def chime(note, held, _rng):
    tail = 1.3
    t = time_axis(held + tail)
    phase = 2 * np.pi * frequency(note) * t
    partials = ((1, 0.45, 1.6), (2.003, 0.20, 3.1), (2.73, 0.13, 6.2), (4.04, 0.06, 9.4))
    tone = sum(level * np.sin(phase * ratio) * np.exp(-t * damping)
               for ratio, level, damping in partials)
    return tone * attack(t, 0.025) * release(t, held, tail)


def render():
    length = round(len(SCORE) * BEATS_PER_BAR * BEAT * RATE)
    mix = np.zeros((length, 2), dtype=np.float32)
    rng = np.random.default_rng(7994)

    def play(instrument, note, beat, duration, velocity, pan):
        mono = instrument(note, duration * BEAT, rng) * velocity
        angle = (pan + 1) * np.pi / 4
        stereo = mono[:, None] * (np.cos(angle), np.sin(angle))
        start = round(beat * BEAT * RATE) % length
        leading = min(len(stereo), length - start)
        mix[start:start + leading] += stereo[:leading]
        mix[:len(stereo) - leading] += stereo[leading:]

    damped_bells = {0: "G5", 4: "C6", 8: "E5", 12: "F5", 16: "G5", 20: "C6"}
    for bar, (chord, phrase) in enumerate(SCORE):
        voicing = CHORDS[chord]
        start = bar * BEATS_PER_BAR
        bridge = 8 <= bar < 16
        section_gain = 1.05 if bridge else 1.0
        play(bowed_string, voicing[0], start + 0.03, 3.58, 0.071 * section_gain, 0.04)
        if bar % 4 != 3:
            play(bowed_string, voicing[1], start + 0.58, 2.95, 0.043, 0.32)

        for index, offset in HARP_FIGURES[bar % len(HARP_FIGURES)]:
            gain = rng.uniform(0.062, 0.073) if offset < 0.1 else rng.uniform(0.039, 0.059)
            play(harp, voicing[index], start + offset + rng.uniform(0, 0.025), 1.23,
                 gain, -0.35 if index < 3 else -0.18)

        cursor = start
        for event in phrase.split():
            note, beats = event.split(":")
            duration = float(beats)
            if note != "-":
                play(concert_horn, note, cursor + rng.uniform(0.010, 0.032), duration * 0.92,
                     rng.uniform(0.093, 0.111) * section_gain, 0.16)
            cursor += duration
        if cursor != start + BEATS_PER_BAR:
            raise ValueError(f"Check melody duration in bar {bar + 1}")

        if bar in damped_bells:
            play(chime, damped_bells[bar], start + 0.03, 1.95, 0.040, 0.45)

    # Circular reflection makes the hall tail survive the loop boundary.
    direct = mix.copy()
    for delay, balance in (
        (0.032, (0.063, 0.042)), (0.064, (0.049, 0.083)), (0.105, (0.062, 0.050)),
        (0.172, (0.034, 0.052)), (0.247, (0.034, 0.030)), (0.333, (0.021, 0.037)),
        (0.449, (0.023, 0.017)), (0.611, (0.013, 0.015)), (0.859, (0.006, 0.007)),
    ):
        mix += np.roll(direct[:, ::-1], round(delay * RATE), axis=0) * balance
    mix -= mix.mean(axis=0)
    return mix * (0.243 / np.abs(mix).max())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=str, nargs="?", default=ROOT / "assets/audio/music/faction_human.ogg"
    )
    output = parser.parse_args().output
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "f32le",
            "-ar", str(RATE), "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "5",
            "-metadata", f"title={TITLE}", str(output),
        ],
        input=render().astype("<f4").tobytes(),
        check=True,
    )


if __name__ == "__main__":
    main()
