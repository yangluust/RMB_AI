---
format:
  pdf: default
  docx: default
header-includes:
  - \usepackage{algorithm}
  - \usepackage{algpseudocode}
  - \usepackage{longtable}
  - \usepackage{array}
---

# Second-best policy under incomplete information: draft section

**Status:** draft for Yang Lu's review. This document is self-contained
and depends only on the
[full-information draft](full-information-equilibrium-computation.md)
for the underlying model `(M-1)`–`(M-14)`, the cost functions
`(FI-C)`–`(FI-E)`, the steady state `(FI-16)`, and the full-information
benchmark `(FI-18)`–`(FI-23)`.

Tags `(SB-*)` are local to this document. Tags `(M-n)` and `(FI-n)`
refer to equations of the full-information draft.

Section 1 states the problem and the three benchmarks (`(SB-0)`,
commitment `(SB-C)`, and Markov-perfect `MPE`). Section 2 states the
steady state, extends `(M-1)`–`(M-14)` to uncertainty, derives the
first-order private and market-clearing conditions, and proves what the
prices reveal. Section 3 derives the policy `(SB-0)` to first order.
Section 4 derives the commitment plan `(SB-C)`, the Markov-perfect
(time-consistent) policy `(SB-M)`, and the expected discounted loss.
Section 5 compares the policy with full information and with simple
feedback rules. Section 6 states the computation as algorithmic
pseudocode. Section 7 reports the computation results and the three-way
comparison. Section 8 lists what was checked and what was not.

## 1. The problem

### 1.1 Environment: information, timing, and policy paths

The economy is the model of Section 1 of the full-information draft,
extended to stochastic shocks and delayed policy under incomplete
information.

- **Information.** Private agents and the policymaker share the common
  price information set $\mathcal I_t^P$: the history of the two market
  prices $(S,E)$ through date $t$, the past policy settings
  $(M,\lambda,B^{\$})$ through date $t$, and the model parameters.
  $\mathbb E_t^P[\cdot]$ is the conditional expectation given
  $\mathcal I_t^P$.
- **Timing and policy class.** The settings
  $(M_{t+1},\lambda_{t+1},B^{\$}_{t+1})$ are chosen at the end of date
  $t$ as unrestricted functions of $\mathcal I_t^P$. They are in place
  when the date-$(t+1)$ innovations arrive, and date-$(t+1)$ prices do
  not change them.
- **The three paths.** Path $P$ has delayed settings and price
  information $\mathcal I_t^P$. Path $O$ (the oracle) has the same
  one-period policy delay, but the date-$t$ shocks are known to everyone
  once date-$t$ markets clear. Path $FI$ is the contemporaneous
  full-information allocation of Section 2 of the full-information
  draft.

### 1.2 The criterion

Full-information policy is defined by two legs, (M-10) and (M-11). It is
not defined by welfare maximization, which has no optimum in this model
(Section 2.3 of the full-information draft). Under the delay, no setting
can make the legs hold state by state. The second best is defined as the
policy that makes them hold in expectation:

$$
\begin{aligned}
&\mathbb E_t^P[x_{t+1}]=\bar x,\qquad \lambda_{t+1}=\bar\lambda,\\
&\mathbb E_t^P[c_{T,t+1+j}]=c^p_t\quad\text{for every }j\geq0,
\end{aligned}
\tag{SB-0}
$$

with $\beta R^{\$}=1$ and with the level $c^p_t$ set by the country's
intertemporal budget in expectation given $\mathcal I_t^P$. The first
line is the liquidity leg. It implies $\mathbb E_t^P[E_{t+1}]=1$. The
second line is the foreign exchange leg.

Three remarks qualify (SB-0).

1. **It minimizes a quadratic loss only in a restricted problem.** Take
   as the loss the expected discounted squared gaps from the
   full-information allocation,

   $$
   \mathcal L=\mathbb E\sum_{t\geq0}\beta^t\left[
   \left(\frac{c_{T,t}-c^{FI}_{T,t}}{\bar c}\right)^2
   +w\,(E_t-1)^2\right],\qquad w\geq0,
   \tag{SB-L}
   $$

   where $c^{FI}_{T,t}$ is consumption on the path $FI$, on which the
   basis is one, and $\bar c\equiv\bar c_T=K/\bar S$ is steady-state
   tradable consumption (Section 2.1). To first order the consumption
   gap is the gap in the
   exchange rate, and $c^{FI}_{T,t}$ is a martingale. Suppose that when
   choosing the settings for $t+1$ at the end of date $t$, the
   policymaker imposes two restrictions:

   - *(i) Date-$t$ prices are taken as given.* This excludes the effect
     of the *expected* exchange rate $\mathbb E_t^P[S_{t+1}]$ on
     foreign investors' deposit demand at date $t$, and hence on
     date-$t$ prices and consumption.
   - *(ii) The expected present value of consumption from $t+1$ onward
     is taken as given.* This excludes using an *unexpected* exchange
     rate at $t+1$ to revalue the CNH deposits already placed at date
     $t$ and shift the country's wealth.

   Under (i) and (ii), with $\beta R^{\$}=1$ and a martingale target
   $c^{FI}_{T,t}$, the continuation loss is smallest on a flat expected
   consumption path, which is (SB-0). Without both restrictions, (SB-0)
   does not minimize (SB-L). Inference is not the reason, because the
   same holds on the path $O$. Both restrictions bind because of
   foreign investors' CNH deposits: expected $S_{t+1}$ moves date-$t$
   consumption through deposit demand (at the configured values, one
   more dollar of consumption planned for $t+1$ raises date-$t$
   consumption by $0.98$ dollars), and unexpected $S_{t+1}$ revalues
   the deposits already placed at $t$. Remark 2 states what follows
   when each restriction is dropped. With no foreign investors'
   deposits, $\bar d^f=0$, both channels vanish in (SB-1) and (SB-5)
   ($\kappa=\Theta=\theta_0=0$), neither restriction binds, and (SB-0)
   minimizes (SB-L). That case was not simulated.
2. **It is neither the policy with commitment nor the policy of a
   policymaker who minimizes (SB-L) date by date.** $c^p_t$ starts from
   the position observed at $t$, so past errors are bygones. Minimizing
   (SB-L) without the two restrictions of remark 1 meets a time
   inconsistency, because foreign investors choose their CNH deposits
   $d^f_t$ at date $t$ from the exchange rate they expect at $t+1$,
   whereas the reserves $(B^{\$}_{t+1},M_{t+1},\lambda_{t+1})$ are
   chosen only after date-$t$ markets clear. What the policymaker would
   choose before date-$t$ prices are set differs from what it would
   choose afterwards. The inconsistency has two parts, matching
   restrictions (i) and (ii).

   *With commitment (dropping restriction (i)).* Traders at $t$ know
   the policy rule in advance and the policymaker keeps it. Because
   reserves at $t$ are fixed when shocks hit, consumption at $t$
   overshoots or undershoots $c^{FI}_{T,t}$ under (SB-0). A rule that
   commits to a temporary reversal at $t+1$ moves date-$t$ prices in
   the right direction: for instance, when date-$t$ consumption
   overshoots $c^{FI}_{T,t}$ (the CNY appreciates too much), promising
   lower consumption and a weaker CNY at $t+1$ lowers foreign
   investors' expected dollar return on CNH deposits, reduces $d^f_t$,
   and pulls date-$t$ consumption down toward $c^{FI}_{T,t}$. Splitting
   the gap across $t$ and $t+1$ lowers the discounted sum of squared
   gaps. Date-$t$ prices depend on the future path only through
   $\mathbb E_t^P[c_{T,t+1}]$, and with $\beta R^{\$}=1$ the loss from
   $t+2$ onward is smallest on a flat path. With the liquidity leg of
   (SB-0) kept, the plan that minimizes (SB-L) is therefore a
   budget-neutral one-period departure from the flat path (derived in
   Section 4.1):

   $$
   \mathbb E_t^P[c_{T,t+1}]=c^p_t+\frac{h_t}{R^{\$}},\qquad
   \mathbb E_t^P[c_{T,t+1+j}]=c^p_t-\frac{R^{\$}-1}{R^{\$}}\,h_t
   \quad\text{for every }j\geq1,
   \tag{SB-C}
   $$

   where $c^p_t$ is (SB-2) at the position reached and $h_t$ is linear
   in the surprises of date $t$ alone. Planned consumption at $t+1$
   departs by $h_t$ from the level planned from $t+2$ onward, while the
   present value of the tilt is zero. With $w=0$, $h_t$ has the sign
   opposite to the date-$t$ consumption gap at most dates (Section 7.3),
   splitting that gap between $t$ and $t+1$ and cutting the
   policy-dependent part of the loss by about half on the path $O$.
   Once date-$t$ markets clear, however, the reduction in the date-$t$
   gap has already been collected; delivering $h_t$ at $t+1$ only
   creates a gap at $t+1$, so under restriction (ii) the policymaker
   prefers to renege and set $h_t=0$ (the flat path of remark 1). This
   is the first part of the time inconsistency, so (SB-C) requires
   commitment. The settings that implement (SB-C) are (SB-3) and (SB-4)
   with $c^p_t$ replaced by $\mathbb E_t^P[c_{T,t+1}]$, less
   $\Theta h_t$ in (SB-3) and less $\bar x(\bar d^f/\bar c)\eta\,h_t$
   in (SB-4).

   *Without commitment (dropping restriction (ii)).* Dropping $h_t$
   does not leave (SB-0) as a time-consistent outcome either. Under
   (SB-0), past errors under the delay permanently shift net foreign
   assets $\tilde A^k_t$, so expected consumption $c^p_t$ generally
   differs from $\mathbb E_t^P[c^{FI}_{T,t}]$; write the expected gap
   as $g_t\equiv(c^p_t-\mathbb E_t^P[c^{FI}_{T,t}])/\bar c$. Suppose
   that after date-$t$ deposits $d^f_t$ are locked in, the policymaker
   surprises traders by setting reserves so expected consumption at
   $t+1$ is $\delta$ dollars above $c^p_t$, keeping later dates flat.
   Besides the direct spending cost $\delta$, the unexpectedly stronger
   CNY raises the dollar repayment value of the inherited CNH deposits
   $d^f_t$ by $\theta_0\delta$. Net foreign assets $\tilde A^k_{t+1}$
   fall by $(1+\theta_0)\delta$, so consumption from $t+2$ onward falls
   by $(R^{\$}-1)(1+\theta_0)\delta$ per date, lowering the present
   value of consumption by $\theta_0\delta$. Using $\beta R^{\$}=1$,
   the derivative of the continuation loss in (SB-L) at $\delta=0$ is

   $$
   \frac{2\beta g_t}{\bar c}\bigl[1-(1+\theta_0)\bigr]
   =-\frac{2\beta\theta_0 g_t}{\bar c}.
   $$

   Whenever $g_t\neq0$ this derivative is nonzero: if $g_t<0$, an
   unexpected depreciation ($\delta<0$) cuts the dollar value of
   inherited deposits and raises permanent consumption toward
   $c^{FI}_{T,t}$; if $g_t>0$, an unexpected appreciation ($\delta>0$)
   transfers wealth to foreign holders and pulls permanent consumption
   down toward $c^{FI}_{T,t}$. This is the second part of the time
   inconsistency: deposits already placed can be revalued by an
   exchange rate their holders did not expect. Section 2.3 of the
   full-information draft documents the same revaluation motive at date
   zero, where unrestricted welfare maximization would always weaken
   the CNY to cut the dollar value of inherited CNH deposits (here the
   direction depends on the sign of $g_t$, because (SB-L) penalizes
   gaps on either side of $c^{FI}_{T,t}$). The full-information
   benchmark excludes using the exchange rate to revalue CNH positions,
   and (SB-0) excludes it as well. Section 4.2 derives and computes the
   linear Markov-perfect (time-consistent) equilibrium when the
   policymaker has this motive and keeps the liquidity leg of (SB-0).
3. **The approximation is first order**, with Normal innovations and a
   Normal prior. Posterior means are then linear in the price history.

## 2. Linearized model and what the prices reveal

### 2.1 Steady state and stochastic extension

Throughout, $\beta R^{\$}=1$ (so $R^{\$}=R=1/\beta>1$) and $R^m=1$.
Bars denote the steady state of Section 2.6 `(FI-16)` of the
full-information draft at target exchange rate $\bar S>0$, target
reserve ratio $\bar x\in(0,1)$, long-run endowment $\bar y_T>0$,
long-run liquidity coefficient $\bar\mu>0$, and zero noise position
$\bar n=0$, with $K\equiv\iota y_{NT}$:

- **Parity point `(FI-0)`.** $\bar\lambda$ solves
  $-\phi_x(\bar x,\bar\lambda)=1-\beta$, with closed forms `(FI-0a)`
  under cost option A `(FI-C)`–`(FI-D)` and `(FI-0b)` under cost option
  B `(FI-E)`. The steady-state marginal liquidity cost and deposit rate
  are $\bar\psi\equiv\psi(\bar x,\bar\lambda)\in(0,1)$ and
  $\bar R^d\equiv R(1-\bar\psi)$, so $R^{\$}-\bar R^d=R^{\$}\bar\psi>0$.
- **Steady-state levels `(FI-16)`.** The basis is $\bar E=1$, tradable
  consumption is $\bar c\equiv\bar c_T=K/\bar S$, foreign deposits are
  $\bar d^f=\kappa\bar S$ where
  $\kappa\equiv\bar d^f/\bar S=\gamma R^{\$}/(R^{\$}-\bar R^d)=\gamma/\bar\psi$,
  household deposits are $\bar d^h=\bar\mu/\bar\psi$, aggregate deposits
  are $\bar D=\bar d^h+\bar d^f$, CNH reserves are $\bar M=\bar x\bar D$,
  and dollar reserves satisfy
  $(R^{\$}-1)\bar B^{\$}=\bar c-\bar y_T+(\bar R^d-1)\kappa$.

For any variable $X_t$, a tilde denotes its level deviation from this
steady state, $\tilde X_t\equiv X_t-\bar X$; in particular
$\tilde c_t\equiv c_{T,t}-\bar c$ and
$\tilde B_t\equiv B^{\$}_t-\bar B^{\$}$. For the two prices,
$\widehat S_t\equiv(S_t-\bar S)/\bar S$ is the proportional deviation of
$S_t$ and $\widehat E_t\equiv E_t-1$ is the deviation of the basis from
parity.

The three exogenous shocks follow stationary AR(1) processes around
$(\bar y_T,0,\bar\mu)$ with independent Normal innovations
$\varepsilon_t=(\varepsilon^y_t,\varepsilon^n_t,\varepsilon^\mu_t)^\top
\sim\mathcal N(0,\Sigma_\varepsilon)$,
$\Sigma_\varepsilon=\operatorname{diag}(\sigma_y^2,\sigma_n^2,\sigma_\mu^2)$:

$$
\tilde y_t=\rho_y\tilde y_{t-1}+\varepsilon^y_t,\qquad
\tilde n_t=\rho_n\tilde n_{t-1}+\varepsilon^n_t,\qquad
\tilde\mu_t=\rho_\mu\tilde\mu_{t-1}+\varepsilon^\mu_t,
\qquad 0\leq\rho_y,\rho_n,\rho_\mu<1.
$$

Extending Section 1 of the full-information draft to uncertainty under
common information $\mathcal I_t^P$ replaces perfect-foresight
date-$(t+1)$ prices with $\mathbb E_t^P[\cdot]$. Constant nontradable
output keeps $R=1/\beta$. Risk-neutral competitive offshore banks
maximize $\mathbb E_t^P[Rb^b_t+E_{t+1}(m_t-R^d_td_t)]$ subject to the
balance sheet in `(M-6)`; substituting their deposit-rate condition
`(SB-S3)` into the household CNH deposit condition
$\mu_t/(y_{NT}d^h_t)=(E_t-\beta R^d_t\mathbb E_t^P[E_{t+1}])/y_{NT}$
yields $E_t-\beta R^d_t\mathbb E_t^P[E_{t+1}]=E_t\psi_t$ and preserves
`(SB-S4)`. Under uncertainty, realized bank profits on the
date-$(t-1)$ portfolio are
$\Pi^b_t\equiv Rb^b_{t-1}+E_t(M_{t-1}-R^d_{t-1}D_{t-1})
=(\mathbb E_{t-1}^P[E_t]-E_t)(R^d_{t-1}D_{t-1}-M_{t-1})$, which have
expectation zero given $\mathcal I_{t-1}^P$ but are nonzero when
$E_t\neq\mathbb E_{t-1}^P[E_t]$. Assuming offshore banks are
domestically owned so realized profits $\Pi^b_t$ are rebated to
domestic households in `(M-2)`, consolidating `(M-2)`, `(M-6)`,
`(M-9)`, and `(M-12)` cancels $\Pi^b_t$ identically and preserves the
balance of payments `(M-13)` state by state.

