"""Verify that both shipped maps and the selected ranking agree."""
from pathlib import Path
import json,io,base64
import rasterio as rio,numpy as np
from PIL import Image
from review import top
here=Path(__file__).resolve().parent
base=here/'benchmark'
sel=base/'selected'
d=json.loads((sel/'results.json').read_text())
maps=json.loads((sel/'maps.json').read_text())
with rio.open(sel/'ranking_2027.tif') as f:
    assert f.res==(30,30) and f.crs.to_epsg()==32643
    a=f.read(1)
with rio.open(base/'candidate2027.tif') as f:assert np.array_equal(a,f.read(1))
idx=np.flatnonzero(a>=0)
assert len(idx)==d['eligible']
rank=idx[top(a.ravel()[idx],len(idx))]
im=np.array(Image.open(io.BytesIO(base64.b64decode(maps['2027'].split(',')[1]))))[:,:,0].ravel()
for share,k in [(1,6),(5,5),(10,4),(20,3)]:
    assert np.array_equal(np.sort(rank[:len(rank)*share//100]),np.flatnonzero(im>=k))
for name in ['viewer/index.html','UrbanScope.html']:
    html=(here/name).read_text(encoding='utf8')
    assert maps['2027'] in html and 'Seasonal pilot' in html and 'Independent radar' in html and '/*EVIDENCE*/' not in html
    for plots in json.loads((base/'pilots.json').read_text()).values():
        assert all(p['png'] in html for p in plots)
    print('PASS',name,d['model'],len(idx))
