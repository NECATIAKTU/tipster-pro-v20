import unittest
from test_v20_settlement_guard import SettlementGuard
from v20_lists import settle

class ResultGuard(unittest.TestCase):
    def test_malformed_locks_isolated(self):
        fixture=SettlementGuard(); fixture.setUp()
        row=fixture.row
        bad=[None,{},dict(row,id=[]),dict(row,engine=''),dict(row,kickoff='bad'),dict(row,locked_at='bad'),{k:v for k,v in row.items() if k!='choice'}]
        for item in bad:
            with self.subTest(item=item):
                locks={'bad':item,'good':row}
                self.assertEqual(settle(locks,fixture.result,fixture.now),settle({'good':row},fixture.result,fixture.now))
                self.assertIs(locks['bad'],item)
