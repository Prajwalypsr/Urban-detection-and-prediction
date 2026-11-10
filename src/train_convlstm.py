
import argparse
import csv
import random
import time

from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from convlstm_model import ConvLSTM
from convlstm_dataset import UrbanGrowthDataset


# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42

BATCH_SIZE = 8
EPOCHS = 50

LEARNING_RATE = 0.001
PATIENCE = 10

INPUT_CHANNELS = 6
HIDDEN_CHANNELS = 32

THRESHOLD = 0.5


# ============================================================
# REPRODUCIBILITY
# ============================================================

def set_seed(seed=42):

    random.seed(seed)
    np.random.seed(seed)

    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ============================================================
# METRIC CALCULATION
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

    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "iou": iou
    }


# ============================================================
# TRAINING / VALIDATION EPOCH
# ============================================================

def run_epoch(
    model,
    loader,
    criterion,
    device,
    optimizer=None
):

    training = optimizer is not None

    if training:
        model.train()
    else:
        model.eval()

    total_loss = 0.0
    total_samples = 0

    tp = 0
    fp = 0
    tn = 0
    fn = 0

    context = torch.enable_grad() if training else torch.no_grad()

    with context:

        for x, y in loader:

            x = x.to(
                device,
                non_blocking=True
            )

            y = y.to(
                device,
                non_blocking=True
            )

            if training:
                optimizer.zero_grad(set_to_none=True)

            logits = model(x)

            loss = criterion(logits, y)

            if training:

                loss.backward()

                optimizer.step()

            batch_size = x.size(0)

            total_loss += loss.item() * batch_size
            total_samples += batch_size

            # Convert logits into binary predictions.
            predictions = logits >= 0
            targets = y >= 0.5

            tp += (predictions & targets).sum().item()
            fp += (predictions & ~targets).sum().item()
            tn += (~predictions & ~targets).sum().item()
            fn += (~predictions & targets).sum().item()

    average_loss = total_loss / total_samples

    metrics = calculate_metrics(tp, fp, tn, fn)

    return average_loss, metrics


# ============================================================
# SAVE TRAINING HISTORY
# ============================================================

def save_history(history, output_path):

    fieldnames = [
        "epoch",
        "train_loss",
        "validation_loss",
        "train_accuracy",
        "validation_accuracy",
        "train_precision",
        "validation_precision",
        "train_recall",
        "validation_recall",
        "train_f1",
        "validation_f1",
        "train_iou",
        "validation_iou"
    ]

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(history)


