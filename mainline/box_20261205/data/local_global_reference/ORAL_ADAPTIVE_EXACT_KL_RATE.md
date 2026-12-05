# One eventual-exact algorithm attains the unknown instance's sharp batch deadline rate

**Known finite alphabet, unknown source, no nominal design point input.** Fix a computable α>1 and D≥2 names. Write g(p)_i=p_i^α/Σp_j^α, Q_p^M=Mult(M,g(p)) for the **count vector**; shuffle it uniformly to obtain the ordered IID word. For every source, including boundary laws, the algorithm below is a.s. finite and has exactly that ordered law. For every fixed strictly positive p, its total raw cost satisfies
```
T_M/M → Γ(p)  in probability,  Γ(p)=sup_{r>0,r≠p} KL(g(p)||g(r))/KL(p||r).
```
One input-independent family works at every such p; it uses paid samples to choose its design center and rate. The result concerns a fixed finite alphabet as M grows, not uniform finite-M performance near a vanishing atom, expected cost, GPU speed, or conditional-on-time equality. The rare long repair can be arbitrarily expensive. The [finite-simplex fixed-center theorem](ORAL_SHARP_FINITE_EXACT_DEADLINE.md) and [its strong converse](ORAL_RAW_RATE_STRONG_CONVERSE.md) are complementary. Here is an independent multiplicative domination proof with explicit room for pilot error. This is an existence construction: lattice tables, extrema over the simplex and the repair may be computationally exorbitant.

## 1. Computing a stable upper estimate of the rate

Use D−1 natural coordinates with θ_D=0. Given an interior design vector u, put v=g(u) and tilt u_θ,i=u_i exp(θ_i)/Σu_j exp(θ_j). Its escort is the tilt of v by αθ. Define A_u(θ)=log Σu_i exp(θ_i)−E_u θ. The ratio at u equals A_v(αθ)/A_u(θ). On rays θ=t w, ||w||=1,w_D=0, the endpoints of this ratio are
```
t↓0: α² Var_v(w)/Var_u(w);    t↑∞: α(max w−E_v w)/(max w−E_u w).
```
Both limits are uniform over directions and over u in any fixed compact interior set. Near zero this follows from a uniform third-order log-mgf expansion and a uniformly positive score variance; at infinity log Σu_i exp(t w_i)=t max w+O(|log min u_i|) and max w−E_u w is uniformly positive by compactness. The ratio continuously extends to the compact set of directions and compactified radial parameters [0,∞]. Its supremum Γ is finite and continuous in u in the interior, bounded above and away from zero on each interior compact. It is computable there for computable u,α: control the two radial tails by these effective Taylor and log-sum-exp bounds (positive minimum-coordinate and variance bounds available from u), and maximize the resulting effectively uniformly continuous function on a compact set. The t=0 endpoint gives ΓΣ_u≽α²Σ_v in first D−1 natural coordinates, Σ_x=diag(x)−xxᵀ dropping the last coordinate. Sending a single rival r_i→0 with its normalized complement fixed gives Γ(u)u_i≥α v_i for every i.

## 2. The fast branch for a varying interior center

Set δ=M^(−.01), R=M^.06 and L=M^.08. Choose an upward numerical bound Γ̂∈[Γ(u),Γ(u)+δ] and n=ceil(M(Γ̂+δ)); denominators below use this actual deterministic n for the center. The primary fast-stage clock uses n fresh raw rows, excluding the independent pilot introduced below. Let C be the first D−1 raw counts, y a D−1 target type (the last coordinate always fills the total). Define
```
Sx=n Σ_u,   Sy=M Σ_v,   Dxy=αM Σ_v,
B=Dxyᵀ Sx⁻¹,  V=Sy−B Sx Bᵀ,   W=Sx−Dxy Sy⁻¹ Dxyᵀ=Sx−α²MΣ_v.
```
On each compact interior set, n~M uniformly, W≽cδM I and V≽cδM I: the squared maximum singular value of Sx^(−1/2)Dxy Sy^(−1/2) is at most Γ(u)/(n/M). Thus both conditional Gaussian covariances are positive. If C lies within the R√M window about nu, draw y by componentwise rounding N(Mv+B(C−nu),V); otherwise abstain. Retain y only if valid, in the R√M window about Mv, and all full coordinates satisfy C_i≥ceil(ā y_i)+1 for a rational upper ā∈[α,α+M⁻²]. These are subprobability rows; define K(c,y) as the retained conditional cell probability and F_p(y)=Σ_c Mult_p(n;c)K(c,y). Integer windows/centers can be rounded using rational approximations with O(1) displacement. The final coordinate of a typical vector deviates by at most (D−1) times the window. On each compact, n u_i−αM v_i≥cδM≫R√M, so the explicit multiplicity guard excludes no typical pair for large M. It protects against unchecked finite-M and boundary divisions for arbitrary pilot outputs.

