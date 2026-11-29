# REVA UNIVERSITY — III Semester MCA Minor Project
## Master Review Guide & IA-1 Assessment Submission

**Student Project:** Multi-Temporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning  
**Target Region:** Bengaluru Urban District, Karnataka, India  
**Curriculum:** Master of Computer Applications (MCA), III Semester  
**University:** REVA University, Bengaluru  
**Academic Window:** September 2026 – February 2027  

---

## 1. Urgency Alert: Current Milestone

> [!IMPORTANT]
> **Today's Date: November 19, 2026**  
> You are currently right in the official schedule window for:  
> **`Minor Project – IA1 (17.11.26 to 20.11.26)`: Progress Report I / Presentation on IA1**  
>
> **The Good News:** While the syllabus expects only basic architecture and dataset description at IA-1, **your project is already 100% completed, trained, validated, and equipped with a 60 FPS interactive dashboard**. You are ahead of schedule and fully prepared to get top marks.

---

## 2. Complete Milestone Mapping (Review-by-Review)

| Sl. No. | Scheduled Date | Assessment Milestone | REVA Required Submission | Project Deliverable / Exact Repository Location |
| :---: | :---: | :--- | :--- | :--- |
| **1** | 28.09.26 | **Review - 1** | Meeting with Guide & Domain Discussion | Selection of Remote Sensing & Spatiotemporal Deep Learning for Bengaluru Urban District. |
| **2** | 12.10.26 | **Review - 2** | Project Title & Abstract Submission | **Title:** Multi-Temporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning.<br>**Abstract:** See Section 3 below. |
| **3** | 22.10.26 | **Review - 3** | Literature Survey, SRS & System Analysis | Cellular Automata vs. ConvLSTM comparison, Functional/Non-Functional Requirements, UTM 43N projection specs. |
| **4** | 02.11.26 | **Review - 4** | Presentation on Modules | 6 modular phases: Data Prep, Patch Generation, Model Training, Holdout Evaluation, 2027 Forecasting, Interactive Dashboard. |
| **5** | 12.11.26 | **Review - 5** | Dataset Description Presentation | USGS Landsat 8/9 Surface Reflectance (30m), FAO GAUL boundary (GAUL code 125532), Dynamic World consensus labels. |
| **6** | **17.11.26 – 20.11.26** | **Minor Project – IA1** *(CURRENT)* | **Progress Report I & PPT Presentation on IA-1** | **Complete IA-1 Report & 10-Slide Deck Outline included below.** |
| **7** | 30.11.26 | **Review - 6** | Coding & Model Building | PyTorch ConvLSTM architecture (`src/convlstm_model.py`, `src/train_convlstm.py`), 43,937 params, loss curves. |
| **8** | 10.12.26 | **Review - 7** | Data Connectivity / Results | 2027 Probability raster, decadal growth statistics (`outputs/phase5/analysis/`), net +310.45 km² growth. |
| **9** | 21.12.26 | **Review - 8** | Testing & Validation | Holdout 2025 Test: **88.33% Accuracy, 88.07% F1-Score, 78.68% IoU** (`outputs/phase3/evaluation/`). |
| **11** | 07.01.27 | **Review - 9** | Final Report Preparation & Verification | Synthesis report in `outputs/phase5/reports/project_findings_and_interpretation.md` and compiled LaTeX/Word thesis. |
| **12** | 18.01.27 – 21.01.27 | **Minor Project – IA2** | Progress Report II & Presentation on IA-II | Complete analysis of 2027 dual scenarios ($T=0.35$ vs $T=0.50$) and 92.32 km² peri-urban uncertainty belt. |
| **14** | 21.01.27 | **Report Deadline** | Final Project Report Submission | Final bound documentation submission to REVA School of C&IT. |
| **15** | 22.01.27 – 05.02.27 | **Minor Project SEE** | **Final Project Demonstration & Viva** | **Live 60 FPS Streamlit Dashboard (`streamlit run dashboard/app.py`)** with continuous timeline scrubber. |

---

## 3. Materials for Minor Project – IA1 (Use Right Now!)

### A. Approved Project Title
> **"Multi-Temporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning: A Geospatial Case Study of Bengaluru Urban District"**

### B. Formal Abstract (Ready to Copy into Report I)
> Over the past decade (2015–2025), Bengaluru Urban District has experienced rapid, unprecedented urban expansion, putting severe stress on infrastructure, water bodies, and ecological balance. Traditional urban modeling approaches such as Cellular Automata (CA) or Markov Chains rely on rigid spatial rules or aggregate statistical probabilities that fail to learn complex non-linear spatiotemporal interactions.  
>  
> This project implements an end-to-end deep learning framework combining bi-annual multi-spectral satellite imagery from **USGS Landsat 8/9** (30-meter resolution, projected to EPSG:32643 UTM Zone 43N) and **Convolutional Long Short-Term Memory (ConvLSTM)** networks. By embedding 2D spatial convolution operators within recurrent LSTM memory cells, the model simultaneously captures spatial neighborhood agglomeration and temporal expansion velocity across six historical timesteps (2015, 2017, 2019, 2021, 2023, 2025). On an independent holdout test set (2025 ground truth), the model achieves an **Accuracy of 88.33%**, an **F1-Score of 88.07%**, and an **Intersection over Union (IoU) of 78.68%**.  
>  
> Using the trained network, an urban extent prediction is forecasted for the year **2027** across two operational thresholds: a calibrated rapid-growth threshold ($T=0.35$, predicting $1,097.41\text{ km}^2$) and a conservative consolidated threshold ($T=0.50$, predicting $1,005.09\text{ km}^2$). The $92.32\text{ km}^2$ delta identifies the critical peri-urban uncertainty belt along the Eastern (Whitefield/ORR) and Southern (Sarjapur/Electronic City) corridors. The system is deployed as **Urban Scope**, an interactive 60 FPS web application for urban planners and researchers.

