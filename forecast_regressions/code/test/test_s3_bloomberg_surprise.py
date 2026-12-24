"""Unit and integration tests for S3 raw-revision Bloomberg Consensus CPR Surprise pipeline."""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

TEST_DIR = Path(__file__).resolve().parent
CODE_DIR = TEST_DIR.parent
ROOT_DIR = CODE_DIR.parent
sys.path.insert(0, str(CODE_DIR / "regress"))
sys.path.insert(0, str(CODE_DIR / "clean"))
sys.path.insert(0, str(CODE_DIR))

import run_s3_bloomberg_surprise as mod  # noqa: E402


def _write_minimal_xlsx(*, target: Path, sheet_name: str, rows_xml: str, shared_strings: list[str]) -> None:
    ss_items = "".join(f"<si><t>{s}</t></si>" for s in shared_strings)
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<workbookPr/>"
        f'<sheets><sheet name="{sheet_name}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    ss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"{ss_items}</sst>"
    )
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{rows_xml}</sheetData></worksheet>"
    )
    with zipfile.ZipFile(target, mode="w") as zf:
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        zf.writestr("xl/sharedStrings.xml", ss_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


class TestS3BloombergSurprise(unittest.TestCase):
    def test_split_and_kink_identities(self) -> None:
        z = pd.Series([-3.5, -0.2, 0.0, 0.4, 2.8], dtype=float)
        knot = pd.Series([1.0, 0.5, 0.0, 0.5, 1.0], dtype=float)
        z_plus, z_minus = mod.split_positive_negative(series=z)
        self.assertTrue(np.allclose(z_plus - z_minus, z, atol=1e-12, rtol=0.0))
        pieces = mod.compute_kink_pieces(
            z_plus=z_plus,
            z_minus=z_minus,
            knot_z=knot,
            valid_mask=pd.Series(True, index=z.index),
            tolerance=1e-12,
        )
        self.assertTrue(np.allclose(pieces["Wplus"] + pieces["Xplus"], z_plus, atol=1e-12, rtol=0.0))
        self.assertTrue(np.allclose(pieces["Wminus"] + pieces["Xminus"], z_minus, atol=1e-12, rtol=0.0))
        self.assertTrue((pieces["Wplus"] <= knot + 1e-12).all())
        self.assertTrue((pieces["Wminus"] <= knot + 1e-12).all())
        self.assertTrue((pieces["Xplus"] >= 0.0).all())
        self.assertTrue((pieces["Xminus"] >= 0.0).all())
        # At L=1 (m=0, knot=0, Z=0), all kink pieces are 0.
        self.assertEqual(pieces["Wplus"].iloc[2], 0.0)
        self.assertEqual(pieces["Xplus"].iloc[2], 0.0)
        self.assertEqual(pieces["Wminus"].iloc[2], 0.0)
        self.assertEqual(pieces["Xminus"].iloc[2], 0.0)

    def test_bartlett_lrv_properties_and_baseline_match(self) -> None:
        x = np.array([1.0, -2.0, 3.0, -1.0, 2.0, 0.5, -1.5, 2.5], dtype=float)
        lrv0 = mod.compute_bartlett_lrv(values=x, bandwidth=0)
        expected_var = float(np.mean((x - x.mean()) ** 2))
        self.assertAlmostEqual(lrv0, expected_var, places=12)

        knots_cfg = json.loads((ROOT_DIR / "raw_data" / "config" / "knots.json").read_text(encoding="utf-8"))
        fd = pd.read_csv(
            ROOT_DIR / "raw_data" / "daily_fd_primary.csv",
            parse_dates=["fixing_date"],
            usecols=["fixing_date", "daily_fd_bp"],
        )
        start, end = knots_cfg["daily_fd_sample"]
        vals = fd[(fd["fixing_date"] >= start) & (fd["fixing_date"] <= end)]["daily_fd_bp"].dropna().to_numpy(float)
        lrv_fd = mod.compute_bartlett_lrv(values=vals, bandwidth=int(knots_cfg["lrv_bartlett_bandwidth"]))
        self.assertAlmostEqual(math.sqrt(lrv_fd), float(knots_cfg["sigma_lr_bp"]), places=10)

    def test_xlsx_loader_anchor_skip_and_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.xlsx"
            shared = ["Date", "Bloomberg consensus", "CPR"]
            rows_xml = (
                '<row r="1">'
                '<c r="A1" t="s"><v>0</v></c>'
                '<c r="B1" t="s"><v>1</v></c>'
                '<c r="C1" t="s"><v>0</v></c>'
                '<c r="D1" t="s"><v>2</v></c>'
                "</row>"
                '<row r="2">'
                '<c r="A2" t="e"><v>#NAME?</v></c>'
                '<c r="B2"><v>6.4077</v></c>'
                '<c r="C2" t="e"><v>#NAME?</v></c>'
                '<c r="D2"><v>6.5032</v></c>'
                "</row>"
                '<row r="3">'
                '<c r="A3"><v>43255</v></c>'
                '<c r="B3"><v>6.4194</v></c>'
                '<c r="C3"><v>43255</v></c>'
                '<c r="D3"><v>6.4208</v></c>'
                "</row>"
                '<row r="4">'
                '<c r="A4"><v>43256</v></c>'
                '<c r="B4"><v>6.4155</v></c>'
                '<c r="C4"><v>43256</v></c>'
                '<c r="D4"><v>6.4157</v></c>'
                "</row>"
            )
            _write_minimal_xlsx(target=path, sheet_name="bloomberg consensus", rows_xml=rows_xml, shared_strings=shared)
            loaded = mod.load_bloomberg_consensus_xlsx(path=path, sheet_name="bloomberg consensus")
            self.assertEqual(len(loaded["skipped_anchor_rows"]), 2)
            self.assertEqual(len(loaded["daily_df"]), 2)
            first_row = loaded["daily_df"].iloc[0]
            self.assertEqual(first_row["fixing_date"], pd.Timestamp("2018-06-04"))
            self.assertAlmostEqual(
                first_row["bbg_surprise_log"],
                math.log(6.4208) - math.log(6.4194),
                places=12,
            )

            with self.assertRaises(mod.CheckFailed):
                mod.load_bloomberg_consensus_xlsx(path=path, sheet_name="wrong sheet")

    def test_fit_suite_omits_zero_support_xplus_and_requires_xminus(self) -> None:
        rng = np.random.default_rng(seed=20261224)
        n = 240
        dates = pd.to_datetime(pd.date_range("2020-01-01", periods=30, freq="B").repeat(8))
        companies = np.tile([f"C{i}" for i in range(8)], 30)
        quarters = dates.to_period("Q").astype(str)
        hbins = rng.integers(1, 5, size=n)
        wplus = rng.uniform(0.0, 0.5, size=n)
        wminus = rng.uniform(0.0, 0.5, size=n)
        xminus = np.where(rng.uniform(size=n) > 0.7, rng.uniform(0.1, 1.0, size=n), 0.0)
        s1 = rng.normal(size=n)
        c1 = rng.normal(size=n)
        du = (0.05 + 0.02 * wminus + 0.08 * xminus + 0.01 * c1 + rng.normal(scale=0.05, size=n) > 0.07).astype(float)
        dd = (0.05 - 0.01 * wminus + rng.normal(scale=0.05, size=n) > 0.07).astype(float)
        frame = pd.DataFrame(
            {
                "date": dates,
                "company": companies,
                "decision_quarter": quarters,
                "horizon_bin": hbins,
                "Wplus": wplus,
                "Xplus": np.zeros(n, dtype=float),
                "Wminus": wminus,
                "Xminus": xminus,
                "L_spline_1": s1,
                "ctrl_1": c1,
                "Du": du,
                "Dd": dd,
                "Dminus": du - dd,
            }
        )
        res = mod.fit_s3_regression_suite(
            frame=frame,
            outcomes=["Du", "Dd", "Dminus"],
            kink_columns=["Wplus", "Xplus", "Wminus", "Xminus"],
            spline_columns=["L_spline_1"],
            controls=["ctrl_1"],
            fixed_effects=["company", "decision_quarter", "horizon_bin"],
            cluster_column="date",
            absorb_tolerance=1e-10,
            absorb_max_iter=500,
        )
        self.assertEqual(res["active_kink_terms"], ["Wplus", "Wminus", "Xminus"])
        self.assertEqual(res["omitted_zero_support"], ["Xplus"])
        self.assertTrue(np.isfinite(res["results"]["Du"]["tvalues"]["Xminus"]))
        self.assertTrue(np.isfinite(res["kink_tests"]["Du"]["no_kink"]["p"]))

        zero_xminus = frame.copy()
        zero_xminus["Xminus"] = 0.0
        with self.assertRaises(mod.CheckFailed):
            mod.fit_s3_regression_suite(
                frame=zero_xminus,
                outcomes=["Du"],
                kink_columns=["Wplus", "Xplus", "Wminus", "Xminus"],
                spline_columns=["L_spline_1"],
                controls=["ctrl_1"],
                fixed_effects=["company", "decision_quarter", "horizon_bin"],
                cluster_column="date",
                absorb_tolerance=1e-10,
                absorb_max_iter=500,
            )

    def test_real_workbook_and_pipeline_artifact_invariants(self) -> None:
        wb_path = (ROOT_DIR / ".." / "rawdata" / "FCCNYFIX-CNYMUSD.xlsx").resolve()
        loaded = mod.load_bloomberg_consensus_xlsx(path=wb_path, sheet_name="bloomberg consensus")
        self.assertEqual(len(loaded["forecast_by_date"]), 2079)
        self.assertEqual(len(loaded["cpr_by_date"]), 2666)
        self.assertEqual(len(loaded["skipped_anchor_rows"]), 2)
        self.assertEqual(min(loaded["forecast_by_date"]).isoformat(), "2018-06-04")

        result_path = ROOT_DIR / "regression_result" / "s3_raw_bbg_surprise.json"
        if result_path.exists():
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["audits"]["daily_and_cumulative"]["max_abs_diff_cnymusd_vs_central_parity"], 0.0)
            self.assertEqual(payload["audits"]["daily_and_cumulative"]["window_missing_bbg_dates"], 0)
            self.assertEqual(payload["audits"]["daily_and_cumulative"]["window_extra_bbg_dates"], 0)
            self.assertEqual(payload["primary"]["n"], 162110)
            self.assertEqual(payload["primary"]["dates"], 873)
            self.assertEqual(payload["primary"]["omitted_zero_support"], ["Xplus"])
            self.assertEqual(
                payload["benchmarks"]["matched_sample_baseline_s3_raw"]["n"],
                payload["benchmarks"]["matched_sample_bloomberg_s3_raw"]["n"],
            )


if __name__ == "__main__":
    unittest.main()
