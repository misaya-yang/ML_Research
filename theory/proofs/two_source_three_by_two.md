# Which oracle should receive the fifth query?

Let \(Z=\sum_i p_iq_i>0\). The sample-only target is \(\pi_i=p_iq_i/Z\). The following algorithm is implementable without the probabilities that appear in its cost calculation.

1. Try up to two independent pairs, returning on the first match.
2. After two mismatches, inspect the two labels from each source. If only \(q\) repeated, choose a \(3p,2q\) block. If only \(p\) repeated, choose \(2p,3q\). On a tie use independent pairs to completion.
3. Run fresh blocks of the chosen shape until one accepts, using the joint re-insertion bound. Each trial uses new samples. The pilot is charged once per output.

Both pilot successes have conditional output law \(\pi\). Given an arbitrary failed pilot and the resulting orientation, the new blocks have the same conditional output law on acceptance. This gives exactness even when the orientation is strongly informative about the inputs. Positive overlap guarantees finite mean cost since either fixed rectangle has positive acceptance. [Implementation](../../experiments/pro_screen/product_batch/asymmetric.py) · [Rectangular acceptance proof](two_source_asymmetric_allocation.md)

## Expected cost without replaying the expensive trials

Write \(P_2=\sum p_i^2,\ Q_2=\sum q_i^2,\ H=\sum p_i^2 q_i,\ K=\sum p_i q_i^2,\ J=\sum p_i^2q_i^2\). After a pair is deleted from a \(3p,2q\) rectangle, the remaining positions have labels \(X_1,X_2\sim p,\ Y\sim q\), independently. Their re-insertion bound \(D=1+C'+\max_i(a'_i+b'_i)\) has the following four cases.

| Residual labels | Probability | \(D\) |
|---|---:|---:|
| All distinct | \(1-P_2-2Z+2H\) | 2 |
| \(X_1=X_2\ne Y\) | \(P_2-H\) | 3 |
| Exactly one \(X\) equals \(Y\) | \(2(Z-H)\) | 4 |
| All equal | \(H\) | 6 |

Therefore the two success probabilities are

\[
s_p=6 Z\,\mathbb E(1/D)=Z(3-P_2-3Z+2H),\qquad
s_q=Z(3-Q_2-3Z+2K).
\]

Let \(u,v,w\) be the **unconditional** probabilities of reaching \(3p,2q\), \(2p,3q\), and the tie fallback. Set \(l=P_2-2H+J\), \(r=Q_2-2K+J\), \(j=P_2Q_2-J\). For instance \(l=\sum p_i^2(1-q_i)^2\) is the probability that both pairs fail and the \(p\) labels coincide. The joint repeat after both mismatches has probability \(j\). Consequently

\[
u=r-j,\qquad v=l-j,\qquad w=(1-Z)^2-u-v .
\]

Each source pays \(2-Z\) expected pilot queries. The exact expected bills are

\[
\mathbb E N_p=2-Z+w/Z+3u/s_p+2v/s_q,\qquad
\mathbb E N_q=2-Z+w/Z+2u/s_p+3v/s_q.
\]

These expressions include failed blocks. Floating-point evaluation of the closed forms on frozen normalized weights incurs rounding error only. They concern the statistical query count per delivered label.

**Why three by two.** This is the smallest fixed rectangular joint-envelope block that can beat independent pairs in expected total calls. In an \(n,1\) block with \(n\ge2\), at least one position remains after deleting the matching pair, so \(D\ge2\). Its acceptance is at most \(nZ/2\), and its query cost is at least \(2(n+1)/(nZ)>2/Z\). The same reasoning applies with sources swapped. A \(2,2\) block accepts with probability \(Z(2-Z)\) and costs at least \(2/Z\). These exhaust the shapes costing fewer than five labels. With \(p\) uniform on eight labels and \(q\) a point mass on one of them, the \(3p,2q\) formula gives \(s_p=81/256\) and expected cost \(1280/81<16=2/Z\).

## Why the direction signal works

The same third-order moments determine both the pilot imbalance and the difference in rectangle success, giving \(s_p-s_q=Z(u-v)\). Keep the early matches and the tie rule identical, but replace the directional decision by a fair coin drawn once for the entire continuation. Its expected **excess** total cost relative to the proposed rule is

\[
\frac52(u-v)(1/s_q-1/s_p)
=\frac{5Z(u-v)^2}{2s_ps_q}\ge0 .
\]

Reversing the observed direction incurs twice this gap. This guarantee holds on every input. It compares only orientation decisions under the same pilot. For \(p=q=\operatorname{Unif}(3)\), independent pairing costs 6 on average while the proposed rule costs \(6+44/153\). On two diffuse supports with a rare intersection, a fixed small rectangle can still take order \(1/Z\), and the growing-batch algorithm can be asymptotically faster. The separate adaptive construction establishes an existence theorem that retains the growing-batch bound; it is a different runtime policy. [Global comparison](two_source_adaptive_fallback.md)

Among source-symmetric rules that observe only which repeat flag fired, always select one rectangle on an unambiguous repeat, and keep the same tie fallback, any randomized orientation is a mixture of the proposed and reversed decisions. The proposed direction minimizes expected cost throughout this restricted class.

## Calibration on earlier requests and fixed query budgets

After two failed pairs, there are four observable repeat events \(e\): neither source repeats, only \(q\) repeats, only \(p\) repeats, or both repeat. Their unconditional masses are \((1-Z)^2-l-r+j,\ r-j,\ l-j,\ j\), respectively. A named-source policy can assign to each event one of three fresh continuations \((1,1),(3,2),(2,3)\). Let \(c_a\in\{2,5,5\}\) be its block cost and \(s_a\in\{Z,s_p,s_q\}\) its acceptance probability. Every one of the \(3^4\) tables is universally exact; historical calibration only changes which table is used.

For an action table \(a(e)\), the expected total is
\[
2(2-Z)+\sum_e P(e)c_{a(e)}/s_{a(e)} .
\]
The empirical optimum on an earlier panel is obtained by minimizing the contribution separately for each event. The GPU confirmation freezes such a four-entry policy using only the original 64 articles, then evaluates it on new articles. At runtime it uses only the named sources and the two repeat flags. [Calibration implementation](../../experiments/pro_screen/a1_gpu_confirmation/pilot_table.py)

An oracle that knows just which of these three shapes is best sets an exact cost benchmark within the fresh-trial class. On a fixed input put \(h=\max_a s_a/c_a\). At each reached attempt the choice \(a\) is determined before its fresh labels are drawn. Hence
\[
1=\mathbb E\sum_{\text{reached attempts}}s_a
\le h\,\mathbb E\sum_{\text{reached attempts}}c_a.
\]
The left side sums probabilities of first acceptance for an almost-surely terminating policy. Repeating the best shape attains equality, with expected cost \(\min_a c_a/s_a\). This comparison includes mixed and history-dependent sequences of these three paid trials. An algorithm that can reuse evidence across trials or use other block shapes follows a different cost analysis. The minimum is computed separately per article and uses information unavailable to the label-only policy.

For a total budget \(b\ge4\), the probability of returning by the deadline is
\[
1-(1-Z)^2+\sum_e P(e)
\left[1-(1-s_{a(e)})^{\lfloor(b-4)/c_{a(e)}\rfloor}\right].
\]
For \(b<4\) the probability is \(1-(1-Z)^{\lfloor b/2\rfloor}\). For any fixed input with positive probability of completion, the returned label conditional on meeting this deadline still has law \(\pi\). Each pilot-success time has that conditional output, and for every continuation branch, an accepted block has law \(\pi\) independently of previous failed blocks. The formula leaves out any final unfinished block. If articles are pooled, conditioning on completion can change the frequency of the articles themselves; the per-input statement is the exactness guarantee. [Deadline evaluator](../../experiments/pro_screen/a1_gpu_confirmation/deadlines.py)

The exact leave-out selection mechanism comes from ensemble rejection sampling. The categorical equality envelope, choice of direction and cost results are the objects studied here. [Deligiannidis, Doucet & Rubenthaler](https://arxiv.org/abs/2001.09188)
