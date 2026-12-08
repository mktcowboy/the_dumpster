import json,re,glob
from bs4 import BeautifulSoup
def grid(t):
    rows=t.find_all('tr'); G=[]; pend={}
    for r,tr in enumerate(rows):
        row=[];c=0;cells=tr.find_all(['td','th'],recursive=False)
        it=iter(cells)
        while True:
            if (r,c) in pend: row.append(pend.pop((r,c))); c+=1; continue
            try: cell=next(it)
            except StopIteration: break
            cs=int(re.sub(r'\D','',cell.get('colspan','1')) or 1); rs=int(re.sub(r'\D','',cell.get('rowspan','1')) or 1)
            for k in range(cs):
                row.append(cell)
                for j in range(1,rs): pend[(r+j,c)]=cell
                c+=1
        while (r,c) in pend: row.append(pend.pop((r,c))); c+=1
        G.append(row)
    return G
def stars(cell):
    m=re.search(r'"stars":\{"wt":"(\d)"',cell.get('data-mw','') or '')
    if m: return int(m.group(1))
    for img in cell.find_all('img'):
        a=(img.get('alt') or '')+(img.get('src') or '')
        m=re.search(r'(\d)\s*star|Michelin_?star',a,re.I)
    return 0
out=[]
for f in glob.glob('raw/wk_List_of_Michelin-starred*.html'):
    title=f.split('wk_')[1][:-5]
    soup=BeautifulSoup(open(f).read(),'html.parser')
    for t in soup.find_all('table',class_='wikitable'):
        G=grid(t)
        if not G: continue
        hdr=[c.get_text(' ',strip=True) for c in G[0]]
        if 'Name' not in hdr: continue
        years=[(i,h) for i,h in enumerate(hdr) if re.match(r'20\d\d',h)]
        li,ly=years[-1]
        sec=t.find_previous(['h2','h3']); sec=sec.get_text(strip=True) if sec else ''
        for row in G[1:]:
            if len(row)<4: continue
            name=row[hdr.index('Name')].get_text(' ',strip=True)
            name=re.sub(r'\s*\[.*?\]','',name)
            s=stars(row[len(row)-(len(hdr)-li)]) if len(row)<len(hdr) else stars(row[li])
            if s:
                out.append(dict(restaurant=name,cuisine=row[1].get_text(' ',strip=True),location=row[2].get_text(' ',strip=True),section=sec,edition=ly[:4],stars=s,src='https://en.wikipedia.org/wiki/'+title))
mx={}
for o in out: mx[o['src']]=max(mx.get(o['src'],''),o['edition'])
out=[o for o in out if o['edition']==mx[o['src']]]
json.dump(out,open('mich_rows.json','w'),ensure_ascii=False,indent=0)
from collections import Counter
print(len(out),Counter((o['src'].split('in_')[-1],o['edition'],o['stars']) for o in out))
