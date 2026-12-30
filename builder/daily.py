"""Daily top up, run by .github/workflows/daily-reels.yml. Needs no Claude session, no paid tools and no secrets.
Builds up to PER_DAY new reels per Dubai day, alternating build.py (copies inside Dubai) and overlay.py (Dubai over your city), sets the posting caps and drops queue entries more than 8 days old
(the poster only compares against the latest 100 Instagram posts, so old entries must leave the queue or they could repost).
8 days, not 5: with about 100 reels queued each one waits 6 to 7 days before posting, and 5 deleted reels that had not gone out."""
import datetime,json,os,subprocess,sys
B=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(B);PER_DAY=18;SITE_MB=950   # GitHub Pages allows 1 GB for the whole site
d0=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=4)).date();day=lambda n:(d0+datetime.timedelta(days=n)).isoformat()
load=lambda p,d:json.load(open(p)) if os.path.exists(p) else d
qp=f'{R}/trial/queue_live.json';ap=f'{B}/added.json'
need=PER_DAY-sum(v==day(0) for v in load(ap,{}).values());rc=0
if os.environ.get('GITHUB_EVENT_NAME')=='push': need=int(open(f'{B}/run_now.txt').read().split()[0])  # manual run: first word is how many
before=set(load(qp,{}).get('order',[]))
def make(script,n):
    """Builds up to n reels and returns how many were really added."""
    if n<=0: return 0
    was=len(load(qp,{})['order']);subprocess.call([sys.executable,f'{B}/{script}','--count',str(n)]);return len(load(qp,{})['order'])-was
if need>0:   # half of each format; if one falls short the other fills in
    size=sum(os.path.getsize(os.path.join(p,f)) for p,_,F in os.walk(R) if '/.git' not in p for f in F)/1e6
    room=max(0,int((SITE_MB-size-need*3)/7))   # overlay reels are about 7 MB each
    if room<need//2: print('site is',round(size),'MB, room for',room,'overlay reels')
    got=make('overlay.py',min(need//2,room));got+=make('build.py',need-got)
    if got<need: got+=make('overlay.py',min(need-got,max(0,room-need//2)))
    rc=0 if got else 1
q=load(qp,{});ad=load(ap,{})
new=[k for k in q['order'] if k not in before];d=[k for k in new if k[0]=='c'];a=[k for k in new if k[0]!='c'];mix=[]
last=next((k[0] for k in reversed(q['order']) if k in before),'a')
while a or d:   # alternate the two formats, starting with whichever did not end the queue
    use=d if (last!='c' and d) or not a else a;last=use[0][0];mix.append(use.pop(0))
q['order']=[k for k in q['order'] if k in before]+mix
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
