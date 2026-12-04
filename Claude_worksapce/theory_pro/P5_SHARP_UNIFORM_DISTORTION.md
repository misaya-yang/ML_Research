# The largest possible overestimate from the upper-integer formula

Let $h\ge2$ be an integer, $0\le d<1$, $a=h-d$, $Z_t=\sum_i p_i^t$ and $R=Z_{a-1}/Z_a$. Let $F_h$ be the integer instance functional. For $m=\max_i p_i$, $s=Z_h^{1/h}$ and $q=m^h/Z_h$, its diffuse branch is $h/(s-m)$ at $q\le1/2$. Its majority branch is $m^{-1}\max\{h,h^2/[1+\log(q/(1-q))]\}$ at $1/2<q<1$. At a point mass it is $h$.

**Theorem.** The worst possible factor by which $F_h+dR$ overestimates the optimal mean is, uniformly in both parameters,
\[
 \frac{1+d\log h}{1400}
 \ \le\
 \sup_{p:\,R(p)<\infty}
 \frac{F_h(p)+dR(p)}{\mathrm{OPT}_{a}(p)}
 \ \le\
 3001(1+d\log h).
 \tag{1}
\]
Here the supremum includes every finite law. All algorithms in the definition of the pointwise optimum must be exact on all countable inputs. The entire separation can occur with just two distinct positive masses. The construction includes sequences with $d\downarrow0$ and $d\log h\to\infty$.

## Universal inequality

We establish $F_h\le3000(1+d\log h)\,\mathrm{OPT}_a(p)$. We use three elementary stopped-sampling bounds. The first is $\mathrm{OPT}_a\ge dR$ when $d>0$. To see this, a path returning label $i$ must have observed $i$ at least $h$ times, since changing its mass to $\epsilon\downarrow0$ would otherwise give the path positive mass of order $\epsilon^j$ for some $j<a$, against a target of order $\epsilon^a$. Under a tilt multiplying $p_i$ by $t>1$ and renormalizing, the ratio of the output probabilities at $i$ is $t^a/[1+(t^a-1)q_a(i)]$. Conditional on this output, the stopped likelihood ratio is $t^{N_i}/[1+(t-1)p_i]^T$. Jensen and $N_i\ge h$ give
\[
 \mathbb E[T\mid i]\log[1+(t-1)p_i]
 \ge d\log t+\log[1+(t^a-1)q_a(i)].
\]
Divide by $t-1$ and take $t\downarrow1$, then average over $i$. The point-mass case follows from the witness directly.

Second, the same witness implies a first $h$-collision lower bound. With $A=(h!)^{1/h}/Z_h^{1/h}$, the union bound on equal tuples gives $\Pr(\tau_h\le n)\le(n/A)^h$. Summing the positive complementary bound and comparing the left rectangles with the integral gives $\mathbb E\tau_h\ge A h/(h+1)\ge h/(e Z_h^{1/h})$. The last inequality follows from $\log h!\ge h\log h-h+1$ and $e^{1/h}\ge1+1/h$.

Third, write $F_a$ for the same piecewise functional with $a$ replacing $h$. For $a\ge2$ one has $\mathrm{OPT}_a\ge(\log2/12)F_a$. In the diffuse branch this is the one-atom tilt derivation at the end of the companion counterexample proof. It applies at every diffuse input. In the majority branch, put $b=\log(q_a(i)/(1-q_a(i)))$ for a maximum atom $i$ and tilt it by $z=-2b/a$. Its output-indicator KL is $b\tanh(b/2)$ and its one-step input KL is bounded by $m\min(2b/a,2b^2/a^2)$. The ratio is at least $\tanh(b/2)\max(a,a^2/b)/(2m)$. Using $\tanh(b/2)\ge b/(2+b)$ and $a\ge2$ bounds the ratio below by $\max(a,a^2/(1+b))/(4m)$. At integer $d=0$ the established integer theorem gives the same required inequality directly.

For $h=2$ let $s=Z_2^{1/2}$. In the diffuse branch $F_2\le2/[(1-1/\sqrt2)s]$. In the majority branch $m>s/\sqrt2$ implies $F_2\le4\sqrt2/s$. Thus $F_2\le7/s$ in both branches, and the collision bound suffices. Point masses are immediate for all $h$. Henceforth take $h\ge3$, $0<d<1$, and a non-point-mass law. Then $a\ge2$.

