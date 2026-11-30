# Resolution-law weekend ledger (append-only)

One block per finished run, gate decision, freeze, descoping step or kill. Never edit or delete a past block;
correct mistakes with a new block that names the one it supersedes. Numbers are pasted from the JSON the
analysis script wrote, never typed from memory. Times come from `date -u`.

Template:

```
## <UTC time> · <RUN_ID or GATE or FREEZE or DESCOPE> · <SEALED|FAILED|PASS|PARTIAL|FAIL|KILL|FROZEN|BLOCKED>
- command: `<exact command>`
- manifest: <path> sha256 <hash>
- outputs: <path> rows <n>/<expected> rows_sha256 <hash>
- key numbers (from <json path>): <key = value, ...>
- checks: prefix-exactness <x>, remaining-cap <x>, duplicate-rate <x>, split <dev|test>
- anomalies / deviations: <none or DEVIATIONS.md#id>
- decision and next action: <...>
```


## 2026-11-27T12:59:06+00:00 · BOOTSTRAP · STARTED
- environment and frozen hashes: results/local_runs/resolution_law_20261128/analysis/bootstrap/environment.json
- ownership: foreign processes recorded and left in place

## 2026-11-27T13:00:11+00:00 · BOOTSTRAP · process inventory correction
- Darwin truncated the comm column when followed by command. The full-width process inventory is results/local_runs/resolution_law_20261128/analysis/bootstrap/environment_processes.json. The original receipt remains available.

## 2026-11-27T13:00:11+00:00 · B_local_gpu_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 python3 -B experiments/resolution_law/src/bootstrap_gpu.py
- receipt: results/local_runs/resolution_law_20261128/runs/B_local_gpu_v1
- rows: 3 / 3; ended 2026-11-27T12:59:58+00:00
- rows_sha256: 55c02b0e1d28815ddad3bcca11339ce2fe318a51c5edcd618461945624f45637

## 2026-11-27T13:02:27+00:00 · SPLITS · FROZEN
- command: python3 -B experiments/resolution_law/src/prepare_inputs.py splits
- experiments/resolution_law/splits.json sha256 94fd40a52674765c81b2f81eaa7a077060c54102fd0d5c580d4fbae6ee9a8e91
- Inputs contain benchmark questions, reference labels and root IDs. No generated test outcomes.

## 2026-11-27T13:09:01+00:00 · B_cal_L1_QM15_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_L1_QM15_dev_v1.json sha256 8076cab3cb1bb7ecfec079b58e2105add0bb25dfd37f19af07c6d047c88bda4d
- purpose: calibration
- expected rows: 64

## 2026-11-27T13:09:01+00:00 · B_cal_L3_QM15_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_L3_QM15_dev_v1.json sha256 903eb4a3b40a8b4cc1fe26c4321dc971343cf4e3f734023bd16fb594ca570673
- purpose: calibration
- expected rows: 128

## 2026-11-27T13:09:01+00:00 · B_cal_L2_Q3_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_L2_Q3_dev_v1.json sha256 626676552edc525b32deac43f6e6c691ac2e4516665af57a05550c15db5e3282
- purpose: calibration
- expected rows: 32

## 2026-11-27T13:09:01+00:00 · B_cal_L5_Q3_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_L5_Q3_dev_v1.json sha256 e9f872998c089948a6eb007fbac527503f0b82ccf2aa1a842e9a9b3225135301
- purpose: calibration
- expected rows: 64

## 2026-11-27T13:10:58+00:00 · B_cal_L1_QM15_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/resolution_law/src/llm_bank.py --manifest experiments/resolution_law/manifests/B_cal_L1_QM15_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L1_QM15_dev_v1
- rows: 64 / 64; ended 2026-11-27T13:10:57+00:00
- rows_sha256: 278e7c8958b6c0e2d05ff915e1c73b79747c0a78e590a4e81007bdf7aca197ed

## 2026-11-27T13:12:46+00:00 · B_cal_L3_QM15_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/resolution_law/src/llm_bank.py --manifest experiments/resolution_law/manifests/B_cal_L3_QM15_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L3_QM15_dev_v1
- rows: 128 / 128; ended 2026-11-27T13:11:18+00:00
- rows_sha256: cee26f0397a77953aa49ee1cee5ec5931a973480bbad9e46acf0e5c91b2009c0

## 2026-11-27T13:16:26+00:00 · B_cal_L3b_QM15_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_L3b_QM15_dev_v1.json sha256 fef7f126d3e8e9c309f93ae3ebe48c5fb387354c3d2d9b7892f53ced01fd74c7
- purpose: calibration
- expected rows: 64

## 2026-11-27T13:16:26+00:00 · G0_L1_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/G0_L1_dev_v1.json sha256 04303dbfe909c3a3ae6732e2545de2e8a9a25d9499cb333a8886299bb887583c
- purpose: gate_smoke
- expected rows: 8400

## 2026-11-27T13:16:26+00:00 · L1_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L1_bank_dev_v1.json sha256 da6ef117ba6dce8bff2a3c242f6ecc22daaa048812a69c9f9b781d0b4551326b
- purpose: atlas
- expected rows: 11200

## 2026-11-27T13:16:26+00:00 · L1_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L1_bank_test_v1.json sha256 4531f6f68ce36bb9f9bb82428ca8e937e2da13ca3c1eedb6ffdf24eabc38340e
- purpose: atlas
- expected rows: 14000

## 2026-11-27T13:16:26+00:00 · G0_L3_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/G0_L3_dev_v1.json sha256 3b21ca8d2ed3645f0620a4b656eedd2a4c715c8caa0708e7bce6157201c845d9
- purpose: gate_smoke
- expected rows: 21760

## 2026-11-27T13:16:26+00:00 · L3_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L3_bank_dev_v1.json sha256 b4590c7513390087d23b259caa4f30c547643e0f8808d0d08f65c6ac5eb17fbb
- purpose: atlas
- expected rows: 32640

## 2026-11-27T13:16:26+00:00 · L3_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L3_bank_test_v1.json sha256 ed4663efa09f7f210a1ba6c576ab0db65f8d4018058649f6d154d316eb50844c
- purpose: atlas
- expected rows: 40800

## 2026-11-27T13:16:26+00:00 · CPU_golden_grader_v1 · attempt 1 · SEALED
- command: env PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader python3 -B experiments/resolution_law/tests/test_golden_grader.py
- receipt: results/local_runs/resolution_law_20261128/runs/CPU_golden_grader_v1
- rows: 40 / 40; ended 2026-11-27T13:15:21+00:00
- rows_sha256: a5cb4ef4e68a64af03cd42817aed4241efa5b8932ce055f6dadef3905f50ccbc

## 2026-11-27T13:16:26+00:00 · CPU_exact_trees_v1 · attempt 1 · SEALED
- command: python3 -B experiments/resolution_law/tests/check_identities.py
- receipt: results/local_runs/resolution_law_20261128/runs/CPU_exact_trees_v1
- rows: 2000 / 2000; ended 2026-11-27T13:15:30+00:00
- rows_sha256: 842439cdbf5ddcb8d55e0d03b095eeab26966a65923504f2243b56666cb672f7

## 2026-11-27T13:18:03+00:00 · B_cal_L2_Q3_dev_v1 · attempt 1 · FAILED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/resolution_law/src/llm_bank.py --manifest experiments/resolution_law/manifests/B_cal_L2_Q3_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L2_Q3_dev_v1
- rows: 0 / 32; ended 2026-11-27T13:18:03+00:00
- failure: OWN_RESOURCE_STOP_WRAPPER_EXIT_BEFORE_RECEIPT

