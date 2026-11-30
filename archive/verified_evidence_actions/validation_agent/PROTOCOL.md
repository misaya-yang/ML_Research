# Frozen mechanism check

## Question

Does the certificate-to-search proposal deliver a better feasible solution than a standard solver given the same incumbent and full certified terms? A win could establish an engineering effect on these instances only. This is a CPU mechanism check. It contains no model forward passes and cannot establish an advantage for frozen language models.

## Test set and endpoint

Use all seven Petersen multidimensional 0/1 knapsacks in Beasley's published `mknap1` suite, in file order. This is one fixed outcome-independent evaluation set. No training set, tuning set, or adaptive exclusions. Some problem data are nested; treat results as descriptive for this finite suite. Use the optimum in the source only for post-run verification. Scale each decimal objective to its exact integer lattice before imposing strict improvement.

The primary outcome is the integer objective of the best *delivered and independently verified* feasible vector at deadline, including the common first-pass fallback. Secondary outcomes are strict improvement over that incumbent, equality to the source optimum, wall/CPU time and node counts. Pairwise wins/losses/ties use delivered objective. Infeasibility or a bound alone delivers no improved vector.

## First pass and treatment

Construct an incumbent by descending profit per unit of summed capacity-normalized consumption, then include every still-feasible item. Ties use input index. Use the LP relaxation to obtain nonnegative multipliers; round them to integers with denominator 10,000 and check the resulting integer affine certificate by coefficients. All methods receive that same vector, every multiplier, every resource slack term, both reduced-cost signs, and the exact threshold. This intentionally grants classical first-pass evidence to the proposed conversion, even when the model is absent.

Compare three arms. **Objective cutoff** gives HiGHS the original model and strict objective cutoff. **Classical reduced-cost fixing** gives the same solver the original model, the cutoff, the classical weighted reduced-cost cover, and fixes every binary whose opposite costs more than the improvement gap. **Projected certificate** first fixes the same coordinates by the individual defect inequality, substitutes them into the objective and all resources, then gives HiGHS the reduced model, its strict cutoff and the residual weighted defect cover. All arms preserve the integer objective as the search target. Put an exact algebraic identity check between the projected cover and the classical cover on the remaining coordinates. The strongest-arm comparison is against classical reduced-cost fixing. An optional explanation of an objective-cutoff difference cannot override this comparison.

## Budget

Each arm has 1.0 second of elapsed time covering first-pass construction, LP, certificate checking, compilation, solver, and final vector verification, plus at most 64 HiGHS MIP nodes. Single-threaded HiGHS and BLAS. Charge the common first-pass time in full to every arm. Each pair receives the same allowed budget, actual time is logged. Give HiGHS only its residual wall time and discard any vector verified after the outer deadline. No generation, prefill, model retries or hidden candidates; these counts are zero. Report numeric rejection and solver-status counts. Run once per pair with a reproducible cyclic method order, zero tuning and no failed-task retries. Common interpreter/import startup is measured separately from per-task budgets. The shared original input is loaded before the per-task clocks. Retain the exact incumbent and delivered vectors, certificate, solver status and independent witness checks for every pair.

## References

- [Beasley OR-Library dataset description and format](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mknapinfo.html)
- [Source numerical instances](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/mknap1.txt). The whitespace-normalized local text has SHA-256 `0940117c8cb7afb18f65ea02a52a284a32868b267f0ffbe283619a0ec91f9cf0`.
- [Boussier et al. (2010), published reduced-cost budget, Eq. (5)](https://doi.org/10.1016/j.dam.2009.08.007).
