import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from mersin_lab.shared_history import merge_history, recover
NOW = datetime(2026,12,15,tzinfo=timezone.utc)
def row(league='ger.3', day=1, hg=2, source='DVM'):
    return dict(lig=league, ev='Alpha', dep='Beta', tarih=f'2026-10-{day:02}T12:00:00Z',ev_gol=hg,dep_gol=1,kaynaklar=[source])
class SharedHistory(unittest.TestCase):
    def test_recover(self):
        a,r=merge_history([], [row(),row()],now=NOW); self.assertEqual(len(a),1); self.assertEqual(r['added'],1)
    def test_conflict(self):
        a,r=merge_history([], [row(),row(hg=4)],now=NOW); self.assertEqual(a,[]); self.assertEqual(r['conflict'],1)
    def test_preserve_local(self):
        local=[dict(row(),id='1')]; a,r=merge_history(local,[row(hg=3),row(day=2)],now=NOW); self.assertEqual(a[0],local[0]); self.assertEqual(r['added'],1)
    def test_league_scope(self):
        a,r=merge_history([], [row(),row('ger.2')],now=NOW); self.assertEqual(len(a),2)
    def test_unapproved(self):
        a,r=merge_history([], [row(source='UNKNOWN')],now=NOW); self.assertEqual(a,[])
    def test_future(self):
        r=row(); r['tarih']='2027-01-01T00:00:00Z'; self.assertEqual(merge_history([], [r],now=NOW)[0],[])
    def test_optional_failure(self):
        with patch('mersin_lab.shared_history.read',side_effect=OSError('offline')):
            self.assertEqual(recover([row()])[0],[row()])

    def test_provider_identity_quarantine(self):
        raw=dict(row(), id='blocked-provider-id')
        a,r=merge_history([], [raw,row(day=2)],blocked={'blocked-provider-id'},now=NOW)
        self.assertEqual(len(a),1); self.assertEqual(r['rejected'],1)
    def test_iterator_preserves_existing_history(self):
        local=[dict(row(),id='existing')]
        a,r=merge_history(iter(local),[row(day=2)],now=NOW)
        self.assertEqual(a[0],local[0]); self.assertEqual(len(a),2)
    def test_iterator_fallback(self):
        local=[row()]
        with patch('mersin_lab.shared_history.read',side_effect=OSError('offline')):
            self.assertEqual(recover(iter(local))[0],local)
