import ee
import geemap
from pathlib import Path

# ----------------------------------
# 1. Initialize Earth Engine
# ----------------------------------

PROJECT_ID = "bengaluru-urban-growth-513911"

ee.Initialize(project=PROJECT_ID)

print("Earth Engine connected!")

# ----------------------------------
# 2. Load GAUL 2025 dataset
# ----------------------------------

districts = ee.FeatureCollection(
    "FAO/GAUL/2025/level2"
)

# ----------------------------------
# 3. Extract Bengaluru Urban
# ----------------------------------

bengaluru = districts.filter(
    ee.Filter.eq("GAUL0_NAME", "India")
).filter(
    ee.Filter.eq("GAUL1_NAME", "Karnataka")
).filter(
    ee.Filter.eq("GAUL2_NAME", "Bengaluru Urban")
)

# ----------------------------------
# 4. Verify boundary
# ----------------------------------

count = bengaluru.size().getInfo()

if count != 1:
    raise ValueError(
        f"Expected 1 feature, found {count}"
    )

print("Bengaluru Urban boundary verified!")

# ----------------------------------
# 5. Export GeoJSON
# ----------------------------------

output_file = Path(
    "data/raw/bengaluru_boundary.geojson"
)

output_file.parent.mkdir(
    parents=True,
    exist_ok=True
)

geemap.ee_export_vector(
    bengaluru,
    filename=str(output_file)
)

# ----------------------------------
# 6. Verify exported file
# ----------------------------------

if output_file.exists():
    print("\nGeoJSON exported successfully!")
    print("File location:", output_file.resolve())
    print("File size:", output_file.stat().st_size, "bytes")
else:
    raise FileNotFoundError(
        "GeoJSON export failed!"
    )