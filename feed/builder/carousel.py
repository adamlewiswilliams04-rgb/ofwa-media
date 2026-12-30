#!/usr/bin/env python3
"""Render feed carousels and add them to feed_manifest.json. See README.md.

  python3 carousel.py status                  what is queued, topics already used
  python3 carousel.py preview decks.json OUT  render + check only, writes contact sheets to OUT
  python3 carousel.py add decks.json          render + check, then queue on the next free Tue/Thu/Sat
"""
import sys, json, re, html, datetime as T, pathlib, tempfile
HERE = pathlib.Path(__file__).resolve().parent; FEED = HERE.parent
MAN = FEED / 'feed_manifest.json'; URL = 'https://adamlewiswilliams04-rgb.github.io/ofwa-media/feed/img/'
A = (HERE / 'assets').as_uri()
TH = {'cream': ('#FAF6ED', '#14171c', '#3a3d42', '#8f8c85', '#9A8433', '#e4dfd3', '#e6e1d6'),
      'navy': ('#1B2433', '#ffffff', '#d5d9e0', '#8b93a1', '#E3C55B', '#3a4353', '#28344b'),
      'ink': ('#111419', '#ffffff', '#cfd1d4', '#85888d', '#E3C55B', '#2d3036', '#23262b')}
DAYS = (1, 3, 5)  # Tue, Thu, Sat: the only days carousels post
def next_days(d, n):
    out = []
    while len(out) < n:
        d += T.timedelta(1)
        if d.weekday() in DAYS: out.append(d)
    return out
SIGN = 'Adam // Savills\n+971 58 591 1002'
esc = lambda s: re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', html.escape(s, quote=False))

def css(t):
    bg, fg, body, mute, gold, line, box = TH[t]
    return f'''@font-face{{font-family:P;src:url({A}/playfair-display-latin-wght-normal.woff2);font-weight:400 900}}
@font-face{{font-family:P;font-style:italic;src:url({A}/playfair-display-latin-wght-italic.woff2);font-weight:400 900}}
@font-face{{font-family:I;src:url({A}/inter-latin-wght-normal.woff2);font-weight:100 900}}
*{{margin:0;box-sizing:border-box}} body{{width:1080px;height:1350px;background:{bg};color:{body};font:300 28px/1.5 I;position:relative}}
.logo{{position:absolute;left:70px;top:64px;width:140px}} .n{{position:absolute;right:70px;top:76px;font-size:22px;font-weight:400;letter-spacing:.18em;color:{mute};margin-right:-.18em}}
.r{{position:absolute;left:70px;right:70px;top:237px;border-top:2px solid {line}}}
.f{{position:absolute;left:70px;right:70px;top:1267px;display:flex;justify-content:space-between;font-size:22px;font-weight:400;color:{mute}}}
main{{position:absolute;left:70px;right:70px;top:255px;height:985px;display:flex;flex-direction:column;justify-content:center}}
.k{{font-size:21.5px;font-weight:400;letter-spacing:.18em;text-transform:uppercase;color:{mute};display:flex;align-items:center;gap:22px;margin-bottom:26px}} .k:before{{content:"";width:38px;height:6px;background:#FBE106}}
h1{{font:400 100px/1.06 P;color:{fg};letter-spacing:-.02em}} h1 i{{color:{gold};display:block}} .m-cover h1{{font-size:108px}}
.i{{margin-top:22px}} hr{{border:0;border-top:3px solid {fg};opacity:.75;margin-top:34px}} .src{{font-size:21px;color:{mute};margin-top:26px}}
.sw{{display:flex;justify-content:space-between;align-items:center;margin-top:28px;color:{fg};font-size:21px;font-weight:700;letter-spacing:.15em;text-transform:uppercase}} .sw i{{font:italic 400 31px P;color:{gold};letter-spacing:0;text-transform:none}}
.li{{display:flex;padding:26px 0;border-bottom:2px solid {line};line-height:1.45}} .li i{{font:italic 400 36px/1.1 P;color:{gold};width:106px;flex:none}} b{{font-weight:600;color:{fg}}}
.st{{display:flex;border-top:2px solid {line};margin-top:34px;padding-top:34px}} .st div{{flex:1;padding:0 24px;border-left:2px solid {line};font-size:23px;font-weight:300;line-height:1.35}} .st div:first-child{{padding-left:0;border:0}} .st em{{display:block;font:400 51px/1.35 P;color:{gold};white-space:nowrap}}
.t{{display:flex;justify-content:space-between;align-items:center;padding:23px 0;border-bottom:2px solid {line}}} .t span{{font:500 41px/1.2 P;color:{fg}}} .t.hi span{{font-style:italic;color:{gold}}}
.box{{margin-top:36px;background:{box};border-left:6px solid #FBE106;padding:30px 38px}} .box h2{{font-size:19px;font-weight:700;letter-spacing:.15em;text-transform:uppercase;color:{fg};margin-bottom:10px}}
.cta{{margin-top:36px;border:2px solid {mute};padding:19px;text-align:center;color:{fg};font-size:28px;font-weight:700;letter-spacing:.12em}} .cta i{{font:italic 400 35px P;color:{gold};letter-spacing:0;margin-left:14px}}'''

