# 实验台账

## 2026-11-28T12:52:05.187209+00:00 · 选题和预注册冻结

首选 D。候选评分与原始文献在 RESEARCH_QUESTION_PROPOSAL.md。选择记录 SHA-256 b0bda0a95eb63d0c5943bf328daf8e49f671466e8072f52c9ba9282109f84871。

PREREG_GATES.json SHA-256 9ce7b9dddf34eea5d8ed06ea2b4dcb839d82a27dde6ee8aafba205db33bae51b。STATE.json 登记六小时总墙钟、累计作业预算及本地硬件上限。已下载或查询的输入仅用于不含新结果的结构预检。G0/G1 尚未运行。历史目录保持只读。

## 2026-11-28T13:04:01.945510+00:00 · design · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/design.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/ingest.py design
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:07:04.067659+00:00 · code · FROZEN

- results/local_runs/independent_directions_20261128/witness_transfer/design/CODE_LOCK.json SHA-256 a00907094c7eaa5ce29f0ed624fd5ad4c553ff7d71b6278efcdec53c2433414f
- Underlying files and their digests appear in this lock receipt.

## 2026-11-28T13:07:26.928533+00:00 · design · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/design.a1/SEALED.json SHA-256 bc840fcced439021804d0464405d803cfa43804a24a1b71022f6a94accbca26f
- Exit 0; wall seconds 204.983; owned child reaped.

## 2026-11-28T13:08:03.929395+00:00 · inputs · FROZEN

- results/local_runs/independent_directions_20261128/witness_transfer/design/INPUT_LOCK.json SHA-256 5d051ba3d439b859363f7e8d890849f264a5f521126fc6aa5daeff8882551485
- Underlying files and their digests appear in this lock receipt.

## 2026-11-28T13:08:04.005459+00:00 · roles · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/roles.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/ingest.py roles
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:08:08.646202+00:00 · roles · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/roles.a1/SEALED.json SHA-256 d2cb7c31dbe55ed936ef5e61f2f8f2abf58461a52e55cde59b539783addb2a06
- Exit 0; wall seconds 4.641; owned child reaped.

## 2026-11-28T13:08:33.255549+00:00 · roles · FROZEN

- results/local_runs/independent_directions_20261128/witness_transfer/design/ROLE_LOCK.json SHA-256 2131e2f4504f522f872f284ab94cdc392e055bae04bace5d726d3883d53fc973
- Underlying files and their digests appear in this lock receipt.

## 2026-11-28T13:08:33.328320+00:00 · g0 · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/g0.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/pipeline.py g0
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:08:34.502506+00:00 · g0 · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/g0.a1/SEALED.json SHA-256 0fc1ba0a942a30e4afe4aa3e088b9f8c9c4cb2362a72da7627fa139ed94af1e0
- Exit 0; wall seconds 1.174; owned child reaped.

## 2026-11-28T13:08:49.148743+00:00 · G0 · PASS

- results/local_runs/independent_directions_20261128/witness_transfer/analysis/G0.json SHA-256 575c85b650722d10a5554b6d2b494fdaac51895579e7300a8216f523b1dc48ea
- Original raw probes and prespecified positive and negative controls checked.
- Action: freeze development witnesses

## 2026-11-28T13:08:54.218920+00:00 · fit · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/fit.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/pipeline.py fit
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:08:55.040017+00:00 · fit · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/fit.a1/SEALED.json SHA-256 a7438706541f0207397a0798ab035c573ea5fdf88177afb834d24436d204eee0
- Exit 0; wall seconds 0.821; owned child reaped.

## 2026-11-28T13:09:23.912368+00:00 · G0 报告已登记

- experiments/benchmark_witness_transfer/G0_REPORT.md SHA-256 936943890889f25cdb6975a762e0f62655c2bdf49d39caa6da2d407e22002544
- results/local_runs/independent_directions_20261128/witness_transfer/analysis/G0_claims.json SHA-256 2aa1d8047b60a3ce61ab187dea1c700b5b3d6e1f8440118cec5cf44551d063d3

## 2026-11-28T13:09:35.944792+00:00 · witness · FROZEN

- results/local_runs/independent_directions_20261128/witness_transfer/design/WITNESS_LOCK.json SHA-256 edb34597d0df56f27a964f58bd4ce41caf908bccfd5b6e6b802d4fa1f3a51389
- Underlying files and their digests appear in this lock receipt.

## 2026-11-28T13:09:36.012289+00:00 · holdout · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/holdout.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/pipeline.py holdout
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:09:36.525978+00:00 · holdout · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/holdout.a1/SEALED.json SHA-256 45a2288800ec092711590cdcb1b729d3967bf8c76dc5f0fb94869ba47e8ffcb0
- Exit 0; wall seconds 0.514; owned child reaped.

## 2026-11-28T13:09:49.380654+00:00 · holdout · FROZEN

