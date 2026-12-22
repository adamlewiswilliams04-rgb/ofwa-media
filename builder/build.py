"""Trial reel builder for @offplanwithadam. Self contained: map data, voice clips and fonts are in this folder.
python3 builder/build.py --count 14           builds the next N unused places, checks each, adds them to trial/queue_live.json
python3 builder/build.py --count 1 --dry DIR  renders to DIR without touching the queue
"""
import argparse, datetime, json, math, os, random, subprocess, sys, unicodedata, wave, re
import numpy as np, cairocffi as cairo, cv2
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import shape, Polygon, MultiPolygon, Point
from shapely.prepared import prep
from shapely import affinity
from sklearn.cluster import KMeans

B = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(B)
W, H, FPS, SR = 1080, 1920, 30, 48000
DUBAI = 4114
TODAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=4)).date().isoformat()  # Dubai date
BASE = 'https://adamlewiswilliams04-rgb.github.io/ofwa-media/v/'
FXB, FB, FSB = [f'{B}/fonts/Manrope_{x}.ttf' for x in ('800ExtraBold', '700Bold', '600SemiBold')]
THEMES = [dict(sea=(13,19,27), land=(24,31,42), uae=(38,54,84), dubai=(70,198,165), fill=(214,112,52), line=(255,150,82), hl=(79,209,173)),
          dict(sea=(16,42,58), land=(46,58,62), uae=(92,104,98), dubai=(240,196,110), fill=(34,92,130), line=(176,226,250), hl=(250,208,124)),
          dict(sea=(24,18,40), land=(38,31,58), uae=(66,54,98), dubai=(244,138,120), fill=(70,60,150), line=(196,190,255), hl=(255,160,142)),
          dict(sea=(10,34,34), land=(22,48,46), uae=(38,78,72), dubai=(222,232,214), fill=(26,120,96), line=(20,70,58), hl=(178,232,196))]
VO = json.load(open(f'{B}/voice/voice.json'))
SETS = [range(0, 6), (6, 7, 8, 21, 10, 11),  # clip 09 says 'official land areas': unused, some totals include water
        range(12, 18), range(18, 24)]
KEYW = {'guess','dubai?','count.','count','areas','copies','copy','lives','big','size','answer.','close?','wrong.','numbers','place','map','final','official'}
LAT0 = 25.0; KX = 111.32 * math.cos(math.radians(LAT0)); KY = 110.57; CLON, CLAT = 55.44, 24.98
_f = {}

def font(p, s):
    if (p, s) not in _f: _f[(p, s)] = ImageFont.truetype(p, s)
    return _f[(p, s)]
def polys(g): return list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
def tr(g, f): return MultiPolygon([Polygon([f(*c[:2]) for c in p.exterior.coords], [[f(*c[:2]) for c in i.coords] for i in p.interiors]) for p in polys(g)])
UAE = {k: tr(shape(v), lambda x, y: ((x - CLON) * KX, (y - CLAT) * KY)) for k, v in json.load(open(f'{B}/data/uae.json')).items()}
MAIN = max(polys(UAE['Dubai']), key=lambda p: p.area)

def outline(p):
    g = shape(p['geo']).buffer(0); c = g.centroid; k = 111.32 * math.cos(math.radians(c.y))
    g = tr(g, lambda x, y: ((x - c.x) * k, (y - c.y) * KY)); s = math.sqrt(p['area'] / g.area)
    return affinity.scale(g, s, s, origin=(0, 0))

def placements(n, seed):
    r = np.random.default_rng(seed); a, b, c, d = MAIN.bounds; pm = prep(MAIN.buffer(-1.5)); P = []
    while len(P) < 5000:
        x, y = r.uniform(a, c), r.uniform(b, d)
        if pm.contains(Point(x, y)): P.append((x, y))
    c = KMeans(n_clusters=n, n_init=3, random_state=seed).fit(np.array(P)).cluster_centers_
    return c[np.argsort(c[:, 0] * .6 - c[:, 1])]

