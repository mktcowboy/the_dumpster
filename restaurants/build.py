import json,re,unicodedata,csv
from collections import defaultdict,Counter
R=json.load(open('all_rows.json'))
def norm(n):
    n=unicodedata.normalize('NFKD',n.lower()); n=''.join(ch for ch in n if not unicodedata.combining(ch))
    n=n.replace('’',"'").replace('&',' and ').replace('+',' and ')
    n=re.sub(r"\b(by kwame onwuachi|by william bradley|by jose andres)\b",'',n)
    n=re.sub(r"[^a-z0-9 ]",' ',n.replace("'",''))
    n=re.sub(r'\s+and\s+bar\s*$','',n.strip())
    toks=[t for t in n.split() if t not in('the','restaurant','a','and','nyc','cafe','kitchen','la','el','le','los','las','de','di','by','co','company','dc','sf','new','york','house','grill','bbq','taqueria','pizzeria','steakhouse','sushi')]
    if not toks: toks=n.split()
    return ' '.join(sorted(toks))
# metro key
ALIAS={"Dooky Chase's Restaurant":'Dooky Chase Restaurant','2Fifty BBQ':'2Fifty Texas BBQ','Paprika ATX':'Paprika'}
for r in R:
    if r['restaurant'] in ALIAS: r['restaurant']=ALIAS[r['restaurant']]
groups=defaultdict(list)
for r in R:
    r['key']=norm(r['restaurant'])+'|'+r['metro']
    groups[r['key']].append(r)
# canonical name: most common original form
recs=[]
for k,rs in groups.items():
    names=Counter(r['restaurant'] for r in rs)
    fams=sorted(set(r['family'] for r in rs))
    lists=sorted(set(r['list'] for r in rs))
    cities=Counter(r['city'] for r in rs)
    cu=next((r['cuisine'] for r in rs if r['cuisine']),'')
    recs.append(dict(key=k,name=names.most_common(1)[0][0],metro=rs[0]['metro'],city=cities.most_common(1)[0][0],state=Counter(r['state'] for r in rs).most_common(1)[0][0],cuisine=cu,families=fams,lists=lists,count=len(fams),rows=rs))
for rec in recs:
    for r in rec['rows']: r['list_count']=rec['count']; r['canonical']=rec['name']
recs.sort(key=lambda x:-x['count'])
for x in recs[:60]: pass
print(len(recs))
# suspicious merges: groups with multiple distinct names
for rec in recs:
    ns=set(r['restaurant'] for r in rec['rows'])
    if len(ns)>2: print('MULTI',ns)
json.dump(recs,open('recs.json','w'),ensure_ascii=False)

# ---- second pass: merge containment-duplicates within metro (union-find), with manual exclusions
EXCL=[('Cochon','Cochon Butcher'),('Heritage Barbecue','Heritage'),('South Philly Barbacoa','South'),('South','Angelo’s Pizzeria South Philly'),('South','Southwark'),('The Grill',"Renee's Kitchenette and Grill"),('The Modern','The Bar Room at the Modern'),('Kyōten','Kyoten Next Door'),('Kyōten','Kyoten and Kyoten Next Door'),('Kyoten Next Door','Kyoten and Kyoten Next Door'),('Press','Southeast Impression'),('Bar Bludorn','Bludorn'),('Joël Robuchon',"L'Atelier de Joël Robuchon"),('Prime Fish','Omakase Experience by Primefish'),('Marrow','Marrow In The Market'),("Tequila's and La Jefa",'La Jefa'),('Fikscue Thrive City','Fikscue')]
EX=set(frozenset(p) for p in EXCL)
def simp(n):
    n=re.sub(r'\s*[\(\[].*?[\)\]]','',n)
    n=unicodedata.normalize('NFKD',n.lower()); n=''.join(c for c in n if not unicodedata.combining(c))
    n=re.sub(r'^(the|restaurant)\s+','',n)
    return re.sub(r'[^a-z0-9]','',n.replace('&','and').replace('+','and'))
par={i:i for i in range(len(recs))}
def f(i):
    while par[i]!=i: par[i]=par[par[i]]; i=par[i]
    return i
by=defaultdict(list)
for i,r in enumerate(recs): by[r['metro']].append(i)
for m,ix in by.items():
    for a in range(len(ix)):
        for b in range(a+1,len(ix)):
            A,B=recs[ix[a]],recs[ix[b]]
            sa,sb=simp(A['name']),simp(B['name'])
            names_a=set(x['restaurant'] for x in A['rows']); names_b=set(x['restaurant'] for x in B['rows'])
            if any(frozenset((x,y)) in EX for x in names_a for y in names_b): continue
            if len(sa)>=5 and len(sb)>=5 and (sa in sb or sb in sa): par[f(ix[a])]=f(ix[b])
            elif sa==sb: par[f(ix[a])]=f(ix[b])
G=defaultdict(list)
for i in range(len(recs)): G[f(i)].extend(recs[i]['rows'])
recs2=[]
for k,rs in G.items():
    names=Counter(r['restaurant'] for r in rs)
    # prefer the shortest among the most common forms
    nm=sorted(names.items(),key=lambda x:(-x[1],len(x[0])))[0][0]
    nm=re.sub(r'\s*[\(\[].*?[\)\]]','',nm).strip()
    fams=sorted(set(r['family'] for r in rs))
    rec=dict(name=nm,metro=rs[0]['metro'],city=Counter(r['city'] for r in rs).most_common(1)[0][0],state=Counter(r['state'] for r in rs).most_common(1)[0][0],cuisine=next((r['cuisine'] for r in rs if r['cuisine']),''),families=fams,lists=sorted(set(r['list'] for r in rs)),count=len(fams),rows=rs)
    for r in rs: r['list_count']=rec['count']; r['canonical']=nm
    recs2.append(rec)
recs2.sort(key=lambda x:(-x['count'],x['name']))
json.dump(recs2,open('recs.json','w'),ensure_ascii=False)
print('after merge',len(recs2),Counter(r['count'] for r in recs2))
# CSV
with open('us_best_restaurants.csv','w',newline='') as fh:
    w=csv.writer(fh)
    w.writerow(['restaurant','city','state','metro','list_name','list_family','edition','rank_or_distinction','rank','cuisine','list_count','name_as_listed','source_url','retrieved_via'])
    allr=[r for rec in recs2 for r in rec['rows']]
    allr.sort(key=lambda r:(r['metro'],-r['list_count'],r['canonical'],r['family']))
    for r in allr:
        w.writerow([r['canonical'],r['city'],r['state'],r['metro'],r['list'],r['family'],r['edition'],r['distinction'],r['rank'],r['cuisine'],r['list_count'],r['restaurant'],r['source_url'],r['via'] or 'Direct from source'])
print('csv rows',len(allr))
