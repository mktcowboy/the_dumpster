import json,sys,re
from bs4 import BeautifulSoup
def walk(d):
    if isinstance(d,dict):
        yield d
        for v in d.values(): yield from walk(v)
    elif isinstance(d,list):
        for v in d: yield from walk(v)
def extract(html):
    soup=BeautifulSoup(html,'html.parser')
    out=[];meta={}
    for sc in soup.find_all('script',type='application/ld+json'):
        try: d=json.loads(sc.string or '')
        except: continue
        for o in walk(d):
            if o.get('dateModified') and 'dateModified' not in meta: meta['dateModified']=o['dateModified']
            if o.get('@type')=='ItemList':
                meta.setdefault('name',o.get('name'))
                for i,el in enumerate(o.get('itemListElement',[])):
                    it=el.get('item',el) if isinstance(el,dict) else {}
                    if not isinstance(it,dict) or not it.get('name'): continue
                    a=it.get('address') or {}
                    if isinstance(a,list): a=a[0] if a else {}
                    if isinstance(a,str): a={'name':a}
                    cu=it.get('servesCuisine')
                    if isinstance(cu,list): cu=', '.join(cu)
                    out.append(dict(name=it['name'].strip(),pos=el.get('position',i+1),locality=a.get('addressLocality',''),region=a.get('addressRegion',''),cuisine=cu or ''))
    t=soup.find('title'); meta['title']=t.text.strip() if t else ''
    return out,meta
if __name__=='__main__':
    o,m=extract(open(sys.argv[1],errors='ignore').read())
    print(m,len(o)); [print(x) for x in o[:5]]
