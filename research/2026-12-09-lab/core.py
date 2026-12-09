import pickle, bisect
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
D=pickle.load(open('/tmp/pw_lab/all.pkl','rb'))
S,WX,TZ=D['S'],D['WX'],D['tz']
def pts(ts): return datetime.strptime(ts[:19],'%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)
def end_utc(slug,d):
    y,m,dd=map(int,d.split('-'))
    return (datetime(y,m,dd,tzinfo=ZoneInfo(TZ[slug]))+timedelta(days=1)).astimezone(timezone.utc)
_W={}
def winner(key):
    if key in _W: return _W[key]
    snaps=S[key]; w=None
    for ts,b in reversed(snaps[-6:]):
        c=[k for k,v in b.items() if (v[0] or 0)>=97 or (v[1] or 0)>=95]
        if len(c)==1: w=c[0]; break
    # must be after end of day - 6h at least
    if w is not None:
        if pts(snaps[-1][0]) < end_utc(*key)-timedelta(hours=8): w=None
    _W[key]=w; return w
_T={}
def times(key):
    if key not in _T: _T[key]=[pts(t) for t,_ in S[key]]
    return _T[key]
def snap_at(key,t,tol_min=40):
    T=times(key); i=bisect.bisect_left(T,t)
    best=None
    for j in (i-1,i):
        if 0<=j<len(T):
            dt=abs((T[j]-t).total_seconds())/60
            if dt<=tol_min and (best is None or dt<best[0]): best=(dt,j)
    return None if best is None else S[key][best[1]]
def snap_h(key,h,tol_min=40): return snap_at(key,end_utc(*key)-timedelta(hours=h),tol_min)
KEYS=sorted(S)
