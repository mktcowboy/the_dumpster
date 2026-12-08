import json
from collections import Counter,defaultdict
d=json.load(open('pagedata.json'))
R=[r for r in d['r'] if r[4]>=2]
used=sorted(set(r[1] for r in R)|set(d['metros'].index(m) for m in d['core']), key=lambda i:d['metros'][i])
mm={o:i for i,o in enumerate(used)}
metros=[d['metros'][i] for i in used]
lines=[]
for r in R:
    refs=','.join(str(x) if isinstance(x,int) else (str(x[0]) if x[1]=='Top 25' else f"{x[0]}:{x[1]}") for x in r[5])
    MAIN={'Washington DC':'Washington','San Francisco Bay Area':'San Francisco','Portland, OR':'Portland','Minneapolis–St. Paul':'Minneapolis','Dallas–Fort Worth':'Dallas'}
    city='' if r[2] in (d['metros'][r[1]],MAIN.get(d['metros'][r[1]])) else r[2]
    st='' if city=='' else r[3]
    lines.append(f"{r[0]}~{mm[r[1]]}~{city}~{st}~{refs}")
cov=defaultdict(Counter); tot=Counter()
for r in d['r']:
    m=d['metros'][r[1]]
    if m not in d['core']: continue
    tot[m]+=1
    for x in r[5]: cov[m][x if isinstance(x,int) else x[0]]+=1
covs=';'.join(f"{metros.index(m)}|{tot[m]}|"+','.join(f"{k}={v}" for k,v in cov[m].most_common()) for m in d['core'])
lists=[[l[0],l[1],l[2],l[3],l[4],'' if l[6]==l[0] else l[6]] for l in d['lists']]
out=dict(metros=metros,core=[metros.index(m) for m in d['core']],fams=d['fams'],lists=lists)
open('page_src/compact_meta.json','w').write(json.dumps(out,ensure_ascii=False,separators=(',',':')))
open('page_src/compact_raw.txt','w').write('\n'.join(lines))
open('page_src/compact_cov.txt','w').write(covs)
print(len(lines),len(metros), metros==json.load(open('page_src/compact_meta.json'))['metros'])
