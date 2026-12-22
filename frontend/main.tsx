/// <reference types="vite/client" />
import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {ShieldCheck,LayoutDashboard,Radio,House,Bell,ChartNoAxesCombined,Cpu,Users,BrainCircuit,Settings,FlaskConical,Menu,LogOut,Wifi,Activity,Sun,Moon,ChevronRight,BedDouble,Bath,Sofa,DoorOpen,MonitorCheck,ArrowUpRight,CheckCircle2} from 'lucide-react'
import {Chart,Heat} from './chart'
import {EdgeStatus,EdgeComparison} from './edge'
import './style.css'

const pages=['Overview','Live monitoring','Rooms','Emergency alerts','Activity analytics','Devices','Caregivers','AI models','Settings','Demo controls']
const icons=[LayoutDashboard,Radio,House,Bell,ChartNoAxesCombined,Cpu,Users,BrainCircuit,Settings,FlaskConical]
const kinds=['bedroom','living_room','washroom','corridor','custom']
const channels=['https','mqtt','email','push']
const pct=(n:number)=>Number.isFinite(n)?Math.round(n*100)+'%':'—'
const title=(s:string)=>s?.replaceAll('_',' ').replace(/^./,c=>c.toUpperCase())||'Unavailable'
const date=(s:number)=>s?new Date(s*1000).toLocaleString():'—'
async function api(path:string,body?:any){
 const res=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-WiShield':'demo'},body:JSON.stringify(body)})
 if(!res.ok)throw Error(res.status===401?'Sign in again or check your credentials':(await res.json().catch(()=>({}))).detail||'Request declined')
 return res.json()
}
const brand=<div className="brand"><ShieldCheck/>WiShield</div>
function Field({label,name,value='',options,type='text'}:any){
 return <label>{label}{options?<select name={name} defaultValue={value}>{options.map((v:string)=><option key={v} value={v}>{title(v)}</option>)}</select>:<input required name={name} type={type} step="any" defaultValue={value} minLength={type==='password'?12:undefined}/>}</label>
}
function App(){
 const [d,set]=useState<any>(null),[page,go]=useState(0),[room,select]=useState('living_room'),[open,toggle]=useState(false)
 const [msg,tell]=useState(''),[online,connect]=useState(false),[hist,history]=useState<any[]>([]),[models,model]=useState<any>(null)
 const [start,from]=useState(''),[end,to]=useState(''),[dark,theme]=useState(localStorage.theme==='dark')
 const [busy,working]=useState(false)
 const [edit,choose]=useState<any>(null)
 const user=d?.user
 useEffect(()=>{document.documentElement.classList.toggle('dark',dark);localStorage.theme=dark?'dark':'light'},[dark])
 useEffect(()=>{api('state').then(set).catch(()=>{})},[])
 useEffect(()=>{if(!user)return
  let latest=Date.now(),closed=false,retry=0,delay=1000
  let socket:WebSocket
  function subscribe(){
   socket=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/stream')
   socket.onmessage=e=>{
    const update=JSON.parse(e.data)
    if(update.user!==user){location.reload();return}
    latest=Date.now();delay=1000;set(update);connect(true)
   }
   socket.onclose=async e=>{
    if(closed)return
    connect(false)
    const res=await fetch('/api/state').catch(()=>null)
    if(closed)return
    if(e.code===1008||res?.status===401){location.reload();return}
    retry=window.setTimeout(subscribe,delay)
    delay=Math.min(delay*2,15000)
   }
  }
  subscribe()
  const timer=setInterval(()=>{
   if(Date.now()-latest>8000&&socket.readyState===WebSocket.OPEN){
    connect(false);socket.close()
   }
  },2000)
  return ()=>{closed=true;clearTimeout(retry);clearInterval(timer);socket.close()}
 },[user])
 useEffect(()=>{if(!user)return
  const load=()=>api('history?start='+(start?+new Date(start)/1000:0)+'&end='+(end?+new Date(end)/1000+86399:2147483647)).then(history).catch(()=>tell('Unable to refresh history'))
  load();const t=setInterval(load,10000)
  if(page===7)api('models').then(model).catch(()=>{model(false);tell('Model report unavailable')})
  return ()=>clearInterval(t)
 },[user,start,end,page])
 useEffect(()=>{if(msg){const timer=setTimeout(()=>tell(''),4000);return ()=>clearTimeout(timer)}},[msg])
 const nav=(i:number)=>{go(i);toggle(false);choose(null);window.scrollTo(0,0)}
 async function post(path:string,body:any={}){
  if(busy)return
  working(true)
  try{await api(path,body);if(path==='logout'){location.reload();return}
   set(await api('state'));tell('Demo updated');choose(null)
   history(await api('history?start='+(start?+new Date(start)/1000:0)+'&end='+(end?+new Date(end)/1000+86399:2147483647)))
  }catch(e:any){tell(e.message)}finally{working(false)}
 }
 function form(fn:(v:any,f:FormData)=>void){return (e:React.FormEvent<HTMLFormElement>)=>{e.preventDefault();const f=new FormData(e.currentTarget);fn(Object.fromEntries(f),f)}}
 const demo=<span className="demo">DEMO MODE</span>
 const toast=msg&&<button className="toast" role="status" onClick={()=>tell('')}>{msg}</button>
 if(!d)return <div className="min-h-screen grid place-items-center p-5"><div className="card w-full max-w-md !p-8">{brand}{demo}<h1 className="mt-5">Welcome back</h1><p>Sign in to your local monitoring workspace.</p>
 <form className="grid gap-5 mt-6" onSubmit={form(v=>post('login',v))}><Field label="Account" name="name" value="admin"/><Field label="Password" name="password" type="password"/><button className="primary" disabled={busy}>{busy?"Signing in...":"Sign in"}</button></form><p className="mt-6">Synthetic signals only · No external alerts</p></div>{toast}</div>
 const rooms:any[]=d.rooms,ids=rooms.map(r=>r.id),id=ids.includes(room)?room:ids[0],live=d.live[id]||{}
 const active=d.events.filter((e:any)=>e.state!=='emergency_resolved')
 const connected=(v:any)=>online&&v?.status&&v.status!=='Offline'
 const health=(v:any)=>connected(v)?v.status:'Offline'
 const ok=online&&d.network.cellular==='registered'&&rooms.every(r=>health(d.live[r.id])==='Monitoring')&&d.network.internet
 const signal=rooms.map(r=>d.live[r.id]?.quality||0).reduce((a,b)=>a+b,0)/rooms.length
 const picker=<select aria-label="Select room" value={id} onChange={e=>select(e.target.value)}>{rooms.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select>
 const status=(v:any)=><span className={'badge '+(health(v)==='Monitoring'?'':'warn')}>● {health(v)}</span>
 const action=(a:string,k=id)=>post('demo/'+k+'/'+a)
 const graph=<div className="card signal"><div className="between"><h2>CSI activity</h2>{picker}</div><p>Signal amplitude · Latest 5.12 s</p>
 {connected(live)?<Chart a={live.raw} b={live.filtered}/>:<p className="empty">Signal unavailable</p>}
 <div className="between"><div className="row text-sm"><span className="text-teal-600">● Raw</span><span className="text-indigo-500">● Filtered</span></div>{status(live)}</div></div>
 const roomList=<div className="card"><div className="between"><h2>Room status</h2><button onClick={()=>nav(2)} aria-label="Manage rooms"><ArrowUpRight size={18}/></button></div>
 {rooms.map(r=>{const v=d.live[r.id],Icon=[BedDouble,Sofa,Bath,DoorOpen,House][kinds.indexOf(r.kind)]
 return <button className="between item w-full !px-0 text-left" key={r.id} onClick={()=>{select(r.id);nav(1)}}><span className="row"><span className="icon"><Icon size={19}/></span><span>{r.name}<p>{connected(v)?title(v.activity):'Offline'}</p></span></span><span className="row"><Wifi size={16}/>{connected(v)?pct(v.quality):'—'}<ChevronRight size={15}/></span></button>})}</div>
 function event(e:any,full=false){
 const resolved=e.state==='emergency_resolved'
 return <div key={e.id} className="item"><div className="between"><b>{title(e.kind)} · {title(e.room)}</b><span className={'badge '+(resolved?'':e.acknowledged?'warn':'emergency')}>{title(e.state)}</span></div>
 <p>{date(e.created)} · {title(e.notification)} · {e.severity}</p>
 {full&&<><p>{e.device} · Source {e.detected_us} µs · Confidence {pct(e.confidence)} · Quality {pct(e.quality)} · Interference {pct(e.interference)}</p>
 {!resolved&&<div className="row my-2">{!e.acknowledged&&e.jobs.length>0&&<>{e.due<1e12?'Next escalation in '+Math.max(0,e.due-d.now)+' s':'Contacts exhausted'}{d.ack&&<button className="primary" onClick={()=>post('events/'+e.id+'/ack')}>Acknowledge</button>}</>}
 {d.admin&&['resolve','false_alarm','cancel'].map(a=><button className="outlineBtn" key={a} onClick={()=>confirm(title(a)+' this simulated event?')&&post('events/'+e.id+'/'+a)}>{title(a)}</button>)}</div>}
 <details><summary>Delivery & audit history</summary>{e.history.map(([t,s]:any,i:number)=><p key={i} className="break-all">{date(t)} · {s}</p>)}</details></>}</div>
 }
 const stat=(label:string,n:any,Icon:any,detail:string,alert=false)=><div className="card"><div className="between"><b className="muted text-sm">{label}</b><span className={'icon '+(alert?'emergency':'')}><Icon size={21}/></span></div><div className="stat">{n}</div><p>{detail}</p></div>
 const recent=<div className="card"><h2>Recent activity</h2>{!hist.length&&<p className="empty">No activity in this period</p>}{hist.slice(0,5).map((v,i)=><div className="between item" key={i}><b>{title(v.activity)}</b><span>{title(v.room)}</span><small>{new Date(v.at*1000).toLocaleTimeString()}</small></div>)}</div>
 function csv(){
 const keys=['at','room','device','activity','quality','interference','status']
 const url=URL.createObjectURL(new Blob([[keys.join(','),...hist.map(v=>keys.map(k=>String(v[k]??'').replace(/^[=+@-]/,"'$&")).join(','))].join('\n')],{type:'text/csv'}))
 const a=document.createElement('a');a.href=url;a.download='wishield-demo.csv';a.click();URL.revokeObjectURL(url)
 }
 function distribution(key:string,items=hist){
 const groups:Record<string,number>={}
 items.forEach(v=>{const k=key==='date'?new Date(v.at*1000).toISOString().slice(0,10):v[key];groups[k]=(groups[k]||0)+1})
 return Object.entries(groups).map(([k,n])=><div key={k} className="mt-3"><div className="between"><p>{title(k)}</p>{n}</div><div className="bar" style={{width:pct(n/items.length)}}/></div>)
 }
 function quiet(r:string){
 const samples=hist.filter(v=>v.room===r)
 let seconds=0
 for(const [i,v] of samples.entries()){
  if(v.status!=='Monitoring'||!['sitting','lying_down'].includes(v.activity)||i>0&&samples[i-1].at-v.at>15)break
  seconds=samples[0].at-v.at
 }
 return seconds
}
const cfg=d.settings
 return <>{toast}<aside className={open?'open':''}>{brand}
 {pages.map((p,i)=>{const Icon=icons[i];return !d.admin&&[5,6,7,9].includes(i)?null:<React.Fragment key={p}>{[0,5,8].includes(i)&&<small>{i===0?'Monitoring':i===5?'Management':'Workspace'}</small>}<button aria-current={page===i?"page":undefined} className={page===i?'active':''} onClick={()=>nav(i)}><Icon size={19}/>{p}{i===3&&active.length>0&&<span className="badge emergency">{active.length}</span>}</button></React.Fragment>})}
 <div className="mt-auto pt-8"><p className="px-3">Signed in as <b>{user}</b></p><button onClick={()=>post('logout')}><LogOut size={17}/>Sign out</button></div></aside>
 <main onClick={()=>open&&toggle(false)}><header><div className="row"><button className="mobile" aria-label="Menu" onClick={e=>{e.stopPropagation();toggle(!open)}}><Menu/></button><span className="desktop font-semibold">Home monitoring</span>{demo}</div>
 <div className="row"><span className={'badge '+(ok?'':'warn')}>● {ok?'Stream active':online?'Degraded':'Disconnected'}</span><button className="desktop" aria-label="Theme" onClick={()=>theme(!dark)}>{dark?<Sun size={19}/>:<Moon size={19}/>}</button><button aria-label="View alerts" onClick={()=>nav(3)}><Bell size={19}/></button></div></header>
 <section><div className="between"><div><h1>{pages[page]}</h1><p>Synthetic monitoring · {date(d.now)}</p></div>{d.admin&&page!==9&&<button className="primary" onClick={()=>nav(9)}><FlaskConical size={17}/>Demo controls</button>}</div>
 {!online&&<p className="badge warn mt-4">Disconnected · Last snapshot only. Reconnecting…</p>}
 {page===0&&<><div className="grid4">{stat('Monitored rooms',rooms.length,House,rooms.filter(r=>d.live[r.id]?.calibrated).length+' calibrated')}{stat('Connected devices',d.devices.filter((v:any)=>connected(d.live[v.room])&&v.enabled).length+'/'+d.devices.length,Cpu,'Simulated ESP32 links')}{stat('Active alerts',active.length,Bell,active.length?'Review required':'No open events',!!active.length)}{stat('Signal quality',online?pct(signal):'—',Wifi,'Average across rooms')}</div><div className="split">{graph}{roomList}</div><div className="grid2">{recent}<div className="card"><div className="between"><h2>Emergency timeline</h2><button onClick={()=>nav(3)}>View all</button></div>{d.events.length?d.events.slice(0,3).map((e:any)=>event(e)):<div className="empty"><CheckCircle2 className="mx-auto text-teal-600 mb-2"/><p>No emergency events recorded</p></div>}</div></div></>}
 {page===1&&<><div className="grid4">{stat('Latest prediction',connected(live)?title(live.activity):'Offline',Activity,'Confidence '+pct(live.confidence))}{stat('Interference',pct(live.interference),Radio,'Heuristic score')}{stat('Signal quality',pct(live.quality),Wifi,'Loss '+pct(live.loss))}{stat('Host processing',live.latency?live.latency+' ms':'—',Cpu,'Per simulated clip')}</div><div className="split">{graph}<div className="card"><h2>Receiver</h2><select className="my-4" aria-label="Receiver" value={id} onChange={e=>select(e.target.value)}>{d.devices.filter((v:any)=>v.role==='rx').map((v:any)=><option key={v.id} value={v.room}>{v.id}</option>)}</select><p>{live.packets||0} packets · 50 Hz</p><p>Calibration {live.calibrated?'valid':'requires review'}</p>{status(live)}</div></div><div className="grid2"><div className="card"><h2>Subcarrier amplitude</h2><Heat rows={live.bins}/><p>Bins 2–5 · darker means higher amplitude</p></div><div className="card"><h2>Frequency spectrogram</h2><Heat rows={live.power}/><p>0.78–25 Hz · 13 overlapping windows</p></div></div></>}
 {page===2&&<div className="grid2">{rooms.map(r=>{const v=d.live[r.id];return <div className="card" key={r.id}><div className="between"><h2>{r.name}</h2>{status(v)}</div><p>{title(v?.activity)} · Quality {pct(v?.quality)} · Interference {pct(v?.interference)}</p><p>{d.devices.filter((x:any)=>x.room===r.id).map((x:any)=>x.id).join(' · ')}</p><p>Calibration {v?.calibrated?'valid':'review required'} · {d.events.filter((e:any)=>e.room===r.id).length} events</p>{d.admin&&<><button onClick={()=>action('calibrate',r.id)}>Recalibrate</button><button onClick={()=>choose(r)}>Edit</button></>}</div>})}
 {d.admin&&<div className="card"><h2>Room profile</h2><form key={edit?.id} className="form" onSubmit={form(v=>post('rooms',v))}><Field label="Room ID" name="id" value={edit?.id}/><Field label="Display name" name="name" value={edit?.name}/><Field label="Type" name="kind" options={kinds} value={edit?.kind}/><button className="primary">Save room</button></form></div>}</div>}
 {page===3&&['Open events','Resolved events'].map((label,i)=><div className="card mt-5" key={label}><h2>{label}</h2>{!d.events.some((e:any)=>(e.state==='emergency_resolved')===!!i)&&<p className="empty">No {label.toLowerCase()}</p>}{d.events.filter((e:any)=>(e.state==='emergency_resolved')===!!i).map((e:any)=>event(e,true))}<p className="mt-3">Mock channels only · Delivery does not confirm assistance.</p></div>)}
 {page===4&&<><div className="row my-5"><input aria-label="From" type="date" value={start} onChange={e=>from(e.target.value)}/><input aria-label="Through" type="date" value={end} onChange={e=>to(e.target.value)}/><button className="primary" onClick={csv}>Export CSV</button></div><p>Latest 3,000 clips · UTC dates · Predictions are experimental. Quiet clips do not establish occupancy.</p>
 <div className="grid2"><div className="card max-h-96 overflow-auto"><h2>Daily activity timeline</h2>{!hist.length&&<p className="empty">No clips in the selected dates</p>}{hist.map((v,i)=><div className="item between" key={i}><b>{title(v.activity)}</b>{title(v.room)}<small>{date(v.at)}</small></div>)}</div><div className="card"><h2>Activity distribution</h2>{distribution('activity')}</div><div className="card"><h2>Last seven days</h2>{distribution('date',hist.filter(v=>v.at>d.now-604800))}</div><div className="card"><h2>Clips by room</h2>{distribution('room')}</div><div className="card"><h2>Interference & signal quality</h2>{hist.slice(0,8).map((v,i)=><p key={i}>{date(v.at)} · {title(v.room)} · {pct(v.interference)} / {pct(v.quality)}</p>)}</div><div className="card"><h2>Inactivity review</h2><p>{hist.filter(v=>['sitting','lying_down'].includes(v.activity)).length} sitting or lying predictions</p>{rooms.map(r=><p key={r.id}>{r.name} &middot; {quiet(r.id)} s consecutive quiet predictions in selection</p>)}{d.events.filter((e:any)=>e.kind==='potential_fall'&&(!start||e.created>=+new Date(start)/1000)&&(!end||e.created<+new Date(end)/1000+86400)).map((e:any)=>event(e))}</div></div></>}
 {page===5&&<div className="grid2"><div className="card"><h2>ESP32 devices</h2>{d.devices.map((v:any)=>{const l=d.live[v.room];return <div className="item" key={v.id}><div className="between"><b>{v.id} · {v.role.toUpperCase()}</b>{status(l)}</div><p>{v.firmware} · Channel {v.channel} · {l?.packets||0} link packets · RSSI {l?.rssi??'unavailable'}</p><p>Heartbeat {date(l?.at)} · Profile v{l?.version||'—'}</p>{!connected(l)&&<p>Check both link roles and enabled settings.</p>}<button onClick={()=>choose(v)}>Configure</button></div>})}</div>
 <div className="card"><h2>Register or edit device</h2><p>One transmitter and receiver per room · Mock LTE {d.network.cellular}</p><form className="form" key={edit?.id} onSubmit={form(v=>post('devices',{...v,enabled:v.enabled==='yes'}))}>{['id','firmware','channel','role','room','enabled'].map((k,i)=><Field key={k} name={k} label={title(k)} value={k==='enabled'?edit?.enabled===false?'no':'yes':edit?.[k]} options={[null,null,null,['tx','rx'],ids,['yes','no']][i]}/>)}<button className="primary">Save device</button></form></div></div>}
 {page===6&&<div className="grid2"><div className="card"><h2>Emergency contacts</h2><p>Mock destinations only. Lower priority numbers are contacted first.</p>{d.contacts.map((c:any)=><div key={c.name} className="item"><b>{c.priority} · {c.name}</b><p>{c.channel} · {c.rooms.join(', ')}</p><button onClick={()=>choose(c)}>Edit & reset password</button></div>)}</div>
 <div className="card"><h2>Caregiver access</h2><form key={edit?.name} className="form" onSubmit={form((v,f)=>post('contacts',{...v,rooms:f.getAll('rooms'),ack:v.ack==='yes'}))}><Field name="name" label="Account alias" value={edit?.name}/><Field name="password" label="Password (12+)" type="password"/><Field name="priority" label="Priority" type="number" value={edit?.priority||1}/><Field name="channel" label="Channel" options={channels} value={edit?.channel}/><Field name="ack" label="Can acknowledge" options={['yes','no']} value={edit?.ack===false?'no':'yes'}/><div>{rooms.map(r=><div key={r.id}><input type="checkbox" name="rooms" value={r.id} aria-label={r.name} defaultChecked={edit?.rooms.includes(r.id)}/> {r.name}</div>)}</div><button className="primary">Save caregiver</button></form></div></div>}
 {[1,5,7].includes(page)&&<EdgeStatus info={d.inference} live={live} online={online}/>}
 {page===7&&!models&&<p role="status">{models===false?"Report unavailable. Reopen this view to retry.":"Loading synthetic benchmarks..."}</p>}
 {page===7&&models&&<><EdgeComparison rows={models.edge}/><p className="mt-4">Recorded synthetic experiments · 96 Phase 4 test windows. No hardware or clinical validation.</p><div className="grid2">{Object.entries(models.models).map(([k,m]:any)=><div key={k} className="card"><h2>{k==='cnn'?'1D-CNN':'Random Forest'}</h2><div className="stat">{pct(m.accuracy)}</div><p>Precision {pct(m.precision)} · Recall {pct(m.recall)} · F1 {m.f1.toFixed(3)}</p><p>Sensitivity {pct(m.sensitivity)} · FP {m.fp} · FN {m.fn}</p><p>{m.bytes} bytes · {m.median_ms.toFixed(3)} ms median host inference</p><div className="matrix">{m.matrix.flat().map((n:number,i:number)=><span key={i} style={{background:n?'#91ddd1':'#edf4f5'}}>{n}</span>)}</div><p>Actual × predicted · empty, stand, walk, sit, lie, fall, water, unknown</p></div>)}
 {['calibration','filters'].map(k=><div className="card" key={k}><h2>{k==='filters'?'Interference · Event F1':'Calibration · Window accuracy'}</h2>{Object.entries(models[k]).map(([name,v]:any)=><div className="between item" key={name}>{title(name)}<b>{pct(v.accuracy??v.f1)}</b></div>)}</div>)}</div></>}
 {page===8&&<div className="grid2"><div className="card"><h2>{user} · {d.admin?'Administrator':'Caregiver'}</h2><p>Internet {d.network.internet?'simulated online':'offline'} · LTE {d.network.cellular}</p><p>Available mock routes: {d.network.routes.join(', ')||'none'}</p><button onClick={()=>theme(!dark)}>Use {dark?'light':'dark'} mode</button><button onClick={()=>nav(2)}>Room profiles</button></div>
 {d.admin&&<div className="card"><h2>Monitoring settings</h2><form className="form" onSubmit={form(v=>post('settings',{...v,traces:v.traces==='yes'}))}>{['confidence','ack','days','seconds'].map((k,i)=><Field key={k} name={k} type="number" value={cfg[k]} label={['Fall threshold','Escalation (s)','Retention (days)','Calibration (s)'][i]}/>)}<Field name="channel" options={channels} label="Notification" value={cfg.channel}/><Field name="traces" options={['yes','no']} label="Share signal charts" value={cfg.traces?'yes':'no'}/><button className="primary">Save settings</button></form></div>}</div>}
 {page===9&&<div className="card mt-5"><div className="between"><h2>Scenario simulator</h2>{picker}</div><p>All notifications stay local. Trigger a potential fall before acknowledgement or escalation.</p><div className="trial" aria-live="polite"><div>Selected scenario<b>{connected(live)?title(live.scenario):"Offline"}</b></div><div>CNN prediction<b>{connected(live)?title(live.activity):"Unavailable"}</b></div><div>Signal<b>{health(live)}</b></div></div><p>{live.simulated_quiet_s?"Simulated time jump of 180 seconds. Review the warning below.":"Inactivity uses an accelerated timer. Device faults are separate."}</p><div className="grid4">{Object.entries({empty_room:'Empty room',standing:'Standing',walking:'Walking',inactivity:'Prolonged inactivity',sitting:'Sitting',lying_down:'Lying down',water:'Running water',fall:'Potential fall',ack:'Acknowledge',escalate:'Escalate now',offline:'Internet & LTE off',cellular:'LTE fallback',restore:'Restore internet',disconnect:'Toggle receiver',poor:'Poor signal',calibrate:'Recalibrate'}).map(([k,v])=><button disabled={busy||!online} aria-pressed={live.scenario===k} key={k} className={k==='fall'?'emergency':'outlineBtn'} onClick={()=>action(k)}>{v}</button>)}</div><p className="mt-5">Internet {d.network.internet?'online':'offline'} · LTE {d.network.cellular} · {health(live)}</p>{active.map((e:any)=>event(e))}</div>}
 </section></main></>
}
createRoot(document.getElementById('root')!).render(<App/>)
