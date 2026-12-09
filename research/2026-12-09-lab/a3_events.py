from metarlib import *
import bisect, pickle
EXCL={'denver','hong-kong'}
EV=[]
for k in KEYS:
    slug,d=k
    if slug not in ST or slug in EXCL or d<'2026-10-08' or not winner(k): continue
    obs,unit=day_obs(slug,d)
    obs=[o for o in obs if not o[3]]          # routine only
    if len(obs)<18: continue
    names=list(S[k][-1][1].keys()); w=winner(k); tz=ZoneInfo(TZ[slug]); T=times(k); e=end_utc(slug,d)
    rm=None; rmb=None; t_max=None; prev=None
    for (ot,ft,tc,sp,dw) in obs:
        v=to_unit(tc,unit); newb=False
        if rm is None or v>rm:
            rm=v; t_max=ot; b=bucket_of(v,names)
            if b!=rmb: newb=(rmb is not None); rmb=b
        # decision time: snapshot after fetch ts
        know=max(ft,ot)
        i=bisect.bisect_left(T,know)
        if i>=len(T) or (T[i]-know).total_seconds()>20*60: prev=tc; continue
        snap=S[k][i][1]
        lead=max(snap.items(),key=lambda kv:(kv[1][1] or 0, kv[1][0] or 0))[0]
        q=snap.get(rmb,(None,None,None))
        pr=parse_bucket(rmb) if rmb else None
        dead=[(n,vv[1]) for n,vv in snap.items() if parse_bucket(n) and parse_bucket(n)[1] is not None and parse_bucket(n)[1]<rm and (vv[1] or 0)>=2]
        # next bucket up
        up=None
        if pr and pr[1] is not None: up=bucket_of(pr[1]+1,names)
        qu=snap.get(up,(None,None,None)) if up else (None,None,None)
        EV.append(dict(slug=slug,d=d,unit=unit,lh=ot.astimezone(tz).hour+ot.astimezone(tz).minute/60,obs=ot,t=T[i],lag=(T[i]-ot).total_seconds()/60,
            cur=v,rm=rm,drop_c=None,tc=tc,prev=prev,newb=newb,mb=rmb,lead=lead,ask=q[2],bid=q[1],last=q[0],win=(rmb==w),w=w,
            hsm=(ot-t_max).total_seconds()/3600,dead=dead,up=up,up_ask=qu[2],up_bid=qu[1],up_win=(up==w),lead_bid=snap[lead][1],lead_ask=snap[lead][2],lead_win=(lead==w),hleft=(e-T[i]).total_seconds()/3600))
        prev=tc
pickle.dump(EV,open('/tmp/pw_lab/ev.pkl','wb'))
print(len(EV), len({(e['slug'],e['d']) for e in EV}))
import statistics
print('lag obs->decision snapshot, min: median',statistics.median(e['lag'] for e in EV))
