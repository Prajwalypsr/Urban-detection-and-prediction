"""
UI Components and Styling for URBAN SCOPE: Bengaluru Urban Growth Platform
Implements the refined, minimal, map-oriented geospatial product theme.
"""

from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


def inject_custom_css():
    """Inject Urban Scope product styling."""
    st.markdown(
        """
        <style>
        :root {
            color-scheme: light;
            --bg-canvas: #F7F7F5;
            --bg-surface: #FFFFFF;
            --bg-sidebar: #EFEFEA;
            --text-main: #212529;
            --text-muted: #5C675E;
            --brand-forest: #1F3A2B;
            --brand-sage: #4A6B56;
            --brand-sage-light: #E8EFEA;
            --border-subtle: #E2E4DE;
            --accent-crimson: #C0392B;
            --accent-amber: #D97706;
        }
        
        html, body, [data-testid="stAppViewContainer"], .stApp {
            background-color: var(--bg-canvas) !important;
            color: var(--text-main) !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        }
        
        [data-testid="stHeader"] {
            background: rgba(247, 247, 245, 0.95) !important;
            border-bottom: 1px solid var(--border-subtle);
        }
        
        [data-testid="stSidebar"] {
            background-color: var(--bg-sidebar) !important;
            border-right: 1px solid var(--border-subtle);
        }
        
        [data-testid="stSidebar"] * {
            color: var(--text-main);
        }
        
        [data-testid="stMain"] .block-container {
            padding-top: 1.6rem;
            padding-bottom: 3.5rem;
            max-width: 1440px;
        }
        
        /* Titles & Headings */
        h1, h2, h3, h4, h5 {
            color: var(--brand-forest) !important;
            letter-spacing: -0.025em;
            font-weight: 700;
        }
        
        p, label, li, [data-testid="stMarkdownContainer"] {
            color: var(--text-main);
            line-height: 1.55;
        }
        
        /* Product Hero Header */
        .brand-badge {
            display: inline-block;
            background: var(--brand-sage-light);
            color: var(--brand-forest);
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            padding: 3px 9px;
            border-radius: 4px;
            margin-bottom: 0.4rem;
        }
        
        .product-title {
            font-size: 2.15rem;
            font-weight: 800;
            color: var(--brand-forest);
            letter-spacing: -0.035em;
            margin-top: 0;
            margin-bottom: 0.25rem;
            line-height: 1.2;
        }
        
        .product-subtitle {
            font-size: 1.02rem;
            color: var(--text-muted);
            margin-bottom: 1.4rem;
            line-height: 1.5;
            font-weight: 400;
        }
        
        /* Product Cards */
        .product-card {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            padding: 18px 22px;
            margin-bottom: 1.2rem;
            box-shadow: 0 1px 3px rgba(0,0,0,0.02);
        }
        
        /* Metric cards */
        [data-testid="stMetric"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            padding: 13px 16px;
            box-shadow: 0 1px 2px rgba(0,0,0,0.02);
        }
        [data-testid="stMetricLabel"] {
            color: var(--text-muted) !important;
            font-size: 0.78rem !important;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        [data-testid="stMetricValue"] {
            color: var(--brand-forest) !important;
            font-size: 1.65rem !important;
            font-weight: 750;
        }
        [data-testid="stMetricDelta"] {
            font-size: 0.8rem !important;
        }
        
        /* Tables and DataFrames */
        [data-testid="stDataFrame"], [data-testid="stTable"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            overflow: hidden;
        }
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 10px;
            border-bottom: 2px solid var(--border-subtle);
            padding-bottom: 1px;
        }
        .stTabs [data-baseweb="tab"] {
            color: var(--text-muted);
            padding: 8px 16px;
            font-weight: 550;
            border-radius: 6px 6px 0 0;
            font-size: 0.92rem;
        }
        .stTabs [aria-selected="true"] {
            color: var(--brand-forest) !important;
            font-weight: 700 !important;
            border-bottom: 3px solid var(--brand-forest) !important;
            background: transparent !important;
        }
        
        /* Expanders */
        div[data-testid="stExpander"] {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            margin-top: 0.6rem;
            margin-bottom: 0.6rem;
        }
        
        /* Explanatory Callouts */
        .guide-box {
            background: var(--brand-sage-light);
            border-left: 4px solid var(--brand-sage);
            border-radius: 0 6px 6px 0;
            padding: 12px 16px;
            margin: 1rem 0;
            color: #27382B;
            font-size: 0.93rem;
            line-height: 1.55;
        }
        
        /* Prediction Warning Banner */
        .prediction-badge {
            background: #FFF9ED;
            border: 1px solid #F1D49B;
            border-left: 4px solid #D97706;
            border-radius: 6px;
            padding: 10px 16px;
            margin: 1rem 0;
            color: #854D0E;
            font-size: 0.92rem;
            font-weight: 500;
        }
        
        hr {
            border-color: var(--border-subtle) !important;
            margin: 1.4rem 0;
        }
        
        img {
            border-radius: 6px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_product_header(title, subtitle=None, category=None):
    """Render standardized product page header."""
    if category:
        st.markdown(f'<div class="brand-badge">{category}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="product-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="product-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def render_guide_box(text, icon="ℹ️"):
    """Render concise, non-intrusive guide callout."""
    st.markdown(
        f"""
        <div class="guide-box">
            <b>{icon} Key Context:</b> {text}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_prediction_badge():
    """Display prominent prediction notice badge."""
    st.markdown(
        """
        <div class="prediction-badge">
            ⚠️ <b>2027 MODEL PREDICTION — NOT OBSERVED GROUND TRUTH</b><br/>
            <span style="font-size: 0.86rem; font-weight: normal; color: #78350F;">
                Values and maps for 2027 are generated by the ConvLSTM deep neural network extrapolating 
                historical spatio-temporal trends. They indicate projected likelihoods, not measured historical facts.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_image_safe(image_rel_path, caption="", use_container_width=True):
    """Display image safely, showing informative fallback if missing."""
    full_path = ROOT_DIR / image_rel_path
    if full_path.exists():
        st.image(str(full_path), caption=caption, use_container_width=use_container_width)
        return True
    else:
        st.warning(f"Geospatial visual not found: `{image_rel_path}`.")
        return False
