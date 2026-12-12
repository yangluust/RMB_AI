#!/usr/bin/env python3
"""Build a landscape, note-style PDF for corrected handwritten pages 3 and 4."""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

PROJECT = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026")
OUT = PROJECT / "output/handwritten_notes"
OUT.mkdir(parents=True, exist_ok=True)

MODEL_FOLDERS = {
    "M1": "M1 Cumulative Z",
    "M2": "M2 Cumulative Z plus L",
    "M3": "M3 Daily Z plus L",
    "M4": "M4 L only",
}
results = {
    m: json.loads((PROJECT / "Baseline Regression extensive margin" / f / "output/results.json").read_text())
    for m, f in MODEL_FOLDERS.items()
}
archive = {
    m: json.loads((PROJECT / "Baseline Regression extensive margin" / "output/no_controls_archive" / f"{m}_results.json").read_text())
    for m in MODEL_FOLDERS
}
r2 = pd.read_csv(PROJECT / "Baseline Regression extensive margin/output/r2_comparison.csv")


def val(model: str, outcome: str, term: str):
    m = results[model]["results"][outcome]
    return m["params"][term] * 100.0, m["tvalues"][term]


def oldval(model: str, outcome: str, term: str):
    m = archive[model]["results"][outcome]
    return m["params"][term] * 100.0, m["tvalues"][term]


def fmt(x: float, nd: int = 3) -> str:
    return f"{x:+.{nd}f}"


def tfmt(t: float) -> str:
    return f"({t:+.2f})"


def cell(model: str, outcome: str, term: str) -> str:
    v, t = val(model, outcome, term)
    return f'<div class="v">{fmt(v)}</div><div class="t">{tfmt(t)}</div>'


def m1m4_rows() -> str:
    rows = []
    for model in ["M1", "M2", "M3"]:
        for outcome, label in [("Du", "Du"), ("Dd", "Dd"), ("Dminus", "Du−Dd")]:
            z = "Zcumplus" if model != "M3" else "Zdailyplus"
            zm = "Zcumminus" if model != "M3" else "Zdailyminus"
            hl = ' class="hl"' if model == "M2" and outcome in ("Du", "Dminus") else ""
            rows.append(
                f"<tr{hl}><td class='model'>{model} · {label}</td>"
                f"<td class='num'>{cell(model, outcome, z)}</td>"
                f"<td class='num'>{cell(model, outcome, zm)}</td></tr>"
            )
    rows.append("<tr><td class='model'>M4 · age only</td><td colspan='2' class='muted'>no Z term — Lbin only</td></tr>")
    return "\n".join(rows)


def m2_old_new_cell(outcome: str, term: str) -> str:
    v, t = val("M2", outcome, term)
    return f'<div class="new">{fmt(v)}</div><div class="t">{tfmt(t)}</div>'


# R2 shares: M1 -> M2, original R2
def r2o(model: str, outcome: str) -> float:
    return float(r2[(r2.model == model) & (r2.outcome == outcome)].iloc[0].R2_original)


du_fe = r2o("M1", "Du") / r2o("M2", "Du") * 100
dd_fe = r2o("M1", "Dd") / r2o("M2", "Dd") * 100
du_lb = 100 - du_fe
dd_lb = 100 - dd_fe
dm_lb = (1 - r2o("M1", "Dminus") / r2o("M2", "Dminus")) * 100

