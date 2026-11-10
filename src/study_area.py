import ee

# ----------------------------------
# 1. Initialize Earth Engine
# ----------------------------------

PROJECT_ID = "bengaluru-urban-growth-513911"

ee.Initialize(project=PROJECT_ID)

print("Earth Engine connected successfully!")

# ----------------------------------
# 2. Load GAUL 2025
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

print("\nMatching features:", count)

if count == 1:

    print("Bengaluru Urban boundary found!")

    # Get area in square kilometres
    area = (
        bengaluru.geometry()
        .area(maxError=1)
        .divide(1_000_000)
        .getInfo()
    )

    print(f"District area: {area:.2f} sq. km")

else:
    raise ValueError(
        "Expected exactly one Bengaluru Urban boundary."
    )