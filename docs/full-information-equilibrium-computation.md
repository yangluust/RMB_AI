# Full-information equilibrium: computation draft

**Status:** draft for Yang Lu's review. This comparison accompanies the
[equilibrium working document](equilibrium-working-document.md).

## 1. The equilibrium systems side by side

Both models have perfect foresight and peg the offshore basis at one.
Bahaj and Reis supply paths for offshore reserves $M_t$ and dollar
reserves $B_t^{\$}$. They solve for the dollar exchange rate, foreign
deposits, and the reserve ratio. In the full-information model here,
policy fixes the reserve ratio at $\bar x$ and maximizes domestic
household utility. The solution gives the consumption path, foreign
deposits, and the dollar reserves needed to implement that path.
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
| Condition selecting the consumption path | Together, (21)–(23) and the boundary conditions determine $S_t$ and hence $c_t$ for the supplied policy paths. | The household welfare problem (FI-6) selects $c_t$. Under the present value and admissibility conditions below, this gives (FI-9). |

**Reading the foreign deposit row.** Both formulas use the same
exchange rate term $R^{\$}S_{t+1}/S_t$. Reis's deposit return $R_t^d$
can vary with the reserve ratio and the domestic interest rate. In this
draft, both are fixed, so the deposit return is $\bar R^d$. Reis takes
the path of $\Gamma_t$ as given in §2.6. The draft fixes the underlying
liquidity preference $\gamma$, so its numerator still moves with
$S_{t+1}$. The two demand equations coincide when
$R_t^d=\bar R^d$ and $\Gamma_t=\gamma R^{\$}S_{t+1}$.

### Three equations for three unknowns at each date

Reis's Proposition 1 solves for three constant quantities on a balanced
growth path, with deposits expressed relative to output. The system below
solves for three quantities in levels at each date, given the previous
date's positions and the full exogenous paths. Future exogenous values
enter through coefficients computed before solving.

**Inputs.** Read $\beta,\iota,y_{NT},\gamma,R^{\$},\bar x$ and the
paths of $y_{T,t}$, $n_t$, and $\mu_t$ including their continuation.
Take $B_{-1}^{\$}$, $d_{-1}^f$, $n_{-1}$, and $R_{-1}^d$ as initial
values. For the configured liquidity cost function, set
$K=\iota y_{NT}$, $\bar\psi=(1-\sqrt\beta)(1+\bar x\sqrt\beta)$, and
$\bar R^d=(1-\bar\psi)/\beta$.

**Known coefficients.** Compute wealth $W$ once and compute the weights
$w_t$ from the noise path and inherited positions.

$$
\begin{aligned}
W &= R^{\$}B_{-1}^{\$}
      +\sum_{j=0}^{\infty}\frac{y_{T,j}+\gamma}{(R^{\$})^j},\\
w_0 &= 1+\frac{R_{-1}^d(d_{-1}^f+n_{-1})-n_0}{K},\\
w_t &= 1+\frac{\bar R^d n_{t-1}-n_t}{K}\qquad(t\geq1).
\end{aligned}
$$

**Solve for $(c_t,d_t^f,B_t^{\$})$.** Use $F_t=d_t^f+n_t$ and
$R_{t-1}^d=\bar R^d$ for $t\geq1$. At each date, solve the rows in
order.

$$
\begin{aligned}
w_t c_t
  &=(1-\beta)W(\beta R^{\$})^t
    &&\text{Household welfare},\\
\left(1-\beta\bar R^d\frac{w_t}{w_{t+1}}\right)c_t d_t^f
  &=\gamma K
    &&\text{Foreign deposit demand},\\
B_t^{\$}-R^{\$}B_{t-1}^{\$}
  &=y_{T,t}-c_t+\frac{c_t}{K}
       (F_t-R^d_{t-1}F_{t-1})
    &&\text{Balance of payments}.
\end{aligned}
\tag{FI-10}
$$

The first row implies $c_{t+1}/c_t=\beta R^{\$}w_t/w_{t+1}$.
Substituting this into foreign deposit demand gives the second row, so
its forward term is fully determined by the known weights. Recover
$S_t=K/c_t$, $d_t^h=\mu_t/\bar\psi$, $D_t=d_t^h+d_t^f+n_t$,
and $M_t=\bar xD_t$.