CSS = """
@page { size: 297mm 210mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: "Songti SC", "STSong", "Noto Serif CJK SC", serif;
  color: #20262b;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
.page {
  width: 297mm; height: 210mm; padding: 9mm 11mm 8mm 11mm;
  position: relative; overflow: hidden;
  background: #fbf8ee;
  background-image:
    repeating-linear-gradient(to bottom, rgba(47,79,111,0.055) 0 0.35mm, transparent 0.35mm 7.2mm);
  page-break-after: always;
}
.page:last-child { page-break-after: auto; }
.page::after {
  content: ""; position: absolute; inset: 4mm;
  border: 0.35mm solid rgba(60,70,80,0.18); pointer-events: none;
}
.pageno {
  position: absolute; top: 6mm; right: 12mm;
  font-family: "Noteworthy", "Bradley Hand", cursive;
  font-size: 25pt; color: #2f5578; transform: rotate(2deg);
}
.header { position: relative; z-index: 2; padding-right: 38mm; }
.kicker {
  font-family: "Noteworthy", "Bradley Hand", cursive;
  color: #9b3d2e; font-size: 11pt; letter-spacing: .2pt;
}
h1 { font-size: 22pt; line-height: 1.08; margin: 1.5mm 0 1mm 0; color: #1f3e5a; }
.sub { font-size: 10.2pt; color: #5b6770; }
.hand { font-family: "Noteworthy", "Bradley Hand", cursive; }
.red { color: #a33a2c; }
.blue { color: #1f5f8b; }
.green { color: #2c6b4f; }
.small { font-size: 9pt; color: #5b6770; }
.t { font-family: "Georgia", serif; font-size: 8.4pt; color: #6a747c; white-space: nowrap; }
.v, .new { font-family: "Georgia", serif; font-size: 11.2pt; font-weight: 700; white-space: nowrap; }
.new { font-size: 15pt; }
.old { font-family: "Georgia", serif; font-size: 7.6pt; color: #a33a2c; text-decoration: line-through; white-space: nowrap; }
.muted { color: #7d878f; font-style: italic; }
.main { display: grid; grid-template-columns: 31% 69%; gap: 5mm; margin-top: 4mm; }
.leftcol, .rightcol { min-width: 0; }
.ladder { display: flex; flex-direction: column; gap: 1.3mm; }
.mbox {
  border: 0.5mm solid #71818f; border-radius: 2mm; padding: 2.2mm 2.6mm;
  background: rgba(255,255,255,0.62); position: relative;
}
.mbox .tag { font-family: "Georgia", serif; font-weight: 700; color: #1f3e5a; font-size: 11pt; }
.mbox .desc { font-size: 9.2pt; line-height: 1.28; color: #30383e; }
.mbox.m2 { background: #fff3c4; border-color: #b08a2e; }
.mbox.m3 { background: #eef4f8; }
.arrow { text-align: center; color: #a33a2c; font-size: 16pt; line-height: 0.85; margin: 0.2mm 0; }
.note {
  margin-top: 2.5mm; padding: 2.2mm 2.8mm; border-left: 1.4mm solid #a33a2c;
  background: rgba(255,255,255,0.55); font-size: 9.2pt; line-height: 1.32;
}
.note.blue { border-left-color: #1f5f8b; }
.note.m4 { border-left-color: #b08a2e; background: #fff8e1; font-size: 8.3pt; line-height: 1.2; }
.tablecard {
  border: 0.5mm solid #7c8c99; border-radius: 2mm; padding: 2.4mm 2.6mm;
  background: rgba(255,255,255,0.68);
}
.tablecard h2 { font-size: 12pt; margin: 0 0 1.5mm 0; color: #1f3e5a; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 0.28mm solid #9aa8b2; padding: 1.15mm 1.2mm; vertical-align: middle; }
th { background: #e7eef4; font-size: 9.0pt; color: #1f3e5a; }
td { font-size: 9.2pt; background: rgba(255,255,255,0.58); }
td.model { font-size: 9.0pt; white-space: nowrap; }
td.num .v { font-size: 10.4pt; }
tr.hl td { background: #fff3c4; }
tr.hl td.model { box-shadow: inset 2.2mm 0 0 #d1a72d; }
.legend { margin-top: 1.2mm; font-size: 8.3pt; color: #5b6770; }
.oldnew {
  margin-top: 2.2mm; display: grid; grid-template-columns: 1fr 1fr; gap: 2mm;
}
.oldnew .box {
  border: 0.4mm dashed #a33a2c; border-radius: 1.8mm; padding: 1.8mm 2mm;
  font-size: 7.8pt; background: rgba(255,255,255,0.55); line-height: 1.35;
}
.oldnew .box.blue { border-color: #1f5f8b; }
.takeaway {
  margin-top: 2.2mm; padding: 2.2mm 2.8mm; border: 0.45mm solid #71818f;
  border-radius: 2mm; background: rgba(255,255,255,0.68);
  font-size: 8.7pt; line-height: 1.25;
}
.bottom {
  position: absolute; left: 11mm; right: 11mm; bottom: 8mm;
  display: grid; grid-template-columns: 1.05fr 1.0fr; gap: 4mm;
}
.r2box, .keepbox {
  border: 0.45mm solid #71818f; border-radius: 2mm; padding: 1.8mm 2.6mm;
  background: rgba(255,255,255,0.7); font-size: 8.7pt; line-height: 1.3;
}
.r2box h3, .keepbox h3 { margin: 0 0 1.2mm 0; font-size: 10pt; color: #1f3e5a; }
.keepbox .erase { color: #a33a2c; }
.m2table { margin-top: 1mm; }
.m2table th { font-size: 9pt; }
.m2table td { height: 31mm; text-align: center; vertical-align: middle; padding: 2mm; }
.m2table td.rowhead { text-align: left; width: 17%; background: #edf1f4; font-size: 10pt; }
.m2table tr.zminus td:not(.rowhead) { background: #eef6fb; }
.m2table tr.zplus td:not(.rowhead) { background: #fdf0ec; }
.m2table tr.zminus td.hot { outline: 1.2mm solid #1f5f8b; outline-offset: -1.3mm; background: #e4f2fb; }
.m2table .new { font-size: 17pt; color: #164f78; }
.m2table .t { font-size: 8.8pt; }
.m2table .old { font-size: 8pt; margin-top: 1.2mm; }
.m2note {
  margin-top: 2mm; padding: 2.2mm 2.6mm; border-left: 1.5mm solid #a33a2c;
  background: rgba(255,255,255,0.65); font-size: 9.4pt; line-height: 1.35;
}
.matrix {
  border: 0.45mm solid #71818f; border-radius: 2mm; padding: 2.4mm;
  background: rgba(255,255,255,0.7);
}
.matrix table td { text-align: center; height: 13mm; font-family: Georgia, serif; font-size: 12pt; }
.matrix table th { font-size: 8.8pt; }
.matrix .note { border: none; padding: 0; margin-top: 1.2mm; background: transparent; }
.foot {
  position: absolute; left: 11mm; bottom: 3.5mm; font-size: 7.6pt; color: #8a949b;
}
.chartcard {
  margin-top: 3mm; border: 0.5mm solid #7c8c99; border-radius: 2mm;
  padding: 1.8mm; background: rgba(255,255,255,0.55);
}
.chartcard img { width: 100%; height: auto; display: block; max-height: 109mm; object-fit: contain; }
.chartnotes {
  display: grid; grid-template-columns: 1fr 1fr 1.25fr; gap: 3mm;
  margin-top: 2.5mm;
}
.chartnote {
  border-left: 1.4mm solid #71818f; padding: 1.8mm 2.4mm;
  background: rgba(255,255,255,0.65); font-size: 9.0pt; line-height: 1.32;
}
.chartnote.peak { border-left-color: #b08a2e; background: #fff8e1; }
.chartnote.net { border-left-color: #4f7d5a; background: #f1f7f2; }
.chartfooter {
  margin-top: 3mm; padding: 2.2mm 2.8mm; border-top: 0.35mm dashed #9aa8b2;
  font-size: 9.0pt; line-height: 1.35; color: #30383e;
}
"""

