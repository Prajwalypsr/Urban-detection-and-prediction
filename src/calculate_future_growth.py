#!/usr/bin/env python3
"""
Compare the observed 2025 Bengaluru urban mask with the ConvLSTM 2027 forecast.

The comparison is restricted to pixels marked valid in the Phase 2 common
temporal validity mask and predicted in the Phase 4 forecast raster.
"""

import argparse
import csv
from pathlib import Path

import numpy as np
import rasterio


def parse_args():
    parser = argparse.ArgumentParser(
        description="Calculate 2025-to-2027 predicted urban growth statistics."
    )
    parser.add_argument(
        "--actual-2025",
        default="data/labels/Bengaluru_Urban_2025.tif",
        help="2025 urban label GeoTIFF (urban mask is band 2, as in Phase 2).",
    )
    parser.add_argument(
        "--predicted-2027",
        default="outputs/phase4/future_urban_mask.tif",
        help="Phase 4 predicted binary urban mask GeoTIFF.",
    )
    parser.add_argument(
        "--valid-mask",
        default="outputs/phase2/common_temporal_validity_mask.tif",
        help="Phase 2 common temporal validity mask; 1 means valid.",
    )
    parser.add_argument(
        "--output",
        default="outputs/phase4/urban_growth_statistics.csv",
        help="Output CSV path.",
    )
    return parser.parse_args()


def check_same_grid(reference, candidate, name):
    if (
        candidate.width != reference.width
        or candidate.height != reference.height
        or candidate.crs != reference.crs
        or candidate.transform != reference.transform
    ):
        raise ValueError(
            f"{name} does not match the prediction raster grid "
            "(dimensions, CRS, or transform differ)."
        )


def pixel_area_km2(src):
    """Return pixel area in km² for projected CRSs with known linear units."""
    if src.crs is None or not src.crs.is_projected:
        return None

    try:
        from pyproj import CRS

        crs = CRS.from_user_input(src.crs)
        factor = crs.axis_info[0].unit_conversion_factor
        if factor is None:
            return None
        transform = src.transform
        area_in_crs_units = abs(
            transform.a * transform.e - transform.b * transform.d
        )
        return area_in_crs_units * (factor ** 2) / 1_000_000.0
    except Exception:
        return None


def main():
    args = parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with (
        rasterio.open(args.predicted_2027) as predicted_src,
        rasterio.open(args.actual_2025) as actual_src,
        rasterio.open(args.valid_mask) as valid_src,
    ):
        check_same_grid(predicted_src, actual_src, "2025 urban label")
        check_same_grid(predicted_src, valid_src, "Common validity mask")

        if actual_src.count < 2:
            raise ValueError(
                "The 2025 urban label raster must contain band 2, "
                "which is the urban mask used by Phase 2."
            )

        predicted = predicted_src.read(1)
        actual = actual_src.read(2)
        valid = valid_src.read(1) == 1

        forecast_covered = predicted != 255
        comparison = valid & forecast_covered

        if not np.any(comparison):
            raise RuntimeError("No pixels are available for the 2025–2027 comparison.")

        actual_values = actual[comparison]
        predicted_values = predicted[comparison]

        if not np.isin(actual_values, [0, 1]).all():
            raise ValueError("2025 urban mask contains values other than 0 and 1.")
        if not np.isin(predicted_values, [0, 1]).all():
            raise ValueError("2027 prediction mask contains values other than 0 and 1.")

        actual_urban = actual_values == 1
        predicted_urban = predicted_values == 1

        stable_urban = int(np.count_nonzero(actual_urban & predicted_urban))
        newly_urban = int(np.count_nonzero(~actual_urban & predicted_urban))
        predicted_nonurban = int(np.count_nonzero(~predicted_urban))
        urban_to_nonurban = int(np.count_nonzero(actual_urban & ~predicted_urban))
        stable_nonurban = int(np.count_nonzero(~actual_urban & ~predicted_urban))

        total = int(comparison.sum())
        actual_urban_count = int(actual_urban.sum())
        predicted_urban_count = int(predicted_urban.sum())
        net_change = predicted_urban_count - actual_urban_count

        pixel_km2 = pixel_area_km2(predicted_src)

        def area(count):
            return count * pixel_km2 if pixel_km2 is not None else None

        actual_pct = 100.0 * actual_urban_count / total
        predicted_pct = 100.0 * predicted_urban_count / total
        net_change_pct_points = predicted_pct - actual_pct
        relative_growth_pct = (
            100.0 * net_change / actual_urban_count
            if actual_urban_count else None
        )

        rows = [
            ("comparison_period", "2025_to_2027"),
            ("comparison_valid_pixels", total),
            ("actual_2025_urban_pixels", actual_urban_count),
            ("predicted_2027_urban_pixels", predicted_urban_count),
            ("actual_2025_urban_percentage", f"{actual_pct:.6f}"),
            ("predicted_2027_urban_percentage", f"{predicted_pct:.6f}"),
            ("net_urban_pixel_change", net_change),
            ("urban_percentage_point_change", f"{net_change_pct_points:.6f}"),
            (
                "net_urban_growth_percentage_vs_2025",
                f"{relative_growth_pct:.6f}" if relative_growth_pct is not None else "",
            ),
            ("stable_urban_pixels", stable_urban),
            ("newly_urbanized_predicted_pixels", newly_urban),
            ("urban_to_nonurban_predicted_pixels", urban_to_nonurban),
            ("stable_nonurban_pixels", stable_nonurban),
            ("predicted_nonurban_pixels", predicted_nonurban),
            ("pixel_area_km2", f"{pixel_km2:.12f}" if pixel_km2 is not None else ""),
            ("actual_2025_urban_area_km2", f"{area(actual_urban_count):.6f}" if pixel_km2 is not None else ""),
            ("predicted_2027_urban_area_km2", f"{area(predicted_urban_count):.6f}" if pixel_km2 is not None else ""),
            ("net_urban_area_change_km2", f"{area(net_change):.6f}" if pixel_km2 is not None else ""),
            ("newly_urbanized_predicted_area_km2", f"{area(newly_urban):.6f}" if pixel_km2 is not None else ""),
            ("area_note", "Area is reported only when the raster CRS is projected with known linear units."),
            ("interpretation_note", "2027 values are model predictions, not observed ground truth."),
        ]

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["metric", "value"])
        writer.writerows(rows)

    print("=" * 68)
    print("BENGALURU URBAN GROWTH STATISTICS: 2025 vs PREDICTED 2027")
    print("=" * 68)
    print(f"Comparison pixels:             {total:,}")
    print(f"Observed 2025 urban pixels:     {actual_urban_count:,} ({actual_pct:.2f}%)")
    print(f"Predicted 2027 urban pixels:    {predicted_urban_count:,} ({predicted_pct:.2f}%)")
    print(f"Net urban pixel change:         {net_change:+,}")
    print(f"Percentage-point change:       {net_change_pct_points:+.2f}")
    if relative_growth_pct is not None:
        print(f"Net growth vs 2025:              {relative_growth_pct:+.2f}%")
    print(f"Newly urbanized predicted:      {newly_urban:,}")
    print(f"Urban-to-non-urban predicted:   {urban_to_nonurban:,}")
    if pixel_km2 is not None:
        print(f"Net urban area change:          {area(net_change):+.4f} km²")
    else:
        print("Area in km²:                    Not calculated (projected CRS units unavailable)")
    print(f"\nCSV saved: {output_path}")
    print("\nNOTE: 2027 figures are forecasts, not observed measurements.")


if __name__ == "__main__":
    main()
