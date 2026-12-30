import math,io,requests,json
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as T
S=256;W,H=1080,1920
def px(lat,lon,z):
    n=2**z*S; r=math.radians(lat); return (lon+180)/360*n,(1-math.asinh(math.tan(r))/math.pi)/2*n
def hav(a,b):
    la,lo,lb,lp=map(math.radians,(*a,*b)); q=math.sin((lb-la)/2)**2+math.cos(la)*math.cos(lb)*math.sin((lp-lo)/2)**2; return 12742*math.asin(math.sqrt(q))
def g(a):
    z,t=a
    for i in range(4):
        r=requests.get(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{t[1]}/{t[0]}',timeout=30)
        if r.ok: return t,Image.open(io.BytesIO(r.content)).convert('RGB')
def make(name,P,wpx=760,hpx=720):
    for Z in range(14,8,-1):
        xs=[px(*p,Z) for p in P.values()]; sx=max(x for x,_ in xs)-min(x for x,_ in xs); sy=max(y for _,y in xs)-min(y for _,y in xs); k=max(sx/wpx,sy/hpx)
        if k<=2: break
    cx=(min(x for x,_ in xs)+max(x for x,_ in xs))/2; cy=(min(y for _,y in xs)+max(y for _,y in xs))/2; w,h=W*k,H*k; x0,y0=cx-w/2,cy-h*.54
    tx=range(int(x0//S),int((x0+w)//S)+1); ty=range(int(y0//S),int((y0+h)//S)+1); can=Image.new('RGB',(len(tx)*S,len(ty)*S))
    for t,im in T(8).map(g,[(Z,(a,b)) for a in tx for b in ty]): can.paste(im,((t[0]-tx[0])*S,(t[1]-ty[0])*S))
    X,Y=x0-tx[0]*S,y0-ty[0]*S; can.crop((int(X),int(Y),int(X+w),int(Y+h))).resize((W,H),Image.LANCZOS).save(f'new/map_{name}.jpg',quality=94)
    o=list(P.values())[0]; out={n:dict(x=round((px(*p,Z)[0]-x0)/k),y=round((px(*p,Z)[1]-y0)/k),km=round(hav(o,p),1)) for n,p in P.items()}; json.dump(out,open(f'new/pins_{name}.json','w')); print(name,Z,round(k,2),out)
BK=(25.19720,55.27437);T3=(25.24450,55.36100);ATL=(25.13040,55.11710);BAA=(25.14125,55.18534)
make('m1',{'Burj Khalifa':BK,'Burj Al Arab':BAA,'Atlantis, The Palm':ATL,'Dubai Airport T3':T3})
make('m2',{'Dubai Marina':(25.0790,55.1400),'Burj Al Arab':BAA,'Burj Khalifa':BK,'Expo City':(24.9624,55.1497)})
make('m3',{'Al Marjan Island':(25.6790,55.7455),'RAK Airport':(25.6135,55.9388),'Dubai Airport T3':T3})
make('m4',{'Atlantis, The Palm':ATL,'Burj Al Arab':BAA,'Burj Khalifa':BK,'Museum of the Future':(25.21920,55.28190)})
