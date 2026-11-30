# 排名翻转判定器 · 本地台账

## 2026-11-30T02:28:41.960355+00:00 · 研究协议冻结

- experiments/rank_reversal_decisions/PREREG_GATES.json SHA-256 e9ef68dbc19fc462a759572a0c34f5ddb9246d9d4b9cda1f60785d711ab0accd
- 旧 H 不进入开发或容量计算；自然后续波次目前只访问了标识、原题和发布时间。

## 2026-11-30T02:31:31.221073+00:00 · capacity · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/capacity.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/capacity.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:31:37.737398+00:00 · capacity · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/capacity.a1/SEALED.json SHA-256 76bc8eb97f7e6fbb15da232f9cbbcd9fccc6566a233034445270479821443f8d
- Exit 0; wall seconds 6.516; owned child reaped.

## 2026-11-30T02:33:11.795405+00:00 · wavedesign · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/wavedesign.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/wave_data.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:33:13.547293+00:00 · wavedesign · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/wavedesign.a1/SEALED.json SHA-256 4713a7a2a39b6d7ad73d7177882a04c787de3b272e3c18e09c3672c9dae0bc56
- Exit 0; wall seconds 1.752; owned child reaped.

## 2026-11-30T02:37:34.895210+00:00 · code FROZEN

- results/local_runs/rank_reversal_decisions_20261129/design/code_lock.json SHA-256 94a6d6a6db418ac98011aeb353715e38036432a596c41496ede6378edd5b269e
- experiments/rank_reversal_decisions/src/study.py SHA-256 0e24f4160fcdccad5327a7fdfd118fec4d47d75c3c718bc19004f1f311b5b547
- experiments/rank_reversal_decisions/src/job.py SHA-256 5f4bd6e6413d45ce6cd2bafc07de890528c32b3aaed676164f19a158505a8ee9
- experiments/rank_reversal_decisions/src/capacity.py SHA-256 06469cb790e1f4fb4052a8fee929d6537f264e427fc36e62b64b25acc36b31a8
- experiments/rank_reversal_decisions/src/decision.py SHA-256 d54b671e460eb9620cc6c28d8f2b6fb4e520b34f4cfbdc7a349dfd294ff5656b
- experiments/rank_reversal_decisions/src/certificate.py SHA-256 27bdc544dcbc4b943ccbd0699fff0c071e6f4a325d910fbc5257638fc3bfc251
- experiments/rank_reversal_decisions/src/wave_data.py SHA-256 293711f1a5e7d868ed40cb1528b65c2ba8b419c91508950144875f18c19d99cd
- experiments/rank_reversal_decisions/src/wavejudge.py SHA-256 7376b2a385d439aac02a1770a1006489f7d6e0f8fecc9940ff5edb0f736feb30
- experiments/rank_reversal_decisions/src/main_wave.py SHA-256 53393da6278de35502d9abdba0154008ca0902271158da17aa0d574cc4c5d2d9
- experiments/rank_reversal_decisions/src/seal.py SHA-256 3613b0c0c161223fe3653d5476ce4005166c8b71fd57ad382f28576a28ea4c6c
- results/local_runs/rank_reversal_decisions_20261129/audit/code_review.json SHA-256 b39a7edd58a86fd26d0d4f9625af9d6277fd62ed458a56332b5f7674fce56894
- experiments/prospective_rank_reversal/src/forecast.py SHA-256 189a4b3365dcc1b1e4341c04890da534a1ec7b6bfe82f8614d581daccfa0228b
- results/local_runs/rank_reversal_decisions_20261129/wave/discovery_quality.json SHA-256 d9a15238d44adb5c2c535df8db4ca5b676c4bea358607a44e34e14d2d33a25f5
- results/local_runs/rank_reversal_decisions_20261129/design/wave_source.json SHA-256 a75fb45e2ae8a9376064355714aca1a8ab3d3c7029a05a099228ecf5a6c3df4a

## 2026-11-30T02:37:34.897172+00:00 · G0 PASS

