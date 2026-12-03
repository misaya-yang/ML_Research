# CALM-L: fractional A100 confirmation

**Status (2026-12-03 05:00 UTC): prepared and protocol-tested, not a GPU result.** The M4's Google Colab CLI 0.8.0 listed exactly one owned session, `a1-math` (A100). That session was producing the *other* experiment's `04_calm_l_poe36` slices and was not altered. We requested a distinct `a1-fractional-confirm-20261203` A100 via the command below. After CLI assignment retries the provider returned **`POST /tun/m/assign … accelerator=A100: Service Unavailable`** (exit 1). There was no new runtime, CALM inference or GPU timing to report. Do not substitute existing integer timings for this experiment.

Local check:
```sh
cd experiments/a1_fractional/gpu
python3 -B test_protocol.py
```
Verified: FIFO, overshot deadline → censored, unused physical queries, equal-budget dev selector, 8/128/768 unique canary/dev/holdout cells, and restricted-mean accounting. This is not an inference test.

On the authorized M4 (Colab CLI 0.8.0; command flags checked via `--help`):
```sh
colab sessions
colab new -s a1-fractional-confirm-20261203 --gpu A100
# After successful creation, not before. Stops this dedicated runtime on exit.
python3 -B launch.py --session a1-fractional-confirm-20261203 --through holdout --release
```
The launcher refuses names outside `a1-fractional-confirm-*`, checks the active compute-process list before loading the model, and requires a mounted, private Drive for any inference. Do not pass the busy `a1-math` name or start a duplicate launch. If Drive requires user consent, stop—do not run on a nonpersistent directory and represent it as checkpointed.

**What is frozen.** Four exact samplers (CFTP + Mendo; direct early rejection + Mendo; joint multiblock; independent calibrated gate). Two new health-check prompts; four separate tuning prompts × two seeds × four prefetch choices per method; 24 separate, unselected holdout prompts × eight seeds. `contexts.json` contains all texts. Their materials were frozen before GPU output. They are independent *of tuning*, not a random sample representing all English. Same decoded token-tuple oracle, A100/BF16, kernel width 128 for every draw. The prefetch sweep [128,256,512,1024] only varies the number of identical-size kernels buffered per device-to-host synchronization. All algorithms interleaved in deterministic random order within each context/seed block. Both the CALM-L and the autoencoder model revisions plus local/upstream source digests are saved before any trial. Right-padding to patch width follows [CALM's public generate function](https://github.com/shaochenze/calm/blob/0249935517df77466a0ef76e33e5a8f18e3fd90a/models/modeling_calm.py#L264-L301).

**Checkpoint and restart.** Private Google Drive `MyDrive/ICML_A1_fractional_20261203/CALM_L_confirm_v1/` is the intended path; no folder or result from this fractional run is claimed to exist until a real trial succeeds. `manifest.json`: exact software/weights/hardware contract. `cells/<stage>-<idx>-<rep>-<arm>-<prefetch>.json`: atomically committed time-to-delivery or right-censoring, all draw counts, seed, completed raw token label where available. `populations/<idx>.json`: separate, descriptive 4096-draw per-context histogram and split-half checks; all held-out contexts remain in the primary analysis. `tuning.json`: chosen options. A cell is a transactional boundary: a timeout writes a real censored record; an interrupted or infrastructure-failed cell remains missing, never counted as censored. Relaunch on a new dedicated A100 and owning Drive with the same command; finished cells are read and skipped, a partial cell repeats from its original seed. Manifest mismatch aborts instead of blending versions. Raw records remain on Drive; only safe aggregate receipts belong in Git.

**What the results mean.** Primary estimands from `analysis.py`: delivery CDF at 0.25/0.5/1/2 s, common-deadline 2 s restricted mean, paired context-bootstrap intervals and probability of delivery by 2 s. Log actual elapsed time including overshoot and all physical/logical/unused draws, including failures. GPU work that finishes after deadline never counts as delivery; no uncensored expected-runtime estimate is inferred from a hard time cap. Zero of eight completed canaries stops the run before tuning/holdout. OOM/model/Drive failures are errors, not statistical censoring. No wall-clock claim if holdout incomplete.
