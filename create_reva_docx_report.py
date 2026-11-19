import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_report():
    doc = docx.Document()

    # Set 1-inch margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Base style: Times New Roman, 11.5pt, 1.15 line spacing
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(11.5)
    normal_style.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(5)

    # ==================== COVER PAGE ====================
    p_univ = doc.add_paragraph()
    p_univ.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_u = p_univ.add_run("REVA UNIVERSITY\n")
    r_u.font.name = 'Times New Roman'
    r_u.font.size = Pt(22)
    r_u.font.bold = True
    r_u.font.color.rgb = RGBColor(0xD3, 0x54, 0x00) # REVA Orange

    r_dept = p_univ.add_run("SCHOOL OF COMPUTER SCIENCE AND APPLICATIONS\n")
    r_dept.font.name = 'Times New Roman'
    r_dept.font.size = Pt(13)
    r_dept.font.bold = True

    r_addr = p_univ.add_run("Rukmini Knowledge Park, Kattigenahalli, Yelahanka, Bengaluru – 560064\nwww.reva.edu.in\n\n\n")
    r_addr.font.size = Pt(10)
    r_addr.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t = p_title.add_run("SPATIOTEMPORAL URBAN GROWTH DETECTION AND FUTURE PREDICTION USING CONVLSTM DEEP LEARNING\n\n")
    r_t.font.name = 'Times New Roman'
    r_t.font.size = Pt(15)
    r_t.font.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s1 = p_sub.add_run("Minor Project Progress Report – I\n")
    r_s1.font.size = Pt(13)
    r_s1.font.bold = True
    r_s2 = p_sub.add_run("Submitted in partial fulfillment of the requirements for the award of the degree of\n")
    r_s2.font.size = Pt(11)
    r_s2.font.italic = True
    r_s3 = p_sub.add_run("MASTER OF COMPUTER APPLICATIONS (MCA)\n")
    r_s3.font.size = Pt(13)
    r_s3.font.bold = True
    r_s4 = p_sub.add_run("III Semester — Academic Year 2026–2027\n\n\n")
    r_s4.font.size = Pt(10)

    tbl_team = doc.add_table(rows=1, cols=2)
    tbl_team.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_team.columns[0].width = Inches(3.2)
    tbl_team.columns[1].width = Inches(3.2)

    c_left = tbl_team.cell(0, 0).paragraphs[0]
    c_left.add_run("Submitted by:\n").bold = True
    c_left.add_run("1. [Student Name 1]\n    SRN: [SRN 1]\n\n2. [Student Name 2]\n    SRN: [SRN 2]")

    c_right = tbl_team.cell(0, 1).paragraphs[0]
    c_right.add_run("Under the guidance of:\n").bold = True
    c_right.add_run("[Guide Name]\n[Designation]\nSchool of Computer Science & Applications\nREVA University, Bengaluru")

    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_date.paragraph_format.space_before = Pt(70)
    r_dt = p_date.add_run("November 2026")
    r_dt.bold = True
    r_dt.font.size = Pt(12)

    doc.add_page_break()

    # ==================== TABLE OF CONTENTS ====================
    h_toc = doc.add_heading("TABLE OF CONTENTS", level=1)
    h_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_toc.paragraph_format.space_after = Pt(14)

    toc_rows = [
        ("1", "Abstract", "1"),
        ("2", "Introduction\n    2.1 Problem Statement\n    2.2 Motivation\n    2.3 Note on Review 3 & IA-1 Academic Deliverables", "2\n2\n2\n3"),
        ("3", "System Requirements (Hardware & Software Specifications)", "4"),
        ("4", "Architecture Diagram & Working Methodology\n    4.1 End-to-End System Workflow\n    4.2 Actual ConvLSTM Spatiotemporal Model Architecture\n    4.3 Spatiotemporal Tiling & Leakage Prevention", "5\n5\n6\n6"),
        ("5", "Literature Review\n    5.1 Comparative Literature Survey Table (6 Peer-Reviewed Papers)\n    5.2 Identified Research Gaps & Proposed Solutions", "7\n7\n8"),
        ("6", "Data Collection & Dataset Description\n    6.1 Study Area Definition (FAO GAUL Code 125532)\n    6.2 Multi-Spectral Landsat 8/9 Characteristics\n    6.3 Verified Preprocessing & Normalization Statistics\n    6.4 Chronological Sequence Splitting & Patch Manifest", "9\n9\n9\n10\n10"),
        ("7", "Gantt Chart / Project Timeline", "11"),
        ("8", "Conclusion & Immediate Next Steps", "12"),
        ("-", "Guide Approval & Signature Page", "13")
    ]

    t_toc = doc.add_table(rows=1, cols=3)
    t_toc.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_toc.columns[0].width = Inches(0.8)
    t_toc.columns[1].width = Inches(4.7)
    t_toc.columns[2].width = Inches(1.0)

    hdr = t_toc.rows[0].cells
    hdr[0].paragraphs[0].add_run("Sl No").bold = True
    hdr[1].paragraphs[0].add_run("Content").bold = True
    hdr[2].paragraphs[0].add_run("Page No.").bold = True
    for c in hdr: set_cell_background(c, "F2F2F2")

    for sl, cnt, pg in toc_rows:
        r = t_toc.add_row().cells
        r[0].paragraphs[0].add_run(sl).bold = True
        r[1].paragraphs[0].add_run(cnt)
        r[2].paragraphs[0].add_run(pg)

    doc.add_page_break()

    # ==================== 1. ABSTRACT ====================
    doc.add_heading("1. Abstract", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "Rapid and unmonitored horizontal urban expansion across Bengaluru Urban District has driven massive land-use "
        "transformation over the past decade (2015–2025), replacing agricultural tracts, vegetation buffers, and lake catchments "
        "with consolidated impervious surfaces. Traditional empirical modeling paradigms—predominantly Cellular Automata (CA), "
        "Markov Chains, and logistic regression—rely on handcrafted heuristic transition rules and static spatial metrics that cannot "
        "capture non-linear, multi-scale spatiotemporal interactions.\n\n"
        "This project develops an end-to-end spatiotemporal deep learning system combining a 10-year biennial time series of "
        "USGS Landsat 8 and Landsat 9 surface reflectance satellite imagery with a Convolutional Long Short-Term Memory (ConvLSTM) "
        "neural network. All imagery is geometrically projected to EPSG:32643 (UTM Zone 43N) at an exact 30-meter resolution, "
        "covering a common valid footprint of 2,449,086 pixels (2,204.18 km²) across Bengaluru Urban District. The predictive pipeline "
        "is formulated as a chronological sequence-to-one architecture: the network ingests two consecutive biennial multi-spectral "
        "timesteps (T=2, 6 spectral bands: Blue, Green, Red, NIR, SWIR1, SWIR2) to predict the subsequent urban built-up binary mask. "
        "To prevent spatial data leakage and manage memory constraints, the district is segmented into non-overlapping 64×64 patches "
        "partitioned using spatial tile blocking (256×256 tiles).\n\n"
        "Till the current milestone (Progress Report – I / Minor Project IA-1), the complete multi-year satellite acquisition, "
        "metric reprojection, validity mask generation, training-based Z-score band standardization, and spatiotemporal patch dataset creation "
        "(2,571 active samples) have been completed and verified against project logs. The mathematical architecture of the 43,937-parameter "
        "ConvLSTM model and its evaluation framework (training on 2015–2021 sequences, validating on 2019–2023, and holdout testing on 2021–2025) "
        "are established, providing a verified operational baseline for model training and forecasting urban growth for the year 2027."
    )
    p_k = doc.add_paragraph()
    p_k.add_run("Keywords: ").bold = True
    p_k.add_run("Spatiotemporal Deep Learning, ConvLSTM, Urban Growth Prediction, Remote Sensing, Landsat 8/9, Bengaluru Urban District, Land Cover Change.")

    # ==================== 2. INTRODUCTION ====================
    doc.add_heading("2. Introduction", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "Bengaluru Urban District is the premier information technology hub of India. The rapid economic boom along arterial transport "
        "corridors—notably Whitefield (East), Electronic City and Sarjapur (South/South-East), and Kempegowda International Airport / Yelahanka (North)—has "
        "induced intense rural-to-urban land conversion across the peri-urban fringe."
    )

    doc.add_heading("2.1 Problem Statement", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "• Severe Infrastructural and Ecological Strain: Rapid, unplanned built-up sprawl creates acute pressure on municipal civic amenities, "
        "water supply, and stormwater networks, leading to urban heat island intensification and urban flooding.\n"
        "• Limitations of Traditional Spatial Modeling: Existing GIS methods such as Cellular Automata (CA) use manually calibrated weights "
        "and proximity proxies that fail to learn complex spatiotemporal momentum from long satellite image sequences.\n"
        "• Objective: To build, train, and validate a spatiotemporal deep learning model (ConvLSTM) on a 10-year Landsat time series (2015–2025) "
        "to automatically capture past urban growth patterns and forecast spatial urban extent for 2027."
    )

    doc.add_heading("2.2 Motivation", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "1. Data-Driven Civic Planning: Provides municipal bodies (BBMP, BDA) with objective spatial forecasts to guide proactive infrastructure, "
        "zoning, and transit planning before unplanned densification occurs.\n"
        "2. Ecological Safeguarding: Pinpoints high-probability expansion corridors that threaten fragile lake catchments, green belts, and agricultural zones.\n"
        "3. Methodological Innovation: Combines modern remote sensing data engineering with deep spatiotemporal recurrent architectures to resolve "
        "real-world metropolitan challenges."
    )

    doc.add_heading("2.3 Note on Review 3 & IA-1 Academic Deliverables", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r_n = p.add_run(
        "Academic Distinction: In accordance with REVA University MCA III Semester guidelines, the Literature Survey / SRS / System Analysis "
        "was prepared as a preliminary milestone (Review 3). This document represents Minor Project Progress Report – I for the cumulative "
        "IA-1 assessment, incorporating the finalized requirements, expanded literature review, verified dataset logs, and full ConvLSTM "
        "spatiotemporal workflow completed to date."
    )
    r_n.italic = True

    doc.add_page_break()

    # ==================== 3. SYSTEM REQUIREMENTS ====================
    doc.add_heading("3. System Requirements", level=1)
    doc.add_heading("3.1 Hardware Requirements", level=2)

    t_hw = doc.add_table(rows=1, cols=3)
    t_hw.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_hw.columns[0].width = Inches(1.8)
    t_hw.columns[1].width = Inches(2.3)
    t_hw.columns[2].width = Inches(2.4)
    h = t_hw.rows[0].cells
    h[0].paragraphs[0].add_run("Component").bold = True
    h[1].paragraphs[0].add_run("Minimum Requirement").bold = True
    h[2].paragraphs[0].add_run("Recommended Specification").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    hw_data = [
        ("Processor", "Intel Core i5 / AMD Ryzen 5 (4 Cores, 2.5 GHz)", "Intel Core i7 / AMD Ryzen 7 (8 Cores, 3.2 GHz+)"),
        ("RAM", "8 GB DDR4", "16 GB / 32 GB DDR4 (sufficient for raster arrays)"),
        ("Storage", "10 GB SSD space", "25 GB SSD (accommodates multi-year GeoTIFFs)"),
        ("GPU", "Integrated Graphics (CPU execution supported)", "NVIDIA GTX 1660 / RTX 3060 (CUDA 12.x enabled)"),
        ("Operating System", "Windows 10/11 64-bit", "Windows 11 64-bit / Ubuntu 22.04 LTS")
    ]
    for comp, mn, rc in hw_data:
        r = t_hw.add_row().cells
        r[0].paragraphs[0].add_run(comp).bold = True
        r[1].paragraphs[0].add_run(mn)
        r[2].paragraphs[0].add_run(rc)

    doc.add_heading("3.2 Software Requirements", level=2)
    t_sw = doc.add_table(rows=1, cols=4)
    t_sw.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sw.columns[0].width = Inches(1.4)
    t_sw.columns[1].width = Inches(1.8)
    t_sw.columns[2].width = Inches(1.0)
    t_sw.columns[3].width = Inches(2.3)
    h = t_sw.rows[0].cells
    h[0].paragraphs[0].add_run("Layer").bold = True
    h[1].paragraphs[0].add_run("Software / Library").bold = True
    h[2].paragraphs[0].add_run("Version").bold = True
    h[3].paragraphs[0].add_run("Functional Role in Pipeline").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    sw_data = [
        ("Language", "Python", "3.10 / 3.11", "Core development and processing runtime"),
        ("Deep Learning", "PyTorch & Torchvision", "2.5.0+ / 2.6.0", "ConvLSTM cell design, autograd, GPU acceleration"),
        ("Geospatial Processing", "GDAL & Rasterio", "3.8+ / 1.3+", "GeoTIFF reading, reprojection (UTM 43N), windowed reads"),
        ("Vector GIS", "GeoPandas & Shapely", "0.14+ / 2.0+", "FAO GAUL boundary extraction & polygon masking"),
        ("Scientific Computing", "NumPy & Pandas", "1.26+ / 2.2+", "Multi-dimensional tensor arrays, Z-score standardization"),
        ("Visualization & UI", "Streamlit, Folium, Leaflet", "1.40+", "Interactive map dashboard and temporal analysis UI")
    ]
    for layer, lib, ver, purp in sw_data:
        r = t_sw.add_row().cells
        r[0].paragraphs[0].add_run(layer).bold = True
        r[1].paragraphs[0].add_run(lib)
        r[2].paragraphs[0].add_run(ver)
        r[3].paragraphs[0].add_run(purp)

    doc.add_page_break()

    # ==================== 4. ARCHITECTURE DIAGRAM ====================
    doc.add_heading("4. Architecture Diagram & Working Methodology", level=1)
    doc.add_heading("4.1 End-to-End System Workflow", level=2)

    p_wf = doc.add_paragraph()
    p_wf.paragraph_format.left_indent = Inches(0.2)
    p_wf.add_run(
        "Module 1: Satellite Data Acquisition & Preprocessing\n"
        "   ├── USGS Landsat 8 (OLI) & Landsat 9 (OLI-2) Surface Reflectance (6 bands: Blue, Green, Red, NIR, SWIR1, SWIR2)\n"
        "   ├── 6 biennial timesteps: 2015, 2017, 2019, 2021, 2023, 2025\n"
        "   ├── Reprojection to EPSG:32643 (UTM Zone 43N, 30m resolution, 1,852 × 2,122 grid)\n"
        "   └── Common Validity Mask: 2,449,086 valid pixels (2,204.18 km²) strictly inside Bengaluru GAUL (Code 125532)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 2: Spatiotemporal Dataset Formulation\n"
        "   ├── Population Z-score standardization calculated on training years (2015–2019)\n"
        "   ├── Spatial Tile Partitioning: District divided into 72 spatial tiles (256×256) to prevent leakage\n"
        "   ├── Non-overlapping 64×64 patches (stride 32), yielding 2,571 valid patch samples\n"
        "   └── Chronological Splits: Train (2,020 samples), Validation (259 samples), Holdout Test (292 samples)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 3: ConvLSTM Deep Learning Architecture (43,937 Parameters)\n"
        "   ├── Input Tensor: [Batch, T=2, Channels=6, Height=64, Width=64]\n"
        "   ├── ConvLSTMCell: Single 2D convolution (in_channels=38, out_channels=128, kernel=3, padding=1)\n"
        "   ├── Computes 4 gates concurrently: Input (i), Forget (f), Output (o), Candidate (g)\n"
        "   ├── Output Head: 1×1 Conv2D (in_channels=32 -> out_channels=1) producing output logits\n"
        "   └── Loss: BCEWithLogitsLoss; Optimizer: Adam (lr=0.001, patience=10)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 4: Holdout Testing & Future Forecasting (Upcoming Review Phases)\n"
        "   ├── Model evaluation on unseen 2025 holdout ground truth (Accuracy, Precision, Recall, F1, IoU)\n"
        "   ├── Autoregressive forecast for Year 2027 using input timesteps [2023, 2025]\n"
        "   └── Continuous probability map & dual threshold evaluation (T=0.35 vs T=0.50)"
    )

    doc.add_heading("4.2 Actual ConvLSTM Spatiotemporal Model Architecture", level=2)
    p_arch = doc.add_paragraph()
    p_arch.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_arch.add_run(
        "Standard Recurrent Neural Networks (RNN/LSTM) require multi-dimensional geospatial rasters to be flattened into 1D vectors, "
        "destroying crucial spatial topology and neighborhood adjacency. Standard Convolutional Neural Networks (CNN) process static scenes independently "
        "without temporal recurrent memory.\n\n"
        "In our implemented ConvLSTM architecture (src/convlstm_model.py), matrix multiplications within recurrent cells are replaced by "
        "2D spatial convolution operators (*). Hidden states H_t and cell states C_t remain 3D tensors preserving spatial coordinates (H × W):\n\n"
        "• Combined Input-Hidden Representation: Input tensor X_t ∈ ℝ^[B × 6 × 64 × 64] and previous hidden state H_{t-1} ∈ ℝ^[B × 32 × 64 × 64] "
        "are concatenated along the channel dimension: Z_t = [X_t, H_{t-1}] ∈ ℝ^[B × 38 × 64 × 64].\n"
        "• Fused Gating Convolution: A single 3×3 convolution layer with padding 1 computes all four gates simultaneously: "
        "Gates = Conv2D(Z_t, in=38, out=128, kernel=3, padding=1).\n"
        "• Gating Mechanics: The 128 channels are split into four 32-channel tensors (i_t, f_t, o_t, g_t):\n"
        "    i_t = σ(Gates[0:32]),   f_t = σ(Gates[32:64]),   o_t = σ(Gates[64:96]),   g_t = tanh(Gates[96:128])\n"
        "• Recurrent Memory Updates: C_t = f_t ∘ C_{t-1} + i_t ∘ g_t;   H_t = o_t ∘ tanh(C_t)\n"
        "• Output Projection Head: The final hidden state H_2 ∈ ℝ^[B × 32 × 64 × 64] passes through a 1×1 convolution: "
        "Logits = Conv2D(H_2, in=32, out=1, kernel=1).\n\n"
        "Total Trainable Parameters: (38 × 3 × 3 + 1) × 128 + (32 × 1 × 1 + 1) × 1 = 43,904 + 33 = 43,937 parameters. "
        "This compact parameter count prevents overfitting on regional satellite sequences while running efficiently on CPU or GPU."
    )

    doc.add_heading("4.3 Spatiotemporal Tiling & Leakage Prevention", level=2)
    p_tile = doc.add_paragraph()
    p_tile.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_tile.add_run(
        "Spatial autocorrelation causes nearby pixels to share near-identical features. Randomly splitting patches across the district "
        "would cause training patches to sit directly adjacent to test patches, resulting in severe data leakage. To ensure scientific validity, "
        "the study area is partitioned into 72 independent spatial tiles of 256×256 pixels (50 tiles assigned to training, 10 to validation, "
        "and 12 to test). Patches extracted within a tile belong strictly to that split."
    )

    doc.add_page_break()

    # ==================== 5. LITERATURE REVIEW ====================
    doc.add_heading("5. Literature Review", level=1)
    doc.add_heading("5.1 Comparative Literature Survey Table", level=2)

    t_lit = doc.add_table(rows=1, cols=4)
    t_lit.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_lit.columns[0].width = Inches(1.4)
    t_lit.columns[1].width = Inches(1.8)
    t_lit.columns[2].width = Inches(1.7)
    t_lit.columns[3].width = Inches(1.6)
    h = t_lit.rows[0].cells
    h[0].paragraphs[0].add_run("Author & Year").bold = True
    h[1].paragraphs[0].add_run("Paper Title").bold = True
    h[2].paragraphs[0].add_run("Methodology").bold = True
    h[3].paragraphs[0].add_run("Findings & Gaps").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    lit_data = [
        ("Shi et al. (2015)\nNeurIPS", "Convolutional LSTM Network: A Machine Learning Approach for Precipitation Nowcasting", "ConvLSTM with convolutional recurrent cells replacing FC-LSTM matrix products", "Proved 2D convolutional recurrence learns spatial features & time trends simultaneously. Gap: Applied only to single-band radar; not multi-spectral satellite rasters."),
        ("Ramachandra et al. (2012, 2018)\nEnviron. Monit. Assess.", "Spatiotemporal Dynamics of Urban Growth in Bengaluru, India", "Multi-temporal remote sensing with Cellular Automata (CA) and Markov chains", "Documented >70% loss of green cover and water bodies in Bengaluru. Gap: Uses heuristic transition rules; cannot model non-linear spatiotemporal interactions."),
        ("Gong et al. (2020)\nRemote Sens. Environ.", "Annual maps of global artificial impervious area (GAIA) from 1985 to 2018", "Multi-temporal Landsat time series with Random Forest on Google Earth Engine", "Created 30-year global impervious surface maps with high spatial consistency. Gap: Dedicated to historical mapping; lacks forward forecasting mechanism."),
        ("Guan et al. (2019)\nInt. J. Geogr. Inf. Sci.", "Modeling urban land use change by combining CA and deep learning", "Convolutional Neural Networks (CNN) coupled with Cellular Automata", "Demonstrated CNN extracts richer spatial representations than manual spatial proxies. Gap: CNN and CA were separate; lacks end-to-end recurrent learning."),
        ("Zan et al. (2022)\nIEEE JSTARS", "Spatiotemporal prediction of urban expansion based on ConvLSTM", "ConvLSTM applied to multi-temporal land cover rasters", "Confirmed ConvLSTM achieves higher spatial accuracy and IoU than CA models. Gap: Evaluated single fixed 0.50 threshold, ignoring peri-urban decision uncertainty."),
        ("Liu et al. (2017)\nLandsc. Urban Plan.", "A high-resolution urban expansion simulation model based on CA-ANN", "Coupled Artificial Neural Networks with CA for spatial transition probabilities", "Improved transition probability modeling compared to logistic regression. Gap: ANN flattened spatial neighborhood; unable to retain continuous spatial topology.")
    ]
    for auth, tit, meth, lim in lit_data:
        r = t_lit.add_row().cells
        r[0].paragraphs[0].add_run(auth).bold = True
        r[1].paragraphs[0].add_run(tit).italic = True
        r[2].paragraphs[0].add_run(meth)
        r[3].paragraphs[0].add_run(lim)

    doc.add_heading("5.2 Identified Research Gaps & Proposed Solutions", level=2)
    p_gaps = doc.add_paragraph()
    p_gaps.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_gaps.add_run(
        "1. Heuristic vs. Learned Dynamics: Classical CA models require subjective weighting of distance to roads and slope. Our ConvLSTM automatically learns transition dynamics from raw multi-spectral changes.\n"
        "2. Spatial Topology Preservation: Standard RNNs/LSTMs destroy 2D spatial context. ConvLSTM maintains 2D convolutional feature maps across all recurrent timesteps.\n"
        "3. Multi-Spectral Representation: Rather than relying solely on classified land-use maps, our architecture ingests 6 multi-spectral surface reflectance bands (visible, NIR, and SWIR), allowing the network to capture subtle vegetation and soil moisture changes preceding physical construction."
    )

    doc.add_page_break()

    # ==================== 6. DATASET DESCRIPTION ====================
    doc.add_heading("6. Data Collection & Dataset Description", level=1)
    doc.add_heading("6.1 Study Area Definition", level=2)
    p_sa = doc.add_paragraph()
    p_sa.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_sa.add_run(
        "• Geographic Boundary: Bengaluru Urban District, Karnataka, India.\n"
        "• Administrative Identifier: FAO Global Administrative Unit Layers (GAUL) 2025 Level 2, Code: 125532.\n"
        "• Total Spatial Extent: 2,169.83 km² (centered at 12.9716° N, 77.5946° E).\n"
        "• Coordinate Reference System: Projected strictly to EPSG:32643 (WGS 84 / UTM Zone 43N) at an exact 30-meter resolution (900 m² per pixel), "
        "ensuring area and distance metrics are physically accurate."
    )

    doc.add_heading("6.2 Multi-Spectral Landsat 8/9 Characteristics", level=2)
    p_ls = doc.add_paragraph()
    p_ls.add_run("Satellite imagery was acquired across 6 biennial dry-season epochs: 2015, 2017, 2019, 2021, 2023, and 2025.")

    t_bnd = doc.add_table(rows=1, cols=4)
    t_bnd.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_bnd.columns[0].width = Inches(1.1)
    t_bnd.columns[1].width = Inches(1.5)
    t_bnd.columns[2].width = Inches(1.4)
    t_bnd.columns[3].width = Inches(2.5)
    h = t_bnd.rows[0].cells
    h[0].paragraphs[0].add_run("Band ID").bold = True
    h[1].paragraphs[0].add_run("Spectral Name").bold = True
    h[2].paragraphs[0].add_run("Wavelength (µm)").bold = True
    h[3].paragraphs[0].add_run("Primary Application").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    bnd_data = [
        ("Band 2", "Blue", "0.452 – 0.512", "Soil / vegetation discrimination, aerosol contrast"),
        ("Band 3", "Green", "0.533 – 0.590", "Vegetation peak reflectance, water body delineations"),
        ("Band 4", "Red", "0.636 – 0.673", "Built-up / bare soil reflectance, chlorophyll absorption"),
        ("Band 5", "NIR", "0.851 – 0.879", "Biomass health assessment, land-water boundary definition"),
        ("Band 6", "SWIR1", "1.566 – 1.651", "Built-up / concrete discrimination, moisture content in soil"),
        ("Band 7", "SWIR2", "2.107 – 2.294", "Impervious surface identification, mineral discrimination")
    ]
    for b_id, b_nm, b_wl, b_ap in bnd_data:
        r = t_bnd.add_row().cells
        r[0].paragraphs[0].add_run(b_id).bold = True
        r[1].paragraphs[0].add_run(b_nm)
        r[2].paragraphs[0].add_run(b_wl)
        r[3].paragraphs[0].add_run(b_ap)

    doc.add_heading("6.3 Verified Preprocessing & Normalization Statistics (From Project Logs)", level=2)
    p_stat = doc.add_paragraph()
    p_stat.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_stat.add_run(
        "• Raster Grid Dimensions: 1,852 × 2,122 pixels (3,929,944 total bounding pixels).\n"
        "• Common Temporal Validity Mask: 2,449,086 valid pixels (62.32% of bounding box, covering 2,204.18 km²). Pixels outside the district "
        "boundary or with persistent cloud cover were systematically masked out to -9999.0 across all years.\n"
        "• Feature Normalization (Z-score): Calculated strictly across 7,347,258 valid training pixels (2015–2019) to prevent data leakage:\n"
        "    Blue (mean: 0.0584, std: 0.0188), Green (mean: 0.0987, std: 0.0259), Red (mean: 0.1246, std: 0.0378),\n"
        "    NIR (mean: 0.2413, std: 0.0398), SWIR1 (mean: 0.2705, std: 0.0687), SWIR2 (mean: 0.1999, std: 0.0587).\n"
        "• Ground Truth Urban Masks: Derived from Dynamic World / ESA WorldCover consensus classifications, validated against 30m Landsat composites."
    )

    doc.add_heading("6.4 Chronological Sequence Splitting & Patch Manifest", level=2)
    t_spl = doc.add_table(rows=1, cols=6)
    t_spl.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_spl.columns[0].width = Inches(1.1)
    t_spl.columns[1].width = Inches(0.9)
    t_spl.columns[2].width = Inches(1.4)
    t_spl.columns[3].width = Inches(0.8)
    t_spl.columns[4].width = Inches(0.8)
    t_spl.columns[5].width = Inches(1.5)
    h = t_spl.rows[0].cells
    h[0].paragraphs[0].add_run("Split").bold = True
    h[1].paragraphs[0].add_run("Tiles").bold = True
    h[2].paragraphs[0].add_run("Input Timesteps").bold = True
    h[3].paragraphs[0].add_run("Target").bold = True
    h[4].paragraphs[0].add_run("Samples").bold = True
    h[5].paragraphs[0].add_run("Validation Role").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    spl_data = [
        ("Train", "50 Tiles", "[2015, 2017] & [2017, 2019]", "2019 & 2021", "2,020", "Gradient backpropagation & learning"),
        ("Validation", "10 Tiles", "[2019, 2021]", "2023", "259", "Hyperparameter tuning & early stopping"),
        ("Test (Holdout)", "12 Tiles", "[2021, 2023]", "2025", "292", "Independent holdout benchmark testing")
    ]
    for s_nm, s_tl, s_in, s_tg, s_sm, s_rl in spl_data:
        r = t_spl.add_row().cells
        r[0].paragraphs[0].add_run(s_nm).bold = True
        r[1].paragraphs[0].add_run(s_tl)
        r[2].paragraphs[0].add_run(s_in)
        r[3].paragraphs[0].add_run(s_tg)
        r[4].paragraphs[0].add_run(s_sm).bold = True
        r[5].paragraphs[0].add_run(s_rl)

    p_tot = doc.add_paragraph()
    p_tot.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_tt = p_tot.add_run("Total Active Patch Samples: 2,571 samples (64×64 pixels, stride 32)")
    r_tt.bold = True

    doc.add_page_break()

    # ==================== 7. GANTT CHART ====================
    doc.add_heading("7. Gantt Chart / Project Timeline", level=1)
    p_gantt_intro = doc.add_paragraph()
    p_gantt_intro.add_run("Project timeline adhering strictly to the REVA University MCA III Semester Review Schedule:")

    t_g = doc.add_table(rows=1, cols=4)
    t_g.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_g.columns[0].width = Inches(1.3)
    t_g.columns[1].width = Inches(1.4)
    t_g.columns[2].width = Inches(2.5)
    t_g.columns[3].width = Inches(1.3)
    h = t_g.rows[0].cells
    h[0].paragraphs[0].add_run("Date").bold = True
    h[1].paragraphs[0].add_run("Review Milestone").bold = True
    h[2].paragraphs[0].add_run("Activity / Deliverable").bold = True
    h[3].paragraphs[0].add_run("Status").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    gantt_data = [
        ("28.09.2026", "Review - 1", "Meeting with Guide & Domain Discussion", "Completed"),
        ("12.10.2026", "Review - 2", "Submission of Approved Title & Abstract", "Completed"),
        ("22.10.2026", "Review - 3", "Literature Survey, SRS & System Analysis", "Completed (Separate)"),
        ("02.11.2026", "Review - 4", "Presentation on Modular Architecture", "Completed"),
        ("12.11.2026", "Review - 5", "Presentation on Landsat Dataset Description", "Completed"),
        ("17.11 to 20.11.2026", "Minor Project – IA1", "Progress Report – I & PPT Presentation", "Completed / Under Eval"),
        ("30.11.2026", "Review – 6", "PyTorch ConvLSTM Coding & Training Loop", "In Progress"),
        ("10.12.2026", "Review – 7", "2027 Prediction Maps & Growth Results", "Scheduled"),
        ("21.12.2026", "Review – 8", "Holdout Testing & Metric Validation", "Scheduled"),
        ("07.01.2027", "Review – 9", "Final Report Verification by Guide", "Scheduled"),
        ("18.01 to 21.01.2027", "Minor Project – IA2", "Progress Report – II & Presentation", "Scheduled"),
        ("21.01.2027", "Report Deadline", "Final Bound Project Report Submission", "Scheduled"),
        ("22.01 to 05.02.2027", "Minor Project SEE", "Final System Demonstration & Viva", "Scheduled")
    ]
    for dt, ms, ac, st in gantt_data:
        r = t_g.add_row().cells
        r[0].paragraphs[0].add_run(dt)
        r[1].paragraphs[0].add_run(ms).bold = True
        r[2].paragraphs[0].add_run(ac)
        r[3].paragraphs[0].add_run(st)

    # ==================== 8. CONCLUSION ====================
    doc.add_heading("8. Conclusion & Immediate Next Steps", level=1)
    p_concl = doc.add_paragraph()
    p_concl.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_concl.add_run(
        "Summary of Progress Completed Till Date (IA-1 Milestone):\n"
        "All data engineering, preprocessing, and architectural design phases have been successfully completed and validated "
        "against project logs. We have compiled a 10-year Landsat satellite record across six biennial timesteps (2015–2025), "
        "established the EPSG:32643 UTM metric reference frame, formulated the 2.45 million pixel common validity mask, executed "
        "Z-score standardization across multi-spectral bands, generated 2,571 spatiotemporal patch samples (64×64), and formulated "
        "the 43,937-parameter ConvLSTM network architecture with spatial tile blocking to guarantee zero data leakage.\n\n"
        "Immediate Next Steps (Scheduled for Review 6 — November 30, 2026):\n"
        "1. Implement the PyTorch model training and backpropagation pipeline in src/train_convlstm.py.\n"
        "2. Train the ConvLSTM model over 50 epochs using Adam optimization (lr=0.001) and Binary Cross-Entropy with Logits loss, "
        "tracking validation loss with an early-stopping patience of 10 epochs.\n"
        "3. Record training and validation loss convergence curves for review by the project guide."
    )

    doc.add_page_break()

    # ==================== SIGNATURE PAGE ====================
    h = doc.add_heading("Guide Approval & Assessment Sheet", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(20)
    p.add_run("Project Title: ").bold = True
    p.add_run("Spatiotemporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning\n\n")

    t_s = doc.add_table(rows=1, cols=2)
    t_s.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_s.columns[0].width = Inches(3.2)
    t_s.columns[1].width = Inches(3.2)
    c1 = t_s.cell(0, 0).paragraphs[0]
    c1.add_run("Candidate 1:\nName: _____________________________\nSRN:  _____________________________\nSignature: ________________________\nDate: _____________________________")
    c2 = t_s.cell(0, 1).paragraphs[0]
    c2.add_run("Candidate 2:\nName: _____________________________\nSRN:  _____________________________\nSignature: ________________________\nDate: _____________________________")

    p_rem = doc.add_paragraph()
    p_rem.paragraph_format.space_before = Pt(30)
    p_rem.add_run("Guide's Remarks & Assessment:\n\n").bold = True
    p_rem.add_run("_________________________________________________________________________________\n\n")
    p_rem.add_run("_________________________________________________________________________________\n\n")
    p_rem.add_run("_________________________________________________________________________________\n\n\n")

    t_g = doc.add_table(rows=1, cols=2)
    t_g.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_g.columns[0].width = Inches(3.5)
    t_g.columns[1].width = Inches(2.9)
    cg1 = t_g.cell(0, 0).paragraphs[0]
    cg1.add_run("Guide Name: __________________________\nDesignation: _________________________\nSchool of Computer Science & Applications\nREVA University, Bengaluru")
    cg2 = t_g.cell(0, 1).paragraphs[0]
    cg2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    cg2.add_run("___________________________________\nSignature of the Guide with Date").bold = True

    out = "G:\\My Drive\\project\\Urban_Growth_Project\\REVA_MCA_Minor_Project_Progress_Report_1.docx"
    doc.save(out)
    print("Upgraded DOCX successfully generated at:", out)

if __name__ == "__main__":
    create_report()
