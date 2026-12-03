# Agent 固定候选选择的本机准备

用原先四题的公开读包、八份真实 Pi 回执和作者归档离线重现了全部 20 个补丁标签与 12 个选择。通过补丁为 **9/20**，池内 oracle **2/4**，Free **2/4**，Active **2/4**，历史 **1/4**。 [封存回执](replay.blind-lock.json) · [评分回执](replay.scores.json)

## 可执行入口

在 `/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-agent-selector-ready-20261202` 中运行。`plan` 核对公开文件、原补丁与 runner 的 SHA，打印现有 `run_cards.py` 的完整两臂命令。下面只产生命令文本。

```sh
python3 -B selector_prep.py plan replay.manifest.json future-runs
```

每条命令按 manifest 指向原来的 `panel/run_cards.py`、独立的冻结 Pi runtime、一个已核验 reader 和一个新的运行目录，末尾是 `--arm free` 或 `--arm active`。`replay.manifest.json` 固定冻结 Pi 提交 `cf8c2dc0fd0e23303cdd435ab603a97f6edf2daf`，每臂两次 `qwen3.8-flash`，每次最多 4096 输出 token 和 200 秒。正式运行获批后，由同一个 shell 加载既有的 `~/.config/icml-agent-research/api-20261202.env`，再执行清单命令。

### 从既有四题重放封存和评分

使用新的输出文件名。先执行 `seal`，将它输出的 SHA-256 记入实验记录，再读取评分来源。

```sh
python3 -B selector_prep.py seal replay.manifest.json \
  /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/agent-prospective-selector-20261202 \
  replay-copy.blind-lock.json

replay_seal_sha256=$(shasum -a 256 replay-copy.blind-lock.json | cut -d ' ' -f 1)
python3 -B selector_prep.py score replay.manifest.json replay-copy.blind-lock.json \
  "$replay_seal_sha256" replay.score-sources.json replay-copy.scores.json
```

`seal` 从 manifest 按 case ID 和臂名解析投票路径。`candidate_pointer` 和可选的 `valid_pointer` 是 JSON Pointer，因而可以接入不同形状的选票。对 Pi 票，它校验两阶段的共同公开输入、模型预算、事件散列、最后一轮原始答复及引文记录。`--allow-missing-votes` 可在预算结束后明确封存缺票，分母保留该题。`score` 先核盲锁与其中的投票散列，随后打开独立 `score-sources` 文件。它按完整补丁文本连接 `09` 的真假标签和 `10` 的历史终选位置。若 Markdown 围栏给末行补入了换行，仅原候选 SHA 匹配时才去掉该换行。

原记录逐项核对、旧样本的确定性 seed 抽取、两种嵌套选票格式，以及盲锁 SHA 错误和投票被改写时先于评分来源读取的拒绝行为，均已离线验证。 [两阶段程序](selector_prep.py)

## 作者轨迹抽样框

CodeMonkeys 作者提交 `592fab009250df780b068ea6523e3c5110c6e76a` 下的 `evaluation/verified/20250126_codemonkeys/trajs` 含 **500 个任务目录**。GitHub 非递归元数据还列出两个普通文件，完整列表独立算回父 tree OID `c427a4f9890802ba69f0d504b6a0ec852d25e1e0`。抽样框逐项仅保存任务 ID 和子 tree OID。按当前定位到的 13 个既见 ID 排除，剩 487 个目录。正式抽样前由研究者补齐既见清单。 [作者公开提交](https://github.com/SWE-bench/experiments/pull/171) · [已封存抽样框](public-trajectory-frame.json) · [当前排除清单](seen-known.json)

抽样框 SHA-256 为 `0a6d27753a27179da7c5f7082ec54794b6d34de7748e404b7d50667105456296`。下面只复取固定提交的目录元数据，然后比较两个字节文件。

```sh
python3 -B trajectory_frame.py snapshot public-trajectory-frame.copy.json
cmp public-trajectory-frame.json public-trajectory-frame.copy.json
```

旧四题从本机原始选择轨迹重建，共 27 份公开文件、20 份完整候选补丁的 SHA-256 和四个整包 SHA-256 均与原共用材料一致。重建结果通过 `plan` 和 `seal` 验证，原八份锁定选票可直接核对。缺包的本机对照保留该题，并记为评分未知。 [验收回执](known-reader-replay.json)

## 用户批准后的正式入口

批准时确认抽样框、完整排除清单、seed、40 个任务，以及入选轨迹的读取和模型运行预算。两臂每题各两次推理，40 题最多 160 次调用。确认后用以下命令封存抽样设置、选择 ID，再仅为所选 ID 重建公开共用 reader。

```sh
frame_sha256=0a6d27753a27179da7c5f7082ec54794b6d34de7748e404b7d50667105456296
python3 -B trajectory_frame.py lock-sampling public-trajectory-frame.json "$frame_sha256" \
  seen.json "${COHORT_SEED:?需要已批准的抽样 seed}" 40 sampling.lock.json
sampling_lock_sha256=$(shasum -a 256 sampling.lock.json | cut -d ' ' -f 1)
python3 -B trajectory_frame.py select public-trajectory-frame.json "$frame_sha256" \
  seen.json sampling.lock.json "$sampling_lock_sha256" enrolled.json
enrollment_sha256=$(shasum -a 256 enrolled.json | cut -d ' ' -f 1)
python3 -B trajectory_frame.py materialize public-trajectory-frame.json "$frame_sha256" \
  enrolled.json "$enrollment_sha256" replay.manifest.json prepared-cohort
python3 -B selector_prep.py plan prepared-cohort/manifest.json cohort-runs
```

`select` 按 UTF-8 紧凑 JSON `[seed, case_id]` 的 SHA-256 和 ID 确定无放回顺序。`materialize` 逐项读取固定提交的 `10_selection_state_machine_with_ensembled_solutions/0.json`，仅将题面、按补丁 SHA-256 匿名排列的原补丁、题时源文件和历史探针及逐候选输出放进共同 reader。原轨迹保存在 reader 外。`materialization.json` 记录每题 tree OID、原始轨迹 SHA-256、公开材料 SHA-256 和候选数。缺少轨迹或公开字段不全时，保留所选 ID 及原因，继续使用完整入组分母。

执行计划中的两臂命令后先封存选票。预算结束后仍缺票时，可用 `--allow-missing-votes` 记录缺票。

```sh
python3 -B selector_prep.py seal prepared-cohort/manifest.json cohort-runs cohort.blind-lock.json
seal_sha256=$(shasum -a 256 cohort.blind-lock.json | cut -d ' ' -f 1)
```

记下盲锁 SHA-256，再为已入选任务取得同一提交的 `09_solution_ensemble.json`，从 reader 外的 `10` 原轨迹读取候选顺序和历史终选。以 `replay.score-sources.json` 的结构写本地来源表，提供两份文件路径、SHA-256 和相应 JSON Pointer。材料缺失的行按不可用保留，报告已评分数与未知数。 [旧题作者评分格式](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-14309/09_solution_ensemble.json)

```sh
python3 -B selector_prep.py score prepared-cohort/manifest.json cohort.blind-lock.json \
  "$seal_sha256" cohort.score-sources.json cohort.scores.json
```
