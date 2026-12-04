# Colab answer-pool generation

> A100→G4：已校验并迁移 Granite 难题 240 个 128 样本分片。G4 当前任务结束后继续原 b1–b7，再跑独立 T=0.7 池。现有任务协议保持原样。
> **Claude Code 改动（2026-12-03 16:45 UTC 起，用户授权）**：队列由 `night_plan.json` 驱动，controller 每次取任务前重读，改计划不用重启。Claude 16:45 后不再值守，监控交给 Codex。
> 原因：CPU 筛查（`Claude_worksapce/a1_theory_exps/zone_screen.py`，main `dff9290`）显示优势区几乎只在难题：Qwen7B MATH500 128 抽门通过 7/230 = 3.0%（95% [1.5%, 6.1%]），全在正确率<0.3 的题；16:40 中期 128 抽：Qwen7B AIME 7/48、Qwen1.5B AIME 7/40，Wald 全胜（中位 1.77×、2.23×）。原 g4-waiting-math 循环（加深 7B MATH500）收益最低，已取消。
> 计划：G4 依次跑 Granite-8B 难题 b0 → 补完 7B MATH500 b1 → 1.5B/Granite MATH500 b0 → Qwen7B T=0.7 难题 b0 → 1.5B 难题全 1024 → 各 `auto_depth`（从 b0 自动挑过门或临界题 top1≤.40、top2≤.50、幂后 top2≥.70，加到 1024，不封池）→ 1.5B T=0.7。A100：qwen7b-1024 不动（7B 难题不筛选的 1024 池）→ Granite 难题 b1–7（与 G4 的 b0 合成 1024，不封池）。
> 代码改动只在 night_pipeline.py：`pids` 定向任务、`auto_depth`（首次展开后冻结在 status 里，重启可接回）、温度臂（`base_model`+`temperature`，池标签如 `qwen7b-t0.7`，种子与 T=1 相同，绝不与 T=1 池合并）、`superseded`、有进度的断线不计重试、计划项连续 3 次无进度失败则跳过、分片回传 28→2 分钟、新任务每次 vLLM 调用 2048 请求。请不要用旧版本覆盖 night_pipeline.py / night_plan.json；改顺序直接编辑 night_plan.json（写临时文件再 rename）。

Checkpoint UTC 2026-12-04T13:19:09+00:00
Data commit `ec9fd5d3d6d27cd9aee35c41ef677d0a4e7f4486`

## A100 40GB

- Current task `waiting` · retired
- Questions 0/600
- Last checkpoint UTC 2026-12-04T13:19:09+00:00 · `ec9fd5d3d6d27cd9aee35c41ef677d0a4e7f4486`
- GPU heartbeat pending · unavailable
- Retries 1 · No reported error
- Next `waiting`

## G4 96GB

- Current task `qwen1.5b-t0.7-hard-depth` · retry_wait
- Questions 0/49
- Last checkpoint UTC 2026-12-04T13:19:09+00:00 · `ec9fd5d3d6d27cd9aee35c41ef677d0a4e7f4486`
- GPU heartbeat pending · unavailable
- Retries 3 · skipped qwen1.5b-t0.7-hard-depth after 3 failures: Colab exit 1. subprocess.CalledProcessError: Command '['/usr/bin/python3', '-B', PosixPath('/content/night-g4-1796390312188493000/night_pipeline.py'), 'worker', 'g4', PosixPath('/content/night-g4-1796390312188493000/task.json'), PosixPath('/content/night-g4-1796390312188493000/out')]' returned non-zero exit status 1.
- Next `qwen7b-t0.7-hard-1024`

