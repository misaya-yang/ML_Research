# 明日新卡（G4 / A100）执行总手册（P4 v3 `iclr-m1` 首战 + 工程排雷指南）

> **同步与审计声明**
> - 本文档已与 Codex 最新更新的发布包 [redo/staged/](file:///Users/yang/projects/ICML_2027/results/local_runs/oral-joint-handoff/new-card-20261205/redo/staged/)（含 **v3 `iclr-m1-dev` / `iclr-m1-confirm` 协议**、[iclr_headtohead.py](file:///Users/yang/projects/ICML_2027/results/local_runs/oral-joint-handoff/new-card-20261205/redo/staged/iclr_headtohead.py)、[run_redo.sh](file:///Users/yang/projects/ICML_2027/results/local_runs/oral-joint-handoff/new-card-20261205/redo/staged/run_redo.sh) 与 [ICLR_EVIDENCE_GATE.md](file:///Users/yang/projects/ICML_2027/results/local_runs/oral-joint-handoff/new-card-20261205/redo/staged/ICLR_EVIDENCE_GATE.md)）完成逐行核对。
> - **铁律**：不改动 Codex 已密封的 `redo/staged/` 文件；所有环境避坑、自检补盲与人工 Go/Kill 门控通过本 Runbook 命令完成。
> - **重要**：v3 `iclr-m1-*` 与旧版 `iclr-*` 共用同一冻结 80 前缀面板（16 dev / 64 confirm，SHA `822e914f...`），**二者不是独立二次确认**。明日新卡首选运行更严谨且更快的 **v3 `iclr-m1-dev` → 人工门控 → `iclr-m1-confirm`**（每臂独立在 DEV 上从 `{256, 1024, 4096}` 锁最优预取、主判据采用 64 前缀聚类配对 Bootstrap、位置全平衡、逐轮 `nvidia-smi` 遥测与外来 PID 拦截、并报告前后半轮热漂移对照）。

---

## 一、P4 v3 (`iclr-m1`) 协议与代码审计要点（全部通过）

1. **四臂 100% 普适精确**（$\alpha = 2.75 \Rightarrow k=2, \beta=3/4$，`full_import.py:2-8`）：
   - `iclr_cftp_mendo`（ICLR #31517 §8 原版 CFTP + Mendo）、`pair_mendo`（独立二元相碰 + Mendo）、`prechecked_wald`（内部敏感性对照）、`image`（`interleaved_image_wald`，主方法），全臂微批固定 `MICRO=256`，全臂同公共源种子与 `first_micro` 摘要强校验。
2. **v3 补齐的全部审稿级护栏**（已逐行核验 `iclr_headtohead.py:103-306`）：
   - **公平各自调预取（`--contract tuned`）**：DEV 上 4 臂均在 `BLOCK_GRID = (256, 1024, 4096)` 跑满，按最小超时罚时 → 最小罚费抽数 → 最小块冻结各臂自己的 `selected_prefetch`，彻底消除“固定 1024 偏袒某臂”的审稿质疑。
   - **64 前缀聚类主判据（`passes_prefix_ci`）**：主结论看前缀配对 Bootstrap（`delivery_delta_prefix_boot_lower95 > -0.05`、`paid_ratio_prefix_boot_upper95 < 0.90`、`wall_penalty_ratio_prefix_boot_upper95 < 0.90`、`actual_wall_ratio_prefix_boot_upper95 < 1.0`），并加入零负面退化保护（`zero_adverse_bound = 1 - 0.05^(1/64) = 4.573%`）；旧 512 次连乘 `e-value` 降级为显式标注的 `log_e_independent_attempt_sensitivity`，避免 GPU 过快时 2s SLA 钝化误杀真实加速。
   - **位置全平衡 + 逐轮遥测**：Confirm 8 轮中每个前缀的 4 臂按 `order_balanced` 轮转各占每个位置恰好两次；`capture_round`（`L193-207`）每轮计时前自动检查温度/功耗/外来 CUDA PID；`primary_readout.round_halves` 自动分报 `rounds_0_3` vs `rounds_4_7` 排除热漂移。
   - **48 语境真实谱 CPU 预演（规划参考，非真机墙钟）**：在匹配 1024 块下 `Image-Wald` M=1 实付 `1,166.2` 行 vs ICLR §8 `2,860.4` 行（**2.45×**）vs `Pair+Mendo` `11,923.6` 行（**10.2×**），`Image` 90.5% 1 块完成而 §8 仅 51.9%。

---

## 二、仍必须严防的 5 个环境与操作陷阱

| # | 陷阱 | 精准位置 | 规避动作 |
|---|---|---|---|
| **1** | **`scipy` 预检盲区（极高危！）** | `ops/newcard.py:52-53`, `run_redo.sh:10`, `iclr_headtohead.py:12-13` | `run_redo.sh preflight` 只做 `--dry-run` 且不查 `scipy`；但 `iclr_headtohead.py` 顶层导入强依赖 `scipy`。**必须**在 venv 显式装 `scipy`，并在 Step 3 跑全量 import + `self-test` + `smoke_iclr_m1.py`。 |
| **2** | **`tokenizers==0.19.1` 无 Py3.13 wheel** | `ops/newcard.py:74`, `backend.py:42` | 新 Colab 若为 Python 3.13，直接装必编译失败。**必须**用 `uv venv --python 3.12 /content/calm-py312` 并锁 `transformers==4.43.0`。 |
| **3** | **Jupyter Kernel 占卡 PID 冲突 & GPU 白名单** | `ops/newcard.py:70-72`, `iclr_headtohead.py:204` | 绝不在 Colab Notebook 核内碰 CUDA，必须在 **Terminal / SSH** 执行；新卡必须选 **G4 (RTX PRO 6000)** 或 **A100**（不要选 H100/L4/T4）。 |
| **4** | **`iclr-m1` 一键脚本只查 `admit`（存活），不查胜负** | `run_redo.sh:12-18`, `iclr_headtohead.py:303` | `admit` 仅看 `image` M=1 交付 $\ge 16/32$。**不要**直接跑 `bash run_redo.sh iclr-m1`；应拆开先跑 `iclr-m1-dev`，人工核对 `selected_prefetch` 与 `contrasts` 过关后再跑 `iclr-m1-confirm`。 |
| **5** | **跨重启 `boot_id` 锁 + 完整打包 shards + 本地缓存** | `iclr_headtohead.py:218, 234, 268` | `iclr-m1-dev` 与 `iclr-m1-confirm` 必须在**同一未重启会话**完成；`HF_HUB_CACHE` 必须放本地高速盘 `/content/hf-cache`（严禁放 Google Drive）；结束后必须 `tar` 回传**整个 `receipts/iclr-m1-{dev,confirm}/` 目录**（含全部 shard、pilot、round telemetry）。 |

---

## 三、执行优先级与精确 ETA

1. **#0 环境建库 + 资源缓存 + 补盲自检（含 `smoke_iclr_m1.py`）**：`5–10 min`
2. **#1 绝对首位（v3 主战）：`iclr-m1-dev` → 人工 Go/Kill → `iclr-m1-confirm`**：
   - `iclr-m1-dev`（16 前缀 × 2 轮 × 4 臂 × 3 预取）：纯计时上限 `12m48s`，预计实际 **`4–10 min`**
   - `iclr-m1-confirm`（64 前缀 × 8 轮 × 4 臂，各臂锁最优预取）：纯计时上限 `1h08m16s`，预计实际 **`20–50 min`**
3. **#2 可选次位（仅在 P4 v3 打包回传 Air 后）：`wall-dev` → 门控 → `wall-holdout` (P1)**：
   - `wall-dev`（8×2 = 16 shards）：预计 **`10–25 min`**
   - `wall-holdout`（48×8 = 384 shards）：预计 **`1.0–2.5 h`**（**仅当 `wall-dev` `qualified: true` 且 `over_no_controller_ratio < 1.0`** 时，才从 Air 上传 `holdout.json` [SHA `379fb0ce8892...`] 到远端 `/content/staged/inputs/holdout.json`）
4. **明确跳过（不占明日新卡）**：`tilt-*`、`frontier-tilted-*`、`frontier-xl-*`，且不要在同一冻结 64 前缀上重复跑旧版 `iclr-confirm` 当作独立确认；绝不碰旧 G4 上的 `all-k`。

---

## 四、Copy-Paste 启动与验收 Runbook（在 Colab Terminal / SSH 执行）

### STEP 0：校验 bundle 完整性并创建 Python 3.12 + `scipy` 隔离环境
```bash
cd /content/staged   # 假设已把最新 redo/staged 完整上传至此目录

# 1. 校验 SOURCE_MANIFEST.json（若 Codex 更新过文件且已重签 manifest，此处应全过）
python3 - <<'PY'
import hashlib, json
from pathlib import Path
m = json.loads(Path("SOURCE_MANIFEST.json").read_text())
bad = [k for k, v in m.items() if hashlib.sha256(Path(k).read_bytes()).hexdigest() != v]
assert not bad, f"MANIFEST MISMATCH: {bad}"
print(f"MANIFEST OK ({len(m)} files)")
PY

# 2. 缓存放本地高速盘（严禁放 Google Drive）
export HF_HUB_CACHE=/content/hf-cache
export A2_CALM_SOURCE_CACHE=/content/a2-pinned-calm
unset HF_HUB_OFFLINE TRANSFORMERS_OFFLINE

# 3. 建 Python 3.12 环境（必须包含 scipy 与精确版本 transformers==4.43.0）
if [[ ! -x /content/calm-py312/bin/python ]]; then
  uv venv --python 3.12 /content/calm-py312
  uv pip install --python /content/calm-py312/bin/python \
    torch==2.9.0 transformers==4.43.0 tokenizers==0.19.1 \
    huggingface-hub==0.35.3 sentencepiece==0.2.3 accelerate==1.16.0 \
    numpy safetensors scipy
fi
export PY=/content/calm-py312/bin/python
```

### STEP 1 & 2：Probe 新卡身份 + 下载校验 pinned CALM-L 权重与 5 份源码
```bash
PROBE=$("$PY" ops/newcard.py probe)
echo "$PROBE"
export NEW_UUID=$(echo "$PROBE" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["uuid"])')
export NEW_BOOT=$(echo "$PROBE" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["boot"])')
echo "NEW_UUID=$NEW_UUID  NEW_BOOT=$NEW_BOOT"

# 核对不是旧 G4 (GPU-778138f2-... / a5923f7b-...) 且无残留 compute PID
"$PY" ops/newcard.py stage-assets \
  --expect-uuid "$NEW_UUID" \
  --expect-boot "$NEW_BOOT" \
  --model L
```

### STEP 3：官方 `preflight` + 补盲全量 `self-test` + `smoke_iclr_m1.py`
```bash
bash run_redo.sh preflight

# 补盲：真实导入校验 + 全量离线自检 + v3 端到端烟雾测试（不碰 GPU）
"$PY" -B -c 'import torch, transformers, scipy, numpy, safetensors, huggingface_hub; assert transformers.__version__=="4.43.0"; print("DEPS OK:", torch.__version__, transformers.__version__, scipy.__version__)'
"$PY" -B iclr_headtohead.py self-test --root ./repo
"$PY" -B smoke_iclr_m1.py
"$PY" -B native_tilt.py self-test
"$PY" -B patch_wall.py self-test --root ./repo
```

### STEP 4：运行 P4 v3 `iclr-m1-dev`（~4–10 min）并执行人工 Go/Kill 门控
```bash
bash run_redo.sh iclr-m1-dev 2>&1 | tee receipts-iclr-m1-dev.log

# 人工核对 DEV 结果、各臂冻结预取块大小与胜负比值（切勿跳过！）
"$PY" - <<'PY'
import json
d = json.loads(open("receipts/iclr-m1-dev/complete.json").read())
m1 = d["table"]["1"]
print("admit:", d["admit"], "| selected_prefetch:", d["selected_prefetch"], "| strata_threshold:", round(d["strata_threshold"], 5))
for ar, v in m1["arms"].items():
    print(f"  {ar:<18}: deliv={v['delivered']:>2}/{v['attempts']}  avg_paid={v['avg_paid']:>8.1f}  avg_wall={v['avg_wall_s']*1000:>6.1f}ms")
for ar in ("iclr_cftp_mendo", "pair_mendo", "prechecked_wald"):
    c = m1["contrasts"][ar]
    print(f"  vs {ar:<16}: deliv_d={c['delivery_delta']:+.4f} paid_r={c['paid_penalty_ratio']:.4f} wall_r={c['actual_wall_ratio']:.4f} wall_pen_r={c['delivery_wall_penalty_ratio']:.4f} prefix_ci={c['passes_prefix_ci']}")
PY
```
- **GO 条件**：`admit == True`，且在各自最优预取下，`image` 对 `iclr_cftp_mendo` 与 `pair_mendo` 均满足 `paid_penalty_ratio < 0.75`、`actual_wall_ratio < 0.88`、`delivery_delta >= -0.05`。
- **KILL 条件**：`admit == False`，或对 `iclr_cftp_mendo` 的 `actual_wall_ratio >= 0.92`（例如 prefill 或 host `words()` 占绝对主导），或出现任何 `first_micro` / telemetry 异常 → **立刻停机分析，不烧 confirm**。

### STEP 5：同一会话立即运行 `iclr-m1-confirm`（~20–50 min）+ 完整打包 + 读数校验
```bash
# 5a. 同一未重启 VM 中执行 confirm
bash run_redo.sh iclr-m1-confirm 2>&1 | tee receipts-iclr-m1-confirm.log

# 5b. 立刻打包完整目录（含全部 shard、pilot 与 round telemetry，回传 Air！）
TAR=/content/iclr-p4-m1-receipts-$(date -u +%Y%m%dT%H%M%SZ).tar.gz
tar -czf "$TAR" \
  receipts/iclr-m1-dev receipts/iclr-m1-confirm \
  receipts-iclr-m1-dev.log receipts-iclr-m1-confirm.log
sha256sum "$TAR"

# 5c. 汇总主判据、前后半轮热漂移与截尾原因分布（完全匹配 iclr_headtohead.py schema）
"$PY" - <<'PY'
import glob, json
from collections import Counter
d = json.loads(open("receipts/iclr-m1-confirm/complete.json").read())
print("CONFIRMED:", d["primary_readout"]["confirmed"])
print("SELECTED_PREFETCH:", d["selected_prefetch"])
for ar in ("iclr_cftp_mendo", "pair_mendo", "prechecked_wald"):
    c = d["table"]["1"]["contrasts"][ar]
    print(f"\n[image vs {ar}] passes_prefix_ci={c['passes_prefix_ci']} passes_all={c['passes_all']}")
    print("  pair_counts:", c["delivery_pair_counts"], "adverse_prefixes:", c["prefixes_any_baseline_only"])
    print(f"  deliv_delta={c['delivery_delta']:+.4f} (boot_low95={c['delivery_delta_prefix_boot_lower95']:+.4f})")
    print(f"  paid_pen_ratio={c['paid_penalty_ratio']:.4f} (boot_up95={c['paid_ratio_prefix_boot_upper95']:.4f})")
    print(f"  wall_pen_ratio={c['delivery_wall_penalty_ratio']:.4f} (boot_up95={c['wall_penalty_ratio_prefix_boot_upper95']:.4f})")
    print(f"  actual_wall_ratio={c['actual_wall_ratio']:.4f} (boot_up95={c['actual_wall_ratio_prefix_boot_upper95']:.4f})")
    print("  log_e_sensitivity:", {k: round(v, 2) for k, v in c["log_e_independent_attempt_sensitivity"].items()})
print("\nROUND HALVES:", json.dumps(d["primary_readout"]["round_halves"], indent=2))
reasons = Counter()
for p in sorted(glob.glob("receipts/iclr-m1-confirm/*-*.json")):
    if p.endswith(".telemetry.json"): continue
    for rec in json.loads(open(p).read())["data"]:
        reasons[(rec["arm"], rec["reason"] or "ok")] += 1
print("\nOUTCOME REASONS:", dict(sorted(reasons.items())))
PY
```

### STEP 6（可选 #2，仅 P4 v3 回传 Air 后执行）：`wall-dev` → 门控 → `wall-holdout`
```bash
bash run_redo.sh wall-dev 2>&1 | tee receipts-wall-dev.log
"$PY" -c 'import json; d=json.load(open("receipts/wall-dev/complete.json")); print("qualified:", d.get("qualified"), "m:", d.get("m"), "prefetch:", d.get("prefetch"), "over_no_ctrl:", d.get("over_no_controller_ratio"))'

# 仅当 qualified == True 且 over_no_controller_ratio < 1.0 时，
# 从 Air 复制 holdout.json (SHA 379fb0ce8892...) 到 /content/staged/inputs/holdout.json 后再运行：
# bash run_redo.sh wall-holdout 2>&1 | tee receipts-wall-holdout.log
```

---

## 五、本次 Master 交付件 SHA-256 清单（`icml2027_master/`）

所有交付件均位于 `.gitignore` 忽略目录 `/Users/yang/projects/ICML_2027/results/local_runs/g4-oral-wave2-20261205/icml2027_master/`（未修改任何主干跟踪文件）：
- `wald_zipf_tv.cpp`：`29132de73db85c383a523c4cc944d53467e6450b4fd3592e315e06eaa1d3f59e`
- `hidden_logit_joint_tv_audit.py`：`afb13e352983e445dfe511f5f8fcb648c804bc47207d36ebc48bc7c096e610ba`
- `joint_tv_zipf_audit_receipt.json`：`f3f1552fe3c246974c9a7621b0ffa3b5c2bbb50553b5ef970452c8ece5c612ab`
- `MASTER_PLAN_ICML2027.md`、`THEORY_AUDIT_AND_NEW_PROOFS.md`、`TOMORROW_NEW_CARD_RUNBOOK.md`
