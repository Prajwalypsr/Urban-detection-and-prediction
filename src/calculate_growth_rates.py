#!/usr/bin/env python3
"""
Phase 5 - Step 5.2: Urban Growth Rate Analysis.

Quantifies historical and forecasted urban growth rates across Bengaluru Urban District:
  - Consecutive 2-year intervals (2015->2017, 2017->2019, 2019->2021, 2021->2023, 2023->2025)
  - 10-year overall decadal historical expansion (2015->2025)
  - Predicted 2-year transition (2025->2027) under both 0.35 and 0.50 thresholds

Generates:
  - outputs/phase5/analysis/urban_growth_rates.csv
  - outputs/phase5/analysis/growth_rate_analysis.json
  - outputs/phase5/figures/urban_growth_trajectory.png
  - outputs/phase5/figures/interval_growth_comparison.png
  - outputs/phase5/figures/historical_vs_predicted_comparison.png
"""

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(
        description="Phase 5.2 - Urban Growth Rate Analysis"
    )
    parser.add_argument(
        "--input-csv",
        default="outputs/phase5/statistics/urban_area_statistics_both_thresholds.csv",
        help="Path to Phase 5.1 statistics CSV with both thresholds.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/phase5",
        help="Base Phase 5 output directory.",
    )
    return parser.parse_args()


def calculate_cagr(start_val, end_val, num_years):
    """
    Calculate Compound Annual Growth Rate (CAGR).
    Formula: (End / Start) ** (1 / years) - 1
    Handles negative growth gracefully.
    """
    if start_val <= 0 or num_years <= 0:
        return 0.0
    ratio = end_val / start_val
    if ratio <= 0:
        return -1.0
    return (ratio ** (1.0 / num_years)) - 1.0


