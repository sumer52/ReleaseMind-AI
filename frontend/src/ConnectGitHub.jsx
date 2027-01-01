import React,{useEffect,useState} from 'react';
export default function ConnectGitHub(){
  const [me,setMe]=useState(null),[repos,setRepos]=useState([]),[q,setQ]=useState(''),[msg,setMsg]=useState(''),[busy,setBusy]=useState(false);
  useEffect(()=>{fetch('/api/auth/me').then(r=>{if(!r.ok)throw new Error();return r.json()}).then(setMe).catch(()=>setMe({unavailable:true}))},[]);
  useEffect(()=>{if(!me?.signed_in)return;const controller=new AbortController();
    fetch('/api/github/repositories?q='+encodeURIComponent(q),{signal:controller.signal})
      .then(r=>{if(r.status===401){setMe(m=>({...m,signed_in:false,login:null}));return []}if(!r.ok)throw new Error();return r.json()})
      .then(setRepos).catch(e=>{if(e.name!=='AbortError')setMsg('Could not load repositories. Try signing in again.')});
    return ()=>controller.abort();
  },[me,q]);
  const action=async(path,after)=>{if(busy)return;setBusy(true);setMsg('');
    try{const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'}});
      const d=await r.json().catch(()=>({}));
      if(r.status===401){setMe(m=>({...m,signed_in:false,login:null}));setRepos([]);setMsg('Sign in again.');return}
      if(!r.ok){setMsg(typeof d.detail==='string'?d.detail:'Request failed. Try again.');return}
      after(d);
    }catch{setMsg('Connection failed. Try again.')}finally{setBusy(false)}
  };
  const sync=()=>action('/api/github/sync',d=>{if(d.reauthorize&&d.url==='/api/auth/github/start')window.location.assign(d.url);else setMsg('Repository access could not be refreshed.')});
  const disconnect=name=>action('/api/github/repositories/'+name.split('/').map(encodeURIComponent).join('/')+'/disconnect',()=>{setRepos(current=>current.filter(r=>r.full_name!==name));setMsg('Repository disconnected from this preview.')});
  const logout=()=>action('/api/auth/logout',()=>{setMe(m=>({...m,signed_in:false,login:null,install_url:null}));setRepos([])});
  if(!me)return <div className="panel"><h2>Connect GitHub</h2><p className="muted">Checking sign-in…</p></div>;
  if(me.unavailable)return <div className="panel"><h2>Connect GitHub</h2><p role="status">GitHub connection status is unavailable. Refresh to retry.</p></div>;
  return <div className="panel"><h2>Connect GitHub</h2>
    {!me.github_app_configured?<p className="muted">The GitHub App owner preview is not configured. No personal access token is required for GitHub App onboarding.</p>
    :!me.signed_in?<><p className="muted">Owner-only preview. Sign in, install the private GitHub App on selected personal repositories, then refresh access. Repository analysis through the App is not enabled yet.</p>
      <a className="btn" href="/api/auth/github/start">Sign in with GitHub</a></>
    :<><p className="muted">Signed in as <b>{me.login}</b>. Repository discovery only; no automatic monitoring or analysis.</p>
      {me.install_url&&<a className="btn" href={me.install_url} target="_blank" rel="noreferrer">Install / configure GitHub App</a>}
      <button className="btn" disabled={busy} onClick={sync}>Refresh GitHub access</button>
      <button className="btn" disabled={busy} onClick={logout}>Sign out</button>
      <label>Search repositories<input value={q} onChange={e=>setQ(e.target.value)} placeholder="owner/repository"/></label>
      {repos.length?repos.map(r=><div className="provider" key={r.id}><div><b>{r.full_name}</b><small>{r.private?'Private':'Public'} · connected for discovery</small></div>
        <button disabled={busy} onClick={()=>disconnect(r.full_name)}>Disconnect</button></div>)
      :<p className="muted">No matching repositories. Install the app, choose repositories, then Refresh GitHub access.</p>}</>}
    {msg&&<p role="status">{msg}</p>}
  </div>;
}
