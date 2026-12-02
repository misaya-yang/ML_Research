# Astropy 五候选盲选

两名 Agent 各为同一个 HTML 表格输出问题交付一个原始补丁。这个开发案例来自 CodeMonkeys 的真实失败轨迹。一个案例可显示这次是否纠正了选择，跨题效果需要另外估计。[公开轨迹](https://github.com/Naqu6/swe-bench-experiments/blob/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/10_selection_state_machine_with_ensembled_solutions/0.json)

**题时材料。** 两臂用同一个 [reader 目录](../../../results/local_runs/shared-assumption-agent-case-20261202/reader/)。`CASE.md` 收录原 issue 和五个完整补丁。数据集重复收录了相同的 issue，准备脚本验证两份一致后保留一份。补丁按 SHA-256 排序后标为 A–E。两臂都可查阅同一基线提交的源代码、文档、既有测试，以及之前 Agent 产生的三轮脚本和实际标准输出。每个脚本都有原代码和五个候选各自的记录。[基线提交](https://github.com/astropy/astropy/tree/19cc80471739bcb67b7e8099246b391c355023ee) · [SWE-bench 数据版本](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a) · [逐文件 SHA-256](../../../results/local_runs/shared-assumption-agent-case-20261202/reader-manifest.json)

**同预算比较。** 用相同模型、推理设置、调用上限和读取工具启动两个全新会话。两臂均可自由检索、自检和修订。定向臂额外要求先提出多个候选或先前检查共享的假设，写出竞争解释的不同预测，再查一项独立证据。记录各自实际使用的调用次数、取证动作和最终 A–E 选择。[自由提示](free.txt) · [定向提示](directed.txt)

**离线判分。** 评测端只把 `reader/` 作为题时工作目录。两份选择锁定以后，判分器把补丁全文与作者公布的逐补丁布尔结果逐字匹配，给出两臂得分和该池的 oracle。原评测记录留在工作目录之外。[作者评分文件](https://github.com/Naqu6/swe-bench-experiments/blob/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13453/09_solution_ensemble.json) · [判分程序](score.py)

从仓库根目录重建到一个新的输出目录；最后两个参数是两臂各自锁定的候选字母。

~~~sh
records=results/local_runs/shared-assumption-failures-20261202/astropy_13453
packet=results/local_runs/shared-assumption-agent-case-replay
python3 -B experiments/shared_assumption/agent_case/prepare.py "$records" "$packet"
python3 -B experiments/shared_assumption/agent_case/score.py \
  "$packet" "$records/ensemble_labels.json" "$free_choice" "$directed_choice"
~~~
