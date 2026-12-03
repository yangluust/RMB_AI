#!/usr/bin/env python3
"""Build the M2 findings PDF report (Chinese, figures + tables)."""
from __future__ import annotations
import base64, json, subprocess
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / "Baseline Regression extensive margin"
OUT = ROOT / "output/report_nov20"
OUT.mkdir(parents=True, exist_ok=True)
DEST = Path("/Users/ianwang/Desktop/report nov 20")
DEST.mkdir(parents=True, exist_ok=True)

m2 = json.loads((MOD / "M2 Cumulative Z plus L/output/results.json").read_text())["results"]
m1 = json.loads((MOD / "M1 Cumulative Z/output/results.json").read_text())["results"]
cov = json.loads((MOD / "output/coverage.json").read_text())

plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
                     "figure.dpi": 200, "savefig.dpi": 200})

def bse(model, term):
    return model["params"][term], model["bse"][term], model["tvalues"][term]

def fmt(x, nd=3):
    return f"{x:+.{nd}f}"

def tfmt(t):
    return f"{t:+.2f}"

# ---------- Figure 1: Z coefficients ----------
fig, ax = plt.subplots(figsize=(7.2, 4.2))
rows = [("Du", 2), ("Dd", 1), ("Dminus", 0)]
colors = {"Z+": "#C44E52", "Z-": "#4C72B0"}
for j, (key, y) in enumerate(rows):
    for k, term in enumerate(["Zcumplus", "Zcumminus"]):
        b, se, t = bse(m2[key], term)
        xx = b * 100
        ci = 1.96 * se * 100
        ax.errorbar(xx, y + (0.14 if k == 0 else -0.14), xerr=ci, fmt="o", ms=5,
                    color=colors["Z+" if k == 0 else "Z-"], capsize=3,
                    label=("Z+ (RMB weaker)" if k == 0 else "Z- (RMB stronger)") if j == 0 else None)
ax.axvline(0, color="black", lw=1, ls=":")
ax.set_yticks([0, 1, 2]); ax.set_yticklabels(["Du-Dd", "Dd", "Du"])
ax.set_xlabel("Percentage points per 100bp of cumulative FD")
ax.set_title("M2: cumulative FD and revision probability (95% CI)")
ax.legend(frameon=False, loc="lower right", fontsize=8)
ax.grid(axis="x", alpha=.2)
fig.tight_layout(); fig.savefig(OUT / "fig_z.png"); plt.close(fig)

# ---------- Figure 2: Lbin coefficients ----------
labels = ["1-10", "11-15", "16-21", "22-42", "43-63", "64-105", "106-147", "148+"]
x = np.arange(len(labels))
fig, ax = plt.subplots(figsize=(7.2, 4.2))
for key, color, lab in [("Du", "#4C72B0", "Du (up)"), ("Dd", "#C44E52", "Dd (down)")]:
    b = np.array([0.0] + [m2[key]["params"][f"Lbin_{l}"] for l in labels[1:]]) * 100
    se = np.array([0.0] + [m2[key]["bse"][f"Lbin_{l}"] for l in labels[1:]]) * 100
    ax.errorbar(x, b, yerr=1.96 * se, fmt="o-", ms=4, lw=1.4, color=color, capsize=2, label=lab)
ax.axhline(0, color="black", lw=1, ls=":")
ax.set_xticks(x); ax.set_xticklabels(labels)
ax.set_xlabel("Fixing days since last revision")
ax.set_ylabel("Percentage points vs 1-10 days")
ax.set_title("M2: age effects are asymmetric (relative to 1-10 days, 95% CI)")
ax.legend(frameon=False, fontsize=8)
ax.grid(axis="y", alpha=.2)
fig.tight_layout(); fig.savefig(OUT / "fig_lbin.png"); plt.close(fig)

