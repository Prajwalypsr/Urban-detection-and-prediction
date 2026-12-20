"""Write the audit that accompanies the deployed ranking."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
out=root/'outputs/growth_risk'
variant=sys.argv[1] if len(sys.argv)>1 else 'spectral'
dest=out/variant
def read(name):return json.loads((dest/(name+'.json')).read_text())
rows=read('validation')
if (dest/'additional_checks.json').exists():rows+=read('additional_checks')
rows.sort(key=lambda r:(r['target'],r['spatial']))
matched=read('matched_test')
forecast=read('forecast')
sensitivity=read('robustness')
p=lambda v:f'{100*v:.1f}%'
selection=json.loads((out/'selection.json').read_text())
assert selection['selected']==variant
report=f"""# Bengaluru 2027 growth likelihood

## Interpretation

The dashboard ranks 30 m cells classified as non-built in 2025 by how likely they are to cross the Dynamic World built threshold by 2027. Orange covers the highest-ranked tenth. This fixed share is for prioritising areas to inspect. It cannot estimate total expansion. A cell can include mixed land cover. Imagery alone does not establish that construction took place.

The analysis uses {len(forecast['train'])} training windows with 90,000 sampled cells per window. Forecast origins are {', '.join(map(str,forecast['train']))}. Locations can repeat over time. The study has far fewer independent dates than individual cells.

## Model selection

The comparison used mean average precision across 2021–2024, with one vote per target year. Training on alternate years scored {selection['mean_AP_2021_2024']['spectral']:.4f} and annual training scored {selection['mean_AP_2021_2024']['spectral_annual']:.4f}. The dashboard uses {variant}. The 2025 test was examined during development and should be treated as a retrospective benchmark. January–November 2026 was excluded from selection.

## Backtests

Each row trains only on examples whose outcome was available by the origin year. For example, the 2025 test uses inputs through 2023 and training labels through 2023. The forecast issued from the 2025 baseline uses labels through 2025. No 2026 or 2027 labels enter this forecast.

Precision is the share of flagged cells that actually crossed the threshold. Recall is the share of all threshold crossings captured. The simple baseline flags the same number by ranking the latest Dynamic World built score. Average precision (AP) summarises ranking across cutoffs. The no-change rule flags no gains, so its gain recall is zero. A lower Brier score indicates smaller squared error for binary outcomes.

| Target | Gain rate | Precision at top 10% | Baseline precision | Recall | AP | Baseline AP | Brier | No-change Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
"""
for r in rows:
    m=r['model'];b=r['current_score']
    assert max(r['training_origins'])+2<=r['origin']
    name=str(r['target'])+(' spatial' if r['spatial'] else ' Jan–Nov' if r['target']==2026 else '')
    report+=f"| {name} | {p(r['rate'])} | {p(m['precision10'])} | {p(b['precision10'])} | {p(m['recall10'])} | {m['ap']:.3f} | {b['ap']:.3f} | {m['brier']:.4f} | {r['no_change_brier']:.4f} |\n"
report+="""
The spatial row retrains with one fifth of geographic blocks excluded and scores only their interiors. Blocks span 5.76 km with 510 m margins on either side of boundaries. The 2026 check uses January through November, so seasonality and incomplete coverage limit comparability. Annual windows overlap and model selection used historical results. These tests are retrospective evidence, not independent proof of future performance.

## Equal-sized alert lists on the original ConvLSTM test patches

The test below reuses the prior evaluation's overlapping patch observations. It is separate from the district-wide results above. The new model can learn from earlier years in these locations. Use the spatial row above for the unseen-area check.

| Method | Alerts | Hits | Precision | Recall |
|---|---:|---:|---:|---:|
"""
for k,label in [('legacy','ConvLSTM'),('baseline','Latest built score'),('new','Boosted trees')]:
    v=matched[k]
    report+=f"| {label} | {matched['budget']:,} | {v['hits']:,} | {p(v['precision'])} | {p(v['recall'])} |\n"
report+="""
## 2025 sensitivity to the area flagged

| Share flagged | Precision | Recall |
|---|---:|---:|
"""
for share,v in sensitivity['budgets'].items():
    report+=f"| {share}% | {p(v['model']['precision'])} | {p(v['model']['recall'])} |\n"
lo,hi=sensitivity['blocks']['192']['delta_precision']
report+=f"""
Resampling 5.76 km blocks 3,000 times gave a 95% bootstrap interval of {lo*100:.2f} to {hi*100:.2f} percentage points for the 2025 precision difference against the latest-score baseline at the top 10%. This describes geographic variation in this test. It does not include temporal uncertainty, retraining variation or label error.

## Sources and limitations

The histogram gradient boosting model uses the current and two-year-prior Dynamic World built scores, nearby development density and change, distance to existing development, and Landsat 8/9 January–April surface reflectance and spectral indices. Dynamic World scores are averaged over time and aggregated to 30 m. The built threshold is 0.5. Dynamic World coverage in 2015 begins partway through the year. Roads, permits, zoning, protected-land restrictions and economic shocks are not modelled explicitly. Independently check local plans and reference imagery before using a highlighted area for decisions.

## Reproduction

From the project root use the project's Python environment. The scripts growth_annual.py and growth_landsat.py in src retrieve missing observations only. To reproduce schedule selection run growth_spectral.py once without arguments and once with --annual, then growth_extra_test.py and growth_select.py before regenerating the selected outputs. Run the following after data preparation.

```text
python src/growth_spectral.py{' --annual' if variant=='spectral_annual' else ''}
{'' if variant=='spectral_annual' else 'python src/growth_extra_test.py'}
python src/growth_compare.py {variant}
python src/growth_robustness.py {variant}
python src/growth_report.py {variant}
python dashboard/atlas.py
streamlit run dashboard/app.py
```

The deployed model, score rasters, training dates, matched comparison and metrics are in outputs/growth_risk/{variant}. Missing scores use -9999. Scores are used for ranking and should not be interpreted as individually calibrated probabilities.
"""
(out/'VALIDATION.md').write_text(report,encoding='utf-8')
print(report.split('## Reproduction')[0][:2200])
