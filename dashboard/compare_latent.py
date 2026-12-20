"""Compare the experimental network only on historical outcomes."""
from pathlib import Path
import json,io,base64
import numpy as np
from PIL import Image
folder=Path(__file__).resolve().parent/'benchmark'/'latent'
def read(name):return json.loads((folder/name).read_text(encoding='utf8'))
def add_comparison(d):
    c=read('comparison.json')
    report=read('replay/results.json')
    if d['model']!='XGBoost' or report['winner']!=2 or report['model']!=c['name']:
        raise ValueError('Review the model selection before publishing')
    maps=read('replay/maps.json')
    def decode(s):return np.asarray(Image.open(io.BytesIO(base64.b64decode(s.split(',')[1]))))
    for year,test in d['tests'].items():
        actual=c['years'][year]
        assert actual['XGBoost']['budget']==test['models'][d['winner']]['budget']
        a=decode(maps[year]);b=decode(d['maps'][year])
        assert np.array_equal(a[:,:,1:],b[:,:,1:]) and np.array_equal(a[:,:,0]>=2,b[:,:,0]>=2)
        for share,code in [(1,6),(5,5),(10,4),(20,3)]:
            chosen=a[:,:,0]>=code
            m=actual[c['name']]['budget'][str(share)]
            assert chosen.sum()==m['flagged'] and a[:,:,1][chosen].sum()==m['hits']
    c['maps']={k:maps[k] for k in d['tests']}
    d['comparison']=c
    return d
def compare_ui(hook,qa):
    def swap(a,b):
        nonlocal hook
        if hook.count(a)!=1:raise ValueError(a)
        hook=hook.replace(a,b)
    swap('let checkYear=',"""let neural=false
function selectRank(value){
 neural=value==='network'
 reference=value==='base'
 auditView()
}
let checkYear=""")
    swap("reference=false\n}","reference=false;neural=false\n}")
    swap("reference?'base':'model'","reference?'base':neural?'network':'model'")
    swap(r"reference=this.value===\'base\';refreshAudit()","selectRank(this.value)")
    swap('>Selected model</option>', '>XGBoost</option><option value="network">Spatial GRU</option>')
    swap('image(proof.maps[year])','image((!future&&neural?proof.comparison.maps:proof.maps)[year])')
    swap('const v=test.models[method].budget[budget]',"const v=(!future&&neural?proof.comparison.years[year][proof.comparison.name]:test.models[method]).budget[budget]")
    swap('The model used data through ', "'+(neural?'Spatial GRU':reference?'The baseline':'XGBoost')+' used data through ")
    swap('const test=heading(', """const cmp=proof.comparison
 const pair=(r,f)=>f(r[cmp.name])+' / '+f(r.XGBoost)
 const neuralCard=heading('Deep learning comparison','<p>Spatial GRU learns neighbourhood changes over three years. Predict uses XGBoost.</p>'+row('Correct flags at 10%','GRU / XGBoost')+rows(cmp.years,(y,r)=>row(y,pair(r,v=>cost(v.budget[10].precision))))+'<details><summary>Unseen blocks</summary><p>Average precision on locations excluded from both training runs.</p>'+rows(cmp.spatial,(y,r)=>row(y,pair(r,ap)))+'</details><small>* January to November. Both methods use the same 30 m evaluation cells.</small><button onclick="go(5);selectRank(&quot;network&quot;)">Inspect GRU errors</button>')
 const test=heading(""")
    swap('test+pilot+geo+bands+check','neuralCard+test+pilot+geo+bands+check')
    marker="checkYear=2025;reference=true;"
    assert marker in qa
    qa=qa.replace(marker,"""checkYear=2025;selectRank('network');await wait()
 ok($('info').innerText.includes('Spatial GRU')&&$('method').value==='network','neural choice')
 for(let share of [1,5,10,20]){
 switchBudget(share)
 const a=proof.comparison.years[2025]['Spatial GRU'].budget[share]
 ok($('info').innerText.includes(a.hits.toLocaleString('en-US')),'neural hits')
 }
 selectRank('model');await wait();ok($('method').value==='model','reset')
 """+marker)
    return hook,qa
