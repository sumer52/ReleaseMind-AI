import React,{lazy,Suspense,useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import '@fontsource-variable/space-grotesk';
import './styles.css';
import './workspace.css';
import './landing.css';
import './motion.css';
import Landing from './Landing.jsx';
const Workspace=lazy(()=>import('./Workspace.jsx'));
const readPage=()=>location.hash.slice(1).split('/')[0]||'landing';
function Root(){
 const [page,setPage]=useState(readPage);
 useEffect(()=>{const change=()=>setPage(readPage());window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change)},[]);
 const go=(p)=>{location.hash=p;setPage(p)};
 if(page==='landing')return <Landing go={go} status={null}/>;
 return <Suspense fallback={<main className="workspace-loading" role="status">Opening engineering workspace…</main>}><Workspace/></Suspense>;
}
createRoot(document.getElementById('root')).render(<React.StrictMode><Root/></React.StrictMode>);
