"""Read-only coverage diagnosis, with equivalent alias normalization on both sides."""
import json
from pathlib import Path
from collections import Counter
from v20_global_bank_support import inventory, EXTRA, ALIASES
from v20_global_identity_audit import main as audit
from v20_global_identity_repair import main as repair
from v20_global_data_hub import build
from v20_motor_bank_adapter import MotorBankAdapter
from motor_ulke_filtresi import DAGILIM, sahip

def run(cutoff='2026-12-14'):
    root=Path(__file__).parent/'v20_data'
    history=json.loads((root/'history.json').read_text())
    candidates={(c['league'],c['alternative'].casefold(),c['existing']) for c in audit()['candidates']}
    mapping={(l,a):b.casefold() for l,a,b in {(l,a.casefold(),b) for l,pairs in EXTRA.items() for a,b in pairs}&candidates}
    mapping.update({(c['league'],c['alternative']):c['existing'].casefold() for c in repair()['approved']})
    mapping.update({('eng.1',a.casefold()):b.casefold() for a,b in ALIASES.items()})
    raw,_=inventory(history,[],{}); normalized,_=inventory(history,[],mapping)
    feeds=[MotorBankAdapter(r) for r in (raw,normalized,build(cutoff)['records'])]
    sources={m:[] for m in DAGILIM}
    for p in sorted(root.glob('open*.json')):
        rows=json.loads(p.read_text()).get('records',[])
        for m in DAGILIM:
            dates=[r['match_date'] for r in rows if sahip(r['league'])==m]
            if dates: sources[m].append(dict(file=p.name,raw=len(dates),first=min(dates),last=max(dates)))
    result={}
    for m in DAGILIM:
        leagues={l for f in feeds for owner,l in f.feed.index if owner==m}
        windows={}
        for d in (90,150,180,365):
            counts=[sum(len(f.get(m,l,cutoff,d)) for l in leagues) for f in feeds]
            windows[str(d)]=dict(raw=counts[0],normalized=counts[1],hub=counts[2],net=counts[2]-counts[1])
        result[m]=dict(windows=windows,sources=sources[m])
    return dict(cutoff=cutoff,production=False,motors=result)
if __name__=='__main__': print(json.dumps(run(),indent=2))