- results/local_runs/independent_directions_20261128/witness_transfer/design/HOLDOUT_LOCK.json SHA-256 832d99d3161cc5b580147697a99244a79f93e6417ae89facd804fdecb9a90dc8
- Underlying files and their digests appear in this lock receipt.

## 2026-11-28T13:09:49.484898+00:00 · census · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/census.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/pipeline.py census
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:09:50.042046+00:00 · census · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/census.a1/SEALED.json SHA-256 de6b404b0bc5e2a02122e3258a916ff32800f32c498dec9cb1d04031db4d28cd
- Exit 0; wall seconds 0.557; owned child reaped.

## 2026-11-28T13:09:51.046479+00:00 · sensitivity · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/sensitivity.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/pipeline.py sensitivity
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:09:52.064156+00:00 · sensitivity · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/sensitivity.a1/SEALED.json SHA-256 eccf0d4f5748942d0aaf5eede41f2a8985bac268b1417a0afdc55861f35ff59a
- Exit 0; wall seconds 1.018; owned child reaped.

## 2026-11-28T13:09:52.619978+00:00 · g1 · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/g1.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/pipeline.py g1
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:09:53.079167+00:00 · g1 · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/g1.a1/SEALED.json SHA-256 3523cda9d7aba983e375cc9baf24e744cde807fe6bea4aa392b726769f2d025b
- Exit 0; wall seconds 0.459; owned child reaped.

## 2026-11-28T13:11:01.920253+00:00 · reportstats · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/reportstats.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/report_statistics.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:11:02.021136+00:00 · reportstats · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/reportstats.a1/SEALED.json SHA-256 86e4a014baa2dfa7e6e70297bcfad7716678bd54592d4e060887c292e589299c
- Exit 0; wall seconds 0.101; owned child reaped.

## 2026-11-28T13:16:38.322320+00:00 · audit · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/audit.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/independent_directions_20261128/witness_transfer/audit/run_audit.py --expected-sha 4a2025f58da0c5c7f452a5c1771fb5623b0466f39ec00a2ffbd8721b8781b2a7
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:16:39.324735+00:00 · audit · FAILED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/audit.a1/FAILED.json SHA-256 3e5af03df63e6ca52ba99c0b74c90f0f50ad4b2de636cc2c2cd0a8ab7cd96cf3
- Exit 1; wall seconds 1.003; owned child reaped.

## 2026-11-28T13:17:36.949777+00:00 · 独立复核首次读取中断

- 原始 prompt ZIP 使用带 _prompt 的文件名；审计脚本第一次用 score ZIP 的文件名查找。独立 G1 尚未签字。
- results/local_runs/independent_directions_20261128/witness_transfer/jobs/audit.a1/FAILED.json SHA-256 3e5af03df63e6ca52ba99c0b74c90f0f50ad4b2de636cc2c2cd0a8ab7cd96cf3
- 保留失败记录；使用相同来源、已登记的风险限额和原预注册判据再核验。

## 2026-11-28T13:19:54.168294+00:00 · audit · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/audit.a2
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/independent_directions_20261128/witness_transfer/audit/run_audit.py --expected-sha 4a2025f58da0c5c7f452a5c1771fb5623b0466f39ec00a2ffbd8721b8781b2a7
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:19:59.324248+00:00 · audit · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/audit.a2/SEALED.json SHA-256 43bd91e6a979c8ef4209aa26c2d0fe72efba4d56c78648712dc069a5b9011663
- Exit 0; wall seconds 5.156; owned child reaped.

## 2026-11-28T13:20:15.993639+00:00 · G1 · PASS

- results/local_runs/independent_directions_20261128/witness_transfer/analysis/G1_provisional.json SHA-256 4a2025f58da0c5c7f452a5c1771fb5623b0466f39ec00a2ffbd8721b8781b2a7
- Independent audit results/local_runs/independent_directions_20261128/witness_transfer/audit/G1.json SHA-256 71e68601c4d11acef5a2b2abe32ab08cdc3091d50cf0c0d03e291faec487f7be
- Action: publish the final study and paper outline

## 2026-11-28T13:20:16.060387+00:00 · figures · START

- Run results/local_runs/independent_directions_20261128/witness_transfer/jobs/figures.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/benchmark_witness_transfer/src/figures.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-28T13:20:16.459820+00:00 · figures · SEALED

- Receipt results/local_runs/independent_directions_20261128/witness_transfer/jobs/figures.a1/SEALED.json SHA-256 dc6b28b938467e6d3c2873084e14278d052bb5c940101cfa57b429ddb8772abf
- Exit 0; wall seconds 0.399; owned child reaped.

## 2026-11-28T13:20:38.490965+00:00 · G1 五行报告已登记

