"""Paired label oracle and efficient reference selectors (CPU + model interface)."""
from collections import Counter
from math import comb, isfinite
from fractional_power import sample_old, sample_new, sample_reject
from calibrated_power import sample_calibrated
from collision_power import sample_collision
from protocol import ALPHA, CAP, MICRO, STOP, sha, canonical

EXACT={
    'direct':sample_reject,
    'classic':sample_old,
    'calibrated':sample_calibrated,
    'joint':sample_new,
    'stopped':sample_collision,
}

class Stop(Exception):
    pass

class Oracle:
    """Consumes complete-word-valid raw patches in fixed FIFO order.

    Underlying GPU draw batches have common microbatch shape in every arm.
    All physical draws (including invalid or unused rows) count toward CAP.
    Projection (label->patch) never reads gold. For a label the mark is the
    first full valid patch carrying it in the previously consumed stream.
    """
    def __init__(self, backend, dimension, prefetch, started, cap=CAP, stop=STOP):
        if dimension not in ('chunk','word'):raise ValueError('bad projection')
        if prefetch%MICRO or cap%MICRO or cap<=0:raise ValueError('bad physical shape')
        self.back=backend;self.start=started;self.mode=dimension
        self.prefetch=prefetch;self.cap=cap;self.stop=stop
        self.physical=self.raw=self.valid=self.valid_generated=self.bursts=0
        self.buf=[];self.pos=0;self.marks={};self.words={};self.first_raw_sha=None
    def tick(self):
        if self.back.clock()-self.start>self.stop:raise Stop('wall_cutoff')
    def fill(self,n):
        self.tick()
        if self.physical+n>self.cap:raise Stop('draw_cutoff')
        patches=self.back.batch(n)
        if len(patches)!=n or any(len(x)!=4 for x in patches):raise RuntimeError('unexpected model output shape')
        self.physical+=n;self.bursts+=1
        if self.first_raw_sha is None:self.first_raw_sha=sha(canonical(patches[:MICRO]))
        ws=self.back.words(patches)
        if len(ws)!=len(patches):raise ValueError('projection returned a short stream')
        b=list(zip(patches,ws));self.valid_generated+=sum(w is not None for _,w in b)
        self.tick()
        return b
    def take(self,patch,w):
        self.raw+=1
        if w is None:return
        self.valid+=1
        label=w if self.mode=='word' else patch
        self.marks.setdefault(label,patch)
        self.words.setdefault(label,w)
        return label
    def draw_one(self):
        while True:
            self.tick()
            if self.pos==len(self.buf):
                rem=self.cap-self.physical
                if rem<=0:raise Stop('draw_cutoff')
                self.buf=self.fill(min(rem,self.prefetch));self.pos=0
            patch,w=self.buf[self.pos];self.pos+=1
            z=self.take(patch,w)
            if z is not None:return z
    def draw_batch(self,n):
        return [self.draw_one() for _ in range(n)]
    def pool(self,n):
        nphys=((n+MICRO-1)//MICRO)*MICRO
        rows=self.fill(nphys)
        out=[]
        for x,w in rows[:n]:
            z=self.take(x,w)
            if z is not None:out.append(z)
        self.tick()
        if not out:raise Stop('no_closed_word')
        return out

def weighted(rng,counts):
    if not counts:raise ValueError('empty weighted selector')
    if not all(v>=0 and isfinite(v) for v in counts.values()):raise ValueError('bad weights')
    total=sum(counts.values());rank=rng.random()*total
    for x,w in counts.items():
        rank-=w
        if rank<0:return x
    return next(reversed(counts))

def suggest(oracle,rng,kind,n,exponent):
    if kind in EXACT:return EXACT[kind](oracle,rng,ALPHA)
    if kind=='iid':return oracle.draw_one()
    cnt=Counter(oracle.pool(n))
    if kind=='empirical':
        return weighted(rng,{x:c**exponent for x,c in cnt.items()})
    if kind=='official':
        # Faithful official integer collision cascade over usable raw patches;
        # equivalent counts, not the official CUDA frontend wall time.
        for k in range(int(exponent),0,-1):
            eligible={x:comb(c,k) for x,c in cnt.items() if c>=k}
            if eligible:return weighted(rng,eligible)
        raise AssertionError('nonempty counts must deliver at k=1')
    if kind=='mode':
        top=max(cnt.values());return rng.choice([x for x,c in cnt.items() if c==top])
    raise ValueError(kind)
