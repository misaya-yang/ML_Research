# 2026-12-05 48-Core CPU Sprint Report (`a1-calm-g4`, Zero GPU)

> **Compute host**: `a1-calm-g4` (48 CPU cores, 176 GiB RAM, `CUDA_VISIBLE_DEVICES=""`, GPU 0% idle; executed ahead of 24h auto-recycle).
> **Evidence discipline**: `[证明]` (mathematical proof), `[数值证书]` (exact / Monte Carlo certificate on archived spectra or synthetic distributions), `[实测]` (native GPU measurements). All compact receipts pulled and SHA-256 verified on Air in `results/local_runs/g4-oral-wave2-20261205/cpu_sprint_20261205/`.

---

## 1. Salvage & Final PREREG Verdict of `hybrid_bound` (E7) — `[数值证书]` **KILL**

- **Source**: 384 completed `.npz` files (192 H2 + 192 H3) salvaged from `a1-calm-g4:/content/jointtv_equal/hybrid_bound/out/` prior to VM expiry.
- **Receipt**: [hybrid_bound_salvage_receipt.json](../script/receipts/hybrid_bound_salvage_receipt.json) (`SHA-256: a0c6a2b86fa3fbb352e31414796bb335e873077e16c7c2e42159bb9f6de4f909`).
- **PREREG Verdict (`mainline/box_20261205/data/jointtv_equal/hybrid_bound/PREREG.md`)**: **H2 `KILL` (6/6 cells)**; **H3 `KILL / MARGINAL` (0/6 cells reach `>1.2×` over pure Wald)**.

| Family (`M`) | $\varepsilon$ | Pure Wald Cert UB ($n/E[T_M]$) | H2 Primary Cert UB | H2 Tuned Cert UB | H3 Tuned Cert UB | Best Approx Cert LB |
|---|---:|---:|---:|---:|---:|---:|
| Qwen7B (`32`) | 0.5% | `3.63` | `3.669` (worse) | `3.363` | `3.363` | `10.44` |
| Qwen7B (`32`) | 1.0% | `3.22` | `3.363` (worse) | `3.083` | `3.083` | `5.22` |
| Qwen7B (`128`) | 0.5% | `3.36` | `3.668` (worse) | `3.363` | `3.084` | `10.44` |
| Qwen7B (`128`) | 1.0% | `2.98` | `3.363` (worse) | `3.084` | `3.084` | `5.22` |
| Granite8B (`32`) | 0.5% | `4.45` | `>4.0` (None) | `>4.0` | `3.998` | `7.21` |
| Granite8B (`32`) | 1.0% | `3.95` | `3.998` (worse) | `3.998` | `3.667` | `3.61` |
| Granite8B (`128`) | 0.5% | `3.66` | `>4.0` (None) | `4.000` | `3.668` | `7.21` |
| Granite8B (`128`) | 1.0% | `3.66` | `4.000` (worse) | `3.668` | `3.668` | `3.61` |
| Mistral7B (`32`) | 0.5% | `4.26` | `>4.0` (None) | `>4.0` | `4.001` | `8.57` |
| Mistral7B (`32`) | 1.0% | `3.78` | `4.001` (worse) | `4.001` | `3.668` | `6.06` |
| Mistral7B (`128`) | 0.5% | `~4.0` | `>4.0` (None) | `4.000` | `4.000` | `8.57` |
| Mistral7B (`128`) | 1.0% | `~3.6` | `4.000` (worse) | `3.668` | `3.668` | `6.06` |

- **Takeaway**: Reserving a fresh plugin fill pool eats into exact completion budget (`P(cut)` rises) faster than Lemma 2's $\chi^2$ bound $U_k(L)$ decreases. **Pure Wald + deadline fallback (`TV ≤ P(T > n)`) strictly dominates certified H2/H3.**

---

## 2. Theorem I: General-Input Instance Optimality of `interleaved_image_wald(r = ⌊α⌋)` & 832-Context X1 Verification — `[证明]` `[数值证书]`

