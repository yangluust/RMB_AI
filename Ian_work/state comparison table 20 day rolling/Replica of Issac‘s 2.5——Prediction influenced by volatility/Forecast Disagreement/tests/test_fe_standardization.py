import sys,unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'code'))
from fe_standardization import standardize

class StandardizationContract(unittest.TestCase):
    def test_unbalanced_mix_adjusts_horizon_and_preserves_quarter(self):
        rows=[]
        for q,h,n in [('Q1',1,3),('Q1',2,1),('Q2',1,1),('Q2',2,3)]:
            rows.extend({'quarter':q,'horizon':h,'d':10+40*(h==2)+5*(q=='Q2')} for _ in range(n))
        data=pd.DataFrame(rows)
        nodes,*_=standardize(cells=data,outcome='d',display='quarter',controls=['horizon'],tolerance=1e-8)
        np.testing.assert_allclose(nodes.forecast_disagreement_fe_bp,[30.,35.],atol=1e-10)
        self.assertAlmostEqual(nodes.forecast_disagreement_fe_bp.diff().iloc[-1],5.)
    def test_state_curves_keep_nonparallel_horizon_differences(self):
        levels={'1|low':20.,'1|high':50.,'2|low':60.,'2|high':130.}
        data=pd.DataFrame([{'quarter':q,'node':key,'d':value+10*(q=='Q2')} for q in ['Q1','Q2'] for key,value in levels.items()])
        nodes,*_=standardize(cells=data,outcome='d',display='node',controls=['quarter'],tolerance=1e-8)
        got=nodes.set_index('node').forecast_disagreement_fe_bp
        for key,value in levels.items():self.assertAlmostEqual(got[key],value+5)
        self.assertAlmostEqual(got['2|high']-got['1|high'],80.)
        self.assertAlmostEqual(got['2|low']-got['1|low'],40.)
    def test_rank_deficient_design_fails_visibly(self):
        data=pd.DataFrame({'q':['A','A','B','B'],'h':[1,1,2,2],'d':[10.,11.,20.,21.]})
        with self.assertRaisesRegex(ValueError,'rank deficient'):standardize(cells=data,outcome='d',display='q',controls=['h'],tolerance=1e-8)

if __name__=='__main__':unittest.main()
