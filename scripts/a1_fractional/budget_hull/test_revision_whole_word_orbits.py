"""Exact rational independent verification of two-layer whole-word coupling.

All probabilities are accumulated over the actual branches, including
independent raw/target latent orientations after the orbit pair is sampled.
No looking at p is needed by the real sampler; here p evaluates its law.
"""
from fractions import Fraction as F
from math import ceil,comb
from functools import lru_cache
from test_revision_sharp_constant import ruin_exact
import json

ruin=lru_cache(None)(ruin_exact)
def calc(m,alpha,t,L,L2,gamma=F(1)):
 from math import lcm
 E=4*lcm(alpha.denominator,gamma.denominator)
 def odds_power(h):
    a=F(h)*E
    assert a.denominator==1
    z=t**a.numerator
    return z/(1+z)
 p=odds_power(1); yp=odds_power(gamma); q=odds_power(alpha); c=alpha-gamma
 def qb(h,s):return odds_power(h) if s==1 else 1-odds_power(h)
 @lru_cache(None)
 def ret(h,s,M):
    if not h: return F(0)
    assert h>0
    K=ceil(h); h=F(h); n,d=h.numerator,h.denominator
    assert M>=K
    theta=qb(F(1,d),s)
    return ruin(theta,n,K*d)[0]*ruin(qb(1,s),K,M)[0]
 def sb(x,k):return F(comb(m,k))*x**k*(1-x)**(m-k)
 def orbits(k):return abs(2*k-m)
 def sign_b(r,s):return (m+r*s)//2
 law=[F(0)]*(m+1); orig=[sb(yp,i) for i in range(m+1)]; target=[sb(q,i) for i in range(m+1)]
 ro=F(0);rs=F(0)
 for i in range(m+1):
  for j in range(m+1):
   raw,target_d=orbits(i),orbits(j)
   source_mass=orig[i]*target[j]
   a,b=sorted((raw,target_d))
   orbit_change=F(0)
   if a!=b:
    forward=(raw==a)
    for s1 in (-1,1):
     for s2 in (-1,1):
      ell=s1*s2
      A=alpha*b+ell*gamma*a; B=gamma*b+ell*alpha*a
      v=(A+B)/2;w=(A-B)/2
      S,T=(s2,s2) if forward else (s1,-s1)
      orbit_change += qb(gamma*raw,s1)*qb(alpha*target_d,s2)*ret(v,S,L2)*ret(w,T,L2)
   ro+=source_mass*orbit_change
   for s in (1,-1):
    law[sign_b(target_d,s)]+=source_mass*orbit_change*qb(alpha*target_d,s)
   rest=source_mass*(1-orbit_change)
   if raw==0: law[i]+=rest;continue
   side=1 if 2*i>m else -1
   flip=qb(alpha*raw,-side)*ret(c*raw,-side,L)
   law[m-i]+=rest*flip;law[i]+=rest*(1-flip);rs+=rest*flip
 assert law==target, (m,alpha,p,law,target)
 if p==F(1,2):
  # At fair all latent orientation combinations equally likely. The
  # reversal probability for an unordered orbit pair has leading
  # constant E[V*W]; equal-diameter pairs never switch.
  sum_vw=F(0); orientation_full=F(0)
  for i in range(m+1):
   orientation_full+=orig[i]*c*orbits(i)/(2*L)
   for j in range(m+1):
    a,b=sorted((orbits(i),orbits(j)))
    if a==b:continue
    for ell in (-1,1):
     A=alpha*b+ell*gamma*a;B=gamma*b+ell*alpha*a
     sum_vw+=orig[i]*target[j]*(A*A-B*B)/(8*L2*L2)
  assert sum_vw==ro
  assert 0<=orientation_full-rs<=ro*c*m/(2*L)
 return dict(m=m,alpha=str(alpha),gamma=str(gamma),t=str(t),L=L,L2=L2,ro=str(ro),rs=str(rs),joint_exact=True)

def main():
 rows=[]
 for m in (2,3,4,5):
  for alpha in (F(3,2),F(11,4),F(2)):
   for t in (F(2,3),F(1),F(3,2)):
    rows.append(calc(m,alpha,t,16,24))
    if alpha==F(11,4):
     rows.append(calc(m,alpha,t,16,24,F(2)))
 print(json.dumps({"exact_cases":len(rows),"fair_examples":[r for r in rows if r["t"]=="1" and r["m"] in (3,4)
       and r["alpha"]=="11/4"]},indent=2))
if __name__=="__main__":main()