The seven stochastic private and market-clearing conditions extending
`(M-3)`, `(M-5)`, `(M-7)`, `(M-8)`, `(M-12)`, and `(M-13)` are:

$$
S_t=\frac{K}{c_{T,t}},
\tag{SB-S1}
$$

$$
E_t\bigl[1+\phi_x(x_t,\lambda_t)\bigr]=\beta\mathbb E_t^P[E_{t+1}],
\tag{SB-S2}
$$

$$
\psi_t=\psi(x_t,\lambda_t),\qquad
R^d_t\mathbb E_t^P[E_{t+1}]=E_tR(1-\psi_t),
\tag{SB-S3}
$$

$$
d^h_t=\frac{\mu_t}{E_t\psi_t},
\tag{SB-S4}
$$

$$
\frac{E_t}{S_t}-\frac{R^d_t}{R^{\$}}\mathbb E_t^P\!\left[\frac{E_{t+1}}{S_{t+1}}\right]=\frac{\gamma}{d^f_t},
\tag{SB-S5}
$$

$$
M_t=x_tD_t,\qquad D_t=d^h_t+d^f_t+n_t,
\tag{SB-S6}
$$

$$
y_{T,t}-c_{T,t}=B^{\$}_t-R^{\$}B^{\$}_{t-1}
-\frac{E_t}{S_t}\bigl[(d^f_t+n_t)-R^d_{t-1}(d^f_{t-1}+n_{t-1})\bigr].
\tag{SB-S7}
$$

### 2.2 First-order private and market-clearing conditions

Evaluate the derivatives of $\phi_x$ and $\psi=\phi-x\phi_x$ at the
parity point $(\bar x,\bar\lambda)$, together with the slope
$\zeta\equiv\left.\frac{d}{dx}\psi(x,\Lambda(x))\right|_{x=\bar x}$ of
the parity wedge along the curve $-\phi_x(x,\Lambda(x))=1-\beta$:

- Under cost option A `(FI-C)`–`(FI-D)` and `(FI-0a)`:
  $\phi_{xx}=2\bar\lambda(1-\bar\lambda)^2/(1-\bar\lambda\bar x)^3$,
  $\psi_x=-\bar x\phi_{xx}$, and $\zeta=(1-\sqrt\beta)\sqrt\beta$.
- Under cost option B `(FI-E)` and `(FI-0b)`:
  $\phi_{xx}=\rho\bar\lambda(1-\bar x)^{\lambda_1-1}\bigl[(1+\lambda_1)\bar x-1\bigr]$,
  $\psi_x=-\lambda_3\bar\lambda(1-\bar x)^{\lambda_3-1}-\phi_x(\bar x,\bar\lambda)-\bar x\phi_{xx}$
  with $\phi_x(\bar x,\bar\lambda)=-\rho\bar\lambda\bar x(1-\bar x)^{\lambda_1}$,
  and
  $\zeta=(1-\beta)\bigl[1-(1-\bar x)^{\lambda_3-\lambda_1-1}\bigl(1+(\lambda_3-\lambda_1-1)\bar x\bigr)/(\rho\bar x^2)\bigr]$.

In both options $\phi_{xx}>0$ on the admissible domain. Define the
first-order constants

$$
\begin{aligned}
\kappa&\equiv\frac{\bar d^f}{\bar S},&
\eta&\equiv\frac{\bar R^d}{R^{\$}-\bar R^d},&
\theta_0&\equiv\frac{\bar R^d\kappa}{\bar c},&
\theta&\equiv\frac{R^{\$}-1}{R^{\$}}\,\theta_0,\\
\Theta&\equiv\frac{\kappa\,\eta}{\bar c},&
\omega&\equiv-\frac{\beta\,\psi_x}{\phi_{xx}},&
k_E&\equiv1+\frac{\omega}{\bar\psi},&
\chi&\equiv\frac{\phi_{xx}\,\bar x}{\beta\,\bar D}.
\end{aligned}
$$

Because $\bar S\bar c=K$, $\theta_0=\bar R^d\bar d^f/K$ and $\theta$
coincide with the steady-state revaluation constants of Section 2.7 of
the full-information draft.

Linearizing the seven stochastic conditions `(SB-S1)`–`(SB-S7)` of
Section 2.1 in order around the steady state `(FI-16)` (using
$1+\phi_x(\bar x,\bar\lambda)=\beta$ and
$R^{\$}-\bar R^d=R^{\$}\bar\psi$) yields, for any delayed settings
$(M_t,\lambda_t,B^{\$}_t)\in\mathcal I_{t-1}^P$:

$$
\widehat S_t=-\frac{\tilde c_t}{\bar c},
\tag{SB-P1}
$$

$$
\tilde x_t=\frac{\beta\bigl(\mathbb E_t^P[\widehat E_{t+1}]-\widehat E_t\bigr)-\phi_{x\lambda}\tilde\lambda_t}{\phi_{xx}},
\tag{SB-P2}
$$

$$
\tilde\psi_t=\psi_x\tilde x_t+\psi_\lambda\tilde\lambda_t,\qquad
\tilde R^d_t=\bar R^d\bigl(\widehat E_t-\mathbb E_t^P[\widehat E_{t+1}]\bigr)-R^{\$}\tilde\psi_t,
\tag{SB-P3}
$$

$$
\tilde d^h_t=\frac{\tilde\mu_t}{\bar\psi}-\bar d^h\left(\widehat E_t+\frac{\tilde\psi_t}{\bar\psi}\right),
\tag{SB-P4}
$$

$$
\frac{\tilde d^f_t}{\bar d^f}=\widehat S_t+\eta\bigl(\widehat S_t-\mathbb E_t^P[\widehat S_{t+1}]\bigr)-\widehat E_t-\frac{\tilde\psi_t}{\bar\psi},
\tag{SB-P5}
$$

$$
\tilde M_t=\bar x\tilde D_t+\bar D\tilde x_t,\qquad
\tilde D_t=\tilde d^h_t+\tilde d^f_t+\tilde n_t,
\tag{SB-P6}
$$

$$
\tilde y_t-\tilde c_t=\tilde B_t-R^{\$}\tilde B_{t-1}
-\frac{1}{\bar S}\bigl[(1-\bar R^d)\bar d^f(\widehat E_t-\widehat S_t)
+\tilde d^f_t+\tilde n_t-\bar R^d(\tilde d^f_{t-1}+\tilde n_{t-1})
-\bar d^f\tilde R^d_{t-1}\bigr].
\tag{SB-P7}
$$

In `(SB-P5)`, substituting $\tilde R^d_t$ from `(SB-P3)` cancels
$\mathbb E_t^P[\widehat E_{t+1}]$ identically, because an expected
basis change at $t+1$ moves the CNH deposit return and the expected
conversion price at $t+1$ in exact opposite proportions.

### 2.3 What the prices reveal and the Kalman filter

The linearized system `(SB-P1)`–`(SB-P7)` directly determines what
observing $(S_t,E_t)$ reveals at date $t$. Since all agents share
$\mathcal I_t^P$, the past settings $(M_t,\lambda_t,B^{\$}_t)$, past
outcomes $(\tilde d^f_{t-1},\tilde R^d_{t-1})$, and conditional
expectations $(\mathbb E_t^P[\widehat S_{t+1}],\mathbb E_t^P[\widehat E_{t+1}])$
are known at date $t$:

1. `(SB-P1)`–`(SB-P3)` determine $(\tilde c_t,\tilde x_t,\tilde\psi_t,\tilde R^d_t)$
   from $(\widehat S_t,\widehat E_t)$ and $\mathcal I_t^P$-known
   quantities, and `(SB-P5)` then identifies foreign deposits
   $\tilde d^f_t$.
2. `(SB-P6)` yields aggregate deposits
   $\tilde D_t=(\tilde M_t-\bar D\tilde x_t)/\bar x$, and substituting
   `(SB-P4)` into $\tilde D_t=\tilde d^h_t+\tilde d^f_t+\tilde n_t$
   isolates the first combination of the unobserved shocks:
   $$
   v^D_t\equiv\frac{\tilde\mu_t}{\bar\psi}+\tilde n_t
   =\tilde D_t-\tilde d^f_t+\bar d^h\left(\widehat E_t+\frac{\tilde\psi_t}{\bar\psi}\right).
   $$
3. Collecting the unobserved shocks in the balance of payments `(SB-P7)`
   isolates the second combination:
   $$
   v^B_t\equiv\tilde y_t+\frac{\tilde n_t-\bar R^d\,\tilde n_{t-1}}{\bar S}
   =\tilde c_t+\tilde B_t-R^{\$}\tilde B_{t-1}
   -\frac{1}{\bar S}\bigl[(1-\bar R^d)\bar d^f(\widehat E_t-\widehat S_t)
   +\tilde d^f_t-\bar R^d\tilde d^f_{t-1}-\bar d^f\tilde R^d_{t-1}\bigr].
   $$

Because the unobserved shocks $(\tilde y_t,\tilde n_t,\tilde\mu_t)$
enter `(SB-P1)`–`(SB-P7)` exclusively through $(v^D_t,v^B_t)$, the
prices at $t$ and the known settings reveal these two combinations of
the shocks, and nothing else. $v^D_t$ is deposit demand from households
and noise traders together; $v^B_t$ is the external surplus (the
endowment plus the net dollar flow of noise traders). Neither contains a
policy setting or a belief, so a mistaken setting does not change what
later prices reveal.

The state is
$\xi_t=(\tilde y_t,\tilde n_t,\tilde\mu_t,\tilde n_{t-1})^\top$ with
innovation vector $\varepsilon_t=(\varepsilon^y_t,\varepsilon^n_t,\varepsilon^\mu_t)^\top$,
covariance $\Sigma_\varepsilon=\operatorname{diag}(\sigma_y^2,\sigma_n^2,\sigma_\mu^2)$,
and matrices

$$
T=\begin{pmatrix}
\rho_y & 0 & 0 & 0\\
0 & \rho_n & 0 & 0\\
0 & 0 & \rho_\mu & 0\\
0 & 1 & 0 & 0
\end{pmatrix},\qquad
G_{\text{load}}=\begin{pmatrix}
1 & 0 & 0\\
0 & 1 & 0\\
0 & 0 & 1\\
0 & 0 & 0
\end{pmatrix},\qquad
H=\begin{pmatrix}
0 & 1 & 1/\bar\psi & 0\\
1 & 1/\bar S & 0 & -\bar R^d/\bar S
\end{pmatrix},
$$

so $\xi_t=T\xi_{t-1}+G_{\text{load}}\varepsilon_t$ and $v_t=H\xi_t$ has
no measurement error. The posterior mean
$\xi_{t|t}\equiv\mathbb E_t^P[\xi_t]$ follows the Kalman recursion. With
$P_{t|t}$ the posterior covariance,

$$
\begin{aligned}
P_{t|t-1}&=TP_{t-1|t-1}T^\top+G_{\text{load}}\Sigma_\varepsilon G_{\text{load}}^\top,\qquad
K_t=P_{t|t-1}H^\top\bigl(HP_{t|t-1}H^\top\bigr)^{-1},\\
u_t&\equiv v_t-HT\xi_{t-1|t-1},\qquad
\xi_{t|t}=T\xi_{t-1|t-1}+K_tu_t,\qquad
P_{t|t}=(I-K_tH)P_{t|t-1}.
\end{aligned}
$$

$u_t=(u^D_t,u^B_t)^\top$ is the part of the signals that was not
forecast. Three innovations arrive at each date and two signals are
observed, so the posterior never becomes exact. The components of
$\xi_{t|t}$ are written $\tilde y_{t|t}$, $\tilde n_{t|t}$, and
$\tilde\mu_{t|t}$. Because $v^D_t$ is observed,
$\tilde\mu_{t|t}/\bar\psi=v^D_t-\tilde n_{t|t}$.

The filter requires inputs beyond the deterministic full-information
model: the standard deviations $(\sigma_y,\sigma_n,\sigma_\mu)$ of the
innovations, the persistence parameters $(\rho_y,\rho_n,\rho_\mu)$, and
a prior $(\xi_{-1|-1},P_{-1|-1})$ (zero mean and zero covariance when
starting from the known steady state).

## 3. The policy to first order

### 3.1 Private conditions under the liquidity leg

Suppose the liquidity leg of `(SB-0)` holds, so that
$\mathbb E_{t-1}^P[\tilde x_t]=0$, $\tilde\lambda_t=0$, and
$\mathbb E_t^P[\widehat E_{t+1}]=0$. Taking $\mathbb E_{t-1}^P[\cdot]$
of `(SB-P6)` gives $\tilde M_t=\bar x\mathbb E_{t-1}^P[\tilde D_t]$, so
$\bar D\tilde x_t=-\bar x(\tilde D_t-\mathbb E_{t-1}^P[\tilde D_t])$.
Substituting $\tilde x_t=-(\beta/\phi_{xx})\widehat E_t$ from `(SB-P2)`
into `(SB-P3)`–`(SB-P6)` yields

$$
\begin{aligned}
\tilde\psi_t&=\omega\,\widehat E_t,\qquad
\tilde R^d_t=(\bar R^d-R^{\$}\omega)\,\widehat E_t,\qquad
\tilde d^h_t=\frac{\tilde\mu_t}{\bar\psi}-\bar d^h\,k_E\,\widehat E_t,\\
\frac{\tilde d^f_t}{\bar S}&=\kappa\bigl[\widehat S_t+\eta(\widehat S_t-\mathbb E_t^P\widehat S_{t+1})-k_E\,\widehat E_t\bigr],\\
\widehat E_t&=\chi\bigl(\tilde D_t-\mathbb E_{t-1}^P[\tilde D_t]\bigr).
\end{aligned}
$$

The basis is a premium when deposits exceed their forecast, and foreign
deposits respond to an expected depreciation with elasticity $\eta$.

**Cost option A versus option B.** When $\phi_x$ is the partial
derivative of $\phi$, as under cost option A `(FI-C)`–`(FI-D)`,
$\psi_x=-\bar x\phi_{xx}$ and therefore $\omega=\beta\bar x$. Under
cost option B `(FI-E)`, $\phi_x$ is a separately fitted marginal cost
function and $\psi_x\neq-\bar x\phi_{xx}$: at the configured values
$\psi_x=-0.0191$ and $-\bar x\phi_{xx}=-0.0330$, giving $\omega=0.153$
rather than $\beta\bar x=0.265$. The formulas below use the general
$\omega=-\beta\psi_x/\phi_{xx}$ and hold for either option.

### 3.2 Observed net assets

By Section 2.3, foreign deposits $d^f_t$ are identified from date-$t$
prices and $\mathcal I_t^P$-expectations. Net foreign assets other than
the noise position are therefore observed:

$$
A^k_t\equiv B^{\$}_t-\frac{E_t}{S_t}\,d^f_t,
\qquad
\tilde A^k_t=\tilde B_t-\kappa\bigl(\widehat E_t-\widehat S_t\bigr)
-\frac{\tilde d^f_t}{\bar S}.
$$

Define the consumption surprise
$a_t\equiv\tilde c_t-\mathbb E_{t-1}^P[\tilde c_t]$. Expressing
$\tilde B_t$ and $\tilde B_{t-1}$ in terms of $\tilde A^k_t$ and
$\tilde A^k_{t-1}$ inside the balance of payments `(SB-P7)`, and
substituting `(SB-P3)` and `(SB-P5)` at date $t-1$ (where
$\mathbb E_{t-1}^P[\widehat E_t]=0$), cancels all date-$(t-1)$ terms in
$\widehat S_{t-1}$, $\widehat E_{t-1}$, and $\tilde\psi_{t-1}$ and
leaves

$$
\tilde A^k_t=R^{\$}\tilde A^k_{t-1}+v^B_t-\tilde c_t
-\theta_0\,a_t-\bar R^d\kappa\,\widehat E_t.
\tag{SB-1}
$$

Observed net assets grow with the external surplus $v^B_t$ less
consumption. The last two terms are revaluations of the inherited
foreign deposits: an unexpected appreciation raises their dollar value
by $\theta_0 a_t$ (the same revaluation factor $\theta_0$ as in Section
2.7 of the full-information draft), and an unexpected basis premium
raises their dollar value by $\bar R^d\kappa\widehat E_t$.

### 3.3 Target consumption

Take the expectation of (SB-1) at dates $t+1,t+2,\dots$ given
$\mathcal I_t^P$. Under (SB-0), expected consumption is $c^p_t$ at each
of these dates, and the two revaluation terms have expectation zero.
Solving forward with the terminal condition (M-14) gives