- results/local_runs/rank_reversal_decisions_20261129/design/code_lock.json SHA-256 94a6d6a6db418ac98011aeb353715e38036432a596c41496ede6378edd5b269e
- Time-separated item identities and historical source grade coverage verified; paired model and certificate code reviewed.

## 2026-11-30T02:37:34.964193+00:00 · wavefit · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/wavefit.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/main_wave.py fit
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:37:35.321916+00:00 · wavefit · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/wavefit.a1/SEALED.json SHA-256 e712bf717fa6c6698ca0026cbd0c83f2497ed008104d0d120ee3de20171cb7a8
- Exit 0; wall seconds 0.358; owned child reaped.

## 2026-11-30T02:37:55.344664+00:00 · forecasts FROZEN

- results/local_runs/rank_reversal_decisions_20261129/wave/FORECAST_LOCK.json SHA-256 29a638093b163e33c57825147acdbd6526113a4b4561e5dba6a7e6b27d30be01
- results/local_runs/rank_reversal_decisions_20261129/wave/design.json SHA-256 f08102b5f282885b3e341a88121edb070973c7f8a7024fe3ede18852f4230afb
- results/local_runs/rank_reversal_decisions_20261129/wave/A.npz SHA-256 052e75375ba58ef9b3ef2a45a6c9acb664b2be2f1473a7387bfe4f34b7be6b56
- results/local_runs/rank_reversal_decisions_20261129/wave/B.npz SHA-256 1b1f31a87c9e6a3eb6084765ab7902df0e4d929760ec4ffe0a8f87c87c33bcae
- results/local_runs/rank_reversal_decisions_20261129/wave/forecast.json SHA-256 5d1599e71ffee1dde3ec1fed9677756faad86ff7597fbdad3dd66d4ebe7fdae6
- results/local_runs/rank_reversal_decisions_20261129/wave/shortlist.csv SHA-256 d39a9604a4ac4f25421843627b2e718310ce4b06137d90f52bb0aa8784ff4893
- results/local_runs/rank_reversal_decisions_20261129/wave/order.json SHA-256 ef23bfc8243b4655e1317a1d5788446c5033298b4a993eb4ca83cafa717ab0d5
- results/local_runs/rank_reversal_decisions_20261129/design/code_lock.json SHA-256 94a6d6a6db418ac98011aeb353715e38036432a596c41496ede6378edd5b269e

## 2026-11-30T02:38:45.502949+00:00 · 揭盲前预算判读

- results/local_runs/rank_reversal_decisions_20261129/wave/before_reveal.json SHA-256 75e2f3a97b156e6d4655d7c9b7bee68c0d2396c3309b668a96d9bf19c3fb243f
- 按原精确率门槛计算模型隐含的预计命中和可出单数，主门仍评价全17条。

## 2026-11-30T02:39:04.550932+00:00 · wavejudge · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/wavejudge.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/wavejudge.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:39:04.850636+00:00 · wavejudge · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/wavejudge.a1/SEALED.json SHA-256 5220ef4a501e584d5a2e81abd218cc9016c2fb9ccc41ac10eb7757f69382ef0b
- Exit 0; wall seconds 0.300; owned child reaped.

## 2026-11-30T02:39:18.334603+00:00 · waveeval · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/waveeval.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/main_wave.py evaluate
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:39:18.527350+00:00 · waveeval · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/waveeval.a1/SEALED.json SHA-256 e0026f11542803a813a8651479ec0aa5231eb8f79dd4e3dab8c7aa722f8c5358
- Exit 0; wall seconds 0.193; owned child reaped.

## 2026-11-30T02:41:55.718613+00:00 · audit · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/audit.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/rank_reversal_decisions_20261129/audit/independent.py --evidence-sha 28322545228dde8d7af61fc3aa139d4dd7dd348f1b134d0f07cd4beda641c288 --predictions-sha 5d1599e71ffee1dde3ec1fed9677756faad86ff7597fbdad3dd66d4ebe7fdae6
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:42:10.496895+00:00 · audit · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/audit.a1/SEALED.json SHA-256 b1acf3c91a841671de0319068bc9d5a2084656e8e5079ad2ec5dd6b45abca09e
- Exit 0; wall seconds 14.778; owned child reaped.

