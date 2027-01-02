"""Platform endpoints: GitHub App onboarding, deployments, intelligence.
Registered from main.make_app. Operator token = owner; OAuth session = user
with repository isolation (only own connected repos)."""
import json,hmac,uuid,time,hashlib
from datetime import datetime,timezone,timedelta
import httpx
from fastapi import Depends,HTTPException,Request,Header
from fastapi.responses import RedirectResponse,JSONResponse
from pydantic import Field
from sqlalchemy import select,desc,func
from .schemas import Strict,Change
from .models import User,Installation,UserInstallation,AuthSession,ConnectedRepo,Deployment,AuditLog,Run,Analysis,Event,record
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
    async def read_body(req):
        # Stream with a hard cap; req.body() would buffer an unbounded
        # payload in memory before any size check could run.
        chunks=[];size=0
        async for chunk in req.stream():
            size+=len(chunk)
            if size>600_000:raise HTTPException(413,'Webhook too large')
            chunks.append(chunk)
        return b''.join(chunks)
    def parse_payload(body):
        try:payload=json.loads(body)
        except Exception:raise HTTPException(400,'Invalid event payload')
        if not isinstance(payload,dict):raise HTTPException(400,'Invalid event payload')
        return payload
    def audit(actor,action,detail=None):
        with db.session() as s:s.add(AuditLog(id=str(uuid.uuid4()),actor=actor,action=action,detail=sanitize(detail or {})));s.commit()
    def _token_hash(tok):return hashlib.sha256(tok.encode()).hexdigest()
    def current_user(req:Request):
        tok=req.cookies.get('sg_session','')
        u=read_session(settings.session_secret,tok)
        if not u:return None
        with db.session() as s:
            row=s.get(AuthSession,_token_hash(tok));user=s.get(User,u['uid'])
            exp=row.expires_at if row else None
            if exp is not None and exp.tzinfo is None:exp=exp.replace(tzinfo=timezone.utc)
            if not row or row.revoked or row.user_id!=u['uid'] or not user or user.github_login!=u['login'] or not exp or exp<=datetime.now(timezone.utc):return None
        return u
    def require_user(req:Request):
        u=current_user(req)
        if not u:raise HTTPException(401,'Sign in with GitHub first.')
        return u
    def require_csrf(req:Request):
        if req.headers.get('x-shipguard-request')!='1':raise HTTPException(403,'Missing CSRF protection header.')
    def installation_allowed(u):return bool(u and u['login'].lower() in settings.github_allowed_logins)
    def require_installation_allowed(req:Request):
        u=require_user(req)
        if not installation_allowed(u):raise HTTPException(403,'GitHub App installation is not open to this account yet.')
        return u
    def user_repos(uid):
        with db.session() as s:return [record(r) for r in s.scalars(select(ConnectedRepo).where(ConnectedRepo.user_id==uid)).all()]
    def operator_ok(req:Request):
        # Operator dashboard is separate: only the operator bearer token counts,
        # a GitHub session cookie never grants it (and vice versa below).
        if not settings.access_token:return settings.mode=='demo'
        return hmac.compare_digest(req.headers.get('authorization',''),'Bearer '+settings.access_token)
    def scope_repos(req:Request,repository=''):
        """Repos the caller may see, or raise. Operator: allowlist only.
        GitHub user: only own connected repos. Anonymous: 401."""
        repository=(repository or '').lower()
        if operator_ok(req):allowed=list(settings.authorized_repos)
        else:
            u=current_user(req)
            if not u:raise HTTPException(401,'Sign in with GitHub or use the operator token.')
            allowed=[r['full_name'] for r in user_repos(u['uid'])]
        if repository and repository not in allowed:raise HTTPException(403,'Repository is not accessible to this account.')
        return [repository] if repository else allowed
    def repo_visible(req,repo):
        try:return repo.lower() in scope_repos(req,repo)
        except HTTPException:return False
    auth=[Depends(authorize)]
    @app.get('/api/auth/github/start')
    def auth_start():
        if not gh.configured:
            raise HTTPException(503,'GitHub App not configured. See docs/GITHUB_APP_SETUP.md')
        nonce=uuid.uuid4().hex
        state=sign_state(settings.session_secret,{'iat':int(time.time()),'nonce':nonce})
        res=RedirectResponse(gh.oauth_url(state))
        res.set_cookie('sg_oauth_nonce',hashlib.sha256(nonce.encode()).hexdigest(),httponly=True,secure=True,samesite='lax',max_age=900,path='/api/auth')
        return res
    @app.get('/api/auth/github/callback')
    def auth_callback(req:Request,code:str='',state:str=''):
        if not gh.configured:raise HTTPException(503,'GitHub App not configured')
        payload=verify_state(settings.session_secret,state)
        nonce_hash=req.cookies.get('sg_oauth_nonce','')
        if not payload or not code or not nonce_hash or not hmac.compare_digest(nonce_hash,hashlib.sha256(str(payload.get('nonce','')).encode()).hexdigest()):
            raise HTTPException(400,'Invalid or expired OAuth state')
        token=gh.exchange_code(code);me=gh.user(token)
        if not str(me.get('id','')).isdigit() or not me.get('login'):raise HTTPException(502,'GitHub returned an invalid user profile')
        uid=str(me['id']);login=str(me['login'])
        tok=session_token(settings.session_secret,uid,login)
        with db.session() as s:
            user=s.get(User,uid)
            if not user:s.add(User(id=uid,github_login=login))
            else:user.github_login=login
            s.add(AuthSession(id=_token_hash(tok),user_id=uid,expires_at=datetime.now(timezone.utc)+timedelta(days=7)))
            # Link (never reassign) installations GitHub says this user can access.
            # An org installation shared by several users stays linked to each of
            # them; one login cannot steal another user's installation or repos.
            if installation_allowed({'login':login}):
                try:
                    for inst in gh.user_installations(token):
                        if not str(inst.get('id','')).isdigit():continue
                        iid=str(inst['id'])
                        if not s.get(Installation,iid):
                            s.add(Installation(id=iid,user_id=uid,account_login=str((inst.get('account') or {}).get('login',''))[:120]))
                        if not s.get(UserInstallation,(uid,iid)):s.add(UserInstallation(user_id=uid,installation_id=iid))
                except IntegrationError:pass
            s.commit()
        audit(login,'auth.github_login')
        res=RedirectResponse(settings.frontend_url+'/#repositories')
        res.set_cookie('sg_session',tok,httponly=True,secure=True,samesite='lax',max_age=7*86400,path='/')
        res.delete_cookie('sg_oauth_nonce',path='/api/auth')
        return res
    @app.get('/api/auth/me')
    def me(req:Request):
        u=current_user(req);allowed=installation_allowed(u)
        return {'signed_in':bool(u),'login':u['login'] if u else None,
                'github_app_configured':gh.configured,'installation_allowed':allowed,
                'install_url':(gh.install_url() or None) if allowed else None}
    @app.post('/api/auth/logout')
    def logout(req:Request):
        require_csrf(req)
        tok=req.cookies.get('sg_session','')
        if tok:
            with db.session() as s:
                row=s.get(AuthSession,_token_hash(tok))
                if row:row.revoked=1;s.commit()
        res=JSONResponse({'ok':True});res.delete_cookie('sg_session',path='/',httponly=True,secure=True,samesite='lax');return res
    @app.get('/api/github/install-url')
    def install_url(req:Request):
        require_installation_allowed(req)
        if not gh.install_url():raise HTTPException(503,'GITHUB_APP_SLUG not configured')
        return {'install_url':gh.install_url()}
    @app.post('/api/github/sync')
    def sync(req:Request):
        """Sync only installations linked to this user; drop repos GitHub no
        longer grants. OAuth/installation tokens are never stored or exposed."""
        require_csrf(req);u=require_installation_allowed(req)
        with db.session() as s:
            iids=[r.installation_id for r in s.scalars(select(UserInstallation).where(UserInstallation.user_id==u['uid'])).all()]
            # Legacy rows created before user_installations existed.
            iids+= [r.id for r in s.scalars(select(Installation).where(Installation.user_id==u['uid'])).all() if r.id not in iids]
            if not iids:raise HTTPException(409,'No GitHub App installation linked yet. Install the app, then retry.')
            total=0;removed=0
            for iid in iids:
                repos=gh.installation_repos(iid)  # raises before any deletion on failure
                seen=set()
                for r in repos:
                    seen.add(r['full_name']);rid=f"{u['uid']}:{r['full_name']}"
                    row=s.get(ConnectedRepo,rid)
                    if not row:s.add(ConnectedRepo(id=rid,user_id=u['uid'],installation_id=iid,full_name=r['full_name'],private=int(r['private'])));total+=1
                    else:row.installation_id=iid;row.private=int(r['private']);row.monitored=1
                for row in s.scalars(select(ConnectedRepo).where(ConnectedRepo.user_id==u['uid'],ConnectedRepo.installation_id==iid)).all():
                    if row.full_name not in seen:s.delete(row);removed+=1
            s.commit()
        audit(u['login'],'github.sync',{'new_repositories':total,'removed_repositories':removed})
        return {'repositories':user_repos(u['uid']),'new':total,'removed':removed}
    @app.get('/api/github/repositories')
    def my_repos(req:Request,q:str=''):
        u=require_user(req);rows=user_repos(u['uid'])
        return [r for r in rows if q.lower() in r['full_name']] if q else rows
    @app.post('/api/github/repositories/{owner}/{name}/disconnect')
    def disconnect(req:Request,owner:str,name:str):
        require_csrf(req);u=require_user(req);rid=f"{u['uid']}:{owner.lower()}/{name.lower()}"
        with db.session() as s:
            row=s.get(ConnectedRepo,rid)
            if not row:raise HTTPException(404,'Repository not connected for this user')
            s.delete(row);s.commit()
        audit(u['login'],'github.disconnect',{'repository':f'{owner}/{name}'})
        return {'ok':True}
    @app.post('/api/risk/assess')
    def risk(http:Request,req:RiskRequest):
        if req.repository:scope_repos(http,req.repository)
        elif not operator_ok(http) and not current_user(http):raise HTTPException(401,'Sign in with GitHub or use the operator token.')
        return assess_risk([c.model_dump() for c in req.changes],req.notes,req.test_output)
    @app.post('/api/readiness')
    def ready(http:Request,req:ReadinessRequest):
        if not operator_ok(http) and not current_user(http):raise HTTPException(401,'Sign in with GitHub or use the operator token.')
        return readiness(req.model_dump())
    @app.post('/api/troubleshoot')
    def trouble(http:Request,req:TroubleshootRequest):
        if req.repository:scope_repos(http,req.repository)
        elif not operator_ok(http) and not current_user(http):raise HTTPException(401,'Sign in with GitHub or use the operator token.')
        return troubleshoot(req.log_text,req.repository)
    def scoped_deployments(http,repository=''):
        allowed=scope_repos(http,repository)
        with db.session() as s:
            stmt=select(Deployment).where(Deployment.repository.in_(allowed)).order_by(desc(Deployment.created_at)).limit(100)
            return [record(d) for d in s.scalars(stmt).all()]
    @app.get('/api/deployments')
    def deployments(http:Request,repository:str=''):return scoped_deployments(http,repository)
    @app.post('/api/deployments/sync',dependencies=auth)
    def deployments_sync(http:Request,repository:str=''):
        """Pull recorded deployments from authorized provider APIs only."""
        repository=(repository or '').lower()
        if repository:scope_repos(http,repository)
        added={'github_actions':0,'vercel':0,'render':0,'skipped':0};errors={}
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
                for d in data.get('deployments',[]) if isinstance(data,dict) else []:
                    if not isinstance(d,dict) or not d.get('uid'):added['skipped']+=1;continue
                    meta=d.get('meta') if isinstance(d.get('meta'),dict) else {}
                    repo=str(meta.get('githubRepo') or repository).lower()
                    if meta.get('githubOrg') and repo and '/' not in repo:repo=str(meta['githubOrg']).lower()+'/'+repo
                    if repo not in settings.authorized_repos:added['skipped']+=1;continue
                    state=str(d.get('state') or d.get('readyState') or 'unknown').lower()
                    status={'ready':'success','error':'failure','canceled':'canceled','building':'queued','queued':'queued','initializing':'queued'}.get(state,state)
                    added['vercel']+=save(id='vercel:'+str(d['uid']),repository=repo,
                        provider='vercel',environment=str(d.get('target') or 'preview'),commit_sha=str(meta.get('githubCommitSha') or ''),
                        branch=str(meta.get('githubCommitRef') or ''),status=status,
                        url=('https://'+str(d['url'])) if d.get('url') else '',details={'name':d.get('name')})
            except IntegrationError as e:errors['vercel']=str(e)
        if settings.render_token:
            try:
                with httpx.Client(base_url='https://api.render.com/v1',headers={'Authorization':'Bearer '+settings.render_token,'Accept':'application/json'},timeout=20) as c:
                    services=safe_request(c,'GET','/services',params={'limit':20})
                for item in services if isinstance(services,list) else []:
                    svc=(item.get('service') or item) if isinstance(item,dict) else {}
                    # A Render service record does not identify its GitHub repo
                    # in owner/name form; only record it against an explicitly
                    # requested allowlisted repository, never 'unknown'.
                    if not svc.get('id') or repository not in settings.authorized_repos:
                        added['skipped']+=1;continue
                    added['render']+=save(id='render:'+str(svc['id']),repository=repository,provider='render',
                        environment='',commit_sha='',branch='',status='suspended' if svc.get('suspended')=='suspended' else 'live',
                        url=str((svc.get('serviceDetails') or {}).get('url') or ''),details={'name':svc.get('name'),'repo':svc.get('repo'),'note':'Service record; deploy history needs per-service deploys call'})
            except IntegrationError as e:errors['render']=str(e)
        if not settings.vercel_token and not settings.render_token:
            errors['providers']='VERCEL_TOKEN / RENDER_API_KEY not configured; GitHub Actions runs arrive via webhooks.'
        audit('operator','deployments.sync',added)
        return {'added':added,'errors':errors}
    @app.get('/api/metrics')
    def get_metrics(http:Request,repository:str=''):
        allowed=scope_repos(http,repository);deps=scoped_deployments(http,repository)
        with db.session() as s:
            n_runs=s.scalar(select(func.count()).select_from(Run).where(Run.repository.in_(allowed))) or 0
            levels=[(r or {}).get('risk',{}).get('level') for r in s.scalars(select(Analysis.result).where(Analysis.repository.in_(allowed))).all()]
        m=metrics([{**d,'duration_seconds':(d.get('details') or {}).get('duration_seconds')} for d in deps],[{}]*n_runs)
        m['risk_distribution']={k:levels.count(k) for k in ['critical','high','medium','low','unknown']}
        m['readiness']=readiness({'build':None,'tests':None,'critical_issues_clear':m['risk_distribution']['critical']==0 if levels else None,
                                   'deployment_history_ok':(m['success_rate']>=80) if m['success_rate'] is not None else None})
        m['rollback']=rollback_recommendation(deps)
        return m
    @app.get('/api/rollback/recommend')
    def rollback(http:Request,repository:str=''):return rollback_recommendation(scoped_deployments(http,repository))
    @app.post('/api/rollback/approve',dependencies=auth)
    def rollback_approve(http:Request,req:ApproveRequest):
        scope_repos(http,req.repository)
        if not req.confirmed:raise HTTPException(422,'Explicit confirmation required')
        audit('operator','rollback.approved',{'repository':req.repository,'action':req.action})
        return {'approved':True,'executed':False,'note':'Approval recorded only. ShipGuard never executes production rollback automatically; perform it in the provider dashboard.'}
    @app.get('/api/audit',dependencies=auth)
    def audit_list():
        with db.session() as s:return [record(a) for a in s.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(100)).all()]
    @app.post('/api/github/app-webhook',status_code=202)
    async def github_app_hook(req:Request,x_hub_signature_256:str=Header(default=''),x_github_event:str=Header(default=''),x_github_delivery:str=Header(default='')):
        """GitHub App webhook. Uses ONLY GITHUB_APP_WEBHOOK_SECRET — the legacy
        GITHUB_WEBHOOK_SECRET / PAT webhook in main.py is untouched, and no
        personal access token is required here."""
        body=await read_body(req)
        if not settings.github_app_webhook_secret or not verify_signature(settings.github_app_webhook_secret,body,x_hub_signature_256):
            raise HTTPException(403,'Invalid webhook signature')
        if x_github_event=='ping':return {'accepted':True,'ping':True}
        if not x_github_delivery or len(x_github_delivery)>100:raise HTTPException(400,'Invalid delivery ID')
        payload=parse_payload(body)
        inst=payload.get('installation');inst=inst if isinstance(inst,dict) else {};iid=str(inst.get('id',''))
        action=str(payload.get('action',''))
        with db.session() as s:
            eid='app-'+x_github_delivery
            if s.get(Event,eid):return {'accepted':True,'duplicate':True}
            s.add(Event(id=eid,repository='github/app',kind=x_github_event,state='processed',
                        details=sanitize({'action':action,'installation_id':iid})))
            if iid and x_github_event=='installation' and action in ('deleted','suspend'):
                for r in s.scalars(select(ConnectedRepo).where(ConnectedRepo.installation_id==iid)).all():s.delete(r)
                for r in s.scalars(select(UserInstallation).where(UserInstallation.installation_id==iid)).all():s.delete(r)
            if iid and x_github_event=='installation_repositories':
                removed=payload.get('repositories_removed')
                for repo in removed if isinstance(removed,list) else []:
                    if not isinstance(repo,dict):continue
                    name=str(repo.get('full_name','')).lower()
                    for r in s.scalars(select(ConnectedRepo).where(ConnectedRepo.installation_id==iid,ConnectedRepo.full_name==name)).all():s.delete(r)
            s.commit()
        return {'accepted':True}
    @app.post('/api/webhooks/vercel',status_code=202)
    async def vercel_hook(req:Request,x_vercel_signature:str=Header(default='')):
        body=await read_body(req)
        if not settings.vercel_webhook_secret or not verify_signature(settings.vercel_webhook_secret,body,x_vercel_signature):
            raise HTTPException(403,'Invalid webhook signature')
        p=parse_payload(body);d=p.get('payload') if isinstance(p.get('payload'),dict) else {}
        dep=d.get('deployment') if isinstance(d.get('deployment'),dict) else {}
        meta=dep.get('meta') if isinstance(dep.get('meta'),dict) else {}
        repo=str(meta.get('githubRepo') or '').lower()
        if meta.get('githubOrg') and repo and '/' not in repo:repo=str(meta['githubOrg']).lower()+'/'+repo
        # Only allowlisted repositories are recorded; anything else would be
        # invisible to every scoped view and pollute deployment history.
        if repo not in settings.authorized_repos:return {'accepted':True,'ignored':True,'reason':'Repository not allowlisted or not identified in payload'}
        status={'deployment.ready':'success','deployment.error':'failure','deployment.canceled':'canceled','deployment.created':'queued'}.get(str(p.get('type','')),'unknown')
        with db.session() as s:
            did='vercel:'+str(dep.get('id') or uuid.uuid4())
            row=s.get(Deployment,did)
            if not row:
                s.add(Deployment(id=did,repository=repo,provider='vercel',
                    environment=str(d.get('target') or ''),commit_sha=str(meta.get('githubCommitSha') or ''),
                    branch=str(meta.get('githubCommitRef') or ''),status=status,
                    url=('https://'+str(dep['url'])) if dep.get('url') else '',details=sanitize({'type':p.get('type')})))
            else:row.status=status
            s.commit()
        return {'accepted':True}
    @app.post('/api/webhooks/render',status_code=202)
    async def render_hook(req:Request,x_render_signature:str=Header(default='')):
        body=await read_body(req)
        if not settings.render_webhook_secret or not verify_signature(settings.render_webhook_secret,body,x_render_signature):
            raise HTTPException(403,'Invalid webhook signature')
        p=parse_payload(body)
        # Render payloads do not identify a GitHub repository, so there is no
        # honest scoped record to store yet; acknowledge without inventing
        # an 'unknown' deployment row. Mapping needs a service->repo config.
        return {'accepted':True,'ignored':True,'reason':'Render payload has no repository mapping configured'}
    return {'audit':audit,'repo_visible':repo_visible,'current_user':current_user}
