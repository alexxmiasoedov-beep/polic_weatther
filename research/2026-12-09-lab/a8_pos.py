from metarlib import *
from collections import defaultdict
US={'atlanta','austin','houston','los-angeles','miami','seattle','san-francisco','dallas','chicago','nyc','denver'}
res=[k for k in KEYS if winner(k) and k[1]>='2026-10-06']
def order(names):
    P=[(parse_bucket(n),n) for n in names]
    P=[(p,n) for p,n in P if p]
    return [n for p,n in sorted(P,key=lambda x:(x[0][0] if x[0][0] is not None else -999))]
for grp,name in ((True,'США (°F)'),(False,'остальные (°C)')):
    for h in (30,24,18,14):
        st=defaultdict(lambda:[0,0,0.0,0.0,0,0.0, 0,0.0,0,0.0])
        for k in res:
            if (k[0] in US)!=grp: continue
            s=snap_h(k,h)
            if not s: continue
            b=s[1]; names=order(list(b)); w=winner(k)
            mids={n:((b[n][1] or 0)+(b[n][2] if b[n][2] is not None else 0))/2 for n in names}
            lead=max(names,key=lambda n:mids[n]); li=names.index(lead)
            if w not in names: continue
            half=0 if k[1]<='2026-11-08' else 1
            for off in (-2,-1,0,1,2):
                i=li+off
                if not (0<=i<len(names)): continue
                n=names[i]; last,bid,ask=b[n]; win=1 if n==w else 0
                x=st[off]; x[0]+=1; x[1]+=win
                if ask is not None and 3<=ask<=95:
                    x[4]+=1; x[2]+=ask; x[5]+=100*win-ask; x[6+2*half]+=1; x[7+2*half]+=100*win-ask
                if bid is not None: x[3]+=bid
        print(f'\n{name}, h={h}: позиция относительно лидера | n | побед% | ср.bid | ср.ask | EV покупки по ask ¢/шт (1-я пол. / 2-я пол.)')
        for off in (-2,-1,0,1,2):
            x=st[off]
            if x[4]<30: continue
            print(f'   {off:+d}: n={x[0]:4d} win {100*x[1]/x[0]:5.1f}%  bid {x[3]/x[0]:5.1f}  ask {x[2]/x[4]:5.1f}  EV {x[5]/x[4]:+5.2f}  ({x[7]/max(x[6],1):+.2f} / {x[9]/max(x[8],1):+.2f})')
