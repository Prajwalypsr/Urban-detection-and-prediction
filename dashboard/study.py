"""Add tested comparisons to the regular dashboard build."""
from pathlib import Path
import io,json,base64
import numpy as np
from PIL import Image
base=Path(__file__).resolve().parent/'benchmark'
def load(n):return json.loads((base/(n+'.json')).read_text())
def enrich(d):
    district=load('district')
    assert district['transport']==2
    if district['passed'] and d['model']!=district['candidate']:raise ValueError('Rebuild selected candidate maps first')
    for y,test in d['tests'].items():
        entry=district['years'][y][district['candidate'] if district['passed'] else 'Existing']
        assert abs(test['models'][d['winner']]['ap']-entry['ap'])<1e-6
    rates=[]
    for y in range(2021,2027):
        a=np.asarray(Image.open(io.BytesIO(base64.b64decode(d['maps'][str(y)].split(',')[1]))))
        c,t=a[:,:,0],a[:,:,1]
        counts=np.bincount(c.ravel(),minlength=7)
        hits=np.bincount(c.ravel(),weights=t.ravel(),minlength=7)
        assert counts[2:].sum()==d['tests'][str(y)]['total']
        rates.append(np.stack((hits,counts)))
        if y==2025:
            regions={}
            for name,part in zip(['North-west','North-east','South-west','South-east'],[a[:1061,:926],a[:1061,926:],a[1061:,:926],a[1061:,926:]]):
                mask=part[:,:,0]>=4
                regions[name]=dict(flags=int(mask.sum()),hits=int(part[:,:,1][mask].sum()))
            assert sum(r['hits'] for r in regions.values())==d['tests']['2025']['models'][d['winner']]['budget']['10']['hits']
    groups=[np.sum(rates[:4],axis=0),*rates[4:]]
    bands=[dict(name=name,rate=[float(a[0,i]/a[1,i]) for a in groups]) for i,name in zip(range(6,1,-1),['Top 1%','1–5%','5–10%','10–20%','Remaining 80%'])]
    calibrated=all(abs(b['rate'][0]-r)<=.05 for b in bands for r in b['rate'][1:])
    print('Rank group stability',calibrated,bands)
    d['study']=dict(district=district,seasonal=load('seasonal'),regions=regions,bands=bands,calibrated=calibrated,radar=load('radar'),pilots=load('pilots'))
    return d