# ============================================================
# MAIN TRAINING
# ============================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data-dir",
        type=str,
        required=True
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="models/convlstm"
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE
    )

    parser.add_argument(
        "--epochs",
        type=int,
        default=EPOCHS
    )

    args = parser.parse_args()

    set_seed(SEED)

    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # --------------------------------------------------------
    # DEVICE
    # --------------------------------------------------------

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    print("=" * 65)
    print("CONVLSTM URBAN GROWTH MODEL TRAINING")
    print("=" * 65)

    print(f"\nDevice: {device}")

    if device.type == "cuda":
        print(
            f"GPU: {torch.cuda.get_device_name(0)}"
        )

    # --------------------------------------------------------
    # DATASET LOADING
    # --------------------------------------------------------

    print("\nLoading datasets...")

    train_dataset = UrbanGrowthDataset(
        data_dir,
        "train"
    )

    validation_dataset = UrbanGrowthDataset(
        data_dir,
        "validation"
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=(device.type == "cuda")
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=(device.type == "cuda")
    )

    print("\nDataset summary:")
    print(f"Training samples: {len(train_dataset)}")
    print(f"Validation samples: {len(validation_dataset)}")
    print(f"Batch size: {args.batch_size}")

    # --------------------------------------------------------
    # MODEL
    # --------------------------------------------------------

    model = ConvLSTM(
        input_channels=INPUT_CHANNELS,
        hidden_channels=HIDDEN_CHANNELS
    ).to(device)

    total_parameters = sum(
        p.numel()
        for p in model.parameters()
        if p.requires_grad
    )

    print("\nModel configuration:")
    print(f"Input channels: {INPUT_CHANNELS}")
    print(f"Hidden channels: {HIDDEN_CHANNELS}")
    print(f"Parameters: {total_parameters:,}")

    # --------------------------------------------------------
    # LOSS AND OPTIMIZER
    # --------------------------------------------------------

    criterion = nn.BCEWithLogitsLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE
    )

    # --------------------------------------------------------
    # TRAINING SETUP
    # --------------------------------------------------------

    best_validation_loss = float("inf")
    epochs_without_improvement = 0

    history = []

    best_model_path = (
        output_dir / "best_convlstm.pth"
    )

    history_path = (
        output_dir / "training_history.csv"
    )

    print("\nTraining configuration:")
    print(f"Maximum epochs: {args.epochs}")
    print(f"Learning rate: {LEARNING_RATE}")
    print(f"Loss: BCEWithLogitsLoss")
    print(f"Optimizer: Adam")
    print(f"Early stopping patience: {PATIENCE}")

    print("\n" + "=" * 65)
    print("STARTING TRAINING")
    print("=" * 65)

    # --------------------------------------------------------
    # EPOCH LOOP
    # --------------------------------------------------------

    for epoch in range(1, args.epochs + 1):

        start_time = time.time()

        print(f"\nEPOCH {epoch}/{args.epochs}")
        print("-" * 65)

        # Training
        train_loss, train_metrics = run_epoch(
            model,
            train_loader,
            criterion,
            device,
            optimizer=optimizer
        )

        # Validation
        validation_loss, validation_metrics = run_epoch(
            model,
            validation_loader,
            criterion,
            device,
            optimizer=None
        )

        epoch_time = time.time() - start_time

        print(f"Training loss:    {train_loss:.6f}")
        print(f"Validation loss:  {validation_loss:.6f}")

        print("\nTraining metrics:")
        print(f"Accuracy:  {train_metrics['accuracy']:.4f}")
        print(f"Precision: {train_metrics['precision']:.4f}")
        print(f"Recall:    {train_metrics['recall']:.4f}")
        print(f"F1-score:  {train_metrics['f1']:.4f}")
        print(f"IoU:       {train_metrics['iou']:.4f}")

        print("\nValidation metrics:")
        print(f"Accuracy:  {validation_metrics['accuracy']:.4f}")
        print(f"Precision: {validation_metrics['precision']:.4f}")
        print(f"Recall:    {validation_metrics['recall']:.4f}")
        print(f"F1-score:  {validation_metrics['f1']:.4f}")
        print(f"IoU:       {validation_metrics['iou']:.4f}")

        print(f"\nEpoch time: {epoch_time:.2f} seconds")

        # ----------------------------------------------------
        # RECORD HISTORY
        # ----------------------------------------------------

        history.append({

            "epoch": epoch,

            "train_loss": train_loss,
            "validation_loss": validation_loss,

            "train_accuracy": train_metrics["accuracy"],
            "validation_accuracy": validation_metrics["accuracy"],

            "train_precision": train_metrics["precision"],
            "validation_precision": validation_metrics["precision"],

            "train_recall": train_metrics["recall"],
            "validation_recall": validation_metrics["recall"],

            "train_f1": train_metrics["f1"],
            "validation_f1": validation_metrics["f1"],

            "train_iou": train_metrics["iou"],
            "validation_iou": validation_metrics["iou"]
        })

        save_history(history, history_path)

        # ----------------------------------------------------
        # CHECKPOINT
        # ----------------------------------------------------

        if validation_loss < best_validation_loss:

            best_validation_loss = validation_loss

            epochs_without_improvement = 0

            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "validation_loss": validation_loss,
                    "model_config": {
                        "input_channels": INPUT_CHANNELS,
                        "hidden_channels": HIDDEN_CHANNELS
                    }
                },
                best_model_path
            )

            print("\nBEST MODEL CHECKPOINT SAVED")

        else:

            epochs_without_improvement += 1

            print(
                "\nNo validation improvement: "
                f"{epochs_without_improvement}/{PATIENCE}"
            )

        # ----------------------------------------------------
        # EARLY STOPPING
        # ----------------------------------------------------

        if epochs_without_improvement >= PATIENCE:

            print("\nEARLY STOPPING ACTIVATED")
            break

    # --------------------------------------------------------
    # TRAINING COMPLETED
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("TRAINING COMPLETED")
    print("=" * 65)

    print(f"Best validation loss: {best_validation_loss:.6f}")

    print(f"Best model: {best_model_path}")
    print(f"Training history: {history_path}")

    print("\nTEST DATASET WAS NOT USED DURING TRAINING.")

    print("\nPHASE 3 TRAINING STEP COMPLETED")


if __name__ == "__main__":
    main()