# ---------- M4 Lbin profile chart ----------
M4_LABELS = ["1–10", "11–15", "16–21", "22–42", "43–63", "64–105", "106–147", "148+"]
M4_BINS = ["Lbin_11-15", "Lbin_16-21", "Lbin_22-42", "Lbin_43-63", "Lbin_64-105", "Lbin_106-147", "Lbin_148+"]


def make_m4_chart() -> Path:
    m4 = results["M4"]
    x = np.arange(len(M4_LABELS))
    series = [
        ("Du", "Du (up)", "#2f6f9f", "o", "-"),
        ("Dd", "Dd (down)", "#b34a3c", "s", "-"),
        ("Dminus", "Du−Dd", "#4f7d5a", "D", "--"),
    ]
    fig, ax = plt.subplots(figsize=(9.6, 3.9), dpi=220)
    fig.patch.set_facecolor("#fbf8ee"); ax.set_facecolor("#fbf8ee")
    for key, lab, color, marker, ls in series:
        m = m4["results"][key]
        b = [0.0] + [m["params"][z] * 100 for z in M4_BINS]
        se = [0.0] + [m["bse"][z] * 100 for z in M4_BINS]
        tcrit = stats.t.ppf(.975, m["clusters"] - 1)
        ci = np.array(se) * tcrit
        ax.errorbar(x, b, yerr=ci, fmt=marker + ls, color=color, label=lab,
                    ms=5.5, lw=1.9, capsize=3.2, capthick=1.2,
                    elinewidth=1.2, zorder=3)
        if key != "Dminus":
            ax.annotate(f"{lab.split()[0]} {b[3]:+.3f}", (x[3], b[3]),
                        textcoords="offset points",
                        xytext=(20, 12) if key == "Dd" else (0, -21),
                        ha="center" if key == "Du" else "left",
                        fontsize=9.4, color=color, fontweight="bold")
            ax.annotate(f"{b[7]:+.3f}", (x[7], b[7]), textcoords="offset points",
                        xytext=(8, 7), ha="left", fontsize=8.6, color=color)
        else:
            ax.annotate(f"{b[7]:+.3f}", (x[7], b[7]), textcoords="offset points",
                        xytext=(8, -14), ha="left", fontsize=8.6, color=color)
    ax.axhline(0, color="#4a4a4a", lw=1.0, zorder=1)
    ax.axvline(0, color="#7a6a4a", lw=0.9, ls=":", zorder=1)
    ax.axvspan(2.5, 3.5, color="#f4d98b", alpha=.28, zorder=0)
    ax.set_xticks(x); ax.set_xticklabels(M4_LABELS, fontsize=9.5)
    ax.set_xlabel("Days since last revision (Lbin)", fontsize=10.8, color="#2c343a")
    ax.set_ylabel("Coefficient (pp, relative to 1–10)", fontsize=10.8, color="#2c343a")
    ax.set_ylim(-1.25, 2.35)
    ax.grid(axis="y", color="#d8d0c0", lw=.65, alpha=.75)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#7b858c")
    ax.tick_params(colors="#30383e", labelsize=9.5)
    ax.legend(loc="upper left", frameon=False, fontsize=9.6, ncol=3,
              handletextpad=.5, columnspacing=1.4)
    ax.set_title("M4: Lbin profile (age only; controls + FE)", fontsize=13.0,
                 color="#1f3e5a", loc="left", pad=8, fontweight="bold")
    ax.text(0.995, -0.23,
            "Reference 1–10 = 0; bars = 95% CI, date-cluster CR1, t(G−1).",
            transform=ax.transAxes, ha="right", va="top", fontsize=8.4, color="#6a747c")
    fig.tight_layout()
    out = OUT / "m4_lbin_profile.png"
    fig.savefig(out, bbox_inches="tight", facecolor=fig.get_facecolor(), dpi=220)
    plt.close(fig)
    return out


