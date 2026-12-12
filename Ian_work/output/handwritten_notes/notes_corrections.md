# Handwritten notes: corrections after the controls fix

Pages are identified by the handwritten page number in the top-right corner.
All coefficients below are **controls-included** and in **pp per 100 bp**
(probability models) or **bp** (size models); t in parentheses.

Main conclusion:

- **Page 3 and Page 4 must be rewritten.** They contain M1–M4 / M2 extensive
  numbers from the pre-fix no-controls run.
- **Page 5 needs one number and one control-list correction.** Intensive models
  already had controls.
- **Page 6 is correct as written.** Intensive absolute-size models already had
  controls.

---

## Page 3 — M1–M4 overview

### What is wrong

Almost every coefficient on this page is from the no-controls run. The model
definitions and the FE/control setup are fine, but the numbers and the
“daily Z is significant / cumulative is stronger” conclusion are not.

Old numbers that can be matched to the archived no-controls run:

| On page | Old value | What it was | Current controls-included value |
|---|---:|---|---:|
| Z+ → Dd | 1.60 pp (t=5.28) | M1 Dd Z+ | **1.354 pp (t=4.43)** |
| Z− → Du | 0.23 pp (t=3.74) | M2 Du Z− | **0.154 pp (t=2.61)** |
| Z− → Du | 2.28 pp (t=2.07) | M3 Du Z− | **0.999 pp (t=1.09)** |
| Z+ → Dd | 1.09 pp (t=0.59) | M3 Dd Z+ | **0.116 pp (t=0.07)** |

Two values do **not** match either the archived no-controls M1–M4 or the
current controls-included M1–M4:

- “Z− → Dd 0.77 pp (t=2.71)”
- “Z+ → Du 0.58 pp (t=4.88)”

They are probably from an intermediate specification. Do not patch them
individually; erase the whole coefficient block and use the table below.

Also, page 3 says “Z− → Du 下降 0.23 pp”; the current sign is **positive**
(+0.154), so the direction word is also wrong.

### Replacement table: current M1–M4 (controls included)

| Model | Outcome | Z+ | Z− |
|---|---|---|---|
| M1 | Du | +0.526 (2.86) | +0.208 (4.70) |
| M1 | Dd | +1.354 (4.43) | +0.225 (5.53) |
| M1 | Du−Dd | −0.828 (−2.48) | −0.016 (−0.28) |
| M2 | Du | −0.017 (−0.09) | **+0.154 (2.61)** |
| M2 | Dd | +0.391 (1.26) | +0.004 (0.08) |
| M2 | Du−Dd | −0.408 (−1.18) | **+0.150 (1.99)** |
| M3 | Du | −0.766 (−0.60) | +0.999 (1.09) |
| M3 | Dd | +0.116 (0.07) | −0.785 (−0.87) |
| M3 | Du−Dd | −0.882 (−0.44) | +1.784 (1.51) |
| M4 | — | no Z term | no Z term |

N: M1/M2/M4 = 232,178; M3 = 232,165.

### Page 3 qualitative claims

| Claim on page | Status | Correction |
|---|---|---|
| “共用 Control & FE 的 4 个 model；唯一区别是 Z 和 L” | **keep** | now true |
| M1/M2/M3/M4 definitions | **keep** | unchanged |
| “Dd > Du” | **keep** | current Lbin coefficients still Dd > Du |
| “Du−Dd 在 all L span 都为负” | **keep** | current M2 Lbin: −0.044 to −1.193, all negative |
| “Daily Z FD 在 Z 有显著作用” | **wrong** | M3 daily Z is insignificant for both Du and Dd |
| “累积变量更有影响分量” | **too strong** | M2 has only Du Z− marginal (t=2.61); Dd and net are weak |
| “FE/control 解释 67–73%” | **update** | current R²-original M1→M2: FE/control **75% (Du), 71% (Dd)** |
| “Lbin 力度最大 Du 27%, Dd 31%” | **update** | current Lbin shares **25% (Du), 29% (Dd)** |
| “Du−Dd 净方向解释小” | **keep** | current Lbin share only **3%** |
| “cumulative vs daily 解释力稍强” | **wrong** | R² nearly identical: M2 vs M3 Du 1.372% vs 1.365%, Dd 1.776% vs 1.775%; cumulative only has a precision edge on Du Z− |

Current R² shares, using M1 (controls, no Lbin) → M2 (controls + Lbin),
R²-original:

- Du: FE/control 75.0%, Lbin 25.0%.
- Dd: FE/control 71.2%, Lbin 28.8%.
- Du−Dd: FE/control 96.9%, Lbin 3.1%.

---

## Page 4 — M2 extensive table

### What is wrong

