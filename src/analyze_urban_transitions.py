#!/usr/bin/env python3
"""
Phase 5 - Step 5.3: Historical vs Predicted Comparison and Transition Analysis.

Performs pixel-level spatio-temporal transition analysis across:
  - Consecutive historical intervals (2015->2017, 2017->2019, 2019->2021, 2021->2023, 2023->2025)
  - Full 10-year decadal historical transition (2015->2025)
  - 2025 observed -> 2027 forecast under Calibrated Threshold 0.35
  - 2025 observed -> 2027 forecast under Standard Threshold 0.50

Calculates 2x2 transition matrices:
  - Non-urban -> Non-urban (Persistent Non-urban)
  - Non-urban -> Urban     (Newly Urbanized Expansion)
  - Urban -> Non-urban     (Urban-to-Nonurban Transition)
  - Urban -> Urban         (Persistent Urban Core)

Generates:
  - outputs/phase5/analysis/urban_transition_matrices.csv
  - outputs/phase5/analysis/forecast_scenario_transition_comparison.csv
  - outputs/phase5/reports/urban_transitions_report.json
  - outputs/phase5/reports/urban_transitions_summary.txt
  - outputs/phase5/figures/urban_transitions_2025_2027_threshold035.png
  - outputs/phase5/figures/urban_transitions_2025_2027_threshold050.png
  - outputs/phase5/figures/forecast_scenario_comparison_transitions.png
  - outputs/phase5/figures/historical_transitions_decadal_2015_2025.png
"""

import argparse
import csv
import json
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import CRS

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]
NODATA_HISTORICAL = -9999.0
NODATA_FORECAST = 255.0


def parse_args():
    parser = argparse.ArgumentParser(
        description="Phase 5.3 - Historical vs Predicted Transition Analysis"
    )
    parser.add_argument(
        "--labels-dir",
        default="data/labels",
        help="Folder containing Bengaluru_Urban_{year}.tif rasters.",
    )
    parser.add_argument(
        "--valid-mask",
        default="outputs/phase2/common_temporal_validity_mask.tif",
        help="Phase 2 common temporal validity mask.",
    )
    parser.add_argument(
        "--forecast-035",
        default="outputs/phase4_threshold035/future_urban_mask.tif",
        help="Calibrated 2027 forecast raster (threshold 0.35).",
    )
    parser.add_argument(
        "--forecast-050",
        default="outputs/phase4/future_urban_mask.tif",
        help="Standard 2027 forecast raster (threshold 0.50).",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/phase5",
        help="Base Phase 5 output folder.",
    )
    return parser.parse_args()


def verify_grid_compat(ref_src, cand_src, desc):
    """Ensure candidate raster matches reference spatial grid."""
    checks = {
        "width": ref_src.width == cand_src.width,
        "height": ref_src.height == cand_src.height,
        "crs": ref_src.crs == cand_src.crs,
        "transform": ref_src.transform == cand_src.transform,
    }
    failed = [k for k, v in checks.items() if not v]
    if failed:
        raise ValueError(f"Grid mismatch for {desc}: {', '.join(failed)}")


