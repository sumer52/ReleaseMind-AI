import React,{useEffect,useState} from 'react';
import {GitBranch,RefreshCw,Unplug} from 'lucide-react';
// Free-tier backend cold starts can take a while, but never hang forever.
const timedFetch=(url,opts={})=>fetch(url,{...opts,signal:AbortSignal.timeout(60000)});
export default function ConnectGitHub({demoMode=false}){
  const [me,setMe]=useState(null),[repos,setRepos]=useState([]),[q,setQ]=useState(''),[msg,setMsg]=useState(''),[err,setErr]=useState(''),[busy,setBusy]=useState('');
  useEffect(()=>{if(demoMode)return;let live=true;timedFetch('/api/auth/me').then(r=>r.json()).then(d=>{if(live)setMe(d)}).catch(()=>{if(live)setMe({signed_in:false,github_app_configured:false,check_failed:true})});return()=>{live=false}},[demoMode]);
  const load=()=>timedFetch('/api/github/repositories?q='+encodeURIComponent(q)).then(async r=>{if(!r.ok)throw new Error('load failed');return r.json()}).then(d=>{setRepos(Array.isArray(d)?d:[]);setErr('')}).catch(()=>setErr('Could not load imported repositories. Retry Sync.'));
  useEffect(()=>{if(me?.signed_in){const t=setTimeout(load,300);return()=>clearTimeout(t)}},[me,q]);
  const sync=async()=>{setBusy('sync');setMsg('');setErr('');try{const r=await timedFetch('/api/github/sync',{method:'POST',headers:{'X-ShipGuard-Request':'1'}});const d=await r.json().catch(()=>({}));
    if(r.ok){setMsg(`Synced. ${d.repositories?.length||0} repositories connected.`);load()}else setErr(d.detail||'Sync failed. Nothing was changed — try again.')}catch{setErr('Sync failed: backend unreachable. Nothing was changed.')}finally{setBusy('')}};
  const disconnect=async(name)=>{if(!window.confirm(`Disconnect ${name}? ShipGuard will stop monitoring it. Its recorded history stays.`))return;setBusy(name);setMsg('');setErr('');
    try{const r=await timedFetch('/api/github/repositories/'+name+'/disconnect',{method:'POST',headers:{'X-ShipGuard-Request':'1'}});
    if(r.ok){setMsg(`${name} disconnected.`);load()}else{const d=await r.json().catch(()=>({}));setErr(d.detail||'Disconnect failed. The repository is still connected.')}}catch{setErr('Disconnect failed: backend unreachable.')}finally{setBusy('')}};
  if(demoMode)return <div className="panel"><h2>Connect GitHub</h2><p className="muted">Demo mode shows sample data only, so GitHub sign-in is off here. Exit the demo and unlock with your token to connect a real repository.</p></div>;
  if(!me)return <div className="panel"><h2>Connect GitHub</h2><p className="muted" role="status">Checking sign-in…</p></div>;
  const configured=me.github_app_configured;
  return <div className="panel"><h2>Connect GitHub</h2>
    {me.check_failed&&<p className="warn-text" role="alert">Could not check GitHub sign-in status. The backend may be waking up — refresh in a moment.</p>}
    {!configured&&!me.check_failed&&<p className="muted">GitHub App is not configured on the server yet, so sign-in is unavailable. Owner setup: docs/GITHUB_APP_SETUP.md. No personal access token is ever required.</p>}
    {!me.signed_in?<><p className="muted">Sign in, install the ShipGuard GitHub App, choose repositories — they import automatically.</p>
      {configured?<a className="btn primary" href="/api/auth/github/start"><GitBranch size={16}/> Sign in with GitHub</a>
      :<button type="button" className="btn secondary" disabled aria-describedby="gh-unavailable">Sign in with GitHub</button>}
      {!configured&&<p className="muted" id="gh-unavailable">Unavailable until the owner configures the GitHub App.</p>}</>
    :<><p className="muted">Signed in as <b>{me.login}</b>.</p>
      {me.installation_allowed&&me.install_url?<a className="btn primary" href={me.install_url} target="_blank" rel="noreferrer">Install / configure GitHub App</a>:<p className="muted">GitHub App installation is not open to this account yet. The owner enables accounts first; public installation is blocked for now.</p>}
      <div className="resultline"><button type="button" className="btn secondary" onClick={sync} disabled={busy==='sync'} aria-busy={busy==='sync'}><RefreshCw size={15}/> {busy==='sync'?'Syncing…':'Sync repositories'}</button></div>
      {msg&&<p role="status">{msg}</p>}
      {err&&<p className="warn-text" role="alert">{err}</p>}
      <label>Search imported repositories<input value={q} onChange={e=>setQ(e.target.value)} placeholder="owner/repository"/></label>
      {repos.length?repos.map(r=><div className="provider" key={r.id}><div><b>{r.full_name}</b><small>{r.private?'Private':'Public'} · monitored</small></div>
        <button type="button" className="btn secondary" onClick={()=>disconnect(r.full_name)} disabled={busy===r.full_name}><Unplug size={15}/> {busy===r.full_name?'Disconnecting…':'Disconnect'}</button></div>)
      :<p className="muted">{q?'No imported repository matches that search.':'No repositories imported yet. Install the app, select repositories, then Sync.'}</p>}</>}
  </div>;
}
