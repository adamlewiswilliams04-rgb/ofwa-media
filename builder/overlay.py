"""Second reel format: a Dubai route laid over another city at true scale, on satellite maps.
python3 builder/overlay.py --count N                      builds the next N unused cities and adds them to trial/queue_live.json
python3 builder/overlay.py --dry DIR [--only Leeds]        renders to DIR without touching the queue
Free tools only: Copernicus Sentinel-2 imagery, Wikidata, OpenStreetMap, Kokoro voice (Apache 2.0), Parakeet for caption timing.
Voice models and imagery are downloaded once to $OFWA_CACHE (default ~/.cache/ofwa)."""
import argparse, collections, concurrent.futures as cf, datetime, difflib, json, math, os, re, subprocess, sys, tarfile, unicodedata, urllib.request, wave
import numpy as np, cairocffi as cairo, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pyproj import Geod, Transformer
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly, butter, sosfilt

B = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(B); BASE = 'https://adamlewiswilliams04-rgb.github.io/ofwa-media/v/'; S3 = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/'
TODAY = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=4)).date()  # Dubai date
CACHE = os.environ.get('OFWA_CACHE', os.path.expanduser('~/.cache/ofwa'))
W, H, FPS, SR = 1080, 1920, 30, 48000; CX, CY = 540, 850   # CY: where the camera looks, kept above the captions
WK, HK, RES = 46000, 80000, 10
DATA = json.load(open(f'{B}/data/overlay.json')); G = Geod(ellps='WGS84'); LINE = (.98, .36, .24)
REL = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/'
TTS, ASR = 'kokoro-multi-lang-v1_0', 'sherpa-onnx-nemo-parakeet_tdt_ctc_110m-en-36000-int8'
# words missing from the voice's dictionary. Anything still missing stops the build, because the voice would skip it silently.
SAY = {'al': 'ˌ a l', 'dun': 'd ʌ n', 'laoghaire': 'l ˈ ɪ ə ɹ i', 'bois': 'b w ˈ ɑ ː', 'vincennes': 'v a n s ˈ ɛ n', 'arche': 'ˈ ɑ ː ʃ', 'grande': 'ɡ ɹ ˈ ɒ n d', 'stade': 's t ˈ ɑ ː d', 'garros': 'ɡ ˈ a ɹ ɒ s', 'chorlton': 'ʧ ˈ ɔ ː l t ə n', 'cum': 'k ʌ m', 'accor': 'ˈ a k ɔ ː', 'ewha': 'ˈ i ː w ɑ ː', 'tierpark': 't ˈ ɪ ə p ɑ ː k', 'musee': 'm j ˈ u ː z A', 'marmottan': 'm ˈ ɑ ː m ɒ t ɒ n', 'liszt': 'l ˈ ɪ s t', 'franz': 'f ɹ ˈ a n t s', 'barajas': 'b a ɹ ˈ ɑ ː h a s', 'capricho': 'k a p ɹ ˈ i ː ʧ Q', 'ibrox': 'ˈ I b ɹ ɒ k s', 'dubai': 'd u ː b ˈ I', 'kilometres': 'k ˈ ɪ l ə m ˌ i ː t ə z', 'jumeirah': 'ʤ ʊ m ˈ ɛ ː ɹ ə', 'wankhede': 'w ˈ ɑ ː ŋ k ɛ d ˌ A', 'byculla': 'b I k ˈ ʌ l ə', 'dadar': 'd ˈ ɑ ː d ə', 'bandra': 'b ˈ ɑ ː n d ɹ ə', 'kurla': 'k ˈ ʊ ə l ə',
       'khalifa': 'k ə l ˈ i ː f ə', 'burj': 'b ˈ ɜ ː ʤ', 'drummoyne': 'd ɹ ʌ m ˈ Y n', 'gets': 'ɡ ˈ ɛ t s', 'carries': 'k ˈ a ɹ i z', 'hyde': 'h ˈ I d'}
NUM = {17: 'seventeen', 18: 'eighteen', 21: 'twenty one', 22: 'twenty two', 23: 'twenty three', 28: 'twenty eight', 29: 'twenty nine'}
_f = {}
def font(s, w='600SemiBold'): return _f.setdefault((s, w), ImageFont.truetype(f'{B}/fonts/Manrope_{w}.ttf', s))
def plain(t): return unicodedata.normalize('NFKD', ''.join({'ß': 'ss', 'ø': 'o', 'Ø': 'O', 'ł': 'l', 'Ł': 'L', 'ı': 'i', 'đ': 'd', 'æ': 'ae'}.get(c, c) for c in t)).encode('ascii', 'ignore').decode()
def smooth(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)

# ---------- maps ----------
def read(crs, scn, f):
    """The satellite tiles of one day as one picture. f = 8 reads a small preview."""
    import rasterio; from rasterio.vrt import WarpedVRT; from rasterio.transform import from_origin; from rasterio.enums import Resampling
    w_, h_, r_ = WK // RES // f, HK // RES // f, RES * f; out = np.zeros((h_, w_, 3), np.uint8)
    def rd(i):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='4'), rasterio.open(f'{S3}{i}TCI.tif', **({'overview_level': 1} if f > 1 else {})) as r, \
             WarpedVRT(r, crs=crs, transform=from_origin(-WK / 2, HK / 2, r_, r_), width=w_, height=h_, resampling=Resampling.cubic if f == 1 else Resampling.nearest, nodata=0) as w: return w.read().transpose(1, 2, 0)
    with cf.ThreadPoolExecutor(4) as x:
        for a in x.map(rd, scn): m = (out.max(2) == 0) & (a.max(2) > 0); out[m] = a[m]
    return out
def quality(a):
    """Share of missing pixels, share of cloud white pixels, and haze: in clear air trees, water and shadows are nearly black in blue."""
    b = a[:, :, 2]; return (a.max(2) == 0).mean(), (a.min(2) > 205).mean(), float(np.mean([np.percentile(q, 2) for r in np.array_split(b, 6) for q in np.array_split(r, 4, 1)]))
