
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parent.parent

LANDSAT_DIR = ROOT / "data" / "processed" / "landsat"
MASK_DIR = ROOT / "data" / "labels"

OUTPUT_DIR = ROOT / "outputs" / "phase2"

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

BAND_NAMES = [
    "Blue",
    "Green",
    "Red",
    "NIR",
    "SWIR1",
    "SWIR2"
]


def inspect_landsat(path):

    print("\n" + "=" * 70)
    print("LANDSAT:", path.name)
    print("=" * 70)

    with rasterio.open(path) as src:

        for index, name in enumerate(BAND_NAMES, start=1):

            values = src.read(index)

            valid = (
                src.read_masks(index) > 0
            ) & np.isfinite(values)

            data = values[valid]

            if data.size == 0:
                print(f"{name}: NO VALID PIXELS")
                continue

            print(f"\nBand {index}: {name}")
            print(f"  Valid pixels : {data.size:,}")
            print(f"  Minimum      : {data.min():.6f}")
            print(f"  Maximum      : {data.max():.6f}")
            print(f"  Mean         : {data.mean():.6f}")
            print(f"  Std Dev      : {data.std():.6f}")
            print(f"  P02          : {np.percentile(data, 2):.6f}")
            print(f"  P50          : {np.percentile(data, 50):.6f}")
            print(f"  P98          : {np.percentile(data, 98):.6f}")

            print(
                "  Non-finite values:",
                np.count_nonzero(~np.isfinite(values))
            )


def inspect_mask(path):

    print("\n" + "=" * 70)
    print("URBAN MASK:", path.name)
    print("=" * 70)

    with rasterio.open(path) as src:

        descriptions = [
            "built_probability",
            "urban_mask",
            "observation_count"
        ]

        for index, name in enumerate(descriptions, start=1):

            values = src.read(index)

            valid = (
                (src.read_masks(index) > 0)
                & np.isfinite(values)
            )

            data = values[valid]

            print(f"\nBand {index}: {name}")

            if data.size == 0:
                print("  NO VALID PIXELS")
                continue

            print(f"  Valid pixels : {data.size:,}")
            print(f"  Minimum      : {data.min():.6f}")
            print(f"  Maximum      : {data.max():.6f}")
            print(f"  Mean         : {data.mean():.6f}")

            if name == "urban_mask":
                unique, counts = np.unique(
                    data,
                    return_counts=True
                )

                for value, count in zip(unique, counts):
                    print(
                        f"  Class {value}: {count:,} pixels"
                    )


def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report = []

    for year in YEARS:

        image_path = (
            LANDSAT_DIR / f"Bengaluru_{year}.tif"
        )

        mask_path = (
            MASK_DIR / f"Bengaluru_Urban_{year}.tif"
        )

        inspect_landsat(image_path)
        inspect_mask(mask_path)

    print("\n" + "=" * 70)
    print("PIXEL VALUE VALIDATION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
