import sys,json,os,subprocess,glob
import numpy as np
from PIL import Image
def prep(tid):
    d=json.load(open(f'tw/{tid}.json'))
    m=[x for x in d['mediaDetails'] if x.get('type')=='video'][0]
    vs=[v for v in m['video_info']['variants'] if v.get('bitrate')]
    v=max(vs,key=lambda v:v['bitrate'])
    out=f'xv/{tid}'; os.makedirs(out,exist_ok=True)
    if not os.path.exists(out+'/v.mp4'):
        subprocess.run(['curl','-sS','-m','300','-o',out+'/v.mp4',v['url']],check=True)
    if not glob.glob(out+'/f_*.jpg'):
        subprocess.run(['ffmpeg','-v','error','-i',out+'/v.mp4','-vf','fps=1','-q:v','3',out+'/f_%04d.jpg'],check=True)
    return out
def pos(img):
    a=np.asarray(img.convert('RGB')).astype(int)
    h,w,_=a.shape
    reg=a[int(h*0.08):int(h*0.87), int(w*0.027):int(w*0.047)]
    r,g,b=reg[...,0],reg[...,1],reg[...,2]
    red=((r>190)&(g<90)&(b<90)).sum(); blue=((b>180)&(r<90)&(g<150)).sum()
    return int(red),int(blue)
def scan(tid):
    out=prep(tid)
    fs=sorted(glob.glob(out+'/f_*.jpg'))
    seq=[]
    for f in fs:
        im=Image.open(f); r,b=pos(im); seq.append('S' if r>40 else ('L' if b>40 else '.'))
    s=''.join(seq)
    print(tid,Image.open(fs[0]).size,len(fs),'frames'); print(s)
    return s
if __name__=='__main__':
    for t in sys.argv[1:]: scan(t)

def key(tid, idx, name=None):
    out=f'xv/{tid}'; fs=sorted(glob.glob(out+'/f_*.jpg'))
    im=Image.open(fs[idx]); w,h=im.size
    L=im.crop((0,0,int(w*0.11),h)); R=im.crop((int(w*0.55),0,w,h))
    c=Image.new('RGB',(L.width+R.width+4,h),'white'); c.paste(L,(0,0)); c.paste(R,(L.width+4,0))
    p=f'{out}/{name or "key_%04d"%idx}.jpg'; c.save(p,quality=88); return p
