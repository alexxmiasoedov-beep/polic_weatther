import pickle, sys
from collections import defaultdict
EV=pickle.load(open('/tmp/pw_lab/ev.pkl','rb'))
SPLIT='2026-11-12'
TR=[e for e in EV if e['d']<=SPLIT]; TE=[e for e in EV if e['d']>SPLIT]
print('train ev',len(TR),'markets',len({(e['slug'],e['d']) for e in TR}),'| test ev',len(TE),'markets',len({(e['slug'],e['d']) for e in TE}))
def dead_stats(E,name,minbid=5):
    seen=set(); n=0; tot=0; lost=0; L=[]
    for e in E:
        for (b,bid) in e['dead']:
            if bid>=minbid and (e['slug'],e['d'],b) not in seen:
                seen.add((e['slug'],e['d'],b)); n+=1
                won=(b==e['w']); pnl=(bid-100) if won else bid
                tot+=pnl; lost+=won; L.append((e['slug'],e['d'],b,bid,round(e['lh'],1),e['rm'],won))
    print(f'{name}: мёртвых корзин с bid>={minbid}: {n}, средний P&L {tot/max(n,1):+.1f}¢/шт, «мёртвая» выиграла {lost}')
    return L
for mb in (3,5,10,20,40):
    dead_stats(TR,'TRAIN',mb)
L=dead_stats(TR,'TRAIN',20)
c=defaultdict(int)
for x in L: c[x[0]]+=1
print(sorted(c.items(),key=lambda x:-x[1]))
print([x for x in L if x[-1]][:20])
print(L[:12])