## 2026-11-30T02:43:47.639980+00:00 · G1 NOT_ESTABLISHED

- results/local_runs/rank_reversal_decisions_20261129/wave/results.json SHA-256 28322545228dde8d7af61fc3aa139d4dd7dd348f1b134d0f07cd4beda641c288
- results/local_runs/rank_reversal_decisions_20261129/audit/G1.json SHA-256 ce462eb06b16b11953bfb00265c4a2ccbb8296820a03b71f7afe8c6ab1ddbad5
- 预报功效和相对于对照的优势均未成立。逐题验证模式单独记账，不抵扣预报误报。

## 2026-11-30T02:45:26.752012+00:00 · readout · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/readout.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/readout.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:45:27.276208+00:00 · readout · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/readout.a1/SEALED.json SHA-256 4d085af5dc88c984adccbb6006429bfb28a3cf13a0d09bbef57ed944ff995f4b
- Exit 0; wall seconds 0.524; owned child reaped.

## 2026-11-30T02:47:43.999135+00:00 · 裁决成本的事后数学补充

- 不改变已签字的 G1。固定所有此前命中的预报，对真实完全评分求任意顺序最少需要核实的题数下界，并给独立的有理数子集证书。

## 2026-11-30T02:48:37.889626+00:00 · evidencecost · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/evidencecost.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/verify_evidence_cost.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:48:37.973598+00:00 · evidencecost · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/evidencecost.a1/SEALED.json SHA-256 5693403eb1465cb630d30f669e202c0778d6445887f9d04f7e7e1c2d294782d6
- Exit 0; wall seconds 0.084; owned child reaped.

## 2026-11-30T02:50:36.341494+00:00 · optimalpackets · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/optimalpackets.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B experiments/rank_reversal_decisions/src/optimal_packets.py
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:50:36.428581+00:00 · optimalpackets · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/optimalpackets.a1/SEALED.json SHA-256 4ac6b8c21a3cf1aee27492d0894893ef8ddba36a68f8a37fa83c96e2cedd1327
- Exit 0; wall seconds 0.087; owned child reaped.

## 2026-11-30T02:55:57.472450+00:00 · packetaudit · START

- Run results/local_runs/rank_reversal_decisions_20261129/jobs/packetaudit.a1
- Command /Users/misaya.yanghejazfs.com.au/miniconda3/envs/aidemo/bin/python -B results/local_runs/rank_reversal_decisions_20261129/audit/packet_check.py --packet-sha 01c3d92736c91a641a6170377b18ceb77094c41154383bcfc96be1af61c53184
- Kernel advisory lock acquired; CPU-only computation.

## 2026-11-30T02:55:57.558589+00:00 · packetaudit · SEALED

- Receipt results/local_runs/rank_reversal_decisions_20261129/jobs/packetaudit.a1/SEALED.json SHA-256 fb3334ea6251e4b5f04f8af6c473f30e145e87d72418483d6f1dd2ec0d3f1572
- Exit 0; wall seconds 0.086; owned child reaped.

## 2026-11-30T02:57:15.781180+00:00 · 终结 · 时间外推、工具与最小证据包均已核验

