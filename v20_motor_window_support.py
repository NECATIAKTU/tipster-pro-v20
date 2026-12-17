"""Additive offline 365-day input adapter; original engines unchanged."""
from datetime import timedelta
from bisect import bisect_left
from v20_motor_inputs import MotorInputs
from v20_replay import adapter
from v20_kabul import utc

class ExtendedMotorInputs(MotorInputs):
    def get(self, ident, days):
        if days != 365:
            return super().get(ident, days)
        r = self.fixtures[ident]
        start = utc(r['tarih']) - timedelta(days=days)
        dates, ordered = self.index[r['lig']]
        selected = sorted(ordered[bisect_left(dates,start):bisect_left(dates,self.now)], key=lambda x:x[0]) if start < self.now else []
        return dict(fixture=dict(r), history=[dict(x) for _,x in selected], olympus_fixture=adapter(r,False), olympus_history=[dict(self.adapted[r['lig']][i]) for i,_ in selected], production=False)

def coverage(gate):
    out={}
    for days in (90,150,180,365):
        n=0
        for ident in gate.fixtures:
            x=gate.get(ident,days); f=x['fixture']; rows=x['history']
            n += len(rows)>=30 and all(sum(t in (r['ev'],r['dep']) for r in rows)>=5 for t in (f['ev'],f['dep']))
        out[str(days)]=n
    return dict(research_only=True, matched=len(gate.fixtures), coverage=out)
