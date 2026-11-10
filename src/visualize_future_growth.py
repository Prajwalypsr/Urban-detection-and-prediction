#!/usr/bin/env python3
"""
Visualize observed 2025 and ConvLSTM-predicted 2027 Bengaluru urban masks.

Outputs:
  - historical_vs_future.png
  - predicted_urban_transitions.png

Urban label raster band 2 is used, matching Phase 2 patch generation.
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio


def parse_args():
    parser = argparse.ArgumentParser(
        description="Visualize 2025 observed and 2027 predicted urban growth."
    )
    parser.add_argument(
        "--actual-2025",
        default="data/labels/Bengaluru_Urban_2025.tif",
    )
    parser.add_argument(
        "--predicted-2027",
        default="outputs/phase4/future_urban_mask.tif",
    )
    parser.add_argument(
        "--probability-2027",
        default="outputs/phase4/future_urban_probability.tif",
    )
    parser.add_argument(
        "--valid-mask",
        default="outputs/phase2/common_temporal_validity_mask.tif",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/phase4",
    )
    return parser.parse_args()


def check_grid(reference, candidate, name):
    if (
        candidate.width != reference.width
        or candidate.height != reference.height
        or candidate.crs != reference.crs
        or candidate.transform != reference.transform
    ):
        raise ValueError(
            f"{name} does not match the reference grid "
            "(dimensions, CRS, or transform mismatch)."
        )


def main():
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with (
        rasterio.open(args.actual_2025) as actual_src,
        rasterio.open(args.predicted_2027) as predicted_src,
        rasterio.open(args.probability_2027) as probability_src,
        rasterio.open(args.valid_mask) as valid_src,
    ):
        if actual_src.count < 2:
            raise ValueError("2025 urban label raster must contain band 2.")

        check_grid(predicted_src, actual_src, "2025 urban label")
        check_grid(predicted_src, probability_src, "2027 probability raster")
        check_grid(predicted_src, valid_src, "Common validity mask")

        actual = actual_src.read(2)
        predicted = predicted_src.read(1)
        probability = probability_src.read(1)
        valid = valid_src.read(1) == 1

        covered = valid & (predicted != 255) & (probability != -9999.0)

        if not np.any(covered):
            raise RuntimeError("No valid overlapping pixels available to visualize.")

        if not np.isin(actual[covered], [0, 1]).all():
            raise ValueError("2025 urban mask contains values other than 0 and 1.")
        if not np.isin(predicted[covered], [0, 1]).all():
            raise ValueError("2027 predicted mask contains values other than 0 and 1.")

        actual_display = np.ma.masked_where(~covered, actual.astype(np.float32))
        predicted_display = np.ma.masked_where(
            ~covered, predicted.astype(np.float32)
        )
        probability_display = np.ma.masked_where(~covered, probability)

        # Transition classes:
        # 0 = stable non-urban
        # 1 = newly urbanized in prediction
        # 2 = predicted urban-to-non-urban
        # 3 = stable urban
        transitions = np.full(actual.shape, 255, dtype=np.uint8)
        a = actual[covered] == 1
        p = predicted[covered] == 1
        transition_values = np.zeros(a.shape, dtype=np.uint8)
        transition_values[(~a) & p] = 1
        transition_values[a & (~p)] = 2
        transition_values[a & p] = 3
        transitions[covered] = transition_values
        transition_display = np.ma.masked_where(
            ~covered, transitions.astype(np.float32)
        )

        extent = rasterio.plot.plotting_extent(predicted_src)

    # Figure 1: side-by-side historical and future urban masks.
    fig, axes = plt.subplots(1, 3, figsize=(18, 7), constrained_layout=True)

    image1 = axes[0].imshow(
        actual_display, cmap="Greys", vmin=0, vmax=1, interpolation="nearest"
    )
    axes[0].set_title("Observed urban mask — 2025")
    axes[0].set_xlabel("Easting / raster columns")
    axes[0].set_ylabel("Northing / raster rows")

    axes[1].imshow(
        predicted_display, cmap="Greys", vmin=0, vmax=1, interpolation="nearest"
    )
    axes[1].set_title("ConvLSTM predicted urban mask — 2027")
    axes[1].set_xlabel("Easting / raster columns")
    axes[1].set_ylabel("Northing / raster rows")

    probability_image = axes[2].imshow(
        probability_display,
        cmap="viridis",
        vmin=0,
        vmax=1,
        interpolation="nearest",
    )
    axes[2].set_title("Predicted urban probability — 2027")
    axes[2].set_xlabel("Easting / raster columns")
    axes[2].set_ylabel("Northing / raster rows")
    fig.colorbar(probability_image, ax=axes[2], fraction=0.046, pad=0.04,
                 label="Urban probability")

    fig.suptitle(
        "Bengaluru: observed 2025 vs ConvLSTM 2027 forecast",
        fontsize=15,
    )
    comparison_path = output_dir / "historical_vs_future.png"
    fig.savefig(comparison_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: spatial transition classes.
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    transition_cmap = ListedColormap(
        ["#D9D9D9", "#E69F00", "#56B4E9", "#009E73"]
    )
    fig, ax = plt.subplots(figsize=(10, 9), constrained_layout=True)
    ax.imshow(
        transition_display,
        cmap=transition_cmap,
        vmin=0,
        vmax=3,
        interpolation="nearest",
    )
    ax.set_title("Bengaluru predicted urban transitions: 2025 → 2027")
    ax.set_xlabel("Easting / raster columns")
    ax.set_ylabel("Northing / raster rows")
    legend_items = [
        Patch(facecolor="#D9D9D9", label="Stable non-urban"),
        Patch(facecolor="#E69F00", label="Newly urbanized in prediction"),
        Patch(facecolor="#56B4E9", label="Urban in 2025, non-urban in prediction"),
        Patch(facecolor="#009E73", label="Stable urban"),
    ]
    ax.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, -0.13),
              ncol=2, frameon=True)
    transition_path = output_dir / "predicted_urban_transitions.png"
    fig.savefig(transition_path, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print("=" * 68)
    print("FUTURE URBAN GROWTH VISUALIZATION COMPLETED")
    print("=" * 68)
    print(f"Comparison figure: {comparison_path}")
    print(f"Transition figure: {transition_path}")
    print("\nNOTE: 2027 is a model forecast, not observed ground truth.")
    print("Transition classes describe differences between two binary masks;")
    print("they do not prove that real-world urban land reverted to non-urban.")


if __name__ == "__main__":
    import rasterio.plot
    main()
