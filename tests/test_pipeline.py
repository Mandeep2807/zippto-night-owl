"""Run after python run.py: python -m unittest discover -s tests -v."""
import unittest
from pathlib import Path
import sys, json, math
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run
class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=pd.read_csv(run.OUT/'clean_orders.csv.gz',usecols=['order_id','hour_band','hour','ist','city','store_cost','cm','variable_cm','gmv','refund_gmv','net_gmv','experiment_group'])
        cls.a=json.loads((run.OUT/'audit.json').read_text())
    def test_delivered_count(self):
        self.assertEqual(len(self.d),316981); self.assertTrue(self.d.order_id.is_unique)
    def test_ledger(self):
        a=self.a;self.assertEqual(a['raw_rows']-a['duplicates']-a['tests']-a['cancelled']-a['refund_rows'],a['delivered'])
        self.assertEqual(a['raw_utc'],102224)
    def test_refund_net(self):
        self.assertTrue((self.d.gmv-self.d.refund_gmv-self.d.net_gmv).abs().lt(1e-6).all())
    def test_night_boundary(self):
        self.assertTrue(self.d.hour.lt(4).eq(self.d.hour_band.eq('Night')).all())
        for t,night in [('2026-09-27T18:30:00Z',True),('2026-09-27T22:29:59Z',True),('2026-09-27T22:30:00Z',False)]:
            self.assertEqual(pd.Timestamp(t).tz_convert('Asia/Kolkata').hour<4,night)
    def test_full_fixed_cost(self):
        cal=pd.read_csv(run.OUT/'store_nights.csv');self.assertEqual(len(cal),896)
        self.assertAlmostEqual(self.d.store_cost.sum(),cal.cost.sum(),places=5)
        self.assertAlmostEqual(self.d.cm.sum(),(self.d.variable_cm-self.d.store_cost).sum(),places=5)
    def test_experiment_denominator(self):
        exp=pd.read_csv(run.OUT/'experiment.csv').set_index('metric')
        row=exp.loc['Night orders / assigned user'];self.assertEqual(row.n_control+row.n_free,42000)
        self.assertAlmostEqual(row.lift_pct,14.854998,places=5)
if __name__=='__main__':unittest.main()
