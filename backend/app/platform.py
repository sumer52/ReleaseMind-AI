"""Platform endpoints: GitHub App onboarding, deployments, intelligence.
Registered from main.make_app. Operator token = owner; OAuth session = user
with repository isolation (only own connected repos)."""
import json,hmac,uuid,time
import httpx
from fastapi import Depends,HTTPException,Request,Header
from fastapi.responses import RedirectResponse,JSONResponse
from pydantic import Field
from sqlalchemy import select,desc
from .schemas import Strict,Change
from .models import User,Installation,ConnectedRepo,Deployment,AuditLog,Run,Analysis,record
from .github_app import GitHubApp,sign_state,verify_state,session_token,read_session
from .intelligence import assess_risk,readiness,rollback_recommendation,metrics,troubleshoot
from .security import verify_signature,sanitize
from .integrations import IntegrationError,safe_request

class RiskRequest(Strict):
    repository:str=Field(default='',max_length=250);changes:list[Change]=Field(default_factory=list,max_length=30)
    notes:str=Field(default='',max_length=8000);test_output:str=Field(default='',max_length=20000)
class ReadinessRequest(Strict):
    build:bool|None=None;tests:bool|None=None;dependencies:bool|None=None;security:bool|None=None
    config:bool|None=None;migration:bool|None=None;critical_issues_clear:bool|None=None;deployment_history_ok:bool|None=None
class TroubleshootRequest(Strict):
    repository:str=Field(default='',max_length=250);log_text:str=Field(min_length=1,max_length=50000)
class ApproveRequest(Strict):
    repository:str=Field(max_length=250);action:str=Field(max_length=60);confirmed:bool