$$
\tilde c^p_t=(R^{\$}-1)\bigl[\tilde A^k_t+Y_t\bigr],
\qquad
Y_t\equiv w_Y^\top\xi_{t|t}
=\frac{\rho_y\,\tilde y_{t|t}}{R^{\$}-\rho_y}
-\frac{\bar R^d-\rho_n}{R^{\$}-\rho_n}\,\frac{\tilde n_{t|t}}{\bar S},
\tag{SB-2}
$$

where $w_Y\equiv\bigl(\rho_y/(R^{\$}-\rho_y),\,-(\bar R^d-\rho_n)/((R^{\$}-\rho_n)\bar S),\,0,\,0\bigr)^\top$.
$Y_t$ is the present value of the expected external surplus from $t+1$
on. Target consumption is the annuity value of observed net assets plus
$Y_t$. Two properties follow.

- **Only the posterior means of the current endowment and the current
  noise position are needed.** A past error needs no separate estimate.
  Its effect is already in the observed $\tilde A^k_t$.
- **Target consumption is a martingale.** Define the news
  $N_t\equiv v^B_t+Y_t-R^{\$}Y_{t-1}$, which has
  $\mathbb E_{t-1}^P[N_t]=0$. By (SB-1) and (SB-2),
  $\tilde c^p_t-\tilde c^p_{t-1}
  =(R^{\$}-1)\bigl[N_t-(1+\theta_0)a_t-\bar R^d\kappa\widehat E_t\bigr]$.

### 3.4 Dollar reserves

$B^{\$}_{t+1}$ is the setting at which the date-$(t+1)$ markets are
expected to clear with consumption at $c^p_t$. Write
$z_t\equiv\tilde c_t-\tilde c^p_t$, the amount by which consumption at
$t$ exceeds its target. Taking $\mathbb E_t^P[\cdot]$ of the balance of
payments (SB-P7) at $t+1$ and substituting the date-$t$ private
conditions of Section 3.1 gives

$$
\begin{aligned}
\tilde B_{t+1}={}&R^{\$}\tilde B_t
+\rho_y\,\tilde y_{t|t}
-(\bar R^d-\rho_n)\,\frac{\tilde n_{t|t}}{\bar S}
-\tilde c^p_t\\
&+\bigl(\theta_0+\bar R^d\Theta\bigr)\,z_t
+\frac{\kappa R^{\$}\omega}{\bar\psi}\,\widehat E_t.
\end{aligned}
\tag{SB-3}
$$

The first line is the reserve stock of a country without CNH deposits:
reserves with interest, plus the expected external surplus, less target
consumption. The second line concerns foreign deposits. When $z_t>0$ the
CNY is expected to depreciate, and foreign deposits at $t$ are low by
$\Theta z_t=\kappa\eta z_t/\bar c$ dollars. When there is a premium they
are low as well. Both are expected to return at $t+1$, and reserves
receive the dollars. The term $\theta_0z_t$ is the expected revaluation
of the deposits repaid at $t+1$.

### 3.5 CNH reserves

The liquidity leg requires
$\tilde M_{t+1}=\bar x\,\mathbb E_t^P[\tilde D_{t+1}]$. Expected
household deposits are $\rho_\mu\tilde\mu_{t|t}/\bar\psi$, the expected
noise position is $\rho_n\tilde n_{t|t}$, and expected foreign deposits
are $-\bar d^f\tilde c^p_t/\bar c$. Hence

$$
\tilde M_{t+1}=\bar x\left[\rho_\mu\,v^D_t
+(\rho_n-\rho_\mu)\,\tilde n_{t|t}
-\frac{\bar d^f}{\bar c}\,\tilde c^p_t\right],
\qquad
\lambda_{t+1}=\bar\lambda.
\tag{SB-4}
$$

CNH reserves are set for the deposits expected at $t+1$. The liquidity
parameter does not move.

### 3.6 What the delay leaves

The settings are in place when the innovations arrive, so three
variables absorb the surprises at $t$: the consumption surprise $a_t$,
the excess of consumption over target $z_t$, and the basis
$\widehat E_t$. They solve $M_{\text{SB}}(a_t,z_t,\widehat E_t)^\top
=(-(R^{\$}-1)N_t,\,u^B_t,\,\chi u^D_t)^\top$, written out as

$$
\begin{aligned}
z_t&=R^{\$}(1+\theta)\,a_t-(R^{\$}-1)\,N_t
+(R^{\$}-1)\bar R^d\kappa\,\widehat E_t,\\
u^B_t&=(1+\theta_0)\,a_t+\Theta\,z_t
+\kappa\left(\frac{\omega}{\bar\psi}+\bar R^d\right)\widehat E_t,\\
\bigl(1+\chi\bar Dk_E\bigr)\widehat E_t
&=\chi\left[u^D_t-\frac{\bar d^f}{\bar c}\bigl(a_t+\eta\,z_t\bigr)\right].
\end{aligned}
\tag{SB-5}
$$

The first line keeps target consumption a martingale. The second is the
date-$t$ surprise of the balance of payments (SB-P7) with reserves
given: an unexpected surplus is absorbed by consumption, by foreign
deposits, and by the basis. The third is the date-$t$ surprise of
deposit clearing (SB-P6) under the liquidity leg with CNH reserves
given. $N_t$ is linear in $u_t$, so $(a_t,z_t,\widehat E_t)$ are linear
in the two signal surprises.

(SB-1) to (SB-5) with the filter of Section 2.3 are the second-best path
$P$. The oracle path $O$ is the same system with the true state $\xi_t$
in place of $\xi_{t|t}$.

## 4. Policy under the quadratic loss: commitment and time consistency

To evaluate the loss (SB-L) and compare policies, augment the state of
Section 2.3 with full-information consumption $\tilde c^{FI}_t$, which is
a random walk to first order by (FI-19):

$$
\xi^+_t=\begin{pmatrix}\xi_t\\ \tilde c^{FI}_t\end{pmatrix},\qquad
\tilde c^{FI}_t=\tilde c^{FI}_{t-1}+f^\top\varepsilon_t,\qquad
f\equiv\begin{pmatrix}
\dfrac{R^{\$}-1}{(R^{\$}-\rho_y)(1+\theta)}\\[8pt]
\dfrac{(R^{\$}-1)\bar\psi}{(R^{\$}-\rho_n)(1+\theta)\bar S}\\[8pt]
0
\end{pmatrix}.
$$

Its augmented transition, loading, and observation matrices are
$T^+=\operatorname{diag}(T,1)$, $G^+_{\text{load}}=(G_{\text{load}}^\top,f)^\top$,
and $H^+=(H,\,0_{2\times 1})$, with innovation covariance
$\Sigma^+_\varepsilon=G^+_{\text{load}}\Sigma_\varepsilon(G^+_{\text{load}})^\top$.
Because $H^+$ puts zero weight on $\tilde c^{FI}_t$, the Kalman filter
for $\xi^+_t$ produces the same $(\xi_{t|t},K_t)$ on the first four
states and also tracks the posterior mean
$\hat c^{FI}_t\equiv\mathbb E_t^P[\tilde c^{FI}_t]$ and posterior
variance $P^+_{t|t}[5,5]$ of full-information consumption. Write the
date-$t$ revision in the target mean as
$\tau_t\equiv\hat c^{FI}_t-\hat c^{FI}_{t-1}$ (which equals
$f^\top\varepsilon_t$ on path $O$).

### 4.1 The commitment plan

Keep the liquidity leg of (SB-0), so $\mathbb E_t^P[\widehat E_{t+1}]=0$.
Under commitment, the policymaker announces and adheres to a linear
feedback rule, so date-$t$ traders internalize how date-$(t+1)$ reserves
will respond to date-$t$ shocks.

**How commitment helps date $t$.** Suppose a positive shock hits at date
$t$ (for example, an endowment rise). Because $B^{\$}_t$ cannot adjust
at date $t$, under the flat rule (SB-0) date-$t$ consumption overshoots
its full-information target $\hat c^{FI}_t$ (the CNY appreciates too
much at $t$), while from $t+1$ onward consumption sits near
$\hat c^{FI}_t$. Foreign investors' demand for CNH deposits at date $t$,
(SB-P5), depends on their expected dollar return, which includes
expected CNY appreciation $\widehat S_t-\mathbb E_t^P[\widehat S_{t+1}]$.
If the policymaker commits in advance to set consumption *below* the
permanent level at $t+1$ (a temporary CNY depreciation, financed by
buying extra dollar reserves for $t+1$), foreign investors foresee the
depreciation and hold *fewer* CNH deposits at date $t$. With $B^{\$}_t$
fixed at $t$, that smaller capital inflow pulls date-$t$ consumption
down (weakening the CNY at $t$)—by $0.98$ dollars at $t$ per dollar of
planned cut at $t+1$ at the configured values.

**Why splitting the gap lowers the quadratic loss.** Under (SB-0), the
entire date-$t$ overshoot $e$ sits in date $t$, giving a squared loss of
roughly $e^2$. Under commitment, promising a dip at $t+1$ splits the
gap roughly in half across the two dates (about $+e/2$ at $t$ and
$-e/2$ at $t+1$), cutting the squared loss roughly in half:
$(e/2)^2+\beta(-e/2)^2\approx\tfrac{1}{2}e^2$.

**Why (SB-C) has its exact algebraic form.** Date-$t$ prices depend on
the future policy path *only* through $\mathbb E_t^P[c_{T,t+1}]$, not
through $t+2,t+3,\dots$ directly. With $\beta R^{\$}=1$ and a martingale
target $\hat c^{FI}_t$, the continuation loss from $t+2$ onward is
smallest when expected consumption is flat from $t+2$ onward. Any
optimal tilt therefore moves expected consumption at $t+1$ by
$+h_t/R^{\$}$ relative to the annuity level $c^p_t$ of (SB-2) and
offsets it permanently from $t+2$ onward by $-((R^{\$}-1)/R^{\$})h_t$,
yielding (SB-C): the jump between $t+1$ and $t+2$ is
$h_t/R^{\$}+((R^{\$}-1)/R^{\$})h_t=h_t$, and the present value of the
tilt discounted to $t$ at $R^{\$}$ is zero,

$$
\frac{1}{R^{\$}}\left(\frac{h_t}{R^{\$}}\right)
-\frac{1}{R^{\$}(R^{\$}-1)}\left(\frac{R^{\$}-1}{R^{\$}}\,h_t\right)=0.
$$

Thus $c^p_t$ remains the annuity value of the position reached at date
$t$, and $h_t$ is a budget-neutral one-period departure.

**Why this is time-inconsistent.** Once date-$t$ markets close, the
reduction in the date-$t$ overshoot has already been collected. When the
policymaker then chooses reserves for $t+1$, delivering the promised
departure $h_t$ no longer affects date $t$ and only creates a gap at
$t+1$. Ex post, taking date-$t$ prices and the present value of
consumption as given (remark 1), the policymaker wants to renege and set
$h_t=0$. Without commitment, traders foresee this and do not believe the
promise, so the date-$t$ gain is lost—leading to the time-consistent
problem of Section 4.2.

**Solving for $h_t$ and the reserve rules.** With orthogonal
innovations, each date's response separates from earlier dates (a
date-$(t-1)$ tilt ends at $t$, leaving a flat baseline from $t+1$
onward). For date-$t$ surprises $(u_t,N_t,\tau_t)$—where
$N_t=u^B_t+w_Y^\top(\xi_{t|t}-T\xi_{t-1|t-1})$—let
$c^+_1\equiv\mathbb E_t^P[\tilde c_{t+1}]-\mathbb E_{t-1}^P[\tilde c_{t+1}]$
and let $c^+_2$ be the flat revision from $t+2$ onward, so
$h_t\equiv c^+_1-c^+_2$. Substituting $\hat z_t\equiv a-c^+_1$ into rows
2 and 3 of (SB-5) expresses the date-$t$ surprise $(a,\widehat E)^\top$
as an affine function of $c^+_1$:

$$
\begin{pmatrix}a\\ \widehat E\end{pmatrix}
=m_0+m_1\,c^+_1,
\qquad
m_0\equiv M_{\text{imp}}^{-1}\begin{pmatrix}u^B_t\\ \chi u^D_t\end{pmatrix},
\qquad
m_1\equiv M_{\text{imp}}^{-1}\begin{pmatrix}\Theta\\ \chi(\bar d^f/\bar c)\eta\end{pmatrix},
$$

where $M_{\text{imp}}\equiv\begin{pmatrix}1+\theta_0+\Theta & \kappa(\omega/\bar\psi+\bar R^d)\\ \chi(\bar d^f/\bar c)(1+\eta) & 1+\chi\bar Dk_E\end{pmatrix}$.
By (SB-1), the wealth revision
$W_t\equiv N_t-(1+\theta_0)a-\bar R^d\kappa\widehat E=W_0+W_1 c^+_1$
(with $W_1=-(1+\theta_0)m_{1,1}-\bar R^d\kappa m_{1,2}$) and the budget
$c^+_1+c^+_2/(R^{\$}-1)=R^{\$}W_t$ give
$c^+_2=(R^{\$}-1)(R^{\$}W_t-c^+_1)=c_{2,0}+c_{2,1}c^+_1$; imposing
$h_t=0$ recovers (SB-0), $c^+_1=c_{2,0}/(1-c_{2,1})$.

Collecting the four normalized gaps into
$q(c^+_1)\equiv\bigl((a-\tau_t)/\bar c,\,(c^+_1-\tau_t)/\bar c,\,(c^+_2-\tau_t)/\bar c,\,\widehat E\bigr)^\top=q_0+q_1 c^+_1$
with weights $d_w\equiv\bigl(1,\,\beta,\,\beta^2/(1-\beta),\,w\bigr)^\top$,
the date-$t$ contribution to (SB-L) is
$\mathcal L_t(c^+_1)=q(c^+_1)^\top\operatorname{diag}(d_w)\,q(c^+_1)$.
Setting $d\mathcal L_t/dc^+_1=0$ gives $c^+_1$ and the departure $h_t$:

$$
c^+_1=-\frac{(d_w\odot q_1)^\top q_0}{(d_w\odot q_1)^\top q_1},
\qquad
h_t=c^+_1-c^+_2
=-R^{\$}\bigl[m_{1,1}(a-\tau_t)+w\,\bar c^2\,m_{1,2}\widehat E+W_1(c^+_2-\tau_t)\bigr].
$$

The second expression is the first-order condition itself (using
$\beta R^{\$}=1$): $h_t$ leans directly against the date-$t$ consumption
gap $a-\tau_t$ (through $m_{1,1}\approx 0.98$), adjusts for the date-$t$
basis and wealth revaluation, and vanishes identically when $\bar d^f=0$
($m_1=0$, $W_1=0$). To implement (SB-C), note that traders expect
consumption to step down by $h_t$ between $t+1$ and $t+2$, which lowers
expected date-$(t+1)$ foreign deposit demand by $\Theta h_t$ dollars (or
$(\bar d^f/\bar c)\eta h_t$ CNH) by (SB-P5); the settings are therefore
(SB-3) and (SB-4) with $\tilde c^p_t$ replaced by
$\mathbb E_t^P[\tilde c_{t+1}]$, $z_t$ replaced by
$\tilde c_t-\mathbb E_t^P[\tilde c_{t+1}]$, less $\Theta h_t$ in (SB-3),
and less $\bar x(\bar d^f/\bar c)\eta\,h_t$ in (SB-4).

### 4.2 The Markov-perfect (time-consistent) policy

Now suppose the policymaker cannot commit, minimizes (SB-L) date by
date, and keeps the liquidity leg of (SB-0)
($\mathbb E_t^P[\widehat E_{t+1}]=0$).

**State variable and law of motion.** Define the gap between annuity
consumption and expected full-information consumption:

$$
G_t\equiv\tilde c^p_t-\hat c^{FI}_t.
$$

Let $u_t\equiv\mathbb E_t^P[\tilde c_{t+1}]-\hat c^{FI}_t$ be the
expected consumption gap at $t+1$ induced by the policymaker's actual
reserves chosen at the end of date $t$, and let $u^e_t$ be the gap that
date-$t$ foreign investors expected when they placed $d^f_t$. Because
$d^f_t$ is fixed in CNH at date $t$, (SB-1) holds with the revaluation
term $-\theta_0(\tilde c_{t+1}-(\hat c^{FI}_t+u^e_t))$. Multiplying
(SB-1) by $R^{\$}-1$, taking $\mathbb E_t^P[\cdot]$, and subtracting the
martingale $\hat c^{FI}_t=\mathbb E_t^P[\hat c^{FI}_{t+1}]$ yields the
expected state transition:

