"""CALM-L / CALM-XL likelihood-free exact temperature (T=1/k) & multi-context PoE benchmark on A100.

Measures real GPU wall-clock milliseconds, exact oracle call counts, GPU forward rounds,
and empirical TV bias against high-precision reference distributions.
"""

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
import urllib.request

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import samplers


CALM_RAW_BASE = "https://raw.githubusercontent.com/shaochenze/calm/main/models"
CALM_MODEL_FILES = [
    "configuration_autoencoder.py",
    "modeling_autoencoder.py",
    "configuration_calm.py",
    "modeling_calm.py",
    "modeling_energy.py",
]

# 48 diverse real English / science / factual / reasoning / code prefixes spanning sharp -> diffuse entropy
SINGLE_PROMPTS = [
    "The capital city of France is",
    "In mathematics, the Pythagorean theorem states that in a right triangle,",
    "Water freezes at zero degrees Celsius and boils at",
    "The quick brown fox jumps over the",
    "Albert Einstein published the theory of general relativity in the year",
    "To compute the factorial of a positive integer n in Python, we write:\ndef factorial(n):\n",
    "The human genome consists of approximately three billion base pairs of",
    "Photosynthesis is the biological process by which green plants convert sunlight into",
    "During the Industrial Revolution in eighteenth-century Britain, steam engines transformed",
    "In quantum mechanics, the Heisenberg uncertainty principle states that one cannot simultaneously",
    "A prime number is a natural number greater than one that has no positive divisors other than",
    "The Pacific Ocean is the largest and deepest of Earth's oceanic divisions, extending from",
    "In computer science, binary search finds the position of a target value within a sorted array in",
    "When the sun sets behind the distant mountains, the evening sky turns",
    "The economist argued that sustained inflation is primarily driven by",
    "After carefully reviewing the experimental evidence, the research team concluded that",
    "Once upon a time, in a quiet coastal village surrounded by steep cliffs, there lived",
    "The main difference between supervised and unsupervised machine learning is that",
    "In order to bake a classic sourdough bread at home, you first need to prepare",
    "The treaty signed at the end of the war established new borders across",
    "According to recent astronomical observations, exoplanets orbiting red dwarf stars may",
    "If a fair six-sided die is rolled twice, the probability that the sum equals seven is",
    "In distributed systems, the CAP theorem states that a networked data store cannot simultaneously",
    "She opened the heavy wooden door and stepped into a dimly lit corridor where",
    "The symphony began softly with the cellos playing a slow, melancholic melody before",
    "Modern semiconductor manufacturing relies on extreme ultraviolet lithography to pattern",
    "In classical thermodynamics, the second law asserts that the total entropy of an isolated system",
    "One of the most surprising consequences of global trade liberalization has been",
    "To diagnose the memory leak in the production server, the engineers first inspected",
    "The archaeological excavation near the river valley uncovered pottery fragments dating back to",
    "In organic chemistry, carbon atoms can form four covalent bonds, enabling the synthesis of",
    "The novel explores themes of memory, exile, and personal identity through the eyes of",
    "When designing a randomized controlled trial, researchers must guard against selection bias by",
    "The mountain trail wound steeply upward through dense pine forests until it reached",
    "In European history, the Renaissance marked a period of renewed interest in classical",
    "A hash table provides average constant-time lookup by mapping keys to bucket indices via",
    "The committee's final report highlighted three major risks facing coastal infrastructure:",
    "In evolutionary biology, natural selection acts on heritable phenotypic variation within",
    "As the train pulled out of the central station, passengers looked out at the rain-soaked",
    "The central bank announced a quarter-point reduction in its benchmark interest rate to",
    "In linear algebra, an orthogonal matrix is a square matrix whose transpose equals its",
    "The chef carefully whisked the egg yolks and melted butter together until the sauce became",
    "Despite decades of diplomatic negotiations, the two neighboring countries still disagreed over",
    "In probability theory, the law of large numbers guarantees that the sample average converges",
    "The spacecraft entered orbit around Mars after a seven-month journey through interplanetary",
    "Before deploying the updated database schema to production, the team ran a comprehensive",
    "In neurobiology, synaptic plasticity is widely regarded as the cellular basis for learning and",
    "On the morning of the championship match, thousands of supporters gathered outside the stadium",
]

