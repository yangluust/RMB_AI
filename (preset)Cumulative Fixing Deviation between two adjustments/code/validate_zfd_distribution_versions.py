"""Independently validate saved summaries using streaming CSV and Welford moments."""
from __future__ import annotations
import csv
import gzip
import json
import math
import platform
from pathlib import Path
from datetime import datetime, timezone
from profile_zfd_distribution import ROOT, digest


class Moments:
    def __init__(self):
        self.candidate = self.n = self.zeros = self.below = 0
        self.mean = self.m2 = self.abs_mean = self.abs_m2 = 0.0
        self.first = self.last = None

    def add(self, *, value: float | None, date: str, threshold: float):
        self.candidate += 1
        if value is None:
            return
        if not math.isfinite(value):
            raise ValueError("Non-finite exposure")
        self.n += 1
        delta = value - self.mean
        self.mean += delta / self.n
        self.m2 += delta * (value - self.mean)
        delta_abs = abs(value) - self.abs_mean
        self.abs_mean += delta_abs / self.n
        self.abs_m2 += delta_abs * (abs(value) - self.abs_mean)
        self.zeros += value == 0
        self.below += abs(value) < threshold
        self.first = date if self.first is None else min(self.first, date)
        self.last = date if self.last is None else max(self.last, date)

    def summarize(self, *, config):
        sd = math.sqrt(self.m2 / (self.n - config['standard_deviation_ddof']))
        return dict(candidate_rows=self.candidate, valid_rows=self.n, missing_rows=self.candidate-self.n,
                    sd_signed_z_bp=sd, sd_absolute_z_bp=math.sqrt(self.abs_m2/(self.n-config['standard_deviation_ddof'])),
                    mean_signed_z_bp=self.mean, valid_zero_rows=self.zeros, first_valid_date=self.first,
                    last_valid_date=self.last, comparison_threshold_in_sd_units=config['comparison_threshold_bp']/sd,
                    share_abs_z_below_comparison_threshold=self.below/self.n)


def main():
    records = []
    for name in ['zfd_distribution.json', 'zfd_distribution_in_sample_filled.json']:
        config_path = ROOT/'config'/name
        config = json.loads(config_path.read_text())
        source = ROOT/config['input']
        output = ROOT/config['output_directory']
        metadata = json.loads((output/'metadata.json').read_text())
        assert metadata['input_sha256'] == digest(source)
        assert metadata['config_sha256'] == digest(config_path)
        assert metadata['code_sha256'] == digest(ROOT/'code/profile_zfd_distribution.py')
        assert metadata['definition_sha256'] == digest(ROOT/'docs/build_cumulative_fixing_deviation.md')
        assert metadata['output_hashes']['summary.csv'] == digest(output/'summary.csv')
        groups = {name: Moments() for name in ['full_risk_set','revision_events_only']}
        with gzip.open(source,'rt',newline='') as handle:
            for row in csv.DictReader(handle):
                date = row['date'][:10]
                horizon = float(row['horizon_fixing_days'])
                if not (config['date_start'] <= date <= config['date_end'] and
                        row['risk_set_observed'] in ({'1', '1.0', 'True', 'true'} if config['risk_set_observed'] == 1 else {'0', '0.0', 'False', 'false'}) and
                        config['horizon_min'] <= horizon <= config['horizon_max']):
                    continue
                raw = row[config['variable_bp']]
                value = float(raw) if raw else None
                groups['full_risk_set'].add(value=value,date=date,threshold=config['comparison_threshold_bp'])
                if float(row['revision_event']) == 1:
                    groups['revision_events_only'].add(value=value,date=date,threshold=config['comparison_threshold_bp'])
        saved = {row['sample']:row for row in csv.DictReader((output/'summary.csv').open())}
        for sample, group in groups.items():
            expected = group.summarize(config=config)
            for key, value in expected.items():
                actual = saved[sample][key]
                if isinstance(value, str):
                    assert value == actual, (sample,key,value,actual)
                elif isinstance(value, int):
                    assert value == int(actual), (sample,key,value,actual)
                else:
                    assert math.isclose(value,float(actual),rel_tol=1e-10,abs_tol=1e-10), (sample,key,value,actual)
            records.append(dict(fd_version=config['fd_version'],sample=sample,all_fields_match=True,independent_summary=expected))
    record = dict(generated_at_utc=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),
                  validation_code_sha256=digest(Path(__file__)),method='streaming CSV; independent Welford moments',
                  summaries=records,passed=True)
    (ROOT/'output/preset_refresh/independent_distribution_validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print('Independent distribution validation passed for all four version/sample summaries')


if __name__=='__main__':main()
