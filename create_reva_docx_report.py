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

def create_simple_report():
    doc = docx.Document()

    # Set 1-inch margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Style: Times New Roman, 12pt, 1.15 line spacing
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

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
    r_t = p_title.add_run("BENGALURU URBAN GROWTH DETECTION AND PREDICTION USING CONVLSTM\n\n")
    r_t.font.name = 'Times New Roman'
    r_t.font.size = Pt(16)
    r_t.font.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_s1 = p_sub.add_run("Minor Project Progress Report – I\n")
    r_s1.font.size = Pt(13)
    r_s1.font.bold = True
    r_s2 = p_sub.add_run("Master of Computer Applications (MCA) — III Semester\n\n\n")
    r_s2.font.size = Pt(11)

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
        ("2", "Introduction\n    2.1 Problem Statement\n    2.2 Motivation", "2\n2\n2"),
        ("3", "System Requirements (Hardware & Software)", "3"),
        ("4", "Architecture Diagram & Working Methodology", "4"),
        ("5", "Literature Review", "5"),
        ("6", "Data Collection / Dataset Description", "6"),
        ("7", "Gantt Chart / Project Timeline", "7"),
        ("8", "Conclusion & Immediate Next Steps", "8"),
        ("-", "Guide Approval & Signature Page", "9")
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
        "Bengaluru has witnessed rapid urban expansion over the last decade (2015–2025). "
        "Agricultural land and open spaces have rapidly converted into residential layouts, IT corridors, and commercial hubs. "
        "Traditional urban modeling tools rely on manual rules that cannot easily capture how a city grows over space and time simultaneously.\n\n"
        "This project uses 10 years of satellite imagery from USGS Landsat 8 and Landsat 9 (2015 to 2025) and a deep learning model called "
        "ConvLSTM (Convolutional Long Short-Term Memory) to detect past urban growth and predict future urban expansion for the year 2027. "
        "ConvLSTM is chosen because it combines spatial pattern recognition (where buildings are located) with temporal memory (how fast the city is expanding).\n\n"
        "Till date (Progress Report – I / IA-1 milestone), satellite data for six historical timesteps (2015, 2017, 2019, 2021, 2023, and 2025) "
        "has been collected, preprocessed, aligned to the official Bengaluru boundary, and divided into clean 64×64 pixel patches ready for model training."
    )
    p_k = doc.add_paragraph()
    p_k.add_run("Keywords: ").bold = True
    p_k.add_run("Urban Growth Prediction, ConvLSTM, Satellite Imagery, Landsat 8/9, Bengaluru Urban District, Remote Sensing, Deep Learning.")

    # ==================== 2. INTRODUCTION ====================
    doc.add_heading("2. Introduction", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "Bengaluru is one of the fastest-growing technology hubs in Asia. As the city continues to attract global companies and millions of professionals, "
        "the urban footprint has expanded outward toward Whitefield, Electronic City, Sarjapur, and the Kempegowda International Airport corridor."
    )

    doc.add_heading("2.1 Problem Statement", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "• Rapid, unmonitored horizontal expansion puts heavy pressure on roads, water supply, lakes, and power infrastructure.\n"
        "• Traditional city planning models use static formulas or manual rules that cannot learn complex, real-world growth patterns.\n"
        "• Goal: Develop a deep learning system that analyzes satellite imagery from 2015 to 2025 to track historical urban sprawl and predict "
        "Bengaluru's urban extent for the year 2027."
    )

    doc.add_heading("2.2 Motivation", level=2)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "1. Practical Decision Support: Helps municipal authorities (BBMP, BDA) plan future roads, sewage, and public transit before new areas get crowded.\n"
        "2. Environmental Protection: Helps identify which green areas, water catchments, and agricultural zones are under immediate risk of encroachment.\n"
        "3. Advanced AI Applied Locally: Demonstrates the practical application of spatiotemporal deep learning (ConvLSTM) on real satellite data for Bengaluru."
    )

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
    h[2].paragraphs[0].add_run("Recommended Requirement").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    hw_data = [
        ("Processor", "Intel Core i5 / AMD Ryzen 5", "Intel Core i7 / AMD Ryzen 7"),
        ("RAM", "8 GB DDR4", "16 GB DDR4"),
        ("Storage", "10 GB free space (SSD)", "20 GB SSD"),
        ("GPU", "Integrated Graphics (CPU supported)", "NVIDIA GTX / RTX GPU (CUDA)"),
        ("Operating System", "Windows 10/11 64-bit", "Windows 11 / Ubuntu Linux")
    ]
    for comp, mn, rc in hw_data:
        r = t_hw.add_row().cells
        r[0].paragraphs[0].add_run(comp).bold = True
        r[1].paragraphs[0].add_run(mn)
        r[2].paragraphs[0].add_run(rc)

    doc.add_heading("3.2 Software Requirements", level=2)
    t_sw = doc.add_table(rows=1, cols=3)
    t_sw.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sw.columns[0].width = Inches(1.8)
    t_sw.columns[1].width = Inches(2.2)
    t_sw.columns[2].width = Inches(2.5)
    h = t_sw.rows[0].cells
    h[0].paragraphs[0].add_run("Software / Library").bold = True
    h[1].paragraphs[0].add_run("Version").bold = True
    h[2].paragraphs[0].add_run("Purpose").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    sw_data = [
        ("Python", "3.10 / 3.11", "Main programming language"),
        ("PyTorch", "2.5+", "Deep learning library for ConvLSTM model"),
        ("Rasterio & GDAL", "Latest", "Reading and processing satellite GeoTIFF files"),
        ("GeoPandas & Shapely", "Latest", "Handling Bengaluru district boundary geometry"),
        ("NumPy & Pandas", "Latest", "Data array handling and growth metrics calculation"),
        ("Streamlit", "1.40+", "Web application for interactive map demonstration")
    ]
    for lib, ver, purp in sw_data:
        r = t_sw.add_row().cells
        r[0].paragraphs[0].add_run(lib).bold = True
        r[1].paragraphs[0].add_run(ver)
        r[2].paragraphs[0].add_run(purp)

    doc.add_page_break()

    # ==================== 4. ARCHITECTURE DIAGRAM ====================
    doc.add_heading("4. Architecture Diagram & Working Methodology", level=1)
    
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "The project follows a 5-step workflow from raw satellite data to the final prediction:"
    )

    p_flow = doc.add_paragraph()
    p_flow.paragraph_format.left_indent = Inches(0.4)
    p_flow.add_run(
        "┌──────────────────────────────────────────────────────────────┐\n"
        "│ Step 1: Satellite Data Collection (USGS Landsat 8/9)         │\n"
        "│ 6 historical years: 2015, 2017, 2019, 2021, 2023, 2025       │\n"
        "└──────────────────────────────┬───────────────────────────────┘\n"
        "                               │\n"
        "                               ▼\n"
        "┌──────────────────────────────────────────────────────────────┐\n"
        "│ Step 2: Geospatial Preprocessing                             │\n"
        "│ • Clip to Bengaluru boundary (2,169 km²)                     │\n"
        "│ • 30-meter resolution (UTM Zone 43N metric grid)             │\n"
        "│ • Cloud masking & surface reflectance normalization          │\n"
        "└──────────────────────────────┬───────────────────────────────┘\n"
        "                               │\n"
        "                               ▼\n"
        "┌──────────────────────────────────────────────────────────────┐\n"
        "│ Step 3: Dataset Preparation                                  │\n"
        "│ • Cut large images into small 64×64 pixel patches            │\n"
        "│ • Create input sequences: [2015, 2017, 2019, 2021, 2023]     │\n"
        "│ • Holdout test target: [2025 ground truth]                   │\n"
        "└──────────────────────────────┬───────────────────────────────┘\n"
        "                               │\n"
        "                               ▼\n"
        "┌──────────────────────────────────────────────────────────────┐\n"
        "│ Step 4: ConvLSTM Deep Learning Model                         │\n"
        "│ • Learns spatial shape (CNN) + growth speed over time (LSTM) │\n"
        "│ • Generates future prediction probability for Year 2027      │\n"
        "└──────────────────────────────┬───────────────────────────────┘\n"
        "                               │\n"
        "                               ▼\n"
        "┌──────────────────────────────────────────────────────────────┐\n"
        "│ Step 5: Web Dashboard & Analysis                             │\n"
        "│ • Interactive timeline map (slider from 2015 to 2027)        │\n"
        "│ • Growth statistics & expansion reports for city planners    │\n"
        "└──────────────────────────────────────────────────────────────┘"
    )

    p_why = doc.add_paragraph()
    p_why.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_why.add_run("Why ConvLSTM?\n").bold = True
    p_why.add_run(
        "• A standard CNN only looks at an image at one point in time; it has no memory of past years.\n"
        "• A standard LSTM has memory over time, but flattens the image into a 1D list of numbers, destroying the 2D map layout.\n"
        "• ConvLSTM replaces standard multiplications with 2D convolutions inside its memory cells. This allows it to look at satellite maps "
        "and learn both WHERE buildings are and HOW FAST they spread."
    )

    doc.add_page_break()

    # ==================== 5. LITERATURE REVIEW ====================
    doc.add_heading("5. Literature Review", level=1)
    p = doc.add_paragraph()
    p.add_run("Summary of foundational research papers reviewed for this project:")

    t_lit = doc.add_table(rows=1, cols=4)
    t_lit.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_lit.columns[0].width = Inches(1.5)
    t_lit.columns[1].width = Inches(1.7)
    t_lit.columns[2].width = Inches(1.8)
    t_lit.columns[3].width = Inches(1.5)
    h = t_lit.rows[0].cells
    h[0].paragraphs[0].add_run("Author & Year").bold = True
    h[1].paragraphs[0].add_run("Paper Title").bold = True
    h[2].paragraphs[0].add_run("Method Used").bold = True
    h[3].paragraphs[0].add_run("Key Takeaway / Limitation").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    lit_data = [
        ("Shi et al. (2015)", "Convolutional LSTM Network", "Introduced ConvLSTM architecture", "Proved 2D convolutional recurrence is superior for spatiotemporal sequences."),
        ("Ramachandra et al. (2018)", "Spatiotemporal Dynamics of Urban Growth in Bengaluru", "Cellular Automata (CA) & Markov Chain", "Showed massive loss of tree cover and lakes in Bengaluru, but used manual transition rules."),
        ("Gong et al. (2020)", "Annual maps of global artificial impervious area (GAIA)", "Random Forest on Landsat data", "Mapped 30 years of past global urban growth, but lacks future prediction capability."),
        ("Zan et al. (2022)", "Urban expansion prediction based on ConvLSTM", "ConvLSTM on satellite rasters", "Proved deep learning outperforms traditional CA models in urban growth forecasting accuracy.")
    ]
    for auth, tit, meth, lim in lit_data:
        r = t_lit.add_row().cells
        r[0].paragraphs[0].add_run(auth).bold = True
        r[1].paragraphs[0].add_run(tit).italic = True
        r[2].paragraphs[0].add_run(meth)
        r[3].paragraphs[0].add_run(lim)

    # ==================== 6. DATASET DESCRIPTION ====================
    doc.add_heading("6. Data Collection / Dataset Description", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "• Study Area: Bengaluru Urban District, Karnataka (Total Area: 2,169.83 km²).\n"
        "• Boundary Source: Official FAO GAUL 2025 Level 2 boundary (GAUL Code 125532).\n"
        "• Satellite Sensor: USGS Landsat 8 and Landsat 9 (Level-2 Surface Reflectance).\n"
        "• Spatial Resolution: 30 meters per pixel, projected to UTM Zone 43N (EPSG:32643) for exact metric area calculations.\n"
        "• Selected Years: 6 biennial timesteps: 2015, 2017, 2019, 2021, 2023, and 2025 (cloud-free dry season composites).\n\n"
        "Work Completed Till Date (IA-1):\n"
        "1. Downloaded and harmonized Landsat satellite data for all 6 years.\n"
        "2. Clipped all imagery precisely to the Bengaluru district boundary.\n"
        "3. Created a common valid mask of 2.4 million pixels to remove cloud/sensor edge noise across all years.\n"
        "4. Sliced the continuous satellite rasters into clean 64×64 pixel patches for model training."
    )

    doc.add_page_break()

    # ==================== 7. GANTT CHART ====================
    doc.add_heading("7. Gantt Chart / Project Timeline", level=1)
    p = doc.add_paragraph()
    p.add_run("Project timeline adhering to the REVA University MCA Semester III Review Schedule:")

    t_gantt = doc.add_table(rows=1, cols=3)
    t_gantt.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_gantt.columns[0].width = Inches(1.5)
    t_gantt.columns[1].width = Inches(3.5)
    t_gantt.columns[2].width = Inches(1.5)
    h = t_gantt.rows[0].cells
    h[0].paragraphs[0].add_run("Month").bold = True
    h[1].paragraphs[0].add_run("Milestone / Deliverable").bold = True
    h[2].paragraphs[0].add_run("Status").bold = True
    for c in h: set_cell_background(c, "F2F2F2")

    gantt_data = [
        ("Sept 2026", "Topic Discussion & Guide Allotment (Review 1)", "Completed"),
        ("Oct 2026", "Submission of Project Title & Abstract (Review 2)", "Completed"),
        ("Oct 2026", "Literature Survey, SRS & System Analysis (Review 3)", "Completed"),
        ("Nov 2026", "Module Breakdown Presentation (Review 4)", "Completed"),
        ("Nov 2026", "Dataset Description Presentation (Review 5)", "Completed"),
        ("Nov 2026", "Minor Project – IA1: Progress Report I (CURRENT)", "Completed / Submitted"),
        ("Late Nov 2026", "Coding & ConvLSTM Model Building (Review 6)", "In Progress"),
        ("Dec 2026", "Training Loss Convergence & Initial Results (Review 7)", "Upcoming"),
        ("Dec 2026", "Model Testing & Accuracy Validation (Review 8)", "Upcoming"),
        ("Jan 2027", "Final Report Preparation & IA-2 (Review 9 & IA2)", "Upcoming"),
        ("Feb 2027", "SEE Final Project Demonstration & Viva", "Upcoming")
    ]
    for m, d, s in gantt_data:
        r = t_gantt.add_row().cells
        r[0].paragraphs[0].add_run(m).bold = True
        r[1].paragraphs[0].add_run(d)
        r[2].paragraphs[0].add_run(s)

    # ==================== 8. CONCLUSION ====================
    doc.add_heading("8. Conclusion & Immediate Next Steps", level=1)
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(
        "Current Status (IA-1 Milestone):\n"
        "All preparatory and foundational phases are successfully completed. We have acquired 10 years of satellite data (2015–2025), "
        "completed geometric and radiometric preprocessing, generated normalized 64×64 patches, and defined the ConvLSTM deep learning architecture.\n\n"
        "Immediate Next Steps (Review 6 — Nov 30, 2026):\n"
        "1. Implement the PyTorch ConvLSTM training pipeline and loss function.\n"
        "2. Train the model across 50 epochs and record the loss convergence curve.\n"
        "3. Test the trained weights on the holdout 2025 test split."
    )

    doc.add_page_break()

    # ==================== SIGNATURE PAGE ====================
    h = doc.add_heading("Guide Approval & Assessment Sheet", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(20)
    p.add_run("Project Title: ").bold = True
    p.add_run("Bengaluru Urban Growth Detection and Prediction using ConvLSTM\n\n")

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
    print("Simplified DOCX generated at:", out)

if __name__ == "__main__":
    create_simple_report()
