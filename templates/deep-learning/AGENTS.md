# deep-learning

PyTorch. Sorts images into groups.

- `dl/config.py`: data folder, model and training settings
- `dl/data.py`: finds, splits and prepares images
- `dl/model.py`: the networks, saving and loading
- `dl/train.py`: training loop, best round, final score
- `dl/predict.py`: uses a saved model on new images
- `dl/sample.py`: draws the example images. Delete it once there's real data
- `tests/`: train a tiny model on the CPU
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Rules:

- The test images are only for the final score. Never use them to choose a model or a setting.
- Prediction must prepare images exactly as `preparation(training=False)` does.
- `details.json` is saved with each model, so old models keep loading after `config.py` changes. Add to
  it anything else that's needed to rebuild a model.
- Load weights with `weights_only=True`: other files can run hidden code.
- For other kinds of data (text, sound, tables), replace `data.py` and `model.py`. The rest mostly stays.
- For tables of numbers, simpler models usually win. Use the `ml-project` template instead.

Run `./check.sh` after changes.
