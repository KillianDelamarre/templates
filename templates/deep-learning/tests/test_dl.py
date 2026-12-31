from pathlib import Path

import pytest
import torch
from PIL import Image

from dl import config
from dl.data import find_images, open_image, split
from dl.model import build, load
from dl.predict import predict
from dl.sample import create
from dl.train import train

CPU = torch.device("cpu")


@pytest.fixture(scope="module")
def shapes(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("shapes")
    create(folder, per_shape=160)
    return folder


@pytest.fixture(scope="module")
def trained(shapes: Path, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict]:
    models = tmp_path_factory.mktemp("models")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config, "MODEL", "small")
        patch.setattr(config, "IMAGE_SIZE", 32)
        patch.setattr(config, "MAX_EPOCHS", 30)
        return models, train(shapes, models, CPU)


def test_it_learns(trained: tuple[Path, dict]) -> None:
    _, report = trained
    assert report["test_accuracy"] > report["largest_group"] + 0.3


def test_a_loaded_model_gives_the_score_in_its_report(
    shapes: Path, trained: tuple[Path, dict]
) -> None:
    models, report = trained
    items = split(shapes).test
    model, details = load(models)
    answers = [name for _, name, _ in predict(model, details, [path for path, _ in items])]
    right = sum(details.classes[label] == a for (_, label), a in zip(items, answers, strict=True))
    assert right / len(items) == pytest.approx(report["test_accuracy"])


def test_no_image_is_in_two_parts(shapes: Path) -> None:
    parts = split(shapes)
    paths = [path for part in (parts.train, parts.validation, parts.test) for path, _ in part]
    assert len(paths) == len(set(paths)) == 480
    assert parts == split(shapes)
    assert (
        {label for _, label in parts.test} == {label for _, label in parts.validation} == {0, 1, 2}
    )


def test_copies_are_left_out_or_refused(tmp_path: Path) -> None:
    create(tmp_path, per_shape=5)
    original = (tmp_path / "circle" / "0.png").read_bytes()
    (tmp_path / "circle" / "copy.png").write_bytes(original)
    parts = split(tmp_path)
    assert len(parts.train) + len(parts.validation) + len(parts.test) == 15
    (tmp_path / "square" / "copy.png").write_bytes(original)
    with pytest.raises(ValueError, match="in two groups"):
        split(tmp_path)


def test_bad_input_is_explained(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"dl\.sample"):
        split(tmp_path / "nowhere")
    with pytest.raises(ValueError, match="at least two folders"):
        split(tmp_path)
    (tmp_path / "broken.png").write_text("not an image")
    with pytest.raises(ValueError, match=r"broken\.png"):
        open_image(tmp_path / "broken.png")
    with pytest.raises(FileNotFoundError, match=r"dl\.train"):
        load(tmp_path)


def test_sideways_photos_are_turned(tmp_path: Path) -> None:
    exif = Image.Exif()
    exif[0x0112] = 6  # "Turn this a quarter to the right."
    Image.new("RGB", (40, 20)).save(tmp_path / "photo.jpg", exif=exif)
    assert open_image(tmp_path / "photo.jpg").size == (20, 40)


@pytest.mark.parametrize(("name", "size"), [("small", 64), ("resnet18", 224)])
def test_every_model_gives_one_score_per_group(name: str, size: int) -> None:
    assert build(name, 5).eval()(torch.zeros(2, 3, size, size)).shape == (2, 5)


def test_photos_it_cannot_open_are_not_skipped(shapes: Path, tmp_path: Path) -> None:
    (tmp_path / "IMG_1.HEIC").touch()
    with pytest.raises(ValueError, match="IMG_1.HEIC"):
        find_images(tmp_path)
    assert len(find_images(shapes)) == 480


def test_a_wrong_version_is_explained(trained: tuple[Path, dict]) -> None:
    with pytest.raises(FileNotFoundError, match="no trained model"):
        load(trained[0], "nope")
