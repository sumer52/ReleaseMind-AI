import React, {useState} from 'react';
import {Activity, AlertTriangle, ArrowDown, ArrowRight, BrainCircuit, CheckCircle2, ChevronRight, CircleDot, Database, FileCode2, GitBranch, GitCommitHorizontal, GitPullRequest, Github, LockKeyhole, Menu, MessageSquare, ScanLine, ShieldCheck, X} from 'lucide-react';
import brandMark from './assets/shipguard.svg';

const steps = [
 ['GitHub change','Commit or PR',GitCommitHorizontal,'Start from a scoped change. Only authorized repositories are available to the workspace.'],
 ['Risk analysis','Inspect changes',ScanLine,'Identify potential configuration, dependency and deployment risks using change context.'],
 ['Memory recall','Retrieve experience',BrainCircuit,'Compare relevant recorded incidents and verified resolutions. No evidence is invented.'],
 ['AI reasoning','Evaluate evidence',Activity,'Review recommendations with context, sources and limitations.'],
 ['Verify outcome','CI + human approval',CheckCircle2,'Check observed workflow outcomes and have a developer confirm what actually happened.'],
 ['Retain experience','Verified learning',Database,'Record the confirmed result for future release analysis; no automatic deployment is executed.']
];
export function Pipeline({status,compact=false}) {
 const [selected,setSelected] = useState(0);
 const mode = !status ? 'Architecture illustration' : status.mode === 'live' ? 'Cloud adapters configured' : 'Local demo';
 const SelectedIcon=steps[selected][2];
 return <div className={'sg-flow'+(compact?' compact':'')}>
   <div className="sg-flow-rail" aria-label="Release intelligence workflow">
     {steps.map(([title,desc,Icon],i)=><React.Fragment key={title}>
       {i>0&&<span className={'sg-flow-link '+(i<=selected?'is-traced':'')} aria-hidden="true"><ChevronRight size={16}/></span>}
       <button type="button" className={'sg-flow-node '+(selected===i?'is-selected':'')} aria-pressed={selected===i} onClick={()=>setSelected(i)}>
         <span className="sg-node-head"><Icon size={23} aria-hidden="true"/><span>0{i+1}</span></span>
         <b>{title}</b><small>{desc}</small>
       </button>
     </React.Fragment>)}
   </div>
   <div className="sg-flow-detail" aria-live="polite"><SelectedIcon size={25} aria-hidden="true"/><div><strong>{steps[selected][0]}</strong><p>{steps[selected][3]}</p></div><span className="sg-meta">{mode}</span></div>
 </div>
}
const examples=[
 {label:'Configuration',file:'service.config',commit:'Update deployment port',risk:'Review required',riskTone:'warning',change:'PORT configuration changed',history:'Illustrative prior port mismatch',recommend:'Verify configured port against the service contract.',check:'Contract check required'},
 {label:'Dependency',file:'requirements.txt',commit:'Update runtime requirements',risk:'Review required',riskTone:'warning',change:'Dependency version changed',history:'Illustrative incompatible package update',recommend:'Run dependency checks and the integration suite.',check:'Integration check required'},
 {label:'Verification',file:'service-contract.json',commit:'Retain verified outcome',risk:'Human review',riskTone:'neutral',change:'Contract verification requested',history:'Illustrative developer-confirmed outcome',recommend:'Review observed CI results before retaining experience.',check:'Evidence required'}
];
function DemoPreview(){
 const [choice,setChoice]=useState(0);
 const example=examples[choice];
 return <section className="sg-demo" aria-label="Interactive sample release analysis">
  <div className="sg-demo-bar"><div><span className="sg-demo-dots" aria-hidden="true"><i/><i/><i/></span><span>Release intelligence preview</span></div><span className="sg-demo-badge">Illustrative demo</span></div>
  <div className="sg-demo-body">
    <div className="sg-repo"><span className="sg-repo-icon"><Github size={23}/></span><div><strong>example/service</strong><small><GitBranch size={13}/> change review · staging</small></div><span className="sg-chip"><LockKeyhole size={12}/> Sample</span></div>
    <div className="sg-demo-options" aria-label="Select illustrative scenario">{examples.map((e,i)=><button type="button" key={e.label} aria-pressed={choice===i} onClick={()=>setChoice(i)}>{e.label}</button>)}</div>
    <div className="sg-case" aria-live="polite">
      <div className="sg-case-top"><div><span className="sg-mono"><GitPullRequest size={14}/> Change context</span><h2>{example.commit}</h2><small className="sg-mono">{example.file}</small></div><span className={'sg-risk '+example.riskTone}><AlertTriangle size={14}/>{example.risk}</span></div>
      <div className="sg-evidence-row"><FileCode2 size={19}/><div><span>Detected change</span><b>{example.change}</b></div></div>
      <div className="sg-evidence-row"><BrainCircuit size={19}/><div><span>Historical memory</span><b>{example.history}</b></div></div>
      <div className="sg-evidence-row sg-recommend"><ShieldCheck size={19}/><div><span>Recommended action</span><b>{example.recommend}</b></div></div>
      <div className="sg-demo-checks"><div><CircleDot size={15}/><span>CI / CD</span><b>{example.check}</b></div><div><LockKeyhole size={15}/><span>Approval</span><b>Not granted</b></div></div>
    </div>
    <p className="sg-demo-caption">Interactive example only. No repository, risk score or live deployment status is queried here.</p>
  </div>
 </section>
}
const features=[
 [ScanLine,'Review risk before release','Scope an analysis to an authorized repository and review risks, recommendations and verification checks.','analyze','Risk Analyzer'],
 [BrainCircuit,'Remember what resolved an incident','Find related operational experience and inspect its recorded source and outcome.','memory','Memory Explorer'],
 [GitBranch,'Track actual outcomes','Inspect recorded workflow results. Link a developer-confirmed resolution to a verified outcome.','workflows','Deployment history'],
 [MessageSquare,'Ask the Release Advisor','Ask questions scoped to a repository and environment, with recorded evidence and explicit limitations.','advisor','Release Advisor'],
 [Github,'Connect repository context','Manage allowed repositories and inspect the server configuration. Connection depends on verified API access.','repositories','Repositories'],
 [ShieldCheck,'Keep humans in control','Review available checks and retain confirmed experience. ShipGuard never automatically approves a deployment.','lab','Learning Lab']
];
export default function Landing({go,status}){
 const [menu,setMenu]=useState(false);
 const jump=(id)=>{setMenu(false);document.getElementById(id)?.scrollIntoView({block:'start',behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})};
 return <div className="landing sg-v2">
  <a className="skip-link" href="#sg-product" onClick={e=>{e.preventDefault();document.getElementById('sg-product')?.focus()}}>Skip to content</a>
  <header className="sg-top">
    <button type="button" className="brand sg-brand" onClick={()=>jump('sg-product')}><img className="brandmark" src={brandMark} width="40" height="40" alt=""/><span>ShipGuard AI<small>Deployment intelligence</small></span></button>
    <nav className={'sg-nav '+(menu?'open':'')} aria-label="Product navigation" id="product-nav">
      <button onClick={()=>jump('sg-product')}>Product</button><button onClick={()=>jump('sg-workflow')}>How it works</button><button onClick={()=>jump('sg-features')}>Features</button>
      <button onClick={()=>{setMenu(false);go('repositories')}}>GitHub integration</button>
      <button onClick={()=>{setMenu(false);go('overview')}}>Dashboard</button>
    </nav>
    <div className="sg-nav-actions"><button className="btn secondary" onClick={()=>go('login')}>Workspace access <LockKeyhole size={15}/></button>
      <button className="sg-menu iconbtn" onClick={()=>setMenu(!menu)} aria-label={menu?'Close product navigation':'Open product navigation'} aria-expanded={menu} aria-controls="product-nav">{menu?<X size={20}/>:<Menu size={20}/>}</button>
    </div>
  </header>
  <main className="sg-home">
    <section id="sg-product" tabIndex={-1} className="sg-hero">
      <div className="sg-hero-copy"><div className="sg-eyebrow"><span className="sg-indicator"/> Release intelligence for engineering teams</div>
        <h1>Ship smarter.<br/>Release safer.</h1>
        <p>Bring repository changes, operational memory and observed CI/CD outcomes together into one evidence-driven release workflow.</p>
        <div className="sg-hero-cta"><button className="btn primary" onClick={()=>go('overview')}>Open Dashboard <ArrowRight size={18}/></button><button className="btn secondary" onClick={()=>go('advisor')}><MessageSquare size={17}/> Explore Release Advisor</button></div>
        <div className="sg-proof"><ShieldCheck size={17}/><span>Advisory intelligence. Human-approved outcomes. No automatic deployment.</span></div>
        <button className="sg-scroll" onClick={()=>jump('sg-workflow')}>See the workflow <ArrowDown size={16}/></button>
      </div>
      <DemoPreview/>
    </section>
    <section className="sg-workflow" id="sg-workflow">
      <div className="sg-section-heading"><div><span className="sg-section-number">01 / Workflow</span><h2>From change to verified experience.</h2></div><p>Follow each step of the architecture. This diagram explains the workflow, not current telemetry.</p></div>
      <Pipeline status={status}/>
    </section>
    <section className="sg-features" id="sg-features">
      <div className="sg-section-heading"><div><span className="sg-section-number">02 / Workspace</span><h2>Engineered around evidence.</h2></div><p>Explore the actual workspace tools built to support a careful release review.</p></div>
      <div className="sg-feature-grid">{features.map(([Icon,title,desc,route,label])=><article className="sg-feature" key={route}><Icon size={25}/><h3>{title}</h3><p>{desc}</p><button type="button" className="sg-textlink" onClick={()=>go(route)}>{label}<ArrowRight size={15}/></button></article>)}</div>
    </section>
    <section className="sg-end"><div><span className="sg-section-number">Ready to investigate?</span><h2>Start with a repository change.</h2><p>Enter your workspace to inspect recorded risks and outcomes.</p></div><button className="btn primary" onClick={()=>go('login')}>Workspace access <ArrowRight size={17}/></button></section>
  </main>
  <footer className="sg-footer"><span><img src={brandMark} alt="" width="26" height="26"/> ShipGuard AI</span><span>Advisory only · Human-approved outcomes</span><a href="https://github.com/sumer52/ReleaseMind-AI" target="_blank" rel="noreferrer"><Github size={17}/> GitHub repository</a></footer>
 </div>
}
