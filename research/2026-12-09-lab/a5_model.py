from metarlib import *
import json, statistics, math, bisect
from collections import defaultdict
ACT={}
for l in open('/home/user/polic_weatther/calibration/actuals.jsonl'):
    r=json.loads(l)
    for s,v in r['cities'].items():
        a=v.get('actual_max_f') if v.get('actual_max_f') is not None else v.get('actual_max_c')
        if a is not None: ACT[(s,r['date'])]=a
MODELS=['om_best_match','om_ecmwf_ifs025','om_gfs_seamless','om_icon_seamless','om_ecmwf_aifs025_single','om_ukmo_seamless','om_ncep_nbm_conus','nws']
_WT={}
def wx_at(key,h,tol=90):
    if key not in WX: return None
    if key not in _WT: _WT[key]=[pts(t) for t,_ in WX[key]]
    T=_WT[key]; t=end_utc(*key)-timedelta(hours=h); i=bisect.bisect_left(T,t); best=None
    for j in (i-1,i):
        if 0<=j<len(T):
            dt=abs((T[j]-t).total_seconds())/60
            if dt<=tol and (best is None or dt<best[0]): best=(dt,j)
    return None if best is None else WX[key][best[1]][1]
cities=sorted({s for s,_ in WX})
def run(h, verbose=True):
    # per city chronological
    out=[]   # dict per city-day: p{bucket}, snap, winner
    pool=defaultdict(list)  # unit -> list of (date,resid)
    hist=defaultdict(list)  # city -> list of (date, {model:fc}, actual, consensus)
    days=sorted({d for _,d in WX})
    for d in days:
        todays=[]
        for s in cities:
            k=(s,d); wx=wx_at(k,h)
            if not wx or s not in ST: continue
            unit=ST[s][1]
            H=hist[s][-14:]
            corr=[]
            for m in MODELS:
                v=wx.get(m)
                if not isinstance(v,(int,float)): continue
                errs=[a-f[m] for (_,f,a,_) in H if isinstance(f.get(m),(int,float))]
                if len(errs)>=7: corr.append(v+statistics.mean(errs))
            cons=statistics.median(corr) if len(corr)>=3 else None
            todays.append((s,d,wx,cons,unit))
            if cons is None or k not in S or not winner(k): continue
            snap=snap_h(k,h,60)
            if not snap: continue
            rc=[a-c for (_,_,a,c) in hist[s][-30:] if c is not None]
            rp=[r for (dd,r) in pool[unit][-600:]]
            if len(rc)<10 or len(rp)<100: continue
            names=list(snap[1].keys()); p={}
            for n in names: p[n]=0.0
            for R,wgt in ((rc,0.5),(rp,0.5)):
                for r in R:
                    b=bucket_of(int(math.floor(cons+r+0.5)),names)
                    if b: p[b]+=wgt/len(R)
            out.append(dict(slug=s,d=d,p=p,snap=snap[1],w=winner(k),cons=cons,unit=unit))
        for (s,d,wx,cons,unit) in todays:
            a=ACT.get((s,d))
            if a is None: continue
            hist[s].append((d,wx,a,cons))
            if cons is not None: pool[unit].append((d,a-cons))
    return out
def evaluate(out,label,date_from='2026-10-01'):
    out=[o for o in out if o['d']>=date_from]
    # Brier model vs market mid (normalized)
    bm=bk=0;n=0; lead_agree=0; mw=0; kw=0
    for o in out:
        mids={}
        for nme,(last,bid,ask) in o['snap'].items():
            if bid is not None and ask is not None: mids[nme]=(bid+ask)/2
            elif ask is not None: mids[nme]=ask/2
            else: mids[nme]=0
        sm=sum(mids.values()) or 1
        for nme in o['p']:
            y=1.0 if nme==o['w'] else 0.0
            bm+=(o['p'][nme]-y)**2; bk+=(mids[nme]/sm-y)**2
        n+=1
        ml=max(o['p'],key=o['p'].get); kl=max(mids,key=mids.get)
        lead_agree+=(ml==kl); mw+=(ml==o['w']); kw+=(kl==o['w'])
    print(f'{label}: дней {n}; Brier модель {bm/n:.4f} vs рынок {bk/n:.4f}; топ-корзина модели выигрывает {100*mw/n:.1f}%, рынка {100*kw/n:.1f}%, совпадают {100*lead_agree/n:.1f}%')
    for th in (0.05,0.10,0.15,0.20,0.30):
        for blend in (1.0,0.5):
            tr=0;pnl=0;cost=0;wins=0
            half=[0,0.0,0.0],[0,0.0,0.0]
            for o in out:
                for nme,(last,bid,ask) in o['snap'].items():
                    if ask is None or ask<5 or ask>90: continue
                    mid=(bid+ask)/2 if bid is not None else ask
                    pp=blend*o['p'][nme]+(1-blend)*mid/100
                    if pp-ask/100>=th:
                        y=1 if nme==o['w'] else 0
                        tr+=1; pnl+=y*100-ask; cost+=ask; wins+=y
                        hh=half[0] if o['d']<='2026-11-08' else half[1]
                        hh[0]+=1; hh[1]+=y*100-ask; hh[2]+=ask
            if tr: print(f'   θ={th:.2f} blend={blend}: сделок {tr}, попаданий {100*wins/tr:.0f}%, ср.ask {cost/tr:.0f}, P&L {pnl/tr:+.1f}¢/шт, ROI {100*pnl/cost:+.1f}% | 1-я половина {half[0][0]} ROI {100*half[0][1]/max(half[0][2],1):+.1f}% | 2-я {half[1][0]} ROI {100*half[1][1]/max(half[1][2],1):+.1f}%')
for h in (30,24,18):
    o=run(h); evaluate(o,f'h={h}')
