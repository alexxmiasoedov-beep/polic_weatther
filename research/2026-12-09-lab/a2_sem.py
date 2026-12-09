from metarlib import *
from collections import defaultdict
agg=defaultdict(lambda:[0,0,0,0])
bad=[]
for k in KEYS:
    slug,d=k
    if slug not in ST or d<'2026-10-08' or not winner(k): continue
    obs,unit=day_obs(slug,d)
    if len(obs)<18: continue
    names=list(S[k][-1][1].keys()); w=winner(k)
    mx_all=max(o[2] for o in obs); rt=[o for o in obs if not o[3]]; mx_rt=max(o[2] for o in rt) if rt else None
    a=agg[slug]; a[0]+=1
    b1=bucket_of(to_unit(mx_all,unit),names); b2=bucket_of(to_unit(mx_rt,unit),names) if mx_rt is not None else None
    a[1]+= (b1==w); a[2]+=(b2==w)
    pw=parse_bucket(w)
    # direction of miss for routine
    if b2!=w and pw:
        v=to_unit(mx_rt,unit); a[3]+= 1 if (pw[0] is not None and v<pw[0]) else -1
        bad.append((slug,d,w,v,to_unit(mx_all,unit)))
tot=[0,0,0]
for s,a in sorted(agg.items()):
    tot[0]+=a[0];tot[1]+=a[1];tot[2]+=a[2]
    print(f'{s:14s} {ST[s][0]} {ST[s][1]} дней {a[0]:3d}  все obs {100*a[1]/a[0]:5.1f}%  только routine {100*a[2]/a[0]:5.1f}%  перекос {a[3]:+d}')
print('ИТОГО',tot, '%.1f%% / %.1f%%'%(100*tot[1]/tot[0],100*tot[2]/tot[0]))
print(bad[:25])
