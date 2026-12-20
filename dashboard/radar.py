"""Independent sensor check, never a training input or a ground truth label."""
from panel_collect import *
import json
def check(xy):
    x,y=xy
    t=tr*rio.Affine.translation(x,y)*rio.Affine.scale(1/3)
    geom=ee.Geometry.Point([t.c+600,t.f-600],crs).buffer(1100)
    radar=ee.ImageCollection('COPERNICUS/S1_GRD').filterBounds(geom).filter(ee.Filter.eq('instrumentMode','IW')).filter(ee.Filter.eq('orbitProperties_pass','DESCENDING')).filter(ee.Filter.listContains('transmitterReceiverPolarisation','VV')).select('VV')
    file=out/f'radar{x}_{y}.tif'
    fetch(ee.Image.cat(*[radar.filterDate(f'{yr}-01-01',f'{yr}-05-01').median().rename('vv'+str(yr)) for yr in [2023,2025]]),t,120,120,file,2)
    with rio.open(file) as f:a,b=f.read()
    with rio.open(out/f'p{x}_{y}_2021.tif') as f:c,d=f.read([15,27])
    ok=(a!=-9999)&(b!=-9999)&(c>=0)&(c<.5)&(d>=0)
    return [(b-a)[ok&(d>=.5)],(b-a)[ok&(d<.5)]]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        u,v=map(np.concatenate,zip(*pool.map(check,list(plots()))))
    result={'new':float(np.median(u)),'stable':float(np.median(v)),'count':[len(u),len(v)]}
    print(result)
    (base/'dashboard/benchmark/radar.json').write_text(json.dumps(result,allow_nan=False))