**Uniform global domination.** We claim
```
sup_{p>0, y: valid} F_p(y)/Q_p^M(y) ≤1+o(1)
```
uniformly for design u in each interior compact (the actual competitor p need not lie there). At u, for all typical c, Stirling's formula makes Mult_u(n;c) equal to the centered Gaussian density φ_Sx(c−nu) times 1+o(1), with log error O((1+R³)/√M); likewise Q_u^M(y) versus φ_Sy(y−Mv). For each retained pair, rounding a unit lattice cell in the forward conditional Gaussian costs a multiplicative 1+o(1) relative to its center density: the exponent changes by O(R/(√Mδ)+1/(Mδ)). Gaussian joint factorization then gives
```
Mult_u(n;c) K(c,y)/Q_u^M(y) ≤ (1+o(1)) φ_W(c−nu−α(y−Mv)).
```
The inequality covers deleted cells. It is local in *types*, but uniform and multiplicative, not an absolute TV guarantee.

Write p=u_θ. Under this change of law the same ratio for (c,y) is multiplied by
```
exp{ θ·z − S(θ) },  z=c−nu−α(y−Mv),
S(θ)=nA_u(θ)−M A_v(αθ) ≥δM A_u(θ).
```
If ||θ||≤L/√M, S(θ)=½ θᵀWθ+O(L³/√M)=½ θᵀWθ+o(1) uniformly. Sum the displayed Gaussian envelope times exp(θ·z) over the *entire* integer lattice, completing the square. The unnormalized mgf is exp(½ θᵀWθ) times a shifted periodized normal. By Poisson summation that periodization is bounded by 1+Σ_{k∈Z^(D−1)\{0}}exp(−2π² kᵀWk)=1+O(exp(−cδM)), uniformly in the shift. This establishes the ratio upper bound on the central range.

For larger ||θ||, do not bound the unrestricted mgf: all retained z satisfy ||z||≤C R√M. The already proved bound at θ=0 bounds the summed untilted mass ratio by 1+o(1). Uniformly on design compacts, A_u(θ)≥c min(||θ||²,||θ||) (positive-definite cumulant Hessian for ||θ||≤1; convexity along rays extends the linear lower bound for ||θ||≥1). Thus the positive exponent C R√M||θ|| is dominated by S throughout: at the near edge δ L/R=M^.01→∞; at radius ≥1 use δ√M/R→∞. This covers an arbitrarily small rival probability with no hidden floor.

**Literal strict inequality and exact continuation for every finite M and every pilot.** For valid types y let Z(p)=Σp_i^α and
```
H_y(p)= Z(p)^M Σ_c [binom(n;c)/binom(M;y)] K(c,y) ∏_i p_i^(c_i−α y_i).
```
Only retained c appear. For p>0 the expression equals F_p(y)/Q_p^M(y). Forbidden y have H_y=0. The guard c_i−αy_i≥1 gives an effectively continuous extension to the entire closed simplex, even if some probabilities are zero. Compute B_M≥max(1,max_{p,y}H_y(p)) to additive error δ (maximum of finitely many computable continuous expressions on a compact; this is not a claim of feasible runtime). Keep a successful fast result with extra private probability κ=(1−δ)/B_M. Then κH_y(p)≤1−δ for all p; on any compact set of design centers κ→1 uniformly. For M=1 the fast stage may simply abstain.