chart_path = make_m4_chart()
chart_b64 = base64.b64encode(chart_path.read_bytes()).decode("ascii")

PAGE3 = f"""
<section class="page">
  <div class="pageno">Page 3</div>
  <div class="header">
    <div class="kicker">M1–M4 · corrected 2026-11-20</div>
    <h1>共用 Control &amp; FE 的四个 model</h1>
    <div class="sub">唯一区别是 Z 和 L 的设置 · controls-included · pp per 100 bp · t in parentheses</div>
  </div>
  <div class="main">
    <div class="leftcol">
      <div class="ladder">
        <div class="mbox"><span class="tag">M1</span> <span class="desc">cumulative Z + full controls，不放 age L</span>
          <div class="desc small">→ 独立规格：部分调整 legacy 思路，不是重建/replication</div></div>
        <div class="arrow">↓</div>
        <div class="mbox m2"><span class="tag">M2</span> <span class="desc">cumulative Z + Lbin</span>
          <div class="desc small">→ 控制 age 后，Z 还在不在</div></div>
        <div class="arrow">↓</div>
        <div class="mbox m3"><span class="tag">M3</span> <span class="desc">daily Z + Lbin</span>
          <div class="desc small">→ cumulative 是否比 daily 提供 extra info<br>（而不只是 L 带来的）</div></div>
        <div class="arrow">↓</div>
        <div class="mbox"><span class="tag">M4</span> <span class="desc">Lbin only</span>
          <div class="desc small">→ age 本身重要性</div></div>
      </div>
      <div class="note blue">
        <b>Controls (all models)</b><br>
        G+/G−, prior log P, R+/R−, B+/B−, V<br>
        <b>FE</b> institution + quarter + horizon<br>
        <b>Cluster</b> date; CR1, t(G−1)
      </div>
      <div class="note m4">
        <b>M4 · age only（Lbin + controls + FE）</b><br>
        Dd 峰值 22–42 天：<b>+1.997 (16.22)</b><br>
        Du 峰值 22–42 天：<b>+1.222 (12.46)</b><br>
        148+：Dd <b>+1.582 (10.93)</b>，Du <b>+0.690 (7.14)</b><br>
        Du−Dd：−0.045 → −0.892，全为负<br>
        Dd &gt; Du；Lbin 是 FE/control 之外最大的 block
      </div>
    </div>
    <div class="rightcol">
      <div class="tablecard">
        <h2>Current coefficients · controls included</h2>
        <table>
          <tr><th style="width:27%">Model · outcome</th><th>Z+（人民币弱）</th><th>Z−（人民币强）</th></tr>
          {m1m4_rows()}
        </table>
        <div class="legend">pp per 100bp; N = 232,178 (M3 = 232,165). 黄色行 = M2；M2 的 Du Z− 是现在唯一边际显著项。</div>
      </div>
      <div class="takeaway">
        <b>Current takeaway</b><br>
        M1 是独立规格，不是 legacy net Z 的重建（G±、R±/B±、无 Z×V）。<br>
        M2 + Lbin：只有 <span class="blue">Du Z− +0.154 (t=2.61)</span> 边际，net t=1.99；<br>
        M3 daily Z 全部不显著；M4 age 本身仍然重要。
      </div>
    </div>
  </div>
  <div class="bottom">
    <div class="r2box">
      <h3>R² / Lbin 的解释份额</h3>
      FE/control <b>75% (Du)</b>、<b>71% (Dd)</b>；Lbin <b>25%</b>、<b>29%</b>；Du−Dd 的 Lbin <b>3%</b>。<br>
      M2/M3 R² 几乎一样 (1.372/1.365; 1.776/1.775)；只有 Du Z− 精度略好。
    </div>
    <div class="keepbox">
      <h3>只保留当前版本</h3>
      M1–M4 定义；共用 FE/control；Dd &gt; Du；Du−Dd 在各 Lbin 为负；FE/control 为主。<br>
      <span class="red">M1 仅作为独立规格，不称 replication。</span>
    </div>
  </div>
  <div class="foot">Source: Baseline Regression extensive margin, M1–M4 results (controls included).</div>
</section>
"""

