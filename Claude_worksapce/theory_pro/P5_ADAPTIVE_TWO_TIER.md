# A single sampler attains the whole two-tier phase diagram

Fix $h\ge32$, $0<d<1$ and $a=h-d$. For $0\le\theta\le d$, let
\[
 N=\lceil h^{h-\theta}\rceil,\quad m=(1+N/h)^{-1},\quad
 p_0=m,\quad p_j=m/h\ (1\le j\le N),\quad D=\log(1+N/h^a).
\]
One algorithm taking just $h,d$ and IID labels is exact on every countable input and satisfies
\[
 \mathbb E T\le 5400\,\frac{h^2}{mD}
 \quad\text{simultaneously at every }\theta\in[0,d].
\]
Since $D\asymp1+(d-\theta)\log h$, this matches the stopped-KL lower bound in the [phase diagram](P5_REVERSE_SEPARATION.md). The sampler knows neither the number of labels, their names, the value of $\theta$, nor their positive masses.

## Rule

On every attempt draw until some label has occurred $K=32h$ times. Write $\tau$ for the number drawn, $i_*$ for that label, and set
\[
 \widehat m=K/\tau,\qquad
 \widehat D=\log\left(1+\max\left\{1,\frac{h}{\widehat m h^a}\right\}\right),
 \qquad n=h+\left\lceil\frac{72h^2}{\widehat m\,\widehat D}\right\rceil.
\]
Independently run the [two-rate batch](P5_ARBITRARY_SPECTRA_COUNTEREXAMPLE.md) at size $n$, assigning rate $\widehat m$ to $i_*$ and rate $\widehat m/h$ to every other label. Restart with a fresh pilot after rejection. Each pilot, batch, and clock is almost surely finite at any countable input. Given the pilot, the batch has a positive probability of success, with its output subprobability a common scalar multiple of $p_i^a$. Averaging and restarting gives universal exactness. For a computable exponent, one may round a real $x$ to any integer in $[x,x+2]$ by first approximating $x$ to absolute error $1/4$ and taking the ceiling after adding $1/4$. This avoids testing exact equality at an integer. All bounds below allow this version. Arbitrary real exponents use the parameter-coin convention.

## Probability of choosing the correct label

Write $U=\tau m/K$, $B=N/h^a\ge1$, so $D=\log(1+B)$. The time to $K$ occurrences of the actual largest atom has mean $K/m$, hence $\mathbb E U\le1$.

Let $n_-=\lfloor K/(2m)\rfloor$ and $n_+=\lfloor2K/m\rfloor$. The head's count after $n_-$ draws has mean at most $K/2$. Exponential Markov applied to $2^{\mathrm{count}}$ bounds the probability of reaching $K$ by $(\sqrt e/2)^K$. At $n_+$ its expected count is between $2K-1$ and $2K$ and its variance is at most $2K$. Chebyshev bounds the probability of failing to reach $K$ there by $2K/(K-1)^2\le8/K$. Each smaller atom has expected count at most $2K/h$ by $n_+$. The factorial bound and a union bound give
\[
 \Pr(\text{some smaller atom reaches } K\text{ by }n_+)
 \le h^h(2e/h)^{32h}
 \le [32(6/32)^{32}]^{h} <(1/8)^h .
\]
The middle inequality holds because $h(6/h)^{32}$ decreases for $h\ge32$. These three failure probabilities sum to less than $1/2$. Thus with probability at least $1/2$ the winner is the actual head and $1/2\le U\le2$.

## Success and complete cost

On the good event both rates are the same multiple $C=1/U\in[1/2,2]$ of the true masses on the support. Also
\[
 \frac{h}{\widehat m h^a}=\frac{U(N+h)}{h^a}\le4B,\qquad
 \widehat D\le\log(1+4B)\le3D .
\]
Therefore $n-h\ge12h^2/(mD)$. In the weighted occupancy calculation the two order weights are now multiplied by $C^{-d}$ and $C^{1-d}$. Each multiplier is at most $2$. Hence the expected residual envelope is at most $4(1+1/\Gamma(d))(n)_h Z_a$. Formula (4) in the batch proof shows that on this event the chance of success is at least $1/[4(1+1/\Gamma(d))]$. Unconditionally it is at least $1/[8(1+e)]$.

For every value of the pilot, $\widehat D\ge\log(1+BU)$. If $U\le1$, concavity gives $\log(1+BU)\ge U\log(1+B)=UD$. If $U>1$, monotonicity gives $\log(1+BU)\ge D$. It follows that
\[
 \mathbb E\frac{U}{\widehat D}
 \le\frac{\mathbb E[\max(1,U)]}{D}\le \frac2D .
\]
The pilot costs at most $32h/m$ in expectation, and the independent batch at most $h+2+144h^2/(mD)$, including the optional safe rounding. A first-clock invocation has conditional mean cost at most $dh/\widehat m$, whose unconditional mean is at most $h/m$. Every second-clock invocation has mean cost at most $h/m$, since all proposed true masses are at least $m/h$. These upper bounds include wrong-pilot attempts. As $D\le\log(1+h)\le h$, the attempt mean is at most $180h^2/(mD)$. Independence between attempts yields expected full cost at most $8(1+e)$ times this quantity, as asserted.