def best_day(lon, lat):
    """Previews up to 12 clear days and returns the one with the least cloud and haze."""
    crs = f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m'; L = scenes(lon, lat); R = []
    with cf.ThreadPoolExecutor(4) as x: Q = list(x.map(lambda v: quality(read(crs, v, 8)), L))
    for v, (g, b, h) in zip(L, Q):
        if g < .004 and b < .025: R.append((h + 900 * b, v))
        print('   day', v[0].split('/')[-2], f'gaps {g:.3f} cloud {b:.3f} haze {h:.0f}', flush=True)
    assert R, 'no clear imagery'; s, v = min(R); assert s < 75, 'imagery too hazy'; return v
class Map:
    def __init__(s, name, m):
        s.lon, s.lat = m['centre']; s.crs = f'+proj=aeqd +lat_0={s.lat} +lon_0={s.lon} +datum=WGS84 +units=m'
        s.t = Transformer.from_crs(4326, s.crs, always_xy=True); p = f'{CACHE}/sat/{name}_{m["scenes"][0].split("/")[-2]}.jpg'
        if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); s.fetch(m['scenes'], p, name != 'dubai')
        im = cv2.imread(p).astype(np.float32) / 255; im = np.clip(im, 0, 1) ** .86; g = im.mean(2, keepdims=True)
        im = (np.clip(g + (im - g) * 1.12, 0, 1) * 238).astype(np.uint8); s.pyr = [im]
        while s.pyr[-1].shape[1] > 500: s.pyr.append(cv2.resize(s.pyr[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    def fetch(s, scn, p, sky=True):
        out = read(s.crs, scn, 1); g, b, _ = quality(out[::4, ::4])
        assert g < .004, 'imagery has gaps'
        assert b < .05 or not sky, 'cloud'   # white roofs reach 4% in a clear Los Angeles; the Dubai day is chosen by hand, and its bright sand looks like cloud
        cv2.imwrite(p, out[:, :, ::-1], [1, 93])
    def xy(s, ll): return np.array(s.t.transform(*ll))
    def view(s, cam):
        x, y, mpp, tl = cam; L = min(max(math.log2(mpp / RES), 0), len(s.pyr) - 1); a = int(L); fr = L - a; T = tilt(tl)
        def one(l):
            k = RES * 2 ** l; sc = k / mpp; M = np.array([[sc, 0, CX - (x + WK / 2) / mpp], [0, sc, CY - (HK / 2 - y) / mpp], [0, 0, 1]])
            return cv2.warpPerspective(s.pyr[l], T @ M, (W, H), flags=cv2.INTER_CUBIC if sc > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if a + 1 >= len(s.pyr) or (fr < .02 and tl < .01): return one(a)
        if tl < .01: return cv2.addWeighted(one(a), 1 - fr, one(a + 1), fr, 0)
        w = np.clip(fr + 1.1 * tl * np.clip((CY - np.arange(H)) / CY, 0, 1), 0, 1).astype(np.float32)[:, None, None]; v = one(a) * (1 - w) + one(a + 1) * w   # softer in the distance, so it does not shimmer
        hz = (.62 * tl * np.clip((520 - np.arange(H)) / 520, 0, 1) ** 1.3).astype(np.float32)[:, None, None]; return (v * (1 - hz) + np.float32([92, 80, 66]) * hz).astype(np.uint8)
def tilt(tl):
    """Leans the map back around the point the camera looks at, like a low flight. tl runs from 0 (flat) to 1."""
    a = math.radians(38 * tl); k = math.sin(a) / 1900; return np.array([[1, 0, CX], [0, 1, CY], [0, 0, 1.]]) @ np.array([[1, 0, 0], [0, math.cos(a), 0], [0, -k, 1]]) @ np.array([[1, 0, -CX], [0, 1, -CY], [0, 0, 1.]])
def clamp(c):
    x, y, m = c[:3]; m = min(m, WK / W * .98, HK / H * .98)
    return np.array([np.clip(x, -WK / 2 + CX * m, WK / 2 - (W - CX) * m), np.clip(y, -HK / 2 + (H - CY) * m, HK / 2 - CY * m), m, c[3] if len(c) > 3 else 0])
def scr(p, c):
    q = tilt(c[3]) @ np.array([CX + (p[0] - c[0]) / c[2], CY - (p[1] - c[1]) / c[2], 1]); q[2] = max(q[2], .15); return q[:2] / q[2]

def scenes(lon, lat):
    """Finds days with clear Sentinel-2 imagery over a city, clearest first. One day only, so there are no seams."""
    import mgrs, requests
    t = Transformer.from_crs(f'+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m', 4326, always_xy=True); M = mgrs.MGRS(); T = collections.Counter()
    for x in np.linspace(-WK / 2, WK / 2, 8):
        for y in np.linspace(-HK / 2, HK / 2, 12): a, b = t.transform(x, y); T[M.toMGRS(b, a, MGRSPrecision=0).zfill(5)] += 1
    ok = range(1, 13) if abs(lat) < 30 else range(4, 10) if lat > 0 else (10, 11, 12, 1, 2, 3, 4); mo = [(TODAY.year - k // 12 if TODAY.month - k % 12 > 0 else TODAY.year - k // 12 - 1, (TODAY.month - k - 1) % 12 + 1) for k in range(1, 25)]; mo = [m for m in mo if m[1] in ok][:14]
    s = requests.Session(); s.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=20, max_retries=requests.adapters.Retry(total=4, backoff_factor=.5)))
    def ls(a):
        q, (y, m) = a; p = f'sentinel-s2-l2a-cogs/{int(q[:2])}/{q[2]}/{q[3:]}/{y}/{m}/'; return [z for z in re.findall('<Prefix>([^<]+)</Prefix>', s.get(S3, params={'list-type': 2, 'prefix': p, 'delimiter': '/'}, timeout=20).text) if z != p]
    def meta(p):
        i = p.rstrip('/').split('/')[-1]
        try: q = s.get(f'{S3}{p}{i}.json', timeout=20).json()['properties']; return p, i, q['eo:cloud_cover'], q.get('s2:nodata_pixel_percentage', 0)
        except Exception: return None
    with cf.ThreadPoolExecutor(20) as x: L = [p for g in x.map(ls, [(q, m) for q in T for m in mo]) for p in g]; J = [j for j in x.map(meta, L) if j]
    D = collections.defaultdict(dict)
    for p, i, c, n in J:
        q, d = i.split('_')[1:3]
        if q not in D[d] or n < D[d][q][2]: D[d][q] = (p, c, n)
    tot = sum(T.values()); cloud = lambda v: sum(z[1] * T[q] for q, z in v.items()) / sum(T[q] for q in v); rank = sorted(D.values(), key=lambda v: sum((v[q][1] * 1.5 + v[q][2] * .3 if q in v else 60) * w for q, w in T.items()) / tot)
    return [[z[0] for q, z in sorted(v.items(), key=lambda k: -T[k[0]])] for v in rank if cloud(v) < 8][:12]

# ---------- voice ----------
def model(kind, name):
    d = f'{CACHE}/{name}'
    if not os.path.exists(d):
        os.makedirs(CACHE, exist_ok=True); f = f'{CACHE}/{name}.tar.bz2'; urllib.request.urlretrieve(f'{REL}{kind}/{name}.tar.bz2', f)
        with tarfile.open(f) as t: t.extractall(CACHE, filter='data')
        os.remove(f)
    return d
class Voice:
    def __init__(s, sid=26, speed=1.08):
        import sherpa_onnx as so
        d = model('tts-models', TTS); a = model('asr-models', ASR); lx = f'{CACHE}/lexicon_{os.getpid()}.txt'; base = open(f'{d}/lexicon-gb-en.txt', encoding='utf8').read()
        s.known = {l.split(' ', 1)[0] for l in base.splitlines()} | set(SAY)
        open(lx, 'w', encoding='utf8').write(''.join(f'{k} {v}\n' for k, v in SAY.items()) + ''.join(l + '\n' for l in base.splitlines() if l.split(' ', 1)[0] not in SAY))
        s.tts = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(kokoro=so.OfflineTtsKokoroModelConfig(model=f'{d}/model.onnx', voices=f'{d}/voices.bin', tokens=f'{d}/tokens.txt', data_dir=f'{d}/espeak-ng-data', dict_dir=f'{d}/dict', lexicon=lx), num_threads=4))); os.remove(lx)
        s.asr = so.OfflineRecognizer.from_nemo_ctc(model=f'{a}/model.int8.onnx', tokens=f'{a}/tokens.txt', num_threads=4); s.sid, s.speed = sid, speed
    def say(s, shown):
        """Speaks one caption line. Returns 48 kHz audio and the start time of every shown word, measured from the audio."""
        spoken = re.sub(r'\d+', lambda m: NUM[int(m[0])], plain(shown).replace(' km', ' kilometres')); miss = [w for w in re.findall(r"[a-z']+", spoken.lower()) if w not in s.known]
        assert not miss, f'voice cannot say {miss}: add to SAY'
        r = s.tts.generate(spoken, sid=s.sid, speed=s.speed); a = np.array(r.samples, np.float32); on = np.where(np.abs(a) > .012)[0]; a = a[max(0, on[0] - 480):on[-1] + 1900]
        st = s.asr.create_stream(); st.accept_waveform(16000, resample_poly(np.pad(a, (4800, 4800)), 2, 3).astype(np.float32)); s.asr.decode_stream(st)
        hs = ''; ht = []
        for k, t in zip(st.result.tokens, st.result.timestamps):
            for c in k.replace('▁', ' ').lower():
                if c.isalnum(): hs += c; ht.append(max(0, t - .2))
        ref = ''; pos = []
        for w in shown.split():
            pos.append(len(ref)); ref += re.sub(r'[^a-z0-9]', '', re.sub(r'\d+', lambda m: NUM[int(m[0])], plain(w).lower().replace('km', 'kilometres')))
        sm = difflib.SequenceMatcher(None, ref, hs, autojunk=False); mp = {b.a + i: ht[b.b + i] for b in sm.get_matching_blocks() for i in range(b.size)}; mp.setdefault(0, 0.); ks = sorted(mp)
        print(f'   {sm.ratio():.2f} heard: {st.result.text}'); assert sm.ratio() > .72, f'voice unclear: {shown} / {st.result.text}'
        out = resample_poly(a, 2, 1); return out / np.abs(out).max() * .8, [float(np.interp(p, ks, [mp[k] for k in ks])) for p in pos], len(out) / SR

def music(dur, seed):
    """Soft plucked chords, written here so there is nothing to license."""
    n = int(dur * SR); o = np.zeros(n + SR * 4); r = np.random.default_rng(seed); bt = 60 / 92 / 2
    ch = [[220, 261.63, 329.63, 493.88], [174.61, 261.63, 329.63, 440], [196, 246.94, 293.66, 440], [164.81, 246.94, 329.63, 392]]
    for i in range(int(dur / bt)):
        c = ch[i // 8 % 4]; m = int(1.6 * SR); e = np.arange(m) / SR; f = c[[0, 2, 1, 3, 2, 1, 3, 2][i % 8]] * (1 if i % 2 else 1.0); j = int(i * bt * SR)
        o[j:j + m] += (np.sin(2 * np.pi * f * e) + .25 * np.sin(4 * np.pi * f * e) * np.exp(-e * 6)) * np.exp(-e * 3.2) * np.minimum(e / .006, 1) * (.7 + .3 * r.random())
        if i % 8 == 0:
            m = int(8 * bt * SR); e = np.arange(m) / SR; o[j:j + m] += .9 * np.sin(np.pi * c[0] * e) * np.minimum(e / .08, 1) * np.minimum((m / SR - e) / .2, 1)
    d = int(.36 * SR); o[d:] += .28 * o[:-d]; o = sosfilt(butter(2, 2600, fs=SR, output='sos'), o)[:n]; tt = np.arange(n) / SR
    return o * np.minimum(tt / .5, 1) * np.minimum((dur - tt) / 1.2, 1)
def whoosh(l, seed):
    n = int(l * SR); x = np.random.default_rng(seed).normal(size=n); x = sosfilt(butter(2, [180, 900], 'band', fs=SR, output='sos'), x); return x / np.abs(x).max() * np.sin(np.pi * np.arange(n) / n) ** 2
def rms(x): x = x[np.abs(x) > 1e-4]; return math.sqrt(float((x ** 2).mean()))

# ---------- text ----------
def halo(t, f, fill=(255, 255, 255, 255), r=5, k=2.2):
    b = f.getbbox(t); im = Image.new('RGBA', (b[2] + 48, b[3] + 48), (0, 0, 0, 0)); m = Image.new('L', im.size, 0); ImageDraw.Draw(m).text((24, 22), t, font=f, fill=255, stroke_width=1)
    m = m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * k * .8))); im.putalpha(m); im.alpha_composite((lambda q: (ImageDraw.Draw(q).text((24, 22), t, font=f, fill=fill), q)[1])(Image.new('RGBA', im.size, (0, 0, 0, 0)))); return im
