import json,sys,re,os
KW=re.compile(r"(position|long|short|buy|sell|bought|sold|stop ?los|take ?prof|limit|executed|placed|filled|market|usd|\bqty\b|closed|flatten|reverse|profit|avg|p&l|pnl|contracts?|paper|sim\d|live|ESM|ESU|ESZ|ESH|NQM|NQU|NQZ|NQH|MES|MNQ)",re.I)
def clock(d):
    for x,y,s in d['t']:
        m=re.search(r'(\d\d:\d\d:\d\d) ?\(UTC-?(\d)\)',s)
        if m: return m.group(1)+('' if m.group(2) in '45' else '?Z'+m.group(2))
    for x,y,s in d['t']:
        m=re.search(r'(\d\d:\d\d:\d\d)',s)
        if m and y>0.6*720: return m.group(1)+'*'
    return '--'
def run(tid,full=False):
    f=f'ocr/{tid}.jsonl'
    if not os.path.exists(f): print(tid,'no ocr'); return
    prev=None
    tw=json.load(open(f'tw/{tid}.json'))
    print(f"===== {tid} posted {tw.get('created_at','')[:16]}Z | {tw.get('text','')[:150]!r}")
    for l in open(f):
        d=json.loads(l)
        hits=[s for x,y,s in d['t'] if KW.search(s) and (re.search(r'\d',s) or re.search(r'(bought|sold|executed|long|short|filled|closed)',s,re.I)) and len(s)<70 and not re.fullmatch(r'[\d., ]*USD.?|.*(Liquidity|FUTURES).*',s.strip())]
        key=' | '.join(sorted(set(re.sub(r'[\d.,+\-]+','#',h) for h in hits)))
        ck=clock(d)
        if key!=prev or full:
            print(f"  f{d['i']:>4} {ck:>9}  "+' | '.join(hits)[:300])
        else:
            print(f"  f{d['i']:>4} {ck:>9}  ..")
        prev=key
if __name__=='__main__':
    for t in sys.argv[1:]: run(t)
