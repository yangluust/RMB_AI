# Second-best policy under incomplete information: draft section

**Status:** draft for Yang Lu's review. This draft contains one section,
the second-best policy. It does not revise Sections 1.2, 4, 5, and 6 of
the [model source](intervention-incomplete-information-source.md) around
that section, and the source is unchanged.

The draft reads the source at 79,275 bytes, SHA-256
`6a109259c8bb769246d2d9157558dacfb5e59072da5e49ba733840453d600082`. The
steady state and the full-information responses are those of the
[full-information draft](full-information-equilibrium-computation.md),
Sections 2.6 and 2.7. The first-order system is that of Section 1.9 of the
[equilibrium working document](equilibrium-working-document.md). Stage 1
of the working document is not accepted. Its first-order system is used
here by the owner's choice for this derivation, and that use does not
accept the stage.

Tags (SB-n) are local to this draft. "Source (12)" is an equation of the
source, (FI-n) and (M-n) are equations of the full-information draft, and
(Ln) and (En) are those of the working document.

Section 1 states the problem. Section 2 states what the prices reveal.
Section 3 derives the policy to first order. Section 4 compares it with
full information and with the source's rules. Section 5 lists what was
checked and what was not.

## 1. The problem

### 1.1 What is kept and what is changed

Three parts of the source are kept.

- **Information.** Private agents and the policymaker share the
  information set $\mathcal I_t^P$ of Section 1.2 of the source: the
  history of $(S,E)$ through $t$, the past settings, and the parameters.
  $\mathbb E_t^P$ is the expectation given $\mathcal I_t^P$.
- **Timing.** The settings $(M_{t+1},\lambda_{t+1},B^{\$}_{t+1})$ are
  chosen at the end of date $t$ from $\mathcal I_t^P$. They are in place
  when the date-$(t+1)$ innovations arrive, and the date-$(t+1)$ prices
  do not change them.
- **The three paths.** $P$ has delayed settings and price information.
  $O$, the oracle, has the same delay, but the date-$t$ shocks are known
  to everyone once the date-$t$ markets clear. $FI$ is the
  contemporaneous full-information allocation.

One part is changed. The source fixes the form of each setting:
$M_{t+1}=\bar xD_t$, $\lambda_{t+1}=\Lambda(\mathbb E_t^P[x_{t+1}])$, and
source (12) for $B^{\$}_{t+1}$. Here each setting may be any function of
$\mathcal I_t^P$.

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
   +w\,\widehat E_t^{\,2}\right],\qquad w\geq0,
   \tag{SB-L}
   $$

   where $c^{FI}_{T,t}$ is consumption on the path $FI$, on which the
   basis is one. To first order the consumption gap is the gap in the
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
   budget-neutral one-period departure from the flat path:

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
   opposite to the date-$t$ consumption gap at most dates (Section 5),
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
   and (SB-0) excludes it as well. The policy of a policymaker who has
   this motive and cannot commit was not computed.
3. **The approximation is first order**, with Normal innovations and a
   Normal prior. Posterior means are then linear in the price history.

## 2. What the prices reveal

Tildes denote deviations from the steady state of Section 2.6 of the
full-information draft, which has $\bar n=0$. $\widehat S_t$ is the
proportional deviation of $S_t$, and $\widehat E_t=E_t-1$. By Section 1.9
of the working document, the prices at $t$ and the known settings reveal
two combinations of the shocks, and nothing else:

$$
v^D_t\equiv\frac{\tilde\mu_t}{\bar\psi}+\tilde n_t,
\qquad
v^B_t\equiv\tilde y_t+\frac{\tilde n_t-\bar R^d\,\tilde n_{t-1}}{\bar S}.
$$

$v^D_t$ is deposit demand from households and noise traders together.
$v^B_t$ is the external surplus: the endowment plus the net dollar flow
of noise traders. Neither contains a policy setting or a belief. A
mistaken setting therefore does not change what later prices reveal, as
Section 5.1 of the source states.

