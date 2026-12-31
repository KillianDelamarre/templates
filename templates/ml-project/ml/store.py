"""Saves and loads trained models. Each run gets its own folder, and `latest` names the newest."""

import json
from datetime import UTC, datetime
from pathlib import Path

import sklearn
import skops.io
from sklearn.pipeline import Pipeline

# Types skops asks you to allow by name. A tampered gradient boosting file (TreePredictor) can
# crash Python, so only load models you trained or got from someone you trust.
TRUSTED = ["numpy.dtype", "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor"]


def save(model: Pipeline, report: dict, models_dir: Path) -> Path:
    folder = models_dir / datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    skops.io.dump(model, folder / "model.skops")
    details = {"sklearn_version": sklearn.__version__, **report}
    (folder / "report.json").write_text(json.dumps(details, indent=2) + "\n")
    (models_dir / "latest").write_text(folder.name + "\n")
    return folder


def load(models_dir: Path, version: str | None = None) -> Pipeline:
    """Uses skops instead of pickle, because opening a pickle can run hidden code."""
    latest = models_dir / "latest"
    if version is None and not latest.exists():
        raise FileNotFoundError("No trained model yet. Run: uv run python -m ml.train")
    folder = models_dir / (version or latest.read_text().strip())
    trained_with = json.loads((folder / "report.json").read_text())["sklearn_version"]
    if trained_with != sklearn.__version__:
        raise RuntimeError(
            f"Trained with scikit-learn {trained_with}, but {sklearn.__version__} is installed. "
            "Train again."
        )
    return skops.io.load(folder / "model.skops", trusted=TRUSTED)
