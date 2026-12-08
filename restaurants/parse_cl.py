import glob,json,re,os
from bs4 import BeautifulSoup
out={}
for f in sorted(glob.glob('raw/cl/*.html')):
    slug=os.path.basename(f)[:-5]
    soup=BeautifulSoup(open(f).read(),'html.parser')
    h1=soup.find('h1'); title=h1.get_text(strip=True) if h1 else ''
    txt=soup.get_text('\n',strip=True)
    m=re.search(r'\n([^\n]+) · (\d{4}) · (\d+) restaurants',txt)
    orig=[a['href'] for a in soup.find_all('a',href=True) if a.get_text(strip=True).lower().startswith('read the original')]
    items=[]
    for li in soup.find_all('li'):
        t=li.get_text(' ',strip=True)
        if ' — ' in t or '—' in t:
            items.append(t)
    out[slug]=dict(title=title,pub=m.group(1) if m else '',year=m.group(2) if m else '',n=int(m.group(3)) if m else 0,orig=orig[0] if orig else '',items=items)
json.dump(out,open('cl.json','w'),ensure_ascii=False,indent=0)
for k,v in out.items(): print(k,'|',v['title'],'|',v['pub'],v['year'],v['n'],len(v['items']),'|',v['orig'][:90])
