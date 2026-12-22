import React from 'react'
export function Chart({a=[],b=[],label='Amplitude'}:{a?:number[],b?:number[],label?:string}){
 if(a.length<2)return <p className="empty">Waiting for samples</p>
 const lo=Math.floor(Math.min(...a,...b))-2,hi=Math.ceil(Math.max(...a,...b))+2
 const path=(values:number[])=>values.map((y,i)=>(i?'L':'M')+(36+i*630/(values.length-1))+' '+(184-(y-lo)*168/(hi-lo))).join(' ')
 return <svg className="chart" viewBox="0 0 684 218" role="img" aria-label={label}>
 <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop stopColor="#12b79f" stopOpacity=".23"/><stop offset="1" stopColor="#12b79f" stopOpacity=".01"/></linearGradient></defs>
 {[0,1,2,3,4].map(i=><g key={i}><path d={'M36 '+(16+i*42)+'h630'} stroke="currentColor" opacity=".18" strokeDasharray="4 4"/><text x="2" y={20+i*42}>{Math.round(hi-(hi-lo)*i/4)}</text></g>)}
 <path d={path(a)+' L666 184 L36 184Z'} fill="url(#fill)"/>
 <path d={path(a)} fill="none" stroke="#099887" strokeWidth="2" strokeLinejoin="round"/>
 {b.length>0&&<path d={path(b)} fill="none" stroke="#5876d1" strokeWidth="1.6"/>}
 {[0,1,2,3,4,5].map(i=><text key={i} x={36+123*i} y="209">{i}s</text>)}</svg>
}
export function Heat({rows=[]}:{rows?:number[][]}){
 const hi=Math.max(1,...rows.flat()),lo=Math.min(...rows.flat())
 return rows.length?<svg viewBox="0 0 600 155" className="chart" role="img" aria-label="Signal intensity">
 {rows.map((row,i)=>row.map((v,j)=><rect key={i+'-'+j} x={600*j/row.length} y={155*i/rows.length} width={600/row.length+.3} height={155/rows.length+.3} fill={'hsl('+(205-45*(v-lo)/(hi-lo||1))+' 67% '+(94-66*(v-lo)/(hi-lo||1))+'%)'}/>))}
 </svg>:<p>Unavailable</p>
}
