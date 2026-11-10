import ee

# Your Google Cloud Project ID
PROJECT_ID = "bengaluru-urban-growth-513911"

try:
    # Attempt to initialize using saved credentials
    ee.Initialize(project=PROJECT_ID)
    print("Google Earth Engine initialized successfully!")
except Exception as e:
    print(f"Direct initialization failed ({e}). Attempting fresh authentication...")
    # Use notebook mode for reliable cross-network auth
    ee.Authenticate(auth_mode="notebook", force=True)
    ee.Initialize(project=PROJECT_ID)
    print("Authenticated and initialized successfully!")

# Test the connection by requesting Earth Engine metadata
try:
    test_image = ee.Image("USGS/SRTMGL1_003")
    print("Connection Test Passed! Image ID:", test_image.get("system:id").getInfo())
except Exception as e:
    print("Connection test error:", e)