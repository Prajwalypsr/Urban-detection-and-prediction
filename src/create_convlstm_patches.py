
from pathlib import Path
import csv
import json
import random

import numpy as np
import rasterio
from rasterio.windows import Window


# ---------------------------------------------------------
# PROJECT CONFIGURATION
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

NORMALIZED_DIR = ROOT / "data" / "processed" / "normalized"
LABEL_DIR = ROOT / "data" / "labels"

COMMON_MASK_PATH = (
    ROOT / "outputs" / "phase2" /
    "common_temporal_validity_mask.tif"
)

OUTPUT_DIR = ROOT / "outputs" / "phase2" / "convlstm_patches"

PATCH_SIZE = 64
STRIDE = 32
SPATIAL_TILE_SIZE = 256
CHUNK_SIZE = 128
RANDOM_SEED = 42

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

SEQUENCES = {
    "train": [
        ([2015, 2017], 2019),
        ([2017, 2019], 2021),
    ],
    "validation": [
        ([2019, 2021], 2023),
    ],
    "test": [
        ([2021, 2023], 2025),
    ],
}


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def get_tile_assignments(height, width):
    """Assign complete spatial tiles to separate data splits."""

    tiles = []

    for row in range(0, height, SPATIAL_TILE_SIZE):
        for col in range(0, width, SPATIAL_TILE_SIZE):
            tiles.append((row, col))

    random.seed(RANDOM_SEED)
    random.shuffle(tiles)

    total = len(tiles)
    train_end = int(total * 0.70)
    validation_end = train_end + int(total * 0.15)

    assignments = {}

    for tile in tiles[:train_end]:
        assignments[tile] = "train"

    for tile in tiles[train_end:validation_end]:
        assignments[tile] = "validation"

    for tile in tiles[validation_end:]:
        assignments[tile] = "test"

    return assignments


