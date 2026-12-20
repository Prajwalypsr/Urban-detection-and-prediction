"""
URBAN SCOPE — BENGALURU
Autonomous Geospatial Urban Growth Intelligence Engine
Interactive map-first platform powered by Earth observation and ConvLSTM deep learning.
Enterprise-tier, minimal, dark-mode design for urban planners and executive stakeholders.
"""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import streamlit.components.v1 as components

# Import modular components
from data_loader import (
    ROOT_DIR,
    load_historical_stats,
    load_phase5_both_thresholds,
    load_phase5_growth_rates,
    load_phase5_spatial_quadrants,
    load_phase5_spatial_rings,
)
from timeline_map import generate_timeline_map_html
from ui_components import (
    inject_custom_css,
    render_image_safe,
    render_platform_header,
)

# ============================================================
# PAGE CONFIGURATION (Streamlined, Executive)
# ============================================================
st.set_page_config(
    page_title="Urban Scope | Bengaluru Geospatial AI",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inject luxury dark enterprise CSS
inject_custom_css()

# ============================================================
# EXECUTIVE SIDEBAR (Clean & Functional)
# ============================================================
with st.sidebar:
    st.markdown(
        """
        <div style="padding: 10px 0 16px 0; border-bottom: 1px solid rgba(255,255,255,0.08);">
            <div style="font-size: 0.72rem; font-weight: 700; color: #00F2FE; letter-spacing: 0.1em; text-transform: uppercase;">
                ENTERPRISE GEOSPATIAL AI
            </div>
            <div style="font-size: 1.35rem; font-weight: 800; color: #FFFFFF; letter-spacing: -0.02em; margin-top: 2px;">
                URBAN SCOPE
            </div>
            <div style="font-size: 0.8rem; color: #94A3B8;">v3.2 · Bengaluru Metropolitan Region</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### 🌐 District Profile")
    st.markdown(
        """
        - **Territory:** Bengaluru Urban District
        - **Total Scope:** 2,204.18 km²
        - **Spatial Res:** 30m × 30m per pixel
        - **EO Satellites:** Landsat 8/9 & Dynamic World
        - **Temporal Span:** 2015 – 2027 (12-Year Arc)
        """
    )
    st.divider()

    st.markdown("### 📑 Deliverables & Reports")
    report_pdf = ROOT_DIR / "Reports/Urban_Growth_IA1_Progress_Report.pdf"
    if report_pdf.exists():
        with open(report_pdf, "rb") as f:
            st.download_button(
                label="📥 Download IA-1 Academic Report (PDF)",
                data=f.read(),
                file_name="Urban_Growth_IA1_Progress_Report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    handover_zip = ROOT_DIR / "Urban_Growth_Project_Handover.zip"
    if handover_zip.exists():
        with open(handover_zip, "rb") as f:
            st.download_button(
                label="📦 Download Complete Handover Package",
                data=f.read(),
                file_name="Urban_Growth_Project_Handover.zip",
                mime="application/zip",
                use_container_width=True,
            )

    st.divider()
    st.caption("Developed with PyTorch, Leaflet, Rasterio & Streamlit")


# ============================================================
# TOP EXECUTIVE BRAND BAR
# ============================================================
render_platform_header(subtitle="Decadal Spatio-Temporal Earth Observation & ConvLSTM Deep Learning Sprawl Forecasting")

# ============================================================
# 3-STEP PROJECT OVERVIEW STRIP (5-Second Viewer Clarity)
# ============================================================
st.markdown(
    """
    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 14px;">
        <div style="background: #0F1523; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 10px 14px; display: flex; align-items: center; gap: 12px;">
            <div style="font-size: 1.3rem;">🛰️</div>
            <div>
                <div style="font-size: 0.7rem; font-weight: 700; color: #00F2FE; text-transform: uppercase; letter-spacing: 0.06em;">1. Earth Observation (2015–2025)</div>
                <div style="font-size: 0.8rem; color: #CBD5E1;">10 years of 30m Landsat & Dynamic World built-up footprints.</div>
            </div>
        </div>
        <div style="background: #0F1523; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 10px 14px; display: flex; align-items: center; gap: 12px;">
            <div style="font-size: 1.3rem;">🧠</div>
            <div>
                <div style="font-size: 0.7rem; font-weight: 700; color: #10B981; text-transform: uppercase; letter-spacing: 0.06em;">2. ConvLSTM AI Engine (88.3% Acc)</div>
                <div style="font-size: 0.8rem; color: #CBD5E1;">Deep neural network learns how corridors expand over space & time.</div>
            </div>
        </div>
        <div style="background: #0F1523; border: 1px solid rgba(255,255,255,0.08); border-radius: 10px; padding: 10px 14px; display: flex; align-items: center; gap: 12px;">
            <div style="font-size: 1.3rem;">🔮</div>
            <div>
                <div style="font-size: 0.7rem; font-weight: 700; color: #F59E0B; text-transform: uppercase; letter-spacing: 0.06em;">3. 2027 Sprawl Forecast (+30.7 km²)</div>
                <div style="font-size: 0.8rem; color: #CBD5E1;">Predicts next high-risk greenfield & peri-urban expansion zones.</div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# HERO SECTION: INTERACTIVE 60FPS GEOSPATIAL CANVAS
# ============================================================
timeline_html = generate_timeline_map_html(initial_year=2025.0, initial_threshold=0.35)
components.html(timeline_html, height=720, scrolling=False)

# ============================================================
# EXECUTIVE KPI DECK (4 High-Impact Strategic Indicators)
# ============================================================
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    st.metric(
        label="2025 Observed Footprint",
        value="1,066.69 km²",
        delta="+310.45 km² (+41.1% Decadal Sprawl)",
    )

with kpi2:
    st.metric(
        label="Peak Expansion Velocity",
        value="46.42 km²/yr",
        delta="+92.84 km² Added (2023–2025 Surge)",
    )

with kpi3:
    st.metric(
        label="Dominant Sprawl Engine",
        value="South-East Corridor",
        delta="31.33% of Total New Urbanization",
    )

with kpi4:
    st.metric(
        label="2027 Forecast Footprint",
        value="1,097.41 km²",
        delta="+30.72 km² Projected (θ = 0.35)",
    )

st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

# ============================================================
# STRATEGIC INTELLIGENCE DECK (Interactive Plotly Visualizations)
# ============================================================
tab_dynamics, tab_corridors, tab_governance = st.tabs([
    "📈 Decadal Expansion Dynamics & Velocities",
    "🧭 Spatial Corridor & Radial Belt Breakdown",
    "🎯 AI Forecast Scenarios & Model Reliability",
])

# ------------------------------------------------------------
# TAB 1: DECADAL EXPANSION DYNAMICS & VELOCITY
# ------------------------------------------------------------
with tab_dynamics:
    col_t1, col_t2 = st.columns([1.6, 1])

    with col_t1:
        # Load growth trajectory & intervals
        df_hist = load_historical_stats()
        
        # Build Dual-Axis Interactive Plotly Chart
        fig_dyn = make_subplots(
            rows=1, cols=1,
            specs=[[{"secondary_y": True}]],
        )

        # 1. Total Built-up Extent Line + Area Fill
        years = [2015, 2017, 2019, 2021, 2023, 2025, 2027]
        extents = [756.24, 802.01, 860.18, 904.89, 973.85, 1066.69, 1097.41]
        
        # Historical solid segment
        fig_dyn.add_trace(
            go.Scatter(
                x=years[:6],
                y=extents[:6],
                name="Observed Built-up (km²)",
                mode="lines+markers",
                line=dict(color="#00F2FE", width=3),
                marker=dict(size=8, color="#00F2FE"),
                fill="tozeroy",
                fillcolor="rgba(0, 242, 254, 0.08)",
                hovertemplate="<b>Year %{x}</b><br>Observed Built-up: %{y:.2f} km²<extra></extra>",
            ),
            secondary_y=False,
        )

        # Predicted dashed segment (2025 to 2027)
        fig_dyn.add_trace(
            go.Scatter(
                x=[2025, 2027],
                y=[1066.69, 1097.41],
                name="2027 AI Forecast",
                mode="lines+markers",
                line=dict(color="#F59E0B", width=3, dash="dot"),
                marker=dict(size=8, color="#F59E0B"),
                hovertemplate="<b>Year %{x}</b><br>Projected Built-up: %{y:.2f} km²<extra></extra>",
            ),
            secondary_y=False,
        )

        # 2. Biennial Added Sprawl Bars on Secondary Y-Axis
        intervals = ["'15-'17", "'17-'19", "'19-'21", "'21-'23", "'23-'25", "'25-'27*"]
        deltas = [45.77, 58.17, 44.71, 68.96, 92.84, 30.72]
        bar_colors = ["#38BDF8", "#38BDF8", "#64748B", "#38BDF8", "#FF3B69", "#F59E0B"]

        fig_dyn.add_trace(
            go.Bar(
                x=years,
                y=deltas,
                name="Net Sprawl Added (km²)",
                marker_color=bar_colors,
                opacity=0.65,
                width=0.9,
                hovertemplate="<b>Period %{x}</b><br>Added Sprawl: +%{y:.2f} km²<extra></extra>",
            ),
            secondary_y=True,
        )

        # Dark theme layout for Plotly
        fig_dyn.update_layout(
            title="<b>Bengaluru Decadal Urban Growth (2015–2025) & ConvLSTM Projection (2027)</b>",
            title_font=dict(color="#F8FAFC", size=15),
            paper_bgcolor="#0F1523",
            plot_bgcolor="#0F1523",
            font=dict(family="Plus Jakarta Sans", color="#94A3B8"),
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.04,
                xanchor="right",
                x=1,
                font=dict(color="#CBD5E1", size=11),
            ),
            margin=dict(l=40, r=40, t=50, b=40),
            height=380,
        )

        fig_dyn.update_xaxes(
            title_text="Observation Year",
            gridcolor="rgba(255, 255, 255, 0.05)",
            tickvals=years,
            ticktext=["2015", "2017", "2019", "2021", "2023", "2025", "2027 [AI]"],
        )
        fig_dyn.update_yaxes(
            title_text="Total Built-up Extent (km²)",
            title_font=dict(color="#00F2FE"),
            gridcolor="rgba(255, 255, 255, 0.05)",
            secondary_y=False,
            range=[600, 1200],
        )
        fig_dyn.update_yaxes(
            title_text="Biennial Added Sprawl (km²)",
            title_font=dict(color="#FF3B69"),
            showgrid=False,
            secondary_y=True,
            range=[0, 120],
        )

        st.plotly_chart(fig_dyn, use_container_width=True)

    with col_t2:
        st.markdown(
            """
            <div class="glass-card" style="height: 380px; display: flex; flex-direction: column; justify-content: space-between;">
                <div>
                    <div style="font-size: 0.75rem; font-weight: 700; color: #00F2FE; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">
                        STRATEGIC TRAJECTORY INSIGHTS
                    </div>
                    <h3 style="margin-top: 0; font-size: 1.15rem; color: #FFFFFF;">The Decadal Acceleration Cycle</h3>
                    <p style="font-size: 0.88rem; color: #94A3B8; line-height: 1.6; margin-bottom: 12px;">
                        Between 2015 and 2025, Bengaluru transformed from <b>34.31%</b> built-up coverage to <b>48.39%</b>, absorbing 
                        <b>310.45 km²</b> of former greenfield and agricultural terrain.
                    </p>
                    <div style="background: rgba(255, 255, 255, 0.03); border: 1px solid rgba(255, 255, 255, 0.06); border-radius: 8px; padding: 10px 14px; margin-bottom: 10px;">
                        <div style="display: flex; justify-content: space-between; font-size: 0.82rem; margin-bottom: 4px;">
                            <span style="color: #CBD5E1;">Pre-Pandemic Linear Trend (2015–19)</span>
                            <span style="color: #38BDF8; font-weight: 700;">25.9 km²/yr</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; font-size: 0.82rem; margin-bottom: 4px;">
                            <span style="color: #CBD5E1;">Pandemic Moderation (2019–21)</span>
                            <span style="color: #64748B; font-weight: 700;">22.4 km²/yr</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; font-size: 0.82rem;">
                            <span style="color: #CBD5E1;">Post-Pandemic Boom (2023–25)</span>
                            <span style="color: #FF3B69; font-weight: 700;">46.4 km²/yr</span>
                        </div>
                    </div>
                </div>
                <div style="font-size: 0.78rem; color: #64748B; border-top: 1px solid rgba(255,255,255,0.06); padding-top: 8px;">
                    ⚡ <b>Key Finding:</b> Post-2023 urbanization velocity accelerated by <b>+108%</b> relative to the pandemic baseline.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ------------------------------------------------------------
# TAB 2: SPATIAL CORRIDOR & RADIAL EXPANSION BELTS
# ------------------------------------------------------------
with tab_corridors:
    col_c1, col_c2 = st.columns(2)

    with col_c1:
        # Directional Quadrants Data
        quad_df = load_phase5_spatial_quadrants()
        if quad_df is not None:
            fig_quad = px.bar(
                quad_df,
                x="newly_urbanized_km2",
                y="quadrant",
                orientation="h",
                text="share_of_total_new_urbanization_pct",
                color="newly_urbanized_km2",
                color_continuous_scale=["#38BDF8", "#00F2FE", "#F59E0B", "#FF3B69"],
                title="<b>Sprawl Absorption by Directional Corridor (2015–2025)</b>",
            )
            fig_quad.update_traces(
                texttemplate="%{text:.1f}% share (%{x:.1f} km²)",
                textposition="inside",
                insidetextanchor="middle",
                marker_line_width=0,
            )
            fig_quad.update_layout(
                paper_bgcolor="#0F1523",
                plot_bgcolor="#0F1523",
                font=dict(family="Plus Jakarta Sans", color="#94A3B8"),
                coloraxis_showscale=False,
                margin=dict(l=20, r=20, t=50, b=30),
                height=350,
                xaxis_title="Newly Urbanized Terrain (km²)",
                yaxis_title="",
            )
            fig_quad.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
            fig_quad.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
            st.plotly_chart(fig_quad, use_container_width=True)

            st.caption("🏆 **South-East (SE)** absorbed 107.60 km² (Sarjapur, Electronic City, Bellandur), followed by **North-West (NW)** at 91.27 km² (Peenya, Yelahanka).")

    with col_c2:
        # Radial Concentric Rings Data
        rings_df = load_phase5_spatial_rings()
        if rings_df is not None:
            fig_ring = px.pie(
                rings_df,
                values="newly_urbanized_km2",
                names="radial_zone",
                hole=0.6,
                color="radial_zone",
                color_discrete_map={
                    "Urban Core (0-10 km)": "#64748B",
                    "Intermediate Periphery (10-20 km)": "#00F2FE",
                    "Outer Peri-Urban Fringe (>20 km)": "#F59E0B",
                },
                title="<b>Absorption Across Concentric Radial Belts</b>",
            )
            fig_ring.update_traces(
                textinfo="percent+label",
                textfont=dict(size=12, color="#FFFFFF"),
                marker=dict(line=dict(color="#0F1523", width=2)),
            )
            fig_ring.update_layout(
                paper_bgcolor="#0F1523",
                plot_bgcolor="#0F1523",
                font=dict(family="Plus Jakarta Sans", color="#94A3B8"),
                showlegend=False,
                margin=dict(l=20, r=20, t=50, b=30),
                height=350,
            )
            st.plotly_chart(fig_ring, use_container_width=True)

            st.caption("🎯 **Intermediate Belt (10–20 km)** is the metropolitan engine (54.7% of all sprawl), while the **Outer Belt (>20 km)** absorbed 40.4%.")


# ------------------------------------------------------------
# TAB 3: AI SCENARIO MODELING & MODEL GOVERNANCE
# ------------------------------------------------------------
with tab_governance:
    col_g1, col_g2 = st.columns([1.2, 1])

    with col_g1:
        st.markdown(
            """
            <div class="glass-card">
                <div style="font-size: 0.75rem; font-weight: 700; color: #F59E0B; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;">
                    SCENARIO SENSITIVITY MATRIX (2027 FORECAST)
                </div>
                <h3 style="margin-top: 0; font-size: 1.15rem; color: #FFFFFF;">Calibrated vs Conservative Frontiers</h3>
                <p style="font-size: 0.88rem; color: #94A3B8; line-height: 1.6;">
                    The ConvLSTM spatio-temporal network outputs continuous built-up likelihoods [0.0, 1.0]. 
                    Depending on municipal planning requirements, two distinct operational thresholds are deployed:
                </p>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 14px;">
                    <div style="background: rgba(0, 242, 254, 0.04); border: 1px solid rgba(0, 242, 254, 0.2); border-radius: 8px; padding: 14px;">
                        <div style="font-size: 0.72rem; color: #00F2FE; font-weight: 700; text-transform: uppercase;">Primary / Calibrated (θ = 0.35)</div>
                        <div style="font-size: 1.35rem; font-weight: 800; color: #FFFFFF; font-family: 'JetBrains Mono', monospace; margin: 4px 0;">1,097.41 km²</div>
                        <div style="font-size: 0.78rem; color: #94A3B8;"><b>+30.72 km²</b> anticipated new sprawl. Captures early peri-urban land clearing and emerging road layouts.</div>
                    </div>
                    <div style="background: rgba(245, 158, 11, 0.04); border: 1px solid rgba(245, 158, 11, 0.2); border-radius: 8px; padding: 14px;">
                        <div style="font-size: 0.72rem; color: #F59E0B; font-weight: 700; text-transform: uppercase;">Conservative (θ = 0.50)</div>
                        <div style="font-size: 1.35rem; font-weight: 800; color: #FFFFFF; font-family: 'JetBrains Mono', monospace; margin: 4px 0;">1,005.09 km²</div>
                        <div style="font-size: 0.78rem; color: #94A3B8;">Filters strictly for high-density, fully consolidated concrete structures with zero false alarms.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_g2:
        st.markdown(
            """
            <div class="glass-card">
                <div style="font-size: 0.75rem; font-weight: 700; color: #10B981; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;">
                    DEEP LEARNING MODEL GOVERNANCE
                </div>
                <h3 style="margin-top: 0; font-size: 1.15rem; color: #FFFFFF;">Holdout Benchmark Verification</h3>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 14px;">
                    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.7rem; color: #94A3B8; text-transform: uppercase;">Holdout Accuracy</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #FFFFFF; font-family: 'JetBrains Mono', monospace;">88.33%</div>
                        <div style="font-size: 0.7rem; color: #10B981;">2025 Test Benchmark</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.7rem; color: #94A3B8; text-transform: uppercase;">Model Precision</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #00F2FE; font-family: 'JetBrains Mono', monospace;">95.58%</div>
                        <div style="font-size: 0.7rem; color: #10B981;">< 4.5% False Sprawl</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.7rem; color: #94A3B8; text-transform: uppercase;">Jaccard Index (IoU)</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #FFFFFF; font-family: 'JetBrains Mono', monospace;">78.68%</div>
                        <div style="font-size: 0.7rem; color: #10B981;">Spatial Overlap</div>
                    </div>
                    <div style="background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06); border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.7rem; color: #94A3B8; text-transform: uppercase;">Test F1-Score</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: #FFFFFF; font-family: 'JetBrains Mono', monospace;">88.07%</div>
                        <div style="font-size: 0.7rem; color: #10B981;">Harmonic Mean</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ============================================================
# EXECUTIVE FOOTER
# ============================================================
st.markdown(
    """
    <div style="margin-top: 2rem; padding-top: 1.2rem; border-top: 1px solid rgba(255,255,255,0.08); display: flex; justify-content: space-between; align-items: center; font-size: 0.8rem; color: #64748B;">
        <div>URBAN SCOPE · Spatio-Temporal Earth Observation Intelligence Platform | Bengaluru Metropolitan Area</div>
        <div>PyTorch ConvLSTM · Sentinel & Landsat Multi-Spectral Analytics</div>
    </div>
    """,
    unsafe_allow_html=True,
)