def register(app,settings,db,authorize):
    gh=GitHubApp(settings)
    def audit(actor,action,detail=None):
        with db.session() as s:s.add(AuditLog(id=str(uuid.uuid4()),actor=actor,action=action,detail=sanitize(detail or {})));s.commit()
    def current_user(req:Request):
        if not settings.session_secret:return None
        return read_session(settings.session_secret,req.cookies.get('sg_session',''))
    def require_user(req:Request):
        u=current_user(req)
        if not u:raise HTTPException(401,'Sign in with GitHub first.')
        return u
    def user_repos(uid):
        with db.session() as s:return [record(r) for r in s.scalars(select(ConnectedRepo).where(ConnectedRepo.user_id==uid)).all()]
    def repo_visible(req,repo):
        repo=repo.lower()
        if repo in settings.authorized_repos:return True
        u=current_user(req)
        return bool(u and any(r['full_name']==repo for r in user_repos(u['uid'])))
    auth=[Depends(authorize)]

    @app.get('/api/auth/github/start')
    def auth_start():
        if not gh.configured or not settings.session_secret:
            raise HTTPException(503,'GitHub App not configured. See docs/GITHUB_APP_SETUP.md')
        state=sign_state(settings.session_secret,{'iat':int(time.time()),'nonce':uuid.uuid4().hex})
        return RedirectResponse(gh.oauth_url(state))
    @app.get('/api/auth/github/callback')
    def auth_callback(code:str='',state:str=''):
        if not gh.configured:raise HTTPException(503,'GitHub App not configured')
        if not verify_state(settings.session_secret,state):raise HTTPException(400,'Invalid or expired OAuth state')
        token=gh.exchange_code(code);me=gh.user(token)
        uid=str(me['id']);login=str(me['login'])
        with db.session() as s:
            if not s.get(User,uid):s.add(User(id=uid,github_login=login))
            try:
                for inst in gh.user_installations(token):
                    iid=str(inst['id'])
                    row=s.get(Installation,iid)
                    if not row:s.add(Installation(id=iid,user_id=uid,account_login=str((inst.get('account') or {}).get('login',''))))
                    elif row.user_id!=uid:row.user_id=uid
            except IntegrationError:pass
            s.commit()
        audit(login,'auth.github_login')
        res=RedirectResponse(settings.frontend_url+'/#repositories')
        res.set_cookie('sg_session',session_token(settings.session_secret,uid,login),httponly=True,secure=True,samesite='lax',max_age=7*86400)
        return res
    @app.get('/api/auth/me')
    def me(req:Request):
        u=current_user(req)
        return {'signed_in':bool(u),'login':u['login'] if u else None,
                'github_app_configured':gh.configured,'install_url':gh.install_url() or None}
    @app.post('/api/auth/logout')
    def logout():
        res=JSONResponse({'ok':True});res.delete_cookie('sg_session');return res
    @app.get('/api/github/install-url')
    def install_url(req:Request):
        require_user(req)
        if not gh.install_url():raise HTTPException(503,'GITHUB_APP_SLUG not configured')
        return {'install_url':gh.install_url()}
    @app.post('/api/github/sync')
    def sync(req:Request):
        """After installation, user re-authenticates via OAuth token exchange is
        not stored; sync uses installation records created by webhook + App API."""
        u=require_user(req)
        with db.session() as s:
            insts=s.scalars(select(Installation).where(Installation.user_id==u['uid'])).all()
            if not insts:raise HTTPException(409,'No GitHub App installation linked yet. Install the app, then retry.')
            total=0
            for inst in insts:
                for r in gh.installation_repos(inst.id):
                    rid=f"{u['uid']}:{r['full_name']}"
                    row=s.get(ConnectedRepo,rid)
                    if not row:s.add(ConnectedRepo(id=rid,user_id=u['uid'],installation_id=inst.id,full_name=r['full_name'],private=int(r['private'])));total+=1
            s.commit()
        audit(u['login'],'github.sync',{'new_repositories':total})
        return {'repositories':user_repos(u['uid']),'new':total}
    @app.get('/api/github/repositories')
    def my_repos(req:Request,q:str=''):
        u=require_user(req);rows=user_repos(u['uid'])
        return [r for r in rows if q.lower() in r['full_name']] if q else rows
    @app.post('/api/github/repositories/{owner}/{name}/disconnect')
    def disconnect(req:Request,owner:str,name:str):
        u=require_user(req);rid=f"{u['uid']}:{owner.lower()}/{name.lower()}"
        with db.session() as s:
            row=s.get(ConnectedRepo,rid)
            if not row:raise HTTPException(404,'Repository not connected for this user')
            s.delete(row);s.commit()
        audit(u['login'],'github.disconnect',{'repository':f'{owner}/{name}'})
        return {'ok':True}
    @app.post('/api/risk/assess',dependencies=auth)
    def risk(req:RiskRequest):
        return assess_risk([c.model_dump() for c in req.changes],req.notes,req.test_output)
    @app.post('/api/readiness',dependencies=auth)
    def ready(req:ReadinessRequest):return readiness(req.model_dump())
    @app.post('/api/troubleshoot',dependencies=auth)
    def trouble(req:TroubleshootRequest):return troubleshoot(req.log_text,req.repository)
    @app.get('/api/deployments',dependencies=auth)
    def deployments(repository:str=''):
        with db.session() as s:
            stmt=select(Deployment).order_by(desc(Deployment.created_at)).limit(100)
            if repository:stmt=stmt.where(Deployment.repository==repository.lower())
            return [record(d) for d in s.scalars(stmt).all()]
    @app.post('/api/deployments/sync',dependencies=auth)
    def deployments_sync(repository:str=''):
        """Pull recorded deployments from authorized provider APIs only."""
        added={'github_actions':0,'vercel':0,'render':0};errors={}
        def save(**kw):
            with db.session() as s:
                if s.get(Deployment,kw['id']):return 0
                s.add(Deployment(**kw));s.commit();return 1
        if settings.vercel_token:
            try:
                with httpx.Client(base_url='https://api.vercel.com',headers={'Authorization':'Bearer '+settings.vercel_token},timeout=20) as c:
                    params={'limit':30}
                    if settings.vercel_team_id:params['teamId']=settings.vercel_team_id
                    data=safe_request(c,'GET','/v6/deployments',params=params)
                for d in data.get('deployments',[]):
                    meta=d.get('meta') or {}
                    added['vercel']+=save(id='vercel:'+str(d.get('uid')),repository=(meta.get('githubRepo') or repository or 'unknown').lower(),
                        provider='vercel',environment=str(d.get('target') or 'preview'),commit_sha=str(meta.get('githubCommitSha') or ''),
                        branch=str(meta.get('githubCommitRef') or ''),status=str(d.get('state') or d.get('readyState') or 'unknown').lower(),
                        url='https://'+str(d.get('url') or ''),details={'name':d.get('name')})
            except IntegrationError as e:errors['vercel']=str(e)
        if settings.render_token:
            try:
                with httpx.Client(base_url='https://api.render.com/v1',headers={'Authorization':'Bearer '+settings.render_token,'Accept':'application/json'},timeout=20) as c:
                    services=safe_request(c,'GET','/services',params={'limit':20})
                for item in services if isinstance(services,list) else []:
                    svc=item.get('service') or item
                    added['render']+=save(id='render:'+str(svc.get('id')),repository=repository or 'unknown',provider='render',
                        environment='',commit_sha='',branch=str((svc.get('repo') or '')),status=str(svc.get('suspended') or 'live'),
                        url=str((svc.get('serviceDetails') or {}).get('url') or ''),details={'name':svc.get('name'),'note':'Service record; deploy history needs per-service deploys call'})
            except IntegrationError as e:errors['render']=str(e)
        if not settings.vercel_token and not settings.render_token:
            errors['providers']='VERCEL_TOKEN / RENDER_API_KEY not configured; GitHub Actions runs arrive via webhooks.'
        audit('operator','deployments.sync',added)
        return {'added':added,'errors':errors}
    @app.get('/api/metrics',dependencies=auth)
    def get_metrics(repository:str=''):
        deps=deployments(repository)
        with db.session() as s:
            runs=s.scalars(select(Run)).all()
            analyses=s.scalars(select(Analysis)).all()
        m=metrics([{**d,'duration_seconds':(d.get('details') or {}).get('duration_seconds')} for d in deps],[record(r) for r in runs])
        m['risk_distribution']={k:sum(a.result.get('risk',{}).get('level')==k for a in analyses) for k in ['critical','high','medium','low','unknown']}
        m['readiness']=readiness({'build':None,'tests':None,'critical_issues_clear':m['risk_distribution']['critical']==0 if analyses else None,
                                   'deployment_history_ok':(m['success_rate']>=80) if m['success_rate'] is not None else None})
        m['rollback']=rollback_recommendation(deps)
        return m
    @app.get('/api/rollback/recommend',dependencies=auth)
    def rollback(repository:str=''):return rollback_recommendation(deployments(repository))
    @app.post('/api/rollback/approve',dependencies=auth)
    def rollback_approve(req:ApproveRequest):
        if not req.confirmed:raise HTTPException(422,'Explicit confirmation required')
        audit('operator','rollback.approved',{'repository':req.repository,'action':req.action})
        return {'approved':True,'executed':False,'note':'Approval recorded only. ShipGuard never executes production rollback automatically; perform it in the provider dashboard.'}
    @app.get('/api/audit',dependencies=auth)
    def audit_list():
        with db.session() as s:return [record(a) for a in s.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(100)).all()]
    @app.post('/api/webhooks/vercel',status_code=202)
    async def vercel_hook(req:Request,x_vercel_signature:str=Header(default='')):
        body=await req.body()
        if not settings.vercel_webhook_secret or not verify_signature(settings.vercel_webhook_secret,body,x_vercel_signature):
            raise HTTPException(403,'Invalid webhook signature')
        p=json.loads(body);d=p.get('payload') or {}
        with db.session() as s:
            did='vercel:'+str(d.get('deployment',{}).get('id') or uuid.uuid4())
            if not s.get(Deployment,did):
                s.add(Deployment(id=did,repository=str((d.get('project') or {}).get('name','unknown')).lower(),provider='vercel',
                    environment=str(d.get('target') or ''),status=str(p.get('type','unknown')),details=sanitize({'type':p.get('type')})));s.commit()
        return {'accepted':True}
    @app.post('/api/webhooks/render',status_code=202)
    async def render_hook(req:Request,x_render_signature:str=Header(default='')):
        body=await req.body()
        if not settings.render_webhook_secret or not verify_signature(settings.render_webhook_secret,body,x_render_signature):
            raise HTTPException(403,'Invalid webhook signature')
        p=json.loads(body)
        with db.session() as s:
            did='render:'+str(p.get('id') or uuid.uuid4())
            if not s.get(Deployment,did):
                s.add(Deployment(id=did,repository='unknown',provider='render',status=str(p.get('type','unknown')),details=sanitize({'type':p.get('type')})));s.commit()
        return {'accepted':True}
    return {'audit':audit,'repo_visible':repo_visible,'current_user':current_user}
