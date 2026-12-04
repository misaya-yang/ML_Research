# Finite constants for the fixed-order worst case

**PROVEN.** Use the notation of gate_theory.md, put $s=\alpha-1$, and take the integer proposal from the doubling theorem. For $k\ge2$ and a fixed $r\ge1$, define
\[
 A=\frac{192}{7}k^2 e^\beta,\qquad
 H=\frac{\|p\|_r^\beta\|p\|_k^{k-1}}{Z_s}.
\]
For every input with finite $R$,
\[
           (k/e)H\le U_r/R-r\le A H .
\]
Indeed the collision-time bounds $j/(e\|p\|_j)\le\mu_j\le j/\|p\|_j$ follow from the witness integral in the integer proof and the Poisson survival bound in the CFTP proof. They also hold for $j=1$. The integer proposal obeys $\mu_k\le K_k\le(192/7)k^2/\|p\|_k$. Substitution in the exact raw-draw identity gives the assertion. Every universal integer proposal obeys its lower side. If $r\ge k$, norm monotonicity gives $H\le1$, hence $rR\le U_r\le(r+A)R$. When $k=1,r=1$ the direct identity instead gives $R\le U_1\le2R$.

For $1\le r<k$, write $\eta=\beta(s-r)/(r(s-1))$. For every $u\ge4$ we have the explicit two-sided estimate
\[
 \frac{k}{8e}\,2^{(1-2r)\beta/r-\eta} u^{1+\eta}
 \;\le\;\sup_{p:R(p)\le u} U_r(p)
 \;\le\;(r+A)u^{1+\eta}.
\]
The upper bound follows from $H\le R^\eta$, proved by interpolation in gate_theory.md. For the lower bound take $b=2/u\le1/2$ and place mass $b$ on one label, splitting the remainder over $M=\lceil b^{-s/(s-1)}\rceil$ labels. For $t\ge1$,
\[
 2^{1-2t} b^{s(t-1)/(s-1)}
 \le (1-b)^t M^{1-t}
 \le b^{s(t-1)/(s-1)} .
\]
The lower inequality uses $1-b\ge1/2$ and $M\le2b^{-s/(s-1)}$. Thus $b^t\le Z_t\le2b^t$ for $t=s,k,\alpha$ and $u/4\le R\le u$. For $r<s$, discard the head in $Z_r$ and keep the head in $Z_k$. Dividing these lower bounds by $Z_s\le2b^s$ gives
\[
 H\ge \tfrac12\,2^{(1-2r)\beta/r}\,b^{-\eta}.
\]
Multiplying by $(k/e)R$ proves the result, including $r=1$. These constants quantify the architecture's exponent. They are not tight numerical ratios to the unrestricted optimal sampler. Examples of the exponent with integer support counts and high precision appear in [the verification output](verification/check_gate.out).
