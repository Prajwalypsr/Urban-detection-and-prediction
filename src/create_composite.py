import ee
import geemap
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

districts = ee.FeatureCollection(
    "FAO/GAUL/2025/level2"
)

bengaluru = districts.filter(
    ee.Filter.eq("GAUL0_NAME", "India")
).filter(
    ee.Filter.eq("GAUL1_NAME", "Karnataka")
).filter(
    ee.Filter.eq("GAUL2_NAME", "Bengaluru Urban")
)

roi = bengaluru.geometry()

# ==========================================
# 3. DEFINE CLOUD MASKING FUNCTION
# ==========================================

def mask_landsat(image):

    qa = image.select("QA_PIXEL")

    # Remove:
    # Bit 1: Dilated cloud
    # Bit 2: Cirrus
    # Bit 3: Cloud
    # Bit 4: Cloud shadow
    # Bit 5: Snow

    cloud_mask = qa.bitwiseAnd(2).eq(0)
    cloud_mask = cloud_mask.And(
        qa.bitwiseAnd(4).eq(0)
    )
    cloud_mask = cloud_mask.And(
        qa.bitwiseAnd(8).eq(0)
    )
    cloud_mask = cloud_mask.And(
        qa.bitwiseAnd(16).eq(0)
    )
    cloud_mask = cloud_mask.And(
        qa.bitwiseAnd(32).eq(0)
    )

    # Remove radiometrically saturated pixels
    saturation_mask = image.select(
        "QA_RADSAT"
    ).eq(0)

    return image.updateMask(
        cloud_mask.And(saturation_mask)
    )


# ==========================================
# 4. APPLY REFLECTANCE SCALING
# ==========================================

def prepare_landsat(image):

    image = mask_landsat(image)

    # Apply Collection 2 scale factor
    optical = image.select(
        ["SR_B2", "SR_B3", "SR_B4",
         "SR_B5", "SR_B6", "SR_B7"]
    ).multiply(0.0000275).add(-0.2)

    # Common band names for L8 and L9
    optical = optical.rename([
        "blue",
        "green",
        "red",
        "nir",
        "swir1",
        "swir2"
    ])

    return optical.copyProperties(
        image, ["system:time_start"]
    )


# ==========================================
# 5. LOAD LANDSAT COLLECTIONS FOR 2015
# ==========================================

start_date = "2015-01-01"
end_date = "2015-05-01"

landsat8 = ee.ImageCollection(
    "LANDSAT/LC08/C02/T1_L2"
).filterBounds(
    roi
).filterDate(
    start_date, end_date
).map(
    prepare_landsat
)

landsat9 = ee.ImageCollection(
    "LANDSAT/LC09/C02/T1_L2"
).filterBounds(
    roi
).filterDate(
    start_date, end_date
).map(
    prepare_landsat
)

# Merge both collections
collection = landsat8.merge(landsat9)

print(
    "Landsat 8 scenes:",
    landsat8.size().getInfo()
)

print(
    "Landsat 9 scenes:",
    landsat9.size().getInfo()
)

# ==========================================
# 6. GENERATE MEDIAN COMPOSITE
# ==========================================

composite = collection.median().clip(roi)

# ==========================================
# 7. CALCULATE SPECTRAL INDICES
# ==========================================

ndvi = composite.normalizedDifference(
    ["nir", "red"]
).rename("NDVI")

ndbi = composite.normalizedDifference(
    ["swir1", "nir"]
).rename("NDBI")

mndwi = composite.normalizedDifference(
    ["green", "swir1"]
).rename("MNDWI")

# Combine all nine bands
final_image = composite.addBands([
    ndvi,
    ndbi,
    mndwi
]).toFloat()

print("\n2015 composite created!")

print(
    "Output bands:",
    final_image.bandNames().getInfo()
)

# ==========================================
# 8. VISUALIZE COMPOSITE
# ==========================================

Map = geemap.Map(
    basemap="Esri.WorldImagery"
)

Map.centerObject(bengaluru, 10)

Map.addLayer(
    final_image,
    {
        "bands": ["red", "green", "blue"],
        "min": 0.02,
        "max": 0.30,
        "gamma": 1.2
    },
    "Landsat 2015 RGB Composite"
)

Map.addLayer(
    bengaluru,
    {"color": "red"},
    "Bengaluru Urban Boundary"
)

Map.to_html(
    "outputs/figures/landsat_2015_preview.html"
)

print("Preview map saved!")

# ==========================================
# 9. EXPORT TO GOOGLE DRIVE
# ==========================================

task = ee.batch.Export.image.toDrive(
    image=final_image,
    description="Bengaluru_Landsat_2015",
    folder="Urban_Growth_Project_Landsat_Exports",
    fileNamePrefix="landsat_2015",
    region=roi,
    scale=30,
    crs="EPSG:32643",
    maxPixels=1e13,
    fileFormat="GeoTIFF"
)

task.start()

print("\nExport task started!")
print("Task status:", task.status())

Map