#!/usr/bin/env python3
"""Rerun only the Baseline folder using two explicit FD input versions."""
from __future__ import annotations

from copy import deepcopy
import csv
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import platform
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE = Path(__file__).resolve().parents[1]
PROJECT = BASE.parent
CODE = Path(__file__).resolve()
SETTINGS_PATH = BASE / "config/fd_version_reruns.json"
SPEC_PATH = BASE / "docs/fd_version_rerun_specification.md"
VERSIONS = ("with_gaps", "in_sample_filled")
KEY = ["date", "company", "target_id"]


def load_module(*, path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASELINE = load_module(path=BASE / "code/run_baseline_regressions.py", name="baseline_fd_rerun")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def resolve_version(*, base_config: dict, selector: dict) -> dict:
    require(set(selector) == {"label_cn", "label_en", "input_z_panel", "z_column_bp"},
            "A version may select only its FD input and column, plus labels")
    resolved = deepcopy(base_config)
    for field in ["input_z_panel", "z_column_bp"]:
        resolved[field] = selector[field]
    unchanged = {field: value for field, value in resolved.items() if field not in {"input_z_panel", "z_column_bp"}}
    original = {field: value for field, value in base_config.items() if field not in {"input_z_panel", "z_column_bp"}}
    require(unchanged == original, "An estimation specification changed")
    return resolved


def version_output(*, analysis_folder: str, version: str) -> Path:
    require(version in VERSIONS, "Unknown FD version")
    output = (BASE / analysis_folder / "output" / version).resolve()
    require(output.is_relative_to(BASE), "Output path escaped Baseline folder")
    return output


def check_protection(*, path: Path) -> int:
    sys.path.insert(0, str(PROJECT / 'report/code'))
    from artifact_identity import execution_source
    records = json.loads(path.read_text())
    checked=0
    for name, identity in records.items():
        if Path(name).name=='.DS_Store' or '__pycache__' in Path(name).parts:
            continue
        execution_source(Path(name), identity)
        checked+=1
    return checked


def codebook(*, sample: pd.DataFrame) -> pd.DataFrame:
    definitions = {
        "date": ("fixing date", "当前观察/决策日期，也是聚类日期"),
        "company": ("institution identifier", "预测机构"),
        "target_id": ("target identifier", "预测目标日期的独立标识"),
        "decision_quarter": ("calendar quarter", "观察/决策日期所属季度，时间固定效应"),
        "horizon_month_21d": ("21 fixing-day bin", "预测期限分组，沿用既有构造和边界"),
        "revision_event": ("0/1", "沿用原 baseline 面板的 revision_event；未采用 Two-Part 的重新分类"),
        "revision_bp": ("basis points", "原 revision_log_panel 乘以 10000"),
        "absolute_revision_bp": ("basis points", "原 revision_bp 的绝对值"),
        "z_100bp_signed": ("100 basis points", "本版有符号累计 FD 的 bp 值除以 100"),
        "z_100bp_abs": ("100 basis points", "本版累计 FD 的绝对值，按 100 bp 为单位"),
        "volatility_z": ("standard deviations", "沿用基准配置，在 unique observation dates 标准化滞后20日波动率"),
        "z_signed_x_volatility": ("100 bp × SD", "有符号 FD 与标准化波动率的交互项"),
        "z_abs_x_volatility": ("100 bp × SD", "绝对 FD 与标准化波动率的交互项"),
        "market_return_100bp_signed": ("100 basis points", "与 FD 相同 reset 窗口、截至 t-1 的有符号市场回报"),
        "market_return_100bp_abs": ("100 basis points", "同一 reset 窗口市场回报的绝对值"),
    }
    rows = []
    for column in sample:
        values = sample[column]
        unit, definition = definitions[column]
        row = {"variable": column, "definition": definition, "unit": unit, "dtype": str(values.dtype),
               "rows": len(sample), "missing": int(values.isna().sum()), "unique_nonmissing": int(values.nunique()),
               "mean": None, "sd": None, "min": None, "max": None}
        if pd.api.types.is_numeric_dtype(values):
            row.update(mean=float(values.mean()), sd=float(values.std()), min=float(values.min()), max=float(values.max()))
        elif pd.api.types.is_datetime64_any_dtype(values):
            row.update(min=values.min().date().isoformat(), max=values.max().date().isoformat())
        rows.append(row)
    return pd.DataFrame(rows)


def validate_fit(*, coefficients: pd.DataFrame, sample: pd.DataFrame, diagnostics: dict, tolerance: float) -> dict:
    require(not sample.duplicated(KEY).any(), "Estimation sample key is not unique")
    require(not coefficients.term.duplicated().any(), "Coefficient term duplicated")
    require(len(sample) == diagnostics["observations"], "Recorded sample count differs")
    require(diagnostics["fixed_effects"] == ["company", "decision_quarter", "horizon_month_21d"], "FE changed")
    require(diagnostics["cluster"] == "date" and diagnostics["target_fixed_effect"] is None, "Inference or target FE changed")
    require(diagnostics["design_rank"] == len(coefficients), "Design not full rank")
    require(diagnostics["max_abs_residualized_fe_mean"] <= tolerance, "FE absorption did not converge")
    require(np.isfinite(coefficients.select_dtypes(include=[np.number]).to_numpy()).all(), "Nonfinite inference")
    require(coefficients.clustered_standard_error.ge(0).all(), "Negative standard error")
    require(coefficients.p_value.between(0, 1).all(), "Invalid p-value")
    require(sample.date.nunique() == diagnostics["fixing_date_clusters"], "Cluster count differs")
    require(sample.date.min().to_period("Q") >= pd.Period("2016Q1"), "Sample before configured quarter")
    require(sample.date.max().to_period("Q") <= pd.Period("2021Q4"), "Sample after configured quarter")
    return {"sample_key_unique": True, "coefficient_terms_unique": True, "recorded_sample_count_matches": True,
            "fe_absorption_converged": True, "finite_inference": True, "full_rank": True}


def save_run(
    *, output: Path, coefficients: pd.DataFrame, sample: pd.DataFrame, diagnostics: dict,
    version: str, selector: dict, config: dict, settings: dict, source_config: Path,
    source_code: Path, inputs: list[Path], pre_settings: dict, validation: dict,
    covariance: np.ndarray | None = None, effects: pd.DataFrame | None = None,
    analysis_config: dict | None = None,
) -> None:
    output.mkdir(parents=True, exist_ok=True)
    sample = sample.loc[:, ~sample.columns.duplicated()].copy()
    coefficients.to_csv(output / "coefficients.csv", index=False)
    sample.to_csv(output / "complete_case_sample.csv.gz", index=False, date_format="%Y-%m-%d",
                  compression={"method": "gzip", "mtime": 0})
    codebook(sample=sample).to_csv(output / "codebook.csv", index=False)
    if covariance is not None:
        pd.DataFrame(covariance, index=coefficients.term, columns=coefficients.term).to_csv(output / "clustered_covariance.csv")
    if effects is not None:
        effects.to_csv(output / "marginal_effects.csv", index=False)
        plot_effects(output=output, version_label=selector["label_en"], model=diagnostics["model"])
    run_record = {
        **diagnostics, "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "spec_id": config["spec_id"], "fd_version": version, "fd_version_label": selector["label_cn"],
        "run_id": f'{diagnostics["model"]}_{output.parent.parent.name}_{version}',
        "effective_config": config, "version_selector": selector,
        "analysis_config": analysis_config, "pre_model_settings": pre_settings,
        "sample_primary_key": KEY, "estimation_specification_unchanged": True,
        "input_hashes": {str(path.relative_to(PROJECT)): BASELINE.digest(path) for path in inputs},
        "code_hashes": {str(path.relative_to(PROJECT)): BASELINE.digest(path)
                        for path in {CODE, source_code, BASE / "code/run_baseline_regressions.py"}},
        "config_hashes": {str(path.relative_to(PROJECT)): BASELINE.digest(path)
                          for path in {SETTINGS_PATH, BASE / settings["base_config"], source_config}},
        "specification_sha256": BASELINE.digest(SPEC_PATH),
        "environment": {"python": sys.version, "executable": sys.executable, "platform": platform.platform(),
                        "numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__,
                        "dependency_lock": None},
        "command": f'{sys.executable} "{CODE}"', "validation": validation,
        "limitations": ["The filled version uses ex-post information during its initial training windows.",
                        "Each version uses its own complete-case sample under the unchanged specification.",
                        "The inherited baseline revision definition is retained; Two-Part is estimated separately by its own version driver.",
                        "No causal identification or locked environment is claimed."],
    }
    (output / "diagnostics.json").write_text(json.dumps(run_record, ensure_ascii=False, indent=2) + "\n")
    saved = pd.read_csv(output / "complete_case_sample.csv.gz", parse_dates=["date"])
    require(len(saved) == len(sample) and not saved.duplicated(KEY).any(), "Saved sample changed")
    pd.testing.assert_frame_equal(pd.read_csv(output / "coefficients.csv"), coefficients,
                                  check_dtype=False, atol=1e-12, rtol=1e-9)
    write_findings(output=output)
    manifest(output=output)


def plot_effects(*, output: Path, version_label: str, model: str) -> None:
    effects = pd.read_csv(output / "marginal_effects.csv")
    if model == "revision_probability":
        x, y = "volatility_z", "marginal_effect_per_100bp_abs_Z"
        xlabel = "Volatility percentile (standardized lagged 20-day volatility)"
        ylabel = "Change in revision probability per 100 bp increase in |FD|"
        title = "Revision probability: effect of |FD| by volatility"
        stem, color = "marginal_effect_by_volatility", "#1F4E79"
    else:
        x, y = "z_100bp_signed", "marginal_effect_bp_per_1sd_volatility"
        xlabel = "Signed cumulative FD percentile (100 bp units)"
        ylabel = "Signed revision size (bp) per 1 SD increase in volatility"
        title = "Signed revision: effect of volatility by cumulative FD"
        stem, color = "marginal_effect_by_signed_fd", "#B55D0A"
    fig, ax = plt.subplots(figsize=(9.0, 5.8), dpi=160)
    ax.fill_between(effects[x], effects.ci95_lower, effects.ci95_upper, color=color, alpha=0.2,
                    label="95% pointwise CI")
    ax.plot(effects[x], effects[y], marker="o", color=color, linewidth=2, label="Marginal effect")
    ax.axhline(0, color="#555555", linewidth=0.8)
    ax.set_xticks(effects[x], labels=[f"q{p}\n{value:.2f}" for p, value in zip(effects.percentile, effects[x])])
    if model == "signed_revision":
        ax.tick_params(axis="x", labelrotation=35, labelsize=9)
    ax.set(xlabel=xlabel, ylabel=ylabel, title=f"{title}\n{version_label}")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(output / f"{stem}.png", bbox_inches="tight")
    fig.savefig(output / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def write_findings(*, output: Path) -> None:
    diag = json.loads((output / "diagnostics.json").read_text())
    coef = pd.read_csv(output / "coefficients.csv")
    rows = "\n".join(f"| {r.term} | {r.estimate:.6g} | {r.clustered_standard_error:.6g} | {r.p_value:.4g} |"
                     for r in coef.itertuples(index=False))
    note = f'''# {diag['fd_version_label']}：{diag['model']}

已按原 baseline 估计规格实际重跑。FD 输入版本为 **{diag['fd_version_label']}**。

样本量 {diag['observations']:,}；fixing 日期聚类 {diag['fixing_date_clusters']:,}；
机构 {diag['institutions']:,}；观察季度 {diag['quarters']:,}；期限组 {diag['horizon_bins']:,}。
机构、观察季度和期限固定效应，date-clustered CR1，t({diag['reference_degrees_of_freedom']}) 推断。
所选 FD 输入：`{diag['effective_config']['input_z_panel']}`。

| 变量 | 系数 | 聚类标准误 | p 值 |
|---|---:|---:|---:|
{rows}

两版分别使用原规格要求的变量齐全样本，不强行统一样本。填补版训练期使用事后信息。
原始缺失不设为零。结果保留原 baseline revision 定义。Two-Part 两版结果由单独入口生成，见 `Two-Part Process Validation/output/fd_version_reruns/results_CN.md`。
'''
    if (output / "marginal_effects.csv").exists():
        note += "\n交互效应使用本版对应 baseline 的相同样本和系数，q10–q90 及 pointwise 95% delta-method 区间沿用原配置。\n"
    (output / "findings_CN.md").write_text(note)


def manifest(*, output: Path) -> None:
    with (output / "SOURCE_MANIFEST.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "sha256"])
        writer.writeheader()
        writer.writerows({"path": str(path.relative_to(PROJECT)), "sha256": BASELINE.digest(path)}
                        for path in sorted(output.iterdir()) if path.is_file() and path.name != "SOURCE_MANIFEST.csv")


def compare_samples(*, gap: pd.DataFrame, filled: pd.DataFrame) -> dict:
    gap = gap.loc[:, ~gap.columns.duplicated()].set_index(KEY).sort_index()
    filled = filled.loc[:, ~filled.columns.duplicated()].set_index(KEY).sort_index()
    require(gap.index.isin(filled.index).all(), "Gap version sample not nested in filled version")
    pd.testing.assert_frame_equal(gap, filled.loc[gap.index, gap.columns], check_dtype=False, atol=1e-10, rtol=1e-9)
    return {"gap_sample_is_subset_of_filled": True, "common_observation_values_equal": True,
            "gap_observations": len(gap), "filled_observations": len(filled), "added_observations": len(filled) - len(gap)}


def write_summary(*, outputs: list[Path], directory: Path) -> None:
    summaries, coefficients = [], []
    for output in outputs:
        diag = json.loads((output / "diagnostics.json").read_text())
        summaries.append({"fd_version": diag["fd_version"], "version_label": diag["fd_version_label"],
                          "analysis": str(output.parent.parent.relative_to(BASE)), "model": diag["model"],
                          "observations": diag["observations"], "fixing_date_clusters": diag["fixing_date_clusters"],
                          "institutions": diag["institutions"], "quarters": diag["quarters"],
                          "within_r_squared": diag["within_r_squared"], "output_path": str(output.relative_to(PROJECT))})
        frame = pd.read_csv(output / "coefficients.csv")
        frame.insert(0, "analysis", summaries[-1]["analysis"])
        frame.insert(0, "version_label", diag["fd_version_label"])
        frame.insert(0, "fd_version", diag["fd_version"])
        coefficients.append(frame)
    pd.DataFrame(summaries).to_csv(directory / "sample_comparison.csv", index=False)
    pd.concat(coefficients, ignore_index=True).to_csv(directory / "coefficient_comparison.csv", index=False)
    rows = "\n".join(f"| {r['version_label']} | {r['analysis']} | {r['observations']:,} | {r['fixing_date_clusters']:,} |"
                     for r in summaries)
    note = f'''# Baseline 两版重跑结果

**已完成有缺口版和样本内残差填补版的 Baseline 文件夹重跑。**
三个 baseline 与两个 interaction 都分别保存了两版。Two-Part 两版结果已另行完成，见其结果索引。
估计规格不变，只切换 FD 文件和字段；原历史结果保留。

| 数据版本 | 分析 | 实际样本量 | fixing 日期聚类数 |
|---|---|---:|---:|
{rows}

每个分析目录的 `output/with_gaps/` 为有缺口版，`output/in_sample_filled/` 为填补版。
版本目录内包含系数、完整估计样本、运行记录、数据字典和结果说明；interaction 另有曲线与图。
图标题也显示版本，避免导出后混淆。

`sample_comparison.csv` 是样本量对照；`coefficient_comparison.csv` 是系数、标准误及区间对照。
两版分别采用原 complete-case 条件，填补版新增的可用观测会改变估计样本。
共同观测的 FD、结果变量、波动率和市场回报保持一致。训练期填补使用事后信息。

原 baseline 的事件定义没有在本次更改；Two-Part 保留它自己的修订分类和两版结果，不与 baseline 混用。
验证和实际环境记录见 `run_record.json`。重跑命令：`python3 code/run_fd_version_reruns.py`。
'''
    (directory / "results_CN.md").write_text(note)


def main() -> None:
    settings = json.loads(SETTINGS_PATH.read_text())
    require(settings["run_scope"] == "baseline_folder_only" and settings["two_part_rerun"] is False, "Scope changed")
    require(set(settings["versions"]) == set(VERSIONS), "Exactly two explicit FD versions required")
    base_config = json.loads((BASE / settings["base_config"]).read_text())
    summary_dir = BASE / settings["summary_directory"]
    protected_count = check_protection(path=summary_dir / "protection_before.json")
    tolerance = float(base_config["validation"]["tolerance"])
    BASELINE.self_test(tolerance=tolerance, seed=int(base_config["validation"]["self_test_seed"]))
    source_paths = [BASE / settings["base_config"], SETTINGS_PATH, BASE / "code/run_baseline_regressions.py", SPEC_PATH]
    for selector in settings["versions"].values():
        source_paths.extend([PROJECT / base_config["input_panel"], PROJECT / selector["input_z_panel"]])
    source_before = {str(path.relative_to(PROJECT)): BASELINE.digest(path) for path in set(source_paths)}
    outputs, saved_samples, sample_checks = [], {}, {}
    for version in VERSIONS:
        selector = settings["versions"][version]
        config = resolve_version(base_config=base_config, selector=selector)
        data, pre_settings, inputs = BASELINE.load_and_prepare(config)
        fits = {}
        for folder in settings["model_folders"]:
            model_config = BASE / folder / "config/model.json"
            model = json.loads(model_config.read_text())["model_name"]
            coef, diag, sample = BASELINE.fit_model(data, model, config, tolerance)
            sample = sample.loc[:, ~sample.columns.duplicated()].copy()
            validation = validate_fit(coefficients=coef, sample=sample, diagnostics=diag, tolerance=tolerance)
            validation.update(fe_absorption_self_test=True, only_fd_input_overridden=True)
            output = version_output(analysis_folder=folder, version=version)
            save_run(output=output, coefficients=coef, sample=sample, diagnostics=diag, version=version,
                     selector=selector, config=config, settings=settings, source_config=model_config,
                     source_code=BASE / "code/run_baseline_regressions.py", inputs=inputs,
                     pre_settings=pre_settings, validation=validation)
            fits[model] = (coef, sample)
            outputs.append(output)
            saved_samples[(version, folder)] = sample
            print(json.dumps({"version": selector["label_cn"], "analysis": folder, "observations": diag["observations"]}, ensure_ascii=False), flush=True)
        for folder in settings["interaction_folders"]:
            analysis_path = BASE / folder
            is_probability = folder.endswith("Revision Probability controlling Z")
            stem = "revision_probability" if is_probability else "signed_revision"
            interaction_code = analysis_path / f"code/run_{stem}_interaction.py"
            analysis_config_path = analysis_path / f"config/{stem}_interaction.json"
            module = load_module(path=interaction_code, name=f"interaction_{stem}_{version}")
            analysis_config = json.loads(analysis_config_path.read_text())
            full_sample, sample, coef, covariance, diag = module.estimate(BASELINE, data, config, tolerance)
            baseline_coef, baseline_sample = fits[analysis_config["model_name"]]
            pd.testing.assert_frame_equal(coef, baseline_coef, check_dtype=False,
                                          atol=settings["coefficient_alignment_atol"], rtol=0)
            pd.testing.assert_frame_equal(sample.reset_index(drop=True), baseline_sample.reset_index(drop=True), check_dtype=False)
            if is_probability:
                effects = module.build_marginal_effects(full_sample, coef.estimate.to_numpy(float), covariance,
                    diag["critical_value_95"], diag["reference_degrees_of_freedom"], analysis_config["quantile_grid"],
                    pre_settings["volatility_mean_bp"], pre_settings["volatility_sd_bp"])
            else:
                effects = module.build_marginal_effects(full_sample, coef.estimate.to_numpy(float), covariance,
                    diag["critical_value_95"], analysis_config["quantile_grid"])
            require(np.isfinite(effects.select_dtypes(include=[np.number]).to_numpy()).all(), "Nonfinite marginal effect")
            require(effects.percentile.is_unique, "Marginal effect quantile duplicated")
            validation = validate_fit(coefficients=coef, sample=sample, diagnostics=diag, tolerance=tolerance)
            validation.update(fe_absorption_self_test=True, baseline_same_version_coefficients_and_sample_match=True,
                              finite_marginal_effects=True, quantile_grid_unchanged=True)
            output = version_output(analysis_folder=folder, version=version)
            save_run(output=output, coefficients=coef, sample=sample, diagnostics=diag, version=version,
                     selector=selector, config=config, settings=settings, source_config=analysis_config_path,
                     source_code=interaction_code, inputs=inputs, pre_settings=pre_settings,
                     validation=validation, covariance=covariance, effects=effects, analysis_config=analysis_config)
            outputs.append(output)
            print(json.dumps({"version": selector["label_cn"], "analysis": folder, "observations": diag["observations"]}, ensure_ascii=False), flush=True)
    for folder in settings["model_folders"]:
        sample_checks[folder] = compare_samples(gap=saved_samples[("with_gaps", folder)],
                                               filled=saved_samples[("in_sample_filled", folder)])
    source_after = {str(PROJECT / name): BASELINE.digest(PROJECT / name) for name in source_before}
    require(source_after == {str(PROJECT / name): identity for name, identity in source_before.items()}, "Run inputs changed")
    require(check_protection(path=summary_dir / "protection_before.json") == protected_count, "Protected population changed")
    write_summary(outputs=outputs, directory=summary_dir)
    record = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "status": "completed",
              "scope": settings["run_scope"], "versions": list(VERSIONS), "completed_analyses": len(outputs),
              "command": f'{sys.executable} "{CODE}"', "settings": settings, "source_hashes": source_before,
              "driver_code_sha256": BASELINE.digest(CODE),
              "environment": {"python": sys.version, "executable": sys.executable, "numpy": np.__version__,
                              "pandas": pd.__version__, "matplotlib": matplotlib.__version__, "dependency_lock": None},
              "validation": {"specification_unchanged": True, "fe_absorption_self_test": True,
                             "sample_comparisons": sample_checks, "same_version_interaction_alignment": True,
                             "inputs_and_historical_results_unchanged": protected_count},
              "two_part_rerun": False, "outputs": [str(path.relative_to(PROJECT)) for path in outputs]}
    (summary_dir / "run_record.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
    manifest(output=summary_dir)


if __name__ == "__main__":
    main()