# ---------- Figure 3: M1 vs M2 ----------
pairs = [
    ("Z+ -> Dd", m1["Dd"], m2["Dd"], "Zcumplus"),
    ("Z- -> Du", m1["Du"], m2["Du"], "Zcumminus"),
    ("Z+ -> Du-Dd", m1["Dminus"], m2["Dminus"], "Zcumplus"),
    ("Z- -> Du-Dd", m1["Dminus"], m2["Dminus"], "Zcumminus"),
]
xx = np.arange(len(pairs)); w = 0.36
fig, ax = plt.subplots(figsize=(7.2, 4.2))
for i, (lab, a, b, term) in enumerate(pairs):
    for j, (model, color, name) in enumerate([(a, "#B0B7C3", "M1: no age"), (b, "#2D6283", "M2: + age bins")]):
        bb, se, t = bse(model, term)
        ax.bar(i + (-w/2 if j == 0 else w/2), bb * 100, width=w, color=color,
               yerr=1.96 * se * 100, capsize=2, label=name if i == 0 else None)
ax.axhline(0, color="black", lw=1, ls=":")
ax.set_xticks(xx); ax.set_xticklabels([p[0] for p in pairs], fontsize=8)
ax.set_ylabel("Percentage points per 100bp")
ax.set_title("M1 vs M2: what changes when age is controlled")
ax.legend(frameon=False, fontsize=8)
ax.grid(axis="y", alpha=.2)
fig.tight_layout(); fig.savefig(OUT / "fig_m1m2.png"); plt.close(fig)

def b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()

def coef_row(key, term):
    b, se, t = bse(m2[key], term)
    return b * 100, t

