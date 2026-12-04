# Why $Du$ on $X^-$ loses its slope after cleaning

The main-text $Du$ coefficient on $X^-$ is $0.003698$ ($t=1.94$, two-sided $p=0.0529$). The appendix coefficient on $Du_{\mathrm{clean}}$ is $0.001963$ ($t=1.15$, $p=0.252$). The band, the spline, the fixed effects, and the date clustering are the same in both regressions. The change comes from how cleaning relabels a small set of revisions, and from where those revisions sit relative to the negative band.

Code: `code/diagnose/diagnose_du_xminus.py`. Numbers below are in `code/diagnose/output/du_xminus_diagnosis.json`. The five regressions use the same `fit()` as `code/regress/run_s3.py`.

## 1. What moves the coefficient

On the 231,446-row intersection, three data changes can be turned on one at a time. $X^-$ is the extra slope beyond the negative band.

| Sample | Outcome | Lagged level | $X^-$ | $t$ | Two-sided $p$ |
|---|---|---|---:|---:|---:|
| 232,178 (main text) | $Du$ | `prior_log` | $0.003698$ | $1.94$ | $0.0529$ |
| 231,446 | $Du$ | `prior_log` | $0.003811$ | $1.98$ | $0.0478$ |
| 231,446 | $Du$ | `cleaned_prior_log` | $0.003172$ | $1.66$ | $0.0981$ |
| 231,446 | $Du_{\mathrm{clean}}$ | `prior_log` | $0.001977$ | $1.15$ | $0.251$ |
| 231,446 (appendix) | $Du_{\mathrm{clean}}$ | `cleaned_prior_log` | $0.001963$ | $1.15$ | $0.252$ |

Dropping the 732 rows that have no cleaned prior raises the coefficient from $0.003698$ to $0.003811$. Those rows are 122 observations with $X^->0$ and 610 with $X^-=0$. None of the 122 outside-band rows is an upward revision. The five dropped upward revisions all have $X^-=0$. Removing them steepens the extra slope slightly, so the smaller sample is not the source of the insignificant appendix result.

Replacing $Du$ with $Du_{\mathrm{clean}}$, and keeping `prior_log`, cuts the coefficient from $0.003811$ to $0.001977$. That one swap accounts for the loss of the marginal $t$ statistic.

Replacing `prior_log` with `cleaned_prior_log` while $Du$ is still the outcome cuts the coefficient from $0.003811$ to $0.003172$ ($p=0.098$). Once the outcome is already $Du_{\mathrm{clean}}$, the same control swap moves the coefficient only from $0.001977$ to $0.001963$. The lagged cleaned level is a secondary channel. The appendix number is the relabeled outcome.

The within-band slope stays small throughout: $W^-$ is $0.000268$ ($t=0.23$) in the main text and $0.000215$ ($t=0.19$) in the appendix.

## 2. Where the upward revisions move

Cleaning does not reduce the number of upward revisions. On the intersection there are 1,676 raw ups and 1,746 cleaned ups. The ups change place.

$X^->0$ on 13,773 rows (403 dates). $X^-=0$ on the other 217,673 rows.

| Region | Raw ups | Up rate | Cleaned ups | Up rate |
|---|---:|---:|---:|---:|
| Beyond the band, $X^->0$ | 156 | $1.133\%$ | 129 | $0.937\%$ |
| Inside the band, $X^-=0$ | 1,520 | $0.698\%$ | 1,617 | $0.743\%$ |

The outside-minus-inside gap in the up rate falls from $0.434$ percentage points to $0.194$ percentage points. Every one of those 27 fewer outside ups and 97 extra inside ups is a direction flip. No other row changes $Du$.

Of the 95 raw ups that become cleaned downs, 28 are beyond the band. Of the 165 raw downs that become cleaned ups, 164 are inside the band and one is beyond it. The new ups arrive where $X^-=0$. The lost ups leave where $X^->0$. Both movements flatten the extra slope. The inside-band flips that go the other way (67 ups becoming downs) would have steepened $X^-$ on their own; they are more than offset by the 164 new inside ups.

The 28 outside reversals are $28/156=18\%$ of the raw ups beyond the band. They sit further out than the ups that keep their sign: mean $X^-$ is $1.476$ for the reversals and $1.101$ for the 128 ups that stay up. Their combined $X^-$ mass is $41.33$, against $140.88$ for the stayers, so $23\%$ of the $X^-$ mass attached to raw ups beyond the band is reclassified as a downward revision.

## 3. The data feature inside those flips

The cleaned level is

$$
b=\frac{f-cF}{1-c}, \qquad c=0.4221,
$$

with $f$ the institution's raw report and $F$ the reference consensus. The cleaned revision is $10000(\log b_t-\log b_{t-1})$. If the institution revises in the same direction as consensus but by less, $b$ moves the other way.

That is the whole set of direction changes. In all 260 flips, the consensus revision has the same sign as the raw revision and a larger absolute size. Consensus is recovered from the stored raw and cleaned levels by $F=(f-(1-c)b)/c$.

Beyond the band:

| Group | Rows | Median raw revision | Median consensus revision | Mean cleaned revision |
|---|---:|---:|---:|---:|
| Stays up | 128 | $+301$ bp | $+261$ bp | $+487$ bp |
| Up becomes down | 28 | $+69$ bp | $+350$ bp | $-143$ bp |
| Down becomes up | 1 | $-29$ bp | $-71$ bp | $+1.9$ bp |

The 28 reversals are small raw increases, median $+69$ bp and mean $+65$ bp. Consensus on those same spells rose by a median of $+350$ bp, and in every case by more than the institution's own revision. After the consensus component is removed, the mean cleaned revision is $-143$ bp. The ups that stay up are large own revisions, median $+301$ bp, against a smaller consensus move, median $+261$ bp. Their cleaned revisions stay positive and are larger than the raw ones (mean $+487$ bp). In 44 of those 128 rows the consensus move is still larger in absolute value, but not by enough to reverse the sign.

Inside the band the new ups have the same shape, with the signs flipped. The 164 raw downs that become cleaned ups have a median raw revision of $-30$ bp and a median consensus revision of $-136$ bp. Consensus fell by more than the institution in every one of those rows, so the cleaned revision is positive (mean $+42$ bp). They raise the up rate on rows with $X^-=0$.

The single outside down-to-up flip has a cleaned revision of $+1.9$ bp. It does not carry the slope.

## 4. Reading of the two tables

The main-text $X^-$ slope is a higher probability of a raw upward revision when the cumulative fixing deviation is beyond the negative band. Many of the raw ups in that tail are small revisions that followed a much larger consensus increase. At $c=0.4221$ those revisions are cleaned downs. The revisions that cleaning newly calls ups are small raw downs that followed a larger consensus decrease, and almost all of them have $X^-=0$. The extra beyond-band slope falls from $0.00370$ to $0.00196$, and its date-clustered $t$ statistic falls from $1.94$ to $1.15$.