## 2026-11-27T13:18:03+00:00 · CALIBRATION · resource recovery
- The Q3 run crossed the available-RAM floor. Main signaled its own wrapper. Both run PIDs subsequently exited; the wrapper raised PermissionError during its process-group escalation and did not finalize the attempt.
- The missing FAILED receipt now records the observed dead PIDs, actual row count, and unknown child exit status. The ordinary wrapper will reconcile its stale lock.
- Reduce only the concurrency ceiling and allocation cache. Every scientific manifest field and per-row sampling key is retained. The next launch is attempt two.

## 2026-11-27T13:18:59+00:00 · G0 diagnostic subsets · FROZEN
- results/local_runs/resolution_law_20261128/analysis/bootstrap/smoke_diagnostic_design.json sha256 f2b02f32c29539f228c7cd7b105bab46cdce24a5fdc1980fa50208a4811844bf
- Pilot subset positions fixed before G0 generation. The gate reads complete, minimum-qualified smoke banks.

## 2026-11-27T13:20:31+00:00 · B_cal_D1_events_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_D1_events_dev_v1.json sha256 354ab20a42e889fe5d8f7b954179f9743eda9b9efc886e21d85d31ee8b7bf189
- purpose: calibration
- expected rows: 256

## 2026-11-27T13:23:57+00:00 · CPU_thought_anchors_v1 · attempt 1 · SEALED
- command: python3 -B experiments/resolution_law/src/archive_rows.py thought
- receipt: results/local_runs/resolution_law_20261128/runs/CPU_thought_anchors_v1
- rows: 80 / 80; ended 2026-11-27T13:23:39+00:00
- rows_sha256: 732b634bd288454821776263d521baaff2e87811c4c256da3023633d48df3800

## 2026-11-27T13:23:57+00:00 · CPU_prefix_archive_v1 · attempt 1 · SEALED
- command: python3 -B experiments/resolution_law/src/archive_rows.py prefix
- receipt: results/local_runs/resolution_law_20261128/runs/CPU_prefix_archive_v1
- rows: 273 / 273; ended 2026-11-27T13:23:40+00:00
- rows_sha256: 31e208a01396b613e1712f662df70578de08ce14f4e3dd1fd0975ca0911d276c

## 2026-11-27T13:25:01+00:00 · B_cal_L2_Q3_dev_v1 · attempt 2 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/B_cal_L2_Q3_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L2_Q3_dev_v1
- rows: 32 / 32; ended 2026-11-27T13:24:14+00:00
- rows_sha256: 40e215d51a39cd40deb6976d3a069f71185a669bcdf635de2a4f6b7daed6dc9e

## 2026-11-27T13:26:19+00:00 · L2_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L2_bank_dev_v1.json sha256 62fafa83dbdac1fd792d58cfd5434b9c79cfe68f5779449547d1845af13b5d3e
- purpose: atlas
- expected rows: 1968

## 2026-11-27T13:26:19+00:00 · L2_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L2_bank_test_v1.json sha256 e317ff1dd1ad8c71cf798c780ae212e9807d686931300e60e97f5884fc78b2d9
- purpose: atlas
- expected rows: 2952

## 2026-11-27T13:26:45+00:00 · G0_D1_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/G0_D1_dev_v1.json sha256 bae9084fc28d4c2eaa2d862af2ce515f4687e93d17ca63db72709cbf0866c3aa
- purpose: gate_smoke
- expected rows: 16896

## 2026-11-27T13:26:45+00:00 · D1_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/D1_bank_dev_v1.json sha256 8dc644c5e5703888e55367ce5eb851f8dc9173cacd184bc6421fd64ce93b0a30
- purpose: atlas
- expected rows: 115712

## 2026-11-27T13:26:45+00:00 · D1_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/D1_bank_test_v1.json sha256 9a27f55e8e4bffc1315c1c5bbc6287e29d2382ed0ebf0a8babbeede8a51b7024
- purpose: atlas
- expected rows: 115712

## 2026-11-27T13:26:45+00:00 · B_cal_D1_events_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/diffusion_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/B_cal_D1_events_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_D1_events_dev_v1
- rows: 256 / 256; ended 2026-11-27T13:25:10+00:00
- rows_sha256: 8d4c4334f446da6e1ccf8b30f850c1d288df1de2553887f5429b26d6aadbb1c2

## 2026-11-27T13:26:45+00:00 · Phase B · VERIFIED
- Both local inference paths and the offline grader have sealed bootstrap evidence. Salted public split and all P0 bank manifests are fixed in the ledger. The registered test manifests contain designs only.
- Next: independent dev G0 banks and guarded numerical gate analysis.

## 2026-11-27T13:30:19+00:00 · CPU_extended_theory_v1 · attempt 1 · SEALED
- command: python3 -B experiments/resolution_law/tests/check_extended.py
- receipt: results/local_runs/resolution_law_20261128/runs/CPU_extended_theory_v1
- rows: 2000 / 2000; ended 2026-11-27T13:29:17+00:00
- rows_sha256: 415f5262ec30b84882c96647416ae7707e7d70faad260a4f12dfed485f9e3b37

## 2026-11-27T13:37:34+00:00 · Theory · VERIFIED
- theory/proofs/resolution_law.md sha256 8f334a78baf4e85cd54370b57ecd26df6b3a87e899eb1d9154372fa67238d004
- receipts: results/local_runs/resolution_law_20261128/analysis/theory/exact.json and reviews/redteam/T1.md through T10.md
- The core exact check enumerated 2000 independent seeded trees.
- The maximum absolute core identity discrepancy was 0.0.
- The two-lane covariance ceiling had 0 violations.
- The extended check evaluated 2000 synthetic instances.
- The maximum extended discrepancy was 0.0 in the production checker.
- The finite-success branching threshold, fixed-marginal coupling optimum, multistage selection bound and conditional allocator guarantee are stated with their hypotheses.

## 2026-11-27T14:14:45+00:00 · B_cal_D2_events_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_D2_events_dev_v1.json sha256 bfff4fb89d5832f1e80a15fbb8c0935d1dfb9fc541542ce0ec2000fdf3564aa6
- purpose: calibration
- expected rows: 128

## 2026-11-27T14:14:45+00:00 · D1_lambda_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/D1_lambda_dev_v1.json sha256 c7e669e2bfe7fe9027fb888c4158109345dcb474e54dadf407ad699b95ef0e02
- purpose: lambda_calibration
- expected rows: 20480

## 2026-11-27T14:17:26+00:00 · CPU_mbpp_dev_reference_v1 · attempt 1 · SEALED
- command: python3 -B experiments/resolution_law/tests/check_mbpp_reference.py
- receipt: results/local_runs/resolution_law_20261128/runs/CPU_mbpp_dev_reference_v1
- rows: 80 / 80; ended 2026-11-27T14:16:24+00:00
- rows_sha256: 09887a6868ad5ce54ecd33adc659c61ce6d5d66d4edebb2c44ff670c9eaad88e

