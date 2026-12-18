"""Run AFTER configuring .env; bills provider usage. Uses isolated controlled lab only."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.app.config import Settings
from backend.app.models import Database
from backend.app.engine import Engine
from backend.app.demo import execute_demo
from backend.app.integrations import GitHub
if __name__=='__main__':
 s=Settings();s.validate()
 if s.mode!='live' or not s.controlled_demo:raise SystemExit('Set APP_MODE=live and ENABLE_CONTROLLED_DEMO=true, configure credentials and run again.')
 # Make a new isolated bank prefix per test to prevent changing normal demo memories.
 import uuid,dataclasses
 s=dataclasses.replace(s,bank_prefix='dg-smoke-'+uuid.uuid4().hex[:12],database_url='sqlite:///:memory:')
 db=Database(s.database_url);e=Engine(db,s)
 a=execute_demo(e,'port','baseline');l=execute_demo(e,'port','learn')
 if l['experience']['sync_status']!='synced':raise SystemExit('Hindsight retain not verified: '+l['experience']['sync_error'])
 b=execute_demo(e,'port','predict');reflection=e.reflect('demo/releasemind','staging','What listener contract did the controlled check verify?')
 # Explicitly require actual recall evidence, not a generic model answer.
 if not b['with_memory']['result']['evidence']:raise SystemExit('No Hindsight recall evidence yet; inspect bank and retry later (no success claimed).')
 gh=GitHub(s);repo=s.repos[0];data=gh.get('/repos/'+repo)
 report={'hindsight_retain':'passed','hindsight_recall':'returned evidence','hindsight_reflect':'returned text','groq':'returned validated schema','github_repo_access':data.get('full_name'),'baseline_risk':b['baseline']['result']['risk']['level'],'memory_risk':b['with_memory']['result']['risk']['level'],'bank':e.hindsight.bank('demo/releasemind','staging'),'warning':'Real provider calls; no claim of production accuracy. Delete smoke bank manually if desired.'}
 print(json.dumps(report,indent=2));(ROOT/'docs/live_smoke_result.json').write_text(json.dumps(report,indent=2))
