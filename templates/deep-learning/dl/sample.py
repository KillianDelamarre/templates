"""Draws example images, so training works before you have your own.

uv run python -m dl.sample
"""

import random
from pathlib import Path

from PIL import Image, ImageDraw

from dl import config

SHAPES = ("circle", "square", "triangle")


def draw(shape: str, rng: random.Random, size: int = 64) -> Image.Image:
    """One shape with a random place, size, angle and colors, plus some clutter."""
    light, dark = rng.randint(150, 255), rng.randint(0, 110)
    image = Image.new("RGB", (size, size), (light, light, rng.randint(150, 255)))
    canvas = ImageDraw.Draw(image)
    radius = rng.randint(size // 6, size // 3)
    x, y = (rng.randint(radius, size - radius) for _ in range(2))
    color = (dark, rng.randint(0, 110), rng.randint(0, 110))
    if shape == "circle":
        canvas.circle((x, y), radius, fill=color)
    else:
        sides = 4 if shape == "square" else 3
        canvas.regular_polygon((x, y, radius), sides, rotation=rng.randint(0, 359), fill=color)
    for _ in range(4):
        line = [rng.randint(0, size) for _ in range(4)]
        canvas.line(line, fill=(rng.randint(80, 200),) * 3)
    return image


def create(folder: Path, per_shape: int = 200) -> None:
    rng = random.Random(config.SEED)  # noqa: S311
    for shape in SHAPES:
        (folder / shape).mkdir(parents=True, exist_ok=True)
        for number in range(per_shape):
            draw(shape, rng).save(folder / shape / f"{number}.png")


if __name__ == "__main__":
    create(config.DATA_DIR)
    print(f"Created example images in {config.DATA_DIR}")
