"""Build compact feature/weight-only receipt from the original M4 run archives."""
from pathlib import Path
import json
import numpy as np
D=Path(__file__).resolve().parent
ROOT=D.parent.parent
BASE=ROOT/'results/local_runs/dense-spectra-20261126/particle_gate/multiscale/three_directions'
source=BASE/'hard_test2_decoupled_replay_20261127/analyze.py'
s=source.read_text()
ns={'__file__':str(source)}
exec(compile(s[:s.index("ar=['GH96'")],str(source),'exec'),ns)
P=ns['P']
baseline=[]
for k in range(8):
 for j in range(4):
  u=json.loads((P/f'results/test2_hard/k{k}_r{j:02d}_gh_late_B8.json').read_text())
  assert u['founder']==list(range(96))
  baseline.append((u['lab'],u['lw']))
np.savez_compressed(ROOT/'results/diffusion_audit/test2_feature_receipt.npz',
 preview=np.stack([x[0] for x in ns['Z']]), native=np.stack([x[1] for x in ns['Z']]),
 reference=ns['F'][8:32], gh_labels=np.array([x[0] for x in baseline],dtype=np.uint8).reshape(8,4,96),
 gh_logweights=np.array([x[1] for x in baseline]).reshape(8,4,96),
 heldout_rms=np.array([ns['ns']['err'],ns['ns']['null']]))
