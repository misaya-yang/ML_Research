# 整理复核报告（12-05 12:3x EST，只读复核）

复核对象：main 分支 ~/projects/ICML_2027，HEAD=f9c571e9（复核期间另一 AI 又提交了一次 Gemini 文档），对比基线 origin/main，工作区 83 项改动。

## 结论
没有内容丢失，没有代码回归，Duet 全覆盖。可以提交，但先修下面 4 项（见“提交前必修”）。

## 逐项
1. 目录规范：WARN
   - 顶层 theory/ scripts/ results/ archive/ plans/ paper/ assistant_workspace/ 齐全；旧目录 experiments/ mainline/ repro/ duet/ 已不存在；路径无非 ASCII 和空格。
   - 偏离规范：顶层仍有 Claude_worksapce/（拼写 worksapce 原样保留）、night_*.py、night_plan.json、verify_core.py、RUNBOOK_COLAB.md、requirements_colab.txt（有意保留，AGENTS.md 已说明）。
   - assistant_workspace/codex_workspace 用单数 plan/script/result，Gemini_workspace 用 plan/script/theory/results；另有游离的 assistant_workspace/result/（Codex 的跨助手索引，d4bb0f34）。只有 grok_workspace 符合复数模板。不是本次整理造成的，也不应由我们改。
