# 知识库变更与答案缓存 · 实验台账

## 2026-11-30T03:25:57.593899+00:00 · 新主线与开发数据防火墙冻结

- experiments/kb_cache_updates/RESEARCH_QUESTION_PROPOSAL.md SHA-256 ebc6dc9a441cbe92af825c94a759afb0f15205638b25bf7e26e76fc29c81f89c
- experiments/kb_cache_updates/DEVELOPMENT_CONTRACT.json SHA-256 90ed7efa7a00969f2c8424809fbcd787abdada249423146ce308b2004be99000
- 前一条方向的进程与队列均已结束；本研究只推进知识更新后的答案复用和修复。

## 2026-11-30T03:29:03.168301+00:00 · reader_selfcheck START

- results/local_runs/kb_cache_updates_20261129/jobs/reader_selfcheck.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --selfcheck
- gpu slot acquired.

## 2026-11-30T03:29:05.713113+00:00 · reader_selfcheck FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/reader_selfcheck.a1/FAILED.json SHA-256 48844fd56cd3405420aa07fa28cd56ab5da7136ea7392a907a5dd0d95c614358
- Exit 1; owned child reaped.

## 2026-11-30T03:29:32.531409+00:00 · clark_structure START

- results/local_runs/kb_cache_updates_20261129/jobs/clark_structure.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/clark_structure.py structure --source results/local_runs/kb_cache_updates_20261129/inputs/clark_news/CLARK_news/full --out results/local_runs/kb_cache_updates_20261129/protocol/clark
- cpu slot acquired.

## 2026-11-30T03:29:32.725633+00:00 · clark_structure SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/clark_structure.a1/SEALED.json SHA-256 8b0a06c23db134bba844a54946ad6f57fe45e9714d275c2d4c95bacd511e58ca
- Exit 0; owned child reaped.

## 2026-11-30T03:30:59.706660+00:00 · CLARK结构划分（打开开发金标之前）

- results/local_runs/kb_cache_updates_20261129/protocol/clark/structure.json SHA-256 b57e558745f901289c2b32fe7fd07560d0221feb72e25aaf1552ca533201c68b
- results/local_runs/kb_cache_updates_20261129/protocol/clark/dev.manifest.json SHA-256 c3c65287ad44a2f597bfda8496eefcde6ef24f15df9f08f3c5086f36727136b7
- results/local_runs/kb_cache_updates_20261129/protocol/clark/internal_holdout.manifest.json SHA-256 a97aba09629135cf219834824b366f7f73adb1f3d10ce57d1df6f94ba468e946
- results/local_runs/kb_cache_updates_20261129/protocol/clark/temporal_reservoir.manifest.json SHA-256 179180356a3b32ea7134afff41b530f4a0c55347ec52e29f711a63bbec81d703

## 2026-11-30T03:30:59.809714+00:00 · clark_dev_inputs START

- results/local_runs/kb_cache_updates_20261129/jobs/clark_dev_inputs.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/clark_structure.py dev-inputs --source results/local_runs/kb_cache_updates_20261129/inputs/clark_news/CLARK_news/full --out results/local_runs/kb_cache_updates_20261129/protocol/clark --structure-sha256 b57e558745f901289c2b32fe7fd07560d0221feb72e25aaf1552ca533201c68b
- cpu slot acquired.

## 2026-11-30T03:31:00.007070+00:00 · clark_dev_inputs SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/clark_dev_inputs.a1/SEALED.json SHA-256 a668cb9cf94e2054543a7b4264c0349748422f5222dbcf9164dfabec51a00d86
- Exit 0; owned child reaped.

## 2026-11-30T03:31:22.255674+00:00 · 本地 reader 合成校验诊断

- results/local_runs/kb_cache_updates_20261129/development/reader_selfcheck/reader_c7f40bfed0c776bdce4efbbe50034e748658eb6064be64c3a46904106d1916bc.py SHA-256 c7f40bfed0c776bdce4efbbe50034e748658eb6064be64c3a46904106d1916bc
- 小模型照抄输出格式中的 Yes/No，未回答询问星期几的问题。改通用输出示例再独立执行同一合成控制，保留首次失败。

## 2026-11-30T03:31:22.368345+00:00 · reader_selfcheck START

- results/local_runs/kb_cache_updates_20261129/jobs/reader_selfcheck.a2
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --selfcheck
- gpu slot acquired.

## 2026-11-30T03:31:24.584109+00:00 · reader_selfcheck SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/reader_selfcheck.a2/SEALED.json SHA-256 b0f6870e8a246978d3782fbec57a247286541fbdb29e0246ae7ff829f6bdb730
- Exit 0; owned child reaped.

## 2026-11-30T03:31:38.062806+00:00 · clark_dev_gold START

- results/local_runs/kb_cache_updates_20261129/jobs/clark_dev_gold.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/clark_structure.py dev-gold --source results/local_runs/kb_cache_updates_20261129/inputs/clark_news/CLARK_news/full --out results/local_runs/kb_cache_updates_20261129/protocol/clark --structure-sha256 b57e558745f901289c2b32fe7fd07560d0221feb72e25aaf1552ca533201c68b
- cpu slot acquired.

## 2026-11-30T03:31:38.315727+00:00 · clark_dev_gold SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/clark_dev_gold.a1/SEALED.json SHA-256 5f1187c1a187e53124cf766292e307d791856c123793f500f4ba468b5fcc3a93
- Exit 0; owned child reaped.

## 2026-11-30T03:32:41.773395+00:00 · acquire_8b START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_8b.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/inputs/reader8b/prepare_reader.py fetch
- io slot acquired.

## 2026-11-30T03:33:03.021706+00:00 · acquire_8b FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_8b.a1/FAILED.json SHA-256 d206ab9e7efd190e210dc6625d9e23f51f8d2ebcdc36332a8777967f7224ff56
- Exit 1; owned child reaped.

## 2026-11-30T03:37:09.689228+00:00 · build_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/build_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/build_cases.py --panel pilot
- cpu slot acquired.

## 2026-11-30T03:37:11.061885+00:00 · build_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/build_pilot.a1/SEALED.json SHA-256 e709b19dfc8cb6d9bc6283d7274e8de547661826bd61bf5a239bbd6fbf56da41
- Exit 0; owned child reaped.

## 2026-11-30T03:37:39.852126+00:00 · reader 路径适配

- results/local_runs/kb_cache_updates_20261129/development/reader_selfcheck_v2/reader_8e43950d97f3daec2650d1a459d5cf23c237793a20edd7377eb15caa8a072c7d.py SHA-256 8e43950d97f3daec2650d1a459d5cf23c237793a20edd7377eb15caa8a072c7d
- 合成控制已通过，小模型模板不变。下载程序的 READY 用 weight_sha256 而非 model_dir；按固定模型目录和完整文件摘要加载大模型。

## 2026-11-30T03:37:39.955897+00:00 · pilot_reader_small START

- results/local_runs/kb_cache_updates_20261129/jobs/pilot_reader_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pilot/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pilot/reader_small --size small --batch 6 --cap 40
- gpu slot acquired.

## 2026-11-30T03:39:14.080487+00:00 · pilot_reader_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pilot_reader_small.a1/SEALED.json SHA-256 3f33e7a7e19f2c6d6b2ebce5ba03a056d07c65bcd2e71614e243dd31ab5b4ec4
- Exit 0; owned child reaped.

## 2026-11-30T03:40:13.162048+00:00 · acquire_8b START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_8b.a2
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/inputs/reader8b/prepare_reader_resume.py fetch
- io slot acquired.

## 2026-11-30T03:40:59.176407+00:00 · score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/score_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/score_cases.py --panel pilot --reader small
- cpu slot acquired.

## 2026-11-30T03:40:59.229591+00:00 · score_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/score_pilot_small.a1/SEALED.json SHA-256 4f97c58974fe6fabd50210e1474042596b1aa9b204f1ce035ab663685dd8327c
- Exit 0; owned child reaped.

## 2026-11-30T03:46:08.375591+00:00 · queryplan_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/queryplan_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/compile_queries.py --panel pilot --size small
- gpu slot acquired.

## 2026-11-30T03:46:27.675972+00:00 · queryplan_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/queryplan_pilot_small.a1/SEALED.json SHA-256 b4bf15e90808368b9026c9a1c6d54e3cef7bb5d4d56a89abe1a83d5f0cfa551c
- Exit 0; owned child reaped.

## 2026-11-30T03:47:40.140517+00:00 · calendar_inputs START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_inputs.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/clark_calendar.py calendar-inputs --source results/local_runs/kb_cache_updates_20261129/inputs/clark_news/CLARK_news/full --structure-dir results/local_runs/kb_cache_updates_20261129/protocol/clark --structure-sha256 b57e558745f901289c2b32fe7fd07560d0221feb72e25aaf1552ca533201c68b --out results/local_runs/kb_cache_updates_20261129/development/calendar
- cpu slot acquired.

## 2026-11-30T03:47:40.349036+00:00 · calendar_inputs SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_inputs.a1/SEALED.json SHA-256 b49fbadf8cd87b6edbd8342b2a01aabf0f86b7635ed771fd3a0d3dc05eca0534
- Exit 0; owned child reaped.

## 2026-11-30T03:49:24.273878+00:00 · 固定日历开发请求冻结

- results/local_runs/kb_cache_updates_20261129/development/calendar/calendar.json SHA-256 d0026b4c9298429e6df4d4f2d98fc90bf14cdf67ce97b6ee827f17d4133ab5e1
- 请求计划由开发问题和既定日期决定。逐题金标独立生成。

## 2026-11-30T03:49:24.378862+00:00 · calendar_gold START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_gold.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/clark_calendar.py calendar-gold --source results/local_runs/kb_cache_updates_20261129/inputs/clark_news/CLARK_news/full --structure-dir results/local_runs/kb_cache_updates_20261129/protocol/clark --structure-sha256 b57e558745f901289c2b32fe7fd07560d0221feb72e25aaf1552ca533201c68b --calendar-sha256 d0026b4c9298429e6df4d4f2d98fc90bf14cdf67ce97b6ee827f17d4133ab5e1 --out results/local_runs/kb_cache_updates_20261129/development/calendar
- cpu slot acquired.

## 2026-11-30T03:49:24.586607+00:00 · calendar_gold SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_gold.a1/SEALED.json SHA-256 340cb47be2d79956044980e86ec22fd221bca9c3ce71917a936dc3808034fc51
- Exit 0; owned child reaped.

## 2026-11-30T03:50:29.992024+00:00 · slotbuild_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/slotbuild_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/slot_probe.py --panel pilot --plan small
- cpu slot acquired.

## 2026-11-30T03:50:31.204878+00:00 · slotbuild_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/slotbuild_pilot_small.a1/SEALED.json SHA-256 7480b121fe555842306ca9dadc4b644300d9699f53e4c69d4668b818b0db3d9a
- Exit 0; owned child reaped.

## 2026-11-30T03:52:11.393860+00:00 · slotreader_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/slotreader_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pilot/slot_small/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pilot/slot_small/reader_small --size small --batch 6 --cap 40
- gpu slot acquired.

## 2026-11-30T03:53:54.654563+00:00 · slotreader_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/slotreader_pilot_small.a1/SEALED.json SHA-256 0a7588e520b0fe9daa4b919f4b1d85865a9a70760fdc9c65d8fefeed7a1540e4
- Exit 0; owned child reaped.

## 2026-11-30T03:54:19.455531+00:00 · build_calendar_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/build_calendar_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/build_calendar.py --grade pilot
- cpu slot acquired.

