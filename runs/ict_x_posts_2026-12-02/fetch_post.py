import sys,json,subprocess,os,datetime,zoneinfo,time
ny=zoneinfo.ZoneInfo('America/New_York')
for tid in sys.argv[1:]:
    f=f'tw/{tid}.json'
    if not os.path.exists(f):
        r=subprocess.run(['curl','-sS','-m','30',f'https://cdn.syndication.twimg.com/tweet-result?id={tid}&token=a'],capture_output=True,text=True)
        try: json.loads(r.stdout); open(f,'w').write(r.stdout)
        except Exception: print(tid,'FAIL',r.stdout[:80].replace('\n',' ')); continue
        time.sleep(0.5)
    d=json.load(open(f))
    if d.get('__typename')!='Tweet': print(tid,d.get('__typename')); continue
    t=datetime.datetime.fromisoformat(d['created_at'].replace('Z','+00:00')).astimezone(ny)
    media=[m.get('type') for m in d.get('mediaDetails',[])]
    q=d.get('quoted_tweet',{}).get('id_str'); p=d.get('in_reply_to_status_id_str')
    print(tid,t.strftime('%a %Y-%m-%d %H:%M:%S'),d['user']['screen_name'],'|',d.get('text','').replace('\n',' / '),'| media',media,'reply_to',p,'quote',q)
