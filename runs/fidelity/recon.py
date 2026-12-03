import sys; sys.path.insert(0,'runs/loop')
import xmkt as X, pandas as pd, numpy as np
def load(s):
    if s=='ESraw':
        d=pd.read_parquet('/mnt/project-files/mentorship/data/fixed_roll_2026-11-10/ES_1min_dbraw.parquet'); return d
    return X.load(s)
def cands(s,dt,side,E,tolE,S=None,frac=0.618,start_prev='17:00',n=6,O=None,EN=None):
    d=load(s); tz=d.index.tz
    a=pd.Timestamp(dt,tz=tz)-pd.Timedelta(hours=7); b=pd.Timestamp(dt+' 11:00',tz=tz)
    x=d[a:b-pd.Timedelta(minutes=1)]
    x5=x.resample('5min',label='left').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()
    H=(x5.high if side>0 else -x5.low).to_numpy(); L=(x5.low if side>0 else -x5.high).to_numpy(); T=x5.index
    Eu=E*side; out=[]
    w0=pd.Timestamp(dt+' 08:30',tz=tz)
    x1=d[w0:b-pd.Timedelta(minutes=1)]
    for p in range(len(T)):
        for q in range(p+1,len(T)):
            if L[p+1:q+1].min()<L[p]: break
            if H[q]<H[p:q+1].max() : continue
            if H[q]<=H[p:q].max(): continue
            h=H[q]-L[p]; lvl=H[q]-frac*h
            if abs(lvl-Eu)>tolE: continue
            # fill after q in window, before H[q] exceeded
            after=d[max(T[q]+pd.Timedelta(minutes=5),w0):b-pd.Timedelta(minutes=1)]
            lo=(after.low if side>0 else -after.high); hi=(after.high if side>0 else -after.low)
            brk=hi[hi>H[q]].index.min(); fl=lo[lo<=Eu].index.min()
            if pd.isna(fl) or (not pd.isna(brk) and brk<fl): continue
            sc=abs(lvl-Eu)+(abs(L[p]-O*side) if O else 0)+(abs(H[q]-EN*side) if EN else 0)
            out.append((sc,T[p].strftime('%d %H:%M'),round(L[p]*side,5),T[q].strftime('%d %H:%M'),round(H[q]*side,5),round(lvl*side,5),fl.strftime('%H:%M'),q-p))
    out.sort()
    for o in out[:n]: print('   ',o)
if __name__=='__main__':
    R=[(1,'AUDUSD','2020-05-07',1,0.6450,0.0002,0.64347,0.64740),
    (2,'USDJPY','2020-05-08',1,106.315,0.02,None,None),
    (6,'WTIUSD','2020-05-13',1,25.91,0.06,25.69,26.22),
    (10,'AUDUSD','2020-05-20',1,0.65776,0.00015,0.65716,0.65874),
    (11,'USDCAD','2020-05-21',1,1.39032,0.0002,1.38964,1.39143),
    (13,'USDCAD','2020-05-26',-1,1.38337,0.0002,1.38475,1.38115),
    (14,'GBPUSD','2020-05-27',-1,1.22681,0.0002,None,None),
    (15,'AUDUSD','2020-05-28',1,0.6619,0.0002,None,None),
    (15.2,'AUDUSD','2020-05-28',1,0.6639,0.0002,None,None),
    (16,'WTIUSD','2020-05-29',1,32.75,0.06,None,33.10),
    (17,'GBPUSD','2020-06-01',1,1.2388,0.0002,1.2376,1.2403),
    (19,'USDJPY','2020-06-03',1,108.70,0.02,None,None),(19,'USDJPY','2020-06-04',1,108.70,0.02,None,None),
    (20,'EURUSD','2020-06-04',1,1.1250,0.0004,1.1221,1.1297)]
    for v,s,dt,side,E,tol,O,EN in R:
        print(v,s,dt); cands(s,dt,side,E,tol,O=O,EN=EN)