## 2026-11-30T03:54:20.952116+00:00 · build_calendar_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/build_calendar_pilot.a1/SEALED.json SHA-256 f3b7523ebb70da5d3bd855df1bfa303151330fbdc5d760242417197dcb153781
- Exit 0; owned child reaped.

## 2026-11-30T03:55:57.572239+00:00 · calendar_reader_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_reader_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/reader_small --size small --batch 6 --cap 40
- gpu slot acquired.

## 2026-11-30T03:56:49.892860+00:00 · slotactions_pilot_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/slotactions_pilot_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/slot_actions.py --panel pilot --planner small --reader small
- cpu slot acquired.

## 2026-11-30T03:56:50.801751+00:00 · slotactions_pilot_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/slotactions_pilot_small_small.a1/SEALED.json SHA-256 3ce43154f4dbaa4aad4cbad0e7869060e092ab7b01b916620878d11d78f8b08f
- Exit 0; owned child reaped.

## 2026-11-30T03:57:31.711575+00:00 · slotscore_pilot_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/slotscore_pilot_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/slot_score.py --panel pilot --planner small --reader small
- cpu slot acquired.

## 2026-11-30T03:57:32.625847+00:00 · slotscore_pilot_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/slotscore_pilot_small_small.a1/SEALED.json SHA-256 d8c1018bd5b5b1a58d5b2f618d09b9df5e5f651fc91f4026634410c0462950ad
- Exit 0; owned child reaped.

## 2026-11-30T03:58:21.768685+00:00 · 公开资料准备与本机 GPU 隔离

- results/local_runs/kb_cache_updates_20261129/protocol/infrastructure/9201820de0414c7a2c86e3b1930ac3ee515ab406028dfe87efda5d4f6d7431fa/job.py SHA-256 9201820de0414c7a2c86e3b1930ac3ee515ab406028dfe87efda5d4f6d7431fa
- 合成/开发测量与外部原件下载分别计费；允许一条低频公开资料 I/O 与模型恢复并行。正式服务计时需要无并行采集。
- results/local_runs/kb_cache_updates_20261129/inputs/thunderbird/pilot_check/timeline.json SHA-256 dfa63aea15b0fd8aa38064f38313d6aa3f9a132b3071ad83b39e17370c2ef0f6

## 2026-11-30T03:58:21.843004+00:00 · thunderbird_prefix START

- results/local_runs/kb_cache_updates_20261129/jobs/thunderbird_prefix.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/support_sources.py --scope prefix --archive --max-gets 60
- io_aux slot acquired.

## 2026-11-30T03:59:27.528911+00:00 · thunderbird_prefix SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/thunderbird_prefix.a1/SEALED.json SHA-256 3563f064dd905bba5871c02ec09fd9dd9a5f20b87c01268ed70311795be54eb8
- Exit 0; owned child reaped.

## 2026-11-30T04:00:20.980701+00:00 · calendar_reader_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_reader_pilot_small.a1/SEALED.json SHA-256 327bfcad53d1c6069ec2db1acc03bae8570d4a84bb5e0efa0c4070c5e05a3a28
- Exit 0; owned child reaped.

## 2026-11-30T04:01:27.181318+00:00 · calendar_score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_score_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_score.py --grade pilot --size small
- cpu slot acquired.

## 2026-11-30T04:01:28.035646+00:00 · calendar_score_pilot_small FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_score_pilot_small.a1/FAILED.json SHA-256 5771fb7ce925251e0403473d43f006940ede8273ba3c7a6301706202631dc10b
- Exit 1; owned child reaped.

## 2026-11-30T04:02:30.403908+00:00 · build_all START

- results/local_runs/kb_cache_updates_20261129/jobs/build_all.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/build_cases.py --panel all
- cpu slot acquired.

## 2026-11-30T04:02:31.977899+00:00 · build_all SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/build_all.a1/SEALED.json SHA-256 5e6422573baa609b6114a1a3acc11092f3f77557b91998b31beaf5110107507e
- Exit 0; owned child reaped.

## 2026-11-30T04:04:28.485226+00:00 · 开发评分器修正

- results/local_runs/kb_cache_updates_20261129/protocol/infrastructure/07acabb18a5305bee92221f7f47235a36cf9daa53a0b870d1c95b73338804dba/calendar_score.py SHA-256 07acabb18a5305bee92221f7f47235a36cf9daa53a0b870d1c95b73338804dba
- 采用官方开发投影 unique 记录的 accepted_answers 字段，非唯一状态保留在完整请求分母。首次失败没有产生评估输出。

## 2026-11-30T04:04:28.588464+00:00 · baseline_all_small START

- results/local_runs/kb_cache_updates_20261129/jobs/baseline_all_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/all/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/all/reader_small --size small --batch 8 --cap 40
- gpu slot acquired.

## 2026-11-30T04:04:28.595561+00:00 · calendar_score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_score_pilot_small.a2
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_score.py --grade pilot --size small
- cpu slot acquired.

## 2026-11-30T04:04:29.502451+00:00 · calendar_score_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_score_pilot_small.a2/SEALED.json SHA-256 84afbb4f39e36bb5aeda9da85eccfb2b810d503c4f11f9916346927d36dddbc3
- Exit 0; owned child reaped.

## 2026-11-30T04:05:21.898269+00:00 · acquire_minilm START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_minilm.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fetch_models.py minilm
- io_aux slot acquired.

## 2026-11-30T04:08:42.314005+00:00 · 本地计算边界纠正

- experiments/kb_cache_updates/PROTOCOL_DEVIATIONS.md SHA-256 7650dc94ce4748dbc16c58e0989b945db4fef3033f1c54d3633905acb33a4b5e
- 公开 GH Archive 镜像聚合统计已撤回，不得进入研究证据。外部服务仅用于已授权的公共资料获取，统计与实验在本机执行。

## 2026-11-30T04:09:44.460143+00:00 · acquire_minilm SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_minilm.a1/SEALED.json SHA-256 3d0a9b5e35946a664ac9454ea75481f247042e27105d3acd7e46fa573f3a64b0
- Exit 0; owned child reaped.

## 2026-11-30T04:12:55.395547+00:00 · dense_index_events START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_index_events.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/dense_replay.py embed --lane events
- cpu slot acquired.

## 2026-11-30T04:13:48.387572+00:00 · dense_index_events SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_index_events.a1/SEALED.json SHA-256 2e9f634d267bc969da2f000454a2ca19c299055c309327c720258e0b3356f2a1
- Exit 0; owned child reaped.

## 2026-11-30T04:14:02.565819+00:00 · acquire_reranker START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_reranker.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fetch_models.py rerank
- io_aux slot acquired.

## 2026-11-30T04:14:43.570210+00:00 · 开发机制定位

- results/local_runs/kb_cache_updates_20261129/development/pilot/score_small/metrics.json SHA-256 ea8b5af40c5b0645e292d7a9b296eb283e0fc06f3852fc053224526541972fa1
- results/local_runs/kb_cache_updates_20261129/development/pilot/slot_small/score_small/metrics.json SHA-256 7741523a3ee900f084d0ba7c14e427bdbcb7fe9e4d3e48a9b9ce3906f3bcf3c0
- results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/score_small/metrics.json SHA-256 e06f794658fe5b06db2d68c0c884dc36023e6dd00413bbe65fb23ebf75da5f6e
- 原引用字节可完全不变；旧值提问下，即便新来源进入检索，重答也会继续确认旧事实。按公开模板换成中性状态问法能救回一些例子，也会将并存/范围不同的正确旧答改错。
- 变更富集面板只诊断机制；独立固定日历重放提供稳定查询与冷起动分母。现阶段均不构成投稿验收。

## 2026-11-30T04:16:29.713080+00:00 · dense_build_events_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_build_events_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/dense_replay.py build --lane events --grade pilot
- cpu slot acquired.

## 2026-11-30T04:16:31.349412+00:00 · dense_build_events_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_build_events_pilot.a1/SEALED.json SHA-256 aab17ea6d108454dde8250bda11752f2d7c9b7374c95d3c2da6d4a59372bd928
- Exit 0; owned child reaped.

## 2026-11-30T04:17:14.063937+00:00 · acquire_reranker SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_reranker.a1/SEALED.json SHA-256 61a2ed1e4a48bf29d8f30477c6e5ec3adccf89ed183cb489381331d41eedc6ed
- Exit 0; owned child reaped.

## 2026-11-30T04:17:26.192987+00:00 · baseline_all_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/baseline_all_small.a1/SEALED.json SHA-256 3ef846f57cbc08f6dc853c4de32270222226419f78897eec43535f307c2926b7
- Exit 0; owned child reaped.

## 2026-11-30T04:17:56.383555+00:00 · evidence_pilot_small_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/evidence_pilot_small_small_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/evidence_probe.py --panel pilot --plan small --reader small --judge small
- gpu slot acquired.

## 2026-11-30T04:18:00.617893+00:00 · evidence_pilot_small_small_small FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/evidence_pilot_small_small_small.a1/FAILED.json SHA-256 66369cf6363640475bb9f779bc98d04d033f850c9aeefb551b6f5e785d9b127b
- Exit 1; owned child reaped.

## 2026-11-30T04:18:44.969886+00:00 · acquire_extractive START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_extractive.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fetch_qa.py extractive
- io_aux slot acquired.

## 2026-11-30T04:18:45.004169+00:00 · score_all_small START

- results/local_runs/kb_cache_updates_20261129/jobs/score_all_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/score_cases.py --panel all --reader small
- cpu slot acquired.

## 2026-11-30T04:18:45.097041+00:00 · score_all_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/score_all_small.a1/SEALED.json SHA-256 50cc8a271db0702cdd99560aa01265ccdcb9c7c493e04e1735a45058a5fe8ca9
- Exit 0; owned child reaped.

## 2026-11-30T04:19:28.319886+00:00 · dense_reader_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_reader_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pilot/dense/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pilot/dense/reader_small --size small --batch 6 --cap 40
- gpu slot acquired.

## 2026-11-30T04:20:02.446015+00:00 · 选项核验前向修正

- results/local_runs/kb_cache_updates_20261129/protocol/infrastructure/eb12d52cf01a5bf88e83471c9938bbee0f90fdc6392f966349963cf927bbbf9a/evidence_probe.py SHA-256 eb12d52cf01a5bf88e83471c9938bbee0f90fdc6392f966349963cf927bbbf9a
- 批量补齐后单独计算量化输出头与标准单样本前向未达数值一致性控制。后续所有选项分数直接取标准无填充模型前向；首次作业保留失败记录。

## 2026-11-30T04:20:57.298102+00:00 · dense_reader_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_reader_pilot_small.a1/SEALED.json SHA-256 f71c59c2ba9162bba034e82dfe8663cd2676bce190d880dde4e931a822d6b5ec
- Exit 0; owned child reaped.

## 2026-11-30T04:21:24.001944+00:00 · evidence_pilot_small_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/evidence_pilot_small_small_small.a2
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/evidence_probe.py --panel pilot --plan small --reader small --judge small
- gpu slot acquired.

## 2026-11-30T04:23:00.406209+00:00 · acquire_extractive SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_extractive.a1/SEALED.json SHA-256 a9110c2da5450785bddde20b4bea12353e40596b696d1c9ea6dfde9bc672392c
- Exit 0; owned child reaped.

## 2026-11-30T04:23:11.547879+00:00 · dense_score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_score_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/score_cache_controls.py --panel pilot --reader small
- cpu slot acquired.

## 2026-11-30T04:23:13.352574+00:00 · dense_score_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_score_pilot_small.a1/SEALED.json SHA-256 3bf23e7975502210c441f5389d14971e3fee67f1414021f42a912efbe1e44682
- Exit 0; owned child reaped.

