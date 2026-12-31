import json
from pathlib import Path

import polars as pl
import pytest

from ml import config, store
from ml.data import load_training, read
from ml.models import candidates
from ml.predict import predict
from ml.train import train


@pytest.fixture(scope="module")
def trained(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict]:
    models_dir = tmp_path_factory.mktemp("models")
    _, report = train(config.DATA_PATH, models_dir)
    return models_dir, report


def test_best_model_clearly_beats_the_baseline(trained: tuple[Path, dict]) -> None:
    _, report = trained
    assert report["model"] != "baseline"
    assert report["test"]["roc_auc"] > 0.65
    assert report["test"]["average_precision"] > report["test"]["positive_rate"] * 1.3


def test_saved_model_reproduces_its_report(trained: tuple[Path, dict]) -> None:
    models_dir, report = trained
    folder = models_dir / (models_dir / "latest").read_text().strip()
    assert json.loads((folder / "report.json").read_text())["test"] == report["test"]

    data = read(config.DATA_PATH)
    first, second = (predict(store.load(models_dir), data) for _ in range(2))
    assert first.equals(second)
    assert first["probability"].is_between(0, 1).all()


@pytest.mark.parametrize("name", list(candidates()))
def test_every_candidate_can_be_saved_and_loaded(name: str, tmp_path: Path) -> None:
    features, target = load_training(config.DATA_PATH)
    model = candidates()[name].fit(features, target.to_numpy())
    store.save(model, {}, tmp_path)
    loaded = store.load(tmp_path).predict_proba(features)
    assert (loaded == model.predict_proba(features)).all()


def test_training_is_repeatable(trained: tuple[Path, dict], tmp_path: Path) -> None:
    _, again = train(config.DATA_PATH, tmp_path)
    assert again == trained[1]


def test_new_categories_and_missing_values_still_get_scored(trained: tuple[Path, dict]) -> None:
    rows = read(config.DATA_PATH).head(2).drop(config.TARGET)
    rows = rows.with_columns(
        plan=pl.lit("enterprise"), country=pl.lit(None), monthly_spend=pl.lit(None)
    )
    assert predict(store.load(trained[0]), rows)["probability"].is_not_null().all()


def test_bad_input_is_explained(trained: tuple[Path, dict], tmp_path: Path) -> None:
    model, data = store.load(trained[0]), read(config.DATA_PATH)
    with pytest.raises(ValueError, match="Missing columns: plan"):
        predict(model, data.drop("plan"))
    with pytest.raises(ValueError, match="Expected numbers in: tenure_months"):
        predict(model, data.with_columns(tenure_months=pl.lit("two")))

    path = tmp_path / "bad.csv"
    pl.concat([data, data.head(1)]).write_csv(path)
    with pytest.raises(ValueError, match="duplicates"):
        load_training(path)
    data.with_columns(churned=pl.lit(1)).write_csv(path)
    with pytest.raises(ValueError, match="both 0 and 1"):
        load_training(path)


def test_decimals_can_appear_late_in_a_file(tmp_path: Path) -> None:
    path = tmp_path / "late.csv"
    path.write_text("n\n" + "1\n" * 5000 + "1.5\n")
    assert read(path)["n"].sum() == 5001.5


def test_predicting_before_training_is_explained(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="ml.train"):
        store.load(tmp_path)
