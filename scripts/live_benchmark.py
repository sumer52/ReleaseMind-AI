"""Optional, billable live Groq + Hindsight evaluation on controlled held-out variations."""
import sys,json,argparse,uuid,dataclasses,statistics,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.app.config import Settings
from backend.app.models import Database
from backend.app.engine import Engine,static_checks,safe_context
from backend.app.demo import CASES,CONTRACT,request,run_check,execute_demo
from scripts.benchmark import metrics

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--cases',type=int,default=2,choices=range(1,6));ap.add_argument('--confirm-provider-usage',action='store_true');args=ap.parse_args()
 if not args.confirm_provider_usage:ap.error('Confirm billable API usage with --confirm-provider-usage')
 settings=Settings();settings.validate()
 if settings.mode!='live':raise SystemExit('Configure .env and APP_MODE=live')
 settings=dataclasses.replace(settings,bank_prefix='dg-bench-'+uuid.uuid4().hex[:12],database_url='sqlite:///:memory:')
 engine=Engine(Database(settings.database_url),settings);labels=[];preds={k:[] for k in ['Static checks','Groq without memory','Groq with Hindsight']};lat={k:[] for k in preds};cases=[]
 for case in list(CASES)[:args.cases]:
  retained=execute_demo(engine,case,'learn')['experience'];assert retained['sync_status']=='synced',retained['sync_error']
 for case in list(CASES)[:args.cases]:
  c=CASES[case]
  for v in (c['repeat'],CONTRACT[c['field']]):
   req=request(case,v);truth=run_check({**CONTRACT,c['field']:v});labels.append(not truth['passed']);start=time.perf_counter();preds['Static checks'].append(bool(static_checks(safe_context(req))));lat['Static checks'].append((time.perf_counter()-start)*1000)
   without=engine.analyze(req.model_copy(update={'use_memory':False}),store=False);withmem=engine.analyze(req,store=False)
   if not withmem['evidence']:raise RuntimeError('Recall returned no evidence; do not claim successful memory benchmark. Check memory indexing.')
   for k,r in [('Groq without memory',without),('Groq with Hindsight',withmem)]:preds[k].append(r['risk']['level'] in ('high','critical'));lat[k].append(r['latency_ms'])
   cases.append({'case':case,'value':v,'actual_failed':not truth['passed'],'baseline_risk':without['risk']['level'],'memory_risk':withmem['risk']['level'],'evidence_count':len(withmem['evidence'])})
 report={'status':'completed','generated_at':datetime.now(timezone.utc).isoformat(),'model':settings.groq_model,'cases':cases,'approaches':{k:metrics(labels,v,lat[k]) for k,v in preds.items()},'limitation':'Small controlled contract benchmark, not prospective representative production testing. No evaluation outcomes retained. Review retrieved evidence and score recommendations manually.'}
 (ROOT/'docs/live_benchmark_results.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
