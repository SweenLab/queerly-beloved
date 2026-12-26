import React,{useEffect,useState} from 'react'
import {Settings2,ArrowUp,ArrowDown,GripVertical,Columns2,Maximize2} from 'lucide-react'
import {api} from './api'
import {Btn,Panel,ErrorBox,Empty} from './common'
import {widgetNames,defaultLayout,label} from './catalog'
const links:Record<string,string>={payments:'budget',vendors:'vendors',seating:'seating',party:'party',palette:'design',documents:'documents',notes:'notes',design:'design',timeline:'timeline',gifts:'gifts'}
export default function Dashboard({wedding,go}:any){
 const [data,setData]=useState<any>(),[error,setError]=useState<any>(null),[custom,setCustom]=useState(false),[drag,setDrag]=useState('')
 const path='weddings/'+wedding.id+'/dashboard/'
 useEffect(()=>{api(path).then(setData).catch(setError)},[path])
 async function save(layout:any[]){try{setData(await api(path,'PATCH',{layout}))}catch(e){setError(e)}}
 if(!data)return <><ErrorBox error={error}/>{!error&&<p>Loading dashboard…</p>}</>
 const layout=data.layout,total=(data.tasks?.complete||0)+(data.tasks?.remaining||0),pct=total?Math.round(data.tasks.complete/total*100):0
 function move(i:number,j:number){if(j<0||j>=layout.length)return;const l=[...layout];l.splice(j,0,l.splice(i,1)[0]);save(l)}
 const money=(n:any)=>new Intl.NumberFormat(undefined,{style:'currency',currency:wedding.currency||'USD'}).format(Number(n||0))
 function widget(id:string){
  if(id==='tasks')return data.tasks?<><div className="stats">{[['In progress','in_progress'],['Remaining','remaining'],['Complete','complete']].map(([name,key])=><button key={key} className="stat" onClick={()=>go('tasks',key)}><strong>{data.tasks[key]}</strong><small>{name}</small></button>)}</div><div className="progress"><div style={{width:pct+'%'}}/></div><small>{pct}% complete · {total} total tasks</small><div className="segment"><h3>Due next</h3>{data.due_next.length?data.due_next.map((t:any)=><div className="record" key={t.id}><div className="record-content">{t.name}</div><small>{t.deadline}</small></div>):<Empty label="No upcoming task deadlines."/>}</div></>:<Empty label="Task access is restricted."/>
  if(id==='countdown')return wedding.main_date?<><div className="big-number">{Math.ceil((new Date(wedding.main_date+'T00:00:00').getTime()-new Date(new Date().toDateString()).getTime())/86400000)} days</div><small>{wedding.main_date}</small></>:<Empty label="Wedding date not set."/>
  if(id==='budget')return data.budget?<><div className="big-number">{money(data.budget.committed)}</div><small>{money(data.budget.paid)} paid{data.budget.target?' · '+money(data.budget.target)+' budget':''}</small><div className="actions"><Btn onClick={()=>go('budget')}>View budget</Btn></div></>:<Empty label="Budget access is restricted."/>
  if(id==='rsvps')return data.rsvps?<><div className="stats">{[['yes','Accepted'],['no','Declined'],['pending','Pending']].map(([key,name])=><div key={key} className="stat"><strong>{data.rsvps[key]}</strong><small>{name}</small></div>)}</div><Btn onClick={()=>go('invitations')}>View responses</Btn></>:<Empty label="RSVP access is restricted."/>
  if(id==='upcoming')return data.events.length?data.events.map((e:any)=><div className="record" key={e.id}><div className="record-content"><strong>{e.name}</strong><small>{e.location}</small></div><small>{new Date(e.starts_at).toLocaleString()}</small></div>):<Empty label="No scheduled events."/>
  if(id==='quick')return <div className="choices">{['tasks','guests','events','budget','notes'].map(x=><Btn key={x} onClick={()=>go(x)}>{label(x)}</Btn>)}</div>
  if(id==='activity')return <Empty label="Activity history is not available yet."/>
  return <Btn onClick={()=>go(links[id])}>Open {widgetNames[id].toLowerCase()}</Btn>
 }
 return <div className="stack"><div className="heading-actions"><Btn onClick={()=>setCustom(!custom)}><Settings2 size={16}/>{custom?'Done customizing':'Customize dashboard'}</Btn></div><ErrorBox error={error}/>{custom&&<Panel title="Widgets"><div className="choices">{Object.entries(widgetNames).map(([id,name])=><Btn key={id} active={layout.some((x:any)=>x.id===id)} onClick={()=>save(layout.some((x:any)=>x.id===id)?layout.filter((x:any)=>x.id!==id):[...layout,{id,wide:false}])}>{name}</Btn>)}</div><div className="actions"><Btn onClick={()=>save(defaultLayout)}>Reset to defaults</Btn></div></Panel>}<div className="dashboard-grid">{layout.map((x:any,i:number)=><section key={x.id} className={'panel '+(x.wide?'wide':'')} draggable={custom} onDragStart={()=>setDrag(x.id)} onDragOver={e=>custom&&e.preventDefault()} onDrop={e=>{e.preventDefault();if(drag)move(layout.findIndex((y:any)=>y.id===drag),i);setDrag('')}}><header className="panel-head"><h2>{widgetNames[x.id]}</h2>{custom&&<div className="widget-controls"><GripVertical size={15}/><Btn aria-label="Move up" onClick={()=>move(i,i-1)}><ArrowUp size={14}/></Btn><Btn aria-label="Move down" onClick={()=>move(i,i+1)}><ArrowDown size={14}/></Btn><Btn aria-label="Toggle widget width" onClick={()=>save(layout.map((y:any)=>y.id===x.id?{...y,wide:!y.wide}:y))}>{x.wide?<Columns2 size={14}/>:<Maximize2 size={14}/>}</Btn></div>}</header>{widget(x.id)}</section>)}</div>{layout.length===0&&<Empty label="Add widgets to your dashboard using Customize dashboard."/>}</div>
}
