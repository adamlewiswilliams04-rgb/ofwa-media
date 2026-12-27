"""Daily top up, run by .github/workflows/daily-reels.yml. Needs no Claude session, no paid tools and no secrets.
Builds up to PER_DAY new reels per Dubai day, sets the posting caps and drops queue entries more than 8 days old
(the poster only compares against the latest 100 Instagram posts, so old entries must leave the queue or they could repost).
8 days, not 5: with about 100 reels queued each one waits 6 to 7 days before posting, and 5 deleted reels that had not gone out."""
import datetime,json,os,subprocess,sys
B=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(B);PER_DAY=18
d0=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=4)).date();day=lambda n:(d0+datetime.timedelta(days=n)).isoformat()
load=lambda p,d:json.load(open(p)) if os.path.exists(p) else d
qp=f'{R}/trial/queue_live.json';ap=f'{B}/added.json'
need=PER_DAY-sum(v==day(0) for v in load(ap,{}).values());rc=0
if os.environ.get('GITHUB_EVENT_NAME')=='push': need=int(open(f'{B}/run_now.txt').read().split()[0])  # manual run: first word is how many
if need>0: rc=subprocess.call([sys.executable,f'{B}/build.py','--count',str(need)])
q=load(qp,{});ad=load(ap,{})
old=[k for k in q['order'] if ad.get(k,'0')<day(-8)]
for k in old:
    q['items'].pop(k,None)
    f=f'{R}/v/{k}.mp4'
    if os.path.exists(f): os.remove(f)
q['order']=[k for k in q['order'] if k not in old]
keep=lambda d,v:{**{k:x for k,x in d.items() if k>=day(-1)},**{day(n):d.get(day(n),v) for n in range(4)}}
q['max_by_date']=keep(q.get('max_by_date',{}),PER_DAY);q['gap_by_date']=keep(q.get('gap_by_date',{}),25)
json.dump(q,open(qp,'w'),ensure_ascii=False,separators=(',',':'))
print('queue entries',len(q['order']),'dropped',len(old));sys.exit(rc)
