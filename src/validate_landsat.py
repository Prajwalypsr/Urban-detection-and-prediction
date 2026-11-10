import rasterio
import numpy as np
from pathlib import Path

# ==========================================
# 1. DEFINE DATASET LOCATION
# ==========================================

DATA_DIR = Path("data/processed/landsat")

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

files = {
    year: DATA_DIR / f"Bengaluru_{year}.tif"
    for year in YEARS
}

# ==========================================
# 2. CHECK FILE EXISTENCE
# ==========================================

print("=" * 60)
print("LANDSAT GEOTIFF VALIDATION")
print("=" * 60)

missing = []

for year, filepath in files.items():

    if filepath.exists():
        print(f"{year}: File found")
    else:
        print(f"{year}: FILE MISSING")
        missing.append(year)

if missing:
    raise FileNotFoundError(
        f"Missing GeoTIFF files for years: {missing}"
    )

# ==========================================
# 3. INSPECT RASTER METADATA
# ==========================================

reference = None
validation_passed = True

for year, filepath in files.items():

    print("\n" + "-" * 50)
    print(f"YEAR: {year}")
    print("-" * 50)

    with rasterio.open(filepath) as src:

        metadata = {
            "width": src.width,
            "height": src.height,
            "bands": src.count,
            "crs": src.crs,
            "transform": src.transform,
            "resolution": src.res,
            "bounds": src.bounds
        }

        print("Dimensions:", src.width, "x", src.height)
        print("Bands:", src.count)
        print("CRS:", src.crs)
        print("Resolution:", src.res)
        print("Data types:", src.dtypes)
        print("NoData:", src.nodata)
        print("Bounds:", src.bounds)

        # Check six spectral bands
        if src.count != 6:
            print("ERROR: Expected 6 bands")
            validation_passed = False

        # Check coordinate system
        if src.crs != rasterio.crs.CRS.from_epsg(32643):
            print("ERROR: Unexpected CRS")
            validation_passed = False

        # Check 30m resolution
        if not np.allclose(
            src.res, (30, 30), atol=0.01
        ):
            print("ERROR: Unexpected resolution")
            validation_passed = False

        # Compare spatial alignment
        if reference is None:

            reference = metadata
            print("Reference image established.")

        else:

            checks = {
                "Width": src.width == reference["width"],
                "Height": src.height == reference["height"],
                "Band count": src.count == reference["bands"],
                "CRS": src.crs == reference["crs"],
                "Transform": src.transform == reference["transform"],
                "Bounds": src.bounds == reference["bounds"]
            }

            for name, passed in checks.items():

                print(
                    f"{name} alignment:",
                    "PASS" if passed else "FAIL"
                )

                if not passed:
                    validation_passed = False

        # ==================================
        # 4. CHECK VALID PIXEL COVERAGE
        # ==================================

        valid_count = 0
        total_count = src.width * src.height

        # Check pixels valid across all six bands
        for _, window in src.block_windows(1):

            masks = src.read_masks(
                window=window
            )

            valid_pixels = np.all(
                masks > 0,
                axis=0
            )

            valid_count += np.count_nonzero(
                valid_pixels
            )

        coverage = (
            valid_count / total_count
        ) * 100

        print(
            f"Valid pixel coverage: {coverage:.2f}%"
        )

        if valid_count == 0:
            print("ERROR: No valid pixels")
            validation_passed = False

# ==========================================
# 5. FINAL VALIDATION SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("FINAL VALIDATION SUMMARY")
print("=" * 60)

print("Total images:", len(files))

if validation_passed:
    print("All structural validation checks PASSED.")
else:
    print("Some validation checks FAILED.")

print("\nValidation script completed!")