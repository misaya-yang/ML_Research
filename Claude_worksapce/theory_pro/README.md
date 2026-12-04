# Exact probability powering at and between integer exponents

Let $p$ be an unknown law on a countable alphabet, $Z_s=\sum_xp_x^s$, $q_s(x)=p_x^s/Z_s$, and $R=Z_{\alpha-1}/Z_\alpha$. A sampler receives IID labels and may compare them for equality. It must terminate almost surely and sample the specified law on every input. We count every source draw. Internal randomness is free. Real exponents are parameters. Ordinary implementations use computable exponents with the correct integer branch supplied. Write $\mathrm{OPT}_s(p)$ for the pointwise infimum over these universal samplers.

Integer powering and fractional powering have different costs on flat distributions. On $N$ equally likely labels, the cost is governed jointly by the order of the required collision and the distance to the next integer. With $h=\lceil\alpha\rceil$ and $d=h-\alpha$, the scale is
\[
                    \frac{hN}{N^{1/h}-1}+dN .
\]
This identifies the full crossover even when both $h$ and $\alpha$ vary with $N$. At a fixed noninteger exponent one needs linearly many draws. At $\alpha=3-1/N$ one needs order $N^{2/3}$. At a fixed support of size two, increasing the integer power costs order $h^2$. The same upper-integer functional plus $dR$ extends to every geometric distribution with absolute constants. The complete characterization for arbitrary spectra and varying exponents remains open.

## Proposed theorem order

1. **Uniform phase diagram, PROVEN.** Put $H_h(N)=hN/(N^{1/h}-1)$ for $N\ge2$. For every $\alpha>1$,
   \[
   \frac{H_h(N)+dN}{145}\le\mathrm{OPT}_\alpha(U_N)\le64H_h(N)+4dN .
   \]
   A single sampler independent of $N$ achieves $60000(H_h+dN)$ on every uniform law and is exact on every countable law. The tighter upper bound concerns the infimum over universally exact samplers; choosing its batch size and clock scale affects efficiency only. At a point mass the exact optimum is $h$. [Complete proof](uniform_phase.md)
2. **Integer instance complexity and tensorization, PROVEN.** Define $m=\max_xp_x$, $s=Z_k^{1/k}$ and $a=(m/s)^k$. If $a\le1/2$, set $F_k=k/(s-m)$. If $1/2<a<1$, set $F_k=m^{-1}\max\{k,k^2/[1+\log(a/(1-a))]\}$. At a point mass set $F_k=k$. For all integers $k\ge2$ and $M\ge1$, the optimal expected number of draws for $q_k^{\otimes M}$ lies between $MF_k/12$ and $265MF_k$. A shared procedure may use all previous draws. A one-atom tilt supplies all the lower bounds and KL divergence for the required output law is additive in $M$. The best uniform-over-inputs overhead relative to the first collision grows linearly in $k$, between $k^2/(2k-1)$ and $192ek/7$. [Integer proof](C1_C6_INTEGER_PROOF.md) · [Product and hard-budget proof](P6_JOINT_OUTPUTS.md)
3. **All powers on regular spectra, PROVEN.** On every geometric law $p_j=(1-r)r^j$, the pointwise optimum is comparable to $F_h(p)+dR(p)$ with absolute constants. On finite laws whose largest and smallest positive masses have ratio at most $B$, the same holds with constants depending only on $B$. The algorithm need not know $B$ or $r$. The proof gives explicit constants and a more general sufficient condition. A separate discrete construction bounds the general cost at fixed $h$ by a term involving the log spread of atom masses under $q_{\alpha-1}$. At $h=2$ a fixed heavy-tailed law has finite integer cost and infinite mean at every noninteger power strictly between one and two. [All-order theorem](all_h_regular_spectra.md) · [Discrete construction and countable endpoint](phase_boundary.md) · [Geometric endpoint argument](geometric_corollary.md)
4. **Fractional cost identity, lower bound and minimal order, PROVEN.** Let $\alpha=k+\beta$ with $0<\beta<1$, $K_k$ the integer proposal's cost and $\mu_r$ the mean time to the first order-$r$ collision. The stopped gate has exact mean
   \[
      rR+(r/\mu_r)^\beta (Z_k/Z_\alpha)K_k.
   \]
   Every universal sampler satisfies
   \[
      E T\ge dR+\alpha\sum_{p_x>0}q_\alpha(x)^2/p_x .
   \]
   At $r=k$ the gate has cost at most $k(1+B_k)R$ for CFTP with mean at most $B_k\mu_k$. One explicit $B_k$ is $(k+2+\log(k-2+k^k))/d_k$ for $k\ge2$, with $d_k$ given by (3) of the CFTP comparison. At $k=1$ use $2R$. In the fixed-order architecture, $r=k$ is minimal for the all-input rate. At $r<k$, the worst case over $R\le u$ has exponent $1+\beta(\alpha-1-r)/[r(\alpha-2)]$. The two-head separation shows what is lost by allowing the independent gate to see only raw match bits. [Exact formulas and proof](gate_theory.md) · [Finite worst-case constants](finite_order_constants.md) · [Two-head separation](phase_boundary.md)
