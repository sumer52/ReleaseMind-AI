import React,{lazy,Suspense,useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import './styles.css';
import './workspace.css';
import './redesign.css';
import Landing from './Landing.jsx';
const Workspace=lazy(()=>import('./Workspace.jsx'));
const readPage=()=>location.hash.slice(1).split('/')[0]||'landing';
function Root(){
 const [page,setPage]=useState(readPage);
 useEffect(()=>{const change=()=>setPage(readPage());window.addEventListener('hashchange',change);return()=>window.removeEventListener('hashchange',change)},[]);
 useEffect(()=>{window.scrollTo({top:0,left:0,behavior:'instant'})},[page]);
 const go=(p)=>{location.hash=p;setPage(p)};
 if(page==='landing')return <Landing go={go} status={null}/>;
 return <Suspense fallback={<main className="workspace-loading" role="status">Opening engineering workspace…</main>}><Workspace/></Suspense>;
}
createRoot(document.getElementById('root')).render(<React.StrictMode><Root/></React.StrictMode>);
