from metarlib import *
from collections import defaultdict
import math
US={'atlanta','austin','houston','los-angeles','miami','seattle','san-francisco','dallas','chicago','nyc','denver'}
res=[k for k in KEYS if winner(k)]
def order(names):
    P=[(parse_bucket(n),n) for n in names]; P=[(p,n) for p,n in P if p]
    return [n for p,n in sorted(P,key=lambda x:(x[0][0] if x[0][0] is not None else -999))]
def period(d): return 'A сен1–окт5' if d<'2026-10-06' else ('B окт6–ноя8' if d<='2026-11-08' else 'C ноя9–дек8')
def trades(h,grp=True,off=1,minbid=5,maxbid=60):
    out=[]
    for k in res:
        if (k[0] in US)!=grp: continue
        s=snap_h(k,h,45)
        if not s: continue
        b=s[1]; names=order(list(b)); w=winner(k)
        if w not in names: continue
        mids={n:((b[n][1] or 0)+(b[n][2] if b[n][2] is not None else 0))/2 for n in names}
        lead=max(names,key=lambda n:mids[n]); i=names.index(lead)+off
        if not (0<=i<len(names)): continue
        n=names[i]; last,bid,ask=b[n]
        if bid is None or not (minbid<=bid<=maxbid): continue
        win=1 if n==w else 0
        out.append(dict(k=k,bid=bid,ask=ask,win=win,pnl=bid-100*win,cost=100-bid,lead_mid=mids[lead]))
    return out
def rep(T,label):
    if not T: print(label,'нет'); return
    n=len(T); pnl=sum(t['pnl'] for t in T); cost=sum(t['cost'] for t in T); w=sum(t['win'] for t in T)
    sd=math.sqrt(sum((t['pnl']-pnl/n)**2 for t in T)/max(n-1,1)); tstat=(pnl/n)/(sd/math.sqrt(n)) if sd else 0
    usd=sum(50*t['pnl']/t['cost'] for t in T)
    print(f'{label}: n={n}, корзина выиграла {100*w/n:.1f}%, ср.bid {sum(t["bid"] for t in T)/n:.1f}, EV {pnl/n:+.2f}¢/шт, ROI {100*pnl/cost:+.2f}%, t={tstat:+.2f}, при ставке $50: {usd:+.0f}$')
for h in (30,24,18):
    print(f'\n===== США, продать корзину «лидер+1» по bid за {h}ч до конца суток (bid 5–60)')
    T=trades(h); rep(T,'ВСЕГО')
    for p in ('A сен1–окт5','B окт6–ноя8','C ноя9–дек8'): rep([t for t in T if period(t['k'][1])==p],'  '+p)
    if h==24:
        for c in sorted(US): rep([t for t in T if t['k'][0]==c],'    '+c)
        for lo,hi in ((5,12),(12,20),(20,30),(30,60)): rep([t for t in T if lo<=t['bid']<hi],f'    bid {lo}-{hi}')
print('\n===== контроль: остальной мир, лидер+1, 24ч'); T=trades(24,grp=False); rep(T,'ВСЕГО')
for p in ('A сен1–окт5','B окт6–ноя8','C ноя9–дек8'): rep([t for t in T if period(t['k'][1])==p],'  '+p)
print('\n===== контроль: США, лидер−1, 24ч'); rep(trades(24,off=-1),'ВСЕГО')
print('===== США, лидер+2, 24ч (bid>=3)'); rep(trades(24,off=2,minbid=3),'ВСЕГО')
