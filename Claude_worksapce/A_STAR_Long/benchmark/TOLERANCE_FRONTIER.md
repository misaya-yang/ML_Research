# When does fractional sharpness actually cost more?
## Exact minimax cost–risk on a hidden-weight family

**Result.** On a known balanced two-tier shape, the minimum worst-case output TV at **every** deterministic source budget is an exact posterior decision value. Its asymptotic curve has collision plateaus: for `α=2.75, ρ=2`, spending enough to get double evidence cannot get below **7.0587pp** TV, even with optimal adaptation and known support. Getting below that threshold requires `Ω(M^(2/3))` queries. At that scale even **zero TV** is attainable under the shape promise. The unrestricted `Ω(M)` result is consequently a real universality cost, not an inevitable cost on that instance once shape is supplied. This is a theory result and controlled stress test, **not** a claim about actual LLMs belonging to the promised family or GPUs accelerating it.

## Model and exact minimax theorem

The support is `M` public disjoint pairs of labels. The unknown parameter is which label is high independently in each pair; arbitrary fixed orientations `σ∈{0,1}^M` are allowed. In each pair the probabilities are `θ/M` and `(1−θ)/M`, with common **known** `θ=ρ/(1+ρ), ρ>1`. No score, orientation or labels' probabilities are given. The sampler may use internal randomness and arbitrary adaptation. The estimand is TV of the **output law**, not error of an estimated histogram. Let `H_t=ρ^t/(1+ρ^t)`; the desired escort law gives each pair exactly `1/M` total and the high tier mass `H_α`. For a tape of length `n`, let `D_n=max_i |c_(i,0)−c_(i,1)|`. For all orientations the law of `D_n` agrees.

**Proposition 1 (optimal risk at every budget).** Among all almost-surely delivering algorithms with at most `n` paid draws from the unknown law, the minimum over algorithms of worst-case TV is
`
R*_n = [H_α − E(H_(D_n))]_+.
`
Here n is a cap, not a conditional-on-completion budget. An algorithm promising exactness may be able to deliver at a finite cap on this finite shape family even though that is impossible for noninteger α over arbitrary binary p.

*Proof, lower.* Put a fair independent prior on each pair's orientation. A true transcript, including early stopping and algorithm randomization, multiplies the odds that label x is high by exactly `ρ^(c_x−c_mate)`; selection/stopping uses only the paid tape and independent coins. Padding any ≤n sampler with unread draws gives another equivalent observation of n draws. Given it, the posterior that its selected label is high is no larger than `H_(D_n)`. For each orientation, TV ≥ target high-tier mass minus sampler high-tier mass. Average this inequality over the prior and use nonnegative risk.

*Proof, attainability.* Choose a leader of a pair with largest absolute imbalance, with uniform ties. If all imbalances are zero choose uniformly among all labels. This realizes the posterior maximum. It is equivariant to pair permutations and swaps; within each fixed orientation their stabilizer acts transitively on the high labels and separately on low labels. Its output law is therefore uniform within both tiers, and its high mass `B_n=E(H_(D_n))` is the same for every orientation. If `B_n≤H_α`, this law realizes the lower bound. Otherwise mix this sampler with uniform, selecting the stronger one with probability `(H_α−1/2)/(B_n−1/2)`, giving exactly the target law. If outputs must have appeared in the tape and n≥1, in the all-zero imbalance case use the first drawn label (whose posterior high score is 1/2) and substitute one raw source draw for uniform in the mixture, with floor `H_1`; α>1 ensures the same bracket. At n=0 this witnessed version cannot deliver. All known rational/computable power probabilities can be flipped with exact arbitrary precision; the code uses rational input ρ and α and rational comparisons for the real-valued mixture coin.

## Collision transitions and the expected-cost staircase

**Proposition 2 (hard cap with exact leading constant away from boundaries).** Let j≥2 be integer, `n/M^(1−1/j)→t>0`, and `κ_j=[θ^j+(1−θ)^j]/j!`. Then
`
B_n → H_(j−1) + (H_j−H_(j−1))(1−exp(−κ_j t^j)).
`
If `H_(j−1) < H_α−ε < H_j`, the optimal deterministic cap for worst-case TV ≤ε is
`
n*(ε) ~ M^(1−1/j) · {−log[1−(H_α−ε−H_(j−1))/(H_j−H_(j−1))]/κ_j}^(1/j).
`
At equality of a step do not substitute a divergent constant into this asymptotic; finite-n formula remains exact, and expected stopping below treats equality.

