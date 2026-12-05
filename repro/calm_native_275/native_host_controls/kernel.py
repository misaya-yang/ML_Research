"""Raw-only CALM mock kernel experiment; use an existing native source tree.
No CUDA, no model loading, no logits. Do not treat Python CPU timings as GPU.
"""
from array import array
from collections import Counter
import ctypes
import hashlib
import math
from pathlib import Path
import random
import time
import numpy as np

def load_ref():
    from .. import calm_native_exact_groups as reference
    return reference

class Scan:
    def __init__(self,library):
        self.lib=ctypes.CDLL(str(Path(library).resolve(strict=True)))
        self.f=self.lib.ring_match
        self.f.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_size_t]
        self.f.restype=ctypes.c_ssize_t
    def ring(self,raw_p,at,goals,cursor,k):
        return self.f(ctypes.byref(raw_p,at*ctypes.sizeof(ctypes.c_uint32)),k,goals,len(goals),cursor)

class FastFIFO:
    """An adapter for word-mode draw_one and draw_batch only; no unordered pooling.
    Only consumed positions enter its public ledger. Hashed row generation still
    goes through the baseline Oracle.fill, including its after-fetch time check.
    """
    def __init__(self,base,stop,scan=None,trace=False):
        self.o=base;self.Stop=stop;self.scan=scan;self.spans=[] if trace else None
        self.labels=[];self.idx=[];self.k=0;self.uid={};self.ids=self.cids=None
        self.counters=Counter()
    def __getattr__(self,name):
        if name in ("marks","words"):
            if self.spans is None:
                raise AssertionError("mark map demanded from ledger-only exact word consumer")
            out={}
            for block,start,stop in self.spans:
                for patch,label in block[start:stop]:
                    if label is not None:
                        out.setdefault(label,patch if name=="marks" else label)
            return out
        return getattr(self.o,name)
    def ident(self,s):
        return self.uid.setdefault(s,len(self.uid))
    def _raw_to(self,next_pos):
        o=self.o; p=o.pos
        if not p<=next_pos<=len(o.buf):
            raise AssertionError("bad FIFO index")
        if self.spans is not None and p<next_pos:
            self.spans.append((o.buf,p,next_pos))
        o.raw+=next_pos-p;o.pos=next_pos
    def ready(self):
        o=self.o
        o.tick()
        while self.k==len(self.labels):
            # No valid data remains in this burst. Seek the next valid mark,
            # so now all trailing invalid rows have actually been consumed.
            self._raw_to(len(o.buf))
            rem=o.cap-o.physical
            if rem<=0: raise self.Stop("draw_cutoff")
            o.buf=o.fill(min(rem,o.prefetch));o.pos=0
            self.labels=[];self.idx=[];self.k=0;self.ids=self.cids=None
            for i,(_,label) in enumerate(o.buf):
                if label is not None:self.labels.append(label);self.idx.append(i)
            self.counters["buffer_rebuilds"]+=1
        return len(self.labels)-self.k
    def _take(self,n):
        if n<=0 or self.k+n>len(self.labels):
            raise AssertionError("invalid valid-mark consumption")
        self.k+=n;o=self.o;o.valid+=n
        self._raw_to(self.idx[self.k-1]+1)
        self.counters["warm_consumes"]+=1
        o.tick()
    def draw_one(self):
        self.ready();v=self.labels[self.k];self._take(1);return v
    def draw_batch(self,n):
        out=[]
        while n>0:
            u=min(n,self.ready());out.extend(self.labels[self.k:self.k+u]);self._take(u);n-=u
        return out
    def until(self,goal,n):
        """Consume through first valid matching mark, at most n VALID marks.
        The physically prefetched but unread suffix is preserved for later calls."""
        while n>0:
            q=min(n,self.ready())
            self.counters["list_scans"]+=1
            try:
                j=self.labels.index(goal,self.k,self.k+q)
            except ValueError:
                self._take(q);n-=q
            else:
                self._take(j-self.k+1);return True
        return False
    def scan_ring(self,goals,cursor,n):
        if self.cids is None:
            self.ids=array('I',(self.ident(s) for s in self.labels))
            if self.ids.itemsize!=ctypes.sizeof(ctypes.c_uint32):
                raise AssertionError("uint32 ABI mismatch")
            self.cids=(ctypes.c_uint32*len(self.ids)).from_buffer(self.ids)
        self.counters["c_scans"]+=1
        return self.scan.ring(self.cids,self.k,goals,cursor,n)