## 2026-11-27T14:19:00+00:00 · Duplicate mechanism diagnostic · FROZEN
- experiments/resolution_law/src/duplicate_diagnostic.py sha256 b81d422f0a3916095dfdbec5fdc11ad7e0f84c4139d5a65b9e59f33080814878
- A base’s original suffix is a conditionally independent draw from the same prefix whenever the base is still active at the stopping time. Compare each sibling to that held-out base suffix and compare unordered sibling pairs, with paired bootstrap by problem. Preserve the preregistered unconditional fresh comparison and its verdict.
- Exact independent-draw construction: results/local_runs/resolution_law_20261128/analysis/diagnostics/duplicate_toy.json sha256 97ddce7aaa4efb7f0e367acbe79c4919893f7f16df172d0b90b7461dbaa19f6a
- Scope: diagnose convergence versus RNG reuse. This does not change any registered gate or authorize proceeding past a failed gate.

## 2026-11-27T14:19:00+00:00 · B_cal_L4_Q3_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/B_cal_L4_Q3_dev_v1.json sha256 44903ead7e49ea2d5a1b87fa945748f8f8a25e2b057a03de513cd7178bb9c309
- purpose: calibration
- expected rows: 64

## 2026-11-27T14:24:28+00:00 · L4 reference grader · VERIFIED
- receipt: results/local_runs/resolution_law_20261128/analysis/bootstrap/mbpp_reference.json sha256 ba0d0cc6818f6897a9a6b73b7185c6cd5b04f033f465ef2064d3415377fa2323
- max-effort review: results/local_runs/resolution_law_20261128/reviews/code/mbpp_startup_root_cause.md sha256 a6c9640a8f18320f5e972f7e981e2c36fe482a4be27c21b5a7ce3bc9180fb17e
- The local loader and worker resource initialization were repaired before the L4 manifest. All scheduled dev reference assertions were scored. The paper must identify the restricted Python success event and retain unsupported and failing reference rows.

## 2026-11-27T14:29:04+00:00 · G0_L1_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/G0_L1_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/G0_L1_dev_v1
- rows: 8400 / 8400; ended 2026-11-27T14:28:58+00:00
- rows_sha256: c9751082837009d00e54d8c20ec4843ccd44414831e019e066bf283ade62c8a7

## 2026-11-27T14:30:30+00:00 · G0 L1 · sealed analysis
- raw evidence: results/local_runs/resolution_law_20261128/analysis/smoke/L1_dev.json
- L1 registered duplicate excess is 0.060312764158918016.
- L1 matched-prefix duplicate excess is -0.0019653423499577244.
- L1 matched-prefix duplicate interval is [-0.007335709208022625, 0.003215991475922758].
- The registered point criterion is exceeded. The independent original-suffix collision comparison was specified before this seal. G0 remains undecided until all cells and R1 are available.

## 2026-11-27T14:52:17+00:00 · G0_L3_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/G0_L3_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/G0_L3_dev_v1
- rows: 21760 / 21760; ended 2026-11-27T14:52:17+00:00
- rows_sha256: f785aa138fab6cde4748877e9629437241b74507a13ae38901f97f8a1d523e36

## 2026-11-27T14:53:52+00:00 · G0 L3 · sealed analysis
- results/local_runs/resolution_law_20261128/analysis/diagnostics/duplicate_G0_L3_dev_v1.json sha256 c94740fd4eddf494577f9b987254a3c72a81128a0a978f9f8d094154392236f3
- L3 registered duplicate excess is 0.1982015204811075.
- L3 matched-prefix duplicate excess is 0.011850391467150834.
- L3 matched-prefix duplicate interval is [-0.0005638774525001386, 0.024880208948952234].
- The registered fresh comparison exceeds its cutoff. Both LLM banks will enter the original gate exactly as measured.

## 2026-11-27T15:05:00+00:00 · G0_D1_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/diffusion_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/G0_D1_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/G0_D1_dev_v1
- rows: 16896 / 16896; ended 2026-11-27T15:05:00+00:00
- rows_sha256: 7eb4137842c33de915a4427d1337961d5ab385679394f61bfb96d6ba3fddb932

## 2026-11-27T15:06:21+00:00 · G0 registered checks · ORIGINAL CRITERIA NOT ALL MET
- results/local_runs/resolution_law_20261128/analysis/gates/G0_unadjudicated.json sha256 4eac3ab14ad31d097c2328c3ab1071c9a3228a3e9638472b9777dfd925da0d57
- The original section 7 truth table assigns no clean verdict to the two LLM pipeline threshold misses. The literal results are preserved; criteria, snapshots and test splits remain fixed. R1 is independently recomputing all checks and the prospectively specified mechanism diagnostic.

## 2026-11-27T15:06:26+00:00 · B_cal_L5_Q3_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/B_cal_L5_Q3_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L5_Q3_dev_v1
- rows: 64 / 64; ended 2026-11-27T15:06:26+00:00
- rows_sha256: 415f9732cf37ea33290ffbaf64e2bb1d572d4a14f749851dce42fd04799b91df

## 2026-11-27T15:07:02+00:00 · D1 diffusion smoke · SEALED ANALYSIS
- The number of smoke event/task profiles with a signed-area interval excluding zero is 2.
- D1.E1 smoke area is 0.16112311566638488.
- D1.E1 smoke area interval is [0.025205682409575783, 0.2737828099322023].
- D1.E2 smoke area is -0.14435960591133007.
- D1.E2 smoke area interval is [-0.2544930302478134, -0.0250573467457037].
- Smoke-only profiles for the fixed luminance and red–green variability events. These observations do not enter the dev atlas.

## 2026-11-27T15:07:30+00:00 · L5_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L5_bank_dev_v1.json sha256 ca3e70e3d67a421873adb9de024fa49fb5fb729f67047a2b62f7a6650d4a484d
- purpose: atlas
- expected rows: 5600

## 2026-11-27T15:07:30+00:00 · L5_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L5_bank_test_v1.json sha256 2b72a98f25e620b053a9e61373ef16ac4f7b02461bfde1bb2766229459d01d27
- purpose: atlas
- expected rows: 8400

## 2026-11-27T15:07:37+00:00 · B_cal_L3b_QM15_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/B_cal_L3b_QM15_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L3b_QM15_dev_v1
- rows: 64 / 64; ended 2026-11-27T15:07:37+00:00
- rows_sha256: 20e20af694e5558f3b7977d863a44895a41ea00d2a8f19a2e8a5d49f973370d7

## 2026-11-27T15:09:46+00:00 · L3b_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L3b_bank_dev_v1.json sha256 35413c0934b28805035b6bcdb38dfc9762a3fe28f2a382b6c87ee0567f7949f5
- purpose: atlas
- expected rows: 11200

## 2026-11-27T15:09:46+00:00 · L3b_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L3b_bank_test_v1.json sha256 77fc7a6b3082fb0448669caa8bd1cd8fb518349162c8a970cb9932775a374d94
- purpose: atlas
- expected rows: 16800

## 2026-11-27T15:10:26+00:00 · B_cal_D2_events_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/diffusion_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/B_cal_D2_events_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_D2_events_dev_v1
- rows: 128 / 128; ended 2026-11-27T15:10:26+00:00
- rows_sha256: c925327d4dfc31a5634b4714cbeccf53f7b14023354d01025c5598848f545472

## 2026-11-27T15:10:51+00:00 · B_cal_L4_Q3_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/B_cal_L4_Q3_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/B_cal_L4_Q3_dev_v1
- rows: 64 / 64; ended 2026-11-27T15:10:51+00:00
- rows_sha256: b5cd4e1b2943be5f57184ab2abc670421b1dafcf862740985bb2a5f6454442ab