**Conditions for this direct solve.** Use $R^{\$}>1$, convergent
present values, a continuation with $(R^{\$})^{-T}n_T/S_T\to0$,
and the proposed terminal condition $(R^{\$})^{-T}A_T\to0$, where
$A_T=B_T^{\$}-F_T/S_T$. Check $W>0$, $w_t>0$, a positive bracket in
the second row, and $D_t>0$ at every date. The derivation in Section 3
explains when the welfare solution applies and how to interpret a failed
check.

This is the contemporaneous allocation in Section 2 of the
[model source](intervention-incomplete-information-source.md). The
configuration supplies the full paths of $y_{T,t}$, $n_t$, and $\mu_t$.
Equations (2), (3), corrected (5), (6), and (7) supply the exact private
conditions. Equations (8), (10), and (11) provide first-order comparisons
under their stated assumptions.

### Why the systems differ

- **The policy experiment changes which variables are given.** Reis
  varies reserve supply and lets the reserve ratio respond through
  deposit clearing. Here reserve supply adjusts to hold the ratio fixed.
  This moves deposit clearing out of the three equations used to solve for
  $(c_t,d_t^f,B_t^{\$})$. The household welfare equation takes its place.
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

## 2. Recovering prices, deposits, and reserves

Full-information policy chooses $x_t=\bar x$, $\lambda_t=\bar\lambda$,
and hence $E_t=1$, $\psi_t=\bar\psi$, $R_t^d=\bar R^d$ at every date.
For a candidate consumption path, equations (2), (6), and reserve policy give

$$
S_t=K/c_{T,t},\qquad d_t^h=\mu_t/\bar\psi,\qquad
D_t=d_t^h+d_t^f+n_t,\qquad M_t=\bar xD_t.
\tag{FI-1}
$$

With $E_t=E_{t+1}=1$, the exact foreign-investor condition is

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
$\kappa=\gamma R^{\$}/(R^{\$}-\bar R^d)$, as in Section 2.1.

Let $F_t=d_t^f+n_t$. Given the inherited $B^{\$}_{-1}$,
$F_{-1}=d^f_{-1}+n_{-1}$, and $R^d_{-1}$, equation (7) determines
the dollar-reserve stock needed to implement the candidate path:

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

## 3. Deriving the welfare equation

Equations (FI-1) to (FI-5) recover the other variables from an
admissible consumption path. Policy chooses that path by maximizing
domestic household utility

$$
\max_{\{c_{T,t},B_t^{\$},d_t^f\}_{t\geq0}}
\sum_{t=0}^{\infty}\beta^t\iota\log c_{T,t},
\tag{FI-6}
$$

subject to (FI-2), (FI-4), the inherited positions, and all admissibility
conditions. The nontradable and household liquidity utility terms are
fixed by the supplied paths and (FI-1). To implement the source's
no-Ponzi argument, the draft proposes a zero discounted terminal net
asset value, $\lim_{T\to\infty}A_T/(R^{\$})^{T+1}=0$. A finite horizon
computation should state its continuation or terminal asset treatment
and check convergence as the horizon increases. The selected terminal
reserve level affects the consumption path.

### A present value budget for the draft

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

### A direct solution when the deposit constraints are slack

If every $w_t>0$ and $W>0$, the log objective and (FI-8) give the
candidate

$$
c_t^*=\frac{(1-\beta)W}{w_t}(\beta R^{\$})^t.
\tag{FI-9}
$$

The first-order condition makes $q^t w_t c_t^*$ proportional to $\beta^t$.
The present value budget fixes the constant of proportionality at
$(1-\beta)W$. Log utility is strictly concave. With convergent utility and
the stated continuation, (FI-9) is the unique optimum if it satisfies the
deposit and other admissibility conditions at every date.

In particular, let $z_t=c_t-a c_{t+1}$. Check $z_t>0$. If
$\mu_t/\bar\psi+n_t<0$, aggregate deposits are positive only when
$z_t<\gamma K/(-\mu_t/\bar\psi-n_t)$. These are linear inequalities in
consumption. If (FI-9) violates a strict deposit constraint, any
admissible candidate still permits small budget-preserving changes of
consumption at any two dates. Each such change affects only finitely many
strict inequalities. At an optimum the marginal utility per dollar of
present value must therefore be equal across all dates, which gives
(FI-9) again. Under the positive-weight assumptions, a failed deposit
check rules out an attained optimum with the stated strict constraints.
Check feasibility separately before drawing any conclusion about the
existence of admissible paths. Nonpositive weights require separate analysis.

