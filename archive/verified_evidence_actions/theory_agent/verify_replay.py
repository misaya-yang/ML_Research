"""Recompute the locked predictions in a separate directory and compare content hashes."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

import numpy
import sklearn

from guardian_panel import ROOT, CACHE


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    source_record=json.loads((ROOT/'guardian_prediction_receipt.json').read_bytes())
    source_hash=source_record['prediction_sha256']
    if sha256(ROOT/'guardian_predictions.jsonl')!=source_hash:
        raise ValueError('Locked predictions differ from the original receipt')
    if sha256(ROOT/'guardian_wordplay.py')!=source_record['code_sha256']:
        raise ValueError('Predictor differs from the original receipt')
    with tempfile.TemporaryDirectory(prefix='guardian_replay_') as work:
        work=Path(work)
        for name in ['guardian_panel.py','guardian_wordplay.py']:
            shutil.copyfile(ROOT/name,work/name)
        link_root=work/'_scratch_inputs'
        link_root.mkdir()
        resources=json.loads((ROOT/'guardian_resource_receipt.json').read_bytes())
        needed=set(resources)|{'guardian_blind.jsonl','init_query.json'}
        for name in needed:
            (link_root/name).symlink_to((CACHE/name).resolve())
        env=os.environ.copy()
        env.update(PYTHONHASHSEED='0',OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2')
        subprocess.run([sys.executable,str(work/'guardian_wordplay.py')],cwd=work,env=env,check=True)
        output_hash=sha256(work/'guardian_predictions.jsonl')
        receipt={'locked_sha256':source_hash,'replay_sha256':output_hash,'equal':output_hash==source_hash,'python':platform.python_version(),'numpy':numpy.__version__,'sklearn':sklearn.__version__,'machine':platform.machine(),'train_and_predict_seconds':json.loads((work/'guardian_prediction_receipt.json').read_bytes())['elapsed_seconds']}
        if not receipt['equal']:
            raise ValueError(f'Deterministic replay mismatch {receipt}')
        (ROOT/'guardian_replay_check.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps(receipt))


if __name__=='__main__':
    verify()
