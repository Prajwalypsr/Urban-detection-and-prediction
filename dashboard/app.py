"""
URBAN SCOPE — BENGALURU
Timeline-Driven Urban Growth Detection & Prediction Experience
Map-first interactive interface powered by multi-spectral Earth observation and ConvLSTM deep learning.
"""

from pathlib import Path
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# Import modular components
from data_loader import (
    ROOT_DIR,
    load_phase5_area_statistics,
    load_phase5_both_thresholds,
    load_phase5_growth_rates,
    load_phase5_probability_distribution,
    load_phase5_spatial_quadrants,
    load_phase5_spatial_rings,
    load_phase5_threshold_sensitivity_bins,
)
from timeline_map import generate_timeline_map_html
from ui_components import (
    inject_custom_css,
    render_image_safe,
)

# ============================================================
# PAGE CONFIGURATION
# ============================================================
st.set_page_config(
    page_title="Urban Scope | Bengaluru Time Machine",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inject refined Urban Scope styling
inject_custom_css()

# ============================================================
# SIDEBAR CONTROLS & TIME-MACHINE GUIDE
# ============================================================
with st.sidebar:
    st.markdown('<div class="brand-badge">GEOSPATIAL TIME MACHINE</div>', unsafe_allow_html=True)
    st.markdown("## URBAN SCOPE")
    st.caption("BENGALURU · URBAN GROWTH DETECTION & PREDICTION")
    st.divider()

    st.markdown("### 🕹️ How to Explore")
    st.markdown(
        """
        - **Drag Backward:** Explore Bengaluru's historical urban expansion from 2015 to 2025.
        - **Drag Forward:** Watch the ConvLSTM predicted future through 2027.
        - **Click ▶ Play:** Watch an automated 60fps growth timelapse of the metropolis.
        - **Corridor Zoom:** Quickly focus on Whitefield, Electronic City, or the Airport Corridor.
        - **Scenarios:** Toggle between Calibrated (0.35) and Conservative (0.50) forecast thresholds directly in the map HUD.
        """
    )
    st.divider()

    st.markdown("### District Specifications")
    st.markdown("- **Study Area:** 2,204.18 km²")
    st.markdown("- **Resolution:** 30m × 30m (Landsat)")
    st.markdown("- **CRS:** EPSG:32643 (UTM 43N)")
    st.markdown("- **Valid Grid:** 2,449,086 px (100% cloud-free)")
    st.divider()

    with st.expander("ℹ️ About the ConvLSTM Model"):
        st.markdown(
            """
            **Spatio-Temporal Deep Learning**
            - **Architecture:** PyTorch ConvLSTM (43,937 trainable parameters).
            - **Input Sequence:** 2 consecutive bi-annual Landsat composites (6 multi-spectral bands at 30m).
            - **Target:** Next-epoch binary built-up footprint.
            
            **Holdout Benchmark (2025 Test Set):**
            - **Accuracy:** 88.33%
            - **Precision:** 95.58% (Spurious false sprawl < 4.5%)
            - **Recall:** 81.65%
            - **F1-Score:** 88.07%
            - **IoU (Jaccard):** 78.68%
            
            *High precision ensures the model rarely hallucinates false urban expansion into rural green space.*
            """
        )

    st.caption("Urban Scope v3.0 · Time Machine Edition")


# ============================================================
# MAIN INTERFACE: MAP-FIRST HERO SECTION
# ============================================================
st.markdown('<div class="brand-badge">BENGALURU METROPOLITAN AREA · 2015 – 2027</div>', unsafe_allow_html=True)
st.markdown('<h1 class="product-title" style="margin-bottom: 2px;">URBAN SCOPE</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="product-subtitle" style="margin-bottom: 8px;">'
    'Continuous interactive time machine for Bengaluru\'s urban transformation. '
    'Drag the timeline handle to journey between satellite Earth observations (2015–2025) and ConvLSTM deep learning forecasts (2027).'
    '</p>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="background: #FFFFFF; border: 1px solid #D5DBD3; border-left: 4px solid #1F3A2B; border-radius: 6px; padding: 10px 16px; margin-bottom: 14px; font-size: 0.88rem; color: #212529; line-height: 1.5;">
        <b>💡 What is actually changing when you drag?</b><br/>
        • <b style="color: #C0392B;">Red (🟥)</b> is the physical concrete footprint of Bengaluru (buildings, roads, layouts).<br/>
        • <b>The Background</b> is natural farmland, trees, parks, and lakes.<br/>
        • <b>When you drag forward (2015 → 2025):</b> You are watching the red city physically expand outward as farmland was converted to concrete (+310 km² added over the decade).<br/>
        • <b>Beyond 2025 (<span style="color: #D97706;">🟧 Amber</span>):</b> Shows where the ConvLSTM AI predicts the city will expand next by 2027!
    </div>
    """,
    unsafe_allow_html=True,
)

# Render Full-Screen Interactive 60fps Leaflet Time Machine Map
timeline_html = generate_timeline_map_html(initial_year=2025.0, initial_threshold=0.35)
components.html(timeline_html, height=750, scrolling=False)

# ============================================================
# COMPACT SUMMARY METRICS TRAY
# ============================================================
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.metric("2015 Baseline Extent", "756.24 km²", "34.31% of District")
with c2:
    st.metric("2025 Observed Extent", "1,066.69 km²", "48.39% of District")
with c3:
    st.metric("10-Year Net Sprawl", "+310.45 km²", "+41.05% Decadal Growth")
with c4:
    st.metric("2027 Projected Extent", "1,097.41 km²", "+30.72 km² (θ = 0.35)")
with c5:
    st.metric("Model Benchmark (IoU)", "78.68%", "88.07% Test F1-Score")

st.divider()

# ============================================================
# COMPACT EXPANDABLE ANALYTICAL PANELS
# ============================================================
tab_analytics, tab_corridors, tab_future = st.tabs([
    "📈 Decadal Trajectory & Rate Analysis (2015–2025)",
    "🧭 Directional Corridors & Radial Expansion Belts",
    "🔮 2027 Future Prediction & Uncertainty Frontier",
])

with tab_analytics:
    col_a1, col_a2 = st.columns([1.2, 1])
    with col_a1:
        st.subheader("Historical Urban Expansion Trajectory")
        render_image_safe(
            "outputs/phase5/figures/urban_growth_trajectory.png",
            caption="Bengaluru Urban Growth Trajectory (2015–2025 Observed vs 2027 Forecast)",
        )
    with col_a2:
        st.subheader("Biennial Growth Velocities & CAGR")
        render_image_safe(
            "outputs/phase5/figures/interval_growth_comparison.png",
            caption="Biennial Growth Rates (km² and %) Across Consecutive Observation Epochs",
        )
        st.info(
            "💡 **Key Growth Finding:** While growth moderated during 2019–2021 (2.57% CAGR) during the global pandemic, "
            "it experienced an unprecedented post-pandemic resurgence between 2023 and 2025, recording **46.42 km²/year** of new built-up land conversion."
        )

with tab_corridors:
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.subheader("Directional Quadrants (NE, NW, SE, SW)")
        render_image_safe(
            "outputs/phase5/figures/directional_growth_comparison_quadrants.png",
            caption="Urban Footprint Expansion Across Directional Quadrants",
        )
        st.caption(
            "🏆 **South-East (SE) Corridor** (Sarjapur, Electronic City, Bellandur) absorbed **31.33% of all new sprawl** (107.60 km²), "
            "followed by **North-West (NW)** at 26.57% (91.27 km²)."
        )
    with col_c2:
        st.subheader("Concentric Radial Belts (0–10, 10–20, >20 km)")
        render_image_safe(
            "outputs/phase5/figures/newly_urbanized_spatial_map_2015_2025.png",
            caption="Radial Distribution of Newly Urbanized Land",
        )
        st.caption(
            "🎯 **Intermediate Periphery (10–20 km)** is the metropolitan engine, absorbing **54.70% of all new urbanization** (+175.26 km²), "
            "while the **Outer Periphery (>20 km)** doubled in size (+98.13%)."
        )

with tab_future:
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        st.subheader("Continuous Prediction Probability Surface (2027)")
        render_image_safe(
            "outputs/phase5/figures/future_urban_probability_2027_map.png",
            caption="Continuous ConvLSTM Prediction Scores [0.0 = Non-Urban, 1.0 = Built-up]",
        )
    with col_f2:
        st.subheader("Decision Uncertainty Frontier (92.32 km²)")
        render_image_safe(
            "outputs/phase5/figures/threshold_sensitive_pixels_map.png",
            caption="Spatial Map of the 92.32 km² Boundary Zone (0.35 ≤ P < 0.50)",
        )
        st.warning(
            "⚠️ **The 92.32 km² Threshold-Sensitive Zone:** Between threshold 0.35 and 0.50, exactly 102,579 pixels change classification. "
            "These pixels lie along the active peri-urban fringe where construction clearing has begun but concrete density is still emerging."
        )

# Footer
st.divider()
st.caption("URBAN SCOPE · Bengaluru Urban Growth Detection and Prediction System | Built with Streamlit, PyTorch, Rasterio & Leaflet")
