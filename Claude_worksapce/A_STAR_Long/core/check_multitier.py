from fractions import Fraction as F
def run(r):
    rho=r**4; w=[1,rho,rho*rho]; scales=[F(1),F(1,r**11),F(1,r**22)]
    mu=F(1)/(1+r+F(1,r))
    for j in range(21):
        q=[s*x**j for s,x in zip(scales,w)]
        assert q[1]/sum(q)<=mu
    q=[scales[i]*r**(11*i) for i in range(3)]
    assert q[0]==q[1]==q[2]==1
    print("rho",rho,"upper_middle",mu,"TV_floor",F(1,3)-mu)
if __name__=='__main__':
    run(2);run(4)