## 2026-11-27T15:15:14+00:00 · D2_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/D2_bank_dev_v1.json sha256 45c653a95ff6901befa4fc186f33987f75e81609770b6ead351099d5832e63e1
- purpose: atlas
- expected rows: 10496

## 2026-11-27T15:15:14+00:00 · D2_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/D2_bank_test_v1.json sha256 7095843c3df8d1b854a97890b50c29cec0abb35fc5dd3049569c2e68d6a23a58
- purpose: atlas
- expected rows: 10496

## 2026-11-27T15:15:36+00:00 · D1_bank_dev_v1 seed domain · FROZEN
- experiments/resolution_law/manifests/seed_domains/D1_bank_dev_v1.json sha256 11f3b50b50d33dfe4679f9f57bcd4aa44eb013e530d60460c5544db2c11c43b9
- physical run id: D1_bank_dev_v1_rng25
- frozen scientific manifest: experiments/resolution_law/manifests/D1_bank_dev_v1.json sha256 8dc644c5e5703888e55367ce5eb851f8dc9173cacd184bc6421fd64ce93b0a30
- effective stream keys: results/local_runs/resolution_law_20261128/archives/seed_domains/D1_bank_dev_v1.u32le sha256 7b190c0f7b37f96ed5b90260e5259a717e010ab7bc938955872fb9e35dbd68cf

## 2026-11-27T15:15:41+00:00 · D1_bank_test_v1 seed domain · FROZEN
- experiments/resolution_law/manifests/seed_domains/D1_bank_test_v1.json sha256 13d8f12385a453b2d36dab14edd49cf6fa357d4e18f16c795e9671cc1f57124b
- physical run id: D1_bank_test_v1_rng460
- frozen scientific manifest: experiments/resolution_law/manifests/D1_bank_test_v1.json sha256 9a27f55e8e4bffc1315c1c5bbc6287e29d2382ed0ebf0a8babbeede8a51b7024
- effective stream keys: results/local_runs/resolution_law_20261128/archives/seed_domains/D1_bank_test_v1.u32le sha256 e578bb4e86aa1034f85feca8c31637b639ac85031ba50e0f5ca251df14887e70

## 2026-11-27T15:15:42+00:00 · D1_lambda_dev_v1 seed domain · FROZEN
- experiments/resolution_law/manifests/seed_domains/D1_lambda_dev_v1.json sha256 4d1772776aa06b1575826cf3f1a8c7f6e0b6a632b91f636a1b2a471762376fa2
- physical run id: D1_lambda_dev_v1_rng2
- frozen scientific manifest: experiments/resolution_law/manifests/D1_lambda_dev_v1.json sha256 c7e669e2bfe7fe9027fb888c4158109345dcb474e54dadf407ad699b95ef0e02
- effective stream keys: results/local_runs/resolution_law_20261128/archives/seed_domains/D1_lambda_dev_v1.u32le sha256 61a544834fdf3958d287f3977021686b19270815f3c9712e9f21c07558c48641

## 2026-11-27T15:15:42+00:00 · D2_bank_dev_v1 seed domain · FROZEN
- experiments/resolution_law/manifests/seed_domains/D2_bank_dev_v1.json sha256 43bff2edd24cc0ed827b11a3a17d7fd6abd2ecd40be7a3deede73bb0c0061e6d
- physical run id: D2_bank_dev_v1
- frozen scientific manifest: experiments/resolution_law/manifests/D2_bank_dev_v1.json sha256 45c653a95ff6901befa4fc186f33987f75e81609770b6ead351099d5832e63e1
- effective stream keys: results/local_runs/resolution_law_20261128/archives/seed_domains/D2_bank_dev_v1.u32le sha256 4e7bcee8bbaf1686b5344a3717e6682581ddff82c48b8fa10b22d1bd89da7b4e

## 2026-11-27T15:15:42+00:00 · D2_bank_test_v1 seed domain · FROZEN
- experiments/resolution_law/manifests/seed_domains/D2_bank_test_v1.json sha256 2fbd1b3dddec7a96b283b2ad658caa31eba118e63233b32e4fda614a2c22f5c1
- physical run id: D2_bank_test_v1_rng2
- frozen scientific manifest: experiments/resolution_law/manifests/D2_bank_test_v1.json sha256 7095843c3df8d1b854a97890b50c29cec0abb35fc5dd3049569c2e68d6a23a58
- effective stream keys: results/local_runs/resolution_law_20261128/archives/seed_domains/D2_bank_test_v1.u32le sha256 04d1e57fac07b483f08a5db7dd4de12d508396470db3f094760bc66d0d62b946

## 2026-11-27T15:16:56+00:00 · L4_bank_dev_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L4_bank_dev_v1.json sha256 7ad627bdfeca1a21924a52f7b3809cbd83e0ac25707c47c820af3110af2c881d
- purpose: atlas
- expected rows: 11200

## 2026-11-27T15:16:56+00:00 · L4_bank_test_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L4_bank_test_v1.json sha256 8cee55d0017f261588a852d5204f2702f90dc2baf01571c383632131692c0475
- purpose: atlas
- expected rows: 16800

## 2026-11-27T15:17:58+00:00 · G0 · AMENDED-PASS
- evidence: results/local_runs/resolution_law_20261128/analysis/gates/G0.json sha256 4f1337b56176dd3e948faa060ac63586a6ac18f44f35ab120306a506ebfe371c
- independent raw-row audit: results/local_runs/resolution_law_20261128/reviews/auditor/G0.json sha256 7ad4aeca664245b269493a00ef74ee7ea171698acbb530e670746e2b9c4af55a
- theory_numerics_max_abs_err: observed 0.0, criterion 1e-09, passed True.
- theory_random_instances_min: observed 2000, criterion 2000, passed True.
- estimator_unbiasedness_abs_z_max: observed 1.041236120076324, criterion 4.0, passed True.
- coupling_bound_violations_allowed: observed 0, criterion 0, passed True.
- grader_golden_fixture_pass_fraction: observed 1.0, criterion 1.0, passed True.
- archive_two_sided_consistency_min_fraction_of_bins: observed 1.0, criterion 0.75, passed True.
- prior_receipt_reproduced_within_display_precision: observed True, criterion True, passed True.
- llm_prefix_token_exactness_fraction (L1): observed 1.0, criterion 1.0, passed True.
- llm_remaining_cap_rule_fraction (L1): observed 1.0, criterion 1.0, passed True.
- sibling_duplicate_rate_max_excess_over_iid (L1): observed 0.06031276415891794, criterion 0.05, passed False.
- llm_prefix_token_exactness_fraction (L3): observed 1.0, criterion 1.0, passed True.
- llm_remaining_cap_rule_fraction (L3): observed 1.0, criterion 1.0, passed True.
- sibling_duplicate_rate_max_excess_over_iid (L3): observed 0.19820152048110806, criterion 0.05, passed False.
- diffusion_depth0_rate_must_match_iid_within_95ci (D1.E1): observed True, criterion True, passed True.
- diffusion_depth0_rate_must_match_iid_within_95ci (D1.E2): observed True, criterion True, passed True.
- llm_min_aggregate_decode_tok_per_s_qmath: observed 1013.0548197978113, criterion 300, passed True.
- regime_signal_min_smoke_cells_with_A_ci_excluding_0: observed 2, criterion 1, passed True.
- upper_95ci_sibling_excess_over_independent_original_suffix (L1): observed 0.003215991475922758, criterion 0.05, passed True.
- upper_95ci_sibling_excess_over_independent_original_suffix (L3): observed 0.024880208948952234, criterion 0.05, passed True.
- alternatives considered: Both literal unconditional fresh-string collision checks failed. R1 reconstructed every gate input and confirmed that a common prefix changes the chance of a duplicate under independent suffixes. The stricter same-prefix confidence bound meets the original tolerance in both LLM cells. No other original check failed. D01 is a post-data amendment.
- verdict: AMENDED-PASS
- action: Launch the registered D1 dev atlas bank through launch_bank.py after R3 confirms its effective stream reservation; follow the Phase 2 queue. Keep all test generation locked.

