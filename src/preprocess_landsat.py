
from pathlib import Path
import json

import numpy as np
import rasterio


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

LANDSAT_DIR = ROOT / "data" / "processed" / "landsat"
MASK_DIR = ROOT / "data" / "labels"

PHASE2_DIR = ROOT / "outputs" / "phase2"

COMMON_MASK_PATH = (
    PHASE2_DIR / "common_temporal_validity_mask.tif"
)

OUTPUT_DIR = (
    ROOT / "data" / "processed" / "normalized"
)

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

TRAINING_YEARS = [2015, 2017, 2019]

BAND_NAMES = [
    "Blue",
    "Green",
    "Red",
    "NIR",
    "SWIR1",
    "SWIR2"
]

EXPECTED_BANDS = 6


# ============================================================
# PATH VALIDATION
# ============================================================

def validate_files():

    required = [COMMON_MASK_PATH]

    for year in YEARS:
        required.append(
            LANDSAT_DIR / f"Bengaluru_{year}.tif"
        )

    for path in required:
        if not path.exists():
            raise FileNotFoundError(
                f"Required file not found: {path}"
            )


# ============================================================
# COMMON VALIDITY MASK
# ============================================================

def load_common_mask():

    with rasterio.open(COMMON_MASK_PATH) as src:

        common_mask = src.read(1) == 1

        profile = src.profile.copy()

        print("\nCommon temporal validity mask")
        print("Dimensions:", src.width, "x", src.height)
        print("CRS:", src.crs)
        print(
            "Common valid pixels:",
            np.count_nonzero(common_mask)
        )

        return common_mask, profile


# ============================================================
# RASTER GRID VALIDATION
# ============================================================

def validate_grid(src, reference_profile, year):

    checks = {
        "width": src.width == reference_profile["width"],
        "height": src.height == reference_profile["height"],
        "CRS": src.crs == reference_profile["crs"],
        "transform": np.allclose(
            tuple(src.transform),
            tuple(reference_profile["transform"]),
            rtol=0,
            atol=1e-9
        )
    }

    failed = [
        name for name, passed in checks.items()
        if not passed
    ]

    if failed:
        raise ValueError(
            f"{year}: Raster grid mismatch: {failed}"
        )

    if src.count != EXPECTED_BANDS:
        raise ValueError(
            f"{year}: Expected {EXPECTED_BANDS} bands, "
            f"found {src.count}"
        )


# ============================================================
# TRAINING STATISTICS
# ============================================================

def calculate_training_statistics(
    common_mask,
    reference_profile
):

    band_sums = np.zeros(EXPECTED_BANDS, dtype=np.float64)
    band_squared_sums = np.zeros(
        EXPECTED_BANDS,
        dtype=np.float64
    )

    band_counts = np.zeros(
        EXPECTED_BANDS,
        dtype=np.int64
    )

    print("\n" + "=" * 70)
    print("CALCULATING TRAINING-ONLY NORMALIZATION STATISTICS")
    print("=" * 70)

    for year in TRAINING_YEARS:

        path = LANDSAT_DIR / f"Bengaluru_{year}.tif"

        print(f"\nProcessing training year: {year}")

        with rasterio.open(path) as src:

            validate_grid(src, reference_profile, year)

            for _, window in src.block_windows(1):

                common_block = common_mask[
                    int(window.row_off):
                    int(window.row_off + window.height),
                    int(window.col_off):
                    int(window.col_off + window.width)
                ]

                for band in range(1, EXPECTED_BANDS + 1):

                    values = src.read(
                        band,
                        window=window
                    )

                    raster_valid = (
                        src.read_masks(
                            band,
                            window=window
                        ) > 0
                    )

                    valid = (
                        common_block
                        & raster_valid
                        & np.isfinite(values)
                    )

                    data = values[valid].astype(
                        np.float64,
                        copy=False
                    )

                    if data.size == 0:
                        continue

                    index = band - 1

                    band_sums[index] += np.sum(
                        data,
                        dtype=np.float64
                    )

                    band_squared_sums[index] += np.sum(
                        data * data,
                        dtype=np.float64
                    )

                    band_counts[index] += data.size

    if np.any(band_counts == 0):
        raise ValueError(
            "One or more bands have no valid training pixels."
        )

    means = band_sums / band_counts

    variances = (
        band_squared_sums / band_counts
        - means ** 2
    )

    # Protect against tiny negative floating-point errors.
    variances = np.maximum(variances, 0.0)

    stds = np.sqrt(variances)

    if np.any(stds <= 0):
        raise ValueError(
            "Zero or invalid standard deviation detected."
        )

    statistics = {
        "method": "Z-score standardization",
        "training_years": TRAINING_YEARS,
        "applied_years": YEARS,
        "common_validity_mask": str(
            COMMON_MASK_PATH.relative_to(ROOT)
        ),
        "standard_deviation": "Population standard deviation",
        "bands": {}
    }

    print("\nNORMALIZATION STATISTICS")

    for i, name in enumerate(BAND_NAMES):

        statistics["bands"][name] = {
            "mean": float(means[i]),
            "std": float(stds[i]),
            "valid_pixel_count": int(band_counts[i])
        }

        print(f"\n{name}")
        print(f"  Mean: {means[i]:.8f}")
        print(f"  Std : {stds[i]:.8f}")
        print(f"  Pixels: {band_counts[i]:,}")

    return means, stds, statistics