## 2026-11-30T04:27:38.960795+00:00 · evidence_pilot_small_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evidence_pilot_small_small_small.a2/SEALED.json SHA-256 6104f07d69644716df4ed372ff75c0897e6bc6a7d93d69ed4d40af49ad681b05
- Exit 0; owned child reaped.

## 2026-11-30T04:28:11.463499+00:00 · askubuntu_fetch START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_fetch.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_fetch.py
- io_aux slot acquired.

## 2026-11-30T04:28:25.233964+00:00 · queryplan_all_small START

- results/local_runs/kb_cache_updates_20261129/jobs/queryplan_all_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/compile_queries.py --panel all --size small
- gpu slot acquired.

## 2026-11-30T04:28:25.284654+00:00 · dense_index_calendar START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_index_calendar.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/dense_replay.py embed --lane calendar
- cpu slot acquired.

## 2026-11-30T04:29:30.582849+00:00 · dense_index_calendar SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_index_calendar.a1/SEALED.json SHA-256 d579c4298b73bbbfaf7852e43fedf286e3faa97b8434f9a8d14562ae2f5f769e
- Exit 0; owned child reaped.

## 2026-11-30T04:30:32.754480+00:00 · queryplan_all_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/queryplan_all_small.a1/SEALED.json SHA-256 5bae55bd809c16509318cdca94f14a184cd7dc025746096d359dbb517de56153
- Exit 0; owned child reaped.

## 2026-11-30T04:32:15.329291+00:00 · dense_build_calendar_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_build_calendar_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/dense_replay.py build --lane calendar --grade pilot
- cpu slot acquired.

## 2026-11-30T04:32:17.420873+00:00 · dense_build_calendar_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_build_calendar_pilot.a1/SEALED.json SHA-256 6da6de669a6ff3f6f86b9666c4512480cafb92ec5feb1e39ebf6aa23cbbcc5cb
- Exit 0; owned child reaped.

## 2026-11-30T04:32:47.314144+00:00 · dense_calendar_reader_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/dense_calendar_reader_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/dense/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/dense/reader_small --size small --batch 8
- gpu slot acquired.

## 2026-11-30T04:32:47.363634+00:00 · evidence_actions_pilot_small_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/evidence_actions_pilot_small_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/evidence_actions.py
- cpu slot acquired.

## 2026-11-30T04:32:48.163707+00:00 · evidence_actions_pilot_small_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evidence_actions_pilot_small_small_small.a1/SEALED.json SHA-256 443331f39fdfc309e8ca413ff221ca0120c58496b4cc2cbee5173ed21598adad
- Exit 0; owned child reaped.

## 2026-11-30T04:33:22.768908+00:00 · score_evidence_pilot_small_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/score_evidence_pilot_small_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/score_evidence.py
- cpu slot acquired.

## 2026-11-30T04:33:23.681310+00:00 · score_evidence_pilot_small_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/score_evidence_pilot_small_small_small.a1/SEALED.json SHA-256 4316b6559c496f679738e47f4bc5ab30a10813de226858e1985ba2e53cfe4a47
- Exit 0; owned child reaped.

## 2026-11-30T04:35:18.341510+00:00 · patch_build_events_pilot_schema START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_build_events_pilot_schema.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fact_patch.py build --lane events --grade pilot --mode schema
- cpu slot acquired.

## 2026-11-30T04:35:19.556766+00:00 · patch_build_events_pilot_schema SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_build_events_pilot_schema.a1/SEALED.json SHA-256 88b25c9f303ecf92f2c13717ffe7418328c45fe2a718e2060db41e6df2590e34
- Exit 0; owned child reaped.

## 2026-11-30T04:37:15.401994+00:00 · strong_calendar_prepare_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_prepare_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/calendar_replay.py prepare --grade pilot --reader small --bank results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/dense/requests.jsonl results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/dense/reader_small --bank results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/requests.jsonl results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/reader_small
- cpu slot acquired.

## 2026-11-30T04:37:17.766116+00:00 · strong_calendar_prepare_pilot_small FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_prepare_pilot_small.a1/FAILED.json SHA-256 4ce4cea737dbaa019cab9a3b5c3848400034067781bc1446fad130a991b4efe7
- Exit 1; owned child reaped.

## 2026-11-30T04:37:21.989395+00:00 · dense_calendar_reader_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/dense_calendar_reader_pilot_small.a1/SEALED.json SHA-256 8b0635ae1a6ddf9e756dcb40684d85fe8421a8dd63b88651ea85ef621d0c1338
- Exit 0; owned child reaped.

## 2026-11-30T04:37:42.679708+00:00 · patch_read_events_pilot_schema_small START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_read_events_pilot_schema_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/fact_patch.py read --lane events --grade pilot --mode schema --size small
- gpu slot acquired.

## 2026-11-30T04:37:42.727198+00:00 · strong_calendar_prepare_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_prepare_pilot_small.a2
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/calendar_replay.py prepare --grade pilot --reader small --bank results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/dense/requests.jsonl results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/dense/reader_small --bank results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/requests.jsonl results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/reader_small
- cpu slot acquired.

## 2026-11-30T04:37:45.015575+00:00 · strong_calendar_prepare_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_prepare_pilot_small.a2/SEALED.json SHA-256 a43c28d8cf58b45571d21d4b8bed2d38ffbb72c89a87b4ff025e919a250fdbca
- Exit 0; owned child reaped.

## 2026-11-30T04:39:15.644688+00:00 · hybrid_build_events_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_build_events_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/hybrid_rank.py --lane events --grade pilot
- cpu slot acquired.

## 2026-11-30T04:40:09.373854+00:00 · hybrid_build_events_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_build_events_pilot.a1/SEALED.json SHA-256 0796d285ccc482a8ec93097bd808a4ed351aa740d1f9f895c355a3e917c8cfb2
- Exit 0; owned child reaped.

## 2026-11-30T04:40:12.666556+00:00 · patch_read_events_pilot_schema_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_read_events_pilot_schema_small.a1/SEALED.json SHA-256 496f4db92ef4856413b34308aa67070a7c09aa8a4a7b2b5ad7794a88baac598b
- Exit 0; owned child reaped.

## 2026-11-30T04:40:13.836348+00:00 · acquire_8b FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_8b.a2/FAILED.json SHA-256 5f3c3c6accbec63930bab801f624902f998d8d694e61c461e56f4041d9ac6147
- Exit 124; owned child reaped.

## 2026-11-30T04:40:26.520596+00:00 · acquire_8b START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_8b.a3
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/inputs/reader8b/prepare_reader_resume.py fetch
- io slot acquired.

## 2026-11-30T04:40:26.589162+00:00 · strong_calendar_replay_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_replay_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/calendar_replay.py replay --grade pilot --reader small
- cpu slot acquired.

## 2026-11-30T04:40:27.188221+00:00 · strong_calendar_replay_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_replay_pilot_small.a1/SEALED.json SHA-256 f79c0a9bfd121441093b8a27050a6c4ccf34dc241e37e6b7051f5fbe82cd9b3a
- Exit 0; owned child reaped.

## 2026-11-30T04:40:41.128366+00:00 · hybrid_reader_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_reader_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pilot/hybrid/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pilot/hybrid/reader_small --size small --batch 8
- gpu slot acquired.

## 2026-11-30T04:42:21.846049+00:00 · hybrid_reader_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_reader_pilot_small.a1/SEALED.json SHA-256 c5babc643d5d8ab0419bdcf392cff314499932229821b5d531fdb6ec4dd23ace
- Exit 0; owned child reaped.

## 2026-11-30T04:42:48.422704+00:00 · patch_actions_events_pilot_schema_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_actions_events_pilot_schema_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/patch_decisions.py
- cpu slot acquired.

## 2026-11-30T04:42:49.320348+00:00 · patch_actions_events_pilot_schema_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_actions_events_pilot_schema_small_small.a1/SEALED.json SHA-256 ac6170f37afdc96bd80d44b15100d1c84927be759218856d660ed213e137e997
- Exit 0; owned child reaped.

## 2026-11-30T04:43:21.816245+00:00 · patch_build_calendar_pilot_schema START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_build_calendar_pilot_schema.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fact_patch.py build --lane calendar --grade pilot --mode schema
- cpu slot acquired.

## 2026-11-30T04:43:23.342316+00:00 · patch_build_calendar_pilot_schema SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_build_calendar_pilot_schema.a1/SEALED.json SHA-256 61fdba3752bcf972e93af94b0aded05bba5888a45fb3954529c2c78e4f96ecef
- Exit 0; owned child reaped.

## 2026-11-30T04:45:06.963946+00:00 · patch_read_calendar_pilot_schema_small START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_read_calendar_pilot_schema_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/fact_patch.py read --lane calendar --grade pilot --mode schema --size small
- gpu slot acquired.

## 2026-11-30T04:45:07.010272+00:00 · strong_calendar_score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_score_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/calendar_replay_score.py --grade pilot --reader small
- cpu slot acquired.

## 2026-11-30T04:45:07.161571+00:00 · strong_calendar_score_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/strong_calendar_score_pilot_small.a1/SEALED.json SHA-256 6d8ca637e53a288e984055279d3381ef21a2f9b403b8b6eefa8e501208702cd8
- Exit 0; owned child reaped.

## 2026-11-30T04:45:36.271721+00:00 · extractive_events_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/extractive_events_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/extractive_scope.py --lane events --panel pilot
- cpu slot acquired.

## 2026-11-30T04:45:48.771659+00:00 · extractive_events_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/extractive_events_pilot.a1/SEALED.json SHA-256 fba5f3f306a28dd03494ec6d87d0fa2d071bce445b64fd167ef51134cc76a386
- Exit 0; owned child reaped.

## 2026-11-30T04:46:11.296651+00:00 · acquire_8b SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_8b.a3/SEALED.json SHA-256 4cb1c03f88aa8bb53f1fd0d8fb5a64a5a1ff8f1ca5d7ca48d65e7b1f7ca9dbf8
- Exit 0; owned child reaped.

## 2026-11-30T04:47:23.810633+00:00 · acquire_nli START

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_nli.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fetch_qa.py nli
- io slot acquired.

## 2026-11-30T04:47:23.879897+00:00 · learn_patch_events_pilot_schema_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/learn_patch_events_pilot_schema_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/learn_patch_dev.py
- cpu slot acquired.

## 2026-11-30T04:47:25.402530+00:00 · learn_patch_events_pilot_schema_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/learn_patch_events_pilot_schema_small_small.a1/SEALED.json SHA-256 834b97b10815c358c74a7eb4922e27617150e73b4c18eb81e8ca945a9c1f96b0
- Exit 0; owned child reaped.

## 2026-11-30T04:48:49.739114+00:00 · Prospective G0/G1 gate contract frozen before any reserved bank

- experiments/kb_cache_updates/PREREG_GATES.json SHA-256 d79123ffebc2d69deb695e766d32927ddf765c4ab7ff0b2b79bcf9664266b9a7
- CLARK development outcomes were already observed under the original development-only contract. Formal registration begins here. No claim of retrospective preregistration.
- Budget and sealed developer outputs preserved.

## 2026-11-30T04:49:21.822527+00:00 · pandas_dev_oracle START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dev_oracle.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/software_oracle.py --run
- cpu slot acquired.

## 2026-11-30T04:49:21.883579+00:00 · pandas_dev_oracle FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dev_oracle.a1/FAILED.json SHA-256 7a7f4472ba12deaf31db7a04eafa516d1783f0140c3d627feb69e5dd184f186e
- Exit 1; owned child reaped.

