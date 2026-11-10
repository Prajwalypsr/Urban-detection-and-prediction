#!/usr/bin/env python3
"""
Generate a one-step future urban mask with the trained Bengaluru ConvLSTM.

Expected inputs:
  - normalized 2023 Landsat raster (6 bands)
  - normalized 2025 Landsat raster (6 bands)
  - Phase 2 common temporal validity mask (1 band; 1 = valid)
  - Phase 3 best_convlstm.pth checkpoint

The model predicts an urban probability map for the next time step.
This script does not recursively forecast multiple future years.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rasterio
import torch
from rasterio.windows import Window

from convlstm_model import ConvLSTM


PATCH_SIZE = 64
STRIDE = 32
SPATIAL_TILE_SIZE = 256
INPUT_CHANNELS = 6
HIDDEN_CHANNELS = 32
DEFAULT_THRESHOLD = 0.5


def parse_args():
    parser = argparse.ArgumentParser(
        description="Predict the next-step Bengaluru urban mask using ConvLSTM."
    )
    parser.add_argument(
        "--image-2023",
        required=True,
        help="Path to Bengaluru_2023_normalized.tif",
    )
    parser.add_argument(
        "--image-2025",
        required=True,
        help="Path to Bengaluru_2025_normalized.tif",
    )
    parser.add_argument(
        "--valid-mask",
        required=True,
        help="Path to common_temporal_validity_mask.tif (1 = valid).",
    )
    parser.add_argument(
        "--checkpoint",
        default="models/convlstm/best_convlstm.pth",
        help="Path to best_convlstm.pth.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/phase4",
        help="Directory for prediction GeoTIFFs and report.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help="Probability threshold for urban classification (default: 0.5).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=8,
        help="Number of 64x64 patches per inference batch.",
    )
    return parser.parse_args()


def validate_raster_grid(reference, candidate, description):
    if (
        candidate.width != reference.width
        or candidate.height != reference.height
        or candidate.crs != reference.crs
        or candidate.transform != reference.transform
    ):
        raise ValueError(
            f"{description} does not match the reference raster grid "
            "(dimensions, CRS, or transform mismatch)."
        )


def patch_starts(length):
    """Patch starts with the requested stride, including the far edge."""
    if length < PATCH_SIZE:
        return []
    starts = list(range(0, length - PATCH_SIZE + 1, STRIDE))
    final_start = length - PATCH_SIZE
    if starts[-1] != final_start:
        starts.append(final_start)
    return starts


def main():
    args = parse_args()

    if not 0.0 < args.threshold < 1.0:
        raise ValueError("--threshold must be between 0 and 1.")
    if args.batch_size < 1:
        raise ValueError("--batch-size must be at least 1.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("=" * 68)
    print("BENGALURU FUTURE URBAN PREDICTION")
    print("=" * 68)
    print(f"Device: {device}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint_path}")

    try:
        checkpoint = torch.load(
            checkpoint_path, map_location=device, weights_only=True
        )
    except TypeError:
        # Compatibility with older PyTorch versions.
        checkpoint = torch.load(checkpoint_path, map_location=device)

    if "model_state_dict" not in checkpoint:
        raise KeyError("Checkpoint has no 'model_state_dict'.")

    config = checkpoint.get("model_config", {})
    input_channels = int(config.get("input_channels", INPUT_CHANNELS))
    hidden_channels = int(config.get("hidden_channels", HIDDEN_CHANNELS))

    if input_channels != INPUT_CHANNELS:
        raise ValueError(
            f"Checkpoint expects {input_channels} channels; "
            f"this project requires {INPUT_CHANNELS}."
        )

    model = ConvLSTM(
        input_channels=input_channels,
        hidden_channels=hidden_channels,
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"], strict=True)
    model.eval()

    print(f"Checkpoint epoch: {checkpoint.get('epoch', 'unknown')}")
    print(f"Checkpoint validation loss: {checkpoint.get('validation_loss', 'unknown')}")
    print(f"Model channels: input={input_channels}, hidden={hidden_channels}")
    print(f"Classification threshold: {args.threshold:.3f}")

    with (
        rasterio.open(args.image_2023) as src_2023,
        rasterio.open(args.image_2025) as src_2025,
        rasterio.open(args.valid_mask) as src_valid,
    ):
        reference = src_2025

        if src_2023.count != INPUT_CHANNELS or src_2025.count != INPUT_CHANNELS:
            raise ValueError("Both normalized image rasters must contain exactly 6 bands.")
        validate_raster_grid(reference, src_2023, "2023 normalized image")
        validate_raster_grid(reference, src_valid, "Common validity mask")

        height, width = reference.height, reference.width
        valid_mask = src_valid.read(1) == 1

        print(f"Raster dimensions: {height} x {width}")
        print(f"Valid pixels: {int(valid_mask.sum()):,}")

        probability_sum = np.zeros((height, width), dtype=np.float32)
        prediction_count = np.zeros((height, width), dtype=np.uint16)

        batch_inputs = []
        batch_windows = []
        patches_seen = 0
        patches_skipped = 0

        def run_batch():
            nonlocal patches_seen
            if not batch_inputs:
                return

            batch_array = np.stack(batch_inputs, axis=0).astype(np.float32)
            input_tensor = torch.from_numpy(batch_array).to(device)

            with torch.inference_mode():
                logits = model(input_tensor)
                probabilities = torch.sigmoid(logits).squeeze(1).cpu().numpy()

            for probability, (row, col) in zip(probabilities, batch_windows):
                probability_sum[
                    row:row + PATCH_SIZE, col:col + PATCH_SIZE
                ] += probability
                prediction_count[
                    row:row + PATCH_SIZE, col:col + PATCH_SIZE
                ] += 1

            patches_seen += len(batch_inputs)
            batch_inputs.clear()
            batch_windows.clear()

        # Continuous sliding window across the entire raster grid.
        # Covers 100% of in-boundary pixels including the ragged perimeter.
        row_starts = patch_starts(height)
        col_starts = patch_starts(width)

        for row in row_starts:
            for col in col_starts:
                valid_patch = valid_mask[
                    row:row + PATCH_SIZE,
                    col:col + PATCH_SIZE,
                ]

                # Skip patches completely outside Bengaluru study area
                if not np.any(valid_patch):
                    patches_skipped += 1
                    continue

                window = Window(col, row, PATCH_SIZE, PATCH_SIZE)
                image_2023 = src_2023.read(
                    window=window, out_dtype="float32"
                )
                image_2025 = src_2025.read(
                    window=window, out_dtype="float32"
                )

                # Fill outside-boundary NaNs with 0.0 (the mean in standardized space)
                np.nan_to_num(image_2023, copy=False, nan=0.0)
                np.nan_to_num(image_2025, copy=False, nan=0.0)

                # Model input: [T=2, H=64, W=64, C=6].
                frame_2023 = np.transpose(image_2023, (1, 2, 0))
                frame_2025 = np.transpose(image_2025, (1, 2, 0))
                patch_sequence = np.stack(
                    [frame_2023, frame_2025], axis=0
                )

                batch_inputs.append(patch_sequence)
                batch_windows.append((row, col))

                if len(batch_inputs) >= args.batch_size:
                    run_batch()

        run_batch()

        if patches_seen == 0:
            raise RuntimeError(
                "No valid 64x64 patches were available for inference. "
                "Check the validity mask and raster dimensions."
            )

        covered = (prediction_count > 0) & valid_mask
        uncovered_valid = valid_mask & ~covered
        if np.any(uncovered_valid):
            count = int(uncovered_valid.sum())
            raise RuntimeError(
                f"{count:,} valid pixels received no prediction. "
                "Do not use an incomplete map; inspect tile dimensions, "
                "validity mask, and patch coverage."
            )

        probability_map = np.full((height, width), -9999.0, dtype=np.float32)
        probability_map[covered] = (
            probability_sum[covered] / prediction_count[covered]
        )

        urban_mask = np.full((height, width), 255, dtype=np.uint8)
        urban_mask[covered] = (
            probability_map[covered] >= args.threshold
        ).astype(np.uint8)

        base_profile = reference.profile.copy()
        base_profile.update(
            count=1,
            compress="deflate",
            tiled=True,
            BIGTIFF="IF_SAFER",
        )

        probability_path = output_dir / "future_urban_probability.tif"
        probability_profile = base_profile.copy()
        probability_profile.update(dtype="float32", nodata=-9999.0)
        with rasterio.open(
            probability_path, "w", **probability_profile
        ) as dst:
            dst.write(probability_map, 1)
            dst.set_band_description(1, "Predicted urban probability")

        mask_path = output_dir / "future_urban_mask.tif"
        mask_profile = base_profile.copy()
        mask_profile.update(dtype="uint8", nodata=255)
        with rasterio.open(mask_path, "w", **mask_profile) as dst:
            dst.write(urban_mask, 1)
            dst.set_band_description(1, "Predicted urban mask (1=urban, 0=non-urban)")

        valid_pixels = int(covered.sum())
        predicted_urban_pixels = int(np.count_nonzero(urban_mask[covered] == 1))
        predicted_non_urban_pixels = valid_pixels - predicted_urban_pixels

        report = {
            "project": "Bengaluru Urban Growth Prediction",
            "model": "ConvLSTM",
            "forecast_target_year": 2027,
            "input_years": [2023, 2025],
            "checkpoint": str(checkpoint_path),
            "checkpoint_epoch": checkpoint.get("epoch"),
            "checkpoint_validation_loss": checkpoint.get("validation_loss"),
            "input_channels": input_channels,
            "hidden_channels": hidden_channels,
            "input_shape_per_patch": [2, 64, 64, 6],
            "output_shape_per_patch": [1, 64, 64],
            "patch_size": PATCH_SIZE,
            "stride": STRIDE,
            "spatial_tile_size": SPATIAL_TILE_SIZE,
            "threshold": args.threshold,
            "patches_predicted": patches_seen,
            "patches_skipped_due_to_invalid_pixels": patches_skipped,
            "valid_pixels_predicted": valid_pixels,
            "predicted_urban_pixels": predicted_urban_pixels,
            "predicted_non_urban_pixels": predicted_non_urban_pixels,
            "predicted_urban_percentage": (
                100.0 * predicted_urban_pixels / valid_pixels
                if valid_pixels else None
            ),
            "probability_raster": str(probability_path),
            "urban_mask_raster": str(mask_path),
            "caveat": (
                "This is a one-step 2027 forecast from 2023 and 2025 imagery. "
                "The supplied training sequence ends with a 2025 target; "
                "2027 forecasting is an extrapolation and is not independently "
                "validated by the Phase 3 test results."
            ),
        }

    report_path = output_dir / "prediction_report.json"
    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 68)
    print("PREDICTION COMPLETED")
    print("=" * 68)
    print(f"Patches predicted: {patches_seen:,}")
    print(f"Patches skipped:   {patches_skipped:,}")
    print(f"Valid pixels:      {valid_pixels:,}")
    print(f"Predicted urban:   {predicted_urban_pixels:,}")
    print(f"Predicted non-urban: {predicted_non_urban_pixels:,}")
    print(f"Predicted urban %: {report['predicted_urban_percentage']:.2f}%")
    print(f"\nProbability raster: {probability_path}")
    print(f"Urban mask raster:  {mask_path}")
    print(f"Prediction report:  {report_path}")
    print("\nNOTE: This is a one-step 2027 forecast, not a validated long-range forecast.")


if __name__ == "__main__":
    main()