## 2026-11-27T15:19:27+00:00 · D02 · completion tool correction
- demonstrated original behavior: analysis/bootstrap/amended_checker_before.json
- old check_done.py sha256 08b34abf1f3f67b58532708a6b7bebb70b5cc6b4011f4fd516df77a241a75c12
- new check_done.py sha256 cd07b4e2ed30e4d556a9a1bc8724d923b41e4316226a05b6dffe228bb6c83081
- Verified the signed D01 case and rejected unsupported labels, missing auditor, unknown deviation, lost original evidence hash and silent clean relabeling.

## 2026-11-27T15:21:35+00:00 · D02 · reviewer correction
- final check_done.py sha256 d56342413ec2c1e2dd643374ae8aa7bbb67e55427a1851609f5b40f2264b6ce9
- An amended gate cannot be relabeled clean by stripping the amendment list from state while the linked evidence and auditor retain the signed disposition.

## 2026-11-27T16:23:23+00:00 · D03 · guarded launcher correction
- original launcher sha256 c2fb1ccf9ccdaac6643f4f46ba74d9869ae6c42e9601161b3d2b09f4f7846bc0
- revised launcher sha256 fbbd7cc31c901012af64f0b899226e8e273b3da387fd1b3c9ef94e0812fb3e62
- CPU selftest receipts: analysis/bootstrap/launcher_retry_before.json and launcher_retry_after.json. A resource refusal keeps the failed attempt intact. The owned signal control released its lock and recorded the child exit.

## 2026-11-27T16:29:56+00:00 · D03 · reviewer correction
- current launcher sha256 44a496893424a1ec939087725195acdb894520cc097986b067e15d7d28af3e26
- Record and release on failed child creation; preserve raw child exit code and keep 75 exclusively for refused launch; retain a live/unverified owner during concurrent publication. The initial D03 launcher bytes are archived by hash.

## 2026-11-27T16:35:14+00:00 · D1_bank_dev_v1_rng25 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/diffusion_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/D1_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/D1_bank_dev_v1_rng25
- rows: 115712 / 115712; ended 2026-11-27T16:35:14+00:00
- rows_sha256: ccad6a811a822c17a065c4629d459f316252aa1d497de096e810f7b4b8385ee4

## 2026-11-27T16:37:42+00:00 · D03 · owned group completion
- current launcher sha256 6662531feb5d655209624e2f07d8458655420354dc2f5c08bb3c2dd58edf9362
- Unverified initial and retried child identities refuse takeover. The CPU descendant observed its lock present until its own exit, before the parent terminal receipt. Numeric samplers and inference outputs are unchanged.

## 2026-11-27T16:38:48+00:00 · D1_bank_dev_v1_rng25 profile · ANALYZED
- sealed source: D1_bank_dev_v1_rng25 sha256 ccad6a811a822c17a065c4629d459f316252aa1d497de096e810f7b4b8385ee4
- D1.E1 measured dev problems or roots is 1024.
- D1.E1 dev signed area is 0.0988725500084045.
- D1.E1 dev signed-area interval is [0.0009198349608005011, 0.20001876849064007].
- D1.E1 dev classification is above.
- D1.E2 measured dev problems or roots is 1024.
- D1.E2 dev signed area is -0.1441471826641994.
- D1.E2 dev signed-area interval is [-0.2395093300097332, -0.042208188625110284].
- D1.E2 dev classification is below.

## 2026-11-27T17:10:13+00:00 · L3_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L3_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L3_bank_dev_v1
- rows: 32640 / 32640; ended 2026-11-27T17:10:13+00:00
- rows_sha256: b05bed5cc1303d01ef8f771c83a44071b9b0d03d8db41a07db33de602d743a10

## 2026-11-27T17:10:54+00:00 · L3_bank_dev_v1 profile · ANALYZED
- sealed source: L3_bank_dev_v1 sha256 b05bed5cc1303d01ef8f771c83a44071b9b0d03d8db41a07db33de602d743a10
- L3 measured dev problems or roots is 120.
- L3 dev signed area is 0.21043960580488902.
- L3 dev signed-area interval is [0.057582466054596174, 0.3782618762860988].
- L3 dev classification is unclassified.

## 2026-11-27T18:40:01+00:00 · L1_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L1_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L1_bank_dev_v1
- rows: 11200 / 11200; ended 2026-11-27T18:40:01+00:00
- rows_sha256: ba2b5ac26ab029fa14f5ab358a2566f77591856be0f9fc39d142db04d0777577

## 2026-11-27T18:40:21+00:00 · L1_bank_dev_v1 profile · ANALYZED
- sealed source: L1_bank_dev_v1 sha256 ba2b5ac26ab029fa14f5ab358a2566f77591856be0f9fc39d142db04d0777577
- L1 measured dev problems or roots is 80.
- L1 dev signed area is 0.11093394183752736.
- L1 dev signed-area interval is [-0.0783871395361872, 0.29225401067829143].
- L1 dev classification is unclassified.

## 2026-11-27T21:41:05+00:00 · L2_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L2_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L2_bank_dev_v1
- rows: 1968 / 1968; ended 2026-11-27T21:41:05+00:00
- rows_sha256: ccad3669fbb2e99e9f41463dfc3cb534384804b6844ebf9ba1a8d2fbe8c2a00b

## 2026-11-27T21:42:02+00:00 · L2_bank_dev_v1 profile · ANALYZED
- sealed source: L2_bank_dev_v1 sha256 ccad3669fbb2e99e9f41463dfc3cb534384804b6844ebf9ba1a8d2fbe8c2a00b
- L2 measured dev problems or roots is 24.
- L2 dev signed area is -0.440609467514843.
- L2 dev signed-area interval is [-1.139119188428265, -0.06312135714999527].
- L2 dev classification is unclassified.
- L2 independent dev samples' cap-hit fraction is 0.5291666666666667.
- L2 independent dev samples' cap-hit interval is [0.3540625, 0.7000000000000001].

## 2026-11-27T22:42:39+00:00 · L5_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L5_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L5_bank_dev_v1
- rows: 5600 / 5600; ended 2026-11-27T22:42:39+00:00
- rows_sha256: b4f871588fea89183c521e14bcef61c10d7914a7a36e272b894b1e379063269b

## 2026-11-27T22:43:17+00:00 · L5_bank_dev_v1 profile · ANALYZED
- sealed source: L5_bank_dev_v1 sha256 b4f871588fea89183c521e14bcef61c10d7914a7a36e272b894b1e379063269b
- L5 measured dev problems or roots is 40.
- L5 dev signed area is -0.14441715597375038.
- L5 dev signed-area interval is [-0.34137218610795383, 0.03305827145063383].
- L5 dev classification is unclassified.