## 2026-11-30T04:51:51.530767+00:00 · pandas_dev_oracle START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dev_oracle.a2
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/software_oracle.py --run
- cpu slot acquired.

## 2026-11-30T04:51:52.875279+00:00 · pandas_dev_oracle SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dev_oracle.a2/SEALED.json SHA-256 6a8787a7aeb82debf7681cd6e7946cb18a0b4d12c435570ef0b22874d6e33d5e
- Exit 0; owned child reaped.

## 2026-11-30T04:53:00.189367+00:00 · patch_read_calendar_pilot_schema_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_read_calendar_pilot_schema_small.a1/SEALED.json SHA-256 45ee73fe896b5767fe114273abcb3af762ae12afce0adf628fea8b66f1d4ad87
- Exit 0; owned child reaped.

## 2026-11-30T04:53:05.295943+00:00 · Software developer question-only serving projection

- results/local_runs/kb_cache_updates_20261129/development/software_questions/requests.jsonl SHA-256 fd0d332e48981708cd5d968bde2e11c37e7bd7206098f9bbb8f21c981566a3b3
- Only the natural question and a hash of its text reach retrieval. The package observation time and active version are public to every arm.

## 2026-11-30T04:53:05.425931+00:00 · baseline_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/baseline_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pilot/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pilot/reader_large --size large --batch 4
- gpu slot acquired.

## 2026-11-30T04:53:05.473793+00:00 · patch_build_events_all_schema START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_build_events_all_schema.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/fact_patch.py build --lane events --grade all --mode schema
- cpu slot acquired.

## 2026-11-30T04:53:07.172234+00:00 · patch_build_events_all_schema SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_build_events_all_schema.a1/SEALED.json SHA-256 67a6af030f8e6644764749b3f881682ffd531c63f47627d8b0370c1c207de997
- Exit 0; owned child reaped.

## 2026-11-30T04:54:36.653374+00:00 · extractive_events_all START

- results/local_runs/kb_cache_updates_20261129/jobs/extractive_events_all.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/extractive_scope.py --lane events --panel all
- cpu slot acquired.

## 2026-11-30T04:55:40.735206+00:00 · extractive_events_all SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/extractive_events_all.a1/SEALED.json SHA-256 493e3d08ebdbf76e13fb11aef4104b1d8ee0a0aff20a57bb776de0b030cd363e
- Exit 0; owned child reaped.

## 2026-11-30T04:57:47.968254+00:00 · patch_actions_calendar_pilot_schema_small_small START

- results/local_runs/kb_cache_updates_20261129/jobs/patch_actions_calendar_pilot_schema_small_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/patch_decisions.py --lane calendar --grade pilot --mode schema --size small --base-size small
- cpu slot acquired.

## 2026-11-30T04:57:49.135496+00:00 · patch_actions_calendar_pilot_schema_small_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/patch_actions_calendar_pilot_schema_small_small.a1/SEALED.json SHA-256 77908f2607a2c4562dd95d8aa98c3268e637b389c612699069754ece8cc9b9bb
- Exit 0; owned child reaped.

## 2026-11-30T04:57:58.535337+00:00 · acquire_nli SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/acquire_nli.a1/SEALED.json SHA-256 6a130ead95a46cd70e7ce49561123727dd0957ba4a5017d467feeb8078e3e9c8
- Exit 0; owned child reaped.

## 2026-11-30T04:58:26.460433+00:00 · support_probe_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/support_probe_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/support_probe.py --panel pilot --size small
- cpu slot acquired.

## 2026-11-30T04:59:16.977042+00:00 · support_probe_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/support_probe_pilot_small.a1/SEALED.json SHA-256 4823d4f9bfe4527654655723add09660fc1c08822caa61c7d7eb68a533f14133
- Exit 0; owned child reaped.

## 2026-11-30T05:00:00.714113+00:00 · Freeze the typed software answer grader before RAG inference

- results/local_runs/kb_cache_updates_20261129/protocol/software_grade.frozen.json SHA-256 b4fcb527f6ee1a681c620d39b120ceab618ee1273ad8306f1af81d2bad1c9604
- Return values, dtype and actual missing sentinel, exact group counts, booleans and exception classes are independently distinguished. Ambiguous parses count incorrect.

## 2026-11-30T05:01:33.893654+00:00 · support_actions_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/support_actions_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/support_actions.py
- cpu slot acquired.

## 2026-11-30T05:01:34.813307+00:00 · support_actions_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/support_actions_pilot_small.a1/SEALED.json SHA-256 d5b2d4c1a8d947b76c11f4cd3284696c6df4703164f99b3dd866f44bf8d791ae
- Exit 0; owned child reaped.

## 2026-11-30T05:01:38.383073+00:00 · baseline_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/baseline_pilot_large.a1/SEALED.json SHA-256 91ffaff3af8f9a847e7c06355098ec86dc789a3929555be833bab3c1ea102ede
- Exit 0; owned child reaped.

## 2026-11-30T05:01:57.861244+00:00 · pandas_docs_fetch START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_docs_fetch.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/pandas_docs.py fetch
- io slot acquired.

## 2026-11-30T05:01:57.929170+00:00 · support_score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/support_score_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/support_score.py
- cpu slot acquired.

## 2026-11-30T05:01:58.019693+00:00 · queryplan_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/queryplan_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/compile_queries.py --panel pilot --size large
- gpu slot acquired.

## 2026-11-30T05:01:58.896135+00:00 · support_score_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/support_score_pilot_small.a1/SEALED.json SHA-256 9ec1bb9c363340241dfd5385668148c5c8148a76316bf20ebf0f25dff3c55ffd
- Exit 0; owned child reaped.

## 2026-11-30T05:02:39.861157+00:00 · pandas_docs_fetch SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_docs_fetch.a1/SEALED.json SHA-256 83362646ae319ecfbe5d1c9edf2796de18186c55e6b72e313ec49793b003a864
- Exit 0; owned child reaped.

## 2026-11-30T05:03:00.893068+00:00 · score_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/score_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/score_cases.py --panel pilot --reader large
- cpu slot acquired.

## 2026-11-30T05:03:00.954127+00:00 · score_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/score_pilot_large.a1/SEALED.json SHA-256 edd670440d0005701104d2423f16e7a06403a53a1c67c4ebebfd7a541d6abd24
- Exit 0; owned child reaped.

## 2026-11-30T05:03:29.479123+00:00 · queryplan_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/queryplan_pilot_large.a1/SEALED.json SHA-256 885de8ff3445f23497246c436ed79c4d819699b6b27cd58bfc270516e3269b2c
- Exit 0; owned child reaped.

## 2026-11-30T05:04:14.047314+00:00 · pandas_docs_build START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_docs_build.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/pandas_docs.py build
- cpu slot acquired.

## 2026-11-30T05:04:15.076177+00:00 · pandas_docs_build SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_docs_build.a1/SEALED.json SHA-256 2e0fdd447492350adc47587bb06c4874b71fa0579478a4a3990395efa2467d78
- Exit 0; owned child reaped.

## 2026-11-30T05:04:15.820731+00:00 · askubuntu_fetch SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_fetch.a1/SEALED.json SHA-256 7acaa47f67168e2c64ca2416425b2ee09038912369a4d637a825b6eb8d9a7eee
- Exit 0; owned child reaped.

## 2026-11-30T05:04:42.847944+00:00 · pandas_reader_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_reader_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pandas_docs/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pandas_docs/reader_large --size large --batch 4 --cap 64
- gpu slot acquired.

## 2026-11-30T05:04:42.892635+00:00 · askubuntu_project START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_project.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_project.py
- cpu slot acquired.

## 2026-11-30T05:06:47.773085+00:00 · askubuntu_project FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_project.a1/FAILED.json SHA-256 e59f5073d38ae1692e66eed9bcf7c13b73d477eb086e58a9f95bc987975c70eb
- Exit 1; owned child reaped.

## 2026-11-30T05:07:11.931903+00:00 · pandas_reader_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_reader_large.a1/SEALED.json SHA-256 24c42b0ca095428781f835bc5d311f5150b0d8eada5073fa4483f901f0f922d6
- Exit 0; owned child reaped.

## 2026-11-30T05:07:40.635335+00:00 · live_service_pilot_v1 START

- results/local_runs/kb_cache_updates_20261129/jobs/live_service_pilot_v1.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/live_service.py --tag pilot_v1 --n-qids 4 --repeats 1
- gpu slot acquired.

## 2026-11-30T05:09:53.726740+00:00 · live_service_pilot_v1 SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/live_service_pilot_v1.a1/SEALED.json SHA-256 e5a39aa2ebf9f90f9f6dac922c7072c05c1b09713b5fecabfb1065d97094eca9
- Exit 0; owned child reaped.

## 2026-11-30T05:11:09.876031+00:00 · pandas_dossier_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dossier_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_repair.py dossier --size large
- cpu slot acquired.

## 2026-11-30T05:11:10.734752+00:00 · pandas_dossier_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dossier_large.a1/SEALED.json SHA-256 99d66b5e6805119689388cfebba38effc76f7555e6167a0f6d5741104a6a1c75
- Exit 0; owned child reaped.

## 2026-11-30T05:11:27.559456+00:00 · pandas_compile_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_compile_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pandas_docs/repair_large/compilations.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pandas_docs/repair_large/compiled --size large --batch 4 --cap 88
- gpu slot acquired.

## 2026-11-30T05:11:27.605704+00:00 · askubuntu_clock START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_clock.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_index_clock.py
- cpu slot acquired.

## 2026-11-30T05:11:27.628770+00:00 · askubuntu_clock SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_clock.a1/SEALED.json SHA-256 4b8d354d1c98f2d9b13bb651c5ebb64796296ac27129de260b667331bdfe6c68
- Exit 0; owned child reaped.

## 2026-11-30T05:11:49.024643+00:00 · pandas_compile_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_compile_large.a1/SEALED.json SHA-256 38bfe80118331789584bf596a68cb08b1a7419fc4537788326857375399f13c5
- Exit 0; owned child reaped.

## 2026-11-30T05:12:27.518263+00:00 · pandas_score_baseline_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_score_baseline_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_eval.py --size large --variant baseline
- cpu slot acquired.

## 2026-11-30T05:12:28.336398+00:00 · pandas_score_baseline_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_score_baseline_large.a1/SEALED.json SHA-256 ddb6dfd332c338254617f84f1d927666cffe824029a2e8705f46349afac29413
- Exit 0; owned child reaped.

## 2026-11-30T05:13:08.122488+00:00 · pandas_repairs_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_repairs_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_repair.py repairs --size large
- cpu slot acquired.

## 2026-11-30T05:13:08.929809+00:00 · pandas_repairs_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_repairs_large.a1/SEALED.json SHA-256 ce1cd646b51cce505af4efe2fedccb6ccd0b99c4f64ca2fb5a0fc94dbccd6ae9
- Exit 0; owned child reaped.

## 2026-11-30T05:13:24.525913+00:00 · pandas_repair_answers_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_repair_answers_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pandas_docs/repair_large/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pandas_docs/repair_large/answers --size large --batch 4 --cap 64
- gpu slot acquired.

## 2026-11-30T05:13:24.574873+00:00 · calendar_support_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_support_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_support_bank.py --grade pilot
- cpu slot acquired.

## 2026-11-30T05:14:21.250568+00:00 · calendar_support_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_support_pilot.a1/SEALED.json SHA-256 e6f1ddeaaec987a73810ee15395976e7d38df3a8c5de3d01e3ed3193445f09de
- Exit 0; owned child reaped.

