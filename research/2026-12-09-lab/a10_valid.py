import sys; sys.argv=['x']
exec(open('/tmp/pw_lab/a9_upfade.py').read().split("for h in (30,24,18):")[0])
import random, statistics
random.seed(7)
def boot(T,nb=4000):
    byd=defaultdict(list)
    for t in T: byd[t['k'][1]].append(t)
    days=list(byd); ev=[]; roi=[]
    for _ in range(nb):
        s=[x for d in random.choices(days,k=len(days)) for x in byd[d]]
        p=sum(t['pnl'] for t in s); c=sum(t['cost'] for t in s)
        ev.append(p/len(s)); roi.append(100*p/c)
    ev.sort(); roi.sort()
    return ev[int(.025*nb)],ev[int(.975*nb)],sum(1 for e in ev if e<=0)/nb, roi[int(.025*nb)],roi[int(.975*nb)]
print('== кластерный бутстрэп по дням (города одного дня зависимы)')
for h in (30,24,18):
    T=trades(h); lo,hi,p0,rl,rh=boot(T)
    print(f'h={h}: n={len(T)} EV {sum(t["pnl"] for t in T)/len(T):+.2f}¢ 95% ДИ [{lo:+.2f}; {hi:+.2f}], ROI ДИ [{rl:+.1f}%; {rh:+.1f}%], P(EV<=0)={p0:.3f}')
T=trades(24)
print('== по месяцам, h=24')
for m in ('2026-09','2026-10','2026-11','2026-12'): rep([t for t in T if t['k'][1].startswith(m)],'  '+m)
print('== без Денвера'); rep([t for t in T if t['k'][0]!='denver'],'  h=24')
# equity at $50 stake
byd=defaultdict(float); cnt=defaultdict(int)
for t in T: byd[t['k'][1]]+=50*t['pnl']/t['cost']; cnt[t['k'][1]]+=1
days=sorted(byd); eq=0; peak=0; dd=0; worst=min(byd.values()); neg=sum(1 for d in days if byd[d]<0)
for d in days:
    eq+=byd[d]; peak=max(peak,eq); dd=max(dd,peak-eq)
print(f'== ставка $50, h=24: дней {len(days)}, сделок/день {len(T)/len(days):.1f}, итог {eq:+.0f}$, в среднем {eq/len(days):+.1f}$/день, sd дня {statistics.pstdev(byd.values()):.0f}$, худший день {worst:+.0f}$, убыточных дней {neg}, макс. просадка {dd:.0f}$')
# weekly
wk=defaultdict(float)
from datetime import date
for d in days:
    y,m,dd_=map(int,d.split('-')); wk[date(y,m,dd_).isocalendar()[1]]+=byd[d]
print('по неделям $:',[round(v) for k,v in sorted(wk.items())])
# sensitivity: horizon grid
print('== чувствительность к времени входа (bid 5-60):')
for h in (36,33,30,27,24,21,18,15,12):
    T2=trades(h); 
    if T2: print(f'  h={h}: n={len(T2)} EV {sum(t["pnl"] for t in T2)/len(T2):+.2f}¢ ROI {100*sum(t["pnl"] for t in T2)/sum(t["cost"] for t in T2):+.2f}%')
