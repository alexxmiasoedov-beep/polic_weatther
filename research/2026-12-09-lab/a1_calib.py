import sys; sys.path.insert(0,'/tmp/pw_lab')
from core import *
from collections import defaultdict
res=[k for k in KEYS if winner(k)]
print('markets',len(KEYS),'resolved',len(res))
bins=[(0,2),(2,5),(5,10),(10,20),(20,35),(35,50),(50,65),(65,80),(80,90),(90,95),(95,98),(98,100.1)]
def bn(p):
    for i,(a,b) in enumerate(bins):
        if a<=p<b: return i
for h in (36,30,24,18,12,9,6,4,2):
    buy=defaultdict(lambda:[0,0.0,0.0]); sell=defaultdict(lambda:[0,0.0,0.0]); n=0; overA=[];overB=[]
    for k in res:
        if k[1]<'2026-10-05': continue
        s=snap_h(k,h)
        if not s: continue
        n+=1; w=winner(k); b=s[1]
        sa=sum(v[2] for v in b.values() if v[2] is not None); sb=sum(v[1] for v in b.values() if v[1] is not None)
        overA.append(sa); overB.append(sb)
        for name,(last,bid,ask) in b.items():
            win=1.0 if name==w else 0.0
            if ask is not None and ask<100:
                i=bn(ask); x=buy[i]; x[0]+=1; x[1]+=win; x[2]+=(win*100-ask)   # pnl in cents per share
            if bid is not None and bid>0:
                i=bn(bid); x=sell[i]; x[0]+=1; x[1]+=win; x[2]+=(bid-win*100)
    import statistics
    print(f'\n=== h={h}h до конца лок. суток, рынков {n}, сумма ask мед {statistics.median(overA):.0f}, сумма bid мед {statistics.median(overB):.0f}')
    print('bin        BUY@ask: n  win%  avgP&L¢/шт  ROI% |  SELL@bid(=NO): n win% P&L¢ ROI%(на 100-bid)')
    for i,(a,b_) in enumerate(bins):
        x=buy[i]; y=sell[i]
        mid=(a+min(b_,100))/2
        sb=f'{x[0]:5d} {100*x[1]/x[0]:5.1f} {x[2]/x[0]:+6.2f} {100*(x[2]/x[0])/mid:+6.1f}' if x[0]>=20 else '   -'
        ss=f'{y[0]:5d} {100*y[1]/y[0]:5.1f} {y[2]/y[0]:+6.2f} {100*(y[2]/y[0])/(100-mid):+6.1f}' if y[0]>=20 else '   -'
        print(f'{a:>3}-{b_:<5} {sb:32s} | {ss}')
