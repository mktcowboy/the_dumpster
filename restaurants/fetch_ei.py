import json,subprocess,hashlib,os,html,re
from bs4 import BeautifulSoup
from extract import extract,walk
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
S=json.load(open('sources_ei.json'))
def get(u):
    fn='raw/'+hashlib.md5(u.encode()).hexdigest()[:10]+'.html'
    if not os.path.exists(fn) or os.path.getsize(fn)<5000:
        subprocess.run(['curl','-sL','-A',UA,'-o',fn,u])
    return open(fn,errors='ignore').read()
rows=[];log=[]
for src,m in S.items():
    for key,u in m.items():
        city,st=key.split('#')[0].split('|')
        h=get(u); items,meta=extract(h)
        soup=BeautifulSoup(h,'html.parser')
        date=meta.get('dateModified','')
        if src=='eater':
            nd=soup.find('script',id='__NEXT_DATA__')
            addr={}
            if nd:
                txt=nd.string
                m2=re.search(r'"permalink": ?"'+re.escape(u)+r'", ?"title": ?"[^"]*", ?"publishedAt": ?"([^"]+)"',txt)
                pa=re.findall(r'"publishedAt":\s*"([^"]+)"',txt)
                d=json.loads(txt)
                for o in walk(d):
                    if isinstance(o.get('venue'),dict) and o.get('name') and o['venue'].get('address'):
                        addr.setdefault(o['name'],o['venue']['address'])
                if m2: date=m2.group(1)
            listname='Eater 38 / Essential'+(' (Strip)' if 'strip' in u and 'off' not in u else ' (Off-Strip)' if 'off-strip' in u else '')
            for it in items:
                rows.append(dict(restaurant=html.unescape(it['name']),city=city,state=st,list='Eater Essential (38) map',edition=date[:10],distinction='Eater essential'+(' (Strip)' if 'las-vegas-strip' in u else ' (Off-Strip)' if 'off-strip' in u else ''),rank='',cuisine='',address=addr.get(it['name'],''),url=u))
            log.append((src,city,len(items),date[:10],meta.get('title')))
        else:
            hs=[x.get_text(' ',strip=True) for x in soup.find_all(['h2','h3'])]
            names=[]
            mk=[m for m in ('THE SPOTS','All Spots') if m in hs]
            if mk:
                for x in hs[hs.index(mk[0])+1:]:
                    if x in names or x=='Suggested Reading' or x.startswith('How to get into'): break
                    if x=='Find The Best Spots Nearby': continue
                    names.append(x)
            ld={html.unescape(i['name']):i for i in items}
            if not names: names=list(ld.keys())
            top25='Meet our 25 highest-rated restaurants.' in hs
            for i,n in enumerate(names):
                li=ld.get(n,{})
                rows.append(dict(restaurant=n,city=city,state=st,list='The Infatuation – Best Restaurants'+('' ),edition=date[:10],distinction='Top 25' if top25 else 'Best restaurants guide',rank='',cuisine=li.get('cuisine',''),address='',url=u))
            log.append((src,city,len(names),date[:10],meta.get('title')))
json.dump(rows,open('ei_rows.json','w'),ensure_ascii=False,indent=0)
for l in log: print(l)
