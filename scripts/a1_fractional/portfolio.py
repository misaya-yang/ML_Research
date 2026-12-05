"""Regenerative portfolio: mix *attempts*, never race completed outputs."""
from fractional_power import cftp, parse_power, power_coin
from calibrated_power import calibrated_gate

def sample_mix(oracle, rng, alpha, cal_every=16):
    k,beta=parse_power(alpha)
    if not beta or k==1:
        from fractional_power import sample_reject
        return sample_reject(oracle,rng,alpha)
    while True:
        if rng.randrange(cal_every)==0:
            x=cftp(oracle,k)
            if calibrated_gate(oracle,rng,x,k,beta): return x
        else:
            x=oracle.draw_one()
            if all(oracle.draw_one()==x for _ in range(k-1)) and power_coin(rng,beta,lambda:oracle.draw_one()==x):
                return x
