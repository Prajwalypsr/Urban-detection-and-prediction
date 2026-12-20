"""Get missing annual Dynamic World built scores. Keep partial 2026 for a separate audit."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time,ee,requests,numpy as np,rasterio as rio
from rasterio.io import MemoryFile
from rasterio.warp import transform_bounds
root=Path(__file__).resolve().parents[1]
out=root/'data'/'growth_annual'
out.mkdir(exist_ok=True)
ee.Initialize(project='bengaluru-urban-growth-513911')
with rio.open(root/'data/labels/Bengaluru_Urban_2025.tif') as src:
    profile=src.profile.copy()
    tr=src.transform
    bounds=transform_bounds(src.crs,'EPSG:4326',*src.bounds)
    valid=src.read(2)>=0
profile.update(count=1,dtype='float32',nodata=-9999,compress='deflate')
def get(y):
    dest=out/f'{y}.tif'
    if dest.exists():return
    end=f'{y+1}-01-01' if y!=2026 else '2026-12-01'
    c=ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(ee.Geometry.Rectangle(list(bounds))).filterDate(f'{y}-01-01',end).select('built')
    print('start',y,c.size().getInfo(),flush=True)
    im=c.mean().setDefaultProjection(ee.Projection('EPSG:32643',[10,0,699960,0,-10,1500000])).reduceResolution(reducer=ee.Reducer.mean(),maxPixels=1024).reproject(crs='EPSG:32643',crsTransform=list(tr)[:6]).toFloat().unmask(-9999,False)
    data=np.full(valid.shape,-9999,dtype='float32')
    def tile(x,z,w,h):
        t=tr*rio.Affine.translation(x,z)
        for retry in range(3):
            try:
                url=im.getDownloadURL(dict(crs='EPSG:32643',crs_transform=list(t)[:6],dimensions=[w,h],format='GEO_TIFF'))
                resp=requests.get(url,timeout=150)
                if resp.status_code!=200:raise ValueError(str(resp.status_code)+' '+resp.text[:160])
                with MemoryFile(resp.content) as mem,mem.open() as f:
                    assert f.transform==t and f.shape==(h,w) and f.crs.to_epsg()==32643
                    data[z:z+h,x:x+w]=f.read(1)
                break
            except Exception as e:
                print(y,str(e).split('https:')[0][:180],flush=True)
                if w>500 or h>550:
                    for i in [0,w//2]:
                        for j in [0,h//2]:
                            tile(x+i,z+j,w//2 if not i else w-i,h//2 if not j else h-j)
                    return
                if retry==2:raise
                time.sleep(4)
    def part(ij):
        i,j=ij
        tile(i,j,463,531 if j<1062 else 530)
        print('part',y,i,j,flush=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(part,[(i,j) for i in range(0,1852,463) for j in (0,531,1062,1592)]))
    data[~valid]=-9999
    usable=(data>=0)&(data<=1)&valid
    assert usable.sum()>.99*valid.sum()
    with rio.open(dest,'w',**profile) as f:
        f.write(data,1);f.update_tags(source='GOOGLE/DYNAMICWORLD/V1',start=f'{y}-01-01',end_exclusive=end)
    print('done',y,usable.sum(),(data>=.5).sum(),flush=True)
with ThreadPoolExecutor(2) as pool:
    list(pool.map(get,[2020,2022,2024,2016,2018,2026]))
