"""Frozen Prithvi HLS embeddings, evaluated on four unseen sites."""
import os,sys,json
from pathlib import Path
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='3'
import numpy as np, torch as t
import torch.nn.functional as F
import rasterio as rio
from terratorch.registry import BACKBONE_REGISTRY
from lightgbm import LGBMClassifier
sys.path.insert(0,str(Path(__file__).resolve().parent/'src')) if False else None
import challenge as ch
from challenge import g,review,root
out=ch.out/'prithvi'
out.mkdir(exist_ok=True)
files=sorted((root/'data/hls_prithvi').glob('*.tif'),key=lambda p:'p'+p.stem.split('_')[0]+'_'+p.stem.split('_')[1])
assert len(files)==15
train=np.arange(15)%4!=0
mean=t.tensor([1087,1342,1433,2734,1958,1363],device='cuda')[None,:,None,None]
std=t.tensor([2248,2179,2178,1850,1242,1049],device='cuda')[None,:,None,None]
net=BACKBONE_REGISTRY.build('prithvi_eo_v2_100_tl',pretrained=True,num_frames=1).cuda().eval()
for p in net.parameters():p.requires_grad_(False)
with rio.open(root/'data/labels/Bengaluru_Urban_2025.tif') as f:
    transform=f.transform;crs=f.crs
features={}
for i,path in enumerate(files):
    x,y=map(int,path.stem.split('_'))
    with rio.open(path) as f:
        assert f.transform==transform*rio.Affine.translation(x,y) and f.crs==crs
        a=f.read().reshape(9,6,40,40)
    good=(a!=-9999).all(1)
    # Missing reflectance is filled with the pretraining mean.
    z=t.as_tensor(a,device='cuda')
    mask=t.as_tensor(good,device='cuda')[:,None]
    z=t.where(mask,z*10000,mean.float())
    z=(z-mean)/std
    z=F.pad(z,(0,8,0,8),mode='reflect')
    with t.inference_mode():
        tokens=net.forward_features(z)[-1][:,1:,:]
        assert tokens.shape[1]==9, tokens.shape
        emb=tokens.transpose(1,2).reshape(9,-1,3,3)
        emb=F.interpolate(emb,size=(48,48),mode='bilinear',align_corners=False)[:,:,:40,:40]
        emb=emb.permute(0,2,3,1).cpu().numpy()
    labels={}
    for yr in range(2017,2027):
        labels[yr]=g.read(yr)[y:y+40,x:x+40].copy()
    features[i]=(a,good,emb,labels)
    print('Encoded',path.name,flush=True)
def batch(year,mask,latent):
    xx=[];zz=[]
    for i in np.flatnonzero(mask):
        a,valid,e,l=features[i]
        j=year-2017
        now=l[year];old=l[year-2];truth=l[year+2]
        ok=(now>=0)&(now<.5)&(old>=0)&(truth>=0)
        raw=np.concatenate([a[j].transpose(1,2,0),a[j-2].transpose(1,2,0),
            np.stack([now,old,now-old,valid[j],valid[j-2]],-1)],-1)
        if latent:raw=np.concatenate([raw,e[j],e[j-2],e[j]-e[j-2]],-1)
        xx.append(raw[ok]);zz.append(truth[ok]>=.5)
    return np.concatenate(xx),np.concatenate(zz)
report={'sites':[p.stem for p in files],'heldout':[p.stem for i,p in enumerate(files) if not train[i]],'years':{}}
for target in [2023,2024,2025,2026]:
    origin=target-2
    rec=report['years'][target]={}
    for latent in [False,True]:
        batches=[batch(k,train,latent) for k in range(2019,origin-1)]
        X=np.concatenate([x for x,z in batches]);Y=np.concatenate([z for x,z in batches])
        test,truth=batch(origin,~train,latent)
        # Fixed hyperparameters for both arms, no tuning on held-out sites.
        model=LGBMClassifier(n_estimators=100,num_leaves=15,min_child_samples=60,n_jobs=3,verbosity=-1,random_state=31)
        model.fit(X,Y)
        scores=model.predict_proba(test)[:,1]
        key='Prithvi + spectral' if latent else 'Spectral only'
        rec[key]=review.evaluate(scores,truth)
        print(target,key,'AP',round(rec[key]['ap'],4),'P10',round(rec[key]['budget']['10']['precision'],4),flush=True)
    (out/'comparison.json').write_text(json.dumps(report,indent=2,allow_nan=False))
print('Complete',flush=True)
