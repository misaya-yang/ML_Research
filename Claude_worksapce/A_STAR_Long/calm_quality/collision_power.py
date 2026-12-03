"""Stopped full-label coin; no logits, empirical probabilities, or discarded partial outputs."""
from fractions import Fraction
from fractional_power import cftp, parse_power, power_coin

def stopped_coin(oracle, rng, x, r=2):
    if r == 1:
        return oracle.draw_one() == x
    if r == 2:
        # Counts of non-winners never exceed 1; no dictionary of general counts needed.
        seen=set()
        while True:
            y=oracle.draw_one()
            if y in seen:
                n=int(x in seen)+int(y==x)
                return n==2 or (n==1 and rng.randrange(2)==0)
            seen.add(y)
    if not isinstance(r,int) or r<1: raise ValueError('positive integer r')
    count={}
    while True:
        y=oracle.draw_one()
        h=count.get(y,0)+1;count[y]=h
        if h==r: return rng.randrange(r)<count.get(x,0)

def sample_collision(oracle, rng, alpha, r=2):
    k,beta=parse_power(alpha)
    if not beta: return cftp(oracle,k)
    while True:
        x=cftp(oracle,k)
        if power_coin(rng, beta, lambda:stopped_coin(oracle,rng,x,r)):
            return x
