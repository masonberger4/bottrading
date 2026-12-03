import re,glob,os,csv,sys
d,pre,lo,hi=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
used=set()
for f in glob.glob('runs/ict_calls_2026-11-17/calls_*.csv'):
    if 'scored' in f or 'option_c' in f: continue
    for r in csv.DictReader(open(f),delimiter='|'):
        if not r['trade'].startswith('none'): used.add(r['src'].lower())
for r in csv.DictReader(open('runs/fidelity/ict_trades.csv'),delimiter='|'): used.add(r['src'].lower())
kw=re.compile(r"(went (long|short)|\b(he|ICT|I) (shorted|bought|sold|got long|got short|was long|was short)|\b(short|long)(ed)? (at|from|in|on|entry|entered)|live (long|short|trade|execution|account)|his (long|short|entry|trade|fill|position|stop)|took (a |the |one )?(long|short|trade)|\bentered\b|\bentry\b|\bfilled\b|\bfill\b|\bpartials?\b|stopped out|\bposition\b|\bdemo\b|\bpaper\b|\bcontracts?\b|\bmicros?\b|\blots?\b)",re.I)
num=re.compile(r"\b\d{1,2}:\d{2}\b|\b\d{2},?\d{3}(\.\d+)?\b|\b\d{4}(\.\d+)?\b")
for f in sorted(glob.glob(f'mentorship/{d}/*.md')):
    b=os.path.basename(f); m=re.match(r'(\d+)',b)
    if not m: continue
    n=int(m.group(1))
    if not lo<=n<=hi: continue
    key=f"{pre}{n:03d}" if pre=='s26-' else f"{pre}{n:02d}"
    if key in used: continue
    s=open(f).read(); lines=s.split('\n')
    hits=[l for l in lines[1:] if kw.search(l) and num.search(l) and not l.startswith('- [off]')]
    if not hits: continue
    print(f"### {key} | {lines[0][:150]}")
    for l in hits[:6]: print('   '+l[:300])