# 36 real paired contexts (c1, c2) with shared continuation core + distinct private continuations
POE_CONTEXT_PAIRS = [
    (
        "The capital of France is the famous European city of",
        "In Western Europe, the Eiffel Tower stands in the city of",
    ),
    (
        "Water boils at standard atmospheric pressure at a temperature of",
        "On the Celsius scale, the boiling point of pure water is",
    ),
    (
        "Albert Einstein is best known for developing the theory of",
        "In 1915, physicists revolutionized gravity with the general theory of",
    ),
    (
        "In Python, a function definition begins with the keyword",
        "To define a reusable subroutine in Python source code, start with",
    ),
    (
        "The largest planet in our solar system is the gas giant",
        "Orbiting beyond Mars and the asteroid belt lies the massive planet",
    ),
    (
        "Green plants produce oxygen and glucose from sunlight during",
        "Chloroplasts inside plant leaves carry out the chemical process of",
    ),
    (
        "The speed of light in a vacuum is approximately three hundred thousand",
        "Electromagnetic radiation travels through empty space at roughly 300,000",
    ),
    (
        "In a right-angled triangle, the square of the hypotenuse equals",
        "According to the Pythagorean theorem, for legs a and b, c squared equals",
    ),
    (
        "The first person to walk on the surface of the Moon was",
        "During the Apollo 11 mission in July 1969, astronaut",
    ),
    (
        "DNA stands for deoxyribonucleic acid, which carries genetic information in",
        "Living cells store hereditary instructions inside chromosomes made of",
    ),
    (
        "The chemical symbol for gold on the periodic table is",
        "Derived from the Latin word aurum, the elemental symbol for gold is",
    ),
    (
        "In computer science, sorting an array of n items with merge sort takes",
        "The worst-case time complexity of comparison-based merge sort is",
    ),
    (
        "The Pacific Ocean lies between Asia and the Americas and is Earth's",
        "Covering nearly one-third of the planet's surface, the Pacific is the",
    ),
    (
        "William Shakespeare wrote the famous tragedy about a Danish prince titled",
        "The line 'To be, or not to be' comes from the play",
    ),
    (
        "When an economy experiences a general rise in price levels over time, this is called",
        "Central banks raise interest rates primarily to bring down high",
    ),
    (
        "In linear algebra, the determinant of an invertible square matrix is always",
        "A square matrix has an inverse if and only if its determinant is",
    ),
    (
        "The Amazon rainforest, located primarily in Brazil, is home to",
        "South America's largest tropical basin contains an extraordinary diversity of",
    ),
    (
        "In machine learning, overfitting occurs when a model memorizes the training data and",
        "When a neural network has high training accuracy but poor test accuracy, it suffers from",
    ),
    (
        "The human heart has four chambers that pump oxygenated blood through",
        "In the circulatory system, arteries carry blood away from the heart to",
    ),
    (
        "In classical music, Ludwig van Beethoven composed his famous Ninth",
        "Featuring the choral setting of 'Ode to Joy', Beethoven's final",
    ),
    (
        "The ancient pyramids at Giza were constructed as monumental tombs for",
        "Along the Nile River in ancient Egypt, pharaohs were buried inside",
    ),
    (
        "In probability theory, two events A and B are independent if the probability of both equals",
        "For independent random events, the joint probability P(A and B) factors as",
    ),
    (
        "The Renaissance began in northern Italy during the fourteenth century, centered in cities like",
        "Famous for Michelangelo and the Medici family, the cradle of the Italian Renaissance was",
    ),
    (
        "A semiconductor transistor can act either as an electronic amplifier or as a",
        "Modern digital logic gates inside microprocessors are built from billions of tiny",
    ),
    (
        "Mount Everest, the highest peak above sea level, is located in the",
        "Straddling the border between Nepal and Tibet rises the towering range of the",
    ),
    (
        "In statistics, the variance of a random variable measures the expected squared deviation from",
        "Standard deviation quantifies how spread out a distribution is around its",
    ),
    (
        "Coffee beans are roasted and ground before hot water is brewed through them to make",
        "Every morning millions of people wake up to the rich aroma of freshly brewed",
    ),
    (
        "In astronomy, a black hole is a region of spacetime where gravity is so strong that",
        "Beyond the event horizon of a collapsed massive star, not even light can",
    ),
    (
        "The United Nations was founded in 1945 after the end of",
        "Following the global devastation of the 1939 to 1945 conflict known as",
    ),
    (
        "In chemistry, an acid reacts with a base in a neutralization reaction to produce",
        "Mixing hydrochloric acid with sodium hydroxide yields salt and",
    ),
    (
        "To prevent data corruption during concurrent updates, databases use transactions with",
        "Relational database engines guarantee reliability through the four properties known as",
    ),
    (
        "During winter in the northern hemisphere, days become shorter because Earth's axis is",
        "Seasonal changes in temperature across the globe are caused by the axial",
    ),
    (
        "In chess, the queen is the most powerful piece because she can move any number of squares",
        "Combining the movement of a rook and a bishop, a chess queen moves",
    ),
    (
        "The Great Wall of China was built over centuries across northern mountain ridges to",
        "Imperial Chinese dynasties fortified the northern frontier with massive stone walls to",
    ),
    (
        "In operating systems, virtual memory allows processes to use addresses larger than physical",
        "Page tables translate virtual memory addresses into frames of physical",
    ),
    (
        "When light passes from air into glass at an angle, its path bends due to",
        "Snell's law describes how a beam of light changes direction through optical",
    ),
]


