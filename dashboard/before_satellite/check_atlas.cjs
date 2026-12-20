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
 async function evaluate(expression){let ans=await send('Runtime.evaluate',{expression,returnByValue:true});if(ans.exceptionDetails)throw Error(ans.result.description);return ans.result.value}
 await send('Runtime.enable')
 await send('Page.navigate',{url:require('url').pathToFileURL(path.resolve('dashboard/UrbanScope.html')).href})
 for(let i=0;i<120;i++){await sleep(150);if(await evaluate('document.body?.dataset.ready'))break}
 console.log(await evaluate('document.body.innerText.slice(0,600)'))
 for(let [width,height] of [[1366,768],[390,844]]){
 await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
 await sleep(300)
 console.log(await evaluate(`(()=>{
 let results=[]
 function check(v,name){if(!v)throw Error(name);results.push(name)}
 go(0);check(document.body.scrollWidth<=innerWidth,'width');check(fmt(stats.right)==='1,066.69','2025');check(photos.filter(Boolean).length===6,'photos')
 $('layer').value='satellite';update();go(1);a=1;choose(4);check(layers.length===2&&fmt(stats.left)==='802.01','compare');$('swipe').value=30;draw()
 go(2);t=6;update();check(fmt(stats.gain)==='119.53'&&fmt(stats.loss)==='88.81','gain loss');t=7;update();check(fmt(stats.right)==='1,005.09','alternate');t=6
 go(0);point=[900,1100];panel();check($('info').innerText.includes('Selected'),'inspect');box=[0,0,W,H];panel();check($('info').innerText.includes('2,449,086'),'measure')
 go(3);check($('analytics').innerText.includes('310.45'),'analytics');go(0);return results})()`))
 }
 ws.close()
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>chrome.kill())
