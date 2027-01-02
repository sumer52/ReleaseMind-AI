import React,{useEffect,useState} from 'react';
import {GitCommitHorizontal,ScanLine,BrainCircuit,Activity,CheckCircle2,Database,ChevronRight,ArrowRight,MessageSquare,GitBranch,ShieldCheck,GitPullRequest,CircleAlert,History,LockKeyhole,Gauge,FileSearch,Workflow} from 'lucide-react';
import brandMark from './assets/shipguard.svg';
function Card({children,className=''}){return <section className={'panel '+className}>{children}</section>}
function Button({children,onClick,disabled,secondary=false,type='button'}){return <button type={type} disabled={disabled} onClick={onClick} className={'btn '+(secondary?'secondary':'primary')}>{children}</button>}
export function Pipeline({status,compact=false}){
 const steps=[['GitHub change','Commit / PR',GitCommitHorizontal],['Risk analysis','Inspect changes',ScanLine],['Memory recall',!status?'Mode not verified':status.mode==='live'?'Hindsight configured':'Local demo',BrainCircuit],['Reasoning',!status?'Mode not verified':status.mode==='live'?'Groq configured':'Local rules',Activity],['Verify outcome','CI + human approval',CheckCircle2],['Retain','Verified experience',Database]];
 return <div className={'stitch-pipeline'+(compact?' compact':'')} tabIndex={0} role="region" aria-label="Release pipeline steps">{steps.map(([title,desc,I],i)=><React.Fragment key={title}>{i>0&&<span className="pipe-connector" aria-hidden="true"><ChevronRight size={15}/></span>}<div className="pipe-node"><I size={23}/><b>{title}</b><small>{desc}</small></div></React.Fragment>)}</div>
}
function DashboardPreview(){
 return <div className="hero-preview" role="img" aria-label="Preview of the ShipGuard dashboard with empty states: no data is shown until a repository is connected">
  <div className="preview-bar"><span className="preview-dots" aria-hidden="true"><i/><i/><i/></span><span className="preview-url">shipguard · release workspace</span><span className="preview-live"><i/>Preview</span></div>
  <div className="preview-body">
   <aside className="preview-side" aria-hidden="true">
    <div className="preview-brand"><img src={brandMark} alt="" width="26" height="26"/><b>ShipGuard<span> AI</span></b></div>
    {['Overview','Analyses','Memory','Advisor','Settings'].map((x,i)=><span key={x} className={'preview-nav'+(i===0?' active':'')}>{x}</span>)}
    <div className="preview-mode"><i/>Human-approved outcomes</div>
   </aside>
   <div className="preview-main">
    <div className="preview-head"><div><small>Release readiness</small><b>Evidence before you ship</b></div><span className="preview-badge"><ShieldCheck size={14}/>Advisory</span></div>
    <div className="preview-grid">
     <div className="preview-card wide">
      <div className="preview-card-head"><span><GitPullRequest size={15}/>Latest change</span><em>Awaiting analysis</em></div>
      <div className="preview-skeleton" aria-hidden="true"><i className="w70"/><i className="w45"/><i className="w55"/></div>
      <p>Connect a repository change to see risk evidence here. Nothing is shown until real data exists.</p>
     </div>
     <div className="preview-card"><span className="preview-icon amber"><CircleAlert size={17}/></span><b>Risk alerts</b><p>Empty until an analysis records a finding.</p></div>
     <div className="preview-card"><span className="preview-icon green"><CheckCircle2 size={17}/></span><b>Verified outcomes</b><p>CI results and human-confirmed fixes only.</p></div>
     <div className="preview-card"><span className="preview-icon blue"><History size={17}/></span><b>Failure memory</b><p>Past incidents recalled with their resolution.</p></div>
     <div className="preview-card"><span className="preview-icon violet"><Gauge size={17}/></span><b>Readiness score</b><p>Calculated from recorded analyses — never invented.</p></div>
    </div>
   </div>
  </div>
  <p className="preview-note">Interface preview with empty states — no sample metrics, no fabricated data.</p>
 </div>
}
const FEATURES=[
 [BrainCircuit,'Failure memory','Recall previous incidents and developer-confirmed resolutions before the same mistake ships twice.'],
 [ScanLine,'Deployment risk assessment','Review proposed changes with relevant evidence, severity and explicit limitations.'],
 [GitBranch,'CI/CD outcome verification','Record observed workflow status and link human-verified fixes to the change that caused them.'],
 [FileSearch,'Evidence-first findings','Every finding points at changed files. Speculation is labelled as suggestion, never as root cause.'],
 [Workflow,'Release checklist','Validate a release step by step, with rollback guidance only where the backend supports it.'],
 [LockKeyhole,'Operator-controlled','Execution stays behind workspace access. The public preview shows cases, never secrets.'],
];
export default function Landing({go,status}){
 const [scrolled,setScrolled]=useState(false);
 useEffect(()=>{const on=()=>setScrolled(window.scrollY>24);on();window.addEventListener('scroll',on,{passive:true});return()=>window.removeEventListener('scroll',on)},[]);
 return <div className="landing"><a className="skip-link" href="#landing-main" onClick={e=>{e.preventDefault();document.getElementById('landing-main')?.focus()}}>Skip to content</a>
  <header className={"landing-header"+(scrolled?" scrolled":"")}>
   <button className="brand landing-brand" onClick={()=>go('landing')}><img className="brandmark" src={brandMark} width="40" height="40" alt=""/><div>ShipGuard<span> AI</span><small>Deployment intelligence</small></div></button>
   <nav className="landing-nav" aria-label="On this page">{[['features','Features'],['pipeline','Pipeline'],['how','How it works']].map(([id,label])=><button key={id} type="button" onClick={()=>document.getElementById(id)?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'})}>{label}</button>)}</nav>
   <div className="landing-actions"><Button secondary onClick={()=>go('login')}>Workspace access</Button><Button onClick={()=>go('overview')}>Open dashboard <ArrowRight size={17}/></Button></div>
  </header>
  <main className="landing-main" id="landing-main" tabIndex={-1}>
   <section className="landing-hero">
    <div className="hero-copy">
     <div className="hero-kicker"><BrainCircuit size={17}/> Deployment intelligence for engineering teams</div>
     <h1>Ship smarter.<br/><span>Release safer.</span></h1>
     <p>Connect code changes, operational memory and verified CI/CD outcomes to identify repeat risks before your next release.</p>
     <div className="resultline"><Button onClick={()=>go('overview')}>Open dashboard <ArrowRight size={18}/></Button><Button secondary onClick={()=>go('advisor')}>Open Release Advisor <MessageSquare size={18}/></Button></div>
     <ul className="hero-points">
      <li><CheckCircle2 size={16}/>Evidence-linked risk findings</li>
      <li><CheckCircle2 size={16}/>Memory of verified failures</li>
      <li><CheckCircle2 size={16}/>Human approval before action</li>
     </ul>
    </div>
    <DashboardPreview/>
   </section>
   <section id="features" className="landing-section">
    <div className="section-head"><small>What it does</small><h2>Deployment intelligence, not another dashboard of guesses</h2><p>Every surface is backed by recorded analyses and verified outcomes. When data does not exist yet, ShipGuard shows an honest empty state.</p></div>
    <div className="landing-features">{FEATURES.map(([I,t,d])=><Card key={t}><div className="metric-icon"><I size={21}/></div><h3>{t}</h3><p>{d}</p></Card>)}</div>
   </section>
   <Card className="landing-pipeline">
    <div id="pipeline" className="panelhead"><div><h2>How a change is checked</h2><p>Architecture overview — not live telemetry.</p></div><BrainCircuit size={20}/></div>
    <Pipeline status={status}/>
   </Card>
   <section id="how" className="landing-section how">
    <div className="section-head"><small>How it works</small><h2>From change to verified outcome</h2></div>
    <ol className="how-steps">
     <li><b>01</b><h3>Submit a change</h3><p>A commit or pull request enters the workspace for inspection.</p></li>
     <li><b>02</b><h3>Recall and reason</h3><p>Failure memory and reasoning surface repeat risks with evidence.</p></li>
     <li><b>03</b><h3>Verify, then retain</h3><p>CI outcome and human approval decide what becomes memory.</p></li>
    </ol>
   </section>
   <section className="landing-cta">
    <div><h2>Ready to release with evidence?</h2><p>Open the dashboard to explore the workspace, or ask the Release Advisor about a deployment.</p></div>
    <div className="resultline"><Button onClick={()=>go('overview')}>Open dashboard <ArrowRight size={18}/></Button><Button secondary onClick={()=>go('advisor')}>Release Advisor <MessageSquare size={18}/></Button></div>
   </section>
  </main>
  <footer><span>ShipGuard AI · Advisory only · A human approves every action</span><nav aria-label="Footer"><button type="button" className="textbtn" onClick={()=>go('overview')}>Dashboard</button><button type="button" className="textbtn" onClick={()=>go('advisor')}>Release Advisor</button><button type="button" className="textbtn" onClick={()=>go('login')}>Workspace access</button></nav></footer>
 </div>
}