The state is
$\xi_t=(\tilde y_t,\tilde n_t,\tilde\mu_t,\tilde n_{t-1})^\top$ with the
matrices $T$, $G$, and $H$ of the working document, and
$v_t=H\xi_t$ has no measurement error. The posterior mean
$\xi_{t|t}\equiv\mathbb E_t^P[\xi_t]$ follows the Kalman recursion. With
$\Sigma_\varepsilon$ the covariance of the innovations and $P_{t|t}$ the
posterior covariance,

$$
\begin{aligned}
P_{t|t-1}&=TP_{t-1|t-1}T^\top+G\Sigma_\varepsilon G^\top,\qquad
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

The filter needs inputs that the source does not give: the standard
deviations $\sigma_y$, $\sigma_n$, and $\sigma_\mu$ of the innovations,
the persistence parameters, and a prior.

## 3. The policy to first order

### 3.1 Constants and private conditions

Write $\tilde c_t\equiv c_{T,t}-\bar c$, so that
$\widehat S_t=-\tilde c_t/\bar c$ by (L2). The constants are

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

$\theta_0$ and $\theta$ are those of Section 2.7 of the full-information
draft. Derivatives of $\phi$ and $\psi$ are taken at
$(\bar x,\bar\lambda)$.

Suppose the liquidity leg holds, so that
$\mathbb E_{t-1}^P[\tilde x_t]=0$ and $\tilde\lambda_t=0$. Then (L3) to
(L7) and (L9) become

$$
\begin{aligned}
\tilde\psi_t&=\omega\,\widehat E_t,\qquad
\tilde R^d_t=(\bar R^d-R^{\$}\omega)\,\widehat E_t,\qquad
\tilde d^h_t=\frac{\tilde\mu_t}{\bar\psi}-\bar d^h\,k_E\,\widehat E_t,\\
\frac{\tilde d^f_t}{\bar S}&=\kappa\Bigl[\widehat S_t
+\eta\bigl(\widehat S_t-\mathbb E_t^P\widehat S_{t+1}\bigr)
-k_E\,\widehat E_t\Bigr],\\
\widehat E_t&=\chi\bigl(\tilde D_t-\mathbb E_{t-1}^P[\tilde D_t]\bigr).
\end{aligned}
$$