PAGE3B = f"""
<section class="page">
  <div class="pageno">Page 3b</div>
  <div class="header">
    <div class="kicker">M4 · age-only profile</div>
    <h1>M4：各个 Lbin 的系数大小</h1>
    <div class="sub">coefficients relative to 1–10 days · pp · 95% CI · controls + FE</div>
  </div>
  <div class="chartcard">
    <img src="data:image/png;base64,{chart_b64}" alt="M4 Lbin profile">
  </div>
  <div class="chartnotes">
    <div class="chartnote peak">
      <b>Peak：22–42 天</b><br>
      Dd <b>+1.997</b> (t=16.22)<br>
      Du <b>+1.222</b> (t=12.46)
    </div>
    <div class="chartnote net">
      <b>148+ 天仍高</b><br>
      Dd <b>+1.582</b> (10.93)<br>
      Du <b>+0.690</b> (7.14)<br>
      Du−Dd <b>−0.892</b> (−5.17)
    </div>
    <div class="chartnote">
      <b>形状</b><br>
      Dd &gt; Du 在所有 Lbin；Du−Dd 从 −0.045 到 −0.892，全为负。<br>
      Longer spell → more downward。<br>
      M4 无 Z；Lbin 是 FE/control 之外最大的 block；R² 与 M2 几乎相同。
    </div>
  </div>
  <div class="chartfooter">
    <b>M4 R²-original：</b> Du <b>1.361%</b>、Dd <b>1.774%</b>、Du−Dd <b>1.592%</b>；
    M2 为 1.372%、1.776%、1.599% — 几乎相同。M4 没有 Z，说明 age block 本身就能复现 M2 的主要 fit；
    Z 的增量解释力很小。
  </div>
  <div class="foot">Source: Baseline Regression extensive margin, M4 Lbin results (controls included). Reference bin 1–10 = 0; bars are 95% CI.</div>
</section>
"""

