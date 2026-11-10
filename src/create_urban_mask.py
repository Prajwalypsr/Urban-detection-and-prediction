import ee
import geopandas as gpd
from pathlib import Path

# ============================================================
# 1. INITIALIZATION & CONFIGURATION
# ============================================================

PROJECT_ID = "bengaluru-urban-growth-513911"
ee.Initialize(project=PROJECT_ID)
print("Earth Engine connected successfully!")

# Reference grid specifications matching Landsat 2015
CRS = "EPSG:32643"
TRANSFORM = [30.0, 0.0, 752280.0, 0.0, -30.0, 1464300.0]
REF_WIDTH = 1852
REF_HEIGHT = 2122
URBAN_THRESHOLD = 0.5
NODATA = -9999.0
OUTPUT_FOLDER = "Urban_Growth_Project_Exports"

# Boundary file
BOUNDARY_FILE = Path("data/raw/bengaluru_boundary.geojson")
if not BOUNDARY_FILE.exists():
    raise FileNotFoundError(f"Boundary file not found at: {BOUNDARY_FILE}")

boundary_gdf = gpd.read_file(BOUNDARY_FILE)
aoi = ee.Geometry(boundary_gdf.geometry.iloc[0].__geo_interface__)
print("Bengaluru Urban study area boundary loaded.")


# ============================================================
# 2. CREATE ANNUAL URBAN MASK FUNCTION
# ============================================================

def create_annual_mask(year=2015):
    print("=" * 60)
    print(f"GENERATING DYNAMIC WORLD URBAN MASK FOR {year}")
    print("=" * 60)

    start_date = f"{year}-01-01"
    end_date = f"{year + 1}-01-01"

    collection = (
        ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
    )

    image_count = collection.size().getInfo()
    print(f"Dynamic World observations available for {year}: {image_count}")

    if image_count == 0:
        raise ValueError(f"No Dynamic World observations found for year {year}!")

    if year == 2015:
        print("Note: Dynamic World observations start June 27, 2015 (partial-year coverage).")

    # Preserve the original 10 m Dynamic World projection
    source_projection = (
        ee.Image(collection.first())
        .select("built")
        .projection()
    )

    # 10 m built probability mean and observation count
    built_probability = (
        collection.select("built")
        .mean()
        .setDefaultProjection(source_projection)
    )

    count_10m = (
        collection.select("built")
        .count()
        .setDefaultProjection(source_projection)
    )

    # Aggregate to Landsat 30 m grid using mean reduction
    probability_30m = (
        built_probability
        .reduceResolution(
            reducer=ee.Reducer.mean(),
            maxPixels=1024
        )
        .reproject(
            crs=CRS,
            crsTransform=TRANSFORM
        )
    )

    count_30m = (
        count_10m
        .reduceResolution(
            reducer=ee.Reducer.mean(),
            maxPixels=1024
        )
        .reproject(
            crs=CRS,
            crsTransform=TRANSFORM
        )
    )

    # Binary classification (>= 0.5 threshold)
    # Mask binary where probability is valid
    urban_mask = (
        probability_30m
        .gte(URBAN_THRESHOLD)
        .rename("urban_mask")
    )

    probability_30m = probability_30m.rename("built_probability")
    count_30m = count_30m.rename("observation_count")

    # Combine all three diagnostic bands
    output_image = (
        ee.Image.cat([
            probability_30m,
            urban_mask,
            count_30m
        ])
        .toFloat()
        .clip(aoi)
        .unmask(NODATA, False)
    )

    # Exact Landsat reference extent
    region = ee.Geometry.Rectangle(
        [752280, 1400640, 807840, 1464300],
        proj=CRS,
        geodesic=False
    )

    # Export to Google Drive
    task = ee.batch.Export.image.toDrive(
        image=output_image,
        description=f"Bengaluru_Urban_{year}",
        folder=OUTPUT_FOLDER,
        fileNamePrefix=f"Bengaluru_Urban_{year}",
        region=region,
        crs=CRS,
        crsTransform=TRANSFORM,
        maxPixels=100000000,
        fileFormat="GeoTIFF",
        formatOptions={
            "cloudOptimized": True,
            "noData": NODATA
        }
    )

    task.start()
    print(f"\nExport task started for {year}.")
    print(f"Task ID: {task.id}")
    print(f"Drive folder: {OUTPUT_FOLDER}")
    print(f"File prefix: Bengaluru_Urban_{year}")
    print(f"Initial status: {task.status()['state']}")
    return task


# ============================================================
# 3. MAIN EXECUTION
# ============================================================

YEARS = [2017, 2019, 2021, 2023, 2025]

if __name__ == "__main__":
    tasks = []
    for y in YEARS:
        t = create_annual_mask(y)
        tasks.append(t)
    print("\n" + "=" * 60)
    print(f"All {len(tasks)} export tasks successfully submitted to Earth Engine!")
    print("=" * 60)

