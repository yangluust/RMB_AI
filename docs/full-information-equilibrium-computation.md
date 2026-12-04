# Full-information equilibrium: computation draft

**Status:** draft for Yang Lu's review. This is separate from the four-stage
pipeline and does not start another round or change an accepted section of
[`equilibrium-working-document.md`](equilibrium-working-document.md).

## Scope

Use the contemporaneous full-information allocation in Section 2 of
[`intervention-incomplete-information-source.md`](intervention-incomplete-information-source.md).
Agents and policy know the entire path of $y_{T,t}$, $n_t$, and $\mu_t$.
The computation reads that path from a config file, so $\mathbb E_t^{FI}$
evaluates the supplied future path. The model calculation is therefore
perfect foresight.

Use the **exact** private-sector equations (2), (3), corrected (5), (6), and
(7). The shock-response formulas (8), (10), and (11) are first-order
benchmarks, not exact identities for arbitrary exogenous paths. The delayed
rules (4) and (12), the filter, and the reference level $\bar S$ do not
apply to this benchmark.

The full-information policy chooses consumption to maximize domestic
household utility, as specified below. Dollar reserves implement the chosen
path through the balance of payments.

## Inputs and admissibility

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

### A class and the selected member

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

The parameter config selects this explicit member of the class:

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

The last inequality is the positive foreign-return gap at a constant
consumption path; it does not assume $R^{\$}=1/\beta$.
For the selected form (FI-C), the parity point and the required cost
values have closed forms:

$$
\bar\lambda=\frac{1-\sqrt\beta}{1-\bar x\sqrt\beta},\qquad
\phi(\bar x,\bar\lambda)=(1-\sqrt\beta)(1-\bar x),\qquad
\bar\psi=(1-\sqrt\beta)(1+\bar x\sqrt\beta).
\tag{FI-0a}
$$

For any $0<\beta,\bar x<1$, this gives a unique
$0<\bar\lambda<1$ and $0<\bar\psi<1$; the configured $R^{\$}$ must
still satisfy $R^{\$}>\bar R^d$.

## Exact conditional equilibrium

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

The exact external-asset identity is an independent residual check:

$$
\begin{aligned}
A_t&=B_t^{\$}-F_t/S_t,\\
A_t&=R^{\$}A_{t-1}+y_{T,t}-c_{T,t}
 +F_{t-1}\left(\frac{R^{\$}}{S_{t-1}}
                  -\frac{R^d_{t-1}}{S_t}\right).
\end{aligned} \tag{FI-5}
$$

The last term contains the return gap and the revaluation of inherited
foreign CNH liabilities. Do not drop it in an exact computation. Calculate
$\Delta B_t^{\$}$ and $\Delta M_t$ as differences of the resulting stocks;
do not set them equal to the isolated-shock formulas (8) or (11).

## Selecting consumption

Equations (FI-1) to (FI-5) give an exact **conditional equilibrium** for
any admissible consumption path, with $B_t^{\$}$ as the residual policy.
They do not select one path. The owner's chosen full-information closure is
the domestic household objective

$$
\max_{\{c_{T,t},B_t^{\$},d_t^f\}_{t\geq0}}
\sum_{t=0}^{\infty}\beta^t\iota\log c_{T,t},
\tag{FI-6}
$$

subject to (FI-2), (FI-4), the inherited positions, all admissibility
conditions, and the full-information no-Ponzi/transversality condition used
in source Section 2.1. The nontradable and household-liquidity utility
terms are fixed by the supplied paths and (FI-1). A zero discounted terminal
net-asset value,
$\lim_{T\to\infty}A_T/(R^{\$})^{T+1}=0$, is the proposed operational
transversality check. Equation (10) is only a first-order benchmark; this
optimization need not imply a consumption martingale when
$\beta R^{\$}\ne1$. A
finite-horizon numerical implementation must state its continuation or
terminal-asset treatment and check horizon convergence. An arbitrary
terminal reserve level changes the allocation.

## Computation and reporting

1. Validate the three config files and solve (FI-0). Stop on a failed
   domain, parity, or admissibility check.
2. Solve (FI-6) for the configured path and continuation.
3. Evaluate (FI-1), (FI-3), (FI-4), and (FI-5) in date order. Check the
   residuals of source (2), (3), corrected (5), (6), and (7), along with
   positivity. Report absolute and scaled residuals at configured tolerances.
4. Save $c_{T,t},S_t,E_t,x_t,\lambda_t,\psi_t,R_t^d,d_t^h,d_t^f,n_t,
   D_t,M_t,B_t^{\$},A_t$ and the reserve changes. Record config hashes,
   solver status, horizon, continuation treatment, and boundary checks.
5. For small deviations around an admissible steady state, compare with
   (5′), (8), (10), and (11) as diagnostics, not proofs.

The source does not prove existence or uniqueness. Report numerical failure
as such, not as proof that no equilibrium exists. This draft contains no
numerical results and starts no further pipeline round or stage.