def compute_transition_matrix(mask_t1, mask_t2, common_valid, px_km2, period_name, period_type, t1_year, t2_year, thresh_label):
    """
    Compute 2x2 transition matrix on valid footprint.
    Matrix Row = t1 (Initial), Column = t2 (Final).
    Class mapping:
      0: Non-urban -> Non-urban (Persistent Non-urban)
      1: Non-urban -> Urban     (Newly Urbanized)
      2: Urban -> Non-urban     (Urban to Non-urban)
      3: Urban -> Urban         (Persistent Urban)
    """
    total_valid = int(common_valid.sum())

    # Extract 1D arrays on common footprint
    t1 = mask_t1[common_valid].astype(bool)
    t2 = mask_t2[common_valid].astype(bool)

    nu_to_nu = int(np.count_nonzero(~t1 & ~t2))
    nu_to_u = int(np.count_nonzero(~t1 & t2))
    u_to_nu = int(np.count_nonzero(t1 & ~t2))
    u_to_u = int(np.count_nonzero(t1 & t2))

    sum_check = nu_to_nu + nu_to_u + u_to_nu + u_to_u
    if sum_check != total_valid:
        raise ValueError(f"Transition sum {sum_check} != valid footprint {total_valid}")

    t1_urban_total = u_to_u + u_to_nu
    t2_urban_total = u_to_u + nu_to_u
    net_urban_px = t2_urban_total - t1_urban_total
    net_urban_km2 = net_urban_px * px_km2

    return {
        "period": period_name,
        "period_type": period_type,
        "start_year": t1_year,
        "end_year": t2_year,
        "threshold": thresh_label,
        "valid_pixels": total_valid,
        "valid_area_km2": round(total_valid * px_km2, 4),
        "persistent_non_urban_pixels": nu_to_nu,
        "persistent_non_urban_km2": round(nu_to_nu * px_km2, 4),
        "persistent_non_urban_pct": round((nu_to_nu / total_valid) * 100.0, 4),
        "newly_urbanized_pixels": nu_to_u,
        "newly_urbanized_km2": round(nu_to_u * px_km2, 4),
        "newly_urbanized_pct": round((nu_to_u / total_valid) * 100.0, 4),
        "urban_to_non_urban_pixels": u_to_nu,
        "urban_to_non_urban_km2": round(u_to_nu * px_km2, 4),
        "urban_to_non_urban_pct": round((u_to_nu / total_valid) * 100.0, 4),
        "persistent_urban_pixels": u_to_u,
        "persistent_urban_km2": round(u_to_u * px_km2, 4),
        "persistent_urban_pct": round((u_to_u / total_valid) * 100.0, 4),
        "start_year_urban_pixels": t1_urban_total,
        "start_year_urban_km2": round(t1_urban_total * px_km2, 4),
        "end_year_urban_pixels": t2_urban_total,
        "end_year_urban_km2": round(t2_urban_total * px_km2, 4),
        "net_urban_change_pixels": net_urban_px,
        "net_urban_change_km2": round(net_urban_km2, 4),
    }


def create_transition_raster(mask_t1, mask_t2, common_valid):
    """
    Create a 2D classified transition raster:
      0: Background / NoData (outside common valid)
      1: Persistent Non-urban (~t1 & ~t2)
      2: Persistent Urban     ( t1 &  t2)
      3: Newly Urbanized      (~t1 &  t2)
      4: Urban to Non-urban   ( t1 & ~t2)
    """
    out = np.zeros(mask_t1.shape, dtype=np.uint8)
    t1 = mask_t1.astype(bool)
    t2 = mask_t2.astype(bool)

    out[common_valid & (~t1 & ~t2)] = 1
    out[common_valid & (t1 & t2)] = 2
    out[common_valid & (~t1 & t2)] = 3
    out[common_valid & (t1 & ~t2)] = 4
    return out


