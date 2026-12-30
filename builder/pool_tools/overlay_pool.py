"""Builds builder/data/overlay_pool.json for the Dubai over your city reels.
Cities: GeoNames cities15000. Landmarks: Wikidata, within 700 m of the line. Run from any folder:
pip install phonemizer espeakng-loader pyproj requests fonttools; python3 builder/pool_tools/overlay_pool.py [--cc GB,IN] [--secs 600]
Safe to stop and rerun: finished cities are kept in the cache folder."""
import argparse, concurrent.futures as cf, io, json, math, os, re, sys, time, unicodedata, zipfile
import requests
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B)
import overlay as O
UA = {'User-Agent': 'map-research/1.0', 'Accept': 'application/sparql-results+json'}; CD = f'{O.CACHE}/pool'; os.makedirs(CD, exist_ok=True); G = O.G
# expat audiences first, with a lower size limit
TAG = dict(GB='BritsInDubai', IN='IndiansInDubai', PK='PakistanisInDubai', IE='IrishInDubai', AU='AussiesInDubai', ZA='SouthAfricansInDubai', US='AmericansInDubai', CA='CanadiansInDubai', PH='FilipinosInDubai', EG='EgyptiansInDubai', FR='FrenchInDubai', DE='GermansInDubai',
           IT='ItaliansInDubai', NL='DutchInDubai', NZ='KiwisInDubai', NG='NigeriansInDubai', KE='KenyansInDubai', SA='SaudisInDubai', TR='TurksInDubai', ES='SpanishInDubai', PL='PolishInDubai', BR='BraziliansInDubai', BD='BangladeshisInDubai', JO='JordaniansInDubai', MA='MoroccansInDubai')
