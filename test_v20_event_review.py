import unittest
from v20_event_review import review
from v20_kabul import normalize
class EventReview(unittest.TestCase):
    def setUp(self):
        self.a=dict(id='123',lig='eng.1',ev='A',dep='B',tarih='2026-11-01T12:00Z',ev_gol=2,dep_gol=1)
        self.b=dict(self.a,id='eng.1|123',tarih='2026-11-01T14:00Z')
        self.group=[[normalize(self.a,'MERSIN'),normalize(self.b,'V18_ESPN')]]
    def test_same_id(self):
        r=review(self.group,[self.a],[self.b])[0]; self.assertEqual(r['event_id'],'123'); self.assertFalse(r['promoted'])
    def test_different_id(self):
        self.assertIsNone(review(self.group,[self.a],[dict(self.b,id='eng.1|124')])[0]['event_id'])
    def test_missing(self):
        self.assertIsNone(review(self.group,[self.a],[])[0]['event_id'])
    def test_wrong_league(self):
        self.assertIsNone(review(self.group,[self.a],[dict(self.b,id='eng.2|123')])[0]['event_id'])
