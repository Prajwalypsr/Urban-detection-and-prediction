
from pathlib import Path

import numpy as np
import rasterio


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

LANDSAT_DIR = ROOT / "data" / "processed" / "landsat"
MASK_DIR = ROOT / "data" / "labels"

OUTPUT_DIR = ROOT / "outputs" / "phase2"

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

MASK_BAND = 2
EXPECTED_BANDS = 6


# ============================================================
# LOAD VALIDITY MASKS
# ============================================================

def inspect_year(year):

    image_path = LANDSAT_DIR / f"Bengaluru_{year}.tif"
    mask_path = MASK_DIR / f"Bengaluru_Urban_{year}.tif"

    print(f"\nChecking year: {year}")

    with rasterio.open(image_path) as image, \
         rasterio.open(mask_path) as mask:

        if image.shape != mask.shape:
            raise ValueError(f"{year}: Dimension mismatch")

        if image.transform != mask.transform:
            raise ValueError(f"{year}: Transform mismatch")

        if image.crs != mask.crs:
            raise ValueError(f"{year}: CRS mismatch")

        if image.count != EXPECTED_BANDS:
            raise ValueError(f"{year}: Unexpected Landsat band count")

        # Require every spectral band to be valid.
        landsat_valid = np.ones(image.shape, dtype=bool)

        for band in range(1, image.count + 1):

            values = image.read(band)

            band_valid = (
                (image.read_masks(band) > 0)
                & np.isfinite(values)
            )

            landsat_valid &= band_valid

        # Use only urban_mask, not the diagnostic bands.
        urban_values = mask.read(MASK_BAND)

        urban_valid = (
            (mask.read_masks(MASK_BAND) > 0)
            & np.isfinite(urban_values)
            & np.isin(urban_values, [0, 1])
        )

        # Pixels usable for both input and target.
        joint_valid = landsat_valid & urban_valid

        print(
            f"  Landsat valid: {np.count_nonzero(landsat_valid):,}"
        )

        print(
            f"  Urban mask valid: {np.count_nonzero(urban_valid):,}"
        )

        print(
            f"  Joint valid: {np.count_nonzero(joint_valid):,}"
        )

        return {
            "landsat": landsat_valid,
            "urban": urban_valid,
            "joint": joint_valid
        }


# ============================================================
# TEMPORAL CONSISTENCY
# ============================================================

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = {}

    for year in YEARS:
        results[year] = inspect_year(year)

    print("\n" + "=" * 70)
    print("TEMPORAL PIXEL CONSISTENCY SUMMARY")
    print("=" * 70)

    # Intersection across all years.
    common_landsat = np.logical_and.reduce(
        [results[y]["landsat"] for y in YEARS]
    )

    common_urban = np.logical_and.reduce(
        [results[y]["urban"] for y in YEARS]
    )

    common_joint = np.logical_and.reduce(
        [results[y]["joint"] for y in YEARS]
    )

    total_pixels = common_joint.size

    print(
        "\nCommon Landsat pixels:",
        f"{np.count_nonzero(common_landsat):,}"
    )

    print(
        "Common urban-mask pixels:",
        f"{np.count_nonzero(common_urban):,}"
    )

    print(
        "Common joint-valid pixels:",
        f"{np.count_nonzero(common_joint):,}"
    )

    print(
        "Common valid coverage:",
        f"{np.mean(common_joint) * 100:.4f}%"
    )

    print(
        "Excluded pixels:",
        f"{total_pixels - np.count_nonzero(common_joint):,}"
    )

    # Year-specific losses relative to common footprint.
    print("\nYear-wise comparison:")

    for year in YEARS:

        valid = results[year]["joint"]

        print(
            f"  {year}: "
            f"{np.count_nonzero(valid):,} valid | "
            f"{np.count_nonzero(valid & ~common_joint):,} "
            "outside common footprint"
        )

    # Save common validity mask.
    reference_path = (
        LANDSAT_DIR / f"Bengaluru_{YEARS[0]}.tif"
    )

    with rasterio.open(reference_path) as src:

        profile = src.profile.copy()

        profile.update(
            count=1,
            dtype="uint8",
            nodata=0,
            compress="lzw"
        )

        output_path = (
            OUTPUT_DIR / "common_temporal_validity_mask.tif"
        )

        with rasterio.open(
            output_path,
            "w",
            **profile
        ) as dst:

            dst.write(
                common_joint.astype("uint8"),
                1
            )

            dst.set_band_description(
                1,
                "common_temporal_validity"
            )

    print("\nSaved common validity mask:")
    print(output_path)

    print("\nTEMPORAL CONSISTENCY CHECK COMPLETED")


if __name__ == "__main__":
    main()
