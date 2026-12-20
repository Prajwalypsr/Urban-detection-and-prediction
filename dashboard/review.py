"""Urban Scope • retrospective and prospective audit. No external downloads."""
from pathlib import Path
import sys, os, json, io, base64, math, csv, importlib.util
import numpy as np
from PIL import Image

BASE=Path(__file__).resolve().parent
YEARS=tuple(range(2021,2028))
TRAIN_TEST=(2021,2022,2023,2024)
SHARES=(1,5,10,20)
NAMES=['Latest built score','Local change frequency','Spectral boosted trees']
def png(a):
    f=io.BytesIO()
    Image.fromarray(a).save(f,'PNG',compress_level=4)
    return 'data:image/png;base64,'+base64.b64encode(f.getvalue()).decode()

def top(s,k):
    # Preserve the seeded tie order used by the published maps.
    s=np.asarray(s)
    if s.ndim!=1 or not np.issubdtype(s.dtype,np.number) or not np.isfinite(s).all():
        raise ValueError('Expected a finite one-dimensional score array')
    if isinstance(k,bool) or not isinstance(k,(int,np.integer)) or not 1<=k<=len(s):
        raise ValueError('Invalid inspection budget')
    if np.issubdtype(s.dtype,np.integer):s=s.astype(np.float64)
    order=np.random.default_rng(431).permutation(len(s))
    values=s[order]
    if k<len(s):
        cut=np.partition(values,len(s)-k)[len(s)-k]
        above=np.flatnonzero(values>cut)
        tied=np.flatnonzero(values==cut)[:k-len(above)]
        chosen=np.concatenate((above,tied))
        order=order[chosen]
        values=values[chosen]
    return order[np.argsort(-values,kind='stable')]

