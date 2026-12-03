import csv,json,subprocess,os,time
rows=list(csv.DictReader(open('/home/user/bottrading/runs/ict_x_posts_2026-12-02/posts.csv'),delimiter='|'))
n=0
for r in rows:
    tid=r['post_id']; f=f'tw/{tid}.json'
    if os.path.exists(f): continue
    p=subprocess.run(['curl','-sS','-m','30',f'https://cdn.syndication.twimg.com/tweet-result?id={tid}&token=a'],capture_output=True,text=True)
    try: json.loads(p.stdout); open(f,'w').write(p.stdout); n+=1
    except Exception: open('tw_fail.txt','a').write(tid+'\n')
    time.sleep(0.35)
print('done',n)
