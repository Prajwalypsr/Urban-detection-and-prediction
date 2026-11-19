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

    # Set page margins to 1 inch
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Base style: Times New Roman, 12pt
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

    # ---------------- COVER PAGE ----------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("REVA UNIVERSITY\n")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(22)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0xD3, 0x54, 0x00) # Reva Orange

    r2 = p.add_run("SCHOOL OF COMPUTER SCIENCE AND APPLICATIONS\n")
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(13)
    r2.font.bold = True
    r2.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    r3 = p.add_run("Rukmini Knowledge Park, Kattigenahalli, Yelahanka, Bengaluru – 560064\nwww.reva.edu.in\n\n\n")
    r3.font.name = 'Times New Roman'
    r3.font.size = Pt(10)
    r3.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_t = p_title.add_run("SPATIOTEMPORAL URBAN GROWTH DETECTION AND FUTURE PREDICTION USING CONVLSTM DEEP LEARNING\n\n")
    r_t.font.name = 'Times New Roman'
    r_t.font.size = Pt(16)
    r_t.font.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s = p_sub.add_run("Minor Project Progress Report – I\n")
    r_s.font.size = Pt(13)
    r_s.font.bold = True
    r_s2 = p_sub.add_run("Submitted in partial fulfillment of the requirements for the award of the degree of\n")
    r_s2.font.size = Pt(11)
    r_s2.font.italic = True
    r_s3 = p_sub.add_run("MASTER OF COMPUTER APPLICATIONS (MCA)\n")
    r_s3.font.size = Pt(13)
    r_s3.font.bold = True
    r_s4 = p_sub.add_run("III Semester — Academic Year 2026–2027\n\n\n")
    r_s4.font.size = Pt(10)

    # Candidates & Guide Table
    table_cover = doc.add_table(rows=1, cols=2)
    table_cover.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_cover.autofit = False
    table_cover.columns[0].width = Inches(3.2)
    table_cover.columns[1].width = Inches(3.2)

    cell_l = table_cover.cell(0, 0)
    p_cl = cell_l.paragraphs[0]
    p_cl.add_run("Submitted by:\n").bold = True
    p_cl.add_run("1. [Name of Candidate 1]\n    SRN: [SRN 1]\n\n2. [Name of Candidate 2]\n    SRN: [SRN 2]")

    cell_r = table_cover.cell(0, 1)
    p_cr = cell_r.paragraphs[0]
    p_cr.add_run("Under the guidance of:\n").bold = True
    p_cr.add_run("[Guide Name]\n[Designation]\nSchool of Computer Science & Applications\nREVA University, Bengaluru")

    p_date = doc.add_paragraph()
    p_date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_date.paragraph_format.space_before = Pt(80)
    r_d = p_date.add_run("November 2026")
    r_d.font.bold = True
    r_d.font.size = Pt(12)

    doc.add_page_break()

    # ---------------- TABLE OF CONTENTS ----------------
    h_toc = doc.add_heading("TABLE OF CONTENTS", level=1)
    h_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h_toc.paragraph_format.space_after = Pt(18)

    toc_data = [
        ("1", "Abstract", "1"),
        ("2", "Introduction\n    2.1 Problem Statement\n    2.2 Motivation", "2\n2\n3"),
        ("3", "System Requirements\n    3.1 Hardware Requirements\n    3.2 Software Requirements", "4\n4\n4"),
        ("4", "Architecture Diagram & Methodology\n    4.1 High-Level System Architecture\n    4.2 Spatiotemporal ConvLSTM Cell Mechanics", "5\n5\n6"),
        ("5", "Literature Review\n    5.1 Comparative Analysis Table\n    5.2 Research Gaps Identified", "7\n7\n8"),
        ("6", "Data Collection / Dataset Description\n    6.1 Study Area Definition (FAO GAUL Code 125532)\n    6.2 Satellite Sensor Characteristics (USGS Landsat 8/9)\n    6.3 Temporal Baseline & Preprocessing Workflow\n    6.4 Spatiotemporal Patch Segmentation (64x64)", "9\n9\n9\n10\n10"),
        ("7", "Gantt Chart / Project Timeline", "11"),
        ("8", "Conclusion & Immediate Next Steps", "12"),
        ("-", "Guide Approval & Signature Sheet", "13")
    ]

    toc_table = doc.add_table(rows=1, cols=3)
    toc_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    toc_table.columns[0].width = Inches(0.8)
    toc_table.columns[1].width = Inches(4.7)
    toc_table.columns[2].width = Inches(1.0)

    hdr = toc_table.rows[0].cells
    hdr[0].paragraphs[0].add_run("Sl. No.").bold = True
    hdr[1].paragraphs[0].add_run("Content").bold = True
    hdr[2].paragraphs[0].add_run("Page No.").bold = True
    for c in hdr:
        set_cell_background(c, "F2F2F2")

    for sl, content, page in toc_data:
        row = toc_table.add_row().cells
        row[0].paragraphs[0].add_run(sl).bold = True
        row[1].paragraphs[0].add_run(content)
        row[2].paragraphs[0].add_run(page)

    doc.add_page_break()

    # ---------------- 1. ABSTRACT ----------------
    doc.add_heading("1. Abstract", level=1)
    p_abs = doc.add_paragraph()
    p_abs.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.add_run(
        "Urban sprawl in major metropolitan hubs presents one of the most critical infrastructural and environmental "
        "challenges of modern urbanization. Bengaluru Urban District, globally recognized as the silicon capital of India, "
        "has experienced accelerated, non-linear physical expansion over the past decade (2015–2025). This rapid horizontal growth "
        "has severely stressed municipal water tables, encroached on historical lakes, degraded agricultural buffer zones, "
        "and exacerbated the Urban Heat Island (UHI) phenomenon.\n\n"
        "Traditional computational approaches to urban growth modeling—predominantly Cellular Automata (CA), Markov Chains, "
        "and Multi-Criteria Evaluation (MCE)—rely on hand-crafted transition probability rules or assume linear spatial "
        "propagation. Consequently, they fail to learn complex, non-linear spatiotemporal interactions and structural "
        "dependencies inherent to dynamic urban agglomerations.\n\n"
        "This project proposes an end-to-end spatiotemporal deep learning framework that integrates ten years of biennial "
        "multi-spectral satellite imagery from USGS Landsat 8 and Landsat 9 (30-meter ground resolution, re-projected to "
        "EPSG:32643 UTM Zone 43N) with a Convolutional Long Short-Term Memory (ConvLSTM) network. Unlike conventional LSTMs "
        "that flatten spatial raster matrices into one-dimensional vectors (thereby destroying critical spatial topology), "
        "ConvLSTM replaces matrix multiplication inside recurrent memory cells with two-dimensional convolution operators. "
        "This architectural design enables the simultaneous extraction of spatial localized features (neighborhood agglomeration) "
        "and long-term temporal progression (decadal growth velocity).\n\n"
        "Till the current milestone (Progress Report – I / Minor Project IA-1), the complete satellite data collection, "
        "spatial alignment, surface reflectance normalization, cloud masking, and spatiotemporal patch generation (64x64 non-overlapping matrices) "
        "across six historical timesteps (2015, 2017, 2019, 2021, 2023, 2025) have been completed and validated. "
        "The mathematical architecture of the ConvLSTM network has been formulated, establishing a clean foundation for model "
        "training, holdout evaluation against 2025 ground truth, and forecasting future urban extent for the year 2027.\n\n"
    )
    p_kw = doc.add_paragraph()
    p_kw.add_run("Keywords: ").bold = True
    p_kw.add_run("Remote Sensing, Geospatial Data Science, Deep Learning, ConvLSTM, Urban Growth Modeling, Landsat 8/9, Bengaluru Urban District, Spatiotemporal Analysis.")

    # ---------------- 2. INTRODUCTION ----------------
    doc.add_heading("2. Introduction", level=1)
    doc.add_heading("2.1 Problem Statement", level=2)
    p_intro = doc.add_paragraph()
    p_intro.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_intro.add_run(
        "Bengaluru Urban District has transitioned from a compact, garden-centric plateau into an expansive, polycentric "
        "megacity covering over 2,160 km². The emergence of major technology corridors (such as Whitefield, Electronic City, "
        "Sarjapur Road, and the Kempegowda International Airport corridor) has spurred immense population migration and "
        "massive horizontal real estate conversion.\n\n"
        "Urban planning agencies, including the Bangalore Development Authority (BDA) and Bruhat Bengaluru Mahanagara "
        "Palike (BBMP), face significant obstacles in anticipating where and how rapidly peri-urban rural zones will transform "
        "into built environments. The core problem statement of this project is:\n"
    )
    p_quote = doc.add_paragraph()
    p_quote.paragraph_format.left_indent = Inches(0.4)
    p_quote.paragraph_format.right_indent = Inches(0.4)
    r_q = p_quote.add_run(
        '"To design, implement, and validate a spatiotemporal deep learning architecture capable of analyzing '
        'multi-temporal satellite imagery (2015–2025) to automatically detect historical urban physical expansion and accurately '
        'forecast future spatial growth patterns for Bengaluru Urban District."'
    )
    r_q.italic = True
    r_q.bold = True

    doc.add_heading("2.2 Motivation", level=2)
    p_mot = doc.add_paragraph()
    p_mot.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_mot.add_run(
        "1. Civic & Environmental Necessity: Rapid, unmonitored urbanization in Bengaluru has led to the catastrophic depletion "
        "of green cover, severe urban flooding, and thermal discomfort. Providing planners with accurate, data-driven predictive maps "
        "enables sustainable zoning, infrastructure allocation, and natural ecosystem preservation.\n\n"
        "2. Technological Synergy: Combining Earth Observation (EO) satellite data with modern deep learning offers unprecedented capability. "
        "Satellite sensors provide repeatable, objective historical records, while convolutional-recurrent architectures provide the mathematical "
        "power to learn spatiotemporal dynamics without human subjectivity.\n\n"
        "3. Academic Relevance: This research bridges the domain of Geospatial Analytics with Deep Learning, applying state-of-the-art ConvLSTM "
        "networks to solve a pressing regional problem right here in Bengaluru."
    )

    doc.add_page_break()

    # ---------------- 3. SYSTEM REQUIREMENTS ----------------
    doc.add_heading("3. System Requirements", level=1)
    doc.add_heading("3.1 Hardware Requirements", level=2)

    hw_table = doc.add_table(rows=1, cols=3)
    hw_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hw_table.columns[0].width = Inches(1.8)
    hw_table.columns[1].width = Inches(2.4)
    hw_table.columns[2].width = Inches(2.3)
    h_hw = hw_table.rows[0].cells
    h_hw[0].paragraphs[0].add_run("Component").bold = True
    h_hw[1].paragraphs[0].add_run("Minimum Specification").bold = True
    h_hw[2].paragraphs[0].add_run("Recommended Specification").bold = True
    for c in h_hw: set_cell_background(c, "F2F2F2")

    hw_rows = [
        ("Processor", "Intel Core i5 / AMD Ryzen 5 (4 Cores, 2.5 GHz)", "Intel Core i7 / AMD Ryzen 7 (8 Cores, 3.2 GHz+)"),
        ("System Memory (RAM)", "8 GB DDR4", "16 GB / 32 GB DDR4"),
        ("Storage", "10 GB available SSD space", "25 GB available NVMe SSD space"),
        ("GPU (Optional)", "Integrated Graphics (CPU supported)", "NVIDIA GeForce GTX 1660 / RTX 3060 (6GB+ VRAM)"),
        ("Operating System", "Microsoft Windows 10/11 64-bit", "Windows 11 64-bit / Ubuntu 22.04 LTS")
    ]
    for comp, min_s, rec_s in hw_rows:
        r = hw_table.add_row().cells
        r[0].paragraphs[0].add_run(comp).bold = True
        r[1].paragraphs[0].add_run(min_s)
        r[2].paragraphs[0].add_run(rec_s)

    doc.add_heading("3.2 Software Requirements", level=2)
    sw_table = doc.add_table(rows=1, cols=4)
    sw_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sw_table.columns[0].width = Inches(1.4)
    sw_table.columns[1].width = Inches(1.8)
    sw_table.columns[2].width = Inches(1.0)
    sw_table.columns[3].width = Inches(2.3)
    h_sw = sw_table.rows[0].cells
    h_sw[0].paragraphs[0].add_run("Layer").bold = True
    h_sw[1].paragraphs[0].add_run("Technology / Library").bold = True
    h_sw[2].paragraphs[0].add_run("Version").bold = True
    h_sw[3].paragraphs[0].add_run("Purpose").bold = True
    for c in h_sw: set_cell_background(c, "F2F2F2")

    sw_rows = [
        ("Language", "Python", "3.10 / 3.11", "Core development platform"),
        ("Deep Learning", "PyTorch / Torchvision", "2.5.0+", "Model definition, autograd, tensor ops"),
        ("Geospatial Processing", "GDAL & Rasterio", "3.8+ / 1.3+", "GeoTIFF reading, reprojection, affine"),
        ("Vector GIS", "Shapely & GeoPandas", "2.0+ / 0.14+", "Boundary clipping & spatial geometries"),
        ("Scientific Computing", "NumPy & Pandas", "1.26+ / 2.2+", "Multi-dimensional matrix operations"),
        ("Dashboard & UI", "Streamlit, Folium, Leaflet", "Latest", "Interactive map & user interface")
    ]
    for layer, tech, ver, purp in sw_rows:
        r = sw_table.add_row().cells
        r[0].paragraphs[0].add_run(layer).bold = True
        r[1].paragraphs[0].add_run(tech)
        r[2].paragraphs[0].add_run(ver)
        r[3].paragraphs[0].add_run(purp)

    doc.add_page_break()

    # ---------------- 4. ARCHITECTURE DIAGRAM ----------------
    doc.add_heading("4. Architecture Diagram & Methodology", level=1)
    doc.add_heading("4.1 High-Level System Architecture", level=2)

    p_arch = doc.add_paragraph()
    p_arch.paragraph_format.left_indent = Inches(0.2)
    p_arch.add_run(
        "Module 1: Data Acquisition & Preprocessing\n"
        "   ├── USGS Landsat 8/9 Multi-Spectral Surface Reflectance (2015–2025 biennial series)\n"
        "   ├── Metric Reprojection to EPSG:32643 (UTM Zone 43N, 30m cell size)\n"
        "   └── Study Boundary Masking: FAO GAUL Code 125532 (Bengaluru Urban District)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 2: Spatiotemporal Dataset Formulation\n"
        "   ├── Common Temporal Validity Mask (2,449,086 clean land pixels)\n"
        "   ├── Min-Max Reflectance Feature Normalization\n"
        "   ├── Non-Overlapping 64x64 Spatial Tiling\n"
        "   └── Sequential Slicing: [2015, 2017, 2019, 2021, 2023] -> Target [2025]\n"
        "                           │\n"
        "                           ▼\n"
        "Module 3: ConvLSTM Deep Learning Network\n"
        "   ├── 2D Convolutions within Recurrent Input, Forget, and Output Gates\n"
        "   ├── Spatiotemporal weight sharing (43,937 total trainable parameters)\n"
        "   └── BCE-with-logits Loss Function & Adam Optimizer (lr = 0.001)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 4: Holdout Testing & Benchmark Validation\n"
        "   └── Unseen 2025 ground truth holdout testing (Accuracy, F1-Score, IoU)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 5: 2027 Inference & Uncertainty Calibration\n"
        "   ├── Autoregressive step-ahead forecast for year 2027\n"
        "   └── Dual threshold comparison: T = 0.35 (Rapid) vs T = 0.50 (Conservative)\n"
        "                           │\n"
        "                           ▼\n"
        "Module 6: 'Urban Scope' Interactive Web Application\n"
        "   └── 60 FPS hardware-accelerated time-machine scrubbing (2015 to 2027)"
    )

    doc.add_heading("4.2 Spatiotemporal ConvLSTM Cell Mechanics", level=2)
    p_cell = doc.add_paragraph()
    p_cell.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cell.add_run(
        "Standard LSTM models flatten multi-dimensional images into 1D vectors, thereby discarding the 2D spatial adjacency "
        "vital to urban geography. In ConvLSTM (Shi et al., 2015), all matrix multiplications are replaced by 2D spatial convolution operators (*):\n\n"
        "   • Input Gate:   i_t = σ(W_xi * X_t + W_hi * H_{t-1} + W_ci ∘ C_{t-1} + b_i)\n"
        "   • Forget Gate:  f_t = σ(W_xf * X_t + W_hf * H_{t-1} + W_cf ∘ C_{t-1} + b_f)\n"
        "   • Cell State:   C_t = f_t ∘ C_{t-1} + i_t ∘ tanh(W_xc * X_t + W_hc * H_{t-1} + b_c)\n"
        "   • Output Gate:  o_t = σ(W_xo * X_t + W_ho * H_{t-1} + W_co ∘ C_t + b_o)\n"
        "   • Hidden State: H_t = o_t ∘ tanh(C_t)\n\n"
        "Where * denotes 2D spatial convolution, ∘ denotes the Hadamard element-wise product, and σ is the Sigmoid activation. "
        "This structural formulation guarantees that adjacent land parcels mutually influence each other's transition probability over time."
    )

    doc.add_page_break()

    # ---------------- 5. LITERATURE REVIEW ----------------
    doc.add_heading("5. Literature Review", level=1)
    doc.add_heading("5.1 Comparative Analysis Table", level=2)

    lit_table = doc.add_table(rows=1, cols=5)
    lit_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    lit_table.columns[0].width = Inches(0.5)
    lit_table.columns[1].width = Inches(1.3)
    lit_table.columns[2].width = Inches(1.5)
    lit_table.columns[3].width = Inches(1.6)
    lit_table.columns[4].width = Inches(1.6)
    h_lit = lit_table.rows[0].cells
    h_lit[0].paragraphs[0].add_run("Sl.").bold = True
    h_lit[1].paragraphs[0].add_run("Authors & Year").bold = True
    h_lit[2].paragraphs[0].add_run("Paper Title").bold = True
    h_lit[3].paragraphs[0].add_run("Methodology").bold = True
    h_lit[4].paragraphs[0].add_run("Findings & Gaps").bold = True
    for c in h_lit: set_cell_background(c, "F2F2F2")

    lit_rows = [
        ("1", "Shi et al. (2015)", "Convolutional LSTM Network", "ConvLSTM with convolutional recurrent cells", "Proved ConvLSTM beats standard LSTM for spatial sequence modeling. Limited to meteorological data."),
        ("2", "Gong et al. (2020)", "Annual maps of global artificial impervious area (GAIA)", "Multi-temporal Landsat processing with Random Forest", "Mapped 30-year global impervious surface with high consistency. Historical mapping only; no future forecasting."),
        ("3", "Ramachandra et al. (2018)", "Spatiotemporal Dynamics of Urban Growth in Bengaluru", "Cellular Automata (CA) and Markov Chain modeling", "Documented >70% loss of green cover & lakes in Bengaluru. Transition rules are manual and heuristic."),
        ("4", "Guan et al. (2019)", "Modeling urban land use change by combining CA and deep learning", "CNN coupled with Cellular Automata", "CNN extracts richer spatial features than manual metrics. CNN and CA were separate; not an end-to-end model."),
        ("5", "Zan et al. (2022)", "Spatiotemporal prediction of urban expansion based on ConvLSTM", "ConvLSTM applied to satellite rasters", "Confirmed ConvLSTM achieves higher accuracy and IoU than CA models. Evaluated only a single 0.50 threshold.")
    ]
    for sl, auth, tit, meth, res in lit_rows:
        r = lit_table.add_row().cells
        r[0].paragraphs[0].add_run(sl)
        r[1].paragraphs[0].add_run(auth).bold = True
        r[2].paragraphs[0].add_run(tit).italic = True
        r[3].paragraphs[0].add_run(meth)
        r[4].paragraphs[0].add_run(res)

    doc.add_heading("5.2 Research Gaps Identified", level=2)
    p_gaps = doc.add_paragraph()
    p_gaps.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_gaps.add_run(
        "1. Heuristic Transition Rules in Existing Models: Traditional CA models rely on subjectively tuned weights and physical slope/road distance proxies, unable to capture multi-decade compounding growth.\n\n"
        "2. Disjoint Deep Learning Pipelines: Earlier attempts separated feature extraction (CNN) from spatial transition (CA), preventing end-to-end gradient backpropagation.\n\n"
        "3. Lack of Uncertainty Quantification: Prior urban deep learning studies report single binary predictions at 0.50, ignoring the critical fuzzy peri-urban transition zone where urban planners need decision guidance."
    )

    doc.add_page_break()

    # ---------------- 6. DATA COLLECTION / DATASET DESCRIPTION ----------------
    doc.add_heading("6. Data Collection / Dataset Description", level=1)
    p_data = doc.add_paragraph()
    p_data.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_data.add_run(
        "6.1 Study Area Definition\n"
        "The designated research boundary is Bengaluru Urban District, Karnataka, India (FAO GAUL Level 2 Code: 125532). "
        "Centered at 12.9716° N, 77.5946° E, the district spans an administrative area of 2,169.83 km². "
        "All satellite rasters are re-projected to EPSG:32643 (UTM Zone 43N), establishing a rigid 30-meter metric grid cell (900 m² per pixel).\n\n"
        "6.2 Satellite Sensor Characteristics\n"
        "• Platforms: USGS Landsat 8 (OLI) & Landsat 9 (OLI-2)\n"
        "• Product Tier: Level-2 Surface Reflectance (Collection 2, Tier 1)\n"
        "• Ground Resolution: 30 metres\n"
        "• Bands Utilized: Red (B4), Near-Infrared / NIR (B5), and Shortwave-Infrared / SWIR-1 (B6)\n\n"
        "6.3 Temporal Baseline & Preprocessing Workflow\n"
        "Six biennial cloud-free dry-season composites were processed: 2015, 2017, 2019, 2021, 2023, and 2025.\n"
        "Completed Work Till Date:\n"
        "1. Unified all 6 epochs to identical raster grid dimensions (2,228 × 2,058 pixels).\n"
        "2. Formulated a common temporal validity mask of 2,449,086 valid pixels (2,204.18 km²), eliminating boundary edge noise.\n"
        "3. Scaled surface reflectance to [0.0, 1.0] using 2nd and 98th percentile stretching.\n"
        "4. Derived verified urban binary ground truth consensus from Dynamic World and ESA WorldCover products.\n\n"
        "6.4 Spatiotemporal Patch Segmentation (64x64)\n"
        "To fit GPU memory constraints and maximize sample diversity, full scenes are tiled into non-overlapping 64 × 64 pixel spatial patches. "
        "Patches with < 20% valid land pixels were pruned, generating clean sequential tensors: X ∈ ℝ^[B × 5 × 1 × 64 × 64] with target Y ∈ ℝ^[B × 1 × 64 × 64] (2025 holdout)."
    )

    doc.add_page_break()

    # ---------------- 7. GANTT CHART ----------------
    doc.add_heading("7. Gantt Chart / Project Timeline", level=1)
    p_gc = doc.add_paragraph()
    p_gc.add_run(
        "The project schedule corresponds exactly to the official REVA University III Semester MCA Review Schedule (September 2026 – February 2027):\n\n"
        "┌──────────────────────────────────────────────┬──────────┬──────────┬──────────┬──────────┬──────────┬──────────┐\n"
        "│ Activity / Milestone                         │ Sep 2026 │ Oct 2026 │ Nov 2026 │ Dec 2026 │ Jan 2027 │ Feb 2027 │\n"
        "├──────────────────────────────────────────────┼──────────┼──────────┼──────────┼──────────┼──────────┼──────────┤\n"
        "│ Guide Allotment & Topic Selection (R1)       │   XXXX   │          │          │          │          │          │\n"
        "│ Submission of Title & Abstract (R2)          │          │   XXXX   │          │          │          │          │\n"
        "│ Literature Survey & SRS Analysis (R3)        │          │   XXXX   │          │          │          │          │\n"
        "│ Module Breakdown Presentation (R4)           │          │          │   XXXX   │          │          │          │\n"
        "│ Dataset Description Presentation (R5)        │          │          │   XXXX   │          │          │          │\n"
        "│ Minor Project - IA1 (CURRENT MILESTONE)      │          │          │   ****   │          │          │          │\n"
        "│ Model Coding & Training Backpropagation (R6) │          │          │   [  ]   │          │          │          │\n"
        "│ Prediction Generation & Growth Results (R7)  │          │          │          │   [  ]   │          │          │\n"
        "│ Holdout Testing & Evaluation Metrics (R8)    │          │          │          │   [  ]   │          │          │\n"
        "│ Final Report Preparation & Verification (R9) │          │          │          │          │   [  ]   │          │\n"
        "│ Minor Project - IA2 Submission               │          │          │          │          │   [  ]   │          │\n"
        "│ Minor Project SEE Final Demonstration        │          │          │          │          │          │   [  ]   │\n"
        "└──────────────────────────────────────────────┴──────────┴──────────┴──────────┴──────────┴──────────┴──────────┘\n"
        "Key: XXXX = Completed Milestone | **** = Current Review (IA-1) | [  ] = Upcoming Scheduled Phase"
    )

    # ---------------- 8. CONCLUSION ----------------
    doc.add_heading("8. Conclusion & Immediate Next Steps", level=1)
    p_concl = doc.add_paragraph()
    p_concl.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_concl.add_run(
        "Progress Completed Till Date (IA-1):\n"
        "The project has successfully defined the spatiotemporal urban growth research problem for Bengaluru Urban District, "
        "conducted a literature review, acquired 10 years of multi-spectral Landsat satellite imagery across 6 biennial timesteps, "
        "completed metric spatial reprojection (UTM 43N) and boundary masking, generated clean 64x64 patches, and formulated the ConvLSTM "
        "mathematical network architecture.\n\n"
        "Immediate Next Steps (Review 6 — Nov 30, 2026):\n"
        "1. Implement the PyTorch training pipeline and backpropagation loop for the 43,937 parameter ConvLSTM network.\n"
        "2. Record training loss curves across 50 epochs with Early Stopping regularization.\n"
        "3. Evaluate validation loss on the holdout validation split."
    )

    doc.add_page_break()

    # ---------------- GUIDE SIGNATURE PAGE ----------------
    h_sign = doc.add_heading("Guide Approval & Assessment Sheet", level=1)
    h_sign.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_sg = doc.add_paragraph()
    p_sg.add_run("\nProject Title: ").bold = True
    p_sg.add_run("Spatiotemporal Urban Growth Detection and Future Prediction using ConvLSTM Deep Learning\n\n")

    tbl_s = doc.add_table(rows=1, cols=2)
    tbl_s.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_s.columns[0].width = Inches(3.2)
    tbl_s.columns[1].width = Inches(3.2)
    c1 = tbl_s.cell(0, 0).paragraphs[0]
    c1.add_run("Student 1:\nName: ___________________________\nSRN:  ___________________________\nSignature: ______________________\nDate: ___________________________")
    c2 = tbl_s.cell(0, 1).paragraphs[0]
    c2.add_run("Student 2:\nName: ___________________________\nSRN:  ___________________________\nSignature: ______________________\nDate: ___________________________")

    p_rem = doc.add_paragraph()
    p_rem.paragraph_format.space_before = Pt(30)
    p_rem.add_run("Review Assessment & Guide's Remarks:\n\n").bold = True
    p_rem.add_run("_________________________________________________________________________________\n\n")
    p_rem.add_run("_________________________________________________________________________________\n\n")
    p_rem.add_run("_________________________________________________________________________________\n\n\n\n")

    tbl_g = doc.add_table(rows=1, cols=2)
    tbl_g.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_g.columns[0].width = Inches(3.5)
    tbl_g.columns[1].width = Inches(2.9)
    cg1 = tbl_g.cell(0, 0).paragraphs[0]
    cg1.add_run("Guide Name: __________________________\nDesignation: _________________________\nSchool of Computer Science & Applications\nREVA University, Bengaluru")
    cg2 = tbl_g.cell(0, 1).paragraphs[0]
    cg2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    cg2.add_run("___________________________________\nSignature of the Guide with Date").bold = True

    output_path = "G:\\My Drive\\project\\Urban_Growth_Project\\REVA_MCA_Minor_Project_Progress_Report_1.docx"
    doc.save(output_path)
    print(f"Successfully generated DOCX at {output_path}")

if __name__ == "__main__":
    create_report()
