import gzip
import re,json,uuid,time,hashlib,csv
from pathlib import Path
from collections import Counter
from sqlalchemy import select,desc
from .models import Analysis,Experience,Run,record
from .schemas import AnalyzeRequest,Risk,Feedback
from .security import sanitize,sensitive_path,redact
from .integrations import Hindsight,Groq,IntegrationError
from .config import ROOT

RULES=[('runtime','Runtime or engine version changed',r'node-version|python-version|FROM (?:node|python):|"engines"'),('dependencies','Dependency manifest changed',r'package-lock\.json|requirements\.txt|poetry\.lock|pnpm-lock\.yaml|yarn\.lock'),('migration','Migration or schema change',r'migration|alembic|ALTER TABLE'),('health','Health/readiness route changed',r'healthcheck|health_check|readiness|healthz'),('workflow','Build/workflow configuration changed',r'\.github/workflows|Dockerfile|render\.yaml|vercel\.json'),('configuration','Environment configuration changed',r'environment variable|env_var|\bPORT\b|DATABASE_URL')]

def safe_context(req):
    data=req.model_dump()
    data['changes']=[{'path':c.path,'patch':'[sensitive file omitted]' if sensitive_path(c.path) else c.patch} for c in req.changes]
    return sanitize(data)

def static_checks(context):
    files=context['changes']; out=[]
    for cat,title,pattern in RULES:
        matches=[f['path'] for f in files if re.search(pattern,f['path']+' '+f['patch'],re.I)]
        if matches:out.append({'category':cat,'summary':title,'files':matches,'check':'Review the changed contract and run the relevant CI validation in a disposable environment.'})
    return out

def terms(s):
    return set(re.findall(r'[a-z0-9_/-]{3,}',s.lower()))-{'the','and','from','with','this','that','staging','releasemind','shipguard','repository','environment','configuration','change','changed','check','verify','demo','source','reported','verified','outcome'}

