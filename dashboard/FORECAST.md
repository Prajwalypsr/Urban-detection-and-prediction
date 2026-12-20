# Urban Scope | 2027 outlook

The district map ranks 30 m cells classified below 0.5 in the 2025 Dynamic World annual built score. The two-year outcome is a score at or above 0.5 in 2027. A change can reflect surface mix, cloud coverage or classification error. There is no field verification of individual construction. Keep the imagery folder beside UrbanScope.html.

## Reading the map

Choose Predict for a relative ranking. Orange covers a user-selected fraction of eligible land. Choose Check predictions to replay two-year tests and inspect errors. On Satellite view, switch between the starting and outcome images. Analytics includes a separate 10 m pilot under Seasonal pilot. The pilot samples 15 sites of 1.44 km² each. Site numbers follow the order in each selector. Use the centre coordinates to match locations.

| Target | Existing precision | XGBoost precision | XGBoost recall | Top 1% precision | Top 1% recall |
|---|---:|---:|---:|---:|---:|
| 2025 | 50.48% | 50.80% | 52.99% | 73.51% | 7.67% |
| Jan–Nov 2026 | 47.94% | 48.23% | 51.53% | 73.32% | 7.83% |

The first three metrics use the highest-ranked 10% of eligible cells. The gains are small. Years overlap and were previously examined. No statistical significance or future reliability is established. Compare the stored exact values in benchmark/district.json. A higher inspection threshold misses more changes. Forecast area failed the benchmark against recent historical additions and the 20% error rule taken together. Observed rates by rank group changed by more than five percentage points. The dashboard withholds individual probabilities.

## Validation

For each forecast origin, train only on pairs whose outcome year has ended by that origin. Sample up to 90,000 eligible cells per pair with matching deterministic seeds. Use the complete eligible district for testing. Compare mean average precision for 2021–24. Only promote a challenger if it beats the incumbent on that mean and on average precision and top-decile precision in both later checks. Also require both metrics to beat the simple latest-score ranking on buffered held-out blocks, using separate fits. The incumbent comparison is district-wide. Block sizes are 192 cells with a 17-cell inward margin. These retrospective checks use current versions of historical datasets. Publication vintages are not guaranteed.

XGBoost, LightGBM and random forest use historical built scores, local growth, Landsat bands and indices, 2017 mapped major road and subway distances, SRTM elevation and slope, static 2015 WorldPop estimates and previous-year VIIRS night lights. Only the 2017 transport snapshot is used so later map edits and future infrastructure plans cannot enter the model. Transport is clipped near the study boundary and historical coverage may be incomplete. Planned corridors, legal protection and zoning are absent.

The separate 10 m experiment uses three annual frames with Jan–May and Jun–Dec built means, yearly built, water, tree and bare scores. Missing observations carry a -1 marker. The 15 plots were selected using 2015 coverage. Four entire sites are excluded from all 2023–25 pilot fits. LightGBM beat the simple ranking and a small ConvLSTM on average precision for each test. The 2027 pilot refits on all 15 sites using pairs ending through 2025. Selection and evaluation use the same four sites, so this is exploratory. The two resolutions have different samples and cannot be compared directly.

Open Buildings Temporal supplies a second 2021–23 score comparison. It shares Sentinel-2 imagery with Dynamic World. Sentinel-1 VV provides a separate sensor comparison across all 15 sites using January–April medians in 2023 and 2025. Neither check supplies verified building labels.

## Reproduction

From the project root use the project Python environment. Keep the original imagery, data, src, dashboard/before_review templates, Node and Chrome. Earth Engine authorization is needed only for collection. Use cached data/drivers_v2 for an exact replay.

```text
python dashboard/drivers.py
python dashboard/roads.py
python dashboard/panel_collect.py
python dashboard/radar.py
```

Then run the following with the existing annual and Landsat rasters. The original benchmark remains in dashboard/review_data. The active model, tests and ranking are in dashboard/benchmark and dashboard/benchmark/selected. The browser checks verify map counts, both imagery dates, site selectors and viewport sizes before replacing the local dashboard files.

```text
python dashboard/review.py
python dashboard/challenge.py
python dashboard/seasonal.py
python dashboard/pilot.py
python dashboard/publish_review.py
streamlit run dashboard/app.py
```

Archive the current ranking before scoring against unseen full-year 2027 data. Do not tune on that year before recording the result.

## Sources

- [OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright) via Overpass
- [WorldPop, University of Southampton](https://www.worldpop.org/) and [VIIRS monthly composites](https://developers.google.com/earth-engine/datasets/catalog/NOAA_VIIRS_DNB_MONTHLY_V1_VCMCFG)
- [NASA SRTM](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003), USGS Landsat, modified Copernicus Sentinel-1 and Sentinel-2 data
- [Dynamic World, Google and WRI](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_DYNAMICWORLD_V1) and [Google Open Buildings Temporal](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_Research_open-buildings-temporal_v1)

## Spatial GRU experiment

The three-frame spatial gated recurrent network uses neighbourhood built scores, Landsat indices, terrain, transport, population and lights. Two output heads learn the built threshold event and the continuous built score. The missing 2016 Landsat frame is explicitly masked with a sentinel value. Training uses only outcomes available at each forecast origin. Buffered spatial checks use the same evaluation cells as XGBoost.

The experiment did not pass the promotion comparison. XGBoost remains the default. Use Check predictions and select Spatial GRU to inspect historical errors. Analytics shows both methods. The neural forecast is experimental and is not the published forecast.

Run the experiment with the project GPU environment using python dashboard/latent.py. Run python dashboard/test_latent.py for unit tests. Rebuild the dashboard using python dashboard/publish_review.py after comparison.json has been generated. GPU training uses fixed seeds and deterministic convolution settings, with results potentially varying across hardware and library versions.
