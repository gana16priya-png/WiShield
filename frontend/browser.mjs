import {chromium} from 'playwright-core'
import {spawn} from 'node:child_process'
import {randomBytes} from 'node:crypto'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
import {createConnection} from 'node:net'
const pwd=randomBytes(32).toString('hex')
if(process.env.WISHIELD_DATABASE_URL)throw Error('Browser tests require isolated storage')
// Never sign in to an existing local dashboard.
await new Promise((resolve,reject)=>{
 const socket=createConnection(8000,'127.0.0.1')
 socket.once('connect',()=>{socket.destroy();reject(Error('Stop the local dashboard on port 8000 before testing'))})
 socket.once('error',e=>e.code==='ECONNREFUSED'?resolve():reject(e))
})
const captures='../runs/browser-screens'
mkdirSync(captures,{recursive:true})
const server=spawn('.venv/Scripts/python.exe',['-B','-m','backend.launch'],{cwd:'..',windowsHide:true,stdio:'inherit',env:{...process.env,WISHIELD_DATA:'runs/browser-'+Date.now(),WISHIELD_ADMIN_PASSWORD:pwd}})
let browser
try{
 const url='http://127.0.0.1:8000'
 let ready=false
 for(let i=0;i<120;i++){
  if(server.exitCode!==null)throw Error('test server failed')
  try{if((await fetch(url)).ok){ready=true;break}}catch{}
  await new Promise(r=>setTimeout(r,300))
 }
 assert(ready && server.exitCode===null,'Demo did not start')
 browser=await chromium.launch({channel:'msedge',headless:true})
 const p=await browser.newPage({viewport:{width:1440,height:960}})
 p.setDefaultTimeout(25000)
 const capture=name=>p.screenshot({path:captures+'/'+name+'.png',animations:'disabled'})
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
 await capture('overview')
 const state=async()=>{
  const res=await p.request.get(url+'/api/state')
  assert(res.ok())
  return res.json()
 }
 assert((await state()).demo)
 assert((await p.request.get(url+'/docs')).ok())
 await p.getByText('DEMO MODE',{exact:true}).waitFor()
 for(const name of ['Live monitoring','Rooms','Activity analytics','Devices','Caregivers','AI models','Settings','Demo controls']){
  await btn(name)
  await p.getByRole('heading',{name,exact:true}).first().waitFor()
  if(name==='Live monitoring'){
   assert.equal(await p.locator('svg.chart').count(),3)
   const live=(await state()).live.living_room
   assert.equal(live.raw.length,256)
   assert(live.activity && live.activity!=='Unavailable')
   await capture('signal')
  }
  if(name==='Activity analytics'){
   const download=p.waitForEvent('download')
   await btn('Export CSV')
   assert.equal((await download).suggestedFilename(),'wishield-demo.csv')
  }
  if(name==='AI models'){
   await p.getByText('1D-CNN').waitFor()
   await p.getByText('Edge candidates').waitFor()
   await p.getByText('Edge unavailable').waitFor()
   await capture('models')
  }
 }
 const trigger=async(label,action)=>{
  const reply=p.waitForResponse(r=>r.url()===url+'/api/demo/living_room/'+action&&r.request().method()==='POST')
  await btn(label)
  assert.equal((await reply).status(),200,label)
  await p.locator('.trial').waitFor()
 }
 await trigger('Standing','standing')
 await p.locator('.trial').getByText('Standing',{exact:true}).first().waitFor()
 await p.getByRole('button',{name:'Prolonged inactivity',exact:true}).waitFor()
 await capture('standing')
 const prior=(await state()).live.living_room.version
 await trigger('Recalibrate','calibrate')
 const calibrated=(await state()).live.living_room
 assert(calibrated.calibrated && calibrated.version>prior)
 await trigger('Running water','water')
 await p.locator('.trial b').first().filter({hasText:/^Water$/}).waitFor()
 assert.equal((await state()).live.living_room.scenario,'water')
 await capture('water')
 await trigger('LTE fallback','cellular')
 await p.getByText(/Internet offline/).waitFor()
 await trigger('Potential fall','fall')
 await p.getByText(/Potential fall ·/).first().waitFor()
 await trigger('Escalate now','escalate')
 const incident=(await state()).events.find(e=>e.kind==='potential_fall'&&e.room==='living_room')
 assert(incident.jobs.some(j=>j.recipient==='secondary'),'Secondary caregiver escalation')
 await p.getByRole('button',{name:/Emergency alerts/}).click()
 await p.locator('summary').first().click()
 await p.getByText(/sms primary accepted/).first().waitFor()
 await capture('escalation')
 await p.locator('summary').first().click()
 await btn('Acknowledge')
 await p.getByText('Caregiver acknowledged').first().waitFor()
 await p.setViewportSize({width:390,height:844})
 await p.getByText('Demo updated').waitFor({state:'hidden'})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await capture('mobile')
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
