
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import matplotlib.pyplot as plt

from torch.utils.data import DataLoader

from convlstm_model import ConvLSTM
from convlstm_dataset import UrbanGrowthDataset


# ============================================================
# CONFIGURATION
# ============================================================

BATCH_SIZE = 8
THRESHOLD = 0.5

INPUT_CHANNELS = 6
HIDDEN_CHANNELS = 32

NUM_VISUALIZATIONS = 12


# ============================================================
# METRICS
# ============================================================

def calculate_metrics(tp, fp, tn, fn):

    epsilon = 1e-8

    accuracy = (tp + tn) / (
        tp + tn + fp + fn + epsilon
    )

    precision = tp / (tp + fp + epsilon)

    recall = tp / (tp + fn + epsilon)

    f1 = (
        2 * precision * recall
        / (precision + recall + epsilon)
    )

    iou = tp / (tp + fp + fn + epsilon)

    specificity = tn / (tn + fp + epsilon)

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "iou": float(iou),
        "specificity": float(specificity)
    }


# ============================================================
# CHECKPOINT LOADING
# ============================================================

def load_checkpoint(path, device):

    try:
        checkpoint = torch.load(
            path,
            map_location=device,
            weights_only=True
        )

    except TypeError:
        # Compatibility with older PyTorch versions.
        checkpoint = torch.load(
            path,
            map_location=device
        )

    config = checkpoint.get("model_config", {})

    input_channels = config.get(
        "input_channels",
        INPUT_CHANNELS
    )

    hidden_channels = config.get(
        "hidden_channels",
        HIDDEN_CHANNELS
    )

    model = ConvLSTM(
        input_channels=input_channels,
        hidden_channels=hidden_channels
    )

    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    model.to(device)
    model.eval()

    return model, checkpoint


# ============================================================
# EVALUATION
# ============================================================

def evaluate_model(model, loader, device):

    criterion = nn.BCEWithLogitsLoss()

    total_loss = 0.0
    total_samples = 0

    tp = 0
    fp = 0
    tn = 0
    fn = 0

    all_probabilities = []
    all_predictions = []
    all_targets = []

    with torch.inference_mode():

        for x, y in loader:

            x = x.to(device)
            y = y.to(device)

            logits = model(x)

            loss = criterion(logits, y)

            probabilities = torch.sigmoid(logits)

            predictions = (
                probabilities >= THRESHOLD
            )

            targets = y >= 0.5

            batch_size = x.size(0)

            total_loss += loss.item() * batch_size
            total_samples += batch_size

            tp += (
                predictions & targets
            ).sum().item()

            fp += (
                predictions & ~targets
            ).sum().item()

            tn += (
                ~predictions & ~targets
            ).sum().item()

            fn += (
                ~predictions & targets
            ).sum().item()

            all_probabilities.append(
                probabilities.cpu().numpy()
            )

            all_predictions.append(
                predictions.cpu().numpy()
            )

            all_targets.append(
                targets.cpu().numpy()
            )

    average_loss = total_loss / total_samples

    metrics = calculate_metrics(
        tp, fp, tn, fn
    )

    metrics["test_loss"] = float(average_loss)

    arrays = {
        "probabilities": np.concatenate(
            all_probabilities, axis=0
        ),

        "predictions": np.concatenate(
            all_predictions, axis=0
        ),

        "targets": np.concatenate(
            all_targets, axis=0
        )
    }

    confusion = {
        "true_positive": int(tp),
        "false_positive": int(fp),
        "true_negative": int(tn),
        "false_negative": int(fn)
    }

    return metrics, confusion, arrays


# ============================================================
# SAVE CONFUSION MATRIX
# ============================================================

def save_confusion_matrix(confusion, output_dir):

    matrix = np.array([
        [
            confusion["true_negative"],
            confusion["false_positive"]
        ],
        [
            confusion["false_negative"],
            confusion["true_positive"]
        ]
    ])

    df = pd.DataFrame(
        matrix,
        index=["Actual Non-urban", "Actual Urban"],
        columns=["Predicted Non-urban", "Predicted Urban"]
    )

    csv_path = output_dir / "confusion_matrix.csv"

    df.to_csv(csv_path)

    plt.figure(figsize=(7, 6))

    plt.imshow(matrix, cmap="Blues")

    plt.title("ConvLSTM Test Confusion Matrix")

    plt.xticks(
        [0, 1],
        ["Non-urban", "Urban"]
    )

    plt.yticks(
        [0, 1],
        ["Non-urban", "Urban"]
    )

    plt.xlabel("Predicted class")
    plt.ylabel("Actual class")

    for i in range(2):
        for j in range(2):

            plt.text(
                j,
                i,
                f"{matrix[i, j]:,}",
                ha="center",
                va="center",
                fontsize=13
            )

    plt.tight_layout()

    plt.savefig(
        output_dir / "confusion_matrix.png",
        dpi=300
    )

    plt.close()


# ============================================================
# SAVE METRICS
# ============================================================