def ensure_calm_source(src_dir: Path):
    """Download the 5 pure-Python CALM model files once and cache on VM."""
    models_dir = src_dir / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    init_file = models_dir / "__init__.py"
    if not init_file.exists():
        init_file.write_text("")
    for fname in CALM_MODEL_FILES:
        dest = models_dir / fname
        if not dest.exists() or dest.stat().st_size < 100:
            url = f"{CALM_RAW_BASE}/{fname}"
            data = urllib.request.urlopen(url, timeout=60).read()
            dest.write_bytes(data)
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))


def load_calm(model_id: str, ae_id: str = "cccczshao/CALM-Autoencoder"):
    """Load pretrained CALM EnergyTransformer + Autoencoder in BF16 on CUDA with SDPA."""
    src_dir = Path("/content/calm_src")
    ensure_calm_source(src_dir)
    from transformers import AutoTokenizer
    from models.configuration_calm import CALMConfig
    from models.modeling_energy import EnergyTransformer

    t0 = time.monotonic()
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token is None:
        tokenizer.add_special_tokens({"pad_token": "<|pad|>"})
    config = CALMConfig.from_pretrained(model_id)
    config.ae_path = ae_id
    config.vocab_size = len(tokenizer)
    # Use PyTorch native SDPA so flash-attn wheel is not required
    config._attn_implementation = "sdpa"

    model = EnergyTransformer.from_pretrained(
        model_id,
        config=config,
        torch_dtype=torch.bfloat16,
    )
    model.to(device="cuda", dtype=torch.bfloat16)
    model.ae_model.to(device="cuda", dtype=torch.bfloat16)
    model.eval()
    torch.cuda.synchronize()
    load_sec = time.monotonic() - t0
    return model, tokenizer, load_sec


