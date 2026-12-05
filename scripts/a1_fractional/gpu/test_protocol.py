from protocol import *
from analysis import fields,analyze
def run():
    # A refill can finish after the deadline. Generated but unused draws still count.
    t=[0.];counter=[0]
    def batch(n):
        t[0]+=.6;v=counter[0];counter[0]+=n;return list(range(v,v+n))
    oracle=Oracle(batch,128,tau=1.,clock=lambda:t[0]); assert oracle.draw_one()==0
    assert oracle.draw_batch(127)==list(range(1,128))
    try:oracle.draw_one()
    except Deadline:pass
    else:raise AssertionError
    assert(oracle.physical,oracle.logical,oracle.bursts)==(256,128,2)
    dev=plan('dev');assert len(dev)==128 and len({cell_id(x) for x in dev})==128
    fake=[dict(c,rmst_observation_s=1 if c['b']==512 else 2,done=c['b']==512) for c in dev]
    assert set(options(fake).values())=={512}
    tst=plan('holdout',options(fake));assert len(tst)==768 and len({cell_id(x) for x in tst})==768
    allctx=CTX['canary']+CTX['dev']+CTX['holdout'];assert len(set(allctx))==30
    rr=[dict(done=True,elapsed_s=.2,rmst_observation_s=.2,physical=128,logical=10,unused=118),
        dict(done=False,elapsed_s=2.04,rmst_observation_s=2,physical=2048,logical=1900,unused=148)]
    assert fields(rr)['rmst_s']==1.1 and fields(rr)['delivered']==1
    print('PASS deadline overshoot, FIFO, physical accounting, frozen 8/128/768 no-duplicate cells, equal tuning, restricted cost')
if __name__=='__main__':run()
