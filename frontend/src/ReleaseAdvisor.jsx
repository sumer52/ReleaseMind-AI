import React, {useEffect, useRef, useState} from 'react';
import {ArrowUp, Bot, Check, ChevronDown, Copy, MessageSquarePlus, RotateCcw, ShieldCheck} from 'lucide-react';

const prompts = ['Show recent risks', 'Show previous incidents', 'Show workflow failures', 'Can we deploy?'];
const makeThread = (repository, environment='staging') => ({id: crypto.randomUUID(), repository, environment, messages: [], title:'New conversation'});
const validIntent = new Set(['greeting','definition','risk','incident','workflow','readiness','clarify']);
const validKinds = new Set(['analysis','experience','workflow']);
function validAnswer(value, thread){
  return value && validIntent.has(value.intent) && value.repository === thread.repository && value.environment === thread.environment &&
    typeof value.text === 'string' && Array.isArray(value.evidence) && value.evidence.every(item => validKinds.has(item.kind) && ['id','title','status','provenance','detail','created_at'].every(key => typeof item[key] === 'string')) &&
    Array.isArray(value.checks) && value.checks.every(x => typeof x === 'string') && Array.isArray(value.suggestions) && value.suggestions.every(x => typeof x === 'string');
}
function Evidence({item, go}){
  return <details className="advisor-evidence">
    <summary><div><span className="evidence-kind">{item.kind}</span><strong>{item.title}</strong><small>{item.provenance}</small></div><span className={'evidence-status status-'+item.status}>{item.status.replaceAll('_',' ')}</span><ChevronDown size={16}/></summary>
    <p className="evidence-body">{item.detail}</p>
    <dl><dt>Record ID</dt><dd>{item.id}</dd><dt>Recorded</dt><dd>{new Date(item.created_at).toLocaleString()}</dd><dt>Environment</dt><dd>{item.environment || 'Not established'}</dd>{item.commit_sha&&<><dt>Commit</dt><dd>{item.commit_sha}</dd></>}</dl>
    {item.kind==='analysis'&&<button type="button" className="textbtn" onClick={()=>go('report', item.id)}>Open source analysis</button>}
    {item.kind==='workflow'&&<button type="button" className="textbtn" onClick={()=>go('workflows')}>Open workflow history</button>}
    {item.kind==='experience'&&<button type="button" className="textbtn" onClick={()=>go('memory')}>Open memory explorer</button>}
  </details>;
}
function Answer({answer, go, onRegenerate}){
  const [copied,setCopied]=useState(false),[copyError,setCopyError]=useState('');
  return <div className="advisor-answer">
    <p className="advisor-text">{answer.text}</p>
    {answer.intent==='readiness'&&answer.readiness&&<div className="advisor-readiness"><ShieldCheck size={18}/><strong>{answer.readiness==='review_required'?'Human review required':'Insufficient evidence'}</strong></div>}
    {answer.evidence.length>0&&<section className="advisor-evidence-list" aria-label="Recorded evidence">{answer.evidence.map(item=><Evidence key={item.kind+item.id} item={item} go={go}/>)}</section>}
    {answer.checks.length>0&&<div className="advisor-checks"><strong>Recorded verification checks</strong><ul>{answer.checks.map((check,i)=><li key={i}>{check}</li>)}</ul></div>}
    <div className="advisor-answer-actions"><button type="button" className="textbtn copy-answer" onClick={async()=>{try{await navigator.clipboard.writeText([answer.text,...answer.evidence.map(e=>e.title+' — '+e.id+'\n'+e.detail),...answer.checks].join('\n\n'));setCopied(true);setCopyError('')}catch{setCopyError('Clipboard unavailable. Select the response text to copy.')}}}>{copied?<Check size={14}/>:<Copy size={14}/>} {copied?'Copied':'Copy response'}</button>{onRegenerate&&<button type="button" className="textbtn" onClick={onRegenerate}><RotateCcw size={14}/> Regenerate response</button>}</div>
    {copyError&&<p role="status">{copyError}</p>}
  </div>;
}
export default function ReleaseAdvisor({api,status,go}){
  const repos=status?.repos||[];
  const [threads,setThreads]=useState(()=>[makeThread(repos[0]||'')]);
  const [active,setActive]=useState(()=>threads[0].id);
  const [draft,setDraft]=useState(''),[pending,setPending]=useState(false),[failure,setFailure]=useState(null);
  const bottom=useRef(null),input=useRef(null),mounted=useRef(true),inFlight=useRef(false);
  const thread=threads.find(t=>t.id===active)||threads[0];
  useEffect(()=>{mounted.current=true;return()=>{mounted.current=false}},[]);
  useEffect(()=>{bottom.current?.scrollIntoView({block:'nearest',behavior:'instant'})},[thread.messages.length,pending,failure]);
  function newThread(repository=thread.repository, environment=thread.environment){
    const next=makeThread(repository,environment);setThreads(t=>[next,...t].slice(0,15));setActive(next.id);setDraft('');setFailure(null);input.current?.focus();
  }
  async function send(question, retry=false, replace=false){
    const clean=question.trim();
    if(!clean||inFlight.current||!repos.includes(thread.repository))return;
    inFlight.current=true;setPending(true);setFailure(null);setDraft('');
    const id=thread.id, previous=thread.messages.filter(m=>m.role==='user').at(retry?-2:-1)?.text||'';
    if(!retry)setThreads(ts=>ts.map(t=>t.id===id?{...t,title:t.messages.length?t.title:clean.slice(0,48),messages:[...t.messages,{role:'user',text:clean}]}:t));
    try{
      const result=await api('/api/advisor',{repository:thread.repository,environment:thread.environment,question:clean,previous_question:previous});
      if(!validAnswer(result,thread))throw new Error('The server returned an invalid advisor response.');
      if(mounted.current)setThreads(ts=>ts.map(t=>t.id===id?{...t,messages:[...(replace?t.messages.slice(0,-1):t.messages),{role:'assistant',answer:result}]}:t));
    }catch(error){if(mounted.current)setFailure({question:clean,message:error.message,replace})}
    finally{inFlight.current=false;if(mounted.current){setPending(false);input.current?.focus()}}
  }
  const latest=thread.messages.at(-1)?.answer;
  return <>
    <div className="pagehead"><div><h1>Release Advisor</h1><p>Ask about recorded risk, operational experience and release checks.</p></div><button className="btn secondary" disabled={pending} onClick={()=>newThread()}><MessageSquarePlus size={17}/> New conversation</button></div>
    <div className="advisor-layout">
      <aside className="panel advisor-history" aria-label="Current visit conversations">
        <h2>Conversations</h2><p className="muted">In this visit only; not saved on the server.</p>
        <div className="advisor-thread-list">{threads.map(t=><button key={t.id} disabled={pending} aria-current={t.id===active?'true':undefined} onClick={()=>{setActive(t.id);setFailure(null);setDraft('')}}><strong>{t.title}</strong><small>{t.repository} · {t.environment}</small></button>)}</div>
      </aside>
      <section className="panel advisor-chat" aria-label="Release Advisor conversation">
        <div className="advisor-scope"><label>Repository<select value={thread.repository} disabled={pending} onChange={e=>newThread(e.target.value,thread.environment)}>{repos.map(repo=><option key={repo}>{repo}</option>)}</select></label><label>Environment<select value={thread.environment} disabled={pending} onChange={e=>newThread(thread.repository,e.target.value)}>{['staging','production','development','ci'].map(env=><option key={env}>{env}</option>)}</select></label></div>
        <div className="advisor-scope-caption"><ShieldCheck size={15}/> Evidence scoped to the selected repository. Recommendations require human review.</div>
        <div className="advisor-transcript" role="log" aria-live="polite" aria-relevant="additions">
          {!thread.messages.length&&<div className="advisor-welcome"><Bot size={30}/><h2>Investigate your release</h2><p>Answers use available backend records. No automatic release approval or deployment actions.</p><div className="advisor-prompts">{prompts.map(p=><button type="button" className="btn secondary" key={p} disabled={!repos.length} onClick={()=>send(p)}>{p}</button>)}</div></div>}
          {thread.messages.map((message,i)=><article className={'advisor-message '+message.role} key={i}><span className="message-label">{message.role==='user'?'You':'ShipGuard AI'}</span>{message.role==='user'?<p>{message.text}</p>:<Answer answer={message.answer} go={go} onRegenerate={i===thread.messages.length-1&&!pending&&!failure?()=>send(thread.messages[i-1]?.text||'',true,true):undefined}/>}</article>)}
          {pending&&<p className="advisor-pending" role="status">Checking scoped records…</p>}
          {failure&&<div className="advisor-failure" role="alert"><p>{failure.message}</p><button className="btn secondary" onClick={()=>send(failure.question,true,failure.replace)}><RotateCcw size={15}/> Retry question</button></div>}
          <div ref={bottom}/>
        </div>
        {latest?.suggestions.length>0&&!pending&&!failure&&<div className="advisor-prompts followups">{latest.suggestions.map(p=><button className="btn secondary" key={p} onClick={()=>send(p)}>{p}</button>)}</div>}
        <form className="advisor-composer" onSubmit={e=>{e.preventDefault();send(draft)}}>
          <label className="sr-only" htmlFor="advisor-message">Your question</label>
          <textarea id="advisor-message" ref={input} placeholder="Ask about this repository…" maxLength={2000} value={draft} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();if(!pending)send(draft)}}} disabled={pending||!repos.length}/>
          <button className="btn primary" type="submit" aria-label="Send question" disabled={pending||!draft.trim()||!repos.length}><ArrowUp size={20}/></button>
        </form>
        <p className="advisor-note">Advisory only. Enter to send; Shift+Enter for a new line.</p>
      </section>
    </div>
  </>;
}
