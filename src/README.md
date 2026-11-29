# Source Code Architecture & Pipeline Guide
## Bengaluru Urban Growth Detection and Prediction using ConvLSTM

This directory contains the complete end-to-end Python pipeline structured across five research phases. Each script is modular, reproducible, and corresponds to a specific stage in the geospatial and deep learning workflow.

---

## 📋 Pipeline Execution Flow

```text
Phase 1: Satellite Data Acquisition & Preprocessing
   │
   ├── 1. Data Ingestion: USGS Landsat 8/9 & FAO GAUL boundary (UTM 43N)
   └── 2. Ground Truth: Dynamic World / ESA WorldCover consensus urban masks
   ▼
Phase 2: Spatiotemporal Dataset Formulation & Patching
   │
   ├── 1. Masking: Common temporal validity mask (2,449,086 pixels)
   ├── 2. Normalization: Training-only Z-score standardization (6 bands)
   └── 3. Patch Tiling: 64x64 non-overlapping patches (2,571 samples across 72 spatial tiles)
   ▼
Phase 3: Deep Spatiotemporal Modeling (ConvLSTM)
   │
   ├── 1. Architecture: Single-layer ConvLSTM (43,937 parameters)
   ├── 2. Optimization: Adam (lr=0.001) + BCEWithLogitsLoss + Early Stopping
   └── 3. Benchmark: 2025 holdout test (88.33% Acc, 88.07% F1, 78.68% IoU)
   ▼
Phase 4: District-Wide 2027 Inference & Threshold Calibration
   │
   ├── 1. Inference: Autoregressive prediction [2023, 2025] -> 2027 probability raster
   └── 2. Calibration: Dual threshold evaluation (T=0.35 rapid vs T=0.50 conservative)
   ▼
Phase 5: Spatial Analytics & Interactive Dashboard
   │
   ├── 1. Area & Rates: Decadal urban area audit (2015–2025) & CAGR modeling
   ├── 2. Transitions: 4-class pixel transition matrices & directional quadrant growth
   └── 3. Dashboard: 60 FPS hardware-accelerated time-machine web interface (Streamlit)
```

---

## 🗂️ Script Catalog by Phase

### Phase 1: Satellite Acquisition, Preprocessing & Boundary Masking
| Script Name | Purpose |
| :--- | :--- |
| `ee_connection_test.py` | Google Earth Engine API authentication and handshake check. |
| `study_area.py` | Defines and validates the FAO GAUL 2025 Bengaluru Urban District boundary (Code: 125532). |
| `export_boundary.py` | Reprojects and exports the boundary polygon as standardized GeoJSON in `EPSG:32643`. |
| `visualize_boundary.py` | Generates a standalone interactive Leaflet HTML preview of the study area boundary. |
| `landsat_inventory.py` | Catalogs available Landsat 8 (OLI) and Landsat 9 (OLI-2) scenes across 2015–2025. |
| `create_composite.py` | Constructs cloud-free, dry-season (January–March) multi-spectral median composites. |
| `landsat_preprocessing.py` | Performs pixel quality masking (QA_PIXEL) and surface reflectance scaling. |
| `landsat_annual_export.py` | Exports 6-band surface reflectance GeoTIFFs ($1,852 \times 2,122$ pixels at 30m resolution). |
| `validate_landsat.py` | Validates raster dimensions, spatial transform, CRS consistency, and NoData properties. |
| `check_pixel_integrity.py` | Scans for NaN, Inf, and abnormal sensor pixel values across all historical epochs. |
| `create_urban_mask.py` | Extracts binary urban built-up ground truth using Dynamic World / ESA WorldCover consensus. |
| `validate_urban_mask.py` | Verifies binary pixel alignment ($0.0$ and $1.0$) between satellite imagery and masks. |
| `visualize_timeseries.py` | Generates multi-year side-by-side historical urban extent preview charts. |

---

