import React,{useState} from 'react'
import {Plus,Trash2,Edit3,Upload,ChevronDown,ChevronRight,Check} from 'lucide-react'
export const Btn=({children,onClick,active=false,kind='normal',type='button',disabled=false,...props}:any)=><button type={type} disabled={disabled} className={'btn '+(active?'selected ':'')+(kind==='primary'?'primary':kind==='danger'?'danger':'')} onClick={onClick} {...props}>{children}</button>
export function Field({title,children}:any){return <label className="field"><span>{title}</span>{children}</label>}
export function Choices({options,value,onChange,multi=false}:any){return <div className="choices">{options.map((x:string)=><Btn key={x} active={multi?(value||[]).includes(x):value===x} onClick={()=>onChange(multi?((value||[]).includes(x)?value.filter((v:string)=>v!==x):[...(value||[]),x]):x)} aria-pressed={multi?(value||[]).includes(x):value===x}>{x}</Btn>)}</div>}
export function ErrorBox({error}:any){return error?<p role="alert" className="error">{String(error.message||error)}</p>:null}
export function Brand(){return <div className="brand"><img src="/static/brand/rings.svg" alt=""/><div><span className="wordmark">Queerly <i>Beloved</i></span><span className="brand-caption">WEDDING PLANNER</span><em>Every kind of ever after.</em></div></div>}
export function PersonPicker({people,value=[],onChange}:any){
 const partners=people.filter((p:any)=>p.roles?.some((r:any)=>r.kind==='partner'))
 const party=people.filter((p:any)=>p.roles?.some((r:any)=>r.kind==='party')&&!partners.some((x:any)=>x.id===p.id))
 const other=people.filter((p:any)=>!partners.concat(party).some((x:any)=>x.id===p.id))
 const [mode,setMode]=useState<Record<string,boolean>>({})
 function group(list:any[],key:string,title:string,all:string){
  const members=list.map(p=>p.id)
  const allSelected=mode[key]!==false&&members.length>0&&members.every(id=>value.includes(id))
  const toggle=(id:string)=>{setMode(m=>({...m,[key]:false}));const base=allSelected?value.filter(x=>!members.includes(x)):value;onChange(base.includes(id)?base.filter(x=>x!==id):[...base,id])}
  const allBtn=<Btn active={allSelected} onClick={()=>{setMode(m=>({...m,[key]:true}));onChange(allSelected?value.filter(x=>!members.includes(x)):[...new Set([...value,...members])])}}>{all}</Btn>
  return list.length>0&&<div className="pick-group"><span className="muted">{title}</span><div className="choices">{key==='party'&&allBtn}{list.map(p=><Btn key={p.id} active={!allSelected&&value.includes(p.id)} onClick={()=>toggle(p.id)}>{p.name}</Btn>)}{key==='couple'&&allBtn}</div></div>
 }
 return <div>{group(partners,'couple','Couple','Couple')}{group(party,'party','Wedding party','ALL')}{other.length>0&&<div className="pick-group"><span className="muted">Other people</span><div className="choices">{other.map((p:any)=><Btn key={p.id} active={value.includes(p.id)} onClick={()=>onChange(value.includes(p.id)?value.filter(x=>x!==p.id):[...value,p.id])}>{p.name}</Btn>)}</div></div>}<small>{value.length} people included</small></div>
}
export function EventPicker({events,value=[],onChange}:any){return <div className="choices">{events.map((e:any)=><Btn key={e.id} active={value.includes(e.id)} onClick={()=>onChange(value.includes(e.id)?value.filter(x=>x!==e.id):[...value,e.id])}>{e.name}</Btn>)}</div>}
export function Panel({title,children,actions}:any){return <section className="panel"><header className="panel-head"><h2>{title}</h2>{actions}</header>{children}</section>}
export function Empty({label='Nothing added yet.'}:any){return <p className="empty">{label}</p>}
export function RecordList({rows,onEdit,onDelete,subtitle}:any){return rows.length?<div className="records">{rows.map((r:any)=><div className="record" key={r.id}><div className="record-content"><strong>{r.name}</strong><small>{subtitle?.(r)||[r.status,r.category,r.deadline].filter(Boolean).join(' · ')}</small></div>{onEdit&&<Btn title="Edit" aria-label={'Edit '+r.name} onClick={()=>onEdit(r)}><Edit3 size={16}/></Btn>}{onDelete&&<Btn title="Delete" aria-label={'Delete '+r.name} kind="danger" onClick={()=>{if(confirm('Delete '+r.name+'?'))onDelete(r)}}><Trash2 size={16}/></Btn>}</div>)}</div>:<Empty/>}