def put(im, o, x, y, a=1):
    if a <= .01: return
    if a < .99: o = o.copy(); o.putalpha(o.getchannel('A').point(lambda v: int(v * a)))
    x, y = int(round(x)), int(round(y)); sx, sy = max(0, -x), max(0, -y)
    if sx < o.width and sy < o.height and x < W and y < H: im.alpha_composite(o, (max(x, 0), max(y, 0)), (sx, sy))
def chunks(line, names, f, w=900):
    """One caption per clause, on one or two balanced lines. Place names are never split. Returns (first word index, [rows])."""
    for x in sorted(names, key=len, reverse=True): line = line.replace(x, x.replace(' ', '\u00a0'))
    line = re.sub(r'(\d) km', '\\1\u00a0km', line); o = []; cur = []; i0 = k = 0; ws = line.split(' ')
    def rows(c):
        t = ' '.join(c)
        if f.getlength(t) <= w or len(c) < 2: return [t]
        return min(([' '.join(c[:i]), ' '.join(c[i:])] for i in range(1, len(c))), key=lambda q: max(map(f.getlength, q)))
    for x in ws:
        if cur and (cur[-1][-1] in ',.' or max(map(f.getlength, rows(cur + [x]))) > w): o.append((i0, rows(cur))); cur = []; i0 = k
        cur.append(x); k += len(x.split('\u00a0'))
    o.append((i0, rows(cur))); return [(i, [q.replace('\u00a0', ' ') for q in t]) for i, t in o]
