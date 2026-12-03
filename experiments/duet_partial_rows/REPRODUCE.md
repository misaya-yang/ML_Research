# 已有材料如何复算，获批后如何读取后继

这组结果依赖本机已有的根概率与原生 tokenizer。数学例子和部分行求解只需标准库；重建实际系数使用 `~/miniconda3/envs/aidemo/bin/python` 中的 NumPy 和 tokenizers。当前档案里没有真实后继观测。以下的临时输出目录和 SHA 检查不会覆盖原件。

```sh
cd /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027-duet-partial-rows-20261202
root=/Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027
py=/Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python
panel="$root/results/local_runs/duet-partial-identification-goal-20261202/panel.json"
outdir="$(mktemp -d)"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
"$py" -B scalar_plan.py "$panel" "$outdir/named"
cmp "$outdir/named/named.json" certificates/rounded/named.json
"$py" -B reverse_top20.py "$panel" "$outdir/reverse"
cmp "$outdir/reverse/top20_reverse_plan.tsv" certificates/top20_reverse_plan.tsv
"$py" -B explicit_worlds.py "$root" "$outdir/worlds.json"
cmp "$outdir/worlds.json" certificates/indistinguishable_all.json
python3 -B check_partial.py "$root" "$outdir/partial_checks.json"
cmp "$outdir/partial_checks.json" certificates/partial_checks.json
```

`extract_rows.py` 从冻根表按两方向各 192 个候选重建旧、新的父子提案质量。`extract_reverse_top32.py` 用同一组 64 个根补齐反向的逐文档前 32 个候选。`extract_centering.py` 只重建前向额外共同后继的正端点所需系数。`top_rows.py` 可复算不同 top 长度的保证外界及预选行的同列表见证。`explicit_worlds.py` 给全历史同 top‑20 的正向最终构造，未入选的其它历史直接使用同一个实际私有 token。每篇根输入与添加的父 token 的 ID 哈希可逐条核对。[输入与数据回执](receipt.json) · [反向补充回执](reverse_top32_candidates.receipt.json) · [置信抽样公式和输出](SAMPLE.md)

## 收集计划

```sh
"$py" -B native_rows.py plan "$root" qwen full "$outdir/full-forward.json"
"$py" -B native_rows.py plan "$root" gpt2 top20 "$outdir/top20-reverse.json"
```

`full` 代表取得完整归一化行后只保存对此行有非零提案质量的条目，前向和反向分别访问 17、148 个不同历史。`named` 按坐标查询合同输出 174、375 个 ID 对；这些坐标分别分布在 78、191 个不同父行。能在同一次前向读取多个 logits 时，应据此计算实际费用。`top20` 仅对反向提供 510 行方案。若 top‑20 的自然 log 只保留三位小数但排序仍来自真正原始分布，`top20-rounded` 输出单独的 518 行清单，`top256` 两个方向各取预选 192 行。原生 ID 输入为无额外 BOS 或对话模板的冻结根序列，再直接追加 parent native ID。把 token 字节解成字符串再重新编码可能改变这个序列。[前向 17 行清单](certificates/forward_full_plan.json) · [反向 510 行清单](certificates/gpt2_top20_plan.json)

若用户批准在另一台匹配的 CPU 主机上加载已经就位的原始快照，可以在选定目录运行 `native_rows.py collect PLAN.json SNAPSHOT_DIRECTORY CHECKPOINT_DIRECTORY NEW_OBSERVATIONS.jsonl`。入口核验 safetensors、配置、分词器文件和冻结软件版本，使用原实验每例一条的 CPU 前向与相同 dtype。每份已完成结果绑定计划、原生历史和内容 SHA。这里仅运行了 `plan` 以及合成权重的读数转换，尚无真机后继验证。A100 或第三方服务若换了模型、精度或分词模板，需要单独界定测量目标。完整头输出的收集器并不代表受限聊天接口能提供同样权限。

浮点读数入口先按记录的原生 logits 计算二进制指数权重，再给出一个概率区间，覆盖这些已记录权重精确归一后的值及原始双精度求和/相除读数。这个区间处理归一化舍入；重新执行前向产生不同 logits 的误差在其外。外部接口也可直接提供 `probability`、`probability_interval`，或 `logp` 与有依据的 `abs_logp_error`。top 项必须使用原词表归一化前提下的概率。没有证明含真值的误差范围，便不能把对潜在精确模型的结论写成认证结果。

## 归档回执判读

```sh
python3 -B score_observations.py "$root" qwen NEW_OBSERVATIONS.jsonl "$outdir/readout.json"
```

允许在实际区间已与零分离时提前报告。给出 0.005 余量承诺时，另判剩余区间是否已经排除其中一个符号；区间若排除了双方承诺值，会把承诺列为不相容。程序核对模型和 revision、完整原生历史哈希、ID、top 项数与概率单纯形，重复点名结果须相容。区间 logp 与同行 top 项的相关性没有完全建模，因此返回外界；它只会令裁决更保守。示例文件使用人工权重，已经核过普通、区间与冲突输入。[离线入口验证](certificates/plan_checks.json) · [部分行及错误源检查](certificates/partial_checks.json)
