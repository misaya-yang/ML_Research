# Exp7 denominator audit

**The old 2× target is impossible against the lower certificate the script
actually divides by.** That certificate is `(1−β)R`, not the true optimum.
This is separate from proving or disproving competitive ratio ≤2 against OPT.

For alpha=2.75, use one head of probability .01 and 10^9 equiprobable
remaining labels. R=100.0552537232. An exactly returned label must have
appeared at least three times (finite transcripts with fewer copies
contradict universal exactness as its mass tends to zero). If the output
is the head with probability q_h, Wald's identity gives p_h E[T] >= 3 q_h.
This certifies E[T] >= 299.9999999836, or **11.99337×** the old denominator.
As head=1/m and tail cardinality m^4, this lower ratio approaches 12.

```bash
python -c 'a=2.75; h=.01; n=10**9; z=lambda s:h**s+n*((1-h)/n)**s; r=z(a-1)/z(a); l=3*h**(a-1)/z(a); print(r,.25*r,l,l/(.25*r))'
python -c 'from exp7_constant_gap import gate_ratio; m=10000; n=m**4; g,f=gate_ratio("11/4",[1/m,(1-1/m)/n],[1,n]); print(f["R"],f["mu_k"],g)'
```

The inner-oracle `gate_ratio` has sharp all-law supremum
`2k/(1−β)` for k>=2: substitute `mu_k<=k/Z_k^(1/k)` and norm monotonicity
in the exact cost identity; a point mass attains equality. The high-R
head-plus-tiny-tail family above also approaches the same constant.
For alpha=2.75 this is 16, so the old finite-grid observations at high R
cannot be read as upper bounds.

For an actual comparison, retain the old column for provenance but also
use the joint sensitivity lower certificate in
[WALD_CONSTANTS.md](../A_STAR_Long/core/WALD_CONSTANTS.md) and the
[GPT proof](../theory_pro/gate_theory.md). The latter supplies a candidate
uniform certificate <27.17 for the specific square CFTP kernel; its proof
and numerical checks are distinct from the search results. This is still
not a 2× guarantee. In the archived quick receipts, the largest reported
26.19 in its bin comes from a two-head law; the row's displayed argmax
instead identifies the phase-1 gate-ratio winner (a different law).
Do not attribute a phase-2 maximum to the phase-1 argmax.
