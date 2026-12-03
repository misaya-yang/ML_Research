# Natural infinite-support family

Every geometric law \(p_j=(1-r)r^j,\ j\ge0,\ 0\le r<1\), satisfies the matching rate uniformly in \(r\) and \(\delta\) for each fixed \(h\). The case \(r=0\) is immediate. If \(0<r<1\) then \(M\ge1/(1-r)\). Under \(q_{a-1}\), \(X\) is geometric with ratio \(r^{a-1}\), giving
\[
 E_{q_{a-1}}\log_+{1\over M p_X}
 \le {|\log r|\over\exp((a-1)|\log r|)-1}
 \le {1\over a-1}.
\]
For \(h\ge3\) this is at most one. For \(h=2,\delta\le1/2\) it is at most two, and for \(\delta>1/2\) the capped contribution in (1) is at most \(R\le2\delta R\). Consequently, on this entire infinite-support subfamily,
\[
 {\rm OPT}_{h-\delta}(p)\asymp_h
 { (1-r^h)^{1/h}\over1-r}
 +\delta\,{1-r^a\over(1-r)(1-r^{a-1})}.
\]
The same algorithm used for (1) knows neither \(r\) nor that the input is geometric.