## 2026-11-27T23:27:19+00:00 · L3b_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L3b_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L3b_bank_dev_v1
- rows: 11200 / 11200; ended 2026-11-27T23:27:19+00:00
- rows_sha256: e081119311673419a5400b732a41963dcd10c32ea4f3eb3a1fbca27645d141bc

## 2026-11-27T23:27:24+00:00 · L3b_bank_dev_v1 profile · ANALYZED
- sealed source: L3b_bank_dev_v1 sha256 e081119311673419a5400b732a41963dcd10c32ea4f3eb3a1fbca27645d141bc
- L3b measured dev problems or roots is 80.
- L3b dev signed area is None.
- L3b dev signed-area interval is None.
- L3b dev classification is unclassified.

## 2026-11-27T23:29:15+00:00 · L3b original dev · frozen-format check
- results/local_runs/resolution_law_20261128/analysis/diagnostics/L3b_bank_dev_v1_format.json sha256 75d1d67a5d3ecb1d497364ce89c0fe49f0d114d508d94562a63124be71371826
- In the original short-reasoning Countdown dev bank, 954 of 960 independent outputs lacked the required Equation: marker, 0 stopped after the marker and 6 supplied a malformed expression. The frozen grader accepted 0 successes.
- Re-decoding reproduced the recorded format flag, success flag and answer for every independent output. All enrolled problems continue to count.

## 2026-11-28T00:45:41+00:00 · D2_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/diffusion_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/D2_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/D2_bank_dev_v1
- rows: 10496 / 10496; ended 2026-11-28T00:45:41+00:00
- rows_sha256: 0300f0ee46a9e02d147cd433ccde2fa76c6745493fc2b6712433c437f6adc85c

## 2026-11-28T00:45:47+00:00 · D2_bank_dev_v1 profile · ANALYZED
- sealed source: D2_bank_dev_v1 sha256 0300f0ee46a9e02d147cd433ccde2fa76c6745493fc2b6712433c437f6adc85c
- D2.E1 measured dev problems or roots is 256.
- D2.E1 dev signed area is 0.2766033254156768.
- D2.E1 dev signed-area interval is [-0.016151943067985692, 0.5991970420165265].
- D2.E1 dev classification is unclassified.

## 2026-11-28T01:16:31+00:00 · L4_bank_dev_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L4_bank_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L4_bank_dev_v1
- rows: 11200 / 11200; ended 2026-11-28T01:16:31+00:00
- rows_sha256: 6b6d30c02637050a383744073ed854e041a61c98c0d8b016a0f286098d34defb

## 2026-11-28T01:16:36+00:00 · D1_lambda_dev_v1_rng2 · attempt 1 · FAILED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/live_diffusion.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/D1_lambda_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/D1_lambda_dev_v1_rng2
- rows: 0 / 20480; ended 2026-11-28T01:16:36+00:00
- failure: EXIT_NONZERO

## 2026-11-28T01:16:38+00:00 · L4_bank_dev_v1 profile · ANALYZED
- sealed source: L4_bank_dev_v1 sha256 6b6d30c02637050a383744073ed854e041a61c98c0d8b016a0f286098d34defb
- L4 measured dev problems or roots is 80.
- L4 dev signed area is -0.03374684361949981.
- L4 dev signed-area interval is [-0.7642307367846431, 0.3875878448451979].
- L4 dev classification is unclassified.

## 2026-11-28T01:17:18+00:00 · D1 FK dev calibration · device-cast repair
- First attempt stopped at the first FK resampling point. Hardware trace: results/local_runs/resolution_law_20261128/runs/D1_lambda_dev_v1_rng2/stderr.log sha256 18dcb73d369dd237982d49d5e7d2ca02e8e9af1402089a45c5d8226bd8ed57b9
- Terminal receipt: results/local_runs/resolution_law_20261128/runs/D1_lambda_dev_v1_rng2/FAILED sha256 153e1f5bce3c15d8f3bbddec2c9a6c360fd06f8c1bd624cb966614e18b663527
- Original runner sha256 a39cd370ebe4cc0feaf2bbf15e769b52670791ccb3470bbf69f20640cc08c8cc. New runner sha256 dae0eccff0a0632541b537086c7a0f8004078951b53b1d7e60bcc23f6c81d8b8.
- MPS attempted the requested double cast before the combined device transfer. Copy the unchanged single-precision log weights to CPU first, then convert exactly to float64 on the CPU before the existing normalization. The requested kernel, arithmetic precision, resampling rule, draw streams, geometry and accounting all persist. There are no acquired rows to regrade.

## 2026-11-28T01:19:00+00:00 · D1 FK dev calibration · reviewed retry
- The wrapper archived the first attempt at results/local_runs/resolution_law_20261128/runs/D1_lambda_dev_v1_rng2/FAILED.attempt1 sha256 153e1f5bce3c15d8f3bbddec2c9a6c360fd06f8c1bd624cb966614e18b663527
- R3 approved the exact repaired runner in reviews/code/live_diffusion.md. The in-session CPU control reproduced identical double-precision weights and seeded multinomial indices. The serial wrapper admitted the retry on the same frozen manifest and physical stream domain.

## 2026-11-28T01:19:34+00:00 · G1 · primary roster decision · PRECISION EXTENSION
- Primary evidence: results/local_runs/resolution_law_20261128/analysis/gates/G1_pending_extension.json sha256 7ab3f659cdc1449fe3087270b9f14ffb572ade20646675e031706d264e13a412
- Independent primary raw-row audit: results/local_runs/resolution_law_20261128/reviews/auditor/G1_primary.json sha256 a7142e5a97217ebffe32578f7ed212c39cd680662fefcc951e19a6fe3b432da7
- min_cells_measured: observed 8, registered criterion 8.
- min_cells_classified: observed 2, registered criterion 6.
- both_off_diagonal_sides: observed True, registered criterion True.
- Alternatives considered: a signed area with a wide interval cannot qualify as a measured regime. A zero variance denominator cannot identify a curve. The descriptive archives cannot supply missing causal precision. Both directions are already observed, but too few cells meet the fixed width rule.
- Verdict: the original roster misses the registered precision count. The final G1 decision awaits the single fixed extension.
- Action: book all affordable ordered dev cohorts for the unclassified banks under the original samplers, caps, geometry and work ceiling. Retain the complete primary evidence and evaluate combined precision once all scheduled new cohorts seal.

## 2026-11-28T01:19:35+00:00 · D2_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/D2_bank_dev_extension_v1.json sha256 becc6dc90cef591ba720207824934b313d30ca0f8abc969e82bf33a80ef756ae
- purpose: atlas_extension
- expected rows: 14432

## 2026-11-28T01:19:35+00:00 · L1_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L1_bank_dev_extension_v1.json sha256 1e982c8a96fc605a95f0ede4cddcd41915c0431d1106352f77832434f677734e
- purpose: atlas_extension
- expected rows: 13440

## 2026-11-28T01:19:35+00:00 · L2_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L2_bank_dev_extension_v1.json sha256 631fd2a60311984e75ce3220d7f4c5e009922862e6daaf043c222a0c37a5ec29
- purpose: atlas_extension
- expected rows: 2542

## 2026-11-28T01:19:35+00:00 · L3_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L3_bank_dev_extension_v1.json sha256 d7a7dccf1423db87b13d33b8d6b0778aaa5d9af4a0ab54c14cea7ca163788cee
- purpose: atlas_extension
- expected rows: 37536

## 2026-11-28T01:19:35+00:00 · L3b_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L3b_bank_dev_extension_v1.json sha256 7f8cedf8775b23f32949c4589f7f62660be823cab01321194ba9ae83158c36e1
- purpose: atlas_extension
- expected rows: 15820

