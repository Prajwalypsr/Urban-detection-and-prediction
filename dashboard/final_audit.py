"""Read-only checks of the published Urban Scope artifacts."""
from pathlib import Path
import json,subprocess,sys,hashlib,tempfile
import rasterio as rio,numpy as np
here=Path(__file__).resolve().parent
root=here.parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results=read(here/'benchmark/selected/results.json')
assert results['model']=='XGBoost' and results['passed']
assert results['area'] is None
for year in range(2021,2027):
    t=results['tests'][str(year)]
    m=t['models'][results['winner']]
    for k,v in m['budget'].items():
        assert v['hits']+v['false']==v['flagged']
        assert v['hits']+v['missed']==t['gains']
        assert abs(v['precision']-v['hits']/v['flagged'])<1e-9
        assert abs(v['recall']-v['hits']/t['gains'])<1e-9
with rio.open(here/'benchmark/selected/ranking_2027.tif') as f:
    assert f.res==(30,30) and f.crs.to_epsg()==32643
    a=f.read(1)
    good=a!=f.nodata
    assert good.sum()==results['eligible'] and np.isfinite(a[good]).all()
    assert ((a[good]>=0)&(a[good]<=1)).all()
for y in range(2015,2027):
    p=here/'viewer/images'/f'{y}.webp'
    assert p.read_bytes()[8:12]==b'WEBP'
maps=read(here/'benchmark/selected/maps.json')
for p in [here/'viewer/index.html',here/'UrbanScope.html']:
    html=p.read_text(encoding='utf8')
    assert maps['2027'] in html and 'Spatial GRU' in html and 'Check predictions' in html
    assert '/*EVIDENCE*/' not in html
for script in ['test_latent.py','test_review_edges.py','verify_study.py','prithvi_report.py']:
    subprocess.run([sys.executable,str(here/script)]+(['--check'] if script=='prithvi_report.py' else []),cwd=root,check=True)
# Exercise the current published viewer rather than the older preview.
p=here/'test_review.cjs'
s=p.read_text(encoding='utf8').replace('dashboard/viewer/audit_preview.html','dashboard/viewer/index.html')
with tempfile.TemporaryDirectory(prefix='urban-audit-') as directory:
    tmp=Path(directory)/'test_current.cjs'
    tmp.write_text(s,encoding='utf8')
    subprocess.run(['node',str(tmp)],cwd=root,check=True,timeout=240)
print('PASS all checks',flush=True)
