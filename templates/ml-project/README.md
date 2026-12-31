# My App

Trains a model that predicts yes or no, checks it honestly, and scores new data. You need
[uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run python -m ml.train
uv run python -m ml.predict data/customers.csv scored.csv
```

The sample data is made up: customers who may or may not leave. Scoring it only shows the command
working. To judge the model, use the "unseen rows" scores that training prints.

To use your own data, put a CSV or Parquet file in `data/`, then set the file, target and columns
in `ml/config.py`.

Each training run is saved in `models/` with a `report.json`. Only load models you trust. `./check.sh` runs every check.