5. **Cost of the specified collision-map CFTP, PROVEN.** The worst uniform-support exponential growth base of its mean map count is $2.083988804\ldots$. The upper exponential rate over arbitrary laws is at most $e^{2/e}=2.087065229\ldots$. For squares, its all-input mean map count is below $4.921$ and the resulting order-two Wald sampler at $\alpha=11/4$ costs less than $27.17\,\mathrm{OPT}$. [CFTP rates](CFTP_EXPONENTIAL_RATE.md) · [Square guarantee](gate_theory.md)
6. **Hard-budget delivery, PROVEN.** With exactly $kM$ available draws, the greatest possible probability of delivering a conditionally exact $M$-vector is $Z_k^M$, on every input. This refutes a proposed universal match to the disjoint-witness counting upper bound. At a point mass the fractional product optimum is also known, namely $\lceil\alpha M\rceil$. [Integer hard budgets](P6_JOINT_OUTPUTS.md) · [Fractional point mass](fractional_pointmass_batch.md)

## Verdicts and reconciliation

Three independent Astra Max runs examined the integer and joint-output claims, the fractional boundary, and the Wald gate and fixed-order claims. The uniform phase result has three derivations: a discrete split of the negative-binomial series, a discrete shared-envelope construction, and the two-clock construction above. Only the last supplies the absolute constants in Theorem 1 here. Cross-checking the first two on finite catalogues exposed no disagreement about the rate. The following distinctions changed the conclusions drawn from the input materials.

| Item | Verdict | Qualification, counterexample or result |
|---|---|---|
| C1 | **PROVEN** for the sandwich; **GAP** in the runtime gloss | The fair-coin $2/\log2$ is the leading coefficient of $F_k/k^2$. At $k=32$, the doubling sampler costs $2296.253054$ draws, or $2.242435k^2$. [Certified cost intervals](FAIR_COIN_BATCH_COSTS.md) |
| C2 | **PROVEN** for nonintegers; integer extension **FALSE** | The witness exponent is $\lceil\alpha\rceil-\alpha$. At $\alpha=2$ on $U_{1024}$ the ICLR sampler uses at most 691 mean draws, below $R=1024$. |
| C3 | **PROVEN** with a collision-scale proposal | The stopped block gives a coin proportional to $p_x$. Applying Mendo yields one proportional to $p_x^\beta$. Its actual competitive ratio can diverge as $\alpha$ varies. |
| C4 | **PROVEN** for CFTP plus fresh matches at fixed $\alpha>2$; identification with original CALM **FALSE** | On the specified long-tail family the former costs order $m^{1+\beta}$, unrestricted OPT costs order $m$, and CALM with all-equal groups costs order $m^\alpha$. For $k=1$ raw match thinning is within $2R$. |
| C5 | **PROVEN** with architecture and fixed-order quantifiers | Smallest all-law order $k$. Uniform-only threshold $\lceil k\beta\rceil$. The factor $rR$ precludes an upper constant uniform over all larger $r$. |
| C6 | **PROVEN** at fixed parameters; uniform-in-parameters reading **FALSE** | The true all-order uniform scale is $H_h+dN$. Integer $kN^{1-1/k}$ misses the large-$k$ regime $Nk^2/\log N$. |
| P2 | **PROVEN** overlap; broader priority **UNVERIFIED** | Comparator Lemma 3 supplies the stopped expectation; Łatuszyński et al., Lemma 2.1, gives the identical thresholding operation; Mendo gives the outer power factory. [Prior work](prior_work_and_lean.md) |
| P3 | **PROVEN** phase diagram; requested $\beta$-independent $cN$ **FALSE** | Setting $d=1/N$ and $h=3$ gives a universally exact sublinear upper. |
| P4 | **FALSE** as a uniform Wald guarantee; **GAP** at fixed $11/4$ against true OPT | A point mass has OPT/$dR=12$ at $11/4$. The fixed-exponent certificate is now 27.17. The true ratio at this exponent could be smaller. |
| P5 | **GAP** on arbitrary spectra | Absolute constants on every uniform and geometric law, also on bounded mass-ratio families for fixed bound. Fixed noninteger $\alpha$ gives $\Theta_\alpha(R)$ on all laws. |
| P6 | **PROVEN** for expected integer product cost; hard-budget match **FALSE** in general | At $U_2$, $k=2$, $n=2M$, the maximal delivery is $2^{-M}$, whereas the clipped disjoint-witness union bound is one for $M\ge2$. The general intermediate-budget frontier is open. |

