# Agent 规则

适用于在本仓库工作的所有 agent，包括 Codex、Claude 和其他自动化工具。先读 `README.md`，各题的结论在 `RESEARCH_INDEX.md`。

## 0 分工

- **定题、定义问题、批准进入下一阶段的，是用户。** Claude 可以在对话中提建议，但不能替用户批准。
- **Agent 的工作：** 执行已批准的研究简报（`experiments/<题>/STUDY.md`）里写死的实验和检查，如实报告结果，提出建议。
- Agent 不得自行换题、开新题或扩大范围。新想法写进 `experiments/IDEAS.md`，等用户看。

## 1 诚信（任何情况下都适用）

- 不编造、不改动任何数字。每个数字都要能追溯到原始输出。
- 不覆盖冻结证据，包括：
  - `results/{disclosure,ewt,finite_state,diagnostics,pro}/`；
  - `archive/` 下的全部内容（只读）；
  - 不是自己创建的 `results/local_runs/*`。
- 新输出写进新的 `results/local_runs/<名字>/`。
- 用户没要求时，不做 git commit、push、reset 或 checkout。
- 不调用付费 API，不上传，不公开发布，除非用户要求。

## 2 研究流程

每个题按 A → B → C → D 走。每一阶段结束都停下来，等用户决定。

**A 简报。** 按 `experiments/STUDY_TEMPLATE.md` 写 `experiments/<题>/STUDY.md`。用户批准之前，不跑任何模型或实验。

**B 先量天花板。** 第一个实验必须量出提升空间：事后最优选择（oracle）相对最强便宜基线，在同一预算下能好多少。
- 差距低于简报里写的最小值，就停下报告，不再找方法。
- 在天花板接近 0 的地方找方法，是本仓库 11 月失败的主要原因。

**C 把方法做出来。** 只在开发集上迭代，时长按简报（通常 1–2 周）。
- 这一阶段没有 kill-gate。每天写一段进展：试了什么、数字、卡在哪里。
- 卡住时，停下说明三件事：卡在哪一步、已经试过什么、需要用户定什么。不要换方向，也不要转去写极限、边界类结论来交差。

**D 一次性确认。** 冻结方法后，在留出集上只检验一次。
- 冻结任何门槛之前，先用试点方差算出计划样本量下的置信区间宽度。
- 如果真实效应存在时门槛也过不了，这个门槛就无效：先改样本量或门槛，并经用户批准，然后再冻结。

**负结果与界：** 可以如实记录，但不能代替简报定义的主结果，也不能当成交付物。

## 3 汇报

- 每个阶段结束写一页 `experiments/<题>/REPORT.md`，结论放在第一句，然后是关键数字（附来源路径），最后写需要用户决定什么。
- 写短、写直白，不堆免责声明。
- 原始数据封存并记录 sha256 就够了。除非简报要求，不另建逐句的 claims 核验系统或多个审计员角色。

## 4 本机

- 机器是 M4 Max，36 GB 统一内存。
- 同一时间只跑一个重 GPU 任务（MLX/MPS），启动前先查 `ps`。
- 不终止、不暂停别人启动的进程。
- 已核验可用的环境：`~/miniconda3/envs/aidemo`，以及 `results/local_runs/ancestry-budget-20261125/mlx_env`。
- Kaggle 只在用户要求时用。

## 5 仓库整洁

- 固定开发入口是 `~/paper_project/ICML_2027`。新增成果跟随 Git；不在 `paper_project` 顶层复制同名仓库。必要的额外 Git worktree 放在 `~/paper_project/archive/worktrees/`。本机归档和私人配置不入 Git。

- 已批准的题，代码放 `experiments/<题>/`。题结束或被停，就原样移到 `archive/<题>/`，并在 `RESEARCH_INDEX.md` 补一行。
- 不在仓库根目录新增计划或策略文档。
- 11-28 结束的周末 resolution-law 计划（`archive/plans/WEEKEND_MASTER_PLAN.md`）已不再约束任何人。
