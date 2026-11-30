# 独立榜单逐对排名翻转预报

## 2026-11-30T01:30:04.126797+00:00 · 验证范围与本机预算冻结

- experiments/prospective_rank_reversal/SCOPE.json SHA-256 2bb3ae74bac9f191d6db17ca184e245802af94f50e4be225488a0cf1b90e4d9b
- 选用独立发布的 LiveBench，先检查结构、来源和题目覆盖。

## 2026-11-30T01:30:46.053214+00:00 · metadata · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/metadata.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/source.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:38:58.832838+00:00 · 档案结构选取

- 当前 main 的公开评分索引只含三个类别；历史单一官方提交覆盖六类。按覆盖结构选用后者。中止本轮自己启动的 main 题库下载，保留回执。
- 新的选择在外测成绩开启之前，仅依据元数据。

## 2026-11-30T01:38:59.001860+00:00 · metadata · FAILED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/metadata.a1/FAILED.json SHA-256 517ab897132de41a031c33327e6c0ca5068da36c5cd90b6280a2e1e82291a061
- Exit 130; wall seconds 492.948; owned child reaped.

## 2026-11-30T01:43:35.478351+00:00 · 逐对预报和止损线冻结

- experiments/prospective_rank_reversal/PREREG_GATES.json SHA-256 020613ed28b85fae90b23eaba386b14c0388dd3005397797ea8b97d25569879d
- results/local_runs/prospective_rank_reversal_20261129/design/prereg_receipt.json SHA-256 9d667f7dee09f6202451b1e5f270a8d5ba5f854f8e83ea4e264f496e38cf20c1
- 只有已冻结预测和所有对照的 SHA 登记后才可读取 H。

## 2026-11-30T01:47:33.447194+00:00 · archive · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/archive.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/historical.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:48:09.624910+00:00 · archive · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/archive.a1/SEALED.json SHA-256 0d9fd47cbab0d53a86c5f9dc89a504a4430265bd206b3cb3e6e0c5bdb21a1d44
- Exit 0; wall seconds 36.178; owned child reaped.

## 2026-11-30T01:49:41.405517+00:00 · archive FROZEN

- results/local_runs/prospective_rank_reversal_20261129/design/archive_lock.json SHA-256 c4db9a77c2d0f2b62bc8ec892fffb16b5580682c47dfc3478940c7fc274da5e6
- results/local_runs/prospective_rank_reversal_20261129/design/external_sources.json SHA-256 e857ba555674f3ad14364ec0fd6a7f451d319b8dbca177d0e3f7252156b865c2
- results/local_runs/prospective_rank_reversal_20261129/design/questions.json SHA-256 e2b18c6b9fcc8a2ee49bbd6a47a88a04c9247a5830bfd2fa0d7a906a7dd620a6
- results/local_runs/prospective_rank_reversal_20261129/design/source_provenance.json SHA-256 c6a430f6b5c562607cb9987839878a1ed79957bfe8bfedf2231a93e9ca515cd1

## 2026-11-30T01:49:41.480574+00:00 · cohort · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/cohort.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/cohort.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:49:43.132349+00:00 · cohort · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/cohort.a1/SEALED.json SHA-256 8d1c7d228a17bc4ab658204314944e35c09ec60a77706fbb0e9215e851817d0b
- Exit 0; wall seconds 1.652; owned child reaped.

## 2026-11-30T01:50:20.990553+00:00 · cohort FROZEN

- results/local_runs/prospective_rank_reversal_20261129/design/cohort_lock.json SHA-256 3634c4995b09f24f16409d9387a41a66843a511959ca41d3f360132adc7ca160
- results/local_runs/prospective_rank_reversal_20261129/design/cohort.json SHA-256 004e1b2fb3fbdb602ba5ae55186fc4d3da343c5b616fac262f0d2e7f2a9bf9c9
- results/local_runs/prospective_rank_reversal_20261129/design/archive_lock.json SHA-256 c4db9a77c2d0f2b62bc8ec892fffb16b5580682c47dfc3478940c7fc274da5e6

## 2026-11-30T01:52:25.350420+00:00 · code FROZEN

