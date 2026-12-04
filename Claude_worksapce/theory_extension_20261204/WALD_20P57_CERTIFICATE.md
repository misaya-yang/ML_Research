# A revised global 20.57 certificate for actual Wald+CFTP at exponent 11/4

This improves the 21.8 certificate in Pro commit b181f44, FIXED_11_4_BOUND.md, for the canonical square collision-map CFTP proposal followed by the order-two Wald gate. It neither proves the tenfold threshold nor compares a different integer proposal to the original.

## The new two-map estimate

In one square collision block, label arrivals are independent marked Poisson processes. Let U,V denote the first collision times of two independent blocks, J_1 and J_2 their winner labels, and

    Φ(t)=Σ_i[p_i t−log(1+p_i t)],   μ=E U=E V,   m=max_i p_i.

The composition is constant if the first seen set is disjoint from the second nonwinner seen set. Condition on U=u,V=v and on the two winners. For a label that is not a winner of either block, its truncated counts are independent across both blocks and positive with probabilities p_i u/(1+p_i u), p_i v/(1+p_i v). The probability it is absent from at least one set is (1+p_i(u+v))/[(1+p_i u)(1+p_i v)]. Taking the product over all labels gives exp(Φ(u)+Φ(v)−Φ(u+v)). The second winner is not in the nonwinner set, so dropping its factor can only help. The first winner is definitely in the first set; for distinct winners its replacement factor is 1/(1+p_i v). Relative to the generic factor the penalty is (1+p_i u)/(1+p_i(u+v))≥(1+m u)/(1+m(u+v)). If the winners coincide there is no penalty, so the same bound still holds.

The ratio Φ(t)/t² is decreasing since Φ'(t)/t=Σ_i p_i²/(1+p_i t) is decreasing; the first ratio is a weighted integral of the second. Hence sqrt Φ is subadditive. The exponential factor is at least W=exp(−2 sqrt(Φ(u)Φ(v))). Average the two orientations using independence and symmetry. The conditional event's lower bound after averaging orientations is at least

    W/2 [1 + 1/(1+m(u+v))].

Since Φ(U),Φ(V) are independent Exp(1), E W=1/3. In fact with those exponentials written as s²,t² the integral is 4∫∫st exp(−(s+t)²)dsdt, and integrating radius s+t and fraction s/(s+t) gives 1/3. Also E[U W]≤E[U] E[W], because E[W|U] decreases in U; likewise for V. Jensen for x→1/(1+mx) under the probability measure weighted by W gives

    Pr(two maps coalesce) ≥ (1/6)[1+1/(1+2mμ)] ≥ 1/5,

using μ sqrt(Z_2)≤2 and m≤sqrt(Z_2). Zero-mass labels are immaterial. The products converge by summability; the comparison carries to countable laws.

## Outward-rounded global bound

Start from FIXED_11_4_BOUND.md's exact U/R and joint lower bound in variables (D,H). Put λ=sqrt(Z_2), z_i=p_i/λ, and a_3=Σ z_i^3; the prior box parameter A bounds m/λ. In the hazard inequality, use Jensen under the probability law (z_i²)_i:

    Φ_scaled'(u)=u Σ_i z_i²/(1+u z_i) ≥ u/(1+u a_3).

Therefore the prior formula M applies to a_3, not merely A, as an upper bound for μλ. In the previous document's moment notation, M_4≤M_1^(7/10)M_11^(3/10)=M_1^(7/10)(M_4 D)^(3/10), so M_4≤M_1 D^(3/7). Combine with M_5≤M_4 D^(1/7) to obtain a_3=M_5/H^(12/7)≤(D/H)^(4/7). Also a_3≤A. The script uses the minimum of these upper bounds. After excluding a label pair, if the remaining norm is at least rλ, the normalized third-power sum is at most min(A/r,a_3/r³); this improves the previous outside-pair survival bound and is upper-rounded in the same direction.

Consequently the new tail prefactor is

    η(A,a_3)=1−(1/6)[1+1/(1+2 A M(a_3))].

Replace 7/8 by η(A) in Pr(M_count>2+j) ≤ min{η(A), (π/2)ρ^j}. The same summation gives

    E M_count ≤ 2+η(A)+min{η(A)+(11/7)ρ²/(1−ρ), (11/7)ρ/(1−ρ)}.

