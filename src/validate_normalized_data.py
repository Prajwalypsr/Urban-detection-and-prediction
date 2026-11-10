
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "data" / "processed" / "normalized"
MASK_PATH = (
    ROOT / "outputs" / "phase2" /
    "common_temporal_validity_mask.tif"
)

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

BANDS = [
    "Blue", "Green", "Red",
    "NIR", "SWIR1", "SWIR2"
]


def main():

    with rasterio.open(MASK_PATH) as mask_src:
        common_mask = mask_src.read(1) == 1

    print("=" * 65)
    print("NORMALIZED DATA VALIDATION")
    print("=" * 65)

    for year in YEARS:

        path = DATA_DIR / f"Bengaluru_{year}_normalized.tif"

        if not path.exists():
            raise FileNotFoundError(path)

        print(f"\nYEAR: {year}")

        with rasterio.open(path) as src:

            if src.count != 6:
                raise ValueError("Incorrect band count")

            if src.shape != common_mask.shape:
                raise ValueError("Dimension mismatch")

            if not np.allclose(
                tuple(src.transform),
                tuple(rasterio.open(MASK_PATH).transform),
                rtol=0,
                atol=1e-9
            ):
                raise ValueError("Transform mismatch")

            for band, name in enumerate(BANDS, start=1):

                values = src.read(band)

                valid = common_mask & np.isfinite(values)

                data = values[valid]

                print(
                    f"{name:8} | "
                    f"Valid: {data.size:,} | "
                    f"Mean: {data.mean():.5f} | "
                    f"Std: {data.std():.5f} | "
                    f"NaN: {np.count_nonzero(~np.isfinite(values)):,}"
                )

                if data.size != np.count_nonzero(common_mask):
                    raise ValueError(
                        f"{year} {name}: Unexpected missing values"
                    )

    print("\nALL NORMALIZED RASTERS PASSED BASIC VALIDATION")


if __name__ == "__main__":
    main()