# ---------- HTML ----------
html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<style>
@page {{ size: A4; margin: 16mm 16mm 17mm 16mm; }}
body {{ font-family: "Songti SC","PingFang SC","Heiti SC",serif; color:#1f2933; font-size:10.2pt; line-height:1.62; }}
h1,h2,h3 {{ font-family: "PingFang SC","Heiti SC",sans-serif; color:#102a43; }}
h1 {{ font-size:24pt; margin:0 0 6px 0; }}
h2 {{ font-size:15pt; margin:0 0 8px 0; border-bottom:2px solid #2D6283; padding-bottom:4px; }}
h3 {{ font-size:11.5pt; margin:12px 0 4px 0; }}
.page {{ page-break-after: always; }}
.cover {{ padding-top:38mm; }}
.cover .sub {{ font-size:13pt; color:#486581; margin-bottom:22px; }}
.cover .meta {{ font-size:10pt; color:#627d98; }}
.lead {{ font-size:11pt; color:#243b53; background:#f5f7fa; border-left:4px solid #2D6283; padding:10px 12px; }}
table {{ border-collapse:collapse; width:100%; margin:8px 0 10px 0; font-size:9.2pt; }}
th {{ background:#eef2f6; text-align:left; font-family:"PingFang SC","Heiti SC",sans-serif; }}
th,td {{ border-bottom:1px solid #d9e2ec; padding:4px 6px; vertical-align:top; }}
td.num, th.num {{ text-align:right; font-variant-numeric: tabular-nums; }}
.small {{ font-size:8.6pt; color:#52606d; }}
.note {{ font-size:8.8pt; color:#52606d; }}
.kpi {{ display:flex; gap:10px; margin:10px 0 12px 0; }}
.kpi > div {{ flex:1; background:#f5f7fa; border-top:3px solid #2D6283; padding:8px 10px; }}
.kpi .v {{ font-size:18pt; color:#102a43; font-family:"PingFang SC","Heiti SC",sans-serif; }}
.kpi .l {{ font-size:8.5pt; color:#52606d; }}
figure {{ margin:8px 0 6px 0; }}
figure img {{ width:100%; }}
figcaption {{ font-size:8.6pt; color:#52606d; margin-top:2px; }}
ul {{ margin:5px 0 8px 18px; padding:0; }}
li {{ margin:3px 0; }}
.eq {{ background:#f8fafc; border:1px solid #e4e7eb; padding:8px 10px; font-size:10pt; margin:8px 0; }}
</style></head><body>

<div class="page cover">
  <h1>M2：累积偏离、预测修订与年龄</h1>
  <div class="sub">CNY/USD fixing forecasts · probability models · 2017–2021</div>
  <div class="meta">Report · 2026-11-17 · Baseline Regression extensive margin</div>
  <div style="margin-top:28mm" class="lead">
    M2 在“自上次修订以来的累积 FD”和“修订概率”之间加了一层年龄控制：
    同样多久没改预测的情况下，累积偏离更大，机构会不会更可能改预测？
  </div>
  <div class="kpi">
    <div><div class="v">{cov['base_rows']:,}</div><div class="l">institution-target-day rows</div></div>
    <div><div class="v">{cov['base_dates']:,}</div><div class="l">fixing days</div></div>
    <div><div class="v">{cov['common_revisions']:,}</div><div class="l">revisions</div></div>
  </div>
  <p class="small">Sample: 2017-01-04 to 2021-12-31; h ≤ 252; 84 institutions; 20 quarters.
  Coefficients are conditional associations, not causal effects.</p>
</div>

<div class="page">
  <h2>一页看懂</h2>
  <ol>
    <li><b>偏离越远，越可能改回去。</b> 人民币比模型强（Z−）时，上调概率上升；
        人民币比模型弱（Z+）时，下调概率上升。两个方向都是“收敛”，但<b>强人民币侧更稳</b>。</li>
    <li><b>“多久没改”本身是 first-order，而且不对称。</b> 年龄主要推高<b>下调</b>（Dd），
        不是对称地推高所有修订；长 spell 的净方向越来越偏向下调。</li>
    <li><b>控制年龄后，弱人民币侧的累积效应明显减弱，强人民币侧几乎不变。</b>
        所以“cumulative result was duration”只说对了一半：正侧有 duration 成分，负侧没有。</li>
  </ol>
  <table>
    <tr><th>结果</th><th class="num">Z+（人民币弱）</th><th class="num">t</th><th class="num">Z−（人民币强）</th><th class="num">t</th></tr>
    <tr><td>Du（上调）</td><td class="num">{fmt(coef_row('Du','Zcumplus')[0])}</td><td class="num">{tfmt(coef_row('Du','Zcumplus')[1])}</td><td class="num">{fmt(coef_row('Du','Zcumminus')[0])}</td><td class="num">{tfmt(coef_row('Du','Zcumminus')[1])}</td></tr>
    <tr><td>Dd（下调）</td><td class="num">{fmt(coef_row('Dd','Zcumplus')[0])}</td><td class="num">{tfmt(coef_row('Dd','Zcumplus')[1])}</td><td class="num">{fmt(coef_row('Dd','Zcumminus')[0])}</td><td class="num">{tfmt(coef_row('Dd','Zcumminus')[1])}</td></tr>
    <tr><td>Du−Dd（净）</td><td class="num">{fmt(coef_row('Dminus','Zcumplus')[0])}</td><td class="num">{tfmt(coef_row('Dminus','Zcumplus')[1])}</td><td class="num">{fmt(coef_row('Dminus','Zcumminus')[0])}</td><td class="num">{tfmt(coef_row('Dminus','Zcumminus')[1])}</td></tr>
  </table>
  <p class="note">单位：每 100bp 累积 FD 的百分点（pp）。t 为 date-cluster CR1，t(G−1)。</p>
</div>

<div class="page">
  <h2>M2 是什么</h2>
  <div class="eq">Y = α + β₊Z⁺ + β₋Z⁻ + Σ δ_b·1(L ∈ b) + controls + FE</div>
  <ul>
    <li><b>Y</b>：Du（上调）、Dd（下调）、Du−Dd（净方向）；LPM。</li>
    <li><b>Z⁺ / Z⁻</b>：自上次修订以来的累积 FD，正/负部分；单位 100bp。
        Z⁺ = 人民币比模型弱，Z⁻ = 人民币比模型强。</li>
    <li><b>Lbin</b>：1–10（参照）、11–15、16–21、22–42、43–63、64–105、106–147、148+ 天。</li>
    <li><b>Controls</b>：G⁺/G⁻（consensus gap）、prior forecast、R⁺/R⁻、B⁺/B⁻、volatility；
        FE = institution + observation quarter + horizon；SE = date-cluster CR1。</li>
  </ul>
  <h3>样本</h3>
  <table>
    <tr><th>项目</th><th class="num">数值</th><th>项目</th><th class="num">数值</th></tr>
    <tr><td>Base rows</td><td class="num">{cov['base_rows']:,}</td><td>Fixing days</td><td class="num">{cov['base_dates']:,}</td></tr>
    <tr><td>Revisions</td><td class="num">{cov['common_revisions']:,}</td><td>Upward / downward</td><td class="num">{cov['common_du']:,} / {cov['common_dd']:,}</td></tr>
    <tr><td>Institutions</td><td class="num">{cov['fe_levels']['company']}</td><td>Quarters</td><td class="num">{cov['fe_levels']['quarter']}</td></tr>
    <tr><td>Horizon bins</td><td class="num">{cov['fe_levels']['horizon_bin']}</td><td>Basket zero-filled</td><td class="num">{cov['basket']['share_zero_filled']*100:.1f}%</td></tr>
  </table>
  <p class="note">2017-01-04–2021-12-31；h ≤ 252；2016 不在样本内。
  Base sample 232,178 行 / 1,216 天；M3 因 daily Z 少 13 行 / 2 天（232,165 / 1,214）。
  Cumulative Z 与 L 机械相关；M2 的 Z 系数是“同 Lbin 内”的条件关联。</p>
</div>

<div class="page">
  <h2>主结果：加入 controls 后，只剩强人民币侧边际显著</h2>
  <figure><img src="data:image/png;base64,{b64(OUT/'fig_z.png')}">
  <figcaption>M2：Z⁺ / Z⁻ 对 Du、Dd、Du−Dd 的系数（每 100bp，95% CI）。</figcaption></figure>
  <table>
    <tr><th>结果</th><th class="num">Z+（人民币弱）</th><th class="num">t</th><th class="num">Z−（人民币强）</th><th class="num">t</th></tr>
    <tr><td>Du</td><td class="num">{fmt(coef_row('Du','Zcumplus')[0])}</td><td class="num">{tfmt(coef_row('Du','Zcumplus')[1])}</td><td class="num">{fmt(coef_row('Du','Zcumminus')[0])}</td><td class="num">{tfmt(coef_row('Du','Zcumminus')[1])}</td></tr>
    <tr><td>Dd</td><td class="num">{fmt(coef_row('Dd','Zcumplus')[0])}</td><td class="num">{tfmt(coef_row('Dd','Zcumplus')[1])}</td><td class="num">{fmt(coef_row('Dd','Zcumminus')[0])}</td><td class="num">{tfmt(coef_row('Dd','Zcumminus')[1])}</td></tr>
    <tr><td>Du−Dd</td><td class="num">{fmt(coef_row('Dminus','Zcumplus')[0])}</td><td class="num">{tfmt(coef_row('Dminus','Zcumplus')[1])}</td><td class="num">{fmt(coef_row('Dminus','Zcumminus')[0])}</td><td class="num">{tfmt(coef_row('Dminus','Zcumminus')[1])}</td></tr>
  </table>
  <ul>
    <li><b>Z−（人民币强）→ Du</b>：+0.154pp，t=2.61；净方向 +0.150pp，t=1.99。仍为正，但比 M1 的 +0.208pp（t=4.70）弱；加入 controls 后只剩这条边际显著。</li>
    <li><b>Z+（人民币弱）→ Dd</b>：+0.391pp，t=1.26；净方向 −0.408pp，t=−1.18。方向仍为“弱了 → 更多下调”，但都不显著。</li>
    <li>加入 controls 后，原先“强人民币侧更稳、弱人民币侧净方向显著”的结论明显减弱；M2 的 Z 系数应读作同 Lbin 内的条件关联，不是稳健因果。</li>
  </ul>
  <p class="note">pp = 百分点；per 100bp。Zcum 的 1 SD ≈ 95bp，所以 1 SD 效应约为表内数字的 0.95 倍。</p>
</div>

<div class="page">
  <h2>年龄效应：不对称，主要推动下调</h2>
  <figure><img src="data:image/png;base64,{b64(OUT/'fig_lbin.png')}">
  <figcaption>M2：相对 1–10 天，各 Lbin 对 Du / Dd 的系数（pp，95% CI）。</figcaption></figure>
  <table>
    <tr><th>Lbin（天）</th><th class="num">Du</th><th class="num">t</th><th class="num">Dd</th><th class="num">t</th><th class="num">Du−Dd</th><th class="num">t</th></tr>
    {''.join(f"<tr><td>{l}</td><td class='num'>{fmt(m2['Du']['params'][f'Lbin_{l}']*100)}</td><td class='num'>{tfmt(m2['Du']['tvalues'][f'Lbin_{l}'])}</td><td class='num'>{fmt(m2['Dd']['params'][f'Lbin_{l}']*100)}</td><td class='num'>{tfmt(m2['Dd']['tvalues'][f'Lbin_{l}'])}</td><td class='num'>{fmt(m2['Dminus']['params'][f'Lbin_{l}']*100)}</td><td class='num'>{tfmt(m2['Dminus']['tvalues'][f'Lbin_{l}'])}</td></tr>" for l in labels[1:])}
  </table>
  <ul>
    <li><b>Dd 比 Du 更大、更持久</b>：22–42 天 Dd +1.97pp（t=15.55），Du +1.19pp（t=12.06）；
        148+ 天 Dd 仍有 +1.56pp（t=8.17），Du 只剩 +0.37pp（t=2.27）。</li>
    <li><b>净方向越来越负</b>：Du−Dd 从 16–21 天的 −0.64pp 到 148+ 的 −1.19pp。
        长 spell 不只是“更可能改”，而是<b>更可能下调</b>。</li>
    <li>所以整体 hazard 的驼峰/平台主要是 <b>Dd</b> 撑起来的，不是对称的 age 效应。</li>
  </ul>
  <p class="note">这可能与 2017–2021 的贬值压力/模型漂移有关，也可能是长 spell 的 stale forecast 集中向下修正；
  目前不能区分，需按年份或 horizon 再看。</p>
</div>

<div class="page">
  <h2>M1 → M2：哪些是年龄，哪些不是</h2>
  <figure><img src="data:image/png;base64,{b64(OUT/'fig_m1m2.png')}">
  <figcaption>M1（不放年龄）vs M2（放 Lbin）：关键系数的变化（pp per 100bp，95% CI）。</figcaption></figure>
  <table>
    <tr><th>系数</th><th class="num">M1</th><th class="num">t</th><th class="num">M2</th><th class="num">t</th><th>变化</th></tr>
    <tr><td>Z+ → Dd</td><td class="num">{fmt(m1['Dd']['params']['Zcumplus']*100)}</td><td class="num">{tfmt(m1['Dd']['tvalues']['Zcumplus'])}</td><td class="num">{fmt(m2['Dd']['params']['Zcumplus']*100)}</td><td class="num">{tfmt(m2['Dd']['tvalues']['Zcumplus'])}</td><td>减弱约 64%</td></tr>
    <tr><td>Z− → Du</td><td class="num">{fmt(m1['Du']['params']['Zcumminus']*100)}</td><td class="num">{tfmt(m1['Du']['tvalues']['Zcumminus'])}</td><td class="num">{fmt(m2['Du']['params']['Zcumminus']*100)}</td><td class="num">{tfmt(m2['Du']['tvalues']['Zcumminus'])}</td><td>几乎不变</td></tr>
    <tr><td>Z+ → Du−Dd</td><td class="num">{fmt(m1['Dminus']['params']['Zcumplus']*100)}</td><td class="num">{tfmt(m1['Dminus']['tvalues']['Zcumplus'])}</td><td class="num">{fmt(m2['Dminus']['params']['Zcumplus']*100)}</td><td class="num">{tfmt(m2['Dminus']['tvalues']['Zcumplus'])}</td><td>约 −36%</td></tr>
    <tr><td>Z− → Du−Dd</td><td class="num">{fmt(m1['Dminus']['params']['Zcumminus']*100)}</td><td class="num">{tfmt(m1['Dminus']['tvalues']['Zcumminus'])}</td><td class="num">{fmt(m2['Dminus']['params']['Zcumminus']*100)}</td><td class="num">{tfmt(m2['Dminus']['tvalues']['Zcumminus'])}</td><td>反而增强</td></tr>
  </table>
  <ul>
    <li><b>弱人民币侧（Z+）</b>：控制年龄后大幅减弱 → 一部分效应是 spell length/duration。</li>
    <li><b>强人民币侧（Z−）</b>：控制年龄后几乎不变 → 不是 duration。</li>
    <li>所以“cumulative result was duration”只说对了一半；<b>方向性不对称</b>是关键。</li>
  </ul>
</div>

<div class="page">
  <h2>怎么解释 / 边界</h2>
  <h3>经济解释</h3>
  <ul>
    <li><b>收敛</b>：偏离模型越远，机构越可能把预测改回去；强人民币 → 上调，弱人民币 → 下调。</li>
    <li><b>不对称</b>：强人民币侧更稳；弱人民币侧的累积效应更依赖年龄。</li>
    <li><b>年龄</b>：16–21 天开始，修订概率跳升；但主要是 Dd，Du 的后期作用弱。</li>
  </ul>
  <h3>Caveats</h3>
  <ul>
    <li>条件关联，不是 causal；FD 是 retrospective，不能解释为实时政策冲击。</li>
    <li>Cumulative Z 与 L 机械相关；M2 的 Z 系数是 within-Lbin 的额外关联，不是“分解出 duration 的因果效应”。</li>
    <li>2017-01–2021-12 only；1,216 天；84 家机构；20 个季度；2016 缺失；结果可能受样本期贬值压力影响。</li>
    <li>16–21 天的跳升可能是 21-day horizon/季度周期；需按年份/horizon 检查稳健性。</li>
    <li>A−T 已移除：它在 dev 符号内等于 ±(Du−Dd)，不是独立证据。</li>
  </ul>
  <h3>对 baseline 的含义</h3>
  <ul>
    <li>M2 比 21-day rolling 更有信息量：21-day null 说明“近期流量”不重要，但 cumulative + age 显示“累积存量”仍有方向性关联。</li>
    <li>主表应分 Du / Dd / Du−Dd，并报告 Lbin；不要只报一个 undirected D。</li>
    <li>21-day rolling 作为 appendix：recent accumulation doesn't matter。</li>
  </ul>
  <p class="small">Files: <code>M2 Cumulative Z plus L/output/results.json</code>; <code>M1 Cumulative Z/output/results.json</code>; <code>output/coverage.json</code>.</p>
</div>

</body></html>"""

html_path = OUT / "M2_findings.html"
html_path.write_text(html, encoding="utf-8")

pdf_path = DEST / "M2_findings.pdf"
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                "--virtual-time-budget=5000", f"--print-to-pdf={pdf_path}",
                html_path.as_uri()], check=True, capture_output=True)
print("PDF:", pdf_path, pdf_path.stat().st_size)
