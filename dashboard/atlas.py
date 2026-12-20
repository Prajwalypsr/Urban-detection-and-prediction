"""Build the standalone Urban Scope explorer from the original grid."""
import shutil, base64, csv, json, io
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import transform
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / 'outputs'
P = OUT / 'phase5'
YEARS = list(range(2015, 2026, 2))

def encode(image, kind='PNG'):
    b = io.BytesIO()
    image.save(b, kind, quality=78)
    return 'data:image/'+kind.lower()+';base64,'+base64.b64encode(b.getvalue()).decode()

def build():
    with rasterio.open(OUT/'phase2/common_temporal_validity_mask.tif') as f:
        grid, crs = f.transform, f.crs
        valid = f.read(1)==1
        if crs.to_epsg()!=32643 or f.res!=(30,30):
            raise ValueError('Unexpected grid or resolution')
    def read(path):
        with rasterio.open(path) as f:
            if f.shape!=valid.shape or f.crs!=crs or not grid.almost_equals(f.transform):
                raise ValueError(f'Grid mismatch in {path}')
            a=f.read(2 if path.parent.name=='labels' else 1,masked=True)
            if np.ma.getmaskarray(a)[valid].any():
                raise ValueError(f'Missing coverage in {path}')
            return a.data
    rows=list(csv.DictReader((P/'statistics/urban_area_statistics_both_thresholds.csv').open(encoding='utf-8-sig')))
    packed=np.zeros(valid.shape,dtype=np.uint8)
    files=[ROOT/f'data/labels/Bengaluru_Urban_{y}.tif' for y in YEARS]+[OUT/d/'future_urban_mask.tif' for d in ['phase4_threshold035','phase4']]
    for i,path in enumerate(files):
        a=read(path)
        mask=valid & (a==1)
        if not np.isin(a[valid],[0,1]).all() or mask.sum()!=int(rows[i]['urban_pixels']) or valid.sum()!=int(rows[i]['valid_pixels']):
            raise ValueError(f'Classification totals differ from report for {path}')
        packed[mask] |= 1<<i
    prob=read(OUT/'phase4/future_urban_probability.tif')
    if not ((prob[valid]>=0)&(prob[valid]<=1)).all():
        raise ValueError('Invalid model scores')
    rgb=np.stack([packed,valid.astype('uint8')*255,np.where(valid,np.rint(prob*100),0).astype('uint8')],axis=-1)
    selection=json.loads((OUT/'growth_risk'/'selection.json').read_text())
    risk_dir=OUT/'growth_risk'/selection['selected']
    audit=json.loads((risk_dir/'validation.json').read_text())
    if (risk_dir/'additional_checks.json').exists():
        audit.extend(json.loads((risk_dir/'additional_checks.json').read_text()))
        audit.sort(key=lambda v:(v['target'],v['spatial']))
    info=json.loads((risk_dir/'forecast.json').read_text())
    with rasterio.open(risk_dir/'risk_2027.tif') as src:
        assert src.shape==valid.shape and src.crs==crs and src.transform==grid
        risk=src.read(1)
    available=valid & (risk>=0)
    assert not np.any(available & ((packed & 32)>0))
    assert np.isfinite(risk[available]).all() and np.max(risk[available])<=1
    low,high=info['cutoffs']
    rgb[available,1]=252
    rgb[available & (risk>=low),1]=253
    rgb[available & (risk>=high),1]=254
    assert abs((rgb[:,:,1]==254).sum()/available.sum()-.1)<.002
    places={'Majestic':(12.9767,77.5713),'Whitefield':(12.9698,77.7499),'Sarjapur Road':(12.91,77.695),'Electronic City':(12.8399,77.677),'Yelahanka':(13.1007,77.5963),'KR Puram':(13.008,77.695),'Kengeri':(12.915,77.482),'Peenya':(13.029,77.519),'Jayanagar':(12.925,77.593)}
    points={}
    for name,(lat,lon) in places.items():
        xs,ys=transform('EPSG:4326',crs,[lon],[lat])
        points[name]=(~grid)*(xs[0],ys[0])
    frames=[]
    target=HERE/'viewer'/'images'
    target.mkdir(parents=True,exist_ok=True)
    for y in range(2015,2027):
        src=HERE/'satellite_cache'
        if y==2026 and (src/'clear/2026.json').exists():
            src=src/'clear'
        if not (src/f'{y}.json').exists():
            if __import__('os').getenv('ATLAS_PREVIEW'):continue
            raise ValueError(f'Missing year {y}')
        meta=json.loads((src/f'{y}.json').read_text())
        if meta['black']>.003 or not all(v.startswith(str(y)) for v in meta['ids']):
            raise ValueError(f'Check coverage for {y}')
        path=src/f'{y}.webp'
        with Image.open(path) as img:
            if img.size!=(5556,6366):raise ValueError(f'Incorrect resolution for {y}')
        dest=target/path.name
        if not dest.exists() or dest.stat().st_size!=path.stat().st_size:
            shutil.copyfile(path,dest)
        import calendar
        months=sorted(set(int(v[4:6]) for v in meta['ids']))
        period=', '.join(calendar.month_abbr[m] for m in months)
        frames.append(dict(year=y,period=period,ids=meta['ids']))
    sectors=list(csv.DictReader((P/'analysis/spatial_quadrant_growth_analysis.csv').open(encoding='utf-8-sig')))
    data=dict(audit=audit,features='past Dynamic World scores, nearby development and Landsat surface reflectance',grid=encode(Image.fromarray(rgb)),places=points,frames=frames,
              sectors=[[r['quadrant'],float(r['net_historical_expansion_km2'])] for r in sectors])
    from publish_review import evidence
    return (HERE/'atlas.html').read_text(encoding='utf-8').replace('/*EVIDENCE*/',evidence()).replace('/*DATA*/',json.dumps(data).replace('<',r'\u003c'))

if __name__=='__main__':
    html=build()
    (HERE/'viewer/index.html').write_text(html,encoding='utf-8')
    (HERE/'UrbanScope.html').write_text(html.replace("'./images/'","'./viewer/images/'"),encoding='utf-8')
    print('Verified all eight masks. HTML bytes:',len(html))