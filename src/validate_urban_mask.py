from pathlib import Path
import rasterio
import numpy as np

# ============================================================
# MULTI-YEAR URBAN MASK VALIDATION (2015 - 2025)
# ============================================================

LANDSAT_DIR = Path("data/processed/landsat")
LABEL_DIR = Path("data/labels")
YEARS = [2015, 2017, 2019, 2021, 2023, 2025]
NODATA = -9999.0


def validate_all():
    print("=" * 65)
    print("MULTI-YEAR BENGALURU URBAN MASK VALIDATION (2015 - 2025)")
    print("=" * 65)

    all_passed = True
    summary_data = []

    # Reference from 2015 Landsat
    ref_file = LANDSAT_DIR / "Bengaluru_2015.tif"
    with rasterio.open(ref_file) as ref:
        ref_width = ref.width
        ref_height = ref.height
        ref_crs = ref.crs
        ref_transform = ref.transform
        ref_bounds = ref.bounds
        ref_res = ref.res

    print(f"Reference Grid: {ref_width} x {ref_height} | CRS: {ref_crs} | Res: {ref_res}")

    for year in YEARS:
        landsat_path = LANDSAT_DIR / f"Bengaluru_{year}.tif"
        mask_path = LABEL_DIR / f"Bengaluru_Urban_{year}.tif"

        print("\n" + "-" * 55)
        print(f"VALIDATING YEAR: {year}")
        print("-" * 55)

        if not landsat_path.exists():
            print(f"ERROR: Landsat image missing for {year}")
            all_passed = False
            continue
        if not mask_path.exists():
            print(f"ERROR: Urban mask missing for {year}")
            all_passed = False
            continue

        with rasterio.open(mask_path) as mask_src:
            m_width = mask_src.width
            m_height = mask_src.height
            m_crs = mask_src.crs
            m_transform = mask_src.transform
            m_bounds = mask_src.bounds
            m_count = mask_src.count

            # 1. Structural checks
            struct_ok = (
                (m_width == ref_width) and
                (m_height == ref_height) and
                (m_crs == ref_crs) and
                (m_transform == ref_transform) and
                (m_bounds == ref_bounds) and
                (m_count == 3)
            )

            # 2. Value checks
            prob = mask_src.read(1)
            urban = mask_src.read(2)
            obs_count = mask_src.read(3)

            valid_mask = (urban != NODATA) & np.isfinite(urban)
            valid_pixels = int(valid_mask.sum())

            prob_vals = prob[valid_mask]
            min_p = float(prob_vals.min())
            max_p = float(prob_vals.max())
            mean_p = float(prob_vals.mean())

            urban_vals = urban[valid_mask]
            unique_u = np.unique(urban_vals)
            binary_ok = np.all(np.isin(unique_u, [0.0, 1.0]))

            urban_pixels = int((urban_vals == 1.0).sum())
            non_urban_pixels = int((urban_vals == 0.0).sum())
            urban_pct = (urban_pixels / valid_pixels * 100) if valid_pixels > 0 else 0.0

            obs_vals = obs_count[valid_mask]
            mean_obs = float(obs_vals.mean())

            year_ok = struct_ok and binary_ok and (min_p >= 0.0) and (max_p <= 1.0)
            if not year_ok:
                all_passed = False

            status_str = "PASS" if year_ok else "FAIL"
            print(f"Structural alignment (1852x2122, EPSG:32643, 3 bands): {'PASS' if struct_ok else 'FAIL'}")
            print(f"Built probability range: [{min_p:.4f}, {max_p:.4f}] (Mean: {mean_p:.4f})")
            print(f"Binary values: {unique_u.tolist()} | Urban %: {urban_pct:.2f}% ({urban_pixels:,} pixels)")
            print(f"Mean Dynamic World observation count: {mean_obs:.1f}/pixel")
            print(f"Year status: {status_str}")

            summary_data.append({
                "year": year,
                "valid_pixels": valid_pixels,
                "urban_pixels": urban_pixels,
                "non_urban_pixels": non_urban_pixels,
                "urban_pct": urban_pct,
                "mean_probability": mean_p,
                "mean_obs": mean_obs,
                "status": status_str
            })

    # Summary table
    print("\n" + "=" * 65)
    print("URBAN GROWTH TREND SUMMARY (2015 - 2025)")
    print("=" * 65)
    print(f"{'Year':<6} | {'Valid Pixels':<12} | {'Urban Pixels':<12} | {'Urban %':<8} | {'Mean Prob':<10} | {'Status'}")
    print("-" * 65)
    for row in summary_data:
        print(
            f"{row['year']:<6} | "
            f"{row['valid_pixels']:<12,d} | "
            f"{row['urban_pixels']:<12,d} | "
            f"{row['urban_pct']:<7.2f}% | "
            f"{row['mean_probability']:<10.4f} | "
            f"{row['status']}"
        )
    print("=" * 65)

    if all_passed:
        print("ALL 6 URBAN MASKS PASSED VALIDATION.")
    else:
        print("SOME CHECKS FAILED.")
    return all_passed


if __name__ == "__main__":
    validate_all()