$$
\mathbb E_t^P[G_{t+1}]=R^{\$}G_t-(R^{\$}-1)u_t
-(R^{\$}-1)\theta_0\,(u_t-u^e_t).
\tag{SB-M1}
$$

**Bellman problem and Riccati solution.** Under any linear Markov
feedback rule $u_t=\phi G_t$, date-$(t+1)$ surprises $(a_{t+1},\widehat E_{t+1},G_{t+1}-\mathbb E_t^P[G_{t+1}])$
are linear functions of the date-$(t+1)$ innovations alone and do not
depend on $(G_t,u_t)$. The continuation loss from date $t+1$ onward is
therefore quadratic, $V(G)=P(G/\bar c)^2+\text{const}$, where the
constant captures future shock variances and is independent of $u_t$.
At the end of date $t$, taking $u^e_t$ as given, the policymaker
chooses $u_t$ to minimize

$$
\frac{\beta}{\bar c^2}\bigl[u_t^2+P\bigl(R^{\$}G_t-(R^{\$}-1)u_t-(R^{\$}-1)\theta_0(u_t-u^e_t)\bigr)^2\bigr].
$$

Differentiating with respect to $u_t$ and imposing rational expectations
$u_t=u^e_t=\phi G_t$ with decay factor $\lambda\equiv R^{\$}-(R^{\$}-1)\phi$
gives the first-order and Bellman identities:

$$
\phi=P(R^{\$}-1)(1+\theta_0)\,\lambda,
\qquad
P=\frac{\beta\phi^2}{1-\beta\lambda^2}.
\tag{SB-M2}
$$

Substituting the second identity into the first, using $\beta R^{\$}=1$,
and replacing $(R^{\$}-1)\phi$ with $R^{\$}-\lambda$ eliminates $P$ and
$\phi$ to give the Riccati quadratic for $\lambda$:

$$
\theta_0\,\lambda^2-(1+\theta_0)R^{\$}\lambda+R^{\$}=0,
\qquad
\phi=\frac{R^{\$}-\lambda}{R^{\$}-1}.
\tag{SB-M3}
$$

For $\theta_0>0$ and $R^{\$}>1$, the quadratic
$f(\lambda)=\theta_0\lambda^2-(1+\theta_0)R^{\$}\lambda+R^{\$}$
satisfies $f(0)=R^{\$}>0$, $f(1)=-\theta_0(R^{\$}-1)<0$, and
$f(\sqrt{R^{\$}})=R^{\$}(1+\theta_0)(1-\sqrt{R^{\$}})<0$. Hence it has
two real positive roots: a unique stable root $\lambda\in(0,1)$ (with
$\phi>1$ and finite $P>0$) and an unstable root $\lambda_2>\sqrt{R^{\$}}$
(for which $\beta\lambda_2^2>1$ and the discounted loss diverges). In
the limit $\theta_0\to0$, $\lambda\to1$, $\phi\to1$, and
$P\to1/(R^{\$}-1)$, recovering (SB-0).

**Expected path, surprise system, and reserve rules.** Along the unique
stable Markov-perfect equilibrium,

$$
\mathbb E_t^P[\tilde c_{t+1}]=\tilde c^p_t+(\phi-1)G_t,
\qquad
\mathbb E_t^P[G_{t+1+j}]=\lambda^{j+1}G_t,
\qquad
\mathbb E_t^P[\tilde c_{t+1+j}]-\hat c^{FI}_t=\phi\lambda^j G_t
\quad(j\geq0).
$$

Expected consumption decays geometrically toward $\hat c^{FI}_t$, with
one-period step
$h^{\text{MPE}}_t\equiv\mathbb E_t^P[\tilde c_{t+1}-\tilde c_{t+2}]=\phi(1-\lambda)G_t$.
Write $\hat z_t\equiv a_t-(\mathbb E_t^P[\tilde c_{t+1}]-\mathbb E_{t-1}^P[\tilde c_{t+1}])$
for the date-$t$ surprise in $\tilde c_t-\mathbb E_t^P[\tilde c_{t+1}]$.
Taking surprises of $\mathbb E_t^P[\tilde c_{t+1}]=\phi\tilde c^p_t-(\phi-1)\hat c^{FI}_t$
and substituting (SB-1) gives the MPE surprise system
$M_{\text{MPE}}(a_t,\hat z_t,\widehat E_t)^\top
=(-\phi(R^{\$}-1)N_t+(\phi-1)\tau_t,\,u^B_t,\,\chi u^D_t)^\top$,
where rows (ii) and (iii) of (SB-5) are unchanged and row (i) becomes

$$
\hat z_t=\bigl[1+\phi(R^{\$}-1)(1+\theta_0)\bigr]a_t
-\phi(R^{\$}-1)N_t
+\phi(R^{\$}-1)\bar R^d\kappa\,\widehat E_t
+(\phi-1)\tau_t.
\tag{SB-M4}
$$

The state surprise is
$\varepsilon^G_t\equiv G_t-\mathbb E_{t-1}^P[G_t]=(R^{\$}-1)[N_t-(1+\theta_0)a_t-\bar R^d\kappa\widehat E_t]-\tau_t$.
The reserve rules are (SB-3) and (SB-4) with $\tilde c^p_t$ replaced by
$\mathbb E_t^P[\tilde c_{t+1}]$, $z_t$ replaced by
$\tilde c_t-\mathbb E_t^P[\tilde c_{t+1}]$, less $\Theta h^{\text{MPE}}_t$
in dollar reserves and less $\bar x(\bar d^f/\bar c)\eta\,h^{\text{MPE}}_t$
in CNH reserves.

**Economic intuition.** Five properties follow from (SB-M1)–(SB-M4):

1. *Barro–Gordon bias ($\phi>1$).* Whenever $G_t>0$, the policymaker is
   tempted to surprise foreign holders with a stronger CNY to transfer
   $\theta_0$ per dollar abroad and pull future consumption down. In
   equilibrium traders foresee this, so no surprise occurs and no
   revaluation transfer is collected; instead, planned consumption at
   $t+1$ overshoots $\tilde c^p_t$ by $(\phi-1)G_t$ until the marginal
   cost of the larger date-$(t+1)$ gap balances the perceived
   revaluation incentive.
2. *Asset run-down ($\lambda<1$).* Because expected consumption
   overshoots $\tilde c^p_t$ when $G_t>0$ (and undershoots when
   $G_t<0$), the country spends down or builds up net foreign assets,
   making $G_t$ mean-reverting rather than a random walk.
3. *Higher continuation loss coefficient.* For a given $G_t\neq0$, the
   deterministic continuation loss coefficient $P=\beta\phi^2/(1-\beta\lambda^2)$
   exceeds the (SB-0) value $1/(R^{\$}-1)$: at the configured values,
   $P=66.34$ versus $50.00$, roughly one-third higher.
4. *Contrast with Section 2.3 of the full-information draft.* Under
   household welfare maximization, the revaluation temptation is
   unbounded and no optimum exists. Under the quadratic loss (SB-L),
   the quadratic penalty on date-$(t+1)$ gaps bounds the temptation, so
   a unique stable linear equilibrium exists.
5. *Independence of $w$.* With $\mathbb E_t^P[\widehat E_{t+1}]=0$ kept
   fixed, the basis weight $w$ drops out of the discretionary
   first-order condition because $\widehat E_t$ is sunk at the end of
   date $t$ and the variance of $\widehat E_{t+1}$ does not depend on
   $u_t$.

### 4.3 Expected discounted loss, verification, and admissible inputs

Starting from a known steady state ($\xi^+_{-1}=0$, $P^+_{-1|-1}=0$),
the finite-horizon expected discounted loss (SB-L) over $T_{\text{loss}}$
dates separates cleanly in two steps. First, at every date $t$, split
the consumption gap into the gap from the posterior target mean and the
estimation error:
$\tilde c_t-\tilde c^{FI}_t=(\tilde c_t-\hat c^{FI}_t)+(\hat c^{FI}_t-\tilde c^{FI}_t)$.
Because $\tilde c_t$ is measurable with respect to $\mathcal I_t^P$, the
two terms are orthogonal; the second term has variance $P^+_{t|t}[5,5]$
(the posterior variance of $\tilde c^{FI}_t$ from the Kalman filter on
path $P$, and zero on path $O$), which no policy can alter. Second,
because surprises arriving at different dates $s$ are orthogonal in the
linear system, the policy-dependent loss
$\mathbb E\sum_{t=0}^{T_{\text{loss}}-1}\beta^t\bigl[((\tilde c_t-\hat c^{FI}_t)/\bar c)^2+w\widehat E_t^2\bigr]$
equals the sum across arrival dates $s$ of each date-$s$ surprise's
impact loss $\ell^{\text{imp}}_s$ and continuation loss
$\ell^{\text{cont}}_s$:

$$
\mathcal L_{T_{\text{loss}}}
=\sum_{s=0}^{T_{\text{loss}}-1}\beta^s\bigl(\ell^{\text{imp}}_s+\ell^{\text{cont}}_s\bigr)
+\sum_{s=0}^{T_{\text{loss}}-1}\beta^s\,\frac{P^+_{s|s}[5,5]}{\bar c^2}.
\tag{SB-E}
$$

To evaluate $\ell^{\text{imp}}_s$ and $\ell^{\text{cont}}_s$, let
$\nu_s$ denote the date-$s$ surprise vector (with mean zero and
covariance $V_s$) and $R_s$ the matrix mapping $\nu_s$ to the belief
revision $\xi^+_{s|s}-T^+\xi^+_{s-1|s-1}=R_s\nu_s$:

- On path $O$, $\nu_s=\varepsilon_s$ (the three structural innovations),
  $(R_s,V_s)=(G^+_{\text{load}},\Sigma_\varepsilon)$, and
  $P^+_{s|s}[5,5]=0$.
- On path $P$, $\nu_s=u_s$ (the two Kalman signal innovations of
  Section 2.3), $R_s=K^+_s$ (the augmented Kalman gain),
  $V_s=H^+P^+_{s|s-1}(H^+)^\top$, and $P^+_{s|s}[5,5]$ comes from the
  Kalman covariance recursion.

The two terms inside (SB-E) are defined from the date-$s$ policy plan's
linear response to $\nu_s$ as follows:

- **Impact loss at date $s$:**

  $$
  \ell^{\text{imp}}_s
  =\mathbb E\left[\left(\frac{a_s-\tau_s}{\bar c}\right)^2
  +w\,\widehat E_s^{\,2}\right],
  $$

  where $a_s\equiv\tilde c_s-\mathbb E_{s-1}^P[\tilde c_s]$ is the
  date-$s$ consumption surprise (unexpected jump in tradable
  consumption), $\tau_s\equiv\hat c^{FI}_s-\hat c^{FI}_{s-1}$ is the
  date-$s$ revision in the expected full-information consumption target
  (so $(a_s-\tau_s)/\bar c$ is the impact consumption-gap surprise as a
  share of steady-state consumption $\bar c$), and
  $\widehat E_s\equiv E_s-1$ is the date-$s$ basis deviation from parity
  (since $\mathbb E_{s-1}^P[\widehat E_s]=0$ under the liquidity leg,
  $\widehat E_s$ is purely a date-$s$ surprise, and $w\,\widehat E_s^{\,2}$
  is its weighted squared penalty in (SB-L)).
- **Continuation loss from date $s+1$ onward** (with
  $r\equiv T_{\text{loss}}-1-s$ dates remaining after $s$; note that
  $\mathbb E_s^P[\widehat E_{s+k}]=0$ for all $k\geq1$, so only expected
  consumption gaps enter $\ell^{\text{cont}}_s$):
  - *For (SB-0) and (SB-C):* let
    $c^+_{1,s}\equiv\mathbb E_s^P[\tilde c_{s+1}]-\mathbb E_{s-1}^P[\tilde c_{s+1}]$
    and
    $c^+_{2,s}\equiv\mathbb E_s^P[\tilde c_{s+k}]-\mathbb E_{s-1}^P[\tilde c_{s+k}]$
    ($k\geq2$) be the date-$s$ revisions to planned consumption at
    $s+1$ and from $s+2$ onward (Section 4.1; $c^+_{1,s}=c^+_{2,s}$
    under (SB-0)). Discounting the squared normalized gaps
    $(c^+_{1,s}-\tau_s)/\bar c$ at date $s+1$ and
    $(c^+_{2,s}-\tau_s)/\bar c$ over dates $s+2,\dots,T_{\text{loss}}-1$
    gives

    $$
    \ell^{\text{cont}}_s
    =\mathbf 1_{r\geq1}\,\beta\,\mathbb E\!\left[\left(\frac{c^+_{1,s}-\tau_s}{\bar c}\right)^2\right]
    +\mathbf 1_{r\geq2}\,\beta^2\,\frac{1-\beta^{r-1}}{1-\beta}\,
    \mathbb E\!\left[\left(\frac{c^+_{2,s}-\tau_s}{\bar c}\right)^2\right].
    $$

  - *For MPE:* let $\varepsilon^G_s\equiv G_s-\mathbb E_{s-1}^P[G_s]$ be
    the date-$s$ innovation to the annuity-consumption gap
    $G_s=\tilde c^p_s-\hat c^{FI}_s$ (Section 4.2). By (SB-M1), this
    innovation shifts the expected normalized consumption gap at date
    $s+k$ ($k\geq1$) by $\phi\lambda^{k-1}\varepsilon^G_s/\bar c$.
    Summing $\sum_{k=1}^r\beta^k(\phi\lambda^{k-1})^2
    =\frac{\beta\phi^2}{1-\beta\lambda^2}\bigl(1-(\beta\lambda^2)^r\bigr)
    =P\bigl(1-(\beta\lambda^2)^r\bigr)$ yields

    $$
    \ell^{\text{cont}}_s
    =\mathbf 1_{r\geq1}\,P\bigl(1-(\beta\lambda^2)^r\bigr)\,
    \mathbb E\!\left[\left(\frac{\varepsilon^G_s}{\bar c}\right)^2\right].
    $$

*Matrix evaluation.* Because each policy plan is linear in the belief
revision $R_s\nu_s$, evaluating the date-$s$ policy plan on each column
of $R_s$ constructs the matrix $M_s$ mapping $\nu_s$ to the scalar gaps
above (namely $\bigl((a_s-\tau_s)/\bar c,\,(c^+_{1,s}-\tau_s)/\bar c,\,(c^+_{2,s}-\tau_s)/\bar c,\,\widehat E_s\bigr)^\top$
for (SB-0)/(SB-C), and $\bigl((a_s-\tau_s)/\bar c,\,\varepsilon^G_s/\bar c,\,\widehat E_s\bigr)^\top$
for MPE). The required second moment of entry $i$ is then the diagonal
element $(M_s V_s M_s^\top)_{ii}$.

**Verification conditions.** Every numerical run checks four conditions
against explicit tolerances and stops with `CheckFailed` (writing no
output files) if any check fails:

1. *Market clearing.* Over $T_{\text{path}}$ simulated dates, for each
   information set $I\in\{\text{prices},\text{oracle}\}$ and each policy
   $\pi\in\{\text{SB-0},\text{SB-C},\text{MPE}\}$, solve the linearized
   conditions (SB-P1)–(SB-P7) (specifically (SB-P6) and (SB-P7)) and the
   policy's planned-consumption equation at date $t$ for
   $(\tilde c_t,\widehat E_t,\mathbb E_t^P[\tilde c_{t+1}])$, and solve
   expected (SB-P6), (SB-P7), and the policy rule at date $t+1$ with
   $\mathbb E_t^P[\widehat E_{t+1}]=0$ for
   $(\tilde B_{t+1},\tilde M_{t+1},\mathbb E_t^P[\tilde c_{t+2}])$.
   Every gap against the closed-form surprise plan, state law of motion,
   and reserve rules must be at most $\varepsilon_{\text{gap}}$.
2. *Time consistency.* After $T_{\text{rand}}$ random dates followed by
   $T_{\text{quiet}}$ zero-shock dates, inject an unannounced deviation
   $\pm\delta_{\text{dev}}$ in planned consumption at date
   $t_{\text{dev}}=T_{\text{rand}}-1$ (evaluating expected continuation
   on path $P$ by setting the true state and lagged noise at
   $t_{\text{dev}}$ equal to the posterior mean). For (SB-0), the
   present-value change must match $-\theta_0$ within $10^{-9}$ and the
   first derivative of the continuation loss must match
   $-2\beta\theta_0(G_{t_{\text{dev}}}/\bar c)/\bar c$ within
   $\varepsilon_{\text{tc}}$. For MPE, the first derivative must be at
   most $\varepsilon_{\text{tc}}$, the second derivative must match
   $2\beta\bigl[1+P((R^{\$}-1)(1+\theta_0))^2\bigr]/\bar c^2$ within a
   relative tolerance of $10^{-6}$, and the baseline continuation loss
   must match $P(G_{t_{\text{dev}}}/\bar c)^2$ within
   $\varepsilon_{\text{tc}}$.