def slide(d, i, tot):
    s = d['slides'][i]; ty = s['type']; b = ''
    if s.get('intro'): b += f'<p class=i>{esc(s["intro"])}</p>'
    if ty == 'cover': b += f'<hr><div class=sw><span>{esc(s["tag"])}</span><i>Swipe</i></div>'
    if ty == 'list': b += '<hr>' + ''.join(f'<div class=li><i>{r}</i><p>{esc(x)}</p></div>' for r, x in zip(['i', 'ii', 'iii', 'iv'], s['items']))
    if ty == 'stats': b += '<div class=st>' + ''.join(f'<div><em>{esc(v)}</em>{esc(l)}</div>' for v, l in s['items']) + '</div>'
    if ty == 'table': b += '<hr>' + ''.join(f'<div class="t{" hi" if len(r) > 2 and r[2] else ""}">{esc(r[0])}<span>{esc(r[1])}</span></div>' for r in s['items'])
    if ty == 'note': b += f'<div class=box><h2>{esc(s["label"])}</h2>{esc(s["text"])}</div>'
    if ty == 'cta': b += f'<div class=cta>COMMENT<i>{esc(s["word"])}</i></div>'
    if s.get('source'): b += f'<p class=src>{esc(s["source"])}</p>'
    return f'''<!doctype html><meta charset=utf-8><style>{css(d["theme"])}</style><img class=logo src="{A}/logo.png"><div class=n>{i+1:02d} / {tot:02d}</div><div class=r></div>
<main class=m-{ty}><section><div class=k>{esc(s["kicker"])}</div><h1><span>{esc(s["h1"])}</span><i><span>{esc(s["h2"])}</span></i></h1>{b}</section></main><div class=f><span>@offplanwithadam</span><span>Savills Middle East</span></div>'''

def caption(d): return d['caption'].strip() + '\n\n' + SIGN + '\n\n' + ' '.join(d['hashtags'])

def check(decks, man):
    bad = []; firsts = {p['caption'].split('\n')[0].strip().lower() for p in man['posts'].values()}
    topics = {p['topic'].lower() for p in man['posts'].values()}
    for d in decks:
        e = lambda m: bad.append(f"{d.get('topic')}: {m}")
        blob = json.dumps(d, ensure_ascii=False); cap = caption(d); f = cap.split('\n')[0].strip().lower()
        if re.search('[\u2013\u2014]', blob): e('contains an em or en dash')
        if len(d['hashtags']) != 5 or cap.count('#') != 5 or not all(re.fullmatch(r'#\w+', h) for h in d['hashtags']): e('needs exactly 5 hashtags')
        if 'exclusive projects' in blob.lower(): e('never mention the Exclusive Projects team')
        if f in firsts: e('caption first line already used')
        if d['topic'].lower() in topics: e('topic already used')
        firsts.add(f); topics.add(d['topic'].lower())
        ty = [s['type'] for s in d['slides']]
        if ty[0] != 'cover' or ty[-1] != 'cta' or not 5 <= len(ty) <= 9: e('needs cover first, cta last, 5 to 9 slides')
        if d['theme'] not in TH: e('theme must be cream, navy or ink')
        if len(d.get('sources', [])) < 2: e('list at least two source URLs')
        if any(s['type'] in ('stats', 'table') and not s.get('source') for s in d['slides']): e('stats and table slides need a source line')
        if len(cap) > 2100: e('caption too long')
    return bad