def mendo_cutoff(rng):
    # Same bit-for-bit formula and auxiliary RNG order as current native reference.
    u=max(rng.random(),2.0**-54)
    z=(math.pi/2)*u
    lnR=2*math.log(math.sin(z)) if u<.5 else math.log1p(-math.cos(z)**2)
    return 1+int(math.log(max(rng.random(),2.0**-54))/lnR)

def fast_interleaved_mendo(o,rng,M):
    # Lanes ordered by index, exactly the same source-to-lane schedule as
    # existing native vector_mendo. Long no-hit, no-cutoff spans move at once.
    labels=[o.draw_one() for i in range(M)]
    k=[mendo_cutoff(rng) for _ in labels]
    lane=list(range(M));out=[None]*M
    curr=0;n=M
    cgoals=(ctypes.c_uint32*n)(*(o.ident(v) for v in labels))
    while n:
        ready=o.ready()
        earliest=min((i-curr)%n+(v-1)*n for i,v in enumerate(k))
        span=min(ready,earliest+1)
        hit=o.scan_ring(cgoals,curr,span)
        paid=span if hit<0 else hit+1
        o._take(paid)
        q,r=divmod(paid,n)
        if q or r:
            for j in range(n): k[j]-=q+int(((j-curr)%n)<r)
        j=(curr+paid-1)%n
        if hit>=0:
            out[lane[j]]=labels[j]
            del lane[j];del labels[j];del k[j]
            n-=1
            if n:
                cgoals=(ctypes.c_uint32*n)(*(o.ident(v) for v in labels))
                curr=j%n
        else:
            if k[j]==0:
                labels[j]=o.draw_one()
                k[j]=mendo_cutoff(rng)
                cgoals[j]=o.ident(labels[j])
            curr=(j+1)%n
    return out

def fast_serial_mendo(o,rng,M):
    """Different nonanticipative lane schedule; same ordered target law, no overrun."""
    out=[]
    while len(out)<M:
        x=o.draw_one();k=mendo_cutoff(rng)
        if o.until(x,k):out.append(x)
    return out

WINDOW=4096.0
def hit_in_interval(o,goal,span,poisson):
    if not math.isfinite(span) or span<0:raise AssertionError("invalid clock")
    while span>0.:
        window=min(span,WINDOW)
        n=int(poisson(window));o.counters["poisson_windows"]+=1
        if o.until(goal,n):return True
        span-=window
    return False

def fast_gate(o,rng,x,first,L,weighted,poisson):
    u=1-rng.random()
    if weighted:
        if first:u=min(u,1-rng.random())
        e=L*u*u if first else L*u**-2
        return hit_in_interval(o,x,e,poisson)!=first
    if first:
        # Fix the two disjoint clock intervals BEFORE reading any raw labels.
        # If a hit arrived too early, type A rejects and reads no second interval.
        if hit_in_interval(o,x,L,poisson):return False
        return hit_in_interval(o,x,L*(u**-2-1.),poisson)
    return not hit_in_interval(o,x,L*u*u,poisson)

def fast_serial_clocks(o,rng,M,scale,m,reference,np_seed):
    r=np.random.default_rng(np_seed)
    out=[]
    while len(out)<M:
        v=(reference.weighted_ticket(o,rng,scale,m) if m else reference.ticket(o,rng,scale))
        if v is not None:
            x,b=v
            if fast_gate(o,rng,x,b,scale,bool(m),r.poisson):out.append(x)
    return out