3. *Monte Carlo loss.* Over $N_{\text{MC}}$ paths of $T_{\text{MC}}$
   dates on common draws, simulated discounted losses against both
   $\tilde c^{FI}_t$ and $\hat c^{FI}_t$ must agree with (SB-E) within
   $z_{\text{MC}}$ standard errors.
4. *First-date gain.* Row 2 of $K_0$ must match (SB-7) within
   $\varepsilon_{\text{gap}}$.

**Admissible input ranges.** Model parameters and the steady state
satisfy the ranges of Section 5 of the full-information draft plus
$|\beta R^{\$}-1|\leq\varepsilon_{\beta R}$. Each persistence case has
$0\leq\rho_y,\rho_n,\rho_\mu<1$; relative innovation standard deviations
satisfy $\sigma^{\text{rel}}_y,\sigma^{\text{rel}}_n,\sigma^{\text{rel}}_\mu>0$;
basis weights satisfy $w\geq0$; horizons satisfy
$T_{\text{path}},T_{\text{loss}},T_{\text{MC}}\geq1$,
$N_{\text{MC}},T_{\text{rand}},T_{\text{imp}}\geq2$,
$T_{\text{quiet}},T_{\text{lr}}\geq10$; tolerances and step sizes satisfy
$\varepsilon_{\text{gap}},\varepsilon_{\text{tc}},\varepsilon_{\beta R},z_{\text{MC}},\delta_{\text{dev}}>0$;
seeds are integers (no sign restriction); and every sign-scan point
satisfies $0\leq\rho_y,\rho_n,\rho_\mu<1$ and positive scale ratios.

## 5. Comparison with full information and simple feedback rules

### 5.1 With full information

If the settings could respond within the date and the shocks were known,
then $z_t=0$ and $\widehat E_t=0$. The first line of (SB-5) is then
$a_t=(R^{\$}-1)N_t/\bigl(R^{\$}(1+\theta)\bigr)$. For an endowment
innovation $N_t=R^{\$}\varepsilon^y_t/(R^{\$}-\rho_y)$, and for a noise
innovation
$N_t=R^{\$}\bar\psi\,\varepsilon^n_t/\bigl((R^{\$}-\rho_n)\bar S\bigr)$.
This is (FI-19) to first order.

Under the delay, $z_t$ and $\widehat E_t$ are not zero at the date of an
innovation, even for the oracle. Reserves cannot absorb the flow at that
date. Consumption, foreign deposits, and the basis absorb it.

### 5.2 With simple feedback rules

A natural comparison is against memoryless feedback rules that set
date-$(t+1)$ instruments directly from date-$t$ observables rather than
from the full filtered state:

- *Static liquidity rule:* $M_{t+1}=\bar xD_t$ (matching the last
  observed deposit stock rather than forecast deposits) with
  $\lambda_{t+1}=\Lambda(\mathbb E_t^P[x_{t+1}])$ adjusted to keep
  $\mathbb E_t^P[E_{t+1}]=1$, where $\Lambda(x)$ is the parity scale
  solving $-\phi_x(x,\Lambda(x))=1-\beta$.
- *Memoryless linear FX rule:*
  $\Delta B^{\$}_{t+1}\equiv B^{\$}_{t+1}-B^{\$}_t=-\alpha_B\widehat S_t+\alpha_{BE}\widehat E_t$,
  leaning against exchange-rate appreciation ($\alpha_B>0$) and
  purchasing more dollars when the basis is at a premium
  ($\alpha_{BE}>0$).

**Liquidity leg.** Both the static liquidity rule and (SB-4) deliver
$\mathbb E_t^P[E_{t+1}]=1$, but they differ in the expected reserve
ratio and the expected wedge. Under the static rule
$\mathbb E_t^P[\tilde x_{t+1}]
=\bar x\bigl(\tilde D_t-\mathbb E_t^P[\tilde D_{t+1}]\bigr)/\bar D$,
and the expected wedge moves by $\zeta$ times that amount, where
$\zeta=\left.\frac{d}{dx}\psi(x,\Lambda(x))\right|_{x=\bar x}$ is
given in Section 2.2 (at the configured values under option B,
$\zeta=0.0164$ and $\bar\psi=0.0057$). Under (SB-4) the reserve ratio
and the wedge stay at their full-information values $(\bar x,\bar\psi)$
in expectation, and the forecast uses both prices through the filter.

**Foreign exchange leg at the first date.** Start from the steady state
(where $\tilde B_0=0$, so $\Delta B^{\$}_1=\tilde B_1$). The posterior
means at date 0 are linear in $u_0$, and by (SB-5) (or Section 4.1 /
(SB-M4)) so are the two prices. When that map is invertible, evaluating
date-0 responses to two unit-signal shocks
$\varepsilon^{(1)}=(0,0,\bar\psi)^\top$ (moving $u^D_0=1,u^B_0=0$) and
$\varepsilon^{(2)}=(1,0,0)^\top$ (moving $u^D_0=0,u^B_0=1$) gives the
date-1 settings and expected exchange rate as linear functions of the
two date-0 prices:

$$
\tilde B_1=b_S\,\widehat S_0+b_E\,\widehat E_0,\qquad
\tilde M_1=m_S\,\widehat S_0+m_E\,\widehat E_0,\qquad
\mathbb E_0^P\widehat S_1=e_S\,\widehat S_0+e_E\,\widehat E_0.
\tag{SB-6}
$$

The first equation has the form of the memoryless linear FX rule with
$\alpha_B=-b_S$ and $\alpha_{BE}=b_E$. At date 0 alone, that linear
rule coincides with the second-best setting if its coefficients are set
to (SB-6). The coefficients depend on the shock variances through the
Kalman gain. For the noise innovation,

$$
\varepsilon^n_{0|0}=\frac{\sigma_n^2}{\Delta}
\left[\sigma_y^2\,u^D_0
+\frac{\sigma_\mu^2}{\bar\psi^2\bar S}\,u^B_0\right],
\qquad
\Delta\equiv\frac{\sigma_\mu^2\sigma_y^2}{\bar\psi^2}
+\frac{\sigma_\mu^2\sigma_n^2}{\bar\psi^2\bar S^2}
+\sigma_n^2\sigma_y^2.
\tag{SB-7}
$$

**Foreign exchange leg at later dates.** For $t\geq1$, (SB-3) differs
from any memoryless linear price rule in two ways that no choice of
$(\alpha_B,\alpha_{BE})$ removes:

- **It responds to surprises, not to price levels.** The same price pair
  calls for different settings at different dates, because the forecast
  of the signals and the Kalman gain $K_t$ depend on the history.
- **It feeds back on the net-asset stock.** Target consumption (SB-2) is
  computed from observed net assets $\tilde A^k_t$, whereas a memoryless
  price rule has no stock term.

**Persistence of inference errors.** Under a memoryless purchase rule
$\Delta B^{\$}_{t+1}=-\alpha_B\widehat S_t+\alpha_{BE}\widehat E_t$, no
stock-gap feedback reverses a mistaken purchase: if calibrated to the
first-date coefficients (SB-6), it makes the same date-1 reserve mistake
$q^B_1\equiv\tilde B^P_1-\tilde B^O_1$ as (SB-3), and under the
unreversed-mistake benchmark that gap $q^B_1$ remains in the reserve
stock permanently. (The memoryless rule is not simulated dynamically for
$t\geq1$ below, where responding to the exchange-rate level $\widehat S_t$
would alter expectations and require solving a separate
rational-expectations equilibrium.) Under (SB-3), by contrast,
subsequent prices update the posterior and unwind most of the mistake,
leaving a much smaller permanent reserve gap
$q^B_\infty\equiv\tilde B^P_\infty-\tilde B^O_\infty$. By (SB-1),
$q^B_\infty$ is the difference between paths $P$ and $O$ in consumption
and foreign-deposit revaluation, accumulated with interest over the
dates at which the posterior was wrong; long-run consumption under $P$
exceeds that under $O$ by $(R^{\$}-1)q^B_\infty$. Section 7.2 tabulates $q^B_1$ against $q^B_\infty$ (as percentages of
steady-state dollar reserves $\bar B^{\$}=2.589$) for both persistence
cases: after a 1 percent household deposit innovation,
$q^B_1/\bar B^{\$}=-0.0173\%$ shrinks to
$q^B_\infty/\bar B^{\$}=+0.00024\%$ ($-1.4$ percent of $q^B_1$) in the
transitory case, and $q^B_1/\bar B^{\$}=-0.0108\%$ shrinks to
$q^B_\infty/\bar B^{\$}=+0.00300\%$ ($-27.9$ percent of $q^B_1$) in the
persistent case.

**Linearity of expected exchange-rate changes.** To first order, the
expected next-period exchange rate is linear in the two prices, as in
the third equation of (SB-6). The basis enters $\mathbb E_0^P\widehat S_1$
through its linear main effect $e_E$, while any cross-term
$\widehat S_0\widehat E_0$ is second order and vanishes in the
first-order approximation.

## 6. Algorithm

Algorithms 1 to 5 state the computation of Sections 2 to 5 as
pseudocode. Algorithm 1 gives the orchestration function and the first
two wrappers (`ValidateInputs` and `BuildSystemsAndMPE`). Algorithms 2
and 3 give the remaining wrappers (`SimulateAndCheckPaths`,
`CheckTimeConsistency`, `ComputeExpectedLosses`,
`ComputeImpulsesAndRules`, `ComputeSignScan`, and `SaveResults`).
Algorithms 4 and 5 give the shared helpers (`BuildFirstOrderSystem`,
`FilterStep`, `SolvePolicyPlan`, `FirstOrderConditions`,
`RunPolicyPath`, `FirstDateRule`, and `StopUnless`). `Validate` and
`ComputeSteadyState` are those of the full-information draft. Every
failed check calls `StopUnless`, which raises `CheckFailed` and writes
no output files.