EXTRA=r"""
let siteTicket=0
async function renderSite(reset=false){
 const ticket=++siteTicket,yr=+$('siteYear').value,items=proof.study.pilots[yr],sel=$('sitePick')
 if(reset)sel.innerHTML=items.map((r,i)=>'<option value="'+i+'">Site '+(i+1)+'</option>').join('')
 const r=items[+sel.value],canvas=$('siteMap'),c=canvas.getContext('2d')
 const start=yr-2,under=yr===2025&&$('afterSite').checked?yr:start
 $('afterLabel').hidden=yr!==2025
 $('siteText').textContent='Loading imagery…';c.clearRect(0,0,120,120)
 try{
 const [bg,layer]=await Promise.all([photo(frames.findIndex(f=>f.year===under)),image(r.png)])
 if(ticket!==siteTicket||canvas!==$('siteMap'))return
 c.drawImage(bg,r.x*3,r.y*3,120,120,0,0,120,120)
 if($('overlaySite').checked)c.drawImage(layer,0,0)
 $('siteText').textContent='Satellite '+under+' · '+r.flags+' flagged of '+r.eligible+' eligible cells. '+(yr===2025?r.hits+' correct, '+(r.flags-r.hits)+' false, '+r.missed+' missed.':'Orange shows potential growth.')
 $('siteWhere').textContent='Centre in UTM 43N · '+(752280+r.x*30+600)+' E, '+(1464300-r.y*30-600)+' N'
 $('siteLegend').hidden=yr!==2025||!$('overlaySite').checked
 }catch(e){if(ticket===siteTicket)$('siteText').textContent='Image unavailable'}
}
const pilotUI='<details id="pilotUI" ontoggle="if(this.open)renderSite(true)"><summary>Open 10 m maps</summary><p>Each site covers 1.2 × 1.2 km. LightGBM flags the top tenth across the sample. The 2027 experiment uses all 15 sites.</p><select id="siteYear" aria-label="Pilot year" onchange="renderSite(true)"><option value="2025">2025 replay</option><option value="2027">2027 pilot</option></select> <select id="sitePick" aria-label="Pilot location" onchange="renderSite()"></select><p><label><input type="checkbox" checked id="overlaySite" onchange="renderSite()"> Overlay</label> <label id="afterLabel"><input type="checkbox" id="afterSite" onchange="renderSite()"> Outcome image</label></p><canvas id="siteMap" width="120" height="120" style="display:block;position:static;width:100%;max-width:360px;height:auto;image-rendering:pixelated"></canvas><small id="siteWhere"></small><p id="siteText"></p><div id="siteLegend"><b style="color:#087d5e">Green hits</b> · <b style="color:#b6385d">Red false alarms</b> · <b style="color:#674ec6">Purple misses</b></div></details>'
let outcomePhoto=false
function studyCards(){
 const a=proof.study,d=a.district,s=a.seasonal,n=d.candidate
 const ap=v=>v.ap.toFixed(3)
 const rows=(obj,fn)=>Object.entries(obj).map(([y,r])=>fn(y==='2026'?'2026*':y,r)).join('')
 const heading=(title,html)=>'<div class="card"><h2>'+title+'</h2>'+html+'</div>'
 const selected=d.passed?'New ranking passed the comparison.':'Kept the existing ranking. The challenger failed at least one check.'
 const test=heading('District test | 30 m','<p>'+selected+'</p>'+row('2021–24','Mean average precision')+Object.entries(d.mean).map(([k,v])=>row(k,v.toFixed(3))).join('')+'<p>Correct flags at 10% coverage</p>'+row('Year',n+' / existing')+rows(d.years,(y,r)=>row(y,cost(r[n].budget[10].precision)+' / '+cost(r.Existing.budget[10].precision)))+'<details><summary>Unseen blocks</summary><p>Average precision on buffered blocks omitted from training. Higher is better.</p>'+row('Year',n+' / simple')+rows(d.spatial,(y,r)=>row(y,ap(r[n])+' / '+ap(r.Simple)))+'</details><small>* Through November. Historical comparisons reuse previously examined years.</small>')
 const pilot=heading('Seasonal pilot | 10 m','<p>11 training sites and 4 separate test sites. These scores apply only to those test sites.</p>'+pilotUI+row('Year','Simple / LightGBM / ConvLSTM')+rows(s.years,(y,r)=>row(y,[r.Simple,r.LightGBM,r.ConvLSTM].map(ap).join(' / ')))+'<small>Average precision measures how well new built-up cells rank ahead of others. Higher is better.</small><details><summary>Second source check</summary><p>Mean change in Open Buildings score, 2021–23</p>'+row('Newly built-up',s.crosscheck.changed.toFixed(3))+row('Stayed non-built',s.crosscheck.stable.toFixed(3))+'<p>Both products use Sentinel-2. This comparison cannot independently confirm construction.</p></details>')
 const radar=a.radar
 const check=heading('Independent radar check','<p>Median change in Sentinel-1 radar return across 15 sites, January–April 2023 to January–April 2025.</p>'+row('Newly built-up',radar.new.toFixed(2)+' dB')+row('Stayed non-built',radar.stable.toFixed(2)+' dB')+'<small>Radar also responds to moisture and surface texture. This checks the labels in aggregate and cannot verify individual buildings.</small>')
 const geo=heading('Where were flags correct?','<p>2025 replay at 10% district coverage. Each region is a quarter of the map, clipped to the district.</p>'+Object.entries(a.regions).map(([k,v])=>row(k,v.flags?cost(v.hits/v.flags):'No flags')).join('')+'<small>Choose Check predictions to inspect individual mistakes.</small>')
 const bands=heading('How often did land change?','<p>Observed changes within each rank group. These are historic rates, not promises about individual plots.</p>'+row('Rank','2021–24 / 2025 / 2026*')+a.bands.map(b=>row(b.name,b.rate.map(cost).join(' / '))).join('')+'<p>'+ (a.calibrated?'All groups stayed within 5 percentage points in both later checks.':'Rates shifted by more than 5 percentage points. Individual probabilities are withheld.')+'</p><small>Sources include © OpenStreetMap contributors (ODbL), SRTM, WorldPop 2015, NOAA VIIRS, Dynamic World and Google Open Buildings Temporal.</small>')
 $('analytics').querySelector('.cards').insertAdjacentHTML('beforeend',test+pilot+geo+bands+check)
}
function photoControl(){
 if(mode!==5||!backdrop||!baseYearImage)return ''
 return '<button id="dateSwap" onclick="outcomePhoto=!outcomePhoto;auditView()">'+(outcomePhoto?'Show starting year':'Show outcome year')+'</button>'
}

"""
def extend(hook,qa):
    def sub(s,a,b):
        if a not in s:raise ValueError(a)
        return s.replace(a,b,1)
    hook=sub(hook,'function evidenceStats(){',EXTRA+'\nfunction evidenceStats(){')
    hook=sub(hook,'\n}\nconst priorGo','\n studyCards()\n}\nconst priorGo')
    hook=sub(hook,'f.year===year-2','f.year===(future||!outcomePhoto?year-2:year)')
    hook=sub(hook,'((future?2027:checkYear)-2)','(future?2025:checkYear-(outcomePhoto?0:2))')
    hook=sub(hook,'The satellite backdrop shows the starting year.','See the legend for the satellite year.')
    hook=sub(hook,"$('info').innerHTML=h\n","$('info').innerHTML=photoControl()+h\n")
    hook=sub(hook,'by estimated chance of development','ranked by potential to become built-up')
    hook=sub(hook,"if(point&&decoded){","if(point&&decoded&&point[0]>=0&&point[1]>=0&&point[0]<W&&point[1]<H){")
    hook=sub(hook,"row('Flagged land',areaFmt(f*.0009))","row('Flagged land',areaFmt(f*.0009))+row('Share of eligible land',cost(f/n))")
    hook=sub(hook,'function exitEvidence(){','function exitEvidence(){\n outcomePhoto=false')
    qa=sub(qa,'reference=false;switchBudget(10)',"""reference=false;switchBudget(10)
 backdrop=true;await auditView();await wait();ok($('dateSwap')&&$('legend').innerText.includes('2023'),'origin image')
 $('dateSwap').click();await wait();ok($('legend').innerText.includes('2025'),'outcome image')
 backdrop=false;outcomePhoto=false""")
    qa=sub(qa,"go(3);ok(","go(3);ok($('analytics').innerText.includes('Seasonal pilot')&&$('analytics').innerText.includes('Independent radar'),'new cards');ok(")
    qa=sub(qa,'await go(4);',"""$('pilotUI').open=true
 for(let i=0;i<200&&!$('siteText').textContent.includes('Satellite');i++)await new Promise(r=>setTimeout(r,50))
 ok($('sitePick').options.length===4&&$('siteText').textContent.includes('Satellite 2023'),'pilot replay')
 $('siteYear').value=2027;await renderSite(true);ok($('sitePick').options.length===15&&$('siteText').textContent.includes('Satellite 2025'),'pilot forecast')
 await go(4);""")
    return hook,qa
