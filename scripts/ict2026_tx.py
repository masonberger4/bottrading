"""Compact timestamped transcripts for the 2026 SMC lecture playlist (outline work, docs/model_2026/).

  python scripts/ict2026_tx.py dump <out-dir>          write NNN.txt for every video (one [h:mm:ss] block per ~30 s)
  python scripts/ict2026_tx.py show NNN [from] [to]    print one video, optionally only between two times
  python scripts/ict2026_tx.py find NNN|all "<regex>"  search with times

Uses caption_check.cues() (de-duplicated YouTube auto captions). Reading aid only; no model code.
"""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caption_check as cc

PL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "ict_captions", "PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-")

def path(n):
    g = glob.glob(os.path.join(PL, "%03d_*.vtt" % int(n)))
    if not g: raise SystemExit("no caption file for %s" % n)
    return g[0]

def blocks(n, step=30):
    cur = None; buf = []; out = []
    for t, txt in cc.cues(path(n)):
        b = t // step
        if b != cur:
            if buf: out.append((start, " ".join(buf)))
            buf = []; cur = b; start = t
        buf.append(txt)
    if buf: out.append((start, " ".join(buf)))
    return out

def fmt(t):
    return "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60)

def main(a):
    if a[0] == "dump":
        os.makedirs(a[1], exist_ok=True)
        for f in sorted(glob.glob(os.path.join(PL, "*.vtt"))):
            n = os.path.basename(f)[:3]
            bl = blocks(n)
            with open(os.path.join(a[1], n + ".txt"), "w") as fh:
                for t, s in bl: fh.write("[%s] %s\n" % (fmt(t), s))
    elif a[0] == "show":
        lo = cc.secs(a[2]) if len(a) > 2 else 0
        hi = cc.secs(a[3]) if len(a) > 3 else 10 ** 9
        for t, s in blocks(a[1]):
            if lo - 30 <= t <= hi: print("[%s] %s" % (fmt(t), s))
    elif a[0] == "find":
        rx = re.compile(a[2], re.I)
        vids = [os.path.basename(f)[:3] for f in sorted(glob.glob(os.path.join(PL, "*.vtt")))] if a[1] == "all" else [a[1]]
        for n in vids:
            for t, s in blocks(n, 20):
                if rx.search(s): print("%s [%s] %s" % (n, fmt(t), s))

if __name__ == "__main__":
    main(sys.argv[1:])
