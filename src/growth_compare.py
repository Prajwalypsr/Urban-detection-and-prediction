"""Evaluate new construction on precisely the original test-patch grid."""
from growth_model import *
import csv
folder=out/(sys.argv[1] if len(sys.argv)>1 else 'biennial')
rows=list(csv.DictReader((root/'outputs/phase2/convlstm_patches/test/metadata.csv').open()))
d=np.load(root/'outputs/phase3/evaluation/test_predictions.npz')
def patches(a):
    return np.stack([a[i:i+64,j:j+64] for m in rows for i,j in [(int(m['patch_row']),int(m['patch_col']))]])
a=patches(read(2023))
b=patches(read(2025))
assert np.array_equal(b>=.5,d['targets'][:,0])
with rio.open(folder/'risk_2025.tif') as f:r=patches(f.read(1))
ok=(a<.5)&(a>=0)&(r>=0)&(b>=0)
truth=b[ok]>=.5
old=d['predictions'][:,0][ok]>0
budget=old.sum()
def compare(score,positive=None):
    if positive is None:
        positive=np.zeros(len(score),bool)
        positive[np.argpartition(-score,budget-1)[:budget]]=True
    hits=(positive&truth).sum()
    return dict(hits=int(hits),precision=float(hits/budget),recall=float(hits/truth.sum()),AP=float(average_precision_score(truth,score)))
report=dict(observations=len(truth),gains=int(truth.sum()),budget=int(budget),legacy=compare(d['probabilities'][:,0][ok],old),baseline=compare(a[ok]),new=compare(r[ok]))
# Same area can appear repeatedly on the old patch grid. Also count each location once.
indices=patches(np.arange(H*W).reshape(H,W))[ok]
_,unique=np.unique(indices,return_index=True)
report['unique_cells']=len(unique)
report['unique_ap']={k:float(average_precision_score(truth[unique],v[unique])) for k,v in [('old_first_patch',d['probabilities'][:,0][ok]),('baseline',a[ok]),('new',r[ok])]}
print(report)
(folder/'matched_test.json').write_text(json.dumps(report,indent=2))
