import sys,json,subprocess,os,time
ids=open('ids_all.txt').read().split(); ok=fail=0
for n,tid in enumerate(ids):
    f=f'tw/{tid}.json'
    if os.path.exists(f): ok+=1; continue
    for attempt in range(3):
        r=subprocess.run(['curl','-sS','-m','30','-w','\n%{http_code}',f'https://cdn.syndication.twimg.com/tweet-result?id={tid}&token=a'],capture_output=True,text=True)
        body,_,code=r.stdout.rpartition('\n')
        if code=='200':
            try: json.loads(body); open(f,'w').write(body); ok+=1; break
            except Exception: pass
        if code=='404': open(f,'w').write('{"__typename":"Missing"}'); fail+=1; break
        time.sleep(20*(attempt+1) if code=='429' else 3)
    time.sleep(0.25)
    if n%100==0: print(n,ok,fail,flush=True)
print('done',ok,fail)