## 2026-11-28T01:19:36+00:00 · L4_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L4_bank_dev_extension_v1.json sha256 614f3cf9526faea86f3504dc12eb0737dce7c6a98bdc8aa5b0194f3a6c89ed9d
- purpose: atlas_extension
- expected rows: 11340

## 2026-11-28T01:19:36+00:00 · L5_bank_dev_extension_v1 · FROZEN
- manifest: experiments/resolution_law/manifests/L5_bank_dev_extension_v1.json sha256 756fb6fc08bdfe5255e0a29c7a8ff3f60d3d9ff30a89f87288406adf020f0685
- purpose: atlas_extension
- expected rows: 6720

## 2026-11-28T01:19:36+00:00 · G1 precision extension · FROZEN
- results/local_runs/resolution_law_20261128/analysis/gates/G1_extension_plan.json sha256 5aa89323689be0c32e5ce01afab6a3e86a2b156add9b8b65329bc134177cd1eb
- The registered work ceiling is allocated once. Only additional complete dev problems at unchanged B, K, depth, cap and sampler can be admitted. No new test data.

## 2026-11-28T01:19:51+00:00 · D2_bank_dev_extension_v1 seed domain · FROZEN
- experiments/resolution_law/manifests/seed_domains/D2_bank_dev_extension_v1.json sha256 6709a9fe6fb2963c9fa1d729072621691d5daea3b10160ca198b3ec0d211df45
- physical run id: D2_bank_dev_extension_v1
- frozen scientific manifest: experiments/resolution_law/manifests/D2_bank_dev_extension_v1.json sha256 becc6dc90cef591ba720207824934b313d30ca0f8abc969e82bf33a80ef756ae
- effective stream keys: results/local_runs/resolution_law_20261128/archives/seed_domains/D2_bank_dev_extension_v1.u32le sha256 27d21567ff471afd65b6c0c5d9885c2e90646921d58b037c3d7e25612cd4b444

## 2026-11-28T01:38:13+00:00 · R5 · pre-write-up literature check
- results/local_runs/resolution_law_20261128/reviews/prior_art/occupied_sources.json sha256 0349dd1fbb283104783a59eff05aa73c8f2e5069c7c03f1224819ba40a3d8abc
- results/local_runs/resolution_law_20261128/reviews/prior_art/memo.md sha256 d59e32b81023939f04f4077b64d7a86066360861f2d367d0b8abc06c3b110cce
- The source register covers the full occupied list, with primary records, current versions and comparisons by objective. The paper draft attributes normalized resolution, splitting, coupling and selection to their established antecedents.

## 2026-11-28T01:42:11+00:00 · D1_lambda_dev_v1_rng2 · attempt 2 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/live_diffusion.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/D1_lambda_dev_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/D1_lambda_dev_v1_rng2
- rows: 20480 / 20480; ended 2026-11-28T01:42:11+00:00
- rows_sha256: 4e89483cd762f3592cad1016f0493e1f33d55056f7c891cba82fa581e00ac0ee

## 2026-11-28T01:42:56+00:00 · D1 FK calibration · dev choices
- results/local_runs/resolution_law_20261128/analysis/diagnostics/D1_lambda_choice.json sha256 bd7d7a7997c79b6c5b6427b60370944022bc34ebe73c3682a709a1e3cced9885
- D1.E1 selected FK strength 4.0 at calibration width 4.
- D1.E2 selected FK strength 4.0 at calibration width 4.
- Each point uses the same preassigned roots. The earlier failed attempt is accounted for separately.

## 2026-11-28T02:12:39+00:00 · D2_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTORCH_ENABLE_MPS_FALLBACK=0 PYTHONPATH=/Users/misaya.yanghejazfs.com.au/models/particle-research/runtime /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/diffusion_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/D2_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/D2_bank_dev_extension_v1
- rows: 14432 / 14432; ended 2026-11-28T02:12:39+00:00
- rows_sha256: 591b8fb53baaf1006e489733aa501ff9d96bbb3272233832729e721a4e7f00bd

## 2026-11-28T02:28:47+00:00 · L1_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L1_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L1_bank_dev_extension_v1
- rows: 13440 / 13440; ended 2026-11-28T02:28:47+00:00
- rows_sha256: f84c28f4d6d5555e77a35ec8af881af8fd9aa2d03989dadeff970b0a67921d30

## 2026-11-28T03:17:30+00:00 · L2_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L2_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L2_bank_dev_extension_v1
- rows: 2542 / 2542; ended 2026-11-28T03:17:30+00:00
- rows_sha256: befd4c75f833d173c008259df683fd76b75d20253c6132e02593a94459b8a539

## 2026-11-28T03:23:00+00:00 · L3_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L3_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L3_bank_dev_extension_v1
- rows: 37536 / 37536; ended 2026-11-28T03:23:00+00:00
- rows_sha256: 0250be25c86aab8a072af33e4800a844ec55ea20fd2ac18ec17eb93fab99a2af

## 2026-11-28T03:43:00+00:00 · L3b_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L3b_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L3b_bank_dev_extension_v1
- rows: 15820 / 15820; ended 2026-11-28T03:43:00+00:00
- rows_sha256: 68a7b10f708b644e61e4a53feabf0aedcbfd70e8fdf400418242066541803c16

## 2026-11-28T03:43:21+00:00 · L4_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L4_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L4_bank_dev_extension_v1
- rows: 11340 / 11340; ended 2026-11-28T03:43:21+00:00
- rows_sha256: 51318600ff8b4d21ec0f05cad823e585cf3561e494e5c234e94ae3b13391fe4b

## 2026-11-28T03:57:04+00:00 · L5_bank_dev_extension_v1 · attempt 1 · SEALED
- command: env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=results/local_runs/powermh-native-73eddb4b/offline_grader /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/src/llm_bank.py --manifest /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/experiments/resolution_law/manifests/L5_bank_dev_extension_v1.json --resume
- receipt: results/local_runs/resolution_law_20261128/runs/L5_bank_dev_extension_v1
- rows: 6720 / 6720; ended 2026-11-28T03:57:04+00:00
- rows_sha256: adf0d23298f6813e798485c99566504be7509c9191a6b8283e7c5ca53d3f9705

## 2026-11-28T03:57:59+00:00 · D2_bank_dev_extension_v1 profile · ANALYZED
- sealed source: D2_bank_dev_extension_v1 sha256 591b8fb53baaf1006e489733aa501ff9d96bbb3272233832729e721a4e7f00bd
- D2.E1 measured dev problems or roots is 352.
- D2.E1 dev signed area is 0.2333835220428811.
- D2.E1 dev signed-area interval is [0.012229717434724216, 0.4606706722031142].
- D2.E1 dev classification is unclassified.

## 2026-11-28T03:57:59+00:00 · L1_bank_dev_extension_v1 profile · ANALYZED
- sealed source: L1_bank_dev_extension_v1 sha256 f84c28f4d6d5555e77a35ec8af881af8fd9aa2d03989dadeff970b0a67921d30
- L1 measured dev problems or roots is 96.
- L1 dev signed area is 0.11698973459045463.
- L1 dev signed-area interval is [-0.04151810530239636, 0.2830611304948887].
- L1 dev classification is unclassified.

