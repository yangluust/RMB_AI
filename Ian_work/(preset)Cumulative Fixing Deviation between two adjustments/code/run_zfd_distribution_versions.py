"""Refresh both configured FD distributions without rebuilding upstream data."""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
from profile_zfd_distribution import ROOT, run_profile, digest


def validate_version_configs(*, gap: dict, filled: dict) -> None:
    allowed = {"input", "output_directory", "variable_bp", "variable_log", "fd_version", "fd_version_label"}
    if {k: v for k, v in gap.items() if k not in allowed} != {k: v for k, v in filled.items() if k not in allowed}:
        raise ValueError("The two distribution versions must retain identical sample and summary settings")
    if gap["output_directory"] == filled["output_directory"]:
        raise ValueError("Version outputs must be separate")


def main() -> None:
    paths = [ROOT / "config/zfd_distribution.json", ROOT / "config/zfd_distribution_in_sample_filled.json"]
    configs = [json.loads(path.read_text()) for path in paths]
    validate_version_configs(gap=configs[0], filled=configs[1])
    before = {config["input"]: digest(ROOT / config["input"]) for config in configs}
    metadata = [run_profile(config_path=path) for path in paths]
    if before != {name: digest(ROOT / name) for name in before}:
        raise ValueError("FD inputs changed during distribution refresh")
    rows = [dict(fd_version=record["fd_version"], fd_version_label=record["fd_version_label"], **row)
            for record in metadata for row in record["summaries"]]
    output = ROOT / "output/zfd_distribution"
    pd.DataFrame(rows).to_csv(output / "version_comparison.csv", index=False)
    text = ["# 两版累计 FD 分布", "", "FD（Fixing Deviation）是累计 fixing 模型残差。bp 为基点：1 bp = 0.0001 log 单位。",
            "", "沿用原有 2016–2021 年、观察风险集及 horizon 限制。每条机构 × 目标 × 观察日期记录等权。有效零值保留，缺失值排除。",
            "", "| 版本 | 样本 | 候选行 | 可用行 | 缺失行 | 有符号 FD 标准差（bp） | 绝对 FD 标准差（bp） |",
            "|---|---|---:|---:|---:|---:|---:|"]
    for row in rows:
        sample = "全部风险集" if row["sample"] == "full_risk_set" else "打包修订事件"
        text.append(f'| {row["fd_version_label"]} | {sample} | {row["candidate_rows"]:,} | {row["valid_rows"]:,} | {row["missing_rows"]:,} | {row["sd_signed_z_bp"]:.6f} | {row["sd_absolute_z_bp"]:.6f} |')
    text += ["", "这些是描述性分布，不是回归最终样本。打包修订事件仍沿用该输入面板的 revision_event，未替换为 Two-Part 的修订重分类。",
             "", "有缺口版结果：本目录 summary.csv / metadata.json。填补版结果：in_sample_filled/summary.csv / metadata.json。",
             "旧分布完整保存在 archive/preset_freshness_before_update/output/zfd_distribution/，更早的修复前快照也保留。",
             "填补期包含事后训练信息；原始缺失和不足窗口的短段仍留空。"]
    (output / "results_CN.md").write_text("\n".join(text) + "\n")
    record = {"versions": [m["fd_version"] for m in metadata], "input_hashes": before,
              "driver_code_sha256": digest(Path(__file__)), "input_hashes_unchanged": True,
              "outputs": {str(f.relative_to(ROOT)): digest(f) for f in
                          [output / "version_comparison.csv", output / "results_CN.md"]}}
    (ROOT / "output/preset_refresh/distribution_run.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"versions": record["versions"], "rows": rows}, ensure_ascii=False))


if __name__ == "__main__":
    main()
