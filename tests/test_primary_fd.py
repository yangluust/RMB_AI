"""Meaningful edge cases for the adopted daily-absolute intensity definition."""
from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'(preset)Cumulative Fixing Deviation between two adjustments/code'))
from build_primary_fd import intensity_values


class PrimaryFDIntensity(unittest.TestCase):
    def test_daily_absolute_before_sum_and_expected_denominator(self):
        daily=np.array([3.,-3.]);numerator=np.abs(daily).sum()
        result=intensity_values(cumulative=pd.Series([numerator]),expected_days=pd.Series([2.]),complete=pd.Series([1]))
        self.assertEqual(result.iloc[0],3.)
        self.assertEqual(daily.sum(),0.)

    def test_zero_length_missing_and_incomplete_never_divided(self):
        result=intensity_values(cumulative=pd.Series([0.,np.nan,6.,6.,6.]),expected_days=pd.Series([0.,2.,2.,np.nan,3.]),complete=pd.Series([1,0,0,0,1]))
        self.assertTrue(result.iloc[:4].isna().all())
        self.assertEqual(result.iloc[4],2.)


if __name__=='__main__':unittest.main()