### Phase 2: Spatiotemporal Standardization & Patch Dataset Formulation
| Script Name | Purpose |
| :--- | :--- |
| `verify_dataset.py` | Comprehensive multi-year integrity check across dimensions, bounds, and pixel counts. |
| `inspect_band_metadata.py` | Inspects spectral wavelength intervals for the 6 utilized Landsat bands. |
| `validate_pixel_ranges.py` | Analyzes quantile distributions of raw reflectance across observation years. |
| `check_temporal_pixel_consistency.py` | Formulates the common temporal validity mask (**2,449,086 pixels**, $2,204.18\text{ km}^2$). |
| `preprocess_landsat.py` | Computes population Z-score normalization strictly across training baseline years (2015–2019). |
| `validate_normalized_data.py` | Confirms zero-mean and unit-variance properties on standardized satellite rasters. |
| `create_dataset_splits.py` | Defines chronological sequence-to-one sliding splits (Train, Validation, Test). |
| `create_convlstm_patches.py` | Slices district into $64\times 64$ patches with $256\times 256$ spatial tile blocking to prevent leakage. |
| `validate_convlstm_patches.py` | Validates tensor shapes, dtypes, and label distributions in `.npz` patch archives. |
| `inspect_phase2_dataset.py` | Produces summary manifests of the 2,571 patch samples across train, val, and test splits. |

---

### Phase 3: Deep Spatiotemporal Modeling (ConvLSTM)
| Script Name | Purpose |
| :--- | :--- |
| **`convlstm_model.py`** | PyTorch implementation of `ConvLSTMCell` and `ConvLSTM` with 2D spatial convolution operators ($43,937$ parameters). Includes unit test forward pass. |
| **`convlstm_dataset.py`** | Custom PyTorch `Dataset` and `DataLoader` pipeline streaming chunked `.npz` patches into $[B, 2, 6, 64, 64]$ batches. |
| **`train_convlstm.py`** | Full model training loop: Adam optimizer ($lr=0.001$), `BCEWithLogitsLoss`, early stopping (patience=10), and epoch metric logging. |
| **`evaluate_convlstm.py`** | Quantitative evaluation on unseen 2025 holdout ground truth (Accuracy, Precision, Recall, F1, IoU, Confusion Matrix). |

---

### Phase 4: District-Wide 2027 Inference & Threshold Calibration
| Script Name | Purpose |
| :--- | :--- |
| **`predict_future.py`** | Autoregressive inference over 2023–2025 satellite inputs generating the 2027 continuous probability raster. |
| `calculate_future_growth.py` | Quantifies predicted urban extent ($\text{km}^2$) and net expansion delta for 2027. |
| `calibrate_threshold.py` | Sweeps decision probability thresholds from $0.10$ to $0.90$, calibrating $T=0.35$ and $T=0.50$. |
| `validate_future_predictions.py` | Performs spatial validity and numerical checks on predicted 2027 output rasters. |
| `visualize_future_growth.py` | Generates 2027 forecast maps and transparent georeferenced web overlays for the UI. |

---

### Phase 5: Spatial Urban Growth Analytics & Visualization
| Script Name | Purpose |
| :--- | :--- |
| **`calculate_urban_area.py`** | Step 5.1: Exact historical urban area accounting (2015–2025) and NoData validation. |
| **`calculate_growth_rates.py`** | Step 5.2: Growth rates, annual expansion deltas ($\text{km}^2/\text{year}$), and Compound Annual Growth Rate (CAGR). |
| **`analyze_urban_transitions.py`** | Step 5.3: 4-class pixel transition matrices (Persistent Non-Urban, Newly Urbanized, Urban-to-Non-Urban, Persistent Urban). |
| **`analyze_spatial_growth.py`** | Step 5.4: Directional quadrant growth (NE, NW, SE, SW) and concentric radial ring expansion analysis ($0-10\text{ km}$, $10-20\text{ km}$, $>20\text{ km}$). |
| **`generate_phase5_visualizations.py`** | Step 5.5: Generates publication figures, probability histogram, threshold comparison, and the 92.32 km² uncertainty belt. |

---

## 💻 Running the Core Modules

```powershell
# 1. Test model architecture and parameters (2 seconds):
python src/convlstm_model.py

# 2. Train ConvLSTM model:
python src/train_convlstm.py --data-dir outputs/phase2/convlstm_patches --output-dir models/convlstm --epochs 50

# 3. Evaluate model on 2025 holdout test set:
python src/evaluate_convlstm.py

# 4. Generate 2027 future prediction:
python src/predict_future.py

# 5. Run full Phase 5 analytics:
python src/calculate_urban_area.py
python src/calculate_growth_rates.py
python src/analyze_urban_transitions.py
python src/analyze_spatial_growth.py
python src/generate_phase5_visualizations.py
```
