"""Contact sheets of saved video frames. Read-only on the frames; writes only <OUT>/<tag>N.jpg (overwritten).
Laptop (device_bash, as $HOME/sheet.py): the defaults below. Cloud: unpack a batch tar from
/mnt/project-files/mentorship/model_2026/frames/ to local disk and set FRAMES_ROOT (and SHEETS_OUT, default
<FRAMES_ROOT>/_sheets), e.g. FRAMES_ROOT=/tmp/frames python3 docs/model_2026/sheet.py list 098
  python3 sheet.py list NNN [gap_s=8]
  python3 sheet.py sheet NNN "m:ss m:ss ..." [cols=2] [cellw=768] [tag=s]     (cols=1 cellw=1280: one full frame per file)
  python3 sheet.py crop NNN m:ss x0 y0 x1 y1 [scale=2] [tag=c]                (zoom on a region of one frame; x,y in frame pixels)
"""
import sys, os, glob
from PIL import Image, ImageDraw
ROOT = os.environ.get("FRAMES_ROOT") or os.path.expanduser("~/mnt/bottrading/data/ict_frames/PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-")
OUT = os.environ.get("SHEETS_OUT") or (os.path.join(os.environ["FRAMES_ROOT"], "_sheets") if os.environ.get("FRAMES_ROOT")
                                       else os.path.expanduser("~/mnt/bottrading/data/ict_frames/_outline_sheets"))
def sec(f):
    s = f[1:-5]; return int(s[0:2]) * 3600 + int(s[2:4]) * 60 + float(s[4:])
def ptime(x):
    p = [float(v) for v in x.split(":")]
    while len(p) < 3: p.insert(0, 0.0)
    return p[0] * 3600 + p[1] * 60 + p[2]
def fmt(t):
    t = int(t); return "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60)
def frames(n):
    d = glob.glob(os.path.join(ROOT, "%03d_*" % int(n)))[0]
    return d, sorted((sec(f), f) for f in os.listdir(d) if f.endswith(".webp"))
def collapse(fr, gap):
    out = []
    for t, f in fr:
        if not out or t - out[-1][0] >= gap: out.append((t, f))
    return out
cmd = sys.argv[1]
if cmd == "list":
    d, fr = frames(sys.argv[2]); gap = float(sys.argv[3]) if len(sys.argv) > 3 else 8
    c = collapse(fr, gap)
    print(len(fr), "frames,", len(c), "after collapse:", " ".join(fmt(t) for t, _ in c))
elif cmd == "sheet":
    d, fr = frames(sys.argv[2]); want = [ptime(x) for x in sys.argv[3].split()]
    cols = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    cw = int(sys.argv[5]) if len(sys.argv) > 5 else 768
    tag = sys.argv[6] if len(sys.argv) > 6 else "s"
    pick = []
    for w in want:
        c = [x for x in fr if x[0] <= w + 3]
        x = c[-1] if c else fr[0]
        if x not in pick: pick.append(x)
    per = cols * 3 if cols > 1 else 1
    k = 0
    os.makedirs(OUT, exist_ok=True)
    for i in range(0, len(pick), per):
        grp = pick[i:i + per]; k += 1
        ims = [Image.open(os.path.join(d, f)).convert("RGB") for _, f in grp]
        w0, h0 = ims[0].size; ch = int(cw * h0 / w0)
        rows = (len(grp) + cols - 1) // cols
        sh = Image.new("RGB", (cw * cols, ch * rows), "black")
        for j, im in enumerate(ims):
            im = im.resize((cw, ch), Image.LANCZOS)
            dr = ImageDraw.Draw(im); lab = fmt(grp[j][0])
            dr.rectangle([0, 0, 8 * len(lab) + 8, 16], fill="yellow"); dr.text((4, 2), lab, fill="black")
            sh.paste(im, ((j % cols) * cw, (j // cols) * ch))
        p = os.path.join(OUT, "%s%d.jpg" % (tag, k)); sh.save(p, quality=82)
        print(os.path.basename(p), sh.size, " ".join(fmt(t) for t, _ in grp))
elif cmd == "crop":
    d, fr = frames(sys.argv[2]); w = ptime(sys.argv[3])
    c = [x for x in fr if x[0] <= w + 3]; t, f = c[-1] if c else fr[0]
    box = [int(v) for v in sys.argv[4:8]]
    sc = float(sys.argv[8]) if len(sys.argv) > 8 else 2
    tag = sys.argv[9] if len(sys.argv) > 9 else "c"
    im = Image.open(os.path.join(d, f)).convert("RGB").crop(box)
    im = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)), Image.LANCZOS)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "%s.png" % tag); im.save(p)
    print(os.path.basename(p), im.size, fmt(t))
