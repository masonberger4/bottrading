import sys,re,glob,os
sys.path.insert(0,'scripts')
import caption_check as cc
PL={'s26':'PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-','l25':'PLVgHx4Z63paYf6xk2a8KKuf2CYJ8SX0Wy','m24':'PLVgHx4Z63paaM41aubnHOmqfeNjSAoBCV','fresh':'fresh_2026-12-03'}
rx=re.compile(r"(\bI (went|got|was|am|'m) (short|long)|\bI (shorted|sold short|bought|sold|entered|took|covered)|went (short|long)|my (entry|entries|fill|short|long|stop|limit|position)|got filled|filled (at|me)|entered|(short|long|entry|in) (was |is )?(at|from) \d|stopped (me )?out|first partial|contracts?\b|\b\d{1,2}:\d{2}\b|o'clock|\b(a|p)\.?m\b)",re.I)
def run(key,maxn=14,extra=None,width=210):
    s,n=key.split('-',1)
    pat=f"data/ict_captions/{PL[s]}/{n}_*.vtt" if s!='fresh' else f"data/ict_captions/{PL[s]}/{n}*.vtt"
    fs=glob.glob(pat)
    if not fs: print('no caption',key); return
    cs=cc.cues(fs[0])
    r=re.compile(extra,re.I) if extra else rx
    out=[(t,x) for t,x in cs if r.search(x)]
    print(f"== {key} cues={len(cs)} len={cc.fmt(cs[-1][0]) if cs else 0} hits={len(out)}")
    step=max(1,len(out)//maxn) if not extra else 1
    for t,x in out[::step][:maxn if not extra else 40]: print(f"  [{cc.fmt(t)}] {x[:width]}")
if __name__=='__main__':
    for k in sys.argv[1].split(','): run(k, int(sys.argv[2]) if len(sys.argv)>2 else 14, sys.argv[3] if len(sys.argv)>3 else None)
