
from pathlib import Path
import json

# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

LANDSAT_DIR = ROOT / "data" / "processed" / "landsat"
MASK_DIR = ROOT / "data" / "labels"

OUTPUT_DIR = ROOT / "outputs" / "phase2"

YEARS = [2015, 2017, 2019, 2021, 2023, 2025]

# Two historical observations predict the next observation.
SPLITS = {
    "train": [
        {
            "input_years": [2015, 2017],
            "target_year": 2019
        },
        {
            "input_years": [2017, 2019],
            "target_year": 2021
        }
    ],

    "validation": [
        {
            "input_years": [2019, 2021],
            "target_year": 2023
        }
    ],

    "test": [
        {
            "input_years": [2021, 2023],
            "target_year": 2025
        }
    ]
}


# ============================================================
# FILE VALIDATION
# ============================================================

def validate_files():

    missing = []

    for year in YEARS:

        image = LANDSAT_DIR / f"Bengaluru_{year}.tif"
        mask = MASK_DIR / f"Bengaluru_Urban_{year}.tif"

        if not image.exists():
            missing.append(str(image))

        if not mask.exists():
            missing.append(str(mask))

    if missing:
        raise FileNotFoundError(
            "Missing dataset files:\n" + "\n".join(missing)
        )


# ============================================================
# SPLIT VALIDATION
# ============================================================

def validate_splits():

    for split_name, sequences in SPLITS.items():

        for sequence in sequences:

            input_years = sequence["input_years"]
            target_year = sequence["target_year"]

            if len(input_years) != 2:
                raise ValueError(
                    f"{split_name}: Expected exactly 2 input years"
                )

            if not all(
                year in YEARS for year in input_years
            ):
                raise ValueError(
                    f"{split_name}: Invalid input year"
                )

            if target_year not in YEARS:
                raise ValueError(
                    f"{split_name}: Invalid target year"
                )

            if not max(input_years) < target_year:
                raise ValueError(
                    f"{split_name}: Target must follow inputs"
                )


# ============================================================
# MAIN
# ============================================================

def main():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    validate_files()
    validate_splits()

    configuration = {
        "project": "Bengaluru Urban Growth Prediction",
        "phase": "Phase 2",
        "step": "Dataset Splitting",
        "model": "ConvLSTM",
        "strategy": "Chronological sequence-to-one",
        "input_timesteps": 2,
        "input_bands": 6,
        "target_band": "urban_mask",
        "years": YEARS,
        "splits": SPLITS
    }

    output_file = OUTPUT_DIR / "dataset_splits.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            configuration,
            file,
            indent=4
        )

    print("=" * 65)
    print("BENGALURU URBAN GROWTH - DATASET SPLITTING")
    print("=" * 65)

    for split_name, sequences in SPLITS.items():

        print(f"\n{split_name.upper()}")

        for index, sequence in enumerate(sequences, start=1):

            inputs = sequence["input_years"]
            target = sequence["target_year"]

            print(
                f"Sequence {index}: "
                f"{inputs[0]} + {inputs[1]} "
                f"-> {target}"
            )

    print("\n" + "=" * 65)
    print("DATASET SPLIT VALIDATION SUCCESSFUL")
    print("=" * 65)

    print("\nConfiguration saved:")
    print(output_file)


if __name__ == "__main__":
    main()
