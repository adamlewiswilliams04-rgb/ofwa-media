# "$1 million" reels: same money, home area drawn to scale. Prices: Savills World Cities Prime Residential Index, June 2026 (US$ per sq ft)
import sys,os,json,math,wave,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import numpy as np, build as b
from PIL import Image,ImageDraw
W,H,FPS,SR=1080,1920,30,48000; DXB=1160; PX=30; VD=os.path.dirname(os.path.abspath(__file__))+'/million_voice'; VO=json.load(open(VD+'/voice.json'))
C=[('Tokyo','Japan',3140,'#Tokyo #Japan'),('Hong Kong','',3750,'#HongKong #HKProperty'),('New York','United States',2700,'#NewYork #AmericansInDubai'),('Paris','France',2040,'#Paris #France'),('Geneva','Switzerland',2830,'#Geneva #Switzerland'),
   ('Sydney','Australia',1910,'#Sydney #AussiesInDubai'),('Singapore','',1850,'#Singapore #SingaporeProperty'),('London','United Kingdom',1960,'#London #BritsInDubai'),('Milan','Italy',1780,'#Milan #Italy'),('Seoul','South Korea',1950,'#Seoul #SouthKorea')]
TH=[dict(bg=(13,19,27),a=(255,150,82),d=(70,198,165)),dict(bg=(16,42,58),a=(150,214,246),d=(240,196,110)),dict(bg=(24,18,40),a=(176,164,255),d=(255,160,142)),dict(bg=(10,34,34),a=(226,236,218),d=(70,190,150))]
WH=(255,255,255,255); INK=(10,20,26,255); font,text,put,pill,fit=b.font,b.text,b.put,b.pill,b.fit
# furniture, feet from the bottom-left corner: kind,x,y,w,h
F1=[('bed',.8,8.2,5,6.6),('table',.9,6.9,1.5,1.1),('sofa',7.4,.6,6.6,2.9),('rug',7.6,4.0,6.2,3.6),('table',9.2,4.7,3,1.9),('kitchen',13.2,8.6,2.1,6.4)]
def f2(s,S):  # extra pieces, only in the new Dubai space
    o=[];r=S-s
    if r>=9: o=[('bed',s+1.4,.9,6,6.6),('table',s+1.4,7.8,1.6,1.4),('dining',s+1.2,11.5,min(6,r-3),3.4),('bed',1.2,s+1.6,6.6,min(6,r-3)),('sofa',10,s+1.2,7,3),('rug',10.2,s+4.5,6.6,min(3.6,r-5.6)),('desk',s+2,S-3.4,5,2.2)]
    elif r>=6.5: o=[('bed',s+.8,.9,5.2,6.6),('dining',s+1,10.5,4.6,3.2),('sofa',1.4,s+1,7,2.9),('desk',11,s+1.2,5,2.2),('bed',s+.8,S-7.4,5.2,6.6)]
    else: o=[('sofa',s+1,1.5,2.9,7),('desk',s+1.2,11.5,2.2,5),('sofa',1.4,s+1.1,7,2.9),('desk',11,s+1.3,5,2.2)]
    return o
def furn(d,p,ox,oy,ink):
    k,x,y,w,h=p; X0,Y1=ox+x*PX,oy-y*PX; X1,Y0=X0+w*PX,Y1-h*PX; L=ink; f=(255,255,255,70); r=lambda a,z=8,fill=f:d.rounded_rectangle(a,radius=z,fill=fill,outline=L,width=3)
    if k=='rug': d.rounded_rectangle((X0,Y0,X1,Y1),radius=6,outline=L[:3]+(110,),width=2);return
    r((X0,Y0,X1,Y1))
    if k=='bed':
        m=(X0+X1)/2; r((X0+9,Y0+9,m-5,Y0+46)); r((m+5,Y0+9,X1-9,Y0+46)); d.line((X0,Y0+66,X1,Y0+66),fill=L,width=3)
    if k=='sofa':
        if w>h: d.line((X0,Y1-24,X1,Y1-24),fill=L,width=3); d.line(((X0+X1)/2,Y0,(X0+X1)/2,Y1-24),fill=L,width=3)
        else: d.line((X1-24,Y0,X1-24,Y1),fill=L,width=3); d.line((X0,(Y0+Y1)/2,X1-24,(Y0+Y1)/2),fill=L,width=3)
    if k=='kitchen':
        for i in(0,1): 
            for j in(0,1): d.ellipse((X0+10+i*24,Y0+16+j*26,X0+28+i*24,Y0+34+j*26),outline=L,width=3)
        r((X0+12,Y1-64,X1-12,Y1-22))
    if k=='dining':
        for q in(.25,.75):
            c=X0+(X1-X0)*q; d.rounded_rectangle((c-20,Y0-22,c+20,Y0-5),radius=6,outline=L,width=3); d.rounded_rectangle((c-20,Y1+5,c+20,Y1+22),radius=6,outline=L,width=3)
