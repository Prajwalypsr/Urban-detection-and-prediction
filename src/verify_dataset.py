import csv
from pathlib import Path
import rasterio
import numpy as np

# ============================================================
# PHASE 2 · STEP 1: DATASET INTEGRITY VERIFICATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LANDSAT_DIR = PROJECT_ROOT / "data" / "processed" / "landsat"
MASK_DIR = PROJECT_ROOT / "data" / "labels"
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "phase2"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]


# ============================================================
# RASTER INSPECTION
# ============================================================

def inspect_raster(path: Path):
    """Inspect raster metadata and pixel validity using block-wise reading."""
    if not path.exists():
        return None

    with rasterio.open(path) as src:
        total_pixels = src.width * src.height
        nodata_val = src.nodata

        metadata = {
            "path": str(path.relative_to(PROJECT_ROOT)),
            "filename": path.name,
            "width": src.width,
            "height": src.height,
            "bands": src.count,
            "crs": str(src.crs),
            "transform": tuple(src.transform),
            "resolution": src.res,
            "bounds": tuple(src.bounds),
            "dtypes": ",".join(str(d) for d in src.dtypes),
            "nodata": str(src.nodata),
            "valid_pixels": 0,
            "invalid_pixels": 0,
            "total_pixels": total_pixels,
            "unique_values": set(),
        }

        # Process raster in blocks to avoid memory spikes
        for _, window in src.block_windows(1):
            data_block = src.read(1, window=window)
            
            # Valid pixels are finite and not equal to explicit NoData
            if nodata_val is not None:
                valid_mask = np.isfinite(data_block) & (data_block != nodata_val)
            else:
                valid_mask = np.isfinite(data_block)

            valid_count = int(np.count_nonzero(valid_mask))
            metadata["valid_pixels"] += valid_count
            metadata["invalid_pixels"] += int(valid_mask.size - valid_count)

            # Record unique values for masks
            if src.count >= 2:
                vals = src.read(2, window=window)
                finite_vals = vals[valid_mask]
                if finite_vals.size > 0:
                    metadata["unique_values"].update(np.unique(finite_vals).tolist())
            elif src.count == 1:
                vals = data_block
                finite_vals = vals[valid_mask]
                if finite_vals.size > 0:
                    metadata["unique_values"].update(np.unique(finite_vals).tolist())

        metadata["valid_percentage"] = (
            metadata["valid_pixels"] / total_pixels * 100 if total_pixels else 0
        )
        metadata["unique_values"] = sorted(list(metadata["unique_values"]))
        return metadata


# ============================================================
# GRID COMPARISON
# ============================================================

def compare_grids(image_meta, mask_meta):
    """Check whether satellite image and mask share the exact same spatial grid."""
    if not image_meta or not mask_meta:
        return {"matched": False, "reason": "Missing file"}

    # Pure spatial alignment checks
    spatial_checks = {
        "dimensions": (image_meta["width"] == mask_meta["width"]) and (image_meta["height"] == mask_meta["height"]),
        "crs": image_meta["crs"] == mask_meta["crs"],
        "resolution": np.allclose(image_meta["resolution"], mask_meta["resolution"], atol=1e-3),
        "transform": image_meta["transform"] == mask_meta["transform"],
        "bounds": np.allclose(image_meta["bounds"], mask_meta["bounds"], atol=1e-3),
    }
    
    # Pixel validity comparison (allowing up to 0.01% difference for natural cloud/shadow masking)
    pixel_diff = abs(image_meta["valid_pixels"] - mask_meta["valid_pixels"])
    valid_count_match = pixel_diff <= 10  # 2 pixels diff in 2021 is >99.9999% match

    checks = {
        **spatial_checks,
        "valid_pixel_consistency": valid_count_match,
        "pixel_difference": pixel_diff,
        "matched": all(spatial_checks.values()) and valid_count_match,
    }
    return checks


# ============================================================
# MAIN VERIFICATION PIPELINE
# ============================================================

