"""Shared, read-only motor input contract; never authorizes live predictions."""
from collections import defaultdict
from v20_kabul import OUT, read, write, utc, norm
from v20_team_registry import team_id
from v20_replay import adapter
import hashlib
from bisect import bisect_left

class MotorInputs:
    def __init__(self, history, teams, dvm, leagues):
        if len({teams['as_of'], dvm['as_of'], leagues['as_of']}) != 1:
            raise ValueError('snapshot mismatch')
        self.now=utc(teams['as_of'])
        ids=[r['id'] for r in teams['rows']]
        if len(ids)!=len(set(ids)) or sorted(ids)!=sorted(dvm['eligible_fixture_ids']) or sorted(ids)!=sorted(leagues['eligible_fixture_ids']):
            raise ValueError('fixture mismatch')
        self.owner_scope190=teams.get('owner_scope190',False)
        if type(self.owner_scope190) is not bool:raise ValueError('Invalid owner scope')
        if 'history_view190' in teams:
            from v20_history_view190 import effective_history
            history=effective_history(history,teams['history_view190'])
        self.history=defaultdict(list)
        self.roster=set()
        for r in history:
            if utc(r['tarih'])>=self.now: raise ValueError('future history')
            self.history[r['lig']].append(dict(r))
            self.roster.update((r['lig'],r[s]) for s in ('ev','dep'))
        self.index={}
        self.adapted={}
        for league, rows in self.history.items():
            ordered=sorted(enumerate(rows),key=lambda item:utc(item[1]['tarih']))
            self.index[league]=([utc(row['tarih']) for _,row in ordered],ordered)
            self.adapted[league]=[adapter(row) for row in rows]
        self.fixtures={}
        for r in teams['rows']:
            if r['status']!='matched': continue
            league=r['league']; h=r['match']['home']['team']; a=r['match']['away']['team']
            if h==a or any((league,n) not in self.roster for n in (h,a)) or r['team_ids']!={'home':team_id(league,h),'away':team_id(league,a)}: raise ValueError('team mismatch')
            if utc(r['kickoff'])<=self.now: raise ValueError('expired fixture')
            self.fixtures[r['id']]=dict(lig=league,ev=h,dep=a,tarih=r['kickoff'])
    def get(self, ident, days):
        from datetime import timedelta
        if days not in (90,150,180): raise ValueError('unsupported window')
        r=self.fixtures[ident]; start=utc(r['tarih'])-timedelta(days=days)
        dates, ordered=self.index[r['lig']]
        selected=ordered[bisect_left(dates,start):bisect_left(dates,self.now)] if start<self.now else []
        selected=sorted(selected,key=lambda item:item[0])
        past=[dict(x) for _,x in selected]
        return dict(fixture=dict(r),history=past,olympus_fixture=adapter(r,False),olympus_history=[dict(self.adapted[r['lig']][i]) for i,_ in selected],production=False)

def main():
    h=read('v20_data/history.json'); t=read('v20_data/team_stage5.json'); d=read('v20_data/dvm_stage3.json'); l=read('v20_data/league_stage4.json')
    gate=MotorInputs(h,t,d,l); counts={}
    for days in (90,150,180):
        eligible=0
        for ident in gate.fixtures:
            x=gate.get(ident,days); f=x['fixture']; rows=x['history']
            eligible+=len(rows)>=30 and all(sum(n in (r['ev'],r['dep']) for r in rows)>=5 for n in (f['ev'],f['dep']))
        counts[str(days)]=eligible
    write(OUT/'motor_inputs_stage6.json',dict(production=False,live_verified=False,as_of=t['as_of'],matched=len(gate.fixtures),window_minimum_sample=counts,history_sha256=hashlib.sha256((OUT/'history.json').read_bytes()).hexdigest(),note='Offline input adapter only; legacy production runners not connected.'))
if __name__=='__main__': main()
