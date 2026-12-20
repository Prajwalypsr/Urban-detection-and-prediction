"""Collect harmonized reflectance for fixed 30 m study windows."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import numpy as np,rasterio as rio,ee,requests,time
from rasterio.io import MemoryFile
root=Path(__file__).resolve().parents[1]
out=root/'data/hls_prithvi'
out.mkdir(exist_ok=True)
ee.Initialize(project='bengaluru-urban-growth-513911')
with rio.open(root/'data/labels/Bengaluru_Urban_2015.tif') as f:
    tr=f.transform
    valid=f.read(1)>=0
bands=['B2','B3','B4','B5','B6','B7']
def sites():
    rng=np.random.default_rng(19)
    for r in range(4):
        for c in range(4):
            pts=[(x,y) for x in range(c*460,c*460+420,40) for y in range(r*520,r*520+480,40) if valid[y:y+40,x:x+40].all()]
            if pts:yield pts[rng.integers(len(pts))]
def clean(im):
    mask=im.select('Fmask').bitwiseAnd(30).eq(0)
    return im.select(bands).multiply(.0001).updateMask(mask)
def collect(xy):
    x,y=xy
    t=tr*rio.Affine.translation(x,y)
    p=out/f'{x}_{y}.tif'
    if p.exists():
        with rio.open(p) as f:
            assert f.transform==t and f.count==54 and f.shape==(40,40)
        return
    geom=ee.Geometry.Rectangle([t.c,t.f-1200,t.c+1200,t.f],'EPSG:32643',False)
    col=ee.ImageCollection('NASA/HLS/HLSL30/v002').filterBounds(geom)
    images=[col.filterDate(f'{yr}-01-01',f'{yr+1}-01-01').map(clean).median().rename([f'{b}_{yr}' for b in bands]) for yr in range(2017,2026)]
    im=ee.Image.cat(*images).toFloat().unmask(-9999,False)
    for attempt in range(4):
        try:
            url=im.getDownloadURL(dict(crs='EPSG:32643',crs_transform=list(t)[:6],dimensions=[40,40],format='GEO_TIFF'))
            res=requests.get(url,timeout=120)
            res.raise_for_status()
            with MemoryFile(res.content) as mem,mem.open() as f:
                assert f.transform==t and f.shape==(40,40) and f.count==54
                a=f.read()
            assert np.isfinite(a).all()
            assert ((a!=-9999).mean((1,2))>.85).all()
            tmp=p.with_suffix('.tmp')
            with rio.open(tmp,'w',driver='GTiff',width=40,height=40,count=54,dtype='float32',crs='EPSG:32643',transform=t,nodata=-9999,compress='deflate') as f:f.write(a)
            tmp.replace(p)
            print('Saved',p.name,flush=True)
            return
        except Exception as e:
            print(p.name,type(e).__name__,str(e).split('https:')[0][:100],flush=True)
            time.sleep(3)
    raise RuntimeError(p.name)
if __name__=='__main__':
    jobs=list(sites())
    with ThreadPoolExecutor(3) as pool:list(pool.map(collect,jobs))
    print('Complete',len(jobs))