## 2026-11-30T05:15:47.412833+00:00 · pandas_admission_build_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_build_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/admission_repair.py build --size large
- cpu slot acquired.

## 2026-11-30T05:15:48.325005+00:00 · pandas_admission_build_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_build_large.a1/SEALED.json SHA-256 5281ec0fa5f74f0365cffc0f2be74d62dd3764f04dc323171b17e65afd66c459
- Exit 0; owned child reaped.

## 2026-11-30T05:15:53.853285+00:00 · pandas_repair_answers_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_repair_answers_large.a1/SEALED.json SHA-256 5d478143244ae4de7a833bf3ce1c873a09f80ce7b72ba07b5473e70e001a2b46
- Exit 0; owned child reaped.

## 2026-11-30T05:17:30.176139+00:00 · askubuntu_september_pin START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_september_pin.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_september.py pin
- io slot acquired.

## 2026-11-30T05:17:30.297816+00:00 · pandas_admission_reader_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_reader_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pandas_docs/admission_large/admission.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pandas_docs/admission_large/plans --size large --batch 4 --cap 80
- gpu slot acquired.

## 2026-11-30T05:17:30.345653+00:00 · pandas_score_repair_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_score_repair_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_eval.py --size large --variant repair
- cpu slot acquired.

## 2026-11-30T05:17:31.190551+00:00 · pandas_score_repair_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_score_repair_large.a1/SEALED.json SHA-256 357edf5b28f9e6f9e937c0b2ae33e091a626bcdad8fccf8637c6cb0ef4e71c16
- Exit 0; owned child reaped.

## 2026-11-30T05:17:35.281920+00:00 · askubuntu_september_pin FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_september_pin.a1/FAILED.json SHA-256 08a1f90512c46c1647718d6b56cf5b6a373a44eabac2c40c358b49182a199f42
- Exit 1; owned child reaped.

## 2026-11-30T05:17:55.335809+00:00 · calendar_evidence_decisions_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_decisions_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_decisions.py --grade pilot --size small
- cpu slot acquired.

## 2026-11-30T05:17:56.315763+00:00 · calendar_evidence_decisions_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_decisions_pilot_small.a1/SEALED.json SHA-256 bf4c5bcb26c088699e87095dbf74be6f26ae0c1bfa5d4580a4291f8c52b92a52
- Exit 0; owned child reaped.

## 2026-11-30T05:19:04.446054+00:00 · pandas_admission_reader_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_reader_large.a1/SEALED.json SHA-256 f17485a0b466295f808875ddc75c7dde6c1d09749f6db8007587c87cd45eba63
- Exit 0; owned child reaped.

## 2026-11-30T05:22:23.536571+00:00 · calendar_evidence_score_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_score_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_method_score.py --grade pilot --size small
- cpu slot acquired.

## 2026-11-30T05:22:23.618822+00:00 · pandas_compile_safeplans_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_compile_safeplans_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/compile_safeplans.py --size large
- gpu slot acquired.

## 2026-11-30T05:22:24.532282+00:00 · calendar_evidence_score_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_score_pilot_small.a1/SEALED.json SHA-256 405d3ed2fd73e19906ee0b94e580e198471fbb79a0fa6cf85a27320d34116b4f
- Exit 0; owned child reaped.

## 2026-11-30T05:22:44.740676+00:00 · pandas_compile_safeplans_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_compile_safeplans_large.a1/SEALED.json SHA-256 b3f8baf108b5d660629d202c09d18cafd5f0628c28c8d3e09dd3d7bc6ef7bd8a
- Exit 0; owned child reaped.

## 2026-11-30T05:23:28.915416+00:00 · pandas_admission_rank_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_rank_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/admission_repair.py rank --size large
- cpu slot acquired.

## 2026-11-30T05:23:29.943986+00:00 · pandas_admission_rank_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_rank_large.a1/SEALED.json SHA-256 ca8882ddfd454bb730113ed6048be47dd7f958dd25fe230c0341be350540a03f
- Exit 0; owned child reaped.

## 2026-11-30T05:23:52.002622+00:00 · pandas_admission_answers_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_answers_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/pandas_docs/admission_large/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/pandas_docs/admission_large/answers --size large --batch 4 --cap 64
- gpu slot acquired.

## 2026-11-30T05:23:52.052185+00:00 · askubuntu_sensitivity START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_sensitivity.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_sensitivity.py --cohort june
- cpu slot acquired.

## 2026-11-30T05:25:47.632200+00:00 · Freeze developer document availability intervention

- results/local_runs/kb_cache_updates_20261129/protocol/causal_developer_intervention.json SHA-256 45035cca56e15852de41564b182182aa574abc852979455f987c2aeb6dac2ae4
- Selection uses only visible documents and query text, with three delayed-arrival controls, before any outcome from these new requests.

## 2026-11-30T05:25:47.795704+00:00 · pandas_admission_answers_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_admission_answers_large.a1/SEALED.json SHA-256 78be2389aff95323f20901ee5e376e4f63be4b5aaa6ed489a5a606d386326864
- Exit 0; owned child reaped.

## 2026-11-30T05:26:26.608623+00:00 · calendar_reader_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_reader_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/reader_large --size large --batch 4 --cap 40
- gpu slot acquired.

## 2026-11-30T05:26:26.624776+00:00 · Published developer evidence and verified claims

- results/local_runs/kb_cache_updates_20261129/analysis/progress/developer_v1/claims.json SHA-256 4dd4973187aa8833db59eb1abd17a4d124e46d76a24965f59a533bb31978604f
- results/local_runs/kb_cache_updates_20261129/analysis/progress/developer_v1/DEVELOPMENT_REPORT.md SHA-256 292edf975a88329d511f77f721ebd2f673aaa6a65405ba5f1afac2b4195e7c90
- results/local_runs/kb_cache_updates_20261129/analysis/progress/developer_v1/verification.json SHA-256 184fbcc6cdf5acd1ebf6304e50c8b4a589fb16cf1814331476673cbef7e62e31

## 2026-11-30T05:27:33.759092+00:00 · askubuntu_2024_fetch START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_2024_fetch.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_2024.py fetch
- io slot acquired.

## 2026-11-30T05:28:25.305875+00:00 · Blind typed-answer transcription materials frozen

- results/local_runs/kb_cache_updates_20261129/development/software_semantic_review/receipt.json SHA-256 9da840e03e673881ec6b7de8ba2aef551ccc62cf9e53f5bbb4c2a8d47976199e
- All delivered answers, including parsed results and all preexisting/repair/admission arms. Raters see only question and response.

## 2026-11-30T05:30:18.456515+00:00 · Stop owned June sensitivity query with quadratic join plan

- SQLite EXPLAIN shows posts p -> all earlier posts c -> type3 e for each p. Same relational predicates with CROSS JOIN p -> e -> c use the target integer primary key. No question outcomes inspected in this diagnosis.
- Owned supervisor PID 10142 will reap its child and preserve attempt one.

## 2026-11-30T05:30:19.335172+00:00 · askubuntu_sensitivity FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_sensitivity.a1/FAILED.json SHA-256 119cfddfc0821b74d892413acb9fc60efd440ee9a7d1f98627930f6fbe095959
- Exit 130; owned child reaped.

## 2026-11-30T05:31:02.119411+00:00 · pandas_dev_plans START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dev_plans.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/safe_pandas_plans.py --input results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/plans.jsonl --output results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/plan_results.jsonl
- cpu slot acquired.

## 2026-11-30T05:31:02.757070+00:00 · pandas_dev_plans SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_dev_plans.a1/SEALED.json SHA-256 6ee4dd0dff5c59d4bbd460ba3a97a9349d5eb72a16a4e532c0fd3000831f0c0e
- Exit 0; owned child reaped.

## 2026-11-30T05:34:14.117486+00:00 · Published developer evidence and verified claims

- results/local_runs/kb_cache_updates_20261129/analysis/progress/developer_v2/claims.json SHA-256 b6722841c669ec499494b445abda0b1bc3dfdcfebc7bd83a00d9c16179ba3fb9
- results/local_runs/kb_cache_updates_20261129/analysis/progress/developer_v2/DEVELOPMENT_REPORT.md SHA-256 eb75c10bc696fe150d9647651ae29616750fa0b919e68b175febcbec1ec50f9e
- results/local_runs/kb_cache_updates_20261129/analysis/progress/developer_v2/verification.json SHA-256 a71a5878fd88d51c264283dfa0bcbd4a2b21c16405e49adab4e8c9da9c311d76

## 2026-11-30T05:34:14.226568+00:00 · askubuntu_sensitivity_v2 START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_sensitivity_v2.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_sensitivity_v2.py --cohort june
- cpu slot acquired.

## 2026-11-30T05:34:14.494316+00:00 · askubuntu_sensitivity_v2 SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_sensitivity_v2.a1/SEALED.json SHA-256 6e40414897e7ec605c23050703654dac777507094ec7ad8ec008c69f11b1d947
- Exit 0; owned child reaped.

## 2026-11-30T05:38:30.571370+00:00 · pandas_preserve_bindings_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_preserve_bindings_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/explicit_bindings.py --size large
- cpu slot acquired.

## 2026-11-30T05:38:31.417736+00:00 · pandas_preserve_bindings_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_preserve_bindings_large.a1/SEALED.json SHA-256 38d65a7272a99b029863d1db80417b0116f8ea68b55e6984b9e50f24e3b2dfbd
- Exit 0; owned child reaped.

## 2026-11-30T05:39:29.195445+00:00 · pandas_binding_plans START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_binding_plans.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/safe_plan_replay_variant.py --generated-input results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/plans.jsonl --validated-input results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/bound_plans.jsonl --output-dir results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/binding_compare
- cpu slot acquired.

## 2026-11-30T05:39:30.179109+00:00 · pandas_binding_plans SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_binding_plans.a1/SEALED.json SHA-256 afe96e1ea323448a81ec03fd638a74be64951b2a17d550ef4ececfd258073f70
- Exit 0; owned child reaped.

## 2026-11-30T05:39:56.015676+00:00 · pandas_evidence_consensus START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_evidence_consensus.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_evidence.py
- cpu slot acquired.

## 2026-11-30T05:39:56.883711+00:00 · pandas_evidence_consensus SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_evidence_consensus.a1/SEALED.json SHA-256 e009823e0ff5891d53997899506672c5216002a5686ef9bab6ec3140bee1c65c
- Exit 0; owned child reaped.

## 2026-11-30T05:41:35.067452+00:00 · Archive developer version-binding parser before punctuation correction

- results/local_runs/kb_cache_updates_20261129/protocol/code_snapshots/explicit_bindings.30210b9130db143dabff27b1feef469f6b485b499cb9c1ad538ae820d81ad8a7.py SHA-256 30210b9130db143dabff27b1feef469f6b485b499cb9c1ad538ae820d81ad8a7
- The parser repaired a lost explicit flag but dropped an explicit installed version before sentence-final punctuation. Preserve the failed control, correct the lexical boundary, and test on independently authored questions.

## 2026-11-30T05:41:37.695598+00:00 · pandas_preserve_bindings_punctuation_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_preserve_bindings_punctuation_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/explicit_bindings.py --size large
- cpu slot acquired.

## 2026-11-30T05:41:39.036120+00:00 · pandas_preserve_bindings_punctuation_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_preserve_bindings_punctuation_large.a1/SEALED.json SHA-256 a9addd34836f055f8d041f7bd4f123405adea6e90d4463956b4bdb524e99d4bd
- Exit 0; owned child reaped.

