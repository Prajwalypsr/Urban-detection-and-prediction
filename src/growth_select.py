"""Compare sampling schedules on matched backtests. Leave the 2026 partial year out of selection."""
import json
from pathlib import Path
from statistics import mean
out=Path(__file__).resolve().parents[1]/'outputs/growth_risk'
def checks(name):
    d=out/name
    rows=json.loads((d/'validation.json').read_text())
    if name=='spectral':
        rows+=json.loads((d/'additional_checks.json').read_text())
    rows={r['target']:r for r in rows if not r['spatial']}
    assert set(range(2021,2027))==set(rows)
    return rows
models={k:checks(k) for k in ['spectral','spectral_annual']}
for year in range(2021,2027):
    assert len({r[year]['n'] for r in models.values()})==1
scores={k:mean(r[year]['model']['ap'] for year in range(2021,2025)) for k,r in models.items()}
winner=max(scores,key=scores.get)
for k,r in models.items():
    print(k,'mean AP 2021-24',scores[k])
    for year in sorted(r):
        m=r[year]
        print(year,'model AP, base AP, model precision, base precision, recall',*[round(v,4) for v in (m['model']['ap'],m['current_score']['ap'],m['model']['precision10'],m['current_score']['precision10'],m['model']['recall10'])])
print('Chosen',winner)
(out/'selection.json').write_text(json.dumps(dict(selected=winner,mean_AP_2021_2024=scores),indent=2))