For a first check, set $n_t=0$ and $\beta R^{\$}=1$. Then consumption
is constant from date 1 onward and $w_0>1$ when inherited foreign
deposits are positive. In that case policy chooses lower date-zero
consumption because higher consumption appreciates the currency and
raises the dollar repayment on that inherited position. A stationary
Reis allocation with fixed policy paths can satisfy the private
equations and still differ from this welfare optimum.

## 4. Inputs and the basis peg

Use [`full-information/parameters.yaml`](full-information/parameters.yaml),
[`full-information/initial-conditions.yaml`](full-information/initial-conditions.yaml),
and [`full-information/exogenous-path.yaml`](full-information/exogenous-path.yaml).
Every required `null` must be supplied before a run. The source supplies no
numerical values. Let $K=\iota y_{NT}$ and $R=1/\beta$. Require
$0<\beta<1$, $\iota,y_{NT},\gamma,R^{\$}>0$, $0<\bar x<1$,
$y_{T,t}>0$, and $\mu_t>0$. Both $n_t$ and $B_t^{\$}$ may have either sign.
All computed consumption, prices, household and foreign deposits, aggregate
deposits, CNH reserves $M_t$, and gross returns must be positive.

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

### Liquidity cost function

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

The parameter config selects the following member of the class.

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
\qquad 0<\bar\psi<1,\quad R^{\$}>\bar R^d.
\end{aligned} \tag{FI-0}
$$

The last inequality ensures a positive foreign return gap at constant
consumption. It allows $R^{\$}$ and $1/\beta$ to differ.
The selected form (FI-C) gives closed forms for the parity point and
the required cost values.

$$
\bar\lambda=\frac{1-\sqrt\beta}{1-\bar x\sqrt\beta},\qquad
\phi(\bar x,\bar\lambda)=(1-\sqrt\beta)(1-\bar x),\qquad
\bar\psi=(1-\sqrt\beta)(1+\bar x\sqrt\beta).
\tag{FI-0a}
$$

For any $0<\beta,\bar x<1$, this gives a unique
$0<\bar\lambda<1$ and $0<\bar\psi<1$; the configured $R^{\$}$ must
still satisfy $R^{\$}>\bar R^d$.

## 5. Checking the stationary benchmark

Reis §4.1 provides targets for checking the stationary private equations.
At a chosen $S$ and $n=0$, form $Y=y_{NT}+S y_T$, target $D/Y$ and
$d^f/D$, and set $M=\bar xD$. Given the draft's own $\bar\psi$ and
$a$, the matching coefficients are $\mu=\bar\psi(D-d^f)$ and
$\gamma=(1-a)d^f/S$. Choose $B^{\$}$ from stationary (FI-4) for this
check. Reis's fitted liquidity cost and reserve remuneration give
different wedges, so matching his deposit targets requires recalculating
these coefficients for the draft.

For the foreign demand check, specialize Reis (22) to constant prices
and divide by $Y$. The April 2026 version's equation (27) has a typo
confirmed by Yang Lu. Its left side is printed as $d^f/(Yx)$ and should
read $d^f/Y$, as follows from (22) using the same definition of $\Gamma$.
The [published version, equation (29)](https://researchonline.lse.ac.uk/id/eprint/141134/1/1-s2.0-S0164070426000467-main.pdf#page=6)
uses $d^f/Y$.

## 6. Computation and reporting

1. Validate the three config files and solve (FI-0). Stop on a failed
   domain, parity, or admissibility check.
2. Compute the coefficients listed with (FI-10) and solve its three rows
   in order. Check the conditions stated with that system. If a condition
   fails, assess the welfare problem and admissibility as described in
   Section 3.
3. Recover and check the remaining variables with (FI-1) and (FI-5). Check the
   residuals of source (2), (3), corrected (5), (6), and (7), the present
   value check (FI-7), and positivity. Report absolute and scaled residuals
   at configured tolerances.
4. Save $c_{T,t},S_t,E_t,x_t,\lambda_t,\psi_t,R_t^d,d_t^h,d_t^f,n_t,
   D_t,M_t,B_t^{\$},A_t$ and the reserve changes. Record config hashes,
   solver status, horizon, continuation treatment, and boundary checks.
5. First check the stationary private equations against Reis (22), (26),
   and (28) with unit growth, $n=0$, and translated parameters. Compare small
   deviations with (5′), (8), (10), and (11) only under the assumptions
   behind those approximations.

The source does not prove existence or uniqueness. Report numerical failure
as such, not as proof that no equilibrium exists. This draft contains no
numerical results and starts no further pipeline round or stage.