Every coefficient and t on this page is from the no-controls run. The bottom
matrix is also old. The sample frequencies Du ≈ 0.72%, Dd ≈ 1.17% are fine.

### Old → new

| Cell | Old (no controls) | New (controls included) |
|---|---|---|
| Z− → Du | +0.232 (3.74) | **+0.154 (2.61)** |
| Z− → Dd | −0.089 (−1.76) | **+0.004 (0.08)** |
| Z− → Du−Dd | +0.321 (4.10) | **+0.150 (1.99)** |
| Z+ → Du | −0.337 (−1.68) | **−0.017 (−0.09)** |
| Z+ → Dd | +0.583 (1.88) | **+0.391 (1.26)** |
| Z+ → Du−Dd | −0.920 (−2.62) | **−0.408 (−1.18)** |

Bottom matrix: replace

```text
+0.232   -0.089   +0.321
-0.337   +0.583   -0.920
```

with

```text
+0.154   +0.004   +0.150
-0.017   +0.391   -0.408
```

The page writes `%`; these are **pp per 100 bp**, not percent.

### Page 4 interpretation

| Claim on page | Status | Correction |
|---|---|---|
| “Z− 主要是 Du 上升” | **directionally keep, weaken** | Du +0.154 (t=2.61) marginal; Dd +0.004 (0.08) null |
| “Z+ 主要是 Dd 上升” | **not supported** | Dd +0.391 (t=1.26); net −0.408 (t=−1.18), both insignificant |
| “单看更显著但幅度小” | **wrong** | only Z−→Du is marginal; net is borderline (t=1.99); Z+ side is null |
| “强人民币侧更稳；弱人民币侧 Dd 不显著但净方向显著” | **wrong** | Z− side: Du marginal, net borderline; Z+ side: all insignificant |
| “全样本 Du≈0.72%, Dd≈1.17%，下调多于上调” | **keep** | sample frequencies unchanged |
| “A-T = Da−Dd …” | **concept only** | keep as a conceptual note, but the empirical M2 support is now much weaker; do not attach old coefficients |

---

## Page 5 — Intensive signed revision

This page is mostly correct because the intensive models already included
controls. Two fixes:

1. **Z− coefficient**: `18.98 (t=2.20)` → **18.89 (t=2.20)**.
   (Exact: 18.885; Z+ −49.08 and t=−2.02 are correct.)
2. **Control box**: it lists G+/G−, B+/B−, R+/R−. The current intensive RHS
   also includes:
   - \(P_{iT,t-1}=\log F_{iT,t-1}\) (own prior log),
   - \(V_{t-1}\) (lagged 20-day volatility).

   Add these two; otherwise the “controls” list is incomplete.

### One conceptual correction

If the page says “signed Du=1 / Dd=1 显著”, current output does **not** estimate
signed size separately by Du/Dd. It estimates:

- signed revision on all D=1;
- absolute size on D=1, Du=1, Dd=1.

Do not write a signed-by-direction result that is not in `results.json`.

The rest of page 5 is consistent with current results: signed overall
significant; absolute D=1 null; absolute Du=1 has the only marginal coefficient
(Z+ −74.10, t=−1.97).

---

## Page 6 — Intensive absolute revision size

**No changes.** All numbers are current controls-included results:

| Model | N | Z+ | t | Z− | t |
|---|---:|---:|---:|---:|---:|
| Absolute D=1 | 4,398 | +5.73 | 0.25 | +11.89 | 1.43 |
| Absolute Du=1 | 1,681 | **−74.10** | **−1.97** | +18.41 | 1.44 |
| Absolute Dd=1 | 2,717 | +25.74 | 1.11 | −8.53 | −1.00 |

“Only this is of marginal significance” still refers to Du=1 Z+ and is correct.

---

## What to keep on every page

- M1–M4 definitions and the fact that they share FE and controls.
- FE: institution + observation quarter + horizon bin.
- Controls: G+/G−, prior log, R+/R−, B+/B−, V.
- Sample: 2017-01-04 to 2021-12-31, h≤252, 232,178 rows / 4,398 revisions;
  M3 uses 232,165 rows / 1,214 dates.
- Units: pp per 100 bp for probability models; bp for size models.
- Date-clustered CR1, t(G−1).
- The qualitative facts that survive: Dd > Du in age effects; Du−Dd is
  negative across Lbin; FE/control explains most R²; Lbin is the largest
  non-FE block; the daily-Z version is not significant after controls.

## What to erase

- All M1/M2/M3/M4 coefficients on Page 3.
- All six M2 coefficients and the bottom matrix on Page 4.
- “Daily Z significant”, “cumulative clearly stronger”, and the old
  significance labels on Pages 3–4.
- Any claim that the weak-RMB side (Z+) has a significant net effect.
