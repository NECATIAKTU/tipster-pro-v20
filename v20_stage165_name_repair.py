from v20_global_data_hub import build
from v20_motor_bank_adapter import MotorBankAdapter
from v20_all_owner_bridge import deliver
from collections import Counter
import json
from v20_kabul import norm
# Explicit same-club spelling variants, no fuzzy matching.
pairs={'fc famalicao':'fc famalicão','c.d. nacional':'cd nacional','fc alverca':'alverca','fc arouca':'arouca','cf estrela da amadora':'estrela','cs marítimo':'maritimo','gd estoril praia':'estoril','gil vicente fc':'gil vicente','rio ave fc':'rio ave','cd santa clara':'santa clara','sporting clube de braga':'braga','sporting clube de portugal':'sporting cp','vitória de guimaraes':'vitória guimarães'}
# Reject aliases if both names appear as opponents or on same date with incompatible matches.
def repair(rows):
 out={}; conflicts=set(); changed=0
 for original in rows:
  r=dict(original)
  if r['league']=='por.1':
   for k in ('home','away'): r[k]=pairs.get(r[k],r[k])
  changed+=r!=original
  k=tuple(r[x] for x in ('league','match_date','home','away'))
  if r['home']==r['away']: raise ValueError('self match')
  if k in out and any(out[k][x]!=r[x] for x in ('home_goals','away_goals')): conflicts.add(k)
  out[k]=r
 if conflicts: raise ValueError(str(conflicts))
 return list(out.values()),changed
def main():
    rows=build('2026-12-14')['records']; failed=json.load(open('v20_data/stage165_failed_name_audit.json'))['rows']
    new,changed=repair(rows); bank=MotorBankAdapter(new); recovered=[]
    for r in failed:
     l=r['league']; h,a=r['home'],r['away']; d=r['date']; f=dict(lig=l,ev=pairs.get(h,h) if l=='por.1' else h,dep=pairs.get(a,a) if l=='por.1' else a,tarih=d+'T00:00:00+00:00')
     p=deliver(bank,r['motor'],f,d)
     if p['status']=='CALCULATED': recovered.append(r)
    print(len(rows),len(new),changed,len(recovered)); print(recovered)
    json.dump(dict(production=False,aliases=pairs,league='por.1',input_rows=len(rows),output_rows=len(new),changed_rows=changed,recovered=recovered,remaining=len(failed)-len(recovered)),open('v20_data/stage165_name_repair.json','w'),ensure_ascii=False,indent=2)

if __name__=="__main__": main()
