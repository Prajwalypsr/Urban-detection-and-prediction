"""Two-year conversion risk on the existing 30 m grid. No future frames as features."""
import os
for key in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[key]='3'
import json,sys,time
from pathlib import Path
import numpy as np
import rasterio as rio
from scipy.ndimage import uniform_filter, distance_transform_edt
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score
import joblib
root=Path(__file__).resolve().parents[1]
out=root/'outputs/growth_risk'
out.mkdir(exist_ok=True)
with rio.open(root/'data/labels/Bengaluru_Urban_2025.tif') as f:
    profile=f.profile.copy()
    H,W=f.shape
profile.update(count=1,dtype='float32',compress='deflate',nodata=-9999)
from functools import lru_cache
@lru_cache(maxsize=12)
def read(y):
    path=root/f'data/labels/Bengaluru_Urban_{y}.tif'
    if not path.exists():path=root/f'data/growth_annual/{y}.tif'
    with rio.open(path) as src:
        assert src.shape==(H,W) and src.transform==profile['transform'] and src.crs==profile['crs']
        a=src.read(1)
        if src.count>1:assert np.array_equal(a>=.5,src.read(2)==1)
        return a
def feature(y,lag,ids):
    now=read(y);past=read(y-lag)
    good=(now>=0)&(past>=0)
    assert good.ravel()[ids].all()
    def take(a):return a.ravel()[ids].astype('f')
    x=[take(now),take(past),take(now-past),take(distance_transform_edt(now<.5))]
    for size in [3,11,33]:
        den=np.maximum(uniform_filter(good.astype('f'),size,mode='constant'),1e-6)
        def smooth(a):return take(uniform_filter(np.where(good,a,0).astype('f'),size,mode='constant')/den)
        x.extend([smooth(now),smooth(now>=.5),smooth(now-past),smooth((now>=.5)&(past<.5))])
    # Use only observations already available at the forecasting origin.
    path=root/f'data/processed/landsat/Bengaluru_{y}.tif'
    if not path.exists():path=root/f'data/growth_landsat/{y}.tif'
    with rio.open(path) as src:
        assert src.transform==profile['transform'] and src.crs==profile['crs']
        blue,green,red,nir,swir,far=src.read().astype('f')
    for band in [blue,green,red,nir,swir,far]:
        band[(band<-.1)|(band>1.2)]=np.nan
        x.append(take(band))
    for first,second in [(nir,red),(swir,nir),(green,swir),(far,red)]:
        idx=(first-second)/np.maximum(first+second,.01)
        x.append(take(idx))
        values=np.nan_to_num(idx)
        x.extend([take(uniform_filter(values,k)) for k in [3,11]])
    return np.column_stack(x)
def split(ids):
    row,col=np.divmod(ids,W)
    block=192
    b=(row//block*3+col//block*7)%5
    inside=(row%block>=17)&(row%block<block-17)&(col%block>=17)&(col%block<block-17)
    return (b!=0)&inside,(b==0)&inside
def eligible(y,lag,target=None):
    n=read(y)
    ok=(n>=0)&(n<.5)&(read(y-lag)>=0)
    if target is not None:ok&=read(target)>=0
    return np.flatnonzero(ok)
def fit(samples,origin,spatial=False):
    train=[k for k in samples if k+2<=origin]
    assert max(train)+2<=origin
    x=[];z=[]
    for k in train:
        X,Y,ids=samples[k]
        keep=split(ids)[0] if spatial else slice(None)
        x.append(X[keep]);z.append(Y[keep])
    clf=HistGradientBoostingClassifier(max_iter=85,learning_rate=.085,max_leaf_nodes=15,min_samples_leaf=110,l2_regularization=3,early_stopping=False,random_state=71)
    clf.fit(np.vstack(x),np.concatenate(z))
    return clf,train
def metrics(s,truth,ids):
    n=len(s)
    top=np.argpartition(-s,n//10)[:n//10]
    return dict(ap=float(average_precision_score(truth,s)),precision10=float(truth[top].mean()),recall10=float(truth[top].sum()/truth.sum()),brier=float(np.mean((s-truth)**2)),estimated_km2=float(s.sum(dtype=np.float64)*.0009))
def audit(y,ids,X,s,train,spatial):
    truth=read(y+2).ravel()[ids]>=.5
    d=dict(origin=y,target=y+2,training_origins=train,spatial=spatial,n=len(ids),gains=int(truth.sum()),observed_km2=float(truth.sum()*.0009),rate=float(truth.mean()),model=metrics(s,truth,ids))
    for name,col in [('current_score',0),('nearby_built',9)]:
        ref=metrics(X[:,col],truth,ids)
        d[name]={k:ref[k] for k in ['ap','precision10','recall10']}
    d['no_change_brier']=float(truth.mean())
    d['bands']=[]
    order=np.argsort(-s)
    for a,b in [(0,10),(10,30),(30,100)]:
        k=order[len(order)*a//100:len(order)*b//100]
        d['bands'].append(dict(range=[a,b],n=len(k),observed=float(truth[k].mean()),mean_score=float(s[k].mean())))
    print(y+2,'spatial' if spatial else 'time','AP vs current vs nearby',*[round(d[k]['ap'],4) for k in ['model','current_score','nearby_built']],'top10',round(d['model']['precision10'],3),'rate',round(d['rate'],3),flush=True)
    return d
def write_map(name,ids,s):
    a=np.full(H*W,-9999,dtype='f');a[ids]=s
    with rio.open(out/name,'w',**profile) as f:f.write(a.reshape(H,W),1)
def run():
    global out
    annual='--annual' in sys.argv
    out=out/('spectral_annual' if annual else 'spectral')
    out.mkdir(exist_ok=True)
    lag=2
    origins=list(range(2017,2024)) if annual else [2017,2019,2021,2023]
    samples={}
    for y in origins:
        ids=eligible(y,lag,y+2)
        ids=np.random.default_rng(y).choice(ids,size=min(len(ids),90000),replace=False)
        samples[y]=(feature(y,lag,ids),read(y+2).ravel()[ids]>=.5,ids)
        print('sampled',y,flush=True)
    reports=[]
    audits=[2019,2020,2021,2022,2023] if annual else [2019,2021,2023]
    if annual and (root/'data/growth_annual/2026.tif').exists():audits.append(2024)
    for y in audits+[2025]:
        ids=eligible(y,lag,y+2 if y<2025 else None)
        X=feature(y,lag,ids)
        clf,train=fit(samples,y)
        s=clf.predict_proba(X)[:,1].astype('f')
        if y in [2023,2025]:write_map(f'risk_{y+2}.tif',ids,s)
        if y==2025:
            joblib.dump(clf,out/'growth_2027.joblib')
            q=np.quantile(s,[.7,.9])
            summary=dict(train=train,cutoffs=q.tolist(),eligible=len(s),expected_gross_km2=float(s.sum(dtype='d')*.0009))
            (out/'forecast.json').write_text(json.dumps(summary,indent=2))
            print(summary,flush=True)
            break
        reports.append(audit(y,ids,X,s,train,False))
        if y==2023:
            hold=split(ids)[1]
            model,train=fit(samples,y,True)
            reports.append(audit(y,ids[hold],X[hold],model.predict_proba(X[hold])[:,1],train,True))
        (out/'validation.json').write_text(json.dumps(reports,indent=2))
    print('Finished',out,flush=True)
if __name__=='__main__':run()