- results/local_runs/prospective_rank_reversal_20261129/design/code_lock.json SHA-256 397c369ea5b0b4e5a6af454c3d94a6df6d9b4e1b23600a2846226c3aea6cbffe
- experiments/prospective_rank_reversal/src/study.py SHA-256 ee2f8d01c9dd18c795339e2c26b812e4c8f294b6bc2720dfabec55ee9d3dc15d
- experiments/prospective_rank_reversal/src/historical.py SHA-256 2de6ec09be65dcb1db143a281758b8ee0d403d5b124a5c54f64cc1a28bb570b0
- experiments/prospective_rank_reversal/src/cohort.py SHA-256 7fea78f9b20fafe740dfc4918ee8bbb1f1606f1bb030cd867f382a1422e8b903
- experiments/prospective_rank_reversal/src/source.py SHA-256 9cea71394c86d09cf0b79c67a8c88faa63b50f01b734a0be226455985fb5b5bd
- experiments/prospective_rank_reversal/src/forecast.py SHA-256 189a4b3365dcc1b1e4341c04890da534a1ec7b6bfe82f8614d581daccfa0228b
- experiments/prospective_rank_reversal/src/roles.py SHA-256 2b68f526e874d80c8f6281ae39a31739d38edf69c1ee7749ccf2f7d4ccad583d
- experiments/prospective_rank_reversal/src/pipeline.py SHA-256 6a111f1dc64410e38a99a6f30e7922d81c35f80284e8b31e4f0950c9057bc6f0
- experiments/prospective_rank_reversal/src/release.py SHA-256 6e5e14ebc40eb6f6abbf153f2f1ff3d7674c3ab9f423481f1985578551cbe07c
- experiments/prospective_rank_reversal/src/job.py SHA-256 5f4bd6e6413d45ce6cd2bafc07de890528c32b3aaed676164f19a158505a8ee9
- experiments/prospective_rank_reversal/src/resample.py SHA-256 522d17fe0d5ea0c3db3917db4429a6e12b29ffd7de8b471957da7b08d7ee05a7
- results/local_runs/prospective_rank_reversal_20261129/audit/code_review_final.json SHA-256 cff94ef033e62d6277dac2b9314a619d34fbd9041b977e628679fac7878f9fde

## 2026-11-30T01:52:25.426646+00:00 · g0 · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/g0.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/pipeline.py g0
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:52:25.893126+00:00 · g0 · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/g0.a1/SEALED.json SHA-256 ecd4d6c69f11549a66f64eae62e68169a24cf3bb0b26dbb89b83b65eb4019cf6
- Exit 0; wall seconds 0.466; owned child reaped.

## 2026-11-30T01:52:45.208644+00:00 · G0 PASS

- results/local_runs/prospective_rank_reversal_20261129/design/G0.json SHA-256 ece3f005a897082abfc562b895bb491b03c12ebf55677009eb789f3fed9f24cb

## 2026-11-30T01:52:57.130504+00:00 · predict · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/predict.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/pipeline.py predict
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:52:57.700234+00:00 · predict · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/predict.a1/SEALED.json SHA-256 0aff570778d7e57690ff23732aed4bb788df8fc6ae7327215cdb96dff65f5f13
- Exit 0; wall seconds 0.569; owned child reaped.

## 2026-11-30T01:53:28.893520+00:00 · G0 逐数登记

- results/local_runs/prospective_rank_reversal_20261129/design/G0_claims.json SHA-256 f396b56c31ab55d47fe063eadd0c05a24d2344d52f0b25cb36bfc86986b15491

## 2026-11-30T01:53:44.832812+00:00 · predictions FROZEN

- results/local_runs/prospective_rank_reversal_20261129/design/predictions_lock.json SHA-256 9702deb7425b5fd9f97c82edeef3ea1801fea68e63cb80ac011084d268504b7c
- results/local_runs/prospective_rank_reversal_20261129/discovery/predictions_frozen.json SHA-256 4038c90c5bcee1b7efbd3ea8ca7e056c88becb3eeeba48ffb7de5bc0a728698b
- results/local_runs/prospective_rank_reversal_20261129/discovery/shortlist.csv SHA-256 78610a8bdec05f0d35f7aa7ac68b30af162cae1132909ab0da0bb239b696ba88
- results/local_runs/prospective_rank_reversal_20261129/discovery/all_forecasts.csv SHA-256 62b7dfb8f3ae21e9a4ec7e9a5bf34efee868fe56d1e1bc456b503ccc2bc5449b
- results/local_runs/prospective_rank_reversal_20261129/design/code_lock.json SHA-256 397c369ea5b0b4e5a6af454c3d94a6df6d9b4e1b23600a2846226c3aea6cbffe

## 2026-11-30T01:54:11.803196+00:00 · evaluate · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/evaluate.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/pipeline.py evaluate
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:54:12.373765+00:00 · evaluate · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/evaluate.a1/SEALED.json SHA-256 0f859861ac8e9564dfe84627fdc19c87fe4db8c6e630ec87a40c712cee608de5
- Exit 0; wall seconds 0.571; owned child reaped.

## 2026-11-30T01:55:52.477718+00:00 · descriptions · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/descriptions.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/prospective_rank_reversal/src/summarize_errors.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:55:52.526662+00:00 · descriptions · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/descriptions.a1/SEALED.json SHA-256 f02e6946da963f7e6a062901fa891242b6545e596ba1af868c90f2064d78dd44
- Exit 0; wall seconds 0.049; owned child reaped.

## 2026-11-30T01:56:09.714107+00:00 · audit · START

- Run results/local_runs/prospective_rank_reversal_20261129/jobs/audit.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/prospective_rank_reversal_20261129/audit/independent.py --evidence-sha e8de98938457283fdfaeb999f6716af6d20004aeeca515b14a634a9376ccfbdf --predictions-sha 4038c90c5bcee1b7efbd3ea8ca7e056c88becb3eeeba48ffb7de5bc0a728698b
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T01:56:10.667422+00:00 · audit · SEALED