## 2026-11-30T05:41:54.551615+00:00 · pandas_field_plans_punctuation START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_field_plans_punctuation.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/safe_plan_replay_variant.py --input results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/bound_punctuation.jsonl --output results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/punctuation_results.jsonl
- cpu slot acquired.

## 2026-11-30T05:41:55.028864+00:00 · pandas_field_plans_punctuation SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_field_plans_punctuation.a1/SEALED.json SHA-256 7935976dd06cc6427df97fd4ac7ec10e7c8e49dfa00638ff236909e67d3e8806
- Exit 0; owned child reaped.

## 2026-11-30T05:43:45.066898+00:00 · Descope the slow ECHO full archive after measuring committed throughput

- results/local_runs/kb_cache_updates_20261129/analysis/source_recovery/echo_transfer_projection.json SHA-256 6dce3ec5e4c24640f7d295430e1525181335f6111e7bb6124682cd2188d87c89
- Retain prior bytes, raw-source receipt and frozen design. Use the already reachable content-addressed official 2026 Q1 mirror for a later-survivor sensitivity, and the 2024 link table for a nearer independent check. The contemporaneous June prefix remains primary for genuine observed demand.

## 2026-11-30T05:43:45.175646+00:00 · calendar_document_intervention_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_intervention_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/calendar_document_intervention.py
- cpu slot acquired.

## 2026-11-30T05:43:45.338324+00:00 · askubuntu_2024_fetch FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_2024_fetch.a1/FAILED.json SHA-256 4ab2e5748327f242664f4ebb2b339acda119940058a9ca9cfe59dfcd8e5d217d
- Exit 130; owned child reaped.

## 2026-11-30T05:43:51.725572+00:00 · calendar_document_intervention_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_intervention_pilot.a1/SEALED.json SHA-256 f036d0648201ce911d4f562091b9d7cc2a7a4797330c4723d51b1c324f08a562
- Exit 0; owned child reaped.

## 2026-11-30T05:46:22.442473+00:00 · calendar_specificity_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_specificity_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/calendar_specificity.py --run
- cpu slot acquired.

## 2026-11-30T05:46:22.517489+00:00 · askubuntu_2026_fetch START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_2026_fetch.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_2026.py fetch
- io slot acquired.

## 2026-11-30T05:48:08.321208+00:00 · Independent developer signals and remaining paper criteria

- results/local_runs/kb_cache_updates_20261129/reviews/auditor/calendar_replay_independent.json SHA-256 65efae8b08fe6b0a426a2f7d05b6ab77e5b7a9886aac9f2c67ec6da79ae2e1a6
- results/local_runs/kb_cache_updates_20261129/reviews/auditor/calendar_source_support_addendum.json SHA-256 a9e1b895f053184b8c287935233685e033827e751ba94f216b741db6b38fec50
- results/local_runs/kb_cache_updates_20261129/development/software_solution/metrics.json SHA-256 0c043cf3b5c498e7313600824d824c0b2da2477d78d8753c29053cf56c708bad
- A machine-checkable software case is a functioning solution inside its declared schema. No promotion of a news or software developer result to an ICML assurance.

## 2026-11-30T05:48:51.934026+00:00 · calendar_reader_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_reader_pilot_large.a1/SEALED.json SHA-256 ec935eef84777af6f91429f64bed9e9cb61c222ba147b26d529882597d786a50
- Exit 0; owned child reaped.

## 2026-11-30T05:49:57.929548+00:00 · calendar_document_reader_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_reader_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/document_intervention/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/document_intervention/reader_large --size large --batch 4 --cap 40
- gpu slot acquired.

## 2026-11-30T05:51:49.369799+00:00 · calendar_specificity_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_specificity_pilot.a1/SEALED.json SHA-256 6e695b6e20c02684450eb236ab1f4984ed5d1ff053a3a3352c6dcde997485d8e
- Exit 0; owned child reaped.

## 2026-11-30T05:55:02.002832+00:00 · pandas_g0_witnesses START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_g0_witnesses.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_witnesses.py
- cpu slot acquired.

## 2026-11-30T05:55:03.171621+00:00 · pandas_g0_witnesses FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_g0_witnesses.a1/FAILED.json SHA-256 de9c0aabdac8aa6e39fac0670d8131caf88182ab8ef061e24ef03fe1bb2ad0cb
- Exit 1; owned child reaped.

## 2026-11-30T05:55:44.400472+00:00 · calendar_evidence_decisions_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_decisions_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_decisions.py --grade pilot --size large
- cpu slot acquired.

## 2026-11-30T05:55:47.197445+00:00 · calendar_evidence_decisions_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_decisions_pilot_large.a1/SEALED.json SHA-256 3490d33ff2ed5fbee5b869e1ea5d182841cc4662a96257911adb99c0eb1a8c7a
- Exit 0; owned child reaped.

## 2026-11-30T05:56:40.082072+00:00 · Developer scope failure on a missing keyword

- The operator compiler set observed=True for an explicit groupby call that omitted the keyword. This matched the later default but not the earlier default, erasing a real change. The original and punctuation-corrected plan outputs and failed witness receipt remain preserved.
- Apply one general syntax-preserving correction for omitted optional arguments in complete literal calls. Keep the same release controls and verify semantics before promoting.

## 2026-11-30T05:56:41.077765+00:00 · pandas_preserve_call_bindings_large START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_preserve_call_bindings_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/explicit_bindings.py --size large
- cpu slot acquired.

## 2026-11-30T05:56:41.980971+00:00 · pandas_preserve_call_bindings_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_preserve_call_bindings_large.a1/SEALED.json SHA-256 262eefa0a4a08747bde976a9805ada047de28c3d92010b31b6b0a04985c4a974
- Exit 0; owned child reaped.

## 2026-11-30T05:57:14.354548+00:00 · pandas_field_plans_call START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_field_plans_call.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/safe_plan_replay_variant.py --input results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/bound_calls.jsonl --output results/local_runs/kb_cache_updates_20261129/development/software_safeplans_large/call_results.jsonl
- cpu slot acquired.

## 2026-11-30T05:57:19.526830+00:00 · pandas_field_plans_call SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_field_plans_call.a1/SEALED.json SHA-256 8781b7b7a63ff82d4fab3319fa884e4c6225a09a520f305ab9be7847b8d7993a
- Exit 0; owned child reaped.

## 2026-11-30T05:57:21.002349+00:00 · g0_service_fixture START

- results/local_runs/kb_cache_updates_20261129/jobs/g0_service_fixture.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/g0_service_fixture.py --run
- cpu slot acquired.

## 2026-11-30T05:57:46.069896+00:00 · g0_service_fixture SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/g0_service_fixture.a1/SEALED.json SHA-256 275d862e31fa46fb4ddcf13d3718e63e9fe5498a76b47f2388cfb5c60cf69cec
- Exit 0; owned child reaped.

## 2026-11-30T05:58:10.817550+00:00 · pandas_g0_witnesses START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_g0_witnesses.a2
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/software_witnesses.py
- cpu slot acquired.

## 2026-11-30T05:58:11.841218+00:00 · pandas_g0_witnesses SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_g0_witnesses.a2/SEALED.json SHA-256 b2aa9e91e28111e20531a5fd6a80f2f654234d70c4e290ea441a5d1394f47b2a
- Exit 0; owned child reaped.

## 2026-11-30T05:58:31.749440+00:00 · calendar_evidence_score_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_score_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/calendar_method_score.py --grade pilot --size large
- cpu slot acquired.

## 2026-11-30T05:58:32.860974+00:00 · calendar_evidence_score_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_evidence_score_pilot_large.a1/SEALED.json SHA-256 8e13e3da8b4125fd0236fbbe5e622c87086a3de14bc76975214de97d5b3be698
- Exit 0; owned child reaped.

## 2026-11-30T05:59:34.271257+00:00 · calendar_specificity_decisions_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_specificity_decisions_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/specificity_policy.py --size small
- cpu slot acquired.

## 2026-11-30T05:59:35.496251+00:00 · calendar_specificity_decisions_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_specificity_decisions_small.a1/SEALED.json SHA-256 c71205b045ade2fa407dc4d6a430acfacbcd68f7a8d3bfe4827c05035d82ac4a
- Exit 0; owned child reaped.

## 2026-11-30T06:00:29.680826+00:00 · askubuntu_repeat_bridge START

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_repeat_bridge.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/askubuntu_repeat_bridge.py
- cpu slot acquired.

## 2026-11-30T06:01:11.380921+00:00 · calendar_document_reader_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_reader_pilot_large.a1/SEALED.json SHA-256 b4c605e1fcbf43ee75ae6c8816a0be2e5442b0353d94efd527638640898401b7
- Exit 0; owned child reaped.

## 2026-11-30T06:01:48.113266+00:00 · askubuntu_repeat_bridge SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_repeat_bridge.a1/SEALED.json SHA-256 0e1c37dd034639ebb1d5082d60c173f07f01b806badcb9cca3cf1d9916501c03
- Exit 0; owned child reaped.

## 2026-11-30T06:02:15.613731+00:00 · calendar_document_reader_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_reader_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/document_intervention/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/document_intervention/reader_small --size small --batch 8 --cap 40
- gpu slot acquired.

## 2026-11-30T06:02:15.658480+00:00 · calendar_document_effect_pilot_large START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_effect_pilot_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/document_effect.py --size large
- cpu slot acquired.

## 2026-11-30T06:02:16.824627+00:00 · calendar_document_effect_pilot_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_effect_pilot_large.a1/SEALED.json SHA-256 81397005663480183afa357116923d0f317baca8cf19cbbb2600229a2f3fbe08
- Exit 0; owned child reaped.

## 2026-11-30T06:02:56.989636+00:00 · hybrid_build_calendar_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_build_calendar_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/hybrid_rank.py --lane calendar --grade pilot
- cpu slot acquired.

## 2026-11-30T06:04:11.612599+00:00 · calendar_document_reader_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_reader_pilot_small.a1/SEALED.json SHA-256 9563fcaa506ffcf6045993026be2870a3ae34260e693fd96a022075d8e4d5b57
- Exit 0; owned child reaped.

## 2026-11-30T06:04:27.724684+00:00 · hybrid_build_calendar_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_build_calendar_pilot.a1/SEALED.json SHA-256 95e0d0fb269eaac58c25364f9d6e4c5eda773dbd40dfa972a7cec75bbaf8e3b2
- Exit 0; owned child reaped.

## 2026-11-30T06:05:26.428785+00:00 · calendar_specificity_score_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_specificity_score_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/specificity_score.py --size small
- cpu slot acquired.

## 2026-11-30T06:05:26.524574+00:00 · hybrid_calendar_reader_small START

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_calendar_reader_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/hybrid/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/hybrid/reader_small --size small --batch 8 --cap 40
- gpu slot acquired.

## 2026-11-30T06:05:27.463240+00:00 · calendar_specificity_score_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_specificity_score_small.a1/SEALED.json SHA-256 eaf1f7ba1d0d25090388abe45cd8611cacd1e0732a198d872289ab8e2d020b88
- Exit 0; owned child reaped.

## 2026-11-30T06:07:26.241900+00:00 · calendar_document_effect_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_effect_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/document_effect.py --size small
- cpu slot acquired.

## 2026-11-30T06:07:27.410378+00:00 · calendar_document_effect_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_document_effect_pilot_small.a1/SEALED.json SHA-256 48a8e1f70b9893f5ac211ed602dd9c4221b65473730f06393d5291407e1bace3
- Exit 0; owned child reaped.

## 2026-11-30T06:10:45.936635+00:00 · hybrid_calendar_reader_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_calendar_reader_small.a1/SEALED.json SHA-256 45aed24cc8f11c03e7f795925ae76b8d949ef8da8c5faa5b897a1d6ad86272f0
- Exit 0; owned child reaped.

