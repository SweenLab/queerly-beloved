export class ApiError extends Error {
  status: number
  constructor(message:string,status:number){super(message);this.status=status}
}
export async function api<T=any>(path:string, method='GET', data?:any):Promise<T>{
  const headers:Record<string,string>={}
  let body:BodyInit|undefined
  if(method!=='GET'){
    const csrf=await fetch('/api/auth/csrf/',{credentials:'same-origin',cache:'no-store'})
    if(!csrf.ok)throw new ApiError('Unable to establish a secure session.',csrf.status)
    headers['X-CSRFToken']=(await csrf.json()).csrf_token
    if(data instanceof FormData)body=data
    else if(data!==undefined){headers['Content-Type']='application/json';body=JSON.stringify(data)}
  }
  const r=await fetch('/api/'+path,{method,headers,body,credentials:'same-origin',cache:'no-store'})
  if(r.status===204)return undefined as T
  const v=await r.json().catch(()=>({error:'Request failed.'}))
  if(!r.ok)throw new ApiError((typeof v.error==='string'?v.error:Array.isArray(v.error)?v.error.join(' '):v.detail||JSON.stringify(v))+ (v.details?' '+v.details.join(' '):''),r.status)
  return v
}
export function downloadCsv(filename:string,rows:any[]){
  const keys=Array.from(new Set(rows.flatMap(x=>Object.keys(x))))
  const cell=(v:any)=>{let s=v===null||v===undefined?'':typeof v==='object'?JSON.stringify(v):String(v);if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
  const data=[keys.map(cell).join(','),...rows.map(row=>keys.map(k=>cell(row[k])).join(','))].join('\r\n')
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([data],{type:'text/csv'}));link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
