# My App

Trains a neural network to sort images into groups, on your own computer. You need
[uv](https://docs.astral.sh/uv/).

```sh
uv sync                                   # downloads PyTorch, which is large
uv run python -m dl.sample                # draws example images: circles, squares and triangles
uv run python -m dl.train
uv run python -m dl.predict photo.jpg     # or a folder
```

It uses the graphics chip in a Mac (M1 or later) or an NVIDIA card if there is one, and says which.

## Use your own images

1. Make one folder per group, such as `data/pets/cat/` and `data/pets/dog/`. The folder names become the
   answers.
2. In `dl/config.py`, set `DATA_DIR`. For photos, also set `MODEL = "resnet18"` and `IMAGE_SIZE = 224`.
3. Train. With `resnet18`, about 100 photos per group is a good start.

Judge it by the "unseen images" score, compared with always answering with the largest group. Exact copies
are left out, but near-copies aren't: several photos of the same thing, or frames of one video, make the
score look too good.

Each run is saved in `models/` with a `report.json`. Its `table` shows which groups get mixed up. `data/` and
`models/` aren't in git, so back them up yourself.

`./check.sh` runs every check.
