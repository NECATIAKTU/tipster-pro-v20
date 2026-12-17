"""Date-only bank to original date-independent consumers; offline, no publication."""
from collections import Counter
from datetime import date
from v20_motor_bank_adapter import MotorBankAdapter
from v20_global_data_hub import build
from v20_global_bank_support import inventory
from v20_kabul import read, utc, write, OUT
from motor_ulke_filtresi import sahip, DAGILIM
from mersin_lab import motorlar as mm

CONSUMERS={'PUSULA X':lambda rows,h,a:mm.pusula(rows), 'ATLAS X':mm.atlas, 'TEMPO X':lambda rows,h,a:mm.tempo(rows)}

def deliver(adapter, motor, fixture, cutoff, days):
    league=fixture['lig']
    if sahip(league)!=motor: raise ValueError('owner mismatch')
    if date.fromisoformat(cutoff)>utc(fixture['tarih']).date(): raise ValueError('future cutoff')
    rows=adapter.get(motor,league,cutoff,days)
    h=[r for r in rows if r['ev'].casefold()==fixture['ev'].casefold()]
    a=[r for r in rows if r['dep'].casefold()==fixture['dep'].casefold()]
    fn=CONSUMERS.get(motor)
    p=fn(rows,h,a) if fn else None
    return dict(history=len(rows),home=len(h),away=len(a),status=('INPUT_ONLY' if fn is None else 'INSUFFICIENT' if p is None else 'CALCULATED'),production=False,publish=False)

def main():
    t=read('v20_data/team_stage5.json'); cutoff=utc(t['as_of']).date().isoformat()
    base,_=inventory(read('v20_data/history.json'),[],{})
    old,new=MotorBankAdapter(base),MotorBankAdapter(build(cutoff)['records'])
    totals={m:Counter() for m in DAGILIM}
    for r in t['rows']:
        if r['status']!='matched': continue
        m=sahip(r['league'])
        if m not in totals: continue
        f=dict(lig=r['league'],ev=r['match']['home']['team'],dep=r['match']['away']['team'],tarih=r['kickoff'])
        a,b=[deliver(x,m,f,cutoff,180) for x in (old,new)]
        c=totals[m]; c['fixtures']+=1; c['before_calculated']+=a['status']=='CALCULATED'; c['after_calculated']+=b['status']=='CALCULATED'; c['more_history']+=b['history']>a['history']; c['less_history']+=b['history']<a['history']; c['input_only']+=b['status']=='INPUT_ONLY'
    result=dict(cutoff=cutoff,window=180,production=False,motors={m:dict(c) for m,c in totals.items()})
    write(OUT/'stage165_consumer_bridge.json',result); print(result)
if __name__=='__main__': main()
