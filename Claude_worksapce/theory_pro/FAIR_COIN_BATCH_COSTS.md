# Fair-coin cost of the scheduled batch sampler

For a fair coin \(F_k=2k/(2^{1/k}-1)\), so \(F_k/k^2\to 2/\log2\). The theorem compares this scale with actual expected cost using absolute constants. The following outward-rounded intervals evaluate the actual sampler with fresh batches \(k,2k,4k,\ldots\) on \(U_2\). The rightmost column records the first batch whose entire remaining expected cost was bounded geometrically.

| \(k\) | Expected oracle draws | Expected draws divided by \(k^2\) | First omitted batch |
|---:|---:|---:|---:|
| 2 | [5.2460042, 5.2460043] | [1.3115010, 1.3115011] | 256 |
| 4 | [28.6484712, 28.6484713] | [1.7905294, 1.7905295] | 2,048 |
| 8 | [133.0765259, 133.0765261] | [2.0793207, 2.0793208] | 8,192 |
| 16 | [561.4262244, 561.4262248] | [2.1930711, 2.1930712] | 32,768 |
| 32 | [2296.2530534, 2296.2530549] | [2.2424346, 2.2424347] | 131,072 |

**Interval calculation — proved.** For \(n\ge k\) scheduled, put \(u=n-k\) and \(J\sim{\rm Binomial}(u,1/2)\). The larger residual cell has the larger re-insertion increment, yielding
\[
 D(j)=\binom{\max(j,u-j)+k}{k}+\binom{\min(j,u-j)}{k}.
\]
By the fixed-position identity, summing over the two possible output labels gives
\[
 A_n=2^{1-n}\binom nk\sum_{j=0}^u\binom uj/D(j),
 \qquad
 \mathbb E T=\sum_{r\ge0}2^r k\prod_{\ell<r}(1-A_{2^\ell k}).
\]
The product uses the independent fresh batches, including every failed draw. For the numerical interval, each retained sum term is rounded downward to the grid \(2^{-112}\), grouping \(j\) with \(u-j\). An upper bound adds one such grid unit per grouped term and also twice the **exact** omitted binomial probability. To verify the latter factor, \(D(j)\ge\binom{\lceil u/2\rceil+k}k\). Each of the \(k\) ratios in \(\binom nk/\binom{\lceil u/2\rceil+k}k\) is at most \(2\), since \(n-r=u+k-r\le2(\lceil u/2\rceil+k-r)\) for \(0\le r<k\). Thus \(2^{1-k}\binom nk/D(j)\le2\). All computations retain exact rational lower and upper bounds for each batch acceptance and reach probability.

For \(n-k\ge8k^2\), since \(\|U_2\|_k\ge1/2\), every subsequent batch satisfies the all-input bound \(\rho\le5/12\) of §2.1 in C1_C6_INTEGER_PROOF.md. Its failure probability is at most \(5/17\). If \(r_n\) denotes reach probability of this first omitted batch, its remaining cost contribution lies between \(n r_n\) and \(\sum_{j\ge0}n r_n(10/17)^j=(17/7)n r_n\). The script combines interval bounds for \(r_n\) and the previously paid prefix and rounds displayed values outward in base ten. It stops only when the unrounded cost interval width is at most \(10^{-7}k^2\). The run costs, finite \(k\) and implementation identified here are what these enclosures establish. The known-binary gambler's-ruin implementation has different running costs. No estimate of the optimum over all universally exact samplers, or asymptotic limit for the batch sampler, is inferred from fitting these five points.

**Reproduction.** Run python3 -B fair_batch_verify.py to regenerate fair_batch_receipt.json. All probability and cost enclosures use Python integers and fractions. Only the supplemental printed \(F_k/k^2\) reference column uses Decimal approximations.
