"""Earth Engine data for the comparison. All windows are end-exclusive."""
from pathlib import Path
import numpy as np, rasterio as rio, ee, requests, time
from rasterio.io import MemoryFile
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parents[1]
out=base/'data'/'drivers_v2'
out.mkdir(exist_ok=True)
ee.Initialize(project='bengaluru-urban-growth-513911')
with rio.open(base/'data/labels/Bengaluru_Urban_2015.tif') as f:
    tr=f.transform
    valid=f.read(1)>=0
crs='EPSG:32643'
def fetch(image,t,w,h,path,n):
    if path.exists():
        with rio.open(path) as f:
            assert f.transform==t and f.shape==(h,w) and f.count==n
        return
    for i in range(3):
        try:
            url=image.toFloat().unmask(-9999,False).getDownloadURL(dict(crs=crs,crs_transform=list(t)[:6],dimensions=[w,h],format='GEO_TIFF'))
            r=requests.get(url,timeout=120)
            if not r.ok:raise ValueError(r.text[:220])
            with MemoryFile(r.content) as m,m.open() as f:
                assert f.transform==t and f.shape==(h,w) and f.crs.to_epsg()==32643 and f.count==n, str((f.transform,t,f.shape,f.count,n))
                a=f.read()
                cover=(a!=-9999).mean((1,2))
                if path.name.startswith('p') and '_' in path.name:
                    print('coverage',path.name,cover.round(2),flush=True)
                    assert (cover[2::6]>.9).all(), 'annual'
                else:assert (cover>.75).all(),str(cover)
                assert np.isfinite(a).all()
                tmp=path.with_suffix('.tmp')
                with rio.open(tmp,'w',driver='GTiff',height=h,width=w,count=n,crs=crs,transform=t,dtype='float32',compress='deflate',nodata=-9999) as g:g.write(a)
                tmp.replace(path)
            print('saved',path.name,flush=True)
            return
        except Exception as e:
            print(path.name,type(e).__name__,str(e).split('https:')[0][:230],flush=True)
            time.sleep(2)
    raise RuntimeError(path)
def drivers():
    dem=ee.Image('USGS/SRTMGL1_003').select('elevation')
    pop=ee.Image('WorldPop/GP/100m/pop/IND_2015').select('population')
    fetch(ee.Image.cat(dem,ee.Terrain.slope(dem)),tr,1852,2122,out/'terrain.tif',2)
    fetch(pop,tr*rio.Affine.scale(3),618,708,out/'pop.tif',1)
    lights=ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMCFG')
    bands=[]
    for y in range(2017,2026):
        bands.append(lights.filterDate(f'{y-1}-01-01',f'{y}-01-01').map(lambda i:i.select('avg_rad').updateMask(i.select('cf_cvg').gt(0))).median().rename('lights'+str(y-1)))
    fetch(ee.Image.cat(*bands),tr*rio.Affine.scale(10),186,213,out/'lights.tif',9)
def plots():
    # Fixed geographic sample selected using 2015 only. One plot per stratum.
    rng=np.random.default_rng(19)
    for r in range(4):
        for c in range(4):
            points=[(x,y) for x in range(c*460,c*460+420,40) for y in range(r*520,r*520+480,40) if valid[y:y+40,x:x+40].all()]
            if points:yield points[rng.integers(len(points))]
def panel(xy):
    x,y=xy
    t=tr*rio.Affine.translation(x,y)*rio.Affine.scale(1/3)
    geom=ee.Geometry.Point([t.c+600,t.f-600],crs).buffer(1100)
    dw=ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(geom)
    for start,end in [(2017,2021),(2021,2026)]:
        bands=[]
        for y in range(start,end):
            a=dw.filterDate(f'{y}-01-01',f'{y+1}-01-01')
            for j,b in enumerate([a.filter(ee.Filter.calendarRange(1,5,'month')),a.filter(ee.Filter.calendarRange(6,12,'month')),a]):
                bands.append(b.select('built').mean().rename(f'b{y}_{j}'))
            bands.extend([a.select(k).mean().rename(k+str(y)) for k in ['water','trees','bare']])
        fetch(ee.Image.cat(*bands),t,120,120,out/f'p{x}_{xy[1]}_{start}.tif',len(bands))
    ob=ee.ImageCollection('GOOGLE/Research/open-buildings-temporal/v1').filterBounds(geom)
    fetch(ee.Image.cat(*[ob.filterDate(f'{yr}-01-01',f'{yr+1}-01-01').select('building_presence').mosaic().rename('ob'+str(yr)) for yr in [2021,2023]]),t,120,120,out/f'ob{x}_{xy[1]}.tif',2)

if __name__=='__main__':
    jobs=list(plots())[::-1]
    print('plots',jobs,flush=True)
    with ThreadPoolExecutor(3) as pool:
        tasks=[pool.submit(panel,p) for p in jobs]
        for task in tasks:
            try:task.result()
            except Exception as e:print('incomplete',str(e)[:200])
    if any(task.exception() for task in tasks):raise RuntimeError('Incomplete collection')
