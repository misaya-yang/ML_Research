# ARMD KG1 result (2026-11-27)
Verdict: INCONCLUSIVE (infrastructure failure, NOT a KILL and NOT a PASS).
Kernel COMPLETE after ~5 min. vLLM pip install broke torch inductor (ImportError batch_convert_cubins_to_obj), fell back to HF backend; generation workers exited rc=2 because /kaggle/working/run.py was missing. 0 rollouts -> |A|=0, 260 pairs all labelled shallow-dead artificially. Phases 1-3 never ran; G1-G4/K1-K4 not evaluated.
Fix: ship worker script alongside, don't pip-install vllm (or pin compatible), rerun.
Files: /workspace/icml_audit/armd_kg1/kaggle_out/
