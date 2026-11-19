# MCA Minor Project Handover Guide
## Bengaluru Urban Growth Detection and Prediction using ConvLSTM

> **Welcome!** This guide contains everything you need to run, understand, and present this project for your MCA evaluation and viva defense.

---

## 1. Quickstart: Run the Application in 3 Minutes

### Prerequisites
- **Python 3.10 or 3.11** installed on your system ([Download Python](https://www.python.org/downloads/)).
- Windows PowerShell, macOS Terminal, or Linux Bash.

### Step 1: Open the Project Folder
Open your terminal (PowerShell or Command Prompt) and navigate into this folder:
```powershell
cd "path/to/Urban_Growth_Project"
```

### Step 2: Create & Activate Virtual Environment
**On Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell gives an execution policy error, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and try again).*

**On macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Required Packages
```bash
pip install -r requirements.txt
```
*(Takes ~1–2 minutes; all dependencies like PyTorch, Streamlit, Folium, and Pandas are specified with compatible versions).*

### Step 4: Launch the Interactive Dashboard
```bash
streamlit run dashboard/app.py
```
Your browser will automatically open: **`http://localhost:8501`**.

---

## 2. Project Presentation & Viva "Cheat Sheet"

Use these points directly when speaking with project guides, examiners, or evaluators:

### A. Project Summary
* **Title:** Bengaluru Urban Growth Detection and Prediction using ConvLSTM
* **Domain:** Remote Sensing, Geospatial Data Science & Deep Learning
* **Goal:** Model 10 years of historical urban expansion (2015–2025) across Bengaluru Urban District and forecast urban growth for the year **2027**.

### B. Core Dataset Specifications
* **Satellite Platform:** USGS Landsat 8 and Landsat 9 (Surface Reflectance).
* **Spatial Resolution:** 30 meters per pixel.
* **Coordinate System:** Projected to **EPSG:32643 (UTM Zone 43N)** for accurate metric area measurements.
* **Study Area:** Bengaluru Urban District defined strictly by FAO GAUL 2025 (GAUL code 125532; total spatial extent: **2,169.83 km²**).
* **Temporal Timesteps:** Biennial intervals: **2015, 2017, 2019, 2021, 2023, 2025** (6 historical timesteps) $\to$ predicting **2027**.

### C. Model Architecture & Training
* **Model Type:** **ConvLSTM (Convolutional Long Short-Term Memory)**.
* **Why ConvLSTM?**
  * Standard CNNs only process static 2D spatial features and ignore temporal order.
  * Standard LSTMs only accept 1D vectors and lose spatial geometry.
  * **ConvLSTM replaces matrix multiplication inside LSTM gates with 2D convolutional operators**, simultaneously preserving spatial geometry and learning long-term temporal trends.
* **Model Parameters:** **43,937 trainable weights** (lightweight, prevents overfitting on regional raster sequences).
* **Training / Testing Strategy:**
  * Trained on spatial patches ($64 \times 64$ pixels) using 2015–2023 timesteps.
  * Tested strictly on the **2025 holdout ground truth** to ensure zero temporal leakage.

### D. Benchmark Results (Holdout 2025 Evaluation)
* **Pixel Accuracy:** **88.33%**
* **F1-Score (Dice Coefficient):** **88.07%**
* **Mean Intersection over Union (IoU):** **78.68%**
* **Test Loss:** **0.2801**

### E. Key Numerical Findings
* **2015 Baseline:** **616.59 km²** (28.4% of Bengaluru district urbanized).
* **2025 Observed:** **1,029.61 km²** (47.5% of Bengaluru district urbanized).
* **Decadal Expansion (2015–2025):** **+413.02 km² (+66.98% expansion)** at an average of **+41.3 km²/year**.
* **2027 ConvLSTM Predictions:**
  * **Conservative / Baseline Threshold ($T=0.50$):** **1,085.34 km²** (+55.73 km² new growth vs 2025).
  * **Rapid Urbanization Threshold ($T=0.35$):** **1,177.66 km²** (+148.05 km² new growth vs 2025).
  * **High-Uncertainty Growth Band:** **92.32 km²** (critical transition zones along Whitefield/Outer Ring Road and Sarjapur/Electronic City corridors).

---

## 3. How to Demonstrate the Dashboard

When demoing the project to examiners:
1. **Show the Interactive Timeline:**
   * Drag the slider from **2015 to 2025**: Show how the crimson built-up footprint expands outward from the central core along arterial road corridors.
   * Drag forward to **2027**: Watch the amber prediction fill in the peri-urban fringe.
   * Click **Play Animation**: Let the auto-scrubber demonstrate decadal growth at 60 FPS without lag.
2. **Toggle the Prediction Thresholds:**
   * Switch between **$T=0.50$ (Balanced)** and **$T=0.35$ (Sensitive)** to explain model decision sensitivity.
3. **Switch Basemaps:**
   * Switch to **Satellite View** (Esri World Imagery) to show real landmarks (Kempegowda Airport, Bellandur Lake, Electronic City).
4. **Show Analysis Tabs:**
   * Point out the **Transition Matrix** (shows exact conversion of non-urban to urban land).
   * Point out the **Quadrant Growth Analysis** (shows East and South sectors leading expansion).

---

## 4. Project Directory Structure

```text
Urban_Growth_Project/
├── dashboard/
│   ├── app.py                     # Main Streamlit web application
│   ├── timeline_map.py            # High-performance 60 FPS Leaflet time-machine
│   ├── data_loader.py             # Geospatial and tabular metrics loaders
│   └── ui_components.py          # Custom CSS, KPI cards, and chart components
├── models/
│   └── convlstm/
│       └── best_convlstm.pth      # Pre-trained PyTorch weights (43.9k params)
├── data/
│   └── raw/
│       └── bengaluru_boundary.geojson  # Official FAO GAUL district boundary
├── outputs/
│   ├── phase3/                    # Model training logs, confusion matrix, loss curves
│   ├── phase4/                    # Raw 2027 prediction rasters & threshold calibration
│   └── phase5/
│       ├── web_overlays/          # Pre-rendered transparent PNG map overlays (2015-2027)
│       ├── analysis/              # CSV transition matrices, quadrant & concentric ring data
│       ├── figures/               # High-resolution publication plots
│       └── reports/               # Academic synthesis and interpretation reports
├── src/                           # Complete end-to-end Python pipeline (Phases 1 to 5)
├── requirements.txt               # Locked pip dependencies
├── README.md                      # Complete academic project documentation
└── HANDOVER_GUIDE.md              # This guide!
```

---

## 5. Frequently Asked Viva Questions (and Exact Answers)

**Q1: Where did you get the ground truth for urban vs non-urban?**  
> *"Ground truth was derived using Google Dynamic World / ESA WorldCover multi-temporal land cover classifications validated against Landsat 8/9 surface reflectance composites, aligned to 30-meter resolution in UTM Zone 43N."*

**Q2: Why did you test two prediction thresholds (0.35 and 0.50)?**  
> *"Because urban growth is probabilistic, not binary. 0.50 represents standard statistical parity where the model is highly confident. 0.35 was calibrated to capture emerging low-density peri-urban transitions. The 92.32 km² difference between them represents the decision-uncertainty zone where urban planners must focus attention."*

**Q3: Can the model run on a CPU without a GPU?**  
> *"Yes. The ConvLSTM model has only 43,937 parameters (~533 KB). The web dashboard displays pre-rendered georeferenced rasters, allowing it to run smoothly on any laptop CPU with 4GB+ RAM."*

---

*Good luck with your MCA evaluation!*