def rings(g): return [np.array(r.coords).tolist() for p in polys(g) for r in [p.exterior] + list(p.interiors)]
def trace(ctx, rs):
    for a in rs:
        ctx.move_to(*a[0])
        for q in a[1:]: ctx.line_to(q[0], q[1])
        ctx.close_path()
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def smooth(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def col(ctx, c, a=1): ctx.set_source_rgba(c[0] / 255, c[1] / 255, c[2] / 255, a)
def text(t, f, fill, shadow=True):
    b = f.getbbox(t); im = Image.new('RGBA', (b[2] - b[0] + 20, b[3] + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if shadow: d.text((10 - b[0], 12), t, font=f, fill=(0, 0, 0, 130))
    d.text((8 - b[0], 8), t, font=f, fill=fill); return im
def fit(t, p, s, w):
    while font(p, s).getlength(t) > w: s -= 2
    return font(p, s)
def pill(t, s, bg, fg):
    f = font(FXB, s); b = f.getbbox(t); w = b[2] - b[0] + int(s * 1.5); h = int(s * 1.75); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=bg); d.text(((w - b[2] + b[0]) / 2 - b[0], (h - b[3] + b[1]) / 2 - b[1]), t, font=f, fill=fg); return im
def fade(im, a):
    if a >= .999: return im
    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * a))); return im
def put(im, o, cx, y, a=1):
    if a > 0: im.alpha_composite(fade(o, a), (max(0, int(cx - o.width / 2)), int(y)))