2. 内容保全：PASS
   - origin/main 的 774 个文件：467 个在 HEAD 中是纯改名（全部 R100），0 个删除，0 个 blob 丢失（774/774 的 blob 都在 HEAD 里）。汇报里的“476”实际是 467。
   - HEAD 另有 77 个新增（Gemini 26、Codex 49、assistant_workspace/result 2）加 1 个 copy，都是别的 AI 的。
   - 工作区 50 个已跟踪文件的改动：48 个经“路径记号归一化”后与 HEAD 逐行一致（纯路径替换）；其余是预期的说明文字（README、AGENTS、RESEARCH_INDEX、.gitignore、results/*.md 的“原始数据”提示、grok box README 的整理说明、common.py 一行新增）。
   - 跟踪文件里没有 pyc、venv、.DS_Store 的删除；git status --ignored 只有 results/local_runs/ 和 codex plan/.state/，没有残留。
   - grok MANIFEST.md 的 82 个 sha256 在新位置全部匹配。
3. 链接：WARN
   - 工作区 md 相对链接共 73 处断链：68 处在 origin/main 就断（指向被 .gitignore 的 results/local_runs/… 和 “d/e”“u” 之类误匹配），5 处是新增断链：
     - 3 处 assistant_workspace/codex_workspace/README.md → ../../mainline/{THEORY,EXPERIMENTS,FINDINGS}.md（Codex 文件，Codex 提交 d4bb0f34 时写的，不是我们造成的）。
     - 2 处 assistant_workspace/grok_workspace/theory/box_20261205/local_global_reference/ORAL_RAW_RATE_STRONG_CONVERSE.md → ../../../../Claude_worksapce/theory_extension_20261204/CONDITIONAL_INFORMATION.md 和 …/experiments/pro_screen/theory_review_20261130/exact_powering_complete_theorem.md。文件在 MANIFEST 的 sha256 保护内，层级加深 2 级后断，不应改，应在 grok box README 勘误里记一笔（现正文未记）。
   - 只看 HEAD 不看工作区：断链 201 处（origin/main 为 66），所以单独提交 0f4602d7 确实会留下约 135 处新增断链，工作区修复后降为 5。
   - 代码里残留的旧路径字符串：calm_native_275/run_frozen.py:55 与 4 个 colab_pipeline/*dispatch*.sh 里的 experiments/a1_fractional/budget_hull，是 sha 封存文件里“临时快照目录”或远端仓库布局，不是本机路径，PASS 不要改。其余旧路径只出现在 archive/、Gemini 文档、Codex watch.py(OLD_CACHE) 的历史说明里。
4. 代码：PASS（有 1 项 WARN）
   - verify_core.py 退出码 0；budget_hull/verify_weekend_core.py 正常输出。
   - pytest --collect-only：a1_fractional 32 项加 1 个收集错误，calm_native_275 14 项，Claude_worksapce 17 项加 1 个错误，archive 2 项加 1 个错误；与汇报的 32/1err、14、17/1err、2/1err 完全一致，且与 origin/main 的解压副本（/tmp 临时目录，逐项同样）结果相同，3 个错误均为改名前就有的 import 错误（protocol.ARMS、run.Question、collision_power）。
   - calm_native_275 全部 14 个测试实跑通过；run_frozen.py check 新旧位置输出一致（OK）。
   - 根发现：theory/pro_screen_20261130 从 3 层变 2 层，但该目录里脚本不用 parents[]；grok 的 integer_product_tv 脚本只用 Path(__file__).parent；import common 成功，EMS 指向新位置。
   - sha 清单对照：所有 *SHA256SUMS 在新位置的失败数和改名前相同（17/2/1 项为改名前就存在的失败）。
   - WARN：Claude_worksapce/a1_theory_exps/common.py 加了一行 sys.path，其 sha256 变为 085228e3…；scripts/a1_fractional/core_readout/m4/loss/manifest.json 记录旧 sha ab27eac3…。仓库内只有这一处记录了被改文件的 sha。wald_loss.py 在 out 目录里已有不同 manifest 时会拒绝续跑，所以同一 out 目录再跑会报错（该 manifest 本身还含 git 提交号，原件可从该提交找回）。
   - 夜间流水线：night_watchdog 与 heartbeat 进程在（pid 12805、29130、67526 仍存活）；watchdog.log 最后一条 12:28 EST heartbeat_ok；heartbeat.log 最后一条 12:24 EST（每 10 分钟一次，正常）；12:00 EST 后没有新增 error。night-supervisor.log 里的 push 失败行（非快进、SSL）是早先留下的旧记录，其末尾仍是 PUSHED。night_pipeline.py 只改了一行旧路径 experiments/a1_fractional → scripts/a1_fractional，不改会在 zone_candidates 里找不到 screen.py，所以这处修改是必要的。
5. 文档与 .gitignore：WARN
   - AGENTS.md、README.md、RESEARCH_INDEX.md 内部一致，含提升规则、results 只放摘要、原始数据走 Google Drive，paper/ 只引用顶层（paper/ 内没有指向工作区的链接，PASS）。
   - 问题 a：AGENTS.md 和 assistant_workspace/README.md 写“统一模板 scripts/theory/plans/results”，把 codex_workspace、Gemini_workspace 也列为同模板，但它们实际是单数名。应改为“目标模板；codex、Gemini 目前沿用旧名，由各自所有者迁移”。
   - 问题 b：AGENTS.md 说顶层只放复核 PASS 的材料，但 theory/THEORY.md、plans/NEXT.md、plans/FOLLOWUP_LOCAL_GLOBAL.md、results/EXPERIMENTS.md 有       43 处链接指向 grok_workspace（含 UNFINISHED 的快照和九项勘误）。应在 AGENTS.md 加一句“存量顶层文档引用工作区证据，复核后再提升/改引用”，避免规则和现状矛盾。
   - 问题 c：.gitignore 新增的全局 *.jsonl、*.jsonl.gz、*.npy、*.pkl、*.tar 等会静默吞掉将来入库的小 fixture/摘要。用 git check-ignore 验证：assistant_workspace/grok_workspace/results/box_20261205/g4_calm/n7final/x.jsonl 命中 *.jsonl（line 80）。已跟踪的 16 个 jsonl（合计 377KB）不受影响（已跟踪文件不会被忽略），所以不会误删，也说明“原始数据不入 Git”在 grok_workspace/theory/…/lower/out/*.jsonl 上并未执行（这些是 12-05 box 快照，体积小，可保留）。.gitignore 头部注释还写着“不要加泛式 *.log/*.csv/results/ 规则”，与泛式 *.jsonl 精神冲突。建议收窄到 results/**/*.jsonl、assistant_workspace/*/results/**/*.jsonl 和 raw 目录，不要全局。
   - 已验证没有“本应入库的文件被忽略”：工作区所有未跟踪文件都未命中忽略规则；git ls-files -ci 命中的 19 个已跟踪文件（10 个 jsonl、6 个 jsonl.gz、2 个 .out、1 个 .gitignore）都是改名前就跟踪的。
