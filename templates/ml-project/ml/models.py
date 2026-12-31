"""The models to compare. Preparation is part of each one, so it only learns from training data."""

# scikit-learn's type hints reject some documented values, such as zero_division=0.
# pyright: reportArgumentType=false

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml import config


def with_preparation(model) -> Pipeline:
    numeric = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler())
    categorical = make_pipeline(
        SimpleImputer(strategy="constant", fill_value="missing", missing_values=None),
        # Categories never seen in training are ignored rather than failing.
        OneHotEncoder(handle_unknown="ignore", sparse_output=False),
    )
    prepare = ColumnTransformer(
        [("numeric", numeric, config.NUMERIC), ("categorical", categorical, config.CATEGORICAL)]
    )
    return Pipeline([("prepare", prepare), ("model", model)])


def candidates() -> dict[str, Pipeline]:
    return {
        # Always predicts the average. A model that can't beat this has learned nothing.
        "baseline": with_preparation(DummyClassifier(strategy="prior")),
        "logistic_regression": with_preparation(LogisticRegression(max_iter=1000)),
        "gradient_boosting": with_preparation(
            HistGradientBoostingClassifier(
                learning_rate=0.05, early_stopping=True, random_state=config.SEED
            )
        ),
    }