- 固定预算预报未建立方法优势。独立复核已确认模型风险提示先于真实新题揭盲，六个最小证据包均达到各自精确下界。
- experiments/rank_reversal_decisions/FINAL_REPORT.md SHA-256 6ecafe95e9ea80176f66452035ef70afc813e6a631b4aa5aed7a037f901102ef
- experiments/rank_reversal_decisions/THEORY.md SHA-256 fe6ab9841aa02b35ead40c7d249c7f4504c623ecc7ba96174e2e0a860f8f708b
- experiments/rank_reversal_decisions/PREREG_GATES.json SHA-256 e9ef68dbc19fc462a759572a0c34f5ddb9246d9d4b9cda1f60785d711ab0accd
- experiments/rank_reversal_decisions/PROTOCOL_DEVIATIONS.md SHA-256 0178cc69508242254839854a4e8b5dad6605e0c8d4f105dbf213b35f4cce2bf3
- experiments/rank_reversal_decisions/claims.json SHA-256 f92fe3a34297120747bee47949007103c5e170d092eb0207eb3d473b08c20127
- experiments/rank_reversal_decisions/status/G0.md SHA-256 cde2648e7dc2de789d371593e65e86a9f4389d836da8301811bab858acfa70ae
- experiments/rank_reversal_decisions/status/G1.md SHA-256 e50bbb53d682d4bdf2631ede7808ce46df3f0ab5973a9fa0c85ede4faba9446c
- experiments/rank_reversal_decisions/src/report.py SHA-256 a8d7c2a95fe1f603deb7b1f6602a0e0666500437750b4908e9ed0cc8f2c96818
- experiments/rank_reversal_decisions/src/decision.py SHA-256 d54b671e460eb9620cc6c28d8f2b6fb4e520b34f4cfbdc7a349dfd294ff5656b
- experiments/rank_reversal_decisions/src/operating_point.py SHA-256 cc6f01d349cf64be184972c8d6dab7a4397490856217946110cd0a56694df166
- experiments/rank_reversal_decisions/src/certificate.py SHA-256 27bdc544dcbc4b943ccbd0699fff0c071e6f4a325d910fbc5257638fc3bfc251
- experiments/rank_reversal_decisions/src/evidence_floor.py SHA-256 1eb5a3a5d47a0c48aaaa7b23bd1276d229b879ff4106431c6d839e354adae2e8
- experiments/rank_reversal_decisions/src/minimum_verification.py SHA-256 07998325c78582cf7d1783a7564a1103c32979300f8dde31ceaffb5b1368f4bb
- experiments/rank_reversal_decisions/src/check_done.py SHA-256 c88c1cbf28059953fc89d4e76e0c7f4135c788670240aac892404b148fb17564
- experiments/rank_reversal_decisions/PACKAGE_VERIFICATION.json SHA-256 ea0544a406b36b9117d41257ee51a4265b38b029874c1b706c66a98300e7f8af
- results/local_runs/rank_reversal_decisions_20261129/wave/before_reveal.json SHA-256 75e2f3a97b156e6d4655d7c9b7bee68c0d2396c3309b668a96d9bf19c3fb243f
- results/local_runs/rank_reversal_decisions_20261129/wave/forecast_input.json SHA-256 3e76051c7bcdcec907afcd1de289e2bbbea5759b81f480d4da2cd8d39594cf57
- results/local_runs/rank_reversal_decisions_20261129/wave/shortlist.csv SHA-256 d39a9604a4ac4f25421843627b2e718310ce4b06137d90f52bb0aa8784ff4893
- results/local_runs/rank_reversal_decisions_20261129/wave/outcomes.csv SHA-256 a9877ee11a146ca6d5c119c6107d5388c1de33da917c65b66b82ef57ba3512d5
- results/local_runs/rank_reversal_decisions_20261129/wave/decision_readout.json SHA-256 6dc1b40467aedbc0a9363f4258870cb995e71be7525db4ea349555881b2cd998
- results/local_runs/rank_reversal_decisions_20261129/wave/minimum_packets.json SHA-256 01c3d92736c91a641a6170377b18ceb77094c41154383bcfc96be1af61c53184
- results/local_runs/rank_reversal_decisions_20261129/wave/pair_verified.json SHA-256 dff6554a045fdce503b77a693521e388f310c77bedd7433be7f89fa95df75258
- results/local_runs/rank_reversal_decisions_20261129/audit/G1.json SHA-256 ce462eb06b16b11953bfb00265c4a2ccbb8296820a03b71f7afe8c6ab1ddbad5
- results/local_runs/rank_reversal_decisions_20261129/audit/packet_check.json SHA-256 8e33fc637793071d55753b2473d80d293d97f452de0d0f305afbf0517065c8ee
- results/local_runs/rank_reversal_decisions_20261129/capacity/planning_table.json SHA-256 de638f15033edc6a544b8d6d82e10d952eec4bded8aa5fb54aacb6eb4750094f
- results/local_runs/rank_reversal_decisions_20261129/design/application_check.json SHA-256 a1b9c0c455687e23bdab212a5ab2eea231ea4fc99ada57c9a6022d9697be6080
