"""Validate and summarize the frozen-encoder pilot."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
p=root/'benchmark/prithvi/comparison.json'
d=json.loads(p.read_text())
assert len(d['sites'])==15 and len(d['heldout'])==4
assert set(d['years'])=={'2023','2024','2025','2026'}
lines=['# Prithvi pilot','','Frozen IBM/NASA Prithvi EO 2.0 100M TL features were tested on 15 fixed 30 m windows. Four entire sites were withheld. Both arms use the same LightGBM settings, labels and dates. The augmented arm adds embeddings from the current and two-year-earlier HLS frames and their difference.','','| Target | Spectral AP | Prithvi AP | Spectral P@10% | Prithvi P@10% |','|---|---:|---:|---:|---:|']
for y,r in d['years'].items():
    a,b=r['Spectral only'],r['Prithvi + spectral']
    assert a['budget']['10']['flagged']==b['budget']['10']['flagged']
    assert a['budget']['10']['hits']+a['budget']['10']['missed']==b['budget']['10']['hits']+b['budget']['10']['missed']
    lines.append(f"| {y}{'*' if y=='2026' else ''} | {a['ap']:.4f} | {b['ap']:.4f} | {a['budget']['10']['precision']:.2%} | {b['budget']['10']['precision']:.2%} |")
lines+=['','*2026 labels cover January–November. AP is average precision across the ranking. P@10% is the fraction of flagged cells classified as new built-up.','','The pilot is exploratory. The same four sites were evaluated across years and are not an independent district-wide sample. The model was not promoted. The experiment compares against a spectral-only LightGBM model, so its scores cannot be directly compared with district-wide XGBoost. Dynamic World labels are satellite classifications and may contain errors. Pretraining overlap with the study region has not been ruled out.','','## Reproduce','','Use the project Python environment plus a separate environment with TerraTorch 1.2.1 and compatible PyTorch. Earth Engine access is required for collection. Prithvi downloads pretrained weights from the IBM/NASA Hugging Face repository on first use. A CUDA GPU is required by this script.','','~~~text','python dashboard/hls_collect.py','python dashboard/prithvi_test.py','python dashboard/prithvi_report.py','~~~','','The cached HLS windows are in data/hls_prithvi. The exact metrics are in dashboard/benchmark/prithvi/comparison.json.','','## Next experiment','','Collect independently checked building-change labels across more geographically separated sites. Reserve a new set of sites before tuning. Compare the augmented model with the full XGBoost feature set on identical cells and dates before considering district deployment.']
content='\n'.join(lines)+'\n'
target=root/'PRITHVI.md'
if '--check' in sys.argv:
    if target.read_text(encoding='utf8')!=content:raise ValueError('Prithvi report is stale')
else:
    target.write_text(content,encoding='utf8')
print('Verified four years')