PAGE4 = f"""
<section class="page">
  <div class="pageno">Page 4</div>
  <div class="header">
    <div class="kicker">M2 extensive · corrected 2026-11-20</div>
    <h1>Z− / Z+ × Du / Dd / Du−Dd</h1>
    <div class="sub">controls-included · pp per 100 bp · t in parentheses</div>
  </div>
  <div class="main" style="grid-template-columns: 70% 30%;">
    <div class="leftcol">
      <table class="m2table">
        <tr><th></th><th>Du（上调）</th><th>Dd（下调）</th><th>Du−Dd net</th></tr>
        <tr class="zminus">
          <td class="rowhead"><b>Z−</b><br><span class="small">人民币强<br>类似 dev &lt; 0</span></td>
          <td class="hot">{m2_old_new_cell("Du", "Zcumminus")}</td>
          <td>{m2_old_new_cell("Dd", "Zcumminus")}</td>
          <td>{m2_old_new_cell("Dminus", "Zcumminus")}</td>
        </tr>
        <tr class="zplus">
          <td class="rowhead"><b>Z+</b><br><span class="small">人民币弱<br>类似 dev &gt; 0</span></td>
          <td>{m2_old_new_cell("Du", "Zcumplus")}</td>
          <td>{m2_old_new_cell("Dd", "Zcumplus")}</td>
          <td>{m2_old_new_cell("Dminus", "Zcumplus")}</td>
        </tr>
      </table>
      <div class="legend">每个格：系数（大号蓝字） / t（小字）。蓝框 = 现在唯一边际显著项。</div>
      <div class="m2note">
        <b>Now:</b> 只有 <span class="blue">Z− → Du +0.154 (t=2.61)</span> 还边际显著；
        Z− → Dd 几乎 0；net +0.150 (t=1.99) 边缘。<br>
        <b>Z+ 侧：</b>Du −0.017 (−0.09)，Dd +0.391 (1.26)，net −0.408 (−1.18) → 全部不显著。
      </div>
    </div>
    <div class="rightcol">
      <div class="note">
        <b>Reading</b><br>
        Z− = 人民币强；Z+ = 人民币弱。<br>
        每个格子是 pp per 100bp；t 在括号里。<br>
        蓝框 = 现在唯一边际显著项。
      </div>
      <div class="note blue">
        <b>一句话</b><br>
        强人民币侧只剩 Du 的边际正效应；<br>
        弱人民币侧没有显著效应。<br>
        “强侧更稳、弱侧 net 显著”不成立。
      </div>
      <div class="note">
        <b>保留的样本事实</b><br>
        全样本 Du ≈ 0.72%，Dd ≈ 1.17%；下调多于上调。<br>
        A-T = Da−Dd 只能作为概念注记；不要用 M2 系数支撑。
      </div>
    </div>
  </div>
  <div class="bottom" style="grid-template-columns: 1.15fr 0.85fr;">
    <div class="matrix">
      <h3>100bp improvement, holding other constant</h3>
      <table>
        <tr><th></th><th>Du</th><th>Dd</th><th>Du−Dd</th></tr>
        <tr><td><b>Z−</b></td><td class="blue">+0.154</td><td class="blue">+0.004</td><td class="blue">+0.150</td></tr>
        <tr><td><b>Z+</b></td><td class="blue">−0.017</td><td class="blue">+0.391</td><td class="blue">−0.408</td></tr>
      </table>
      <div class="note">单位：pp per 100bp；括号里的 t 见上表。</div>
    </div>
    <div class="keepbox">
      <h3>Controls / FE</h3>
      G+/G−, P, R+/R−, B+/B−, V<br>
      FE: institution + quarter + horizon<br>
      Cluster: date; CR1 t(G−1)<br>
      N = 232,178；D=1：4,398（Du 1,681 / Dd 2,717）<br>
      <span class="red">单位是 pp，不是 %。</span>
    </div>
  </div>
  <div class="foot">Source: Baseline Regression extensive margin, M2 results (controls included).</div>
</section>
"""

html = f"""<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>Notes pages 3-4 corrected</title><style>{CSS}</style></head>
<body>{PAGE3}{PAGE3B}{PAGE4}</body>
</html>"""

html_path = OUT / "notes_pages_3_4_controls.html"
html_path.write_text(html, encoding="utf-8")
pdf_path = OUT / "notes_pages_3_4_controls.pdf"
cmd = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    "--virtual-time-budget=2000",
    f"--print-to-pdf={pdf_path}",
    html_path.as_uri(),
]
proc = subprocess.run(cmd, capture_output=True, text=True)
print("chrome exit", proc.returncode)
print(proc.stdout[-1000:])
print(proc.stderr[-1000:])
print("pdf", pdf_path, pdf_path.stat().st_size if pdf_path.exists() else None)
