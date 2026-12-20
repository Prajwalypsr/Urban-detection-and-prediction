"""Evaluate the locked odd-year procedure on unused even-year sequences."""
from growth_spectral import *
dest=out/'spectral'
folds=[2018,2020,2022,2024]
def needed(y):
    return all((root/f'data/growth_annual/{k}.tif').exists() for k in (y-2,y,y+2))
def score():
    samples={}
    results=[]
    for y in [2017,2019,2021]:
        ids=eligible(y,2,y+2)
        ids=np.random.default_rng(y).choice(ids,size=90000,replace=False)
        samples[y]=(feature(y,2,ids),read(y+2).ravel()[ids]>=.5,ids)
    for j in range(140):
        for y in folds[1:]:
            if not needed(y) or any(r['origin']==y for r in results):continue
            ids=eligible(y,2,y+2)
            X=feature(y,2,ids)
            clf,train=fit(samples,y)
            s=clf.predict_proba(X)[:,1].astype('f')
            results.append(audit(y,ids,X,s,train,False))
            (dest/'additional_checks.json').write_text(json.dumps(results,indent=2))
        if len(results)==3:return
        time.sleep(5)
    print('Incomplete label downloads')
if __name__=='__main__':score()
