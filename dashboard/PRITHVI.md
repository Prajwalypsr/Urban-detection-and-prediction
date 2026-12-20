# Prithvi pilot

Frozen IBM/NASA Prithvi EO 2.0 100M TL features were tested on 15 fixed 30 m windows. Four entire sites were withheld. Both arms use the same LightGBM settings, labels and dates. The augmented arm adds embeddings from the current and two-year-earlier HLS frames and their difference.

| Target | Spectral AP | Prithvi AP | Spectral P@10% | Prithvi P@10% |
|---|---:|---:|---:|---:|
| 2023 | 0.2828 | 0.2404 | 21.43% | 19.41% |
| 2024 | 0.2790 | 0.3352 | 22.18% | 22.91% |
| 2025 | 0.1801 | 0.1624 | 15.67% | 16.98% |
| 2026* | 0.2080 | 0.1796 | 12.24% | 13.54% |

*2026 labels cover January–November. AP is average precision across the ranking. P@10% is the fraction of flagged cells classified as new built-up.

The pilot is exploratory. The same four sites were evaluated across years and are not an independent district-wide sample. The model was not promoted. The experiment compares against a spectral-only LightGBM model, so its scores cannot be directly compared with district-wide XGBoost. Dynamic World labels are satellite classifications and may contain errors. Pretraining overlap with the study region has not been ruled out.

## Reproduce

Use the project Python environment plus a separate environment with TerraTorch 1.2.1 and compatible PyTorch. Earth Engine access is required for collection. Prithvi downloads pretrained weights from the IBM/NASA Hugging Face repository on first use. A CUDA GPU is required by this script.

~~~text
python dashboard/hls_collect.py
python dashboard/prithvi_test.py
python dashboard/prithvi_report.py
~~~

The cached HLS windows are in data/hls_prithvi. The exact metrics are in dashboard/benchmark/prithvi/comparison.json.

## Next experiment

Collect independently checked building-change labels across more geographically separated sites. Reserve a new set of sites before tuning. Compare the augmented model with the full XGBoost feature set on identical cells and dates before considering district deployment.
