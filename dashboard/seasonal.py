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
report={'sites':sites,'held':[s for i,s in enumerate(sites) if not train[i]],'years':{}}
for y in [2023,2024,2025]:
    origin=y-2
    x,z,m=map(np.concatenate,zip(*(batch(t,train) for t in range(2019,origin-1))))
    test,truth,ok=batch(origin,~train)
    gold=truth[ok]
    tree=LGBMClassifier(n_estimators=75,num_leaves=15,min_child_samples=55,n_jobs=3,verbosity=-1,random_state=47)
    tree.fit(flat(x,m),z[m])
    p=tree.predict_proba(flat(test,ok))[:,1]
    torch.manual_seed(41)
    net=ConvLSTM(6,12).to(device)
    opt=torch.optim.Adam(net.parameters(),lr=.006)
    X,Y,M=map(tensor,[x,z,m])
    for epoch in range(18):
        for idx in torch.randperm(len(x)).split(5):
            opt.zero_grad()
            logits=net(X[idx])[:,0]
            loss=torch.nn.functional.binary_cross_entropy_with_logits(logits,Y[idx],reduction='none')
            loss=(loss*M[idx]).sum()/M[idx].sum().clamp_min(1)
            loss.backward()
            opt.step()
    with torch.no_grad():q=net.eval()(tensor(test))[:,0].sigmoid().cpu().numpy()[ok]
    row={n:review.evaluate(s,gold) for n,s in [('Simple',test[:,-1,:,:,2][ok]),('LightGBM',p),('ConvLSTM',q)]}
    report['years'][y]=row
    print(y,len(gold),[(n,round(v['ap'],4)) for n,v in row.items()])
    if y==2023:
        a,b=building[~train].transpose(1,0,2,3)
        good=ok&(a>=0)&(b>=0)
        diff=b-a
        report['crosscheck']={'changed':float(diff[good&truth].mean()),'stable':float(diff[good&~truth].mean()),'cells':int(good.sum())}
        print(report['crosscheck'])
    if y==2025:
        torch.save(net.state_dict(),out/'seasonal.pt')
        tree.booster_.save_model(str(out/'seasonal.txt'))
(out/'seasonal.json').write_text(json.dumps(report,allow_nan=False,indent=2))