## 2026-11-30T06:11:06.198862+00:00 · intervention_nli_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/intervention_nli_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/intervention_policy_inputs.py --run
- cpu slot acquired.

## 2026-11-30T06:11:13.179054+00:00 · intervention_nli_pilot FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/intervention_nli_pilot.a1/FAILED.json SHA-256 f50f38e8051d67c4b636090b72a534649dc74ec34306efffdd57943ed70fe396
- Exit 1; owned child reaped.

## 2026-11-30T06:11:23.722915+00:00 · hybrid_calendar_reader_large START

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_calendar_reader_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/hybrid/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_pilot/hybrid/reader_large --size large --batch 4 --cap 40
- gpu slot acquired.

## 2026-11-30T06:12:35.873067+00:00 · Decision memo — G0 PASS

- results/local_runs/kb_cache_updates_20261129/analysis/gates/G0.json SHA-256 779214273bc47c2a823bde432c13c3783653d5e142e4d896299859e8a14847b4
- results/local_runs/kb_cache_updates_20261129/reviews/auditor/G0.json SHA-256 bc1c5dce161590c7a81801aea6e51facf4c6c4883e341e7887fd5cf5c7e85530
- Evidence: independently executed both versions and recorded changed and stable answers, while the live serving fixture distinguishes a miss, abstention and charged failed repair.
- Alternatives: treating RAG text alone as authority failed on two documented updates. Earlier typed plans invented or lost explicit bindings. The current program preserves them on the registered controls.
- Action: keep the trained-on controls as development evidence and continue with stronger retrieval, source-delay interventions, independently sourced user needs and full implementation cost. G1 is untested.

## 2026-11-30T06:17:25.090737+00:00 · askubuntu_2026_fetch SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/askubuntu_2026_fetch.a1/SEALED.json SHA-256 740fbf80f417c350a2fc3d6bbcabeeeeccda38837543bc016929c16fa6c2e0a8
- Exit 0; owned child reaped.

## 2026-11-30T06:18:47.503973+00:00 · natural_pandas_intake START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_pandas_intake.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/natural_intake.py
- io_aux slot acquired.

## 2026-11-30T06:18:50.129508+00:00 · natural_pandas_intake SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_pandas_intake.a1/SEALED.json SHA-256 c3324375a8e367fbd3366ab26145092d48e14058db9d6b76e87d97375e3e3c3e
- Exit 0; owned child reaped.

## 2026-11-30T06:26:41.387795+00:00 · natural_migration_witness START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_migration_witness.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/natural_migration_witness.py --run
- cpu slot acquired.

## 2026-11-30T06:26:42.320925+00:00 · natural_migration_witness SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_migration_witness.a1/SEALED.json SHA-256 2df6f4b65d638db51aa3c17d6013330da16273a20a1e592817941379cc3bc8f7
- Exit 0; owned child reaped.

## 2026-11-30T06:28:02.978957+00:00 · build_calendar_all START

- results/local_runs/kb_cache_updates_20261129/jobs/build_calendar_all.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/build_calendar.py --grade all
- cpu slot acquired.

## 2026-11-30T06:28:07.188529+00:00 · build_calendar_all SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/build_calendar_all.a1/SEALED.json SHA-256 2d65b701e28b2ebda7b9f00b9bbce3e135625ec730fa7bc81304dc8a8266ea11
- Exit 0; owned child reaped.

## 2026-11-30T06:29:44.728930+00:00 · intervention_nli_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/intervention_nli_pilot.a2
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/intervention_policy_inputs.py --run
- cpu slot acquired.

## 2026-11-30T06:30:04.196574+00:00 · intervention_nli_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/intervention_nli_pilot.a2/SEALED.json SHA-256 f01896afe2c48464ed6a06d6efb6648a49fdbc96123008e82c7b5a7e0b1b0519
- Exit 0; owned child reaped.

## 2026-11-30T06:31:17.262610+00:00 · durable_policy_pilot_small START

- results/local_runs/kb_cache_updates_20261129/jobs/durable_policy_pilot_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/durable_policy.py --grade pilot --size small
- cpu slot acquired.

## 2026-11-30T06:31:18.645651+00:00 · durable_policy_pilot_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/durable_policy_pilot_small.a1/SEALED.json SHA-256 3046a65c7b22ca091dd78fd3f175e722560e5f7e195847a9ac8ff43f0fbf612b
- Exit 0; owned child reaped.

## 2026-11-30T06:32:41.630923+00:00 · paired_availability_decisions_large START

- results/local_runs/kb_cache_updates_20261129/jobs/paired_availability_decisions_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/paired_availability.py decisions --size large
- cpu slot acquired.

## 2026-11-30T06:32:42.668377+00:00 · paired_availability_decisions_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/paired_availability_decisions_large.a1/SEALED.json SHA-256 1eba9b606dce093b8732d0a6541746b00728964942fcfd49d8bdffdc1e6352c5
- Exit 0; owned child reaped.

## 2026-11-30T06:35:04.050259+00:00 · paired_availability_score_large START

- results/local_runs/kb_cache_updates_20261129/jobs/paired_availability_score_large.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/paired_availability.py score --size large
- cpu slot acquired.

## 2026-11-30T06:35:05.272855+00:00 · paired_availability_score_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/paired_availability_score_large.a1/SEALED.json SHA-256 ec5fc64a1ad8e632186768eeab7d4dd6e64c7d2889550b7fac33f142ba1d8c17
- Exit 0; owned child reaped.

## 2026-11-30T06:36:15.684211+00:00 · hybrid_calendar_reader_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_calendar_reader_large.a1/SEALED.json SHA-256 6340ce792090494197ca181c09e270e7509ee693c649dd8d6f1d4011a1749f44
- Exit 0; owned child reaped.

## 2026-11-30T06:36:24.100977+00:00 · paired_availability_decisions_small START

- results/local_runs/kb_cache_updates_20261129/jobs/paired_availability_decisions_small.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/paired_availability.py decisions --size small
- cpu slot acquired.

## 2026-11-30T06:36:25.216634+00:00 · paired_availability_decisions_small SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/paired_availability_decisions_small.a1/SEALED.json SHA-256 f5ef0062b56fce8dbbebeed3bbcce59dcb9f2183d657a7bee2aad0bf0209b1f8
- Exit 0; owned child reaped.

## 2026-11-30T06:37:09.831977+00:00 · live_signed_pilot_v1_always_fresh START

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_always_fresh.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/live_signed_service.py --tag pilot_v1 --arm always_fresh --n-qids 24
- gpu slot acquired.

## 2026-11-30T06:37:50.087299+00:00 · live_signed_pilot_v1_always_fresh SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_always_fresh.a1/SEALED.json SHA-256 68796fb0765fa9ec0de4901aa477ad78911e2b6d1b436044a743a3e42d934ed9
- Exit 0; owned child reaped.

## 2026-11-30T06:50:20.028206+00:00 · live_signed_pilot_v1_fingerprint START

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_fingerprint.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/live_signed_service.py --tag pilot_v1 --arm fingerprint --n-qids 24
- gpu slot acquired.

## 2026-11-30T06:50:51.800605+00:00 · live_signed_pilot_v1_fingerprint SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_fingerprint.a1/SEALED.json SHA-256 05273d34ab6b2c96badb97de4a94852c5f8f54b189bd82247ce069ffe0e3b20f
- Exit 0; owned child reaped.

## 2026-11-30T06:51:42.874304+00:00 · live_signed_pilot_v1_direct START

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_direct.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/live_signed_service.py --tag pilot_v1 --arm direct --n-qids 24
- gpu slot acquired.

## 2026-11-30T06:52:10.651603+00:00 · live_signed_pilot_v1_direct SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_direct.a1/SEALED.json SHA-256 f674a3c783efffe90f8469a32e1b8ae6e9bb5a990ea92e332cff8eef7979cb0f
- Exit 0; owned child reaped.

## 2026-11-30T06:52:43.780928+00:00 · live_signed_pilot_v1_signed START

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_signed.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/live_signed_service.py --tag pilot_v1 --arm signed --n-qids 24
- gpu slot acquired.

## 2026-11-30T06:53:12.093304+00:00 · live_signed_pilot_v1_signed SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/live_signed_pilot_v1_signed.a1/SEALED.json SHA-256 9818f7a53110be7692641c001d2cb16b43b03576d0d97f4ac1fd94fed66a6e4f
- Exit 0; owned child reaped.

## 2026-11-30T06:54:48.505339+00:00 · natural_observation_plans_large START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_observation_plans_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/natural_observations.py --size large
- gpu slot acquired.

## 2026-11-30T06:54:48.549660+00:00 · live_score_pilot_v1 START

- results/local_runs/kb_cache_updates_20261129/jobs/live_score_pilot_v1.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/live_score.py --tag pilot_v1
- cpu slot acquired.

## 2026-11-30T06:54:49.521121+00:00 · live_score_pilot_v1 SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/live_score_pilot_v1.a1/SEALED.json SHA-256 55d61ebb498d01355d0583864b8337895ae9ef46792a59a258482ed86c784e71
- Exit 0; owned child reaped.

## 2026-11-30T06:55:19.097101+00:00 · hybrid_support_calendar_pilot START

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_support_calendar_pilot.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/code/hybrid_support_calendar.py --run
- cpu slot acquired.

## 2026-11-30T06:55:22.591973+00:00 · natural_observation_plans_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_observation_plans_large.a1/SEALED.json SHA-256 2d90ee787c8efdda67853324d5e63c8adc3779c425740e6716017b14ae810ea7
- Exit 0; owned child reaped.

## 2026-11-30T06:56:09.957517+00:00 · evolve_source_structure START

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_source_structure.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/evolve_source.py structure
- io slot acquired.

## 2026-11-30T06:56:10.111418+00:00 · calendar_reader_all_small START

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_reader_all_small.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/reader.py --input results/local_runs/kb_cache_updates_20261129/development/calendar_all/requests.jsonl --out results/local_runs/kb_cache_updates_20261129/development/calendar_all/reader_small --size small --batch 8 --cap 40
- gpu slot acquired.

## 2026-11-30T06:56:14.925921+00:00 · evolve_source_structure SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_source_structure.a1/SEALED.json SHA-256 fcb1e8a5ea22ade563f250062a24d98628d6e658fec70088b7242cf276554899
- Exit 0; owned child reaped.

## 2026-11-30T06:58:08.332397+00:00 · evolve_aws_raw_fetch START

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_aws_raw_fetch.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/evolve_aws_raw.py fetch
- io slot acquired.

## 2026-11-30T06:58:32.142546+00:00 · evolve_aws_raw_fetch SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_aws_raw_fetch.a1/SEALED.json SHA-256 ddd9363700f2a06f1da239cd415c25001226f46b3dab257781f11ef46ad5033f
- Exit 0; owned child reaped.

## 2026-11-30T06:58:48.642456+00:00 · hybrid_support_calendar_pilot SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/hybrid_support_calendar_pilot.a1/SEALED.json SHA-256 34e54f4a12bdca59e39aef67a2fe46ac54f686cb14cf27cb924f20f5c4145a5d
- Exit 0; owned child reaped.

## 2026-11-30T06:59:06.481711+00:00 · evolve_dev_documents START

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_dev_documents.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/evolve_aws_raw.py project
- cpu slot acquired.

## 2026-11-30T06:59:07.031903+00:00 · evolve_dev_documents SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_dev_documents.a1/SEALED.json SHA-256 1c9c81bca5148984fd8ec5e6cc0c05bcc95aa827d2464dab09e04246a07feaef
- Exit 0; owned child reaped.

