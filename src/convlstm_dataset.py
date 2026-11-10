
import argparse
import numpy as np
import torch

from pathlib import Path
from torch.utils.data import Dataset, DataLoader


class UrbanGrowthDataset(Dataset):

    def __init__(self, data_dir, split):

        self.data_dir = Path(data_dir)
        self.split = split.lower()

        if self.split not in ("train", "validation", "test"):
            raise ValueError(f"Invalid split: {split}")

        # Check if files are in split subfolder (e.g. data_dir/train/) or flat in data_dir
        split_dir = self.data_dir / self.split if (self.data_dir / self.split).exists() else self.data_dir
        files = sorted(split_dir.glob(f"{self.split}_*.npz"))

        if not files:
            files = sorted(self.data_dir.rglob(f"{self.split}_*.npz"))

        if not files:
            raise FileNotFoundError(
                f"No {self.split} NPZ files found in {self.data_dir}"
            )

        X_chunks = []
        y_chunks = []

        print(f"\nLoading {self.split.upper()} dataset...")

        for file in files:

            with np.load(file, allow_pickle=False) as data:

                if "X" not in data or "y" not in data:
                    raise KeyError(f"Missing X or y in {file}")

                X = data["X"]
                y = data["y"]

                if X.ndim != 5:
                    raise ValueError(f"Invalid X shape: {X.shape}")

                if y.ndim != 4:
                    raise ValueError(f"Invalid y shape: {y.shape}")

                if X.shape[0] != y.shape[0]:
                    raise ValueError("Input/target sample mismatch")

                if X.shape[1:] != (2, 64, 64, 6):
                    raise ValueError(f"Unexpected X shape: {X.shape}")

                if y.shape[1:] != (64, 64, 1):
                    raise ValueError(f"Unexpected y shape: {y.shape}")

                if not np.isfinite(X).all():
                    raise ValueError(f"Non-finite input values in {file}")

                if not np.isin(y, [0, 1]).all():
                    raise ValueError(f"Invalid target values in {file}")

                X_chunks.append(X)
                y_chunks.append(y)

                print(
                    f"  {file.name}: "
                    f"{X.shape[0]} samples"
                )

        self.X = np.concatenate(X_chunks, axis=0)
        self.y = np.concatenate(y_chunks, axis=0)

        print(f"Total samples: {len(self.X)}")
        print(f"X shape: {self.X.shape}")
        print(f"y shape: {self.y.shape}")

    def __len__(self):
        return len(self.X)

    def __getitem__(self, index):

        # Input: [T, H, W, C]
        x = torch.from_numpy(self.X[index])

        # Target: [H, W, 1] -> [1, H, W]
        y = torch.from_numpy(
            self.y[index]
        ).permute(2, 0, 1).contiguous()

        return x, y.float()


def create_dataloaders(data_dir, batch_size=8):

    train_dataset = UrbanGrowthDataset(
        data_dir, "train"
    )

    validation_dataset = UrbanGrowthDataset(
        data_dir, "validation"
    )

    test_dataset = UrbanGrowthDataset(
        data_dir, "test"
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=torch.cuda.is_available()
    )

    validation_loader = DataLoader(
        validation_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=0
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=0
    )

    return train_loader, validation_loader, test_loader


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data-dir",
        type=str,
        default="outputs/phase2/convlstm_patches"
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=8
    )

    args = parser.parse_args()

    print("=" * 60)
    print("CONVLSTM DATASET LOADER TEST")
    print("=" * 60)

    train_loader, val_loader, test_loader = create_dataloaders(
        args.data_dir,
        args.batch_size
    )

    print("\n" + "=" * 60)
    print("BATCH VALIDATION")
    print("=" * 60)

    for name, loader in [
        ("TRAIN", train_loader),
        ("VALIDATION", val_loader),
        ("TEST", test_loader)
    ]:

        x, y = next(iter(loader))

        print(f"\n{name}")

        print("Input shape :", tuple(x.shape))
        print("Target shape:", tuple(y.shape))

        assert x.shape[1:] == (2, 64, 64, 6)
        assert y.shape[1:] == (1, 64, 64)

    print("\nDATASET LOADER TEST PASSED")
