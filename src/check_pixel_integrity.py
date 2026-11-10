import rasterio
import numpy as np
import geopandas as gpd
from pathlib import Path
from rasterio.features import geometry_mask

DATA_DIR = Path("data/processed/landsat")
BOUNDARY_FILE = Path("data/raw/bengaluru_boundary.geojson")

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

boundary = gpd.read_file(BOUNDARY_FILE)

print("=" * 65)
print("BENGALURU PIXEL VALIDITY CHECK")
print("=" * 65)

for year in YEARS:

    file_path = DATA_DIR / f"Bengaluru_{year}.tif"

    print(f"\nYEAR: {year}")
    print("-" * 50)

    with rasterio.open(file_path) as src:

        projected_boundary = boundary.to_crs(src.crs)

        inside = geometry_mask(
            projected_boundary.geometry,
            out_shape=(src.height, src.width),
            transform=src.transform,
            invert=True
        )

        data = src.read()

        # A pixel is valid only if all six bands are finite
        finite = np.isfinite(data).all(axis=0)

        # Separate inside and outside boundary results
        valid_inside = inside & finite
        invalid_inside = inside & ~finite

        total_inside = int(inside.sum())
        valid_count = int(valid_inside.sum())
        invalid_count = int(invalid_inside.sum())

        coverage = (valid_count / total_inside) * 100

        print(f"Pixels inside Bengaluru: {total_inside:,}")
        print(f"Valid pixels inside: {valid_count:,}")
        print(f"Invalid pixels inside: {invalid_count:,}")
        print(f"Valid coverage inside: {coverage:.4f}%")

        # Check each band independently inside Bengaluru
        print("\nPer-band invalid pixel counts:")

        for band in range(6):

            invalid_band = inside & ~np.isfinite(data[band])

            print(
                f"Band {band + 1}: "
                f"{invalid_band.sum():,} invalid pixels"
            )

        # Check whether pixels outside Bengaluru are masked
        outside = ~inside
        outside_data = data[:, outside]

        finite_outside = np.isfinite(outside_data)

        print("\nOutside-boundary check:")
        print(
            "Finite pixel-band values outside boundary:",
            int(finite_outside.sum())
        )

        print(
            "Non-finite pixel-band values outside boundary:",
            int((~finite_outside).sum())
        )

        # Check all-zero pixels inside Bengaluru
        all_zero_inside = np.all(data == 0, axis=0) & inside

        print(
            "\nAll-zero pixels inside Bengaluru:",
            int(all_zero_inside.sum())
        )

print("\n" + "=" * 65)
print("CHECK COMPLETED")
print("=" * 65)