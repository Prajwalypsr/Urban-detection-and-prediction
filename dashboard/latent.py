"""Two-year growth rankings with a shared gated spatial encoder and dual targets."""
from pathlib import Path
import os, json, time, sys
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='3'
import numpy as np
import torch as t
from torch import nn
import torch.nn.functional as F
from scipy.ndimage import uniform_filter as mean
import challenge as ch
from challenge import g,review,rio,root,here
out=ch.out/'latent'
HALO=10
SIDE=48
DEVICE='cuda'
NAME='Spatial GRU'
def train_years(origin):
    if not 2019<=origin<=2025:raise ValueError(origin)
    return list(range(2017,origin-1))

class SpatialGRU(nn.Module):
    """Shared update over three annual frames, followed by dilated context and two heads."""
    def __init__(self):
        super().__init__()
        self.state=nn.Conv2d(16,16,3,padding=1)
        self.input=nn.Conv2d(8,32,1)
        self.local=nn.Conv2d(40,24,1)
        self.near=nn.Conv2d(24,16,3,padding=1)
        self.far=nn.Conv2d(16,16,3,dilation=3,padding=3)
        self.head=nn.Sequential(nn.Conv2d(40,24,1),nn.SiLU(),nn.Conv2d(24,2,1))
    def forward(self,x):
        # 3 x 8 temporal channels, 24 endpoint and context channels.
        h=t.zeros_like(x[:,:8])
        for a in x[:,:24].chunk(3,dim=1):
            reset,update,u,v=self.input(a).chunk(4,1)
            z,b=self.state(t.cat([a,h],1)).chunk(2,1)
            gate=t.sigmoid(update+z)
            h=h+gate*(t.tanh(u+b*t.sigmoid(reset)+v*h)-h)
        local=F.silu(self.local(t.cat([h,x[:,16:]],1)))
        wide=F.silu(self.far(F.silu(self.near(local))))
        return self.head(t.cat([local,wide],1)).float()

def frame(a):
    valid=a>=0
    b=np.where(valid,a,0)
    features=[b*3,(b-.5)*4,valid.astype('f'),(a>=.5).astype('f')]
    for size in [3,11]:
        den=np.maximum(mean(valid.astype('f'),size,mode='constant'),1e-6)
        features.extend([mean(v,size,mode='constant')/den for v in [b,(a>=.5).astype('f')]])
    return np.stack(features,-1).astype('float16')

def spectral(y):
    p=root/f'data/processed/landsat/Bengaluru_{y}.tif'
    if not p.exists():p=root/f'data/growth_landsat/{y}.tif'
    with rio.open(p) as f:
        assert f.transform==ch.tr and f.crs==g.profile['crs'] and f.shape==(g.H,g.W)
        a=f.read(masked=True).astype('f').filled(np.nan)
    blue,green,r,n,s,w=a
    valid=np.isfinite(a).all(0)&(a.min(0)>=-.1)&(a.max(0)<=1.2)
    def idx(x,y):return np.clip((x-y)/np.maximum(x+y,.01),-1,1)
    b=np.stack([blue*5,green*5,r*5,n*3,s*3,w*4,idx(n,r),idx(s,n)],-1)
    b[~valid]=-2
    return b.astype('float16')

def pack(a):
    if not np.isfinite(a).all():raise ValueError('Non-finite input')
    return t.as_tensor(a,device=DEVICE,dtype=t.float16)
def sources(data):
    dem,slope=ch.load('terrain',1)
    rd,metro=ch.distance(ch.src/'roads2017.json')
    pop=ch.load('pop',3)[0]
    light=ch.load('lights',10)
    def up(a,n):return a.repeat(n,0).repeat(n,1)[:g.H,:g.W]
    def log(a):return np.log1p(np.maximum(a,0))/5
    static=np.stack([(dem-900)/100,slope/10,log(rd),log(metro),log(up(pop,3))],-1)
    fixed=pack(np.nan_to_num(static,nan=-2))
    del static,rd,metro,dem,slope
    frames={};bands={};extras={}
    for y in range(2015,2026):
        frames[y]=pack(frame(data[y]))
        bands[y]=pack(spectral(y)) if y!=2016 else t.full_like(bands[2015],-2)
        if y>=2017:
            b=np.stack([log(up(light[y-2017],10)),data[y]-data[y-2],data[y]-data[y-1]],-1)
            extras[y]=pack(np.nan_to_num(b,nan=-2))
        print('Prepared',y,flush=True)
        yield y,(frames,bands,extras,fixed)

def inputs(src,y):
    a,b,c,f=src
    return a[y-2],a[y-1],a[y],b[y-2],b[y],c[y],f

def target(data,y,spatial):
    ids=review.eligible(data[y],data[y-2])
    if spatial:ids=ids[g.split(ids)[0]]
    z=np.full((g.H,g.W),-1,'f')
    z.ravel()[ids]=data[y+2].ravel()[ids]
    return t.as_tensor(z,device=DEVICE)

def lossfn(pred,z):
    ok=z>=0
    event=F.binary_cross_entropy_with_logits(pred[:,0],(z>=.5).float(),reduction='none')
    aux=(pred[:,1].sigmoid()-z).square()
    return ((event+1.5*aux)*ok).sum()/ok.sum().clamp_min(1)

