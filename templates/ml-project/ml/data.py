"""Reads and checks datasets, so bad input fails early with a clear message."""

from pathlib import Path

import polars as pl

from ml import config


def read(path: Path) -> pl.DataFrame:
    if path.suffix == ".parquet":
        return pl.read_parquet(path)
    # Looks at every row before choosing types, because decimals can appear late in a file.
    return pl.read_csv(path, infer_schema_length=None)


def check_features(data: pl.DataFrame) -> pl.DataFrame:
    """Missing values are fine (the model fills them in). Missing or mistyped columns are not."""
    if missing := [name for name in config.FEATURES if name not in data.columns]:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    if data.is_empty():
        raise ValueError("The dataset has no rows")
    text = [
        name
        for name in config.NUMERIC
        if not (data[name].dtype.is_numeric() or data[name].dtype == pl.Null)
    ]
    if text:
        raise ValueError(f"Expected numbers in: {', '.join(text)}")
    return data.with_columns(
        pl.col(config.NUMERIC).cast(pl.Float64), pl.col(config.CATEGORICAL).cast(pl.String)
    )


def load_training(path: Path) -> tuple[pl.DataFrame, pl.Series]:
    data = read(path)
    if config.TARGET not in data.columns:
        raise ValueError(f"Missing the target column: {config.TARGET}")
    target = data[config.TARGET]
    if target.null_count() or set(target.unique()) != {0, 1}:
        raise ValueError(f"{config.TARGET} must contain both 0 and 1, and nothing else")
    if config.ID in data.columns and data[config.ID].is_duplicated().any():
        # The same row in both training and test data would inflate the scores.
        raise ValueError(f"{config.ID} has duplicates")
    return check_features(data).select(config.FEATURES), target
