# REVA UNIVERSITY
### SCHOOL OF COMPUTER SCIENCE AND APPLICATIONS
Rukmini Knowledge Park, Kattigenahalli, Yelahanka, Bengaluru – 560064  
[www.reva.edu.in](https://www.reva.edu.in)

---

# BENGALURU URBAN GROWTH DETECTION AND PREDICTION USING CONVLSTM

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
| **2** | **Introduction**<br>&nbsp;&nbsp;&nbsp;&nbsp;2.1 Problem Statement<br>&nbsp;&nbsp;&nbsp;&nbsp;2.2 Motivation | 2<br>2<br>2 |
| **3** | **System Requirements** (Hardware & Software) | 3 |
| **4** | **Architecture Diagram & Working Methodology** | 4 |
| **5** | **Literature Review** | 5 |
| **6** | **Data Collection / Dataset Description** | 6 |
| **7** | **Gantt Chart / Project Timeline** | 7 |
| **8** | **Conclusion & Immediate Next Steps** | 8 |
| **-** | **Guide Approval & Signature Page** | 9 |

---

## 1. ABSTRACT

Bengaluru has witnessed rapid urban expansion over the last decade (2015–2025). Agricultural lands and open green spaces have rapidly converted into residential layouts, IT corridors, and commercial buildings. Traditional urban modeling tools rely on manual transition rules that cannot easily capture how a city grows over space and time simultaneously.

This project uses 10 years of satellite imagery from USGS Landsat 8 and Landsat 9 (2015 to 2025) and a deep learning model called **ConvLSTM (Convolutional Long Short-Term Memory)** to detect past urban growth and predict future expansion for the year 2027. ConvLSTM is selected because it combines spatial pattern recognition (identifying where buildings are located) with temporal sequence memory (learning how fast the city is expanding).

Till date (Progress Report – I / IA-1 milestone), satellite data for six historical timesteps (2015, 2017, 2019, 2021, 2023, and 2025) has been collected, preprocessed, aligned to the official Bengaluru district boundary, and partitioned into clean 64×64 pixel patches ready for model training.

**Keywords:** Urban Growth Prediction, ConvLSTM, Satellite Imagery, Landsat 8/9, Bengaluru Urban District, Remote Sensing, Deep Learning.

---

## 2. INTRODUCTION

Bengaluru is one of the fastest-growing technology hubs in Asia. As the city continues to attract global companies and millions of professionals, the urban footprint has expanded outward toward Whitefield, Electronic City, Sarjapur, and the Kempegowda International Airport corridor.

### 2.1 Problem Statement
- Rapid, unmonitored horizontal expansion puts heavy pressure on roads, water supply, lakes, and power infrastructure.
- Traditional city planning models use static formulas or manual rules that cannot learn complex, real-world growth patterns.
- **Project Goal:** Develop a deep learning system that analyzes satellite imagery from 2015 to 2025 to track historical urban sprawl and predict Bengaluru's urban extent for the year 2027.

### 2.2 Motivation
1. **Practical Decision Support:** Helps municipal authorities (BBMP, BDA) plan future roads, sewage, and public transit before new areas get crowded.
2. **Environmental Protection:** Helps identify which green areas, water catchments, and agricultural zones are under immediate risk of encroachment.
3. **Advanced AI Applied Locally:** Demonstrates the practical application of spatiotemporal deep learning (ConvLSTM) on real satellite data for Bengaluru.

---

## 3. SYSTEM REQUIREMENTS

### 3.1 Hardware Requirements
| Component | Minimum Requirement | Recommended Requirement |
| :--- | :--- | :--- |
| **Processor** | Intel Core i5 / AMD Ryzen 5 | Intel Core i7 / AMD Ryzen 7 |
| **RAM** | 8 GB DDR4 | 16 GB DDR4 |
| **Storage** | 10 GB free space (SSD) | 20 GB SSD |
| **GPU** | Integrated Graphics (CPU supported) | NVIDIA GTX / RTX GPU (CUDA) |
| **Operating System** | Windows 10/11 64-bit | Windows 11 / Ubuntu Linux |

### 3.2 Software Requirements
| Software / Library | Version | Purpose |
| :--- | :--- | :--- |
| **Python** | 3.10 / 3.11 | Main programming language |
| **PyTorch** | 2.5+ | Deep learning library for ConvLSTM model |
| **Rasterio & GDAL** | Latest | Reading and processing satellite GeoTIFF files |
| **GeoPandas & Shapely**| Latest | Handling Bengaluru district boundary geometry |
| **NumPy & Pandas** | Latest | Data array handling and growth metrics calculation |
| **Streamlit** | 1.40+ | Web application for interactive map demonstration |

---

## 4. ARCHITECTURE DIAGRAM & WORKING METHODOLOGY

The project follows a 5-step workflow from raw satellite data to the final prediction:

```
┌──────────────────────────────────────────────────────────────┐
│ Step 1: Satellite Data Collection (USGS Landsat 8/9)         │
│ 6 historical years: 2015, 2017, 2019, 2021, 2023, 2025       │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 2: Geospatial Preprocessing                             │
│ • Clip to Bengaluru boundary (2,169 km²)                     │
│ • 30-meter resolution (UTM Zone 43N metric grid)             │
│ • Cloud masking & surface reflectance normalization          │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 3: Dataset Preparation                                  │
│ • Cut large images into small 64×64 pixel patches            │
│ • Create input sequences: [2015, 2017, 2019, 2021, 2023]     │
│ • Holdout test target: [2025 ground truth]                   │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 4: ConvLSTM Deep Learning Model                         │
│ • Learns spatial shape (CNN) + growth speed over time (LSTM) │
│ • Generates future prediction probability for Year 2027      │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────┐
│ Step 5: Web Dashboard & Analysis                             │
│ • Interactive timeline map (slider from 2015 to 2027)        │
│ • Growth statistics & expansion reports for city planners    │
└──────────────────────────────────────────────────────────────┘
```

### Why ConvLSTM?
- A standard **CNN** only looks at an image at one point in time; it has no memory of past years.
- A standard **LSTM** has memory over time, but flattens the image into a 1D list, destroying the 2D map layout.
- **ConvLSTM** replaces standard multiplications with 2D convolutions inside its recurrent gates. This allows it to look at satellite maps and learn both *where* buildings are and *how fast* they spread.

---

## 5. LITERATURE REVIEW

| Author & Year | Paper Title | Method Used | Key Takeaway / Limitation |
| :--- | :--- | :--- | :--- |
| **Shi et al. (2015)** | *Convolutional LSTM Network* | Introduced ConvLSTM architecture | Proved 2D convolutional recurrence is superior for spatiotemporal sequences. |
| **Ramachandra et al. (2018)** | *Spatiotemporal Dynamics of Urban Growth in Bengaluru* | Cellular Automata (CA) & Markov Chain | Showed massive loss of tree cover & lakes in Bengaluru, but used manual transition rules. |
| **Gong et al. (2020)** | *Annual maps of global artificial impervious area (GAIA)* | Random Forest on Landsat data | Mapped 30 years of past global urban growth, but lacks future prediction capability. |
| **Zan et al. (2022)** | *Urban expansion prediction based on ConvLSTM* | ConvLSTM on satellite rasters | Proved deep learning outperforms traditional CA models in urban growth forecasting accuracy. |

---

## 6. DATA COLLECTION / DATASET DESCRIPTION

- **Study Area:** Bengaluru Urban District, Karnataka (Total Area: 2,169.83 km²).
- **Boundary Source:** Official FAO GAUL 2025 Level 2 boundary (GAUL Code 125532).
- **Satellite Sensor:** USGS Landsat 8 and Landsat 9 (Level-2 Surface Reflectance).
- **Spatial Resolution:** 30 meters per pixel, projected to UTM Zone 43N (EPSG:32643) for exact metric area calculations.
- **Selected Years:** 6 biennial timesteps: 2015, 2017, 2019, 2021, 2023, and 2025 (cloud-free dry season composites).

### Work Completed Till Date (IA-1):
1. Downloaded and harmonized Landsat satellite data for all 6 years.
2. Clipped all imagery precisely to the Bengaluru district boundary.
3. Created a common valid mask of 2.4 million pixels to remove cloud/sensor edge noise across all years.
4. Sliced the continuous satellite rasters into clean 64×64 pixel patches for model training.

---

## 7. GANTT CHART / PROJECT TIMELINE

| Month | Milestone / Deliverable | Status |
| :--- | :--- | :--- |
| **Sept 2026** | Topic Discussion & Guide Allotment (Review 1) | Completed |
| **Oct 2026** | Submission of Project Title & Abstract (Review 2) | Completed |
| **Oct 2026** | Literature Survey, SRS & System Analysis (Review 3) | Completed |
| **Nov 2026** | Module Breakdown Presentation (Review 4) | Completed |
| **Nov 2026** | Dataset Description Presentation (Review 5) | Completed |
| **Nov 2026** | **Minor Project – IA1: Progress Report I (CURRENT)** | **Completed / Submitted** |
| **Late Nov 2026** | Coding & ConvLSTM Model Building (Review 6) | In Progress |
| **Dec 2026** | Training Loss Convergence & Initial Results (Review 7) | Upcoming |
| **Dec 2026** | Model Testing & Accuracy Validation (Review 8) | Upcoming |
| **Jan 2027** | Final Report Preparation & IA-2 (Review 9 & IA2) | Upcoming |
| **Feb 2027** | SEE Final Project Demonstration & Viva | Upcoming |

---

## 8. CONCLUSION & IMMEDIATE NEXT STEPS

### Current Status (IA-1 Milestone):
All preparatory and foundational phases are successfully completed. We have acquired 10 years of satellite data (2015–2025), completed geometric and radiometric preprocessing, generated normalized 64×64 patches, and defined the ConvLSTM deep learning architecture.

### Immediate Next Steps (Review 6 — Nov 30, 2026):
1. Implement the PyTorch ConvLSTM training pipeline and loss function.
2. Train the model across 50 epochs and record the loss convergence curve.
3. Test the trained weights on the holdout 2025 test split.

---

## GUIDE APPROVAL & SIGNATURE SHEET

**Project Title:** Bengaluru Urban Growth Detection and Prediction using ConvLSTM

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
