#!/usr/bin/env python3
"""
Calibrate the urban classification threshold on the Phase 3 VALIDATION split.

This script deliberately does not use the independent test split.
It loads the Phase 3 checkpoint, predicts validation patches, and evaluates
pixel-level metrics over a threshold grid.

Run from the project root:
python src/calibrate_threshold.py \
  --data-dir outputs/phase2/convlstm_patches \
  --checkpoint models/convlstm/best_convlstm.pth \
  --output-dir outputs/phase4/threshold_calibration
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from convlstm_model import ConvLSTM
from convlstm_dataset import UrbanGrowthDataset


DEFAULT_THRESHOLDS = [round(float(x), 2) for x in np.arange(0.10, 0.901, 0.05)]


def parse_args():
    parser = argparse.ArgumentParser(
        description="Select a classification threshold using validation data only."
    )
    parser.add_argument(
        "--data-dir",
        default="outputs/phase2/convlstm_patches",
        help="Phase 2 patch dataset directory.",
    )
    parser.add_argument(
        "--checkpoint",
        default="models/convlstm/best_convlstm.pth",
        help="Phase 3 best_convlstm.pth checkpoint.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/phase4/threshold_calibration",
    )
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument(
        "--thresholds",
        nargs="+",
        type=float,
        default=DEFAULT_THRESHOLDS,
    )
    return parser.parse_args()


def load_model(checkpoint_path, device):
    try:
        checkpoint = torch.load(
            checkpoint_path, map_location=device, weights_only=True
        )
    except TypeError:
        checkpoint = torch.load(checkpoint_path, map_location=device)

    if "model_state_dict" not in checkpoint:
        raise KeyError("Checkpoint missing model_state_dict.")

    config = checkpoint.get("model_config", {})
    input_channels = int(config.get("input_channels", 6))
    hidden_channels = int(config.get("hidden_channels", 32))

    model = ConvLSTM(
        input_channels=input_channels,
        hidden_channels=hidden_channels,
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"], strict=True)
    model.eval()
    return model, checkpoint


def calculate_metrics(probabilities, targets, threshold):
    predicted = probabilities >= threshold
    actual = targets >= 0.5

    tp = int(np.count_nonzero(predicted & actual))
    fp = int(np.count_nonzero(predicted & ~actual))
    tn = int(np.count_nonzero(~predicted & ~actual))
    fn = int(np.count_nonzero(~predicted & actual))

    eps = 1e-12
    precision = tp / (tp + fp + eps)
    recall = tp / (tp + fn + eps)
    specificity = tn / (tn + fp + eps)
    f1 = 2 * precision * recall / (precision + recall + eps)
    iou = tp / (tp + fp + fn + eps)
    accuracy = (tp + tn) / (tp + tn + fp + fn + eps)

    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "specificity": float(specificity),
        "f1_score": float(f1),
        "iou": float(iou),
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "predicted_urban_percentage": float(100.0 * np.mean(predicted)),
        "actual_urban_percentage": float(100.0 * np.mean(actual)),
    }


def main():
    args = parse_args()

    if args.batch_size < 1:
        raise ValueError("--batch-size must be positive.")
    if not args.thresholds or any(not 0.0 < t < 1.0 for t in args.thresholds):
        raise ValueError("All thresholds must be strictly between 0 and 1.")
    if len(set(args.thresholds)) != len(args.thresholds):
        raise ValueError("Thresholds must be unique.")

    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.exists():
        raise FileNotFoundError(checkpoint_path)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("=" * 70)
    print("VALIDATION-ONLY THRESHOLD CALIBRATION")
    print("=" * 70)
    print(f"Device: {device}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    model, checkpoint = load_model(checkpoint_path, device)
    print(f"Checkpoint epoch: {checkpoint.get('epoch', 'unknown')}")
    print(f"Checkpoint validation loss: {checkpoint.get('validation_loss', 'unknown')}")

    validation_dataset = UrbanGrowthDataset(args.data_dir, "validation")
    loader = DataLoader(
        validation_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=(device.type == "cuda"),
    )
    print(f"Validation samples: {len(validation_dataset)}")

    all_probabilities = []
    all_targets = []

    with torch.inference_mode():
        for batch_index, (x, y) in enumerate(loader, start=1):
            x = x.to(device, non_blocking=True)
            logits = model(x)
            probabilities = torch.sigmoid(logits).cpu().numpy()
            targets = y.cpu().numpy()

            all_probabilities.append(probabilities.astype(np.float32))
            all_targets.append(targets.astype(np.uint8))

            if batch_index % 20 == 0:
                print(f"Processed validation batches: {batch_index}")

    probabilities = np.concatenate(all_probabilities, axis=0)
    targets = np.concatenate(all_targets, axis=0)

    if probabilities.shape != targets.shape:
        raise RuntimeError(
            f"Probability/target shape mismatch: {probabilities.shape} vs {targets.shape}"
        )

    results = [
        calculate_metrics(probabilities, targets, threshold)
        for threshold in sorted(args.thresholds)
    ]

    # Select threshold by validation F1. If tied, prefer higher IoU, then
    # the threshold closest to 0.5. This is a declared selection rule.
    best = sorted(
        results,
        key=lambda row: (
            row["f1_score"],
            row["iou"],
            -abs(row["threshold"] - 0.5),
        ),
        reverse=True,
    )[0]

    csv_path = output_dir / "validation_threshold_sensitivity.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    npz_path = output_dir / "validation_predictions.npz"
    np.savez_compressed(
        npz_path,
        probabilities=probabilities,
        targets=targets,
    )

    report = {
        "project": "Bengaluru Urban Growth Prediction",
        "dataset_split": "validation",
        "purpose": "classification threshold calibration",
        "checkpoint_epoch": checkpoint.get("epoch"),
        "checkpoint_validation_loss": checkpoint.get("validation_loss"),
        "validation_samples": int(probabilities.shape[0]),
        "validation_pixel_count": int(probabilities.size),
        "threshold_selection_rule": (
            "Maximum validation F1-score; ties resolved by higher IoU, "
            "then threshold closest to 0.5."
        ),
        "selected_threshold": best["threshold"],
        "selected_validation_metrics": best,
        "threshold_results": results,
        "test_split_used": False,
        "warning": (
            "Threshold selection is based on validation data. Do not use "
            "these validation metrics as independent test performance. "
            "The already reported Phase 3 test evaluation remains at threshold 0.5."
        ),
    }

    json_path = output_dir / "validation_threshold_calibration.json"
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nThreshold results:")
    print(
        f"{'Threshold':>10} {'F1':>9} {'IoU':>9} "
        f"{'Precision':>11} {'Recall':>9} {'Urban %':>10}"
    )
    for row in results:
        marker = "  <-- selected" if row["threshold"] == best["threshold"] else ""
        print(
            f"{row['threshold']:>10.2f} "
            f"{row['f1_score']:>9.4f} "
            f"{row['iou']:>9.4f} "
            f"{row['precision']:>11.4f} "
            f"{row['recall']:>9.4f} "
            f"{row['predicted_urban_percentage']:>9.2f}%{marker}"
        )

    print("\nSelected threshold (validation F1):", best["threshold"])
    print("Selected validation F1:", f"{best['f1_score']:.4f}")
    print(f"\nCSV:  {csv_path}")
    print(f"JSON: {json_path}")
    print(f"NPZ:  {npz_path}")
    print("\nIndependent test data was NOT loaded or used.")


if __name__ == "__main__":
    main()
