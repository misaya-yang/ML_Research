# Exact powering: paper spine and controlled next experiments

The indispensable claim is matching sample costs under the same exactness contract. A faster biased sampler is addressing a different target; chasing a universal low-latency replacement is not an acceptance gate. Show the limits and actual slopes rather than imply universal wall-clock dominance. Three layers: exact integer all-k and fixed fractional cost/moments; exact-vs-approximate tradeoff in explicit families; real evidence that explains when the algorithm is worth choosing. Deployable short-deadline approximation is an enhancement, not a premise.

## An exact crossover, not tuning against outcomes

Let k=floor(alpha), beta=alpha-k, C be the mean raw draws of the exact q_k proposal, mu_r the mean first r-collision time (mu_1=1), and c_r=mu_r/r. Independently restart each attempt. Write B=Z_(alpha-1)/Z_k and S=Z_alpha/Z_k. The CFTP proposal is shared across gates. The exact mean Wald cost with a fixed gate order r is
    E[T_r] = (C*c_r^(-beta) + r*B)/S.
The ordinary matching-bit Mendo comparator is r=1. Hence r beats r=1 iff C*(1-c_r^(-beta)) > (r-1)*B, and a higher gate order trades proposal reuse against a larger per-gate term. This characterizes these fixed-architecture gates, not unrestricted exact optimum constants.

Proof: expected count of x when stopped is mu_r p_x; uniform selection from r slots gives success u=c_r p_x. Mendo's gate succeeds with probability u^beta, and the expected number of coin calls is u^(beta-1): it stops on the first successful coin or an auxiliary rejection, so the expected number of successes before stopping is u times the expected number of calls. Each stopped-coin call costs mu_r on average (Wald applies to iid pairs of cost and success, not conditional independence within a pair). Average over q_k and divide the attempt cost by its success probability c_r^beta S. A data-dependent gate order selected with an independent charged pilot remains exact because the output phase is fresh and every fixed r is exact. This does not make pilot free. Hidden p or logp is only an offline oracle; practical gate selection must use only paid labels.

## Finished exploratory CPU check

32 reused-but-frozen nonmath Qwen contexts: 48 new independent streams/context, 4 exact arms, 3 alphas, cap 4,096; equal paid raw labels and report deadline failure, not latency. Wald/CFTP+Mendo capped mean: alpha=2.25 70.83/64.78 (Wald is worse); 2.75 89.86/205.96 (2.29x faster in restricted mean draws); 3.5 176.13/334.16 (1.90x in restricted mean draws). True-spectrum R from evaluation alone correlates with Wald's restricted mean per context (Spearman .962/.982/.977). Independent proposal and coin timing estimates, plus exact offline Z moments, predict the average per-context CFTP/Wald ratios .913 / 2.054 / 1.780; observed .939 / 2.089 / 1.768. Predicted which is cheaper on 20/32, 32/32, 32/32 respectively (near-integer effect small at this repetition count). Predictive normalized averages differ from ratio-of-means by definition. Oracle r choices are not a deployed improvement.

Artifacts: results/local_runs/a1-exact-paper-spine-20261204/{qwen_fixed32,crossover}.json. Reproduction: existing ai_gateway Python, single-thread BLAS; scripts exact_cost_fingerprint.py and exact_gate_crossover.py first argument points to a1-a100-hidden-logit-20261204/outputs_r989aa7. For new data, freeze alpha and baselines, group by document, use enough independent trajectories and reserve for censoring. No reuse of the earlier Qwen data to claim an independent confirmation.

## Compute assignments

G4: Granite to completion, leave established CALM smoke/dev running; prioritize new CALM patch exact-vs-exact same 1024 prefetch validation as first paper-scale block. Compare CFTP+Mendo and direct/recursive variants where comparable; same physical accounting and timing boundary; count non-delivery. Keep word-level Wald vs strong JK as second track, not a main-paper gate.

A100: independent next-token logit panel (32 dev/256 holdout target), black-box-only candidates versus exact evaluation; CPU performs many draws and exact architecture/cost landscape. Corrected AR audit only after this. No new math. No claim that setup/dispatch means GPU stage completion.

Gemini Slack-Wald hypothesis (separate): raise Bernoulli floor delta to limit downstream Mendo tail; audit theorem, empirical ceiling and cost of calibration before a real GPU comparison. Does not replace the main run. Compare its powered target with q_alpha, not with itself; no need to block if real spectra show no advantage.

For any nondegenerate law with finite C and B(0) (k≥2), the fixed r>1 vs r=1 winner can change direction at most once as beta grows: C(1-c_r^(-beta)) strictly increases from 0, while (r-1) Z_(k+beta-1)/Z_k strictly decreases. Mendo therefore wins sufficiently close to the integer from above even though r>1 can win away from it. The crossover is architecture-specific; this predicts a negative control rather than weakening the asymptotic theorem.