def did_run(fn):
    t=time.perf_counter_ns()
    try:result=fn();stop=None
    except Exception as e:
        if type(e).__name__!="Stop":raise
        result=None;stop=str(e)
    return result,stop,(time.perf_counter_ns()-t)/1e9

def core_ledger(o):
    return tuple(getattr(o,k) for k in ("physical","raw","valid","bursts","first_raw_sha"))

def seed_for(*x):
    return int(hashlib.sha256(repr(x).encode()).hexdigest()[:16],16)

class Script:
    """Native Oracle.fill-compatible mock over a finite prerecorded raw sequence."""
    def __init__(self,tape,native_micro,fill_seconds=0.):
        self.tape=tape;self.p=0;self.now=0.;self.b=fill_seconds;self.MICRO=native_micro
    def clock(self):return self.now
    def batch(self,n):
        if n<1 or n%self.MICRO or self.p+n>len(self.tape):
            raise AssertionError("unexpected mock physical batch")
        z=self.tape[self.p:self.p+n];self.p+=n;self.now+=self.b
        return [(int(x),0,0,0) for x in z]
    def words(self,patches):
        return [str(x[0]) if x[0] else None for x in patches]

def mock_tape(seed,n,law,valid):
    rng=np.random.default_rng(seed)
    p=np.asarray(law)
    cdf=np.cumsum(p);cdf[-1]=1.
    z=np.searchsorted(cdf,rng.random(n))+1
    z[rng.random(n)>=valid]=0
    return z

def make_pair(native,tape,fast,scan,pref,wall=4.0,fs=0.,trace=False):
    b=Script(tape,native.Oracle.fill.__globals__["MICRO"],fs)
    base=native.Oracle(b,"word",pref,0.,cap=len(tape),stop=wall)
    return FastFIFO(base,native.Stop,scan,trace) if fast else base

class SplitMix:
    """Python clone solely for same free-randomness differential testing."""
    MASK = (1<<64)-1
    def __init__(self,seed):self.state=seed & self.MASK
    def random(self):
        a=(self.state+0x9e3779b97f4a7c15) & self.MASK; self.state=a
        a=((a^(a>>30))*0xbf58476d1ce4e5b9) & self.MASK
        a=((a^(a>>27))*0x94d049bb133111eb) & self.MASK
        a^=a>>31
        return (a>>12)*2.0**-52+2.0**-53

def c_ready(o):
    if o.cids is None:
        o.ids=array('I',(o.ident(s) for s in o.labels))
        assert o.ids.itemsize==ctypes.sizeof(ctypes.c_uint32)
        o.cids=(ctypes.c_uint32*len(o.ids)).from_buffer(o.ids)
    return ctypes.byref(o.cids,o.k*ctypes.sizeof(ctypes.c_uint32))

class NativeState:
    """One call per warmed label buffer including all replacements/successes."""
    def __init__(self,so):
        self.create=so.mendo_new;self.create.argtypes=[ctypes.c_size_t,ctypes.c_uint64,ctypes.c_uint64];self.create.restype=ctypes.c_void_p
        self.use=so.mendo_take;self.use.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];self.use.restype=ctypes.c_size_t
        self.result=so.mendo_result;self.result.argtypes=[ctypes.c_void_p,ctypes.c_void_p];self.result.restype=ctypes.c_int
        self.free=so.mendo_free;self.free.argtypes=[ctypes.c_void_p];self.free.restype=None
    def arm(self,o,M,seed,max_warm=None):
        if max_warm is not None and max_warm<1:
            raise ValueError("warm dispatch must be positive")
        state=self.create(M,seed,o.cap);out=(ctypes.c_uint32*M)()
        if not state:raise RuntimeError("no native state")
        try:
            while True:
                n=o.ready();p=c_ready(o);o.counters["native_warm_calls"]+=1
                if max_warm is not None:n=min(n,max_warm)
                used=self.use(state,p,n);o._take(used)
                if self.result(state,out):
                    g=list(o.uid) # insertion order maps stable integer ID exactly
                    return [g[j] for j in out]
        finally:
            self.free(state)
