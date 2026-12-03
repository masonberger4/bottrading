"""Caption lookup + note timestamp checks for the extraction audit.

  python caption_check.py quotes notes <notes-dir> <captions-dir> [...pairs]   are the quoted words really in that video's captions?
  python caption_check.py quotes evidence <captions-dir> [...]                 same for mentorship/scorecard/evidence.csv
  python caption_check.py show <caption-file> <h:mm:ss|mm:ss> [before_s] [after_s]   print caption text around a time
  python caption_check.py find <caption-file> <regex>                                 grep cues, with times
  python caption_check.py check <notes-dir> <captions-dir> [...pairs]                 note timestamps vs caption length
  python caption_check.py jargon <captions-dir> [...]                                 count known mis-heard ICT terms

Caption files are either "[hh:mm:ss] text" lines (data/mentorship/captions) or YouTube .vtt
(data/ict_captions/<playlist>/). YouTube auto .vtt repeats each line 2-3 times; cues() de-duplicates.
"""
import re, sys, os, glob, collections

TS = re.compile(r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})")

def secs(s):
    m = TS.search(s)
    if not m: raise ValueError(s)
    h, mi, se = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(se)

def fmt(t):
    return "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60)

def cues(path):
    """-> list of (start_seconds, text), de-duplicated."""
    out = []
    raw = open(path, encoding="utf-8", errors="replace").read()
    if path.endswith(".vtt"):
        t = None; last = None
        for line in raw.splitlines():
            m = re.match(r"(\d\d):(\d\d):(\d\d)\.\d+ -->", line)
            if m:
                t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]); continue
            if t is None: continue
            txt = re.sub(r"<[^>]+>", "", line).strip()
            if not txt or txt == last: continue
            last = txt
            out.append((t, txt))
    else:
        for line in raw.splitlines():
            m = re.match(r"\[(\d\d):(\d\d):(\d\d)\]\s*(.*)", line)
            if m: out.append((int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), m[4]))
    return out

def show(path, when, before=45, after=90):
    t0 = secs(when)
    cur = None; buf = []
    for t, txt in cues(path):
        if t0 - before <= t <= t0 + after:
            b = t // 15
            if b != cur:
                if buf: print(" ".join(buf))
                buf = ["[%s]" % fmt(t)]; cur = b
            buf.append(txt)
    if buf: print(" ".join(buf))

def find(path, pat):
    rx = re.compile(pat, re.I)
    c = cues(path)
    for i, (t, txt) in enumerate(c):
        if rx.search(txt):
            print("[%s] %s" % (fmt(t), " ".join(x for _, x in c[max(0, i - 1):i + 3])))

def vid_id(name):
    """video id embedded in a notes/captions file name (11 chars after the index prefix)."""
    base = os.path.basename(name)
    base = re.sub(r"\.en\.vtt$|\.txt$|\.md$|_part[AB]$", "", re.sub(r"_part[AB]\.md$", "", base))
    m = re.match(r"[A-Za-z0-9]+?_(?:\d+_)?(.{11})$", base)
    return m[1] if m else None

def check(pairs):
    capidx = {}
    for _, cd in pairs:
        for f in glob.glob(os.path.join(cd, "*")):
            v = vid_id(f)
            if v: capidx[v] = f
    print("notes_dir,notes,no_caption_file,empty_caption,bullets_with_time,times_past_end,chart_tagged_bullets,notes_saying_captions_only")
    bad = []
    for nd, _ in pairs:
        n = nocap = empty = bt = past = chart = conly = 0
        for f in sorted(glob.glob(os.path.join(nd, "*.md"))):
            if os.path.basename(f) in ("PROMPT.md", "BATCH.md"): continue
            n += 1
            txt = open(f, encoding="utf-8", errors="replace").read()
            if re.search(r"captions? only|caption-only|from captions", txt[:1500], re.I): conly += 1
            cf = capidx.get(vid_id(f))
            if not cf: nocap += 1; continue
            c = cues(cf)
            end = c[-1][0] if c else 0
            if len(c) < 5: empty += 1
            for line in txt.splitlines():
                if not line.lstrip().startswith(("-", "*")) and not re.match(r"\s*\d+\.", line): continue
                if "[chart]" in line: chart += 1
                ts = [secs(m.group(0)) for m in re.finditer(r"~\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})", line)]
                if not ts: continue
                bt += 1
                if end and max(ts) > end + 120:
                    past += 1; bad.append((f, fmt(max(ts)), fmt(end)))
        print(",".join(map(str, (nd, n, nocap, empty, bt, past, chart, conly))))
    for b in bad[:40]: print("PAST_END", *b)

