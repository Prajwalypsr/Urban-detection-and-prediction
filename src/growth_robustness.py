"""Spatial block bootstrap on fixed full-district 2025 rankings; not a future confidence interval."""
from growth_spectral import *
dest=out/(sys.argv[1] if len(sys.argv)>1 else 'spectral')
with rio.open(dest/'risk_2025.tif') as f:s=f.read(1)
ids=np.flatnonzero(s>=0);p=s.ravel()[ids]
base=read(2023).ravel()[ids];truth=read(2025).ravel()[ids]>=.5
assert (base<.5).all() and (base>=0).all()
def mask(score,share):
    k=int(len(score)*share)
    ans=np.zeros(len(score),bool);ans[np.argpartition(-score,k)[:k]]=True
    return ans
def row(score,share):
    pick=mask(score,share)
    return dict(precision=float(truth[pick].mean()),recall=float(truth[pick].sum()/truth.sum()))
d={i:{'model':row(p,i/100),'baseline':row(base,i/100)} for i in [1,5,10,20,30]}
# Compare the same geographic blocks when resampling the two methods.
m=mask(p,.1);b=mask(base,.1)
y,x=np.divmod(ids,W)
def bootstrap(size):
    _,area=np.unique((y//size)*100+x//size,return_inverse=True)
    sums=np.stack([np.bincount(area,weights=v) for v in [m,m&truth,b,b&truth,truth]],axis=1)
    rng=np.random.default_rng(71)
    N=len(sums)
    n,h,r,t,g=sums[rng.integers(0,N,(3000,N))].sum(1).T
    def interval(v):return np.quantile(v,[.025,.975]).tolist()
    return dict(blocks=N,precision=interval(h/n),recall=interval(h/g),delta_precision=interval(h/n-t/r))
result=dict(budgets=d,blocks={i:bootstrap(i) for i in [96,192,320]})
print(result,flush=True)
(dest/'robustness.json').write_text(json.dumps(result,indent=2))
