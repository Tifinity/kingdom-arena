#!/usr/bin/env python3
"""Rebuild the arena's seamless, one-texel-per-art-pixel ground with Pillow."""

from bisect import bisect_right
from pathlib import Path
from random import Random

from PIL import Image, ImageColor


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "arena" / "arena_ground.png"
WIDTH, HEIGHT = 512, 256
EARTH = tuple(map(ImageColor.getrgb, ("#534745", "#584b47", "#5e504b", "#63554e", "#695a52")))
EARTH_THRESHOLDS = (0.31, 0.44, 0.57, 0.70)
INK = {key: ImageColor.getrgb(value) for key, value in {
    "s": "#493e3d",  # Stone shadow and deep ruts.
    "d": "#564b47",  # Buried edge.
    "m": "#67605b",  # Worn stone face.
    "h": "#756c63",  # A chipped edge catching light.
    "l": "#695b53",  # Dust and packed clods.
}.items()}

STONE_SHAPES = (
    ("..hhhm....", ".hmmmmmd..", "hmmmmmmmd.", "dmmmmdmmms", ".ssddsddss", "..ssssss.."),
    ("...hhmm..", ".hhmmmmmd", ".mmmmdmms", "hmmmddmss", ".ddsssss.", "..sss...."),
    (".hhm...", "hmmmmd.", ".mmmdss", ".sddss.", "..ss..."),
    (".hm.", "hmmd", ".dss"),
    (".hm", "dds"),
)
STONE_BEDS = (
    (43, 45), (127, 25), (239, 44), (356, 33), (451, 53),
    (60, 193), (151, 216), (266, 203), (338, 219), (436, 190),
)
DUST_MARKS = (
    (".lll.", "ll..."), ("..dd", "ddd."), ("ll", ".l"), ("ddd",),
    ("..lll..", ".lll.dd", "dd....."), (".d.l", "dd.."),
)


def value_field(rng: Random, step: int) -> list[float]:
    """Interpolate a toroidal grid, so tone contours carry across tile edges."""
    columns, rows = WIDTH // step, HEIGHT // step
    grid = [[rng.random() for _ in range(columns)] for _ in range(rows)]
    weights = [(part / step) ** 2 * (3.0 - 2.0 * part / step) for part in range(step)]
    values = []
    for y in range(HEIGHT):
        row, sub_y = divmod(y, step)
        north, south = grid[row], grid[(row + 1) % rows]
        for x in range(WIDTH):
            column, sub_x = divmod(x, step)
            east = (column + 1) % columns
            top = north[column] + (north[east] - north[column]) * weights[sub_x]
            bottom = south[column] + (south[east] - south[column]) * weights[sub_x]
            values.append(top + (bottom - top) * weights[sub_y])
    return values


def paint(pixels, x: int, y: int, pattern: tuple[str, ...], mirrored: bool = False) -> None:
    for row, line in enumerate(pattern):
        if mirrored:
            line = line[::-1]
        for column, ink in enumerate(line):
            if ink != ".":
                pixels[(x + column) % WIDTH, (y + row) % HEIGHT] = INK[ink]


def build() -> None:
    rng = Random(42701)
    contours = value_field(rng, 64)
    patches = value_field(rng, 16)
    grit = value_field(rng, 4)
    ground = Image.new("RGB", (WIDTH, HEIGHT))
    ground.putdata([
        EARTH[bisect_right(EARTH_THRESHOLDS, 0.54 * contour + 0.38 * patch + 0.08 * grain)]
        for contour, patch, grain in zip(contours, patches, grit)
    ])
    pixels = ground.load()
    for _ in range(235):
        x, y = rng.randrange(WIDTH), rng.randrange(HEIGHT)
        paint(pixels, x, y, rng.choice(DUST_MARKS), mirrored=bool(rng.getrandbits(1)))

    # Surviving flagstones sit mostly at the edges of the worn arena.
    for index, (x, y) in enumerate(STONE_BEDS):
        mirrored = index % 2 == 1
        direction = -1 if mirrored else 1
        paint(pixels, x, y, STONE_SHAPES[index % 3], mirrored)
        paint(pixels, x + direction * rng.randrange(10, 16), y + rng.randrange(-5, 4),
              STONE_SHAPES[2 + index % 2], mirrored=not mirrored)
        paint(pixels, x - direction * rng.randrange(5, 11), y + rng.randrange(4, 9), STONE_SHAPES[3])
        paint(pixels, x + direction * rng.randrange(15, 24), y + rng.randrange(4, 12), STONE_SHAPES[4])
        paint(pixels, x + direction * 4, y + 10, DUST_MARKS[4], mirrored)

    for x, y in ((95, 104), (197, 137), (316, 106), (399, 150), (290, 173)):
        paint(pixels, x, y, STONE_SHAPES[3])
        paint(pixels, x + 7, y + 2, STONE_SHAPES[4])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    ground.save(OUTPUT, optimize=True)


if __name__ == "__main__":
    build()
