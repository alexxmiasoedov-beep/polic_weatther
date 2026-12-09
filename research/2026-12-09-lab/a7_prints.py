from metarlib import *
import bisect
from collections import defaultdict
EXCL={'denver','hong-kong'}
bins=[(0,5),(5,10),(10,20),(20,40),(40,90),(90,600)]
cnt=defaultdict(lambda:[0,0.0]); bycity=defaultdict(lambda:[0,0.0]); ex=[]; nm=0; bymonth=defaultdict(lambda:[0,0.0])
for k in KEYS:
    slug,d=k
    if slug not in ST or slug in EXCL or d<'2026-10-08' or not winner(k): continue
    obs,unit=day_obs(slug,d); obs=[o for o in obs if not o[3]]
    if len(obs)<18: continue
    nm+=1
    names=list(S[k][-1][1].keys()); T=times(k); w=winner(k)
    P={n:parse_bucket(n) for n in names}
    dead_at={}  # bucket -> obs time when it became dead
    rm=None
    for (ot,ft,tc,sp,dw) in obs:
        v=to_unit(tc,unit)
        if rm is None or v>rm:
            rm=v
            for n,p in P.items():
                if p and p[1] is not None and p[1]<rm and n not in dead_at: dead_at[n]=ot
    for n,td in dead_at.items():
        if n==w: continue   # semantic mismatch day
        i=bisect.bisect_right(T,td)
        prev=S[k][i-1][1].get(n,(None,))[0] if i>0 else None
        for j in range(i,len(T)):
            l=S[k][j][1].get(n,(None,))[0]
            if l is not None and l!=prev and l>=5:
                # trade happened in (T[j-1],T[j]]; minimal delay after obs:
                dmin=(T[j-1]-td).total_seconds()/60 if j>i else 0.0
                for a,b in bins:
                    if a<=dmin<b: cnt[(a,b)][0]+=1; cnt[(a,b)][1]+=l
                if dmin>=5:
                    bycity[slug][0]+=1; bycity[slug][1]+=l; bymonth[d[:7]][0]+=1; bymonth[d[:7]][1]+=l
                    if len(ex)<12: ex.append((slug,d,n,l,round(dmin)))
            if l is not None: prev=l
print('рынков',nm)
print('Сделки в УЖЕ МЁРТВЫХ корзинах (цена >=5¢), по минимальной задержке после времени наблюдения METAR:')
for a,b in bins:
    c=cnt[(a,b)]; print(f'  {a:>3}-{b:<3} мин: {c[0]:4d} сделок-снапшотов, средняя цена {c[1]/max(c[0],1):.0f}¢')
print('по месяцам (>=5 мин):',{m:(v[0],round(v[1]/v[0])) for m,v in sorted(bymonth.items())})
print('по городам (>=5 мин):',sorted(((s,v[0],round(v[1]/v[0])) for s,v in bycity.items()),key=lambda x:-x[1])[:25])
print(ex)