def stack(rows, f):
    ims = [halo(q, f, r=7) for q in rows]; lh = int(f.size * 1.3); im = Image.new('RGBA', (max(i.width for i in ims), ims[0].height + lh * (len(ims) - 1)), (0, 0, 0, 0))
    for k, i in enumerate(ims): im.alpha_composite(i, ((im.width - i.width) // 2, k * lh))
    return im

def edge(c, gap): return 'the edge of ' if gap < -.3 and 'Airport' in c['end']['name'] else ''
def grade(pyr):
    """Lifts dull city imagery so it sits next to Dubai: gentle levels, then a little colour. Same curve for the whole map."""
    # each channel gets its own black point, which takes the haze tint out
    a = pyr[2].reshape(-1, 3); a = a[a.max(1) > 0]; y = a.mean(1); lo = np.percentile(a, 1, axis=0) * .75; mi, hi = np.percentile(y, (50, 99)); l = lo.mean(); g = np.clip(math.log(.40) / math.log(np.clip((mi - l) / max(hi - l, 60), .05, .95)), .72, 1.05)
    lut = np.stack([np.clip((np.arange(256) - q) / max(hi - q, 60), 0, 1) ** g * 236 for q in lo], 1).astype(np.uint8)[None]; o = []; sat = 1.12 if y.mean() and np.abs(a - y[:, None]).mean() < 12 else 1.0
    for q in pyr:
        q = cv2.LUT(q, lut); k = cv2.transform(q, np.full((1, 3), 1 / 3, np.float32)); o.append(cv2.addWeighted(q, sat, cv2.merge([k] * 3), 1 - sat, 0) if sat > 1 else q)
    return o
def facts(c):
    """Every number used in the reel, worked out from the sourced coordinates."""
    A, Z = [DATA['dubai']['places'][k] for k in c['route']]; km = G.inv(*A['lonlat'], *Z['lonlat'])[2] / 1000; s, e = c['start']['lonlat'], c['end']['lonlat']
    az, _, d = G.inv(*s, *e); tip = G.fwd(*s, az, km * 1000)[:2]; gap = km - d / 1000; via = []
    for v in c['via']:
        z, _, r = G.inv(*s, *v['lonlat']); u, off = r * math.cos(math.radians(z - az)) / 1000, abs(r * math.sin(math.radians(z - az))) / 1000
        assert off < .7 and 0 < u < min(km, d / 1000), (v['name'], u, off); via.append(u)
    assert via == sorted(via) and abs(gap) < .06 * km, (via, gap)
    end = f"and it stops just short of {c['end']['name']}." if gap < -.9 else f"and it carries on just past {c['end']['name']}." if gap > .9 else f"and it gets you to {edge(c, gap)}{c['end']['name']}."
    return dict(A=A, Z=Z, km=km, tip=tip, gap=gap, via=via, end=end)

def build(c, out, V):
    F = facts(c); city = c['city']; K = round(F['km']); n = [v['name'] for v in c['via']]
    lines = [f"Let's put Dubai on top of {city}.", f"This is {F['A']['name']} to {F['Z']['name']}, about {K} km.", f"Now the same line in {city}.",
             f"Start at {c['start']['name']}. You pass {n[0]}, {n[1]} and {n[2]},", F['end'], 'And this is Palm Jumeirah, at the same scale.', f'Send this to someone from {city}.']
    gaps = [.25, .3, .75, .45, .12, .9, .9]; S = []; X = []; t = 0
    said = [V.say(l) for l in lines]; over = sum(gaps) + 1.5 + sum(q[2] for q in said) - 29.9
    if 0 < over < 1.1: gaps = [g * (1 - over / sum(gaps)) for g in gaps]   # slightly shorter pauses keep it under 30 s
    for (a, w, d), g in zip(said, gaps): t += g; S.append((t, d)); X.append((a, [t + q for q in w])); t += d
    dur = t + 1.5; assert 15 <= dur <= 30, dur
    word = lambda li, name: X[li][1][next(i for i in range(len(lines[li].split())) if re.sub(r'[.,]', '', ' '.join(lines[li].split()[i:])).startswith(name))]
    V_ = c.get('map')
    if not V_:
        ce = [round((p + q) / 2, 4) for p, q in zip(c['start']['lonlat'], F['tip'])]; V_ = dict(centre=ce, scenes=best_day(*ce)); C = Map(c['id'], V_); c['map'] = V_
    else: C = Map(c['id'], V_)
    D = Map('dubai', DATA['dubai']['map']); C.pyr = grade(C.pyr)
    a0, a1, b0, b1, be = D.xy(F['A']['lonlat']), D.xy(F['Z']['lonlat']), C.xy(c['start']['lonlat']), C.xy(F['tip']), C.xy(c['end']['lonlat']); L = F['km'] * 1000
    wide = max(max(abs(q[0]) / 800, abs(q[1]) / 980) for q in (a1 - a0, b1 - b0)); near = min(13., max(10., L / 2100))
    mid = lambda p, q, m: (*((p + q) / 2), m); pal = C.xy(c['palm_at']['lonlat'])
    # Dubai: drift in, follow the line as it draws, pull back
    d0, d1 = word(1, F['A']['name']), word(1, F['Z']['name']) + .55; x0 = S[2][0] - .35; x1 = x0 + .55; r1 = x1 + .85
    kd = [(0, (*(a0 * .35 + a1 * .65), wide * 1.02)), (max(d0 - .15, .5), (*a0, near * 1.05)), (d0 + .25, (*a0, near * 1.05)), (d1, (*(a0 * .25 + a1 * .75), near * 1.45)), (d1 + .9, mid(a0, a1, wide)), (dur, mid(a0, a1, wide))]
    # city: line settles, travel along it, stop at the end, Palm, final wide
    tv = [word(3, x) for x in n]; te = S[4][0] + .55; tp = S[5][0] - .5; tf = S[6][0] - .5; at = lambda km: b0 + (b1 - b0) * km / F['km']
    sp = np.abs(b1 - b0); fw = min(max(sp[1] / 590, sp[0] / 840, 14.), WK / W * .97); fin = (*((b0 + b1) / 2 - np.array([0, 190 * fw])), fw)   # the whole line sits between the city name and the bars
    kc = [(0, mid(b0, b1, wide)), (r1 - .1, mid(b0, b1, wide)), (max(S[3][0] + .35, r1 + .4), (*b0, near, .8)), (max(tv[0] - .75, r1 + .7), (*(b0 * .8 + at(F['via'][0]) * .2), near, 1)), *[(q, (*at(k), near, 1)) for q, k in zip(tv, F['via'])],
          (te + .2, (*((b1 + be) / 2), near * .85, 1)), (tp - .1, (*((b1 + be) / 2), near * .8, .85)), (tp + .8, (*pal, 11.5, .55)), (tf, (*pal, 10., .75)), (tf + 1, fin), (dur, (*fin[:2], fw * .97))]
    N = int(dur * FPS); T = np.arange(N) / FPS
    def path(k, hold=None):
        k = sorted(k, key=lambda q: q[0]); q = np.array([clamp(v) for _, v in k]); q[:, 2] = np.log(q[:, 2]); p = np.stack([np.interp(T, [z[0] for z in k], q[:, i]) for i in range(4)], 1)
        p = gaussian_filter1d(p, 8, axis=0, mode='nearest'); p[:, 2] = np.exp(p[:, 2]); return np.array([clamp(v) for v in p])
    PD, PC = path(kd), path(kc)
    # Palm cut out of the Dubai imagery
    geo = json.load(open(f'{B}/data/palm.json'))['geo']; pr = [np.array([D.xy(q[:2]) for q in r]) for p in (geo['coordinates'] if geo['type'] == 'MultiPolygon' else [geo['coordinates']]) for r in p]
    al = np.concatenate(pr); pc = (al.min(0) + al.max(0)) / 2; hw = 4200; k = int(2 * hw / RES) * 2; src = D.pyr[0]; ox, oy = int((pc[0] - hw + WK / 2) / RES), int((HK / 2 - pc[1] - hw) / RES)
    patch = cv2.resize(src[oy:oy + k // 2, ox:ox + k // 2], (k, k), interpolation=cv2.INTER_CUBIC); mask = np.zeros((k, k), np.uint8); org = np.array([(ox * RES - WK / 2), HK / 2 - oy * RES])
    cv2.fillPoly(mask, [np.int32(np.stack([(r[:, 0] - org[0]), (org[1] - r[:, 1])], 1) / (RES / 2) * 16) for r in pr], 255, cv2.LINE_AA, 4)
    rim = cv2.dilate(mask, np.ones((5, 5), np.uint8)); shadow = cv2.GaussianBlur(cv2.dilate(mask, np.ones((9, 9), np.uint8)), (0, 0), 16); pw = (np.array([org[0], org[1]]) - pc)   # patch top left relative to the Palm's centre
    # audio: voice at full level, music about 20 dB under it
    v = np.zeros(int(dur * SR) + SR)
    for (s, _), (a, _w) in zip(S, X): j = int(s * SR); v[j:j + len(a)] += a
    v = v[:int(dur * SR)]; mu = music(dur, len(city)); mu *= rms(v) * 10 ** (-20 / 20) / rms(mu); fx = np.zeros_like(v)
    for q, l in ((x0 - .1, .9), (S[3][0] - .1, .8), (tp, .9), (tf, .9)): j = int(q * SR); w = whoosh(l, j); fx[j:j + len(w)] += w[:len(fx) - j] * .035
    mix = np.clip(v + mu + fx, -.98, .98); wav = out[:-4] + '.wav'
    with wave.open(wav, 'w') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    # text
    cf_ = font(62); caps = []
    for li, l in enumerate(lines):
        q = chunks(l, [F['A']['name'], F['Z']['name'], c['start']['name'], c['end']['name'], *n, 'Palm Jumeirah'], cf_)
        for i, (w0, tx) in enumerate(q): caps.append([X[li][1][w0] if i else S[li][0], X[li][1][q[i + 1][0]] if i + 1 < len(q) else S[li][0] + S[li][1] + .3, stack([*tx[:-1], tx[-1].rstrip(',')], cf_)])
    for a, b in zip(caps, caps[1:]): a[1] = min(a[1], b[0] - .05)   # never two captions at once
    cap1 = lambda s: s[0].upper() + s[1:]; lab = lambda s: halo(cap1(re.sub('^the ', '', s)), font(40)); la = {k: lab(k) for k in [F['A']['name'], F['Z']['name'], c['start']['name'], c['end']['name'], *n, 'Palm Jumeirah']}
    fit = lambda o, w: o if o.width <= w else o.resize((w, round(o.height * w / o.width)), Image.LANCZOS)   # long names shrink instead of running into something
    for q in caps: q[2] = fit(q[2], 940)
    head = halo('@offplanwithadam', font(28), (255, 255, 255, 225)); cred = halo(f"Contains modified Copernicus Sentinel data. Places: Wikidata, © OpenStreetMap contributors", font(18), (255, 255, 255, 190), 3)
    title = [halo(q, font(104, '700Bold'), r=12) for q in ('Dubai', f'over {city}')]; sub = {x: halo(x, font(50, '700Bold')) for x in ('Dubai', city)}
    yy = np.arange(H)[:, None]; sh = (1 - .42 * np.clip((yy - 1150) / 260, 0, 1) - .22 * np.clip((330 - yy) / 330, 0, 1)); sh = cv2.merge([np.repeat(sh, W, 1).astype(np.float32)] * 3); kms = {}
    lowr = np.clip((yy - 1010) / 130, 0, 1).astype(np.float32)[..., None]
    route = G.inv(*c['start']['lonlat'], *c['end']['lonlat'])[2] / 1000; bars = [(f"{F['A']['name']} to {F['Z']['name']}", F['km'], LINE), (f"{c['start']['name']} to {c['end']['name']}", route, (1, 1, 1))]
    btx = [(fit(halo(q, font(34), r=4), 720), halo(f'{k:.1f} km', font(34, '700Bold'), r=4)) for q, k, _ in [(cap1(q), k, z) for q, k, z in bars]]
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '2',
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-maxrate', '1600k', '-bufsize', '5M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i, t in enumerate(T):
        m = smooth((t - x0) / (x1 - x0)); cd, cc = PD[i], PC[i]
        bg = D.view(cd) if m <= 0 else C.view(cc) if m >= 1 else cv2.addWeighted(D.view(cd), 1 - m, C.view(cc), m, 0)
        pa = smooth((t - tp - .55) / .45) * (1 - smooth((t - tf - .75) / .3) * 0)
        if pa > 0:
            z = (RES / 2) / cc[2] * (1.18 - .18 * smooth((t - tp - .55) / .5)); o = np.array([CX + (pal[0] - cc[0]) / cc[2], CY - (pal[1] - cc[1]) / cc[2]]) + np.array([pw[0], -pw[1]]) / (RES / 2) * z
            P_ = lambda dy: tilt(cc[3]) @ np.array([[z, 0, o[0]], [0, z, o[1] + dy], [0, 0, 1]]); wp = lambda q, dy=0: cv2.warpPerspective(q, P_(dy), (W, H), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_LINEAR)[..., None] if q.ndim == 2 else cv2.warpPerspective(q, P_(dy), (W, H), flags=cv2.INTER_LINEAR)
            sa = wp(shadow, 26) / 255. * .7 * pa; bg = bg * (1 - sa); ra = wp(rim) / 255. * pa; bg = bg * (1 - ra) + 250 * ra; ma = wp(mask) / 255. * pa; bg = (bg * (1 - ma) + np.clip(wp(patch) * 1.05, 0, 255) * ma).astype(np.uint8)
        far = smooth((cc[2] / near - 1.25) / .3) if t > S[3][0] else 0
        fa_ = smooth((t - tf - .5) / .5); bg = (bg * sh * (1 - .5 * fa_ * lowr)).astype(np.uint8) if fa_ > 0 else (bg * sh).astype(np.uint8)
        surf = np.dstack([bg, np.full((H, W, 1), 255, np.uint8)]).copy(); g = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H, memoryview(surf).cast('B'), W * 4))
        pr_ = smooth((t - d0 - .1) / (d1 - d0 - .1)); q0, q1 = scr(a0, cd), scr(a1, cd)
        if t >= x0:   # the line keeps its length while the map changes under it, then turns into place
            u = smooth((t - x1 + .1) / (r1 - x1)); e0, e1 = scr(b0, cc), scr(b1, cc)
            if u >= 1: q0, q1 = e0, e1
            elif u > 0:
                an = lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0]); r0, r = an(q0, q1), an(e0, e1); r = r0 + ((r - r0 + math.pi) % (2 * math.pi) - math.pi) * u; mm = (q0 + q1) / 2 * (1 - u) + (e0 + e1) / 2 * u
                h = (np.hypot(*(q1 - q0)) * (1 - u) + np.hypot(*(e1 - e0)) * u) / 2 * np.array([math.cos(r), math.sin(r)]); q0, q1 = mm - h, mm + h
        tip = q0 + (q1 - q0) * pr_
        la_ = 1 - pa * (1 - far)   # the line steps aside while the Palm is shown
        if pr_ > 0 and la_ > .01:
            g.push_group(); g.set_line_cap(cairo.LINE_CAP_ROUND)
            for wd, col in ((46, (*LINE, .10)), (32, (*LINE, .14)), (22, (0, 0, 0, .16)), (15, (1, 1, 1, 1)), (8.5, (*LINE, 1))): g.set_line_width(wd); g.set_source_rgba(*col); g.move_to(*q0); g.line_to(*tip); g.stroke()
            g.pop_group_to_source(); g.paint_with_alpha(la_)
        def dot(p, a=1, r=13, fill=(1, 1, 1)):
            if a <= 0: return
            g.arc(*p, r + 4, 0, 7); g.set_source_rgba(0, 0, 0, .3 * a); g.fill(); g.arc(*p, r, 0, 7); g.set_source_rgba(*fill, a); g.fill()
            g.arc(*p, r * .55, 0, 7); g.set_source_rgba(*(LINE if fill == (1, 1, 1) else (1, 1, 1)), a); g.fill()
        L_ = []; dk = 1 - smooth((t - x0 + .1) / .3)
        if pr_ > 0: dot(q0, la_); L_.append((F['A']['name'], q0, dk * smooth((t - d0) / .25)))
        if pr_ >= .999: dot(q1, la_); L_.append((F['Z']['name'], q1, dk * smooth((t - d1) / .25)))
        if t > r1 - .3:
            nx = [*tv[1:], te - .3]; gone = lambda q: 1 - smooth((t - q + .3) / .2)   # one landmark label at a time, in step with the voice
            L_.append((c['start']['name'], q0, smooth((t - r1 + .1) / .3) * max(gone(tv[0]), fa_))); ea = smooth((t - te + .5) / .3)
            if abs(F['gap']) > .9: dot(scr(be, cc), ea * la_, 11, (.1, .13, .17))
            L_.append((c['end']['name'], scr(be, cc) if abs(F['gap']) > .9 else q1, ea))
            for x, vv, tm, tn in zip(n, c['via'], tv, nx): p = scr(C.xy(vv['lonlat']), cc); a = smooth((t - tm + .2) / .25) * (1 - far) * la_; dot(p, a, 9); L_.append((x, p, a * gone(tn)))
            if pa > 0: L_ = [(x, p, a * (1 - pa * (1 - far))) for x, p, a in L_] + [('Palm Jumeirah', scr(pal + np.array([0, 3300]), cc) - np.array([0, 60]), pa * (1 - far))]
        if fa_ > 0:   # the two distances, drawn to scale
            for bi, (_q, km_, col) in enumerate(bars):
                y_ = 1168 + bi * 100; w_ = 860 * km_ / max(b[1] for b in bars) * smooth((t - tf - .7 - bi * .25) / .8); g.set_line_cap(cairo.LINE_CAP_ROUND)
                if w_ > 2: g.set_line_width(12); g.set_source_rgba(*col, fa_); g.move_to(110, y_); g.line_to(110 + w_, y_); g.stroke()
        g.get_target().flush(); im = Image.fromarray(cv2.cvtColor(surf, cv2.COLOR_BGRA2RGBA)); used = []
        for x, p, a in L_:
            o = la[x]; px = min(max(p[0] - o.width / 2, 14), W - o.width - 14) if -60 < p[0] < W + 60 else 9999; py = p[1] - 86; a *= smooth(((1270 if x in n else 1340) - p[1]) / 60)
            if x not in n and x != 'Palm Jumeirah' and pr_ > 0 and p[1] > (q0[1] + q1[1]) / 2 + 40: py = p[1] + 14   # the lower end of the line is labelled below it
            if x in n:   # keep passing names clear of the line
                dv = q1 - q0; below = (dv[0] * (p[1] - q0[1]) - dv[1] * (p[0] - q0[0])) * (1 if dv[0] > 0 else -1) > 0
                if abs(dv[0]) < abs(dv[1]) * .6: px, py = (p[0] - 4, p[1] - 42) if p[0] + o.width < W else (W - o.width - 8, p[1] + 2)
                else: k_ = min(70, o.width / 2 * abs(dv[1] / dv[0])); py = p[1] + 2 + k_ if below else p[1] - 88 - k_
            if any(abs(py - uy) < 52 and px < ux + uw and ux < px + o.width for ux, uy, uw in used): py = p[1] + 4
            if py < 262: a *= smooth((py - 222) / 40)   # never over the city name
            if a > .05: used.append((px, py, o.width))
            put(im, o, px, py, a)
        if fa_ > 0:
            for bi, (o1, o2) in enumerate(btx): put(im, o1, 110 - 28, 1168 + bi * 100 - 78, fa_); put(im, o2, 970 + 28 - o2.width, 1168 + bi * 100 - 78, fa_)
        if 0 < pr_ and t < r1 + 4 and t < S[3][0] + .2:   # running distance
            k_ = f"{round(F['km'] * pr_)} km"; o = kms.setdefault(k_, halo(k_, font(76, '700Bold'), r=9)); mp = (q0 + tip) / 2 if pr_ >= 1 else tip; sd = 1 - smooth((t - S[3][0]) / .2); put(im, o, min(max(mp[0] + 26, 20), W - o.width - 20), mp[1] + 16, sd * smooth((t - d0 - .1) / .2))
        put(im, head, W / 2 - head.width / 2, 120); put(im, cred, W / 2 - cred.width / 2, H - 100)
        ta = 1 - smooth((t - S[0][0] - S[0][1] + .1) / .3)
        for j, o in enumerate(title): put(im, o, W / 2 - o.width / 2, 250 + j * 118, ta)
        for x, a in (('Dubai', (1 - ta) * (1 - m)), (city, m)): put(im, sub[x], W / 2 - sub[x].width / 2, 165, a)
        for s, e, o in caps:
            if s - .04 <= t < e: put(im, o, W / 2 - o.width / 2, 1440 - o.height / 2, min(1, (t - s + .08) / .12))
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); assert ff.wait() == 0; os.remove(wav)
    return dict(dur=round(dur, 1), km=round(F['km'], 2), gap_km=round(F['gap'], 2), voice_over_music_db=round(20 * math.log10(rms(v) / rms(mu)), 1), lines=lines, starts=[round(s[0], 2) for s in S])

