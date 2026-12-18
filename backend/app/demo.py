import json,subprocess,sys,uuid,hashlib,time
from pathlib import Path
from datetime import datetime,timezone
from .config import ROOT
from .schemas import AnalyzeRequest,Change
from .models import Run,record

CONTRACT={'listen_port':8080,'readiness_path':'/ready','runtime_profile':'python3.12','migration_version':4,'worker_queue':'critical-jobs'}
CASES={
 'port':{'field':'listen_port','bad':9000,'repeat':9090,'category':'configuration','title':'Listener contract conflict','fix':'Restore listen_port to 8080 to match the readiness contract.'},
 'health':{'field':'readiness_path','bad':'/status','repeat':'/health','category':'health','title':'Readiness route contract conflict','fix':'Restore readiness_path to /ready to match the service contract.'},
 'runtime':{'field':'runtime_profile','bad':'python3.10','repeat':'python3.11','category':'runtime','title':'Runtime profile conflict','fix':'Restore runtime_profile to python3.12 to match the service contract.'},
 'migration':{'field':'migration_version','bad':3,'repeat':5,'category':'migration','title':'Schema contract conflict','fix':'Restore migration_version to 4 to match the service contract.'},
 'queue':{'field':'worker_queue','bad':'default','repeat':'background','category':'configuration','title':'Worker queue contract conflict','fix':'Restore worker_queue to critical-jobs to match the service contract.'},
}

def run_check(config):
    # Only a fixed, bundled Python script is executed; no caller-provided program or command.
    start=time.perf_counter()
    done=subprocess.run([sys.executable,str(ROOT/'demo/contract_check.py')],input=json.dumps(config),text=True,capture_output=True,timeout=8,env={},check=False)
    if done.returncode not in (0,1):raise RuntimeError('Controlled check process failed unexpectedly')
    out=json.loads(done.stdout)
    assert out['passed']==(done.returncode==0)
    return {'passed':out['passed'],'exit_code':done.returncode,'errors':out['errors'],'checks':out['checks'],'elapsed_ms':round((time.perf_counter()-start)*1000,2),'command':'python demo/contract_check.py (fixed bundled test)'}

def save_run(db,case,kind,config,out):
    id='lab-'+uuid.uuid4().hex
    sha=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()[:16]
    with db.session() as s:
        r=Run(id=id,repository='demo/releasemind',commit_sha=sha,name=f'{case} / {kind}',status='success' if out['passed'] else 'failure',source='controlled_test',details=out)
        s.add(r);s.commit();return record(r)

def request(case,value,use_memory=True):
    c=CASES[case];field=c['field']
    return AnalyzeRequest(repository='demo/releasemind',environment='staging',title=c['title'],phase='preflight',changes=[Change(path='service-contract.json',patch=f'- {field}: {json.dumps(CONTRACT[field])}\n+ {field}: {json.dumps(value)}')],notes=f'Service contract update: {field}. Validate the service contract before deployment.',use_memory=use_memory)

def execute_demo(engine,case,action):
    c=CASES[case];field=c['field'];repo='demo/releasemind';env='staging'
    if action=='baseline':
        before=engine.analyze(request(case,c['bad'],False))
        config={**CONTRACT,field:c['bad']};out=run_check(config);run=save_run(engine.db,case,'first failing candidate',config,out)
        return {'analysis':before,'run':run,'stage':'baseline','note':'A real isolated contract check failed; baseline used no memory.'}
    if action=='learn':
        bad={**CONTRACT,field:c['bad']}; good=CONTRACT.copy(); failure=run_check(bad);success=run_check(good)
        if failure['passed'] or not success['passed']:raise RuntimeError('Expected failure and fix not reproduced')
        first=save_run(engine.db,case,'reproduced failure',bad,failure); second=save_run(engine.db,case,'verified correction',good,success)
        content={'title':c['title'],'trigger':f'{field} service-contract.json {c["title"]}','root_cause':failure['errors'][0],'attempted_action':c['fix'],'verification':f'Bundled contract checker returned exit 1 then exit 0; run IDs {first["id"]}, {second["id"]}.','category':c['category'],'affected_files':['service-contract.json'],'constraint':{'field':field,'expected':CONTRACT[field]},'verification_type':'controlled_subprocess','failure_run':first['id'],'success_run':second['id']}
        exp=engine.save_experience('lab-'+case+'-'+second['id'][4:],repo,env,'','controlled_test',c['category'],'resolved',content)
        return {'experience':exp,'failed_run':first,'passed_run':second,'stage':'learn','note':'Actual local failure and successful correction retained; cloud status is shown separately.'}
    if action=='predict':
        base=engine.analyze(request(case,c['repeat'],False)); withmem=engine.analyze(request(case,c['repeat'],True))
        candidate={**CONTRACT,field:c['repeat']};bad=run_check(candidate);fixed=run_check(CONTRACT)
        prior=save_run(engine.db,case,'held-out risky candidate',candidate,bad);after=save_run(engine.db,case,'human-approved correction',CONTRACT,fixed)
        return {'baseline':base,'with_memory':withmem,'candidate_run':prior,'corrected_run':after,'stage':'predict','note':'This controlled demonstration uses a repeat variation, not an independent production benchmark. Correction is fixed by the test harness, not executed from an LLM.'}
    raise ValueError('Unknown action')