*Proof.* Let `Y_j` count pairs receiving exactly j draws all to the same label. Its r-th falling factorial moment is
`
(M)_r (n)_(jr)/(j!)^r · M^(−jr) [θ^j+(1−θ)^j]^r · (1−r/M)^(n−jr)
  → [κ_j t^j]^r.
`
Thus Y_j converges to Poisson with this mean (factorial-moment convergence to the determinate Poisson law). Probability any pair gets at least j+1 draws is at most `choose(n,j+1) M^(−j)=o(1)`; outside that event D≥j iff Y_j>0. For Y_(j−1), the same first two factorial moments give a diverging mean and relative variance tending to zero, so D≥j−1 with probability tending to one. This proves the two-level limit. Monotonicity of `B_n` follows from taking extra IID draws or treating `B_n` as the optimal Bayes score; use two fixed t values bracketing the unique interior limit to get the cap constant.

**Proposition 3 (expected calls, including tolerance boundaries).** Let `j` be the smallest integer in `{0,…,ceil(α)}` with `H_j≥H_α−ε`. For j=0, zero draws suffice with the known support. For j≥1, minimax expected calls are `Θ_(α,θ,ε)(M^(1−1/j))`. This is an asymptotic in M with α, θ, ε fixed; constants can deteriorate when a tolerance approaches a step. A witness-only model requires at least one draw.

*Lower.* For `d=H_α−ε−H_(j−1)>0`, the posterior argument applied to the stopped tape implies
`Pr(D_T≥j)≥d/(1−H_(j−1))=:b` under the uniform prior. If j≥2, for every N, `Pr(D_T≥j) ≤ Pr(T>N)+choose(N,j) Σ_x p_x^j` by padding, with the latter factor orientation independent. Choosing N=c M^(1−1/j) and c small gives `Pr(T>N)≥b/2`; the prior mean, hence worst orientation mean, is at least `Nb/2`. If j=1, merely `Pr(T≥1)≥b` suffices.

*Upper.* Read until a pair imbalance first hits ±j, return that leader. The chosen label's posterior is then exactly H_j; by equivariance the **whole** output law is q_j for every orientation. For a cost bound, deliberately split the continual tape into independent Poisson-length blocks with mean `λ=M^(1−1/j)` for analysis only. Conditional on all prior data and an orientation, in each pair choose the sign agreeing with its current imbalance (tie arbitrary). Its probability is at least `(1−θ)/M`. Independent Poisson splitting gives probability ≥ `e^(−λ/M)(λ(1−θ)/M)^j/j! ≥ c/M` in each pair of exactly j such draws with none to the opposite label. Any such pair implies hitting the boundary this block (or earlier), and the pair events are conditionally independent. Block success probability ≥`1−exp(−c)>0`; charging entire last block gives O(λ) expected draws. If H_j overshoots H_α, mix with the policy at level j−1 to give an exact sample; otherwise H_α−H_j≤ε. Fresh independent tape for each output gives IID, unlike a generic continued chain.

