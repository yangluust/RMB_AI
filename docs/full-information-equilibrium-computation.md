---
header-includes:
  - \usepackage{algorithm}
  - \usepackage{algpseudocode}
  - \usepackage{longtable}
  - \usepackage{array}
---

# Full-information equilibrium: computation draft

**Status:** draft for Yang Lu's review. This draft accompanies the
[equilibrium working document](equilibrium-working-document.md).

Section 1 states the full-information model in the order of Section 2 of
Reis. Section 2 solves it, states its steady state, and derives the
responses to shocks from that steady state. Section 3 compares the
solution with the Reis benchmark. Section 4 specifies the liquidity cost
function. Section 5 gives the inputs and the algorithms. Section 6 lists
the configured values, the comparative statics of the steady state, and
the computed shock responses.

## 1. The full-information model

The equations are those of Sections 1 and 2 of the
[model source](intervention-incomplete-information-source.md), stated under
perfect foresight. Source equation numbers are given in the text, and the
matching equations of
[Reis, April 2026 version, §2](../reference/ReisCNYCNH%20-%20main%20body.md)
are noted beside them. Tags (M-n) are local to this draft.

There are four agents: domestic households, foreign investors, offshore
banks, and the government. Foreign noise traders add an exogenous demand
for deposits. As in Reis, capital controls separate the onshore and
offshore markets.

- (i) Domestic households cannot invest abroad, but they can hold CNH
  deposits.
- (ii) Foreign investors and noise traders cannot invest onshore, but they
  can hold CNH deposits.
- (iii) The government supplies CNH reserves, and offshore banks create
  CNH deposits against them.

Time is discrete, $t=0,1,2,\dots$ The paths of the tradable endowment
$y_{T,t}$, the noise position $n_t$, and the household liquidity
coefficient $\mu_t$ are known to every agent and to the policymaker from
date zero.

**Units.** The nontradable good is the numeraire and is identified with
onshore CNY. The dollar is identified with the tradable good. CNH is the
offshore currency. $S_t$ is the CNY price of one dollar, so an increase is
a depreciation. $E_t$ is the CNY price of one CNH, the basis. The dollar
price of one CNH is $p_t=E_t/S_t$.

### 1.1 Domestic households

A representative household discounts at $\beta\in(0,1)$. It values
nontradable consumption, tradable consumption, and the liquidity services
of its CNH deposits $d^h_t$:

$$
\sum_{t\geq0}\beta^t
\left[\log c_{NT,t}+\iota\log c_{T,t}
      +\frac{\mu_t}{y_{NT}}\log d^h_t\right],
\qquad \iota>0,\quad \mu_t>0.
\tag{M-1}
$$

The household saves in onshore bonds $b^h_t$, which pay $R$ in CNY, and in
CNH deposits, which pay $R^d_t$ in CNH. It receives the endowments
$y_{T,t}$ and $y_{NT}$ and a transfer $T_t$ from the government. Its
budget constraint in CNY is

$$
S_tc_{T,t}+c_{NT,t}+b^h_t+E_td^h_t
=S_ty_{T,t}+y_{NT}+Rb^h_{t-1}+E_tR^d_{t-1}d^h_{t-1}+T_t.
\tag{M-2}
$$

The source states the preferences but writes no sector budget constraints.
The constraints in (M-2), (M-6), and (M-9) adapt Reis (2), (10), and (13)
to the source's notation. Section 1.5 shows that they consolidate to the
source's balance of payments (7).

Nontradable market clearing gives $c_{NT,t}=y_{NT}$, so the marginal
utility of one CNY is $1/y_{NT}$ at every date. The household's three
conditions are

$$
R=\frac1\beta,\qquad
S_t=\frac{\iota y_{NT}}{c_{T,t}},\qquad
d^h_t=\frac{\mu_t}{E_t\psi_t}.
\tag{M-3}
$$

The first is the Euler equation for onshore bonds, Reis (4) with constant
nontradable output. The second is the intratemporal condition, source (2)
and Reis (6): higher tradable consumption goes with a stronger CNY. The
third is deposit demand, from Section 1.5 of the source and Reis (5). The
household holds deposits until the marginal liquidity benefit
$\mu_t/(y_{NT}d^h_t)$ equals the CNY opportunity cost
$E_t-\beta R^d_tE_{t+1}$ valued at $1/y_{NT}$. By the deposit rate
condition (M-8), that cost equals $E_t\psi_t$, where $\psi_t$ is the
marginal liquidity cost defined in Section 1.3. The household has no
intertemporal condition in tradables because it cannot hold dollar assets.

### 1.2 Foreign investors and noise traders

A representative foreign investor has deep pockets, linear utility over
dollar consumption $c^*_t$, and logarithmic utility from CNH deposits
$d^f_t$:

$$
\sum_{t\geq0}(R^{\$})^{-t}\left[c^*_t+\gamma\log d^f_t\right],
\qquad \gamma>0.
\tag{M-4}
$$

One CNH deposit costs $E_t/S_t$ dollars at $t$ and pays
$R^d_tE_{t+1}/S_{t+1}$ dollars at $t+1$. The first-order condition equates
the marginal liquidity service to the discounted dollar return shortfall:

$$
\frac{E_t}{S_t}-\frac{R^d_t}{R^{\$}}\frac{E_{t+1}}{S_{t+1}}
=\frac{\gamma}{d^f_t}.
\tag{M-5}
$$

This is the exact condition of Section 1.5 of the source under perfect
foresight. It matches Reis (8) with his $\Gamma_t$ equal to
$\gamma R^{\$}S_{t+1}/E_t$. Demand is positive and finite only if the left
side is positive: a CNH deposit must return less in dollars than a dollar
asset. If it returned as much or more, the investor would demand an
unlimited amount.

Foreign noise traders hold $n_t$ CNH deposits. The position is exogenous,
funded in dollars, and may have either sign. Reis has no noise traders.

### 1.3 Offshore banks

Competitive offshore banks issue CNH deposits $d_t$, hold CNH reserves
$m_t$ at the central bank, and invest the rest in onshore bonds $b^b_t$.
Reserves pay $R^m=1$ in CNH. Issuing deposits costs
$\phi(m_t/d_t,\lambda_t)$ per deposit, where $\lambda_t$ is the liquidity
policy parameter. As in Reis (9) and (10), a bank solves

$$
\begin{aligned}
&\max_{b^b_t,m_t,d_t}\ Rb^b_t+E_{t+1}\left(R^mm_t-R^d_td_t\right)\\
&\text{s.t.}\quad
b^b_t+E_tm_t+E_t\phi(m_t/d_t,\lambda_t)d_t=E_td_t.
\end{aligned}
\tag{M-6}
$$

Write $x_t=m_t/d_t$ for the reserve ratio and
$\psi(x,\lambda)\equiv\phi(x,\lambda)-x\phi_x(x,\lambda)$ for the marginal
cost of a deposit. The first-order conditions for reserves and deposits
are

$$
E_t\left[1+\phi_x(x_t,\lambda_t)\right]=\beta R^mE_{t+1},
\tag{M-7}
$$

$$
R^d_tE_{t+1}=E_tR\left[1-\psi(x_t,\lambda_t)\right].
\tag{M-8}
$$

(M-7) is reserve demand, source (3) and Reis (11). One more CNH reserve
costs $E_t(1+\phi_x)$ CNY net of the liquidity cost it saves and pays
$R^mE_{t+1}$ CNY next period. (M-8) is the deposit rate, the source's
$R^d_t=E_tR(1-\psi_t)$ and Reis (12). Bank profits are zero at these two
conditions. The source assumes $\phi_x<0$, $\phi_{xx}>0$,
$\phi_\lambda\geq0$, and $\phi_{x\lambda}<0$. Section 4 gives the owner's
full restrictions and two options for the function. Under option B, from
Reis, $\phi_x$ is a separately fitted marginal cost function and not the
derivative of $\phi$.

### 1.4 The government

The government issues onshore bonds $B^g_t$, supplies CNH reserves $M_t$,
holds dollar reserves $B^{\$}_t$ that earn $R^{\$}$, sets the liquidity
parameter $\lambda_t$, and pays the transfer $T_t$. As in Reis, it
receives the banks' liquidity costs $\phi(x_t,\lambda_t)D_t$. Its budget
constraint in CNY is

$$
\begin{aligned}
&S_tR^{\$}B^{\$}_{t-1}+B^g_t+E_tM_t+E_t\phi(x_t,\lambda_t)D_t\\
&\qquad=S_tB^{\$}_t+RB^g_{t-1}+E_tR^mM_{t-1}+T_t.
\end{aligned}
\tag{M-9}
$$

Transfers are the residual of (M-9), as in Reis (14). Full-information
policy has two legs, following Section 2.1 of the source.

**Liquidity leg.** The government pegs the basis at one, $E_t=1$ at every
date. By (M-7) with $R^m=1$, the peg requires
$-\phi_x(x_t,\lambda_t)=1-\beta$. Policy meets this by supplying reserves
so that the reserve ratio stays at its target, with the liquidity
parameter at the parity point of that target:

$$
M_t=\bar xD_t,\qquad \lambda_t=\bar\lambda,\qquad
-\phi_x(\bar x,\bar\lambda)=1-\beta.
\tag{M-10}
$$

