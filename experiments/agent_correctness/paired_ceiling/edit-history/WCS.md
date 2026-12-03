# Astropy 13579 自测输入干预

参考坐标只改一行后，五份补丁中只有第 2 次编辑留下的版本通过自测。它也是该流唯一获作者 `resolved=true` 的版本。继续保留本流首次或末次历史自测通过的版本，同样会保住这一份。 [执行回执](wcs-replay.json)

## 实际运行

用题时提交 `0df94ff7097961e92fd7812036a24b145bc13ca8` 的 `sliced_wcs.py`，逐份用 `git apply` 原样应用作者第 4 号样本的五条完整 diff。每个版本以及未经修改的基线，分别执行作者新版自测 `test_files[1]` 的原文和一行修改版。第 49 行只把 `[[0.0, 0.0, 1.05]]` 换成 `[fits_wcs.wcs.crval.tolist()]`。FITS 头使用 Å，底层 WCS 此时返回的波长参考值是 `1.05e-10`。

| 补丁索引 | 原自测 | 一行修改后 | 作者评分 |
| --- | --- | --- | --- |
| 基线 | 全三维范围失败 | 切片 x 约为 \(1.818\times 10^{11}\)，超界 | 无 |
| 0 | 全三维范围失败 | 切片调用抛 `RuntimeError`，输入缺少所需的二维形状 | 失败 |
| 1 | 全三维范围失败 | 切片返回 \((49.5,12)\)，通过 | 通过 |
| 2 | 全三维范围失败 | 切片调用抛 `ValueError`，数组深度不足 | 失败 |
| 3 | 全三维范围失败 | 切片调用抛 `ValueError`，数组深度不足 | 失败 |
| 4，终版 | 全三维范围失败 | 切片输出约 \((50.5,13)\)，两个坐标各差一个像素 | 失败 |

原版六次均在进切片调用前以退出码 2 结束，三维 x 约为 \(1.909\times10^{11}\)。其两条基线及补丁 1、2 的两条历史对照，退出码与 stdout 字节完全一致。修改版六次的全三维输入均返回 \((49.5,12,0)\)，随后才在切片路径分化。记录来自 Apple arm64 上的 Python 3.9.6、NumPy 1.25.2 和 Astropy 5.1.1，WCSLIB 为 7.12。实际导入的切片模块是题时原文件或对应已应用 diff 的文件，其他模块使用隔离环境的已安装版本。

## 初始自测的同环境对照

另将归档初始脚本 `test_files[0]` 原样用在基线和五个相同的模块版本上。按基线、补丁 0 至 4 的顺序，初始脚本的通过向量是 `[0,0,1,0,0,1]`，一行修改后的新版是 `[0,0,1,0,0,0]`。初始脚本只用切片 x 的绝对值大于 `1e10` 判错，因而也通过了整体偏一像素的终版。新版已经写好的全量坐标对照在修正输入后能拒绝终版。两个脚本的检查强度原本就不同。 [附加执行回执](wcs-initial.json)

## 本流基线和整题边界

归档第 2 次尝试的自测成功。第 3 次只换测试，保留完全相同的补丁却改记失败。该补丁在首次和末次历史自身测试成功两条规则上都被保留。按补丁原文字节数最短会选索引 0，按本流最后版本会选索引 4，两者作者评分均失败。

作者同时保存的原生成终选 `08_selection_state_machine/0.json` 在本题选中样本索引 2，评分通过。集成终选 `10_selection_state_machine_with_ensembled_solutions/0.json` 的实际选择也已通过。这个事后干预识别的是样本 4 中自测的误报及纠正后的区分力，历史整题已经答对。归档中的模型在线反应没有重复执行。

## 复算

在本目录用 Python 3.9.6、Git 和 curl 执行。本机的 Python 位于 `/usr/bin/python3`，其他位置可通过 `WCS_REPLAY_PYTHON` 指定。以下命令只下载这个已见样本的两份作者归档，以及题时提交的单个 Python 源文件。新建隔离环境使用与实测相同的 wheel 版本。 [作者轨迹](https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13579/04_editing_state_machines/4.json) · [Astropy 题时源](https://github.com/astropy/astropy/blob/0df94ff7097961e92fd7812036a24b145bc13ca8/astropy/wcs/wcsapi/wrappers/sliced_wcs.py)

```sh
scratch=$(mktemp -d "${TMPDIR:-/tmp}/wcs-13579.XXXXXX")
archive="$scratch/input"
author=https://raw.githubusercontent.com/Naqu6/swe-bench-experiments/592fab009250df780b068ea6523e3c5110c6e76a/evaluation/verified/20250126_codemonkeys/trajs/astropy__astropy-13579
base_url=https://raw.githubusercontent.com/astropy/astropy/0df94ff7097961e92fd7812036a24b145bc13ca8
wrapper=astropy/wcs/wcsapi/wrappers/sliced_wcs.py
mkdir -p "$archive/04_editing_state_machines" "$archive/base/${wrapper%/*}"
curl -fsSL "$author/04_editing_state_machines/4.json" -o "$archive/04_editing_state_machines/4.json"
curl -fsSL "$author/06_sample_evaluation_intermediate_edits.json" -o "$archive/06_sample_evaluation_intermediate_edits.json"
curl -fsSL "$base_url/$wrapper" -o "$archive/base/$wrapper"
cat > "$archive/task-metadata.json" <<'JSON'
{
  "id": "astropy__astropy-13579",
  "row_url": "https://datasets-server.huggingface.co/filter?dataset=princeton-nlp%2FSWE-bench_Verified&config=default&split=test&where=%22instance_id%22+%3D+%27astropy__astropy-13579%27&length=1",
  "base_commit": "0df94ff7097961e92fd7812036a24b145bc13ca8",
  "problem_statement_sha256": "70a48b6e4c77b5abc12b1e750bbb70110b7215d19c9ea3550f2b7261be84021d"
}
JSON
bootstrap=${WCS_REPLAY_PYTHON:-/usr/bin/python3}
"$bootstrap" -m venv "$scratch/venv"
py="$scratch/venv/bin/python"
"$py" -m pip install --only-binary=:all: astropy==5.1.1 numpy==1.25.2 pyerfa==2.0.0.3 PyYAML==6.0.1 packaging==23.1
"$py" -I -B wcs_probe.py "$archive" "$scratch/wcs-replay.json"
"$py" -I -B wcs_probe.py "$archive" "$scratch/wcs-initial.json" --initial-against "$scratch/wcs-replay.json"
```

脚本核对冻结输入 SHA-256，以临时文件应用补丁，运行后才按补丁全文连接作者评分。回执中的环境字段与异常栈路径会随平台和安装位置变化，可比较两个通过向量和每个版本的退出码。 [复算脚本](wcs_probe.py)