For the strong reading of P4 there is a direct proof against the **actual optimum**. Take $N=10^{12}$ and $\alpha=3-1/N$. Every order-two Wald implementation pays at least $2N$, while Theorem 1 gives $\mathrm{OPT}\le192N/9999+4$. The ratio exceeds 104. Along this sequence the lower bound on the ratio diverges. Separate fixed-$11/4$ examples in gate_theory.md test certificates: at $N=2048$ the ratio to the strongest of the three repository certificates is at least 10.6949. This last comparison cannot lower-bound the ratio to OPT.

## Verification and open questions

**CHECKED NUMERICALLY.** The integer enumerator checked 216 rational laws across support sizes 1 through 8 and orders 2 through 6, with 3,024 one-batch evaluations and 72 product checks. The stopped-coin enumerator checked 420 identities. The independent window construction passed 108 exact output-coordinate checks; a separate series construction passed 48. Finite CFTP checks included 210 pair laws and 20 uniform chains. On the one-head sharpness family at $\alpha=7/2,r=2$, the measured log slope of the excess cost was 0.0833333340 against the proved $1/12$. On 120,000 fully sampled outputs with $p=(1/2,1/3,1/6)$ and $\alpha=11/4$, the two-clock mean was 20.99705 draws against 20.99008534 predicted, with standard error 0.04790. The observed frequencies were (0.726250, 0.238442, 0.035308), against (0.726401, 0.238191, 0.035407). All numerical results concern specified algorithms. [Scripts and receipts](verification/)

All eight scripts were rerun from the assembled verification directory and reproduced the eight saved outputs byte for byte. Each Python program emits its receipt to standard output. In the verification directory run python integer_verify.py, verify_phase.py, check_gate.py, check_window.py, check_regular.py, cftp_verify.py, fair_batch_verify.py and uniform_gamma.py separately with Python 3. The scripts use the standard library, NumPy, SciPy and mpmath as applicable. The short Monte Carlo rows in verification_receipt.txt are ancillary to its exact rational checks; the 120,000-output run is in uniform_gamma.json.

| Open issue | Next mathematical test |
|---|---|
| **CONJECTURED** extension of $F_h+dR$ beyond regular spectra | In the one-head plus intermediate-tail example of phase_boundary.md §“Limitation”, the candidate has unbounded weighted log spread. Either construct a gate with separate scales for rare output labels or derive a lower certificate that pays for the extra spread. The example alone settles neither direction. |
| Sub-ten ratio at fixed $\alpha=11/4$ | Jointly optimize the proposal cost and a lower bound distinguishing several tilted atoms. The one-atom conditional certificates already fail to certify ten at a finite uniform input. |
| Worst all-law CFTP exponential base | Track pairs of unequal-mass atoms after their first failed merger. Bounding every future pair by the worst single-block pair loses the difference between the two proven bases. |
| Delivery with slack above $kM$ | Extend the minimal-budget count-by-output-word coefficient argument to leftover histograms of size $n-kM$, and test the resulting positive polynomial constraints on two-label laws. |

Detailed audits of the pinned input files and the three-theorem Lean 4 plan appear in [the source audit](source_audit.md) and [the formalization plan](prior_work_and_lean.md). All PROVEN labels denote mathematical proofs. The new theorems have not been formally compiled in Lean.
