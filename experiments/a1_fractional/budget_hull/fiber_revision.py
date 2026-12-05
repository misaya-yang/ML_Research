"""Causal optimal coupling of discrete count rows; no oracle calls or estimated p.

Both old response marginals (including literal returned marks conditional on
the original tapes) can be preserved. Only the cross-response coupling changes.
"""
from bisect import bisect_right
from itertools import accumulate


def _weights(f,g):
    f,g=tuple(f),tuple(g)
    if (not f or len(f)!=len(g) or
            any(type(x) is not int or x<0 for x in f+g) or not sum(f) or not sum(g)):
        raise ValueError("nonzero equal-length rows of nonnegative Python integers required")
    fs,gs=sum(f),sum(g)
    x=tuple(v*gs for v in f); y=tuple(v*fs for v in g)
    m=tuple(min(a,b) for a,b in zip(x,y))
    return x,y,m,tuple(a-b for a,b in zip(x,m)),tuple(a-b for a,b in zip(y,m))


def restore_count(f,g,b,rng):
    """Already emitted b~F; G must be independent of the F randomness given fiber.

    Final count has marginal G, simultaneously minimizes any-change risk and
    expected Hamming after order coupling for these fixed count kernels.
    """
    x,_,m,a,d=_weights(f,g)
    if type(b) is not int or not 0<=b<len(x) or x[b]==0:
        raise ValueError("provisional count must have positive F weight")
    z=rng.randrange(x[b])
    if z<m[b]:
        return b
    v=sum(a[:b])+z-m[b]
    return bisect_right(tuple(accumulate(d)),v)


def integer_transport(f,g):
    """Joint masses in common integer units sum(f)*sum(g) (analysis/test oracle)."""
    x,y,m,a,d=_weights(f,g)
    n=len(x)
    h=[[m[i] if i==j else 0 for j in range(n)] for i in range(n)]
    i=j=0
    a,d=list(a),list(d)
    while i<n and j<n:
        if a[i]==0: i+=1; continue
        if d[j]==0: j+=1; continue
        z=min(a[i],d[j]); h[i][j]+=z; a[i]-=z; d[j]-=z
    return h


def ranked_canonical_word(tapes, ranks, b):
    """Uniform binary arrangement given b; keep ORIGINAL last-occurrence mark law.

    The exact and provisional stage may have different source prefixes, so
    minimum Hamming holds for label positions, not generally literal mark IDs.
    ranks[j] is rank of output position j in a shared private permutation.
    """
    if sorted(ranks)!=list(range(len(ranks))) or type(b) is not int or not 0<=b<=len(ranks):
        raise ValueError("bad ranks or count")
    seen=[0,0]; word=[]
    for u in ranks:
        t=int(u<b); seen[t]+=1
        word.append(tapes[t][-seen[t]])  # same selection rule as original Request._word
    return tuple(word)


def make_coupled_request(draw,label,exact_coins,fo_coins,order_coins,restoration_coins):
    """Actual alpha=2.75 runtime; import original project beside this module.

    Use five independent streams including source: do not let a consumer's
    choice to finalize depend on its displayed content for exact-population use.
    """
    import rational_275_first_then_final as base
    class CoupledRequest(base.Request):
        def __init__(self):
            self.ranks=None; self.first_b=None
            super().__init__(draw,label,exact_coins,fo_coins)
        def _word(self,b,coins):
            if coins is self.provisional_coins:
                # The exact code only calls its provisional word factory in the miss branch.
                self.first_b=b
                self.ranks=list(range(base.M))
                order_coins.shuffle(self.ranks)
                return ranked_canonical_word(self.marks,self.ranks,b)
            return super()._word(b,coins)
        def finalize(self):
            if self.final is not None: return self.final
            c=self.count
            # Identical to original *before* its last count pick. Neither a
            # provisional count nor its order ever touches these two RNGs.
            v=sum(base.scalar(self.draw,self.coins) for _ in range(base.M))
            u=sum(base.root(self.draw,self.coins) for _ in range(base.ELL))
            k=base.D*c+base.A*v+u
            cols=self.x.coeff
            g=[r[k-base.A*b] if 0<=k-base.A*b<len(r) else 0 for b,r in enumerate(cols)]
            b=restore_count(self.fallback[c],g,self.first_b,restoration_coins)
            self.final=ranked_canonical_word(self.marks,self.ranks,b)
            self.fiber=(c,k)
            return self.final
    if len({id(x) for x in (exact_coins,fo_coins,order_coins,restoration_coins)})!=4:
        raise ValueError("independent private streams required")
    return CoupledRequest()