Define
\[
 D_t=\log\sum_i(p_i/m)^t,\qquad \rho=mR.
\]
Hölder interpolation at $a$ between $a-1$ and $h=a+d$ gives
\[
 0\le D_a-D_h\le d(D_{a-1}-D_a)=d\log\rho .
 \tag{2}
\]
Indeed $a=[h+d(a-1)]/(1+d)$. On the diffuse branch $D_h\ge\log2$ and $F_h=h/[m(e^{D_h/h}-1)]\le h^2/(m\log2)$. On the majority branch $F_h\le h^2/m$. Consequently if $d\rho\ge h^2$, the bound $\mathrm{OPT}_a\ge dR$ already gives $\mathrm{OPT}_a\ge(\log2)F_h$.

Assume $d\rho<h^2$. Equation (2) implies
\[
 D_a\le D_h+2d\log h+d\log(1/d)
 \le D_h+2d\log h+1/e\le D_h+h .
 \tag{3}
\]
The last step uses $2\log h+1/e\le h$ for $h\ge3$. Put $L=1+d\log h$.

* If $D_h\ge h$, the collision inequality gives $\mathrm{OPT}_a\ge(1-e^{-1})F_h/e$.
* If $\log2\le D_h<h$, then $D_a\le2h$, $D_a/a\le3$, $D_a/D_h\le3L$, and the powered target at $a$ is diffuse. The elementary inequality $e^x-1\le e^3x$ for $0\le x\le3$ yields
  \[
  F_a\ge e^{-3}\frac{a^2}{mD_a}
      \ge\frac{4e^{-3}}{27L}F_h .
  \]
  Here $a\ge(2/3)h$ and $F_h\le h^2/(mD_h)$.
* If $D_h<\log2$ and $D_a\le\log2$, then both top atoms are majorities, allowing equality at the endpoint for the real-order formula. For a strict majority at both exponents, write $b_t=-\log(\sum_{j\ne i}(p_j/m)^t)$. Since $b_a\le b_h$, one has $F_a\ge(a/h)^2F_h$. At equality $D_a=\log2$, use the next case.
* If $D_h<\log2\le D_a$, (3) gives $D_a\le2L$ and $D_a/a\le3$. Here $F_h\le h^2/m$ and $F_a\ge (2e^{-3}/9L)F_h$.

Using $\mathrm{OPT}_a\ge(\log2/12)F_a$, all cases give the claimed factor 3000. For the smallest displayed constant, $(\log2/12)(4e^{-3}/27)>1/3000$. Adding $dR\le\mathrm{OPT}_a$ gives the upper side of (1).

## Attainment by one family

For each $h\ge32$ use the same law at all $d$,
\[
 N=h^h,\qquad m=(1+h^{h-1})^{-1},\qquad
 p_0=m,\qquad p_j=m/h\quad (1\le j\le N).
\]
At every real power $a=h-d$ its powered relative partition sum is $1+h^d$. Write $D=\log(1+h^d)$. A single rule taking only $h,d$ as inputs is universally exact and obeys
\[
 \mathbb E T\le345\,\frac{h^2}{mD}\qquad(0<d<1).
 \tag{4}
\]
Use the two-rate batch and the pilot in the companion proof. Take $b=\lceil8h/m\rceil$ and $n=h+\lceil12h^2/(mD)\rceil$. The pilot identifies the largest atom with probability at least $1/2$. Given a correct pilot, in the weighted occupancy proof replace $1+\sqrt h$ by $1+h^d$. For $j=h-1,h$ the ratios become
\[
 \frac{s_j}{M_j}=(1+h^d)^{1/j},\qquad
 \frac{v_{*,h}}{M_h}=h^{d/h}/m\le2/m,\qquad
 \frac{v_{*,h-1}}{M_{h-1}}=1/m .
 \]
All the occupancy estimates therefore apply to these batch sizes, giving success at least $1/[2(1+1/\Gamma(d))]$ on a correct pilot. The two possible verification costs are each bounded above in expectation by $h/m$ on every pilot outcome. The inequality $\Gamma(1+d)\ge\int_1^\infty e^{-s}\,ds=1/e$ gives $1/\Gamma(d)\le ed\le e$. Each attempt has mean cost at most $b+n+h/m\le23h^2/(mD)$, using $D\le h$, $h\ge32$ and $m\le1$. Repetition costs at most $4(1+e)$ such attempts in expectation. This gives (4). A matching lower bound of order $h^2/(mD)$ follows directly from the diffuse real-order KL bound as $D/a\le1$.

Since $F_h=h/[m(2^{1/h}-1)]\ge h^2/(2m\log2)$, (4) gives a ratio at least $D/(690\log2)$. The bound $D\ge\max(\log2,d\log h)\ge(\log2)(1+d\log h)/2$ proves the lower side of (1) for $h\ge32$ and $d>0$. At $d=0$, or for $2\le h<32$, the point mass gives ratio at least one, sufficient for (1).

The theorem quantifies exactly the worst overestimate by the candidate, up to absolute factors. The inverse ratio and a two-sided expression for every individual spectrum are separate open questions.
