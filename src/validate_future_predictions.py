#!/usr/bin/env python3
"""
Validate the Phase 4 ConvLSTM forecast using threshold sensitivity analysis.

Reports how the predicted urban proportion and transition counts change across
classification thresholds. This is a diagnostic, not a measurement of forecast
accuracy because 2027 ground truth is not available.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import rasterio


DEFAULT_THRESHOLDS = [0.30, 0.40, 0.50, 0.60, 0.70]


def parse_args():
    parser = argparse.ArgumentParser(
        description="Validate Phase 4 probability coverage and threshold sensitivity."
    )
    parser.add_argument(
        "--actual-2025",
        default="data/labels/Bengaluru_Urban_2025.tif",
        help="Observed 2025 urban label raster; urban mask is band 2.",
    )
    parser.add_argument(
        "--probability-2027",
        default="outputs/phase4/future_urban_probability.tif",
        help="Predicted 2027 probability raster.",
    )
    parser.add_argument(
        "--valid-mask",
        default="outputs/phase2/common_temporal_validity_mask.tif",
        help="Common temporal validity mask; 1 = valid.",
    )
    parser.add_argument(
        "--thresholds",
        nargs="+",
        type=float,
        default=DEFAULT_THRESHOLDS,
        help="Thresholds to evaluate, e.g. --thresholds 0.3 0.4 0.5 0.6 0.7",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/phase4",
    )
    return parser.parse_args()


def check_grid(reference, candidate, description):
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


def main():
    args = parse_args()

    if not args.thresholds:
        raise ValueError("Provide at least one threshold.")
    if any(not 0.0 < value < 1.0 for value in args.thresholds):
        raise ValueError("Every threshold must be strictly between 0 and 1.")
    if len(set(args.thresholds)) != len(args.thresholds):
        raise ValueError("Threshold values must be unique.")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with (
        rasterio.open(args.probability_2027) as probability_src,
        rasterio.open(args.actual_2025) as actual_src,
        rasterio.open(args.valid_mask) as valid_src,
    ):
        if actual_src.count < 2:
            raise ValueError("2025 urban label raster must contain band 2.")

        check_grid(probability_src, actual_src, "2025 urban label")
        check_grid(probability_src, valid_src, "Common validity mask")

        probability = probability_src.read(1)
        actual = actual_src.read(2)
        valid = valid_src.read(1) == 1

        # The prediction script writes -9999 outside predicted coverage.
        covered = valid & np.isfinite(probability) & (probability >= 0.0) & (probability <= 1.0)

        if not np.any(covered):
            raise RuntimeError("No valid predicted probabilities found.")

        actual_values = actual[covered]
        if not np.isin(actual_values, [0, 1]).all():
            raise ValueError("Observed 2025 mask contains values other than 0 and 1.")

        probabilities = probability[covered].astype(np.float64)
        actual_urban = actual_values == 1

    total = int(probabilities.size)
    actual_urban_count = int(actual_urban.sum())
    actual_nonurban_count = total - actual_urban_count
    actual_urban_pct = 100.0 * actual_urban_count / total

    quantiles = np.quantile(probabilities, [0, 0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99, 1])
    quantile_names = [
        "min", "p01", "p05", "p25", "median",
        "p75", "p95", "p99", "max",
    ]

    rows = []
    for threshold in sorted(args.thresholds):
        predicted_urban = probabilities >= threshold

        predicted_urban_count = int(predicted_urban.sum())
        predicted_nonurban_count = total - predicted_urban_count

        newly_urban = int(np.count_nonzero(~actual_urban & predicted_urban))
        urban_to_nonurban = int(np.count_nonzero(actual_urban & ~predicted_urban))
        stable_urban = int(np.count_nonzero(actual_urban & predicted_urban))
        stable_nonurban = int(np.count_nonzero(~actual_urban & ~predicted_urban))

        predicted_urban_pct = 100.0 * predicted_urban_count / total
        net_change_pixels = predicted_urban_count - actual_urban_count
        net_change_percentage_points = predicted_urban_pct - actual_urban_pct
        relative_net_change_pct = (
            100.0 * net_change_pixels / actual_urban_count
            if actual_urban_count else None
        )

        rows.append({
            "threshold": threshold,
            "comparison_valid_pixels": total,
            "actual_2025_urban_pixels": actual_urban_count,
            "actual_2025_urban_percentage": actual_urban_pct,
            "predicted_2027_urban_pixels": predicted_urban_count,
            "predicted_2027_nonurban_pixels": predicted_nonurban_count,
            "predicted_2027_urban_percentage": predicted_urban_pct,
            "net_urban_pixel_change": net_change_pixels,
            "net_change_percentage_points": net_change_percentage_points,
            "relative_net_change_percentage": relative_net_change_pct,
            "newly_urbanized_predicted_pixels": newly_urban,
            "urban_to_nonurban_predicted_pixels": urban_to_nonurban,
            "stable_urban_pixels": stable_urban,
            "stable_nonurban_pixels": stable_nonurban,
        })

    csv_path = output_dir / "threshold_sensitivity.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    probability_summary = {
        name: float(value)
        for name, value in zip(quantile_names, quantiles)
    }

    report = {
        "project": "Bengaluru Urban Growth Prediction",
        "validation_type": "probability coverage and classification threshold sensitivity",
        "forecast_year": 2027,
        "observed_comparison_year": 2025,
        "valid_prediction_pixels": total,
        "actual_2025_urban_pixels": actual_urban_count,
        "actual_2025_urban_percentage": actual_urban_pct,
        "probability_summary": probability_summary,
        "threshold_results": rows,
        "limitations": [
            "No observed 2027 ground-truth urban mask is available.",
            "Threshold sensitivity does not establish forecast accuracy.",
            "The 2027 output is a one-step extrapolation beyond the 2025 training target.",
            "A lower or higher threshold must not be selected merely to force a desired urban-area trend.",
        ],
        "recommended_interpretation": (
            "Use this report to understand how classification threshold affects "
            "the forecast. Do not describe these results as 2027 accuracy."
        ),
    }

    json_path = output_dir / "future_prediction_validation.json"
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("=" * 72)
    print("PHASE 4 FUTURE PREDICTION VALIDATION")
    print("=" * 72)
    print(f"Valid probability pixels: {total:,}")
    print(f"Observed 2025 urban share: {actual_urban_pct:.2f}%")
    print("\nProbability distribution:")
    for name, value in probability_summary.items():
        print(f"  {name:>6}: {value:.4f}")

    print("\nThreshold sensitivity:")
    print(
        f"{'Threshold':>10} {'Pred urban %':>14} {'New urban':>13} "
        f"{'Urban->non':>13} {'Net change':>13}"
    )
    for row in rows:
        print(
            f"{row['threshold']:>10.2f} "
            f"{row['predicted_2027_urban_percentage']:>13.2f}% "
            f"{row['newly_urbanized_predicted_pixels']:>13,} "
            f"{row['urban_to_nonurban_predicted_pixels']:>13,} "
            f"{row['net_urban_pixel_change']:>+13,}"
        )

    print(f"\nCSV report:  {csv_path}")
    print(f"JSON report: {json_path}")
    print("\nIMPORTANT: This is threshold sensitivity analysis, not 2027 accuracy.")
    print("No 2027 ground-truth mask is available for accuracy evaluation.")


if __name__ == "__main__":
    main()
