"""Scores new rows with a trained model.

uv run python -m ml.predict input.csv output.csv [--version 20260101-120000-000000]
"""

import argparse
from pathlib import Path

import polars as pl
from sklearn.pipeline import Pipeline

from ml import config, store
from ml.data import check_features, read


def predict(model: Pipeline, data: pl.DataFrame) -> pl.DataFrame:
    """Returns the input with a probability and a 0 or 1 prediction added."""
    probability = model.predict_proba(check_features(data).select(config.FEATURES))[:, 1]
    return data.with_columns(probability=pl.Series(probability)).with_columns(
        prediction=(pl.col("probability") >= config.THRESHOLD).cast(pl.Int8)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Score new rows")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", help="A folder name in models/. Defaults to the latest.")
    args = parser.parse_args()

    result = predict(store.load(config.MODELS_DIR, args.version), read(args.input))
    if args.output.suffix == ".parquet":
        result.write_parquet(args.output)
    else:
        result.write_csv(args.output)
    print(f"Scored {result.height} rows, saved to {args.output}")


if __name__ == "__main__":
    main()