```{=latex}
\begin{algorithm}[H]
\caption{Second-best policy: orchestration, validation, and Riccati solve}
\begin{algorithmic}[1]
\Require config files \texttt{parameters.yaml}, \texttt{initial-conditions.yaml}, \texttt{exogenous-path.yaml}, \texttt{steady-state.yaml}, \texttt{second-best.yaml}
\Ensure saved tables (\texttt{losses.csv}, \texttt{impulses.csv}, \texttt{first\_date\_rules.csv}, \texttt{sign\_scan.csv}) and \texttt{run\_record.json}
\Function{SecondBestPolicy}{config files}
  \State $\text{params},\text{cont},\text{steady},\text{settings} \gets$ \Call{ValidateInputs}{config files}
  \State $\text{systems},\text{mpes},\text{riccati} \gets$ \Call{BuildSystemsAndMPE}{$\text{params},\text{cont},\text{steady},\text{settings}$}
  \State $\text{pathChecks} \gets$ \Call{SimulateAndCheckPaths}{$\text{systems},\text{mpes},\text{settings}$}
  \State $\text{tcChecks} \gets$ \Call{CheckTimeConsistency}{$\text{systems},\text{mpes},\text{settings}$}
  \State $\text{losses},\text{mcChecks} \gets$ \Call{ComputeExpectedLosses}{$\text{systems},\text{mpes},\text{settings}$}
  \State $\text{imp},\text{rules},\text{lr},\text{sb7} \gets$ \Call{ComputeImpulsesAndRules}{$\text{systems},\text{mpes},\text{settings}$}
  \State $\text{scan},\text{scanSum} \gets$ \Call{ComputeSignScan}{$\text{params},\text{cont},\text{steady},\text{settings}$}
  \State $\text{allOut} \gets (\text{riccati},\text{pathChecks},\text{tcChecks},\text{losses},\text{mcChecks},\text{imp},\text{rules},\text{lr},\text{sb7},\text{scan},\text{scanSum})$
  \State \Return \Call{SaveResults}{$\text{allOut},\text{settings},\text{config files}$}
\EndFunction
\Function{ValidateInputs}{config files}
  \State $\text{params},\text{cont} \gets$ \Call{Validate}{parameters, initial conditions, exogenous path}
  \State read $\bar S$ from \texttt{steady-state.yaml}; \Call{StopUnless}{$\bar S>0$}
  \State $\text{steady} \gets$ \Call{ComputeSteadyState}{$\bar S,\bar x,\bar y_T,\bar\mu,\text{params}$}
  \State read $\text{settings}$ from \texttt{second-best.yaml}
  \State \Call{StopUnless}{$\varepsilon_{\text{gap}},\varepsilon_{\text{tc}},\varepsilon_{\beta R}>0$ and $|\beta R^{\$}-1|\leq\varepsilon_{\beta R}$}
  \State \Call{StopUnless}{each case has $0\leq\rho_y,\rho_n,\rho_\mu<1$; $\sigma^{\text{rel}}_y,\sigma^{\text{rel}}_n,\sigma^{\text{rel}}_\mu>0$}
  \State \Call{StopUnless}{each $w\geq0$, $w_{\text{rep}}\geq0$, $z_{\text{MC}}>0$, $\delta_{\text{dev}}>0$}
  \State \Call{StopUnless}{$T_{\text{path}},T_{\text{loss}},T_{\text{MC}}\geq1$; $N_{\text{MC}},T_{\text{rand}},T_{\text{imp}}\geq2$; $T_{\text{quiet}},T_{\text{lr}}\geq10$}
  \State \Call{StopUnless}{sign-scan grid has $0\leq\rho_y,\rho_n,\rho_\mu<1$ and positive scale ratios}
  \State \Return $\text{params},\text{cont},\text{steady},\text{settings}$
\EndFunction
\Function{BuildSystemsAndMPE}{$\text{params},\text{cont},\text{steady},\text{settings}$}
  \For{each case $c$ in $\text{settings.persistence\_cases}$}
    \State $\text{sys}_c \gets$ \Call{BuildFirstOrderSystem}{$\text{params},\text{cont},\text{steady},c,\text{settings.relative\_sd}$}
    \If{$\theta_0=0$}
      \State $\lambda\gets 1$, $\lambda_2\gets\infty$, $\phi\gets 1$, $P\gets 1/(R^{\$}-1)$
    \Else
      \State $\Delta_{\text{ric}}\gets ((1+\theta_0)R^{\$})^2-4\theta_0 R^{\$}$; \Call{StopUnless}{$\Delta_{\text{ric}}>0$}
      \State $\lambda\gets ((1+\theta_0)R^{\$}-\sqrt{\Delta_{\text{ric}}})/(2\theta_0)$
      \State $\lambda_2\gets ((1+\theta_0)R^{\$}+\sqrt{\Delta_{\text{ric}}})/(2\theta_0)$
      \State \Call{StopUnless}{$0<\lambda<1<\sqrt{R^{\$}}<\lambda_2$} \Comment{(SB-M3)}
      \State $\phi\gets (R^{\$}-\lambda)/(R^{\$}-1)$; $P\gets \beta\phi^2/(1-\beta\lambda^2)$
      \State $r_{\text{foc}}\gets \phi-P(R^{\$}-1)(1+\theta_0)\lambda$; $r_{\text{bell}}\gets P-\beta(\phi^2+\lambda^2 P)$
      \State \Call{StopUnless}{$\max(|r_{\text{foc}}|,|r_{\text{bell}}|)\leq\varepsilon_{\text{gap}}$} \Comment{(SB-M2)}
    \EndIf
    \State $M_{\text{MPE}}\gets M_{\text{SB}}$
    \State $M_{\text{MPE}}[1,:]\gets (-(1+\phi(R^{\$}-1)(1+\theta_0)),\,1,\,-\phi(R^{\$}-1)\bar R^d\kappa)$ \Comment{(SB-M4)}
    \State store $\text{mpe}_c\gets(\lambda,\lambda_2,\phi,P,M_{\text{MPE}})$ and record $\text{riccati}_c$
  \EndFor
  \State \Return $\{\text{sys}_c\},\{\text{mpe}_c\},\{\text{riccati}_c\}$
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Path verification and time-consistency checks}
\begin{algorithmic}[1]
\Function{SimulateAndCheckPaths}{$\text{systems},\text{mpes},\text{settings}$}
  \For{each $(\text{sys},\text{mpe})$ in $(\text{systems},\text{mpes})$}
    \State draw $\varepsilon_{0:T_{\text{path}}-1}\sim\mathcal N(0,\Sigma_\varepsilon)$ from local RNG with seed $s_{\text{path}}$
    \For{each $I\in\{\text{prices},\text{oracle}\}$ and $\pi\in\{\text{SB-0},\text{SB-C},\text{MPE}\}$}
      \State $\text{rec}\gets$ \Call{RunPolicyPath}{$\text{sys},\text{mpe},\varepsilon,I,\pi,w_{\text{path}},\varnothing,\varnothing$}
      \State $\text{maxGap}\gets\max_{t,\text{var}}|\text{rec}_t.\text{gaps}[\text{var}]|$
      \State \Call{StopUnless}{$\text{maxGap}\leq\varepsilon_{\text{gap}}$}; record check summary
    \EndFor
  \EndFor
  \State \Return $\text{pathChecks}$
\EndFunction
\Function{CheckTimeConsistency}{$\text{systems},\text{mpes},\text{settings}$}
  \State $t_{\text{dev}}\gets T_{\text{rand}}-1$
  \For{each $(\text{sys},\text{mpe})$ in $(\text{systems},\text{mpes})$}
    \State draw $\varepsilon_{0:T_{\text{rand}}-1}\sim\mathcal N(0,\Sigma_\varepsilon)$ (seed $s_{\text{tc}}$); pad with $T_{\text{quiet}}$ zeros
    \For{each $\pi\in\{\text{SB-0},\text{MPE}\}$ and $I\in\{\text{oracle},\text{prices}\}$}
      \For{each $\delta\in\{-\delta_{\text{dev}},0,+\delta_{\text{dev}}\}$}
        \State $\text{dev}\gets\varnothing$ if $\delta=0$ else $(t_{\text{dev}},\delta)$
        \State $\text{path}_\delta\gets$ \Call{RunPolicyPath}{$\text{sys},\text{mpe},\varepsilon,I,\pi,0,\text{dev},\varnothing$}
      \EndFor
      \State $\Delta c_{0:8}\gets(\text{path}_{+\delta_{\text{dev}}}.\tilde c_{t_{\text{dev}}+1:t_{\text{dev}}+9}-\text{path}_{-\delta_{\text{dev}}}.\tilde c_{t_{\text{dev}}+1:t_{\text{dev}}+9})/(2\delta_{\text{dev}})$
      \If{$\pi=\text{SB-0}$}
        \State $\text{pv}\gets \Delta c_0+\Delta c_1/(R^{\$}-1)$; \Call{StopUnless}{$|\text{pv}+\theta_0|\leq 10^{-9}$}
        \State $\Delta c^{\text{ref}}\gets(1,\,-(R^{\$}-1)(1+\theta_0)\,\mathbf 1_8)$
      \Else
        \State $\Delta c^{\text{ref}}\gets(1,\,-\phi(R^{\$}-1)(1+\theta_0)\lambda^{0:7})$
      \EndIf
      \State \Call{StopUnless}{$\|\Delta c-\Delta c^{\text{ref}}\|_\infty\leq\varepsilon_{\text{gap}}$}
      \For{each $\delta\in\{-\delta_{\text{dev}},0,+\delta_{\text{dev}}\}$}
        \If{$I=\text{oracle}$}
          \State $\text{cont}_\delta\gets \text{path}_\delta[t_{\text{dev}}+1:t_{\text{dev}}+T_{\text{quiet}}]$
        \Else
          \State copy $\text{snap}$ from $\text{path}_\delta[t_{\text{dev}}]$; set $\xi^+=\xi^+_{t_{\text{dev}}|t_{\text{dev}}}$, $n_{\text{prev}}=\tilde n_{t_{\text{dev}}|t_{\text{dev}}}$, $P^+=0$
          \State $\text{cont}_\delta\gets$ \Call{RunPolicyPath}{$\text{sys},\text{mpe},0_{T_{\text{quiet}}\times 3},\text{oracle},\pi,0,\varnothing,\text{snap}$}
        \EndIf
        \State $L_\delta\gets\sum_{j=0}^{T_{\text{quiet}}-1}\beta^{j+1}\bigl((\text{cont}_{\delta,j}.\tilde c-\hat c^{FI}_{t_{\text{dev}}})/\bar c\bigr)^2$
      \EndFor
      \State $L'\gets(L_{+\delta_{\text{dev}}}-L_{-\delta_{\text{dev}}})/(2\delta_{\text{dev}})$
      \State $L''\gets(L_{+\delta_{\text{dev}}}-2L_0+L_{-\delta_{\text{dev}}})/\delta_{\text{dev}}^2$
      \If{$\pi=\text{SB-0}$}
        \State $L'_{\text{ref}}\gets -2\beta\theta_0(G_{t_{\text{dev}}}/\bar c)/\bar c$
        \State \Call{StopUnless}{$|L'-L'_{\text{ref}}|\leq\varepsilon_{\text{tc}}\max(1,|L'_{\text{ref}}|)$}
      \Else
        \State $L''_{\text{ref}}\gets 2\beta[1+P((R^{\$}-1)(1+\theta_0))^2]/\bar c^2$
        \State \Call{StopUnless}{$|L'|\leq\varepsilon_{\text{tc}}$ and $|L''-L''_{\text{ref}}|\leq 10^{-6}L''_{\text{ref}}$}
        \State \Call{StopUnless}{$|L_0-P(G_{t_{\text{dev}}}/\bar c)^2|\leq\varepsilon_{\text{tc}}$}
      \EndIf
    \EndFor
  \EndFor
  \State \Return $\text{tcChecks}$
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Expected losses, impulse responses, sign scan, and saving}
\begin{algorithmic}[1]
\Function{ComputeExpectedLosses}{$\text{systems},\text{mpes},\text{settings}$}
  \For{each $(\text{sys},\text{mpe})$ in $(\text{systems},\text{mpes})$}
    \For{each $w\in\text{basis\_weights}$, $I\in\{\text{oracle},\text{prices}\}$, $\pi\in\{\text{SB-0},\text{SB-C},\text{MPE}\}$}
      \State $P^+\gets 0_{5\times 5}$; $\ell^{\text{imp}}\gets 0$; $\ell^{\text{cont}}\gets 0$; $\ell^{\text{est}}\gets 0$
      \For{$s=0$ to $T_{\text{loss}}-1$}
        \If{$I=\text{oracle}$}
          \State $R_s\gets G^+_{\text{load}}$; $V_s\gets\Sigma_\varepsilon$; $v^{\text{est}}_s\gets 0$
        \Else
          \State $P^+_{\text{pred}}\gets T^+P^+(T^+)^\top+\Sigma^+_\varepsilon$
          \State $(\_,\,P^+,\_,\,K^+_s)\gets$ \Call{FilterStep}{$\text{sys}^+,0,P^+,0$}
          \State $R_s\gets K^+_s$; $V_s\gets H^+P^+_{\text{pred}}(H^+)^\top$; $v^{\text{est}}_s\gets P^+[5,5]$
        \EndIf
        \State build $Q_s$ via \Call{SolvePolicyPlan}{$\text{sys},\text{mpe},H^+r,w_Y^\top r_{1:4},r_5,\pi,w$} for columns $r$ of $R_s$
        \State accumulate $\beta^s$ terms of (SB-E) into $\ell^{\text{imp}},\ell^{\text{cont}},\ell^{\text{est}}$ from $\operatorname{diag}(Q_sV_sQ_s^\top)$ and $v^{\text{est}}_s/\bar c^2$
      \EndFor
      \State record loss row and ratio $(\ell^{\text{imp}}+\ell^{\text{cont}})/\ell_{\text{SB-0}}$
    \EndFor
    \For{each $I\in\{\text{oracle},\text{prices}\}$}
      \State seed local RNG with $s_{\text{MC}}$; run $N_{\text{MC}}$ paths of $T_{\text{MC}}$ dates via \Call{RunPolicyPath}{} for each $\pi$
      \State compute sample means and SEs of discounted loss against $\tilde c^{FI}$ and $\hat c^{FI}$ at $w_{\text{MC}}$
      \State \Call{StopUnless}{every $|\text{mean}-\text{exact}_{T_{\text{MC}}}|\leq z_{\text{MC}}\cdot\text{SE}$}
    \EndFor
  \EndFor
  \State \Return $\text{losses},\text{mcChecks}$
\EndFunction
\Function{ComputeImpulsesAndRules}{$\text{systems},\text{mpes},\text{settings}$}
  \For{each $(\text{sys},\text{mpe})$ in $(\text{systems},\text{mpes})$}
    \State $(\_,\_,\_,K^+_0)\gets$ \Call{FilterStep}{$\text{sys}^+,0,0_{5\times 5},0$}
    \State compare row 2 of $K^+_0$ with (SB-7); \Call{StopUnless}{$\text{gap}\leq\varepsilon_{\text{gap}}$}
    \For{each unit shock $\varepsilon^{(k)}\in\{(1,0,0),(0,\bar S,0),(0,0,\bar\psi\bar S)\}$}
      \For{each $I\in\{\text{oracle},\text{prices}\}$ and $\pi\in\{\text{SB-0},\text{SB-C},\text{MPE}\}$}
        \State run \Call{RunPolicyPath}{$\text{sys},\text{mpe},(\varepsilon^{(k)},0,\dots,0),I,\pi,w_{\text{rep}},\varnothing,\varnothing$} over $T_{\text{imp}}$ dates
      \EndFor
      \State run \Call{RunPolicyPath}{} over $T_{\text{lr}}$ dates for $\pi=\text{SB-0}$, $I\in\{\text{oracle},\text{prices}\}$; record long-run $\tilde c$
    \EndFor
    \For{each $\pi\in\{\text{SB-0},\text{SB-C},\text{MPE}\}$}
      \State record \Call{FirstDateRule}{$\text{sys},\text{mpe},\pi,w_{\text{rep}}$}
    \EndFor
  \EndFor
  \State \Return $\text{imp},\text{rules},\text{lr},\text{sb7}$
\EndFunction
\Function{ComputeSignScan}{$\text{params},\text{cont},\text{steady},\text{settings}$}
  \For{each $(\rho_y,\rho_n,r_n,r_\mu)$ in $\text{settings.sign\_scan}$}
    \State $\sigma^{\text{grid}}\gets(\sigma^{\text{rel}}_y,r_n\sigma^{\text{rel}}_n,r_\mu\sigma^{\text{rel}}_\mu)$
    \State $\text{sys}\gets$ \Call{BuildFirstOrderSystem}{$\text{params},\text{cont},\text{steady},(\rho_y,\rho_n,\rho_\mu),\sigma^{\text{grid}}$}
    \State record \Call{FirstDateRule}{$\text{sys},\varnothing,\text{SB-0},w_{\text{rep}}$}
  \EndFor
  \State count points with $b_S<0$, $b_E>0$, $e_S>0$, $e_E>0$, $m_E>0$; \Return $\text{scan},\text{scanSum}$
\EndFunction
\Function{SaveResults}{$\text{allOut},\text{settings},\text{config files}$}
  \State create output directory; write four CSV tables and \texttt{run\_record.json} (config, hashes, UTC timestamp)
  \State \Return saved outputs and run record
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Shared helpers: first-order system, Kalman filter, and one-date policy plan}
\begin{algorithmic}[1]
\Function{BuildFirstOrderSystem}{$\text{params},\text{cont},\text{steady},\text{case},\sigma^{\text{rel}}$}
  \If{cost option A}
    \State $\phi_{xx}\gets 2\bar\lambda(1-\bar\lambda)^2/(1-\bar\lambda\bar x)^3$; $\psi_x\gets -\bar x\phi_{xx}$; $\zeta\gets (1-\sqrt\beta)\sqrt\beta$
  \Else \Comment{cost option B}
    \State $\phi_x\gets -\rho\bar\lambda\bar x(1-\bar x)^{\lambda_1}$; $\phi_{xx}\gets \rho\bar\lambda(1-\bar x)^{\lambda_1-1}[(1+\lambda_1)\bar x-1]$
    \State $\psi_x\gets -\lambda_3\bar\lambda(1-\bar x)^{\lambda_3-1}-\phi_x-\bar x\phi_{xx}$; compute $\zeta$ from Section 2.2
  \EndIf
  \State \Call{StopUnless}{$\phi_{xx}>0$}
  \State compute $(\kappa,\eta,\theta_0,\theta,\Theta,\omega,k_E,\chi)$ from Section 2.2 and $w_Y$ from (SB-2)
  \State $\sigma\gets(\sigma^{\text{rel}}_y\bar y_T,\,\sigma^{\text{rel}}_n\bar D,\,\sigma^{\text{rel}}_\mu\bar\mu)$; $\Sigma_\varepsilon\gets\operatorname{diag}(\sigma^2)$
  \State build $(T,G_{\text{load}},H)$ (Section 2.3), $(f,T^+,G^+_{\text{load}},H^+,\Sigma^+_\varepsilon)$ (Section 4), and $M_{\text{SB}}$ (SB-5)
  \State \Return $\text{system}$
\EndFunction
\Function{FilterStep}{$\text{stateSpace},\mu_{\text{prev}},P_{\text{prev}},v$}
  \State $\mu_{\text{pred}}\gets T^+\mu_{\text{prev}}$; $P_{\text{pred}}\gets T^+P_{\text{prev}}(T^+)^\top+\Sigma^+_\varepsilon$
  \State $u\gets v-H^+\mu_{\text{pred}}$; $K\gets P_{\text{pred}}(H^+)^\top(H^+P_{\text{pred}}(H^+)^\top)^{-1}$
  \State $\mu\gets \mu_{\text{pred}}+Ku$; $P\gets\frac{1}{2}[(I-KH^+)P_{\text{pred}}+((I-KH^+)P_{\text{pred}})^\top]$
  \State \Return $\mu,P,u,K$
\EndFunction
\Function{SolvePolicyPlan}{$\text{sys},\text{mpe},u,y_{\text{rev}},\tau,\pi,w$}
  \State $N\gets u^B+y_{\text{rev}}$
  \If{$\pi=\text{MPE}$}
    \State $(a,\hat z,\widehat E)^\top\gets M_{\text{MPE}}^{-1}(-\phi(R^{\$}-1)N+(\phi-1)\tau,\,u^B,\,\chi u^D)^\top$ \Comment{(SB-M4)}
    \State $\varepsilon^G\gets (R^{\$}-1)[N-(1+\theta_0)a-\bar R^d\kappa\widehat E]-\tau$
    \State $c^+_1\gets \phi\varepsilon^G+\tau$; $c^+_2\gets \phi\lambda\varepsilon^G+\tau$; $h\gets c^+_1-c^+_2$
    \State \Return $(a,\widehat E,c^+_1,c^+_2,h,\varepsilon^G,\text{gaps}=((a-\tau)/\bar c,\varepsilon^G/\bar c,\widehat E))$
  \Else
    \State solve $M_{\text{imp}}(m_0,m_1)=((u^B,\chi u^D)^\top,(\Theta,\chi(\bar d^f/\bar c)\eta)^\top)$ \Comment{Section 4.1}
    \State $W_0\gets N-(1+\theta_0)m_{0,1}-\bar R^d\kappa m_{0,2}$; $W_1\gets -(1+\theta_0)m_{1,1}-\bar R^d\kappa m_{1,2}$
    \State $c_{2,0}\gets (R^{\$}-1)R^{\$}W_0$; $c_{2,1}\gets (R^{\$}-1)(R^{\$}W_1-1)$
    \State form $q(c^+_1)=q_0+q_1 c^+_1$ and $d_w=(1,\beta,\beta^2/(1-\beta),w)^\top$
    \If{$\pi=\text{SB-0}$}
      \State $c^+_1\gets c_{2,0}/(1-c_{2,1})$
    \Else \Comment{SB-C}
      \State $c^+_1\gets -(d_w\odot q_1)^\top q_0/((d_w\odot q_1)^\top q_1)$
    \EndIf
    \State $(a,\widehat E)^\top\gets m_0+m_1 c^+_1$; $c^+_2\gets c_{2,0}+c_{2,1}c^+_1$; $h\gets c^+_1-c^+_2$
    \State \Return $(a,\widehat E,c^+_1,c^+_2,h,c^+_2-\tau,\text{gaps}=q_0+q_1 c^+_1)$
  \EndIf
\EndFunction
\end{algorithmic}
\end{algorithm}

\begin{algorithm}[H]
\caption{Shared helpers: market-clearing conditions, path runner, and first-date rule}
\begin{algorithmic}[1]
\Function{FirstOrderConditions}{$\text{sys},\text{mpe},(c,\widehat E,c_{\text{next}}),\text{given},\pi$}
  \State $\widehat S\gets -c/\bar c$; $\widehat S_{\text{next}}\gets -c_{\text{next}}/\bar c$; $\tilde x\gets -(\beta/\phi_{xx})\widehat E$; $\tilde\psi\gets\psi_x\tilde x$; $\tilde R^d\gets\bar R^d\widehat E-R^{\$}\tilde\psi$
  \State $\tilde d^h\gets\tilde\mu/\bar\psi-\bar d^h(\widehat E+\tilde\psi/\bar\psi)$
  \State $\tilde d^f\gets\bar d^f[\widehat S-\widehat E+\eta(\widehat S-\widehat S_{\text{next}})-R^{\$}\tilde\psi/(R^{\$}-\bar R^d)]$
  \State $\tilde D\gets\tilde d^h+\tilde d^f+\tilde n$; $\tilde A^k\gets\tilde B-(\bar d^f(\widehat E-\widehat S)+\tilde d^f)/\bar S$; $\tilde c^p\gets (R^{\$}-1)(\tilde A^k+Y)$; $G\gets\tilde c^p-\hat c^{FI}$
  \State $r_1\gets\bar D\tilde x-(\tilde M-\bar x\tilde D)$ \Comment{(SB-P6)}
  \State $\text{flow}\gets((1-\bar R^d)\bar d^f(\widehat E-\widehat S)+\tilde d^f+\tilde n-\bar R^d(\tilde d^f_{\text{prev}}+\tilde n_{\text{prev}})-\bar d^f\tilde R^d_{\text{prev}})/\bar S$
  \State $r_2\gets(\tilde y+\bar c\widehat S)-(\tilde B-R^{\$}\tilde B_{\text{prev}}-\text{flow})$ \Comment{(SB-P7)}
  \If{$\pi=\text{MPE}$}
    \State $r_3\gets c_{\text{next}}-(\phi\tilde c^p-(\phi-1)\hat c^{FI})$
  \Else
    \State $r_3\gets c_{\text{next}}-\tilde c^p-h/R^{\$}$
  \EndIf
  \State \Return $(r_1,r_2,r_3)^\top$, variables $(\widehat S,\tilde R^d,\tilde d^f,\tilde c^p,G)$
\EndFunction
\Function{RunPolicyPath}{$\text{sys},\text{mpe},\varepsilon,I,\pi,w,\text{dev},\text{init}$}
  \State precompute $3\times 3$ Jacobians $J_{\text{clear}}$ and $J_{\text{set}}$ from \Call{FirstOrderConditions}{}
  \State initialize state, belief, $(\mu,P^+)$, reserves, lags, and targets from $\text{init}$ (zeros if $\text{init}=\varnothing$)
  \For{$t=0$ to $\text{length}(\varepsilon)-1$}
    \State $\xi^+\gets T^+\xi^++G^+_{\text{load}}\varepsilon_t$; $v\gets H^+\xi^+$; $\xi^{\text{exp}}\gets T^+\text{belief}$; $u\gets v-H^+\xi^{\text{exp}}$
    \State $(\mu,P^+,\_,\_)\gets$ \Call{FilterStep}{$\text{sys}^+,\mu,P^+,v$}; $\text{belief}\gets\mu$ if $I=\text{prices}$ else $\xi^+$
    \State $\text{rev}\gets\text{belief}-\xi^{\text{exp}}$; $\text{plan}\gets$ \Call{SolvePolicyPlan}{$\text{sys},\text{mpe},u,w_Y^\top\text{rev}_{1:4},\text{rev}_5,\pi,w$}
    \State clear date $t$: solve $J_{\text{clear}}(\tilde c_t,\widehat E_t,c_{\text{next}})^\top=-r(0)$ via \Call{FirstOrderConditions}{}
    \State $\text{target}\gets c_{\text{next}}+(\text{dev.amount}$ if $\text{dev}\neq\varnothing$ and $t=\text{dev.date}$ else $0)$
    \State solve $J_{\text{set}}(\tilde B_{t+1},\tilde M_{t+1},c_{\text{later}})^\top=-r_{\text{next}}(0)$ at $\widehat E_{t+1}=0$ and $T^+\text{belief}$
    \State $\text{step}\gets\phi(1-\lambda)G_t$ if $\pi=\text{MPE}$ else $\text{plan}.h$
    \State compute $(\tilde B^{\text{cf}}_{t+1},\tilde M^{\text{cf}}_{t+1})$ from (SB-3)--(SB-4) at $c_{\text{next}}$ less $(\Theta,\bar x(\bar d^f/\bar c)\eta)\cdot\text{step}$
    \State record outcomes, snapshot, and gaps; advance lagged state
  \EndFor
  \State \Return $\text{records}$
\EndFunction
\Function{FirstDateRule}{$\text{sys},\text{mpe},\pi,w$}
  \For{$k\in\{1,2\}$ with $\varepsilon^{(1)}=(0,0,\bar\psi)^\top$, $\varepsilon^{(2)}=(1,0,0)^\top$}
    \State $\text{rec}^{(k)}\gets$ \Call{RunPolicyPath}{$\text{sys},\text{mpe},[\varepsilon^{(k)}],\text{prices},\pi,w,\varnothing,\varnothing$}$[0]$
  \EndFor
  \State form $P_0=\begin{pmatrix}\widehat S^{(1)}_0 & \widehat S^{(2)}_0\\ \widehat E^{(1)}_0 & \widehat E^{(2)}_0\end{pmatrix}$; multiply settings by $P_0^{-1}$ to obtain $(b_S,b_E,m_S,m_E,e_S,e_E)$ \Comment{(SB-6)}
  \State \Return $(b_S,b_E,m_S,m_E,e_S,e_E)$
\EndFunction
\Function{StopUnless}{$\text{condition},\text{name}$}
  \If{not $\text{condition}$}
    \State raise \texttt{CheckFailed}$(\text{name})$ and write no output files
  \EndIf
\EndFunction
\end{algorithmic}
\end{algorithm}
```

