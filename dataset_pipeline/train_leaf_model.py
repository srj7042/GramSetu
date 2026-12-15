"""Train a lightweight leaf Healthy vs Diseased CNN on GramSetu-Dataset and export to ONNX."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT_DIR / "GramSetu-Dataset"
SPLITS_CSV = DATASET_DIR / "metadata" / "splits.csv"
MODELS_DIR = ROOT_DIR / "backend" / "models"
ONNX_PATH = MODELS_DIR / "gramsetu_leaf_screen_v1.onnx"
METRICS_PATH = MODELS_DIR / "gramsetu_leaf_screen_v1_metrics.json"

IMG_SIZE = 128
EPOCHS = 18
BATCH_SIZE = 32
LR = 1e-3


class LeafScreenCNN(nn.Module):
    def __init__(self, num_classes: int = 2):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 24, kernel_size=3, padding=1),
            nn.BatchNorm2d(24),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            nn.Conv2d(24, 48, kernel_size=3, padding=1),
            nn.BatchNorm2d(48),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            nn.Conv2d(48, 96, kernel_size=3, padding=1),
            nn.BatchNorm2d(96),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),

            nn.Conv2d(96, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d(1),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.25),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


def load_splits() -> dict[str, tuple[torch.Tensor, torch.Tensor]]:
    buckets: dict[str, tuple[list[np.ndarray], list[int]]] = {
        "train": ([], []),
        "val": ([], []),
        "test": ([], []),
    }
    with open(SPLITS_CSV, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            sp = row["split"]
            img_path = DATASET_DIR / row["processed_path"]
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            resized = cv2.resize(rgb, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            nchw = np.transpose(resized, (2, 0, 1))
            label = 0 if row["health_status"] == "healthy" else 1
            buckets[sp][0].append(nchw)
            buckets[sp][1].append(label)

    result = {}
    for sp, (xs, ys) in buckets.items():
        result[sp] = (
            torch.from_numpy(np.stack(xs, axis=0)),
            torch.tensor(ys, dtype=torch.long),
        )
    return result


def evaluate(model: nn.Module, x: torch.Tensor, y: torch.Tensor, device: torch.device) -> dict:
    model.eval()
    with torch.no_grad():
        logits = model(x.to(device)).cpu()
        preds = logits.argmax(dim=1)
    acc = float((preds == y).float().mean().item())
    h_mask = y == 0
    d_mask = y == 1
    h_rec = float((preds[h_mask] == 0).float().mean().item()) if h_mask.any() else 0.0
    d_rec = float((preds[d_mask] == 1).float().mean().item()) if d_mask.any() else 0.0
    bal_acc = 0.5 * (h_rec + d_rec)
    return {
        "accuracy": round(acc, 4),
        "healthy_recall": round(h_rec, 4),
        "diseased_recall": round(d_rec, 4),
        "balanced_accuracy": round(bal_acc, 4),
    }


def main() -> None:
    torch.manual_seed(42)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Loading dataset splits on {device}...")
    splits = load_splits()
    x_train, y_train = splits["train"]
    x_val, y_val = splits["val"]
    x_test, y_test = splits["test"]
    print(f"Counts -> train: {len(y_train)}, val: {len(y_val)}, test: {len(y_test)}")

    n_healthy = int((y_train == 0).sum().item())
    n_diseased = int((y_train == 1).sum().item())
    weights = torch.tensor([len(y_train) / (2.0 * n_healthy), len(y_train) / (2.0 * n_diseased)], device=device)

    model = LeafScreenCNN(num_classes=2).to(device)
    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    loader = DataLoader(TensorDataset(x_train, y_train), batch_size=BATCH_SIZE, shuffle=True)

    best_bal = -1.0
    best_state = None

    for epoch in range(1, EPOCHS + 1):
        model.train()
        for bx, by in loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            loss = criterion(model(bx), by)
            loss.backward()
            optimizer.step()

        val_m = evaluate(model, x_val, y_val, device)
        if val_m["balanced_accuracy"] > best_bal:
            best_bal = val_m["balanced_accuracy"]
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
        if epoch % 3 == 0 or epoch == EPOCHS:
            print(f"Epoch {epoch:02d}/{EPOCHS} | val_acc={val_m['accuracy']:.3f} | val_bal={val_m['balanced_accuracy']:.3f} (H={val_m['healthy_recall']:.2f}, D={val_m['diseased_recall']:.2f})")

    assert best_state is not None
    model.load_state_dict(best_state)
    model.to("cpu").eval()

    test_m = evaluate(model, x_test, y_test, torch.device("cpu"))
    print("Test metrics:", test_m)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    dummy = torch.randn(1, 3, IMG_SIZE, IMG_SIZE)
    torch.onnx.export(
        model,
        dummy,
        str(ONNX_PATH),
        input_names=["input"],
        output_names=["output"],
        opset_version=13,
        dynamo=False,
    )
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "train_samples": int(len(y_train)),
                "val_samples": int(len(y_val)),
                "test_samples": int(len(y_test)),
                "best_val_balanced_accuracy": best_bal,
                "test_metrics": test_m,
            },
            f,
            indent=2,
        )
    print(f"Exported ONNX model to {ONNX_PATH} ({ONNX_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
