import json,asyncio,sys
from playwright.async_api import async_playwright
F='file:///home/claude/stories/fonts/node_modules/@fontsource'
def ff(n,p,w): return f"@font-face{{font-family:'{n}';font-weight:{w};src:url({F}/{p}/files/{p}-latin-{w}-normal.woff2)}}"
CSS=''.join([ff('Anton','anton',400),ff('Mono','space-mono',400),ff('Mono','space-mono',700),ff('Hand','reenie-beanie',400)]+[ff('Fig','figtree',w) for w in (400,500,600,700,800)]+[ff('Nar','archivo-narrow',w) for w in (500,700)])+"""
*{box-sizing:border-box;margin:0;padding:0}body{width:1080px;height:1920px;overflow:hidden;position:relative;font-family:Fig;-webkit-font-smoothing:antialiased}
.abs{position:absolute}.bg{position:absolute;inset:0;background-size:cover;background-position:center}"""
B='file:///home/claude/stories/new/'
logo=lambda s,st='':f'<img class=abs src="{B}logo.png" style="width:{s}px;{st}">'
def m(d):
    P=json.load(open(f'new/pins_{d["map"]}.json')); o=P[d['from']]; lines='';pins=''
    for n,p in P.items():
        if n==d['from']: continue
        lines+=f'<line x1={o["x"]} y1={o["y"]} x2={p["x"]} y2={p["y"]} stroke="#fff" stroke-width=5 stroke-dasharray="3 15" stroke-linecap=round />'
        dx,dy=d['off'][n]
        pins+=f'<div class=abs style="left:{p["x"]-17}px;top:{p["y"]-17}px;width:34px;height:34px;border-radius:50%;background:#fff;border:9px solid #111;box-shadow:0 4px 14px #0008"></div><div class=abs style="left:{p["x"]+dx}px;top:{p["y"]+dy}px;background:#fff;border-radius:20px;padding:16px 24px;box-shadow:0 10px 30px #0007;white-space:nowrap"><div style="font-weight:600;font-size:31px;color:#333">{n}</div><div style="font-weight:800;font-size:54px;line-height:1.05;letter-spacing:-1px">{p["km"]:.0f} km</div></div>'
    return f'''<div class=bg style="background-image:url({B}map_{d["map"]}.jpg)"></div><div class=abs style="inset:0;background:linear-gradient(#0009,#0000 34%,#0000 70%,#000b)"></div>
<svg class=abs width=1080 height=1920>{lines}</svg>{pins}
<div class=abs style="left:{o["x"]-27}px;top:{o["y"]-27}px;width:54px;height:54px;border-radius:50%;background:#FFE000;border:12px solid #111;box-shadow:0 0 0 14px #FFE00055"></div>
<div class=abs style="left:{o["x"]-40}px;top:{o["y"]+48}px;background:#FFE000;border-radius:20px;padding:14px 24px;font-weight:800;font-size:36px">{d['from']}</div>
<div class=abs style="left:70px;top:250px;right:70px;color:#fff;font-weight:800;font-size:92px;line-height:1;letter-spacing:-3px;text-shadow:0 4px 30px #0009">{d['title']}</div>
<div class=abs style="left:70px;top:455px;color:#fff;font-weight:500;font-size:38px;text-shadow:0 2px 16px #000">{d['sub']}</div>
{logo(96,'left:70px;top:1575px')}<div class=abs style="left:190px;top:1590px;color:#fff;font-size:34px;font-weight:600;line-height:1.35">{d['foot']}<div style="font-size:24px;font-weight:400;opacity:.85">{d['src']}</div></div>'''
def ticket(d):
    st=''.join(f'<div style="display:flex;gap:30px;align-items:baseline;padding:23px 0;border-top:2px dashed #c9c4b8"><b style="font:700 32px Mono;width:52px;color:#b3121d">{i+1:02d}</b><div><div style="font:700 48px Nar">{a}</div><div style="font:500 33px/1.3 Nar;color:#555;margin-top:4px">{b}</div></div></div>' for i,(a,b) in enumerate(d['steps']))
    hole=lambda x:''and f'<div class=abs style="{x}:-32px;top:366px;width:64px;height:64px;border-radius:50%;background:{d.get('bgc','#0e3b43')}"></div>'
    import random; random.seed(4); bars=''.join(f'<i style="display:inline-block;height:96px;width:{random.choice([3,5,8,11])}px;margin-right:{random.choice([4,6,9])}px;background:#151515"></i>' for _ in range(48))
    return f'''<div class=abs style="inset:0;background:{d.get('bgc','#0e3b43')}"></div><div class=abs style="left:70px;right:70px;top:225px;height:1410px;background:#f6f2e8;border-radius:36px;overflow:hidden;box-shadow:0 40px 80px #0006">
<div style="background:#FFE000;height:128px;display:flex;align-items:center;justify-content:space-between;padding:0 48px"><b style="font:700 46px Nar;letter-spacing:1px">{d['head']}</b>{f'<img src="{B}logo.png" style="width:92px">'}</div>
<div style="display:flex;justify-content:space-between;align-items:center;padding:34px 48px 0"><div><div style="font:400 27px Mono;color:#777">FROM</div><div style="font:400 122px/1.15 Anton">{d['a'][0]}</div><div style="font:500 32px Nar;color:#555">{d['a'][1]}</div></div>
<svg width=150 height=60 viewBox="0 0 150 60"><path d="M0 30H132M108 8L134 30L108 52" stroke="#b3121d" stroke-width=8 fill=none /></svg>
<div style="text-align:right"><div style="font:400 27px Mono;color:#777">TO</div><div style="font:400 122px/1.15 Anton">{d['b'][0]}</div><div style="font:500 32px Nar;color:#555">{d['b'][1]}</div></div></div>
<div style="padding:0 48px;margin-top:42px">{st}</div><div class=abs style="left:48px;bottom:34px;white-space:nowrap;width:884px;overflow:hidden">{bars}</div></div>{''}
<div class=abs style="left:90px;right:90px;top:1662px;color:#cfe3e4;font:500 27px/1.35 Nar">{d['src']}</div>'''
def print_(d):
    return f'''<div class=bg style="background-image:url({B}{d['bg']});filter:blur(38px) brightness(.62) saturate(1.15);inset:-80px"></div>
<div class=abs style="left:120px;top:235px;width:840px;height:1240px;background:#fdfcf8;transform:rotate(-2.2deg);box-shadow:0 40px 90px #000a;padding:44px 44px 0"><div style="width:752px;height:880px;background:url({B}{d['bg']}) {d['pos']}/cover"></div>
<div style="font:400 108px/.82 Hand;color:#1b2a55;padding-top:40px;letter-spacing:-1px">{d['note']}</div></div>
<div class=abs style="left:430px;top:196px;width:220px;height:66px;background:#ffe89a;opacity:.86;transform:rotate(1.5deg);box-shadow:0 3px 8px #0004"></div>
<div class=abs style="left:120px;right:120px;top:1535px;color:#fff;font-weight:600;font-size:39px;line-height:1.35">{d['fact']}<div style="font-size:25px;font-weight:400;opacity:.8;margin-top:12px">{d['src']}</div></div>'''
def chat(d):
    b=''
    for who,t in d['msgs']:
        me=who=='a'
        b+=f'<div style="align-self:{"flex-end" if me else "flex-start"};max-width:810px;background:{d.get("acc","#1f4fff") if me else "#fff"};color:{"#fff" if me else "#111"};border-radius:46px;border-bottom-{"right" if me else "left"}-radius:12px;padding:34px 42px;font-weight:500;font-size:47px;line-height:1.27;margin-top:{26 if not me else 22}px">{t}</div>'
    return f'''<div class=abs style="inset:0;background:{d.get('bgc','#e9edf5')}"></div>
<div class=abs style="left:70px;top:225px;right:70px;font-weight:800;font-size:104px;line-height:.98;letter-spacing:-4px">{d['title']}</div>
<div class=abs style="left:70px;right:70px;top:480px;display:flex;flex-direction:column">{b}</div>
{logo(96,'left:70px;top:1572px')}<div class=abs style="left:192px;top:1578px;right:70px;font-size:32px;font-weight:700;line-height:1.35">{d['foot']}<div style="font-size:25px;font-weight:400;color:#555">{d['src']}</div></div>'''
def versus(d):
    r=''.join(f'<div style="border-top:5px solid #111;padding:24px 0 26px"><div style="font-weight:600;font-size:33px;margin-bottom:8px">{k}</div><div style="display:flex"><div style="width:480px;font:700 52px/1.08 Nar;padding-right:26px">{a}</div><div style="width:460px;font:700 52px/1.08 Nar">{b}</div></div></div>' for k,a,b in d['rows'])
    return f'''<div class=abs style="inset:0;background:{d.get('bgc','#FFE000')}"></div>
<div class=abs style="left:0;top:0;width:540px;height:760px;background:url({B}{d['ia']}) {d['pa']}/cover;filter:grayscale(1) contrast(1.15)"></div><div class=abs style="right:0;top:0;width:540px;height:760px;background:url({B}{d['ib']}) {d['pb']}/cover"></div>
<div class=abs style="left:0;top:480px;width:1080px;height:280px;background:linear-gradient(#0000,#000b)"></div>
<div class=abs style="left:70px;top:604px;font:400 {104 if max(len(d["a"]),len(d["b"]))>8 else 122}px/1.1 Anton;color:#fff">{d['a']}</div><div class=abs style="left:590px;top:604px;font:400 {104 if max(len(d["a"]),len(d["b"]))>8 else 122}px/1.1 Anton;color:#fff">{d['b']}</div>
<div class=abs style="left:70px;width:940px;top:806px">{r}</div>
<div class=abs style="left:70px;right:70px;top:1612px;font-size:26px;line-height:1.35;font-weight:500">{d['src']}</div>'''
L=dict(map=m,ticket=ticket,photo=print_,chat=chat,versus=versus)
async def render(items):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--allow-file-access-from-files'])
        pg=await b.new_page(viewport=dict(width=1080,height=1920))
        for it in items:
            open('/tmp/s.html','w').write(f'<!doctype html><meta charset=utf8><style>{CSS}</style><body>{L[it["layout"]](it)}')
            await pg.goto('file:///tmp/s.html'); await pg.evaluate('document.fonts.ready'); await pg.screenshot(path=it['out'],type='jpeg',quality=95)
        await b.close()
if __name__=='__main__': asyncio.run(render(json.load(open(sys.argv[1]))))
