const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process')
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'scope-'))
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-first-run','--disable-gpu','--user-data-dir='+dir,'--remote-debugging-port=0','about:blank'],{windowsHide:true,stdio:'ignore'})
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
async function run(){
 for(let i=0;i<100&&!fs.existsSync(dir+'/DevToolsActivePort');i++)await sleep(100)
 let port=parseInt(fs.readFileSync(dir+'/DevToolsActivePort','utf8'))
 let tab=(await (await fetch('http://127.0.0.1:'+port+'/json')).json()).find(x=>x.type==='page')
 const ws=new WebSocket(tab.webSocketDebuggerUrl)
 await new Promise(r=>ws.onopen=r)
 let n=0,handlers={}
 ws.onmessage=e=>{let obj=JSON.parse(e.data);if(obj.id)handlers[obj.id](obj.result);if(obj.method==='Runtime.exceptionThrown')console.log(obj.params.exceptionDetails.exception?.description)}
 const send=(method,params={})=>new Promise(r=>{handlers[++n]=r;ws.send(JSON.stringify({method,params,id:n}))})
 async function evaluate(expression){let ans=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(ans.exceptionDetails)throw Error(JSON.stringify(ans.exceptionDetails).slice(0,900));return ans.result.value}
 await send('Runtime.enable')
 await send('Page.navigate',{url:process.argv[2]||require('url').pathToFileURL(path.resolve('dashboard/viewer/audit_preview.html')).href})
 if(process.argv[2]){
 for(let i=0;i<100;i++){await sleep(300);if(await evaluate("document.querySelector('iframe')?.contentDocument?.body?.dataset.ready"))break}
 console.log(await evaluate("document.querySelector('iframe')?.contentDocument?.body?.innerText.slice(0,350)||document.body.innerText.slice(0,400)"))
 fs.writeFileSync(path.join(os.tmpdir(),'urbanpreviewserver.png'),Buffer.from((await send('Page.captureScreenshot')).data,'base64'))
 ws.close();return
 }
 for(let i=0;i<120;i++){await sleep(150);if(await evaluate('document.body?.dataset.ready'))break}
 console.log(await evaluate('document.body.innerText.slice(0,600)'))
 for(let [width,height] of [[1366,820],[390,844]]){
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
 checkYear=2025;selectRank('network');await wait()
 ok($('info').innerText.includes('Spatial GRU')&&$('method').value==='network','neural choice')
 for(let share of [1,5,10,20]){
 switchBudget(share)
 const a=proof.comparison.years[2025]['Spatial GRU'].budget[share]
 ok($('info').innerText.includes(a.hits.toLocaleString('en-US')),'neural hits')
 }
 selectRank('model');await wait();ok($('method').value==='model','reset')
 checkYear=2025;reference=true;switchBudget(5);await auditView();await wait()
 ok($('info').innerText.includes('False alarms'),'error panel')
 reference=false;switchBudget(10)
 backdrop=true;await auditView();await wait();ok($('dateSwap')&&$('legend').innerText.includes('2023'),'origin image')
 $('dateSwap').click();await wait();ok($('legend').innerText.includes('2025'),'outcome image')
 backdrop=false;outcomePhoto=false
 go(2);if(proof.passed){await wait();togglePrediction();await wait();ok(baseYearImage,'satellite');point=[1000,1000];panel();ok($('info').innerText.includes('Selected'),'cell');box=[850,950,920,980];panel();ok($('info').innerText.includes('Selected area'),'box');togglePrediction();await wait()}
 else ok($('info').innerText.includes('withheld'),'gate')
 go(3);ok($('analytics').innerText.includes('Seasonal pilot')&&$('analytics').innerText.includes('Independent radar'),'new cards');ok($('analytics').innerText.includes(proof.model),'audit stats')
 $('pilotUI').open=true
 for(let i=0;i<200&&!$('siteText').textContent.includes('Satellite');i++)await new Promise(r=>setTimeout(r,50))
 ok($('sitePick').options.length===4&&$('siteText').textContent.includes('Satellite 2023'),'pilot replay')
 $('siteYear').value=2027;await renderSite(true);ok($('sitePick').options.length===15&&$('siteText').textContent.includes('Satellite 2025'),'pilot forecast')
 await go(4);for(let j=0;j<150&&!layers.length;j++)await new Promise(r=>setTimeout(r,80))
 ok(layers.length&&layers[0].width===5556,'satellite return')
 return 'PASS '+innerWidth+'px'
 })()`))
}
 ws.close()
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>chrome.kill())