class Engine:
    def __init__(self,db,settings,hindsight=None,groq=None):
        self.db=db;self.settings=settings
        self.hindsight=hindsight or (Hindsight(settings) if settings.mode=='live' else None)
        self.groq=groq or (Groq(settings) if settings.mode=='live' else None)
    def local_recall(self,repo,env,query):
        tokens=terms(query);matches=[]
        with self.db.session() as s:
            # Bounded recall window: newest 500 experiences for this scope.
            records=s.scalars(select(Experience).where(Experience.repository==repo,Experience.environment==env).order_by(desc(Experience.created_at)).limit(500)).all()
        for e in records:
            c=e.content
            descriptor=' '.join(str(c.get(k,'')) for k in ['title','trigger','root_cause','category','affected_files'])
            common=tokens&terms(descriptor)
            if len(common)>=2:
                score=len(common)/max(1,len(tokens|terms(descriptor)))
                rank=score+(0.15 if e.source in ('controlled_test','developer_confirmed') else 0)
                matches.append((rank,{'id':e.id,'text':json.dumps(c,ensure_ascii=False),'source':e.source,'outcome':e.outcome,'category':e.category,'content':c,'matched_terms':sorted(common)}))
        return [x for _,x in sorted(matches,key=lambda x:x[0],reverse=True)[:5]]
    def analyze(self,req:AnalyzeRequest,store=True):
        start=time.perf_counter(); context=safe_context(req); checks=static_checks(context)
        query=f"{context['phase']} {context['title']} {context['notes']} "+' '.join(c['path']+' '+c['patch'][:1200] for c in context['changes'])
        if req.use_memory:
            evidence=self.hindsight.recall(req.repository,req.environment,query) if self.hindsight else self.local_recall(req.repository,req.environment,query)
        else:evidence=[]
        if self.groq:
            risk=self.groq.analyze(context,evidence,checks)
        else:
            risk=self.offline_risk(context,checks,evidence)
        payload={'risk':risk.model_dump(),'evidence':evidence,'static_checks':checks,'mode':self.settings.mode,'memory_provider':('hindsight' if self.hindsight else 'local_demo') if req.use_memory else 'disabled','reasoning_provider':'groq' if self.groq else 'local_rules','degraded':False if self.groq else True,'latency_ms':round((time.perf_counter()-start)*1000,2),'phase':req.phase,'advisory_only':True}
        if store:
            with self.db.session() as s:
                a=Analysis(id=str(uuid.uuid4()),repository=req.repository,environment=req.environment,commit_sha=req.commit_sha,phase=req.phase,title=redact(req.title),context=context,result=payload)
                s.add(a);s.commit();return record(a)
        return payload
    def offline_risk(self,context,checks,evidence):
        # This is intentionally deterministic, NOT a cloud LLM or Hindsight response.
        verified=[e for e in evidence if e['source'] in ('controlled_test','developer_confirmed') and e['outcome'] in ('resolved','failed_attempt')]
        if verified:
            e=verified[0]; c=e['content']; action=c.get('attempted_action') or c.get('resolution','Review prior resolution.')
            constraint=c.get('constraint')
            if constraint and e['outcome']=='resolved':
                for change in context['changes']:
                    for line in change['patch'].splitlines():
                        if line.startswith('+ '+constraint['field']+': '):
                            try: proposed=json.loads(line.split(': ',1)[1])
                            except ValueError: continue
                            if proposed==constraint['expected']:
                                return Risk(level='low',category=e['category'],summary='Proposed value matches the verified historical service contract.',affected_files=[change['path']],checks=['Run the controlled contract check before merging.'],recommendation='Current proposed value matches the previously verified correction. Verify the full build.',evidence_ids=[e['id']],evidence_quality='verified',limitation='Offline contract comparison; other risks may exist.')
            recommendation=(f"Historical {e['outcome'].replace('_',' ')} experience: {action}. " if e['outcome']=='resolved' else f'Previously unsuccessful action: {action}. Avoid repeating it until conditions change. ')+f"Verify against current environment: {c.get('verification','Run a controlled check before deploy.')}"
            return Risk(level='high',category=e['category'],summary=f"Similar verified historical incident: {c.get('root_cause','Review the recorded cause')}",affected_files=[x['path'] for x in context['changes']][:20],checks=['Validate the historical contract before merging.','Run the relevant isolated build or readiness test.'],recommendation=recommendation[:2000],evidence_ids=[e['id']],evidence_quality='verified',limitation='Similarity is not proof of a future failure. Offline rule-based analysis; no Hindsight/Groq API call.')
        if checks:
            c=checks[0]
            return Risk(level='medium',category=c['category'],summary=c['summary']+'; outcome is not yet known.',affected_files=c['files'],checks=[x['summary']+': '+x['check'] for x in checks][:10],recommendation='Run build and environment-specific checks; confirm configuration against repository contracts.',evidence_ids=[e['id'] for e in evidence],evidence_quality='historical' if evidence else 'limited',limitation='Offline static checks; source-reported labels are not verified fixes.')
        return Risk(level='unknown',category='unclassified',summary='No sufficient evidence to assess this change.',affected_files=[x['path'] for x in context['changes']][:20],checks=['Review the diff, build logs where applicable and environment contract.'],recommendation='Run a controlled pre-deployment validation; obtain repository-specific evidence.',evidence_ids=[e['id'] for e in evidence],evidence_quality='historical' if evidence else 'none',limitation='Offline analysis does not establish absence of risk.')
    def sync(self,exp_id):
        with self.db.session() as s:
            e=s.get(Experience,exp_id)
            if not e:raise KeyError(exp_id)
            if not self.hindsight:return record(e)
            try:
                self.hindsight.retain(e.repository,e.environment,e.id,{**{k:v for k,v in e.content.items() if k!='correction_history'},'record_id':e.id,'source':e.source,'outcome':e.outcome,'repository':e.repository,'environment':e.environment})
                e.sync_status='synced';e.sync_error=''
            except IntegrationError as ex:e.sync_status='failed';e.sync_error=str(ex)[:200]
            s.commit();return record(e)
    def save_experience(self,id,repo,env,analysis_id,source,category,outcome,content):
        with self.db.session() as s:
            old=s.get(Experience,id)
            if old: return self.sync(id) if old.sync_status=='failed' else record(old)
            e=Experience(id=id,repository=repo,environment=env,analysis_id=analysis_id,source=source,category=category,outcome=outcome,content=sanitize(content),sync_status='pending' if self.hindsight else 'local')
            s.add(e);s.commit();result=record(e)
        return self.sync(id) if self.hindsight else result
    def feedback(self,analysis_id,fb:Feedback):
        with self.db.session() as s:
            a=s.get(Analysis,analysis_id)
            if not a:raise KeyError(analysis_id)
            d=record(a)
            observed=None
            if fb.observed_run_id:
                r=s.get(Run,fb.observed_run_id)
                if not r or r.repository!=a.repository:raise ValueError('Select an existing workflow run from the same repository')
                accepted={'resolved':'success','failed_attempt':'failure','no_issue':'success'}
                if r.status!=accepted[fb.outcome]:raise ValueError('The selected run status does not support this reported outcome')
                observed={'id':r.id,'commit_sha':r.commit_sha,'status':r.status,'source':r.source,'url':r.url}
        risk=d['result']['risk'];content={**fb.model_dump(),'title':d['title'],'trigger':d['context']['notes']+' '+(' '.join(c['path']+' '+c['patch'][:600] for c in d['context']['changes']))[:5000],'category':risk['category'],'affected_files':risk['affected_files'],'verification_type':'developer_attested'}
        if observed:content.update({'observed_run':observed,'verification_type':'developer_attested_with_observed_run'})
        id='feedback-'+hashlib.sha256(json.dumps([analysis_id,content],sort_keys=True).encode()).hexdigest()[:40]
        return self.save_experience(id,d['repository'],d['environment'],analysis_id,'developer_confirmed',risk['category'],fb.outcome,content)
    def correct_memory(self,id,correction):
        with self.db.session() as s:
            e=s.get(Experience,id)
            if not e:raise KeyError(id)
            if e.source not in ('controlled_test','developer_confirmed'):raise ValueError('Only verified experience records can be corrected; review source datasets separately.')
            current=e.content.copy();history=list(current.pop('correction_history',[]))
            history.append({'root_cause':current.get('root_cause'),'attempted_action':current.get('attempted_action'),'verification':current.get('verification'),'outcome':e.outcome})
            current.pop('constraint',None) # corrected contract must be verified afresh
            current.update(sanitize(correction.model_dump()));current['correction_history']=history[-10:];current['verification_type']='developer_attested_correction'
            e.content=current;e.outcome=correction.outcome;e.source='developer_confirmed';e.sync_status='pending' if self.hindsight else 'local';e.sync_error='';s.commit();result=record(e)
        return self.sync(id) if self.hindsight else result
    def reflect(self,repo,env,q):
        if self.hindsight:return {'provider':'hindsight','text':self.hindsight.reflect(repo,env,q)}
        with self.db.session() as s:
            pairs=s.execute(select(Experience.category,Experience.source).where(Experience.repository==repo,Experience.environment==env)).all()
        counts=Counter(cat for cat,_ in pairs); verified=sum(src in ('developer_confirmed','controlled_test') for _,src in pairs)
        return {'provider':'local_demo','text':f'{len(pairs)} stored experiences; {verified} developer-confirmed or controlled-test records. '+('; '.join(f'{k}: {v}' for k,v in counts.most_common(6)) or 'No history yet.')+' Review repeated categories against real CI outcomes; frequency is not causality.'}
    def import_candidates(self,repo,env,limit):
        path=ROOT/'data/historical_memory/cicd_train_candidates.csv'
        seen=set(); selected=[]
        with (path.open(encoding='utf-8-sig',newline='') if path.exists() else gzip.open(str(path)+'.gz','rt',encoding='utf-8-sig',newline='')) as f:
            rows=list(csv.DictReader(f))
        # Round-robin categories to avoid importing only a single repeated type.
        groups={}
        for r in rows:
            if r.get('split')!='train':continue
            groups.setdefault(r.get('component','unknown'),[]).append(r)
        while len(selected)<limit and any(groups.values()):
            for group in groups.values():
                if len(selected)>=limit:break
                if group:selected.append(group.pop(0))
        result=[]
        for r in selected:
            id='dataset-'+hashlib.sha256((repo+'|'+env+'|'+r['id']).encode()).hexdigest()[:40]
            c={'title':r['error_message'][:500],'trigger':r['error_message'],'root_cause':r['root_cause'],'category':r['category'],'component':r['component'],'source_label':r['remediation_success'],'pipeline_stage':r['pipeline_stage'],'resolution':r['fix_command'],'verification':r['verification_command'],'source_id':r['id'],'source_url':'https://github.com/riaansendhav-cmd/cicd-selfhealing-dataset','verification_type':'source_reported_unverified','license':'CC BY 4.0','label_note':'Do not execute commands; review source labels in isolation.'}
            result.append(self.save_experience(id,repo,env,'','dataset_source_reported',r['category'][:80],'source_reported',c))
        return {'selected':len(result),'synced':sum(x['sync_status']=='synced' for x in result),'failed':sum(x['sync_status']=='failed' for x in result),'local':sum(x['sync_status']=='local' for x in result),'note':'Source-reported, not independently verified. No evaluation rows retained.'}
