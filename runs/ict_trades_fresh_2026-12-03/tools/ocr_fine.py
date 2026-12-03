import sys,glob,json,re
from rapidocr_onnxruntime import RapidOCR
import ocr_summ as summ
o=RapidOCR()
for spec in sys.argv[1:]:
    tid,a,b=spec.split(':'); a=int(a); b=int(b)
    fs=sorted(glob.glob(f'xv/{tid}/f_*.jpg'))
    print('==',tid)
    for i in range(a,min(b+1,len(fs))):
        r,_=o(fs[i],use_cls=False)
        d={'i':i,'t':[[int(q[0][0]),int(q[0][1]),x] for q,x,c in (r or [])]}
        W=max([t[0] for t in d['t']]+[1])
        hits=[s for x,y,s in d['t'] if (summ.KW.search(s) and len(s)<70 and not re.search(r'FUTURES|Liquidity',s)) or re.search(r'@|ticks?',s)]
        print(f"  f{i:>4} {summ.clock(d):>9}  "+' | '.join(hits)[:260])
