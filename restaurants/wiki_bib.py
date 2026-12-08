import json,re
from bs4 import BeautifulSoup
from wiki_mich import grid
soup=BeautifulSoup(open('raw/wk_List_of_Michelin_Bib_Gourmand_restaurants_in_the_United_States.html').read(),'html.parser')
out=[]
for t in soup.find_all('table',class_='wikitable'):
    G=grid(t)
    hdr=[c.get_text(' ',strip=True) for c in G[0]]
    if 'Name' not in hdr: continue
    years=[(i,h) for i,h in enumerate(hdr) if re.match(r'20\d\d',h)]
    li,ly=years[-1]
    secs=[h.get_text(strip=True) for h in [t.find_previous('h2'),t.find_previous('h3')] if h]
    for row in G[1:]:
        if len(row)<4: continue
        c=row[len(row)-(len(hdr)-li)] if len(row)<len(hdr) else row[li]
        if '✅' in c.get_text():
            out.append(dict(restaurant=re.sub(r'\s*\[.*?\]','',row[0].get_text(' ',strip=True)),cuisine=row[1].get_text(' ',strip=True),location=row[2].get_text(' ',strip=True),section=' / '.join(secs),edition=ly[:4]))
json.dump(out,open('bib_rows.json','w'),ensure_ascii=False,indent=0)
import collections
print(len(out),collections.Counter((o['section'],o['edition']) for o in out).most_common(80))