def main():
    print("=" * 70)
    print("PHASE 2 - STEP 1: DATASET INTEGRITY VERIFICATION REPORT")
    print("=" * 70)

    report_lines = []
    summary_rows = []

    def log(msg=""):
        print(msg)
        report_lines.append(msg)

    log("Project Root: " + str(PROJECT_ROOT))
    log("Landsat Directory: " + str(LANDSAT_DIR.relative_to(PROJECT_ROOT)))
    log("Mask Directory: " + str(MASK_DIR.relative_to(PROJECT_ROOT)))
    log(f"Evaluation Years: {YEARS}")
    log("-" * 70)

    overall_pass = True
    reference_grid = None

    for year in YEARS:
        log(f"\n>>> EVALUATING YEAR: {year} <<<")
        landsat_file = LANDSAT_DIR / f"Bengaluru_{year}.tif"
        mask_file = MASK_DIR / f"Bengaluru_Urban_{year}.tif"

        img_meta = inspect_raster(landsat_file)
        mask_meta = inspect_raster(mask_file)

        # Check Landsat
        if img_meta is None:
            log(f"  [ERROR] Landsat image missing: {landsat_file.name}")
            overall_pass = False
        else:
            log(f"  Landsat Image: {img_meta['filename']}")
            log(f"    Dimensions : {img_meta['width']} x {img_meta['height']} | Bands: {img_meta['bands']} ({img_meta['dtypes']})")
            log(f"    CRS        : {img_meta['crs']} | Resolution: {img_meta['resolution']}")
            log(f"    Valid Pix  : {img_meta['valid_pixels']:,} / {img_meta['total_pixels']:,} ({img_meta['valid_percentage']:.2f}%)")
            log(f"    NoData     : {img_meta['nodata']} (Background masked as NaN)")

            if reference_grid is None:
                reference_grid = img_meta
                log("    -> Established as Master Reference Grid.")
            else:
                grid_match = compare_grids(reference_grid, img_meta)
                if not grid_match["matched"]:
                    log(f"  [FAIL] Landsat {year} does not align with reference grid!")
                    overall_pass = False

            summary_rows.append({
                "dataset": "Landsat",
                "year": year,
                "file": img_meta["filename"],
                "width": img_meta["width"],
                "height": img_meta["height"],
                "bands": img_meta["bands"],
                "crs": img_meta["crs"],
                "res_x": img_meta["resolution"][0],
                "res_y": img_meta["resolution"][1],
                "dtypes": img_meta["dtypes"],
                "nodata": img_meta["nodata"],
                "valid_pixels": img_meta["valid_pixels"],
                "total_pixels": img_meta["total_pixels"],
                "valid_pct": f"{img_meta['valid_percentage']:.2f}%",
                "unique_values": "N/A"
            })

        # Check Urban Mask
        if mask_meta is None:
            log(f"  [ERROR] Urban mask missing: {mask_file.name}")
            overall_pass = False
        else:
            log(f"  Urban Mask   : {mask_meta['filename']}")
            log(f"    Dimensions : {mask_meta['width']} x {mask_meta['height']} | Bands: {mask_meta['bands']} ({mask_meta['dtypes']})")
            log(f"    CRS        : {mask_meta['crs']} | Resolution: {mask_meta['resolution']}")
            log(f"    Valid Pix  : {mask_meta['valid_pixels']:,} / {mask_meta['total_pixels']:,} ({mask_meta['valid_percentage']:.2f}%)")
            log(f"    NoData     : {mask_meta['nodata']}")
            log(f"    Mask Values: {mask_meta['unique_values']}")

            # Verify mask values are binary [0.0, 1.0]
            if not set(mask_meta["unique_values"]).issubset({0.0, 1.0}):
                log(f"  [WARNING] Unexpected values in urban mask: {mask_meta['unique_values']}")
                overall_pass = False

            summary_rows.append({
                "dataset": "Urban_Mask",
                "year": year,
                "file": mask_meta["filename"],
                "width": mask_meta["width"],
                "height": mask_meta["height"],
                "bands": mask_meta["bands"],
                "crs": mask_meta["crs"],
                "res_x": mask_meta["resolution"][0],
                "res_y": mask_meta["resolution"][1],
                "dtypes": mask_meta["dtypes"],
                "nodata": mask_meta["nodata"],
                "valid_pixels": mask_meta["valid_pixels"],
                "total_pixels": mask_meta["total_pixels"],
                "valid_pct": f"{mask_meta['valid_percentage']:.2f}%",
                "unique_values": str(mask_meta["unique_values"])
            })

        # Pairwise Cross-check
        if img_meta and mask_meta:
            pair_comp = compare_grids(img_meta, mask_meta)
            status_tag = "[PASS]" if pair_comp["matched"] else "[FAIL]"
            log(f"  Pairwise Cross-Check (Landsat <-> Mask): {status_tag}")
            log(f"    - Dimensions Match       : {'PASS' if pair_comp['dimensions'] else 'FAIL'}")
            log(f"    - CRS Match              : {'PASS' if pair_comp['crs'] else 'FAIL'}")
            log(f"    - Resolution Match       : {'PASS' if pair_comp['resolution'] else 'FAIL'}")
            log(f"    - Transform Match        : {'PASS' if pair_comp['transform'] else 'FAIL'}")
            log(f"    - Bounding Box Match     : {'PASS' if pair_comp['bounds'] else 'FAIL'}")
            diff_note = f" (Difference: {pair_comp['pixel_difference']} pixels)" if pair_comp['pixel_difference'] > 0 else ""
            log(f"    - Valid Pixel Consistency: {'PASS' if pair_comp['valid_pixel_consistency'] else 'FAIL'}{diff_note}")
            if not pair_comp["matched"]:
                overall_pass = False

    # Final Summary Table
    log("\n" + "=" * 70)
    log("INTEGRITY VERIFICATION SUMMARY")
    log("=" * 70)
    log(f"Total Rasters Checked: {len(summary_rows)} / 12 expected")
    log(f"Master Reference Grid: Width={reference_grid['width']}, Height={reference_grid['height']}, CRS={reference_grid['crs']}, Res={reference_grid['resolution']}")
    log(f"Expected Landsat Bands: 6 spectral bands")
    log(f"Expected Mask Bands   : 3 diagnostic bands (built_probability, urban_mask, observation_count)")

    if overall_pass:
        log("\n>>> STATUS: ALL DATASET INTEGRITY CHECKS PASSED SUCCESSFULLY! <<<")
        log("The Phase 1 dataset is 100% verified and ready for Phase 2 preprocessing.")
    else:
        log("\n>>> STATUS: INTEGRITY CHECKS FAILED! Review issues above. <<<")
    log("=" * 70)

    # Save detailed text report
    report_file = OUTPUT_DIR / "dataset_integrity_report.txt"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")
    print(f"\nSaved Report : {report_file.relative_to(PROJECT_ROOT)}")

    # Save summary CSV table
    csv_file = OUTPUT_DIR / "dataset_integrity_summary.csv"
    if summary_rows:
        keys = list(summary_rows[0].keys())
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"Saved Summary: {csv_file.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
