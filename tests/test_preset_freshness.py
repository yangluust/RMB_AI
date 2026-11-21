"""Independent small-data checks for distribution and freshness decisions."""
import importlib.util
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

CODE = Path(__file__).resolve().parents[1] / "(preset)Cumulative Fixing Deviation between two adjustments/code"
sys.path.insert(0, str(CODE))
from profile_zfd_distribution import summarize_distribution
from run_zfd_distribution_versions import validate_version_configs
from validate_continuous_regime_repair import find_dependencies, dependency_status


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(variable_bp="z_bp", variable_log="z_log", date_start="2020-01-01", date_end="2020-12-31",
                           risk_set_observed=1, horizon_min=1, horizon_max=252, standard_deviation_ddof=1, comparison_threshold_bp=20)
        self.data = pd.DataFrame(dict(date=pd.to_datetime(["2020-01-02"]*4), company=["a","b","c","d"], target_id=[1]*4,
                                     risk_set_observed=[1]*4, horizon_fixing_days=[2]*4, revision_event=[0,1,1,1],
                                     Z_FD_market_residual_interval_complete_tm1=[1,1,1,0],
                                     z_bp=[-20.,0.,20.,np.nan],z_log=[-.002,0.,.002,np.nan]))

    def test_known_distribution_and_zero_missing_separation(self):
        full, events = summarize_distribution(data=self.data, config=self.config)
        self.assertEqual((full['candidate_rows'],full['valid_rows'],full['missing_rows'],full['valid_zero_rows']),(4,3,1,1))
        self.assertAlmostEqual(full['sd_signed_z_bp'],20.)
        self.assertAlmostEqual(full['share_abs_z_below_comparison_threshold'],1/3)
        self.assertEqual((events['candidate_rows'],events['valid_rows']),(3,2))
        self.assertAlmostEqual(events['sd_signed_z_bp'],np.sqrt(200))

    def test_duplicate_or_invalid_completeness_fails(self):
        duplicate=pd.concat([self.data,self.data.iloc[[0]]],ignore_index=True)
        with self.assertRaises(ValueError):summarize_distribution(data=duplicate,config=self.config)
        broken=self.data.copy();broken.loc[3,'Z_FD_market_residual_interval_complete_tm1']=1
        with self.assertRaises(ValueError):summarize_distribution(data=broken,config=self.config)

    def test_versions_cannot_change_population(self):
        gap=dict(self.config,input='gap',output_directory='gap_out')
        filled=dict(gap,input='filled',output_directory='filled_out')
        validate_version_configs(gap=gap,filled=filled)
        filled['date_end']='2021-12-31'
        with self.assertRaises(ValueError):validate_version_configs(gap=gap,filled=filled)

    def test_current_is_not_unconditionally_stale(self):
        self.assertEqual(dependency_status(recorded='abc',current='abc'),'current')
        self.assertEqual(dependency_status(recorded='old',current='abc'),'historical_input_mismatch')
        self.assertEqual(dependency_status(recorded='abc',current=None),'missing_source')
        source={'output/panel.gz':'abc'}
        nested={'results':[{'inputs':{'output/panel.gz':'abc'}},{'path':'output/panel.gz','sha256':'abc'}]}
        self.assertEqual(find_dependencies(nested,source),source)


if __name__=='__main__':unittest.main()