JARGON = collections.OrderedDict([
    # heard-as pattern -> what ICT said
    (r"\bbizz?[iy]e?s?\b", "BISI (heard as bizzy/bisi)"),
    (r"\bcyb[iy]e?s?\b|\bsibby\b|\bsibi\b", "SIBI (heard as cybie/sibi)"),
    (r"\bfair value gas\b|\bfair valley\b|\bfair value cap\b", "fair value gap"),
    (r"\bo\.?t\.?e\b|\boat\b|\bote\b", "OTE (optimal trade entry)"),
    (r"\bconsequen[tc]e? encroachment\b|\bconsequent approachment\b|\bconsequent encouragement\b", "consequent encroachment"),
    (r"\bmidnight opening? price\b", "midnight opening price"),
    (r"\bturtle ?soup\b|\bturtle suit\b", "turtle soup"),
    (r"\bjudas\b|\bjudea?s swing\b", "Judas swing"),
    (r"\bbreak(er)? ?away gap\b", "breakaway gap"),
    (r"\bsmt\b|\bs&t\b|\bsnt\b|\bsmp divergence\b", "SMT"),
    (r"\bnew week opening gap\b|\bnwog\b|\bn wog\b|\bend wog\b|\bnew wog\b", "NWOG"),
    (r"\bndog\b|\bend dog\b|\bn dog\b|\bnew dog\b", "NDOG"),
    (r"\bdisplay ?cement\b|\bthis placement\b|\bdis placement\b", "displacement (mis-heard)"),
    (r"\bdisplacement\b", "displacement (correct)"),
    (r"\bin ?balanc", "imbalance (mis-heard 'in balance')"),
    (r"\bimbalanc", "imbalance (correct)"),
    (r"\border ?blog\b|\border black\b|\bauto block\b|\bor the block\b", "order block (mis-heard)"),
    (r"\border ?block", "order block (correct)"),
    (r"\bmitigation black\b|\bmedication block\b", "mitigation block (mis-heard)"),
    (r"\bcell[- ]?side\b|\bsale side\b|\bcellside\b", "sell-side (mis-heard)"),
    (r"\bsell[- ]?side\b", "sell-side (correct)"),
    (r"\bby[- ]?side\b|\bbye side\b", "buy-side (mis-heard)"),
    (r"\bbuy[- ]?side\b", "buy-side (correct)"),
    (r"\bvolume and balance\b", "volume imbalance (mis-heard)"),
    (r"\bpremium this count\b|\bthis count\b", "discount (mis-heard)"),
])

def jargon(dirs):
    print("captions_dir,term,cues")
    for d in dirs:
        cnt = collections.Counter()
        for f in glob.glob(os.path.join(d, "*")):
            if not f.endswith((".vtt", ".txt")): continue
            for _, txt in cues(f):
                low = txt.lower()
                for pat, name in JARGON.items():
                    if re.search(pat, low): cnt[name] += 1
        for name in JARGON.values():
            if cnt[name]: print("%s,%s,%d" % (os.path.basename(d.rstrip("/")), name, cnt[name]))

def norm(s):
    s = s.lower().replace("&nbsp;", " ").replace("&amp;", "&")
    s = re.sub(r"\[[^\]]*\]", " ", s)          # [our insertions] inside a quote
    return re.sub(r"[^a-z0-9 ]+", " ", s).split()

def grams(words, n=3):
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}

