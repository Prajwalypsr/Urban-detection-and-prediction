import ee
import geemap
import geopandas as gpd
from pathlib import Path

# ==========================================
# 1. INITIALIZE EARTH ENGINE
# ==========================================

PROJECT_ID = "bengaluru-urban-growth-513911"

ee.Initialize(project=PROJECT_ID)

print("Earth Engine connected!")

# ==========================================
# 2. LOAD STUDY AREA
# ==========================================

boundary = gpd.read_file(
    "data/raw/bengaluru_boundary.geojson"
)

geometry = ee.Geometry(
    boundary.geometry.iloc[0].__geo_interface__
)

print("Bengaluru boundary loaded!")

# ==========================================
# 3. DEFINE CLOUD MASKING FUNCTION
# ==========================================

def mask_landsat(image):

    qa = image.select("QA_PIXEL")

    # Remove unwanted pixels
    mask = (
        qa.bitwiseAnd(1 << 0).eq(0)  # Fill
        .And(qa.bitwiseAnd(1 << 1).eq(0))  # Dilated cloud
        .And(qa.bitwiseAnd(1 << 2).eq(0))  # Cirrus
        .And(qa.bitwiseAnd(1 << 3).eq(0))  # Cloud
        .And(qa.bitwiseAnd(1 << 4).eq(0))  # Cloud shadow
        .And(qa.bitwiseAnd(1 << 5).eq(0))  # Snow
    )

    # Remove saturated pixels
    saturation_mask = image.select(
        "QA_RADSAT"
    ).eq(0)

    # Select and scale optical bands
    optical = (
        image.select([
            "SR_B2",
            "SR_B3",
            "SR_B4",
            "SR_B5",
            "SR_B6",
            "SR_B7"
        ])
        .multiply(0.0000275)
        .add(-0.2)
    )

    # Apply masks
    return (
        optical
        .updateMask(mask)
        .updateMask(saturation_mask)
        .copyProperties(
            image,
            ["system:time_start"]
        )
    )

# ==========================================
# 4. COLLECT LANDSAT 8 IMAGES FOR 2015
# ==========================================

year = 2015

start_date = f"{year}-01-01"
end_date = f"{year + 1}-01-01"

landsat8 = ee.ImageCollection(
    "LANDSAT/LC08/C02/T1_L2"
)

collection = (
    landsat8
    .filterDate(start_date, end_date)
    .filterBounds(geometry)
)

print(
    "Original scenes:",
    collection.size().getInfo()
)

# ==========================================
# 5. APPLY CLOUD MASKING
# ==========================================

cleaned = collection.map(mask_landsat)

# ==========================================
# 6. CREATE MEDIAN COMPOSITE
# ==========================================

composite = (
    cleaned
    .median()
    .clip(geometry)
)

print("\nComposite created!")

print(
    "Bands:",
    composite.bandNames().getInfo()
)

# ==========================================
# 7. VISUALIZE TRUE COLOR IMAGE
# ==========================================

Map = geemap.Map(
    basemap="Esri.WorldImagery"
)

Map.centerObject(geometry, 10)

# True color: Red, Green, Blue
visualization = {
    "bands": ["SR_B4", "SR_B3", "SR_B2"],
    "min": 0.02,
    "max": 0.30,
    "gamma": 1.2
}

Map.addLayer(
    composite,
    visualization,
    "Bengaluru Landsat 2015"
)

# Create boundary outline without filling the polygon

boundary_outline = (
    ee.Image()
    .byte()
    .paint(
        featureCollection=ee.FeatureCollection([
            ee.Feature(geometry)
        ]),
        color=1,
        width=2
    )
)

# Create boundary outline without filling the polygon

boundary_outline = (
    ee.Image()
    .byte()
    .paint(
        featureCollection=ee.FeatureCollection([
            ee.Feature(geometry)
        ]),
        color=1,
        width=2
    )
)

# Create boundary outline without filling the polygon

boundary_outline = (
    ee.Image()
    .byte()
    .paint(
        featureCollection=ee.FeatureCollection([
            ee.Feature(geometry)
        ]),
        color=1,
        width=2
    )
)

Map.addLayer(
    boundary_outline,
    {"palette": ["red"]},
    "Bengaluru Boundary"
)

# ==========================================
# 8. SAVE PREVIEW MAP
# ==========================================

output_dir = Path("outputs/figures")

output_dir.mkdir(
    parents=True,
    exist_ok=True
)

Map.to_html(
    str(output_dir / "landsat_2015_preview.html")
)

print("\n2015 preview map saved successfully!")

print(
    "Location: outputs/figures/landsat_2015_preview.html"
)