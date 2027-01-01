import re
from sqlalchemy import select,update
from .models import Event,Run,record
from .schemas import AnalyzeRequest,Change
from .security import sanitize,redact
from .integrations import IntegrationError

HEX=re.compile(r'^[0-9a-fA-F]{7,64}$')
def sha(v):
    text=str(v or '')
    return text if HEX.fullmatch(text) else ''
def event_details(kind,p):
    repository=str((p.get('repository') or {}).get('full_name','')).lower()
    if kind=='push':return repository,{'before':sha(p.get('before')),'sha':sha(p.get('after')),'ref':str(p.get('ref',''))[:200],'title':str((p.get('head_commit') or {}).get('message') or 'GitHub push')[:200]}
    if kind=='pull_request':
        pr=p.get('pull_request') or {}
        if p.get('action') not in ('opened','reopened','synchronize'):return repository,None
        return repository,{'sha':sha((pr.get('head') or {}).get('sha')),'number':int(p.get('number') or 0),'title':str(pr.get('title') or 'Pull request')[:200]}
    if kind=='workflow_run':
        w=p.get('workflow_run') or {}
        if p.get('action')!='completed':return repository,None
        return repository,{'run_id':int(w.get('id') or 0),'attempt':int(w.get('run_attempt') or 1),'sha':sha(w.get('head_sha')),'status':str(w.get('conclusion') or 'unknown')[:30],'name':str(w.get('name') or 'Workflow')[:200],'url':str(w.get('html_url') or '')[:500]}
    if kind=='deployment_status':
        dep=p.get('deployment') or {}; status=p.get('deployment_status') or {}
        return repository,{'run_id':int(status.get('id') or 0),'sha':sha(dep.get('sha')),'status':str(status.get('state') or 'unknown')[:30],'name':f"Deployment / {str(status.get('environment') or dep.get('environment') or 'unknown')[:60]}",'url':str(status.get('log_url') or '')[:500]}
    if kind in ('installation','installation_repositories'):
        inst=p.get('installation') or {}
        return repository or 'github/app',{'installation_id':int(inst.get('id') or 0),'action':str(p.get('action',''))[:40],
            'account':str((inst.get('account') or {}).get('login',''))[:120],
            'repositories':[str(r.get('full_name','')).lower() for r in (p.get('repositories') or p.get('repositories_added') or [])][:100]}
    return repository,None

def process_event(db,settings,github,engine,id):
    with db.session() as s:
        won=s.execute(update(Event).where(Event.id==id,Event.state.in_(['queued','failed'])).values(state='processing',error='')).rowcount;s.commit()
        if not won:return
        e=s.get(Event,id); repo=e.repository;kind=e.kind;d=e.details
    try:
        if repo not in settings.authorized_repos:raise IntegrationError('Repository no longer allowlisted')
        if kind in ('installation','installation_repositories'):
            pass  # recorded as event; user links via /api/github/sync after sign-in
        elif kind in ('push','pull_request'):
            if not d['sha']:raise IntegrationError('No valid commit SHA')
            files=github.changes(repo,d)
            engine.analyze(AnalyzeRequest(repository=repo,environment='ci',title=d['title'][:230] or 'GitHub changes',commit_sha=d['sha'],changes=[Change(**f) for f in files],notes='GitHub event; analysis limited to first 30 changed files. Missing patches may hide risks.'))
        else:
            status=d['status']; details={'event':kind,'verification':'github_reported_outcome','root_cause_verified':False}
            if kind=='workflow_run' and status=='failure':
                try:details['failed_jobs']=github.failed_jobs(repo,d['run_id'])
                except IntegrationError:details['job_details']='Unavailable; inspect linked workflow.'
            key=f'{repo}:{kind}:{d["run_id"]}:{d.get("attempt",1)}'
            with db.session() as s:
                r=s.get(Run,key)
                if not r:
                    r=Run(id=key,repository=repo,commit_sha=d['sha'],name=d['name'],status=status,source='github',url=d['url'],details=details);s.add(r)
                else:r.status=status;r.details=details
                s.commit()
        with db.session() as s:
            e=s.get(Event,id);e.state='done';s.commit()
    except Exception as exc:
        with db.session() as s:
            e=s.get(Event,id);e.state='failed';e.error=str(exc)[:250] if isinstance(exc,IntegrationError) else 'Event processing failed; review server configuration';s.commit()
