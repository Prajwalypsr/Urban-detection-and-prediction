import numpy as np
from pathlib import Path

# ============================================================
# PHASE 3 - TEMPORAL DATASET INSPECTION
# ============================================================

# Check outputs/phase2/convlstm_patches first (where create_convlstm_patches.py outputs),
# then fallback to data/patches
CANDIDATE_DIRS = [
    Path("outputs/phase2/convlstm_patches"),
    Path("data/patches"),
]

DATA_DIR = next((d for d in CANDIDATE_DIRS if d.exists() and list(d.rglob("*.npz"))), None)

print("=" * 65)
print("PHASE 3 - TEMPORAL DATASET INSPECTION")
print("=" * 65)

if DATA_DIR is None:
    raise FileNotFoundError(
        f"No NPZ files found in any expected directory: {CANDIDATE_DIRS}"
    )

print(f"Loading patches from: {DATA_DIR.resolve()}")

npz_files = sorted(DATA_DIR.rglob("*.npz"))
print(f"Total NPZ files found: {len(npz_files)}")

# Group by split (train, validation, test)
splits = {}
for file in npz_files:
    split_name = file.parent.name
    splits.setdefault(split_name, []).append(file)

for split_name, files in sorted(splits.items()):
    print("\n" + "=" * 65)
    print(f"SPLIT: {split_name.upper()} ({len(files)} chunk files)")
    print("=" * 65)

    total_samples = 0
    for idx, file in enumerate(files):
        with np.load(file, allow_pickle=False) as data:
            X = data["X"]
            y = data["y"]
            total_samples += X.shape[0]

            # Print detailed stats for the first chunk of each split, and summarize the rest
            if idx == 0:
                print(f"\nSample chunk: {file.name}")
                print(f"  Input  X shape : {X.shape} (dtype: {X.dtype})")
                print(f"         X min/max: [{np.nanmin(X):.4f}, {np.nanmax(X):.4f}]")
                print(f"  Target y shape : {y.shape} (dtype: {y.dtype})")
                print(f"         y min/max: [{np.nanmin(y)}, {np.nanmax(y)}]")
                print(f"         y unique : {np.unique(y).tolist()}")

    print(f"\nTotal samples in '{split_name}': {total_samples:,}")

print("\n" + "=" * 65)
print("DATASET INSPECTION COMPLETED SUCCESSFULLY")
print("=" * 65)