On any abstention, use fresh independent rows to propose y with exact law Q_p^M by M ordinary scalar escort samplers. Accept this proposal with probability [1−κH_y(p)]/2, using the bounded-away continuous categorical Bernstein factory in the compact proof (internal prerequisite: `ORAL_SHARP_COMPACT_EXACT_DEADLINE.md`); restart on rejection. This coin stays in [δ/2,1/2] on the whole closed simplex. Thus the conditional repair law is proportional to Q_p^M(y)−κF_p(y), remaining positive mass is exactly 1−κΣ_y F_p(y), and repair terminates a.s. (not bounded in cost by this argument). It only needs the finite type y and the designed kernel, not the raw prefix where the first attempt failed. After uniform shuffle, the unconditional sequence is exactly IID q_p; the mark “fast branch succeeded” can still be informative. Each possible fixed pilot therefore gives exactly the same final target law at the actual p. No assumption of honest pilot coverage is needed for correctness.

## 3. Paying for the pilot and adapting, rather than plugging in a known p₀

Use s=ceil(M^.90) raw draws, set the center u_i=(count_i+½)/(s+D/2), then apply the preceding kernel designed at u using independent future draws. For every fixed interior true p, with probability →1 the center stays in some fixed compact interior and √M ||u−p||=O_p(M^.05)=o_p(R). On that event n/M→Γ(p) by continuity, and s/M→0. Conditional on u, the raw count C is centered at np with fluctuations O_p(√M). Hence C−nu=o_p(R√M). The generated forward normal type has mean shift B(C−nu), with bounded B and covariance O(M), so y−Mv=o_p(R√M). Invalid counts and the guards have probability o(1), and κ→1. Consequently with probability →1 the first attempt **delivers after s+n rows**, with (s+n)/M→Γ(p); every other path goes through the exact repair, however costly. This proves convergence in probability and matches the independent all-algorithm strict-below-Γ converse. It also provides a fixed ex ante deadline ρM with asymptotic coverage 1 for any ρ>Γ(p), without revealing whether p will satisfy it. No uniform coverage claim at the *exact cutoff* floor(Γ(p)M) follows from rate convergence.

**What the construction buys.** It no longer needs the true spectrum as an advice string to approach the sharp high-probability exact-output rate under fixed finite support. Estimating g and sampling a multinomial would merely be approximate. Multiplicative global submass domination and repair, rather than pointwise CLT or single-label calibration, make this version exact. Constants depend on alphabet and distance to its boundary, and the computational proof is not a reason to schedule another CALM card job.

## 4. Unknown names and unrestricted countable rivals: no extra rate at any fixed finite truth

**Strengthening.** The oracle may have *any finite or countably infinite set of name labels*, and the algorithm is given neither their dictionary nor its cardinality. With only equality checks on observed labels, one algorithm still eventually returns exactly g(p)^⊗M at every such p. At a fixed finite-support truth p with support S of size ≥2, its T_M/M converges in probability to precisely the same Γ(p) computed on S. For a singleton truth the rate is α. No rate for genuinely infinite true support is asserted here.

**Algorithm.** From the raw pilot collect the finite A of distinct names, in first-seen order. Design the preceding count kernel for the half-smoothed empirical vector on A, selecting n and κ exactly as if A were the alphabet. If *any* of the n fresh fast-stage rows is outside A, abstain instead of returning. On paths with every raw row in A use the designed K. Any ordered output involving a name outside A must come from the repair. For |A|=1, say A={x}, take n=ceil(ā M)+1, use the single candidate x^M iff all n rows equal x, and optionally thin it by 1−δ. The guard is always satisfied on that fast path. This is not pretending the pilot ruled out unseen labels.

