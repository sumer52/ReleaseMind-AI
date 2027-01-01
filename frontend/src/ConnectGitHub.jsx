import React,{useEffect,useState} from 'react';
export default function ConnectGitHub(){
  const [me,setMe]=useState(null),[repos,setRepos]=useState([]),[q,setQ]=useState(''),[msg,setMsg]=useState('');
  useEffect(()=>{fetch('/api/auth/me').then(r=>r.json()).then(setMe).catch(()=>setMe({signed_in:false}))},[]);
  const load=()=>fetch('/api/github/repositories?q='+encodeURIComponent(q)).then(r=>r.ok?r.json():[]).then(setRepos).catch(()=>{});
  useEffect(()=>{if(me?.signed_in)load()},[me,q]);
  const sync=async()=>{const r=await fetch('/api/github/sync',{method:'POST',headers:{'X-ShipGuard-Request':'1'}});const d=await r.json().catch(()=>({}));
    setMsg(r.ok?`Synced. ${d.repositories?.length||0} repositories connected.`:(d.detail||'Sync failed'));load();};
  const disconnect=async(name)=>{await fetch('/api/github/repositories/'+name+'/disconnect',{method:'POST',headers:{'X-ShipGuard-Request':'1'}});load();};
  if(!me)return <div className="panel"><h2>Connect GitHub</h2><p className="muted">Checking sign-in…</p></div>;
  return <div className="panel"><h2>Connect GitHub</h2>
    {!me.github_app_configured&&<p className="muted">GitHub App is not configured on the server yet. Owner setup: docs/GITHUB_APP_SETUP.md. No personal access token is ever required.</p>}
    {!me.signed_in?<><p className="muted">Sign in, install the ShipGuard GitHub App, choose repositories — they import automatically.</p>
      <a className="btn" href="/api/auth/github/start">Sign in with GitHub</a></>
    :<><p className="muted">Signed in as <b>{me.login}</b>.</p>
      {me.installation_allowed&&me.install_url?<a className="btn" href={me.install_url} target="_blank" rel="noreferrer">Install / configure GitHub App</a>:<p className="muted">GitHub App installation is not open to this account yet. The owner enables accounts first; public installation is blocked for now.</p>}
      <button className="btn" onClick={sync}>Sync repositories</button>
      {msg&&<p role="status">{msg}</p>}
      <label>Search repositories<input value={q} onChange={e=>setQ(e.target.value)} placeholder="owner/repository"/></label>
      {repos.length?repos.map(r=><div className="provider" key={r.id}><div><b>{r.full_name}</b><small>{r.private?'Private':'Public'} · monitored</small></div>
        <button onClick={()=>disconnect(r.full_name)}>Disconnect</button></div>)
      :<p className="muted">No repositories imported yet. Install the app, select repositories, then Sync.</p>}</>}
  </div>;
}
