import glob, json, pickle, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,'/home/user/polic_weatther')
import config, pilot, lazy
ROOT=Path('/home/user/polic_weatther')
S=defaultdict(list)   # (slug,date)-> [(ts,{bucket:(last,bid,ask)})]
WX=defaultdict(list)  # (slug,date)-> [(ts,wx)]
def bk(bs): return {b['bucket']:(b.get('last'),b.get('bid'),b.get('ask')) for b in bs}
for fn in glob.glob(str(ROOT/'observe_data'/'*.jsonl')):
    d=Path(fn).stem
    for line in open(fn,encoding='utf-8'):
        s=json.loads(line)
        for slug,c in s['cities'].items():
            S[(slug,d)].append((s['ts_utc'],bk(c['buckets'])))
for fn in glob.glob(str(ROOT/'data'/'*.jsonl')):
    for line in open(fn,encoding='utf-8'):
        s=json.loads(line); d=s.get('market_date') or Path(fn).stem
        for slug,c in s['cities'].items():
            pm=c.get('polymarket') or {}
            if pm.get('buckets'): S[(slug,d)].append((s['ts_utc'],bk(pm['buckets'])))
            if c.get('wx'): WX[(slug,d)].append((s['ts_utc'],c['wx']))
for fn in glob.glob(str(ROOT/'pilot_data'/'*.jsonl')):
    for line in open(fn,encoding='utf-8'):
        r=json.loads(line)
        if r.get('pm',{}).get('buckets'): S[(r['city'],r['market_date'])].append((r['ts_utc'],bk(r['pm']['buckets'])))
        if r.get('wx'): WX[(r['city'],r['market_date'])].append((r['ts_utc'],r['wx']))
for k in S: S[k].sort(key=lambda t:t[0])
for k in WX: WX[k].sort(key=lambda t:t[0])
tz={}
for (slug,d) in S:
    if slug not in tz: tz[slug]=str(lazy.tz_of(slug))
pickle.dump({'S':dict(S),'WX':dict(WX),'tz':tz},open('/tmp/pw_lab/all.pkl','wb'))
print('markets',len(S),'cities',len(tz))
import collections
n=collections.Counter(s for s,_ in S); print(sorted(n.items(),key=lambda x:-x[1]))
# bid/ask availability by month
av=collections.defaultdict(lambda:[0,0])
for (slug,d),snaps in S.items():
    for ts,b in snaps[::20]:
        m=d[:7]; av[m][1]+=1
        if any(v[1] is not None for v in b.values()): av[m][0]+=1
print({m:(a,b) for m,(a,b) in sorted(av.items())})
# snapshot cadence
import statistics
for m in ('2026-09','2026-10','2026-11','2026-12'):
    L=[len(v) for (s,d),v in S.items() if d.startswith(m)]
    print(m,'markets',len(L),'median snaps',statistics.median(L) if L else None)