def evaluate(s,truth):
    s=np.asarray(s)
    truth=np.asarray(truth)
    if s.ndim!=1 or truth.ndim!=1 or s.shape!=truth.shape:
        raise ValueError('Scores and labels must be matching one-dimensional arrays')
    if not np.isfinite(s).all() or ((s<0)|(s>1)).any():
        raise ValueError('Scores must be finite and in [0, 1]')
    if not np.isin(truth,[0,1]).all():
        raise ValueError('Labels must be binary')
    truth=truth.astype(bool)
    if not 0<truth.sum()<len(truth):
        raise ValueError('Need both outcomes')
    order=top(s,len(s))
    tp=np.cumsum(truth[order])
    end=np.r_[np.flatnonzero(np.diff(s[order])!=0),len(s)-1]
    ap=float(np.sum((tp[end]/(end+1))*np.diff(np.r_[0,tp[end]]))/tp[-1])
    out={'ap':ap,'brier':float(np.mean((s.astype(float)-truth)**2)),'budget':{}}
    for share in SHARES:
        k=max(1,len(s)*share//100)
        hits=int(tp[k-1])
        out['budget'][str(share)]=dict(flagged=k,hits=hits,false=k-hits,missed=int(tp[-1])-hits,precision=hits/k,recall=hits/int(tp[-1]))
    return out

def groups(now,old,idx):
    # 30 m score, change over two years and fraction built in a 330 m square.
    def window(a):
        p=np.pad(a.astype(np.int32),((6,5),(6,5))).cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
        return (p[11:,11:]-p[11:,:-11]-p[:-11,11:]+p[:-11,:-11]).ravel()[idx]
    n=now.ravel()[idx];delta=n-old.ravel()[idx]
    score=np.minimum(49,(n*100).astype(int))
    density=window(now>=.5)/np.maximum(1,window(now>=0))
    sub=(score*7+np.digitize(delta,[-.15,-.05,-.015,.015,.05,.15]))*6+np.digitize(density,[.01,.1,.3,.5,.8])
    return score,sub

def freq(history,coarse,detail):
    # Never pool observations past the forecast origin.
    counts=np.sum(history,axis=0)
    n,h=counts
    prior=(h.sum()+1)/(n.sum()+2)
    base=(h.reshape(50,-1).sum(1)+200*prior)/(n.reshape(50,-1).sum(1)+200)
    pooled=(h+500*np.repeat(base,42))/(n+500)
    return base[coarse],pooled[detail]

def eligible(a,b):
    return np.flatnonzero((a>=0)&(a<.5)&(b>=0))

def aligned(root):
    import rasterio
    data={};grid=None
    for y in range(2015,2027):
        p=root/(f'data/labels/Bengaluru_Urban_{y}.tif' if y%2 else f'data/growth_annual/{y}.tif')
        with rasterio.open(p) as f:
            key=(f.shape,f.transform,f.crs)
            if grid is None:grid=key
            if grid!=key or f.crs.to_epsg()!=32643 or tuple(f.transform)[:6]!=(30,0,752280,0,-30,1464300) or f.shape!=(2122,1852):
                raise ValueError(f'Wrong extent or resolution: {p}')
            a=f.read(1,masked=True).astype('float32').filled(-1)
            if not np.isfinite(a).all() or (a>1).any() or ((a<0)&(a!=-1)).any():raise ValueError(f'Invalid score in {y}')
            if y%2 and not np.array_equal(a>=.5,f.read(2)==1):raise ValueError(f'Disagreement between score and mask for {y}')
            if y==2026 and f.tags().get('end_exclusive')!='2026-12-01':raise ValueError('Confirm the partial 2026 observation period')
            data[y]=a
    return data,grid

def legacy(root):
    path=root/'src/growth_spectral.py'
    spec=importlib.util.spec_from_file_location('spectral',path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    samples={}
    def forecast(origin,idx):
        for k in range(2017,origin-1):
            if k in samples:continue
            ids=mod.eligible(k,2,k+2)
            ids=np.random.default_rng(k).choice(ids,min(len(ids),90000),replace=False)
            samples[k]=(mod.feature(k,2,ids),mod.read(k+2).ravel()[ids]>=.5,ids)
        assert max(samples)+2<=origin
        model,train=mod.fit(samples,origin)
        if max(train)+2>origin:raise RuntimeError('Lookahead in model fit')
        return model.predict_proba(mod.feature(origin,2,idx))[:,1]
    return forecast

def project(data,score_fn,output,grid=None):
    hist={};scores={};stats={};actual={};common=np.ones(data[2015].shape,bool)
    for y in range(2015,2026):common&=data[y]>=0
    observed={y:float(((data[y]>=.5)&common).sum()*.0009) for y in range(2015,2026)}
    if common.sum()<.98*(data[2025]>=0).sum():raise ValueError('Inconsistent historical coverage')
    for origin in range(2017,2026):
        target=origin+2
        now,old=data[origin],data[origin-2]
        ids=eligible(now,old)
        if not len(ids):raise ValueError('Empty footprint')
        coarse,detail=groups(now,old,ids)
        if target in YEARS:
            past=[v for k,v in hist.items() if k<=origin]
            assert len(past)==origin-2018
            s0,s1=freq(past,coarse,detail)
            # Use the raw latest score for baseline ordering only. Frequency smoothing
            # calibrates its area estimate but is not used to improve its ranking.
            raw=now.ravel()[ids]
            s2=score_fn(origin,ids)
            if any(np.any((a<0)|(a>1)|~np.isfinite(a)) for a in (s0,s1,s2)):raise ValueError('Invalid risk output')
            scores[target]=(ids,raw,s1,s2,s0)
        if target<=2026:
            t=data[target].ravel()[ids]
            usable=t>=0
            if usable.mean()<.99:raise ValueError(f'Insufficient reference coverage {target}')
            change=t[usable]>=.5
            hist[target]=np.stack([np.bincount(detail[usable],minlength=2100),np.bincount(detail[usable],weights=change,minlength=2100)])
            if target in YEARS:
                actual[target]=(usable,change)
                m=[evaluate(z[usable],change) for z in (raw,s1,s2)]
                m[0]['brier']=float(np.mean((s0[usable]-change)**2))
                for d,z in zip(m,(s0,s1,s2)):d['area']=float(z[usable].sum(dtype=float)*.0009)
                stats[target]=dict(models=m,total=len(change),gains=int(change.sum()),origin=origin,trainThrough=origin)
                print(target,[round(v['ap'],4) for v in m],flush=True)
    average=[float(np.mean([stats[y]['models'][i]['ap'] for y in TRAIN_TEST])) for i in range(3)]
    winner=int(np.argmax(average))
    # Only show an operational watchlist if it beats raw score on BOTH later checks.
    passes=winner!=0 and all(stats[y]['models'][winner]['ap']>stats[y]['models'][0]['ap'] and stats[y]['models'][winner]['budget']['10']['precision']>stats[y]['models'][0]['budget']['10']['precision'] for y in (2025,2026))
    # Gross-addition estimate is independent of the size of the inspection list.
    # Estimate net growth separately only if a model of urban loss exists.
    for y in stats:
        reference=float(np.mean([hist[k][1].sum()*.0009 for k in range(max(y-4,2019),y-1)]))
        stats[y]['pastArea']=reference
        stats[y]['observedArea']=stats[y]['gains']*.0009
    def err(y):return abs(stats[y]['models'][winner]['area']-stats[y]['observedArea'])
    allow_area=passes and all(err(y)<abs(stats[y]['pastArea']-stats[y]['observedArea']) for y in (2025,2026))
    # Demand absolute error below 20% of actual additions too.
    allow_area=allow_area and all(err(y)<.20*stats[y]['observedArea'] for y in (2025,2026))
    view={};shape=common.shape
    for y in YEARS:
        ids,raw,s1,s2,s0=scores[y]
        risk=[raw,s1,s2][winner]
        pix=np.zeros((*shape,3),np.uint8);flat=pix.reshape(-1,3)
        flat[(data[y-2]>=.5).ravel(),0]=1
        if y<2027:
            keep,truth=actual[y]
            ids=ids[keep];risk=risk[keep]
            flat[ids,1]=truth
        flat[ids,0]=2
        for i,s in [(0,risk),(2,raw[keep] if y<2027 else raw)]:
            order=ids[top(s,len(ids))]
            flat[order,i]=2
            for share,code in [(20,3),(10,4),(5,5),(1,6)]:
                flat[order[:max(1,len(ids)*share//100)],i]=code
        if y<2027:
            for i,model in [(0,winner),(2,0)]:
                for share,code in [(20,3),(10,4),(5,5),(1,6)]:
                    chosen=flat[:,i]>=code
                    d=stats[y]['models'][model]['budget'][str(share)]
                    assert chosen.sum()==d['flagged'] and flat[chosen,1].sum()==d['hits']
        view[y]=png(pix)
    qty=float([s0,s1,s2][winner].sum(dtype=float)*.0009) if allow_area else None
    report=dict(model=NAMES[winner],names=NAMES,winner=winner,passed=passes,meanAP=average,area=qty,tests=stats,observed=observed,eligible=len(ids),width=shape[1],height=shape[0])
    output.mkdir(parents=True,exist_ok=True)
    if grid and passes:
        import rasterio
        a=np.full(shape,-9999,dtype='float32');a.ravel()[ids]=risk
        with rasterio.open(output/'ranking_2027.tif','w',driver='GTiff',height=shape[0],width=shape[1],transform=grid[1],crs=grid[2],count=1,dtype='float32',nodata=-9999,compress='deflate') as f:
            f.write(a,1);f.update_tags(model=NAMES[winner],origin='2025',horizon='2 years',meaning='Relative score for new built-up classification')
    (output/'maps.json').write_text(json.dumps(view if passes else {k:v for k,v in view.items() if k!=2027}),encoding='utf8')
    (output/'results.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')

    print(NAMES[winner], 'passes:',passes,'gross estimate:',qty)
    return report

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else BASE.parent
    print('Running two-year tests in',root,flush=True)
    data,grid=aligned(root)
    project(data,legacy(root),BASE/'review_data',grid)

