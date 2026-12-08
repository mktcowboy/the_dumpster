import json,re
from collections import Counter,defaultdict
recs=json.load(open('recs.json'))
rows=[x for r in recs for x in r['rows']]
# lists
L={}
for x in rows:
    k=x['list']
    if k not in L: L[k]=dict(name=k,family=x['family'],editions=set(),n=0,via=x['via'] or 'Direct',url=x['source_url'],metros=Counter())
    L[k]['editions'].add(x['edition'][:10]); L[k]['n']+=1; L[k]['metros'][x['metro']]+=1
lists=sorted(L.values(),key=lambda l:(l['family'],l['name']))
li={l['name']:i for i,l in enumerate(lists)}
metros=sorted(set(r['metro'] for r in recs))
mcount=Counter(r['metro'] for r in recs)
core=[m for m in metros if mcount[m]>=20]
mi={m:i for i,m in enumerate(metros)}
fams=sorted(set(l['family'] for l in lists))
fi={f:i for i,f in enumerate(fams)}
def short(x):
    d=x['distinction']
    m=re.match(r'(\d) Michelin star',d)
    if m: return '★'*int(m.group(1))
    if d=='Bib Gourmand': return 'Bib'
    if d.startswith('#'): return d.split(' ')[0]
    if d.startswith('JBF winner: '): return re.sub(r'\s*\(.*','',d[12:])
    if d=='Top 25': return 'Top 25'
    return ''
R=[]
for r in recs:
    seen={}
    for x in r['rows']:
        seen.setdefault(li[x['list']],short(x))
    R.append([r['name'],mi[r['metro']],r['city'],r['state'],r['count'],[[k,v] if v else k for k,v in seen.items()]])
def lab(l):
    n,f=l['name'],l['family']
    if f=='Eater 38 / Essential map': return 'Eater 38'
    if f.startswith('The Infatuation'): return 'Infatuation'
    if f=='Michelin Guide': return 'Michelin'
    if f=='NYT 25 Best (city)': return 'NYT 25'
    if f=='NYT 100 Best NYC': return 'NYT 100 NYC'
    if f=='NYT Restaurant List (national)': return 'NYT 50 (US)'
    if f=='James Beard Awards': return 'JBF'
    if f=="North America's 50 Best": return 'NA 50 Best'
    if f=="World's 50 Best": return "World's 50 Best"
    if f=='Bon Appétit Best New': return 'Bon Appétit'
    if f=='Esquire Best New': return 'Esquire'
    if f=='Texas Monthly Best New': return 'Texas Monthly'
    return n
LS=[[l['name'],fi[l['family']],', '.join(sorted(e for e in l['editions'] if e)),l['n'],('Critic List' if 'Critic' in l['via'] else 'Wikipedia' if 'Wikipedia' in l['via'] else 'Press' if 'Press' in l['via'] else 'Direct'),l['url'],lab(l)] for l in lists]
data=dict(metros=metros,core=core,fams=fams,lists=LS,r=R)
s=json.dumps(data,ensure_ascii=False,separators=(',',':'))
open('pagedata.json','w').write(s)
print(len(s),len(R),len(LS),len(core))
# editions per list summary

