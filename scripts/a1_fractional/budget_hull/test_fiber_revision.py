import unittest
from fractions import Fraction as Q
from itertools import permutations,product,accumulate
from random import Random
from fiber_revision import (restore_count,integer_transport,ranked_canonical_word,
                            make_coupled_request)


class Fix:
    def __init__(self,z): self.z=z
    def randrange(self,n): assert 0<=self.z<n; return self.z


class Checks(unittest.TestCase):
    def test_integer_oracle_and_sampler(self):
        for f in product(range(3),repeat=3):
            for g in product(range(3),repeat=3):
                if not sum(f) or not sum(g): continue
                n=sum(f)*sum(g); h=integer_transport(f,g)
                self.assertEqual(list(map(sum,h)),[i*sum(g) for i in f])
                self.assertEqual(list(map(sum,zip(*h))),[i*sum(f) for i in g])
                mismatch=Q(sum(h[i][j] for i in range(3) for j in range(3) if i!=j),n)
                d=[Q(x,sum(f))-Q(y,sum(g)) for x,y in zip(f,g)]
                self.assertEqual(mismatch,sum(map(abs,d))/2)
                self.assertEqual(Q(sum(h[i][j]*abs(i-j) for i in range(3) for j in range(3)),n),
                                 sum(map(abs,accumulate(d))))
                for i,x in enumerate(f):
                    hits=[0]*len(g)
                    for z in range(x*sum(g)): hits[restore_count(f,g,i,Fix(z))]+=1
                    self.assertEqual(hits,h[i])
    def test_orders_have_old_marked_marginals(self):
        from collections import Counter
        pref=tuple([i for i in range(20) if i%2==j] for j in range(2))
        late=tuple([i for i in range(42) if i%2==j] for j in range(2))
        M=4
        for i,j in product(range(M+1),repeat=2):
            H,Y=Counter(),Counter()
            for rank in permutations(range(M)):
                x=ranked_canonical_word(pref,rank,i); y=ranked_canonical_word(late,rank,j)
                H[x]+=1;Y[y]+=1
                self.assertEqual(sum(a%2!=b%2 for a,b in zip(x,y)),abs(i-j))
            for rows,c,z in ((pref,i,H),(late,j,Y)):
                inputs=[0]*(M-c)+[1]*c
                orig=Counter()
                for a in permutations(inputs):
                    t=[v.copy() for v in rows]
                    orig[tuple(t[k].pop() for k in a)]+=1
                self.assertEqual(orig,z)
    def test_real_fiber_source_path(self):
        import rational_275_first_then_final as R
        deferred=0
        for j in range(240):
            p=[.25,.33,.4,.5,.6,.67,.75][j%7]
            def source(s):
                r=Random(s); k=iter(range(200000))
                return lambda:(next(k),int(r.random()<p))
            q=R.Request(source(5+j),lambda t:t[1],Random(7+j),Random(13+j))
            r=make_coupled_request(source(5+j),lambda t:t[1],Random(7+j),Random(13+j),Random(17+j),Random(19+j))
            self.assertEqual((q.used,q.route),(r.used,r.route))
            self.assertEqual(sum(b for _,b in q.first),sum(b for _,b in r.first))
            qo=q.finalize(); rf=r.finalize()
            self.assertEqual(q.used,r.used)
            self.assertEqual(q.marks,r.marks)
            self.assertEqual(len(set(qo)),len(set(rf)))
            if r.first_b is not None:
                deferred+=1
                self.assertEqual(sum(a[1]!=b[1] for a,b in zip(r.first,rf)),
                                 abs(r.first_b-sum(a[1] for a in rf)))
            else:
                self.assertEqual(qo,rf)
            self.assertEqual(r.finalize(),rf)
        self.assertGreater(deferred,10)

if __name__=='__main__':unittest.main()
