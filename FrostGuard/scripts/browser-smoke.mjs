// Real browser smoke test using Chromium DevTools Protocol (Node 22+).
// Start the local API and frontend first. Uses a test DB in a local-only environment.
import {spawn} from "node:child_process";
import {mkdtemp,writeFile,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import assert from "node:assert/strict";
const base=process.env.FROSTGUARD_FRONTEND_URL||"http://localhost:3000";
const dir=await mkdtemp(join(tmpdir(),"frostguard-browser-"));
const port=9333;
const browser=spawn(process.env.CHROMIUM_BIN||"chromium",["--headless","--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--disable-background-networking","--no-proxy-server","--remote-debugging-port="+port,"--remote-allow-origins=*","--user-data-dir="+dir,"about:blank"],{stdio:"ignore"});
const wait=ms=>new Promise(r=>setTimeout(r,ms));
let ws;
try{
 let tabs;for(let i=0;i<100;i++){try{tabs=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();if(tabs.length)break;}catch{}await wait(200);}
 assert(tabs?.length,"Chromium debug target not available");
 ws=new WebSocket(tabs[0].webSocketDebuggerUrl);
 await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject});
 let id=0;const pending=new Map();
 ws.onmessage=e=>{const data=JSON.parse(e.data);if(data.id&&pending.has(data.id)){const p=pending.get(data.id);pending.delete(data.id);data.error?p.reject(new Error(data.error.message)):p.resolve(data.result)}};
 function call(method,params={}){return new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}));})}
 async function evaluate(expression){const res=await call("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(res.exceptionDetails)throw new Error(res.exceptionDetails.text);return res.result.value}
 async function until(expr){for(let i=0;i<180;i++){if(await evaluate(expr))return;await wait(250)}throw new Error("Timed out: "+expr)}
 async function nav(path){await call("Page.navigate",{url:base+path});await until("document.readyState === 'complete'");await wait(400)}
 async function click(text){assert(await evaluate(`(()=>{const el=[...document.querySelectorAll('button')].find(e=>e.innerText.includes(${JSON.stringify(text)}));if(!el||el.disabled)return false;el.click();return true})()`),"Missing button: "+text)}
 async function screenshot(name){if(!process.env.FROSTGUARD_SCREENSHOTS)return;const shot=await call("Page.captureScreenshot",{format:"png",captureBeyondViewport:false});await writeFile(join(process.env.FROSTGUARD_SCREENSHOTS,name),Buffer.from(shot.data,"base64"))}
 await call("Page.enable");
 await call("Emulation.setDeviceMetricsOverride",{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
 await nav("/");await until("document.body.innerText.includes('Celebrate the season.')");await screenshot("landing.png");console.log("PASS landing renders");
 await nav("/scanner");await until("document.body.innerText.includes('Universal scam scanner')");await click("Christmas voucher");await click("Analyze risk");await until("document.querySelector('.score-panel.high') !== null");await screenshot("scanner.png");console.log("PASS synthetic voucher analyzed as high risk");
 await click("Report anonymously");await until("document.body.innerText.includes('Anonymous campaign report saved')||document.body.innerText.includes('Existing campaign updated')");console.log("PASS anonymous reporting");
 await click("Benign greeting");await click("Analyze risk");await until("document.querySelector('.score-panel.low') !== null");console.log("PASS benign greeting analyzed as low risk");
 if(process.env.FROSTGUARD_QR_FILE){await click("QR code");const {root}=await call("DOM.getDocument",{});const {nodeId}=await call("DOM.querySelector",{nodeId:root.nodeId,selector:"input[type=file]"});assert(nodeId,"QR upload available");await call("DOM.setFileInputFiles",{nodeId,files:[resolve(process.env.FROSTGUARD_QR_FILE)]});await until("document.querySelector('textarea').value.startsWith('upi://')");await click("Analyze risk");await until("document.body.innerText.includes('QR payment scams')");console.log("PASS browser QR upload / local decode / risk scan");}
 await nav("/community");await until("document.querySelector('table tbody tr')!==null");await screenshot("community.png");console.log("PASS reported campaign visible");
 await nav("/dashboard");await until("document.querySelector('.metric strong')?.innerText !== '—' && document.querySelector('table tbody tr')!==null");await until("document.querySelectorAll('.recharts-pie-sector path').length >= 3 && document.querySelectorAll('.recharts-bar-rectangle path, .recharts-bar-rectangle rect').length >= 2");await screenshot("dashboard.png");console.log("PASS actual dashboard stats, charts and campaigns visible");
 await nav("/about");await until("document.body.innerText.includes('AWS serverless architecture')");await screenshot("about.png");console.log("PASS architecture page");
 await call("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:true});await nav("/scanner");await until("document.querySelector('.mobile-header')!==null");assert(await evaluate("document.documentElement.scrollWidth <= window.innerWidth+1"),"Mobile scanner horizontal overflow");await screenshot("mobile.png");console.log("PASS mobile scanner fits viewport");
}finally{ws?.close();browser.kill();await wait(300);await rm(dir,{recursive:true,force:true}).catch(()=>{});}