## 2026-11-28T03:57:59+00:00 · L2_bank_dev_extension_v1 profile · ANALYZED
- sealed source: L2_bank_dev_extension_v1 sha256 befd4c75f833d173c008259df683fd76b75d20253c6132e02593a94459b8a539
- L2 measured dev problems or roots is 31.
- L2 dev signed area is -0.3659597606112489.
- L2 dev signed-area interval is [-1.009130131010284, 0.04367861575924664].
- L2 dev classification is unclassified.
- L2 independent dev samples' cap-hit fraction is 0.535483870967742.
- L2 independent dev samples' cap-hit interval is [0.3805645161290323, 0.6935483870967742].

## 2026-11-28T03:57:59+00:00 · L3_bank_dev_extension_v1 profile · ANALYZED
- sealed source: L3_bank_dev_extension_v1 sha256 0250be25c86aab8a072af33e4800a844ec55ea20fd2ac18ec17eb93fab99a2af
- L3 measured dev problems or roots is 138.
- L3 dev signed area is 0.22548603416002883.
- L3 dev signed-area interval is [0.08031668779119945, 0.37463643383375445].
- L3 dev classification is unclassified.

## 2026-11-28T03:57:59+00:00 · L3b_bank_dev_extension_v1 profile · ANALYZED
- sealed source: L3b_bank_dev_extension_v1 sha256 68a7b10f708b644e61e4a53feabf0aedcbfd70e8fdf400418242066541803c16
- L3b measured dev problems or roots is 113.
- L3b dev signed area is None.
- L3b dev signed-area interval is None.
- L3b dev classification is unclassified.

## 2026-11-28T03:57:59+00:00 · L4_bank_dev_extension_v1 profile · ANALYZED
- sealed source: L4_bank_dev_extension_v1 sha256 51318600ff8b4d21ec0f05cad823e585cf3561e494e5c234e94ae3b13391fe4b
- L4 measured dev problems or roots is 81.
- L4 dev signed area is -0.03367298323544515.
- L4 dev signed-area interval is [-0.8083898885557986, 0.3513700158445424].
- L4 dev classification is unclassified.

## 2026-11-28T03:57:59+00:00 · L5_bank_dev_extension_v1 profile · ANALYZED
- sealed source: L5_bank_dev_extension_v1 sha256 adf0d23298f6813e798485c99566504be7509c9191a6b8283e7c5ca53d3f9705
- L5 measured dev problems or roots is 48.
- L5 dev signed area is -0.14393410519312633.
- L5 dev signed-area interval is [-0.31818185408900834, 0.021244906364382633].
- L5 dev classification is unclassified.

## 2026-11-28T04:00:01+00:00 · G1 · KILL_ATLAS
- evidence: results/local_runs/resolution_law_20261128/analysis/gates/G1.json sha256 5eab2fe08538b475d747385717b5f8a9bea8db5f61911e9d33b26070f8d72586
- independent raw-row audit: results/local_runs/resolution_law_20261128/reviews/auditor/G1.json sha256 8860ee05ccaa326edf9d79ec343026738c901caed4a61df5687acc22165f808a
- min_cells_measured: observed 8, criterion 8, passed True.
- min_cells_classified: observed 2, criterion 6, passed False.
- both_off_diagonal_sides: observed True, criterion True, passed True.
- alternatives considered: The signed-area intervals for direct Countdown and butterfly luminance exclude zero, but are too wide for a registered classification. Short-reasoning Countdown has no identifiable variance denominator. Archived curves have a different measurement contract. R1 independently verified the complete extension, both CIFAR regimes and the shortfall below the reduced prediction-test floor.
- verdict: KILL_ATLAS
- action: Execute the authorized section 7 K3 stop and F1 measurement note. Write the report, paper outline, question proposal and KILL_REPORT, reproduce G1, and obtain R1 final sign-off.

## 2026-11-28T04:02:17+00:00 · D04 · terminal checker distinguishes unopened gates
- results/local_runs/resolution_law_20261128/analysis/bootstrap/terminal_checker_before.json sha256 a6a3973e74cdb63f6c1830b20e717dad42803c59d145be4825de164e501c369a
- results/local_runs/resolution_law_20261128/analysis/bootstrap/terminal_checker_controls.json sha256 a9dc28e52b0737807229bc3931d2024876e95c2e85477f88f75b4477ca49ec2f
- Archived original checker d56342413ec2c1e2dd643374ae8aa7bbb67e55427a1851609f5b40f2264b6ce9; revised checker 9a94acee2bc1b3174e9cface749998231992c758a2ebd67da41c54b25dcf5089. The real K3 condition is accepted and null-only, missing-auditor, disagreeing-auditor and incomplete-report cases are rejected.

## 2026-11-28T04:06:01+00:00 · F1 measurement package · REPRODUCED
- results/local_runs/resolution_law_20261128/analysis/reporting/reproduction.json sha256 71a7c4b612761ac92a2940d93ee6333ed14e66469c7a10d7a9d63c71715e78cd
- experiments/resolution_law/FINAL_REPORT.md sha256 29e9c3fda92a3d86e81a20bafd56c27ea024eb19dcbd0ef8060f8cd090e9ec6a
- experiments/resolution_law/PAPER_SKELETON.md sha256 a53a9d940131ace5fdaf14deab6dcd2c8156f4159852e5a1dee713ffe593d12c
- experiments/resolution_law/RESEARCH_QUESTION_PROPOSAL.md sha256 a419648a14683bd5d94fe29212ea3a4b9d94f14185b50a58d471f61070fbcdbd
- experiments/resolution_law/KILL_REPORT.md sha256 3914b55a6289caee7c45d1d4b1182c4091fb4b9ec896e2f4efb01f07230ac5a2
- experiments/resolution_law/claims.json sha256 dc2d826820801a220e514a7507f0284b3e23dcd1ce3efc63d82c4a8c2863ec8f
- The guarded reproduction rematerialized the initial and combined dev evidence and verified every registered claim. Paper sources, uncertainty plots, original smoke misses, extension charging and stop disposition were checked. The final independent signature and terminal command govern overall acceptance.

## 2026-11-28T04:11:11+00:00 · F1 interpretation wording · REPRODUCED
- results/local_runs/resolution_law_20261128/analysis/reporting/reproduction.json sha256 2d5cb957719e609106845132a3cd9230461d4089a147d56d817d1839a7ddc6bb
- experiments/resolution_law/FINAL_REPORT.md sha256 671a679636f3a113dec6ed251fe549dc93866e4b6ecce292861a753076e0f974
- experiments/resolution_law/PAPER_SKELETON.md sha256 3de32e86b886e941de9e90921ae4c0ecd66b6c566f892bb8c14c74c44531cc1f
- experiments/resolution_law/RESEARCH_QUESTION_PROPOSAL.md sha256 ac989da0db4159a96629c7cb77b4216a62bb15f2e864e6235f8196a20ab2b0ca
- experiments/resolution_law/KILL_REPORT.md sha256 9e7cef679c6ad5ad18901c76879fd2e1675d6309a5bac4ce9220b11c1b2a6332
- experiments/resolution_law/claims.json sha256 2f010f097a8f8a83b3dc4c589dd00f1ee9148f56b9d0855ab3f19fcdde29753f
- At R1 review, the CIFAR directions were stated explicitly as signed-area classifications, and endpoint extension as the nearest measured value outside the sampled grid. Previous texts, registry and reproduction receipt are preserved by digest under archives/report_revisions. All empirical keys and values are identical. The full numerical reproduction and claim-text verification passed for these exact bytes.
