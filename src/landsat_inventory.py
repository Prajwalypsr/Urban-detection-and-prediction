import ee

# -----------------------------------------
# 1. Initialize Earth Engine
# -----------------------------------------

PROJECT_ID = "bengaluru-urban-growth-513911"

ee.Initialize(project=PROJECT_ID)

print("Earth Engine connected successfully!")

# -----------------------------------------
# 2. Load Bengaluru Urban boundary
# -----------------------------------------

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

# -----------------------------------------
# 3. Load Landsat collections
# -----------------------------------------

landsat8 = ee.ImageCollection(
    "LANDSAT/LC08/C02/T1_L2"
)

landsat9 = ee.ImageCollection(
    "LANDSAT/LC09/C02/T1_L2"
)

# -----------------------------------------
# 4. Define study years
# -----------------------------------------

years = [2015, 2017, 2019, 2021, 2023, 2025]

print("\nLANDSAT IMAGE AVAILABILITY")
print("Study area: Bengaluru Urban")
print("Season: January - April")
print("-" * 65)

# -----------------------------------------
# 5. Check image availability
# -----------------------------------------

for year in years:

    start_date = f"{year}-01-01"
    end_date = f"{year}-05-01"

    l8 = landsat8.filterBounds(
        roi
    ).filterDate(
        start_date, end_date
    )

    l9 = landsat9.filterBounds(
        roi
    ).filterDate(
        start_date, end_date
    )

    count8 = l8.size().getInfo()
    count9 = l9.size().getInfo()

    total = count8 + count9

    print(f"\nYear: {year}")
    print(f"Landsat 8 scenes: {count8}")
    print(f"Landsat 9 scenes: {count9}")
    print(f"Total scenes: {total}")

    if total > 0:
        print("Status: Images available")
    else:
        print("Status: No images found")

print("\nInventory completed!")