**What remains if ρ is not given.** For the same shape with a uniform unknown ratio in a known compact `ρ∈[1+δ,R₀]`, an exact expected-order upper bound follows nonconstructively. Stop on the first collision of *pair identities* and check whether the two signs match; indices are independent of within-pair draws given orientations and the match probability is the same `s=θ²+(1−θ)²` for all pairs and orientations. This gives a fresh IID s-coin for `O(√M)` mean raw calls. The convex interpolation weight between q_floor(α) and q_ceil(α) is analytic and strictly inside (0,1) on this compact s interval: `θ=(1+√(2s−1))/2` and denominator nonzero (δ>0). [Nacu–Peres](https://arxiv.org/abs/math/0309222) gives an exponentially fast s-coin factory there. Then run the selected imbalanced-stop policy on fresh labels. When ceil(α)≥2 the paid ratio estimation does not worsen the exact complexity exponent. Not a numerical route until a working factory is pinned; the code uses the known-ratio result above. This does not claim the tolerance staircase with an unknown ratio and permits no shape extrapolation.

## Numerical proof stress, not application evidence

At `ρ=2, α=2.75`: target high mass `0.87058654`; levels 0,1,2,3 have masses `.5, .66666667, .8, .88888889`. Their TV gaps are **37.059, 20.392, 7.059, 1.830 pp**; 3 is an overshoot and can be corrected to zero by mixing with level 2. For `ε=.10,.03,.01,0`, optimal hard-cap constants in front of `M^(.5),M^(2/3),M^(2/3),M^(2/3)` are respectively **2.333, 2.223, 2.741, 3.053**.

[Frozen CPU receipt](receipt.json): 1,536 replicates for each of 16 cap cells, M=48/192/768/3072, fixed t=1.5/2.5 at j=2/3. At M=3072 the four average Rao–Blackwell posterior high scores were .7264 / .7753 / .8134 / .8502 versus asymptotic .7285 / .7768 / .8152 / .8515. Disagreement here includes finite-M error; Monte Carlo does not prove the theorem. Independent exact-enumeration tests cover 51 triples and all orientations, stopped-path posteriors, and fractional coin arithmetic.

At this largest M, 512 repetitions per within-promise arm: first-level-two rule averaged **95.46** calls for 7.06pp TV; first-level-three **526.58** calls for 1.83pp TV; exact mixture **441.31** calls for 0 TV. Rounding and sampling q_2 or q_3 via the published collision-map CFTP took **254.57 / 2229.98** calls with the same respective risks. CFTP+Mendo is approx. 160,147 expected draws (renewal identity with measured CFTP candidate mean); direct early rejection + Mendo ~6.74M analytically. These are charged draws, **not timing**; the specialized winner is given shape-assisted information and therefore does not beat unrestricted competitors on a common information contract. The theorem's optimal comparator is not CFTP: it is **any** algorithm with the same shape promise, including Bayes-optimal use of every observed pair and arbitrary adaptation.

The standalone compare-to-prior receipt [prior_exact_cpu.json](prior_exact_cpu.json) additionally runs the previous collision2, calibrated, and joint exact code with **all** raw draws charged and 128 uncensored outputs per arm/size. At M=3072, the promised sampler uses 433 mean draws versus 20,869 / 42,293 / 24,573 for those three. This quantifies the size of the assumption's advantage, **not** a fair same-information win against universal algorithms. Source hashes and RNG seeds are retained.

## Prior art and decision

- [Exact Probability Powering from Samples Alone at the Collision Scale](https://openreview.net/forum?id=KegWkHURAG) gives the fixed-integer exact scale and the revised fractional CFTP+Mendo construction. [Archived revision discussion](https://acceptodds.com/papers/iclr2027-31517) is used for author reply fidelity where OpenReview blocks retrieval. Here the sample-only **approximate sampler risk** is an explicit function of paid cap and public structural side information, not another integer exact sampler or another asymptotic acceptance gate.
- [CALM §5](https://arxiv.org/html/2510.27688v1#S5) gives exact/approximate temperature sampling; do not claim first use of approximations or temperature. [Acharya et al.](https://arxiv.org/abs/1408.1000) and [Settling the Sample Complexity of Rényi Entropy Estimation](https://arxiv.org/abs/2610.10389) concern estimating a scalar symmetric functional on unknown laws; orientation is irrelevant to their estimand and central to powered output TV. No exhaustive priority claim; an indistinguishability/posterior proof on a structured family alone is a supporting contribution, not guaranteed acceptance.
- **No extra GPU sweep just to reproduce this frontier**. Existing CALM four-arm data are censored exact-algorithm timing, not target-TV receipts; some historical 4096-label histograms have no collisions and cannot identify the paired promise or stable powered tail. A meaningfully distinct GPU study needs a user-visible predeclared tolerance for a property of an **uncensored reference output law**, or independently verified exploitable shape. No estimating target from the same cheap-arm draw budget. Existing empirical rounding, empirical power, CFTP+Mendo, and the fastest previous full-label arm all get the same distinct dev tuning and paid total raw/physical budget. For any empirical distribution, `--calm-populations` reports exact-TV of rounded integer laws and **oracle** mixture approximation on that frozen table only; that optimistic ceiling cannot select real-world policies.
- **Preregister now, but don't launch absent a decision**: take a fixed semantic/decision target from the independent teams, preselect `ε` (e.g. .03 only if downstream loss ≤3pp for every bounded observable is actually required) and an event with an unambiguous material threshold. Confirm at least ~1/3 of development contexts show separated *uncensored strong* reference versus cheap approximation enough to matter; independent holdout prompt-level paired error bound. If the cheap integer or robust empirical baseline is already within tolerance, do not use a slower exact method to sell throughput. If no cheap arm achieves tolerated error but exact passes while paying a material call/elapsed gap, earned value is reliable calibrated output, not generic correctness. If only a censored slope or a synthetic win is positive, report theory+negative practical verdict.

## Reproduce
```sh
python3 -B test_frontier.py
python3 -B frontier.py --reps 1536 --out receipt.json
python3 -B frontier.py --quick --calm-populations /path/to/frozen/old/populations --out diagnostic.json
# If provided, include the previous fully exact generic GPU-suite algorithms in the CPU oracle:
python3 -B compare_exact.py --out prior_exact_cpu.json
```