def plot_transition_map(trans_grid, title, subtitle, status_note, out_path, stats):
    """Render and save publication-quality spatial transition map."""
    fig, ax = plt.subplots(figsize=(10, 11), facecolor="#F5F4EF")
    ax.set_facecolor("#F5F4EF")

    # Colormap: 0=NoData, 1=Persistent Non-urban, 2=Persistent Urban, 3=Newly Urbanized, 4=Urban-to-Nonurban
    cmap = mcolors.ListedColormap(["#F5F4EF", "#E2E5DE", "#2563EB", "#DC2626", "#D97706"])
    bounds = [-0.5, 0.5, 1.5, 2.5, 3.5, 4.5]
    norm = mcolors.BoundaryNorm(bounds, cmap.N)

    im = ax.imshow(trans_grid, cmap=cmap, norm=norm, interpolation="nearest")
    ax.set_title(f"{title}\n{subtitle}", fontsize=13, fontweight="bold", color="#27332D", pad=12)
    ax.axis("off")

    # Legend patches with km²
    p_nu = mpatches.Patch(color="#E2E5DE", label=f"Persistent Non-urban: {stats['persistent_non_urban_km2']:,.1f} km² ({stats['persistent_non_urban_pct']:.1f}%)")
    p_u = mpatches.Patch(color="#2563EB", label=f"Persistent Urban Core: {stats['persistent_urban_km2']:,.1f} km² ({stats['persistent_urban_pct']:.1f}%)")
    p_new = mpatches.Patch(color="#DC2626", label=f"Newly Urbanized Expansion: {stats['newly_urbanized_km2']:,.1f} km² ({stats['newly_urbanized_pct']:.1f}%)")
    p_rev = mpatches.Patch(color="#D97706", label=f"Urban to Non-urban: {stats['urban_to_non_urban_km2']:,.1f} km² ({stats['urban_to_non_urban_pct']:.1f}%)")

    legend = ax.legend(
        handles=[p_nu, p_u, p_new, p_rev],
        loc="lower left",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#E2E3DC",
        fontsize=9.5,
        title="Spatial Transition Classes",
        title_fontsize=10.5,
    )
    legend.get_title().set_fontweight("bold")

    # Bottom status note
    fig.text(
        0.5, 0.02,
        f"Data Status: {status_note} | CRS: EPSG:32643 | Resolution: 30m | Valid Area: {stats['valid_area_km2']:,.1f} km²",
        ha="center", fontsize=8.5, color="#69756D", style="italic"
    )

    plt.tight_layout()
    plt.savefig(out_path, dpi=300, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def main():
    args = parse_args()

    labels_dir = Path(args.labels_dir)
    valid_mask_path = Path(args.valid_mask)
    forecast_035_path = Path(args.forecast_035)
    forecast_050_path = Path(args.forecast_050)
    base_out_dir = Path(args.output_dir)

    analysis_dir = base_out_dir / "analysis"
    reports_dir = base_out_dir / "reports"
    figures_dir = base_out_dir / "figures"
    analysis_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("PHASE 5 — STEP 5.3: HISTORICAL VS PREDICTED TRANSITION ANALYSIS")
    print("=" * 72)

    # 1. Load and dynamically verify all rasters
    with rasterio.open(valid_mask_path) as ref_src:
        ref_crs = str(ref_src.crs)
        ref_transform = ref_src.transform
        px_km2 = abs(ref_transform.a * ref_transform.e - ref_transform.b * ref_transform.d) / 1e6

        p2_valid = ref_src.read(1) == 1
        print(f"Phase 2 valid pixels: {int(p2_valid.sum()):,}")

        # Historical labels
        hist_masks = {}
        hist_valid = {}
        for y in YEARS:
            p = labels_dir / f"Bengaluru_Urban_{y}.tif"
            with rasterio.open(p) as src:
                verify_grid_compat(ref_src, src, f"Historical {y}")
                band2 = src.read(2)
                v = np.isfinite(band2) & (band2 != NODATA_HISTORICAL)
                hist_valid[y] = v
                hist_masks[y] = (band2 == 1.0)

        # 2027 forecasts
        with rasterio.open(forecast_035_path) as src_35:
            verify_grid_compat(ref_src, src_35, "Forecast 0.35")
            f35_data = src_35.read(1)
            f35_valid = np.isfinite(f35_data) & (f35_data != NODATA_FORECAST)
            f35_urban = (f35_data == 1)

        with rasterio.open(forecast_050_path) as src_50:
            verify_grid_compat(ref_src, src_50, "Forecast 0.50")
            f50_data = src_50.read(1)
            f50_valid = np.isfinite(f50_data) & (f50_data != NODATA_FORECAST)
            f50_urban = (f50_data == 1)

    # 2. Dynamic common footprint
    common_valid = p2_valid.copy()
    for y in YEARS:
        common_valid &= hist_valid[y]
    common_valid &= f35_valid & f50_valid

    total_valid = int(common_valid.sum())
    total_area_km2 = total_valid * px_km2
    print(f"Common valid footprint dynamically verified: {total_valid:,} pixels ({total_area_km2:,.4f} km²)")

    # 3. Compute transition matrices for:
    #    a) 5 consecutive historical intervals
    #    b) Overall decadal historical (2015 -> 2025)
    #    c) 2025 -> 2027 (threshold 0.35)
    #    d) 2025 -> 2027 (threshold 0.50)
    all_transition_results = []

    print("\nComputing transition matrices...")
    # a) Consecutive intervals
    for i in range(len(YEARS) - 1):
        y1, y2 = YEARS[i], YEARS[i + 1]
        res = compute_transition_matrix(
            hist_masks[y1], hist_masks[y2], common_valid, px_km2,
            f"{y1}-{y2}", "Historical (Observed)", y1, y2, "N/A"
        )
        all_transition_results.append(res)
        print(f"  • Interval {y1}->{y2} (Observed): Persistent Urban = {res['persistent_urban_km2']:,.1f} km², Newly Urbanized = {res['newly_urbanized_km2']:,.1f} km²")

    # b) Overall decadal (2015 -> 2025)
    decadal_res = compute_transition_matrix(
        hist_masks[2015], hist_masks[2025], common_valid, px_km2,
        "2015-2025", "Overall Historical Decadal (Observed)", 2015, 2025, "N/A"
    )
    all_transition_results.append(decadal_res)
    print(f"  • Decadal 2015->2025 (Observed): Persistent Urban = {decadal_res['persistent_urban_km2']:,.1f} km², Newly Urbanized = {decadal_res['newly_urbanized_km2']:,.1f} km²")

    # c) Forecast 2025 -> 2027 (0.35)
    forecast_35_res = compute_transition_matrix(
        hist_masks[2025], f35_urban, common_valid, px_km2,
        "2025-2027", "Forecast (Calibrated Threshold 0.35)", 2025, 2027, "0.35"
    )
    all_transition_results.append(forecast_35_res)
    print(f"  • Forecast 2025->2027 (@ 0.35): Persistent Urban = {forecast_35_res['persistent_urban_km2']:,.1f} km², Newly Urbanized = {forecast_35_res['newly_urbanized_km2']:,.1f} km², Urban->Nonurban = {forecast_35_res['urban_to_non_urban_km2']:,.1f} km²")

    # d) Forecast 2025 -> 2027 (0.50)
    forecast_50_res = compute_transition_matrix(
        hist_masks[2025], f50_urban, common_valid, px_km2,
        "2025-2027", "Forecast (Standard Threshold 0.50)", 2025, 2027, "0.50"
    )
    all_transition_results.append(forecast_50_res)
    print(f"  • Forecast 2025->2027 (@ 0.50): Persistent Urban = {forecast_50_res['persistent_urban_km2']:,.1f} km², Newly Urbanized = {forecast_50_res['newly_urbanized_km2']:,.1f} km², Urban->Nonurban = {forecast_50_res['urban_to_non_urban_km2']:,.1f} km²")

    # 4. Scenario Comparison (0.35 vs 0.50)
    scenario_diff = {
        "comparison": "2027 Forecast: Calibrated Threshold 0.35 vs. Standard Threshold 0.50",
        "valid_footprint_pixels": total_valid,
        "valid_footprint_km2": total_area_km2,
        "threshold_035": {
            "persistent_urban_km2": forecast_35_res["persistent_urban_km2"],
            "persistent_urban_pixels": forecast_35_res["persistent_urban_pixels"],
            "newly_urbanized_km2": forecast_35_res["newly_urbanized_km2"],
            "newly_urbanized_pixels": forecast_35_res["newly_urbanized_pixels"],
            "urban_to_non_urban_km2": forecast_35_res["urban_to_non_urban_km2"],
            "urban_to_non_urban_pixels": forecast_35_res["urban_to_non_urban_pixels"],
            "persistent_non_urban_km2": forecast_35_res["persistent_non_urban_km2"],
            "persistent_non_urban_pixels": forecast_35_res["persistent_non_urban_pixels"],
            "total_predicted_urban_km2": forecast_35_res["end_year_urban_km2"],
            "total_predicted_urban_pixels": forecast_35_res["end_year_urban_pixels"],
            "net_growth_vs_2025_km2": forecast_35_res["net_urban_change_km2"],
        },
        "threshold_050": {
            "persistent_urban_km2": forecast_50_res["persistent_urban_km2"],
            "persistent_urban_pixels": forecast_50_res["persistent_urban_pixels"],
            "newly_urbanized_km2": forecast_50_res["newly_urbanized_km2"],
            "newly_urbanized_pixels": forecast_50_res["newly_urbanized_pixels"],
            "urban_to_non_urban_km2": forecast_50_res["urban_to_non_urban_km2"],
            "urban_to_non_urban_pixels": forecast_50_res["urban_to_non_urban_pixels"],
            "persistent_non_urban_km2": forecast_50_res["persistent_non_urban_km2"],
            "persistent_non_urban_pixels": forecast_50_res["persistent_non_urban_pixels"],
            "total_predicted_urban_km2": forecast_50_res["end_year_urban_km2"],
            "total_predicted_urban_pixels": forecast_50_res["end_year_urban_pixels"],
            "net_growth_vs_2025_km2": forecast_50_res["net_urban_change_km2"],
        },
        "difference_035_minus_050": {
            "persistent_urban_km2_diff": round(forecast_35_res["persistent_urban_km2"] - forecast_50_res["persistent_urban_km2"], 4),
            "persistent_urban_pixels_diff": forecast_35_res["persistent_urban_pixels"] - forecast_50_res["persistent_urban_pixels"],
            "newly_urbanized_km2_diff": round(forecast_35_res["newly_urbanized_km2"] - forecast_50_res["newly_urbanized_km2"], 4),
            "newly_urbanized_pixels_diff": forecast_35_res["newly_urbanized_pixels"] - forecast_50_res["newly_urbanized_pixels"],
            "urban_to_non_urban_km2_diff": round(forecast_35_res["urban_to_non_urban_km2"] - forecast_50_res["urban_to_non_urban_km2"], 4),
            "urban_to_non_urban_pixels_diff": forecast_35_res["urban_to_non_urban_pixels"] - forecast_50_res["urban_to_non_urban_pixels"],
            "persistent_non_urban_km2_diff": round(forecast_35_res["persistent_non_urban_km2"] - forecast_50_res["persistent_non_urban_km2"], 4),
            "persistent_non_urban_pixels_diff": forecast_35_res["persistent_non_urban_pixels"] - forecast_50_res["persistent_non_urban_pixels"],
            "total_urban_area_diff_km2": round(forecast_35_res["end_year_urban_km2"] - forecast_50_res["end_year_urban_km2"], 4),
            "total_urban_pixels_diff": forecast_35_res["end_year_urban_pixels"] - forecast_50_res["end_year_urban_pixels"],
        },
    }

    # 5. Validation and Reconciliation Checks
    print("\nRunning mathematical reconciliation checks...")
    # Check 1: 2025 actual totals
    val_2025_km2 = 1066.6890
    t1_check_35 = forecast_35_res["start_year_urban_km2"]
    t1_check_50 = forecast_50_res["start_year_urban_km2"]
    assert abs(t1_check_35 - val_2025_km2) < 1e-4, f"2025 area mismatch: {t1_check_35} vs {val_2025_km2}"
    assert abs(t1_check_50 - val_2025_km2) < 1e-4, f"2025 area mismatch: {t1_check_50} vs {val_2025_km2}"
    print("  [Check 1] 2025 Observed Urban Area: PASSED (1,066.6890 km² / 1,185,210 px)")

    # Check 2: Forecast totals reconcile with Step 5.1
    assert abs(forecast_35_res["end_year_urban_km2"] - 1097.4105) < 1e-4
    assert abs(forecast_50_res["end_year_urban_km2"] - 1005.0894) < 1e-4
    print("  [Check 2] 2027 Forecast Totals Reconciled: PASSED (0.35: 1,097.4105 km²; 0.50: 1,005.0894 km²)")

    # Check 3: Matrix sum equals total valid pixels
    for r in all_transition_results:
        s = r["persistent_non_urban_pixels"] + r["newly_urbanized_pixels"] + r["urban_to_non_urban_pixels"] + r["persistent_urban_pixels"]
        assert s == total_valid, f"Sum mismatch in {r['period']}"
    print(f"  [Check 3] Transition Matrix Pixel Conservation: PASSED (All 8 matrices sum to {total_valid:,} px)")

    # 6. Save Structured Output Tables
    print("\nSaving structured CSV and JSON outputs...")
    trans_csv_path = analysis_dir / "urban_transition_matrices.csv"
    with open(trans_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_transition_results[0].keys()))
        writer.writeheader()
        writer.writerows(all_transition_results)

    # Save scenario comparison table
    scenario_csv_path = analysis_dir / "forecast_scenario_transition_comparison.csv"
    scenario_rows = [
        {"metric": "Persistent Urban Core Area (km²)", "threshold_035": forecast_35_res["persistent_urban_km2"], "threshold_050": forecast_50_res["persistent_urban_km2"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["persistent_urban_km2_diff"]},
        {"metric": "Persistent Urban Pixels", "threshold_035": forecast_35_res["persistent_urban_pixels"], "threshold_050": forecast_50_res["persistent_urban_pixels"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["persistent_urban_pixels_diff"]},
        {"metric": "Newly Urbanized Expansion Area (km²)", "threshold_035": forecast_35_res["newly_urbanized_km2"], "threshold_050": forecast_50_res["newly_urbanized_km2"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["newly_urbanized_km2_diff"]},
        {"metric": "Newly Urbanized Pixels", "threshold_035": forecast_35_res["newly_urbanized_pixels"], "threshold_050": forecast_50_res["newly_urbanized_pixels"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["newly_urbanized_pixels_diff"]},
        {"metric": "Urban to Non-urban Transition Area (km²)", "threshold_035": forecast_35_res["urban_to_non_urban_km2"], "threshold_050": forecast_50_res["urban_to_non_urban_km2"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["urban_to_non_urban_km2_diff"]},
        {"metric": "Urban to Non-urban Pixels", "threshold_035": forecast_35_res["urban_to_non_urban_pixels"], "threshold_050": forecast_50_res["urban_to_non_urban_pixels"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["urban_to_non_urban_pixels_diff"]},
        {"metric": "Persistent Non-urban Area (km²)", "threshold_035": forecast_35_res["persistent_non_urban_km2"], "threshold_050": forecast_50_res["persistent_non_urban_km2"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["persistent_non_urban_km2_diff"]},
        {"metric": "Persistent Non-urban Pixels", "threshold_035": forecast_35_res["persistent_non_urban_pixels"], "threshold_050": forecast_50_res["persistent_non_urban_pixels"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["persistent_non_urban_pixels_diff"]},
        {"metric": "Total Forecasted Urban Area (km²)", "threshold_035": forecast_35_res["end_year_urban_km2"], "threshold_050": forecast_50_res["end_year_urban_km2"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["total_urban_area_diff_km2"]},
        {"metric": "Total Forecasted Urban Pixels", "threshold_035": forecast_35_res["end_year_urban_pixels"], "threshold_050": forecast_50_res["end_year_urban_pixels"], "difference_035_minus_050": scenario_diff["difference_035_minus_050"]["total_urban_pixels_diff"]},
        {"metric": "Net Area Change vs 2025 (km²)", "threshold_035": forecast_35_res["net_urban_change_km2"], "threshold_050": forecast_50_res["net_urban_change_km2"], "difference_035_minus_050": round(forecast_35_res["net_urban_change_km2"] - forecast_50_res["net_urban_change_km2"], 4)},
    ]
    with open(scenario_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(scenario_rows[0].keys()))
        writer.writeheader()
        writer.writerows(scenario_rows)

    # Save complete JSON Report
    report_json_path = reports_dir / "urban_transitions_report.json"
    json_output = {
        "study_area": "Bengaluru Urban District, Karnataka, India",
        "spatial_footprint": {
            "valid_pixels": total_valid,
            "valid_area_km2": total_area_km2,
            "crs": ref_crs,
            "resolution_m": [30.0, 30.0],
        },
        "row_column_convention": {
            "rows": "Initial Year State (t1)",
            "columns": "Final Year State (t2)",
            "classes": {
                "0_to_0": "Persistent Non-urban (Remained non-urban in both epochs)",
                "0_to_1": "Newly Urbanized (Transitioned from non-urban to built-up)",
                "1_to_0": "Urban to Non-urban (Apparent loss or classification reversion)",
                "1_to_1": "Persistent Urban (Conserved built-up core in both epochs)",
            },
        },
        "scenario_comparison_2025_2027": scenario_diff,
        "all_transition_matrices": all_transition_results,
    }
    with open(report_json_path, "w", encoding="utf-8") as f:
        json.dump(json_output, f, indent=4)

    # Save summary text audit report
    summary_txt_path = reports_dir / "urban_transitions_summary.txt"
    with open(summary_txt_path, "w", encoding="utf-8") as f:
        f.write("=" * 76 + "\n")
        f.write("PHASE 5 — STEP 5.3: URBAN TRANSITION MATRIX AUDIT REPORT\n")
        f.write("=" * 76 + "\n\n")
        f.write(f"Study Area:                 Bengaluru Urban District (EPSG:32643)\n")
        f.write(f"Common Valid Footprint:     {total_valid:,} pixels ({total_area_km2:,.4f} km²)\n")
        f.write(f"Matrix Convention:          Rows = Initial Year (t1), Columns = Final Year (t2)\n\n")

        f.write("-" * 76 + "\n")
        f.write("TRANSITION MATRICES SUMMARY (AREA IN KM² AND PERCENTAGE OF DISTRICT)\n")
        f.write("-" * 76 + "\n")
        for r in all_transition_results:
            f.write(f"Interval: {r['period']} [{r['period_type']}] | Threshold: {r['threshold']}\n")
            f.write(f"  • Persistent Non-urban:    {r['persistent_non_urban_km2']:>9,.2f} km² ({r['persistent_non_urban_pct']:>5.2f}%)\n")
            f.write(f"  • Newly Urbanized:         {r['newly_urbanized_km2']:>9,.2f} km² ({r['newly_urbanized_pct']:>5.2f}%)\n")
            f.write(f"  • Urban to Non-urban:      {r['urban_to_non_urban_km2']:>9,.2f} km² ({r['urban_to_non_urban_pct']:>5.2f}%)\n")
            f.write(f"  • Persistent Urban Core:   {r['persistent_urban_km2']:>9,.2f} km² ({r['persistent_urban_pct']:>5.2f}%)\n")
            f.write(f"  • Net Urban Footprint Chg: {r['net_urban_change_km2']:>+9,.2f} km² (t1: {r['start_year_urban_km2']:,.1f} -> t2: {r['end_year_urban_km2']:,.1f} km²)\n\n")

        f.write("-" * 76 + "\n")
        f.write("2027 FORECAST SCENARIO COMPARISON (0.35 vs. 0.50):\n")
        f.write(f"  • Persistent Urban Core:   0.35 = {forecast_35_res['persistent_urban_km2']:,.2f} km² | 0.50 = {forecast_50_res['persistent_urban_km2']:,.2f} km² (Diff: {scenario_diff['difference_035_minus_050']['persistent_urban_km2_diff']:+,.2f} km²)\n")
        f.write(f"  • Newly Urbanized Growth:  0.35 = {forecast_35_res['newly_urbanized_km2']:,.2f} km² | 0.50 = {forecast_50_res['newly_urbanized_km2']:,.2f} km² (Diff: {scenario_diff['difference_035_minus_050']['newly_urbanized_km2_diff']:+,.2f} km²)\n")
        f.write(f"  • Urban-to-Nonurban Loss:  0.35 = {forecast_35_res['urban_to_non_urban_km2']:,.2f} km² | 0.50 = {forecast_50_res['urban_to_non_urban_km2']:,.2f} km² (Diff: {scenario_diff['difference_035_minus_050']['urban_to_non_urban_km2_diff']:+,.2f} km²)\n")
        f.write(f"  • Net Urban Delta vs 2025: 0.35 = {forecast_35_res['net_urban_change_km2']:+,.2f} km² | 0.50 = {forecast_50_res['net_urban_change_km2']:+,.2f} km²\n")
        f.write("=" * 76 + "\n")

    # 7. Generate Spatial Transition Maps
    print("\nGenerating publication-quality spatial transition figures...")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]

    # Map 1: 2025 -> 2027 Forecast (Threshold 0.35)
    trans_grid_35 = create_transition_raster(hist_masks[2025], f35_urban, common_valid)
    map1_path = figures_dir / "urban_transitions_2025_2027_threshold035.png"
    plot_transition_map(
        trans_grid_35,
        "Bengaluru Urban Transition Dynamics (2025 → 2027)",
        "Observed 2025 Baseline vs. ConvLSTM Forecast (Calibrated Threshold 0.35)",
        "2025 Observed (Dynamic World) to 2027 Model Forecast",
        map1_path,
        forecast_35_res,
    )
    print(f"  • Saved: {map1_path}")

    # Map 2: 2025 -> 2027 Forecast (Threshold 0.50)
    trans_grid_50 = create_transition_raster(hist_masks[2025], f50_urban, common_valid)
    map2_path = figures_dir / "urban_transitions_2025_2027_threshold050.png"
    plot_transition_map(
        trans_grid_50,
        "Bengaluru Urban Transition Dynamics (2025 → 2027)",
        "Observed 2025 Baseline vs. ConvLSTM Forecast (Standard Threshold 0.50)",
        "2025 Observed (Dynamic World) to 2027 Model Forecast",
        map2_path,
        forecast_50_res,
    )
    print(f"  • Saved: {map2_path}")

    # Map 3: Overall Decadal Historical (2015 -> 2025)
    trans_grid_decadal = create_transition_raster(hist_masks[2015], hist_masks[2025], common_valid)
    map3_path = figures_dir / "historical_transitions_decadal_2015_2025.png"
    plot_transition_map(
        trans_grid_decadal,
        "Bengaluru Decadal Urban Footprint Dynamics (2015 → 2025)",
        "10-Year Historical Ground Truth Evolution (Dynamic World V1)",
        "Observed Ground Truth (Both Epochs)",
        map3_path,
        decadal_res,
    )
    print(f"  • Saved: {map3_path}")

    # Figure 4: Side-by-Side Scenario Comparison Figure
    fig4, (ax4a, ax4b) = plt.subplots(1, 2, figsize=(14, 6), facecolor="#F5F4EF")
    ax4a.set_facecolor("#FFFFFF")
    ax4b.set_facecolor("#FFFFFF")

    categories = [
        "Persistent\nUrban Core",
        "Newly\nUrbanized",
        "Urban to\nNon-urban",
        "Persistent\nNon-urban",
    ]

    vals_35 = [
        forecast_35_res["persistent_urban_km2"],
        forecast_35_res["newly_urbanized_km2"],
        forecast_35_res["urban_to_non_urban_km2"],
        forecast_35_res["persistent_non_urban_km2"],
    ]

    vals_50 = [
        forecast_50_res["persistent_urban_km2"],
        forecast_50_res["newly_urbanized_km2"],
        forecast_50_res["urban_to_non_urban_km2"],
        forecast_50_res["persistent_non_urban_km2"],
    ]

    x = np.arange(len(categories))
    width = 0.35

    # Left plot: Full categories comparison
    bars1 = ax4a.bar(x - width/2, vals_35, width, label="Calibrated Threshold 0.35", color="#B28A5A", edgecolor="#27332D", linewidth=0.8)
    bars2 = ax4a.bar(x + width/2, vals_50, width, label="Standard Threshold 0.50", color="#8C5E58", edgecolor="#27332D", linewidth=0.8)

    ax4a.set_title("Transition Class Areas (All Categories)", fontsize=12, fontweight="bold", color="#27332D", pad=12)
    ax4a.set_ylabel("Area (km²)", fontsize=10, fontweight="bold", color="#27332D")
    ax4a.set_xticks(x)
    ax4a.set_xticklabels(categories, fontsize=9, fontweight="bold", color="#27332D")
    ax4a.grid(True, axis="y", linestyle="--", alpha=0.5, color="#E2E3DC")
    ax4a.legend(frameon=True, facecolor="#F5F4EF", edgecolor="#E2E3DC")

    for b in list(bars1) + list(bars2):
        h = b.get_height()
        ax4a.annotate(f"{h:,.1f}", (b.get_x() + b.get_width()/2, h), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=8, fontweight="bold", color="#27332D")

    # Right plot: Dynamic Change Classes Only (Newly Urbanized vs Urban to Non-urban)
    chg_cats = ["Newly Urbanized\n(Expansion)", "Urban to Non-urban\n(Apparent Loss)"]
    vals_chg_35 = [forecast_35_res["newly_urbanized_km2"], forecast_35_res["urban_to_non_urban_km2"]]
    vals_chg_50 = [forecast_50_res["newly_urbanized_km2"], forecast_50_res["urban_to_non_urban_km2"]]
    x_chg = np.arange(len(chg_cats))

    b_chg1 = ax4b.bar(x_chg - width/2, vals_chg_35, width, label="Threshold 0.35", color="#B28A5A", edgecolor="#27332D", linewidth=0.8)
    b_chg2 = ax4b.bar(x_chg + width/2, vals_chg_50, width, label="Threshold 0.50", color="#8C5E58", edgecolor="#27332D", linewidth=0.8)

    ax4b.set_title("Dynamic Transition Flow Comparison", fontsize=12, fontweight="bold", color="#27332D", pad=12)
    ax4b.set_ylabel("Transition Area (km²)", fontsize=10, fontweight="bold", color="#27332D")
    ax4b.set_xticks(x_chg)
    ax4b.set_xticklabels(chg_cats, fontsize=9.5, fontweight="bold", color="#27332D")
    ax4b.grid(True, axis="y", linestyle="--", alpha=0.5, color="#E2E3DC")
    ax4b.legend(frameon=True, facecolor="#F5F4EF", edgecolor="#E2E3DC")

    for b in list(b_chg1) + list(b_chg2):
        h = b.get_height()
        ax4b.annotate(f"{h:,.1f} km²", (b.get_x() + b.get_width()/2, h), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=8.5, fontweight="bold", color="#27332D")

    fig4.suptitle("2025 → 2027 Forecast Transition Scenario Comparison: Threshold 0.35 vs. 0.50", fontsize=13, fontweight="bold", color="#27332D", y=1.02)
    map4_path = figures_dir / "forecast_scenario_comparison_transitions.png"
    plt.tight_layout()
    plt.savefig(map4_path, dpi=300, facecolor=fig4.get_facecolor(), bbox_inches="tight")
    plt.close(fig4)
    print(f"  • Saved: {map4_path}")

    print("\nSTEP 5.3 EXECUTION COMPLETE.")


if __name__ == "__main__":
    main()

