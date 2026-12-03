import sys,glob,os,json
os.environ['OMP_NUM_THREADS']='1'
from rapidocr_onnxruntime import RapidOCR
o=RapidOCR(intra_op_num_threads=1,inter_op_num_threads=1)
step=int(sys.argv[1]); 
for t in sys.argv[2:]:
    out=f'ocr/{t}.jsonl'
    if os.path.exists(out): continue
    fs=sorted(glob.glob(f'xv/{t}/f_*.jpg'))
    if not fs: continue
    with open(out+'.tmp','w') as w:
        st=step if len(fs)<=200 else 2*step
        for i in range(0,len(fs),st):
            try: r,_=o(fs[i],use_cls=False)
            except Exception as e: r=None
            w.write(json.dumps({'i':i,'t':[[int(b[0][0]),int(b[0][1]),x] for b,x,c in (r or [])]})+'\n')
    os.rename(out+'.tmp',out)