- **Proof**: [THEOREM_I_INSTANCE_OPTIMALITY.md](THEOREM_I_INSTANCE_OPTIMALITY.md) (closes open problem #3 in `mainline/NEXT.md` §4).
  - Proves $\mathbb{E}_p[T_{\mathrm{img}}(p;\,\alpha, k)] \le \frac{M_\alpha}{1-\beta}\,\mathrm{OPT}_\alpha(p)$ for **every countable distribution $p$** and **every non-integer $\alpha = k + \beta > 1$**, via Poissonization ($\mu_k(p) \le C'_k Z_k^{-1/k}$), exact cancellation $\mu_k/\mu_k^\beta = \mu_k^{1-\beta}$ at $r=k$, and $Z_k^{(\alpha-1)/k} \le Z_{\alpha-1}$.
  - Proves necessity of $r=k$: fixed $r<k$ scales as $\Theta(N^{1-1/k+\beta/r}+N)$ on $U_N$, blowing up whenever $\beta > r/k$ (e.g. $N^{25/24}$ for $\alpha=3.75, r=2$).
- **Receipt**: [adaptive_gate_receipt.json](../script/receipts/adaptive_gate_receipt.json) (`SHA-256: 45cc30a077d3b7ff0752611e8257afa6bbad56a945abc733788541ef4833f023`, 31.7s on 48 cores).
- **Study 2.1 (Exactness $\chi^2$)**: 36/36 tests pass (`min p = 0.01085`, 50k–200k draws/cell across 6 distributions × $\alpha \in \{2.75, 3.75\}$ × `lazy_r1`, `image_rk`, `adapt_B`).
- **Study 2.2 (36 Adversarial Non-Uniform & Scaling Cases, ratio to `LB = max(LW, μ_{⌈α⌉})`)**:
  - `unif_50000` ($\alpha=2.75$): `ICLR §8` `213.9× LB` vs `lazy_r1` `80.8×` vs **`image_rk` `10.85×`** (**19.7×** faster than ICLR §8).
  - `unif_10000` ($\alpha=3.75$): `ICLR §8` **`1,346.1× LB`** vs `image_r2` `34.2×` (growing!) vs **`image_rk (r=3)` `22.6×`** (**59.6×** faster than ICLR §8, **1.51×** faster than `r=2`).
  - `spike_0.005_flat10k` ($\alpha=3.75$): `ICLR §8` `143.4× LB` vs **`image_rk` `3.35×`** (**42.8×** faster on non-uniform spike+tail!).
  - Across all 18 $\alpha=2.75$ adversarial cases (`unif`, `spike+flat`, `Zipf`, `Geom`, `Bimodal`), `image_rk / LB` is uniformly bounded by **`12.30×`**.
- **Study 2.3 (Full X1 832 Real-LLM Full-Vocab Contexts across 4 Families)**:
  - $\alpha=2.75, 3.50, 3.75$: `image_rk` wins cleanly on all 4 models (`3.75` mean savings vs ICLR §8: **32.8% Qwen7B, 40.7% Qwen1.5B, 21.6% Granite8B, 44.0% Mistral7B**; worst-case across all 832 contexts at $\alpha=2.75$ is `4.52× LB`).
  - $\alpha=2.25$ (small $\beta=0.25$): `lazy_r1` beats fixed `image_r2` by 5–9% on all 4 families, and `Adapt-Image-Wald(M=32)` recovers within 1.5–4% of `lazy_r1` while retaining the full 60× diffuse speedup.

---

## 3. Local-Fisher vs Global-KL Finite-Budget Bridge (CPU Gate 1) — `[数值证书]`

- **Receipt**: [local_global_bridge_receipt.json](../script/receipts/local_global_bridge_receipt.json) (`SHA-256: 50f5eb1bb6817dcd1813a87cab25044cf2c6e32aeabb8bdca1f9664fae260589`, 100% underflow-free log-space exact ROC + zero-MC exact whole-batch binary TV).
- **Controls verified**: `p=0.5, r=0.75, n=64, M=32` matches `binary_escort_deadline_roc.py` (`0.1475049...`); Fair coin `p=0.5` (`Fisher = KL = 7.5625`) gives `ExactUB = 1.000000` for `n/M = 8.0, 10.0` and `BinomTr = 0.0007` at `n=4096` (while below Fisher at `n/M = 4.0`, both `ExactUB -> 0.00037` and `BinomTr -> 0.155` fail).
- **Flagship Asymmetric Gap (`p=0.8, α=2.75`, `Fisher = 1.000`, `Global KL = 4.385`)**:

| `n` | `M` | `n/M` | Universal Exact Delivery UB | i.i.d. Plug-in TV | i.i.d. Debiased TV | Non-i.i.d. `BinomTr` TV |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 32 | 4.0 | `48.54%` | `4.00%` | `5.01%` | `2.63%` |
| 512 | 128 | 4.0 | `25.30%` | `5.34%` | `5.43%` | `0.99%` |
| 1024 | 256 | 4.0 | `11.84%` | `5.36%` | `5.47%` | `1.35%` |
| 4096 | 1024 | 4.0 | `0.237%` | `5.39%` | `5.41%` | `0.71%` |
| 8192 | 2048 | 4.0 | `0.00188%` | `5.40%` | `5.40%` | `0.51%` |
| 1024 | 512 | 2.0 | `~10^{-67.3}` | `9.73%` | `9.74%` | `0.86%` |
| 8192 | 4096 | 2.0 | `~10^{-936.3}` | `9.77%` | `9.78%` | `0.30%` |

- **Ternary Confirmation (`p=(0.75, 0.15, 0.10), α=2.75, n/M=4.0 < KL=4.458`)**: Exact Multinomial ROC delivery UB collapses `26.48% (n=256) -> 13.21% (512) -> 3.76% (1024) -> 0.371% (2048) -> 0.00442% (4096)`.
- **Scientific Verdict (Gate 1)**: **PASS — Clean Finite-Budget Three-Phase Gap Confirmed.** All i.i.d.-given-data estimators remain trapped by the de Finetti wall ($\Theta(M/n)$), whereas non-i.i.d. variance-matched Binomial local transport (`BinomTr`) collapses TV straight toward 0 throughout `(Fisher, KL)` even while universal exact delivery collapses exponentially to 0.

---

## 4. `RC-batch` X1 Full-Vocab Scale (`768` Contexts, 3 Models × 256) — `[数值证书]`

- **Receipt**: [rc_batch_x1_receipt.json](../script/receipts/rc_batch_x1_receipt.json) (`SHA-256: 67d9ac3359db939a7223fc404d79b2129edc02c47a654c541d61a6140b8667c1`, 124.7s on 48 cores, literal real-label C++17 with exact 100k-entry OOM safety cap).
- **Exactness Gate (`PREREG.md`)**: **PASS** — all 18 joint $M$-tuple (`3letter_M3`, `4letter_M2`, 500k batches each) and all-pair (`3letter_M8`, 28 pairs × 250k batches) $\chi^2$ tests across $\alpha \in \{1.25, 1.50, 2.50\}$ and $F \in \{4, 0\}$ pass cleanly (`min p = 0.00468`).
- **PREREG Primary Verdict (`α=1.50, M=1024, F=4`, `PASS <= 0.50·UB`)**: **NOT-PASS / MODEST GAIN** (`CV_med = 0.8493 [0.8434, 0.8554]`; `F=0` ablation `0.8019 [0.7948, 0.8086]`). Confirms real 15–20% exact cross-output savings while exposing severe heavy-tail undershoot in naive MC (`raw_med = 0.4220`, `em_med = 0.5966`).

### 4.1 Pooled 768-Context Control-Variate Ratios (`(UB_exact - mean(savings)/M) / UB_exact`)

| $\alpha$ (base) | `M=1` (`F=4` / `F=0`) | `M=16` (`F=4` / `F=0`) | `M=128` (`F=4` / `F=0`) | `M=1024` (`F=4` / `F=0`) | Note |
|---|---:|---:|---:|---:|---|
| `1.25` (Mendo) | `0.9998` / `0.9996` | `0.9973` / `0.9962` | `0.9913` / `0.9909` | — | Extreme tail (`em=0.04`), `<1%` savings |
| `1.50` (Mendo) | `0.9940` / `0.9774` | `0.9575` / `0.9177` | `0.9040` / `0.8595` | **`0.8493`** / **`0.8019`** | Real 15–20% savings; misses `≤0.50` gate |
| `1.75` (Mendo) | `0.9921` / `0.9218` | `0.9639` / `0.8333` | `0.9298` / `0.7886` | `0.9057` / **`0.7621`** | Qwen1.5B `F=0` reaches **`0.6372`** (-36.3%!) |
| `2.25` (Pair+Mendo) | `0.9934` / `0.9131` | `0.9763` / `0.8548` | `0.9684` / `0.8434` | `0.9658` / **`0.8414`** | `F=0` beats BOTH ICLR §8 & Image-Wald! |
| `2.75` (Pair+Mendo) | `0.9983` / `0.8908` | `0.9962` / `0.8619` | `0.9956` / `0.8591` | `0.9954` / **`0.8582`** | Image-Wald still beats RC on diffuse 1.5B |

### 4.2 Surprise Complementarity at $\alpha = 2.25$ (`M=1024`, `F=0` ablation — labelled post-dev!)

| Model (`256` ctx) | `ICLR §8` mean (med) | `Image-Wald(r=2)` mean (med) | `RC-batch(F=0)` mean (med) | `RC(F=0)` vs `ICLR §8` |
|---|---:|---:|---:|---:|
| `qwen25_7b` | `10.19` (`8.90`) | `10.83` (`9.67`) | **`7.83`** (`7.03`) | **-23.2%** |
| `qwen25_1p5b` | `14.74` (`14.02`) | `15.24` (`14.63`) | **`11.10`** (`10.25`) | **-24.7%** |
| `granite33_8b` | `7.27` (`6.00`) | `7.89` (`6.59`) | **`5.89`** (`5.07`) | **-19.0%** |

*(At $\alpha = 2.75$, `Image-Wald` retains the advantage on diffuse/moderate regimes: `qwen25_1p5b` `16.04` vs `RC(F=0)` `18.33`, and `8.35×` faster than `Pair+Mendo` on native CALM-L; `RC-batch(F=0)` wins on concentrated `granite33_8b` `7.67` vs `8.26`.)*

---

## 5. Sealed Receipts Index (`../script/receipts/`)

| File | Role | SHA-256 |
|---|---|---|
| [THEOREM_I_INSTANCE_OPTIMALITY.md](THEOREM_I_INSTANCE_OPTIMALITY.md) | `[证明]` General-input instance optimality of `Image-Wald(r=⌊α⌋)` | — |
| [hybrid_bound_salvage_receipt.json](../script/receipts/hybrid_bound_salvage_receipt.json) | `[数值证书]` Salvaged E7 H2/H3 PREREG verdict (`KILL`) | `a0c6a2b86fa3...` |
| [adaptive_gate_receipt.json](../script/receipts/adaptive_gate_receipt.json) | `[数值证书]` 36 $\chi^2$ + 36 adversarial + 832 real-LLM spectra | `45cc30a077d3...` |
| [local_global_bridge_receipt.json](../script/receipts/local_global_bridge_receipt.json) | `[数值证书]` Exact log-space ROC + exact binary/ternary whole-batch TV | `50f5eb1bb681...` |
| [rc_batch_x1_receipt.json](../script/receipts/rc_batch_x1_receipt.json) | `[数值证书]` Exact real-label `RC-batch` across 768 LLM contexts × 5 $\alpha$ | `67d9ac3359db...` |

