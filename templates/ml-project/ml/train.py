"""Compares models with cross-validation, then scores the best one on data it has never seen.

uv run python -m ml.train [--data path]
"""

import argparse
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

from ml import config, store
from ml.data import load_training
from ml.evaluate import evaluate, importance
from ml.models import candidates


def train(data_path: Path, models_dir: Path) -> tuple[Path, dict]:
    features, target = load_training(data_path)
    train_rows, test_rows = train_test_split(
        np.arange(len(target)),
        test_size=config.TEST_SIZE,
        stratify=target.to_numpy(),
        random_state=config.SEED,
    )
    x_train, y_train = features[train_rows], target[train_rows]
    x_test, y_test = features[test_rows], target[test_rows]

    folds = StratifiedKFold(config.CV_FOLDS, shuffle=True, random_state=config.SEED)
    models, comparison = candidates(), {}
    for name, model in models.items():
        scores = cross_val_score(model, x_train, y_train.to_numpy(), cv=folds, scoring="roc_auc")
        comparison[name] = {"roc_auc": float(scores.mean()), "std": float(scores.std())}

    # The test set plays no part in choosing, so its score is an honest estimate.
    best = max(comparison, key=lambda name: comparison[name]["roc_auc"])
    model = models[best].fit(x_train, y_train.to_numpy())
    report = {
        "model": best,
        "cross_validation": comparison,
        "test": evaluate(model, x_test, y_test),
        "importance": importance(model, x_test, y_test),
    }
    return store.save(model, report, models_dir), report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate models")
    parser.add_argument("--data", type=Path, default=config.DATA_PATH)
    args = parser.parse_args()
    folder, report = train(args.data, config.MODELS_DIR)

    print("Cross-validated ROC AUC")
    for name, score in report["cross_validation"].items():
        print(f"  {name:22} {score['roc_auc']:.3f} ± {score['std']:.3f}")
    test = report["test"]
    print(f"\nBest: {report['model']}, on {test['rows']} unseen rows")
    for name in ("roc_auc", "average_precision", "brier", "precision", "recall"):
        print(f"  {name:22} {test[name]:.3f}")
    print(f"\nSaved to {folder}")


if __name__ == "__main__":
    main()
