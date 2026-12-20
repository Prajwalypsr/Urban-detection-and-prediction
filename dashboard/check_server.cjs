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
 await send('Page.navigate',{url:process.argv[2]||require('url').pathToFileURL(path.resolve('dashboard/UrbanScope.html')).href})
 if(process.argv[2]){
 await send('Emulation.setDeviceMetricsOverride',{width:1366,height:768,deviceScaleFactor:1,mobile:false})
 for(let i=0;i<100;i++){await sleep(300);if(await evaluate("document.querySelector('iframe')?.contentDocument?.body?.dataset.ready"))break}
 console.log(await evaluate("document.querySelector('iframe')?.contentDocument?.body?.innerText.slice(0,350)||document.body.innerText.slice(0,400)"))
 let result=await evaluate(`(async()=>{
 const doc=document.querySelector('iframe').contentDocument;
 const btn=doc.querySelector('#play'),year=doc.querySelector('#photoYear'),seen=[year.innerText];
 const obs=new MutationObserver(()=>{if(seen.at(-1)!==year.innerText)seen.push(year.innerText)})
 obs.observe(year,{childList:true});btn.click()
 for(let i=0;i<420;i++){await new Promise(r=>setTimeout(r,250));if(btn.innerText.includes('Play'))break}
 obs.disconnect()
 return seen.join(',')
 })()`)
 console.log('Server playback:',result)
 if(result!=='2015,2016,2017,2018,2019,2020,2021,2022,2023,2024,2025,2026')throw Error('Year sequence failed')
 fs.writeFileSync(path.join(os.tmpdir(),'urbanpreviewserver.png'),Buffer.from((await send('Page.captureScreenshot')).data,'base64'))
 ws.close();return
 }
 for(let i=0;i<120;i++){await sleep(150);if(await evaluate('document.body?.dataset.ready'))break}
 console.log(await evaluate('document.body.innerText.slice(0,600)'))
 if(process.env.PLAYBACK){
 let years=await evaluate(`(async()=>{
 const seen=[], wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 $('play').click();let end=Date.now()+100000;
 do {let yr=+$('photoYear').textContent;if(yr&&seen.at(-1)!==yr)seen.push(yr);await wait(120)}while(playing&&Date.now()<end);
 let final=+$('photoYear').textContent;if(seen.at(-1)!==final)seen.push(final);
 if(playing||seen.join()!==frames.map(f=>f.year).join())throw Error('Playback '+seen);
 return seen
 })()`)
 console.log('Playback',years)
 ws.close();return
 }
 for(let [width,height] of [[1366,768],[390,844]]){
 await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
 await evaluate("go(4)");await sleep(700)
 fs.writeFileSync(path.join(os.tmpdir(),'urbanpreview'+width+'.png'),Buffer.from((await send('Page.captureScreenshot')).data,'base64'))
 console.log(await evaluate(`(async()=>{
 let results=[]
 function check(v,name){if(!v)throw Error(name);results.push(name)}
 check(mode===4&&layers[0].width===5556,'10m')
 if(innerWidth>850)for(let i=0;i<frames.length;i++)check(await showFrame(i),frames[i].year)
 comparePhoto=true;await showFrame(latest);check(layers.length===2,'swipe')
 let b=map.getBoundingClientRect();let x=b.left+b.width/2
 splitDrag=true;drag=[x,200]
 map.onpointermove({offsetX:b.width*.72});map.onpointerup({});check(+$('swipe').value===72,'divider')
 comparePhoto=false;paintGrowth=true;await showFrame(frames.findIndex(f=>f.year===2025));check(layers.length===2,'highlight')
 go(0);check(document.body.scrollWidth<=innerWidth,'width');check(fmt(stats.right)==='1,066.69','2025');
 go(1);a=1;choose(4);check(layers.length===2&&fmt(stats.left)==='802.01','compare');$('swipe').value=30;draw()
 go(2);check(isRisk()&&$('info').innerText.includes('2027'),'growth rank');$('layer').value='built';t=6;update();check(fmt(stats.gain)==='119.53'&&fmt(stats.loss)==='88.81','gain loss');t=7;update();check(fmt(stats.right)==='1,005.09','alternate');t=6
 go(0);point=[900,1100];panel();check($('info').innerText.includes('Selected'),'inspect');box=[0,0,W,H];panel();check($('info').textContent.includes('2,449,086'),'measure')
 go(3);check($('analytics').innerText.includes('310.45'),'analytics');go(0);return results})()`))
 }
 ws.close()
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>chrome.kill())
