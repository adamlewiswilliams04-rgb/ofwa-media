import json,re,unicodedata,collections
from shapely.geometry import shape,mapping
P=json.load(open('pool_raw.json'))
used=set("""Aberdeen|Alicante|Amsterdam|Ashford|Athens|Atlanta|Baltimore|Barcelona|Bari|Barnsley|Basildon|Bedford|Belfast|Belo Horizonte|Berlin|Bern|Birmingham|Blackburn with Darwen|Bologna|Bolton|Bordeaux|Boston|Bournemouth, Christchurch and Poole|Bracknell|Bracknell Forest|Bradford|Brentwood|Bridgend|Brighton|Brighton and Hove|Brisbane|Bristol|Brussels|Burnley|Bury|Caerphilly|Calderdale|Calgary|Cambridge|Canterbury|Cape Town|Cardiff|Charlotte|Chelmsford|Cheltenham|Chesterfield|Chiba|Cincinnati|Coimbra|Colchester|Cologne|Columbus|Copenhagen|Coventry|Crawley|Curitiba|Córdoba|Darlington|Dartford|Denver|Derby|Detroit|Dijon|Doncaster|Dortmund|Dresden|Dublin|Dundee|Durban|Eastbourne|Edinburgh|Edmonton|Essen|Exeter|Falkirk|Florence|Fortaleza|Frankfurt|Frankfurt am Main|Freiburg|Freiburg im Breisgau|Gateshead|Genoa|Glasgow|Gloucester|Gold Coast|Granada|Grand Rapids|Guildford|Hamamatsu|Hamburg|Hanover|Harlow|Hartlepool|Heidelberg|Hertsmere|Himeji|Hiroshima|Horsham|Hull|Innsbruck|Ipswich|Johannesburg|Kagoshima|Kanazawa|Kansas City|Karlsruhe|Kawasaki|Kirklees|Kobe|Kraków|Kumamoto|Lancaster|Las Vegas|Leeds|Leicester|Leipzig|Lichfield|Lincoln|Linz|Lisbon|Liverpool|London|Greater London|Los Angeles|Luton|Lübeck|Madrid|Maidstone|Manchester|Greater Manchester|Mannheim|Mansfield|Marseille|Medway|Middlesbrough|Milan|Milton Keynes|Milwaukee|Mississauga|Modena|Montpellier|Munich|Málaga|Münster|Nagoya|Nantes|Naples|Nara|New York City|Newcastle upon Tyne|Newport|Nice|Northumberland|Norwich|Nottingham|Nuremberg|Oklahoma City|Oldham|Omaha|Osaka|Ottawa|Oxford|Padua|Palermo|Paris|Parma|Perugia|Philadelphia|Phoenix|Pisa|Pittsburgh|Plymouth|Porto|Porto Alegre|Portsmouth|Prague|Preston|Reading|Redditch|Rochdale|Rome|Rotherham|Rugby|Runnymede|Rutland|Sacramento|Salford|Salt Lake City|Salzburg|San Antonio|Sapporo|Scottish Borders|Sendai|Sheffield|Solihull|Southampton|St Albans|St Helens|Stafford|Stevenage|Stirling|Stockport|Stockton-on-Tees|Stoke-on-Trent|Strasbourg|Stuttgart|Sunderland|Swansea|Swindon|São Paulo|Tameside|Tamworth|Tandridge|Telford and Wrekin|Thanet|Three Rivers|Toronto|Toulouse|Trafford|Trieste|Tucson|Tulsa|Turin|Utrecht|Vancouver|Verona|Vienna|Wakefield|Warrington|Warsaw|Warwick|Wellington|Welwyn Hatfield|Wichita|Wiesbaden|Wigan|Winchester|Woking|Wolverhampton|Worcester|Worthing|Wrexham|Yokohama|York|Zaragoza|Zurich""".split('|'))
ok={'city','town','municipality','local_authority'}
def clean(n):
    n=re.sub(r'^(City and Borough of|City and County of|City of|Borough of|Royal Borough of|London Borough of|Municipality of|Shire of)\s+','',n)
    n=re.sub(r',.*$','',n);n=re.sub(r'\s*\(.*\)$','',n)
    n=re.sub(r'\s+(County Borough|Municipality|Metropolitan Borough|City Council)$','',n)
    n=re.sub(r'(?<=Glasgow) City$','',n);return n.strip()
key=lambda s:unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
U={key(x) for x in used};out=[];seen=set();names=collections.Counter(key(clean(p['name'])) for p in P)
for p in sorted(P,key=lambda p:-p['pop']):
    c=p['country'];t=p['type'];n=clean(p['name'])
    if not(t in ok and not(c=='France' and t=='local_authority') or (c=='United Kingdom' and t=='county')): continue
    if c=='United Kingdom' and re.search(r'(shire (North|South|East|West)|West$|Northampton$|Hampshire North| and Southampton)',n): continue
    if re.match(r'^(Q\d+|arrondissement|Greater |District|canton)',n,re.I) or 'communaut' in n.lower() or 'métropole' in n.lower() or 'metropolis' in n.lower(): continue
    if n.endswith((' Local','-shi',' County')): continue
    k=key(n);r=4114/p['area']
    if k in U or k in seen or names[k]>1: continue
    if not 3<=r<63 or not .04<r%1<.96 or len(n)>24: continue
    if any(ord(ch)>0x24f and ch not in "’'" for ch in n): continue
    seen.add(k);g=shape(p['geo']).simplify(.0015).buffer(0)
    cs=lambda c:[cs(x) for x in c] if isinstance(c,(list,tuple)) else round(c,4)
    m=mapping(g);out.append(dict(name=n,country=c,area=p['area'],osm_area=p['osm_area'],n=int(r),ratio=round(r,1),rel=p['rel'],geo={'type':m['type'],'coordinates':cs(m['coordinates'])}))
by=collections.defaultdict(list)
for o in out: by[o['country']].append(o)
print({k:len(v) for k,v in by.items()})
W=['United Kingdom','United States','United Kingdom','Australia','Italy','United Kingdom','Spain','Germany','United Kingdom','Canada','France','South Africa','Netherlands','United States','Ireland','Portugal','Japan','Poland','Belgium','Switzerland','Austria','Denmark','Brazil','New Zealand','Czechia','Finland']
O=[]
while any(by.values()):
    for w in W:
        if by[w]: O.append(by[w].pop(0))
json.dump(O,open('../data/places.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(O));
