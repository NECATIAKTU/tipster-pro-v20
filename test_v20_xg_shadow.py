import unittest
from datetime import date
from v20_xg_shadow import compare,over,compare_age_windows
class ShadowTest(unittest.TestCase):
 def setUp(self):
  self.rows=[dict(match_id='h'+str(i),date=date(2025,1,i),team_id='a',venue='home',xg=2.,xga=1.) for i in range(1,6)]+[dict(match_id='a'+str(i),date=date(2025,1,i),team_id='b',venue='away',xg=1.,xga=2.) for i in range(1,6)]
  self.m=dict(match_id='m',date='2025-01-06',home_id='a',away_id='b',identity_verified=True,baseline_frozen=True,final_verified=True,total_goals=3,baseline_mean=2.)
 def test_pair(self):
  r=compare(self.rows,[self.m]);self.assertEqual(r['paired_matches'],1);self.assertLess(r['lines']['2.5']['delta'],0);self.assertFalse(r['promotion_allowed'])
 def test_zero_weight(self): self.assertEqual(compare(self.rows,[self.m],weight=0)['lines']['2.5']['delta'],0)
 def test_no_future(self):
  self.m['date']='2025-01-05';self.assertEqual(compare(self.rows,[self.m])['paired_matches'],0)
 def test_unverified(self):
  self.m['identity_verified']=False;self.assertEqual(compare(self.rows,[self.m])['skipped'],1)
 def test_duplicate(self): self.assertRaises(ValueError,compare,self.rows,[self.m,self.m])
 def test_order(self): self.assertGreater(over(3,1.5),over(3,6.5))
 def test_invalid(self): self.assertRaises(ValueError,over,float('nan'),2.5)

 def test_invalid_line(self): self.assertRaises(ValueError,over,2,2.0)
 def test_iterator(self): self.assertEqual(compare(iter(self.rows),[self.m])['paired_matches'],1)
 def test_empty_report(self):
  r=compare([],[]);self.assertIsNone(r['paired_coverage']);self.assertIsNone(r['lines']['2.5']['shadow_log_loss']);self.assertFalse(r['promotion_allowed'])
 def test_outcome_support(self):
  r=compare(self.rows,[self.m]);self.assertEqual(r['lines']['2.5']['positive_outcomes'],1);self.assertEqual(r['lines']['3.5']['negative_outcomes'],1);self.assertFalse(r['lines']['2.5']['both_outcomes_observed'])
 def test_log_loss_zero_weight(self):
  r=compare(self.rows,[self.m],weight=0);self.assertEqual(r['lines']['2.5']['log_loss_delta'],0)
 def test_skip_breakdown(self):
  m2=dict(self.m,match_id='m2',date='2025-01-02');m3=dict(self.m,match_id='m3',final_verified=False)
  r=compare(self.rows,[self.m,m2,m3]);self.assertEqual(r['skip_reasons'],{'insufficient_history':1,'unverified_match':1});self.assertAlmostEqual(r['paired_coverage'],1/3)
 def test_window_empty(self): self.assertRaises(ValueError,compare,[],[],window=0)

 def test_tiny_tail(self):
  from decimal import Decimal, localcontext
  from math import factorial
  with localcontext() as ctx:
   ctx.prec=80
   for mean in (.001,.01,.1,1.,7.,30.):
    d=Decimal(str(mean))
    for line in (1.5,2.5,3.5,4.5,5.5,6.5):
     expected=float(sum(d**k/Decimal(factorial(k)) for k in range(int(line)+1,200))*(-d).exp())
     self.assertGreater(over(mean,line),0)
     self.assertAlmostEqual(over(mean,line)/expected,1.,places=12)
 def test_tail_monotonic_grid(self):
  for mean in (0,.001,.01,.1,1,3,7,15,30):
   ps=[over(mean,line) for line in (1.5,2.5,3.5,4.5,5.5,6.5)]
   self.assertEqual(ps,sorted(ps,reverse=True))
  for line in (1.5,2.5,3.5,4.5,5.5,6.5):
   ps=[over(mean,line) for mean in (0,.001,.01,.1,1,3,7,15,30)]
   self.assertEqual(ps,sorted(ps))

 def test_stale_history(self):
  m=dict(self.m,date='2025-09-01')
  self.assertEqual(compare(self.rows,[m])['paired_matches'],0)
  self.assertEqual(compare(self.rows,[m],max_age_days=None)['paired_matches'],1)
 def test_age_boundary(self):
  self.assertEqual(compare(self.rows,[self.m],max_age_days=5)['paired_matches'],1)
  self.assertEqual(compare(self.rows,[self.m],max_age_days=4)['paired_matches'],0)
 def test_age_validation(self):
  for value in (0,-1,True,1.5):
   with self.assertRaises(ValueError): compare([],[],max_age_days=value)
 def test_age_report(self):
  for days in (90,150,180):
   self.assertEqual(compare(self.rows,[self.m],max_age_days=days)['max_age_days'],days)

 def test_common_age_cohort(self):
  older=dict(self.m,match_id='older',date='2025-05-01')
  r=compare_age_windows(iter(self.rows),iter([self.m,older]))
  self.assertEqual(r['coverage_by_window'],{'90':.5,'150':1.,'180':1.})
  self.assertEqual(r['common_matches'],1)
  self.assertFalse(r['promotion_allowed'])
  for report in r['common_cohort'].values():
   self.assertEqual(report['paired_match_ids'],['m'])
   self.assertEqual(report['lines']['2.5']['baseline_brier'],r['common_cohort']['90']['lines']['2.5']['baseline_brier'])
 def test_common_empty(self):
  r=compare_age_windows([], [self.m])
  self.assertEqual(r['common_matches'],0)
  self.assertEqual(r['common_coverage'],0)
  self.assertIsNone(r['common_cohort']['90']['lines']['2.5']['delta'])
 def test_common_duplicate(self):
  with self.assertRaises(ValueError): compare_age_windows(self.rows,[self.m,self.m])
 def test_common_no_candidates(self):
  r=compare_age_windows([],[])
  self.assertIsNone(r['common_coverage'])
  self.assertFalse(r['promotion_allowed'])

 def test_calibration_bias(self):
  r=compare(self.rows,[self.m])
  for line in (1.5,2.5,3.5,4.5,5.5,6.5):
   v=r['lines'][str(line)]
   observed=float(3>line)
   self.assertEqual(v['observed_rate'],observed)
   self.assertAlmostEqual(v['baseline_mean_probability'],over(2.,line))
   self.assertAlmostEqual(v['baseline_calibration_bias'],over(2.,line)-observed)
   self.assertAlmostEqual(v['shadow_calibration_bias'],v['shadow_mean_probability']-observed)
 def test_calibration_empty(self):
  for v in compare([],[])['lines'].values():
   for k in ('observed_rate','baseline_mean_probability','shadow_mean_probability','baseline_calibration_bias','shadow_calibration_bias'):
    self.assertIsNone(v[k])
 def test_calibration_zero_weight(self):
  for v in compare(self.rows,[self.m],weight=0)['lines'].values():
   self.assertEqual(v['baseline_calibration_bias'],v['shadow_calibration_bias'])

 def test_reliability_cancellation(self):
  from v20_xg_shadow import reliability
  r=reliability([(0.1,1),(0.9,0)])
  self.assertAlmostEqual(r['ece'],.9)
  self.assertEqual([b['count'] for b in r['bins']],[1,0,0,0,1])
 def test_reliability_boundaries(self):
  from v20_xg_shadow import reliability
  r=reliability([(p,0) for p in (0,.2,.4,.6,.8,1)])
  self.assertEqual([b['count'] for b in r['bins']],[1,1,1,1,2])
 def test_reliability_empty(self):
  for v in compare([],[])['lines'].values():
   self.assertIsNone(v['shadow_reliability']['ece'])
   self.assertTrue(all(b['bias'] is None for b in v['shadow_reliability']['bins']))
 def test_reliability_zero_weight(self):
  for v in compare(self.rows,[self.m],weight=0)['lines'].values():
   self.assertEqual(v['baseline_reliability'],v['shadow_reliability'])

 def test_paired_detail_mixed(self):
  from v20_xg_shadow import paired_brier_detail
  r=paired_brier_detail([(0.,1.,1),(0.,1.,0),(.5,.5,1)])
  self.assertEqual((r['improved'],r['worsened'],r['unchanged']),(1,1,1))
  self.assertEqual(r['mean_delta'],0)
  self.assertEqual(r['sample_sd'],1)
 def test_paired_detail_empty(self):
  from v20_xg_shadow import paired_brier_detail
  r=paired_brier_detail([]);self.assertIsNone(r['sample_sd']);self.assertIsNone(r['mean_delta'])
 def test_paired_detail_invalid(self):
  from v20_xg_shadow import paired_brier_detail
  for p in (-1,2,float('nan'),True):
   with self.assertRaises(ValueError): paired_brier_detail([(p,.5,1)])
 def test_paired_detail_report(self):
  for v in compare(self.rows,[self.m],weight=0)['lines'].values():
   r=v['paired_brier_detail'];self.assertEqual(r['unchanged'],1);self.assertEqual(r['mean_delta'],v['delta']);self.assertIsNone(r['sample_sd'])

 def test_target_history_backdated(self):
  rows=[dict(r) for r in self.rows];rows[0]['match_id']='m'
  with self.assertRaisesRegex(ValueError,'target/history identity conflict'): compare(rows,[self.m])
 def test_target_history_wrong_team(self):
  rows=self.rows+[dict(match_id='m',date=date(2025,1,6),team_id='other',venue='home',xg=1.,xga=2.)]
  with self.assertRaisesRegex(ValueError,'target/history identity conflict'): compare(rows,[self.m])
 def test_target_history_same_day_excluded(self):
  rows=self.rows+[dict(match_id='m',date=date(2025,1,6),team_id='a',venue='home',xg=20.,xga=0.)]
  self.assertEqual(compare(rows,[self.m]),compare(self.rows,[self.m]))

 def test_canonical_target_ids(self):
  for field in ("match_id", "home_id", "away_id"):
   for invalid in (True, 1, [], " ", " a", "a\u200b", "a\x00"):
    with self.subTest(field=field, invalid=invalid):
     with self.assertRaises(ValueError): compare(self.rows,[dict(self.m, **{field:invalid})])

 def test_shared_probability_calculation(self):
  from unittest.mock import patch
  with patch("v20_xg_shadow.over", wraps=over) as mocked:
   result=compare(self.rows,[self.m])
  self.assertEqual(mocked.call_count,13)  # 12 metric probabilities + baseline validation
  for line in (1.5,2.5,3.5,4.5,5.5,6.5):
   m=result["lines"][str(line)]
   self.assertEqual(m["baseline_brier"],(m["baseline_mean_probability"]-float(3>line))**2)
   self.assertEqual(m["shadow_brier"],(m["shadow_mean_probability"]-float(3>line))**2)

 def test_chronological_holdout(self):
  from v20_xg_shadow import chronological_holdout
  later=dict(self.m,match_id='later',date='2025-01-07')
  a=chronological_holdout(self.rows,[later,self.m],cutoff='2025-01-07',min_training_matches=1)
  b=chronological_holdout(self.rows,[dict(later,total_goals=0),self.m],cutoff='2025-01-07',min_training_matches=1)
  self.assertEqual(a['training_scores'],b['training_scores'])
  self.assertEqual(a['selected_age_days'],180)
  self.assertEqual(a['selected_age_days'],b['selected_age_days'])
  self.assertEqual(a['holdout']['paired_match_ids'],['later'])
  self.assertFalse(a['promotion_allowed'])
  self.assertNotEqual(a['holdout']['lines']['2.5']['shadow_brier'],b['holdout']['lines']['2.5']['shadow_brier'])
 def test_chronological_holdout_empty_training(self):
  from v20_xg_shadow import chronological_holdout
  r=chronological_holdout(self.rows,[self.m],cutoff='2025-01-06')
  self.assertIsNone(r['selected_age_days']);self.assertIsNone(r['holdout'])
 def test_chronological_holdout_duplicate(self):
  from v20_xg_shadow import chronological_holdout
  with self.assertRaises(ValueError): chronological_holdout(self.rows,[self.m,dict(self.m,date='2025-01-08')],cutoff='2025-01-07',min_training_matches=1)
 def test_chronological_holdout_empty_later(self):
  from v20_xg_shadow import chronological_holdout
  r=chronological_holdout(self.rows,[self.m],cutoff='2025-01-07',min_training_matches=1)
  self.assertEqual(r['holdout']['paired_matches'],0)
  self.assertIsNone(r['holdout']['lines']['2.5']['shadow_brier'])

 def test_holdout_minimum_training_default(self):
  from v20_xg_shadow import chronological_holdout
  r=chronological_holdout(self.rows,[self.m],cutoff='2025-01-07')
  self.assertIsNone(r['selected_age_days']);self.assertEqual(r['sample_status'],'insufficient_training')
 def test_holdout_minimum_later(self):
  from v20_xg_shadow import chronological_holdout
  later=dict(self.m,match_id='later',date='2025-01-07')
  r=chronological_holdout(self.rows,[self.m,later],cutoff='2025-01-07',min_training_matches=1,min_holdout_matches=2)
  self.assertEqual(r['sample_status'],'insufficient_holdout');self.assertFalse(r['promotion_allowed'])
  r=chronological_holdout(self.rows,[self.m,later],cutoff='2025-01-07',min_training_matches=1,min_holdout_matches=1)
  self.assertEqual(r['sample_status'],'minimum_sample_met');self.assertFalse(r['promotion_allowed'])
 def test_holdout_invalid_minimum(self):
  from v20_xg_shadow import chronological_holdout
  for field in ('min_training_matches','min_holdout_matches'):
   for value in (0,-1,True,1.5):
    with self.assertRaises(ValueError): chronological_holdout(self.rows,[self.m],cutoff='2025-01-07',**{field:value})
