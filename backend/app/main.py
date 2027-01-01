from contextlib import asynccontextmanager
from pathlib import Path
import json,hmac,re,asyncio,uuid,time
from collections import defaultdict,deque
from typing import Literal
from fastapi import FastAPI,Depends,HTTPException,Request,BackgroundTasks,Header,Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select,desc,func,update
from sqlalchemy.exc import IntegrityError
from .config import Settings,ROOT
from .models import Database,Analysis,Experience,Run,Event,record
from .schemas import AnalyzeRequest,Feedback,ImportRequest,ReflectRequest,MemoryCorrection
from .engine import Engine
from .integrations import GitHub,IntegrationError
from .security import verify_signature,sanitize
from .demo import execute_demo,CASES
from .webhooks import event_details,process_event
from .advisor import AdvisorRequest,AdvisorResponse,advise
from .platform import register as register_platform

MAX_BODY=600_000

def make_app(settings=None,db=None,engine=None,github=None):
    settings=settings or Settings();settings.validate()
    db=db or Database(settings.database_url);engine=engine or Engine(db,settings);github=github or GitHub(settings)
    @asynccontextmanager
    async def lifespan(app):
        # Durable queue records survive a restart. Processing may be retried explicitly.
        with db.session() as s:
            s.execute(update(Event).where(Event.state=='processing').values(state='failed',error='Interrupted by restart; retry explicitly.'));s.commit()
        yield
    app=FastAPI(title='ShipGuard AI',version='1.0.0',description='Advisory deployment risk analysis and verified experience retention',lifespan=lifespan,docs_url='/docs' if settings.mode=='demo' else None,redoc_url=None,openapi_url='/openapi.json' if settings.mode=='demo' else None)
    if settings.cors:app.add_middleware(CORSMiddleware,allow_origins=list(settings.cors),allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type','X-ShipGuard-Request'],allow_credentials=True)
    attempts=defaultdict(deque)
    @app.middleware('http')
    async def guard(req,call_next):
        # Rate-limit auth failures and expensive AI/import/demo actions per client.
        key=(req.client.host if req.client else 'unknown',req.url.path)
        now=time.monotonic();q=attempts[key]
        while q and q[0]<now-60:q.popleft()
        expensive=req.method=='POST' and req.url.path.startswith(('/api/analyze','/api/advisor','/api/reflect','/api/dataset','/api/demo','/api/auth','/api/github/sync','/api/risk','/api/troubleshoot'))
        if expensive and len(q)>=20:
            return JSONResponse(status_code=429,content={'detail':'Too many requests. Wait a minute and retry.'},headers={'Retry-After':'60'})
        if expensive:q.append(now)
        res=await call_next(req)
        res.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'strict-origin-when-cross-origin','Permissions-Policy':'camera=(), geolocation=(), payment=()','Cache-Control':'no-store'})
        return res
    @app.exception_handler(IntegrationError)
    async def provider_error(req,exc):return JSONResponse(status_code=502,content={'detail':str(exc)})
    def authorize(authorization:str=Header(default='')):
        if settings.access_token:
            if not authorization:raise HTTPException(401,'Access token missing. Enter the operator token, or explore the public controlled demo from the home page.')
            if not hmac.compare_digest(authorization,'Bearer '+settings.access_token):raise HTTPException(401,'Access token invalid. Check the operator token and try again.')
    def repo_allowed(repo):
        if repo.lower() not in settings.authorized_repos:raise HTTPException(403,'Repository is not allowlisted. Set GITHUB_ALLOWED_REPOS.')
    def list_table(table,limit=100,repo=None):
        with db.session() as s:
            stmt=select(table).where(table.repository.in_(settings.authorized_repos)).order_by(desc(table.created_at)).limit(limit)
            if repo:stmt=stmt.where(table.repository==repo)
            return [record(r) for r in s.scalars(stmt).all()]
    auth=[Depends(authorize)]
    @app.get('/health')
    def health():return {'status':'ok','mode':settings.mode}
    @app.get('/api/public/demo')
    def public_demo():
        return {'controlled_demo':settings.controlled_demo,'execution_requires_operator_token':True,'cases':[{'id':k,'title':v['title'],'category':v['category']} for k,v in CASES.items()] if settings.controlled_demo else [],'note':'Public preview only. No production data, no fabricated metrics. Running a case requires the operator token.'}
    @app.get('/api/status',dependencies=auth)
    def status():
        path=ROOT/'data/historical_memory/cicd_train_candidates.csv'
        return {'mode':settings.mode,'advisory_only':True,'controlled_demo':settings.controlled_demo,'providers':{'hindsight':{'configured':bool(settings.hindsight_key),'active':False,'verification':'not tested in this status check'},'groq':{'configured':bool(settings.groq_key),'active':False,'model':settings.groq_model,'verification':'not tested in this status check'},'github_app':{'configured':bool(settings.github_app_id and settings.github_client_id and settings.github_private_key),'active':False,'verification':'not tested in this status check'},'vercel':{'configured':bool(settings.vercel_token),'active':False,'verification':'not tested in this status check'},'render':{'configured':bool(settings.render_token),'active':False,'verification':'not tested in this status check'},'github':{'configured':bool(settings.github_token and settings.webhook_secret),'active':False,'verification':'not tested in this status check'},'database':{'type':'sqlite' if settings.database_url.startswith('sqlite') else 'postgresql','active':True}},'repos':list(settings.authorized_repos),'dataset_available':path.exists() or Path(str(path)+'.gz').exists()}
    @app.get('/api/dashboard',dependencies=auth)
    def dashboard():
        with db.session() as s:
            analyses=s.scalars(select(Analysis).where(Analysis.repository.in_(settings.authorized_repos))).all();mem=s.scalars(select(Experience).where(Experience.repository.in_(settings.authorized_repos))).all();runs=s.scalars(select(Run).where(Run.repository.in_(settings.authorized_repos))).all()
            events=s.scalars(select(Event).where(Event.repository.in_(settings.authorized_repos))).all()
        counts={k:sum(a.result['risk']['level']==k for a in analyses) for k in ['critical','high','medium','low','unknown']}
        return {'counts':{'repositories':len(settings.authorized_repos),'analyses':len(analyses),'high_risk':counts['high']+counts['critical'],'memories':len(mem),'verified_experiences':sum(e.source in ('controlled_test','developer_confirmed') for e in mem),'synced_memories':sum(e.sync_status=='synced' for e in mem),'runs':len(runs),'passed':sum(r.status=='success' for r in runs),'failed':sum(r.status=='failure' for r in runs),'webhooks':len(events)},'risk_distribution':counts,'recent_analyses':list_table(Analysis,8),'recent_runs':list_table(Run,8),'recent_events':list_table(Event,8),'readiness':({'score':round(100*(0.6*(1-counts['high']-counts['critical'])/max(1,len(analyses))+0.4*(sum(r.status=='success' for r in runs)/max(1,len(runs))))),'basis':'60% analyses not high/critical + 40% successful recorded runs','analyses':len(analyses),'runs':len(runs)} if analyses and runs else {'score':None,'basis':'Insufficient recorded analyses and runs','analyses':len(analyses),'runs':len(runs)})}
    @app.get('/api/repositories',dependencies=auth)
    def repositories():
        with db.session() as s:
            result=[]
            for repo in settings.authorized_repos:
                def count(table,*filters):
                    return s.scalar(select(func.count()).select_from(table).where(table.repository==repo,*filters))
                result.append({'repository':repo,'controlled_demo':repo=='demo/releasemind','analyses':count(Analysis),'runs':count(Run),'failed_runs':count(Run,Run.status=='failure'),'memories':count(Experience),'synced_memories':count(Experience,Experience.sync_status=='synced'),'webhooks':count(Event)})
            return result
    @app.get('/api/analyses',dependencies=auth)
    def analyses(limit:int=Query(100,ge=1,le=250),repository:str|None=None):
        if repository:repo_allowed(repository)
        return list_table(Analysis,limit,repository)
    @app.post('/api/analyze',dependencies=auth)
    def analyze(req:AnalyzeRequest):repo_allowed(req.repository);return engine.analyze(req)
    @app.post('/api/analyze/compare',dependencies=auth)
    def compare(req:AnalyzeRequest):
        repo_allowed(req.repository)
        # Same sanitized input and configured reasoning provider for both arms.
        without=engine.analyze(req.model_copy(update={'use_memory':False}))
        with_memory=engine.analyze(req.model_copy(update={'use_memory':True}))
        return {'without_memory':without,'with_memory':with_memory,'note':'Paired advisory assessments, not measured prediction accuracy. Use labeled held-out outcomes for benchmarks.'}
    @app.get('/api/analyses/{id}',dependencies=auth)
    def get_analysis(id:str):
        with db.session() as s:
            a=s.get(Analysis,id)
            if not a:raise HTTPException(404,'Analysis not found')
            repo_allowed(a.repository)
            return record(a)
    @app.post('/api/analyses/{id}/feedback',dependencies=auth)
    def feedback(id:str,fb:Feedback):
        get_analysis(id)
        try:return engine.feedback(id,fb)
        except KeyError:raise HTTPException(404,'Analysis not found')
        except ValueError as e:raise HTTPException(422,str(e))
    @app.get('/api/memories',dependencies=auth)
    def memories(limit:int=Query(100,ge=1,le=500),repository:str|None=None):
        if repository:repo_allowed(repository)
        return list_table(Experience,limit,repository)
    @app.post('/api/memories/{id}/retry',dependencies=auth)
    def retry_memory(id:str):
        with db.session() as s:
            e=s.get(Experience,id)
            if not e:raise HTTPException(404,'Memory not found')
            repo_allowed(e.repository)
        try:return engine.sync(id)
        except KeyError:raise HTTPException(404,'Memory not found')
    @app.post('/api/memories/{id}/correct',dependencies=auth)
    def correct(id:str,req:MemoryCorrection):
        with db.session() as s:
            e=s.get(Experience,id)
            if not e:raise HTTPException(404,'Memory not found')
            repo_allowed(e.repository)
        try:return engine.correct_memory(id,req)
        except ValueError as e:raise HTTPException(422,str(e))
    @app.post('/api/reflect',dependencies=auth)
    def reflect(req:ReflectRequest):repo_allowed(req.repository);return engine.reflect(req.repository,req.environment,req.question)
    @app.post('/api/advisor',dependencies=auth,response_model=AdvisorResponse)
    def advisor(req:AdvisorRequest):
        repo_allowed(req.repository)
        return advise(db,req)
    @app.post('/api/dataset/import',dependencies=auth)
    def do_import(req:ImportRequest):
        repo_allowed(req.repository)
        if settings.mode=='live' and req.limit>50:raise HTTPException(422,'Import up to 50 per live request; inspect costs and provider throughput first.')
        return engine.import_candidates(req.repository,req.environment,req.limit)
    @app.get('/api/runs',dependencies=auth)
    def runs(limit:int=Query(100,ge=1,le=250),repository:str|None=None):
        if repository:repo_allowed(repository)
        return list_table(Run,limit,repository)
    @app.get('/api/events',dependencies=auth)
    def events():return list_table(Event,100)
    @app.post('/api/events/{id}/retry',dependencies=auth,status_code=202)
    def retry_event(id:str,bg:BackgroundTasks):
        with db.session() as s:
            e=s.get(Event,id)
            if not e:raise HTTPException(404,'Event not found')
            repo_allowed(e.repository)
            if e.state not in ('failed','queued'):raise HTTPException(409,'Event cannot be retried in its current state')
        bg.add_task(process_event,db,settings,github,engine,id);return {'accepted':True,'id':id}
    @app.get('/api/demo/cases',dependencies=auth)
    def cases():return [{'id':k,'title':v['title'],'category':v['category']} for k,v in CASES.items()] if settings.controlled_demo else []
    @app.post('/api/demo/{case}/{action}',dependencies=auth)
    def demo(case:str,action:Literal['baseline','learn','predict']):
        if not settings.controlled_demo or case not in CASES:raise HTTPException(404,'Controlled demo not available')
        return execute_demo(engine,case,action)
    @app.get('/api/benchmark',dependencies=auth)
    def benchmark():
        p=ROOT/'docs/benchmark_results.json'
        return json.loads(p.read_text()) if p.exists() else {'status':'not_run','message':'Run scripts/benchmark.py to produce actual local evaluation.'}
    @app.post('/api/v1/webhooks/github',status_code=202)
    @app.post('/api/v1/outcomes/ci',status_code=202)
    @app.post('/api/github/webhook',status_code=202)
    async def webhook(req:Request,bg:BackgroundTasks,x_hub_signature_256:str=Header(default=''),x_github_event:str=Header(default=''),x_github_delivery:str=Header(default='')):
        ci_only=req.url.path=='/api/v1/outcomes/ci'
        secret=settings.outcome_webhook_secret if ci_only else settings.webhook_secret
        if not secret or not settings.github_token:raise HTTPException(503,'Webhook credentials not configured')
        if ci_only and x_github_event not in ('workflow_run','deployment_status'):raise HTTPException(400,'Expected a workflow_run or deployment_status event')
        chunks=[];size=0
        async for chunk in req.stream():
            size+=len(chunk)
            if size>MAX_BODY:raise HTTPException(413,'Webhook too large')
            chunks.append(chunk)
        body=b''.join(chunks)
        if not verify_signature(secret,body,x_hub_signature_256):raise HTTPException(403,'Invalid webhook signature')
        if x_github_event=='ping':return {'accepted':True,'ping':True}
        if not re.fullmatch('[A-Za-z0-9-]{1,110}',x_github_delivery):raise HTTPException(400,'Invalid delivery ID')
        if ci_only:x_github_delivery='ci-'+x_github_delivery
        try:
            payload=json.loads(body)
            if not isinstance(payload,dict):raise ValueError()
            repo,d=event_details(x_github_event,payload)
        except (ValueError,TypeError,AttributeError):raise HTTPException(400,'Invalid event payload')
        if x_github_event not in ('installation','installation_repositories'):repo_allowed(repo)
        if d is None:return {'accepted':True,'ignored':True}
        with db.session() as s:
            try:s.add(Event(id=x_github_delivery,repository=repo,kind=x_github_event,state='queued',details=sanitize(d)));s.commit()
            except IntegrityError:s.rollback();return {'accepted':True,'duplicate':True}
        bg.add_task(process_event,db,settings,github,engine,x_github_delivery)
        return {'accepted':True,'delivery':x_github_delivery}
    register_platform(app,settings,db,authorize)
    # Optional same-origin built UI for local single-process preview. API routes come first.
    dist=ROOT/'frontend/dist'
    if dist.exists():
        app.mount('/assets',StaticFiles(directory=dist/'assets'),name='assets')
        @app.get('/')
        def index():return FileResponse(dist/'index.html')
    return app

app=make_app()

