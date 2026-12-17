import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from olympus_lab import mersin_history_bridge as bridge

class RecoveryTests(unittest.TestCase):
    def test_same_league_missing_match_recovered_and_conflict_preserved(self):
        existing = dict(id='existing', league='ger.3', home='Alpha', away='Beta', date='2026-10-01', home_goals=2, away_goals=1)
        def raw(day, hg=2):
            return dict(lig='ger.3', ev='Alpha', dep='Beta', tarih=f'2026-10-{day:02}T12:00:00Z', ev_gol=hg, dep_gol=1)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive.json'
            p.write_text(json.dumps({'maclar':[raw(1),raw(1,3),raw(8),raw(15),raw(15,3)]}))
            with patch.object(bridge,'SOURCE',p):
                result, report=bridge.merge_mersin_history([existing], now=datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(result[0],existing)
        self.assertEqual(len(result),2)
        self.assertEqual(result[1]['date'],'2026-10-08')
        self.assertEqual(report['duplicates'],1)
        self.assertEqual(report['conflicts'],2)
    def test_quarantine_retained(self):
        raw=dict(lig='ger.3',ev='Alpha',dep='Beta',tarih='2026-10-08T12:00:00Z',ev_gol=2,dep_gol=1)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive.json'; p.write_text(json.dumps({'maclar':[raw]}))
            with patch.object(bridge,'SOURCE',p):
                result,_=bridge.merge_mersin_history([],blocked={'ger 3|2026-10-08|alpha|beta'},now=datetime(2026,12,15,tzinfo=timezone.utc))
        self.assertEqual(result,[])