- experiments/benchmark_witness_transfer/status/G1.md SHA-256 cfc8a5a97806f2447f0ab5e415911dd70cee58af295a6fcdbb0076b2ae3037e2
- results/local_runs/independent_directions_20261128/witness_transfer/analysis/G1_claims.json SHA-256 29885f7e99f88ccc915e947e52c1736c05c795224c5974b5bb9eef7fce2c5e91

## 2026-11-28T13:22:24.572398+00:00 · 终稿排印校对

- 校正模型名称分组措辞，限定循环移位对照的解释，补入独立审计字段数及读取器修复。数值与实验文件沿用各阶段登记的原件。
- results/local_runs/independent_directions_20261128/witness_transfer/editorial/321cb2d59c62004a93ec1b7c8c702d27031b7754e7ab087649711a32a213fdd3/ 保存终检前的文本与数字索引。

## 2026-11-28T13:24:00.666994+00:00 · 终结 · G0 PASS、G1 PASS，独立同意并完成正文材料

- 证据为固定系统与任务的跨题分差、严格翻转及原始归档普查。已评估互评、袋外、循环移位等对照。可成文结论及适用范围见终稿。
- experiments/benchmark_witness_transfer/FINAL_REPORT.md SHA-256 f1d1777620f75a12d23d25feda4bb7ae0eb79c4a16661d5dbb7dfbf0c458fd98
- experiments/benchmark_witness_transfer/PAPER_SKELETON.md SHA-256 a5eb527b7b6f7d0dfde97d56bbf0472c4a5c2a7c115c80b288f4bf32aad6d1a6
- experiments/benchmark_witness_transfer/RESEARCH_QUESTION_PROPOSAL.md SHA-256 5dc9bbf2ea4d7e91da34d2c175b6ab7b5312a921e9d3f6cb86130801150b6b9a
- experiments/benchmark_witness_transfer/THEORY.md SHA-256 bb480c4352654604fed2620933e7f07296a0299d089489a531352104d6e878d9
- experiments/benchmark_witness_transfer/G0_REPORT.md SHA-256 936943890889f25cdb6975a762e0f62655c2bdf49d39caa6da2d407e22002544
- experiments/benchmark_witness_transfer/claims.json SHA-256 8a4d20b718784d4c8826f0a4b684934629d60ac5a08aa472dbed0dac036ffc22
- experiments/benchmark_witness_transfer/PROTOCOL_DEVIATIONS.md SHA-256 781d2874bab7185477a1b61687c2bf3b052d9eb43fa4b3827fbe746e867b7b04
- experiments/benchmark_witness_transfer/status/G0.md SHA-256 46fb4bb0640e885378a2ffdd9439ac2d313906083209fed310162d9ed81491f3
- experiments/benchmark_witness_transfer/status/G1.md SHA-256 cfc8a5a97806f2447f0ab5e415911dd70cee58af295a6fcdbb0076b2ae3037e2
- experiments/benchmark_witness_transfer/src/report.py SHA-256 ce12e46bda7310a9143e3aea3a7666fc2ee6e3cb606b5a4d54fda7b0d57ce1bc
- experiments/benchmark_witness_transfer/src/claims_tools.py SHA-256 b2b8c92b97a242cd75d49f4b3f5568c14a019cfb3945c848c986232e5e319e64
- experiments/benchmark_witness_transfer/src/verify_package.py SHA-256 2591ff73c88bae9fd521c04caf34f8d28579719b92215470d79b05dc708262fd
- results/local_runs/independent_directions_20261128/witness_transfer/audit/G1.json SHA-256 71e68601c4d11acef5a2b2abe32ab08cdc3091d50cf0c0d03e291faec487f7be
- experiments/benchmark_witness_transfer/PACKAGE_VERIFICATION.json SHA-256 d029a8b6f8959f748aebe54ca1e6199511ec7df10fcced9d4240a486fa763a7a
- results/local_runs/independent_directions_20261128/selection/proposal_pages/candidates.pdf SHA-256 c70f7a8d2f0666fb2fe605b2648af1fc6c333cf2744d7febc3363bca2ef6eb91
- results/local_runs/independent_directions_20261128/selection/proposal_pages/render_receipt.json SHA-256 fada63a77144fa2f269361ce677ff7e6c49ec5e13322228a3d09b5a2978d1589
- results/local_runs/independent_directions_20261128/witness_transfer/figures/manifest.json SHA-256 e73dc2f94275d9e96d2ab9bfa3555d6a3929232a3c8134778a874b67ae505036
- results/local_runs/independent_directions_20261128/witness_transfer/analysis/operations.json SHA-256 aaa72fe34f252065e5ea887760fb5a3af3ec23da53b18f5ba247e12c2eaf6cc7
- results/local_runs/independent_directions_20261128/witness_transfer/analysis/FINAL_claims.json SHA-256 8a4d20b718784d4c8826f0a4b684934629d60ac5a08aa472dbed0dac036ffc22
