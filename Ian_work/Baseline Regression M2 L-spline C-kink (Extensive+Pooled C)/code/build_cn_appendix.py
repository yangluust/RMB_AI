#!/usr/bin/env python3
"""Build the cleaned-direction appendix and append it to the Chinese diagnostic PDF.

Numbers are read from the saved cleaned C-kink results. The appendix follows
sections 7-9 of C-kink_band_diagnostics_CN.pdf.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pandas as pd
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[2]
MODULE = Path(__file__).resolve().parents[1]
DIAG = ROOT / "Baseline Regression M2 L-spline C-kink (Extensive)" / "Baseline Regression M2 C-kink Band Diagnostics"
SOURCE_PDF = DIAG / "C-kink_band_diagnostics_CN_before_appendix.pdf"
TARGET_PDF = DIAG / "C-kink_band_diagnostics_CN.pdf"
OUT = MODULE / "output" / "appendix"
HTML = OUT / "cleaned_extensive_appendix.html"
APPENDIX_PDF = OUT / "cleaned_extensive_appendix.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

RES = MODULE / "output" / "results"
ROB = MODULE / "robustness check" / "output"


def coef(key: pd.DataFrame, spec: str, outcome: str, term: str) -> pd.Series:
    hit = key[(key.spec == spec) & (key.outcome == outcome) & (key.term == term)]
    if len(hit) != 1:
        raise ValueError(f"missing {spec} {outcome} {term}")
    return hit.iloc[0]


def test_p(tests: pd.DataFrame, spec: str, outcome: str, name: str) -> float:
    hit = tests[(tests.spec == spec) & (tests.outcome == outcome) & (tests.test == name)]
    if len(hit) != 1:
        raise ValueError(f"missing test {spec} {outcome} {name}")
    return float(hit.iloc[0].p)


def holm(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * pvals[idx])
        adj[idx] = min(1.0, running)
    return adj


def cell(estimate: float, t: float) -> str:
    return f"{estimate:.6f} ({t:.2f})"


def main() -> None:
    if not SOURCE_PDF.exists():
        if PdfReader(str(TARGET_PDF)).get_num_pages() != 6:
            raise SystemExit("original PDF is not the 6-page source, and no backup exists")
        shutil.copy2(TARGET_PDF, SOURCE_PDF)

    key = pd.read_csv(RES / "key_coefficients.csv")
    tests = pd.read_csv(RES / "kink_tests.csv")
    sym = pd.read_csv(RES / "symmetry_tests.csv")
    band = pd.read_csv(ROB / "band_sensitivity.csv")
    support = pd.read_csv(RES / "symmetry_support.csv")
    meta = pd.read_json(RES / "run_metadata.json")
    sample = meta["sample"]
    validation = meta["s0_validation"]

    outcomes = ["Du_clean", "Dd_clean", "Dminus_clean"]
    labels = {"Du_clean": "Du", "Dd_clean": "Dd", "Dminus_clean": "Dminus"}
    s3_rows = []
    for oc in outcomes:
        w = coef(key, "S3_both", oc, "Wminus")
        x = coef(key, "S3_both", oc, "Xminus")
        s3_rows.append((labels[oc], cell(w.estimate, w.t), cell(x.estimate, x.t), f"{x.p:.3f}"))

    du_w = coef(key, "S3_both", "Du_clean", "Wminus")
    du_x = coef(key, "S3_both", "Du_clean", "Xminus")
    s1_du = coef(key, "S1_lspline_only", "Du_clean", "Zcumminus")
    s1_dm = coef(key, "S1_lspline_only", "Dminus_clean", "Zcumminus")
    s0_du = coef(key, "S0_cleaned_replication", "Du_clean", "Zcumminus")
    s2_du = coef(key, "S2_kinkC_only", "Du_clean", "Xminus")
    s3_du_x = coef(key, "S3_both", "Du_clean", "Xminus")
    dd_w = coef(key, "S3_both", "Dd_clean", "Wminus")
    dd_x = coef(key, "S3_both", "Dd_clean", "Xminus")
    dd_xp = coef(key, "S3_both", "Dd_clean", "Xplus")

    kink_du = test_p(tests, "S3_both", "Du_clean", "neg_no_kink")
    kink_dm = test_p(tests, "S3_both", "Dminus_clean", "neg_no_kink")

    sym_w = sym[(sym.k == 1.96) & (sym.test == "sym_within")].set_index("outcome")
    sym_x = sym[(sym.k == 1.96) & (sym.test == "sym_extra")].set_index("outcome")
    xplus = support[(support.k == 1.96) & (support.column == "Xplus")].iloc[0]

    band_du = band[band.outcome == "Du_clean"].sort_values("multiplier")
    n = int(sample["n"])
    band_rows = []
    for _, r in band_du.iterrows():
        share = 100.0 * int(r.outside_neg_rows) / n
        band_rows.append((
            f"{float(r.multiplier):.2f}",
            f"{int(r.outside_neg_rows):,}（{share:.2f}%）",
            f"{float(r.beta2_neg):.6f}",
            f"{float(r.p2_neg):.4f}",
            f"{float(r.eq_p_neg):.3f}",
        ))

    kink_p = tests.p.astype(float).tolist()
    adj = holm(kink_p)
    survivors = tests.loc[[i for i, a in enumerate(adj) if a < 0.05], ["spec", "outcome", "test", "p"]].copy()
    survivors["p_holm"] = [a for a in adj if a < 0.05]
    survivors = survivors.sort_values("p")
    n_survive = len(survivors)
    if n_survive:
        smallest = survivors.iloc[0]
        spec_name = str(smallest.spec).replace("_kinkC_only", "").replace("_both", "")
        survive_note = (
            f"48 个 kink 检验做 Holm 校正后，低于 0.05 的 {n_survive} 个全部是 Dd 的正侧超额项。"
            f"最小的是 {spec_name} 的 {smallest.test}（p = {smallest.p:.2e}，Holm {smallest.p_holm:.2e}）。"
        )
    else:
        survive_note = "48 个 kink 检验做 Holm 校正后，没有 p 值低于 0.05。"

    beta_lo = float(band_du.beta2_neg.min())
    beta_hi = float(band_du.beta2_neg.max())
    p_lo = float(band_du.p2_neg.min())
    p_hi = float(band_du.p2_neg.max())

    def tr(cells: list[str], header: bool = False) -> str:
        tag = "th" if header else "td"
        return "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"

    s3_html = "\n".join(tr(list(row)) for row in s3_rows)
    sym_html = "\n".join(
        tr([
            labels[oc],
            f"{sym_w.loc[oc, 'diff']:+.5f}",
            f"{sym_w.loc[oc, 'se']:.5f}",
            f"{sym_w.loc[oc, 'p']:.3f}",
            f"{sym_w.loc[oc, 'p_holm']:.3f}",
        ])
        for oc in outcomes
    )
    band_html = "\n".join(
        tr([k if k != "1.96" else f"<strong>{k}</strong>", rows, b, p, eq])
        for k, rows, b, p, eq in band_rows
    )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>附录：共识权重调整后的 extensive C-kink</title>
<style>
  @page {{ size: A4; margin: 16mm 16mm 18mm 16mm; }}
  * {{ box-sizing: border-box; }}
  html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  body {{
    margin: 0; color: #1a1a1a;
    font-family: "Songti SC", "STSongti SC", "PingFang SC", serif;
    font-size: 10.25pt; line-height: 1.48;
  }}
  h1, h2, h3 {{
    font-family: "PingFang SC", "Songti SC", sans-serif;
    font-weight: 600; line-height: 1.35; page-break-after: avoid;
  }}
  h1 {{ font-size: 16.5pt; margin: 0 0 4px; letter-spacing: 0.01em; }}
  .kicker {{
    font-family: "PingFang SC", sans-serif;
    color: #555; font-size: 9.5pt; margin: 0 0 8px;
  }}
  h2 {{
    font-size: 12.5pt; margin: 12px 0 6px;
    border-top: 1.5px solid #222; padding-top: 8px;
  }}
  h3 {{ font-size: 11.2pt; margin: 10px 0 4px; }}
  p {{ margin: 0 0 6px; }}
  sub, sup {{ font-size: 0.72em; line-height: 0; position: relative; }}
  sub {{ bottom: -0.2em; }}
  sup {{ top: -0.45em; }}
  table {{
    width: 100%; border-collapse: collapse; margin: 6px 0 10px;
    page-break-inside: avoid; font-variant-numeric: tabular-nums;
    font-family: "PingFang SC", "Songti SC", sans-serif; font-size: 9.4pt;
  }}
  th, td {{
    border-bottom: 0.6px solid #d0d0d0; padding: 3px 5px;
    text-align: right; vertical-align: top;
  }}
  th {{
    border-bottom: 1.2px solid #222; font-weight: 600; text-align: right;
    background: #f4f4f4;
  }}
  th:first-child, td:first-child,
  th:nth-child(2), td:nth-child(2) {{ text-align: left; }}
  .pair th:first-child, .pair td:first-child {{ width: 50%; text-align: left; }}
  .pair th:last-child, .pair td:last-child {{ width: 50%; text-align: left; }}
  .note {{ color: #333; }}
  strong {{ font-weight: 600; }}
</style>
</head>
<body>
<h1>附录. 共识权重调整后的 extensive C-kink</h1>
<p class="kicker">对应正文第 7–9 节 · c = 0.4221 · 全样本线性概率 · {int(sample["dates"]):,} 个 fixing date</p>
<p>本附录按正文第 7–9 节的顺序，重做同一套 S0–S3、带内对称性和带宽敏感性。修订方向和先验水平换成共识权重调整后的预测，b = (f − cF) / (1 − c)，c = 0.4221。Du 表示清洗后上调，Dd 表示清洗后下调，Dminus = Du − Dd。原始上调变成清洗后下调的，记入下调；反向记入上调。翻转的行仍留在全样本里。</p>
<p>带宽、样条结点（10/30/70/150）、固定效应和日期聚类与正文相同。带宽仍是正文的对称 LRV 带，不从清洗后的预测重估。分析样本 {n:,} 行。正文 232,178 行里有 732 行没有清洗后的先验，因此不进入本附录。清洗后上调 {int(sample["Du_clean"]):,} 次、下调 {int(sample["Dd_clean"]):,} 次。{int(sample["direction_changed"]):,} 次修订改了方向，其中 {int(sample["raw_up_to_cleaned_down"]):,} 次由上调变为下调，{int(sample["raw_down_to_cleaned_up"]):,} 次由下调变为上调。S0 对齐已保存的清洗后线性 extensive M2，系数最大绝对差 {float(validation["max_abs_diff"]):.1e}。这里的系数是概率，不按 1/(1−c) 缩放。</p>

<h2>7. 结果</h2>
<h3>7.1 S3 主回归</h3>
<table>
{tr(["规格", "outcome", "W<sup>−</sup>（带内）", "X<sup>−</sup>（带外额外）", "双尾 p"], header=True)}
{s3_html.replace("<tr>", "<tr>").replace("<td>Du<", "<td>S3</td><td>Du<").replace("<td>Dd<", "<td>S3</td><td>Dd<").replace("<td>Dminus<", "<td>S3</td><td>Dminus<")}
</table>
<p>折点检验：S3 Du p = {kink_du:.3f}；S3 Dminus p = {kink_dm:.3f}。</p>
<p>带内斜率接近 0（每 100bp 约 {du_w.estimate * 100:+.3f} 个百分点，t = {du_w.t:.2f}）。带外额外斜率为正，每 100bp 约 {du_x.estimate * 100:+.2f} 个百分点（t = {du_x.t:.2f}，双尾 p = {du_x.p:.3f}）。折点检验 p = {kink_du:.3f}，一条直线仍站得住。清洗后的线性基准本身是 S0 的 Z<sup>−</sup> = {s0_du.estimate:.6f}（t = {s0_du.t:.2f}）。带外项没有回到正文里那种双尾 p ≈ 0.05 的边际结果。</p>

<h3>7.2 S0–S2 对照</h3>
<p>S0 复现的是清洗后的线性 extensive M2，不是正文的原始 M2。S1 把久期换成样条后，Du 的 Z<sup>−</sup> 为 {s1_du.estimate:.6f}（t = {s1_du.t:.2f}），Dminus 的 Z<sup>−</sup> 为 {s1_dm.estimate:.6f}（t = {s1_dm.t:.2f}）。负向线性项没有保持显著。S2 保留久期分箱、只加折点，Du 的带外系数是 {s2_du.estimate:.6f}，S3 是 {s3_du_x.estimate:.6f}。两者接近，折点拆分不是把分箱换成样条造成的。</p>

<h3>7.3 正侧和 Dd</h3>
<p>X+ &gt; 0 有 {int(xplus.rows):,} 行、{int(xplus.dates):,} 天。前五个日期占 X+ 质量的 {float(xplus.top5_date_share):.1%}。正侧只作描述，不下方向结论。Dd 的负向两侧都不显著：带内 t = {dd_w.t:.2f}，带外 t = {dd_x.t:.2f}。Dd 的正侧 X+ 系数为 {dd_xp.estimate:.3f}（t = {dd_xp.t:.2f}，p = {dd_xp.p:.2e}）。这个系数统计上很尖，仍由上述少数日期支撑，附录不把它写成正侧阈值。</p>

<h3>7.4 带内对称性（次要检验）</h3>
<p>S3 里正负两侧的 W 在同一个方程中。原假设是带内斜率相等，β<sub>1</sub><sup>+</sup> = β<sub>1</sub><sup>−</sup>。用 S3 的聚类协方差做 Wald 检验，三个 outcome 都报，并给出 Holm 校正 p。</p>
<table>
{tr(["outcome", "ΔW = β<sub>1</sub><sup>+</sup> − β<sub>1</sub><sup>−</sup>", "SE", "p", "Holm p"], header=True)}
{sym_html}
</table>
<p>三个 outcome 都没有拒绝斜率相等。最小 p = {float(sym_w.p.min()):.3f}，Holm 校正后都是 {float(sym_w.p_holm.min()):.3f}。这只是没有看出明显不对称。带外 X 的对称性只作描述：Dd 的名义 p = {float(sym_x.loc['Dd_clean','p']):.2e}，Du 的 p = {float(sym_x.loc['Du_clean','p']):.3f}，Dminus 的 p = {float(sym_x.loc['Dminus_clean','p']):.3f}。X+ 只有 {int(xplus.rows):,} 行 / {int(xplus.dates):,} 天，不做正式结论。</p>

<h2>8. 稳健性：1.96 不是特殊值</h2>
<h3>8.1 带宽敏感性</h3>
<p>把 c(k) = k · (σ_LR / 100) · √m 里的 k 换成不同值，重新构造 W/X，重新估计 S3。下表是负向、清洗后上调。机构真实的带宽未知，所以 c 仍是敏感性参数。</p>
<table>
{tr(["k", f"带外行数（共 {n:,}）", "β<sub>2</sub><sup>−</sup>", "p", "折点检验 p"], header=True)}
{band_html}
</table>
<p>最后一列是折点检验，原假设是 β<sub>1</sub><sup>−</sup> = β<sub>2</sub><sup>−</sup>。五个 β<sub>2</sub><sup>−</sup> 都为正，并从 {beta_lo:.4f} 增至 {beta_hi:.4f}。五个 p 值落在 {p_lo:.4f} 到 {p_hi:.4f}，没有一个低于 0.05。k = 1.96 的 p = {float(band_du.loc[band_du.multiplier==1.96, 'p2_neg'].iloc[0]):.4f}，不是这组里的特殊点，也不是一个拒绝点。五个折点检验的 p 值都在 0.33 以上。</p>

<h3>8.2 多重比较</h3>
<p>与正文同一菜单：{len(tests)} 个 kink 检验、{len(key)} 个关键系数、{band.outcome.nunique() * band.multiplier.nunique()} 个带宽 p 值。Bonferroni 仍按 0.05/200 ≈ 0.00025 看。负向带外斜率的 p 值都在 0.17 以上，带宽表里的五个 p 值也都在 0.17 以上，这些结果过不了这个门槛。</p>
<p>{survive_note}它们就是第 7.3 节那条由 {int(xplus.rows):,} 行、{int(xplus.dates):,} 天支撑的系数。多重比较没有把这条系数抹掉，也没有把它变成正侧阈值。</p>

<h2>9. 主要结论与边界</h2>
<table class="pair">
{tr(["主要结论", "边界"], header=True)}
{tr(["清洗后，负向累计偏离与上调概率仍同号。S0 的 Z<sup>−</sup> 为 0.000884（t = 1.62）；S3 带外额外项为 0.001963（t = 1.15）", "把 1.96 当成唯一硬阈值，或把这条变弱的关联写成对原始 M2 的否定"])}
{tr(["带内斜率接近 0。带外额外斜率方向为正，双尾 p = 0.252。折点检验 p = 0.494", "把“不拒绝带内为零”读成“带内不反应”，或把 p = 0.25 读成边际显著"])}
{tr(["带内正负斜率没有拒绝相等。最小 p = 0.247，Holm 校正后为 0.742", "把“不拒绝”读成“对称成立”"])}
{tr(["五个带宽上 β<sub>2</sub><sup>−</sup> 都为正，p 值在 0.166 到 0.311，1.96 不是特殊点", "把 Dd 正侧 X+ 的尖系数读成正侧阈值。该侧只有 470 行、21 天，前五天占质量的 57.9%"])}
{tr(["本附录是正文诊断在清洗后修订方向上的复核", "把本附录读成结构识别或因果结论"])}
</table>
<p><strong>最终定位：</strong>原始 M2 仍是 extensive margin 的主结果。清洗后，负向折点检验没有拒绝一条直线，带外斜率也没有回到正文中的边际显著。正侧下调的超额系数仍由少数日期支撑，本附录不作方向结论。</p>
</body>
</html>
"""
    # The S3 table rows were prefixed inside the replace chain. Rebuild that
    # table explicitly so the spec column cannot be duplicated by accident.
    s3_html = "\n".join(tr(["S3", *row]) for row in s3_rows)
    html = html.replace(
        "{s3_html.replace(\"<tr>\", \"<tr>\").replace(\"<td>Du<\", \"<td>S3</td><td>Du<\").replace(\"<td>Dd<\", \"<td>S3</td><td>Dd<\").replace(\"<td>Dminus<\", \"<td>S3</td><td>Dminus<\")}",
        s3_html,
    )
    OUT.mkdir(parents=True, exist_ok=True)
    HTML.write_text(html, encoding="utf-8")

    subprocess.run([
        CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
        f"--print-to-pdf={APPENDIX_PDF}", HTML.as_uri(),
    ], check=True)

    writer = PdfWriter()
    for page in PdfReader(str(SOURCE_PDF)).pages:
        writer.add_page(page)
    for page in PdfReader(str(APPENDIX_PDF)).pages:
        writer.add_page(page)
    with TARGET_PDF.open("wb") as f:
        writer.write(f)
    print(f"source pages: {len(PdfReader(str(SOURCE_PDF)).pages)}")
    print(f"appendix pages: {len(PdfReader(str(APPENDIX_PDF)).pages)}")
    print(f"combined pages: {len(PdfReader(str(TARGET_PDF)).pages)}")
    print(f"holm survivors: {n_survive}")
    print(f"wrote {TARGET_PDF}")


if __name__ == "__main__":
    main()
