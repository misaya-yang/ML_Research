"""Local regression tests; no Colab, GPU or model load."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from hashlib import sha256
from launch import artifact,complete,verify_zip
class TestPipeline(unittest.TestCase):
    def test_stage_requires_matching_bytes(self):
        with TemporaryDirectory() as d:
            p=Path(d); f=p/'one.json'; f.write_text('{}')
            self.assertFalse(complete(p,'phase'))
            artifact(p,'phase',[f])
            self.assertTrue(complete(p,'phase'))
            f.write_text('{"broken":true}')
            with self.assertRaises(ValueError):complete(p,'phase')
    def test_archive_readback_verifies_inner_hashes(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'r.zip'
            for expected in [True,False]:
                with ZipFile(path,'w') as z:
                    z.writestr('data.json','{}')
                    h=sha256(b'{}' if expected else b'bad').hexdigest()
                    z.writestr('manifest.json',json.dumps({'data.json':h}))
                if expected:verify_zip(path)
                else:
                    with self.assertRaises(ValueError):verify_zip(path)
if __name__=='__main__':unittest.main()
