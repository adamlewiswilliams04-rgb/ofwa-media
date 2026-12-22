import requests,json,time
UA={'User-Agent':'ofwa-reels/1.0 (adamlewis-williams.com)','Accept':'application/sparql-results+json'}
C={'Q145':'United Kingdom','Q27':'Ireland','Q30':'United States','Q408':'Australia','Q16':'Canada','Q664':'New Zealand','Q38':'Italy','Q29':'Spain','Q142':'France','Q183':'Germany','Q55':'Netherlands','Q31':'Belgium','Q45':'Portugal','Q39':'Switzerland','Q40':'Austria','Q35':'Denmark','Q34':'Sweden','Q20':'Norway','Q33':'Finland','Q36':'Poland','Q213':'Czechia','Q258':'South Africa','Q17':'Japan','Q155':'Brazil'}
rows={}
for q,n in C.items():
    s=f'''SELECT ?i ?iLabel ?a ?p ?r WHERE {{ ?i wdt:P17 wd:{q}; wdt:P402 ?r; wdt:P1082 ?p; p:P2046/psn:P2046/wikibase:quantityAmount ?a. FILTER(?p>{150000 if n in('United States','Japan','Brazil') else __import__('os').environ.get('MINPOP','80000')} && ?a>65000000 && ?a<1500000000) SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}'''
    for t in range(3):
        try:
            x=requests.get('https://query.wikidata.org/sparql',params={'query':s},headers=UA,timeout=90)
            if x.ok: x.json(); break
            print(n,x.status_code,x.text[:80])
        except Exception as e: print(n,str(e)[:120])
        time.sleep(4)
    else: continue
    k=0
    for b in x.json()['results']['bindings']:
        i=b['i']['value'].split('/')[-1]; d=rows.setdefault(i,{'name':b['iLabel']['value'],'country':n,'areas':set(),'pop':0,'rel':b['r']['value']})
        d['areas'].add(round(float(b['a']['value'])/1e6,2)); d['pop']=max(d['pop'],float(b['p']['value']));k+=1
    print(n,k,flush=True); time.sleep(1)
for d in rows.values(): d['areas']=sorted(d['areas'])
json.dump(rows,open('wd.json','w'),ensure_ascii=False); print(len(rows))
