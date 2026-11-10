import ee
import geopandas as gpd

# ==========================================
# 1. INITIALIZE EARTH ENGINE
# ==========================================

PROJECT_ID = "bengaluru-urban-growth-513911"

ee.Initialize(project=PROJECT_ID)

print("Earth Engine connected successfully!")

# ==========================================
# 2. LOAD BENGALURU BOUNDARY
# ==========================================

boundary = gpd.read_file(
    "data/raw/bengaluru_boundary.geojson"
)

geometry = ee.Geometry(
    boundary.geometry.iloc[0].__geo_interface__
)

print("Study area loaded: Bengaluru Urban")

# ==========================================
# 3. CONFIGURATION
# ==========================================

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

START_MONTH = 1
END_MONTH = 5  # Exclusive: includes January-April

BANDS = [
    "SR_B2",
    "SR_B3",
    "SR_B4",
    "SR_B5",
    "SR_B6",
    "SR_B7"
]

OUTPUT_FOLDER = "Urban_Growth_Landsat_Exports"

# ==========================================
# 4. LOAD LANDSAT COLLECTIONS
# ==========================================

landsat8 = ee.ImageCollection(
    "LANDSAT/LC08/C02/T1_L2"
)

landsat9 = ee.ImageCollection(
    "LANDSAT/LC09/C02/T1_L2"
)

# ==========================================
# 5. CLOUD MASKING FUNCTION
# ==========================================

def mask_landsat(image):

    qa = image.select("QA_PIXEL")

    cloud_mask = (
        qa.bitwiseAnd(1 << 0).eq(0)
        .And(qa.bitwiseAnd(1 << 1).eq(0))
        .And(qa.bitwiseAnd(1 << 2).eq(0))
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
        .And(qa.bitwiseAnd(1 << 5).eq(0))
    )

    saturation_mask = image.select(
        "QA_RADSAT"
    ).eq(0)

    optical = (
        image.select(BANDS)
        .multiply(0.0000275)
        .add(-0.2)
        .toFloat()
    )

    return (
        optical
        .updateMask(cloud_mask)
        .updateMask(saturation_mask)
        .copyProperties(
            image,
            ["system:time_start"]
        )
    )

# ==========================================
# 6. GENERATE ANNUAL COMPOSITES
# ==========================================

tasks = []

for year in YEARS:

    print("\n" + "=" * 50)
    print(f"Processing year: {year}")
    print("=" * 50)

    start_date = f"{year}-01-01"
    end_date = f"{year}-05-01"

    # Filter Landsat 8
    l8 = (
        landsat8
        .filterDate(start_date, end_date)
        .filterBounds(geometry)
    )

    # Filter Landsat 9
    l9 = (
        landsat9
        .filterDate(start_date, end_date)
        .filterBounds(geometry)
    )

    # Combine collections
    collection = l8.merge(l9)

    # Scene counts
    l8_count = l8.size().getInfo()
    l9_count = l9.size().getInfo()
    total_count = collection.size().getInfo()

    print("Landsat 8 scenes:", l8_count)
    print("Landsat 9 scenes:", l9_count)
    print("Total scenes:", total_count)

    if total_count == 0:
        print("No images found. Skipping year.")
        continue

    # Apply cloud masking
    cleaned = collection.map(mask_landsat)

    # Create median composite
    composite = (
        cleaned
        .median()
        .select(BANDS)
        .clip(geometry)
        .toFloat()
    )

    print("Median composite generated.")

    # ======================================
    # 7. CHECK VALID PIXEL COVERAGE
    # ======================================

    total_area = geometry.area(
        maxError=1
    )

    valid_area_image = (
        ee.Image.pixelArea()
        .updateMask(
            composite.select("SR_B4").mask()
        )
    )

    valid_area = valid_area_image.reduceRegion(
        reducer=ee.Reducer.sum(),
        geometry=geometry,
        scale=30,
        crs="EPSG:32643",
        maxPixels=1e13,
        tileScale=4
    ).get("area")

    valid_area_value = ee.Number(
        ee.Algorithms.If(
            ee.Algorithms.IsEqual(valid_area, None),
            0,
            valid_area
        )
    )

    coverage = (
        valid_area_value
        .divide(total_area)
        .multiply(100)
        .getInfo()
    )

    print(f"Valid pixel coverage: {coverage:.2f}%")

    # ======================================
    # 8. EXPORT GEO-TIFF TO GOOGLE DRIVE
    # ======================================

    task = ee.batch.Export.image.toDrive(
        image=composite,
        description=f"Bengaluru_Landsat_{year}",
        folder=OUTPUT_FOLDER,
        fileNamePrefix=f"Bengaluru_{year}",
        region=geometry,
        scale=30,
        crs="EPSG:32643",
        maxPixels=1e13,
        fileFormat="GeoTIFF",
        formatOptions={
            "cloudOptimized": True
        }
    )

    task.start()

    tasks.append(task)

    print("Export task submitted!")
    print("Task ID:", task.id)

# ==========================================
# 9. FINAL SUMMARY
# ==========================================

print("\n" + "=" * 50)
print("EXPORT SUBMISSION SUMMARY")
print("=" * 50)

print("Total export tasks:", len(tasks))

for task in tasks:
    print(task.status())

print("\nCheck Earth Engine task progress.")