def flush_chunk(output_folder, split, chunk_number, x_buffer, y_buffer):
    """Save one chunk of ConvLSTM samples."""

    if not x_buffer:
        return

    x_array = np.stack(x_buffer).astype(np.float32)
    y_array = np.stack(y_buffer).astype(np.uint8)

    output_path = (
        output_folder /
        f"{split}_{chunk_number:04d}.npz"
    )

    np.savez_compressed(
        output_path,
        X=x_array,
        y=y_array
    )

    print(
        f"  Saved {output_path.name} | "
        f"X: {x_array.shape} | Y: {y_array.shape}"
    )

    x_buffer.clear()
    y_buffer.clear()


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():

    print("=" * 65)
    print("CONVLSTM PATCH GENERATION")
    print("=" * 65)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for split in SEQUENCES:
        split_dir = OUTPUT_DIR / split
        split_dir.mkdir(parents=True, exist_ok=True)

        # Remove old generated chunks to avoid mixing runs.
        for old_file in split_dir.glob("*.npz"):
            old_file.unlink()

    # -----------------------------------------------------
    # OPEN COMMON VALIDITY MASK
    # -----------------------------------------------------

    with rasterio.open(COMMON_MASK_PATH) as src:
        common_mask = src.read(1) == 1
        height = src.height
        width = src.width
        reference_crs = src.crs
        reference_transform = src.transform

    print(f"\nRaster dimensions: {height} x {width}")
    print(f"Common valid pixels: {int(common_mask.sum()):,}")

    # -----------------------------------------------------
    # CHECK ALL INPUT RASTERS
    # -----------------------------------------------------

    for year in YEARS:

        image_path = (
            NORMALIZED_DIR /
            f"Bengaluru_{year}_normalized.tif"
        )

        label_path = (
            LABEL_DIR /
            f"Bengaluru_Urban_{year}.tif"
        )

        if not image_path.exists():
            raise FileNotFoundError(image_path)

        if not label_path.exists():
            raise FileNotFoundError(label_path)

        with rasterio.open(image_path) as src:
            if src.count != 6:
                raise ValueError(
                    f"{year}: Expected 6 Landsat bands."
                )

            if (
                src.height != height
                or src.width != width
                or src.crs != reference_crs
                or src.transform != reference_transform
            ):
                raise ValueError(
                    f"{year}: Normalized raster grid mismatch."
                )

        with rasterio.open(label_path) as src:
            if (
                src.height != height
                or src.width != width
                or src.crs != reference_crs
                or src.transform != reference_transform
            ):
                raise ValueError(
                    f"{year}: Urban mask grid mismatch."
                )

    print("All input raster grids verified.")

    # -----------------------------------------------------
    # ASSIGN SPATIAL TILES
    # -----------------------------------------------------

    tile_assignments = get_tile_assignments(height, width)

    tile_counts = {
        "train": 0,
        "validation": 0,
        "test": 0,
    }

    for split in tile_assignments.values():
        tile_counts[split] += 1

    print("\nSpatial tile allocation:")

    for split, count in tile_counts.items():
        print(f"{split:12s}: {count} tiles")

    # -----------------------------------------------------
    # PROCESS EACH DATA SPLIT
    # -----------------------------------------------------

    manifest = {
        "project": "Bengaluru Urban Growth Prediction",
        "model": "ConvLSTM",
        "patch_size": PATCH_SIZE,
        "stride": STRIDE,
        "spatial_tile_size": SPATIAL_TILE_SIZE,
        "input_shape_per_sample": [2, 64, 64, 6],
        "target_shape_per_sample": [64, 64, 1],
        "input_bands": [
            "Blue", "Green", "Red",
            "NIR", "SWIR1", "SWIR2"
        ],
        "target_band": "urban_mask",
        "spatial_tile_counts": tile_counts,
        "splits": {},
    }

    for split, sequences in SEQUENCES.items():

        print(f"\n{'=' * 65}")
        print(f"PROCESSING: {split.upper()}")
        print(f"{'=' * 65}")

        split_dir = OUTPUT_DIR / split

        x_buffer = []
        y_buffer = []
        chunk_number = 0
        sample_count = 0
        skipped_count = 0

        metadata_path = split_dir / "metadata.csv"

        with metadata_path.open(
            "w", newline="", encoding="utf-8"
        ) as metadata_file:

            writer = csv.writer(metadata_file)

            writer.writerow([
                "sample_id",
                "input_year_1",
                "input_year_2",
                "target_year",
                "tile_row",
                "tile_col",
                "patch_row",
                "patch_col",
            ])

            # Open all required rasters for this split.
            required_years = sorted({
                year
                for inputs, target in sequences
                for year in inputs + [target]
            })

            image_sources = {}
            label_sources = {}

            try:
                for year in required_years:

                    image_sources[year] = rasterio.open(
                        NORMALIZED_DIR /
                        f"Bengaluru_{year}_normalized.tif"
                    )

                    label_sources[year] = rasterio.open(
                        LABEL_DIR /
                        f"Bengaluru_Urban_{year}.tif"
                    )

                # Visit only tiles assigned to this split.
                for (tile_row, tile_col), assigned_split in (
                    tile_assignments.items()
                ):

                    if assigned_split != split:
                        continue

                    tile_bottom = min(
                        tile_row + SPATIAL_TILE_SIZE,
                        height
                    )

                    tile_right = min(
                        tile_col + SPATIAL_TILE_SIZE,
                        width
                    )

                    # Every patch must remain inside its tile.
                    for row in range(
                        tile_row,
                        tile_bottom - PATCH_SIZE + 1,
                        STRIDE
                    ):

                        for col in range(
                            tile_col,
                            tile_right - PATCH_SIZE + 1,
                            STRIDE
                        ):

                            window = Window(
                                col,
                                row,
                                PATCH_SIZE,
                                PATCH_SIZE
                            )

                            validity = common_mask[
                                row:row + PATCH_SIZE,
                                col:col + PATCH_SIZE
                            ]

                            # Require complete temporal validity.
                            if not np.all(validity):
                                skipped_count += len(sequences)
                                continue

                            # Create samples for this patch.
                            for input_years, target_year in sequences:

                                input_frames = []

                                for year in input_years:

                                    image = image_sources[year].read(
                                        window=window
                                    )

                                    # Convert from (bands, H, W)
                                    # to (H, W, bands).
                                    image = np.transpose(
                                        image, (1, 2, 0)
                                    )

                                    if not np.all(np.isfinite(image)):
                                        raise ValueError(
                                            f"Unexpected invalid input "
                                            f"at {year}, row={row}, col={col}"
                                        )

                                    input_frames.append(image)

                                # X shape:
                                # (2, 64, 64, 6)
                                x_sample = np.stack(
                                    input_frames, axis=0
                                )

                                # Read band 2: urban_mask.
                                target = label_sources[
                                    target_year
                                ].read(
                                    2,
                                    window=window
                                )

                                if not np.all(np.isfinite(target)):
                                    skipped_count += 1
                                    continue

                                if not np.all(
                                    np.isin(target, [0, 1])
                                ):
                                    raise ValueError(
                                        f"Non-binary target values in "
                                        f"{target_year}, row={row}, col={col}"
                                    )

                                # Y shape:
                                # (64, 64, 1)
                                y_sample = target[..., np.newaxis]

                                x_buffer.append(x_sample)
                                y_buffer.append(y_sample)

                                sample_count += 1

                                writer.writerow([
                                    sample_count,
                                    input_years[0],
                                    input_years[1],
                                    target_year,
                                    tile_row,
                                    tile_col,
                                    row,
                                    col,
                                ])

                                if len(x_buffer) >= CHUNK_SIZE:

                                    flush_chunk(
                                        split_dir,
                                        split,
                                        chunk_number,
                                        x_buffer,
                                        y_buffer
                                    )

                                    chunk_number += 1

                # Save remaining samples.
                flush_chunk(
                    split_dir,
                    split,
                    chunk_number,
                    x_buffer,
                    y_buffer
                )

            finally:
                for src in image_sources.values():
                    src.close()

                for src in label_sources.values():
                    src.close()

        manifest["splits"][split] = {
            "sequences": [
                {
                    "input_years": inputs,
                    "target_year": target
                }
                for inputs, target in sequences
            ],
            "samples": sample_count,
            "skipped": skipped_count,
            "chunks": chunk_number + (1 if sample_count % CHUNK_SIZE else 0),
            "metadata": f"{split}/metadata.csv",
        }

        print(f"\n{split.upper()} summary:")
        print(f"Generated samples: {sample_count:,}")
        print(f"Skipped samples:   {skipped_count:,}")
        print(f"Saved chunks:      {manifest['splits'][split]['chunks']}")

    # -----------------------------------------------------
    # SAVE MANIFEST
    # -----------------------------------------------------

    manifest_path = OUTPUT_DIR / "patch_dataset_manifest.json"

    with manifest_path.open("w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=4)

    print("\n" + "=" * 65)
    print("PATCH GENERATION COMPLETED")
    print("=" * 65)

    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
