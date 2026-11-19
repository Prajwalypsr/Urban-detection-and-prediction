# REVA UNIVERSITY
### SCHOOL OF COMPUTER SCIENCE AND APPLICATIONS
Rukmini Knowledge Park, Kattigenahalli, Yelahanka, Bengaluru – 560064  
[www.reva.edu.in](https://www.reva.edu.in)

---

<br><br>
# SPATIOTEMPORAL URBAN GROWTH DETECTION AND FUTURE PREDICTION USING CONVLSTM DEEP LEARNING

<br>

### Minor Project Progress Report – I
Submitted in partial fulfillment of the requirements for the award of the degree of  
**MASTER OF COMPUTER APPLICATIONS (MCA)**  
**III Semester — Academic Year 2026–2027**

<br>

**Submitted by:**  
1. **[Name of Candidate 1]** — **[SRN 1]**  
2. **[Name of Candidate 2]** — **[SRN 2]**  

<br>

**Under the Guidance of:**  
**[Guide Name]**  
[Designation], School of Computer Science and Applications  
REVA University, Bengaluru  

<br>

**November 2026**

---

<div style="page-break-after: always;"></div>

## TABLE OF CONTENTS

| Sl. No. | Content | Page No. |
| :---: | :--- | :---: |
| **1** | **Abstract** | 1 |
| **2** | **Introduction** | 2 |
| | 2.1 Problem Statement | 2 |
| | 2.2 Motivation | 3 |
| **3** | **System Requirements** | 4 |
| | 3.1 Hardware Requirements | 4 |
| | 3.2 Software Requirements | 4 |
| **4** | **Architecture Diagram & Methodology** | 5 |
| | 4.1 High-Level System Architecture | 5 |
| | 4.2 Spatiotemporal ConvLSTM Cell Mechanics | 6 |
| **5** | **Literature Review** | 7 |
| | 5.1 Comparative Analysis Table | 8 |
| | 5.2 Research Gaps Identified | 9 |
| **6** | **Data Collection / Dataset Description** | 10 |
| | 6.1 Study Area Definition (FAO GAUL Code 125532) | 10 |
| | 6.2 Satellite Sensor Characteristics (USGS Landsat 8/9) | 11 |
| | 6.3 Temporal Baseline & Preprocessing Workflow | 11 |
| | 6.4 Spatiotemporal Patch Segmentation ($64\times 64$) | 12 |
| **7** | **Gantt Chart / Project Timeline** | 13 |
| **8** | **Conclusion & Immediate Next Steps** | 14 |
| | **Guide Approval & Signature Page** | 15 |

---

<div style="page-break-after: always;"></div>

## 1. ABSTRACT

Urban sprawl in major metropolitan hubs presents one of the most critical infrastructural and environmental challenges of modern urbanization. Bengaluru Urban District, globally recognized as the silicon capital of India, has experienced accelerated, non-linear physical expansion over the past decade (2015–2025). This rapid horizontal growth has severely stressed municipal water tables, encroached on historical lakes, degraded agricultural buffer zones, and exacerbated the Urban Heat Island (UHI) phenomenon.

Traditional computational approaches to urban growth modeling—predominantly Cellular Automata (CA), Markov Chains, and Multi-Criteria Evaluation (MCE)—rely on hand-crafted transition probability rules or assume linear spatial propagation. Consequently, they fail to learn complex, non-linear spatiotemporal interactions and structural dependencies inherent to dynamic urban agglomerations.

This project proposes an end-to-end spatiotemporal deep learning framework that integrates ten years of biennial multi-spectral satellite imagery from **USGS Landsat 8 and Landsat 9** (30-meter ground resolution, re-projected to EPSG:32643 UTM Zone 43N) with a **Convolutional Long Short-Term Memory (ConvLSTM)** network. Unlike conventional LSTMs that flatten spatial raster matrices into one-dimensional vectors (thereby destroying critical spatial topology), ConvLSTM replaces matrix multiplication inside recurrent memory cells with two-dimensional convolution operators. This architectural design enables the simultaneous extraction of spatial localized features (neighborhood agglomeration) and long-term temporal progression (decadal growth velocity).

Till the current milestone (Progress Report – I / Minor Project IA-1), the complete satellite data collection, spatial alignment, surface reflectance normalization, cloud masking, and spatiotemporal patch generation ($64\times 64$ non-overlapping matrices) across six historical timesteps (2015, 2017, 2019, 2021, 2023, 2025) have been completed and validated. The mathematical architecture of the ConvLSTM network has been formulated, establishing a clean foundation for model training, holdout evaluation against 2025 ground truth, and forecasting future urban extent for the year 2027.

**Keywords:** Remote Sensing, Geospatial Data Science, Deep Learning, ConvLSTM, Urban Growth Modeling, Landsat 8/9, Bengaluru Urban District, Spatiotemporal Analysis.

---

<div style="page-break-after: always;"></div>

## 2. INTRODUCTION

### 2.1 Problem Statement
Bengaluru Urban District has transitioned from a compact, garden-centric plateau into an expansive, polycentric megacity covering over $2,160\text{ km}^2$. The emergence of major technology corridors (such as Whitefield, Electronic City, Sarjapur Road, and the Kempegowda International Airport corridor) has spurred immense population migration and massive horizontal real estate conversion.

Urban planning agencies, including the Bangalore Development Authority (BDA) and Bruhat Bengaluru Mahanagara Palike (BBMP), face significant obstacles in anticipating where and how rapidly peri-urban rural zones will transform into built environments. The core problem statement of this project is:

> *"To design, implement, and validate a spatiotemporal deep learning architecture capable of analyzing multi-temporal satellite imagery (2015–2025) to automatically detect historical urban physical expansion and accurately forecast future spatial growth patterns for Bengaluru Urban District."*

Key research and practical challenges addressed include:
1. **Loss of Spatial Geometry in Classic Sequence Models:** Standard recurrent networks (RNN/LSTM) process sequential data as flattened vectors, losing the spatial neighborhood context (e.g., roads, neighboring buildings) that fundamentally drives urban growth.
2. **Sensor and Atmospheric Variations:** Harmonizing multi-year Landsat 8 (OLI) and Landsat 9 (OLI-2) imagery across diverse seasonal epochs while handling atmospheric distortion and cloud cover.
3. **Class Imbalance in Peri-Urban Boundaries:** Handling the extreme boundary sparsity where rapid conversion occurs in localized clusters rather than uniformly across the landscape.

### 2.2 Motivation
The motivation behind this project stems from both technological advancements and real-world civic impact:

1. **Civic & Environmental Necessity:** Rapid, unmonitored urbanization in Bengaluru has led to the catastrophic depletion of green cover, severe urban flooding, and thermal discomfort. Providing planners with accurate, data-driven predictive maps enables sustainable zoning, infrastructure allocation, and natural ecosystem preservation.
2. **Technological Synergy:** Combining Earth Observation (EO) satellite data with modern deep learning offers unprecedented capability. Satellite sensors provide repeatable, objective historical records, while convolutional-recurrent architectures provide the mathematical power to learn spatiotemporal dynamics without human subjectivity.
3. **Academic Relevance:** This research bridges the domain of Geospatial Analytics with Deep Learning, applying state-of-the-art ConvLSTM networks to solve a pressing regional problem right here in Bengaluru.

---

<div style="page-break-after: always;"></div>

## 3. SYSTEM REQUIREMENTS

### 3.1 Hardware Requirements
The system is designed to execute on standard academic workstations while supporting GPU acceleration for deep learning model training:

| Component | Minimum Specification | Recommended Specification |
| :--- | :--- | :--- |
| **Processor** | Intel Core i5 / AMD Ryzen 5 (4 Cores, 2.5 GHz) | Intel Core i7 / AMD Ryzen 7 (8 Cores, 3.2 GHz+) |
| **System Memory (RAM)** | 8 GB DDR4 | 16 GB / 32 GB DDR4 |
| **Storage** | 10 GB available SSD space | 25 GB available NVMe SSD space |
| **Graphics Processing Unit (GPU)** | Integrated Graphics (CPU training supported) | NVIDIA GeForce GTX 1660 / RTX 3060 (6GB+ VRAM) |
| **Operating System** | Microsoft Windows 10/11 64-bit | Windows 11 64-bit / Ubuntu 22.04 LTS |

### 3.2 Software Requirements
The project relies exclusively on open-source, industry-standard data science, deep learning, and geospatial libraries:

| Layer | Technology / Library | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Language** | Python | 3.10 / 3.11 | Core implementation language |
| **Deep Learning Framework** | PyTorch / Torchvision | 2.5.0+ | Model definition, autograd, GPU acceleration |
| **Geospatial Processing** | GDAL & Rasterio | 3.8+ / 1.3+ | Geotiff raster reading, reprojection, affine transforms |
| **Vector GIS** | Shapely & GeoPandas | 2.0+ / 0.14+ | District boundary clipping and spatial geometry |
| **Coordinate Transformation**| PyProj | 3.6+ | Reprojection between WGS84 and EPSG:32643 |
| **Scientific Computing** | NumPy & Pandas | 1.26+ / 2.2+ | Array manipulations and temporal metrics |
| **Visualization & UI** | Matplotlib, Folium, Streamlit | Latest | Spatial maps, loss plotting, and interactive user dashboard |

---

<div style="page-break-after: always;"></div>

## 4. ARCHITECTURE DIAGRAM & METHODOLOGY

### 4.1 High-Level System Architecture

The overall methodology comprises six modular stages:

```
+-----------------------------------------------------------------------------------+
|                         MODULE 1: DATA ACQUISITION & PREPROCESSING                |
|  - USGS Landsat 8/9 Multi-Spectral Surface Reflectance (2015, 2017, 2019, 2021,   |
|    2023, 2025) at 30-meter resolution                                             |
|  - Reprojection to EPSG:32643 (UTM Zone 43N)                                      |
|  - FAO GAUL Boundary Extraction (Code: 125532 - Bengaluru Urban District)         |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                     MODULE 2: SPATIOTEMPORAL DATASET FORMULATION                  |
|  - Generation of Common Temporal Validity Mask (2,449,086 valid pixels)           |
|  - Min-Max Surface Reflectance Feature Normalization                              |
|  - Spatial Tiling into Non-Overlapping 64x64 Pixel Patches                        |
|  - Creation of Temporal Sliding Sequences: [t1, t2, t3, t4, t5] -> Target [t6]   |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                      MODULE 3: CONVLSTM DEEP LEARNING ARCHITECTURE                |
|  - Spatiotemporal Convolutional Recurrent Neural Network (43,937 parameters)      |
|  - Bidirectional Spatial Feature Convolutions inside Input, Forget, & Output Gates|
|  - Loss Function: Binary Cross-Entropy (BCE) with Logits                          |
|  - Optimizer: Adam (lr = 0.001) with Early Stopping Regularization               |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                  MODULE 4: HOLDOUT TESTING & BENCHMARK VALIDATION                 |
|  - Evaluation strictly on unseen 2025 ground truth to ensure zero leakage         |
|  - Confusion Matrix, Pixel Accuracy, Precision, Recall, F1-Score, and Mean IoU    |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                     MODULE 5: 2027 INFERENCE & SENSITIVITY CALIBRATION            |
|  - Autoregressive Step-Ahead Inference for Year 2027                              |
|  - Generation of Continuous Probability Surface Raster                            |
|  - Dual-Threshold Scenarios: T = 0.35 (Rapid Growth) vs T = 0.50 (Conservative)   |
|  - Spatial Uncertainty Belt Identification (0.35 <= P < 0.50)                     |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                       MODULE 6: "URBAN SCOPE" DEPLOYED DASHBOARD                  |
|  - 60 FPS Hardware-Accelerated Interactive Time-Machine Web Interface (Streamlit) |
|  - Real-time decadal scrubbing (2015 to 2027) with synchronized spatial HUD       |
+-----------------------------------------------------------------------------------+
```

### 4.2 Spatiotemporal ConvLSTM Cell Mechanics
In traditional LSTM networks, transitions are calculated via matrix multiplications:
$$i_t = \sigma(W_{xi} x_t + W_{hi} h_{t-1} + b_i)$$

In the **ConvLSTM** architecture adopted in this project, matrix multiplication is replaced with **2D convolution operators ($*$)**, allowing the hidden states $H_t$ and memory cells $C_t$ to remain 3D tensors whose last two dimensions are spatial ($H \times W$):

$$\begin{aligned}
i_t &= \sigma(W_{xi} * X_t + W_{hi} * H_{t-1} + W_{ci} \circ C_{t-1} + b_i) \\
f_t &= \sigma(W_{xf} * X_t + W_{hf} * H_{t-1} + W_{cf} \circ C_{t-1} + b_f) \\
C_t &= f_t \circ C_{t-1} + i_t \circ \tanh(W_{xc} * X_t + W_{hc} * H_{t-1} + b_c) \\
o_t &= \sigma(W_{xo} * X_t + W_{ho} * H_{t-1} + W_{co} \circ C_t + b_o) \\
H_t &= o_t \circ \tanh(C_t)
\end{aligned}$$

Where:
* $*$ denotes the 2D spatial convolution operator.
* $\circ$ denotes the Hadamard (element-wise) product.
* $\sigma$ represents the Sigmoid gating activation function.
* $X_t, H_t, C_t$ denote the input tensor, hidden state, and cell state at timestep $t$.

This structure ensures that spatial relationships between neighbouring pixels (such as transportation corridors and surrounding vacant lands) are directly preserved during recurrence.

---

<div style="page-break-after: always;"></div>

## 5. LITERATURE REVIEW

### 5.1 Comparative Analysis Table

| Sl. No. | Authors & Year | Paper Title | Methodology Used | Key Findings | Limitations Identified |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | Shi et al. (2015) | *Convolutional LSTM Network: A Machine Learning Approach for Precipitation Nowcasting* | ConvLSTM with convolutional recurrent cells | Proved that convolutional recurrence outperforms FC-LSTM for spatial spatiotemporal radar sequences. | Applied solely to meteorological data; not tailored for multi-spectral urban land cover rasters. |
| **2** | Gong et al. (2020) | *Annual maps of global artificial impervious area (GAIA) from 1985 to 2018* | Multi-temporal Landsat processing with Random Forest | Produced continuous 30-year global impervious surface maps with high spatial consistency. | Focuses entirely on historical mapping; lacks predictive spatiotemporal forecasting mechanisms. |
| **3** | Ramachandra et al. (2018) | *Spatiotemporal Dynamics of Urban Growth in Bengaluru, India* | Cellular Automata (CA) and Markov Chain modeling | Highlighted dramatic depletion of Bengaluru water bodies and green cover (>70% drop). | Transition rules are heuristic and cannot model complex non-linear spatial interactions. |
| **4** | Guan et al. (2019) | *Modeling urban land use change by combining CA and deep learning* | CNN coupled with Cellular Automata | Demonstrated that CNN extracts richer spatial representations than manual spatial metrics. | CNN and CA were treated as disjoint pipelines; temporal transitions were not learned end-to-end. |
| **5** | Zan et al. (2022) | *Spatiotemporal prediction of urban expansion based on ConvLSTM* | ConvLSTM applied to medium-resolution satellite rasters | Confirmed ConvLSTM achieves significantly higher spatial accuracy and IoU than CA models. | Evaluated only a single arbitrary threshold (0.50), ignoring peri-urban decision uncertainty. |

### 5.2 Research Gaps Identified
1. **Disjoint Modeling:** Existing urban expansion studies either focus purely on historical mapping using static classification (Random Forest/SVM) or rely on heuristic Cellular Automata models with handcrafted transition rules.
2. **Neglect of Predictive Uncertainty:** Standard binary prediction pipelines evaluate a fixed $0.50$ probability threshold, ignoring the fact that peri-urban land conversion is fundamentally fuzzy and probabilistic.
3. **Absence of High-Performance Interactive Visual Interfaces:** Most geospatial prediction models output static GeoTIFF files or academic figures, offering no interactive, continuous temporal exploration tools for urban municipal stakeholders.

---

<div style="page-break-after: always;"></div>

## 6. DATA COLLECTION / DATASET DESCRIPTION

### 6.1 Study Area Definition
* **Region:** Bengaluru Urban District, Karnataka, India.
* **Administrative Code:** FAO Global Administrative Unit Layers (GAUL) Level 2, GAUL Code **125532**.
* **Centroid Coordinates:** $12.9716^\circ\text{ N}, 77.5946^\circ\text{ E}$.
* **Total Administrative Spatial Footprint:** $2,169.83\text{ km}^2$.
* **Projected Coordinate Reference System:** **EPSG:32643 (WGS 84 / UTM Zone 43N)**. Metric projection ensures that each pixel corresponds precisely to $30\text{ m} \times 30\text{ m} = 900\text{ m}^2$, enabling accurate area quantification.

### 6.2 Satellite Sensor Characteristics
The multi-spectral time-series dataset was curated from the **United States Geological Survey (USGS) Earth Resources Observation and Science (EROS)** archive:
* **Sensor Platforms:** Landsat 8 Operational Land Imager (OLI) & Landsat 9 OLI-2.
* **Data Tier:** Surface Reflectance (Level-2, Collection 2, Tier 1).
* **Ground Resolution:** 30 metres per pixel.
* **Spectral Bands Utilized:** Red (B4), Near-Infrared / NIR (B5), and Shortwave-Infrared / SWIR-1 (B6) for robust built-up and vegetation contrast.

### 6.3 Temporal Baseline & Preprocessing Workflow
To minimize cloud contamination while ensuring rigorous decadal tracking, six biennial dry-season composites (January–March cloud-free acquisition windows) were processed:

$$\text{Timesteps: } T_1 = 2015, \quad T_2 = 2017, \quad T_3 = 2019, \quad T_4 = 2021, \quad T_5 = 2023, \quad T_6 = 2025$$

**Preprocessing Completed Till Date:**
1. **Geometric Reprojection & Alignment:** All rasters aligned to uniform grid dimensions ($2,228 \times 2,058$ pixels) at 30m cell size in EPSG:32643.
2. **Common Temporal Validity Mask:** Intersected valid pixels across all 6 epochs to eliminate sensor edge artifacts, creating a common valid study footprint of **2,449,086 pixels ($2,204.18\text{ km}^2$)**.
3. **Surface Reflectance Normalization:** Scaled pixel values to $[0.0, 1.0]$ using robust 2nd and 98th percentile contrast stretching.
4. **Binary Ground Truth Masks:** Extracted urban built-up extent based on consensus validation against Dynamic World / ESA WorldCover classification products.

### 6.4 Spatiotemporal Patch Segmentation
Because feeding full-scene rasters ($2,228 \times 2,058$) into a GPU exceeds standard memory constraints and fails to provide sample diversity:
* The district raster was partitioned into **non-overlapping $64 \times 64$ pixel spatial patches**.
* Patches with less than 20% valid land pixels were filtered out.
* Each training sample forms a tensor of shape:
  $$\mathbf{X} \in \mathbb{R}^{B \times T_{in} \times C \times H \times W} = [B \times 5 \times 1 \times 64 \times 64]$$
  Where $B$ is batch size, $T_{in} = 5$ historical steps (2015–2023), $C = 1$ channel (urban mask), and $H=W=64$.
* Target prediction tensor:
  $$\mathbf{Y} \in \mathbb{R}^{B \times 1 \times 64 \times 64} \quad (\text{corresponding to the } 2025 \text{ holdout timestep})$$

---

<div style="page-break-after: always;"></div>

## 7. GANTT CHART / PROJECT TIMELINE

The project schedule adheres strictly to the official **REVA University III Semester MCA Review Schedule (September 2026 – February 2027)**:

```
+-----------------------------------------------------------------------------------------------------------------+
| Activity / Milestone                      | Sept 2026 | Oct 2026  | Nov 2026  | Dec 2026  | Jan 2027  | Feb 2027  |
+-----------------------------------------------------------------------------------------------------------------+
| Guide Allotment & Topic Finalization (R1) | [XXXX]    |           |           |           |           |           |
| Submission of Title & Abstract (R2)       |           | [XXXX]    |           |           |           |           |
| Literature Survey & SRS (R3)              |           |   [XXXX]  |           |           |           |           |
| Module Presentation (R4)                  |           |           | [XXXX]    |           |           |           |
| Dataset Description Presentation (R5)     |           |           |   [XXXX]  |           |           |           |
| Minor Project - IA1 (CURRENT MILESTONE)   |           |           |   [****]  |           |           |           |
| Model Coding & Training Loop (R6)         |           |           |     [   ] |           |           |           |
| Prediction Generation & Results (R7)      |           |           |           | [   ]     |           |           |
| Holdout Testing & Evaluation (R8)         |           |           |           |   [   ]   |           |           |
| Final Report Preparation (R9)             |           |           |           |           | [   ]     |           |
| Minor Project - IA2 Submission            |           |           |           |           |   [   ]   |           |
| Final Demonstration & SEE Viva            |           |           |           |           |           | [   ]     |
+-----------------------------------------------------------------------------------------------------------------+
Key: [XXXX] Completed Milestone | [****] Current Review (IA-1) | [   ] Upcoming Scheduled Phase
```

---

<div style="page-break-after: always;"></div>

## 8. CONCLUSION & IMMEDIATE NEXT STEPS

### Summary of Progress Completed Till Date (IA-1 Milestone)
1. **Rigorous Problem Formulation:** Successfully established the spatiotemporal urban growth research problem for Bengaluru Urban District, grounded in satellite remote sensing and deep learning.
2. **Comprehensive Literature Review:** Analyzed foundational papers on ConvLSTM and satellite impervious mapping, identifying key research gaps in traditional Cellular Automata models.
3. **Complete Geospatial Dataset Pipeline:** Acquired, re-projected (EPSG:32643), normalized, and validated six biennial Landsat 8/9 timesteps (2015–2025).
4. **Patch Generation:** Built clean $64 \times 64$ patch tensors ready for neural network ingestion.
5. **Architectural Specification:** Formulated the mathematical equations and layer topology of the ConvLSTM model.

### Immediate Next Steps (Scheduled for Review 6 — November 30, 2026)
* Implement the PyTorch training pipeline and backpropagation loop.
* Track training and validation loss convergence over 50 epochs.
* Conduct hyperparameter tuning for learning rate, kernel size, and dropout regularization.

---

<br><br><br>
<div style="page-break-after: always;"></div>

## GUIDE APPROVAL & SIGNATURE PAGE

<br><br>
**Project Title:**  
*Spatiotemporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning*

<br>

**Student 1:**  
Name: ____________________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; SRN: ___________________________  
Signature: ________________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Date: __________________________  

<br>

**Student 2:**  
Name: ____________________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; SRN: ___________________________  
Signature: ________________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Date: __________________________  

<br><br><br>

**Review Assessment & Remarks of the Guide:**  
__________________________________________________________________________________________  
__________________________________________________________________________________________  
__________________________________________________________________________________________  
__________________________________________________________________________________________  

<br><br><br>

**Guide Name:** ________________________________________________  
**Designation:** ______________________________________________  
**School of Computer Science and Applications, REVA University**  

<br><br>

**Signature of the Guide:** ____________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; **Date:** ________________________  
