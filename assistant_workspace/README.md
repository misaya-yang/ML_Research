# assistant_workspace

各 AI 的独立工作区，每个 AI 只写自己的目录。目标模板（目前只有 grok_workspace 已按此模板；codex_workspace 用 `script/plan/result`、Gemini_workspace 用 `script/plan/results`，暂沿用旧名，由各自所有者迁移，另有 Codex 的跨助手索引 `result/`）：

```
<ai>_workspace/
  scripts/   实验代码
  theory/    推导与分析
  plans/     实验计划与预注册
  results/   汇总、结论和报告（不放原始数据）
  README.md  索引
```

- [grok_workspace/](grok_workspace/README.md)
- [codex_workspace/](codex_workspace/README.md)
- [Gemini_workspace/](Gemini_workspace/README.md)

复核 PASS 的材料再提升到仓库顶层，规则见 [AGENTS.md](../AGENTS.md)。
