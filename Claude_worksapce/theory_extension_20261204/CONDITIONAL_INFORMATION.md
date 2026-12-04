# Conditional information identities for any universally exact sampler

Let T be the raw IID stopping count, with E_p T finite, and X the output, with law q_p(x) = p_x^a/Z_a(p). Include the solver's private randomization in the stopped transcript. Variables below are conditioned only on output labels of positive q_p mass. These statements use the conditional first-order score identity from Pro commit b181f44 but do not require an exponential moment for T.

## 1. Conditional relative entropy

For any equivalent input law v with bounded log-likelihood ratio, write P_p^x and P_v^x for the conditional stopped transcript laws given X=x. Then exactly

    D(P_p^x || P_v^x) = E_p[T | X=x] D(p||v) − D(q_p||q_v).

To see this, let f=log(v/p). The stopped transcript log likelihood is Σ_{j≤T} f(Y_j) and the conditional log likelihood additionally subtracts log(q_v(x)/q_p(x)). The first-order score identity for f gives

    E_p[Σ_{j≤T} f(Y_j) | x] = E_p[T|x] E_p f + a(f(x)−E_q f).

Since log(q_v(x)/q_p(x)) = a f(x)−log E_q exp(a f), the x-dependent terms cancel. In particular, any lower bound from the KL ratio D(q_p||q_v)/D(p||v) holds separately for the expected time of every output label, not just on average. It can therefore be combined *inside* the q-weighted sum with the existing label-specific sighting bound, rather than only taking a maximum of two averaged bounds. This is an extra certificate, not a matching upper bound.

## 2. Conditional covariance identity under only finite mean

Let f be a bounded function centered under p, S=Σ_{j≤T} f(Y_j), σ²=Var_p f. Then

    Var_p(S | X=x) = σ² E_p[T|X=x] − a² Var_q f.

Proof. Set ψ(z)=log E_p exp(zf), and use the exponentially tilted input p_z. The stopped likelihood L_z=exp(zS−ψ(z)T) satisfies E_p[L_z|x]=q_z(x)/q_p(x). From the first-order identity, E_p[S|x]=a(f(x)−E_q f). Optional L² isometry for the stopped IID centered increments gives E_p S²=σ² E_p T, so every conditional second moment is finite.

The integrand (L_z−1−zS+ψ(z)T)/z² is nonnegative by exp(u)≥1+u. For each finite transcript it tends to S²/2. Apply Fatou conditionally. The expectation of the integrand is explicit through q_z/q_p and satisfies

    lim E_p[(L_z−1−zS+ψ(z)T)/z² | x]
      = [(E_p[S|x])² − a² Var_q f + σ² E_p[T|x]] / 2.

Hence the displayed covariance identity holds with ≤ in place of equality. Averaging over x forces equality: the total conditional variance on the left is σ² E_p T−a² Var_q f by optional isometry and total variance, exactly the average of the right. Each positive-mass cell's gap is nonnegative and their weighted sum is zero. Polarization gives the joint covariance identity for any two bounded scores. The same argument for an entire ordered independent M-output word replaces a² Var_q f by M a² Var_q f.

This provides a finite-mean proof without differentiating through stopped-path exponential sums. The output-specific formula is stronger structural information than applying Fisher data processing to the average stopping count.

## 3. A two-alternative lower-tail certificate

For the same bounded centered f put

    c = (log E_p exp(zf) + log E_p exp(−zf))/2,
    b = (log E_q exp(a zf) + log E_q exp(−a zf))/2.

The geometric mean of the two stopped likelihoods is exp(−cT). Conditional Cauchy–Schwarz and exactness of both output laws yield

    E_p[exp(−cT)|x] ≤ exp(−b),
    Pr_p(T≤n|x) ≤ exp(c n−b).

This is a statement about each output class and remains valid without a finite-mean assumption. It complements the one-sided occurrence witness in UNIFORM_DEADLINE_THEOREM.md; take the sharper of the two for the input at hand. It is not a claim that the inequalities are sharp on arbitrary spectra.

## Reproducibility

Run `python3 check_conditional_information.py` for an exact rational check of the covariance formula in the fresh-pair-until-match square sampler. This is a sanity check, not a substitute for the general proof above.
