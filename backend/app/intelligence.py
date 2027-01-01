"""Evidence-based risk scoring, readiness, rollback, metrics, troubleshooting.
Deterministic rules over supplied/recorded evidence only. No random scores:
every point traces to a named finding with affected files."""
import re
from .security import redact

RULES=[
 ('breaking_change',28,r'BREAKING CHANGE|removed? (?:public )?(?:api|endpoint|export)|def \w+\([^)]*\)\s*:\s*\n-','Possible breaking API/behaviour change','Confirm consumers and versioning before release.'),
 ('database_migration',24,r'migration|alembic|ALTER TABLE|DROP TABLE|DROP COLUMN|CREATE INDEX','Database migration or schema change','Verify forward/backward migration on a copy; check rollback compatibility.'),
 ('security',26,r'auth|permission|rbac|cors|password|token|secret|credential','Security-sensitive change','Review authz, secret handling and run security checks.'),
 ('dependency_major',18,r'"[^"]+":\s*"\^?\d+\.\d+\.\d+"\s*[-+].*"\^?\d+\.\d+\.\d+"|==\d+\.\d+','Dependency version change','Check changelog for breaking changes; run full test suite.'),
 ('configuration',16,r'environment variable|env_var|DATABASE_URL|\bPORT\b|os\.getenv|process\.env','Environment/configuration change','Verify required variables exist in every target environment.'),
 ('infrastructure',18,r'Dockerfile|render\.yaml|vercel\.json|\.github/workflows|terraform|kubernetes|helm','Infrastructure/CI configuration change','Validate pipeline in staging; confirm health checks.'),
 ('runtime',16,r'node-version|python-version|FROM (?:node|python):|"engines"','Runtime/engine version change','Verify build image and dependency compatibility.'),
 ('healthcheck',14,r'healthcheck|health_check|readiness|healthz','Health/readiness route change','Confirm platform health check still passes.'),
]
DEP_FILES=('package-lock.json','requirements.txt','poetry.lock','pnpm-lock.yaml','yarn.lock','package.json','pyproject.toml')
TEST_FAIL=re.compile(r'\b(\d+) failed|FAILED|tests? failed|exit code [1-9]',re.I)

def assess_risk(changes,notes='',test_output=''):
    findings=[];score=0
    for cat,pts,pat,title,action in RULES:
        files=[c['path'] for c in changes if re.search(pat,c['path']+' '+(c.get('patch') or ''),re.I)]
        if files:
            findings.append({'category':cat,'title':title,'points':pts,'affected_files':files[:20],'recommended_action':action,'consequence':'May cause deployment or runtime failure if unverified.'})
            score+=pts
    dep=[c['path'] for c in changes if c['path'].split('/')[-1] in DEP_FILES]
    if dep and not any(f['category']=='dependency_major' for f in findings):
        findings.append({'category':'dependencies','title':'Dependency manifest changed','points':12,'affected_files':dep,'recommended_action':'Run dependency audit and full tests.','consequence':'Transitive changes can break build/runtime.'});score+=12
    if test_output and TEST_FAIL.search(test_output):
        findings.append({'category':'failed_tests','title':'Failed tests in supplied output','points':30,'affected_files':[],'recommended_action':'Fix failing tests before release.','consequence':'Known failures would ship to production.'});score+=30
    if len(changes)>=20:
        findings.append({'category':'change_size','title':f'Large change set ({len(changes)} files)','points':10,'affected_files':[c['path'] for c in changes[:20]],'recommended_action':'Split or stage the rollout.','consequence':'Larger blast radius, harder rollback.'});score+=10
    score=min(100,score)
    if not changes and not test_output:
        return {'score':None,'level':'unknown','confidence':'none','findings':[],'affected_components':[],'evidence':'No changes or test output supplied; insufficient evidence to score.'}
    level='critical' if score>=75 else 'high' if score>=50 else 'medium' if score>=25 else 'low'
    return {'score':score,'level':level,'confidence':'medium' if findings else 'low','findings':findings,
            'affected_components':sorted({f['category'] for f in findings}),
            'evidence':f'{len(findings)} rule finding(s) over {len(changes)} changed file(s); points are additive and capped at 100.'}