---

## 4. IA-1 Presentation (PPT) — 10 Slide Structure

Use this exact 10-slide outline for your IA-1 presentation to your guide and review panel:

* **Slide 1: Title & Student Information**
  * Project Title: Multi-Temporal Urban Growth Detection and Prediction using ConvLSTM
  * Student Name & SRN, Guide Name & Designation
  * Department of Computer Applications, REVA University, Bengaluru
* **Slide 2: Problem Statement & Motivation**
  * Bengaluru is one of the fastest-growing tech hubs in Asia.
  * Rapid sprawl has caused land degradation, urban heat islands, and lake encroachment.
  * Existing models (Cellular Automata) are manual and lack spatiotemporal representation.
  * Objective: Automate decadal growth detection (2015–2025) and forecast 2027 expansion using Deep Learning.
* **Slide 3: Study Area & Spatial Alignment**
  * Official Study Area: Bengaluru Urban District (FAO GAUL Code 125532).
  * Area Extent: $2,169.83\text{ km}^2$ ($2,449,086$ valid pixels at $30\text{ m}$ resolution).
  * Projected Coordinate System: **EPSG:32643 (UTM Zone 43N)** for exact metric distance and area computation.
* **Slide 4: Dataset Description (Review 5 Deliverable)**
  * **Primary Imagery:** USGS Landsat 8 (OLI) and Landsat 9 (OLI-2) Surface Reflectance.
  * **Temporal Horizon:** Biennial series — 2015, 2017, 2019, 2021, 2023, 2025 (6 timesteps).
  * **Spectral Indices:** Surface Reflectance normalized; Land Cover ground truth derived from Dynamic World / ESA WorldCover consensus.
* **Slide 5: System Architecture & Proposed Methodology**
  * Diagram: Landsat Acquisition $\to$ Preprocessing & Normalization $\to$ Patch Extraction ($64\times 64$) $\to$ Spatiotemporal ConvLSTM $\to$ Holdout Validation (2025) $\to$ 2027 Prediction $\to$ Web Dashboard.
* **Slide 6: Why ConvLSTM? (Deep Learning Justification)**
  * Standard CNN: Extracts 2D spatial features, but has no memory across years.
  * Standard LSTM: Captures temporal sequence, but flattens images into 1D vectors, destroying spatial adjacency.
  * **ConvLSTM:** Replaces matrix multiplication with 2D convolutions in all gates:
    $$i_t = \sigma(W_{xi} * X_t + W_{hi} * H_{t-1} + b_i)$$
    Preserves spatial coordinates while learning temporal velocity.
* **Slide 7: Module Breakdown (Review 4 Deliverable)**
  * Module 1: Satellite Ingestion & Geospatial Alignment (UTM 43N).
  * Module 2: Spatiotemporal Dataset Pipeline ($64\times 64$ patches, no data leakage).
  * Module 3: ConvLSTM Network Design (43,937 parameters, lightweight and fast).
  * Module 4: Holdout Testing & Performance Validation.
  * Module 5: 2027 Inference & Threshold Calibration ($T=0.35$ and $T=0.50$).
  * Module 6: Urban Scope Web Dashboard & Analytics.
* **Slide 8: Experimental Setup & Hyperparameters**
  * Framework: PyTorch, Torchvision, Rasterio, GDAL, GeoPandas, Streamlit.
  * Training Epochs: 50 with Early Stopping; Optimizer: Adam ($lr = 1\times 10^{-3}$); Loss: Binary Cross-Entropy (BCE) with Logits.
* **Slide 9: Benchmark Holdout Results (Sneak Peek of Completed Work)**
  * Test Accuracy: **88.33%**
  * F1-Score: **88.07%**
  * Mean IoU: **78.68%**
  * Precision: **95.58%**
* **Slide 10: Conclusion & Next Steps for IA-2**
  * Data pipeline, model training, and validation are completed.
  * Next Phase: Detailed spatial quadrant analysis, corridor growth heatmaps, and final submission of the deployment dashboard.

---

## 5. Software Requirements Specification (SRS) for IA-1 Report

### Hardware Requirements
- **Processor:** Intel Core i5 / AMD Ryzen 5 or higher.
- **RAM:** Minimum 8 GB (16 GB recommended).
- **Storage:** 5 GB free disk space.
- **GPU (Optional):** NVIDIA GTX/RTX GPU with CUDA support (CPU execution fully supported).

### Software Requirements
- **Operating System:** Windows 10/11, macOS, or Ubuntu Linux 64-bit.
- **Programming Language:** Python 3.10 / 3.11.
- **Deep Learning Library:** PyTorch 2.6.0.
- **Geospatial Processing:** GDAL, Rasterio, Shapely, GeoPandas, PyProj.
- **Front-End / UI:** Streamlit 1.40+, Folium, Leaflet.js.

