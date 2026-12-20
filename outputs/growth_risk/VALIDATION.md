# Bengaluru 2027 growth likelihood

## Interpretation

The dashboard ranks 30 m cells classified as non-built in 2025 by how likely they are to cross the Dynamic World built threshold by 2027. Orange covers the highest-ranked tenth. This fixed share is for prioritising areas to inspect. It cannot estimate total expansion. A cell can include mixed land cover. Imagery alone does not establish that construction took place.

The analysis uses 7 training windows with 90,000 sampled cells per window. Forecast origins are 2017, 2018, 2019, 2020, 2021, 2022, 2023. Locations can repeat over time. The study has far fewer independent dates than individual cells.

## Model selection

The comparison used mean average precision across 2021–2024, with one vote per target year. Training on alternate years scored 0.4096 and annual training scored 0.4131. The dashboard uses spectral_annual. The 2025 test was examined during development and should be treated as a retrospective benchmark. January–November 2026 was excluded from selection.

## Backtests

Each row trains only on examples whose outcome was available by the origin year. For example, the 2025 test uses inputs through 2023 and training labels through 2023. The forecast issued from the 2025 baseline uses labels through 2025. No 2026 or 2027 labels enter this forecast.

Precision is the share of flagged cells that actually crossed the threshold. Recall is the share of all threshold crossings captured. The simple baseline flags the same number by ranking the latest Dynamic World built score. Average precision (AP) summarises ranking across cutoffs. The no-change rule flags no gains, so its gain recall is zero. A lower Brier score indicates smaller squared error for binary outcomes.

| Target | Gain rate | Precision at top 10% | Baseline precision | Recall | AP | Baseline AP | Brier | No-change Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 6.5% | 35.8% | 35.8% | 55.4% | 0.352 | 0.361 | 0.0488 | 0.0646 |
| 2022 | 5.3% | 31.0% | 30.0% | 58.6% | 0.325 | 0.311 | 0.0434 | 0.0529 |
| 2023 | 7.6% | 43.3% | 41.5% | 56.6% | 0.448 | 0.414 | 0.0525 | 0.0765 |
| 2024 | 9.9% | 54.0% | 52.6% | 54.3% | 0.528 | 0.508 | 0.0657 | 0.0994 |
| 2025 | 9.6% | 50.5% | 48.0% | 52.7% | 0.502 | 0.457 | 0.0634 | 0.0959 |
| 2025 spatial | 8.0% | 43.8% | 41.8% | 54.7% | 0.446 | 0.404 | 0.0553 | 0.0801 |
| 2026 Jan–Nov | 9.4% | 47.9% | 44.9% | 51.2% | 0.476 | 0.419 | 0.0624 | 0.0936 |

The spatial row retrains with one fifth of geographic blocks excluded and scores only their interiors. Blocks span 5.76 km with 510 m margins on either side of boundaries. The 2026 check uses January through November, so seasonality and incomplete coverage limit comparability. Annual windows overlap and model selection used historical results. These tests are retrospective evidence, not independent proof of future performance.

## Equal-sized alert lists on the original ConvLSTM test patches

The test below reuses the prior evaluation's overlapping patch observations. It is separate from the district-wide results above. The new model can learn from earlier years in these locations. Use the spatial row above for the unseen-area check.

| Method | Alerts | Hits | Precision | Recall |
|---|---:|---:|---:|---:|
| ConvLSTM | 29,667 | 11,078 | 37.3% | 18.6% |
| Latest built score | 29,667 | 16,497 | 55.6% | 27.7% |
| Boosted trees | 29,667 | 17,471 | 58.9% | 29.3% |

## 2025 sensitivity to the area flagged

| Share flagged | Precision | Recall |
|---|---:|---:|
| 1% | 72.7% | 7.6% |
| 5% | 60.7% | 31.6% |
| 10% | 50.5% | 52.7% |
| 20% | 36.6% | 76.4% |
| 30% | 28.1% | 87.9% |

Resampling 5.76 km blocks 3,000 times gave a 95% bootstrap interval of 1.58 to 3.37 percentage points for the 2025 precision difference against the latest-score baseline at the top 10%. This describes geographic variation in this test. It does not include temporal uncertainty, retraining variation or label error.

## Sources and limitations

The histogram gradient boosting model uses the current and two-year-prior Dynamic World built scores, nearby development density and change, distance to existing development, and Landsat 8/9 January–April surface reflectance and spectral indices. Dynamic World scores are averaged over time and aggregated to 30 m. The built threshold is 0.5. Dynamic World coverage in 2015 begins partway through the year. Roads, permits, zoning, protected-land restrictions and economic shocks are not modelled explicitly. Independently check local plans and reference imagery before using a highlighted area for decisions.

## Reproduction

From the project root use the project's Python environment. The scripts growth_annual.py and growth_landsat.py in src retrieve missing observations only. To reproduce schedule selection run growth_spectral.py once without arguments and once with --annual, then growth_extra_test.py and growth_select.py before regenerating the selected outputs. Run the following after data preparation.

```text
python src/growth_spectral.py --annual

python src/growth_compare.py spectral_annual
python src/growth_robustness.py spectral_annual
python src/growth_report.py spectral_annual
python dashboard/atlas.py
streamlit run dashboard/app.py
```

The deployed model, score rasters, training dates, matched comparison and metrics are in outputs/growth_risk/spectral_annual. Missing scores use -9999. Scores are used for ranking and should not be interpreted as individually calibrated probabilities.
