from pathlib import Path
import json
base=Path(__file__).resolve().parent
r=json.loads((base/'benchmark/selected/results.json').read_text(encoding='utf8'))
rows=[]
for year in ['2025','2026']:
    test=r['tests'][year]
    m=test['models'][r['winner']]['budget']['10']
    b=test['models'][0]['budget']['10']
    rows.append(f"| {year}{'*' if year=='2026' else ''} | {m['precision']:.2%} | {m['recall']:.2%} | {b['precision']:.2%} |")
text="""# Urban Scope — Final MCA project guide

## Aim

Detect historical changes in Bengaluru Urban District's built-up land and rank 30 m cells for possible conversion over two years. The 2027 outlook uses the 2025 baseline. The system supports exploration and research. It does not verify individual buildings or guarantee construction.

## Scope and deliverables

| Module | Demonstration |
|---|---|
| Satellite | Browse 2015–2026 composites and compare dates |
| Growth | Inspect satellite-classified built-up changes |
| Compare | Compare two dates at the same location |
| Predict | View ranked potential growth from 2025 to 2027 |
| Check predictions | Replay historical forecasts and inspect errors |
| Analytics | Review area trends, model comparisons and limitations |

## Method

~~~mermaid
flowchart TD
  A[Satellite observations] --> B[Annual built scores and spectral features]
  C[Terrain and dated transport data] --> D[Feature preparation]
  B --> D
  D --> E[XGBoost ranking]
  E --> F[2027 outlook]
  E --> G[Historical replays]
  G --> H[Precision and recall]
~~~

Dynamic World annual built scores are thresholded at 0.5 for the target. A cell qualifies for a growth event if it starts below the threshold and reaches it two years later. Satellite labels can change due to surface mix, season or classification error. Landsat features and geographic drivers supplement the historical built scores. Historical tests use training targets available by each forecast origin. Buffered blocks provide a separate spatial check. Dataset publication vintages are not fully controlled.

## Results at top 10% coverage

| Target | XGBoost precision | XGBoost recall | Latest-score baseline precision |
|---|---:|---:|---:|
"""+"\n".join(rows)+"""

*2026 covers January–November. Precision is correct flags divided by all flags. Recall is correct flags divided by all observed eligible changes. These are retrospective results on satellite labels. The same district and overlapping years limit independence.

XGBoost remains the district model. Spatial GRU and the 15-site Prithvi experiment are research comparisons. The 10 m seasonal pilot is a separate study. Its scores cannot be directly compared with district-wide results. Exact future area and individual probabilities remain withheld.

## Five-minute demonstration

1. Open Satellite. Select 2015 and 2025 and use the date comparison at one location.
2. Open Growth. Explain a cell that changed from non-built to built.
3. Open Compare. Select two years and move the divider.
4. Open Predict. Explain orange flags and change the selected share from 10% to 1%.
5. Open Check predictions. Choose 2025 and explain correct flags, false alarms and missed growth.
6. Open Analytics. Show the baseline comparison, held-out blocks and limitations.

## Run

From the project root with the existing virtual environment active, run

~~~text
streamlit run dashboard/app.py
~~~

For the saved static view, open dashboard/UrbanScope.html with dashboard/viewer/images intact.

## Verification

Run python dashboard/final_audit.py from the project root with the project environment, Node and Chrome available. The audit checks saved metrics, raster coverage, image assets and the current viewer. Browser tests use a temporary Chrome profile. See dashboard/final_audit.log for the latest run.

## Questions an examiner may ask

**Why 30 m?** District forecasting uses a 30 by 30 metre grid. Small buildings can be mixed with vegetation in one cell.

**Why does orange not guarantee construction?** It marks a relative ranking. The model has incomplete knowledge of planning decisions and the labels contain uncertainty.

**Why is accuracy not enough?** Most cells may remain unchanged. Precision and recall explain how many flags are useful and how many changes were missed.

**What would improve it?** Independently checked building-change labels and new geographic test areas would strengthen the evidence. Further model research is future work.

## Supporting files

See FORECAST.md for validation and sources, PRITHVI.md for the separate encoder experiment, and benchmark/selected/results.json for exact district metrics.
"""
(base/'FINAL_PROJECT_GUIDE.md').write_text(text,encoding='utf8')
print('Wrote FINAL_PROJECT_GUIDE.md')
