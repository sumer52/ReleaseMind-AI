import React, {useEffect,useRef,useState} from 'react';
import {BrainCircuit,ArrowRight,RefreshCw,Shield,GitBranch,Send} from 'lucide-react';

const initialQuestions=['What is my latest risk?','Can I deploy safely?','Show previous experiences','What failed?'];
const actionLabels={analyze:'Open risk analyzer',report:'Open full analysis',memory:'Open memory explorer',workflows:'Open workflow history'};
export default function AdvisorPage({api,run,busy,status,go}){
  const repos=status?.repos||[];
  const [repo,setRepo]=useState(''),[environment,setEnvironment]=useState('staging'),[messages,setMessages]=useState([]),[question,setQuestion]=useState(''),[focus,setFocus]=useState(null),[sending,setSending]=useState(false);
  const transcript=useRef(null);
  const inFlight=useRef(false);
  useEffect(()=>{if(repos.length&&!repos.includes(repo)){setRepo(repos[0]);setMessages([]);setFocus(null)}},[status,repo]);
  useEffect(()=>{if(transcript.current)transcript.current.scrollTop=transcript.current.scrollHeight},[messages,sending]);
  function clear(){setMessages([]);setFocus(null);setQuestion('')}
  function changeScope(value,setter){setter(value);clear()}
  async function send(value){
    const q=value.trim();
    if(!q||!repos.includes(repo)||inFlight.current||busy)return;
    inFlight.current=true;setSending(true);setQuestion('');
    setMessages(old=>[...old,{role:'user',text:q}]);
    try{
      const result=await run(()=>api('/api/advisor/chat',{repository:repo,environment,question:q,focus}));
      if(result){setMessages(old=>[...old,{role:'assistant',...result}]);setFocus(result.focus||null)}
      else{setMessages(old=>[...old,{role:'error',text:'The advisor could not complete this request. Retry the question when the connection is available.'}]);setQuestion(q)}
    }finally{inFlight.current=false;setSending(false)}
  }
  const last=[...messages].reverse().find(m=>m.role==='assistant');
  const questions=messages.length?last?.suggestions||[]:initialQuestions;
  const disabled=busy||sending||!repos.includes(repo);
  return <div className="advisor-page">
    <div className="pagehead"><div><h1>Release Advisor</h1><p>Ask questions about recorded risks, deployment outcomes and past experience.</p></div><button type="button" className="btn secondary" onClick={clear} disabled={sending}><RefreshCw size={16}/>New conversation</button></div>
    <section className="panel advisor-shell">
      <div className="advisor-scope">
        <label>Repository<select value={repo} disabled={sending||!repos.length} onChange={e=>changeScope(e.target.value,setRepo)}>{!repos.length&&<option value="">No authorized repository</option>}{repos.map(r=><option key={r} value={r}>{r}</option>)}</select></label>
        <label>Environment<select value={environment} disabled={sending} onChange={e=>changeScope(e.target.value,setEnvironment)}>{['development','staging','production','ci'].map(e=><option key={e} value={e}>{e}</option>)}</select></label>
      </div>
      <div className="advisor-boundary"><Shield size={16}/><span>Read-only · Stored evidence · {status?.mode==='live'?'Live workspace':'Local demo'} · Human approval required</span></div>
      <div className="advisor-transcript" ref={transcript} role="log" aria-label="Advisor conversation" aria-live="polite">
        {!messages.length&&<div className="advisor-welcome"><BrainCircuit size={30}/><h3>What are you preparing to release?</h3><p>Start with a question about the selected repository. If there is no recorded evidence, the advisor will tell you.</p></div>}
        {messages.map((m,i)=><article key={i} className={'advisor-message '+m.role}><div className="advisor-role">{m.role==='user'?'You':m.role==='error'?'Connection error':'ShipGuard Advisor'}</div><p>{m.text||m.answer}</p>
          {m.evidence?.length>0&&<div className="advisor-evidence"><strong>Recorded evidence</strong>{m.evidence.map(ref=><div key={ref.kind+ref.id}><GitBranch size={15}/><div><b>{ref.title}</b><small>{ref.provenance}</small></div>{ref.kind==='analysis'&&<button type="button" className="textbtn" onClick={()=>go('report',ref.id)}>Open <ArrowRight size={14}/></button>}</div>)}</div>}
          {m.action&&m.action!=='report'&&<button type="button" className="btn secondary" onClick={()=>go(m.action)}>{actionLabels[m.action]} <ArrowRight size={15}/></button>}
        </article>)}
        {sending&&<div className="advisor-wait" role="status">Reviewing recorded evidence…</div>}
      </div>
      {questions.length>0&&<div className="advisor-suggestions">{questions.map(q=><button className="btn secondary" type="button" key={q} onClick={()=>send(q)} disabled={disabled}>{q}</button>)}</div>}
      <form className="advisor-compose" onSubmit={e=>{e.preventDefault();send(question)}}><label className="advisor-input-label" htmlFor="advisor-question">Ask a question</label><div><textarea id="advisor-question" value={question} maxLength={2000} onChange={e=>setQuestion(e.target.value)} placeholder="Ask about a release or recorded incident…" rows={2} disabled={disabled} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();send(question)}}}/><button className="btn primary" type="submit" disabled={disabled||!question.trim()} aria-label="Send question"><Send size={18}/><span>Send</span></button></div></form>
    </section>
  </div>
}
