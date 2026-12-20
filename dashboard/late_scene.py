"""Download aligned visual-only Sentinel-2 RGB composites, independently of model inputs."""
import ee,requests,rasterio,numpy as np,concurrent.futures as cf,time,json
from pathlib import Path
from PIL import Image
from rasterio.io import MemoryFile
base=Path(__file__).resolve().parent
out=base/'satellite_cache'/'clear'
out.mkdir(exist_ok=True)
ee.Initialize(project='bengaluru-urban-growth-513911')
with rasterio.open(base.parent/'outputs/phase2/common_temporal_validity_mask.tif') as f:
    valid=np.repeat(np.repeat(f.read(1)==1,3,0),3,1)
h,w=valid.shape
collection=ee.ImageCollection('COPERNICUS/S2_HARMONIZED').filterBounds(ee.Geometry.Point([77.59,12.97])).filter(ee.Filter.eq('MGRS_TILE','43PGQ'))
def fetch(y):
    dest=out/f'{y}.webp'
    if dest.exists():return
    start,end=('2015-06-01','2016-01-01') if y==2015 else (('2026-11-01','2026-12-19') if y==2026 else (f'{y}-01-01',f'{y}-05-01'))
    c=collection.filterDate(start,end).sort('CLOUDY_PIXEL_PERCENTAGE').limit(6)
    ids=c.aggregate_array('system:index').getInfo()
    if not ids:raise RuntimeError('no scenes')
    print(y,ids,flush=True)
    early=collection.filterDate('2026-01-01','2026-05-01').sort('CLOUDY_PIXEL_PERCENTAGE').limit(6)
    ids+=early.aggregate_array('system:index').getInfo()
    bands=['B4','B3','B2']
    baseline=early.select(bands).median()
    def clear(im):
        rgb=im.select(bands)
        return rgb.updateMask(rgb.select('B2').lt(baseline.select('B2').add(300)))
    img=c.map(clear).median().unmask(baseline).visualize(min=[340,540,850],max=[2950,2800,2750],gamma=1.16)
    rgb=np.zeros((h,w,3),dtype='uint8')
    for j in range(0,h,h//3):
        for i in [0,w//2]:
            tr=[10,0,752280+10*i,0,-10,1464300-10*j]
            path=out/f'{y}_{i}_{j}.tif'
            for retry in range(3):
                try:
                    if not path.exists():
                        url=img.getDownloadURL(dict(crs='EPSG:32643',crs_transform=tr,dimensions=[w//2,h//3],format='GEO_TIFF'))
                        resp=requests.get(url,timeout=120)
                        if resp.status_code!=200: raise RuntimeError(str(resp.status_code)+' '+resp.text[:150])
                        path.write_bytes(resp.content)
                    with rasterio.open(path) as f:
                        assert f.crs.to_epsg()==32643 and f.shape==(h//3,w//2) and list(f.transform)[:6]==tr,(f.shape,f.transform)
                        rgb[j:j+h//3,i:i+w//2]=np.moveaxis(f.read(),0,2)
                    print(y,i,j,'ok',flush=True)
                    break
                except Exception as ex:
                    print(y,type(ex).__name__,str(ex).split('https:')[0][:180],flush=True)
                    if retry==2:raise
                    time.sleep(3)
    missing=(rgb.max(axis=2)==0)&valid
    print(y,'black fraction',missing.sum()/valid.sum(),flush=True)
    rgb[~valid]=0
    im=Image.fromarray(rgb)
    im.save(dest,quality=91,method=3)
    im.thumbnail((480,550));im.save(out/f'{y}.png')
    (out/f'{y}.json').write_text(json.dumps(dict(ids=ids,black=float(missing.sum()/valid.sum()))))
with cf.ThreadPoolExecutor(4) as pool:
    futures={pool.submit(fetch,y):y for y in [2026]}
    for f in cf.as_completed(futures):
        if f.exception(): print('failed',futures[f],type(f.exception()).__name__,flush=True)
