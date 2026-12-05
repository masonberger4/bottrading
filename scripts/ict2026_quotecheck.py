"""Check an extract's quotes and timestamps against its transcript.

python scripts/ict2026_quotecheck.py <tx_dir> <extract.md> [more.md ...]
tx_dir is the folder written by `python scripts/ict2026_tx.py dump <tx_dir>`.
A quote is text between straight double quotes; it is split on " ... " and on
bracketed insertions like [encroachment], and every piece of four words or more
must occur in the transcript (case and punctuation ignored). Every h:mm:ss in
the extract must be a block start in the transcript, or lie inside the video.
Text inside [chart ...] brackets is skipped: it holds on-screen labels and frame
times, which are not spoken, so keep quoted on-screen text inside those brackets.
"""
import re, sys, os

def norm(s):
    s = s.replace('&gt;', '>').replace('&amp;', '&').lower()
    s = re.sub(r"[^a-z0-9 ]+", ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def secs(t):
    h, m, s = t.split(':')
    return int(h) * 3600 + int(m) * 60 + int(s)

def main():
    tx_dir, files = sys.argv[1], sys.argv[2:]
    bad = 0
    for f in files:
        vid = os.path.basename(f)[:3]
        p = os.path.join(tx_dir, vid + '.txt')
        if not os.path.exists(p) or os.path.getsize(p) == 0:
            print(f'{vid}: no transcript (silent), skipped'); continue
        raw = open(p, encoding='utf-8').read()
        starts = re.findall(r'^\[(\d:\d\d:\d\d)\]', raw, flags=re.M)
        tx = norm(re.sub(r'^\[\d:\d\d:\d\d\]', ' ', raw, flags=re.M))
        body = open(f, encoding='utf-8').read().split('<!-- DRAFT ONLY')[0]
        body = re.sub(r'\[chart[^\]\n]*\]', ' ', body)
        nq = nb = 0
        for q in re.findall(r'"([^"\n]*)"', body):
            for piece in re.split(r'\s*\.\.\.\s*|\[[^\]]*\]', q):
                piece = norm(piece)
                if len(piece.split()) < 4: continue
                nq += 1
                if piece not in tx:
                    nb += 1; print(f'{vid}: quote not found: {piece[:90]}')
        last = secs(starts[-1]) + 60
        nt = 0
        for t in set(re.findall(r'\b\d:\d\d:\d\d\b', body)):
            if t not in starts:
                nt += 1
                if secs(t) > last: nb += 1; print(f'{vid}: time past the end: {t}')
        print(f'{vid}: {nq} quote pieces checked, {nb} problems; {nt} times are not block starts')
        bad += nb
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
