import React,{useState} from 'react'
import {api} from './api'
import {Brand,Btn,Field,ErrorBox} from './common'

export default function Auth({mode,onSuccess,onLogout}:any){
 const change=mode==='change',setup=mode==='setup'
 const [username,setUsername]=useState(''),[password,setPassword]=useState(''),[next,setNext]=useState(''),[confirm,setConfirm]=useState(''),[code,setCode]=useState(''),[error,setError]=useState<any>(null),[busy,setBusy]=useState(false)
 async function submit(e:React.FormEvent){
  e.preventDefault()
  setBusy(true);setError(null)
  try{
   if((change||setup)&&next!==confirm)throw Error('Passwords do not match.')
   const result=await api('auth/'+(setup?'setup/':change?'change-password/':'login/'),'POST',setup?{username,password:next,confirm_password:confirm,setup_code:code.trim()}:change?{current_password:password,new_password:next}:{username,password})
   onSuccess(result)
  }catch(e){setError(e)}finally{setBusy(false)}
 }
 return <div className="auth"><div className="auth-card"><Brand/><div className="panel">
  <h1>{setup?'Create your administrator account':change?'Change your password':'Welcome back'}</h1>
  {setup&&<p className="muted" style={{marginBottom:16}}>Set up Queerly Beloved. Your one-time setup code is in the application container logs.</p>}
  {change&&<p className="muted" style={{marginBottom:16}}>Choose a new password before accessing your wedding workspace.</p>}
  <form onSubmit={submit}>
   {!change&&<Field title="Username"><input required autoComplete="username" maxLength={150} value={username} onChange={e=>setUsername(e.target.value)}/></Field>}
   {setup&&<Field title="One-time setup code"><input required type="password" autoComplete="off" maxLength={24} value={code} onChange={e=>setCode(e.target.value)}/></Field>}
   {!setup&&<Field title={change?'Temporary / current password':'Password'}><input required type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)}/></Field>}
   {(change||setup)&&<>
    <Field title={setup?'Password (at least 6 characters)':'New password (at least 6 characters)'}><input required type="password" minLength={6} maxLength={1024} autoComplete="new-password" value={next} onChange={e=>setNext(e.target.value)}/></Field>
    <Field title="Confirm password"><input required type="password" minLength={6} maxLength={1024} autoComplete="new-password" value={confirm} onChange={e=>setConfirm(e.target.value)}/></Field>
   </>}
   <ErrorBox error={error}/>
   <Btn type="submit" kind="primary" disabled={busy}>{busy?'Please wait…':setup?'Create administrator':change?'Change password':'Sign in'}</Btn>
  </form>
  {change&&<div className="actions"><Btn onClick={onLogout}>Sign out</Btn></div>}
 </div></div></div>
}
