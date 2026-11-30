# A4 offline reproducibility

Run these commands from the repository root with Python, NumPy, SciPy and `threadpoolctl` available. `screen.py` restricts BLAS to one CPU thread. The scripts perform no network operations.

```sh
python experiments/pro_screen/a4/screen.py
python experiments/pro_screen/a4/summarize.py
python experiments/pro_screen/a4/audit.py
```

`protocol.json` fixes the independent Fourier–Galerkin experiment and group split. `precision_check.json` fixes the float32 native-register check after inspection of discovery group 0 and before running any held-out group. `wave_physics.py` implements the physical prior and propagator. `screen.py` produces 32 group records, including two matched-pair strata per group. `summarize.py` recomputes group-level confidence intervals. `audit.py` rechecks the included official 16-trajectory subset and validates the modal solver against a separate FFT right-hand side. The internal synthetic group labels 0–31 are unrelated to the official dataset's group IDs. Outputs and the full interpretation are in `results/pro_screen/a4`.

The archived release subset is CC BY 4.0. It preserves rows 0–15 from the authors' uncompressed `vecs.npy` member. Their float32 bytes have SHA-256 `3f8822987150df21464659d6b91c8240e16b9c180b6f427444320e2c2e9288cc`. The saved subset and independent generator suffice to reproduce the delivered results offline. [Original dataset and attribution](https://huggingface.co/datasets/coarse-grained-forecasting-benchmark/het-waves/tree/41d0bd5b1564ffea1296907cdf711aa31e0d6d23)
