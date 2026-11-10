import ee
import geemap
from pathlib import Path

# ----------------------------------
# 1. Initialize Earth Engine
# ----------------------------------

PROJECT_ID = "bengaluru-urban-growth-513911"

ee.Initialize(project=PROJECT_ID)

# ----------------------------------
# 2. Load Bengaluru Urban boundary
# ----------------------------------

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

# ----------------------------------
# 3. Create interactive map
# ----------------------------------

Map = geemap.Map(
    basemap="Esri.WorldImagery"
)
Map.centerObject(bengaluru, 10)

Map.addLayer(
    bengaluru,
    {"color": "red"},
    "Bengaluru Urban Boundary"
)

# Add map controls
Map.addLayerControl()

# ----------------------------------
# 4. Save interactive map
# ----------------------------------

output_path = Path("outputs/figures")

output_path.mkdir(
    parents=True,
    exist_ok=True
)

Map.to_html(
    str(output_path / "bengaluru_boundary.html")
)

print("Interactive map saved successfully!")

# ----------------------------------
# 5. Display map
# ----------------------------------

Map