## 2026-11-30T06:59:45.661160+00:00 · pandas_field_plans_natural START

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_field_plans_natural.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/ai_gateway/bin/python3.12 -I -S -B results/local_runs/kb_cache_updates_20261129/reviews/code/safe_plan_replay_variant.py --input results/local_runs/kb_cache_updates_20261129/development/natural_pandas/observations_large/plans.jsonl --output results/local_runs/kb_cache_updates_20261129/development/natural_pandas/observations_large/results.jsonl
- cpu slot acquired.

## 2026-11-30T06:59:46.839674+00:00 · pandas_field_plans_natural SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/pandas_field_plans_natural.a1/SEALED.json SHA-256 f154a97751ae23be49050874bb5d85db102a8f685bfe5b33454827f15949b9fc
- Exit 0; owned child reaped.

## 2026-11-30T07:01:16.090122+00:00 · natural_pandas_contexts START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_pandas_contexts.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/natural_contexts.py
- cpu slot acquired.

## 2026-11-30T07:01:55.594306+00:00 · natural_pandas_contexts SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_pandas_contexts.a1/SEALED.json SHA-256 89fe3311c235c5da4d32c5ff8fe61bd632c773c1b97bd33df78d7996007220f4
- Exit 0; owned child reaped.

## 2026-11-30T07:04:46.268953+00:00 · Register first measured whole-service comparison and unscored long-job progress

- results/local_runs/kb_cache_updates_20261129/development/live_signed/scored_pilot_v1/metrics.json SHA-256 477a9e8d3758ce39896537a9796fec916c8c5f1c6af87cb9f74c73f4106365fb
- results/local_runs/kb_cache_updates_20261129/analysis/progress/live_status_v1/snapshot.json SHA-256 ca0176fd0cebc123e942472f5b95bd31006ea36a927073a48b5c92214507c23f
- results/local_runs/kb_cache_updates_20261129/analysis/progress/live_status_v1/claims.json SHA-256 5f0b9b1f0a5752718c96e1bd4f74749ec3b765d89014f3e4bb4458d406639280

## 2026-11-30T07:06:25.253992+00:00 · Defer expanded scheduled-news training; prioritize genuine end-user requests

- results/local_runs/kb_cache_updates_20261129/analysis/prioritization/real_cases.json SHA-256 4fd7428f673babcc042365ed78d28b9d586b07875d2a4baf5c9fcd314a38fa32
- The 24-FAQ physical comparison is sealed. The new comparison tied the simple direct check in correctness and took longer. The all-news journal is preserved without analysis. This decision affects no preregistered blind bank.

## 2026-11-30T07:06:25.723198+00:00 · calendar_reader_all_small FAILED

- results/local_runs/kb_cache_updates_20261129/jobs/calendar_reader_all_small.a1/FAILED.json SHA-256 32ef8c84c18c84e1d63afb48635389538fe19397891c0c1a471894b0df41ad6e
- Exit 130; owned child reaped.

## 2026-11-30T07:06:58.505365+00:00 · natural_full_support_large START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_full_support_large.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/natural_support_reader.py --size large
- gpu slot acquired.

## 2026-11-30T07:08:38.540208+00:00 · Freeze natural complete-answer review before reading generated full outputs

- results/local_runs/kb_cache_updates_20261129/protocol/natural_full_blind_review.json SHA-256 ca78c518158a22e58553c54af898ad1415ce9c5d9a12c7e76cabf0d81dfc7c9c
- The prior two independent migration solutions bound the maximum claim on genuinely posted cases; partial operator observations cannot receive full credit.

## 2026-11-30T07:09:06.820051+00:00 · evolve_dev_documents_v2 START

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_dev_documents_v2.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/evolve_aws_raw_v2.py project
- cpu slot acquired.

## 2026-11-30T07:09:07.741075+00:00 · evolve_dev_documents_v2 SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_dev_documents_v2.a1/SEALED.json SHA-256 d5d75aa8b4cd4661d4b0d4bfc6ca4a46d718cc14eb0fc910b6db64615dbfce42
- Exit 0; owned child reaped.

## 2026-11-30T07:10:57.892175+00:00 · evolve_aws_publication_audit START

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_aws_publication_audit.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/kb_cache_updates_20261129/reviews/data/evolve_aws_raw_v2.py audit
- io slot acquired.

## 2026-11-30T07:12:48.290043+00:00 · evolve_aws_publication_audit SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/evolve_aws_publication_audit.a1/SEALED.json SHA-256 7cf30f9fc1c5b2c051ef127e26838541f17270b6a711d0a05457f3e3c75fadf3
- Exit 0; owned child reaped.

## 2026-11-30T07:15:41.018610+00:00 · natural_full_support_large SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_full_support_large.a1/SEALED.json SHA-256 2b6004cfa60a855b636b0c7447777516ffe94d154c38b94ada40deaa2bc6a032
- Exit 0; owned child reaped.

## 2026-11-30T07:20:08.939287+00:00 · natural_full_blind START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_full_blind.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/natural_blind.py
- cpu slot acquired.

## 2026-11-30T07:20:09.977495+00:00 · natural_full_blind SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_full_blind.a1/SEALED.json SHA-256 29add27733977d63785c9090fa41c9b01ac52977a85617df496c3affa71bce17
- Exit 0; owned child reaped.

## 2026-11-30T07:29:49.359965+00:00 · natural_full_score START

- results/local_runs/kb_cache_updates_20261129/jobs/natural_full_score.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/natural_full_score.py
- cpu slot acquired.

## 2026-11-30T07:29:50.173828+00:00 · natural_full_score SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/natural_full_score.a1/SEALED.json SHA-256 c18b944d099d72e28653f9a544fa95e4ae753c271d9c88d30859e759891fb33a
- Exit 0; owned child reaped.

## 2026-11-30T07:32:37.361090+00:00 · Developer decision memo — retire partial-observation plus cached-reply method

- results/local_runs/kb_cache_updates_20261129/analysis/gates/field_developer_stop.json SHA-256 e2342b5695bc078e08979e8007567cc882a60711ea195e21deaa7d76f2ac33c4
- Eight genuine user questions, common current sources, two masked graders. The added intervention failed to win a full request over plain fresh documentation. The required publication G1 was not opened or regraded.
- Next substantive question: can automatic repair preserve the grouping key and the original sampled rows while resolving the actual invalid API call in a real published support request? Check the ordinary versioned-execution baseline before any larger study.

## 2026-11-30T07:36:57.717712+00:00 · Verified full-request candidate rejection

- results/local_runs/kb_cache_updates_20261129/analysis/gates/field_developer_stop.json SHA-256 e2342b5695bc078e08979e8007567cc882a60711ea195e21deaa7d76f2ac33c4
- experiments/kb_cache_updates/METHOD_DECISION.md SHA-256 07096d1ea30b2ffbc406f53d55efad3d2161f57f9fedb554a00d7d3e6b312828
- results/local_runs/kb_cache_updates_20261129/analysis/decisions/natural_full_stop/claims.json SHA-256 6e40761e311705edaa27772aacb76cfb1adf80a0c7947965050e4222bf6c3af3

## 2026-11-30T07:42:09.026779+00:00 · One bounded ordinary error-feedback comparison on an established real failure

- results/local_runs/kb_cache_updates_20261129/protocol/simple_feedback_case.json SHA-256 ff52490e937189a91dfc6d4e4f1f25392b1af6869dad4766bd259b5102216191
- No new learning scheme or cross-corpus expansion. The original release-specific failure is materially observable; an ordinary method solving it would count in favor of that method.

## 2026-11-30T07:42:09.173386+00:00 · one_real_failure START

- results/local_runs/kb_cache_updates_20261129/jobs/one_real_failure.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/one_real_failure.py
- gpu slot acquired.

## 2026-11-30T07:42:28.895643+00:00 · one_real_failure SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/one_real_failure.a1/SEALED.json SHA-256 52bffb3405f1a1b81f5d295b6bc2b686b9ac55b51d27cfca6b3b4959394afde5
- Exit 0; owned child reaped.

## 2026-11-30T07:59:52.880440+00:00 · Freeze one historical human answer as a go/no-go incumbent check

- results/local_runs/kb_cache_updates_20261129/protocol/real_revision_incumbent.json SHA-256 70b2f052cd86b8074dd3cee7915268310e26999bdc5f7801dc28bac65be07064
- A human editor really updated a scoped subclaim; only ordinary methods will be measured and no research novelty will be asserted from this case.

## 2026-11-30T07:59:53.005017+00:00 · real_revision_sources START

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_sources.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/historical_answer_check.py fetch
- io slot acquired.

## 2026-11-30T07:59:58.544243+00:00 · real_revision_sources SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_sources.a1/SEALED.json SHA-256 2bd6f80277101751b14b8c70625e4bdfad4995307e6e2eb740dbbf41607f7847
- Exit 0; owned child reaped.

## 2026-11-30T08:09:27.165069+00:00 · real_revision_incumbent START

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_incumbent.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/historical_answer_check.py run
- gpu slot acquired.

## 2026-11-30T08:09:29.482227+00:00 · Direct operator evidence establishes the problem but not the need for a new method

- results/local_runs/kb_cache_updates_20261129/analysis/prioritization/operator_evidence.json SHA-256 6c5e67b7d09864faa89a5f84a171061ba398b41bfec899a56cbb60488791fd2f
- The public project requested clearing the whole query cache on insert/deletion. The incremental research question must beat this correct fallback at a consequential operating cost under actual workload; an old answer by itself cannot establish that.

## 2026-11-30T08:09:40.431580+00:00 · real_revision_incumbent SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_incumbent.a1/SEALED.json SHA-256 6b95c114ec3b50c2cef070c4ab72a246ea6ea34cb58e54406c8832757b3d36a9
- Exit 0; owned child reaped.

## 2026-11-30T08:16:30.897541+00:00 · One standard minimal-edit incumbent on a verified historical correction

- results/local_runs/kb_cache_updates_20261129/protocol/ordinary_minimal_edit.json SHA-256 f7969c0816be44b72834b9de0b48366cb907f1730d6485fc26648a7ecf685c81
- A scalar fresh-answer error on a known case is not evidence that a new ICML algorithm is needed. Test this stronger plain alternative first.

## 2026-11-30T08:16:31.044231+00:00 · real_revision_ordinary_edit START

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_ordinary_edit.a1
- /Users/misaya.yanghejazfs.com.au/paper_project/ICML_2027/results/local_runs/ancestry-budget-20261125/mlx_env/bin/python -B experiments/kb_cache_updates/src/ordinary_edit.py
- gpu slot acquired.

## 2026-11-30T08:16:41.082561+00:00 · real_revision_ordinary_edit SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_ordinary_edit.a1/SEALED.json SHA-256 3c8f3c16cc3ea31cbf7aefb767b1b3ca56655a720e858ec075331c7d365a4c0b
- Exit 0; owned child reaped.

## 2026-11-30T08:24:37.316169+00:00 · real_revision_scoped_control START

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_scoped_control.a1
- /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/kb_cache_updates/src/scoped_limit_control.py
- cpu slot acquired.

## 2026-11-30T08:24:37.372008+00:00 · real_revision_scoped_control SEALED

- results/local_runs/kb_cache_updates_20261129/jobs/real_revision_scoped_control.a1/SEALED.json SHA-256 270d9a92e3325b857128e754dcb07a4ff953d0df45a22b5d5e9c1e0b2fa8428e
- Exit 0; owned child reaped.
