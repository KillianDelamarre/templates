"""The networks to choose from, and saving and loading them."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from torch import nn
from torchvision.models import ResNet18_Weights, resnet18


@dataclass(frozen=True)
class Details:
    """What's needed to rebuild a saved model, whatever config.py says by then."""

    model: str
    image_size: int
    classes: list[str]


def small(classes: int) -> nn.Module:
    """Four steps that each halve the picture and look for more complex patterns."""

    def step(before: int, after: int) -> list[nn.Module]:
        convolution = nn.Conv2d(before, after, 3, padding=1, bias=False)
        return [convolution, nn.BatchNorm2d(after), nn.ReLU(), nn.MaxPool2d(2)]

    return nn.Sequential(
        *step(3, 16),
        *step(16, 32),
        *step(32, 64),
        *step(64, 128),
        nn.AdaptiveAvgPool2d(1),
        nn.Flatten(),
        nn.Dropout(0.2),
        nn.Linear(128, classes),
    )


def build(name: str, classes: int, pretrained: bool = False) -> nn.Module:
    if name == "small":
        return small(classes)
    if name == "resnet18":
        model = resnet18(weights=ResNet18_Weights.DEFAULT if pretrained else None)
        model.fc = nn.Linear(model.fc.in_features, classes)
        return model
    raise ValueError(f"Unknown model {name!r}. Add it to dl/model.py.")


def best_device() -> torch.device:
    """The graphics chip if there is one (NVIDIA or Apple), as it's many times faster."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def save(model: nn.Module, details: Details, report: dict, folder: Path) -> None:
    folder.mkdir(parents=True)
    torch.save(model.state_dict(), folder / "weights.pt")
    (folder / "details.json").write_text(json.dumps(asdict(details), indent=2) + "\n")
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (folder.parent / "latest").write_text(folder.name + "\n")


def load(models_dir: Path, version: str | None = None) -> tuple[nn.Module, Details]:
    latest = models_dir / "latest"
    if version is None and not latest.exists():
        raise FileNotFoundError("No trained model yet. Run: uv run python -m dl.train")
    folder = models_dir / (version or latest.read_text().strip())
    if not (folder / "details.json").exists():
        raise FileNotFoundError(f"There is no trained model in {folder}")
    details = Details(**json.loads((folder / "details.json").read_text()))
    model = build(details.model, len(details.classes))
    # weights_only refuses files with hidden code in them.
    model.load_state_dict(torch.load(folder / "weights.pt", map_location="cpu", weights_only=True))
    return model.eval(), details
