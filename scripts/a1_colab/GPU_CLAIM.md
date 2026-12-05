# Colab GPU 申请脚本

| 入口 | 每轮请求顺序 | 会话名 |
|---|---|---|
| [低端 `claim_gpu.rs`](claim_gpu.rs) | 3 次 A100 40 GB、2 次 A100 80 GB 为一组，重复 6 组后试 1 次 L4 | `a1-a100-std`、`a1-a100-hm`、`a1-l4` |
| [高端 `claim_gpu_premium.rs`](claim_gpu_premium.rs) | 5 次 G4，接着 1 次 H100 | `a1-g4`、`a1-h100` |

两条入口共用 [分配和验证逻辑](claim_gpu_common.rs)。满足本入口卡型的已有会话也会被识别，打印 `READY` 后脚本退出，会话留在 Colab 供实验使用。

## 启动

本机已用 `rustc 1.93.1` 和官方 Colab CLI `0.8.0` 验证。用目标 Colab 账号授权 CLI 后，运行 `colab sessions` 可以查看该账号的分配。

低端入口

```sh
cd ~/paper_project/ICML_2027 &&
mkdir -p results/local_runs &&
run_dir=$(mktemp -d results/local_runs/a1-colab-standard-XXXXXX) &&
rustc --edition=2021 -O experiments/a1_colab/claim_gpu.rs -o "$run_dir/claim_gpu" &&
printf '日志 %s/%s\n' "$PWD" "$run_dir/claim.log" &&
"$run_dir/claim_gpu" 2>&1 | tee "$run_dir/claim.log"
```

高端入口

```sh
cd ~/paper_project/ICML_2027 &&
mkdir -p results/local_runs &&
run_dir=$(mktemp -d results/local_runs/a1-colab-premium-XXXXXX) &&
rustc --edition=2021 -O experiments/a1_colab/claim_gpu_premium.rs -o "$run_dir/claim_gpu" &&
printf '日志 %s/%s\n' "$PWD" "$run_dir/claim.log" &&
"$run_dir/claim_gpu" 2>&1 | tee "$run_dir/claim.log"
```

每次启动会重新编译当前源码，在新目录写 `claim.log`。在同一个终端运行 `"$run_dir/claim_gpu" --plan` 可查看完整一轮的请求顺序。两条入口可分别在两个终端运行，同一台 Mac 上的分配请求会排队。

## 看日志

| 日志 | 含义 |
|---|---|
| `Requesting …` | 开始调用一次 `colab new`。 |
| `… request failed (HTTP 503, 33.3s elapsed)` | 本次 `colab new` 用时 33.3 秒并返回 503。后续查会话的时间和轮转等待单独计算。 |
| `Assigned …; verifying` | `colab new` 返回成功，脚本正在核验会话。 |
| `HELD …` | 会话已分配。若实际显存与申请档位不同，日志会显示实际档位；若探测未完成，可用会话名再查。 |
| `READY a1-a100-hm A100-80GB` | 已确认会话和卡型。用 `a1-a100-hm` 接续实验。 |

A100 80 GB 使用 `--gpu A100 --high-mem` 申请，实际显存以 `nvidia-smi` 为准。遇到 HTTP 429 时，两条入口共用分配锁，退避从 30 秒起，最高 300 秒。如果在申请进行中按了 `Ctrl+C`，先用 `colab sessions` 检查有没有迟到的分配。

## 申请耗时

2026-12-03 汇总本机 `results/local_runs/a1-colab-standard-*/claim.log` 和 `results/local_runs/a1-colab-premium-*/claim.log` 中 48 条带计时的 HTTP 503。单次 `colab new` 中位耗时 34.1 秒，范围 32.8–41.5 秒。同次检查运行 3 次 `colab sessions`，耗时 2.95–5.01 秒。

A100 申请明确成功后，脚本先用已有会话执行 `nvidia-smi`，核验成功即可报 `READY`，省掉一次会话查询。首次探测失败会回到原有的会话确认流程。遇到 503 或连接错误时，脚本仍先检查服务端是否完成了分配，再发下一次请求。抢卡速度主要取决于 `colab new` 的返回时间。