η is monotone in both upper-bound arguments, so the original outward box logic remains valid. Re-run `python3 check_wald_20p57.py` with rational arithmetic. It certifies 2,681 retained boxes, discards 11 impossible boxes, and stops by dyadic depth 15. The strict ratio is below 2057/100 = 20.57 for all laws. The lookup script is adapted from b181f44 verification/fixed_ratio_check.py; only the stated improvement and target are new.

## Further threshold certificate: 20.4

The optional stronger script `check_wald_20p4.py` reuses the same rational primitives from the included upstream script (the original Git blob is verified before execution). It first uses M_4≤M_1 D^(3/7), hence M_11=M_4 D≤M_1 D^(10/7), so A=||z||_(9/2)≤(D/H)^(20/63), as well as the old A bound.

For a box with current Wald upper bound U/R≤u, suppose for contradiction U/OPT≥T; then OPT/R≤u/T. From the conditional covariance identity in CONDITIONAL_INFORMATION.md, for any score f, OPT≥a² Var_q(f)/Var_p(f). Let w_i=p_i^(a−1)/Z_(a−1) ordered by size, and write D=Σq_i w_i. The score 1_{label=i} proves OPT/R≥a² w_i(1−q_i)≥a²(w_i−D). The score supported only on the top two labels and of q-mean zero proves OPT/R≥a² w_2, since Var_p(f)≤Σp_i f_i² and q_i/(Rp_i)=w_i. Point-mass cases have w_2=0 trivially. Thus the contradictory ratio hypothesis forces

    w_1≤D+(u/T)/a²,   w_2≤(u/T)/a².

Because z_i=(w_i/H)^(4/7), these caps tighten both the individual maxima and the bounds on an outside pair in the same coefficient formulas. Concavity also gives a bound on the mean of two distinct z_i by applying the exponent to the mean of their capped w_i. This is a valid upper tightening under the hypothesis; infeasibility is detected whenever u<T times the original lower bound. Iteration within a dyadic box preserves the hypothesis condition.

Run `python3 check_wald_20p4.py upstream/fixed_ratio_check.py 20.4`. The certificate passes 511 boxes, discards 18 infeasible boxes, and terminates by depth 14. This proves strict all-law Wald/OPT <20.4. Trying the same certificate at 20.3 did not complete; that is not a counterexample.

## Final three-map certificate: 20

Let S_1 be the first map's seen set and A_2 the second map's nonwinner set; write C_2 for the second winner. The forward image after two maps is contained in {C_2}∪(S_1∩A_2). Anchor this containing set at C_2. Given i and C_2, the probability the edge i–C_2 survives the third map is at most μ(p_i+p_{C_2}), by a union bound and the stopped count expectation for membership in the third seen set. Summing all the edge-survival probabilities bounds E[(|I_3|−1)] from above; it does not require the chosen anchor to be in the actual two-map image.

The p_i contribution is at most μ³ Z_3 since P(i∈S_1), P(i∈A_2) each are at most μ p_i and the blocks are independent. For the p_{C_2} contribution, first bound P(i∈S_1)≤μ p_i. Conditional on the second collision time V and its winner C_2, membership in A_2 has probability at most V p_i. Hence this contribution is at most μ² Z_2 E[V p_{C_2}]. The joint Poisson density for time V=t and winner i is p_i² t exp(−Φ(t))/(1+p_i t), and integration yields E[V p_{C_2}]≤Z_3 E[V³]/3. Recalling M=μλ, V'=λ V and a_3=Z_3/λ³, the net upper bound is

    T_3 = a_3 M³ + a_3 M² E[(V')³]/3.

For the scaled time, let Y=sqrt(2Φ(V)), which is Rayleigh. The prior inversion bound now yields V'≤Y+a_3 Y²/3+a_3²Y³/18. Expand its cube and use the simple Rayleigh moment recurrence; the code generates outward rational bounds. The geometric tail sum after the two-map prefix can now use T_3/(1−ρ) as a third option (from the expected excess after three maps). Combined with the preceding threshold refinement, `python3 check_wald_20.py upstream/fixed_ratio_check.py 20` certifies strict U/OPT<20: 328 retained boxes, 3 excluded, maximum depth 12. It was replayed independently in the parent run. Neither this certificate nor the uniform construction resolves the fixed-exponent unrestricted tenfold question.