LOW = 'GB IE AU NZ CA US ZA DE FR NL BE CH AT IT ES PT SE NO DK FI PL GR'.split()
OFF = 'UA RU SY YE SD SS AF KP PS IL IR IQ MM HT LY SO BY CU VE LB AE ML BF CD CF CN'.split()   # conflict, sanctions, or no Instagram audience
GOOD = re.compile(r'airport|stadium|museum|bridge|universit|park|beach|palace|castle|tower|skyscraper|station|cathedral|basilica|temple|zoo|shopping|square|garden|fort|monument|lighthouse|theat|opera|neighbou?rhood|suburb|district|town|borough|quarter|lake|island|harbou?r|port|arena|racecourse|race track|galler|hill|abbey|minster|market|bay|pier|reservoir|locality')
BAD = re.compile(r'event|attack|shooting|disaster|accident|murder|prison|cemeter|concentration|battle|massacre|football club|team|school|hospital|county|province|diocese|election|former|destroyed|abandoned|demolish|military|air base|embassy|nightclub|nuclear|constituency|historical country|census|metropolitan area|municipality of|slum|crime|terror|company|business|enterprise|airline|television|radio|newspaper|season|tournament|club|edition|mausoleum|rail(way)? line|rapid transit|province|state of|federal|league|governing body|sports federation|archipelago|ship|science park|sovereign|country|geographic region|peninsula|bus station|landfill|quarry|proposed|unbuilt|planned|cancelled|administrative|public body|labor camp|internment|killing|police|tram stop|metro station|railway station|train station|underground station|office of|cultural property designation|research institute|academy of sciences|conservator|legislat|hotel|apartment|condominium|residential building|house of prayer')
BADN = re.compile(r"[\d.,()/&:;\"]|cemeter|prison|massacre|air base|\bRAF\b|hospital|crematori|siege|bombing|disaster|constituency|diocese|province|district$|county|metropolitan|municipal|\bF\.?C\b|line$|memorial|sewage|power station|council|airfield|borough of|great britain|^SS |^HMS |^INS |correctional|detention|union|association|federation|science park|gaol|jail|tomb|ruins|taluk|tehsil|mandal|subdistrict|dachau|stasi|holocaust|apartheid|genocide|nazi|gulag|war |wars|occupation|execution|signature tower|race club|station|terminal|college|institute|campus|hochschule|synagogue|jewish|islamic|mosque|temple of|masonic|hostel|consulate|ministry|parliament|headquarters|interchange|^Port of|catholic university|medical|sewer|dump|slum|racial|slave", re.I)
HOME = 'GB IE IN PK ZA AU NZ PH CA'.split()   # biggest expat groups in Dubai: slightly less famous stops are fine
# removed by hand after reading every route: obscure, closed, ambiguous or awkward to say
BAN = set("""Island of Montreal|Hydro-Quebec|Fallowfield Stadium|Downsview Airport|Sonagachi|Neuengamme|Rote Flora|Dialogue in the Dark|Moldauhafen|Fakir Khana|Baba and Bhit Islands|Lucky One Mall|Gurusaday Museum|State Archaeological Museum|Modern Two|Newburn|Generali Tower|Chevy Chase View|Python Bridge|Defence Line of Amsterdam|Pampus|Gas Company Tower|Lucas Museum of Narrative Art|SkyBridge|Island Resort|Pulau Semakau|Ma Wan|Claro Arena|Universidad Mayor|University of Santiago|Tōgō-chō|Aichi University|Vienna Twin Tower|Sokhumi State University|Flakfortet|Taastrup|Uzvaras parks|Panteion University|Holy Trinity Church|Studio Aalto|Lake Bodom|Otopeni|Westpark|Gauting|Panamerican University|Monument to Cuauhtémoc|Anjou|Narberth|Edith Cowan University|Chinese Culture University|Hull|Kista|Tyresö Palace|Kyung Hee University|King Juan Carlos University|Bennerley Viaduct|Cotgrave|Soho House|St Chad's Cathedral|Ringland|Trowbridge|Capital Tower|Empire Tower|Kyoto University of Education|Birchwood|North Road|Failsworth|Colwyn|Bentley University|Fairmount Heights|Samuel Goldwyn Theater|Forum of the Ox|Jurong Bird Park|Capital One Arena|Scotia Plaza|Söder Torn|Konstfack|Pomáz|Dunakeszi|Rákóczi Bridge|Bang Khen|Living Theatre|The Living Theatre|Cliffside Park|New York Life Building|Copper Box|Tokyo Stock Exchange|Keio Arena Tokyo|Latina|Allianz Tower|Premiership Rugby|World Sailing|Wagener Stadium|Montreal|Riverbank Arena|Indian Coffee House|The Imperial|English Football Hall of Fame|Barton Swing Aqueduct|Codnor Castle|Borthwick Castle|Dalhousie Castle|Galen Center|Bank of America Plaza|Folies Bergère|Palais Bourbon|Sharon Hill|Morningside|Brandeis University|Suffolk University|Bierpinsel|San Carlo al Corso|IJsselmonde|Montevideo|Bielany|Peng Chau|The Center|One Island East|One Raffles Place|Singapore Island|Burapha Withi Expressway|Bang Na|Dunaharaszti|Kista Science Tower|Taylor's University|Tun Perak Tower|Maxis Tower|Free University of Tbilisi|Megatrend University|Dobanovci|Zunda Towers|Electricity Museum|Budapest District IV|Sydney Football Stadium II|Mascot|Dunboyne|Maslak Pavilion|Cathedral of the Holy Spirit|Tour First|Abovyan|Armenian Railways Museum|Museum of Armenian Medicine|Yeghvard|Davtashen Bridge|National Academy of Design|Equestrian Park|Tokyo Metro Museum|Halásztelek|Citigroup Centre|Yeshiva University|Toyo University|BahnTower|Kleinmachnow|New York Times Building|Seton Hall University|Pace University|Sports Illustrated Stadium|Prudential Center|Rikkyo University|Chuo University|Ajinomoto Stadium|City of Westminster|Istanbul Medipol University|Hamilton Crescent|Lodha World One|The El Dorado|Danube Arena|House of Terror|National Athletics Centre|Megyeri Bridge|Blue House|Tyldesley|Broadway theatre|South of Market|Polytechnic School of Montreal|First Canadian Place|Piazzale Loreto|Trump Tower|Trump World Tower|Superkilen|Anadoluhisarı|Mode Gakuen Cocoon Tower|Hill Dickinson Stadium|Liverpool Hope University|Edinburgh Napier University|Glasgow Caledonian University|Nottingham Trent University|Lumpinee Boxing Stadium|Karen Demirchyan Complex|Monument to the Ghetto Heroes|San Isidro|Parc del Laberint d'Horta|Madrid Arena|University of London|East End of London|Bruges|Funkturm Berlin|Westend|Everton|United Nations University|Strawberry Arena|The New School|Brooklyn Tower|Arena Birmingham|Alway|Ashtown Castle|Barolo Palace|Nollendorfplatz|Wittenbergplatz|Lichtenberg|Erebuni Airport|Medical|Noordeinde Palace|Parken Stadium|Ramana Tower|University of California""".split('|'))
# whole routes removed by hand. If a filter above changes, the ids can shift, so read the list again
DROP = '1819729 4140963-2 4140963-3 4140963-4 3054643-3 264371 2158177-2 4887398-2 1850147-4 1275339-2 2618425 3117735 360630-4'.split()
LAND = re.compile(r'airport|stadium|bridge|tower|palace|castle|museum|cathedral|basilica|abbey|beach|zoo|park|arena|square|fort|opera|skyscraper|racecourse|race track|botanical|galler|amphitheat|lighthouse|monument|pier|university|harbou?r|theat')
THE = re.compile(r"Museum|Galler| of |Library|Botanic|^(Eiffel|Colosseum|Pantheon|Parthenon|Louvre|Golden Horn|Royal |National |Leaning|Lotus Temple|Red Fort|Tokyo Imperial|Kyoto Imperial|Grande Arche|Melbourne Cricket|Sydney Cricket|Sydney Opera|Élysée|George Washington Bridge|Brooklyn Bridge|Manhattan Bridge|Williamsburg Bridge|Old State House|Olympiastadion|Hungarian State|Berlin State|White House|Empire State|Bronx Zoo|Bosphorus|Tsing Ma|Harbour Bridge|Bank of |Royal|Petersen|Rijks|Brandenburg|Reichstag|Bosphorus|Petronas|Space Needle|Gateway Arch|Hollywood)")
def cities(ccs):
    p = f'{CD}/cities15000.zip'
    if not os.path.exists(p): open(p, 'wb').write(requests.get('https://download.geonames.org/export/dump/cities15000.zip', headers=UA, timeout=60).content)
    R = []
    for l in io.TextIOWrapper(zipfile.ZipFile(p).open('cities15000.txt'), encoding='utf8'):
        f = l.rstrip('\n').split('\t'); cc = f[8]
        if f[6] != 'P' or f[7] in ('PPLX', 'PPLH', 'PPLQ') or cc in OFF or (ccs and cc not in ccs) or int(f[14]) < (150000 if cc in LOW else 500000): continue
        R.append(dict(gid=f[0], city=re.sub(' City$', '', f[1]) if f[1] not in ('Quezon City', 'Kansas City', 'Oklahoma City', 'Mexico City', 'Kuwait City', 'Salt Lake City', 'Ho Chi Minh City', 'Cebu City', 'Benin City', 'Davao City') else f[1], ll=[float(f[5]), float(f[4])], cc=cc, pop=int(f[14])))
    R.sort(key=lambda r: -r['pop']); K = []
    for r in R:   # keep the biggest of any cluster, and never two cities with one name
        if all(r['city'] != k['city'] and G.inv(*r['ll'], *k['ll'])[2] > (22000 if k['pop'] > 5 * r['pop'] else 9000) for k in K): K.append(r)
    K = [k for k in K if k['city'] not in ('The Bronx', 'Yonkers', 'Burnaby', 'Sakai', 'Petaling Jaya', 'Newport', 'Oldham', 'Dudley', 'Barking', 'Bexley', 'Sutton', 'Enfield Town', 'Slough', 'Walsall', 'St Helens', 'Warrington', 'Wigan', 'Manukau', 'Hialeah', 'Oakland', 'Haarlem', 'Espoo', 'Tuen Mun', 'Iztapalapa', 'Johor Bahru', 'Thāne', 'Navi Mumbai', 'Kalyān', 'Ghāziābād', 'Farīdābād', 'Hāora', 'Potsdam', 'Brooklyn', 'Queens', 'Manhattan', 'Staten Island', 'Baku', 'Yerevan', 'Cairo')]; pr = list(TAG); K.sort(key=lambda r: ((pr.index(r['cc']) // 6 if r['cc'] in pr else 9), -r['pop'])); return K
def near(c):
    p = f"{CD}/{c['gid']}.json"
    if os.path.exists(p): return json.load(open(p))
    q = '''SELECT ?i ?l ?c ?s (GROUP_CONCAT(DISTINCT ?tl;separator="|") AS ?t) WHERE { SERVICE wikibase:around { ?i wdt:P625 ?c. bd:serviceParam wikibase:center "Point(%s %s)"^^geo:wktLiteral; wikibase:radius "21". } ?i wikibase:sitelinks ?s. FILTER(?s>=6) FILTER NOT EXISTS{?i wdt:P576 ?e} FILTER NOT EXISTS{?i wdt:P5817 wd:Q56651571}
      ?i rdfs:label ?l. FILTER(lang(?l)="en") ?i wdt:P31 ?ty. ?ty rdfs:label ?tl. FILTER(lang(?tl)="en") } GROUP BY ?i ?l ?c ?s ORDER BY DESC(?s) LIMIT 500''' % tuple(c['ll'])
    for k in range(3):
        try: r = requests.get('https://query.wikidata.org/sparql', params={'query': q}, headers=UA, timeout=58)
        except Exception: time.sleep(3); continue
        if r.status_code == 200:
            o = [dict(q=b['i']['value'].split('/')[-1], n=b['l']['value'], ll=[round(float(z), 6) for z in b['c']['value'][6:-1].split()], s=int(b['s']['value']), t=b['t']['value']) for b in r.json()['results']['bindings']]; json.dump(o, open(p, 'w')); return o
        time.sleep(float(r.headers.get('Retry-After', 6)))
    return None
def speak():
    import espeakng_loader; from phonemizer.backend.espeak.wrapper import EspeakWrapper; from phonemizer.backend import EspeakBackend
    EspeakWrapper.set_library(espeakng_loader.get_library_path()); EspeakWrapper.set_data_path(espeakng_loader.get_data_path()); E = EspeakBackend('en-gb', with_stress=True, language_switch='remove-flags')
    d = O.model('tts-models', O.TTS); tok = {l.rsplit(' ', 1)[0] for l in open(f'{d}/tokens.txt', encoding='utf8')}; known = {l.split(' ', 1)[0] for l in open(f'{d}/lexicon-gb-en.txt', encoding='utf8')} | set(O.SAY)
    def ipa(w):
        x = E.phonemize([w], strip=True)[0]
        for a, b in (('eɪ', 'A'), ('aɪ', 'I'), ('əʊ', 'Q'), ('aʊ', 'W'), ('ɔɪ', 'Y'), ('tʃ', 'ʧ'), ('dʒ', 'ʤ'), ('g', 'ɡ'), ('r', 'ɹ'), ('ɐ', 'ə'), ('̩', ''), ('ɬ', 'l'), ('ᵻ', 'ɪ')): x = x.replace(a, b)
        x = x.replace(' ', ''); return ' '.join(x) if x and all(z in tok for z in x) else None
    return known, ipa
def name(l):
    l = l.replace('’', "'").replace(' International Airport', ' Airport').replace('–', '-').strip(); return 'the ' + l if THE.search(l) and not re.match(r'(the|musée|museo|place|piazza|jardin) ', l, re.I) else l[0].upper() + l[1:]
def pick(c, L, known, skip=()):
    P = []; seen = set()
    for x in L:
        n = x['n']; t = x['t'].lower()
        if n in BAN or BADN.search(n) or len(n) > 30 or not GOOD.search(t) or BAD.search(t) or len(x['ll']) != 2 or n == c['city'] or n in seen or not n[0].isupper() or ('island' in t and x['s'] > 90) or 'dissolved' in t: continue
        seen.add(n); new = [w for w in re.findall(r"[a-z']+", O.plain(name(n)).lower()) if w not in known]; land = bool(LAND.search(t))
        if x['q'] in skip or x['s'] < ((7 if land else 9) if c['cc'] in HOME else (9 if land else 14)): continue
        P.append(dict(x, n=name(n), land=land, v=math.log(x['s']) + .7 * land - 1.1 * len(new) - 1.2 * ('station' in n)))
    P.sort(key=lambda x: -x['v']); P = P[:130]; best = None
    for rt in (('marina', 'dxb'), ('palm', 'dxb'), ('arab', 'dxb'), ('palm', 'burj'), ('marina', 'burj'), ('marina', 'frame'), ('palm', 'frame')):
        A, Z = [O.DATA['dubai']['places'][k]['lonlat'] for k in rt]; km = G.inv(*A, *Z)[2] / 1000
        for a in P:
            for b in P:
                if a is b: continue
                fx = 111.32 * math.cos(math.radians(a['ll'][1])); dx, dy = (b['ll'][0] - a['ll'][0]) * fx, (b['ll'][1] - a['ll'][1]) * 111.2; d = math.hypot(dx, dy)
                if abs(d - km) > .055 * km or abs(dy) > 21 or best and 1.5 * (a['v'] + b['v']) + 3 * P[0]['v'] < best[0]: continue
                cx, cy = (c['ll'][0] - a['ll'][0]) * fx, (c['ll'][1] - a['ll'][1]) * 111.2
                if abs(cx * dy - cy * dx) / d > 6 or not -3 < (cx * dx + cy * dy) / d < d + 3: continue   # the line has to cross the city it is named after
                on = []
                for v in P:
                    px, py = (v['ll'][0] - a['ll'][0]) * fx, (v['ll'][1] - a['ll'][1]) * 111.2; u = (px * dx + py * dy) / d
                    if abs(px * dy - py * dx) / d < .6 and 1.8 < u < min(d, km) - 1.8 and v['n'] not in a['n'] + b['n'] and a['n'] not in v['n'] and b['n'] not in v['n']: on.append((u, v))
                ch = []
                for u, v in sorted(on, key=lambda q: -q[1]['v']):
                    if all(abs(u - w) > 1.6 for w, _ in ch): ch.append((u, v))
                    if len(ch) == 3: break
                if len(ch) < 3 or sum(q['land'] for q in (a, b, *[v for _, v in ch])) < (3 if c['cc'] in HOME else 4): continue
                s = 1.5 * (a['v'] + b['v']) + sum(v['v'] for _, v in ch) - 2.5 * abs(d - km) / km * 10 / 10
                if not best or s > best[0]: best = (s, rt, a, b, [v for _, v in sorted(ch, key=lambda q: q[0])])
    return best
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cc'); ap.add_argument('--secs', type=int, default=3000); A = ap.parse_args(); K = cities(A.cc.split(',') if A.cc else None); known, ipa = speak(); t0 = time.time()
    from fontTools.ttLib import TTFont; cm = TTFont(f'{B}/fonts/Manrope_600SemiBold.ttf').getBestCmap(); show = lambda n: n if all(ord(z) in cm for z in n) else O.plain(n)
    with cf.ThreadPoolExecutor(4) as x: got = list(x.map(lambda c: near(c) if time.time() - t0 < A.secs else (json.load(open(f"{CD}/{c['gid']}.json")) if os.path.exists(f"{CD}/{c['gid']}.json") else None), K))
    out = [dict(c, cc=k, palm_at=c['palm_at'], say={}, score=99) for c, k in zip(O.DATA['cities'], ('GB', 'IN', 'AU'))]; miss = 0; seen = {o['city'] for o in out}; lines = set()
    for c, L in zip(K, got):
        if L is None: miss += 1; continue
        skip = {q['source'].split('/')[-1] for o in out if o['city'] == c['city'] for q in (o['start'], o['end'], *o['via'])}; base = sum(o['city'] == c['city'] for o in out)
        for k in range(base, 6):   # big cities get several routes, never reusing a landmark
            b = pick(c, L, known, skip)
            if not b or b[0] < ((12.5 if c['cc'] in HOME else 15) if k == 0 else 17.5): break
            s, rt, a, z, via = b; skip |= {v['q'] for v in (a, z, *via)}; pt = lambda v: dict(name=show(v['n']), lonlat=v['ll'], source=f"https://www.wikidata.org/wiki/{v['q']}")
            if (a['q'], z['q']) in lines: break
            lines.add((a['q'], z['q'])); say = {}
            for w in re.findall(r"[a-z']+", ' '.join(O.plain(q) for q in [c['city'], a['n'], z['n'], *[v['n'] for v in via]]).lower()):
                if w not in known: say[w] = ipa(w)
            if not all(say.values()): continue
            e = dict(id=c['gid'] + (f'-{k + 1}' if k else ''), city=show(c['city']), cc=c['cc'], source=f"https://www.geonames.org/{c['gid']}", route=list(rt), tag='#' + TAG.get(c['cc'], 'DubaiLife'), start=pt(a), end=pt(z), via=[pt(v) for v in via], palm_at=pt(via[1]), say=say, score=round(s, 1), turn=k)
            try: O.facts(e)
            except AssertionError: continue
            out.append(e)
    out.sort(key=lambda o: o.get('turn', 0))   # every city once, then second routes, and so on
    out = [o for o in out if o['id'] not in DROP]
    print('cities', len(K), 'not fetched', miss, 'usable', len(out), 'needing new pronunciations', sum(bool(o['say']) for o in out)); return out
if __name__ == '__main__':
    o = main(); json.dump(o, open(f'{B}/data/overlay_pool.json', 'w'), ensure_ascii=False, separators=(',', ':'))
