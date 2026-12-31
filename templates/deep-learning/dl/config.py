"""The settings you're most likely to change. Start here for a new problem."""

from pathlib import Path

ROOT = Path(__file__).parent.parent
# One folder per group, named after it: data/shapes/circle/1.png
DATA_DIR = ROOT / "data" / "shapes"
MODELS_DIR = ROOT / "models"

# "small" learns from nothing, and suits simple pictures. "resnet18" already knows what photos look
# like, so it needs far fewer of them. It's downloaded on first use (45 MB); set IMAGE_SIZE to 224.
MODEL = "small"
IMAGE_SIZE = 64

BATCH_SIZE = 32
LEARNING_RATE = 1e-3
MAX_EPOCHS = 30
# Stop when this many rounds in a row bring no improvement.
PATIENCE = 8

# Shares of the images kept out of training: one to choose the best round, one for the final score.
VALIDATION_SHARE = 0.15
TEST_SHARE = 0.15
SEED = 42
