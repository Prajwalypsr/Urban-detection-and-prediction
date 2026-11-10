
from pathlib import Path
import rasterio

ROOT = Path(__file__).resolve().parent.parent

LANDSAT_DIR = ROOT / "data" / "processed" / "landsat"
MASK_DIR = ROOT / "data" / "labels"

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]


def inspect(path):

    print("\n" + "=" * 65)
    print(path.name)
    print("=" * 65)

    with rasterio.open(path) as src:

        print("Dimensions:", src.width, "x", src.height)
        print("Band count:", src.count)
        print("CRS:", src.crs)

        for i in range(1, src.count + 1):

            print(f"\nBand {i}")
            print("Description:", src.descriptions[i - 1])
            print("Dtype:", src.dtypes[i - 1])
            print("NoData:", src.nodatavals[i - 1])
            print("Scale:", src.scales[i - 1])
            print("Offset:", src.offsets[i - 1])


def main():

    for year in YEARS:

        inspect(
            LANDSAT_DIR / f"Bengaluru_{year}.tif"
        )

        inspect(
            MASK_DIR / f"Bengaluru_Urban_{year}.tif"
        )


if __name__ == "__main__":
    main()
