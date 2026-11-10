
from pathlib import Path
import csv
import json

import numpy as np


ROOT = Path(__file__).resolve().parent.parent

PATCH_DIR = ROOT / "outputs" / "phase2" / "convlstm_patches"

PATCH_SIZE = 64
STRIDE = 32
TILE_SIZE = 256

EXPECTED_SEQUENCES = {
    "train": {
        ((2015, 2017), 2019),
        ((2017, 2019), 2021),
    },
    "validation": {
        ((2019, 2021), 2023),
    },
    "test": {
        ((2021, 2023), 2025),
    },
}

def main():

    print("=" * 65)
    print("CONVLSTM PATCH DATASET VALIDATION")
    print("=" * 65)

    manifest_path = PATCH_DIR / "patch_dataset_manifest.json"

    with manifest_path.open(encoding="utf-8") as file:
        manifest = json.load(file)

    split_tiles = {}
    total_samples = 0

    for split in ["train", "validation", "test"]:

        print(f"\n{'=' * 65}")
        print(f"VALIDATING: {split.upper()}")
        print(f"{'=' * 65}")

        split_dir = PATCH_DIR / split
        metadata_path = split_dir / "metadata.csv"

        if not metadata_path.exists():
            raise FileNotFoundError(metadata_path)

        with metadata_path.open(
            newline="", encoding="utf-8"
        ) as file:
            metadata = list(csv.DictReader(file))

        chunks = sorted(split_dir.glob("*.npz"))

        if not chunks:
            raise ValueError(f"No NPZ chunks found for {split}")

        metadata_count = len(metadata)
        chunk_count = 0

        total_positive = 0
        total_negative = 0

        seen_tiles = set()
        seen_samples = set()
        sequence_counts = {}

        for chunk_path in chunks:

            with np.load(chunk_path, allow_pickle=False) as data:

                if "X" not in data or "y" not in data:
                    raise ValueError(
                        f"{chunk_path.name}: Missing X or y"
                    )

                X = data["X"]
                y = data["y"]

            if X.ndim != 5:
                raise ValueError(
                    f"{chunk_path.name}: Invalid X dimensions {X.shape}"
                )

            if y.ndim != 4:
                raise ValueError(
                    f"{chunk_path.name}: Invalid y dimensions {y.shape}"
                )

            if X.shape[1:] != (2, 64, 64, 6):
                raise ValueError(
                    f"{chunk_path.name}: Unexpected X shape {X.shape}"
                )

            if y.shape[1:] != (64, 64, 1):
                raise ValueError(
                    f"{chunk_path.name}: Unexpected y shape {y.shape}"
                )

            if X.shape[0] != y.shape[0]:
                raise ValueError(
                    f"{chunk_path.name}: X/y sample count mismatch"
                )

            if not np.all(np.isfinite(X)):
                raise ValueError(
                    f"{chunk_path.name}: Non-finite input values"
                )

            if not np.all(np.isin(y, [0, 1])):
                raise ValueError(
                    f"{chunk_path.name}: Target contains values other than 0 and 1"
                )

            total_positive += int(np.count_nonzero(y == 1))
            total_negative += int(np.count_nonzero(y == 0))

            chunk_count += X.shape[0]

        if chunk_count != metadata_count:
            raise ValueError(
                f"{split}: Chunk samples ({chunk_count}) "
                f"do not match metadata rows ({metadata_count})"
            )

        # Validate each metadata record.
        for row in metadata:

            input_year_1 = int(row["input_year_1"])
            input_year_2 = int(row["input_year_2"])
            target_year = int(row["target_year"])

            sequence = (
                (input_year_1, input_year_2),
                target_year
            )

            if sequence not in EXPECTED_SEQUENCES[split]:
                raise ValueError(
                    f"{split}: Unexpected sequence {sequence}"
                )

            sequence_counts[sequence] = (
                sequence_counts.get(sequence, 0) + 1
            )

            tile_row = int(row["tile_row"])
            tile_col = int(row["tile_col"])
            patch_row = int(row["patch_row"])
            patch_col = int(row["patch_col"])

            tile_key = (tile_row, tile_col)
            seen_tiles.add(tile_key)

            # Patch must stay inside its assigned tile.
            if not (
                tile_row <= patch_row
                and tile_col <= patch_col
                and patch_row + PATCH_SIZE <= tile_row + TILE_SIZE
                and patch_col + PATCH_SIZE <= tile_col + TILE_SIZE
            ):
                raise ValueError(
                    f"{split}: Patch crosses its spatial tile boundary"
                )

            # Confirm patch stride alignment.
            if (
                (patch_row - tile_row) % STRIDE != 0
                or (patch_col - tile_col) % STRIDE != 0
            ):
                raise ValueError(
                    f"{split}: Invalid patch stride alignment"
                )

            sample_key = (
                input_year_1,
                input_year_2,
                target_year,
                patch_row,
                patch_col,
            )

            if sample_key in seen_samples:
                raise ValueError(
                    f"{split}: Duplicate patch metadata found"
                )

            seen_samples.add(sample_key)

        split_tiles[split] = seen_tiles

        total_pixels = total_positive + total_negative

        if total_pixels == 0:
            raise ValueError(f"{split}: No target pixels found")

        urban_percentage = (
            total_positive / total_pixels
        ) * 100

        non_urban_percentage = (
            total_negative / total_pixels
        ) * 100

        print(f"Samples:              {chunk_count:,}")
        print(f"NPZ chunks:           {len(chunks)}")
        print(f"Spatial tiles:        {len(seen_tiles)}")
        print(f"Urban pixels:         {total_positive:,}")
        print(f"Non-urban pixels:     {total_negative:,}")
        print(f"Urban percentage:     {urban_percentage:.2f}%")
        print(f"Non-urban percentage: {non_urban_percentage:.2f}%")

        print("\nSequence distribution:")

        for sequence, count in sorted(sequence_counts.items()):
            print(
                f"Input {sequence[0]} -> Target {sequence[1]}: "
                f"{count:,} samples"
            )

        total_samples += chunk_count

        print(f"\n{split.upper()} VALIDATION PASSED")

    # -----------------------------------------------------
    # CHECK SPATIAL SEPARATION
    # -----------------------------------------------------

    print("\n" + "=" * 65)
    print("SPATIAL LEAKAGE CHECK")
    print("=" * 65)

    train_tiles = split_tiles["train"]
    validation_tiles = split_tiles["validation"]
    test_tiles = split_tiles["test"]

    train_validation = train_tiles & validation_tiles
    train_test = train_tiles & test_tiles
    validation_test = validation_tiles & test_tiles

    print(f"Train/Validation overlap: {len(train_validation)}")
    print(f"Train/Test overlap:       {len(train_test)}")
    print(f"Validation/Test overlap:  {len(validation_test)}")

    if train_validation or train_test or validation_test:
        raise ValueError("Spatial leakage detected!")

    print("Spatial separation PASSED.")

    # -----------------------------------------------------
    # FINAL SUMMARY
    # -----------------------------------------------------

    print("\n" + "=" * 65)
    print("FINAL DATASET VALIDATION")
    print("=" * 65)

    print(f"Total samples: {total_samples:,}")
    print("Input shape:   (2, 64, 64, 6)")
    print("Target shape:  (64, 64, 1)")
    print("Input values:  All finite")
    print("Target values: Binary (0 and 1)")
    print("Metadata:      Consistent")
    print("Spatial split: No tile overlap")

    print("\nALL CONVLSTM PATCH VALIDATION CHECKS PASSED.")


if __name__ == "__main__":
    main()