def readwav(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768

def audio(clips, drops, dur, seed):
    """Voice at full level, a very quiet pad underneath and a soft tick as each copy lands."""
    n = int(dur * SR); v = np.zeros(n); tt = np.arange(n) / SR
    for s, i in clips:
        a = readwav(f'{B}/voice/{i:02d}.wav'); j = int(s * SR); v[j:j + len(a)] += a[:n - j]
    ch = [[110,164.81,220,277.18], [98,146.83,196,246.94], [87.31,130.81,174.61,220], [103.83,155.56,207.65,261.63]][seed % 4]
    pad = sum(np.sin(2 * np.pi * f * tt + k) * (.6 + .4 * np.sin(2 * np.pi * (.07 + .02 * k) * tt + k)) / (k + 1) for k, f in enumerate(ch))
    pad = pad * np.minimum(tt / 1.5, 1) * np.minimum((dur - tt) / 1.5, 1) * .013
    tk = np.zeros(n); m = int(.05 * SR); e = np.arange(m) / SR; tick = np.sin(2 * np.pi * 620 * e) * np.exp(-e * 95) * .05; last = -1
    for d in drops:
        if d - last < .07: continue
        last = d; j = int(d * SR); tk[j:j + m] += tick[:max(0, min(m, n - j))]
    return np.clip(v + pad + tk, -.97, .97)

def words(t, s, d):
    ws = t.split(); L = [len(w) + 2 for w in ws]; o = []; q = s
    for w, l in zip(ws, L): o.append((w, q)); q += d * .95 * l / sum(L)
    return o

def build(p, idx, out):
    th = THEMES[idx % 4]; st = list(SETS[(idx + idx // 4) % 4]); V = [VO[i] for i in st]; N = p['n']; name = p['name']; seed = int(p['rel']) % 99991
    # hook, question, count (map fills), compare, final, call to action
    s0 = .15; s1 = s0 + V[0]['dur'] + .28; s2 = s1 + V[1]['dur'] + .3
    s3 = s2 + V[2]['dur'] + 2.6 + min(N, 40) * .045; s4 = s3 + V[3]['dur'] + 1.7; s5 = s4 + V[4]['dur'] + .8; dur = s5 + V[5]['dur'] + 1.6
    S = [s0, s1, s2, s3, s4, s5]; d0, d1 = s2 + .35, s3 - .45
    dt = [d0 + (d1 - d0) * (i / max(N - 1, 1)) ** .9 for i in range(N)]
    cap = [words(v['text'], s, v['dur']) for v, s in zip(V, S)]
    r = random.Random(seed); city = outline(p)
    cop = [affinity.translate(affinity.rotate(city, r.uniform(-8, 8), origin=(0, 0)), x, y) for x, y in placements(N, seed)]
    cr = [(rings(g), g.centroid.coords[0]) for g in cop]; ur = {k: rings(v) for k, v in UAE.items()}
    mix = audio(list(zip(S, st)), dt, dur, idx); wav = out[:-4] + '.wav'
    with wave.open(wav, 'w') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    ink = (10, 22, 28, 255); WH = (255, 255, 255, 255); HL = th['hl'] + (255,)
    # everything that never changes is drawn once
    head = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    put(head, text('@offplanwithadam', font(FB, 30), (255, 255, 255, 235)), W / 2, 140); put(head, pill('YOUR CITY VS DUBAI', 28, HL, ink), W / 2, 192)
    put(head, text(name, fit(name, FXB, 96, 920), WH), W / 2, 252); put(head, text(p['country'], font(FB, 38), HL), W / 2, 380)
    put(head, text('© OpenStreetMap contributors, Natural Earth. Outline scaled to published area.', font(FSB, 18), (200, 206, 214, 170), False), W / 2, H - 90)
    cp = pill(f'WHOLE COPIES OF {name.upper()}' if len(name) < 17 else 'WHOLE COPIES', 26, HL, ink)
    card = Image.new('RGBA', (920, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(card); d.rounded_rectangle((0, 0, 919, 189), radius=26, fill=(8, 13, 20, 225)); fa = font(FXB, 36)
    for nm, a, fr, c, y in ((name, f"{p['area']:,.0f} km²", p['area'] / DUBAI, th['line'] if sum(th['line']) > 330 else (120, 200, 175), 28), ('Dubai', f'{DUBAI:,} km²', 1, th['dubai'], 108)):
        d.text((34, y), nm, font=fit(nm, FXB, 36, 560), fill=WH); d.text((886 - fa.getlength(a), y), a, font=fa, fill=WH)
        d.rounded_rectangle((34, y + 50, 34 + max(12, int(852 * fr)), y + 62), radius=5, fill=c + (255,))
    end = Image.new('RGBA', (920, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(end); d.rounded_rectangle((0, 0, 919, 299), radius=28, fill=(8, 13, 20, 225)); d.line((90, 186, 830, 186), fill=(255, 255, 255, 110), width=2)
    for t, f, c, y in (('Send this to someone', font(FXB, 60), WH, 14), (f'from {name}', fit(f'from {name}', FXB, 48, 840), HL, 98), ('Which city next? Comment below', font(FB, 38), WH, 206)): put(end, text(t, f, c, False), 460, y)
    cache = {}
    def caption(li, ws):
        ch = (len(ws) - 1) // 4 * 4; k = (li, len(ws))
        if k not in cache:
            row = ws[ch:]; f = fit(' '.join(w for w, _ in cap[li][ch:ch + 4]), FXB, 76, 960); im = Image.new('RGBA', (W, 120), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
            x = (W - f.getlength(' '.join(w for w, _ in row))) / 2
            for w, _ in row:
                dd.text((x + 1, 14), w, font=f, fill=(0, 0, 0, 140)); dd.text((x, 10), w, font=f, fill=HL if w.lower() in KEYW else WH); x += f.getlength(w + ' ')
            cache[k] = im
        return cache[k]
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
                           '-ar', '48000', '-ac', '2', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for fi in range(int(dur * FPS)):
        t = fi / FPS; zi = smooth(t / (s2 + .2)); sc = 4.3 + 2.4 * zi + .55 * smooth((t - s2) / (dur - s2))
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); col(c, th['sea']); c.paint()
        c.translate(W / 2, 1010 + 30 * (1 - zi)); c.scale(sc, -sc)
        trace(c, ur['land']); col(c, th['land']); c.fill()
        for k in ur:
            if k in ('land', 'Dubai'): continue
            trace(c, ur[k]); col(c, th['uae']); c.fill_preserve(); col(c, th['sea'], .55); c.set_line_width(1.3 / sc); c.stroke()
        trace(c, ur['Dubai']); col(c, th['dubai']); c.fill()
        shown = 0
        for i, (rs, ce) in enumerate(cr):
            a = (t - dt[i]) / .35
            if a <= 0: continue
            shown += 1; e = ease(a); k = 1.35 - .35 * e
            c.save(); c.translate(*ce); c.scale(k, k); c.translate(-ce[0], -ce[1]); trace(c, rs)
            col(c, th['fill'], .5 * e); c.fill_preserve(); col(c, th['line'], .95 * e); c.set_line_width(2.4 / sc); c.stroke(); c.restore()
        im = Image.fromarray(cv2.cvtColor(np.ndarray((H, W, 4), np.uint8, buffer=s.get_data()), cv2.COLOR_BGRA2RGBA))
        im.alpha_composite(head)
        if shown:
            pu = 1 + .14 * math.sin(math.pi * (t - s4) / .5) if s4 <= t < s4 + .5 else 1; k = ('n', shown, round(pu, 2))
            if k not in cache: cache[k] = text(str(shown), font(FXB, int(150 * pu)), WH)
            q = cache[k]; put(im, q, W / 2, 540 - q.height / 2); put(im, cp, W / 2, 640)
        li = max([i for i, x in enumerate(S) if t >= x] or [0]); ws = [w for w in cap[li] if w[1] <= t + .03]
        ca = smooth((t - s3) / .35) * (1 - smooth((t - s5 + .3) / .3)); ea = smooth((t - s5) / .4)
        put(im, card, W / 2, 1370 + 18 * (1 - ca), ca); put(im, end, W / 2, 1360 + 24 * (1 - ea), ea)
        if ws and li < 5: put(im, caption(li, ws), W / 2, 1580 if li >= 3 else 1390)
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); assert ff.wait() == 0; os.remove(wav); assert shown == N
    return dur

def check(p, out, dur):
    assert int(DUBAI / p['area']) == p['n'] and abs(p['osm_area'] - p['area']) / p['osm_area'] < .02
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', out])); k = {s['codec_type']: s for s in j['streams']}
    assert k['video']['width'] == W and k['video']['height'] == H and abs(float(j['format']['duration']) - dur) < .3 and 14 < dur < 30, dur
    v = subprocess.run(['ffmpeg', '-i', out, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = float(re.search(r'mean_volume: ([-\d.]+)', v)[1]); assert -26 < m < -10, m
    assert 2e5 < os.path.getsize(out) < 2e7

def caption_text(p, idx):
    n, c, a = p['name'], p['n'], f"{p['area']:,.1f}".replace('.0', '')
    ask = ['Did you guess right? Drop your guess in the comments before you check.', 'Higher or lower than you expected? Tell me in the comments.', 'What was your guess? Be honest in the comments.'][idx % 3]
    def tg(s):
        for x, y in (('ß', 'ss'), ('ø', 'o'), ('ł', 'l'), ('Ł', 'L')): s = s.replace(x, y)
        return '#' + ''.join(w[:1].upper() + w[1:] for w in re.split(r'[^A-Za-z0-9]+', unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()))
    who = {'United Kingdom': '#BritsInDubai', 'United States': '#AmericansInDubai', 'Australia': '#AussiesInDubai', 'Ireland': '#IrishInDubai', 'Canada': '#CanadiansInDubai', 'South Africa': '#SouthAfricansInDubai'}.get(p['country'], tg(p['country']))
    x = (f"How many copies of {n} fit inside Dubai? {c}.\n\n{ask}\n\n{n} covers {a} km². The emirate of Dubai covers 4,114 km², about {p['ratio']} times as much, so {c} whole copies fit by area. "
         f"Outlines scaled to published areas. Indicative figures. Sources: Wikidata, OpenStreetMap contributors, UAE Government Portal (u.ae).\n\nYour city vs Dubai. Send this to someone from {n}.\nWhich city should I do next?\n\nAdam // Savills\n+971 58 591 1002\n\n"
         + ' '.join([tg(n), who, '#ExpatsInDubai', '#DubaiRealEstate', '#OffPlanWithAdam']))
    x = x.replace('–', '-').replace('—', '-'); assert x.count('#') == 5
    return x

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--count', type=int, default=14); ap.add_argument('--dry'); ap.add_argument('--skip', type=int, default=0); A = ap.parse_args()
    P = json.load(open(f'{B}/data/places.json')); qp, cpth, up = f'{R}/trial/queue_live.json', f'{R}/trial/first_comments.json', f'{B}/used.json'
    q = json.load(open(qp)) if os.path.exists(qp) else {'items': {}, 'order': []}; used = json.load(open(up)) if os.path.exists(up) else {}
    todo = [p for p in P if p['name'] not in used][A.skip:]; made = []; bad = []
    if not todo: sys.exit('POOL EMPTY: add places to builder/data/places.json')
    for p in todo:
        if len(made) >= A.count: break
        idx = len(used) + (A.skip if A.dry else 0); kid = f'a{idx + 1:04d}'; out = (A.dry or f'{R}/v') + f'/{kid}.mp4'; os.makedirs(os.path.dirname(out), exist_ok=True)
        try:
            dur = build(p, idx, out); check(p, out, dur); cap = caption_text(p, idx)
        except Exception as e:
            print('SKIP', p['name'], repr(e), flush=True); bad.append(p['name']); used[p['name']] = 'failed'
            if os.path.exists(out): os.remove(out)
            if len(bad) > 5: sys.exit('Too many failures')
            continue
        used[p['name']] = kid; made.append(kid); print(kid, p['name'], p['n'], round(dur, 1), flush=True)
        if A.dry: continue
        q['items'][kid] = [BASE + kid + '.mp4', cap]; q['order'].append(kid)
        fc = json.load(open(cpth)); fc[kid] = f"Was your guess higher or lower than {p['n']}? Drop it below and tag someone from {p['name']}."
        ap_ = f'{B}/added.json'; ad = json.load(open(ap_)) if os.path.exists(ap_) else {}; ad[kid] = TODAY; json.dump(ad, open(ap_, 'w'), indent=0)
        json.dump(fc, open(cpth, 'w'), ensure_ascii=False, indent=1); json.dump(q, open(qp, 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(used, open(up, 'w'), ensure_ascii=False, indent=0)
    print('built', len(made)); sys.exit(0 if made else 1)

if __name__ == '__main__': main()
