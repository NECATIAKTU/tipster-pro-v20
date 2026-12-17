"""Read-only local source inventory, including the cached Brazil recovery."""
import json
from collections import Counter
from pathlib import Path
from v20_archive_goal_recovery import FILES,load,prepare,merge,evaluate
from v20_gap_open_json import align_archive
from v20_gap_inventory import inventory
from v20_kabul import write

def run(root=Path('.')):
    def read(p): return json.loads((root/p).read_text(encoding='utf8'))
    bank=read('dunya_veri_merkezi/veri_bankasi.json'); central=read('v20_data/history.json')
    base,rows,counts=prepare(central,bank)
    ext,archive_counts=merge(rows,[load(root/'v20_data'/p) for p in FILES],bank)
    ext,brazil_counts=merge(ext,[align_archive(read('v20_data/open_brazil_partial_stage10.json'))],bank)
    covered,_=evaluate(ext,set(base),relaxed=True)
    duplicates={}
    for p in ('open_verified_stage7.json','open_reference_stage7.json'):
        archive=read('v20_data/'+p)
        if archive['production'] is not False or archive['count']!=len(archive['records']): raise ValueError('invalid reference inventory')
        # Comparison only: never promote or modify this reference bank.
        _,counts2=merge(ext,[dict(records=[dict(r,research_eligible=True) for r in archive['records']])],bank)
        duplicates[p]=counts2
    gap=inventory(ext,set(base)-covered)
    report=dict(research_only=True,production=False,source_counts=dict(dvm=len(bank['gecmis']),central=len(central),mersin=len(read('mersin_lab/mersin_kalici_arsiv.json')['maclar']),goal_bank=len(read('gol_veri_bankasi_v2.json')['maclar'])),central_provenance=dict(Counter(s for r in central for s in r['kaynaklar'])),dvm_sources=dict(Counter(r['kaynak'] for r in bank['gecmis'].values())),clean_targets=len(base),combined_history=len(ext),covered=len(covered),remaining=gap,reference_overlap=duplicates,archive_counts=archive_counts,brazil_counts=brazil_counts,preparation_counts=counts)
    write(root/'V20_PLAN_10_LOCAL_BANK_AUDIT.json',report)
    return report
if __name__=='__main__':
    r=run(); print(r['covered'],r['remaining']['remaining'],r['reference_overlap'])