def sound(seed,wav,DUR,clips,F,X,G0,G1):
    n=int(DUR*SR); o=np.zeros(n); bt=60/104/2; ch=[[220,277.2,329.6,415.3],[185,220,277.2,329.6],[146.8,220,277.2,370],[164.8,246.9,329.6,415.3]]
    def hit(t,f,a,dec):
        j=int(t*SR); m=min(int(1.2*SR),n-j)
        if m<=0:return
        e=np.arange(m)/SR; o[j:j+m]+=a*np.exp(-e*dec)*(np.sin(2*np.pi*f*e)+.28*np.sin(4*np.pi*f*e)*np.exp(-e*6))*np.minimum(e/.004,1)
    k=0;t=0
    while t<DUR-.5:
        c=ch[(k//8+seed)%4]; hit(t,c[[0,2,1,3,2,1,3,2][k%8]]*(2 if k%8 in(3,6) else 1),.16,5)
        if k%4==0: hit(t,c[0]/2,.26,4)
        k+=1;t+=bt
    for a,z,f0,f1 in((.2,F,300,520),(G0,G1,340,860)):   # rising ticks while the area grows
        for i in range(26): hit(a+(z-a)*i/26,f0+(f1-f0)*i/26,.035,40)
    for t in(F,G1): hit(t,880,.2,5);hit(t,1318.5,.13,5)
    o*=np.minimum((DUR-np.arange(n)/SR)/.6,1); o*=.16/max(np.sqrt((o**2).mean())*6,.01)
    for s0,k in clips:
        a=b.readwav(f'{VD}/{k}.wav'); j=int(s0*SR); o[j:j+len(a)]+=a[:n-j]
    o=np.clip(o,-.97,.97)
    with wave.open(wav,'w') as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((o*32000).astype(np.int16).tobytes())
sm=b.smooth
def build(i,out):
    city,ctry,pr,tg=C[i]; th=TH[i%4]; A,D=1e6/pr,1e6/DXB; s,S=math.sqrt(A),math.sqrt(D); ox=(W-S*PX)/2; oy=1530
    a4,d4=th['a']+(255,),th['d']+(255,); wav=out[:-4]+'.wav'
    L=lambda k:VO[k]['dur']; s1=.12; F=s1+L(f'{i}a')-.1; s2=F+.12; X=s2+L(f'{i}b')+.25; s3=X; G0=X+.45; s4=s3+L('d1')+.25; G1=s4+.35; s5=s4+L('d2')+.25; E0=s5+L(f'{i}c')+.2; s6=E0; DUR=s6+L(f'{i}e')+1.0
    sound(i,wav,DUR,[(s1,f'{i}a'),(s2,f'{i}b'),(s3,'d1'),(s4,'d2'),(s5,f'{i}c'),(s6,f'{i}e')],F,X,G0,G1)
    back=Image.new('RGBA',(W,H),th['bg']+(255,)); d=ImageDraw.Draw(back)
    g=tuple(min(255,int(v+13)) for v in th['bg'])
    for k in range(0,W//PX+2): x=(ox%PX)+k*PX; d.line((x,560,x,1600),fill=g)
    for k in range(0,35): y=oy-(k-2)*PX; d.line((0,y,W,y),fill=g) if 560<=y<=1600 else None
    put(back,text('@offplanwithadam',font(b.FB,30),(255,255,255,235)),W/2,130); put(back,pill('PRIME HOMES, SAME MONEY',28,d4,INK),W/2,180)
    put(back,text('City averages for prime homes, June 2026. Layout illustrative, floor area to scale.',font(b.FSB,22),(200,206,214,190),False),W/2,H-128)
    put(back,text('Source: Savills World Cities Prime Residential Index',font(b.FSB,22),(200,206,214,190),False),W/2,H-96)
    def head(nm,c): 
        im=Image.new('RGBA',(W,270),(0,0,0,0)); put(im,text('$1 million buys this in',font(b.FXB,66),WH),W/2,0); put(im,text(nm,fit(nm,b.FXB,112,920),c),W/2,72); return im
    h1,h2=head(city,a4),head('Dubai',d4); cc={}
    def num(v,c,z):
        k=(v,c,z)
        if k not in cc: cc[k]=text(f'{v:,} sq ft',font(b.FXB,z),c)
        return cc[k]
    ratio=pr/DXB; big=pill(f'{ratio:.1f}x THE SPACE',58,d4,INK)
    end=Image.new('RGBA',(920,290),(0,0,0,0)); e=ImageDraw.Draw(end); e.rounded_rectangle((0,0,919,289),radius=28,fill=(8,13,20,240)); e.line((90,186,830,186),fill=(255,255,255,110),width=2)
    for t,f,c,y in(('Send this to someone',font(b.FXB,60),WH,14),(f'paying {city} prices',fit(f'paying {city} prices',b.FXB,50,840),d4,96),('Which city next? Comment below',font(b.FB,38),WH,204)): put(end,text(t,f,c,False),460,y)
    ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wav,'-af','loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000','-ac','2','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    FU=f2(s,S)
    for fi in range(int(DUR*FPS)):
        t=fi/FPS; im=back.copy(); u=.12+.88*sm((t-.1)/(F-.1)); v=sm((t-G0)/(G1-G0)); ar=max(A*u,1); r1=math.sqrt(ar)*PX; tot=A+(D-A)*v; r2=math.sqrt(tot)*PX
        lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
        if v>0: d.rectangle((ox,oy-r2,ox+r2,oy),fill=th['d']+(150,),outline=d4,width=7)
        d.rectangle((ox,oy-r1,ox+r1,oy),fill=th['a']+(255 if v>0 else 215,),outline=a4,width=7)
        im.alpha_composite(lay)
        for L,base,sd in((F1,1.0,s*PX),(FU,G0+.5,0)):
            for j,p in enumerate(L):
                q=sm((t-(base+.24*j))/.3)
                need=max(p[1]+p[3],p[2]+p[4])*PX
                if q<=0 or need>(r1 if L is F1 else r2): continue
                l2=Image.new('RGBA',(W,H),(0,0,0,0)); furn(ImageDraw.Draw(l2),p,ox,oy,INK); im.alpha_composite(b.fade(l2,q))
        if v>0.02: # label the smaller home inside the bigger one
            put(im,b.fade(pill(city.upper(),24,INK,a4),sm((t-G0-.1)/.4)),ox+s*PX/2,oy-s*PX+14)
        x=sm((t-X)/.35); put(im,h1,W/2,248-30*x,1-x); put(im,h2,W/2,278-30*x,x)
        shown=int(round(tot)) if t>=G0 else int(round(A*u)); pu=lambda c:1+.13*math.sin(math.pi*(t-c)/.45) if c<=t<c+.45 else 1
        if t<X or t>=G0: put(im,num(max(shown,1),WH,int(96*pu(F)*pu(G1))),W/2,468)
        rq=sm((t-s5-.1)/.3)*(1-sm((t-E0+.1)/.3)); put(im,big,W/2,oy-S*PX/2-50+20*(1-rq),rq)
        ea=sm((t-E0)/.4); put(im,end,W/2,1225+24*(1-ea),ea)
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); assert ff.wait()==0; os.remove(wav)
    cap=(f"$1 million buys about {A:.0f} sq ft of prime home in {city}. In Dubai, about {D:.0f}.\n\nThat is {ratio:.1f} times the space for the same money. Did you expect a bigger gap or a smaller one?\n\n"
     f"Based on average prime prices in June 2026: US${pr:,} per sq ft in {city} and US${DXB:,} in Dubai. City averages before fees, so individual homes vary. Source: Savills World Cities Prime Residential Index. General information, not investment advice.\n\n"
     f"Send this to someone paying {city} prices.\nWhich city should I do next?\n\nAdam // Savills\n+971 58 591 1002\n\n{tg} #ExpatsInDubai #DubaiRealEstate #OffPlanWithAdam")
    assert cap.count('#')==5 and '–' not in cap and '—' not in cap
    json.dump(dict(kid=f'm{i+1:04d}',city=city,cap=cap,sqft=[round(A),round(D)],ratio=round(ratio,2)),open(out[:-4]+'.json','w'),ensure_ascii=False)
    print('OK',city,round(A),round(D),round(ratio,2),flush=True)
if __name__=='__main__':
    I=[int(x) for x in sys.argv[1:]] or range(len(C))
    with Pool(4) as p: p.starmap(build,[(i,f'm{i+1:04d}.mp4') for i in I],chunksize=1)
