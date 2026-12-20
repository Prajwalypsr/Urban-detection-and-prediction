"""Build and test the audit view against the original Urban Scope satellite explorer."""
import json,shutil,subprocess,sys,os
from pathlib import Path
BASE=Path(__file__).resolve().parent
root=BASE.parent
from study import extend,enrich,load
results=BASE/'benchmark'/'selected' if load('district')['passed'] else BASE/'review_data'
def read(path):return path.read_text(encoding='utf-8-sig')
HOOK=r"""
// The forecast and the replay use the same pixel rank and the same legend.
const proof=/*EVIDENCE*/
const cost=p=>Math.round(p*1000)/10+'%',areaFmt=v=>fmt(v)+' km²'
let checkYear=2025,budget=10,reference=false,backdrop=false,stampAudit=0,decoded=null,sourceYear=null,baseYearImage=null
const isReview=()=>mode===2||mode===5
function evidencePanel(){
 const future=mode===2,year=future?2027:checkYear
 const test=proof.tests[future?2025:year],method=reference?0:proof.winner
 const v=test.models[method].budget[budget],base=test.models[0].budget[budget]
 const nf=n=>n.toLocaleString('en-US')
 let h='<div class="tag">'+(future?'Outlook from 2025':(year-2)+' → '+(year===2026?'Nov 2026':year)+' · replay')+'</div>'
 if(future&&!proof.passed){$('info').innerHTML=h+'<h1>Forecast withheld</h1><p>The selected model did not beat the latest-score baseline on both later checks.</p><button onclick="go(5)">See past results</button>';return}
 h+=future?'<h1>Where might Bengaluru grow?</h1>':'<h1>What did we get right?</h1>'
 h+='<p>'+(future?'Orange marks the top '+budget+'% of non-built land by estimated chance of development.':'The model used data through '+(year-2)+'. Compare its flags with '+(year===2026?'January–November 2026':'the '+year)+' satellite classifications.')+'</p>'
 if(point&&decoded){
 let [x,y]=point,ix=(y*W+x)*4,k=decoded[ix+(reference?2:0)],flag=k>=({1:6,5:5,10:4,20:3})[budget],hit=decoded[ix+1]
 h+='<div class="note"><b>Selected 30 m cell</b><br>'+(!k?'Outside coverage':k===1?'Already built-up at the start':future?(flag?'Flagged for review':'Outside the selected group'):flag?(hit?'Correctly flagged':'False alarm'):(hit?'Missed growth':'Correctly left unflagged'))+'</div>'
 }
 if(box&&decoded){
 let n=0,f=0,g=0,t=0
 for(let j=box[1];j<box[3];j++)for(let i=box[0];i<box[2];i++){
 let k=(j*W+i)*4,r=decoded[k+(reference?2:0)]
 if(r<2)continue
 n++;let marked=r>=({1:6,5:5,10:4,20:3})[budget]
 if(marked)f++
 if(decoded[k+1]){g++;if(marked)t++}
 }
 h+='<div class="note"><b>Selected area</b>'+(!n?'<p>No eligible cells</p>':row('Flagged land',areaFmt(f*.0009))+(future?'':row('Correct / missed',nf(t)+' / '+nf(g-t))+row('False alarms',nf(f-t))))+'</div>'
 }
 if(box||point)h+='<button onclick="box=point=null;draw();evidencePanel()">Clear selection</button><hr>'
 if(future){
 h+='<div class="big">'+fmt(Math.max(1,Math.floor(proof.eligible*budget/100))*.0009)+' <span>km²</span></div><small>Flagged for review across the district</small>'
 h+='<div class="note">'+(proof.area===null?'The area forecast failed a historical check. The map shows relative likelihood only.':'Estimated newly built-up area across the district <b>'+areaFmt(proof.area)+'</b>. This excludes losses and stays the same when you change the highlighted share.')+'</div>'
 h+='<h2>In the 2025 check</h2>'+row('Flags that were correct',cost(v.precision))+row('New growth found',cost(v.recall))+'<button class="on" onclick="checkYear=2025;go(5)">Check predictions →</button>'
 }else{
 h+='<small>District-wide · '+nf(test.total)+' eligible cells</small><div class="big">'+cost(v.precision)+'</div><p>of flagged cells became built-up.</p>'+row('New growth found',cost(v.recall))+row('Correct flags',nf(v.hits))+row('Missed growth',nf(v.missed))+row('False alarms',nf(v.false))
 h+='<div class="note">At the same '+budget+'% coverage, the simple baseline got <b>'+cost(base.precision)+'</b> of its flags right. It ranks cells by their latest built score.</div>'
 }
 h+='<details><summary>How to read this</summary>Each cell covers 30 × 30 m. The model ranks places that could cross the Dynamic World built threshold of 0.5 over two years. Classification changes can reflect noise or seasonal effects. Individual construction is unverified. The satellite backdrop shows the starting year.</details>'
 $('info').innerHTML=h
}
function switchBudget(b){budget=+b;refreshAudit()}
function refreshAudit(){
 if(!isReview()||!decoded)return
 const future=mode===2,threshold=({1:6,5:5,10:4,20:3})[budget]
 let surf=surface(),g=surf.getContext('2d'),im=g.createImageData(W,H),d=im.data
 const colors=[0,0x70847f,0xdce7df,0xee740c,0x087d5e,0xb6385d,0x674ec6]
 for(let k=0;k<d.length;k+=4){
  const code=decoded[k+(reference?2:0)]
  if(!code)continue
  const hit=decoded[k+1],mark=code>=threshold
  const kind=code===1?1:future?(mark?3:2):mark?(hit?4:5):hit?6:2
  if(backdrop&&baseYearImage&&kind<3)continue
  const rgb=colors[kind];d[k]=rgb>>16;d[k+1]=(rgb>>8)&255;d[k+2]=rgb&255;d[k+3]=255
 }
 g.putImageData(im,0,0);layers=[surf]
 const keys=future?[[3,'Flagged']]:[[4,'Correct flag'],[5,'False alarm'],[6,'Missed growth']]
 if(!backdrop||!baseYearImage)keys.push([1,'Already built-up'],[2,future?'Other land':'Correctly unflagged'])
 $('legend').innerHTML=keys.map(([n,s])=>'<span><i class="dot" style="background:#'+colors[n].toString(16).padStart(6,'0')+'"></i>'+s+'</span>').join('')+(backdrop&&baseYearImage?'<small>Sentinel-2 · '+((future?2027:checkYear)-2)+'</small>':'')
 evidencePanel();draw()
}
async function auditView(){
 const future=mode===2,year=future?2027:checkYear,ticket=++stampAudit
 $('pair').hidden=$('swipe').hidden=$('sides').hidden=$('layer').hidden=true
 $('predictPhoto').hidden=false;$('predictPhoto').textContent=backdrop?'Map view':'Satellite view'
 $('alphaBox').hidden=!backdrop;$('auditTools').hidden=false
 $('method').hidden=future;$('method').value=reference?'base':'model';$('coverage').value=budget
 $('play').disabled=true;$('play').hidden=true
 $('years').innerHTML=future?'<b>2025 baseline → 2027 outlook</b>':[2021,2022,2023,2024,2025,2026].map(yr=>'<button class="'+(yr===year?'on':'')+'" onclick="checkYear='+yr+';box=point=null;auditView()">'+yr+(yr===2026?'*':'')+'</button>').join('')
 $('status').hidden=false;$('status').textContent='Loading '+year+'…';$('legend').innerHTML=''
 decoded=null;layers=[];baseYearImage=null;ctx.clearRect(0,0,map.width,map.height);$('info').innerHTML=''
 if(future&&!proof.passed){$('status').textContent='Insufficient historical evidence';evidencePanel();return}
 try{
 const [im,photoBg]=await Promise.all([image(proof.maps[year]),backdrop?photo(frames.findIndex(f=>f.year===year-2)).catch(()=>null):null])
 if(ticket!==stampAudit||!isReview())return
 if(im.width!==W||im.height!==H)throw Error('Grid mismatch')
 const c=surface().getContext('2d');c.drawImage(im,0,0)
 decoded=c.getImageData(0,0,W,H).data;baseYearImage=photoBg
 $('status').hidden=true
 if(backdrop&&!photoBg){backdrop=false;$('alphaBox').hidden=true;$('predictPhoto').textContent='Satellite unavailable'}
 refreshAudit()
 }catch(e){if(ticket===stampAudit){$('status').textContent='Map unavailable. Check the audit files.'}}
}
function evidenceStats(){
 let tests=Object.values(proof.tests)
 const chart=Object.entries(proof.observed),mx=Math.max(...chart.map(v=>v[1]))
 $('analytics').innerHTML='<div class="tag">Bengaluru Urban District</div><h1>How well does the forecast work?</h1><div class="cards"><div class="card"><h2>Correct flags at 10% coverage</h2><p>Each test uses only data available two years earlier.</p>'+row('Test year','Model / baseline')+tests.map(v=>row(''+(v.origin+2)+(v.origin===2024?' · Jan–Nov':''),cost(v.models[proof.winner].budget[10].precision)+' / '+cost(v.models[0].budget[10].precision))).join('')+'<button onclick="go(5)">Inspect errors on the map</button><h2>Selected model</h2><b>'+proof.model+'</b><p>Average precision over 2021–24</p>'+proof.names.map((v,i)=>row(v,proof.meanAP[i].toFixed(3))).join('')+'<small>2025 and partial 2026 were used to check the selection. Historical results do not guarantee future accuracy.</small></div><div class="card"><h2>Built-up area · km²</h2>'+chart.map(([yr,v])=>'<div class="bar">'+yr+'<i style="width:'+v/mx*100+'%"></i><b>'+fmt(v)+'</b></div>').join('')+'<small>Dynamic World classifications on a common area. 2015 has partial coverage.</small></div><div class="card"><h2>Newly built-up area · km²</h2>'+row('Target','Estimated / observed')+tests.map(t=>row(''+(t.origin+2)+(t.origin===2024?'*':''),fmt(t.models[proof.winner].area)+' / '+fmt(t.observedArea))).join('')+'<small>* Jan–Nov 2026. Gross additions exclude land that changed back to non-built.</small></div><div class="card"><h2>Forecast limits</h2><p>The 2027 forecast starts in 2025. The 2026 imagery and partial labels are shown separately.</p><p>Area estimates are withheld unless they beat the historical average and stay within 20% of observed additions on both later tests.</p><p>Satellite colours vary by season. Scores do not include planning approvals or future infrastructure decisions.</p></div></div>'
}
const priorGo=go,priorUpdate=update,priorToggle=togglePrediction,priorPanel=panel,priorChoose=choose
function exitEvidence(){
 if(isReview()){layers=[];ctx.clearRect(0,0,map.width,map.height)}
 stampAudit++;$('auditTools').hidden=true;$('play').hidden=false;$('play').disabled=false;$('status').hidden=true
 decoded=null;baseYearImage=null;reference=false
}
go=function(i){
 exitEvidence()
 if(i!==2&&i!==5){priorGo(i);if(i===3)evidenceStats();return}
 stopMovie();stopPlay();stamp++;forecastRequest++;cached.clear();forecastPhoto=null;point=box=null
 $('main').classList.remove('photomode');$('area').hidden=false;$('main').hidden=false;$('analytics').hidden=true
 mode=i;y=6;layers=[];setMeasure(false);highlight();$('info').scrollTop=0;fit();auditView()
}
panel=function(){if(isReview()){if(decoded)evidencePanel();return}priorPanel()}
togglePrediction=function(){if(isReview()){backdrop=!backdrop;auditView();return}priorToggle()}
choose=function(i){if(i===6)return go(2);priorChoose(i)}
update=function(){
 if(isReview())return auditView()
 priorUpdate()
 if(mode===1){
 $('from').options[6].disabled=true;$('to').options[6].disabled=true
 $('years').lastElementChild.hidden=true;let note=$('legend').querySelector('small');if(note)note.remove()
 }
}
function attachAudit(){
 const nav=$('nav'),check=document.createElement('button')
 check.dataset.tab=5;check.textContent='Check predictions';check.onclick=()=>go(5);nav.insertBefore(check,nav.lastChild)
 $('layer').insertAdjacentHTML('afterend','<span hidden id="auditTools"><select id="coverage" aria-label="Share to flag" onchange="switchBudget(this.value)">'+[1,5,10,20].map(v=>option(v,'Top '+v+'%')).join('')+'</select> <select id="method" aria-label="Ranking method" onchange="reference=this.value===\'base\';refreshAudit()"><option value="model">Selected model</option><option value="base">Simple baseline</option></select></span>')
}
"""
QA=r"""for(let [width,height] of [[1366,820],[390,844]]){
 await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
 console.log(await evaluate(`(async()=>{
 const ok=(condition,msg)=>{if(!condition)throw Error(msg)}
 const wait=async()=>{for(let i=0;i<200;i++){if(decoded&&$('status').hidden)return;await new Promise(r=>setTimeout(r,80))}throw Error($('status').textContent)}
 ok(document.body.scrollWidth<=innerWidth+1,'page overflow')
 go(0);ok(stats.right>1000,'2025');go(1);ok(layers.length===2,'compare')
 go(5);await wait()
 for(const year of (innerWidth>850?[2021,2022,2023,2024,2025,2026]:[2025])){
   checkYear=year;await auditView();await wait()
   for(let col of [0,2]){
     const counts=new Array(7).fill(0),hits=new Array(7).fill(0)
     for(let j=0;j<decoded.length;j+=4){counts[decoded[j+col]]++;hits[decoded[j+col]]+=decoded[j+1]}
     for(const [share,level] of [[1,6],[5,5],[10,4],[20,3]]){
      let test=proof.tests[year].models[col===2?0:proof.winner].budget[share]
      ok(counts.slice(level).reduce((a,b)=>a+b,0)===test.flagged,'count '+year)
      ok(hits.slice(level).reduce((a,b)=>a+b,0)===test.hits,'hit '+year)
     }
   }
 }
 checkYear=2025;reference=true;switchBudget(5);await auditView();await wait()
 ok($('info').innerText.includes('False alarms'),'error panel')
 reference=false;switchBudget(10)
 go(2);if(proof.passed){await wait();togglePrediction();await wait();ok(baseYearImage,'satellite');point=[1000,1000];panel();ok($('info').innerText.includes('Selected'),'cell');box=[850,950,920,980];panel();ok($('info').innerText.includes('Selected area'),'box');togglePrediction();await wait()}
 else ok($('info').innerText.includes('withheld'),'gate')
 go(3);ok($('analytics').innerText.includes(proof.model),'audit stats')
 await go(4);for(let j=0;j<150&&!layers.length;j++)await new Promise(r=>setTimeout(r,80))
 ok(layers.length&&layers[0].width===5556,'satellite return')
 return 'PASS '+innerWidth+'px'
 })()`))
}
 ws.close()
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>chrome.kill())"""
def replace(s,old,new):
    if old not in s:raise RuntimeError('Unexpected dashboard version: '+old)
    return s.replace(old,new,1)
