import json,requests,time,math
from shapely.geometry import shape,mapping
from pyproj import Geod
G=Geod(ellps='WGS84');UA={'User-Agent':'ofwa-reels/1.0 (adamlewis-williams.com)'}
W=json.load(open('wd.json'));ids=[(k,d) for k,d in W.items()]
P=[];rej=0
byrel={d['rel']:d for k,d in ids};rels=list(byrel)
for i in range(0,len(rels),40):
    for t in range(3):
        try:
            r=requests.get('https://nominatim.openstreetmap.org/lookup',params={'osm_ids':','.join('R'+x for x in rels[i:i+40]),'format':'jsonv2','polygon_geojson':1,'polygon_threshold':0.0015,'accept-language':'en','addressdetails':1},headers=UA,timeout=90);r.raise_for_status();J=r.json();break
        except Exception as e: print(str(e)[:80]);time.sleep(8);J=[]
    for x in J:
        d=byrel[str(x['osm_id'])];g=x.get('geojson')
        if not g or g['type'] not in('Polygon','MultiPolygon'): rej+=1;continue
        s=shape(g).buffer(0);a=abs(G.geometry_area_perimeter(s)[0])/1e6
        m=[v for v in d['areas'] if abs(v-a)/a<0.015]
        if not m or max(d['areas'])/min(d['areas'])>1.03: rej+=1;continue
        P.append(dict(name=d['name'],osm=x.get('name'),country=d['country'],area=min(m,key=lambda v:abs(v-a)),osm_area=round(a,1),pop=d['pop'],rel=d['rel'],type=x.get('addresstype'),state=x['address'].get('state'),geo=mapping(s)))
    time.sleep(1.3)
json.dump(P,open('pool_raw.json','w'));print(len(P),'ok',rej,'rejected')
import collections;print(collections.Counter(p['country'] for p in P))