def render(decks, days, out):
    from playwright.sync_api import sync_playwright
    from PIL import Image
    import shutil, os
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); bad = []; res = []
    exe = next((p for p in ('/usr/bin/google-chrome', '/usr/bin/chromium') if os.path.exists(p)), None)
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        br = p.chromium.launch(executable_path=exe); pg = br.new_page(viewport={'width': 1080, 'height': 1350})
        for d, n in zip(decks, days):
            tot = len(d['slides']) + 1; names = []
            for i in range(tot - 1):
                h = pathlib.Path(tmp) / 's.html'; h.write_text(slide(d, i, tot)); pg.goto(h.as_uri()); pg.evaluate('document.fonts.ready')
                r = pg.evaluate('''()=>{const S=document.querySelector('section'),h=S.getBoundingClientRect().height,H=document.querySelector('h1');let z=parseFloat(getComputedStyle(H).fontSize);
                  const wide=()=>[...H.querySelectorAll('span')].some(e=>e.getClientRects().length>1||e.getBoundingClientRect().width>938);
                  while(wide()&&z>70){z-=2;H.style.fontSize=z+'px'}
                  const st=[...document.querySelectorAll('.st em')].some(e=>e.scrollWidth>e.clientWidth+1);
                  return {h:S.getBoundingClientRect().height,wide:wide(),st}}''')
                if r['h'] > 980: bad.append(f"{d['topic']} slide {i+1}: too much text, runs off the slide")
                if r['wide']: bad.append(f"{d['topic']} slide {i+1}: headline line too long")
                if r['st']: bad.append(f"{d['topic']} slide {i+1}: a stat is too wide")
                nm = f'd{n}_{i+1:02d}.jpg'; pg.screenshot(path=str(out / nm), type='jpeg', quality=93); names.append(nm)
            nm = f'd{n}_{tot:02d}.jpg'; shutil.copy(HERE / 'assets/contact.jpg', out / nm); names.append(nm); res.append(names)
        br.close()
    return res, bad, Image

def main():
    man = json.loads(MAN.read_text()); today = T.datetime.now(T.timezone(T.timedelta(hours=4))).date(); last = max(man['posts'])
    if sys.argv[1:] in ([], ['status']):
        print('today (Dubai)', today, '| queued to', last, '| days left after today', (T.date.fromisoformat(last) - today).days)
        print('gaps:', [str(today + T.timedelta(k)) for k in range(1, max(0, (T.date.fromisoformat(last) - today).days)) if (today + T.timedelta(k)).weekday() in DAYS and str(today + T.timedelta(k)) not in man['posts']])
        for k, p in sorted(man['posts'].items()): print(k, p['type'], '|', p['topic'], '|', p['caption'].split('\n')[0])
        return
    cmd, src = sys.argv[1:3]; decks = json.loads(pathlib.Path(src).read_text()); bad = check(decks, man)
    n0 = max(p['day'] for p in man['posts'].values()) + 1; days = range(n0, n0 + len(decks))
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(sys.argv[3]) if cmd == 'preview' else pathlib.Path(tmp)
        if not bad: res, b, Image = render(decks, days, out); bad += b
        if cmd == 'preview' and not (bad and 'res' not in dir()):
            for names in res:
                s = Image.new('RGB', (540 * 5, 675 * 2), 'white')
                for i, nm in enumerate(names): s.paste(Image.open(out / nm).resize((540, 675)), (540 * (i % 5), 675 * (i // 5)))
                s.save(out / ('sheet_' + names[0].split('_')[0] + '.jpg'))
        if bad: sys.exit('NOT OK, nothing queued:\n- ' + '\n- '.join(bad))
        if cmd == 'preview': print('OK', out); return
        import shutil
        d0 = max(T.date.fromisoformat(last), today)
        for day, d, n, names in zip(next_days(d0, len(decks)), decks, days, res):
            for nm in names: shutil.copy(out / nm, FEED / 'img' / nm)
            man['posts'][str(day)] = {'day': n, 'type': 'carousel', 'topic': d['topic'], 'caption': caption(d), 'sources': d['sources'], 'images': [URL + nm for nm in names]}
    man['last_date'] = max(man['posts']); MAN.write_text(json.dumps(man, indent=1, ensure_ascii=False)); print('QUEUED', len(decks), 'posts, now to', man['last_date'])
main()