def readiness(signals):
    """signals: dict of True/False/None for build,tests,dependencies,security,config,migration,critical_issues_clear,deployment_history_ok"""
    labels={'build':'Build status','tests':'Test results','dependencies':'Dependency checks','security':'Security checks','config':'Configuration validation','migration':'Migration readiness','critical_issues_clear':'No unresolved critical issues','deployment_history_ok':'Deployment history'}
    checklist=[{'check':labels[k],'status':'pass' if signals.get(k) is True else 'fail' if signals.get(k) is False else 'unknown'} for k in labels]
    known=[c for c in checklist if c['status']!='unknown'];fails=[c for c in checklist if c['status']=='fail']
    if len(known)<3:verdict='insufficient_evidence'
    elif any(c['check'] in ('Build status','Test results','No unresolved critical issues') for c in fails):verdict='not_ready'
    elif fails:verdict='deploy_with_caution'
    elif len(known)<len(checklist):verdict='deploy_with_caution'
    else:verdict='ready'
    return {'verdict':verdict,'checklist':checklist,'explanation':f"{len(known)}/{len(checklist)} checks have evidence; {len(fails)} failing. Unknown checks are never treated as passing."}

def rollback_recommendation(deployments):
    """deployments: recorded list newest-first with status/commit_sha/environment."""
    failed=next((d for d in deployments if d.get('status') in ('failure','failed','error','canceled')),None)
    stable=next((d for d in deployments if d.get('status') in ('success','ready','live')),None)
    if not failed:return {'available':False,'reason':'No failed deployment in recorded history.'}
    if not stable:return {'available':False,'reason':'No previous successful deployment recorded; forward-fix only.','failed':failed}
    return {'available':True,'failed':failed,'previous_stable':stable,
            'strategy':'Rollback candidate identified. Compare commits, verify migration compatibility, then require explicit human approval before any production change.',
            'migration_warning':'If the failed release applied irreversible migrations, rollback may need a forward-fix instead.',
            'requires_approval':True,'executed':False}

def metrics(deployments,runs):
    total=len(deployments);ok=sum(d.get('status') in ('success','ready','live') for d in deployments)
    failed=total-ok
    durations=[d['duration_seconds'] for d in deployments if isinstance(d.get('duration_seconds'),(int,float))]
    return {'deployments':total,'successful':ok,'failed':failed,
            'success_rate':round(100*ok/total,1) if total else None,
            'change_failure_rate':round(100*failed/total,1) if total else None,
            'avg_duration_seconds':round(sum(durations)/len(durations),1) if durations else None,
            'workflow_runs':len(runs),'basis':'Recorded deployments/runs only; null when no data, never simulated.'}

LOG_PATTERNS=[
 (r'module not found|cannot find module|no module named','Missing dependency','Install/declare the dependency and rebuild; check lockfile is committed.'),
 (r'missing.*(?:env|environment variable)|undefined.*process\.env|keyerror.*env','Missing environment variable','Set the variable in the target environment (names only in logs; never paste values).'),
 (r'econnrefused|connection refused|database.*(?:unreachable|timeout)','Service/database unreachable','Check service status, connection string host, and network rules.'),
 (r'port .*already in use|eaddrinuse','Port conflict','Bind to the platform-provided PORT; stop the conflicting process.'),
 (r'401|403|unauthorized|forbidden|permission denied','Authorization failure','Verify credentials/permissions scope; rotate if exposed.'),
 (r'out of memory|oom|killed.*memory','Out of memory','Reduce memory use or raise instance limits; check for leaks.'),
 (r'syntaxerror|typeerror|referenceerror','Code error','Fix the referenced file/line and rerun tests.'),
 (r'build failed|compilation failed|error ts\d+','Build failure','Open the first compiler error; fix in dependency order.'),
]
def troubleshoot(log_text,context=''):
    clean=redact(log_text or '')[:20000]
    hits=[]
    for pat,title,action in LOG_PATTERNS:
        m=re.search(pat,clean,re.I)
        if m:hits.append({'probable_cause':title,'evidence':clean[max(0,m.start()-80):m.end()+80].replace('\n',' '),'recommended_action':action})
    return {'redacted_log_excerpt':clean[:2000],'findings':hits,
            'summary':hits[0]['probable_cause'] if hits else 'No known failure pattern matched; inspect the first error line in the full log.',
            'note':'Secrets redacted before analysis. Findings are hypotheses from log patterns, not verified root cause.'}
