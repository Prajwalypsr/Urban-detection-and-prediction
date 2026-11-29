"""
UI Components and Styling for URBAN SCOPE: Bengaluru Geospatial AI Platform
Implements a sleek, modern, enterprise-tier dark theme inspired by Palantir,
Mapbox, and Kepler.gl for high-impact spatial intelligence.
"""

from pathlib import Path
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent


def inject_custom_css():
    """Inject luxury enterprise dark theme and glassmorphism styling."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

        :root {
            color-scheme: dark;
            --bg-canvas: #080B11;
            --bg-surface: #0F1523;
            --bg-surface-elevated: #151D2F;
            --bg-glass: rgba(15, 21, 35, 0.72);
            --border-subtle: rgba(255, 255, 255, 0.08);
            --border-glow: rgba(0, 242, 254, 0.25);
            
            --text-primary: #F8FAFC;
            --text-secondary: #94A3B8;
            --text-muted: #64748B;
            
            --accent-cyan: #00F2FE;
            --accent-teal: #38BDF8;
            --accent-coral: #FF3B69;
            --accent-amber: #F59E0B;
            --accent-emerald: #10B981;
        }

        /* Base Application Styles */
        html, body, [data-testid="stAppViewContainer"], .stApp {
            background-color: var(--bg-canvas) !important;
            color: var(--text-primary) !important;
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
            -webkit-font-smoothing: antialiased;
        }

        /* Clean Streamlit Header */
        [data-testid="stHeader"] {
            background: rgba(8, 11, 17, 0.85) !important;
            backdrop-filter: blur(12px) !important;
            border-bottom: 1px solid var(--border-subtle);
        }

        /* Sidebar Styling */
        [data-testid="stSidebar"] {
            background-color: #0B0F19 !important;
            border-right: 1px solid var(--border-subtle) !important;
        }
        [data-testid="stSidebar"] * {
            color: var(--text-secondary);
        }
        [data-testid="stSidebar"] h1, 
        [data-testid="stSidebar"] h2, 
        [data-testid="stSidebar"] h3 {
            color: var(--text-primary) !important;
            font-weight: 700;
        }

        /* Main Container Padding */
        [data-testid="stMain"] .block-container {
            padding-top: 1.2rem;
            padding-bottom: 3rem;
            max-width: 1440px;
        }

        /* Typography */
        h1, h2, h3, h4, h5, h6 {
            color: var(--text-primary) !important;
            letter-spacing: -0.025em;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-weight: 700;
        }

        p, span, label, li {
            color: var(--text-secondary);
            font-size: 0.92rem;
            line-height: 1.6;
        }

        /* Code & Monospace Elements */
        code, .mono {
            font-family: 'JetBrains Mono', monospace !important;
        }

        /* Custom Top Bar */
        .platform-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 8px 0 16px 0;
            border-bottom: 1px solid var(--border-subtle);
            margin-bottom: 18px;
        }
        .platform-brand {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .platform-title {
            font-size: 1.6rem;
            font-weight: 800;
            color: #FFFFFF !important;
            letter-spacing: -0.03em;
            margin: 0;
            line-height: 1.2;
        }
        .platform-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(0, 242, 254, 0.08);
            border: 1px solid rgba(0, 242, 254, 0.25);
            color: var(--accent-cyan);
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 4px 10px;
            border-radius: 9999px;
        }
        .platform-status-dot {
            width: 7px;
            height: 7px;
            background-color: var(--accent-cyan);
            border-radius: 50%;
            box-shadow: 0 0 8px var(--accent-cyan);
            animation: pulse-dot 2s infinite;
        }
        @keyframes pulse-dot {
            0% { opacity: 0.4; transform: scale(0.9); }
            50% { opacity: 1; transform: scale(1.2); }
            100% { opacity: 0.4; transform: scale(0.9); }
        }

        /* Glassmorphism Cards */
        .glass-card {
            background: var(--bg-surface);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 20px 24px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
            margin-bottom: 1rem;
            transition: border-color 0.2s ease, transform 0.2s ease;
        }
        .glass-card:hover {
            border-color: rgba(255, 255, 255, 0.15);
        }

        /* Metric Cards */
        [data-testid="stMetric"] {
            background: var(--bg-surface) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 10px !important;
            padding: 16px 20px !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2) !important;
            transition: all 0.2s ease !important;
        }
        [data-testid="stMetric"]:hover {
            border-color: rgba(0, 242, 254, 0.3) !important;
            transform: translateY(-2px);
        }
        [data-testid="stMetricLabel"] {
            color: var(--text-muted) !important;
            font-size: 0.75rem !important;
            font-weight: 600 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.08em !important;
        }
        [data-testid="stMetricValue"] {
            color: #FFFFFF !important;
            font-size: 1.75rem !important;
            font-weight: 800 !important;
            font-family: 'JetBrains Mono', monospace !important;
            letter-spacing: -0.02em !important;
            margin-top: 4px !important;
        }
        [data-testid="stMetricDelta"] {
            font-size: 0.8rem !important;
            font-weight: 600 !important;
        }

        /* Modern Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            border-bottom: 1px solid var(--border-subtle);
            padding-bottom: 2px;
            background: transparent;
        }
        .stTabs [data-baseweb="tab"] {
            color: var(--text-muted) !important;
            padding: 10px 18px !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            border-radius: 6px 6px 0 0 !important;
            border: none !important;
            background: transparent !important;
            transition: all 0.2s ease;
        }
        .stTabs [data-baseweb="tab"]:hover {
            color: var(--text-secondary) !important;
            background: rgba(255, 255, 255, 0.03) !important;
        }
        .stTabs [aria-selected="true"] {
            color: var(--accent-cyan) !important;
            font-weight: 700 !important;
            border-bottom: 2px solid var(--accent-cyan) !important;
            background: rgba(0, 242, 254, 0.04) !important;
        }

        /* Inputs & Select Boxes */
        div[data-baseweb="select"] > div {
            background-color: var(--bg-surface) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
            color: var(--text-primary) !important;
        }
        div[data-baseweb="select"] * {
            color: var(--text-primary) !important;
        }

        /* Horizontal Rules */
        hr {
            border-color: var(--border-subtle) !important;
            margin: 1.5rem 0 !important;
        }

        /* Buttons */
        .stButton > button {
            background: var(--bg-surface-elevated) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            padding: 8px 16px !important;
            transition: all 0.2s ease !important;
        }
        .stButton > button:hover {
            border-color: var(--accent-cyan) !important;
            color: var(--accent-cyan) !important;
            box-shadow: 0 0 12px rgba(0, 242, 254, 0.2) !important;
        }

        /* Streamlit Alert/Info/Warning Overrides */
        div[data-testid="stAlert"] {
            background: var(--bg-surface) !important;
            border: 1px solid var(--border-subtle) !important;
            border-left: 3px solid var(--accent-cyan) !important;
            border-radius: 8px !important;
            color: var(--text-secondary) !important;
        }

        /* Expanders */
        div[data-testid="stExpander"] {
            background: var(--bg-surface) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
            overflow: hidden;
        }
        div[data-testid="stExpander"] summary {
            font-weight: 600 !important;
            color: var(--text-primary) !important;
            font-size: 0.9rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_platform_header(subtitle="Autonomous Earth Observation & Spatio-Temporal AI Platform"):
    """Render executive top-level platform branding."""
    st.markdown(
        f"""
        <div class="platform-header">
            <div class="platform-brand">
                <div>
                    <h1 class="platform-title">URBAN SCOPE <span style="font-weight: 300; opacity: 0.5;">|</span> BENGALURU</h1>
                    <div style="font-size: 0.85rem; color: #94A3B8; margin-top: 2px;">{subtitle}</div>
                </div>
            </div>
            <div style="display: flex; align-items: center; gap: 10px;">
                <div class="platform-pill">
                    <span class="platform-status-dot"></span>
                    <span>CONVLSTM AI ACTIVE</span>
                </div>
                <div class="platform-pill" style="border-color: rgba(255,255,255,0.1); color: #94A3B8; background: rgba(255,255,255,0.03);">
                    <span>2015 – 2027</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_image_safe(image_rel_path, caption="", use_container_width=True):
    """Safely render an image with modern subtle border."""
    p = ROOT_DIR / image_rel_path
    if p.exists():
        st.image(str(p), caption=caption, use_container_width=use_container_width)
    else:
        st.markdown(
            f"""
            <div style="padding: 24px; text-align: center; border: 1px dashed var(--border-subtle); border-radius: 8px; color: var(--text-muted);">
                Visualization unavailable: <code>{image_rel_path}</code>
            </div>
            """,
            unsafe_allow_html=True,
        )
