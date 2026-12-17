"""Paired Brier comparison, grouped by calendar week; research only."""
from collections import defaultdict
from datetime import date
from math import isfinite
from random import Random
from olympus_lab.config import GOAL_LINES
from v20_robust_goal_challenger import evaluate, MODELS

class PairedAudit:
    def __init__(self, split):
        self.split = date.fromisoformat(split)
        self.pending = None
        self.blocks = defaultdict(lambda: [0, 0.])
    def observe(self, day, league, model, probabilities, goals):
        if day < self.split: return
        if len(probabilities) != len(GOAL_LINES) or any(not isfinite(p) or not 0<=p<=1 for p in probabilities):
            raise ValueError('invalid probability')
        key = day, league, goals
        if model == MODELS[0]:
            if self.pending is not None: raise ValueError('incomplete previous match')
            self.pending = (key, probabilities, set())
            return
        if self.pending is None or self.pending[0] != key or model not in MODELS[1:] or model in self.pending[2]:
            raise ValueError('unpaired observation')
        _, base, seen = self.pending
        week = day.isocalendar()[:2]
        for line, p, b in zip(GOAL_LINES, probabilities, base):
            y = goals > line
            block = self.blocks[model, str(line), week]
            block[0] += 1; block[1] += (p-y)**2-(b-y)**2
        seen.add(model)
        if seen == set(MODELS[1:]): self.pending = None
    def report(self, repeats=2000):
        if self.pending is not None: raise ValueError('incomplete match')
        if repeats < 100: raise ValueError('too few resamples')
        rows=[]
        for model in MODELS[1:]:
            for line in GOAL_LINES:
                blocks=[v for (m,l,w),v in sorted(self.blocks.items()) if m==model and l==str(line)]
                n=sum(v[0] for v in blocks); k=len(blocks)
                interval=None
                if k>=12:
                    rng=Random(42); samples=[]
                    for _ in range(repeats):
                        draw=rng.choices(blocks,k=k)
                        samples.append(sum(v[1] for v in draw)/sum(v[0] for v in draw))
                    samples.sort(); interval=[samples[int(.025*repeats)],samples[int(.975*repeats)]]
                rows.append(dict(model=model,line=line,n=n,weeks=k,brier_delta=sum(v[1] for v in blocks)/n if n else None,exploratory_interval95=interval))
        return rows

def run(history, split):
    audit=PairedAudit(split)
    summary=evaluate(history,split,observer=audit.observe)
    return dict(research_only=True,reused_evaluation_period=True,baseline=MODELS[0],summary=summary,paired=audit.report(),limitations='Calendar-week bootstrap; exploratory, not adjusted for multiple comparisons or repeated model selection; no promotion decision.')