## 7. Computation results

This section reports the numerical exercises that evaluate the model and
compare the four policies ($FI$, (SB-0), commitment (SB-C), and
Markov-perfect MPE):

- **Section 7.1** sets the shared baseline calibration—two persistence
  cases (transitory $\rho=0$ and persistent $\rho=0.9$) and 1 percent
  innovations, matching Section 6.2 of the full-information draft.
- **Section 7.2** examines the baseline flat-path rule (SB-0) on its
  own. Impact and date-1 tables separate the effect of the one-period
  policy delay ($O$ versus $FI$) from the effect of incomplete
  information ($P$ versus $O$); a long-run table reports the small
  permanent consumption shifts left behind by date-0 errors; and a
  400-point grid scan tests how often the date-0 price rule (SB-6)
  preserves standard leaning-against-the-wind signs.
- **Section 7.3** conducts the three-way comparison across (SB-0),
  (SB-C), and MPE: the Markov-perfect Riccati parameters, the expected
  discounted losses (SB-E) and their impact-versus-continuation split,
  the date-0 price-rule coefficients (SB-6) at $w=0$, and the full
  21-date impulse-response figures alongside full information ($FI$).

### 7.1 Illustrative configuration

The full-information model specifies no stochastic persistence or
innovation variances. Every number in this section is produced by
`code/scripts/pipeline/run_second_best.py` from
`code/config/second-best.yaml` together with the steady-state and
parameter files in `code/config/` (cost option B), and the shock-response
figures are drawn by `code/scripts/report/plot_second_best_impulses.py`.

To match Section 6.2 of the full-information draft
(`code/config/shock-responses.yaml`), all numerical exercises use two
persistence parameterizations across the three shocks
$(y_T,n,\mu)$: a **transitory** case $(\rho_y,\rho_n,\rho_\mu)=(0,0,0)$
and a **persistent** case $(\rho_y,\rho_n,\rho_\mu)=(0.9,0.9,0.9)$, over
dates $t=0,\dots,20$. Each innovation has a standard deviation equal to
one percent of its steady-state scale—$\varepsilon^y=0.01\bar y_T=0.002$
for the endowment, $\varepsilon^n=0.01\bar D=0.0018$ for the noise
position, and $\varepsilon^\mu=0.01\bar\mu=3.074\times10^{-6}$ for the
liquidity coefficient (which raises household deposits by
$0.01\bar d^h=5.4\times10^{-4}$). Impulse responses in tables and figures below are reported for these
one-standard-deviation (1 percent) innovations as **percentage
deviations from steady state**—$100\,\tilde c_{T,t}/\bar c_T$,
$100\,(E_t-1)$, $100\,\tilde B^{\$}_t/\bar B^{\$}$, and
$100\,\tilde M_t/\bar M$, where $(\bar c_T,\bar S,\bar E,\bar B^{\$},\bar M)
=(0.25,\,1,\,1,\,2.589,\,0.0486)$. To first order, the difference
between any policy curve and the $FI$ curve is the percentage deviation
of that variable's level from the full-information level,
$(\tilde x_t-\tilde x^{FI}_t)/\bar x\approx(x_t-x^{FI}_t)/x^{FI}_t$,
while avoiding division by zero where $\tilde x^{FI}_t=0$. (Note that
$\widehat S_t=-\tilde c_{T,t}/\bar c_T$, so the percentage exchange-rate
deviation is the negative of the percentage consumption deviation.)

### 7.2 Second-best (SB-0) responses and sign scan

Date 0 and the settings for date 1 under (SB-0), compared with
full information ($FI$), for 1 percent innovations, in percent of
steady state ($\%$):

**Transitory case ($\rho=0$):**

| Innovation | Path | $\tilde c_0/\bar c_T$ | $\widehat E_0$ | $\tilde c^p_0/\bar c_T$ | $\tilde B_0/\bar B^{\$}$ | $\tilde B_1/\bar B^{\$}$ | $\tilde M_1/\bar M$ |
|---|---|---:|---:|---:|---:|---:|---:|
| Endowment | $FI$ | $0.0155$ | $0$ | $0.0155$ | $0.0750$ | $0.0750$ | $-0.0109$ |
| Endowment | $P$ | $0.0276$ | $-0.0282$ | $0.0145$ | $0$ | $0.0698$ | $-0.0101$ |
| Endowment | $O$ | $0.0285$ | $-0.0281$ | $0.0154$ | $0$ | $0.0745$ | $-0.0108$ |
| Noise inflow | $FI$ | $0.0001$ | $0$ | $0.0001$ | $0.0695$ | $0.0004$ | $-0.0001$ |
| Noise inflow | $P$ | $0.0089$ | $0.0003$ | $0.0009$ | $0$ | $0.0044$ | $-0.0006$ |
| Noise inflow | $O$ | $0.0078$ | $0.0003$ | $-0.0002$ | $0$ | $-0.0008$ | $0.0001$ |
| Household deposits | $FI$ | $0$ | $0$ | $0$ | $0$ | $0$ | $0$ |
| Household deposits | $P$ | $-0.0048$ | $0.0077$ | $-0.0036$ | $0$ | $-0.0175$ | $0.0025$ |
| Household deposits | $O$ | $-0.0013$ | $0.0078$ | $-0.0000$ | $0$ | $-0.0002$ | $0.0000$ |

**Persistent case ($\rho=0.9$):**

| Innovation | Path | $\tilde c_0/\bar c_T$ | $\widehat E_0$ | $\tilde c^p_0/\bar c_T$ | $\tilde B_0/\bar B^{\$}$ | $\tilde B_1/\bar B^{\$}$ | $\tilde M_1/\bar M$ |
|---|---|---:|---:|---:|---:|---:|---:|
| Endowment | $FI$ | $0.1320$ | $0$ | $0.1320$ | $0.0580$ | $0.1159$ | $-0.0924$ |
| Endowment | $P$ | $0.1344$ | $-0.0242$ | $0.1237$ | $0$ | $0.1127$ | $-0.0866$ |
| Endowment | $O$ | $0.1424$ | $-0.0239$ | $0.1319$ | $0$ | $0.1156$ | $-0.0924$ |
| Noise inflow | $FI$ | $0.0007$ | $0$ | $0.0007$ | $0.0694$ | $0.0628$ | $0.8995$ |
| Noise inflow | $P$ | $0.0174$ | $0.0006$ | $0.0096$ | $0$ | $0.0649$ | $0.8933$ |
| Noise inflow | $O$ | $0.0084$ | $0.0003$ | $0.0004$ | $0$ | $0.0617$ | $0.8997$ |
| Household deposits | $FI$ | $0$ | $0$ | $0$ | $0$ | $0$ | $0.2700$ |
| Household deposits | $P$ | $-0.0311$ | $0.0067$ | $-0.0305$ | $0$ | $-0.0110$ | $0.2914$ |
| Household deposits | $O$ | $-0.0013$ | $0.0078$ | $-0.0000$ | $0$ | $-0.0002$ | $0.2700$ |

The full-information columns reproduce Section 6.2 of the
full-information draft (where $\Delta M_0/\bar M$ is $-0.0109\%$ for
transitory endowment, $-0.0924\%$ for persistent endowment, $+1.00\%$
for noise, and $+0.30\%$ for household liquidity). Three features stand
out under the delay:

- **A noise inflow hardly moves the basis.** Foreign deposits fall
  almost one for one because their demand is elastic, so the basis
  mostly reflects household deposit demand and the endowment.
- **The household deposit innovation has the largest gap between $P$
  and $O$.** By (SB-7), the date-0 gain depends only on the innovation
  variances and not on persistence: the posterior reads a rise in
  household deposits as a noise inflow of $0.86$ times its dollar size
  and an endowment fall of the same size. Private agents share that
  reading, so consumption falls at date 0 and dollar reserves are sold
  for date 1.
- **The oracle's reserve stock at date 1 closely tracks full
  information**, whereas in the transitory case the noise inflow is
  already repaid by date 1 so $\tilde B_1/\bar B^{\$}$ drops back near
  zero under both $FI$ and $O$.

Long-run consumption under (SB-0), in percent of $\bar c_T$ ($\%$):

| Long-run $\tilde c/\bar c_T$ ($\%$) | Trans., $P$ | Trans., $O$ | Trans., $FI$ | Pers., $P$ | Pers., $O$ | Pers., $FI$ |
|---|---:|---:|---:|---:|---:|---:|
| Endowment | $0.01544$ | $0.01543$ | $0.01553$ | $0.13211$ | $0.13194$ | $0.13201$ |
| Noise inflow | $-0.00017$ | $-0.00016$ | $0.00008$ | $0.00025$ | $0.00044$ | $0.00068$ |
| Household deposits | $0.00001$ | $-0.00004$ | $0$ | $0.00058$ | $-0.00004$ | $0$ |

**Unreversed date-1 mistake ($q^B_1$) versus permanent (SB-3) reserve
gap ($q^B_\infty$).** Comparing the date-1 reserve mistake
$q^B_1=\tilde B^P_1-\tilde B^O_1$ (which stays permanently if never
reversed, as in the memoryless-rule benchmark of Section 5.2) with the
permanent reserve gap under (SB-3),
$q^B_\infty=(\tilde c^P_\infty-\tilde c^O_\infty)/(R^{\$}-1)$, as
percentages of $\bar B^{\$}$ ($\%$):

| Innovation | Trans. $q^B_1/\bar B^{\$}$ | Trans. $q^B_\infty/\bar B^{\$}$ | Trans. $q^B_\infty/q^B_1$ | Pers. $q^B_1/\bar B^{\$}$ | Pers. $q^B_\infty/\bar B^{\$}$ | Pers. $q^B_\infty/q^B_1$ |
|---|---:|---:|---:|---:|---:|---:|
| Endowment | $-0.00467$ | $+0.00006$ | $-0.014$ | $-0.00290$ | $+0.00081$ | $-0.279$ |
| Noise inflow | $+0.00519$ | $-0.00007$ | $-0.014$ | $+0.00323$ | $-0.00090$ | $-0.279$ |
| Household deposits | $-0.01731$ | $+0.00024$ | $-0.014$ | $-0.01075$ | $+0.00300$ | $-0.279$ |

Because two signals leave a one-dimensional unobserved direction among
the three shocks, the inference error $\xi_0-\xi_{0|0}$ lies on the same
ray for every shock, so the ratio $q^B_\infty/q^B_1$ is identical across
all three innovations ($-1.4$ percent when $\rho=0$; $-27.9$ percent
when $\rho=0.9$). In both cases (SB-3) reverses the entire date-1
mistake and leaves a smaller permanent gap of the opposite sign; the
permanent gap is much larger when shocks are persistent because date-0
consumption responds more strongly to a misclassified persistent shock.

**Signs of the first-date coefficients.** Under a leaning-against-the-wind
FX rule ($\alpha_B=-b_S>0$) with a positive basis response
($\alpha_{BE}=b_E>0$), an appreciation calls for a dollar purchase and,
for the same appreciation, a CNH premium calls for a larger purchase.
The signs of (SB-6) for (SB-0) were computed on a grid of 400 points:
$\rho_y\in\{0.5,0.9,0.99,0.999\}$, $\rho_n\in\{0,0.5,0.9,0.99\}$,
$\rho_\mu=0.7$, and the standard deviations of the noise and liquidity
innovations each at $\{0.1,1/3,1,3,10\}$ times the one percent of the
cases above.

