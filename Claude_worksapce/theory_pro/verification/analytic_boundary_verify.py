"""Deterministic checks of the right-hand endpoint's sufficient conditions."""
import mpmath as mp
mp.mp.dps=60


def main():
    count=0
    for support in range(2,9):
        for bases in ([1]*support,list(range(1,support+1)),[2**i for i in range(support)]):
            p=[mp.mpf(i)/sum(bases) for i in sorted(bases,reverse=True)]
            m=p[0]
            def z(s):
                return sum(u**s for u in p)
            def tail(s):
                return sum((u/m)**s for u in p[1:])
            def f(s):
                x=tail(s)
                if x>=1:
                    return s/(m*mp.expm1(mp.log1p(x)/s))
                return max(s,s*s/(1-mp.log(x)))/m
            full=sum(u*u*mp.log(1/u) for u in p)/z(2)
            trimmed=sum(u*u*mp.log(m/u) for u in p[1:])/sum(u*u for u in p[1:])
            width=min(mp.mpf('.5'),1/max(1,full,trimmed))
            for k in range(2,7):
                for beta in (width,width/3):
                    a=k+beta; d=1-beta
                    R=z(a-1)/z(a)
                    assert z(k)/z(a)<=mp.e+mp.mpf('1e-55')
                    assert tail(k)/tail(a)<=mp.e+mp.mpf('1e-55')
                    assert f(a)>=mp.log(2)*f(k)/2
                    assert R+265*f(k)*z(k)/z(a)<=730*(f(k)+d*R)
                    count+=1
    print(f"{count} right-endpoint comparisons passed; support 2..8, integer orders 2..6.")
    for h in (4,6,16,64,256):
        beta=mp.mpf(1)/(h*h)
        log_m=-mp.log1p(mp.mpf(h)**(h-1))
        log_ratio=-beta*log_m +mp.log1p(h)-mp.log1p(h**(1-beta))
        assert mp.exp(log_ratio)<2
        print(f"h={h}, exact-form acceptance Z_a/Z_k={mp.nstr(mp.exp(-log_ratio),12)}")
if __name__=="__main__":
    main()
