"""Credential-free benchmark with isolated storage; real checks, not cloud performance."""
import sys,json,statistics,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.app.config import Settings
from backend.app.models import Database
from backend.app.engine import Engine,static_checks,safe_context
from backend.app.demo import CASES,CONTRACT,request,run_check,execute_demo

def metrics(labels,preds,latencies):
    tp=sum(a and p for a,p in zip(labels,preds));tn=sum(not a and not p for a,p in zip(labels,preds));fp=sum(not a and p for a,p in zip(labels,preds));fn=sum(a and not p for a,p in zip(labels,preds))
    prec=tp/(tp+fp) if tp+fp else 0;rec=tp/(tp+fn) if tp+fn else 0
    return dict(accuracy=(tp+tn)/len(labels),precision=prec,recall=rec,f1=2*prec*rec/(prec+rec) if prec+rec else 0,false_positive_rate=fp/(fp+tn) if fp+tn else 0,mean_latency_ms=statistics.mean(latencies),confusion={'tp':tp,'tn':tn,'fp':fp,'fn':fn})

def main():
    settings=Settings(mode='demo',database_url='sqlite:///:memory:');db=Database(settings.database_url);engine=Engine(db,settings)
    # Retain only first reproduction/verified correction, never held-out candidate outcomes.
    for case in CASES:execute_demo(engine,case,'learn')
    cases=[]; labels=[]; preds={'Static checks':[],'Local rules, no memory':[],'Local rules + memory':[]};lat={k:[] for k in preds}
    for case,c in CASES.items():
        for variant,value in [('changed value',c['repeat']),('valid value',CONTRACT[c['field']])]:
            req=request(case,value);actual=run_check({**CONTRACT,c['field']:value});failure=not actual['passed'];labels.append(failure)
            t=time.perf_counter();sc=static_checks(safe_context(req));lat['Static checks'].append((time.perf_counter()-t)*1000);preds['Static checks'].append(bool(sc))
            baseline=engine.analyze(req.model_copy(update={'use_memory':False}),store=False);learned=engine.analyze(req,store=False)
            for label,r in [('Local rules, no memory',baseline),('Local rules + memory',learned)]:
                preds[label].append(r['risk']['level'] in ('high','critical'));lat[label].append(r['latency_ms'])
            cases.append({'case':case+' / '+variant,'actual_failure':failure,'actual_exit_code':actual['exit_code'],'baseline_risk':baseline['risk']['level'],'memory_risk':learned['risk']['level'],'memory_evidence_ids':learned['risk']['evidence_ids']})
    report={'status':'completed','title':'Controlled service-contract evaluation','generated_at':datetime.now(timezone.utc).isoformat(),'scenarios':len(labels),'approaches':{k:metrics(labels,v,lat[k]) for k,v in preds.items()},'cases':cases,'limitation':'Ten controlled checks across five toy contract types, balanced passing/failing. Memory learned a verified correction for each contract and assessed a distinct value and a valid control. Static check flags any matching signal; local rules flag high/critical only. This is a small mechanics test, not an independent external or live Hindsight/Groq benchmark. No evidence of production accuracy. Latency is machine-dependent.'}
    out=ROOT/'docs/benchmark_results.json';out.write_text(json.dumps(report,indent=2));print(json.dumps(report['approaches'],indent=2));print('Saved',out)
    table=['| Approach | Accuracy | Precision | Recall | F1 | False-positive rate | Mean latency (ms) |','|---|---:|---:|---:|---:|---:|---:|']
    for k,v in report['approaches'].items():table.append('| '+k+' | '+' | '.join(f'{v[f]*100:.1f}%' for f in ('accuracy','precision','recall','f1','false_positive_rate'))+f' | {v["mean_latency_ms"]:.2f} |')
    (ROOT/'docs/BENCHMARK_REPORT.md').write_text('# Local benchmark report\n\n'+report['generated_at']+'\n\n'+'\n'.join(table)+'\n\n**Limitations:** '+report['limitation']+'\n\nLive cloud benchmark: NOT RUN (credentials absent).\n')
if __name__=='__main__':main()
