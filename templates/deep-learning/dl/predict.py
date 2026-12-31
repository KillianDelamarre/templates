"""Says which group new images belong to.

uv run python -m dl.predict photo.jpg folder/ [--version 20260101-120000-000000]
"""

import argparse
from collections.abc import Iterable, Iterator
from pathlib import Path

import torch
from torch import nn

from dl import config
from dl.data import find_images, open_image, preparation
from dl.model import Details, load


def predict(
    model: nn.Module, details: Details, paths: Iterable[Path]
) -> Iterator[tuple[Path, str, float]]:
    """Each image with its most likely group and the model's confidence, from 0 to 1."""
    prepare = preparation(details.image_size, training=False)
    for path in paths:
        with torch.inference_mode():
            chances = model(prepare(open_image(path)).unsqueeze(0)).softmax(1)[0]
        best = int(chances.argmax())
        yield path, details.classes[best], float(chances[best])


def main() -> None:
    parser = argparse.ArgumentParser(description="Classify images")
    parser.add_argument("paths", type=Path, nargs="+", help="Images, or folders of them")
    parser.add_argument("--version", help="A folder name in models/. Defaults to the latest.")
    args = parser.parse_args()
    if missing := [str(path) for path in args.paths if not path.exists()]:
        raise SystemExit(f"Not found: {', '.join(missing)}")

    try:
        images = [
            p for path in args.paths for p in (find_images(path) if path.is_dir() else [path])
        ]
        if not images:
            raise ValueError("There are no images in there")
        model, details = load(config.MODELS_DIR, args.version)
        for path, name, confidence in predict(model, details, images):
            print(f"{path}: {name} ({confidence:.0%})")
    except (FileNotFoundError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