# ============================================================
# NORMALIZE ALL YEARS
# ============================================================

def normalize_year(
    year,
    common_mask,
    reference_profile,
    means,
    stds
):

    input_path = LANDSAT_DIR / f"Bengaluru_{year}.tif"

    output_path = (
        OUTPUT_DIR / f"Bengaluru_{year}_normalized.tif"
    )

    print(f"\nNormalizing {year}")

    with rasterio.open(input_path) as src:

        validate_grid(src, reference_profile, year)

        profile = src.profile.copy()

        profile.update(
            dtype="float32",
            count=EXPECTED_BANDS,
            nodata=np.nan,
            compress="deflate",
            predictor=3
        )

        with rasterio.open(
            output_path,
            "w",
            **profile
        ) as dst:

            for band in range(1, EXPECTED_BANDS + 1):

                for _, window in src.block_windows(1):

                    row_start = int(window.row_off)
                    row_end = row_start + int(window.height)

                    col_start = int(window.col_off)
                    col_end = col_start + int(window.width)

                    common_block = common_mask[
                        row_start:row_end,
                        col_start:col_end
                    ]

                    values = src.read(
                        band,
                        window=window
                    )

                    raster_valid = (
                        src.read_masks(
                            band,
                            window=window
                        ) > 0
                    )

                    valid = (
                        common_block
                        & raster_valid
                        & np.isfinite(values)
                    )

                    normalized = np.full(
                        values.shape,
                        np.nan,
                        dtype=np.float32
                    )

                    normalized[valid] = (
                        (
                            values[valid].astype(np.float64)
                            - means[band - 1]
                        )
                        / stds[band - 1]
                    ).astype(np.float32)

                    dst.write(
                        normalized,
                        band,
                        window=window
                    )

                dst.set_band_description(
                    band,
                    BAND_NAMES[band - 1]
                )

    print("Saved:", output_path)


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("BENGALURU URBAN GROWTH PROJECT")
    print("PHASE 2 - LANDSAT PREPROCESSING")
    print("=" * 70)

    validate_files()

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    common_mask, reference_profile = load_common_mask()

    means, stds, statistics = (
        calculate_training_statistics(
            common_mask,
            reference_profile
        )
    )

    print("\n" + "=" * 70)
    print("APPLYING SHARED NORMALIZATION STATISTICS")
    print("=" * 70)

    for year in YEARS:

        normalize_year(
            year,
            common_mask,
            reference_profile,
            means,
            stds
        )

    # Save normalization statistics.
    stats_path = (
        PHASE2_DIR / "normalization_statistics.json"
    )

    with open(
        stats_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            statistics,
            file,
            indent=4
        )

    print("\n" + "=" * 70)
    print("LANDSAT PREPROCESSING COMPLETED")
    print("=" * 70)

    print("\nNormalized files saved in:")
    print(OUTPUT_DIR)

    print("\nStatistics saved in:")
    print(stats_path)


if __name__ == "__main__":
    main()
