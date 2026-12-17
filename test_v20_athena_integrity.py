import unittest
from unittest.mock import patch
from olympus_lab import athena_x, athena_x_v2

class AthenaIntegrity(unittest.TestCase):
    def test_invalid_metadata_each_side(self):
        for field, value in [('n',float('nan')),('n',float('inf')),('age_days',float('nan')),('age_days',float('inf')),('n',True),('age_days',-1)]:
            for side in ('home_xg','away_xg'):
                data={k:dict(n=10,age_days=2,xg=2.,xga=1.) for k in ('home_xg','away_xg')}
                data[side][field]=value
                h,a,d=athena_x.xg_adjustment({'external_data':dict(xg_available=True,**data)},1.4,1.1,.4)
                self.assertEqual((h,a,d['xg_status']),(1.4,1.1,'INVALID_DATA'))
    def test_valid_metadata(self):
        data={k:dict(n=10,age_days=2,xg=2.,xga=1.) for k in ('home_xg','away_xg')}
        h,a,d=athena_x.xg_adjustment({'external_data':dict(xg_available=True,**data)},1.4,1.1,.4)
        self.assertTrue(d['xg_connected']);self.assertGreater(h,1.4)
    def test_unseen_team_fallback(self):
        training=dict(history_count=100,home_training=[None]*30,away_training=[None]*30,teams={'a':[1,2,3]})
        with patch.object(athena_x_v2,'training_data',return_value=training), patch.object(athena_x,'calculate',return_value={'diagnostics':{}}), patch.object(athena_x_v2,'fit_regression') as fit:
            result=athena_x_v2.calculate({},history=[],fixture={'home_key':'a','away_key':'b'})
            self.assertEqual(result['diagnostics']['training_status'],'INSUFFICIENT_TEAM_HISTORY');fit.assert_not_called()
