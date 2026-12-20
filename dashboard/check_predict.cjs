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
 for(let i=0;i<100;i++){await sleep(250);if(await evaluate("document.querySelector('iframe')?.contentDocument?.body?.dataset.ready"))break}
for(let [width,height] of [[1366,800],[390,844]]){
 await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});await sleep(400)
 console.log(await evaluate(`(async()=>{
 const doc=document.querySelector('iframe').contentDocument,q=id=>doc.getElementById(id),tab=i=>doc.querySelector('[data-tab="'+i+'"]').click()
 tab(0);if(!q('legend').textContent.includes('2015 and 2025'))throw Error('Historical label')
 tab(2);q('layer').value='built';q('layer').dispatchEvent(new Event('change'));if(!q('legend').textContent.includes('Expected to stay'))throw Error('Forecast label')
 q('predictPhoto').click()
 for(let j=0;j<100&&!q('status').hidden;j++)await new Promise(r=>setTimeout(r,150))
 if(q('layer').value!=='imagery'||!q('status').hidden)throw Error(q('status').textContent)
 let capture=()=>q('map').toDataURL().slice(-10000),first=capture()
 q('alpha').value=0;q('alpha').dispatchEvent(new Event('input'))
 if(first===capture())throw Error('Opacity')
 q('alpha').value=85;q('alpha').dispatchEvent(new Event('input'))
 q('info').querySelectorAll('.purple button')[1].click()
 if(!q('info').textContent.includes('1,005.09')||q('layer').value!=='imagery'||first===capture())throw Error('Cutoff')
 q('predictPhoto').click();if(q('layer').value!=='built')throw Error('Toggle')
 q('info').querySelectorAll('.purple button')[0].click();q('predictPhoto').click()
 return [q('legend').innerText,q('info').innerText.slice(0,200),doc.body.scrollWidth]
 })()`))
 fs.writeFileSync(path.join(os.tmpdir(),'urbanpreviewp'+width+'.png'),Buffer.from((await send('Page.captureScreenshot')).data,'base64'))
}
ws.close()
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>chrome.kill())