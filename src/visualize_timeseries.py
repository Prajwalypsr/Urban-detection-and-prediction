from pathlib import Path
import rasterio
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# ============================================================
# PHASE 1 VISUAL CONFIRMATION: MULTI-YEAR VISUALIZATION
# ============================================================

LANDSAT_DIR = Path("data/processed/landsat")
LABEL_DIR = Path("data/labels")
OUTPUT_DIR = Path("outputs/figures")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]
NODATA = -9999.0

print("Generating Phase 1 visual confirmation figures...")

# 1. Plot Multi-Year Urban Mask Grid (2x3)
fig, axes = plt.subplots(2, 3, figsize=(18, 13))
axes = axes.flatten()

urban_stats = []

for idx, year in enumerate(YEARS):
    mask_file = LABEL_DIR / f"Bengaluru_Urban_{year}.tif"
    with rasterio.open(mask_file) as src:
        # Band 2 is binary urban mask
        urban = src.read(2)
        valid = (urban != NODATA) & np.isfinite(urban)
        
        # Display image: -1=NoData, 0=Non-Urban, 1=Urban
        display_img = np.full(urban.shape, np.nan, dtype=np.float32)
        display_img[urban == 0.0] = 0.0
        display_img[urban == 1.0] = 1.0
        
        u_count = int((urban[valid] == 1.0).sum())
        total_valid = int(valid.sum())
        u_pct = (u_count / total_valid) * 100.0
        area_sqkm = u_count * 0.0009  # 30m x 30m = 900 m2 = 0.0009 km2
        
        urban_stats.append({
            "year": year,
            "urban_pct": u_pct,
            "area_sqkm": area_sqkm
        })

        cmap = plt.cm.colors.ListedColormap(["#2b8cbe", "#e41a1c"])  # Non-Urban: cyan/blue, Urban: bright red
        cmap.set_bad(color="#f0f0f0")  # Background NoData: light gray
        
        im = axes[idx].imshow(display_img, cmap=cmap, vmin=0, vmax=1)
        axes[idx].set_title(f"{year} Urban Extent\n{u_pct:.1f}% Built-up ({area_sqkm:.1f} km²)", fontsize=14, fontweight="bold")
        axes[idx].axis("off")

# Legend
legend_patches = [
    mpatches.Patch(color="#e41a1c", label="Urban / Built-up"),
    mpatches.Patch(color="#2b8cbe", label="Non-Urban (Vegetation / Water / Bare)"),
    mpatches.Patch(color="#f0f0f0", label="Background (Outside Bengaluru)")
]
fig.legend(handles=legend_patches, loc="lower center", ncol=3, fontsize=13, frameon=True, bbox_to_anchor=(0.5, 0.02))
plt.suptitle("Bengaluru Urban Growth Evolution (2015 – 2025)\nDynamic World Ground Truth Labels (30m Grid)", fontsize=18, fontweight="bold", y=0.98)
plt.tight_layout(rect=[0, 0.05, 1, 0.95])

out_mask_grid = OUTPUT_DIR / "urban_mask_timeseries_2015_2025.png"
plt.savefig(out_mask_grid, dpi=200, bbox_inches="tight")
plt.close()
print(f"Saved: {out_mask_grid}")


# 2. Plot Urban Growth Expansion Trend Curve
years = [s["year"] for s in urban_stats]
pcts = [s["urban_pct"] for s in urban_stats]
areas = [s["area_sqkm"] for s in urban_stats]

fig, ax1 = plt.subplots(figsize=(10, 6))

color = "#d95f02"
ax1.set_xlabel("Year", fontsize=13, fontweight="bold")
ax1.set_ylabel("Built-up Area (% of District)", color=color, fontsize=13, fontweight="bold")
line1 = ax1.plot(years, pcts, color=color, marker="o", linewidth=2.5, markersize=8, label="Urban %")
ax1.tick_params(axis="y", labelcolor=color)
ax1.set_ylim(30, 55)
ax1.grid(True, linestyle="--", alpha=0.5)

for x, y in zip(years, pcts):
    ax1.annotate(f"{y:.2f}%", (x, y), textcoords="offset points", xytext=(0, 10), ha="center", fontweight="bold", color=color)

ax2 = ax1.twinx()
color2 = "#7570b3"
ax2.set_ylabel("Built-up Surface Area (km²)", color=color2, fontsize=13, fontweight="bold")
line2 = ax2.plot(years, areas, color=color2, marker="s", linestyle="--", linewidth=2.5, markersize=8, label="Area (km²)")
ax2.tick_params(axis="y", labelcolor=color2)
ax2.set_ylim(700, 1200)

for x, y in zip(years, areas):
    ax2.annotate(f"{y:.1f} km²", (x, y), textcoords="offset points", xytext=(0, -18), ha="center", fontweight="bold", color=color2)

plt.title("Bengaluru Urban Expansion Trajectory (2015 – 2025)", fontsize=15, fontweight="bold", pad=15)
plt.xticks(years)
plt.tight_layout()

out_curve = OUTPUT_DIR / "urban_growth_trajectory_curve.png"
plt.savefig(out_curve, dpi=200, bbox_inches="tight")
plt.close()
print(f"Saved: {out_curve}")

print("\nVisual confirmation figures created successfully!")

