import React from 'react'

type Status = {mode:string,model:string,bytes:number,edge:boolean,firmware:string|null,
               device_us:number|null,heap:number|null}
type Result = {accuracy:number,sensitivity:number,fn:number,bytes:number,median_ms:number}

export function EdgeStatus({info,live,online}:{info:Status,live:{packets?:number,device?:string},online:boolean}){
 return <div className="card mt-5">
   <div className="between"><h2>Inference · {info.mode}</h2>
    <span className="badge warn">{online&&info.edge?'Edge reporting':'Edge unavailable'}</span></div>
   <div className="grid2"><div>
    <b>{info.model} · {info.bytes.toLocaleString()} B JSON</b>
    <p>{live.device} · {online?live.packets??0:0} simulated packets in latest clip</p>
    <p>Standalone offline monitoring unavailable</p>
   </div><div>
    <b>Device measurements</b>
    <p>Firmware {info.firmware??'unverified'} · Latency {info.device_us===null?'unmeasured':info.device_us+' µs'}</p>
    <p>Heap {info.heap===null?'unmeasured':info.heap+' B free'}</p>
   </div></div>
 </div>
}

export function EdgeComparison({rows}:{rows:Record<string,Result>}){
 return <div className="card mt-5"><h2>Edge candidates</h2>
  <p>96 synthetic windows · Host timings only · Sizes include JSON, Lite files or numeric payloads as indicated.</p>
  {Object.entries(rows).map(([name,r])=><div className="item between" key={name}>
    <div><b>{name.replaceAll('_',' ')}</b>
    <p>{r.bytes} B {['cnn','forest'].includes(name)?'JSON':['float32','float16','int8'].includes(name)?'Lite file':'payload'} · {r.median_ms.toFixed(3)} ms median host</p></div>
    <div><b>{(100*r.accuracy).toFixed(2)}% correct</b>
    <p>{(100*r.sensitivity).toFixed(1)}% fall sensitivity · {r.fn} missed</p></div>
  </div>)}
 </div>
}