6. Duet：PASS
   - origin/duet 上 duet/ 前缀共 35 个文件：32 个与 archive/duet/ 内容逐字节相同，3 个不同（m4_gap/README.md、gapcore.py、measure_gap.py）；其中 measure_gap.py 与 main 的版本相同（分支旧版较早），README 与 gapcore 只差我们的路径替换，保留 main 版是对的。35/35 覆盖。
   - archive/duet/ 共 39 个文件（含 README.md），合计 420KB，最大文件远小于 1MB；main 原有 12 个 duet 文件已全部改名进来。
   - archive/duet 内没有断链。
7. 提交 0f4602d7 的风险与建议：见下“推荐做法”。

## 推荐做法（不执行）
保留 0f4602d7，不 revert，不改历史；再追加一个前向修复提交，只含我们的整理改动。理由：HEAD 单看有约 135 处新增断链，追加提交后降为 5 处（都是别人或封存文件造成的）；revert 会再造一个 467 文件改名的提交并破坏 Codex、Gemini 已基于新路径写的提交。

### 提交前必修（4 项）
1. 不要把别的 AI 的文件带进来：以下不属于我们，必须排除：
   - scripts/a1_colab/claim_gpu_common.rs（已跟踪，改动 190 行，mtime 12-04 11:55）。
   - 未跟踪的 scripts/a1_colab/claim.sh、scripts/a1_colab/claim_gpu_custom.rs（12-04 11:56-57）。
   - 未跟踪的 scripts/a1_fractional/budget_hull/REPORT_20261204_AIR.md（12-04 21:31）和 scripts/a1_fractional/budget_hull/simple_joint_gate/（8 个文件，12-04 11:19-11:23）。
   - 未跟踪的 plans/ORAL_PIVOT_PLAN_20261205.md（27KB，12-05 12:23，作者不明）。
   - scripts/a1_colab/GPU_CLAIM.md 是混合文件：我们的 2 处 rustc 路径替换加别人新写的“用一个入口指定卡型”整节（引用 claim.sh）。只暂存我们的两行：先 `git show HEAD:scripts/a1_colab/GPU_CLAIM.md | sed 's#experiments/a1_colab/#scripts/a1_colab/#g' > /tmp/g.md`，再 `b=$(git hash-object -w /tmp/g.md)`，再 `git update-index --cacheinfo 100644,$b,scripts/a1_colab/GPU_CLAIM.md`。工作区文件不变，别人的那一节留在未暂存里。
2. scripts/README.md 一行提到 claim.sh、claim_gpu_*.rs（被排除的未跟踪文件），改成只写 GPU_CLAIM.md 和已跟踪的 claim_gpu*.rs，或去掉该括号。
3. .gitignore 把 *.jsonl 等全局规则收窄（见问题 c）。
4. AGENTS.md 补两句：codex_workspace、Gemini_workspace 暂沿用旧名；顶层存量文档仍引用 grok_workspace 证据。assistant_workspace/README.md 的“统一模板”同步改。
5. 提交时防共享索引：先确认 `git diff --cached --name-only` 为空（复核期间另一 AI 在 12:30:45 又提交过）；用显式路径 add，提交前再核一次暂存清单，不用 `git add -A` 或 `commit -a`。