def integrate(s):
    if 'const proof=/*EVIDENCE*/' in s:return s
    s=replace(s,'async function init(){',HOOK+'\nasync function init(){')
    s=replace(s,'events();photoEvents();analytics();','events();photoEvents();attachAudit();evidenceStats();')
    s=replace(s,"const aerial=mode===2&&['imagery','riskPhoto'].includes($('layer').value)&&forecastPhoto","const aerial=isReview()?baseYearImage:null")
    assert "ctx.drawImage(aerial," in s
    s=replace(s,'</style>',"""nav{flex-wrap:wrap;justify-content:center}#auditTools{display:flex;gap:4px;background:transparent;box-shadow:none}
    #auditTools select{max-width:155px}
    #info p{line-height:1.4}#info .note{font-size:13px}
    @media(max-width:1070px){header small{display:none}nav button{padding:7px}}
    @media(max-width:650px){header{height:auto;display:grid;gap:5px;justify-items:center}nav{display:grid;grid-template-columns:repeat(3,1fr);width:100%}nav button{font-size:12px;padding:5px}#auditTools select{font-size:11px;padding:6px;max-width:122px}.tools{max-width:calc(100% - 58px)}.legend{font-size:11px}.photomode section{height:calc(100dvh - 138px)}}
    </style>""")
    return s
