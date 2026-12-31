"""Trains a model, keeps its best round, then scores it on images it has never seen.

uv run python -m dl.train [--data folder]
"""

import argparse
import copy
from datetime import UTC, datetime
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

from dl import config
from dl.data import Images, split
from dl.model import Details, best_device, build, save


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[float, list]:
    """The average loss, and a table: rows are the real groups, columns the predicted ones."""
    model.eval()
    total, table = 0.0, None
    with torch.inference_mode():
        for images, labels in loader:
            scores = model(images.to(device)).cpu()
            total += nn.functional.cross_entropy(scores, labels, reduction="sum").item()
            if table is None:
                table = torch.zeros(scores.shape[1], scores.shape[1], dtype=torch.int64)
            for actual, predicted in zip(labels, scores.argmax(1), strict=True):
                table[actual, predicted] += 1
    if table is None:
        raise ValueError("There are no images to score")
    return total / int(table.sum()), table.tolist()


def accuracy(table: list[list[int]]) -> float:
    return sum(row[i] for i, row in enumerate(table)) / sum(map(sum, table))


def train(data_dir: Path, models_dir: Path, device: torch.device | None = None) -> dict:
    torch.manual_seed(config.SEED)
    device = device or best_device()
    parts = split(data_dir)
    size = config.IMAGE_SIZE

    def loader(items: list, training: bool = False) -> DataLoader:
        # A last batch of one image would break training, so it's left out of that round.
        lonely = training and len(items) > 1 and len(items) % config.BATCH_SIZE == 1
        images = Images(items, size, training)
        return DataLoader(images, config.BATCH_SIZE, shuffle=training, drop_last=lonely)

    training, validation = loader(parts.train, training=True), loader(parts.validation)
    model = build(config.MODEL, len(parts.classes), pretrained=True).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.LEARNING_RATE)
    # Smaller and smaller steps, so later rounds settle instead of jumping around.
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, config.MAX_EPOCHS)
    # Groups with few images count for more, or the model would mostly guess the largest group.
    counts = torch.bincount(torch.tensor([label for _, label in parts.train])).float()
    loss_function = nn.CrossEntropyLoss(weight=(counts.sum() / (len(counts) * counts)).to(device))
    print(f"Training on {device} with {len(parts.train)} images of: {', '.join(parts.classes)}")

    best_loss, best_epoch, best_weights = float("inf"), 0, {}
    for epoch in range(1, config.MAX_EPOCHS + 1):
        model.train()
        for images, labels in training:
            optimizer.zero_grad()
            loss_function(model(images.to(device)), labels.to(device)).backward()
            optimizer.step()
        schedule.step()
        loss, table = evaluate(model, validation, device)
        print(f"Round {epoch:3}: loss {loss:.3f}, {accuracy(table):.1%} right")
        if loss < best_loss:
            best_loss, best_epoch = loss, epoch
            best_weights = copy.deepcopy(model.state_dict())
        elif epoch - best_epoch >= config.PATIENCE:
            break
    if not best_weights:
        raise RuntimeError("Training failed: the loss isn't a number. Lower LEARNING_RATE.")

    model.load_state_dict(best_weights)
    # The test images play no part in training or choosing, so this score is an honest estimate.
    _, table = evaluate(model, loader(parts.test), device)
    folder = models_dir / datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
    report = {
        "folder": str(folder),
        "best_round": best_epoch,
        "test_images": len(parts.test),
        "test_accuracy": accuracy(table),
        # What always answering with the largest group would score.
        "largest_group": max(map(sum, table)) / len(parts.test),
        "right_per_group": {
            name: row[i] / sum(row)
            for i, (name, row) in enumerate(zip(parts.classes, table, strict=True))
        },
        "table": table,
    }
    save(model.cpu(), Details(config.MODEL, size, parts.classes), report, folder)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train an image model")
    parser.add_argument("--data", type=Path, default=config.DATA_DIR)
    args = parser.parse_args()
    try:
        report = train(args.data, config.MODELS_DIR)
    except ValueError as error:
        raise SystemExit(str(error)) from error

    print(f"\nOn {report['test_images']} unseen images: {report['test_accuracy']:.1%} right")
    print(f"Always answering with the largest group: {report['largest_group']:.1%}")
    for name, share in report["right_per_group"].items():
        print(f"  {name:20} {share:.1%} right")
    print(f"Saved to {report['folder']}")


if __name__ == "__main__":
    main()
