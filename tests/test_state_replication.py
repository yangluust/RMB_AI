"""Timing/missingness contracts for the new signed state construction."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'report/code'))
from state_replication import construct_state, independent_window_check, assign_states


class StateContracts(unittest.TestCase):
    def setUp(self):
        self.cfg = {'indicator':'trend20','indicator_label':'Trend20','window_fixing_days':20,
                    'lag_fixing_days':1,'bp_per_log_unit':10000,'state_quantiles':[.25,.75]}
        dates=pd.bdate_range('2020-01-01',periods=45)
        self.calendar=pd.DataFrame({'date':dates,'fixing_day_index':range(45),
                                    'px_close_1d_log_change':np.full(45,.01),
                                    'px_close_1d_log':np.arange(45)*.01})

    def test_constant_daily_returns_accumulate_not_difference(self):
        state=construct_state(calendar=self.calendar,config=self.cfg)
        self.assertTrue(state.indicator_log.iloc[:20].isna().all())
        self.assertAlmostEqual(state.indicator_log.iloc[20],.2)
        self.assertEqual(state.window_last_fixing_date.iloc[20],self.calendar.date.iloc[19])
        independent_window_check(table=state,config=self.cfg)

    def test_missing_component_invalidates_twenty_following_states(self):
        self.calendar.loc[21,'px_close_1d_log_change']=np.nan
        state=construct_state(calendar=self.calendar,config=self.cfg)
        self.assertTrue(state.indicator_log.iloc[22:42].isna().all())
        self.assertAlmostEqual(state.indicator_log.iloc[42],.2)

    def test_fd_information_date_and_signed_cancellation(self):
        self.cfg.update(indicator='fd20',indicator_label='FD20')
        daily=pd.DataFrame({'fixing_date':self.calendar.date,'daily_fd_log':np.tile([.01,-.01],23)[:45],
                            'information_available_fixing_date':self.calendar.date.iloc[-1],
                            'is_interpolated':False,'is_short_segment_fill':False,'fd_origin':'in_sample_warmup'})
        state=construct_state(calendar=self.calendar,config=self.cfg,daily=daily)
        self.assertAlmostEqual(state.indicator_log.iloc[20],0.)
        self.assertTrue(state.uses_retrospective_information.iloc[20])
        self.assertEqual(state.window_in_sample_warmup_days.iloc[20],20)
        independent_window_check(table=state,config=self.cfg)

    def test_quantiles_are_unique_date_weighted(self):
        p=pd.DataFrame({'date':pd.date_range('2020-01-01',periods=5),'indicator_log':[-2,-1,0,1,2],
                        'indicator_bp':[-20000,-10000,0,10000,20000],'horizon_month_21d':1})
        p=pd.concat([p,p.iloc[[0]*50]],ignore_index=True)
        result,dates,cuts=assign_states(panel=p,config=self.cfg)
        self.assertEqual(cuts['q25_log'],-1)
        self.assertEqual(cuts['q75_log'],1)
        self.assertEqual(len(dates),5)
        self.assertEqual(result.state.iloc[1],'low')
        self.assertEqual(result.state.iloc[3],'mid')
        self.assertEqual(result.state.iloc[4],'high')


if __name__=='__main__':unittest.main()
