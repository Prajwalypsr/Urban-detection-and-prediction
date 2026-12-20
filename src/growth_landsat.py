"""Same January-April Landsat recipe as the original training inputs."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time,ee,requests,numpy as np,rasterio as rio
from rasterio.io import MemoryFile
from rasterio.warp import transform_bounds
root=Path(__file__).resolve().parents[1]
out=root/'data'/'growth_landsat'
out.mkdir(exist_ok=True)
ee.Initialize(project='bengaluru-urban-growth-513911')
with rio.open(root/'data/labels/Bengaluru_Urban_2025.tif') as src:
    profile=src.profile.copy()
    tr=src.transform
    bounds=transform_bounds(src.crs,'EPSG:4326',*src.bounds)
    valid=src.read(2)>=0
profile.update(count=6,dtype='float32',nodata=np.nan,compress='deflate')
def get(y):
    dest=out/f'{y}.tif'
    if dest.exists():return
    end=f'{y}-05-01'
    bands=['SR_B2','SR_B3','SR_B4','SR_B5','SR_B6','SR_B7']
    def prep(im):
        return im.select(bands).multiply(.0000275).add(-.2).updateMask(im.select('QA_PIXEL').bitwiseAnd(63).eq(0).And(im.select('QA_RADSAT').eq(0)))
    c=ee.ImageCollection('LANDSAT/LC08/C02/T1_L2').merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')).filterBounds(ee.Geometry.Rectangle(list(bounds))).filterDate(f'{y}-01-01',end).map(prep)
    print('start',y,c.size().getInfo(),flush=True)
    im=c.median().toFloat().unmask(-9999,False)
    data=np.full((6,*valid.shape),np.nan,dtype='float32')
    def tile(x,z,w,h):
        t=tr*rio.Affine.translation(x,z)
        for retry in range(3):
            try:
                url=im.getDownloadURL(dict(crs='EPSG:32643',crs_transform=list(t)[:6],dimensions=[w,h],format='GEO_TIFF'))
                resp=requests.get(url,timeout=150)
                if resp.status_code!=200:raise ValueError(str(resp.status_code)+' '+resp.text[:160])
                with MemoryFile(resp.content) as mem,mem.open() as f:
                    assert f.transform==t and f.shape==(h,w) and f.crs.to_epsg()==32643
                    data[:,z:z+h,x:x+w]=f.read()
                break
            except Exception as e:
                print(y,str(e).split('https:')[0][:180],flush=True)
                if w>1000 or h>1100:
                    for i in [0,w//2]:
                        for j in [0,h//2]:
                            tile(x+i,z+j,w//2 if not i else w-i,h//2 if not j else h-j)
                    return
                if retry==2:raise
                time.sleep(4)
    for j in [0,1061]:
        for i in [0,926]:tile(i,j,926,1061)
    data[:,~valid]=np.nan
    data[data<-1]=np.nan
    assert np.isfinite(data[0]).sum()>.97*valid.sum()
    with rio.open(dest,'w',**profile) as f:
        f.write(data);f.descriptions=tuple(bands)
        f.update_tags(source='Landsat 8/9 C2 L2',start=f'{y}-01-01',end_exclusive=end)
    print('done',y,flush=True)
with ThreadPoolExecutor(4) as pool:
    list(pool.map(get,[2024,2022,2020,2018]))