### common.py 的 sha 漂移（二选一，建议 A）
A（建议）：保留新增的 sys.path 一行（否则 `import exact_monomial_sampler` 找不到文件，a1_theory_exps 全部脚本会坏），在 scripts/a1_fractional/core_readout/m4/loss/ 的说明里加一行“manifest.json 里的 common.py sha 对应提交前的旧版，之后 12-05 整理改了一行 sys.path”，不改 manifest。
B：把 common.py 还原成 HEAD（sha 吻合），则需要在旧位置放兼容路径，会重新引入 experiments/ 目录，违背整理目标，不推荐。

### 应该进这次提交的路径
已跟踪、有改动（48 个，即 `git diff HEAD --name-only` 去掉 scripts/a1_colab/claim_gpu_common.rs 和 GPU_CLAIM.md）：
.gitignore, AGENTS.md, README.md, RESEARCH_INDEX.md, night_pipeline.py, paper/MANUSCRIPT_FINITE_DEADLINE_POWERING.md, plans/FOLLOWUP_LOCAL_GLOBAL.md, plans/NEXT.md, results/EXPERIMENTS.md, results/FINDINGS.md, theory/THEORY.md, assistant_workspace/grok_workspace/results/box_20261205/README.md, scripts/a1_a100_pivot/orchestrator.py, scripts/a1_colab/README.md, scripts/calm_native_275/README.md, scripts/a1_fractional/{air_readout/AIR_EXPERIMENT_REPORT.md, gpu/README.md, budget_hull/{CORE_20261205.md, DEADLINE_RESIDUAL_20261204.md, INTEGRATED_PLAN_20261204.md, README.md, colab_pipeline/{CALM_EARLY_SHARED,CALM_TUNED_EXACT,MULTICHUNK_AND_HIGH_K_20261204,QWEN_EXACT_AR,README,WEEKEND}.md, hthompson/README.md, synthetic_hash_check/UNIVERSAL_REFERENCE_READOUT.md}, core_readout/m4/{COLLISION_CERTIFICATE.md, loss/DIRECT_RAW_CAP.md}}, Claude_worksapce/{README.md, A_STAR_Long/NextCard/REPORT.md, A_STAR_Long/core/WALD_CONSTANTS.md, a1_theory_exps/{README.md, common.py, zone_screen.py}, theory_pro/{C1_C6_INTEGER_PROOF,hard_budget_frontier,phase_boundary,source_audit}.md}, archive/{plans_reviews/claude_EXPERIMENT_PLAN_20261203.md, superseded/{a1_fractional_20261203/REPORT.md, budget_hull/REPORT_48ctx_hull.md, claude_THEORY_20261203.md}}, archive/duet/cross_tokenizer/m4_gap/{README.md, RUN_TONIGHT.md, gapcore.py}。
加上 scripts/a1_colab/GPU_CLAIM.md（仅用上面的 cacheinfo 方式暂存我们的 2 行）。

未跟踪、我们的：archive/duet/（全部未跟踪部分，19 项）、assistant_workspace/README.md、assistant_workspace/grok_workspace/{README.md, plans/, scripts/, results/README.md}、paper/README.md、plans/README.md、results/README.md、scripts/README.md，以及本报告 assistant_workspace/grok_workspace/results/REORG_REVIEW_20261205.md。

### 可以以后再做（不阻塞提交）
- 通知 Codex 修 codex_workspace/README.md 的 3 处 mainline/ 链接；Codex/Gemini 迁移到复数模板，合并 assistant_workspace/result/。
- 在 grok box README 勘误里记 ORAL_RAW_RATE_STRONG_CONVERSE.md 的 2 处断链（文件受 sha 保护不改）。
- results/EXPERIMENTS.md:13 的显示文字仍写 box_20261205/data/g4_calm/RESULTS.md（链接已指向新位置，仅文字过时）。
- 确认 ORAL_PIVOT_PLAN、claim.sh 系、simple_joint_gate 的主人并由其自行提交。
- grok_workspace/theory/…/out/*.jsonl 等 16 个小 jsonl 已跟踪，与“原始数据不入 Git”不完全一致；体积 377KB，可日后 git rm --cached 并上传 Drive，不急。
