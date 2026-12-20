"""Out-of-time challenger benchmark for Urban Scope."""
import sys,os,json
from pathlib import Path
for var in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[var]='3'
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'src'))
import growth_spectral as g, review
import numpy as np, rasterio as rio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from scipy.ndimage import distance_transform_edt
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
import joblib
src=root/'data/drivers_v2'
out=here/'benchmark'
out.mkdir(exist_ok=True)
tr=g.profile['transform']
def load(name,factor):
    with rio.open(src/(name+'.tif')) as f:
        assert f.transform==tr*rio.Affine.scale(factor) and f.crs==g.profile['crs']
        return f.read(masked=True).filled(np.nan)
def distance(path):
    groups=[[],[]]
    for el in json.loads(path.read_bytes())['elements']:
        tag=el['tags']
        if el['type']=='way':
            geo=dict(type='LineString',coordinates=[[p['lon'],p['lat']] for p in el['geometry']])
        else:geo=dict(type='Point',coordinates=[el['lon'],el['lat']])
        groups[int('highway' not in tag)].append(transform_geom('EPSG:4326',g.profile['crs'],geo))
    return [distance_transform_edt(rasterize(a,out_shape=(g.H,g.W),transform=tr)==0).astype('f')*30 for a in groups if a]
def model(n):
    if n=='Forest':return RandomForestClassifier(n_estimators=48,max_depth=15,min_samples_leaf=30,max_samples=.55,n_jobs=4,random_state=71)
    if n=='LightGBM':return LGBMClassifier(n_estimators=100,num_leaves=20,min_child_samples=100,learning_rate=.075,n_jobs=4,random_state=71,verbosity=-1)
    if n=='XGBoost':return XGBClassifier(n_estimators=95,max_depth=5,learning_rate=.08,min_child_weight=20,n_jobs=4,random_state=71,tree_method='hist')
    raise ValueError(n)
def run(replay=False):
    data,grid=review.aligned(root)
    dem,slope=load('terrain',1)
    pop=load('pop',3)[0]
    light=load('lights',10)
    road=src/'roads2017.json'
    dist=distance(road) if road.exists() else []
    print('Transport layers',len(dist))
    history={}
    def features(y,ids):
        r,c=np.divmod(ids,g.W)
        prev=data[y-1].ravel()[ids]
        recent=data[y].ravel()[ids]
        extra=[prev,recent-prev,np.minimum(prev,recent),dem[r,c],slope[r,c],pop[r//3,c//3],light[y-2017,r//10,c//10]]
        extra.extend(a[r,c] for a in dist)
        return np.nan_to_num(np.column_stack([g.feature(y,2,ids)]+extra),nan=-2)
    def train(n,y,spatial=False):
        batch=[]
        for k in range(2017,y-1):
            assert k+2<=y
            if k not in history:
                ids=g.eligible(k,2,k+2)
                ids=np.random.default_rng(k).choice(ids,min(90000,len(ids)),replace=False)
                history[k]=features(k,ids),data[k+2].ravel()[ids]>=.5,ids
            x,z,i=history[k]
            m=g.split(i)[0] if spatial else slice(None)
            batch.append((x[m],z[m]))
        return model(n).fit(np.vstack([x for x,z in batch]),np.concatenate([z for x,z in batch]))
    old=json.loads((here/'review_data/results.json').read_text())
    if replay:
        report=json.loads((out/'district.json').read_text())
        if not report['passed']:return
        winner=report['candidate']
        def predict(y,ids):
            if y==2025:
                with rio.open(out/'candidate2027.tif') as f:return f.read(1).ravel()[ids]
            if y in (2023,2024):
                keep=data[y+2].ravel()[ids]>=0
                s=np.zeros(len(ids),dtype='f')
                s[keep]=np.load(out/f'score{y+2}.npy')
                return s
            return train(winner,y).predict_proba(features(y,ids))[:,1]
        review.NAMES[2]=winner
        new=review.project(data,predict,out/'selected',grid)
        assert new['passed'] and new['model']==winner
        return
    names=['LightGBM','XGBoost','Forest']
    report={'transport':len(dist),'years':{},'spatial':{}}
    for year in range(2021,2027):
        y=year-2
        ids=g.eligible(y,2,year)
        truth=data[year].ravel()[ids]>=.5
        base=old['tests'][str(year)]
        assert base['total']==len(ids) and base['gains']==truth.sum()
        rec=report['years'][year]={'Existing':base['models'][old['winner']]}
        X=features(y,ids)
        for name in names if year<2025 else [winner]:
            m=train(name,y)
            s=m.predict_proba(X)[:,1]
            rec[name]=review.evaluate(s,truth)
            print(year,name,rec[name]['ap'],rec[name]['budget']['10']['precision'],flush=True)
            if year>=2025:
                np.save(out/f'score{year}.npy',s.astype('f'))
                test=g.split(ids)[1]
                spatial=train(name,y,True).predict_proba(X[test])[:,1]
                report['spatial'][year]={name:review.evaluate(spatial,truth[test]),'Simple':review.evaluate(data[y].ravel()[ids[test]],truth[test])}
        del X
        if year==2024:
            report['mean']={n:float(np.mean([r[n]['ap'] for r in report['years'].values()])) for n in ['Existing']+names}
            winner=report['candidate']=max(names,key=report['mean'].get)
            print(report['mean'],flush=True)
        (out/'progress.json').write_text(json.dumps(report,allow_nan=False))
    def better(a,b):return a['ap']>b['ap'] and a['budget']['10']['precision']>b['budget']['10']['precision']
    report['passed']=report['mean'][winner]>report['mean']['Existing'] and all(better(r[winner],r['Existing']) and better(report['spatial'][k][winner],report['spatial'][k]['Simple']) for k,r in report['years'].items() if k>=2025)
    print('Candidate passed',report['passed'])
    if report['passed']:
        ids=g.eligible(2025,2)
        m=train(winner,2025)
        joblib.dump(m,out/'candidate.joblib')
        scores=m.predict_proba(features(2025,ids))[:,1]
        a=np.full((g.H,g.W),-9999,dtype='f');a.ravel()[ids]=scores
        with rio.open(out/'candidate2027.tif','w',**g.profile) as f:f.write(a,1)
    (out/'district.json').write_text(json.dumps(report,allow_nan=False,indent=2))
if __name__=='__main__':
    if '--replay' not in sys.argv:run()
    run(True)
