# ml-project

Binary classification on tables, with scikit-learn and Polars.

- `ml/config.py`: data file, target, feature columns, threshold
- `ml/data.py`: reading and checking data
- `ml/models.py`: the models to compare, each with its own preparation steps
- `ml/train.py`: cross-validate on training data, pick the best, score it once on held-out data
- `ml/evaluate.py`: metrics and feature importance
- `ml/store.py`: saving and loading models
- `ml/predict.py`: scoring new rows
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Rules:

- Don't use the test score to choose models, features or settings. Use the cross-validation scores.
- Anything learned from data (scaling, filling gaps, encoding) goes inside the pipeline in `models.py`.
- Only use columns known at prediction time.
- If rows are ordered in time or share a group (several per customer), replace the random split with
  a time or group split. Otherwise the scores will be too good.
- For regression, change the models in `models.py`, the metrics in `evaluate.py`, the stratified
  splits in `train.py`, the target check in `data.py` and `predict_proba` in `predict.py`.

Run `./check.sh` after changes.
