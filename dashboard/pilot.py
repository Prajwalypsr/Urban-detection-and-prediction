"""10 m seasonal experiment. Four complete sites are excluded throughout training."""
import os,sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'src'))
os.environ['OMP_NUM_THREADS']='3'
import numpy as np, rasterio as rio,torch,review
from convlstm_model import ConvLSTM
from lightgbm import LGBMClassifier
src=here.parent/'data/drivers_v2'
out=here/'benchmark'
out.mkdir(exist_ok=True)
sites=sorted(p.name.split('_2017')[0] for p in src.glob('p*_2017.tif'))
assert len(sites)==15
train=np.arange(15)%4!=0
def read(name):
    with rio.open(src/(name+'.tif')) as f:
        assert f.shape==(120,120) and f.res==(10,10)
        return f.read(masked=True).filled(-1),f.transform
def stack(s):
    a,t=read(s+'_2017')
    b,u=read(s+'_2021')
    c,v=read('ob'+s[1:])
    assert t==u==v
    return np.concatenate([a,b]).reshape(9,6,120,120),c
frames,building=map(np.stack,zip(*map(stack,sites)))
assert np.isfinite(frames).all() and frames.max()<=1.001
print('Missing seasonal values',int((frames[:,:,:2]<0).sum()))
annual=frames[:,:,2]
data=np.moveaxis(frames,2,-1).copy()
def batch(origin,mask):
    i=origin-2017
    x=data[mask,i-2:i+1]
    y=annual[mask,i+2]
    eligible=(x[:,-1,:,:,2]>=0)&(x[:,-1,:,:,2]<.5)&(y>=0)
    return x,y>=.5,eligible
def flat(x,m):return x.transpose(0,2,3,1,4)[m].reshape(-1,18)
device='cuda' if torch.cuda.is_available() else 'cpu'
torch.set_num_threads(3)
torch.backends.cudnn.deterministic=True
def tensor(a):return torch.as_tensor(a,dtype=torch.float32,device=device)
# Reproduce the held-out 2025 comparison, then refit through 2025 for 2027.
def images(y,mask,tree):
    i=y-2017
    x=data[mask,i-2:i+1]
    ok=(x[:,-1,:,:,2]>=0)&(x[:,-1,:,:,2]<.5)
    if y==2023:ok&=annual[mask,i+2]>=0
    s=tree.predict(flat(x,ok))
    chosen=np.zeros(ok.shape,bool)
    chosen[ok]=np.isin(np.arange(len(s)),review.top(s,len(s)//10))
    report=[]
    for j,site in enumerate(np.array(sites)[mask]):
        a=np.zeros((120,120,4),np.uint8)
        flag=chosen[j]
        x0,y0=map(int,site[1:].split('_'))
        row=dict(x=x0,y=y0,flags=int(flag.sum()),eligible=int(ok[j].sum()))
        if y==2023:
            built=annual[mask,i+2][j]>=.5
            row.update(hits=int((flag&built).sum()),missed=int((~flag&built&ok[j]).sum()))
            a[flag&built]=[8,125,94,225]
            a[flag&~built]=[182,56,93,225]
            a[~flag&built&ok[j]]=[103,78,198,225]
        else:a[flag]=[238,116,12,225]
        row['png']=review.png(a)
        report.append(row)
    return report
# Repeat the deterministic 2025 fit without a text-model round trip.
x,z,m=map(np.concatenate,zip(*(batch(t,train) for t in range(2019,2022))))
fit=LGBMClassifier(n_estimators=75,num_leaves=15,min_child_samples=55,n_jobs=3,verbosity=-1,random_state=47)
fit.fit(flat(x,m),z[m])
tree=fit.booster_
test=images(2023,~train,tree)
d=json.loads((out/'seasonal.json').read_text())
for k in ['hits','missed']:
    assert sum(r[k] for r in test)==d['years']['2025']['LightGBM']['budget']['10'][k]
all_sites=np.ones(15,bool)
x,z,m=map(np.concatenate,zip(*(batch(t,all_sites) for t in range(2019,2024))))
model=LGBMClassifier(n_estimators=75,num_leaves=15,min_child_samples=55,n_jobs=3,verbosity=-1,random_state=47)
model.fit(flat(x,m),z[m])
model.booster_.save_model(str(out/'pilot2027.txt'))
pred=images(2025,all_sites,model.booster_)
(out/'pilots.json').write_text(json.dumps({2025:test,2027:pred},allow_nan=False))
print('Verified 2025 pilot counts',len(test),'forecast sites',len(pred))