- Receipt results/local_runs/prospective_rank_reversal_20261129/jobs/audit.a1/SEALED.json SHA-256 d0719a5e26c021296a5a7250ee9ac5cb402bde8e3f0c1efbfd07078ecbce050d
- Exit 0; wall seconds 0.953; owned child reaped.

## 2026-11-30T01:56:46.526583+00:00 · G1 KILL_G1

- results/local_runs/prospective_rank_reversal_20261129/evaluation/results.json SHA-256 e8de98938457283fdfaeb999f6716af6d20004aeeca515b14a634a9376ccfbdf
- results/local_runs/prospective_rank_reversal_20261129/audit/G1.json SHA-256 3f46cdc9df7f6ae1dc3974268bd32f0d3b33b267551e7052b417560e04809f2a

## 2026-11-30T01:59:03.341144+00:00 · FINAL 逐数登记

- results/local_runs/prospective_rank_reversal_20261129/design/FINAL_claims.json SHA-256 395429f760c0362a24b78bfe79ad2d168ecda3b24041ded718329970840e42c5

## 2026-11-30T02:00:38.688505+00:00 · 终稿用语澄清

- 预注册与名单存放在本地台账，首次汇报的完整文字保存于 results/local_runs/prospective_rank_reversal_20261129/evaluation/report_preflight_bd9ea63919d0.md。科学规程和判决文件沿用冻结原件。

## 2026-11-30T02:00:38.745256+00:00 · DELIVERY 逐数登记

- results/local_runs/prospective_rank_reversal_20261129/design/DELIVERY_claims.json SHA-256 a0d83a8dc0fd5266f274ab8b5f2dfbec2db7ad39a83118c779871dc0050a7739

## 2026-11-30T02:01:52.961722+00:00 · 终结 · 逐对预报规则 KILL_G1

- 预报、揭盲、独立审计和正文段落均已完成。止损对象是这份逐对预报规则。
- experiments/prospective_rank_reversal/RESEARCH_PLAN.md SHA-256 1df9f5f94fb1a7f7e7188f7291daeee552bd7ce3ef2c1ed41efffd29fb5b0594
- experiments/prospective_rank_reversal/PREREG_GATES.json SHA-256 020613ed28b85fae90b23eaba386b14c0388dd3005397797ea8b97d25569879d
- experiments/prospective_rank_reversal/FINAL_REPORT.md SHA-256 02485b85ed5cb0401b819e2f0c3cb19ada5afd8958b0dea8e96fc9d60caf092c
- experiments/prospective_rank_reversal/KILL_REPORT.md SHA-256 f7e0369684f1e1e4242db1621f5de671f04282cfb8b1ba765918cb57b2580643
- experiments/prospective_rank_reversal/PAPER_SECTION.md SHA-256 5f6f93a6b05fd5dbe9327b3a621615ee886d8fd05b56794cfa73e1ef56ab3418
- experiments/prospective_rank_reversal/claims.json SHA-256 a0d83a8dc0fd5266f274ab8b5f2dfbec2db7ad39a83118c779871dc0050a7739
- experiments/prospective_rank_reversal/PROTOCOL_DEVIATIONS.md SHA-256 b115110d6443557dd9ce1abc7f598181c10190e6a4a09a0b77f30cb3f0d0d952
- experiments/prospective_rank_reversal/status/G0.md SHA-256 12b385dd52c7f4c5dd4db960c24c4dc1c89149aaa7b3329e8f746d13c176d379
- experiments/prospective_rank_reversal/status/G1.md SHA-256 291f7a49e0f93dee2c281b0ba9837330329157c593774f623d3726fbe28eba4c
- experiments/prospective_rank_reversal/src/check_done.py SHA-256 0671cea156f8fbc85f3c8136ece36b98811bef87c1065ca8896df2ec88ec5b7a
- experiments/prospective_rank_reversal/src/report.py SHA-256 6d71c40b84b596e055043ba80e7ba3fe384d223dd184b1b6aeb9702527697aea
- experiments/prospective_rank_reversal/PACKAGE_VERIFICATION.json SHA-256 c589b84178b24c06bb99cf5596efc08d999e3ff2bce9e2589bb8c40c16e5959d
- results/local_runs/prospective_rank_reversal_20261129/audit/G1.json SHA-256 3f46cdc9df7f6ae1dc3974268bd32f0d3b33b267551e7052b417560e04809f2a
- results/local_runs/prospective_rank_reversal_20261129/design/DELIVERY_claims.json SHA-256 a0d83a8dc0fd5266f274ab8b5f2dfbec2db7ad39a83118c779871dc0050a7739
- results/local_runs/prospective_rank_reversal_20261129/discovery/shortlist.csv SHA-256 78610a8bdec05f0d35f7aa7ac68b30af162cae1132909ab0da0bb239b696ba88
- results/local_runs/prospective_rank_reversal_20261129/evaluation/pair_outcomes.csv SHA-256 a7af055f2d26829a7dcd29368d649509638df8443876178d73fe85329e635993
- results/local_runs/prospective_rank_reversal_20261129/evaluation/diagnosis.json SHA-256 ab34ce5b1c09d396461edab2a796913efd1c284787e634d3e267758586eb9205