def save_metrics(metrics, confusion, checkpoint, output_dir):

    report = {
        "project": "Bengaluru Urban Growth Prediction",
        "model": "ConvLSTM",
        "evaluation": "Independent test evaluation",
        "input_years": [2021, 2023],
        "target_year": 2025,
        "checkpoint_epoch": int(checkpoint["epoch"]),
        "checkpoint_validation_loss": float(
            checkpoint["validation_loss"]
        ),
        "classification_threshold": THRESHOLD,
        "metrics": metrics,
        "confusion_matrix": confusion
    }

    with open(
        output_dir / "evaluation_report.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )

    # Human-readable report
    with open(
        output_dir / "evaluation_report.txt",
        "w",
        encoding="utf-8"
    ) as file:

        file.write("=" * 60 + "\n")
        file.write("CONVLSTM TEST EVALUATION REPORT\n")
        file.write("=" * 60 + "\n\n")

        file.write("Prediction: 2021 + 2023 -> 2025\n")

        file.write(
            f"Checkpoint epoch: {checkpoint['epoch']}\n"
        )

        file.write(
            f"Best validation loss: "
            f"{checkpoint['validation_loss']:.6f}\n\n"
        )

        file.write("EVALUATION METRICS\n")
        file.write("-" * 60 + "\n")

        for name, value in metrics.items():

            file.write(
                f"{name:20s}: {value:.6f}\n"
            )

        file.write("\nCONFUSION MATRIX\n")
        file.write("-" * 60 + "\n")

        for name, value in confusion.items():

            file.write(
                f"{name:20s}: {value:,}\n"
            )

        file.write("\n" + "=" * 60 + "\n")


# ============================================================
# SAVE PREDICTIONS
# ============================================================

def save_predictions(arrays, output_dir):

    np.savez_compressed(
        output_dir / "test_predictions.npz",

        probabilities=arrays["probabilities"].astype(
            np.float32
        ),

        predictions=arrays["predictions"].astype(
            np.uint8
        ),

        targets=arrays["targets"].astype(
            np.uint8
        )
    )


# ============================================================
# VISUALIZE PREDICTIONS
# ============================================================

def visualize_predictions(arrays, output_dir):

    probabilities = arrays["probabilities"]
    predictions = arrays["predictions"]
    targets = arrays["targets"]

    count = min(
        NUM_VISUALIZATIONS,
        len(targets)
    )

    figure, axes = plt.subplots(
        count,
        3,
        figsize=(12, 4 * count),
        squeeze=False
    )

    for index in range(count):

        actual = targets[index, 0]

        predicted = predictions[index, 0]

        probability = probabilities[index, 0]

        axes[index, 0].imshow(
            actual,
            cmap="gray",
            vmin=0,
            vmax=1
        )

        axes[index, 0].set_title(
            f"Actual Urban Mask - Sample {index}"
        )

        axes[index, 1].imshow(
            predicted,
            cmap="gray",
            vmin=0,
            vmax=1
        )

        axes[index, 1].set_title(
            "Predicted Urban Mask"
        )

        axes[index, 2].imshow(
            probability,
            cmap="viridis",
            vmin=0,
            vmax=1
        )

        axes[index, 2].set_title(
            "Predicted Urban Probability"
        )

        for ax in axes[index]:
            ax.axis("off")

    figure.suptitle(
        "ConvLSTM: Actual vs Predicted Urban Maps (2025)",
        fontsize=16
    )

    figure.tight_layout()

    figure.savefig(
        output_dir / "prediction_visualizations.png",
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(figure)


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data-dir",
        required=True
    )

    parser.add_argument(
        "--checkpoint",
        required=True
    )

    parser.add_argument(
        "--output-dir",
        default="outputs/phase3/evaluation"
    )

    args = parser.parse_args()

    data_dir = Path(args.data_dir)

    checkpoint_path = Path(args.checkpoint)

    output_dir = Path(args.output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 65)
    print("CONVLSTM INDEPENDENT TEST EVALUATION")
    print("=" * 65)

    # --------------------------------------------------------
    # DEVICE
    # --------------------------------------------------------

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print(f"\nDevice: {device}")

    if device.type == "cuda":

        print(
            f"GPU: {torch.cuda.get_device_name(0)}"
        )

    # --------------------------------------------------------
    # LOAD MODEL
    # --------------------------------------------------------

    print("\nLoading best model checkpoint...")

    model, checkpoint = load_checkpoint(
        checkpoint_path,
        device
    )

    print(
        f"Checkpoint epoch: {checkpoint['epoch']}"
    )

    print(
        "Best validation loss:",
        f"{checkpoint['validation_loss']:.6f}"
    )

    # --------------------------------------------------------
    # LOAD TEST DATA
    # --------------------------------------------------------

    print("\nLoading independent test dataset...")

    test_dataset = UrbanGrowthDataset(
        data_dir,
        "test"
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    print(f"\nTest samples: {len(test_dataset)}")
    print(f"Batch size: {BATCH_SIZE}")

    # --------------------------------------------------------
    # RUN EVALUATION
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("RUNNING TEST EVALUATION")
    print("=" * 65)

    metrics, confusion, arrays = evaluate_model(
        model,
        test_loader,
        device
    )

    # --------------------------------------------------------
    # DISPLAY RESULTS
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("TEST EVALUATION RESULTS")
    print("=" * 65)

    print("\nPrediction: 2021 + 2023 -> 2025")

    for name, value in metrics.items():

        print(f"{name:20s}: {value:.6f}")

    print("\nCONFUSION MATRIX COUNTS")

    for name, value in confusion.items():

        print(f"{name:20s}: {value:,}")

    # --------------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------------

    print("\nSaving evaluation results...")

    save_metrics(
        metrics,
        confusion,
        checkpoint,
        output_dir
    )

    save_confusion_matrix(
        confusion,
        output_dir
    )

    save_predictions(
        arrays,
        output_dir
    )

    visualize_predictions(
        arrays,
        output_dir
    )

    # --------------------------------------------------------
    # COMPLETION
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("EVALUATION COMPLETED SUCCESSFULLY")
    print("=" * 65)

    print(f"\nResults directory: {output_dir}")

    print("\nGenerated files:")

    for file in sorted(output_dir.iterdir()):

        if file.is_file():
            print(f"  {file.name}")

    print("\nTEST EVALUATION COMPLETED")


if __name__ == "__main__":
    main()
