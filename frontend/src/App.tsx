import React,{useEffect,useState} from 'react'
import {Menu,ChevronDown,ChevronRight,LogOut,Settings as SettingsIcon,Plus} from 'lucide-react'
import {api,ApiError} from './api'
import {Brand,Btn,ErrorBox,Panel} from './common'
import {sections,configs,label} from './catalog'
import Auth from './Auth'
import Onboarding from './Onboarding'
import Dashboard from './Dashboard'
import {Records,Tasks,Events,Guests,Invitations} from './Modules'
import Seating from './Seating'
import Settings,{Reports} from './Settings'
export default function App(){
 const [user,setUser]=useState<any>(undefined),[setupRequired,setSetupRequired]=useState(false),[weddings,setWeddings]=useState<any[]>([]),[wedding,setWedding]=useState<any>(null),[loaded,setLoaded]=useState(false),[creating,setCreating]=useState(false),[page,setPage]=useState('dashboard'),[filter,setFilter]=useState('all'),[people,setPeople]=useState<any[]>([]),[events,setEvents]=useState<any[]>([]),[error,setError]=useState<any>(null),[mobile,setMobile]=useState(false),[collapsed,setCollapsed]=useState<string[]>([])
 useEffect(()=>{api('auth/me/').then(setUser).catch(async e=>{if(e.status!==401)setError(e);try{const state=await api('auth/setup/');setSetupRequired(state.setup_required)}catch(err){setError(err)}setUser(null)})},[])
 const list=async()=>{try{const ws=await api('weddings/');setWeddings(ws);setWedding(old=>ws.find(x=>x.id===old?.id)||ws[0]||null);setLoaded(true)}catch(e){setError(e)}}
 useEffect(()=>{if(user&&!user.must_change_password)list()},[user?.id,user?.must_change_password])
 function refresh(){if(wedding){const p='weddings/'+wedding.id+'/';api(p+'people/').then(setPeople).catch(setError);api(p+'events/').then(setEvents).catch(setError)}}
 useEffect(()=>{setPeople([]);setEvents([]);refresh()},[wedding?.id])
 async function logout(){try{await api('auth/logout/','POST');setUser(null);setWedding(null);setLoaded(false);setError(null)}catch(e){setError(e)}}
 function go(id:string,f='all'){setFilter(f);setPage(id);setMobile(false)}
 function created(w:any){setWeddings(x=>[...x,w]);setWedding(w);setCreating(false);setPage('dashboard');setLoaded(true)}
 const access=(id:string,edit=false)=>wedding&&(wedding.role==='owner'||(edit?wedding.module_permissions[id]==='edit':['view','edit'].includes(wedding.module_permissions[id])))
 if(user===undefined)return <div className="auth"><Brand/></div>
 if(!user)return <><ErrorBox error={error}/><Auth mode={setupRequired?"setup":"login"} onSuccess={(u:any)=>{setSetupRequired(false);setUser(u)}}/></>
 if(user.must_change_password)return <Auth mode="change" onSuccess={setUser} onLogout={logout}/>
 if(!loaded)return <div className="auth"><ErrorBox error={error}/><p>Loading your weddings…</p></div>
 if(creating||!wedding)return <Onboarding onCreated={created} onCancel={wedding?()=>setCreating(false):logout}/>
 const module=page==='calendar'?'events':page
 const props={wedding,people,events,reload:refresh,editable:access(module,true),filter}
 const view=page==='dashboard'?<Dashboard wedding={wedding} go={go}/>:page==='settings'?<Settings wedding={wedding} user={user} reload={refresh} onNew={()=>setCreating(true)} onWedding={w=>{setWedding(w);list()}}/>:!access(module)?<Panel title="Access restricted"><p>You do not have permission to view this module.</p></Panel>:page==='tasks'?<Tasks {...props}/>:page==='events'||page==='calendar'?<Events {...props}/>:page==='guests'||page==='party'?<Guests module={page} {...props}/>:page==='invitations'?<Invitations {...props}/>:page==='seating'?<Seating {...props}/>:page==='reports'?<Reports wedding={wedding}/>:configs[page]?<Records key={page+wedding.id} module={page} {...props}/>:null
 return <div className="shell"><aside className={'sidebar '+(mobile?'open':'')}><Brand/><FieldlessWorkspaces weddings={weddings} wedding={wedding} onSelect={w=>{setWedding(w);go('dashboard')}}/>{sections.map(s=>{const items=s.items.filter(([id])=>id==='dashboard'||(wedding.module_preferences[id]!==false&&access(id==='calendar'?'events':id)));return items.length>0&&<div className="nav-section" key={s.name}><button className="nav-label" aria-expanded={!collapsed.includes(s.name)} onClick={()=>setCollapsed(x=>x.includes(s.name)?x.filter(n=>n!==s.name):[...x,s.name])}>{s.name}{collapsed.includes(s.name)?<ChevronRight size={13}/>:<ChevronDown size={13}/>}</button>{!collapsed.includes(s.name)&&items.map(([id,n])=><button key={id} onClick={()=>go(id)} className={'nav-link '+(page===id?'active':'')}>{n}</button>)}</div>})}<button className={'nav-link '+(page==='settings'?'active':'')} onClick={()=>go('settings')}><SettingsIcon size={15}/> Settings</button><div className="actions"><Btn onClick={logout}><LogOut size={15}/>Sign out</Btn></div></aside><main className="main"><div className="topbar"><div><Btn className="mobile btn" onClick={()=>setMobile(!mobile)} aria-label="Open navigation"><Menu size={20}/></Btn><h1>{page==='dashboard'?wedding.name:page==='settings'?'Settings':label(page)}</h1>{page==='dashboard'&&wedding.main_date&&<small>{wedding.main_date}</small>}</div><div className="tools"><small>{user.username}</small><Btn onClick={()=>go('settings')}><SettingsIcon size={16}/>Settings</Btn></div></div><ErrorBox error={error}/>{view}</main></div>
}
function FieldlessWorkspaces({weddings,wedding,onSelect}:any){return weddings.length>1?<div className="choices">{weddings.map(w=><Btn key={w.id} active={w.id===wedding.id} onClick={()=>onSelect(w)}>{w.name}</Btn>)}</div>:<p className="muted" style={{padding:'0 10px'}}>{wedding.name}</p>}
