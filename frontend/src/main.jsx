import React,{lazy,Suspense,useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import '@fontsource-variable/space-grotesk';
import './styles.css';
import './workspace.css';
import './landing.css';
import './motion.css';import './dashboard.css';import './lookgood.css';
import Landing from './Landing.jsx';
const Workspace=lazy(()=>import('./Workspace.jsx'));
const PAGES=new Set(['landing','login','overview','workflows','analyze','memory','advisor','repositories','repository','lab','benchmark','settings','report']);
const TITLES={landing:'ShipGuard AI — Ship smarter. Release safer.',login:'Workspace access · ShipGuard AI',overview:'Dashboard · ShipGuard AI',workflows:'Deployments · ShipGuard AI',analyze:'Risk analyzer · ShipGuard AI',memory:'Memory · ShipGuard AI',advisor:'Release Advisor · ShipGuard AI',repositories:'Repositories · ShipGuard AI',repository:'Repository · ShipGuard AI',lab:'Learning Lab · ShipGuard AI',benchmark:'Benchmarks · ShipGuard AI',settings:'Settings · ShipGuard AI',report:'Analysis report · ShipGuard AI'};
const readPage=()=>location.hash.slice(1).split('/')[0]||'landing';
function Root(){
 const [page,setPage]=useState(readPage);
 useEffect(()=>{document.title=TITLES[page]||'Page not found · ShipGuard AI'},[page]);
 useEffect(()=>{const change=()=>setPage(readPage());window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change)},[]);
 useEffect(()=>{if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;document.documentElement.classList.add('sg-reveal');const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('sg-in');io.unobserve(e.target)}}),{threshold:.12});const scan=()=>document.querySelectorAll('.landing-section .panel,.how-steps li,.pipe-node,.content .panel').forEach(el=>{if(!el.classList.contains('sg-in'))io.observe(el)});scan();const mo=new MutationObserver(scan);mo.observe(document.body,{childList:true,subtree:true});return()=>{io.disconnect();mo.disconnect()}},[page]);
 const go=(p)=>{location.hash=p;setPage(p)};
 if(page==='landing')return <Landing go={go} status={null}/>;
 if(!PAGES.has(page))return <main className="notfound"><p className="notfound-code">404</p><h1>That page does not exist</h1><p>The link may be old or mistyped. Nothing was changed.</p><div className="resultline"><button className="btn primary" onClick={()=>go('landing')}>Go to home</button><button className="btn secondary" onClick={()=>go('overview')}>Open dashboard</button></div></main>;
 return <Suspense fallback={<main className="workspace-loading" role="status">Opening engineering workspace…</main>}><Workspace/></Suspense>;
}
createRoot(document.getElementById('root')).render(<React.StrictMode><Root/></React.StrictMode>);
