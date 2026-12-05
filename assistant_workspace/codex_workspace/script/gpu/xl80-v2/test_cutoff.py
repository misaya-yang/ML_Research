from collections import deque
import importlib.util
from pathlib import Path
import sys,types
patch=types.ModuleType('patch_wall');patch.bindings=None;patch.seed=lambda *x:27
sys.modules['patch_wall']=patch
runtime=types.ModuleType('p4_native_runtime')
class Cutoff(Exception):pass
class Fake:
    def __init__(self,b,limit,end,key):
        self.ids=deque();self.paid=0;self.b=b
    def refill(self):
        idx=self.paid//1024
        if idx==self.b.cut and not self.b.after:raise Cutoff('wall')
        self.paid+=1024;self.ids.extend([str(idx)]*1024)
        if idx==self.b.cut:raise Cutoff('wall')
runtime.NativeOracle=Fake;runtime.Cutoff=Cutoff;runtime.provider=None
sys.modules['p4_native_runtime']=runtime
import kernel
class Backend:
    def __init__(self,cut,after):self.cut=cut;self.after=after
    def reset(self,_):pass
    def context(self,_):pass
    def sync(self):pass
for after in (False,True):
    for cut in range(5):
        r=kernel.run_one(Backend(cut,after),'fake',0,'factorial_split4',4096,{str(i):i for i in range(4)},{})
        bought=min(4,cut+int(after))
        assert r['paid']==1024*bought and r['delivered']==bool(bought),(r,bought)
        if bought:
            assert sum(r['counts'])==128 and not any(r['counts'][bought:32]),r
            for k in range(max(0,bought-1)): assert r["counts"][k]>=32,r
        if after and cut<4: assert r['counts'][cut]>0,r
print('CUTOFF_ACCOUNTING_OK')
