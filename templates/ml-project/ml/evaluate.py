# scikit-learn's type hints reject some documented values, such as zero_division=0.
# pyright: reportArgumentType=false
import numpy as np
import polars as pl
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from ml import config


def evaluate(model: Pipeline, features: pl.DataFrame, target: pl.Series) -> dict:
    actual = target.to_numpy()
    probability = model.predict_proba(features)[:, 1]
    predicted = (probability >= config.THRESHOLD).astype(int)
    return {
        "rows": len(actual),
        "positive_rate": float(actual.mean()),
        # Ranking quality: 0.5 is random, 1 is perfect.
        "roc_auc": float(roc_auc_score(actual, probability)),
        # Better than ROC AUC for rare positives. Random scores the positive rate.
        "average_precision": float(average_precision_score(actual, probability)),
        # How far probabilities are from the truth. Lower is better.
        "brier": float(brier_score_loss(actual, probability)),
        "threshold": config.THRESHOLD,
        "precision": float(precision_score(actual, predicted, zero_division=0)),
        "recall": float(recall_score(actual, predicted, zero_division=0)),
        # Rows are actual 0 and 1, columns are predicted 0 and 1.
        "confusion_matrix": confusion_matrix(actual, predicted).tolist(),
    }


def importance(
    model: Pipeline, features: pl.DataFrame, target: pl.Series, repeats: int = 10
) -> dict[str, float]:
    """How much ROC AUC drops when a column is shuffled. This is not cause and effect."""
    actual = target.to_numpy()

    def score(data: pl.DataFrame) -> float:
        return float(roc_auc_score(actual, model.predict_proba(data)[:, 1]))

    full = score(features)
    drops = {}
    for name in config.FEATURES:
        shuffled = [
            score(features.with_columns(features[name].shuffle(seed=config.SEED + i)))
            for i in range(repeats)
        ]
        drops[name] = round(full - float(np.mean(shuffled)), 4)
    return dict(sorted(drops.items(), key=lambda item: -item[1]))
