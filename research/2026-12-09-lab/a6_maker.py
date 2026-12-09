from core import *
import bisect
from collections import defaultdict
res=[k for k in KEYS if winner(k) and k[1]>='2026-10-06']
def run(h_place,h_cancel,strict,improve=0):
    R={'buy':defaultdict(lambda:[0,0,0.0,0]),'sell':defaultdict(lambda:[0,0,0.0,0])}  # bin-> [placed, filled, pnl, wins]
    halves={'buy':[[0,0.0],[0,0.0]],'sell':[[0,0.0],[0,0.0]]}
    for k in res:
        T=times(k); e=end_utc(*k); t0=e-timedelta(hours=h_place); t1=e-timedelta(hours=h_cancel)
        i=bisect.bisect_left(T,t0)
        if i>=len(T) or (T[i]-t0).total_seconds()>3600: continue
        snap=S[k][i][1]; w=winner(k)
        j1=bisect.bisect_right(T,t1)
        for name,(last,bid,ask) in snap.items():
            win=1 if name==w else 0
            for side in ('buy','sell'):
                if side=='buy':
                    if bid is None or not (10<=bid<=85) or ask is None: continue
                    x=min(bid+improve, ask-1)
                else:
                    if ask is None or not (15<=ask<=90) or bid is None: continue
                    x=max(ask-improve, bid+1)
                b=int(x//20); r=R[side][b]; r[0]+=1
                prev=last; filled=False
                for j in range(i+1,j1):
                    l2=S[k][j][1].get(name,(None,None,None))[0]
                    if l2 is not None and l2!=prev:
                        if side=='buy' and (l2<x if strict else l2<=x): filled=True; break
                        if side=='sell' and (l2>x if strict else l2>=x): filled=True; break
                    prev=l2 if l2 is not None else prev
                if filled:
                    pnl=(100*win-x) if side=='buy' else (x-100*win)
                    r[1]+=1; r[2]+=pnl; r[3]+=win
                    hh=halves[side][0 if k[1]<='2026-11-08' else 1]; hh[0]+=1; hh[1]+=pnl
    print(f'\n== выставление за {h_place}ч, снятие за {h_cancel}ч до конца суток, {"строго сквозь цену" if strict else "касание цены"}, улучшение {improve}¢')
    for side in ('buy','sell'):
        tp=sum(r[0] for r in R[side].values()); tf=sum(r[1] for r in R[side].values()); tpn=sum(r[2] for r in R[side].values())
        hv=halves[side]
        print(f' {side}: выставлено {tp}, исполнено {tf} ({100*tf/max(tp,1):.0f}%), P&L {tpn/max(tf,1):+.2f}¢/шт | 1-я пол. {hv[0][0]} {hv[0][1]/max(hv[0][0],1):+.2f} | 2-я пол. {hv[1][0]} {hv[1][1]/max(hv[1][0],1):+.2f}')
        for b in sorted(R[side]):
            r=R[side][b]
            if r[1]>=30: print(f'    цена {b*20}-{b*20+20}: исполнено {r[1]}, побед {100*r[3]/r[1]:.0f}%, P&L {r[2]/r[1]:+.2f}¢/шт')
for hp,hc in ((30,14),(24,12),(36,20),(30,0)):
    run(hp,hc,True)
run(30,14,False)
run(30,14,True,improve=1)
