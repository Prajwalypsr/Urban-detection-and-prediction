"""
Data Loader Module for Bengaluru Urban Growth Research Dashboard
Provides cached, resilient access to all Phase 1-5 CSVs, JSONs, reports, and geojson files.
"""

import json
from pathlib import Path
import pandas as pd
import streamlit as st

# Root directory of the project
ROOT_DIR = Path(__file__).resolve().parent.parent


@st.cache_data
def load_boundary_geojson():
    """Load Bengaluru District boundary GeoJSON."""
    path = ROOT_DIR / "data/raw/bengaluru_boundary.geojson"
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


@st.cache_data
def load_historical_stats():
    """Standard historical urban statistics for 2015-2025."""
    return pd.DataFrame([
        {"year": 2015, "urban_pixels": 840268, "urban_pct": 34.31, "area_km2": 756.24},
        {"year": 2017, "urban_pixels": 891119, "urban_pct": 36.39, "area_km2": 802.01},
        {"year": 2019, "urban_pixels": 955756, "urban_pct": 39.03, "area_km2": 860.18},
        {"year": 2021, "urban_pixels": 1005437, "urban_pct": 41.05, "area_km2": 904.89},
        {"year": 2023, "urban_pixels": 1082058, "urban_pct": 44.18, "area_km2": 973.85},
        {"year": 2025, "urban_pixels": 1185210, "urban_pct": 48.39, "area_km2": 1066.69},
    ])


@st.cache_data
def load_normalization_stats():
    """Phase 2 per-band z-score normalization statistics."""
    path = ROOT_DIR / "outputs/phase2/normalization_statistics.json"
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


@st.cache_data
def load_training_history():
    """Phase 3 ConvLSTM training history curves."""
    path = ROOT_DIR / "outputs/phase3/models/training_history.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_evaluation_report():
    """Phase 3 independent test set evaluation report."""
    path = ROOT_DIR / "outputs/phase3/evaluation/evaluation_report.json"
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


@st.cache_data
def load_prediction_report(threshold=0.35):
    """Phase 4 prediction report for the given threshold."""
    subfolder = "phase4_threshold035" if threshold == 0.35 else "phase4"
    path = ROOT_DIR / f"outputs/{subfolder}/prediction_report.json"
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


@st.cache_data
def load_growth_statistics(threshold=0.35):
    """Phase 4 urban growth statistics for the given threshold."""
    subfolder = "phase4_threshold035" if threshold == 0.35 else "phase4"
    path = ROOT_DIR / f"outputs/{subfolder}/urban_growth_statistics.csv"
    if path.exists():
        try:
            df = pd.read_csv(path)
            return dict(zip(df["metric"], df["value"]))
        except Exception:
            return None
    return None


@st.cache_data
def load_threshold_sensitivity():
    """Phase 4 sigmoid threshold sensitivity analysis."""
    path = ROOT_DIR / "outputs/phase4/threshold_sensitivity.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_area_statistics():
    """Phase 5.1 urban area statistics (primary presentation at threshold 0.35)."""
    p1 = ROOT_DIR / "outputs/phase5/statistics/urban_area_statistics.csv"
    p2 = ROOT_DIR / "outputs/phase5/urban_area_statistics.csv"
    target = p1 if p1.exists() else p2
    if target.exists():
        try:
            return pd.read_csv(target)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_both_thresholds():
    """Phase 5.1 comparison of both forecast thresholds (0.35 and 0.50)."""
    path = ROOT_DIR / "outputs/phase5/statistics/urban_area_statistics_both_thresholds.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_growth_rates():
    """Phase 5.2 urban expansion rates, interval deltas, and CAGR."""
    path = ROOT_DIR / "outputs/phase5/analysis/urban_growth_rates.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_transition_matrices():
    """Phase 5.3 historical and predicted pixel transition matrices."""
    path = ROOT_DIR / "outputs/phase5/analysis/urban_transition_matrices.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_scenario_transitions():
    """Phase 5.3 comparison of 2025->2027 forecast transitions across thresholds."""
    path = ROOT_DIR / "outputs/phase5/analysis/forecast_scenario_transition_comparison.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_spatial_quadrants():
    """Phase 5.4 directional quadrant growth distribution (NE, NW, SE, SW)."""
    path = ROOT_DIR / "outputs/phase5/analysis/spatial_quadrant_growth_analysis.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_spatial_rings():
    """Phase 5.4 concentric radial zone growth distribution (0-10km, 10-20km, >20km)."""
    path = ROOT_DIR / "outputs/phase5/analysis/spatial_concentric_ring_analysis.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_threshold_sensitivity_bins():
    """Phase 5.5 three decision uncertainty intervals."""
    path = ROOT_DIR / "outputs/phase5/analysis/threshold_sensitivity_bins.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_phase5_probability_distribution():
    """Phase 5.5 decile distribution of continuous 2027 probability surface."""
    path = ROOT_DIR / "outputs/phase5/analysis/prediction_probability_distribution.csv"
    if path.exists():
        try:
            return pd.read_csv(path)
        except Exception:
            return None
    return None


@st.cache_data
def load_project_synthesis_report():
    """Phase 5.6 comprehensive research report and academic synthesis."""
    path = ROOT_DIR / "outputs/phase5/reports/project_findings_and_interpretation.md"
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return None
    return None

