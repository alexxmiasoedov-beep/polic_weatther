import sys, json, glob, re, pickle, os
sys.path.insert(0,'/tmp/pw_lab'); sys.path.insert(0,'/home/user/polic_weatther')
from core import *
import config, pilot
ST={}
for slug,c in config.CITIES.items(): ST[slug]=(c['station'],'F')
for slug,c in pilot.PILOT_CITIES.items():
    if c.get('station'): ST[slug]=(c['station'],c.get('unit','C'))
for slug,c in json.load(open('/home/user/polic_weatther/observe_stations.json'))['cities'].items(): ST[slug]=(c['station'],c.get('unit','C'))
P='/tmp/pw_lab/metar2.pkl'
if os.path.exists(P): M=pickle.load(open(P,'rb'))
else:
    M={}
    for fn in sorted(glob.glob('/home/user/polic_weatther/metar_data/*.jsonl')):
        for l in open(fn):
            r=json.loads(l)
            if r.get('temp_c') is None: continue
            ot=pts(r['obs_utc']); m=re.search(r' (\d{2})(\d{2})(\d{2})Z ',r.get('raw') or '')
            if m:
                dd,hh,mm=map(int,m.groups())
                for delta in (0,-1,1):
                    c=(ot+timedelta(days=delta)).replace(hour=hh,minute=mm) if (ot+timedelta(days=delta)).day==dd else None
                    if c is not None and abs((c-ot).total_seconds())<3*3600: ot=c; break
            M.setdefault(r['station'],[]).append((ot,pts(r['ts_utc']),float(r['temp_c']),bool(r.get('speci')),r.get('dewp_c')))
    for s in M: M[s].sort()
    pickle.dump(M,open(P,'wb'))
def parse_bucket(name):
    """-> (lo,hi) inclusive in market unit ints; None for open side"""
    nums=[int(x) for x in re.findall(r'-?\d+',name.replace('–','-').replace('−','-'))] if False else None
    s=name.replace('−','-')
    m=re.match(r'^(-?\d+)\s*°[CF] or (below|lower)',s)
    if m: return (None,int(m.group(1)))
    m=re.match(r'^(-?\d+)\s*°[CF] or (higher|above)',s)
    if m: return (int(m.group(1)),None)
    m=re.match(r'^(-?\d+)-(-?\d+)\s*°[CF]',s)
    if m: return (int(m.group(1)),int(m.group(2)))
    m=re.match(r'^(-?\d+)\s*°[CF]$',s)
    if m: return (int(m.group(1)),int(m.group(1)))
    return None
def to_unit(tc,unit):
    import math
    if unit=='F': return int(math.floor(tc*9/5+32+0.5))
    return int(math.floor(tc+0.5))
def bucket_of(val,names):
    for n in names:
        p=parse_bucket(n)
        if not p: continue
        lo,hi=p
        if (lo is None or val>=lo) and (hi is None or val<=hi): return n
    return None
def day_obs(slug,d):
    st,unit=ST[slug]; e=end_utc(slug,d); s=e-timedelta(days=1)
    if st.startswith('K'):
        off=datetime.fromisoformat(d+'T12:00:00').replace(tzinfo=ZoneInfo(TZ[slug])).dst()
        if off: e=e+off; s=s+off
    return [o for o in M.get(st,[]) if s<=o[0]<e], unit
