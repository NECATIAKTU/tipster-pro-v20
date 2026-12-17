import unittest,copy,hashlib
from v20_joint_motor_gate import validate
from v20_motor_inputs import MotorInputs
from v20_kabul import read,OUT
class JointMotorGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate=MotorInputs(*[read('v20_data/'+n+'.json') for n in ('history','team_stage5','dvm_stage3','league_stage4')]); cls.reports=[read('v20_data/'+n+'.json') for n in ('motor_inputs_stage6','motor_execution_stage6','aslan_stage6','legacy_adapter_stage6','special_adapter_stage6')]; cls.digest=hashlib.sha256((OUT/'history.json').read_bytes()).hexdigest()
    def check_bad(self,index,change):
        r=copy.deepcopy(self.reports); change(r[index]); self.assertRaises(ValueError,validate,self.gate,*r,self.digest)
    def test_snapshot(self): self.check_bad(1,lambda r:r.update(as_of='2000-01-01T00:00:00+00:00'))
    def test_production(self): self.check_bad(3,lambda r:r.update(production=True))
    def test_history(self): self.check_bad(0,lambda r:r.update(history_sha256='bad'))
    def test_count(self): self.check_bad(1,lambda r:r['windows']['90'].update(fixtures=-1))
    def test_aslan_identity(self): self.check_bad(2,lambda r:r['windows']['90']['rows'][0].update(id='bad'))
