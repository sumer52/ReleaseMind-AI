import React,{lazy,Suspense,useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import '@fontsource-variable/space-grotesk';
import './styles.css';
import './workspace.css';
import './landing.css';
import './motion.css';import './dashboard.css';
import Landing from './Landing.jsx';
const ConnectGitHub=lazy(()=>import('./ConnectGitHub.jsx'));
const Workspace=lazy(()=>import('./Workspace.jsx'));
const readPage=()=>location.hash.slice(1).split('/')[0]||'landing';
function Root(){
 const [page,setPage]=useState(readPage);
 useEffect(()=>{const change=()=>setPage(readPage());window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change)},[]);
 useEffect(()=>{if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;document.documentElement.classList.add('sg-reveal');const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('sg-in');io.unobserve(e.target)}}),{threshold:.12});const scan=()=>document.querySelectorAll('.landing-section .panel,.how-steps li,.pipe-node,.content .panel').forEach(el=>{if(!el.classList.contains('sg-in'))io.observe(el)});scan();const mo=new MutationObserver(scan);mo.observe(document.body,{childList:true,subtree:true});return()=>{io.disconnect();mo.disconnect()}},[page]);
 const go=(p)=>{location.hash=p;setPage(p)};
 if(page==='landing')return <Landing go={go} status={null}/>;
 if(page==='connect-github')return <main className="login"><div style={{width:'min(620px, 100%)'}}><button className="textbtn" onClick={()=>go('landing')}>← Back to ShipGuard AI</button><h1>GitHub connection</h1><Suspense fallback={<p role="status">Opening GitHub connection…</p>}><ConnectGitHub/></Suspense></div></main>;
 return <Suspense fallback={<main className="workspace-loading" role="status">Opening engineering workspace…</main>}><Workspace/></Suspense>;
}
createRoot(document.getElementById('root')).render(<React.StrictMode><Root/></React.StrictMode>);