class _Q:
    """quoted spans, paired left to right within one line (a quote never spans lines)."""
    @staticmethod
    def finditer(text):
        for line in text.splitlines():
            for m in re.finditer(r'["\u201c]([^"\u201c\u201d]*)["\u201d]', line):
                if len(m[1]) >= 12: yield m
QUOTE = _Q

def quote_score(quote, capgrams):
    """share of the quote's word 3-grams found in the captions; each '...' piece scored separately, worst piece wins."""
    worst = None
    for piece in re.split(r"\.\.\.|\u2026", quote):
        w = norm(piece)
        if len(w) < 5: continue
        g = grams(w)
        sc = len(g & capgrams) / len(g)
        worst = sc if worst is None else min(worst, sc)
    return worst

def cap_index(dirs):
    idx = {}
    for d in dirs:
        for f in glob.glob(os.path.join(d, "*")):
            if f.endswith((".vtt", ".txt")):
                v = vid_id(f)
                if v: idx[v] = f
                idx[(os.path.basename(d.rstrip("/")), os.path.basename(f).split("_")[0])] = f
    return idx

def quotes_notes(pairs, out=None):
    rows = []
    print("notes_dir,notes_with_quotes,quotes,found(>=0.6),partly(0.3-0.6),not_found(<0.3)")
    for nd, cd in pairs:
        idx = cap_index([cd]); key = os.path.basename(cd.rstrip("/"))
        nn = q = ok = part = bad = 0
        for f in sorted(glob.glob(os.path.join(nd, "*.md"))):
            cf = idx.get(vid_id(f)) or idx.get((key, os.path.basename(f).split("_")[0]))
            if not cf: continue
            c = cues(cf)
            if len(c) < 5: continue
            cg = grams(norm(" ".join(t for _, t in c)))
            had = False
            for m in QUOTE.finditer(open(f, encoding="utf-8", errors="replace").read()):
                sc = quote_score(m[1], cg)
                if sc is None: continue
                had = True; q += 1
                if sc >= 0.6: ok += 1
                elif sc >= 0.3: part += 1
                else: bad += 1
                if sc < 0.6: rows.append((f, "%.2f" % sc, m[1][:200].replace("\n", " ")))
            nn += had
        print(",".join(map(str, (nd, nn, q, ok, part, bad))))
    return rows

def quotes_evidence(dirs, base="mentorship/scorecard"):
    import csv
    idx = cap_index(dirs)
    lec = {r["key"]: r for r in csv.DictReader(open(os.path.join(base, "lectures.csv"), encoding="utf-8"))}
    q = ok = part = bad = nocap = 0; rows = []
    for r in csv.DictReader(open(os.path.join(base, "evidence.csv"), encoding="utf-8")):
        cf = idx.get(lec.get(r["lecture"], {}).get("video_id"))
        ms = list(QUOTE.finditer(r["quote"])) or list(re.finditer(r"'([^']{12,})'", r["quote"]))
        if not ms: continue
        if not cf: nocap += 1; continue
        cg = grams(norm(" ".join(t for _, t in cues(cf))))
        for m in ms:
            sc = quote_score(m[1], cg)
            if sc is None: continue
            q += 1
            if sc >= 0.6: ok += 1
            elif sc >= 0.3: part += 1
            else: bad += 1
            if sc < 0.6: rows.append((r["conflict"] + ":" + r["pos"] + " " + r["lecture"], "%.2f" % sc, m[1][:200]))
    print("evidence quotes,%d,found,%d,partly,%d,not_found,%d,rows_without_caption_file,%d" % (q, ok, part, bad, nocap))
    return rows

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "show": show(a[1], a[2], *map(int, a[3:5]))
    elif a[0] == "find": find(a[1], a[2])
    elif a[0] == "check": check(list(zip(a[1::2], a[2::2])))
    elif a[0] == "jargon": jargon(a[1:])
    elif a[0] == "quotes":
        rows = quotes_notes(list(zip(a[2::2], a[3::2]))) if a[1] == "notes" else quotes_evidence(a[2:])
        for r in rows: print("LOW", *r, sep=" | ")