def caption_text(c):
    F = facts(c); K = round(F['km']); city = c['city']; g = abs(round(F['gap'], 1)); n = [v['name'] for v in c['via']]; a, z = F['A']['name'], F['Z']['name']
    end = f"stops about {g} km short of {c['end']['name']}" if F['gap'] < -.9 else f"ends about {g} km past {c['end']['name']}" if F['gap'] > .9 else f"gets you to {edge(c, F['gap'])}{c['end']['name']}"
    x = (f"{a} to {z} is about {K} km in a straight line. Put that same line over {city}, starting at {c['start']['name']}, and it passes {n[0]}, {n[1]} and {n[2]}, then {end}.\n\n"
         f"If you know {city}, does Dubai feel bigger or smaller than you thought?\n\nStraight line distances, not driving. Both maps are at the same scale. Sources: Wikidata, OpenStreetMap contributors, Copernicus Sentinel-2.\n\n"
         f"Which city should I do next?\n\nAdam // Savills\n+971 58 591 1002\n\n#{city.replace(' ', '')} {c['tag']} #ExpatsInDubai #DubaiRealEstate #OffPlanWithAdam")
    assert x.count('#') == 5 and '—' not in x and '–' not in x and 'exclusive projects' not in x.lower(); return x

def check(out, dur):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', out])); k = {s['codec_type']: s for s in j['streams']}
    assert k['video']['width'] == W and k['video']['height'] == H and 'audio' in k and abs(float(j['format']['duration']) - dur) < .3 and 15 <= dur <= 30
    v = subprocess.run(['ffmpeg', '-i', out, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr; m = float(re.search(r'mean_volume: ([-\d.]+)', v)[1]); assert -26 < m < -10, m
    assert 1e6 < os.path.getsize(out) < 9e6, os.path.getsize(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--count', type=int, default=9); ap.add_argument('--dry'); ap.add_argument('--only'); A = ap.parse_args(); load = lambda p, d: json.load(open(p)) if os.path.exists(p) else d
    P = load(f'{B}/data/overlay_pool.json', []); up, qp, cp, apth = f'{B}/overlay_used.json', f'{R}/trial/queue_live.json', f'{R}/trial/first_comments.json', f'{B}/added.json'; used = load(up, {}); made = 0; bad = 0; V = None
    todo = [c for c in P if (c['city'] in A.only.split(',') if A.only else c['id'] not in used)]
    for c in todo: SAY.update({k: v for k, v in c.get('say', {}).items() if k not in SAY})   # local names, so the voice loads once
    for c in todo:
        if made >= A.count or bad > 8: break
        kid = f"c{sum(v['reel'][0] == 'c' for v in used.values()) + 1 + (made if A.dry else 0):04d}"; out = f"{A.dry or R + '/v'}/{kid}.mp4"; os.makedirs(os.path.dirname(out), exist_ok=True)
        try:
            V = V or Voice(); r = build(c, out, V); check(out, r['dur']); cap = caption_text(c)
        except Exception as e:
            print('SKIP', c['city'], repr(e)[:300], flush=True); bad += 1
            for f in (out, out[:-4] + '.wav'):
                if os.path.exists(f): os.remove(f)
            if isinstance(e, AssertionError): used[c['id']] = dict(city=c['city'], reel='failed', why=str(e)[:120])   # network trouble is not recorded, so it is tried again
            if not A.dry: json.dump(used, open(up, 'w'), ensure_ascii=False, indent=0)
            continue
        made += 1; print(kid, c['city'], r['dur'], flush=True)
        for f in os.listdir(f'{CACHE}/sat'):
            if not f.startswith('dubai') and not A.dry: os.remove(f'{CACHE}/sat/{f}')
        if A.dry: open(out[:-4] + '.txt', 'w').write(cap); continue
        used[c['id']] = dict(city=c['city'], reel=kid, scenes=c['map']['scenes']); q, fc, ad = load(qp, {}), load(cp, {}), load(apth, {})
        q['items'][kid] = [f'{BASE}{kid}.mp4', cap]; q['order'].append(kid); fc[kid] = f"Where in {c['city']} should I start the line next time? Tag someone who knows it well."; ad[kid] = TODAY.isoformat()
        json.dump(q, open(qp, 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(fc, open(cp, 'w'), ensure_ascii=False, indent=1); json.dump(ad, open(apth, 'w'), indent=0); json.dump(used, open(up, 'w'), ensure_ascii=False, indent=0)
    print('overlay built', made)

if __name__ == '__main__': main()
