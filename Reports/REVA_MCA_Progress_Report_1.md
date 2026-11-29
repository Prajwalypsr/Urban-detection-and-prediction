# REVA UNIVERSITY
### SCHOOL OF COMPUTER SCIENCE AND APPLICATIONS
Rukmini Knowledge Park, Kattigenahalli, Yelahanka, Bengaluru – 560064  
[www.reva.edu.in](https://www.reva.edu.in)

---

# SPATIOTEMPORAL URBAN GROWTH DETECTION AND FUTURE PREDICTION USING CONVLSTM DEEP LEARNING

### Minor Project Progress Report – I
Submitted in partial fulfillment of the requirements for the award of the degree of  
**MASTER OF COMPUTER APPLICATIONS (MCA)**  
**III Semester — Academic Year 2026–2027**

**Submitted by:**  
1. **[Student Name 1]** — **[SRN 1]**  
2. **[Student Name 2]** — **[SRN 2]**  

**Under the guidance of:**  
**[Guide Name]**  
[Designation], School of Computer Science & Applications  
REVA University, Bengaluru  

**November 2026**

---

## TABLE OF CONTENTS

| Sl No | Content | Page No. |
| :---: | :--- | :---: |
| **1** | **Abstract** | 1 |
| **2** | **Introduction**<br>&nbsp;&nbsp;&nbsp;&nbsp;2.1 Problem Statement<br>&nbsp;&nbsp;&nbsp;&nbsp;2.2 Motivation<br>&nbsp;&nbsp;&nbsp;&nbsp;2.3 Note on Review 3 & IA-1 Academic Deliverables | 2<br>2<br>2<br>3 |
| **3** | **System Requirements** (Hardware & Software Specifications) | 4 |
| **4** | **Architecture Diagram & Working Methodology**<br>&nbsp;&nbsp;&nbsp;&nbsp;4.1 End-to-End System Workflow<br>&nbsp;&nbsp;&nbsp;&nbsp;4.2 Actual ConvLSTM Spatiotemporal Model Architecture<br>&nbsp;&nbsp;&nbsp;&nbsp;4.3 Spatiotemporal Tiling & Leakage Prevention | 5<br>5<br>6<br>6 |
| **5** | **Literature Review**<br>&nbsp;&nbsp;&nbsp;&nbsp;5.1 Comparative Literature Survey Table (6 Peer-Reviewed Papers)<br>&nbsp;&nbsp;&nbsp;&nbsp;5.2 Identified Research Gaps & Proposed Solutions | 7<br>7<br>8 |
| **6** | **Data Collection & Dataset Description**<br>&nbsp;&nbsp;&nbsp;&nbsp;6.1 Study Area Definition (FAO GAUL Code 125532)<br>&nbsp;&nbsp;&nbsp;&nbsp;6.2 Multi-Spectral Landsat 8/9 Characteristics<br>&nbsp;&nbsp;&nbsp;&nbsp;6.3 Verified Preprocessing & Normalization Statistics<br>&nbsp;&nbsp;&nbsp;&nbsp;6.4 Chronological Sequence Splitting & Patch Manifest | 9<br>9<br>9<br>10<br>10 |
| **7** | **Gantt Chart / Project Timeline** | 11 |
| **8** | **Conclusion & Immediate Next Steps** | 12 |
| **-** | **Guide Approval & Signature Page** | 13 |

---

## 1. ABSTRACT

Rapid and unmonitored horizontal urban expansion across Bengaluru Urban District has driven massive land-use transformation over the past decade (2015–2025), replacing agricultural tracts, vegetation buffers, and lake catchments with consolidated impervious surfaces. Traditional empirical modeling paradigms—predominantly Cellular Automata (CA), Markov Chains, and logistic regression—rely on handcrafted heuristic transition rules and static spatial metrics that cannot capture non-linear, multi-scale spatiotemporal interactions.

This project develops an end-to-end spatiotemporal deep learning system combining a 10-year biennial time series of **USGS Landsat 8 and Landsat 9** surface reflectance satellite imagery with a **Convolutional Long Short-Term Memory (ConvLSTM)** neural network. All imagery is geometrically projected to **EPSG:32643 (UTM Zone 43N)** at an exact 30-meter resolution, covering a common valid footprint of **2,449,086 pixels (2,204.18 km²)** across Bengaluru Urban District. The predictive pipeline is formulated as a chronological sequence-to-one architecture: the network ingests two consecutive biennial multi-spectral timesteps ($T=2$, 6 spectral bands: Blue, Green, Red, NIR, SWIR1, SWIR2) to predict the subsequent urban built-up binary mask. To prevent spatial data leakage and manage memory constraints, the district is segmented into non-overlapping $64\times 64$ patches partitioned using spatial tile blocking ($256\times 256$ tiles).

Till the current milestone (**Progress Report – I / Minor Project IA-1**), the complete multi-year satellite acquisition, metric reprojection, validity mask generation, training-based Z-score band standardization, and spatiotemporal patch dataset creation (2,571 active samples) have been completed and verified against project logs. The mathematical architecture of the 43,937-parameter ConvLSTM model and its evaluation framework (training on 2015–2021 sequences, validating on 2019–2023, and holdout testing on 2021–2025) are established, providing a verified operational baseline for model training and forecasting urban growth for the year 2027.

**Keywords:** Spatiotemporal Deep Learning, ConvLSTM, Urban Growth Prediction, Remote Sensing, Landsat 8/9, Bengaluru Urban District, Land Cover Change.

---

## 2. INTRODUCTION

Bengaluru Urban District is the premier information technology hub of India. The rapid economic boom along arterial transport corridors—notably Whitefield (East), Electronic City and Sarjapur (South/South-East), and Kempegowda International Airport / Yelahanka (North)—has induced intense rural-to-urban land conversion across the peri-urban fringe.

### 2.1 Problem Statement
- **Severe Infrastructural and Ecological Strain:** Rapid, unplanned built-up sprawl creates acute pressure on municipal civic amenities, water supply, and stormwater networks, leading to urban heat island intensification and urban flooding.
- **Limitations of Traditional Spatial Modeling:** Existing GIS methods such as Cellular Automata (CA) use manually calibrated weights and proximity proxies that fail to learn complex spatiotemporal momentum from long satellite image sequences.
- **Objective:** To build, train, and validate a spatiotemporal deep learning model (ConvLSTM) on a 10-year Landsat time series (2015–2025) to automatically capture past urban growth patterns and forecast spatial urban extent for 2027.

### 2.2 Motivation
1. **Data-Driven Civic Planning:** Provides municipal bodies (BBMP, BDA) with objective spatial forecasts to guide proactive infrastructure, zoning, and transit planning before unplanned densification occurs.
2. **Ecological Safeguarding:** Pinpoints high-probability expansion corridors that threaten fragile lake catchments, green belts, and agricultural zones.
3. **Methodological Innovation:** Combines modern remote sensing data engineering with deep spatiotemporal recurrent architectures to resolve real-world metropolitan challenges.

### 2.3 Note on Review 3 & IA-1 Academic Deliverables
> *Academic Distinction: In accordance with REVA University MCA III Semester guidelines, the Literature Survey / SRS / System Analysis was prepared as a preliminary milestone (Review 3). This document represents Minor Project Progress Report – I for the cumulative IA-1 assessment, incorporating the finalized requirements, expanded literature review, verified dataset logs, and full ConvLSTM spatiotemporal workflow completed to date.*

---

## 3. SYSTEM REQUIREMENTS

### 3.1 Hardware Requirements
| Component | Minimum Requirement | Recommended Specification |
| :--- | :--- | :--- |
| **Processor** | Intel Core i5 / AMD Ryzen 5 (4 Cores, 2.5 GHz) | Intel Core i7 / AMD Ryzen 7 (8 Cores, 3.2 GHz+) |
| **RAM** | 8 GB DDR4 | 16 GB / 32 GB DDR4 (sufficient for raster arrays) |
| **Storage** | 10 GB SSD space | 25 GB SSD (accommodates multi-year GeoTIFFs) |
| **GPU (Acceleration)**| Integrated Graphics (CPU supported) | NVIDIA GTX 1660 / RTX 3060 (CUDA 12.x enabled) |
| **Operating System** | Microsoft Windows 10/11 64-bit | Windows 11 64-bit / Ubuntu 22.04 LTS |

### 3.2 Software Requirements
| Layer | Software / Library | Version | Functional Role in Pipeline |
| :--- | :--- | :--- | :--- |
| **Programming Language** | Python | 3.10 / 3.11 | Core development and processing runtime |
| **Deep Learning** | PyTorch & Torchvision | 2.5.0+ / 2.6.0 | ConvLSTM cell implementation, autograd, GPU acceleration |
| **Geospatial Processing** | GDAL & Rasterio | 3.8+ / 1.3+ | GeoTIFF reading, reprojection (UTM 43N), windowed reads |
| **Spatial Vector GIS** | GeoPandas & Shapely | 0.14+ / 2.0+ | FAO GAUL district boundary extraction & polygon masking |
| **Data Processing** | NumPy & Pandas | 1.26+ / 2.2+ | Multi-dimensional tensor arrays, Z-score standardization |
| **Visualization & Web** | Streamlit, Folium, Leaflet | 1.40+ | Interactive map dashboard and temporal analysis UI |

---

## 4. ARCHITECTURE DIAGRAM & WORKING METHODOLOGY

### 4.1 End-to-End System Workflow

```
+---------------------------------------------------------------------------------------------------------+
|                               MODULE 1: SATELLITE DATA ACQUISITION & PREPROCESSING                      |
| • USGS Landsat 8 (OLI) & Landsat 9 (OLI-2) Surface Reflectance (6 bands: Blue, Green, Red, NIR, SWIR1,  |
|   SWIR2) across 6 biennial timesteps: 2015, 2017, 2019, 2021, 2023, 2025.                               |
| • Reprojection to EPSG:32643 (UTM Zone 43N, 30m cell size); Bounding raster: 1,852 x 2,122 pixels.      |
| • Common Temporal Validity Mask: 2,449,086 valid pixels (2,204.18 km²) strictly inside Bengaluru GAUL.  |
+---------------------------------------------------------------------------------------------------------+
                                                     |
                                                     v
+---------------------------------------------------------------------------------------------------------+
|                              MODULE 2: SPATIOTEMPORAL DATASET FORMULATION                               |
| • Feature Normalization: Population Z-score standardization calculated on training years (2015-2019).    |
| • Spatial Tile Partitioning: District divided into 72 spatial tiles (256x256) to prevent leakage.        |
| • Sliding-Window Slicing: Non-overlapping 64x64 patches (stride 32), creating 2,571 valid patch samples.|
| • Chronological Splits: Train (2015-17->19 & 2017-19->21: 2,020 samples), Validation (2019-21->23: 259  |
|   samples), Holdout Test (2021-23->25: 292 samples).                                                    |
+---------------------------------------------------------------------------------------------------------+
                                                     |
                                                     v
+---------------------------------------------------------------------------------------------------------+
|                        MODULE 3: CONVLSTM DEEP LEARNING ARCHITECTURE (43,937 PARAMS)                    |
| • Input tensor: [Batch, T=2, Channels=6, Height=64, Width=64]                                          |
| • ConvLSTMCell: Single 2D convolution (kernel=3, padding=1) with in_channels=38, out_channels=128.      |
| • Computes 4 gates concurrently: Input (i), Forget (f), Output (o), Candidate (g).                     |
| • Classification Head: 1x1 Conv2D (in_channels=32 -> out_channels=1) producing output logits.           |
| • Loss Function: BCEWithLogitsLoss; Optimizer: Adam (learning_rate=0.001, patience=10).                 |
+---------------------------------------------------------------------------------------------------------+
                                                     |
                                                     v
+---------------------------------------------------------------------------------------------------------+
|                           MODULE 4: HOLDOUT TESTING & FORECASTING (UPCOMING)                            |
| • Model evaluated on unseen 2025 holdout ground truth (Accuracy, Precision, Recall, F1-Score, IoU).      |
| • Autoregressive forecast for Year 2027 using input timesteps [2023, 2025].                             |
| • Continuous probability map & dual threshold evaluation (T=0.35 calibrated vs T=0.50 conservative).   |
+---------------------------------------------------------------------------------------------------------+
```

### 4.2 Actual ConvLSTM Spatiotemporal Model Architecture
Standard Recurrent Neural Networks (RNN/LSTM) require multi-dimensional geospatial rasters to be flattened into 1D vectors, destroying crucial spatial topology and neighborhood adjacency. Standard Convolutional Neural Networks (CNN) process static scenes independently without temporal recurrent memory.

In our implemented ConvLSTM architecture (`src/convlstm_model.py`), matrix multiplications within recurrent cells are replaced by 2D spatial convolution operators ($\ast$). Hidden states $\mathbf{H}_t$ and cell states $\mathbf{C}_t$ remain 3D tensors preserving spatial coordinates ($H \times W$):
1. **Combined Input-Hidden Representation:** Input tensor $\mathbf{X}_t \in \mathbb{R}^{B \times 6 \times 64 \times 64}$ and previous hidden state $\mathbf{H}_{t-1} \in \mathbb{R}^{B \times 32 \times 64 \times 64}$ are concatenated along the channel dimension: $\mathbf{Z}_t = [\mathbf{X}_t, \mathbf{H}_{t-1}] \in \mathbb{R}^{B \times 38 \times 64 \times 64}$.
2. **Fused Gating Convolution:** A single $3\times 3$ convolution layer with padding 1 computes all four gates simultaneously:
   $$\text{Gates} = \text{Conv2D}(\mathbf{Z}_t, \text{in}=38, \text{out}=128, \text{kernel}=3, \text{padding}=1)$$
3. **Gating Mechanics:** The 128 channels are split into four 32-channel tensors ($i_t, f_t, o_t, g_t$):
   $$i_t = \sigma(\text{Gates}_{0:32}), \quad f_t = \sigma(\text{Gates}_{32:64}), \quad o_t = \sigma(\text{Gates}_{64:96}), \quad g_t = \tanh(\text{Gates}_{96:128})$$
4. **Recurrent Memory Updates:**
   $$\mathbf{C}_t = f_t \circ \mathbf{C}_{t-1} + i_t \circ g_t, \quad \mathbf{H}_t = o_t \circ \tanh(\mathbf{C}_t)$$
5. **Output Projection Head:** The final hidden state $\mathbf{H}_2 \in \mathbb{R}^{B \times 32 \times 64 \times 64}$ passes through a $1\times 1$ convolution:
   $$\text{Logits} = \text{Conv2D}(\mathbf{H}_2, \text{in}=32, \text{out}=1, \text{kernel}=1)$$

**Total Trainable Parameters:** $(38 \times 3 \times 3 + 1) \times 128 + (32 \times 1 \times 1 + 1) \times 1 = 43,904 + 33 = \mathbf{43,937\text{ parameters}}$. This compact parameter count prevents overfitting on regional satellite sequences while running efficiently on CPU or GPU.

### 4.3 Spatiotemporal Tiling & Leakage Prevention
Spatial autocorrelation causes nearby pixels to share near-identical features. Randomly splitting patches across the district would cause training patches to sit directly adjacent to test patches, resulting in severe data leakage. To ensure scientific validity, the study area is partitioned into **72 independent spatial tiles of $256\times 256$ pixels** (50 tiles assigned to training, 10 to validation, and 12 to test). Patches extracted within a tile belong strictly to that split.

---

## 5. LITERATURE REVIEW

### 5.1 Comparative Literature Survey Table

| Author & Year | Paper Title | Methodology | Findings & Gaps |
| :--- | :--- | :--- | :--- |
| **Shi et al. (2015)**<br>*NeurIPS* | *Convolutional LSTM Network: A Machine Learning Approach for Precipitation Nowcasting* | ConvLSTM with convolutional recurrent cells replacing FC-LSTM matrix products | Proved 2D convolutional recurrence learns spatial features & time trends simultaneously. *Gap: Applied only to single-band radar; not multi-spectral satellite rasters.* |
| **Ramachandra et al. (2012, 2018)**<br>*Environ. Monit. Assess.* | *Spatiotemporal Dynamics of Urban Growth in Bengaluru, India* | Multi-temporal remote sensing with Cellular Automata (CA) and Markov chains | Documented >70% loss of green cover and water bodies in Bengaluru. *Gap: Uses heuristic transition rules; cannot model non-linear spatiotemporal interactions.* |
| **Gong et al. (2020)**<br>*Remote Sens. Environ.* | *Annual maps of global artificial impervious area (GAIA) from 1985 to 2018* | Multi-temporal Landsat time series with Random Forest on Google Earth Engine | Created 30-year global impervious surface maps with high spatial consistency. *Gap: Dedicated to historical mapping; lacks forward forecasting mechanism.* |
| **Guan et al. (2019)**<br>*Int. J. Geogr. Inf. Sci.* | *Modeling urban land use change by combining CA and deep learning* | Convolutional Neural Networks (CNN) coupled with Cellular Automata | Demonstrated CNN captures richer spatial representations than manual spatial proxies. *Gap: CNN and CA were separate; lacks end-to-end recurrent learning.* |
| **Zan et al. (2022)**<br>*IEEE JSTARS* | *Spatiotemporal prediction of urban expansion based on ConvLSTM* | ConvLSTM applied to multi-temporal land cover rasters | Confirmed ConvLSTM achieves higher spatial accuracy and IoU than CA models. *Gap: Evaluated single fixed 0.50 threshold, ignoring peri-urban decision uncertainty.* |
| **Liu et al. (2017)**<br>*Landsc. Urban Plan.* | *A high-resolution urban expansion simulation model based on CA-ANN* | Coupled Artificial Neural Networks with CA for spatial transition probabilities | Improved transition probability modeling compared to logistic regression. *Gap: ANN flattened spatial neighborhood; unable to retain continuous spatial topology.* |

### 5.2 Identified Research Gaps & Proposed Solutions
1. **Heuristic vs. Learned Dynamics:** Classical CA models require subjective weighting of distance to roads and slope. Our ConvLSTM automatically learns transition dynamics from raw multi-spectral changes.
2. **Spatial Topology Preservation:** Standard RNNs/LSTMs destroy 2D spatial context. ConvLSTM maintains 2D convolutional feature maps across all recurrent timesteps.
3. **Multi-Spectral Representation:** Rather than relying solely on classified land-use maps, our architecture ingests 6 multi-spectral surface reflectance bands (visible, NIR, and SWIR), allowing the network to capture subtle vegetation and soil moisture changes preceding physical construction.

---

## 6. DATA COLLECTION & DATASET DESCRIPTION

### 6.1 Study Area Definition
- **Geographic Boundary:** Bengaluru Urban District, Karnataka, India.
- **Administrative Identifier:** FAO Global Administrative Unit Layers (GAUL) 2025 Level 2, Code: **125532**.
- **Total Spatial Extent:** **2,169.83 km²** (centered at $12.9716^\circ\text{ N}, 77.5946^\circ\text{ E}$).
- **Coordinate Reference System:** Projected strictly to **EPSG:32643 (WGS 84 / UTM Zone 43N)** at an exact 30-meter resolution ($900\text{ m}^2$ per pixel), ensuring area and distance metrics are physically accurate.

### 6.2 Multi-Spectral Landsat 8/9 Characteristics
Satellite imagery was acquired across 6 biennial dry-season epochs: **2015, 2017, 2019, 2021, 2023, and 2025**.

| Band ID | Spectral Name | Wavelength (µm) | Primary Application |
| :--- | :--- | :--- | :--- |
| **Band 2** | Blue | 0.452 – 0.512 | Soil / vegetation discrimination, aerosol contrast |
| **Band 3** | Green | 0.533 – 0.590 | Vegetation peak reflectance, water body delineations |
| **Band 4** | Red | 0.636 – 0.673 | Built-up / bare soil reflectance, chlorophyll absorption |
| **Band 5** | NIR | 0.851 – 0.879 | Biomass health assessment, land-water boundary definition |
| **Band 6** | SWIR1 | 1.566 – 1.651 | Built-up / concrete discrimination, moisture content in soil |
| **Band 7** | SWIR2 | 2.107 – 2.294 | Impervious surface identification, mineral discrimination |

### 6.3 Verified Preprocessing & Normalization Statistics (From Project Logs)
- **Raster Grid Dimensions:** $1,852 \times 2,122$ pixels ($3,929,944$ total bounding pixels).
- **Common Temporal Validity Mask:** **2,449,086 valid pixels** ($62.32\%$ of bounding box, covering **2,204.18 km²**). Pixels outside the district boundary or with persistent cloud cover were systematically masked out to -9999.0 across all years.
- **Feature Normalization (Z-score):** Calculated strictly across 7,347,258 valid training pixels (2015–2019) to prevent data leakage:
  - Blue: mean $0.0584$, std $0.0188$
  - Green: mean $0.0987$, std $0.0259$
  - Red: mean $0.1246$, std $0.0378$
  - NIR: mean $0.2413$, std $0.0398$
  - SWIR1: mean $0.2705$, std $0.0687$
  - SWIR2: mean $0.1999$, std $0.0587$
- **Ground Truth Urban Masks:** Derived from Dynamic World / ESA WorldCover consensus classifications, validated against 30m Landsat composites.

### 6.4 Chronological Sequence Splitting & Patch Manifest
| Split | Tiles | Input Timesteps ($T=2$) | Target Year ($y$) | Valid Samples | Validation Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Train** | 50 Tiles | [2015, 2017] & [2017, 2019] | 2019 & 2021 | **2,020** | Gradient backpropagation & learning |
| **Validation** | 10 Tiles | [2019, 2021] | 2023 | **259** | Hyperparameter tuning & early stopping |
| **Test (Holdout)**| 12 Tiles | [2021, 2023] | 2025 | **292** | Independent holdout benchmark testing |

**Total Active Patch Samples:** **2,571 samples** ($64\times 64$ pixels, stride 32).

---

## 7. GANTT CHART / PROJECT TIMELINE

| Date | Review Milestone | Activity / Deliverable | Status |
| :--- | :--- | :--- | :--- |
| 28.09.2026 | Review - 1 | Meeting with Guide & Domain Discussion | Completed |
| 12.10.2026 | Review - 2 | Submission of Approved Title & Abstract | Completed |
| 22.10.2026 | Review - 3 | Literature Survey, SRS & System Analysis | Completed (Separate Deliverable) |
| 02.11.2026 | Review - 4 | Presentation on Modular Architecture | Completed |
| 12.11.2026 | Review - 5 | Presentation on Landsat Dataset Description | Completed |
| **17.11 to 20.11.2026** | **Minor Project – IA1** | **Progress Report – I & PPT Presentation (CURRENT)** | **Completed / Under Eval** |
| 30.11.2026 | Review – 6 | PyTorch ConvLSTM Coding & Training Loop | In Progress |
| 10.12.2026 | Review – 7 | 2027 Prediction Maps & Growth Results | Scheduled |
| 21.12.2026 | Review – 8 | Holdout Testing & Metric Validation | Scheduled |
| 07.01.2027 | Review – 9 | Final Report Verification by Guide | Scheduled |
| 18.01 to 21.01.2027 | Minor Project – IA2 | Progress Report – II & Presentation | Scheduled |
| 21.01.2027 | Report Deadline | Final Bound Project Report Submission | Scheduled |
| 22.01 to 05.02.2027 | Minor Project SEE | Final System Demonstration & Viva | Scheduled |

---

## 8. CONCLUSION & IMMEDIATE NEXT STEPS

### Summary of Progress Completed Till Date (IA-1 Milestone):
All data engineering, preprocessing, and architectural design phases have been successfully completed and validated against project logs. We have compiled a 10-year Landsat satellite record across six biennial timesteps (2015–2025), established the EPSG:32643 UTM metric reference frame, formulated the 2.45 million pixel common validity mask, executed Z-score standardization across multi-spectral bands, generated 2,571 spatiotemporal patch samples ($64\times 64$), and formulated the 43,937-parameter ConvLSTM network architecture with spatial tile blocking to guarantee zero data leakage.

### Immediate Next Steps (Scheduled for Review 6 — November 30, 2026):
1. Implement the PyTorch model training and backpropagation pipeline in `src/train_convlstm.py`.
2. Train the ConvLSTM model over 50 epochs using Adam optimization ($lr=0.001$) and Binary Cross-Entropy with Logits loss, tracking validation loss with an early-stopping patience of 10 epochs.
3. Record training and validation loss convergence curves for review by the project guide.

---

## GUIDE APPROVAL & SIGNATURE SHEET

**Project Title:** Spatiotemporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning

**Candidate 1:**  
Name: _____________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; SRN: _____________________________  
Signature: ________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Date: ____________________________  

**Candidate 2:**  
Name: _____________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; SRN: _____________________________  
Signature: ________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Date: ____________________________  

<br>

**Guide's Remarks & Assessment:**  
__________________________________________________________________________________________  
__________________________________________________________________________________________  
__________________________________________________________________________________________  

<br>

**Guide Name:** ________________________________________  
**Designation:** _______________________________________  
**School of Computer Science & Applications, REVA University**  

<br>

**Signature of the Guide with Date:** ____________________________________
