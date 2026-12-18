"""Disposable deterministic service contract checks. No network, shell or credentials."""
import json,sys
config=json.load(sys.stdin)
contract={'listen_port':8080,'readiness_path':'/ready','runtime_profile':'python3.12','migration_version':4,'worker_queue':'critical-jobs'}
errors=[]
for name,expected in contract.items():
    if config.get(name)!=expected:errors.append(f'{name}: configured {config.get(name)!r}; expected {expected!r} from isolated service contract')
print(json.dumps({'passed':not errors,'errors':errors,'checks':len(contract)}))
sys.exit(1 if errors else 0)