def build(src,data,y,spatial=False):
    rng=np.random.default_rng(640+y)
    t.manual_seed(640+y)
    net=SpatialGRU().to(DEVICE,memory_format=t.channels_last)
    optim=t.optim.AdamW(net.parameters(),lr=.004,weight_decay=.002)
    years=train_years(y)
    pairs={}
    for k in years:
        if k+2>y:raise ValueError('Lookahead')
        z=target(data,k,spatial)
        pairs[k]=(inputs(src,k),z)
    steps=320+35*len(years)
    sched=t.optim.lr_scheduler.OneCycleLR(optim,.005,total_steps=steps,pct_start=.12)
    span=SIDE+2*HALO
    i=t.arange(span,device=DEVICE)
    grid=[(u,v) for u in range(0,g.H-span,SIDE) for v in range(0,g.W-span,SIDE)
          if np.any(data[2015][u:u+span,v:v+span]>=0)]
    grid=t.tensor(grid,device=DEVICE)
    for step in range(steps):
        k=int(rng.choice(years))
        tensors,z=pairs[k]
        uv=grid[t.randint(len(grid),(8,),device=DEVICE)]
        rows=uv[:,0,None,None]+i[None,:,None]
        cols=uv[:,1,None,None]+i[None,None,:]
        x=t.cat([a[rows,cols] for a in tensors],-1).permute(0,3,1,2).float()
        gold=z[rows,cols][:,HALO:-HALO,HALO:-HALO]
        optim.zero_grad(set_to_none=True)
        with t.autocast('cuda',dtype=t.bfloat16):
            pred=net(x)[:,:,HALO:-HALO,HALO:-HALO]
        loss=lossfn(pred,gold)
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(),2.,error_if_nonfinite=True)
        optim.step()
        sched.step()
    return net.eval()

@t.inference_mode()
def infer(net,tensors):
    scores=np.zeros((g.H,g.W),'f')
    for u in range(0,g.H,384):
        for v in range(0,g.W,384):
            p,q=max(0,u-HALO),max(0,v-HALO)
            x=t.cat([a[p:u+384+HALO,q:v+384+HALO] for a in tensors],-1)
            x=x.permute(2,0,1)[None].float()
            pred=net(x)[0,0].sigmoid()
            scores[u:u+384,v:v+384]=pred[u-p:u-p+384,v-q:v-q+384].cpu().numpy()
    if not np.isfinite(scores).all():raise ValueError('Scores invalid')
    return scores

def better(a,b):
    return a['ap']>b['ap'] and a['budget']['10']['precision']>b['budget']['10']['precision']
def gate(report):
    early=np.mean([report['years'][str(y)][NAME]['ap']-report['years'][str(y)]['XGBoost']['ap'] for y in range(2021,2025)])
    return bool(early>0 and all(better(report[k][y][NAME],report[k][y]['XGBoost']) for k in ['years','spatial'] for y in ['2025','2026']))

def run():
    assert t.cuda.is_available() and t.cuda.is_bf16_supported()
    t.backends.cudnn.deterministic=True
    t.backends.cudnn.benchmark=False
    out.mkdir(exist_ok=True)
    old=json.loads((ch.out/'district.json').read_text())
    assert old['candidate']=='XGBoost'
    data,grid=review.aligned(root)
    report={'years':{},'spatial':{},'name':NAME}
    start=time.time()
    for y,src in sources(data):
        if y<2019:continue
        label=str(y+2)
        for spatial in ([False,True] if y in [2023,2024] else [False]):
            mode='spatial' if spatial else 'years'
            net=build(src,data,y,spatial)
            scores=infer(net,inputs(src,y))
            ids=review.eligible(data[y],data[y-2])
            if not spatial:
                np.save(out/f'{label}.npy',scores.ravel()[ids])
            if y==2025:
                t.save(dict(origin=y,train=train_years(y),state=net.state_dict()),out/'model.pt')
                continue
            if spatial:ids=ids[g.split(ids)[1]]
            ids=ids[data[y+2].ravel()[ids]>=0]
            truth=data[y+2].ravel()[ids]>=.5
            m=review.evaluate(scores.ravel()[ids],truth)
            incumbent=old[mode][label]['XGBoost']
            def counts(r):
                d=r['budget']['10']
                return d['flagged'],d['hits']+d['missed']
            assert counts(incumbent)==counts(m)
            report[mode][label]={NAME:m,'XGBoost':incumbent}
            print(label,mode,'AP and precision',[(round(r['ap'],5),round(r['budget']['10']['precision'],5)) for r in [m,incumbent]],round(time.time()-start),'s',flush=True)
            (out/'progress.json').write_text(json.dumps(report,allow_nan=False))
            del scores,net
    report['passed']=gate(report)
    print('Passed against XGBoost',report['passed'],flush=True)
    review.NAMES[2]=NAME
    def predict(origin,ids):
        s=np.load(out/f'{origin+2}.npy')
        assert len(s)==len(ids)
        return s
    result=review.project(data,predict,out/'replay',grid)
    for label,row in report['years'].items():
        assert all(result['tests'][int(label)]['models'][2][k]==v for k,v in row[NAME].items())
    report['passed']=report['passed'] and result['passed'] and result['winner']==2
    (out/'comparison.json').write_text(json.dumps(report,indent=2,allow_nan=False))
if __name__=='__main__':run()
