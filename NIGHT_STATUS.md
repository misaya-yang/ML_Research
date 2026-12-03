# Colab answer-pool generation

> **Claude Code 改动（2026-12-03 16:45 UTC，用户授权的夜间总负责）**：队列改由 `night_plan.json` 驱动，controller 每次取任务前重读它，改计划不用重启。
> 原因：CPU 筛查（`Claude_worksapce/a1_theory_exps/zone_screen.py`）显示优势区几乎只出现在难题上：Qwen7B MATH500 门通过 7/230 = 3.0%（95% [1.5%, 6.1%]），7 道全在正确率 <0.3 的题里；旧 64 抽 AIME60 为 15/60。继续加深 7B MATH500（原 g4-waiting-math 循环）收益最低。
> G4：先跑 Granite-8B、Qwen-1.5B 的 AIME/AMC b0 试点，再补完 7B MATH500 b1，再跑两模型 MATH500 b0；之后只给优势区/临界题加样本到 1024（任务带 `pids`、`seal:false`，不改已封池）。A100 的 qwen7b-1024 不动。
> 代码改动只在 night_pipeline.py：`pids` 定向任务、`superseded` 主动替换（不计失败）、有进度的断线不计重试、连续 3 次无进度失败跳过该计划项。请不要用旧版本覆盖 night_pipeline.py / night_plan.json；要改顺序直接编辑 night_plan.json。

Checkpoint UTC 2026-12-03T16:17:26+00:00
Data commit `35f406ddb6deb2bac64ff988f12ad46d068f2d4c`

## A100 40GB

- Current task `qwen7b-1024` · running
- Questions 0/100
- Last checkpoint UTC 2026-12-03T16:17:26+00:00 · `35f406ddb6deb2bac64ff988f12ad46d068f2d4c`
- GPU heartbeat 2026-12-03T16:32:47+00:00 · 82% GPU
- Retries 2 · No reported error
- Next `qwen1.5b-math500-b1-3`

## G4 96GB

- Current task `qwen1.5b-hard-b0` · running
- Questions 0/100
- Last checkpoint UTC 2026-12-03T16:17:26+00:00 · `35f406ddb6deb2bac64ff988f12ad46d068f2d4c`
- GPU heartbeat 2026-12-03T16:32:47+00:00 · 100% GPU
- Retries 0 · No reported error
- Next `granite8b-hard-b0`