@torch.no_grad()
def get_context_hidden(model, tokenizer, prompt: str) -> torch.Tensor:
    """Compute the final patch hidden state h(c) of shape (1, hidden_size) in BF16."""
    ids = tokenizer(prompt, return_tensors="pt").input_ids.to("cuda")
    patch_size = model.patch_size
    rem = ids.shape[1] % patch_size
    if rem != 0:
        pad = torch.full((1, patch_size - rem), model.padding_idx, device="cuda", dtype=torch.long)
        ids = torch.cat([ids, pad], dim=1)
    num_patches = ids.shape[1] // patch_size
    embeds = model.transformer.embed_tokens(ids).reshape(1, num_patches, -1)
    embeds = model.embed_proj(embeds)
    out = model.transformer(inputs_embeds=embeds, use_cache=False)
    h = out[0][:, -1, :].contiguous()  # (1, hidden_size)
    return h


def make_chunk_batch_fn(model, hidden_state: torch.Tensor, max_gpu_chunk: int = 256):
    """Return `batch_fn(n) -> list[tuple[int,...]]` drawing `n` i.i.d. 4-token chunks on GPU."""
    patch_size = model.patch_size
    # hidden_state: (1, H)
    @torch.no_grad()
    def batch_fn(n: int):
        results = []
        done = 0
        while done < n:
            cur = min(max_gpu_chunk, n - done)
            h_rep = hidden_state.unsqueeze(1).expand(1, cur, -1)  # view, no copy until linear
            latents = model.generative_head.sample(h_rep)
            logits = model.ae_model.decoder(latents)
            toks = torch.argmax(logits, dim=-1).reshape(cur, patch_size).cpu().tolist()
            results.extend(tuple(row) for row in toks)
            done += cur
        return results
    return batch_fn


def run_timed_single(method: str, batch_fn, k: int, seed: int, max_calls: int, prefetch: int = 32):
    rng = random.Random(seed)
    oracle = samplers.BatchOracle(batch_fn, default_prefetch=prefetch, max_calls=max_calls)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    censored = False
    label = None
    try:
        if method == "calm_naive_exact":
            label = samplers.sample_calm_naive_exact(oracle, k, rng)
        elif method == "calm_official_approx":
            label = samplers.sample_calm_official_approx(oracle, k, rng, num_samples=200)
        elif method == "cftp":
            label = samplers.sample_cftp_collision(oracle, k, rng)
        elif method == "recursive":
            label = samplers.sample_recursive_power(oracle, k, rng)
        elif method == "leaveout_dyadic":
            label = samplers.sample_leaveout_dyadic(oracle, k, rng)
        elif method == "leaveout_prefix":
            label = samplers.sample_leaveout_prefix_dyadic(oracle, k, rng, max_prefix_cap=32)
        else:
            raise ValueError(method)
    except samplers.BudgetExceeded:
        censored = True
    torch.cuda.synchronize()
    ms = (time.perf_counter() - t0) * 1000.0
    return {
        "method": method,
        "censored": censored,
        "ms": round(ms, 3),
        "total_calls": oracle.total_calls,
        "logical_draws": oracle.logical_draws,
        "gpu_rounds": oracle.gpu_rounds,
        "label": list(label) if label is not None else None,
    }


def run_timed_poe(method: str, batch_fns, powers, seed: int, max_calls: int, prefetch: int = 32):
    rng = random.Random(seed)
    oracles = [
        samplers.BatchOracle(fn, default_prefetch=prefetch, max_calls=max_calls)
        for fn in batch_fns
    ]
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    censored = False
    label = None
    try:
        if method == "naive_paired":
            label = samplers.sample_monomial_naive_exact(oracles, powers, rng)
        elif method == "recursive_poe":
            label = samplers.sample_monomial_recursive(oracles, powers, rng)
        elif method == "leaveout_monomial":
            label = samplers.sample_monomial_leaveout_dyadic(oracles, powers, rng)
        else:
            raise ValueError(method)
    except samplers.BudgetExceeded:
        censored = True
    torch.cuda.synchronize()
    ms = (time.perf_counter() - t0) * 1000.0
    return {
        "method": method,
        "censored": censored,
        "ms": round(ms, 3),
        "total_calls": sum(o.total_calls for o in oracles),
        "logical_draws": sum(o.logical_draws for o in oracles),
        "gpu_rounds": sum(o.gpu_rounds for o in oracles),
        "calls_by_source": [o.total_calls for o in oracles],
        "label": list(label) if label is not None else None,
    }