| Sign | Points of 400 | Where it fails |
|---|---|---|
| $b_S<0$ | 348 | $\rho_y=0.999$, and $\rho_y=0.99$ with $\rho_n=0$ |
| $b_E>0$ | 300 | $\rho_n=0$ (88 of 100 points); 12 points with $\rho_y\geq0.99$ |
| $e_S>0$ | 400 | Nowhere |
| $e_E>0$ | 304 | The noise standard deviation at most $0.37$ times that of household deposit demand, at every persistence |
| $m_E>0$ | 400 | Nowhere |

These benchmark signs hold on most of the grid and not on all of it. A
purchase against an appreciation fails when the endowment is close to
permanent. Full information itself sells dollars then, by the condition
after (FI-23). A larger purchase at a premium fails when the noise
position lasts one date ($\rho_n=0$, as seen directly in the transitory
case of Section 7.3 below), because the purchase is made one date late
when none of the noise position remains. $e_S>0$ at every point: an
appreciation is expected to continue. Where $e_E>0$, less of it is
expected to continue at a premium.

### 7.3 Three-way comparison: (SB-0), commitment (SB-C), and Markov-perfect (MPE)

**Riccati solution.** Because (SB-M3) depends only on $R^{\$}=1.02$ and
$\theta_0=0.511153$, the Markov-perfect parameters are identical in both
cases:

$$
\lambda=0.980673\quad(\lambda_2=2.034814),\qquad
\phi=1.966357,\qquad
P=66.343701\quad\text{vs.\ }50.000000\text{ under (SB-0)}.
$$

The gap $G_t$ decays by $1.93$ percent per date, and planned consumption
at $t+1$ overshoots $\tilde c^p_t$ by $0.97\,G_t$.

**Expected discounted loss (SB-E).** Policy-dependent part over 2,000
dates, times $10^6$, by basis weight $w$:

| Case and $w$ | $O$: (SB-0) | $O$: (SB-C) | $O$: MPE | $O$: MPE/(SB-0) | $P$: (SB-0) | $P$: (SB-C) | $P$: MPE | $P$: MPE/(SB-0) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Transitory, $w=0$ | $1.1940$ | $0.6254$ | $1.1701$ | $0.980$ | $1.2505$ | $0.6566$ | $1.2280$ | $0.982$ |
| Transitory, $w=1$ | $5.5384$ | $5.0329$ | $5.5153$ | $0.996$ | $5.8506$ | $5.3237$ | $5.8288$ | $0.996$ |
| Transitory, $w=10$ | $44.6383$ | $44.4538$ | $44.6229$ | $1.000$ | $47.2519$ | $47.0664$ | $47.2366$ | $1.000$ |
| Persistent, $w=0$ | $0.8825$ | $0.4623$ | $0.8640$ | $0.979$ | $0.9343$ | $0.5036$ | $0.9326$ | $0.998$ |
| Persistent, $w=1$ | $4.1170$ | $3.7399$ | $4.0989$ | $0.996$ | $4.3471$ | $3.9615$ | $4.3444$ | $0.999$ |
| Persistent, $w=10$ | $33.2275$ | $33.0550$ | $33.2132$ | $1.000$ | $35.0619$ | $34.8901$ | $35.0506$ | $1.000$ |

On path $P$ the whole loss adds the policy-invariant estimation floor,
times $10^6$: $0.0780$ in the transitory case and $5.6323$ in the
persistent case. With $w=0$, the estimation floor is only $6.2$ percent
of the (SB-0) policy part in the transitory case (where transitory
shocks barely move permanent consumption $c^{FI}$), so commitment lowers
the whole loss by $44.7$ percent. In the persistent case, the floor is
$6.0$ times the policy part under (SB-0), so commitment lowers the whole
loss by $6.6$ percent.

Impact versus continuation decomposition at $w=0$ (times $10^6$):

| Case and path | (SB-0) impact | (SB-0) cont. | (SB-C) impact | (SB-C) cont. | MPE impact | MPE cont. |
|---|---:|---:|---:|---:|---:|---:|
| Transitory, $O$ | $1.1764$ | $0.0176$ | $0.3264$ | $0.2990$ | $1.1479$ | $0.0222$ |
| Transitory, $P$ | $1.2337$ | $0.0168$ | $0.3436$ | $0.3131$ | $1.2068$ | $0.0211$ |
| Persistent, $O$ | $0.8664$ | $0.0160$ | $0.2397$ | $0.2226$ | $0.8438$ | $0.0201$ |
| Persistent, $P$ | $0.9177$ | $0.0167$ | $0.2615$ | $0.2420$ | $0.9117$ | $0.0209$ |

**First-date price-rule coefficients (SB-6) at $w=0$.** Starting from
the steady state, date-1 reserves and expected depreciation are linear
in the two date-0 prices: $\tilde B_1=b_S\widehat S_0+b_E\widehat E_0$,
$\tilde M_1=m_S\widehat S_0+m_E\widehat E_0$, and
$\mathbb E_0^P\widehat S_1=e_S\widehat S_0+e_E\widehat E_0$. The table
evaluates (SB-C) at $w=0$ (no extra weight on the date-0 basis in
(SB-L)); (SB-0) and MPE do not depend on $w$.

| Case and policy | $b_S$ | $b_E$ | $m_S$ | $m_E$ | $e_S$ | $e_E$ |
|---|---:|---:|---:|---:|---:|---:|
| Transitory, (SB-0) | $-1.47$ | $-4.98$ | $0.00$ | $0.01$ | $0.118$ | $0.398$ |
| Transitory, (SB-C) | $-19.87$ | $3.43$ | $-4.61$ | $2.12$ | $-0.543$ | $0.700$ |
| Transitory, MPE | $-1.54$ | $-4.92$ | $-0.00$ | $0.02$ | $0.096$ | $0.416$ |
| Persistent, (SB-0) | $-8.41$ | $34.58$ | $-2.07$ | $11.66$ | $0.614$ | $1.699$ |
| Persistent, (SB-C) | $-16.22$ | $69.12$ | $-4.13$ | $20.74$ | $0.506$ | $2.178$ |
| Persistent, MPE | $-8.52$ | $35.18$ | $-2.10$ | $11.81$ | $0.610$ | $1.724$ |

**Example impulse (persistent case, path $O$, 1 percent endowment
innovation $\varepsilon^y=0.002$, $w=0$, in percent of steady state).**
Full-information consumption is $+0.1320\%$ and
$\tilde B^{FI}_1/\bar B^{\$}=+0.1159\%$. Under (SB-0), consumption is
$+0.1424\%$ at date 0 ($+0.0104\%$ above $FI$) and $+0.1319\%$
afterwards, with $\tilde B_1/\bar B^{\$}=+0.1156\%$. Under (SB-C),
consumption is $+0.1375\%$ at date 0 ($+0.0055\%$ above $FI$),
$+0.1270\%$ at date 1 ($-0.0050\%$ below $FI$), and $+0.1322\%$
afterwards, with $\tilde B_1/\bar B^{\$}=+0.1613\%$ (within $0.0012\%$
of the (SB-0) stock from date 2 on). Under MPE, consumption is
$+0.1424\%$ at date 0 and $+0.1319\%$ at date 1 (decaying geometrically
back toward $+0.1320\%$), with $\tilde B_1/\bar B^{\$}=+0.1156\%$.

**Shock-response paths under price information ($P$) versus full
information ($FI$).** The six figures below plot percentage deviations
from steady state—$(c_{T,t}-\bar c_T)/\bar c_T$, $E_t-1$,
$(B^{\$}_t-\bar B^{\$})/\bar B^{\$}$, and $(M_t-\bar M)/\bar M$ (in
$\%$)—over $t=0,\dots,20$ for 1 percent innovations at $w=0$, comparing
$FI$ against (SB-0), commitment (SB-C), and MPE on path $P$. The
vertical gap between any curve and $FI$ equals the first-order
percentage deviation from the full-information level. In every figure,
the one-period delay holds $\tilde B^{\$}_0=\tilde M_0=0$ (while $FI$
intervenes immediately) and opens a date-0 basis gap $\widehat E_0\neq0$
(while $FI$ holds $\widehat E_t\equiv0$). Under commitment (SB-C),
dollar and CNH reserves overshoot sharply at date 1 to deliver the
promised one-period consumption reversal, pulling date-0 consumption
closer to $FI$ before returning near the (SB-0) path from date 2 onward.
MPE remains visually indistinguishable from (SB-0) on the scale of the
shocks.

![Transitory case ($\rho=0$), path $P$: responses to a 1 percent endowment innovation ($\varepsilon^y=0.002$) under $FI$, (SB-0), commitment (SB-C, $w=0$), and MPE.](../code/output/second_best/figures/transitory_endowment.pdf){width=92%}

![Transitory case ($\rho=0$), path $P$: responses to a 1 percent noise innovation ($\varepsilon^n=0.0018$) under $FI$, (SB-0), commitment (SB-C, $w=0$), and MPE.](../code/output/second_best/figures/transitory_noise_inflow.pdf){width=92%}

![Transitory case ($\rho=0$), path $P$: responses to a 1 percent household liquidity innovation ($\varepsilon^\mu=3.074\times10^{-6}$) under $FI$, (SB-0), commitment (SB-C, $w=0$), and MPE.](../code/output/second_best/figures/transitory_household_deposits.pdf){width=92%}

![Persistent case ($\rho=0.9$), path $P$: responses to a 1 percent endowment innovation ($\varepsilon^y=0.002$) under $FI$, (SB-0), commitment (SB-C, $w=0$), and MPE.](../code/output/second_best/figures/persistent_endowment.pdf){width=92%}

![Persistent case ($\rho=0.9$), path $P$: responses to a 1 percent noise innovation ($\varepsilon^n=0.0018$) under $FI$, (SB-0), commitment (SB-C, $w=0$), and MPE.](../code/output/second_best/figures/persistent_noise_inflow.pdf){width=92%}

![Persistent case ($\rho=0.9$), path $P$: responses to a 1 percent household liquidity innovation ($\varepsilon^\mu=3.074\times10^{-6}$) under $FI$, (SB-0), commitment (SB-C, $w=0$), and MPE.](../code/output/second_best/figures/persistent_household_deposits.pdf){width=92%}

**Two notable findings.**

1. **Commitment cuts the policy-dependent loss roughly in half at $w=0$,
   while MPE stays close to (SB-0).** Across both persistence cases,
   (SB-C) cuts the policy-dependent loss by $46$–$48$ percent at $w=0$
   by splitting the date-0 impact gap across dates 0 and 1. Under MPE,
   when date-$t$ consumption overshoots $c^{FI}_{T,t}$, the extra
   spending and revaluation lower net foreign assets so $G_t<0$;
   $\phi=1.97>1$ then pushes expected consumption at $t+1$ below
   $\tilde c^p_t$, acting as a small accidental reversal in the same
   direction as (SB-C). Because $G_t$ innovations are modest at
   $\rho\in\{0,0.9\}$, that slight impact reduction outweighs the
   higher continuation cost ($P=66.34$ versus $50.00$), leaving MPE
   about $2$ percent below (SB-0) on path $O$ and $0.2$–$1.8$ percent
   below on path $P$ at $w=0$. (At near-unit persistence, where
   inference errors generate much larger innovations to $G_t$, the
   Barro–Gordon continuation penalty reverses the ranking on path $P$.)
2. **MPE stays close to (SB-0) in observables and reserve rules, while
   only (SB-C) moves them substantially.** In the persistent case, the
   first-date reserve-rule coefficients of MPE lie within $1.8$ percent
   of (SB-0), whereas commitment (SB-C) roughly doubles $(b_S,b_E)$ in
   the persistent case and reverses the sign of $b_E$ and $e_S$ in the
   transitory case. Practically, (SB-0) is a close approximation to the
   time-consistent MPE while avoiding both the counterfactual state
   variable $\hat c^{FI}_t$ and the Barro–Gordon continuation bias.

## 8. What was checked and what was not

The computation is implemented in `code/src/second_best_policy/`,
configured by `code/config/second-best.yaml`, executed by
`code/scripts/pipeline/run_second_best.py`, plotted by
`code/scripts/report/plot_second_best_impulses.py`, and tested by
`code/test/test_second_best.py`. The earlier exploratory scripts in
`scripts/temporary/` (`check_second_best.py`,
`check_second_best_loss.py`, `check_second_best_mpe.py`) remain
untouched for reference. None of these checks shows that the linearized
system, the definition (SB-0), the loss (SB-L), or any calibrated input
is right.

**Checked.**

- *Market clearing across all four policies.* Over 2,000 dates of random
  innovations in both persistence cases, for paths $P$ and $O$ and for
  (SB-0), (SB-C), and MPE, date-by-date market clearing from
  (SB-P1)–(SB-P7) agrees with the closed-form surprise systems (SB-5),
  Section 4.1, and (SB-M4), the state law of motion, and the reserve
  rules (SB-3) and (SB-4) (with step adjustments) to
  $\leq 5.3\times 10^{-15}$. First-order full-information ($FI$) impulse
  paths likewise satisfy (SB-P6)–(SB-P7) with $\widehat E_t=0$ at every
  date $t=0,\dots,20$ to machine precision.
- *Riccati and time-consistency checks.* The Riccati identities (SB-M2)
  hold to $1.3\times 10^{-15}$. Injecting an unannounced deviation at
  date 49 confirms that: (i) under (SB-0), a one-dollar surprise lowers
  the present value of consumption by $\theta_0=0.511$ and the
  continuation-loss derivative matches $-2\beta\theta_0g_t/\bar c$; and
  (ii) under MPE, the first derivative of the expected continuation loss
  is zero ($\leq 3.4\times 10^{-17}$ on both paths $O$ and $P$), the
  second derivative matches the analytic formula ($33.273744$), and the
  baseline continuation loss matches $P(G_{t_{\text{dev}}}/\bar c)^2$ to
  $\leq 1.6\times 10^{-21}$.
- *Expected loss and Monte Carlo.* Exact expected discounted losses
  (SB-E) for all three policies agree with simulated losses over 150
  paths of 150 dates within sampling error, against both $\tilde c^{FI}$
  and $\hat c^{FI}$.
- *Exact nonlinear conditions and whiteness (in `check_second_best.py`).*
  Under (SB-0), levels reconstructed from the first-order solution leave
  residuals in the exact nonlinear stochastic conditions
  `(SB-S1)`–`(SB-S7)` that fall by a factor of four when small shocks
  are halved (with `(SB-S4)` exact and `(SB-S5)` approaching four as
  shocks shrink), and the signal surprises $u_t$ show no correlation
  with lagged surprises or posterior means beyond sampling error
  (largest $0.025$ in 20,000 dates).
- *Gain and derivatives.* Row 2 of $K_0$ agrees with (SB-7) to
  $10^{-16}$. The analytical derivatives $(\phi_{xx},\psi_x)$ of Section
  2.2 agree with complex-step differentiation to $10^{-13}$ for both
  cost options A and B.
- *Unit and property tests.* `uv run python -m unittest discover -s test`
  in `code/` passes all 32 tests, including Riccati root bounds, the
  $\theta_0\to0$ limit, monotonicity of $(\lambda,\phi,P)$ in
  $\theta_0$, commitment dominance over (SB-0), first-order $FI$ impulse
  clearing, and `CheckFailed` rejection of invalid inputs without
  writing output files.

**Not checked.**

- The first statement of remark 1, that (SB-0) minimizes (SB-L) when
  the prices of date $t$ and the expected present value of consumption
  are given. It is an argument from $\beta R^{\$}=1$, not a computation.
  The same holds for the case $\bar d^f=0$.
- That no plan does better than (SB-C) under commitment. (SB-C) is the
  best plan with one level for $t+1$ and one level for the later dates.
  That later departures cannot help is an argument from $\beta R^{\$}=1$,
  not a computation.
- Commitment and discretion in the liquidity instruments. Both (SB-C)
  and MPE keep the expected basis at one. Allowing
  $\mathbb E_t^P[\widehat E_{t+1}]\neq0$ requires re-deriving the
  private conditions of Section 3.1.
- Uniqueness of the equilibrium implemented by (SB-3) and (SB-4) (as
  distinct from uniqueness of the stable Riccati root in (SB-M3), which
  is proved in Section 4.2).
- The size of the approximation error. Under (SB-0) consumption is a
  martingale, so it drifts from the steady state (by up to $1.2$ percent
  in the transitory case and $10.2$ percent in the persistent case over
  2,000 dates).
- The persistence parameters and the variances. No number in Section 7
  is an estimate.
