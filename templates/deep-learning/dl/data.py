"""Finds images, splits them, and prepares them for the model."""

import hashlib
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import torch
from PIL import Image, ImageOps, UnidentifiedImageError
from torch import Tensor
from torch.utils.data import Dataset
from torchvision.transforms import v2

from dl import config

EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
# Photos that can't be opened here. iPhones save .heic unless told otherwise.
UNREADABLE = {".heic", ".heif", ".avif", ".dng"}
# The average color and spread of the photos resnet18 learned from. They suit other images too.
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


@dataclass(frozen=True)
class Split:
    classes: list[str]
    train: list[tuple[Path, int]]
    validation: list[tuple[Path, int]]
    test: list[tuple[Path, int]]


def find_images(folder: Path) -> list[Path]:
    paths = sorted(folder.rglob("*"))
    if skipped := [path for path in paths if path.suffix.lower() in UNREADABLE]:
        # Skipping them quietly could leave out a whole group.
        raise ValueError(f"Convert these to JPG first: {skipped[0]} ({len(skipped)} in {folder})")
    return [path for path in paths if path.suffix.lower() in EXTENSIONS]


def open_image(path: Path) -> Image.Image:
    try:
        with Image.open(path) as image:
            # Phones save photos sideways, with a note on how to turn them.
            return ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError) as error:
        raise ValueError(f"Can't read the image {path}") from error


def split(folder: Path) -> Split:
    """The same images always give the same split, with every group in each part."""
    if not folder.is_dir():
        raise ValueError(
            f"There is no folder {folder}. For examples, run: uv run python -m dl.sample"
        )
    classes = sorted(path.name for path in folder.iterdir() if path.is_dir() and find_images(path))
    if len(classes) < 2:
        raise ValueError(f"{folder} needs at least two folders with images, one per group")

    parts: dict[str, list[tuple[Path, int]]] = defaultdict(list)
    seen: dict[str, Path] = {}
    for label, name in enumerate(classes):
        unique = []
        for path in find_images(folder / name):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            # A copy in both training and test images would make the score look better than it is.
            if digest not in seen:
                unique.append((path, label))
            elif seen[digest].relative_to(folder).parts[0] != name:
                raise ValueError(f"The same image is in two groups: {seen[digest]} and {path}")
            seen.setdefault(digest, path)
        random.Random(config.SEED).shuffle(unique)  # noqa: S311
        test, validation = (
            max(1, round(len(unique) * share))
            for share in (config.TEST_SHARE, config.VALIDATION_SHARE)
        )
        if len(unique) < test + validation + 1:
            raise ValueError(f"{folder / name} needs at least 3 different images")
        parts["test"] += unique[:test]
        parts["validation"] += unique[test : test + validation]
        parts["train"] += unique[test + validation :]
    return Split(classes, parts["train"], parts["validation"], parts["test"])


def preparation(size: int, training: bool) -> v2.Compose:
    """Training images are varied a little, so the model learns the subject, not the picture."""
    varied = [
        v2.RandomResizedCrop(size, scale=(0.7, 1), antialias=True),
        v2.RandomHorizontalFlip(),  # Remove this if left and right matter, as they do for text.
        v2.ColorJitter(brightness=0.2, contrast=0.2),
    ]
    plain = [v2.Resize(size, antialias=True), v2.CenterCrop(size)]
    return v2.Compose(
        [v2.ToImage(), *(varied if training else plain)]
        + [v2.ToDtype(torch.float32, scale=True), v2.Normalize(MEAN, STD)]
    )


class Images(Dataset[tuple[Tensor, int]]):
    def __init__(self, items: list[tuple[Path, int]], size: int, training: bool = False) -> None:
        self.items = items
        self.prepare = preparation(size, training)

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, index: int) -> tuple[Tensor, int]:
        path, label = self.items[index]
        return self.prepare(open_image(path)), label