Reis reaches the same peg with a different instrument. He varies the
reserve rate, $R^m_t=R_t(1+\phi'(M_t/D_t))$ in his (15), for whatever
reserve ratio results.

**Foreign exchange leg.** The government chooses dollar reserves
$B^{\$}_t$ so that tradable consumption follows its permanent-income path.
This is the path the household would choose if it could save in dollars at
$R^{\$}$:

$$
\frac{c_{T,t+1}}{c_{T,t}}=\beta R^{\$}.
\tag{M-11}
$$

The country's intertemporal budget sets the level of the path, as derived
in Section 2. This is the benchmark of Section 2.1 of the source. Reserves
absorb noise-trader flows without moving consumption, source (8).
Consumption responds to permanent income, and the revaluation of inherited
foreign deposits enters as a wealth effect, source (10). The source states
this to first order as a martingale, which is (M-11) with
$\beta R^{\$}=1$. For $\beta R^{\$}\neq1$, (M-11) is the extension adopted
in this draft. In Reis the paths of $M_t$ and $B^{\$}_t$ are exogenous.

### 1.5 Market clearing

The markets for reserves, deposits, and onshore bonds clear:

$$
M_t=m_t,\qquad D_t=d^h_t+d^f_t+n_t,\qquad B^g_t=b^h_t+b^b_t.
\tag{M-12}
$$

With $D_t=M_t/x_t$ and (M-3), the deposit condition is source (6). Reis
(17) is the same condition without noise traders. The nontradable market
clears with $c_{NT,t}=y_{NT}$.

For tradables, add the household budget (M-2) and the government budget
(M-9). Substitute the bank balance sheet in (M-6) and bond market
clearing. Use zero bank profits on the portfolio chosen at $t-1$,
$Rb^b_{t-1}+E_tR^mM_{t-1}=E_tR^d_{t-1}D_{t-1}$. With
$S_tc_{T,t}=\iota y_{NT}$ from (M-3), the result is the balance of
payments, source (7):

$$
\begin{aligned}
S_ty_{T,t}-\iota y_{NT}
={}&S_t\left(B^{\$}_t-R^{\$}B^{\$}_{t-1}\right)\\
&-E_t\left[(d^f_t+n_t)-R^d_{t-1}(d^f_{t-1}+n_{t-1})\right].
\end{aligned}
\tag{M-13}
$$

The left side is the trade balance. The right side is the reserve purchase
net of interest on inherited reserves, less the net inflow from
foreign-held CNH deposits. The liquidity cost does not appear. Banks pay
it to the government, which returns it to households through the transfer.
Reis (19) is the same identity without noise traders.

Net foreign assets in dollars are
$A_t\equiv B^{\$}_t-E_t(d^f_t+n_t)/S_t$. The source uses a no-Ponzi
condition in its Section 2.1 without writing it out. This draft proposes

$$
\lim_{T\to\infty}\frac{A_T}{(R^{\$})^{T}}=0.
\tag{M-14}
$$

Reis (20) instead discounts foreign CNH deposits at their own return.

### 1.6 Equilibrium

Under the liquidity leg (M-10), $x_t=\bar x$ and $E_t=1$ at every date.
The marginal deposit cost and the deposit return are then constants, and
household deposits follow from (M-3):

$$
\psi_t=\bar\psi\equiv\psi(\bar x,\bar\lambda),\qquad
R^d_t=\bar R^d\equiv R(1-\bar\psi),\qquad
d^h_t=\frac{\mu_t}{\bar\psi}.
\tag{M-15}
$$

Banks supply any quantity of deposits at the return $\bar R^d$, because
reserves are supplied to keep their cost per deposit at $\bar\psi$.

**Definition.** Take as given the parameters, the paths
$\{y_{T,t},n_t,\mu_t\}_{t\geq0}$, and the inherited values $B^{\$}_{-1}$,
$d^f_{-1}$, $n_{-1}$, and $R^d_{-1}$. A full-information equilibrium is a
set of paths $\{c_{T,t},S_t,E_t,x_t,d^h_t,d^f_t,D_t,R^d_t\}_{t\geq0}$ and
$\{M_t,B^{\$}_t,\lambda_t\}_{t\geq0}$ such that

1. the private conditions (M-3), (M-5), (M-7), and (M-8) and the clearing
   conditions (M-12) and (M-13) hold at every date;
2. policy follows the liquidity leg (M-10) and the foreign exchange leg
   (M-11);
3. the terminal condition (M-14) holds;
4. consumption, prices, household and foreign deposits, aggregate
   deposits, CNH reserves, and gross returns are positive. Both $n_t$ and
   $B^{\$}_t$ may have either sign.

**Reduction to three unknowns.** With (M-15) and
$S_t=\iota y_{NT}/c_{T,t}$, every variable follows from tradable
consumption, foreign deposits, and dollar reserves. Three conditions
determine $(c_{T,t},d^f_t,B^{\$}_t)$: the consumption path (M-11) with its
level, foreign deposit demand (M-5), and the balance of payments (M-13).
In Reis the unknowns are $(x_t,d^f_t,E^{\$}_t)$ and the three conditions
are his (21) to (23), given paths for $M_t$ and $B^{\$}_t$. Section 2
solves the three conditions and Section 3 sets the two systems side by
side.

## 2. Solving the equilibrium

Write $K=\iota y_{NT}$ for CNY spending on tradables and $c_t$ for
$c_{T,t}$ where no confusion arises.

### 2.1 Recovering prices, deposits, and reserves

Full-information policy chooses $x_t=\bar x$, $\lambda_t=\bar\lambda$,
and hence $E_t=1$, $\psi_t=\bar\psi$, $R_t^d=\bar R^d$ at every date.
For a candidate consumption path, source equations (2) and (6) and reserve
policy give

$$
S_t=K/c_{T,t},\qquad d_t^h=\mu_t/\bar\psi,\qquad
D_t=d_t^h+d_t^f+n_t,\qquad M_t=\bar xD_t.
\tag{FI-1}
$$

With $E_t=E_{t+1}=1$, the exact foreign-investor condition (M-5) is

$$
\frac1{S_t}-\frac{\bar R^d}{R^{\$}S_{t+1}}
=\frac{\gamma}{d_t^f}.
\tag{FI-2}
$$

Writing $a=\bar R^d/R^{\$}$, this gives

$$
d_t^f=\frac{\gamma K}{c_{T,t}-a c_{T,t+1}},
\qquad c_{T,t}>a c_{T,t+1}.
\tag{FI-3}
$$

For constant consumption, (FI-1) implies $S_{t+1}=S_t$ because
$K=\iota y_{NT}$ is constant. Substituting this into (FI-2) gives
$[1-\bar R^d/R^{\$}]/S_t=\gamma/d_t^f$, hence
$d_t^f=\kappa S_t$ with
$\kappa=\gamma R^{\$}/(R^{\$}-\bar R^d)$, as in Section 2.1 of the source.

Let $F_t=d_t^f+n_t$. Given the inherited $B^{\$}_{-1}$,
$F_{-1}=d^f_{-1}+n_{-1}$, and $R^d_{-1}$, source equation (7), which is
(M-13), determines the dollar-reserve stock needed to implement the
candidate path:

$$
B_t^{\$}=R^{\$}B_{t-1}^{\$}+y_{T,t}-c_{T,t}
  +\frac{F_t-R^d_{t-1}F_{t-1}}{S_t},
\qquad R^d_{t-1}=\bar R^d\quad(t\geq1).
\tag{FI-4}
$$

The equivalent external-asset identity gives a residual check for the reserve recursion.

$$
\begin{aligned}
A_t&=B_t^{\$}-F_t/S_t,\\
A_t&=R^{\$}A_{t-1}+y_{T,t}-c_{T,t}
 +F_{t-1}\left(\frac{R^{\$}}{S_{t-1}}
                  -\frac{R^d_{t-1}}{S_t}\right).
\end{aligned} \tag{FI-5}
$$

The last term contains the return gap and the revaluation of inherited
foreign CNH liabilities. Calculate $\Delta B_t^{\$}$ and $\Delta M_t$ as
differences of the resulting stocks.

### 2.2 A present value budget

Equations (FI-1) to (FI-5) recover the other variables from an
admissible consumption path. The foreign exchange leg (M-11) fixes the
growth rate of that path. Its level comes from the country's
intertemporal budget, derived here. To implement the source's no-Ponzi
argument, the draft proposes a zero discounted terminal net asset value,
(M-14). A finite horizon computation should state its continuation or
terminal asset treatment and check convergence as the horizon increases.
The selected terminal reserve level affects the consumption path.

Set $q=1/R^{\$}$. The foreign investor condition implies

$$
d_t^f(p_t-q\bar R^d p_{t+1})=\gamma.
$$

Each new foreign deposit position contributes exactly $\gamma$ in dollars
at date $t$ after counting its discounted repayment. The inherited CNH
liabilities still have to be repaid at the date-zero exchange rate, and
exogenous noise positions have their own cash flows. Collect those terms
in the consumption weights

$$
w_0=1+\frac{R^d_{-1}(d^f_{-1}+n_{-1})-n_0}{K},
\qquad
w_t=1+\frac{\bar R^d n_{t-1}-n_t}{K}\quad(t\geq1).
$$

The weight $w_0$ exceeds one when inherited foreign deposits are positive
and $n_0=0$. The inherited liability is fixed in CNH. Higher date-zero
consumption means a stronger CNY, by (FI-1), and so a larger dollar
repayment.

Discount (FI-4), sum through date $T$, and pair each issue with its
repayment through that date. The resulting finite-date identity is

$$
q^T\bigl(A_T+p_Tn_T+\gamma\bigr)
=R^{\$}B_{-1}^{\$}
 +\sum_{t=0}^T q^t(y_{T,t}+\gamma-w_t c_t).
\tag{FI-7}
$$

The terminal adjustment removes the noise position from $A_T$ and
accounts for the last foreign deposit issue whose repayment lies beyond
$T$. For $R^{\$}>1$, convergent present values, and a continuation that
satisfies $q^T p_Tn_T\to0$, the proposed condition $q^T A_T\to0$ is
equivalent to

$$
\sum_{t=0}^\infty q^t w_t c_t=W,\qquad
W=R^{\$}B_{-1}^{\$}+
  \sum_{t=0}^\infty q^t(y_{T,t}+\gamma).
\tag{FI-8}
$$

The condition on the noise position holds, for example, for bounded
$n_t$ and $c_t$. Equation (FI-7) can also be checked date by date against
the reserve recursion before taking a limit.

### 2.3 The consumption path

The foreign exchange leg (M-11) gives $c_t=c_0(\beta R^{\$})^t$.
Substitute this into (FI-8) and use $q\beta R^{\$}=\beta$. The budget then
fixes the level:

$$
\begin{aligned}
c_t&=c_0(\beta R^{\$})^t,\qquad c_0=\frac{W}{\Omega},\\
\Omega&\equiv\sum_{t=0}^{\infty}\beta^tw_t
=\frac1{1-\beta}+\theta_0
 -\frac{\bar\psi}{K}\sum_{t=0}^{\infty}\beta^tn_t,
\qquad
\theta_0\equiv\frac{R^d_{-1}(d^f_{-1}+n_{-1})}{K}.
\end{aligned}
\tag{FI-9}
$$

Here $\theta_0$ is the inherited foreign CNH liability, with interest,
relative to CNY spending on tradables. The closed form of $\Omega$ uses
$\beta\bar R^d=1-\bar\psi$. The path requires $W>0$ and $\Omega>0$, and
$\Omega$ converges for bounded noise positions.

Two terms move date-zero consumption away from $(1-\beta)W$. A larger
inherited liability lowers it, because the dollar value of that liability
rises with consumption at date zero. Positive noise positions raise it.
Noise traders accept the deposit return, so the country earns the wedge
$\bar\psi$ on each position they hold.

**Foreign deposits.** Along (FI-9),
$c_t-ac_{t+1}=(1-\beta\bar R^d)c_t=\bar\psi c_t$. By (FI-3),

$$
d^f_t=\frac{\gamma K}{\bar\psi c_t}=\frac{\gamma}{\bar\psi}S_t.
$$

Foreign deposits are positive and finite at every date. Foreign investors
hold a constant dollar value $\gamma/\bar\psi$ of CNH deposits, which
equals the source's $\kappa$ when $\beta R^{\$}=1$.

**Relation to the source.** With $n_t=0$ and $\beta R^{\$}=1$,
consumption is constant at $c=(1-\beta)W/(1+\theta)$ with
$\theta=(1-\beta)\theta_0$, the annuity value in Section 2.1 of the
source. If the inherited deposits satisfy $d^f_{-1}=\kappa S_{-1}$ and
$R^d_{-1}=\bar R^d$, this is source (10). Under (FI-9),
$q^Tp_Tn_T=\beta^Tc_0n_T/K$, so the condition on the noise position in
Section 2.2 holds for bounded $n_t$ whether or not $\beta R^{\$}=1$.

**Why the path is not chosen by unrestricted welfare maximization.** An
earlier version of this draft chose the consumption path to maximize
household utility $\sum_t\beta^t\iota\log c_t$ subject to (FI-8). That
problem gives $c_t$ proportional to $(\beta R^{\$})^t/w_t$, so consumption
is lower at dates with a higher weight. With positive inherited foreign
deposits, $w_0>1$. The planner would then lower date-zero consumption,
which weakens the CNY and cuts the dollar value of the inherited CNH
liability, and let the CNY recover at date one. Foreign investors foresee
the recovery. By (FI-3), with positive weights, their demand at date $t$
is finite only if

$$
\frac{w_t}{w_{t+1}}<\frac1{1-\bar\psi}.
$$

With no noise positions, the condition at date zero is
$\theta_0<\bar\psi/(1-\bar\psi)$. The source reports $\theta_0$ of about
one half in Reis's calibration. Cost option A has $\bar\psi<1-\beta$ by
(FI-0a), so at that magnitude the condition fails for every
$\beta\geq2/3$. Cost option B with Reis's constants has
$\bar\psi<1.13(1-\beta)$ for any admissible target, by the bound stated
after (FI-0b), so the condition fails there as well for every
$\beta\geq0.71$. Welfare then rises as the path approaches the
boundary at which foreign demand is unbounded, and no optimum is attained.
The same failure arises at a later date when a large noise position is
repaid. The benchmark in Section 2 of the source does not use the exchange
rate to revalue CNH positions, and (FI-9) follows it. The tag (FI-6)
belonged to the maximization problem and is no longer used.

### 2.4 Three equations for three unknowns at each date

Reis's Proposition 1 solves for three constant quantities on a balanced
growth path, with deposits expressed relative to output. The system below
solves for three quantities in levels at each date, given the previous
date's positions and the full exogenous paths. Future exogenous values
enter through coefficients computed before solving.

**Inputs.** Read $\beta,\iota,y_{NT},\gamma,R^{\$},\bar x$ and the
paths of $y_{T,t}$, $n_t$, and $\mu_t$ including their continuation.
Cost option B also needs the constants $\lambda_1$, $\lambda_3$, and
$\rho$ of (FI-E). Take $B_{-1}^{\$}$, $d_{-1}^f$, $n_{-1}$, and
$R_{-1}^d$ as initial values. Set $K=\iota y_{NT}$. Take $\bar\psi$ from
(FI-0a) under option A and from (FI-0b) under option B. Set
$\bar R^d=(1-\bar\psi)/\beta$.

**Known coefficients.** Compute wealth $W$ and the sum $\Omega$ once, from
the endowment path, the noise path, and the inherited positions. The
weights $w_t$ are needed only for the check (FI-7).

$$
\begin{aligned}
W &= R^{\$}B_{-1}^{\$}
      +\sum_{j=0}^{\infty}\frac{y_{T,j}+\gamma}{(R^{\$})^j},\\
\Omega &= \frac1{1-\beta}
      +\frac{R_{-1}^d(d_{-1}^f+n_{-1})}{K}
      -\frac{\bar\psi}{K}\sum_{j=0}^{\infty}\beta^jn_j,\\
w_0 &= 1+\frac{R_{-1}^d(d_{-1}^f+n_{-1})-n_0}{K},\\
w_t &= 1+\frac{\bar R^d n_{t-1}-n_t}{K}\qquad(t\geq1).
\end{aligned}
$$

**Solve for $(c_t,d_t^f,B_t^{\$})$.** Use $F_t=d_t^f+n_t$ and
$R_{t-1}^d=\bar R^d$ for $t\geq1$. At each date, solve the rows in
order.

$$
\begin{aligned}
c_t
  &=\frac{W}{\Omega}(\beta R^{\$})^t
    &&\text{Permanent-income path},\\
\bar\psi\,c_t d_t^f
  &=\gamma K
    &&\text{Foreign deposit demand},\\
B_t^{\$}-R^{\$}B_{t-1}^{\$}
  &=y_{T,t}-c_t+\frac{c_t}{K}
       (F_t-R^d_{t-1}F_{t-1})
    &&\text{Balance of payments}.
\end{aligned}
\tag{FI-10}
$$

The first row implies $c_{t+1}/c_t=\beta R^{\$}$. Substituting this into
foreign deposit demand (FI-3) gives the second row, so its forward term is
a known constant. Recover $S_t=K/c_t$, $d_t^h=\mu_t/\bar\psi$,
$D_t=d_t^h+d_t^f+n_t$, and $M_t=\bar xD_t$.

**Conditions for this direct solve.** Use $R^{\$}>1$, convergent
present values, a continuation with $(R^{\$})^{-T}n_T/S_T\to0$,
and the proposed terminal condition $(R^{\$})^{-T}A_T\to0$, where
$A_T=B_T^{\$}-F_T/S_T$. Check $W>0$, $\Omega>0$, and $D_t>0$ at every
date. Foreign deposits are positive by the second row because
$\bar\psi>0$.

This is the contemporaneous allocation in Section 2 of the
[model source](intervention-incomplete-information-source.md). The
configuration supplies the full paths of $y_{T,t}$, $n_t$, and $\mu_t$.
Equations (2), (3), (6), and (7) of the source and (M-5) of this draft
supply the exact private conditions. Equations (8), (10), and (11) of the
source provide first-order comparisons under their stated assumptions.

### 2.5 Which consumption paths policy can implement

The permanent-income path is one of many paths that reserve policy could
deliver. Households cannot hold dollars, so tradable consumption at each
date is what the reserve purchase leaves through (FI-4). A consumption
path can be implemented if it meets three conditions.

1. **The budget.** The path satisfies (FI-8),
   $\sum_tq^tw_tc_t=W$. Date-zero consumption carries the weight $w_0$,
   which includes the revaluation of the inherited CNH liabilities.
2. **A cap on growth.** By (FI-3), foreign deposit demand is finite only
   if $c_t>ac_{t+1}$. With $a=\bar R^d/R^{\$}=(1-\bar\psi)/(\beta R^{\$})$,
   this is the cap (FI-11) below.
3. **Positivity.** $c_t>0$ and $D_t>0$ at every date.

$$
\frac{c_{t+1}}{c_t}<\frac{\beta R^{\$}}{1-\bar\psi}.
\tag{FI-11}
$$

A foreseen appreciation of the CNY beyond the trend $\beta R^{\$}$ cannot
exceed the wedge $\bar\psi$. Beyond that point a CNH deposit returns at
least as much in dollars as a dollar asset, and foreign demand is
unbounded. The permanent-income path (FI-9) grows at $\beta R^{\$}$, so it
lies below the cap by the factor $1-\bar\psi$.

There is no matching floor. Consumption can fall at any rate. Foreign
deposits then shrink toward $\gamma S_t$ and stay positive. Dollar
reserves may have either sign in this draft, so only the budget limits a
falling path.

**The cap and the liquidity cost function.** With the basis at one and
$R^m=1$, reserve demand (M-7) gives $-\phi_x=1-\beta$. The wedge is then

$$
\bar\psi=\phi(\bar x,\bar\lambda)+\bar x(1-\beta).
\tag{FI-12}
$$

The wedge is the liquidity cost per deposit plus the interest forgone on
the reserves held against it. The cost function and the target $\bar x$
therefore set the cap.

| Cost option of Section 4 | Wedge $\bar\psi$ | Cap on $c_{t+1}/c_t$ |
|---|---|---|
| A. Rational function (FI-C), any target $0<\bar x<1$ | $(1-\sqrt\beta)(1+\bar x\sqrt\beta)$, between $1-\sqrt\beta$ and $1-\beta$ | Between $\sqrt\beta R^{\$}$ and $R^{\$}$ |
| B. Reis's function (FI-E), any target $1/(1+\lambda_1)<\bar x<1$ | $(1-\beta)\left[\bar x+(1-\bar x)^{\lambda_3-\lambda_1}/(\rho\bar x)\right]$ | $\beta R^{\$}/(1-\bar\psi)$ |

Under option A the wedge rises with the target $\bar x$. The interest
forgone on a larger reserve holding outweighs the fall in the liquidity
cost. Under option B the interest term $(1-\beta)\bar x$ also rises with
the target, and the liquidity cost term falls with it when
$\lambda_3\geq\lambda_1$.

Under either option the wedge cannot move far while the basis stays at
one and reserves pay $R^m=1$. A larger wedge, and so a looser cap, needs
a basis away from one or a different reserve rate, which is Reis's
instrument. A larger wedge also lowers household deposits, because
$d^h_t=\mu_t/(E_t\psi_t)$.

### 2.6 Steady state

In a steady state every exogenous value and every stock is constant. The
endowment and the liquidity coefficient are at the long-run levels
$\bar y_T$ and $\bar\mu$ of (FI-13), noise positions are zero, and the
basis is at one with $R^m=1$. The exchange rate $S$ is the target, and
the reserve ratio $x$ is constant. Write $\bar\lambda(x)$, $\bar\psi(x)$,
and $\bar R^d(x)$ for the parity point (FI-0) with $x$ in place of
$\bar x$.

With constant values, foreign deposit demand (FI-2), deposit clearing
(FI-1), and the balance of payments (FI-4) become

$$
\begin{aligned}
d^f&=\kappa(x)S,\qquad
\kappa(x)=\frac{\gamma R^{\$}}{R^{\$}-\bar R^d(x)},\\
d^h&=\frac{\bar\mu}{\bar\psi(x)},\qquad D=d^h+d^f,\qquad M=xD,\\
(R^{\$}-1)B^{\$}&=\frac KS-\bar y_T
 +\bigl(\bar R^d(x)-1\bigr)\kappa(x).
\end{aligned}
\tag{FI-16}
$$

The first row is the constant-consumption case of Section 2.1 and needs
$R^{\$}>\bar R^d(x)$. The third row needs $R^{\$}>1$. Consumption is
$c=K/S$, and net foreign assets are $A=B^{\$}-d^f/S$.

**Policies that deliver a target.** Given $S$ and $x$, (FI-16) returns
the liquidity scale $\bar\lambda(x)$, CNH reserves $M$, and dollar
reserves $B^{\$}$. The target alone leaves $x$ free. The policies that
deliver a given $S$ therefore form a curve
$(\bar\lambda(x),M(x),B^{\$}(x))$ indexed by the reserve ratio. With
dollar reserves given in place of the exchange rate, the third row gives

$$
S=\frac{K}{\bar y_T+(R^{\$}-1)B^{\$}
 -\bigl(\bar R^d(x)-1\bigr)\kappa(x)},
\tag{FI-17}
$$

which needs a positive denominator.

**Relation to Reis.** (FI-16) is the system of Reis's Proposition 1 at
unit growth. With $g=1$ and $Y=y_{NT}+Sy_T$, his (26) is the third row,
his (27) is the first row, and his (28) is the second row. Section 5.3
notes a typo in his (27). Three things differ.

- **Direction.** Reis takes $M$ and $B^{\$}$ as given and solves for
  $(S,x,d^f)$. Here $S$ is given and the system returns the policies.
- **The wedge.** Reis holds the cost function fixed and lets the reserve
  rate adjust, his (15), so his wedge is $\tilde\psi(x)$. Here $R^m=1$
  and the liquidity scale adjusts, so the wedge is $\bar\psi(x)$, as in
  (FI-12).
- **Foreign demand.** His $\Gamma$ is a constant. Here
  $\Gamma=\gamma R^{\$}S$, as in Section 3.1, so foreign deposits move in
  proportion to the exchange rate.

**Relation to the dynamic computation.** When $\beta R^{\$}=1$, the
steady state at $x=\bar x$ is the path of (FI-9) that starts from its own
positions. With $d^f_{-1}=d^f$, $R^d_{-1}=\bar R^d$, $B^{\$}_{-1}=B^{\$}$,
no noise positions, and the endowment constant at $\bar y_T$, (FI-9)
gives $c_t=K/S$ at every date. When $\beta R^{\$}\neq1$, the path of
(FI-9) grows at $\beta R^{\$}$ and is not a steady state.

### 2.7 Responses to shocks from the steady state

This section derives the full-information response to an innovation in
the tradable endowment, the noise position, or the household liquidity
coefficient. Through date $-1$ the economy is at the steady state of
Section 2.6 with $x=\bar x$ and $\beta R^{\$}=1$. Bars denote the values
of that steady state. For a variable $X$, the response is
$\tilde X_t\equiv X_t-\bar X$ and the change is
$\Delta X_t\equiv X_t-X_{t-1}$, so $\Delta X_0=\tilde X_0$.

**The experiment.** The innovations of source (1) arrive at date zero and
are zero at every later date. Each path then decays at its own
persistence, as in (FI-13), with $\rho_y$ for the source's $\rho$:

$$
y_{T,t}=\bar y_T+\rho_y^{\,t}\varepsilon^y,\qquad
n_t=\rho_n^{\,t}\varepsilon^n,\qquad
\mu_t=\bar\mu+\rho_\mu^{\,t}\varepsilon^\mu,\qquad t\geq0.
\tag{FI-18}
$$

Here $\rho^0=1$ also when $\rho=0$. No agent foresees the innovations
before date zero, so the positions inherited at date zero are those of
the steady state: $B^{\$}_{-1}=\bar B^{\$}$, $d^f_{-1}=\bar d^f$,
$n_{-1}=0$, $R^d_{-1}=\bar R^d$, and $M_{-1}=\bar M$. From date zero the
paths (FI-18) are known, and policy follows the two legs of Section 1.4.
The response is therefore the equilibrium of Section 2.4 for these paths
and inherited values. The reserve ratio, the liquidity scale, the basis,
the wedge, and the deposit return stay at their steady-state values.

Three constants of the steady state appear below:

$$
\theta_0\equiv\frac{\bar R^d\bar d^f}{K},\qquad
\theta\equiv\frac{R^{\$}-1}{R^{\$}}\,\theta_0,\qquad
\bar\Omega\equiv\frac{R^{\$}}{R^{\$}-1}+\theta_0
=\frac{R^{\$}(1+\theta)}{R^{\$}-1}.
$$

$\theta_0$ is that of (FI-9) at the steady-state positions, $\theta$ is
its annuity value in Section 2.1 of the source, and $\bar\Omega$ is the
sum $\Omega$ of (FI-9) in the steady state, where
$1/(1-\beta)=R^{\$}/(R^{\$}-1)$.

**Consumption and the exchange rate.** The innovations enter (FI-9)
through wealth and through the sum of weights. By (FI-18),

$$
W=\bar c\,\bar\Omega+\frac{R^{\$}\varepsilon^y}{R^{\$}-\rho_y},
\qquad
\Omega=\bar\Omega-\frac{R^{\$}\bar\psi\,\varepsilon^n}{K(R^{\$}-\rho_n)}.
$$

The first term of $W$ is steady-state wealth, because the steady state
is the path of (FI-9) from its own positions. With $\beta R^{\$}=1$,
consumption is constant from date zero at $c_0=W/\Omega$, and the
exchange rate is constant at $S_0=K/c_0$. Subtracting
$\bar c\,\bar\Omega$ from $c_0\Omega=W$ gives

$$
\tilde c\equiv c_0-\bar c
=\frac{1}{1+\theta}\left[
\frac{R^{\$}-1}{R^{\$}-\rho_y}\,\varepsilon^y
+\frac{R^{\$}-1}{R^{\$}-\rho_n}\,\bar\psi\,\frac{\varepsilon^n}{S_0}
\right].
\tag{FI-19}
$$

Consumption and the exchange rate move once, at date zero, and stay at
their new levels. The liquidity coefficient does not enter. The
endowment term is linear in $\varepsilon^y$. The noise term contains
$S_0$, which $c_0=W/\Omega$ gives explicitly.

**Deposits and CNH reserves.** With $\beta R^{\$}=1$,
$\kappa=\gamma/\bar\psi$, and Section 2.3 gives $d^f_t=\kappa S_0$ at
every date. With $d^h_t=\mu_t/\bar\psi$ and $M_t=\bar xD_t$,

$$
\tilde d^f=-\bar d^f\,\frac{\tilde c}{c_0},\qquad
\tilde d^h_t=\frac{\rho_\mu^{\,t}\varepsilon^\mu}{\bar\psi},\qquad
\tilde M_t=\bar x\left(\tilde d^h_t+\tilde d^f
+\rho_n^{\,t}\varepsilon^n\right).
\tag{FI-20}
$$

**Net foreign assets and dollar reserves.** Subtract the steady-state
form of the asset identity (FI-5) from (FI-5) itself. At date zero the
inherited deposits $\bar d^f$ are repaid at the new exchange rate, so

$$
\tilde A_0=\varepsilon^y-(1+\theta_0)\,\tilde c.
$$

The term $\theta_0\tilde c$ is the revaluation loss of source (9). For
$t\geq1$ the exchange rate is constant, and
$R^{\$}-\bar R^d=R^{\$}\bar\psi$, so

$$
\tilde A_t=R^{\$}\tilde A_{t-1}+\rho_y^{\,t}\varepsilon^y-\tilde c
+R^{\$}\bar\psi\,\frac{\rho_n^{\,t-1}\varepsilon^n}{S_0}.
$$

The last term is the wedge the country earns on the noise position held
from $t-1$. The solution of this recursion from $\tilde A_0$ is

$$
\begin{aligned}
\tilde A_t&=\frac{\tilde c}{R^{\$}-1}
-\frac{\rho_y^{\,t+1}\varepsilon^y}{R^{\$}-\rho_y}
-\frac{R^{\$}\bar\psi}{R^{\$}-\rho_n}\,
 \frac{\rho_n^{\,t}\varepsilon^n}{S_0},\\
\tilde B^{\$}_t&=\tilde A_t+\frac{\rho_n^{\,t}\varepsilon^n}{S_0}.
\end{aligned}
\tag{FI-21}
$$

At $t=0$ the first line equals $\varepsilon^y-(1+\theta_0)\tilde c$
exactly when (FI-19) holds. (FI-19) is thus the condition that the
solution has no term in $(R^{\$})^t$, which is the terminal condition
(M-14). The second line uses $A_t=B^{\$}_t-(d^f_t+n_t)/S_t$ and
$d^f_t/S_0=\kappa$. The date-zero flows are

$$
\Delta B^{\$}_0=\varepsilon^y-(1+\theta_0)\,\tilde c
+\frac{\varepsilon^n}{S_0},
\qquad
\Delta M_0=\bar x\left(\frac{\varepsilon^\mu}{\bar\psi}+\varepsilon^n
-\bar d^f\,\frac{\tilde c}{c_0}\right).
\tag{FI-22}
$$

(FI-19) to (FI-22) are exact. They hold for innovations of any size
that keep $W$, $\Omega$, $D_t$, $y_{T,t}$, and $\mu_t$ positive, and for
the three innovations together. To first order in the innovations,
replace $S_0$ by $\bar S$ and $c_0$ by $\bar c$ on the right sides.

**Household liquidity shock.** With $\varepsilon^\mu$ alone,
$\tilde c=0$. The exchange rate, foreign deposits, net foreign assets,
and dollar reserves do not move at any date. Household deposits rise by
$\rho_\mu^{\,t}\varepsilon^\mu/\bar\psi$, and CNH reserves rise by
$\bar x$ times that amount:

$$
\Delta M_0=\bar x\,\Delta d^h_0,\qquad \Delta B^{\$}_t=0.
$$

This is the second line of source (8), and it is exact.

**Noise shock.** With $\varepsilon^n$ alone,

$$
\tilde c=\frac{1}{1+\theta}\,\frac{R^{\$}-1}{R^{\$}-\rho_n}\,
\bar\psi\,\frac{\varepsilon^n}{S_0},
\qquad
\Delta B^{\$}_0=\frac{\varepsilon^n}{S_0}-(1+\theta_0)\,\tilde c,
\qquad
\Delta M_0=\bar x\left(\varepsilon^n-\bar d^f\,\frac{\tilde c}{c_0}\right).
$$

The first line of source (8) is $\Delta M_t=xn_t$ and
$\Delta B^{\$}_t=n_t/S_t$ at a basis of one. It is the case
$\tilde c=0$. Here $\tilde c$ has the sign of $\varepsilon^n$. Take an
inflow, $\varepsilon^n>0$. Noise traders accept the deposit return,
which is below the dollar return by $R^{\$}\bar\psi$. The country earns
that wedge on the position in each period it is held, and consumption
rises by the annuity value of the earnings. The CNY then appreciates,
foreign deposits fall, and the inherited deposits are revalued, so both
flows are smaller than in (8). Relative to the dollar inflow
$\varepsilon^n/S_0$, $\tilde c$ is below $\bar\psi$, so the gap is of
the order of the wedge. At later dates dollar reserves fall with the
position. They settle at $\bar B^{\$}+\tilde c/(R^{\$}-1)$, and the
interest on the added reserves pays for the higher consumption.

**Endowment shock.** With $\varepsilon^y$ alone, and
$s(\rho)\equiv(1-\rho)/(R^{\$}-\rho)$ as in the source,

$$
\begin{aligned}
\tilde c&=\frac{1}{1+\theta}\,
 \frac{R^{\$}-1}{R^{\$}-\rho_y}\,\varepsilon^y,\\
\Delta B^{\$}_0&=s(\rho_y)\,\varepsilon^y-(\theta_0-\theta)\,\tilde c
 =s(\rho_y)\,\varepsilon^y-\frac{\theta_0}{R^{\$}}\,\tilde c,\\
\Delta M_0&=-\bar x\,\bar d^f\,\frac{\tilde c}{c_0}.
\end{aligned}
\tag{FI-23}
$$

The second line is (FI-22) with
$\varepsilon^y-\tilde c=s(\rho_y)\varepsilon^y+\theta\tilde c$, which
follows from the first line. Take a windfall, $\varepsilon^y>0$.
Consumption rises by the annuity value of the windfall, less the share
that the revaluation transfers to foreign holders. The CNY appreciates
once, to $S_0=K/(\bar c+\tilde c)$, and stays there at any persistence.
CNH reserves fall at date zero and stay at the lower level. At later
dates the reserve purchase is the saved share of the remaining
windfall,

$$
\Delta B^{\$}_t=s(\rho_y)\,\rho_y^{\,t}\,\varepsilon^y,\qquad t\geq1,
$$

and dollar reserves converge to $\bar B^{\$}+\tilde c/(R^{\$}-1)$.

The date-zero purchase is positive if and only if
$\rho_y<1/(1+\theta)$. At a higher persistence the revaluation outflow
exceeds the saving, and full information calls for a sale of dollars,
as the source states for a permanent shock.

**Relation to the source.** The table sets the results beside source
(8), (10), and (11).

| Source equation | Result here | Difference |
|---|---|---|
| (8), household deposit demand | $\Delta M_0=\bar x\,\Delta d^h_0$ and $\Delta B^{\$}_t=0$ | None. |
| (8), noise inflow | $\Delta M_0=\bar x(\varepsilon^n+\tilde d^f)$ and $\Delta B^{\$}_0=\varepsilon^n/S_0-(1+\theta_0)\tilde c$ | Consumption rises by the annuity value of the wedge earned on the noise position. (8) omits it, and so does (10), which has no noise term. The gap is of the order of $\bar\psi$ relative to the inflow. |
| (10) | Holds at every date after an endowment shock | None. |
| (11), consumption | First line of (FI-23) | None. The line is exact. |
| (11), dollar reserves | Second line of (FI-23) | The source writes $s(\rho)\varepsilon^y-\theta_0\Delta c_{T,t}$ and states that it drops $\theta\Delta c_{T,t}$. (FI-23) keeps that term. |
| (11), CNH reserves | Third line of (FI-23) | $c_0$ replaces $\bar c_T$, a second-order difference. |

The steady state (FI-16) at $x=\bar x$ is (S1) to (S8) of the working
document with $\bar n=0$.

## 3. Differences from the Reis benchmark

### 3.1 The equilibrium systems side by side

Both models have perfect foresight and peg the offshore basis at one.
Bahaj and Reis supply paths for offshore reserves $M_t$ and dollar
reserves $B_t^{\$}$. They solve for the dollar exchange rate, foreign
deposits, and the reserve ratio. In the full-information model here,
policy fixes the reserve ratio at $\bar x$ and keeps tradable consumption
on its permanent-income path. The solution gives the consumption path,
foreign deposits, and the dollar reserves needed to implement that path.
[Reis, April 2026 version, §2.6](../reference/ReisCNYCNH%20-%20main%20body.md)

For the comparison, write the onshore price of a dollar as $S_t$
($E_t^{\$}$ in Reis) and the dollar price of one CNH as $p_t=1/S_t$
under the basis peg. Let $c_t=c_{T,t}$ and
$V_t=B_t^{\$}-R^{\$}B_{t-1}^{\$}$ denote the reserve purchase net of
interest on inherited reserves. In Reis, $c_t=\iota y_{NT,t}/S_t$ and
$R_t^d=R_t(1-\psi(x_t))$. In the full-information model,
$c_t=\iota y_{NT}/S_t$, the deposit return is fixed at $\bar R^d$, and
$F_t=d_t^f+n_t$.

| Role | Reis (21)–(23) | Full-information model |
|---|---|---|
| Policy inputs and unknowns | Given $M_t$ and $B_t^{\$}$, solve for $(S_t,d_t^f,x_t)$. | Given $\bar x$ and the exogenous paths, solve for $(c_t,d_t^f,B_t^{\$})$. |
| Balance of payments | $V_t=y_{T,t}-c_t+p_t(d_t^f-R_{t-1}^d d_{t-1}^f)$, (21) in dollars. | $V_t=y_{T,t}-c_t+p_t(F_t-R_{t-1}^d F_{t-1})$, (FI-4). |
| Foreign deposit demand | $d_t^f=\dfrac{\Gamma_t}{R^{\$} S_{t+1}/S_t-R_t^d}$, (22). | $d_t^f=\dfrac{\gamma R^{\$}S_{t+1}}{R^{\$} S_{t+1}/S_t-\bar R^d}$, from (FI-2). |
| Deposit clearing | $d_t^f=M_t/x_t-d_t^h$, (23). Given $M_t$, this helps determine $x_t$. | $M_t=\bar x(d_t^h+d_t^f+n_t)$, (FI-1). Given $\bar x$, this recovers $M_t$. |
| Condition selecting the consumption path | Together, (21)–(23) and the boundary conditions determine $S_t$ and hence $c_t$ for the supplied policy paths. | The foreign exchange leg (M-11) sets the growth rate of $c_t$, and the present value budget (FI-8) sets its level. This gives (FI-9). |

**Reading the foreign deposit row.** Both formulas use the same
exchange rate term $R^{\$}S_{t+1}/S_t$. Reis's deposit return $R_t^d$
can vary with the reserve ratio and the domestic interest rate. In this
draft, both are fixed, so the deposit return is $\bar R^d$. Reis takes
the path of $\Gamma_t$ as given in §2.6. The draft fixes the underlying
liquidity preference $\gamma$, so its numerator still moves with
$S_{t+1}$. The two demand equations coincide when
$R_t^d=\bar R^d$ and $\Gamma_t=\gamma R^{\$}S_{t+1}$.

### 3.2 Why the systems differ

- **The policy experiment changes which variables are given.** Reis
  varies reserve supply and lets the reserve ratio respond through
  deposit clearing. Here reserve supply adjusts to hold the ratio fixed.
  This moves deposit clearing out of the three equations used to solve for
  $(c_t,d_t^f,B_t^{\$})$. The permanent-income path takes its place.
  Dollar reserves change roles in the same way. Reis takes their path as
  given and the exchange rate clears the balance of payments. Here the
  consumption path is set and dollar reserves clear it.
- **Deposit supply is perfectly elastic here.** In Reis, reserves are
  given, so the quantity of deposits moves the reserve ratio and with it
  the deposit return $R_t(1-\psi(x_t))$. Here reserves accommodate
  deposits at $\bar x$, so banks supply any quantity at $\bar R^d$ and
  foreign deposits are determined by demand alone.
- **The peg uses a different instrument.** Reis sets $R_t^m$ to deliver
  $E_t=1$ at the prevailing $x_t$. Here $R_t^m=1$ and the setting
  $\bar\lambda$ delivers $E_t=1$ at the target $\bar x$. The marginal
  reserve benefit holds aggregate conditions fixed in Reis and holds
  $\lambda$ fixed here. With constant nontradable output,
  $R=1/\beta$ and $R_t^d=\bar R^d$.
- **The external accounts include noise traders.** The inherited foreign
  liability is $F_{t-1}=d_{t-1}^f+n_{t-1}$. Its repayment and the current
  inflow both use the date-$t$ dollar price of CNH. Both models keep the
  liquidity cost payment within the domestic sector.
- **The household liquidity coefficients use different units.** The
  draft's $\mu_t$ corresponds to $y_{NT}$ times Reis's primitive deposit
  utility coefficient.
- **The terminal conditions apply to different positions.** Reis (20)
  discounts foreign CNH deposits at their own return and uses the
  resulting condition in (24). The proposed condition in this draft
  discounts dollar net foreign assets at $R^{\$}$. In a stationary Reis
  check with constant positive foreign deposits, his condition requires
  $\bar R^d>1$.

## 4. Liquidity cost function

The parameter config selects one of two options through `phi.family`.

### 4.1 Restrictions

The configured cost $\phi(x,\lambda)$ must meet the owner's restrictions:

$$
\begin{gathered}
\phi(x,\lambda)\geq0,\quad \phi(1,\lambda)=0,
\quad \lim_{x\downarrow0}\phi(x,\lambda)=\phi^0(\lambda)=\lambda<1,\\
-\phi_x(x,\lambda)\geq0,\quad -\phi_x(1,\lambda)=0,
\quad -\phi_x(x,\lambda)\leq1,\quad \phi_{xx}(x,\lambda)\geq0.
\end{gathered} \tag{FI-A}
$$

Require $0\leq\lambda<1$ on the policy domain. Check
$1+\phi_x>0$ at the operating point so (3) is finite. The source's
$\phi_\lambda\geq0$ and $\phi_{x\lambda}<0$ apply in the interior. If
$\phi_x(1,\lambda)=0$ for every $\lambda$ and $\phi$ is smooth there,
then $\phi_{x\lambda}(1,\lambda)=0$ at that boundary. The zero-reserve
cost equals the liquidity-policy parameter exactly.

Option A in Section 4.2 meets all of these restrictions. Option B in
Section 4.3 is Reis's fitted function and meets them only in part, as
stated there.

### 4.2 Option A: rational function with a liquidity parameter

A class satisfying these restrictions is obtained from a marginal reserve
benefit $b(x,\lambda)$. On $0<x<1$ and $0<\lambda<1$, let $b$ be
differentiable and integrable, with

$$
0\leq b(x,\lambda)<1,\quad b(1,\lambda)=0,\quad
b_x(x,\lambda)\leq0,\quad b_\lambda(x,\lambda)>0,\quad
\int_0^1 b(u,\lambda)\,du=\lambda.
\tag{FI-B}
$$

Then $\phi(x,\lambda)=\int_x^1 b(u,\lambda)\,du$ has
$\phi(1,\lambda)=0$, $\phi(0+,\lambda)=\lambda$,
$-\phi_x=b$, $\phi_{xx}=-b_x\geq0$,
$\phi_\lambda=\int_x^1b_\lambda\,du\geq0$, and
$\phi_{x\lambda}=-b_\lambda<0$ in the interior.

Option A, `rational_zero_reserve_lambda` in the config, is the following
member of the class.

$$
\phi(x,\lambda)=\frac{\lambda(1-x)^2}{1-\lambda x},
\qquad 0\leq x\leq1,\quad 0\leq\lambda<1.
\tag{FI-C}
$$

Its marginal benefit and derivatives are

$$
\begin{aligned}
-\phi_x&=1-\left(\frac{1-\lambda}{1-\lambda x}\right)^2,\\
\phi_{xx}&=\frac{2\lambda(1-\lambda)^2}{(1-\lambda x)^3},\\
\phi_\lambda&=\frac{(1-x)^2}{(1-\lambda x)^2},\\
\phi_{x\lambda}&=-\frac{2(1-\lambda)(1-x)}{(1-\lambda x)^3}.
\end{aligned} \tag{FI-D}
$$

Hence $\phi(0,\lambda)=\lambda<1$, $\phi(1,\lambda)=0$,
$-\phi_x(1,\lambda)=0$, and
$0\leq-\phi_x(x,\lambda)\leq\lambda(2-\lambda)<1$.
The strict cross-derivative sign holds for $x<1$.

Solve for and check

$$
\begin{aligned}
-\phi_x(\bar x,\bar\lambda)&=1-\beta,\\
\bar\psi&=\phi(\bar x,\bar\lambda)-\bar x\phi_x(\bar x,\bar\lambda),\\
\bar R^d&=R(1-\bar\psi),
\qquad 0<\bar\psi<1.
\end{aligned} \tag{FI-0}
$$

The selected form (FI-C) gives closed forms for the parity point and
the required cost values.

$$
\bar\lambda=\frac{1-\sqrt\beta}{1-\bar x\sqrt\beta},\qquad
\phi(\bar x,\bar\lambda)=(1-\sqrt\beta)(1-\bar x),\qquad
\bar\psi=(1-\sqrt\beta)(1+\bar x\sqrt\beta).
\tag{FI-0a}
$$

For any $0<\beta,\bar x<1$, this gives a unique
$0<\bar\lambda<1$ and $0<\bar\psi<1$.

### 4.3 Option B: Reis's fitted function with a liquidity scale

Option B, `reis_fitted` in the config, starts from the parameterization
in Reis (33). Reis specifies the total and the marginal liquidity cost
separately, as $\tilde\phi(x)=\lambda_4(1-x)^{\lambda_3}$ and
$\tilde\phi'(x)=-\lambda_2x(1-x)^{\lambda_1}$. The exponents $\lambda_1$
and $\lambda_3$ set the shape of the two functions. The coefficients
$\lambda_2$ and $\lambda_4$ set their scale.

The liquidity parameter of this draft is the scale. Set
$\lambda\equiv\lambda_4$, which is the zero-reserve cost, and let
$\lambda_2=\rho\lambda$ move in proportion, with $\rho$ a fixed constant:

$$
\begin{aligned}
\phi(x,\lambda)&=\lambda(1-x)^{\lambda_3},\\
\phi_x(x,\lambda)&=-\rho\lambda x(1-x)^{\lambda_1},\\
\psi(x,\lambda)&\equiv\phi-x\phi_x
=\lambda\left[(1-x)^{\lambda_3}+\rho x^2(1-x)^{\lambda_1}\right].
\end{aligned}
\tag{FI-E}
$$

Under option B, $\phi_x$ denotes the marginal cost function in the second
line. It is not the partial derivative of the first line. With $\rho$ at
the ratio of Reis's fitted $\lambda_2$ to his $\lambda_4$, and $\lambda$
at his $\lambda_4$, (FI-E) is Reis (33).

Both coefficients must move together. Reserve demand (M-7) uses the
marginal function, which does not contain $\lambda_4$. With $\lambda_2$
fixed, the peg with $R^m=1$ would pin the reserve ratio whatever the
value of $\lambda_4$.
[Reis's new-calibration version](../reference/ReisCNYCNH_NewCalibration%20-%20main%20body.md)
represents liquidity policy in the same way. Its Section 5.2 raises
$\lambda_2$ and $\lambda_4$ proportionately and holds $\lambda_1$ and
$\lambda_3$ fixed.

Reis fits the four constants to the Hong Kong interbank CNH market over
$0.15\leq x\leq0.4$. Table 1 of the April 2026 version is read here as
$(\lambda_1,\lambda_2,\lambda_3,\lambda_4)=(7.251,\,1.900,\,10.50,\,0.029)$.
The table is garbled in the reference file. Two things support the
reading. It reproduces the values Reis reports at $x=0.27$:
$\tilde\phi=0.0011$, $\tilde\phi'=-0.0524$, and $\tilde\psi=0.0152$.
Table 1 of the new-calibration version lists
$\lambda_1,\lambda_3=7.251,\,10.493$ and
$\lambda_2,\lambda_4=1.236,\,0.0192$, where the second pair is scaled by
0.650 from the fit. Both tables put $\rho$ near 65.

With $R^m=1$ and the basis at one, (FI-0) gives closed forms for the
parity point at the target $\bar x$. Solve for and check

$$
\begin{aligned}
\bar\lambda&=\frac{1-\beta}{\rho\,\bar x(1-\bar x)^{\lambda_1}},
\qquad \frac1{1+\lambda_1}<\bar x<1,\qquad 0<\bar\lambda<1,\\
\phi(\bar x,\bar\lambda)&=\frac{(1-\beta)(1-\bar x)^{\lambda_3-\lambda_1}}
{\rho\,\bar x},\\
\bar\psi&=(1-\beta)\left[\bar x+\frac{(1-\bar x)^{\lambda_3-\lambda_1}}
{\rho\,\bar x}\right],\\
\bar R^d&=R(1-\bar\psi),
\qquad 0<\bar\psi<1.
\end{aligned} \tag{FI-0b}
$$

Any target has exactly one $\bar\lambda>0$. If $\lambda_3\geq\lambda_1$,
the wedge satisfies
$(1-\beta)\bar x<\bar\psi<(1-\beta)\left[1+(1+\lambda_1)/\rho\right]$.

Option B differs from option A in three ways.

- **The marginal cost is fitted separately.** $\phi_x$ is not the
  derivative of $\phi$, so the construction (FI-B) does not apply. In
  Reis the marginal cost holds aggregate conditions fixed, so the two are
  distinct objects.
- **The marginal benefit is hump-shaped.** $-\phi_x$ rises with $x$ up to
  $x=1/(1+\lambda_1)$ and falls after it. The target must lie on the
  falling branch, where the owner's restriction $\phi_{xx}\geq0$ holds
  for the marginal function. On that branch $\bar\lambda$ rises with the
  target, as in option A.
- **The owner's restrictions (FI-A) hold only in part.** For positive
  constants and $0\leq\lambda<1$, these hold: $\phi\geq0$,
  $\phi(1,\lambda)=0$, $\phi(0,\lambda)=\lambda$, $-\phi_x\geq0$,
  $-\phi_x(1,\lambda)=0$, $\phi_\lambda\geq0$, and $\phi_{x\lambda}<0$ in
  the interior. The condition $\phi_{xx}\geq0$ holds only for
  $x\geq1/(1+\lambda_1)$. The condition $-\phi_x\leq1$ holds at every $x$
  only if the peak value
  $\rho\bar\lambda\,\lambda_1^{\lambda_1}/(1+\lambda_1)^{1+\lambda_1}$ is
  at most one. The function `ParityPoint` of Section 5.2 checks it.

## 5. Algorithm

### 5.1 Inputs and the basis peg

Use [`../code/config/parameters.yaml`](../code/config/parameters.yaml),
[`../code/config/initial-conditions.yaml`](../code/config/initial-conditions.yaml),
and [`../code/config/exogenous-path.yaml`](../code/config/exogenous-path.yaml).
Section 6 records the values in those files. The steady state of
Section 2.6 also reads
[`../code/config/steady-state.yaml`](../code/config/steady-state.yaml),
which holds its target exchange rate $S>0$. The shock responses of
Section 2.7 also read
[`../code/config/shock-responses.yaml`](../code/config/shock-responses.yaml).
It holds the horizon $J$, a nonnegative integer, a list of persistence
values, each in $[0,1)$, and the relative innovations $r_y$, $r_n$, and
$r_\mu$. A relative innovation is the innovation as a fraction of a
steady-state level, and it may have either sign.
Every required `null` must be supplied before a run. The source supplies no
numerical values. Let $K=\iota y_{NT}$ and $R=1/\beta$. Require
$0<\beta<1$, $\iota,y_{NT},\gamma,R^{\$}>0$, $0<\bar x<1$,
$y_{T,t}>0$, and $\mu_t>0$. Cost option B also requires
$\lambda_1,\lambda_3,\rho>0$ and a target $\bar x>1/(1+\lambda_1)$.
Both $n_t$ and $B_t^{\$}$ may have either sign, at date $-1$ as well. The
other inherited values $d^f_{-1}$, $R^d_{-1}$, and $M_{-1}$ must be
positive. The config also holds the inherited exchange rate $S_{-1}$, as
`S_minus_1`. Only the stationary check of Section 5.3 reads it, so a run
of the algorithm does not require it.

The computed quantities that must be positive are consumption $c_{T,t}$,
the prices $S_t$ and $E_t$, household and foreign deposits $d_t^h$ and
$d_t^f$, aggregate deposits $D_t$, CNH reserves $M_t$, and the gross
returns $R$ and $R_t^d$. The dollar price of CNH, $p_t=E_t/S_t$, is then
positive as well. Of the other two gross returns, $R^m=1$ is fixed and
$R^{\$}$ is an input. The peg sets $E_t=1$. The returns $R=1/\beta$ and
$R_t^d=\bar R^d$ are positive because `ParityPoint` requires
$0<\bar\psi<1$. `Checks` tests the other six quantities at every listed
date.

The listed dates in `exogenous-path.yaml` run consecutively from $t=0$ to
a last date $J$. The computation covers these dates, so $J$ is the
horizon. After date $J$ the innovations in equation (1) of the source are
zero, and each path reverts to its long-run level at its own persistence:

$$
\begin{aligned}
y_{T,J+k}&=\bar y_T+\rho_y^{\,k}\,(y_{T,J}-\bar y_T),\\
n_{J+k}&=\rho_n^{\,k}\,n_J,\\
\mu_{J+k}&=\bar\mu+\rho_\mu^{\,k}\,(\mu_J-\bar\mu),
\end{aligned}
\qquad k\geq1.
\tag{FI-13}
$$

Require $0\leq\rho_y,\rho_n,\rho_\mu<1$, $\bar y_T>0$, and $\bar\mu>0$.
The source writes the endowment persistence as $\rho$. This draft writes
$\rho_y$, because $\rho$ is the constant of cost option B. The source
states (1) without long-run levels. The levels $\bar y_T$ and $\bar\mu$
keep the endowment and the liquidity coefficient positive, and the noise
position reverts to zero. The continuation of $\mu_t$ enters no quantity
of Algorithms 1 to 5, because $\mu_t$ appears only in $d_t^h$ at the
listed dates. Its two parameters are validated and recorded. The levels
$\bar y_T$ and $\bar\mu$ are also the steady-state values of
Section 2.6.

With $q=1/R^{\$}$, the continuation gives the infinite sums in $W$ and
$\Omega$ in closed form:

$$
\begin{aligned}
\sum_{j=0}^{\infty}q^j(y_{T,j}+\gamma)
&=\sum_{j=0}^{J}q^j(y_{T,j}+\gamma)
 +q^{J}\left[\frac{q(\bar y_T+\gamma)}{1-q}
 +\frac{q\rho_y(y_{T,J}-\bar y_T)}{1-q\rho_y}\right],\\
\sum_{j=0}^{\infty}\beta^jn_j
&=\sum_{j=0}^{J}\beta^jn_j
 +\frac{\beta^{J+1}\rho_nn_J}{1-\beta\rho_n}.
\end{aligned}
\tag{FI-14}
$$

For $t>J$ the weights of Section 2.4 are
$w_t=1+(\bar R^d-\rho_n)n_{t-1}/K$, so their discounted sum is

$$
\sum_{t=0}^{\infty}\beta^tw_t
=\sum_{t=0}^{J}\beta^tw_t
 +\beta^{J+1}\left[\frac1{1-\beta}
 +\frac{(\bar R^d-\rho_n)n_J}{K(1-\beta\rho_n)}\right].
\tag{FI-15}
$$

### 5.2 Pseudocode and reporting

Algorithms 1 to 5 state the computation as pseudocode.
`FullInformationEquilibrium` calls eight functions in order: `Validate`,
`ParityPoint`, `Tails`, `Consumption`, `PricesAndDeposits`, `Reserves`,
`Checks`, and `Save`. Two helpers are shared. `StopUnless` is called
wherever a check must hold, and `ReportResidual` is called for each
residual. The formulas are those of Sections 2.4 and 4, and the input
ranges and the continuation are those of Section 5.1. As in Section 2,
$c_t$ stands for $c_{T,t}$. The paths $E_t=1$, $x_t=\bar x$,
$\lambda_t=\bar\lambda$, $\psi_t=\bar\psi$, and $R_t^d=\bar R^d$ of
Section 2.1 are constant, so no function computes them by date. The
functions use the constants, and `Save` writes the five paths.

A residual compares the two sides of an equation. The absolute residual
is the absolute difference between the two sides. The scaled residual
divides it by the larger of the two sides in absolute value, and is zero
when both sides are zero. A residual passes if the absolute residual is
within the absolute residual tolerance or the scaled residual is within
the scaled residual tolerance. `Checks` reports every residual and every
failure of positivity, and then stops the run before `Save` if any check
failed. The residuals use $E_t=1$ and $R^d_{t-1}=\bar R^d$ for $t\geq1$,
with the inherited $R^d_{-1}$ at date zero. At date $J$ the residual of
(M-5) uses $S_{J+1}=K/c_{J+1}$, with $c_{J+1}$ from the first row of
(FI-10). Three source equations have no residual by date. Source (2) is
the formula that `PricesAndDeposits` uses to set $S_t$, and source (6) is
the clearing condition that it uses to set $D_t$ and $M_t$. At the peg,
source (3), which is (M-7), is the first equality of (FI-0), which
`ParityPoint` checks once. The asset identity (FI-5) is checked from
date 1, because at date zero it repeats the reserve recursion. `Checks`
tests the terminal condition (M-14) through the budget (FI-8), written as
$W=c_0\sum_{t=0}^{\infty}\beta^tw_t$ with the sum from (FI-15). Section
2.2 shows that the two conditions are equivalent.

```{=latex}
\begin{algorithm}[H]
\caption{Full-information equilibrium: orchestration and validation}
\begin{algorithmic}[1]
\Require parameters $\beta,\iota,y_{NT},\gamma,R^{\$},\bar x$, the cost option \texttt{phi.family}, $\lambda_1,\lambda_3,\rho$ under cost option B, and the absolute and scaled residual tolerances
\Require initial values $B^{\$}_{-1},d^f_{-1},n_{-1},R^d_{-1},M_{-1}$
\Require paths $y_{T,t},n_t,\mu_t$ at the listed dates $t=0,\dots,J$, and the continuation $\rho_y,\bar y_T,\rho_n,\rho_\mu,\bar\mu$
\Ensure the saved paths and the run record
\Function{FullInformationEquilibrium}{config files}
  \State parameters, initial values, paths, continuation $\gets$ \Call{Validate}{config files}
  \State $\bar\lambda,\bar\psi,\bar R^d,K,q \gets$ \Call{ParityPoint}{parameters}
  \State infinite sums $\gets$ \Call{Tails}{paths, continuation, parameters, $q$}
  \State $W,\Omega,\{c_t\} \gets$ \Call{Consumption}{initial values, infinite sums, parameters, $\bar\psi,K$}
  \State prices and deposits $\gets$ \Call{PricesAndDeposits}{$\{c_t\}$, paths, parameters, $\bar\psi,K$}
  \State reserves $\gets$ \Call{Reserves}{initial values, paths, $\{c_t\}$, prices and deposits, parameters, $\bar R^d,K$}
  \State budget residual $\gets$ \Call{Checks}{initial values, all paths, parameters, $\bar R^d,K,q,W,\rho_n$}
  \State \Return \Call{Save}{all paths, parameters, continuation, $\bar\lambda,\bar\psi,\bar R^d,W,\Omega$, budget residual}
\EndFunction
\Function{Validate}{config files}
  \State read \texttt{parameters.yaml}, \texttt{initial-conditions.yaml}, and \texttt{exogenous-path.yaml}
  \State \Call{StopUnless}{no required value is \texttt{null}}
  \State \Call{StopUnless}{the listed dates are $t=0,\dots,J$ with none missing}
  \State \Call{StopUnless}{$0<\beta<1$, $\iota,y_{NT},\gamma,R^{\$}>0$, and $0<\bar x<1$}
  \State \Call{StopUnless}{$d^f_{-1}>0$, $R^d_{-1}>0$, and $M_{-1}>0$}
  \State \Call{StopUnless}{$y_{T,t}>0$ and $\mu_t>0$ at every listed date}
  \State \Call{StopUnless}{$0\leq\rho_y,\rho_n,\rho_\mu<1$, $\bar y_T>0$, and $\bar\mu>0$}
  \If{cost option B}
    \State \Call{StopUnless}{$\lambda_1$, $\lambda_3$, and $\rho$ are supplied}
    \State \Call{StopUnless}{$\lambda_1,\lambda_3,\rho>0$ and $\bar x>1/(1+\lambda_1)$}
  \EndIf
  \State \Return parameters, initial values, paths, continuation
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Parity point and tails}
\begin{algorithmic}[1]
\Function{ParityPoint}{parameters}
  \If{cost option A} \Comment{(FI-0a)}
    \State $\bar\lambda \gets (1-\sqrt\beta)/(1-\bar x\sqrt\beta)$
    \State $\phi(\bar x,\bar\lambda) \gets (1-\sqrt\beta)(1-\bar x)$
    \State $\bar\psi \gets (1-\sqrt\beta)(1+\bar x\sqrt\beta)$
  \Else \Comment{cost option B, (FI-0b)}
    \State $\bar\lambda \gets (1-\beta)/\bigl(\rho\,\bar x(1-\bar x)^{\lambda_1}\bigr)$
    \State $\phi(\bar x,\bar\lambda) \gets (1-\beta)(1-\bar x)^{\lambda_3-\lambda_1}/(\rho\,\bar x)$
    \State $\bar\psi \gets (1-\beta)\bigl[\bar x+(1-\bar x)^{\lambda_3-\lambda_1}/(\rho\,\bar x)\bigr]$
  \EndIf
  \State $R \gets 1/\beta$
  \State $\bar R^d \gets R(1-\bar\psi)$
  \State \Call{ReportResidual}{$-\phi_x(\bar x,\bar\lambda)=1-\beta$} \Comment{(FI-0)}
  \State \Call{ReportResidual}{$\bar\psi=\phi(\bar x,\bar\lambda)-\bar x\phi_x(\bar x,\bar\lambda)$} \Comment{(FI-0)}
  \State \Call{StopUnless}{both residuals pass and $0<\bar\psi<1$}
  \If{cost option B}
    \State \Call{StopUnless}{$1/(1+\lambda_1)<\bar x<1$ and $0<\bar\lambda<1$} \Comment{conditions in (FI-0b)}
    \State \Call{StopUnless}{$\rho\bar\lambda\,\lambda_1^{\lambda_1}/(1+\lambda_1)^{1+\lambda_1}\leq1$} \Comment{peak condition}
  \EndIf
  \State $K \gets \iota y_{NT}$
  \State $q \gets 1/R^{\$}$
  \State \Call{StopUnless}{$R^{\$}>1$}
  \State \Return $\bar\lambda,\bar\psi,\bar R^d,K,q$
\EndFunction
\Function{Tails}{paths, continuation, parameters, $q$} \Comment{closed forms (FI-14)}
  \State sum in $W$ $\gets \sum_{j=0}^{J}q^{j}(y_{T,j}+\gamma)+q^{J}\bigl[q(\bar y_T+\gamma)/(1-q)+q\rho_y(y_{T,J}-\bar y_T)/(1-q\rho_y)\bigr]$
  \State sum in $\Omega$ $\gets \sum_{j=0}^{J}\beta^{j}n_j+\beta^{J+1}\rho_nn_J/(1-\beta\rho_n)$
  \State \Return infinite sums, which are the sum in $W$ and the sum in $\Omega$
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Consumption, prices and deposits, and reserves}
\begin{algorithmic}[1]
\Function{Consumption}{initial values, infinite sums, parameters, $\bar\psi,K$}
  \State $W \gets R^{\$}B^{\$}_{-1}+\sum_{j=0}^{\infty}(y_{T,j}+\gamma)/(R^{\$})^{j}$ \Comment{uses the sum in $W$}
  \State $\Omega \gets 1/(1-\beta)+R^d_{-1}(d^f_{-1}+n_{-1})/K-(\bar\psi/K)\sum_{j=0}^{\infty}\beta^{j}n_j$ \Comment{uses the sum in $\Omega$}
  \State \Call{StopUnless}{$W>0$ and $\Omega>0$}
  \State $c_0 \gets W/\Omega$
  \For{every date $t=0,\dots,J$}
    \State $c_t \gets c_0(\beta R^{\$})^{t}$ \Comment{first row of (FI-10)}
  \EndFor
  \State \Return $W,\Omega,\{c_t\}$
\EndFunction
\Function{PricesAndDeposits}{$\{c_t\}$, paths, parameters, $\bar\psi,K$}
  \For{every date $t$}
    \State $S_t \gets K/c_t$
    \State $d_t^f \gets \gamma K/(\bar\psi c_t)$
    \State $d_t^h \gets \mu_t/\bar\psi$
    \State $D_t \gets d_t^h+d_t^f+n_t$
    \State $M_t \gets \bar xD_t$
    \State \Call{StopUnless}{$D_t>0$}
  \EndFor
  \State \Return $\{S_t,d_t^f,d_t^h,D_t,M_t\}$
\EndFunction
\Function{Reserves}{initial values, paths, $\{c_t\}$, prices and deposits, parameters, $\bar R^d,K$}
  \State $F_{-1} \gets d^f_{-1}+n_{-1}$
  \For{every date $t$, forward from $t=0$} \Comment{balance of payments row of (FI-10)}
    \State $F_t \gets d_t^f+n_t$
    \State $R^d_{t-1} \gets \bar R^d$ when $t\geq1$ \Comment{at $t=0$, $R^d_{-1}$ is inherited}
    \State $B_t^{\$} \gets R^{\$}B_{t-1}^{\$}+y_{T,t}-c_t+(c_t/K)(F_t-R^d_{t-1}F_{t-1})$
    \State $A_t \gets B_t^{\$}-F_t/S_t$
    \State $\Delta B_t^{\$} \gets B_t^{\$}-B_{t-1}^{\$}$
    \State $\Delta M_t \gets M_t-M_{t-1}$ \Comment{date zero uses the inherited $M_{-1}$}
  \EndFor
  \State \Return $\{B_t^{\$},A_t,\Delta B_t^{\$},\Delta M_t\}$
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Checks and saving}
\begin{algorithmic}[1]
\Function{Checks}{initial values, all paths, parameters, $\bar R^d,K,q,W,\rho_n$}
  \State $w_0 \gets 1+\bigl(R^d_{-1}(d^f_{-1}+n_{-1})-n_0\bigr)/K$ \Comment{weights of Section 2.4}
  \For{every date $t\geq1$}
    \State $w_t \gets 1+(\bar R^dn_{t-1}-n_t)/K$
  \EndFor
  \State $S_{J+1} \gets K/\bigl(c_0(\beta R^{\$})^{J+1}\bigr)$ \Comment{for (M-5) at date $J$}
  \For{every date $t$}
    \State \Call{ReportResidual}{(M-5) in the form (FI-2), at $t$}
    \State \Call{ReportResidual}{source (7), which is (M-13) with $E_t=1$, at $t$}
    \If{$t\geq1$}
      \State \Call{ReportResidual}{the asset identity (FI-5), at $t$}
    \EndIf
    \State \Call{ReportResidual}{the present value check (FI-7) with end date $t$}
    \State report any failure of $c_t,S_t,d_t^h,d_t^f,D_t,M_t>0$ \Comment{positivity, Section 5.1}
  \EndFor
  \State sum of weights $\gets \sum_{t=0}^{J}\beta^{t}w_t+\beta^{J+1}\bigl[1/(1-\beta)+(\bar R^d-\rho_n)n_J/\bigl(K(1-\beta\rho_n)\bigr)\bigr]$ \Comment{(FI-15)}
  \State budget residual $\gets$ \Call{ReportResidual}{the budget (FI-8), $W=c_0\times{}$sum of weights}
  \State \Call{StopUnless}{every residual passes and positivity holds at every date}
  \State \Return budget residual
\EndFunction
\Function{Save}{all paths, parameters, continuation, $\bar\lambda,\bar\psi,\bar R^d,W,\Omega$, budget residual}
  \State save $c_{T,t},S_t,d_t^h,d_t^f,n_t,D_t,M_t,B_t^{\$},A_t$
  \State save the constant paths $E_t=1$, $x_t=\bar x$, $\lambda_t=\bar\lambda$, $\psi_t=\bar\psi$, $R_t^d=\bar R^d$ \Comment{Section 2.1}
  \State save the reserve changes $\Delta B_t^{\$}$ and $\Delta M_t$
  \State record the cost option and config hashes
  \State record the horizon $J$ and the continuation treatment $\rho_y,\bar y_T,\rho_n,\rho_\mu,\bar\mu$
  \State record the boundary checks $W$, $\Omega$, and the budget residual
  \State \Return the saved paths and the run record
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{The two helpers}
\begin{algorithmic}[1]
\Function{StopUnless}{check}
  \If{the check fails}
    \State stop and name the failed check and the date at which it failed
    \State substitute no value and compute no alternative path
  \EndIf
\EndFunction
\Function{ReportResidual}{equation}
  \State absolute residual $\gets$ the absolute difference between the two sides of the equation
  \If{both sides are zero}
    \State scaled residual $\gets 0$
  \Else
    \State scaled residual $\gets$ the absolute residual divided by the larger side in absolute value
  \EndIf
  \State report the absolute residual and the scaled residual
  \If{the absolute residual or the scaled residual is within its tolerance}
    \State the residual passes
  \Else
    \State the residual fails
  \EndIf
  \State \Return the absolute residual, the scaled residual, and whether the residual passes
\EndFunction
\end{algorithmic}
\end{algorithm}
```

Every stop names the failed check and the date at which it failed. No
value is substituted and no alternative path is computed.

The source does not prove existence or uniqueness. Report numerical failure
as such, not as proof that no equilibrium exists. Section 6 reports the
configured values, the comparative statics of the steady state, and the
computed shock responses. This draft starts no further pipeline round or
stage.

### 5.3 Checking the stationary benchmark

**Benchmarks.** First check the stationary private equations against
Reis (22), (26), and (28) with unit growth, $n=0$, and translated
parameters, and run the stationary check of the consumption path
described below. Compare small deviations with (5′), (8), (10), and (11)
only under the assumptions behind those approximations. Section 2.7
makes the comparison with (8), (10), and (11) for shocks from the steady
state.

Reis §4.1 provides targets for checking the stationary private equations.
At a chosen $S$ and $n=0$, form $Y=y_{NT}+S y_T$, target $D/Y$ and
$d^f/D$, and set $M=\bar xD$. Given the draft's own $\bar\psi$ and
$a$, the matching coefficients are $\mu=\bar\psi(D-d^f)$ and
$\gamma=(1-a)d^f/S$. Choose $B^{\$}$ from stationary (FI-4) for this
check. The configured $\gamma$ and $\mu$ of Section 6 are these
coefficients at $S=1$. Reis's fitted liquidity cost and reserve remuneration give
different wedges, so matching his deposit targets requires recalculating
these coefficients for the draft. That holds under cost option B as well.
It uses Reis's function, but with $R^m=1$ the peg at a given reserve
ratio needs a scale $\bar\lambda$ that differs from his fitted
$\lambda_4$, so the wedge differs from his calibration. This check holds the exchange rate
constant, so it needs $R^{\$}>\bar R^d$ for a positive $\gamma$. The
condition holds automatically when $\beta R^{\$}=1$.

For the foreign demand check, specialize Reis (22) to constant prices
and divide by $Y$. The April 2026 version's equation (27) has a typo
confirmed by Yang Lu. Its left side is printed as $d^f/(Yx)$ and should
read $d^f/Y$, as follows from (22) using the same definition of $\Gamma$.
The [published version, equation (29)](https://researchonline.lse.ac.uk/id/eprint/141134/1/1-s2.0-S0164070426000467-main.pdf#page=6)
uses $d^f/Y$.

For a first check of the consumption path, set $n_t=0$ from date $-1$
on and $\beta R^{\$}=1$ with a constant endowment, and start from
stationary positions: $d^f_{-1}=\kappa S_{-1}$, $R^d_{-1}=\bar R^d$, and
$B^{\$}_{-1}$ from stationary (FI-4) at $S_{-1}$. Then (FI-9) keeps
consumption at $K/S_{-1}$ at every date, so the path reproduces the
stationary allocation. These positions are the steady state (FI-16) at
$S=S_{-1}$ and $x=\bar x$.

### 5.4 Steady state computation

Algorithm 6 computes the steady state of Section 2.6 at the target $S$
and the reserve ratio $x=\bar x$. `SteadyStateEquilibrium` calls six
functions in order: `Validate`, `SteadyStateTarget`, `ParityPoint`,
`SteadyState`, `SteadyStateChecks`, and `SaveSteadyState`. `Validate` and
`ParityPoint` are those of Algorithms 1 and 2, and the two helpers are
those of Algorithm 5. The run uses the parameters and the long-run levels
$\bar y_T$ and $\bar\mu$ of the continuation. It does not use the initial
values, the listed dates, or $q$, which `Validate` and `ParityPoint`
still check and return.

`SteadyState` evaluates (FI-16). `SteadyStateChecks` reports the
residuals of (M-5) and of source (7) at constant values, where
$S_{t+1}=S_t=S$, $E_t=1$, $n_t=0$, and every stock equals its value one
date earlier. Each residual compares a closed form of (FI-16) with the
equation it solves, so the two residuals test the algebra of the closed
forms. `SteadyStateChecks` then stops the run before `SaveSteadyState` if
a residual fails or if one of $c,S,d^h,d^f,D,M$ is not positive.

```{=latex}
\begin{algorithm}[H]
\caption{Steady state}
\begin{algorithmic}[1]
\Require the inputs of Algorithm 1 and the target exchange rate $S$
\Ensure the saved steady state and the run record
\Function{SteadyStateEquilibrium}{config files}
  \State parameters, initial values, paths, continuation $\gets$ \Call{Validate}{config files}
  \State $S \gets$ \Call{SteadyStateTarget}{config files}
  \State $\bar\lambda,\bar\psi,\bar R^d,K,q \gets$ \Call{ParityPoint}{parameters} \Comment{at $x=\bar x$}
  \State allocation $\gets$ \Call{SteadyState}{$S,\bar x,\bar y_T,\bar\mu$, parameters, $\bar\psi,\bar R^d,K$}
  \State residuals $\gets$ \Call{SteadyStateChecks}{allocation, $S,\bar y_T$, parameters, $\bar R^d,K$}
  \State \Return \Call{SaveSteadyState}{allocation, $S,\bar x,\bar\lambda,\bar\psi,\bar R^d$, parameters, residuals}
\EndFunction
\Function{SteadyStateTarget}{config files}
  \State read $S$ from \texttt{steady-state.yaml}
  \State \Call{StopUnless}{$S$ is not \texttt{null}}
  \State \Call{StopUnless}{$S$ is a number}
  \State \Call{StopUnless}{$S>0$}
  \State \Return $S$
\EndFunction
\Function{SteadyState}{$S,x,\bar y_T,\bar\mu$, parameters, $\bar\psi,\bar R^d,K$} \Comment{(FI-16)}
  \State \Call{StopUnless}{$R^{\$}>\bar R^d$}
  \State $\kappa \gets \gamma R^{\$}/(R^{\$}-\bar R^d)$
  \State $c \gets K/S$
  \State $d^f \gets \kappa S$
  \State $d^h \gets \bar\mu/\bar\psi$
  \State $D \gets d^h+d^f$
  \State $M \gets xD$
  \State $B^{\$} \gets \bigl(c-\bar y_T+(\bar R^d-1)\kappa\bigr)/(R^{\$}-1)$
  \State $A \gets B^{\$}-d^f/S$
  \State \Return allocation, which is $c,d^f,d^h,D,M,B^{\$},A$
\EndFunction
\Function{SteadyStateChecks}{allocation, $S,\bar y_T$, parameters, $\bar R^d,K$}
  \State \Call{ReportResidual}{(M-5) in the form (FI-2) with $S_{t+1}=S_t=S$}
  \State \Call{ReportResidual}{source (7), which is (M-13) with $E_t=1$, at constant stocks}
  \State report any failure of $c,S,d^h,d^f,D,M>0$
  \State \Call{StopUnless}{every residual passes and positivity holds}
  \State \Return residuals
\EndFunction
\Function{SaveSteadyState}{allocation, $S,\bar x,\bar\lambda,\bar\psi,\bar R^d$, parameters, residuals}
  \State save $S,c,d^h,d^f,D,M,B^{\$},A$
  \State save $E=1$, $x=\bar x$, $\bar\lambda$, $\bar\psi$, and $\bar R^d$
  \State record the cost option and config hashes
  \State record the residuals
  \State \Return the saved steady state and the run record
\EndFunction
\end{algorithmic}
\end{algorithm}
```

### 5.5 Shock response computation

Algorithms 7 to 9 compute the responses of Section 2.7. A case is one
shock at one listed persistence. `ShockResponses` first computes the
steady state as in Algorithm 6, by `Validate`, `SteadyStateTarget`,
`ParityPoint`, `SteadyState`, and `SteadyStateChecks`. It then calls
`ShockSettings`, calls `ShockResponse` once for each case, and calls
`SaveShockResponses`. The shocks are taken in the order $y_T$, $n$,
$\mu$. The innovation of a shock is its relative innovation times a
steady-state level: $\varepsilon^y=r_y\bar y_T$,
$\varepsilon^n=r_n\bar D$, and $\varepsilon^\mu=r_\mu\bar\mu$, where
$\bar D$ is steady-state deposits. In each case the other two
innovations are zero, and the other two persistence values are those of
the continuation in `exogenous-path.yaml`. The run requires
$\beta R^{\$}=1$, tested by the pass rule of Section 5.2, because the
derivation of Section 2.7 uses it.

`ShockResponse` builds the paths (FI-18) at the dates $t=0,\dots,J$ and
takes the steady-state positions as initial values. It then makes the
calls `ParityPoint` to `Checks` of `FullInformationEquilibrium` in
Algorithm 1, in the same order, with the persistence of the case in the
continuation. The continuation (FI-13) extends (FI-18) beyond date $J$.
The response variables are $c_t$, $S_t$, $d^h_t$, $d^f_t$, $D_t$, $M_t$,
$B^{\$}_t$, and $A_t$, each less its steady-state value, and the changes
$\Delta B^{\$}_t$ and $\Delta M_t$. The shock values of a case are its
three innovations and three persistence values. `ClosedFormResponse`
evaluates (FI-19) to (FI-21) for the same variables from the shock
values. It also returns $\theta_0$, which the case records.
`ShockResponse` compares the two responses by `ReportResidual`,
variable by variable and date by date.
`ShockResponses` stops before `SaveShockResponses` if a comparison
fails.

The two sides of each comparison come from different computations. The
computed response comes from the functions of Algorithms 2 and 3, and
the closed form comes from the solution of Section 2.7. A passed
comparison therefore confirms the algebra of Section 2.7 against the
algorithm. It does not test the equations of Section 1 or the
configured values.

The steady state that `ShockResponses` passes on is the allocation of
Algorithm 6 together with $S$, $\bar x$, $\bar\lambda$, $\bar\psi$, and
$\bar R^d$. Some returned values are not read. As in Section 5.4, these
are the initial values and listed paths from `Validate` and $q$ from
the call of `ParityPoint` in `ShockResponses`. In `ShockResponse`,
$\bar\lambda$ is not read, because the liquidity scale does not respond.
`ParityPoint` returns the same constants in every case. `ShockResponse`
still calls it, so that a case makes the same calls as Algorithm 1.

```{=latex}
\begin{algorithm}[H]
\caption{Shock responses from the steady state: orchestration, settings, and saving}
\begin{algorithmic}[1]
\Require the inputs of Algorithm 6
\Require the horizon $J$, the listed persistence values, and the relative innovations $r_y,r_n,r_\mu$
\Ensure the saved responses and the run record
\Function{ShockResponses}{config files}
  \State parameters, initial values, paths, continuation $\gets$ \Call{Validate}{config files}
  \State $S \gets$ \Call{SteadyStateTarget}{config files}
  \State $\bar\lambda,\bar\psi,\bar R^d,K,q \gets$ \Call{ParityPoint}{parameters}
  \State allocation $\gets$ \Call{SteadyState}{$S,\bar x,\bar y_T,\bar\mu$, parameters, $\bar\psi,\bar R^d,K$}
  \State \Call{SteadyStateChecks}{allocation, $S,\bar y_T$, parameters, $\bar R^d,K$}
  \State steady state $\gets$ allocation, $S,\bar x,\bar\lambda,\bar\psi,\bar R^d$
  \State $J$, persistence values, $r_y,r_n,r_\mu \gets$ \Call{ShockSettings}{config files}
  \State \Call{StopUnless}{$\beta R^{\$}=1$ passes the rule of \textsc{ReportResidual}}
  \For{every shock, in the order $y_T,n,\mu$}
    \For{every listed persistence $\rho$}
      \State $\varepsilon \gets r_y\bar y_T$, $r_n\bar D$, or $r_\mu\bar\mu$, for the shock $y_T$, $n$, or $\mu$
      \State case $\gets$ \Call{ShockResponse}{shock, $\varepsilon,\rho,J$, steady state, continuation, parameters}
    \EndFor
  \EndFor
  \State \Call{StopUnless}{every comparison of every case passes}
  \State \Return \Call{SaveShockResponses}{cases, steady state, parameters}
\EndFunction
\Function{ShockSettings}{config files}
  \State read $J$, the persistence values, and $r_y,r_n,r_\mu$ from \texttt{shock-responses.yaml}
  \State \Call{StopUnless}{$J$, the persistence values, and the relative innovations are not \texttt{null}}
  \State \Call{StopUnless}{the persistence values are a nonempty list}
  \State \Call{StopUnless}{the relative innovations are a mapping}
  \State \Call{StopUnless}{none of $r_y,r_n,r_\mu$ is \texttt{null}}
  \State \Call{StopUnless}{$J$, every persistence value, and $r_y,r_n,r_\mu$ are numbers}
  \State \Call{StopUnless}{$J$ is a nonnegative integer}
  \State \Call{StopUnless}{$0\leq\rho<1$ for every listed persistence $\rho$}
  \State \Return $J$, persistence values, $r_y,r_n,r_\mu$
\EndFunction
\Function{SaveShockResponses}{cases, steady state, parameters}
  \State save, for each case and date, $y_{T,t}-\bar y_T$, $n_t$, $\mu_t-\bar\mu$, and the response
  \State record the cost option and config hashes
  \State record the steady state
  \State record, for each case, the shock, $\varepsilon$, $\rho$, $J$, $\theta_0$, $W$, $\Omega$, and the budget residual
  \State record the comparisons of each case
  \State \Return the saved responses and the run record
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Shock responses from the steady state: one case}
\begin{algorithmic}[1]
\Function{ShockResponse}{shock, $\varepsilon,\rho,J$, steady state, continuation, parameters}
  \State $\varepsilon^y,\varepsilon^n,\varepsilon^\mu \gets 0$, except that the innovation of the shock is $\varepsilon$
  \State $\rho_y,\rho_n,\rho_\mu \gets$ those of the continuation, except that the persistence of the shock is $\rho$
  \State shock values $\gets \varepsilon^y,\varepsilon^n,\varepsilon^\mu,\rho_y,\rho_n,\rho_\mu$
  \For{every date $t=0,\dots,J$} \Comment{(FI-18)}
    \State $y_{T,t} \gets \bar y_T+\rho_y^{\,t}\varepsilon^y$
    \State $n_t \gets \rho_n^{\,t}\varepsilon^n$
    \State $\mu_t \gets \bar\mu+\rho_\mu^{\,t}\varepsilon^\mu$
  \EndFor
  \State \Call{StopUnless}{$y_{T,0}>0$ and $\mu_0>0$}
  \State positions $\gets B^{\$}_{-1}=\bar B^{\$}$, $d^f_{-1}=\bar d^f$, $n_{-1}=0$, $R^d_{-1}=\bar R^d$, $M_{-1}=\bar M$
  \State paths $\gets \{y_{T,t},n_t,\mu_t\}$
  \State case continuation $\gets \rho_y,\bar y_T,\rho_n,\rho_\mu,\bar\mu$
  \State $\bar\lambda,\bar\psi,\bar R^d,K,q \gets$ \Call{ParityPoint}{parameters}
  \State infinite sums $\gets$ \Call{Tails}{paths, case continuation, parameters, $q$}
  \State $W,\Omega,\{c_t\} \gets$ \Call{Consumption}{positions, infinite sums, parameters, $\bar\psi,K$}
  \State prices and deposits $\gets$ \Call{PricesAndDeposits}{$\{c_t\}$, paths, parameters, $\bar\psi,K$}
  \State reserves $\gets$ \Call{Reserves}{positions, paths, $\{c_t\}$, prices and deposits, parameters, $\bar R^d,K$}
  \State budget residual $\gets$ \Call{Checks}{positions, all paths, parameters, $\bar R^d,K,q,W,\rho_n$}
  \State response $\gets$ each computed path less its steady-state value, and $\Delta B^{\$}_t$ and $\Delta M_t$
  \State closed form $\gets$ \Call{ClosedFormResponse}{shock values, $J$, steady state, parameters, $K$}
  \For{every response variable and every date $t=0,\dots,J$}
    \State \Call{ReportResidual}{the response equals the closed form, at $t$}
  \EndFor
  \State results $\gets \theta_0,W,\Omega$, the budget residual, the response, and the comparisons
  \State \Return case, which is the shock, $\varepsilon,\rho,J$, and the results
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Shock responses from the steady state: closed form}
\begin{algorithmic}[1]
\Function{ClosedFormResponse}{shock values, $J$, steady state, parameters, $K$}
  \State $\theta_0 \gets \bar R^d\bar d^f/K$ \Comment{Section 2.7}
  \State $\bar\Omega \gets R^{\$}/(R^{\$}-1)+\theta_0$
  \State $W \gets \bar c\,\bar\Omega+R^{\$}\varepsilon^y/(R^{\$}-\rho_y)$
  \State $\Omega \gets \bar\Omega-R^{\$}\bar\psi\,\varepsilon^n/\bigl(K(R^{\$}-\rho_n)\bigr)$
  \State $c_0 \gets W/\Omega$
  \State $S_0 \gets K/c_0$
  \State $\tilde c \gets c_0-\bar c$ \Comment{(FI-19)}
  \State $\tilde d^f \gets -\bar d^f\tilde c/c_0$ \Comment{(FI-20)}
  \For{every date $t=0,\dots,J$, forward from $t=0$}
    \State $\tilde d^h_t \gets \rho_\mu^{\,t}\varepsilon^\mu/\bar\psi$
    \State $\tilde D_t \gets \tilde d^h_t+\tilde d^f+\rho_n^{\,t}\varepsilon^n$
    \State $\tilde M_t \gets \bar x\tilde D_t$
    \State $\tilde A_t \gets \tilde c/(R^{\$}-1)-\rho_y^{\,t+1}\varepsilon^y/(R^{\$}-\rho_y)-R^{\$}\bar\psi\rho_n^{\,t}\varepsilon^n/\bigl((R^{\$}-\rho_n)S_0\bigr)$ \Comment{(FI-21)}
    \State $\tilde B^{\$}_t \gets \tilde A_t+\rho_n^{\,t}\varepsilon^n/S_0$
    \State $\Delta B^{\$}_t \gets \tilde B^{\$}_t-\tilde B^{\$}_{t-1}$, with $\tilde B^{\$}_{-1}=0$
    \State $\Delta M_t \gets \tilde M_t-\tilde M_{t-1}$, with $\tilde M_{-1}=0$
  \EndFor
  \State paths $\gets \tilde c$, $S_0-\bar S$, and $\tilde d^f$ at every date, and $\{\tilde d^h_t,\tilde D_t,\tilde M_t,\tilde A_t,\tilde B^{\$}_t,\Delta B^{\$}_t,\Delta M_t\}$
  \State \Return closed form, which is $\theta_0$ and the paths
\EndFunction
\end{algorithmic}
\end{algorithm}
```

## 6. Configured parameter values

The files in Section 5.1 hold the values below. The liquidity cost is
Reis's fitted function, equation (33) of the April 2026 version. Where
that paper states a different object, the entry gives the translation
into this draft. His gross growth rate is 1, so his domestic return
$g/\beta$ is this draft's $R=1/\beta$. His $\lambda_4$ is not an input.
The peg solves the liquidity scale.

His $\mu$ and $\Gamma$ are not copied either. He chose them to match two
targets, deposits of 0.15 of output and a foreign share of 0.7. This
draft's wedge differs from his, so $\gamma$ and $\mu$ are set to match
the same targets in the steady state at $S=1$, by the formulas of
Section 5.3. That steady state has $D=0.18$, $d^f=0.126$, and
$M=0.0486$, as in his calibration. Its deposit return is
$\bar R^d=1.0142$ where he reports 1.0045, and its dollar reserves are
$B^{\$}=2.5894$ where his are 2.5281. The inherited values below are his
numbers, so the run of Algorithms 1 to 5 does not start from this steady
state.

The values in `shock-responses.yaml` are illustrative. Neither his paper
nor the model source states a persistence or a shock size.

```{=latex}
\small
\begin{longtable}{@{}>{\raggedright\arraybackslash}p{0.32\textwidth}>{\raggedright\arraybackslash}p{0.16\textwidth}>{\raggedright\arraybackslash}p{0.44\textwidth}@{}}
\textbf{Field} & \textbf{Value} & \textbf{Justification}\\
\hline
\endhead
\texttt{phi.family} & \texttt{reis\_fitted} & Reis (33), cost option B\\
\texttt{phi.lambda\_1} & 7.251 & Section 4.3 reading of his Table 1\\
\texttt{phi.lambda\_3} & 10.50 & Section 4.3 reading of his Table 1\\
\texttt{phi.rho} & $1.900/0.029$ & his $\lambda_2/\lambda_4$\\
\texttt{x\_bar} & 0.27 & the CNH reserve ratio in his \S4.1\\
\texttt{beta} & $1/1.02$ & his Table 1, domestic gross return 1.02\\
\texttt{iota} & 0.25 & his Table 1\\
\texttt{y\_NT} & 1 & his Table 1\\
\texttt{R\_dollar} & 1.02 & his Table 1\\
\texttt{gamma} & 0.0007173 & $(1-\bar R^d/R^{\$})\times0.126$, so that steady-state foreign deposits meet his target $0.7\times0.15\times1.2$; his $\Gamma=0.0020$ is not copied\\
\texttt{B\_dollar\_minus\_1} & 2.5281 & his Table 1\\
\texttt{S\_minus\_1} & 1 & his normalization of the initial exchange rate; a run does not require it\\
\texttt{d\_foreign\_minus\_1} & 0.126 & $0.7\times 0.15\times 1.2$, from his deposit-share and deposits-to-output targets\\
\texttt{n\_minus\_1} & 0 & his model has no noise traders\\
\texttt{R\_deposit\_minus\_1} & 1.0045 & the deposit return he reports; from date 1 the computation uses its own parity rate\\
\texttt{M\_minus\_1} & 0.0486 & $0.27\times 0.15\times 1.2$ in his \S4.1; used only for $\Delta M_0$\\
\texttt{y\_T} at $t=0$ & 0.2 & his Table 1; the run lists this one date\\
\texttt{n} at $t=0$ & 0 & his model has no noise traders\\
\texttt{mu} at $t=0$ & 0.0003074 & $\bar\psi\times0.054$, so that steady-state household deposits meet his target $0.3\times0.15\times1.2$; his $\mu=0.0008$ is not copied\\
\texttt{continuation.rho\_y} & 0 & his endowment is constant; the paper states no persistence\\
\texttt{continuation.y\_T\_bar} & 0.2 & his steady tradable endowment; the steady-state endowment of Section 2.6\\
\texttt{continuation.rho\_n} & 0 & his model has no noise traders\\
\texttt{continuation.rho\_mu} & 0 & his liquidity coefficient is constant; recorded, and used in no computed quantity\\
\texttt{continuation.mu\_bar} & 0.0003074 & the value at $t=0$; the steady-state liquidity coefficient of Section 2.6\\
\texttt{S} in \texttt{steady-state.yaml} & 1 & his normalization of the exchange rate; the steady-state target of Section 2.6\\
\texttt{horizon} in \texttt{shock-responses.yaml} & 20 & illustrative; the last date $J$ of each response\\
\texttt{persistence} & 0 and 0.9 & illustrative; a transitory and a persistent case of each shock\\
\texttt{relative\_innovation.y\_T} & 0.01 & illustrative; $\varepsilon^y=0.01\,\bar y_T=0.002$\\
\texttt{relative\_innovation.n} & 0.01 & illustrative; $\varepsilon^n=0.01\,\bar D=0.0018$\\
\texttt{relative\_innovation.mu} & 0.01 & illustrative; $\varepsilon^\mu=0.01\,\bar\mu=3.074\times10^{-6}$\\
\texttt{solver.absolute\_}\newline\texttt{residual\_tolerance} & $10^{-12}$ & not in his paper; the absolute half of the pass rule in Section 5.2\\
\texttt{solver.scaled\_}\newline\texttt{residual\_tolerance} & $10^{-10}$ & not in his paper; the scaled half of the pass rule in Section 5.2\\
\hline
\end{longtable}
```

### 6.1 Comparative statics of the steady state

Each curve is a set of steady states of Section 2.6, computed from
(FI-16) and (FI-17). The marker is the configured steady state. These
are the held-fixed experiments in Reis's Figures 2(a), 4(a), and 6(a),
which also compare steady states. The first two curves vary the reserve
ratio from 0.14 to 0.58. With the configured constants the parity point
of Section 4.3 exists for reserve ratios between 0.121 and 0.589. The
first curve holds $B^{\$}$ at its configured steady-state value, and the
second holds $S$ at the target. The third curve holds the liquidity scale
at the value the peg gives for the configured reserve ratio, and it holds
$B^{\$}$ at the configured steady-state value. It varies $\rho$ from 40
to 300. At each $\rho$ the reserve ratio solves

$$
\rho\bar\lambda\,x(1-x)^{\lambda_1}=1-\beta
$$

on the branch $x>1/(1+\lambda_1)$. With this scale a solution on that branch
exists for $\rho>38.0$.

**The first two curves slope the opposite way from his.** In Reis a larger $M$
raises the reserve ratio and lowers his wedge $\tilde\psi(x)$. The
deposit return and foreign deposits rise. The CNY then depreciates at
given dollar reserves, and dollar reserves rise at a given exchange
rate. Here $R^m=1$, so a higher reserve ratio needs a larger scale
$\bar\lambda(x)$ to hold the basis at one. With the configured constants
the wedge $\bar\psi(x)$ then rises with $x$ over the whole range, from
0.0041 to 0.0114 along the first two curves. Foreign deposits fall from
0.178 to 0.063 along the first curve. Read against the wedge, the
relations agree with his: a higher wedge goes with fewer foreign
deposits, a stronger CNY at given dollar reserves, and lower dollar
reserves at a given exchange rate.

**The third curve slopes the same way as his Figure 6(a).** A higher
$\rho$ raises the marginal benefit of reserves at a given reserve ratio,
so the ratio that restores the benefit to $1-\beta$ rises, from 0.160 at
$\rho=40$ to 0.448 at $\rho=300$. The liquidity cost per deposit falls
from 0.00173 to 0.00002, because a larger share of each deposit is backed
by reserves. The deposit wedge rises from 0.00488 to 0.00881, because the
interest forgone on the larger reserve holding outweighs that fall.
Foreign deposits fall from 0.147 to 0.081, and the CNY appreciates: $S$
falls from 1.00169 to 0.99645. Reis's figure raises $\lambda_2$ and
$\lambda_4$ together. Here $\lambda_4$ stays fixed and $\lambda_2=\rho\bar\lambda$
rises.

**CNH reserves are bounded.** When $\beta R^{\$}=1$, (FI-16) gives
$M=x(\bar\mu+\gamma S)/\bar\psi(x)$. Since $\bar\psi(x)>(1-\beta)x$,
reserves stay below $(\bar\mu+\gamma S)/(1-\beta)$, which is 0.0523 at
$S=1$, or 4.4 percent of output. Reis's Figure 2 varies $M$ from 2 to 8
percent of output.

![Steady-state exchange rate against CNH reserves, with dollar reserves held at the configured steady-state value.](../code/output/steady_state/figures/s_m.pdf){width=72%}

![Steady-state dollar reserves against CNH reserves, with the exchange rate held at the target.](../code/output/steady_state/figures/m_b.pdf){width=72%}

![Steady-state exchange rate against the liquidity-cost ratio $\rho$, with the liquidity scale and dollar reserves held at their configured values.](../code/output/steady_state/figures/s_rho.pdf){width=72%}

### 6.2 Shock responses

Algorithms 7 to 9 are run with the values of `shock-responses.yaml`
listed above, from the configured steady state. There
$\theta_0=0.511$ and $\theta=0.0100$. Each shock is run at persistence 0
and 0.9 over dates 0 to 20. The innovations are $\varepsilon^y=0.002$,
$\varepsilon^n=0.0018$, and $\varepsilon^\mu=3.074\times10^{-6}$. The
table gives the consumption response, the two date-zero policy flows,
and the response of dollar reserves at date 20.

| Shock | Persistence | $\tilde c$ | $\Delta M_0$ | $\Delta B^{\$}_0$ | $\tilde B^{\$}_{20}$ |
|--------|-----|-----|-----|-----|-----|
| Endowment | 0 | $3.88\times10^{-5}$ | $-5.28\times10^{-6}$ | $1.941\times10^{-3}$ | $1.941\times10^{-3}$ |
| Endowment | 0.9 | $3.300\times10^{-4}$ | $-4.485\times10^{-5}$ | $1.501\times10^{-3}$ | $1.468\times10^{-2}$ |
| Noise | 0 | $1.99\times10^{-7}$ | $4.860\times10^{-4}$ | $1.800\times10^{-3}$ | $9.95\times10^{-6}$ |
| Noise | 0.9 | $1.69\times10^{-6}$ | $4.858\times10^{-4}$ | $1.797\times10^{-3}$ | $2.93\times10^{-4}$ |
| Household liquidity | 0 | 0 | $1.458\times10^{-4}$ | 0 | 0 |
| Household liquidity | 0.9 | 0 | $1.458\times10^{-4}$ | 0 | 0 |

In every case the computed response and the closed form of Section 2.7
differ by less than $10^{-14}$ at every date. As Section 5.5 states,
that agreement confirms the algebra of Section 2.7 against the
algorithm and nothing more.

**Endowment.** A transitory windfall is almost all saved. Consumption
rises by 0.016 percent, and the date-zero purchase of dollars is 97
percent of the windfall. Dollar reserves then stay at the higher level.
At persistence 0.9 consumption rises by 0.13 percent. The date-zero
purchase is smaller, 75 percent of the windfall, but purchases continue
while the endowment is above its long-run level. Reserves are 0.0147
above the steady state at date 20 and converge to 0.0165 above it. In
both cases the CNY appreciates once, foreign deposits fall, and CNH
reserves are withdrawn at date zero. The date-zero purchase turns into a
sale at a persistence above $1/(1+\theta)=0.990$. For the second line of
source (11), the dropped term $\theta\tilde c$ is $3.3\times10^{-6}$ at
persistence 0.9, which is 0.2 percent of the purchase.

**Noise.** Dollar reserves absorb the inflow, and CNH reserves rise by
$\bar x$ times the position. Both then decline with the position. The
date-zero purchase is 0.9998 of the dollar inflow at persistence 0 and
0.9986 of it at persistence 0.9. The remainder is the consumption
response of Section 2.7 and the revaluation that goes with it.

**Household liquidity.** Only household deposits and CNH reserves move.
Household deposits rise by 1 percent at date zero, and CNH reserves
rise by 0.000146, which is 0.3 percent of their steady-state level.
Both decline at the persistence of the shock. The computed responses of
consumption, the exchange rate, foreign deposits, and dollar reserves
are below $2\times10^{-15}$ in absolute value, which is rounding error.

![Responses to an endowment innovation of 1 percent of $\bar y_T$ at date zero, as differences from the steady state.](../code/output/shock_responses/figures/y_T.pdf){width=92%}

![Responses to a noise innovation of 1 percent of steady-state deposits at date zero, as differences from the steady state.](../code/output/shock_responses/figures/n.pdf){width=92%}

![Responses to a household liquidity innovation of 1 percent of $\bar\mu$ at date zero, as differences from the steady state. A flat panel is drawn on the scale of the innovation.](../code/output/shock_responses/figures/mu.pdf){width=92%}

