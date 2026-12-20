from pathlib import Path
import requests,json
out=Path(__file__).resolve().parents[1]/'data/drivers_v2'
for yr in [2017]:
    dest=out/f'roads{yr}.json'
    if dest.exists():continue
    q=f'[out:json][timeout:65][date:"{yr}-12-31T00:00:00Z"];(way[highway~"^(motorway|trunk|primary|secondary)$"](12.68,77.26,13.31,77.97);way[railway="subway"](12.68,77.26,13.31,77.97);node[station="subway"](12.68,77.26,13.31,77.97););out geom qt;'
    for server in ['overpass-api.de','overpass.kumi.systems','overpass.private.coffee']:
        try:
            r=requests.post('https://'+server+'/api/interpreter',headers={'User-Agent':'UrbanScopeBengaluru/1.0 (student research on historical transport)'},data={'data':q},timeout=80)
            print(yr,server,r.status_code,len(r.content),flush=True)
            data=r.json()
            if 'remark' in data or len(data['elements'])<100:continue
            dest.write_bytes(r.content)
            break
        except Exception as e:print(type(e).__name__)
    else:raise RuntimeError('No complete historical road snapshot')
