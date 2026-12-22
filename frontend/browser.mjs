import {chromium} from 'playwright-core'
import {spawn} from 'node:child_process'
import {randomBytes} from 'node:crypto'
import assert from 'node:assert/strict'
const pwd=randomBytes(32).toString('hex')
if(process.env.WISHIELD_DATABASE_URL)throw Error('Browser tests require isolated storage')
const server=spawn('.venv/Scripts/python.exe',['-B','-m','backend.launch'],{cwd:'..',windowsHide:true,stdio:'inherit',env:{...process.env,WISHIELD_DATA:'runs/browser-'+Date.now(),WISHIELD_ADMIN_PASSWORD:pwd}})
let browser
try{
 const url='http://127.0.0.1:8000'
 for(let i=0;i<60;i++){
  if(server.exitCode!==null)throw Error('test server failed')
  try{if((await fetch(url)).ok)break}catch{}
  await new Promise(r=>setTimeout(r,300))
 }
 browser=await chromium.launch({channel:'msedge',headless:true})
 const p=await browser.newPage({viewport:{width:1440,height:960}})
 p.setDefaultTimeout(8000)
 const errors=[]
 await p.addInitScript(()=>{
  const Native=window.WebSocket
  window.WebSocket=class extends Native{
   constructor(...args){super(...args);window.testStream=this}
  }
 })
 p.on('pageerror',e=>errors.push(e.message))
 await p.goto(url)
 await p.getByLabel('Password').fill(pwd)
 const btn=name=>p.getByRole('button',{name,exact:true}).first().click()
 await btn('Sign in')
 await p.getByText('Stream active').waitFor()
 await p.evaluate(()=>window.testStream.close())
 await p.getByText(/Last snapshot only/).waitFor()
 await p.getByText('Stream active').waitFor()
 await p.getByText('Demo updated').waitFor({state:'hidden'})
 await p.screenshot({path:'../docs/dashboard-desktop.png',fullPage:true})
 for(const name of ['Live monitoring','Rooms','Activity analytics','Devices','Caregivers','AI models','Settings','Demo controls']){
  await btn(name)
  await p.getByRole('heading',{name,exact:true}).first().waitFor()
  if(name==='Live monitoring')assert.equal(await p.locator('svg.chart').count(),3)
  if(name==='Activity analytics'){
   const download=p.waitForEvent('download')
   await btn('Export CSV')
   assert.equal((await download).suggestedFilename(),'wishield-demo.csv')
  }
  if(name==='AI models'){
   await p.getByText('1D-CNN').waitFor()
   await p.getByText('Edge candidates').waitFor()
   await p.getByText('Edge unavailable').waitFor()
   await p.screenshot({path:'../docs/phase9-dashboard.png',fullPage:true})
  }
 }
 await btn('Standing')
 await p.locator('.trial').getByText('Standing',{exact:true}).first().waitFor()
 await p.getByRole('button',{name:'Prolonged inactivity',exact:true}).waitFor()
 await p.screenshot({path:'../docs/demo-controls.png',fullPage:true})
 await btn('LTE fallback')
 await p.getByText(/Internet offline/).waitFor()
 await btn('Potential fall')
 await p.getByText(/Potential fall ·/).first().waitFor()
 await p.getByRole('button',{name:/Emergency alerts/}).click()
 await p.locator('summary').first().click()
 await p.getByText(/sms primary accepted/).first().waitFor()
 await p.locator('summary').first().click()
 await btn('Acknowledge')
 await p.getByText('Caregiver acknowledged').first().waitFor()
 await p.setViewportSize({width:390,height:844})
 await p.getByText('Demo updated').waitFor({state:'hidden'})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await p.screenshot({path:'../docs/dashboard-mobile.png',fullPage:true})
 p.once('dialog',dialog=>dialog.accept())
 await btn('Resolve')
 await p.getByText('Emergency resolved').first().waitFor()
 await btn('Menu');await btn('Overview')
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 assert.deepEqual(errors,[])
 await p.evaluate(async()=>{
  const stream=window.testStream
  if(stream?.readyState===WebSocket.OPEN){
   const closed=new Promise(resolve=>stream.addEventListener('close',resolve,{once:true}))
   stream.close(1000,'test complete')
   await closed
  }
 })
 await p.goto('about:blank')
 console.log('Browser and component assertions passed')
}finally{await browser?.close();server.kill()}