The basis is a premium when deposits exceed their forecast. Foreign
deposits respond to an expected depreciation with the elasticity $\eta$
of source (5').

**A correction to (L4).** The working document writes
$\tilde\psi_t=\beta\bar x\widehat E_t$, which uses
$\psi_x=-\bar x\phi_{xx}$. That holds when $\phi_x$ is the derivative of
$\phi$, as under cost option A, and then $\omega=\beta\bar x$. Under the
configured option B, $\phi_x$ is a separately fitted function (FI-E), and
$\psi_x\neq-\bar x\phi_{xx}$. At the configured values
$\psi_x=-0.0191$ and $-\bar x\phi_{xx}=-0.0330$, so $\omega=0.153$ and
$\beta\bar x=0.265$. The formulas below hold for either option.

### 3.2 Observed net assets

Section 1.2 of the source states that the two prices identify $d^f_t$.
Net foreign assets other than the noise position are therefore observed:

$$
A^k_t\equiv B^{\$}_t-\frac{E_t}{S_t}\,d^f_t,
\qquad
\tilde A^k_t=\tilde B_t-\kappa\bigl(\widehat E_t-\widehat S_t\bigr)
-\frac{\tilde d^f_t}{\bar S}.
$$

Define the consumption surprise
$a_t\equiv\tilde c_t-\mathbb E_{t-1}^P[\tilde c_t]$. Substituting the
private conditions into the balance of payments (L10) gives

$$
\tilde A^k_t=R^{\$}\tilde A^k_{t-1}+v^B_t-\tilde c_t
-\theta_0\,a_t-\bar R^d\kappa\,\widehat E_t.
\tag{SB-1}
$$

Observed net assets grow with the external surplus $v^B_t$ less
consumption. The last two terms are revaluations of the inherited
foreign deposits. An appreciation that was not expected raises their
dollar value, the term in $\theta_0$ of source (9). A premium that was
not expected does the same.

### 3.3 Target consumption

Take the expectation of (SB-1) at dates $t+1,t+2,\dots$ given
$\mathcal I_t^P$. Under (SB-0), expected consumption is $c^p_t$ at each
of these dates, and the two revaluation terms have expectation zero.
Solving forward with the terminal condition (M-14) gives

$$
\tilde c^p_t=(R^{\$}-1)\bigl[\tilde A^k_t+Y_t\bigr],
\qquad
Y_t\equiv\frac{\rho_y\,\tilde y_{t|t}}{R^{\$}-\rho_y}
-\frac{\bar R^d-\rho_n}{R^{\$}-\rho_n}\,\frac{\tilde n_{t|t}}{\bar S}.
\tag{SB-2}
$$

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
$t$ exceeds its target. The expectation of (L10) at $t+1$ gives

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
$\widehat E_t$. They solve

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
balance of payments with reserves given: an unexpected surplus is
absorbed by consumption, by foreign deposits, and by the basis. The
third is the basis with CNH reserves given. $N_t$ is linear in $u_t$, so
$(a_t,z_t,\widehat E_t)$ are linear in the two signal surprises.

(SB-1) to (SB-5) with the filter of Section 2 are the second-best path
$P$. The oracle path $O$ is the same system with the true state $\xi_t$
in place of $\xi_{t|t}$.

## 4. Comparison

### 4.1 With full information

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

### 4.2 With the source's rules

**Liquidity leg.** The source sets $M_{t+1}=\bar xD_t$, which offsets
the last observed deposit stock, and moves $\lambda_{t+1}$ to the parity
point of the forecast reserve ratio. (SB-4) supplies reserves for the forecast
deposit stock and leaves $\lambda$ at $\bar\lambda$. Both give
$\mathbb E_t^P[E_{t+1}]=1$. They differ in the expected reserve ratio
and the expected wedge. Under the source's rule
$\mathbb E_t^P[\tilde x_{t+1}]
=\bar x\bigl(\tilde D_t-\mathbb E_t^P[\tilde D_{t+1}]\bigr)/\bar D$,
and the expected wedge moves by $\zeta$ times that amount. Here $\zeta$
is the slope of $\psi(x,\Lambda(x))$ at $\bar x$, which is the $\zeta$ of
(L4) under option A. At the configured values $\zeta=0.0164$ and
$\bar\psi=0.0057$. Under (SB-4) the reserve ratio and the wedge are at
their full-information values in expectation. The forecast in (SB-4)
uses both prices. The first line of source (12) uses only the basis.

**Foreign exchange leg at the first date.** Start from a known state.
The posterior means at date 0 are linear in $u_0$, and by (SB-5) so are
the two prices. When that map is invertible, the settings for date 1
are linear in the two prices:

$$
\tilde B_1=b_S\,\widehat S_0+b_E\,\widehat E_0,\qquad
\tilde M_1=m_S\,\widehat S_0+m_E\,\widehat E_0,\qquad
\mathbb E_0^P\widehat S_1=e_S\,\widehat S_0+e_E\,\widehat E_0.
\tag{SB-6}
$$

The first equation has the form of the second line of source (12), with
$\alpha_B=-b_S$ and $\alpha_{BE}=b_E$. At this one date, (12) is the
second best if its coefficients are those of (SB-6). The coefficients
depend on the variances through the posterior. For the noise innovation,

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

**Foreign exchange leg at later dates.** (SB-3) differs from (12) in
two ways that no choice of $(\alpha_B,\alpha_{BE})$ removes.

- **It responds to surprises, not to prices.** The same price pair
  calls for different settings at different dates, because the forecast
  of the signals and the gain $K_t$ depend on the history.
- **It contains the stock.** Target consumption (SB-2) is computed from
  observed net assets. (12) has no term in a stock.

**Persistence.** Section 5.2 of the source finds that under (12) a
mistaken purchase stays in the reserve stock for ever. Under (SB-3) most
of a mistaken transaction is reversed as the posterior is corrected,
and a smaller gap remains for ever. In case 1 of Section 4.3, after a
household deposit innovation of one dollar, the reserve stock under $P$
less that under $O$ is $-0.86$ at date 1, $-0.04$ at date 2, and $+0.04$
from about date 20 on. By (SB-1), the permanent gap is the difference
between the two paths in consumption and in the revaluation of foreign
deposits, accumulated with interest over the dates at which the
posterior was wrong. Long-run consumption under $P$ exceeds that under
$O$ by $R^{\$}-1$ times the gap, which is source (18). The posterior
stock rule that Section 5.2 of the source mentions,
$B^{\$}_{t+1}=\mathbb E_t^P[B^{\$,O}_{t+1}]$, was not computed.

**The fixing regression.** To first order the expected exchange rate is
linear in the two prices, as in the third equation of (SB-6). The basis
then enters source (14) through its main effect $\delta_r$. The
interaction $\eta_r$ of source (15) is zero to first order. This bears
on Section 4.1 of the source and is left for its revision.

### 4.3 Illustrative numbers

The source gives no persistence and no variance. The numbers below use
values chosen only for illustration. Each innovation has a standard
deviation of one percent: of $\bar y_T$ for the endowment, of $\bar D$
for the noise position, and of $\bar\mu$ for the liquidity coefficient.
Case 1 has $(\rho_y,\rho_n,\rho_\mu)=(0.9,0.5,0.7)$ and case 2 has
$(0.995,0.9,0.7)$. All other values are the configured ones, with cost
option B. Responses are per dollar of innovation from the steady state:
$\varepsilon^y=1$, $\varepsilon^n=\bar S$, and
$\varepsilon^\mu=\bar\psi\bar S$, which raises household deposit demand
by one dollar. The dollar is a unit of account here. Steady-state
consumption is $0.25$ dollars.

Date 0 and the settings for date 1, case 1:

| Innovation | Path | $\widehat S_0$ | $\widehat E_0$ | $\tilde c_0$ | $\tilde c^p_0$ | $\tilde B_1$ | $\tilde M_1$ |
|---|---|---|---|---|---|---|---|
| Endowment | $P$ | $-0.672$ | $-0.121$ | $0.168$ | $0.155$ | $1.434$ | $-0.024$ |
| Endowment | $O$ | $-0.712$ | $-0.120$ | $0.178$ | $0.165$ | $1.496$ | $-0.022$ |
| Noise inflow | $P$ | $-0.094$ | $0.003$ | $0.023$ | $0.013$ | $0.566$ | $0.137$ |
| Noise inflow | $O$ | $-0.044$ | $0.002$ | $0.011$ | $-0.000$ | $0.489$ | $0.135$ |
| Household deposits | $P$ | $0.578$ | $0.125$ | $-0.144$ | $-0.142$ | $-0.868$ | $0.162$ |
| Household deposits | $O$ | $0.024$ | $0.145$ | $-0.006$ | $-0.000$ | $-0.010$ | $0.189$ |

Under full information the three innovations move consumption at date 0
by $0.165$, $0.000$, and $0$, and reserves are bought at date 0 itself:
$0.751$ after the endowment innovation and $1.000$ after the noise
inflow.

Three features of the table are properties of the model at these values.

- **A noise inflow hardly moves the basis under the delay.** Foreign
  deposits fall almost one for one, because their demand is elastic.
  The basis mostly reflects household deposit demand and the endowment.
- **The household deposit innovation has the largest gap between $P$
  and $O$.** At these variances the posterior reads a rise in deposit
  demand as a noise inflow of $0.86$ dollars and an endowment fall of
  $0.86$ dollars. Private agents share that reading, so consumption
  falls at date 0 itself.
- **The oracle's reserve stock at date 1 is close to the
  full-information stock at date 1**, which is $1.501$ after the
  endowment innovation and $0.505$ after the noise inflow.

Coefficients of (SB-6) and long-run consumption:

| | $b_S$ | $b_E$ | $m_S$ | $m_E$ | $e_S$ | $e_E$ |
|---|---|---|---|---|---|---|
| Case 1 | $-5.37$ | $17.95$ | $-1.21$ | $6.91$ | $0.603$ | $1.758$ |
| Case 2 | $-0.74$ | $57.79$ | $-0.18$ | $17.07$ | $0.966$ | $2.762$ |

| Long-run $\tilde c$ per dollar | Case 1, $P$ | Case 1, $O$ | Case 1, $FI$ | Case 2, $P$ | Case 2, $O$ | Case 2, $FI$ |
|---|---|---|---|---|---|---|
| Endowment | $0.16499$ | $0.16493$ | $0.16501$ | $0.79229$ | $0.79217$ | $0.79206$ |
| Noise inflow | $-0.00019$ | $-0.00011$ | $0.00022$ | $0.00045$ | $0.00061$ | $0.00094$ |
| Household deposits | $0.00066$ | $-0.00019$ | $0$ | $0.00155$ | $-0.00019$ | $0$ |

**Signs of the first-date coefficients.** The source expects
$\alpha_B>0$ and $\alpha_{BE}>0$: for the same appreciation, a premium
calls for a larger purchase. The signs of (SB-6) were computed on a grid
of 400 points: $\rho_y\in\{0.5,0.9,0.99,0.999\}$,
$\rho_n\in\{0,0.5,0.9,0.99\}$, $\rho_\mu=0.7$, and the standard
deviations of the noise and liquidity innovations each at
$\{0.1,1/3,1,3,10\}$ times the one percent of the cases above.

| Sign | Points of 400 | Where it fails |
|---|---|---|
| $b_S<0$ | 348 | $\rho_y=0.999$, and $\rho_y=0.99$ with $\rho_n=0$ |
| $b_E>0$ | 300 | $\rho_n=0$ (88 of 100 points); 12 points with $\rho_y\geq0.99$ |
| $e_S>0$ | 400 | Nowhere |
| $e_E>0$ | 304 | The noise standard deviation at most $0.37$ times that of household deposit demand, at every persistence |
| $m_E>0$ | 400 | Nowhere |

The source's signs hold on most of the grid and not on all of it. A
purchase against an appreciation fails when the endowment is close to
permanent. Full information itself sells dollars then, by the condition
after (FI-23). A larger purchase at a premium fails when the noise
position lasts one date. The purchase is made one date late, when none
of the position remains. $e_S>0$ at every point: an appreciation is
expected to continue. Where $e_E>0$, less of it is expected to continue
at a premium.

## 5. What was checked and what was not

The checks are two temporary scripts in `scripts/temporary/`. Neither is
part of the pipeline. `check_second_best.py` produced every number in
Section 4 and checks the algebra of Section 3 against the first-order
system. `check_second_best_loss.py` produced the numbers on the loss
(SB-L) in this section. Neither shows that the system, the definition
(SB-0), the loss (SB-L), or any input is right.

**Checked: the algebra of Section 3.**

- Markets were cleared date by date from (L3) to (L10), with (L4) in the
  form of Section 3.1 and the settings of (SB-3) and (SB-4), over 2,000
  dates of random innovations in each case. The outcome agrees with
  (SB-1) and (SB-5) to $10^{-14}$, for the paths $P$ and $O$.
- The same paths, in levels, leave residuals in the exact conditions
  (E1) to (E8) that fall by a factor of four when small shocks are
  halved. (E5) holds exactly. For (E7x) in case 2 the factor is 6.6 at
  the illustrative shock size and approaches four only as the shocks
  shrink. The expectation in (E7x) was evaluated at the expected
  exchange rate and an expected basis of one.
- The signal surprises $u_t$ show no correlation with lagged surprises
  or lagged posterior means beyond sampling error. The largest is
  $0.025$ in 20,000 dates.
- (SB-7) agrees with the gain $K_0$.

**Checked: remarks 1 and 2 of Section 1.2.** All of it is in the
first-order system, in the two cases of Section 4.3.

- Markets were cleared date by date under (SB-0) and under (SB-C), over
  2,000 dates of random innovations, for the paths $P$ and $O$. The
  outcomes agree with the two plans to $10^{-14}$, and so do the
  settings with (SB-3) and (SB-4) as amended in remark 2.
- The expected loss was computed from the plans. Simulated losses over
  150 paths of 150 dates agree with it within sampling error.
- The loss under (SB-C) relative to the loss under (SB-0), counting the
  part that depends on policy:

  | | $w=0$ | $w=1$ | $w=10$ |
  |---|---|---|---|
  | Case 1, $O$ | $0.524$ | $0.908$ | $0.995$ |
  | Case 1, $P$ | $0.540$ | $0.911$ | $0.995$ |
  | Case 2, $O$ | $0.518$ | $0.805$ | $0.964$ |
  | Case 2, $P$ | $0.760$ | $0.854$ | $0.955$ |

  On the path $P$ the loss has a second part, the variance of the error
  about full-information consumption given the prices. No policy changes
  it. With $w=0$ it is 6 times the part that depends on policy in case 1
  and 260 times in case 2, so (SB-C) lowers the whole loss by 6.4
  percent in case 1 and by 0.09 percent in case 2.
- After an endowment innovation of one dollar on the path $O$ in case 1,
  with $w=0$, the gap of consumption from full information is $0.0130$
  at date 0 and $-0.0001$ afterwards under (SB-0). Under (SB-C) it is
  $0.0069$ at date 0, $-0.0063$ at date 1, and $0.0002$ afterwards.
  Dollar reserves for date 1 rise by $2.088$ instead of $1.496$, and
  the two stocks are within $0.02$ of each other from date 2 on.
- With $w=0$, $h_t$ has the sign opposite to the consumption gap of
  date $t$ at 99 percent of the 2,000 dates in case 1 and on the path
  $O$ in case 2, and at 85 percent on the path $P$ in case 2.
- The first-date coefficients of (SB-6) under (SB-C) with $w=0$ are
  $(b_S,b_E)=(-12.60,\,50.11)$ in case 1 and $(-1.20,\,95.59)$ in case
  2. Under (SB-0) they are $(-5.37,\,17.95)$ and $(-0.74,\,57.79)$.
- Dollar reserves were set once for consumption one dollar above what
  traders expected. Consumption at every later date fell by $0.0302$
  dollars, a present value of $-0.511=-\theta_0$. On the path $O$ the
  derivative of the loss agrees with $-2\beta\theta_0g_t/\bar c$.

**Not checked.**

- The first statement of remark 1, that (SB-0) minimizes (SB-L) when
  the prices of date $t$ and the expected present value of consumption
  are given. It is an argument from $\beta R^{\$}=1$, not a computation.
  The same holds for the case $\bar d^f=0$.
- That no plan does better than (SB-C) under commitment. (SB-C) is the
  best plan with one level for $t+1$ and one level for the later dates.
  That later departures cannot help is an argument, not a computation:
  the prices at $t$ depend on the plan only through
  $\mathbb E_t^P[c_{T,t+1}]$, the expected present value of consumption
  does not depend on the plan by (SB-1), and with $\beta R^{\$}=1$ the
  loss over the later dates is then smallest on a flat path.
- Commitment in the liquidity instruments. (SB-C) keeps the expected
  basis at one. A plan with another expected basis needs the private
  conditions of Section 3.1 derived again.
- The policy of a policymaker who minimizes (SB-L) and cannot commit
  (remark 2).
- Uniqueness. The check builds one equilibrium, in which the expected
  exchange rate is the one implied by (SB-2). Whether (SB-3) and (SB-4)
  admit another was not examined.
- The size of the approximation error. Consumption is a martingale, so
  it drifts from the steady state: by up to 8 percent in case 1 and 38
  percent in case 2 over 2,000 dates. The first-order system is then
  used far from the point of approximation.
- The persistence parameters and the variances. No number in Section 4
  is an estimate.