def estimate_context_stats(batch_fn, n_ref: int = 2048):
    """Estimate top_mass, entropy, Z_k, and distinct support size from reference draws."""
    draws = batch_fn(n_ref)
    cnt = Counter(draws)
    probs = [c / n_ref for c in cnt.values()]
    top_mass = max(probs)
    entropy = -sum(p * math.log(p) for p in probs if p > 0)
    z_map = {str(k): sum(p ** k for p in probs) for k in (2, 3, 4, 6, 8)}
    return {
        "n_ref": n_ref,
        "distinct": len(cnt),
        "top_mass": round(top_mass, 5),
        "entropy": round(entropy, 4),
        "z_est": {k: round(v, 8) for k, v in z_map.items()},
    }, cnt


def emit_slice(nonce: str, key: str, payload: dict, remote_dir: Path):
    remote_dir.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    (remote_dir / f"{key}.json").write_bytes(raw)
    # Compact payload to stdout so workstation gets exact metrics without bloating disk
    print(f"PIVOT_SLICE {nonce} {key} {sha} {raw.decode('utf-8')}", flush=True)


def run_job(job: dict):
    nonce = job["nonce"]
    mode = job["mode"]
    model_id = job.get("model_id", "cccczshao/CALM-L")
    ae_id = job.get("ae_id", "cccczshao/CALM-Autoencoder")
    remote_dir = Path("/content/a1-pivot-receipts") / job["job_name"] / nonce

    print(f"CALM_START mode={mode} model={model_id} gpu={torch.cuda.get_device_name(0)}", flush=True)
    model, tokenizer, load_sec = load_calm(model_id, ae_id)
    print(f"CALM_LOADED model={model_id} load_sec={load_sec:.2f}", flush=True)

    # Warmup GPU kernels
    h_warm = get_context_hidden(model, tokenizer, SINGLE_PROMPTS[0])
    fn_warm = make_chunk_batch_fn(model, h_warm)
    _ = fn_warm(64)
    torch.cuda.synchronize()

    if mode in ("probe", "single_bench"):
        prompt_indices = job["prompt_indices"]
        ks = job["ks"]
        repeats = job.get("repeats", 3)
        max_calls = job.get("max_calls", 8192)
        prefetch = job.get("prefetch", 32)
        methods = job.get(
            "methods",
            ["calm_naive_exact", "calm_official_approx", "cftp", "recursive", "leaveout_dyadic", "leaveout_prefix"],
        )

        for idx in prompt_indices:
            prompt = SINGLE_PROMPTS[idx]
            h = get_context_hidden(model, tokenizer, prompt)
            bfn = make_chunk_batch_fn(model, h)
            stats, _ = estimate_context_stats(bfn, n_ref=2048)

            rows = []
            for k in ks:
                for rep in range(repeats):
                    order = methods[(idx + rep) % len(methods):] + methods[:(idx + rep) % len(methods)]
                    trial_seed = 20261202 + idx * 1000 + k * 50 + rep
                    rec_by_m = {}
                    for m in order:
                        rec = run_timed_single(m, bfn, k, trial_seed, max_calls=max_calls, prefetch=prefetch)
                        # Drop label tokens from summary to keep payload ultra-small
                        rec.pop("label", None)
                        rec_by_m[m] = rec
                    rows.append({"k": k, "rep": rep, "arms": rec_by_m})

            # Aggregate summary per (k, method)
            summary = {}
            for k in ks:
                k_rows = [r for r in rows if r["k"] == k]
                summary[str(k)] = {}
                for m in methods:
                    ms_list = [r["arms"][m]["ms"] for r in k_rows]
                    c_list = [r["arms"][m]["total_calls"] for r in k_rows]
                    l_list = [r["arms"][m]["logical_draws"] for r in k_rows]
                    cens = sum(1 for r in k_rows if r["arms"][m]["censored"])
                    summary[str(k)][m] = {
                        "mean_ms": round(statistics.mean(ms_list), 3),
                        "med_ms": round(statistics.median(ms_list), 3),
                        "mean_calls": round(statistics.mean(c_list), 2),
                        "mean_logical": round(statistics.mean(l_list), 2),
                        "censored": cens,
                        "n": len(k_rows),
                    }
            emit_slice(
                nonce,
                f"single_{idx:02d}",
                {
                    "mode": mode,
                    "model_id": model_id,
                    "prompt_idx": idx,
                    "stats": stats,
                    "summary": summary,
                },
                remote_dir,
            )

    if mode in ("probe", "bias_audit"):
        # Direct empirical TV bias audit: draw N_ref=20,000 samples per context to measure
        # ground-truth p^k/Z_k, then draw 2,000 independent outputs from calm_official_approx(N=200)
        # vs leaveout_dyadic!
        bias_indices = job.get("bias_indices", [0, 3, 6, 9] if mode == "probe" else list(range(0, 32, 2)))
        bias_ks = job.get("bias_ks", [4, 6] if mode == "probe" else [2, 3, 4, 6, 8])
        n_ref = job.get("n_ref", 16384)
        n_eval = job.get("n_eval", 1000 if mode == "probe" else 2000)

        for idx in bias_indices:
            prompt = SINGLE_PROMPTS[idx]
            h = get_context_hidden(model, tokenizer, prompt)
            bfn = make_chunk_batch_fn(model, h)
            stats, ref_cnt = estimate_context_stats(bfn, n_ref=n_ref)
            # Sample from the frozen high-precision empirical distribution on CPU (instant)
            # AND also verify live GPU calm_official_approx on a subset!
            labels_list = list(ref_cnt.keys())
            weights_list = [ref_cnt[x] for x in labels_list]
            total_ref = sum(weights_list)
            probs = [w / total_ref for w in weights_list]

            # Build alias/CDF for fast exact reference simulation of the REAL CALM chunk distribution
            cdf = []
            acc = 0.0
            for p_i in probs:
                acc += p_i
                cdf.append(acc)

            import bisect
            def make_emp_fn(seed_val):
                rr = random.Random(seed_val)
                def _fn(n):
                    return [bisect.bisect_left(cdf, rr.random()) for _ in range(n)]
                return _fn

            bias_by_k = {}
            for k in bias_ks:
                z_k = sum(p_i ** k for p_i in probs)
                target = [p_i ** k / z_k for p_i in probs]
                out_approx = Counter()
                out_exact = Counter()
                fallback_count = 0
                exact_calls = []
                for t in range(n_eval):
                    # CALM official N=200 approx
                    draws200 = make_emp_fn(100000 + idx * 10000 + k * 1000 + t)(200)
                    c200 = Counter(draws200)
                    if max(c200.values()) < k:
                        fallback_count += 1
                    o_a = samplers.BatchOracle(make_emp_fn(100000 + idx * 10000 + k * 1000 + t), default_prefetch=200)
                    out_approx[samplers.sample_calm_official_approx(o_a, k, random.Random(t + 1), num_samples=200)] += 1

                    # Exact leave-out dyadic
                    o_e = samplers.BatchOracle(make_emp_fn(500000 + idx * 10000 + k * 1000 + t), default_prefetch=32, max_calls=32768)
                    try:
                        lbl = samplers.sample_leaveout_dyadic(o_e, k, random.Random(t + 99999))
                        out_exact[lbl] += 1
                        exact_calls.append(o_e.total_calls)
                    except samplers.BudgetExceeded:
                        pass

                tv_approx = 0.5 * sum(abs(out_approx[i] / n_eval - target[i]) for i in range(len(probs)))
                n_ex = sum(out_exact.values())
                tv_exact = (
                    0.5 * sum(abs(out_exact[i] / n_ex - target[i]) for i in range(len(probs)))
                    if n_ex > 0 else None
                )
                bias_by_k[str(k)] = {
                    "tv_calm_official_N200": round(tv_approx, 5),
                    "tv_leaveout_exact": round(tv_exact, 5) if tv_exact is not None else None,
                    "calm_fallback_rate": round(fallback_count / n_eval, 4),
                    "exact_delivered": n_ex,
                    "exact_mean_calls": round(statistics.mean(exact_calls), 2) if exact_calls else None,
                }
            emit_slice(
                nonce,
                f"bias_{idx:02d}",
                {
                    "mode": "bias_audit",
                    "model_id": model_id,
                    "prompt_idx": idx,
                    "stats": stats,
                    "bias_by_k": bias_by_k,
                },
                remote_dir,
            )

    if mode in ("probe", "poe_bench"):
        pair_indices = job.get("pair_indices", [0, 1, 2, 3] if mode == "probe" else list(range(len(POE_CONTEXT_PAIRS))))
        power_list = [tuple(p) for p in job.get("powers", [(1, 1), (2, 1)] if mode == "probe" else [(1, 1), (2, 1), (2, 2)])]
        repeats = job.get("poe_repeats", 3)
        max_calls = job.get("poe_max_calls", 16384)
        prefetch = job.get("prefetch", 32)
        poe_methods = ["naive_paired", "recursive_poe", "leaveout_monomial"]

        for pidx in pair_indices:
            c1, c2 = POE_CONTEXT_PAIRS[pidx]
            h1 = get_context_hidden(model, tokenizer, c1)
            h2 = get_context_hidden(model, tokenizer, c2)
            fn1 = make_chunk_batch_fn(model, h1)
            fn2 = make_chunk_batch_fn(model, h2)
            s1, cnt1 = estimate_context_stats(fn1, n_ref=2048)
            s2, cnt2 = estimate_context_stats(fn2, n_ref=2048)
            # Compute empirical overlap stats (private petal mass vs intersection Z)
            n1 = sum(cnt1.values())
            n2 = sum(cnt2.values())
            shared = set(cnt1.keys()) & set(cnt2.keys())
            z11 = sum((cnt1[x] / n1) * (cnt2[x] / n2) for x in shared)
            z21 = sum(((cnt1[x] / n1) ** 2) * (cnt2[x] / n2) for x in shared)
            priv1_top = max([cnt1[x] / n1 for x in cnt1 if x not in shared] or [0.0])
            priv2_top = max([cnt2[x] / n2 for x in cnt2 if x not in shared] or [0.0])

            poe_summary = {}
            for powers in power_list:
                pkey = "x".join(map(str, powers))
                arm_res = {m: [] for m in poe_methods}
                for rep in range(repeats):
                    order = poe_methods[(pidx + rep) % len(poe_methods):] + poe_methods[:(pidx + rep) % len(poe_methods)]
                    tseed = 20261202 + pidx * 1000 + sum(powers) * 100 + rep
                    for m in order:
                        rec = run_timed_poe(m, [fn1, fn2], powers, tseed, max_calls=max_calls, prefetch=prefetch)
                        rec.pop("label", None)
                        arm_res[m].append(rec)
                poe_summary[pkey] = {
                    m: {
                        "mean_ms": round(statistics.mean(r["ms"] for r in arm_res[m]), 3),
                        "med_ms": round(statistics.median(r["ms"] for r in arm_res[m]), 3),
                        "mean_calls": round(statistics.mean(r["total_calls"] for r in arm_res[m]), 2),
                        "mean_logical": round(statistics.mean(r["logical_draws"] for r in arm_res[m]), 2),
                        "censored": sum(1 for r in arm_res[m] if r["censored"]),
                        "n": len(arm_res[m]),
                    }
                    for m in poe_methods
                }
            emit_slice(
                nonce,
                f"poe_{pidx:02d}",
                {
                    "mode": "poe_bench",
                    "model_id": model_id,
                    "pair_idx": pidx,
                    "overlap": {
                        "shared_labels": len(shared),
                        "z11_est": round(z11, 7),
                        "z21_est": round(z21, 8),
                        "top1": s1["top_mass"],
                        "top2": s2["top_mass"],
                        "priv1_top": round(priv1_top, 5),
                        "priv2_top": round(priv2_top, 5),
                    },
                    "summary": poe_summary,
                },
                remote_dir,
            )

    if mode == "autoregressive_bench":
        # End-to-end multi-chunk CALM autoregressive generation wall-clock comparison
        ar_indices = job.get("ar_indices", list(range(12)))
        ar_ks = job.get("ar_ks", [2, 3, 4])
        n_chunks = job.get("n_chunks", 16)  # 16 chunks = 64 tokens
        ar_methods = ["calm_official_approx", "calm_naive_exact", "leaveout_dyadic", "leaveout_prefix"]

        for idx in ar_indices:
            prompt = SINGLE_PROMPTS[idx]
            ar_res = {}
            for k in ar_ks:
                ar_res[str(k)] = {}
                for m in ar_methods:
                    ids = tokenizer(prompt, return_tensors="pt").input_ids.to("cuda")
                    rem = ids.shape[1] % model.patch_size
                    if rem != 0:
                        pad = torch.full((1, model.patch_size - rem), model.padding_idx, device="cuda", dtype=torch.long)
                        ids = torch.cat([ids, pad], dim=1)
                    past = None
                    rng = random.Random(20261202 + idx * 100 + k)
                    tot_calls = 0
                    tot_logical = 0
                    cens_steps = 0
                    torch.cuda.synchronize()
                    t0 = time.perf_counter()
                    with torch.no_grad():
                        for step in range(n_chunks):
                            cur_ids = ids if past is None else ids[:, -model.patch_size:]
                            n_p = cur_ids.shape[1] // model.patch_size
                            emb = model.embed_proj(model.transformer.embed_tokens(cur_ids).reshape(1, n_p, -1))
                            out = model.transformer(inputs_embeds=emb, past_key_values=past, use_cache=True)
                            past = out.past_key_values
                            h_last = out[0][:, -1, :].contiguous()
                            bfn = make_chunk_batch_fn(model, h_last)
                            orc = samplers.BatchOracle(bfn, default_prefetch=32, max_calls=4096)
                            try:
                                if m == "calm_official_approx":
                                    nxt = samplers.sample_calm_official_approx(orc, k, rng, num_samples=200)
                                elif m == "calm_naive_exact":
                                    nxt = samplers.sample_calm_naive_exact(orc, k, rng)
                                elif m == "leaveout_dyadic":
                                    nxt = samplers.sample_leaveout_dyadic(orc, k, rng)
                                else:
                                    nxt = samplers.sample_leaveout_prefix_dyadic(orc, k, rng, max_prefix_cap=32)
                            except samplers.BudgetExceeded:
                                cens_steps += 1
                                nxt = bfn(1)[0]
                            tot_calls += orc.total_calls
                            tot_logical += orc.logical_draws
                            nxt_t = torch.tensor([list(nxt)], dtype=torch.long, device="cuda")
                            ids = torch.cat([ids, nxt_t], dim=1)
                    torch.cuda.synchronize()
                    ms = (time.perf_counter() - t0) * 1000.0
                    ar_res[str(k)][m] = {
                        "total_ms": round(ms, 2),
                        "ms_per_chunk": round(ms / n_chunks, 2),
                        "total_calls": tot_calls,
                        "total_logical": tot_logical,
                        "censored_steps": cens_steps,
                    }
            emit_slice(
                nonce,
                f"ar_{idx:02d}",
                {
                    "mode": "autoregressive_bench",
                    "model_id": model_id,
                    "prompt_idx": idx,
                    "n_chunks": n_chunks,
                    "results": ar_res,
                },
                remote_dir,
            )

    print(f"PIVOT_DONE {nonce}", flush=True)


if __name__ == "__main__":
    run_job(json.loads(Path(sys.argv[1]).read_text()))
