> **Updated 2027 prediction view**
>
> Predict opens a two-year ranking of potential new built-up areas from the 2025 baseline. Orange marks the highest-ranked tenth of non-built cells. This is a fixed inspection area, not an estimate of citywide expansion. The 10 m satellite imagery provides context for 30 m analysis.
>
> See the [validation results and reproduction steps](outputs/growth_risk/VALIDATION.md). The ConvLSTM statistics, forecast totals and cutoffs below refer to the legacy model. Its overall classification accuracy does not measure how well it predicts new development.
>
> Launch with `streamlit run dashboard/app.py` from the project root, or open `dashboard/UrbanScope.html` with the adjacent `viewer` folder intact.

# URBAN SCOPE: Bengaluru Urban Growth Detection & Prediction

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.6.0-EE4C2C.svg)](https://pytorch.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.42+-FF4B4B.svg)](https://streamlit.io/)
[![Rasterio](https://img.shields.io/badge/Rasterio-1.4.3-green.svg)](https://rasterio.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A spatio-temporal deep learning research platform and interactive geospatial time machine for monitoring decadal urban expansion (2015–2025) and forecasting future built-up footprint dynamics (2027) across **Bengaluru Urban District, Karnataka, India**.

---

## 🌆 Project Highlights

- **Study Area:** Bengaluru Urban District (FAO GAUL Level 2, Code: 125532), Southern India.
- **Total Valid Footprint:** 2,449,086 cloud-free pixels ($2,204.18\text{ km}^2$) at 30-meter resolution (`EPSG:32643 - UTM Zone 43N`).
- **Satellite Earth Observation:** 10-year bi-annual archive (2015, 2017, 2019, 2021, 2023, 2025) of Landsat 8/9 Surface Reflectance (6 bands) paired with Google Earth Engine Dynamic World consensus built-up labels.
- **Deep Learning Architecture:** Spatio-Temporal Convolutional LSTM (ConvLSTM) combining spatial convolution filters with recurrent memory gates (43,937 parameters).
- **Independent Holdout Benchmark (2025 Target):**
  - **Accuracy:** `88.33%`
  - **Precision:** `95.58%` (Very low false sprawl generation)
  - **Recall:** `81.65%`
  - **F1-Score:** `88.07%`
  - **Intersection over Union (IoU):** `78.68%`
- **Decadal Expansion Finding:** Built-up land expanded from **756.24 km² (34.31%)** in 2015 to **1,066.69 km² (48.39%)** in 2025—adding **+310.45 km² (+41.05%)** with peak expansion surging at **46.42 km²/year** during 2023–2025.
- **2027 Projections:**
  - *Calibrated Scenario ($\theta = 0.35$):* **1,097.41 km² (49.79%)**
  - *Conservative Scenario ($\theta = 0.50$):* **1,005.09 km² (45.60%)**
  - *Threshold-Sensitive Frontier:* **92.32 km² (4.19%)** boundary zone along Sarjapur, Whitefield, and Yelahanka.

---

## 🕹️ Interactive Time Machine Interface (Urban Scope)

The application features a 60 FPS, client-side geospatial time machine:
- **Drag Backward:** Explore historical urban growth from 2015 to 2025.
- **Drag Forward:** Watch the predicted future footprint through 2027.
- **Automated Playback:** Seamless timelapse playback with speed controls (0.5x, 1x, 2x).
- **Zero-Blink Transitions:** Hardware-accelerated canvas opacity crossfading with pre-loaded base64 georeferenced raster overlays.
- **Live Statistics HUD:** Real-time interpolated built-up area ($\text{km}^2$), coverage percentage, and clear observation badges (`🛰️ OBSERVED SATELLITE DATA` vs `⚠️ MODEL PREDICTION`).

---

## 📁 Repository Structure

```text
Urban_Growth_Project/
├── dashboard/
│   ├── app.py                     # Main Streamlit application entry point
│   ├── timeline_map.py            # 60fps Leaflet time-machine engine
│   ├── data_loader.py             # Streamlit-cached resilient data loader
│   └── ui_components.py           # Urban Scope editorial styling & UI widgets
│
├── src/
│   ├── calculate_urban_area.py    # Phase 5.1 area calculation & validation
│   ├── calculate_growth_rates.py  # Phase 5.2 expansion rates, deltas & CAGR
│   ├── analyze_urban_transitions.py # Phase 5.3 4-class pixel transition matrices
│   ├── analyze_spatial_growth.py  # Phase 5.4 directional quadrant & radial ring analysis
│   └── generate_phase5_visualizations.py # Phase 5.5 prediction & uncertainty plots
│
├── data/
│   └── raw/
│       └── bengaluru_boundary.geojson # Official FAO GAUL 2025 boundary vector
│
├── models/
│   └── convlstm_best.pth          # Best trained PyTorch ConvLSTM checkpoint (Epoch 39)
│
├── outputs/
│   ├── phase5/
│   │   ├── analysis/              # Validated CSV analysis tables (rates, transitions, quadrants)
│   │   ├── figures/               # High-res publication-quality maps & charts
│   │   ├── reports/               # Structured JSON audit reports & synthesis
│   │   ├── statistics/            # District-wide urban statistics tables
│   │   └── web_overlays/          # Lightweight georeferenced web overlays for 60fps map
│   └── figures/                   # Timeseries multi-year overview maps
│
├── .gitignore                     # Excludes heavy raw rasters (>25MB), caches, and envs
├── requirements.txt               # Complete Python dependencies
└── README.md
```

---

## 🚀 Quick Start & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/PYPSR/Urban_Growth_Project.git
cd Urban_Growth_Project
```

### 2. Set Up Virtual Environment
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Launch the Interactive Dashboard
```bash
streamlit run dashboard/app.py
```
Open your browser at `http://localhost:8501`.

---

## 🔬 Methodology Overview

1. **Phase 1: Satellite Data Acquisition**  
   Harmonized Landsat 8/9 surface reflectance composites (6 bands: Blue, Green, Red, NIR, SWIR-1, SWIR-2) across 6 bi-annual epochs.
2. **Phase 2: Spatio-Temporal Standardization**  
   Common temporal validity mask of 2,449,086 pixels, training-only z-score normalization, and chronological sequence patch extraction ($64 \times 64$).
3. **Phase 3: Deep Spatio-Temporal Modeling (ConvLSTM)**  
   Simultaneous learning of spatial neighborhood agglomeration and multi-year temporal momentum. Best checkpoint selected via validation early stopping.
4. **Phase 4: District-Wide 2027 Future Extrapolation**  
   Inference over 2023–2025 inputs generating continuous probability surfaces and calibrated decision masks.
5. **Phase 5: In-Depth Results Analysis & Product Experience**  
   Rate modeling, pixel transition matrices, directional corridors, uncertainty zone analysis, and the 60fps timeline time machine.

---

## 📜 Citation

```bibtex
@mastersthesis{bengaluru_urban_growth_convlstm_2026,
  title={Multi-Temporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning: A Decadal Study of Bengaluru Urban District (2015--2027)},
  author={MCA Project Team},
  school={Department of Computer Applications},
  year={2026},
  address={Bengaluru, Karnataka, India}
}
```

---

## ⚖️ License

Distributed under the MIT License. See `LICENSE` for more information.