**Domination on EVERY actual source, not only when the pilot saw its entire support.** For a type b supported on A, use full raw mass p_i with i∈A, *not* renormalized. The fast mass is the same sum of multinomial monomials F_p(b)=Σ_c binom(n;c) K(c,b)∏_{i∈A}p_i^{c_i}: the apparent loss of total mass is exactly the probability of an outside row. On a feasible type with Q_p^M(b)>0 its ratio to Q_p^M(b) is
```
H_b(p) = Z_α(p)^M Σ_c [binom(n;c)/binom(M;b)] K(c,b) ∏_{i∈A}p_i^(c_i−α b_i).
```
It also defines a value if Q_p^M(b)=0. Merge ALL outside mass into any inside name j to form r on A. Every coordinate in the product weakly increases since all exponents are positive; Z_α(r)≥Z_α(p) because α>1. Thus H_b(p)≤H_b(r) **term-by-term**, already bounded by the finite-design B_M. For the singleton branch H=Z_α(p)^M p_x^(n−αM)≤1. In particular no additional pilot confidence interval or undisclosed-support underconfidence factor is needed for correctness.

**Repair knows neither the support nor Z_α(p).** Propose a fresh count type b from M draws of the ordinary universal scalar exact escort sampler. For b with an outside name, use the fixed accept probability ½ since F=0. Otherwise the needed accept probability h=(1−κ H_b(p))/2 is a continuous expression in the finite vector ((p_i)_{i∈A},z), z=Z_α(p). Obtain an independent p_i-coin from one fresh raw draw by equality with i. Obtain a z-coin by proposing X~p once, accepting it with probability p_X^(α−1): use integer match requirements plus the ordinary Sibuya fractional match factory if needed. The *single attempt*, not a retry-until-accepted output, has acceptance probability Σp_i^α. Give each parameter-coin call an independent fresh tape. Replace z and the p_i by their cube coordinates in the expression for h and clip it to [δ/2,½] on [0,1]^(|A|+1); clipping is inactive on actual feasible parameters. For each fixed pilot/M/b it is continuous and bounded away from both 0 and 1, so [Paes Leme & Schneider, Multiparameter Bernoulli Factories](https://arxiv.org/abs/2202.07216) supplies an a.s.-terminating coin, or use the same Bernstein-residual construction on the product cube instead of the simplex. Thus simple repeated independent rejection samples exactly the desired residual and is a.s. finite. This argument does **not** assume it is cheap. On the true support the distribution of counts including names and then a uniform permutation is exactly the entire ordered target word, not a coarsened target. Exactness holds conditional on *every* pilot, including one that omitted frequent names.

**Why the same Γ is sharp.** For a finite S with ≥2 positive names, every within-S competitor is still admissible. No rival off S gives a larger KL ratio: for any rival p′ with positive masses on S, merge its outside mass w into j∈S to form r and put L=log(1+w/p′_j). The raw divergence drops by p_j L, while the escort divergence drops by at most α q_j L (the new normalizer increases). Hence
```
[D(q_p||q_r)−Γ D(p||r)] − [D(q_p||q_p′)−Γ D(p||p′)]
 ≥ [Γ p_j−α q_j] L ≥0.
```
The first bracket is nonpositive even if r=p, so the second is too. If a rival omits a point of S its raw KL is infinite; all finite-KL rates above suffice. At an actual fixed finite truth, the pilot misses a support name with probability ≤Σ_{i∈S}(1−p_i)^s→0. When it finds all names there are no outside fast draws, and the compact-uniform estimates in §3 apply (a coordinate permutation does not alter the estimates). Thus the same attainable deadline rate holds with no support advice. At a singleton truth, comparison to a rival with mass b on x and 1−b on another name gives likelihood ratio requirement n/M≥α in the b↓0 limit: indeed any positive-probability fast path of ≤n all-x inputs yielding x^M would cost at least a constant times b^n under that rival but its target mass is O(b^(αM)). The singleton construction delivers w.p.→1 after (s+n)/M→α. A known *singleton-only class* would cost zero; here the universal sampler must work when other names may exist.

**Boundaries of the claim.** For an infinite true support the pilot also sees only finite A; exact repair still works, but the event A=S never holds and neither the smooth-Gaussian dimensional estimates nor the finite-support rate transfer. All proofs of high coverage are M→∞ at a fixed true finite law. This support-discovery extension changes what the algorithm needs to know, not whether its exponential-size tables are practical.