def main():
    args = parse_args()
    input_csv_path = Path(args.input_csv)
    base_out_dir = Path(args.output_dir)

    analysis_dir = base_out_dir / "analysis"
    figures_dir = base_out_dir / "figures"
    analysis_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("PHASE 5 — STEP 5.2: URBAN GROWTH RATE ANALYSIS")
    print("=" * 72)

    if not input_csv_path.exists():
        raise FileNotFoundError(f"Step 5.1 input file not found: {input_csv_path}")

    df_raw = pd.read_csv(input_csv_path)
    print(f"Loaded {len(df_raw)} records from Step 5.1 statistics.")

    # Separate historical observed from 2027 predictions
    obs_df = df_raw[df_raw["status"].str.lower() == "observed"].sort_values("year").reset_index(drop=True)
    pred_035 = df_raw[(df_raw["year"] == 2027) & (df_raw["prediction_threshold"] == 0.35)].iloc[0]
    pred_050 = df_raw[(df_raw["year"] == 2027) & (df_raw["prediction_threshold"] == 0.50)].iloc[0]

    valid_pixels = int(obs_df["valid_pixels"].iloc[0])
    valid_area_km2 = valid_pixels * 0.0009

    print(f"\nStudy Area Footprint: {valid_pixels:,} pixels ({valid_area_km2:,.4f} km²)")

    # 1. Consecutive Interval Analysis
    intervals = []
    for i in range(len(obs_df) - 1):
        y_start = int(obs_df.loc[i, "year"])
        y_end = int(obs_df.loc[i + 1, "year"])
        years = y_end - y_start

        area_start = float(obs_df.loc[i, "urban_area_km2"])
        area_end = float(obs_df.loc[i + 1, "urban_area_km2"])
        pct_start = float(obs_df.loc[i, "urban_percentage"])
        pct_end = float(obs_df.loc[i + 1, "urban_percentage"])
        px_start = int(obs_df.loc[i, "urban_pixels"])
        px_end = int(obs_df.loc[i + 1, "urban_pixels"])

        abs_chg_km2 = area_end - area_start
        abs_chg_px = px_end - px_start
        pct_chg = (abs_chg_km2 / area_start) * 100.0
        share_chg = pct_end - pct_start
        annual_km2 = abs_chg_km2 / years
        annual_pct_linear = pct_chg / years
        cagr = calculate_cagr(area_start, area_end, years) * 100.0

        intervals.append({
            "interval": f"{y_start}-{y_end}",
            "period_type": "Historical (Observed)",
            "start_year": y_start,
            "end_year": y_end,
            "duration_years": years,
            "start_urban_km2": round(area_start, 4),
            "end_urban_km2": round(area_end, 4),
            "net_pixel_change": abs_chg_px,
            "absolute_change_km2": round(abs_chg_km2, 4),
            "percentage_growth": round(pct_chg, 4),
            "share_percentage_point_change": round(share_chg, 4),
            "annual_linear_change_km2": round(annual_km2, 4),
            "annual_linear_percentage": round(annual_pct_linear, 4),
            "cagr_percentage": round(cagr, 4),
            "threshold_used": "N/A",
        })

    # Add 2025 -> 2027 Forecast Interval (0.35)
    last_obs_area = float(obs_df.iloc[-1]["urban_area_km2"])
    last_obs_pct = float(obs_df.iloc[-1]["urban_percentage"])
    last_obs_px = int(obs_df.iloc[-1]["urban_pixels"])

    for pred_row, label, thresh in [
        (pred_035, "Forecast (Calibrated Threshold 0.35)", 0.35),
        (pred_050, "Forecast (Standard Threshold 0.50)", 0.50),
    ]:
        f_area = float(pred_row["urban_area_km2"])
        f_pct = float(pred_row["urban_percentage"])
        f_px = int(pred_row["urban_pixels"])

        d_area = f_area - last_obs_area
        d_px = f_px - last_obs_px
        pct_g = (d_area / last_obs_area) * 100.0
        s_chg = f_pct - last_obs_pct
        ann_km2 = d_area / 2.0
        ann_pct_lin = pct_g / 2.0
        cagr_val = calculate_cagr(last_obs_area, f_area, 2.0) * 100.0

        intervals.append({
            "interval": "2025-2027",
            "period_type": label,
            "start_year": 2025,
            "end_year": 2027,
            "duration_years": 2,
            "start_urban_km2": round(last_obs_area, 4),
            "end_urban_km2": round(f_area, 4),
            "net_pixel_change": d_px,
            "absolute_change_km2": round(d_area, 4),
            "percentage_growth": round(pct_g, 4),
            "share_percentage_point_change": round(s_chg, 4),
            "annual_linear_change_km2": round(ann_km2, 4),
            "annual_linear_percentage": round(ann_pct_lin, 4),
            "cagr_percentage": round(cagr_val, 4),
            "threshold_used": thresh,
        })

    # 2. Overall Decadal Historical Growth (2015 -> 2025)
    hist_start_area = float(obs_df.iloc[0]["urban_area_km2"])
    hist_end_area = float(obs_df.iloc[-1]["urban_area_km2"])
    hist_start_pct = float(obs_df.iloc[0]["urban_percentage"])
    hist_end_pct = float(obs_df.iloc[-1]["urban_percentage"])
    hist_start_px = int(obs_df.iloc[0]["urban_pixels"])
    hist_end_px = int(obs_df.iloc[-1]["urban_pixels"])

    decadal_net_km2 = hist_end_area - hist_start_area
    decadal_net_px = hist_end_px - hist_start_px
    decadal_pct_growth = (decadal_net_km2 / hist_start_area) * 100.0
    decadal_share_pt = hist_end_pct - hist_start_pct
    decadal_annual_km2 = decadal_net_km2 / 10.0
    decadal_annual_pct_lin = decadal_pct_growth / 10.0
    decadal_cagr = calculate_cagr(hist_start_area, hist_end_area, 10.0) * 100.0

    decadal_summary = {
        "period": "2015-2025",
        "duration_years": 10,
        "type": "Historical Decadal Observation (Dynamic World Ground Truth)",
        "start_year": 2015,
        "end_year": 2025,
        "start_area_km2": round(hist_start_area, 4),
        "end_area_km2": round(hist_end_area, 4),
        "start_share_pct": round(hist_start_pct, 4),
        "end_share_pct": round(hist_end_pct, 4),
        "net_pixel_increase": decadal_net_px,
        "net_area_increase_km2": round(decadal_net_km2, 4),
        "total_percentage_growth": round(decadal_pct_growth, 4),
        "share_percentage_point_increase": round(decadal_share_pt, 4),
        "annual_expansion_rate_km2_per_year": round(decadal_annual_km2, 4),
        "annual_linear_growth_rate_pct": round(decadal_annual_pct_lin, 4),
        "compound_annual_growth_rate_cagr_pct": round(decadal_cagr, 4),
    }

    # Print interval table to terminal
    print("\nINTERVAL GROWTH RATE TABLE:")
    print("-" * 110)
    print(f"{'Interval':<12} {'Type':<35} {'Net km²':<12} {'Growth %':<10} {'Rate (km²/yr)':<15} {'CAGR %/yr':<12}")
    print("-" * 110)
    for r in intervals:
        print(f"{r['interval']:<12} {r['period_type']:<35} {r['absolute_change_km2']:<+12,.2f} "
              f"{r['percentage_growth']:<+10.2f} {r['annual_linear_change_km2']:<+15,.2f} {r['cagr_percentage']:<+12.2f}")
    print("-" * 110)

    print("\nOVERALL DECADAL EXPANSION SUMMARY (2015-2025):")
    print(f"  • Net Urban Expansion:     {decadal_net_km2:+,.2f} km² ({decadal_pct_growth:+.2f}% relative increase)")
    print(f"  • District Coverage Shift:  {hist_start_pct:.2f}% (2015) -> {hist_end_pct:.2f}% (2025) (+{decadal_share_pt:.2f}% points)")
    print(f"  • Average Expansion Rate:   {decadal_annual_km2:,.2f} km²/year")
    print(f"  • Historical Decadal CAGR:  {decadal_cagr:.2f}% per year")

    # 3. Save Structured CSV
    out_csv_path = analysis_dir / "urban_growth_rates.csv"
    with open(out_csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(intervals[0].keys()))
        writer.writeheader()
        writer.writerows(intervals)

    # 4. Save Structured JSON Report
    out_json_path = analysis_dir / "growth_rate_analysis.json"
    json_data = {
        "study_area": "Bengaluru Urban District, Karnataka, India",
        "valid_study_footprint_km2": valid_area_km2,
        "valid_study_pixels": valid_pixels,
        "formulae_definitions": {
            "absolute_change_km2": "Area_end - Area_start",
            "percentage_growth": "((Area_end - Area_start) / Area_start) * 100",
            "annual_linear_rate_km2_per_year": "Absolute_Change_km2 / Duration_Years",
            "annual_linear_percentage": "Percentage_Growth / Duration_Years",
            "cagr_percentage": "((Area_end / Area_start) ** (1 / Duration_Years) - 1) * 100",
        },
        "decadal_historical_summary_2015_2025": decadal_summary,
        "intervals": intervals,
    }
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=4)

    # ============================================================
    # 5. GENERATE PUBLICATION-QUALITY FIGURES
    # ============================================================
    print("\nGenerating Phase 5.2 visual figures...")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]

    # ------------------------------------------------------------
    # Figure 1: Urban Growth Trajectory Chart (2015 - 2027)
    # ------------------------------------------------------------
    fig1, ax1 = plt.subplots(figsize=(11, 6), facecolor="#F5F4EF")
    ax1.set_facecolor("#FFFFFF")

    # Historical curve
    obs_years = obs_df["year"].tolist()
    obs_areas = obs_df["urban_area_km2"].tolist()
    ax1.plot(obs_years, obs_areas, marker="o", markersize=8, color="#718675", linewidth=3, label="Observed Urban Area (Dynamic World)")

    # Data points labeling
    for y, a, p in zip(obs_years, obs_areas, obs_df["urban_percentage"]):
        ax1.annotate(f"{a:,.1f} km²\n({p:.1f}%)", (y, a), textcoords="offset points", xytext=(0, 10), ha="center", fontsize=8.5, fontweight="bold", color="#27332D")

    # 2027 Prediction points & dashed extensions
    y_2025 = obs_years[-1]
    a_2025 = obs_areas[-1]

    # Forecast 0.35
    a_pred_35 = float(pred_035["urban_area_km2"])
    p_pred_35 = float(pred_035["urban_percentage"])
    ax1.plot([y_2025, 2027], [a_2025, a_pred_35], linestyle="--", linewidth=2.5, color="#B28A5A", label="2027 Forecast (Calibrated Threshold 0.35)")
    ax1.scatter([2027], [a_pred_35], color="#B28A5A", s=130, marker="D", zorder=5)
    ax1.annotate(f"{a_pred_35:,.1f} km²\n({p_pred_35:.1f}%)", (2027, a_pred_35), textcoords="offset points", xytext=(0, 10), ha="center", fontsize=8.5, fontweight="bold", color="#B28A5A")

    # Forecast 0.50
    a_pred_50 = float(pred_050["urban_area_km2"])
    p_pred_50 = float(pred_050["urban_percentage"])
    ax1.plot([y_2025, 2027], [a_2025, a_pred_50], linestyle=":", linewidth=2.2, color="#8C5E58", label="2027 Forecast (Standard Threshold 0.50)")
    ax1.scatter([2027], [a_pred_50], color="#8C5E58", s=120, marker="s", zorder=5)
    ax1.annotate(f"{a_pred_50:,.1f} km²\n({p_pred_50:.1f}%)", (2027, a_pred_50), textcoords="offset points", xytext=(0, -22), ha="center", fontsize=8.5, fontweight="bold", color="#8C5E58")

    ax1.set_title("Bengaluru Urban Area Trajectory (2015–2027)\nHistorical Ground Truth vs. ConvLSTM Forecasts", fontsize=14, fontweight="bold", color="#27332D", pad=15)
    ax1.set_xlabel("Observation / Forecast Year", fontsize=11, fontweight="bold", color="#27332D")
    ax1.set_ylabel("Built-up Area (km²)", fontsize=11, fontweight="bold", color="#27332D")
    ax1.set_xticks(obs_years + [2027])
    ax1.set_ylim(700, 1200)
    ax1.grid(True, linestyle="--", alpha=0.5, color="#E2E3DC")
    ax1.legend(loc="upper left", frameon=True, facecolor="#F5F4EF", edgecolor="#E2E3DC", fontsize=9.5)

    fig1_path = figures_dir / "urban_growth_trajectory.png"
    plt.tight_layout()
    plt.savefig(fig1_path, dpi=300, facecolor=fig1.get_facecolor(), bbox_inches="tight")
    plt.close(fig1)

    # ------------------------------------------------------------
    # Figure 2: Interval Growth Comparison Chart
    # ------------------------------------------------------------
    fig2, ax2 = plt.subplots(figsize=(10, 5.5), facecolor="#F5F4EF")
    ax2.set_facecolor("#FFFFFF")

    int_labels = [r["interval"] for r in intervals]
    net_changes = [r["absolute_change_km2"] for r in intervals]
    bar_colors = ["#718675" if "Observed" in r["period_type"] else ("#B28A5A" if "0.35" in r["period_type"] else "#8C5E58") for r in intervals]

    # Create descriptive X-axis labels
    x_display = [
        "2015-17\n(Observed)",
        "2017-19\n(Observed)",
        "2019-21\n(Observed)",
        "2021-23\n(Observed)",
        "2023-25\n(Observed)",
        "2025-27\n(Pred 0.35)",
        "2025-27\n(Pred 0.50)",
    ]

    bars = ax2.bar(x_display, net_changes, color=bar_colors, edgecolor="#27332D", linewidth=0.8, width=0.55)
    ax2.axhline(0, color="#27332D", linewidth=1.0)

    for b, val, r in zip(bars, net_changes, intervals):
        y_pos = b.get_height()
        offset = 3 if val >= 0 else -12
        va = "bottom" if val >= 0 else "top"
        ax2.annotate(
            f"{val:+,.1f} km²\n({r['percentage_growth']:+.1f}%)",
            xy=(b.get_x() + b.get_width() / 2, y_pos),
            xytext=(0, offset),
            textcoords="offset points",
            ha="center",
            va=va,
            fontsize=8.5,
            fontweight="bold",
            color="#27332D",
        )

    ax2.set_title("Bi-Annual Urban Area Expansion Comparison (km²)\nObserved Epochs vs. 2025–2027 Model Forecast Intervals", fontsize=13, fontweight="bold", color="#27332D", pad=15)
    ax2.set_ylabel("Net Area Change in Interval (km²)", fontsize=11, fontweight="bold", color="#27332D")
    ax2.grid(True, axis="y", linestyle="--", alpha=0.5, color="#E2E3DC")
    ax2.set_ylim(-80, 115)

    # Custom legend
    import matplotlib.patches as mpatches
    p_obs = mpatches.Patch(color="#718675", label="Observed Bi-Annual Growth")
    p_35 = mpatches.Patch(color="#B28A5A", label="2025-2027 Forecast (Calibrated 0.35)")
    p_50 = mpatches.Patch(color="#8C5E58", label="2025-2027 Forecast (Standard 0.50)")
    ax2.legend(handles=[p_obs, p_35, p_50], loc="upper left", frameon=True, facecolor="#F5F4EF", edgecolor="#E2E3DC", fontsize=9)

    fig2_path = figures_dir / "interval_growth_comparison.png"
    plt.tight_layout()
    plt.savefig(fig2_path, dpi=300, facecolor=fig2.get_facecolor(), bbox_inches="tight")
    plt.close(fig2)

    # ------------------------------------------------------------
    # Figure 3: Historical vs Predicted Expansion Rates Comparison
    # ------------------------------------------------------------
    fig3, (ax3a, ax3b) = plt.subplots(1, 2, figsize=(13, 5.5), facecolor="#F5F4EF")
    ax3a.set_facecolor("#FFFFFF")
    ax3b.set_facecolor("#FFFFFF")

    categories = [
        "10-Yr Historical\nAverage (2015-25)",
        "Peak Historical\nSurge (2023-25)",
        "Forecast 2025-27\n(Threshold 0.35)",
        "Forecast 2025-27\n(Threshold 0.50)",
    ]

    annual_km2_vals = [
        decadal_annual_km2,
        intervals[4]["annual_linear_change_km2"],
        intervals[5]["annual_linear_change_km2"],
        intervals[6]["annual_linear_change_km2"],
    ]

    cagr_vals = [
        decadal_cagr,
        intervals[4]["cagr_percentage"],
        intervals[5]["cagr_percentage"],
        intervals[6]["cagr_percentage"],
    ]

    palette = ["#435247", "#718675", "#B28A5A", "#8C5E58"]

    # Left plot: km² / year
    bars3a = ax3a.bar(categories, annual_km2_vals, color=palette, edgecolor="#27332D", linewidth=0.8, width=0.55)
    ax3a.axhline(0, color="#27332D", linewidth=0.8)
    for b, val in zip(bars3a, annual_km2_vals):
        va = "bottom" if val >= 0 else "top"
        offset = 3 if val >= 0 else -12
        ax3a.annotate(f"{val:+,.1f}\nkm²/yr", xy=(b.get_x() + b.get_width() / 2, b.get_height()), xytext=(0, offset), textcoords="offset points", ha="center", va=va, fontsize=8.5, fontweight="bold", color="#27332D")

    ax3a.set_title("Annual Expansion Rate (km²/year)", fontsize=12, fontweight="bold", color="#27332D", pad=12)
    ax3a.set_ylabel("Linear Annual Expansion (km²/year)", fontsize=10, fontweight="bold", color="#27332D")
    ax3a.grid(True, axis="y", linestyle="--", alpha=0.5, color="#E2E3DC")
    ax3a.set_ylim(-40, 58)

    # Right plot: CAGR (% / year)
    bars3b = ax3b.bar(categories, cagr_vals, color=palette, edgecolor="#27332D", linewidth=0.8, width=0.55)
    ax3b.axhline(0, color="#27332D", linewidth=0.8)
    for b, val in zip(bars3b, cagr_vals):
        va = "bottom" if val >= 0 else "top"
        offset = 3 if val >= 0 else -12
        ax3b.annotate(f"{val:+.2f}%\n/yr", xy=(b.get_x() + b.get_width() / 2, b.get_height()), xytext=(0, offset), textcoords="offset points", ha="center", va=va, fontsize=8.5, fontweight="bold", color="#27332D")

    ax3b.set_title("Annual Compounded Growth Rate (CAGR)", fontsize=12, fontweight="bold", color="#27332D", pad=12)
    ax3b.set_ylabel("Compound Annual Growth Rate (%)", fontsize=10, fontweight="bold", color="#27332D")
    ax3b.grid(True, axis="y", linestyle="--", alpha=0.5, color="#E2E3DC")
    ax3b.set_ylim(-5, 6)

    fig3.suptitle("Bengaluru Urban Expansion Velocity: Historical Baselines vs. Future Extrapolations", fontsize=13, fontweight="bold", color="#27332D", y=1.02)

    fig3_path = figures_dir / "historical_vs_predicted_comparison.png"
    plt.tight_layout()
    plt.savefig(fig3_path, dpi=300, facecolor=fig3.get_facecolor(), bbox_inches="tight")
    plt.close(fig3)

    print(f"Generated Figures:")
    print(f"  • {fig1_path}")
    print(f"  • {fig2_path}")
    print(f"  • {fig3_path}")
    print(f"\nGenerated Analysis Files:")
    print(f"  • {out_csv_path}")
    print(f"  • {out_json_path}")
    print("\nSTEP 5.2 EXECUTION COMPLETE.")


if __name__ == "__main__":
    main()