from compare_latent import compare_ui,add_comparison
HOOK,QA=compare_ui(*extend(HOOK,QA))
def evidence():
    d=json.loads(read(results/'results.json'))
    d['maps']=json.loads(read(results/'maps.json'))
    assert d['width']==1852 and d['height']==2122
    assert len(d['tests'])==6 and d['passed']==('2027' in d['maps'])
    return json.dumps(add_comparison(enrich(d)),allow_nan=False)
def build():
    original=BASE/'before_review'
    original.mkdir(exist_ok=True)
    for n in ['atlas.html','atlas.py','UrbanScope.html','viewer/index.html']:
        backup=original/n
        if not backup.exists():
            backup.parent.mkdir(exist_ok=True)
            shutil.copyfile(BASE/n,backup)
    payload=evidence()
    template=integrate(read(original/'atlas.html'))
    script=replace(read(original/'atlas.py'),"return (HERE/'atlas.html').read_text(encoding='utf-8')","from publish_review import evidence\n    return (HERE/'atlas.html').read_text(encoding='utf-8').replace('/*EVIDENCE*/',evidence())")
    compile(script,'atlas.py','exec')
    def rendered(name):
        return integrate(read(original/name)).replace('/*EVIDENCE*/',payload)
    index=rendered('viewer/index.html')
    standalone=rendered('UrbanScope.html')
    preview=BASE/'viewer'/'audit_preview.html'
    preview.write_text(index.replace("location.pathname.endsWith('/index.html')","location.pathname.endsWith('/audit_preview.html')"),encoding='utf8')
    current=read(BASE/'check_atlas.cjs')
    assert "if(process.env.PLAYBACK)" in current
    prefix=current.split('if(process.env.PLAYBACK)')[0].replace('dashboard/UrbanScope.html','dashboard/viewer/audit_preview.html')
    (BASE/'test_review.cjs').write_text(prefix+QA,encoding='utf8')
    report=json.loads(read(results/'results.json'))
    for y,v in report['tests'].items():
        m=v['models'][report['winner']]
        print(y, 'top10 precision, recall / baseline',*[round(z,4) for z in (m['budget']['10']['precision'],m['budget']['10']['recall'],v['models'][0]['budget']['10']['precision'])], 'gross', round(m['area'],1),round(v['observedArea'],1),flush=True)
    print(report['model'],report['passed'],report['area'],flush=True)
    subprocess.run(['node','--check','dashboard/test_review.cjs'],cwd=root,check=True)
    subprocess.run(['node','dashboard/test_review.cjs'],cwd=root,check=True,timeout=180)
    for file,content in [('atlas.html',template),('atlas.py',script),('UrbanScope.html',standalone),('viewer/index.html',index)]:
        path=BASE/file
        staged=path.with_suffix(path.suffix+'.stage')
        staged.write_text(content,encoding='utf8')
        os.replace(staged,path)
        assert read(path)==content
    print('Published both dashboards and verified contents.',flush=True)
if __name__=='__main__':build()

