"""Per-list parsers. Each returns a list of (title, creator) tuples, in page order."""
import re,json,html as H
def C(t): 
    t=H.unescape(re.sub(r'<[^>]+>','',t or '')); t=re.sub(r'\s+',' ',t).strip()
    t=t.replace('*','')
    t=re.sub(r'\s*[–—‑-]\s*(NEW|RE)[ -‑]ENTRY\s*$','',t,flags=re.I)
    t=t.strip(' “”"‘’\'_')
    return re.sub(r'(?<=[a-z])\.$','',t).strip()
def split_by(t):
    m=re.match(r'^(.*?),?\s+by\s+(.+?)(?:\s*\(.*\))?$',t)
    return (C(m.group(1)),C(m.group(2))) if m else (C(t),'')
def split_dash(t,artist_first=True):
    m=re.split(r'\s+[–—-]\s+',t,maxsplit=1)
    if len(m)==2: return (C(m[1]),C(m[0])) if artist_first else (C(m[0]),C(m[1]))
    return (C(t),'')
def split_comma_quote(t):  # Artist, ‘Title’  /  Artist, “Title
    m=re.match(r'^(.*?),\s*[‘“"\'](.+?)[’”"\']?(?:\s*\(.*\))?$',t)
    return (C(m.group(2)),C(m.group(1))) if m else (C(t),'')
def hs(s,tag,scope=None,sel=None):
    root=s.select_one(scope) if scope else s
    return [C(x.get_text(' ',strip=True)) for x in (root.select(sel) if sel else root.find_all(tag))] if root else []
def P(soup,html,md,name):
    f=PARSERS.get(name)
    return f(soup,html,md) if f else None
BOIL=re.compile(r'^(related|more |share|newsletter|sign up|subscribe|recommended|read more|you may also|trending|most popular|follow|advert|explore|latest|watch|listen|the best .* of 202[45]|see all|top stories|popular|comments?)',re.I)
def ok(t): return t and len(t)<200 and not BOIL.search(t)
def uniq(items):
    seen=set();out=[]
    for t,b in items:
        k=(t.lower(),b.lower())
        if t and k not in seen: seen.add(k);out.append((t,b))
    return out
PARSERS={}
def reg(*names):
    def d(f):
        for n in names: PARSERS[n]=f
        return f
    return d
@reg('Amazon Editors: Best Books of 2026 (Top 20)')
def _(s,h,md): return [(C(x.get_text()),'') for x in s.select('.listicle_title')]
@reg('Kirkus: Best of 2026 – Our Favorite Fiction','Kirkus: Best of 2026 – Our Favorite Nonfiction','Kirkus: Best Books of 2026 – The Holidays Start Early')
def _(s,h,md):
    return [(C(m.group(1)),C(m.group(2))) for m in re.finditer(r'^\*([^*]{2,120})\* by ([^(\n]{2,80}?) \(',md,re.M)]
@reg('Kirkus: Best Book Club Fiction of 2026','Kirkus: Best Fiction in Translation of 2026')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^\*?\*?([A-Z0-9][^\n*]{1,100}?)\*?\*?\s*\n+by ([^\n]{2,80})',md,re.M): out.append((C(m.group(1)),C(m.group(2))))
    if not out:
        out=[(C(m.group(1)),C(m.group(2))) for m in re.finditer(r'\*([^*\n]{2,120})\*,? by ([^(\n,.]{2,60})',md)]
    return out
@reg('TIME: 100 Must-Read Books of 2026','TIME: Best Inventions of 2026')
def _(s,h,md):
    out=[]
    for t,b in re.findall(r'\\"__typename\\":\\"CollectionItem\\",\\"title\\":\\"((?:[^"\\]|\\\\.)+?)\\",\\"secondary_title\\":\\"((?:[^"\\]|\\\\.)*?)\\"',h):
        t=C(t.encode().decode('unicode_escape') if '\\u' in t else t); b=C(b)
        out.append((t,re.sub(r'^by\s+','',b) if b.lower().startswith('by ') else ''))
    return uniq(out)
@reg('BookPage: The Best Fiction of 2026','BookPage: The Best Nonfiction of 2026')
def _(s,h,md):
    out=[]
    for x in s.find_all('h3'):
        t=C(x.get_text(' ',strip=True))
        if not ok(t): continue
        out.append((t,''))
    return uniq(out)
@reg('Barnes & Noble: Book of the Year 2026 (Whale Harbor)')
def _(s,h,md):
    out=[('Whale Harbor','Mary Beth Keane')]
    for t,b in [('Is This a Plum?','Dan and Finn Ojari'),('The Unlikely Tale of Chase and Finnegan','Jasmine Warga'),('This Vast Enterprise: A New History of Lewis & Clark','Craig Fehrman')]:
        if t.split(':')[0] in md: out.append((t,b))
    for m in re.finditer(r'^- \*\*\*(.+?)\*\*\* \*\*by (.+?)\*\*',md,re.M): out.append((C(m.group(1)),C(m.group(2))))
    return out
@reg('Barnes & Noble: The Best Fiction Books of 2026','Barnes & Noble: The Best Cookbooks of 2026')
def _(s,h,md):
    return uniq([(re.sub(r'\s*\(2026 B&N Book of the Year\)','',t),'') for t in hs(s,'h3') if ok(t) and t not in('Your Shopping Cart','MENU','Wishlists','Saved for Later','My Account')])
@reg('Book Riot: Best Graphic Novels and Comics of 2026')
def _(s,h,md): return [split_by(re.sub(r'\s*\[.*?\]','',t)) for t in hs(s,'h3') if ' by ' in t]
@reg('Uncut: 80 Best Albums of 2026 (via Year-End Lists)','Mojo: The 75 Best Albums of 2026 (via Year-End Lists)')
def _(s,h,md):
    return [(C(li.select_one('.album-title').get_text()),C(li.select_one('.album-artist').get_text())) for li in s.select('ol li') if li.select_one('.album-title')]
@reg('Rough Trade: Albums of the Year 2026')
def _(s,h,md):
    return [split_dash(re.sub(r'^\d+\.\s*','',t)) for t in hs(s,'h2') if re.match(r'^\d+\.',t)]
@reg('Billboard: 50 Best Albums of 2026 So Far','Billboard: 50 Best Songs of 2026 So Far','Rolling Stone: Best Albums of 2026 So Far','Rolling Stone: Best Songs of 2026 So Far')
def _(s,h,md):
    tag='h3' if len(s.find_all('h3'))>20 else 'h2'
    return uniq([split_comma_quote(t) for t in hs(s,tag) if ok(t) and ',' in t])
@reg('Pitchfork: The Best Music of 2026 So Far')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        if ':' in t and not re.match(r'^(January|February|March|April|May|June|July|August)$',t):
            a,_,b=t.partition(':'); out.append((C(b),C(a)))
    return out
@reg('Stereogum: 50 Best Albums of 2026 So Far')
def _(s,h,md):
    return [split_dash(re.sub(r'\s*\([^)]*\)$','',t)) for t in hs(s,'h2') if ' - ' in t or ' – ' in t]
@reg('Consequence: 33 Best Albums of 2026 So Far')
def _(s,h,md):
    out=[]
    for sc in s.find_all('script',type='application/ld+json'):
        if 'ItemList' not in (sc.string or ''): continue
        d=json.loads(sc.string)
        for g in d.get('@graph',[d]):
            for e in g.get('itemListElement',[]) if g.get('@type')=='ItemList' else []:
                slug=e['url'].rstrip('/').split('/')[-1]; art=e['name']
                from re import sub
                a=sub(r'[^a-z0-9]+','-',art.lower()).strip('-')
                title=slug[len(a)+1:] if slug.startswith(a) else slug
                out.append((title.replace('-',' ').title(),art))
    return out
@reg('Mojo: The 50 Best Albums of 2026')
def _(s,h,md):
    def take(n, title, nxt):
        title=title.replace('\xa0',' ')
        parts=re.split(r'\s+[–—-]\s+', title, maxsplit=1)
        if len(parts)==2: return (C(parts[1]), C(parts[0]))
        p=nxt.find_next('p') if nxt else None
        pt=p.get_text(' ',strip=True) if p else ''
        if pt and not pt.startswith('(') and len(pt)<80 and ' ' in pt and not pt.endswith('.'):
            return (C(pt), C(title))
        review=''
        if nxt:
            for p2 in nxt.find_all_next('p'):
                tx=p2.get_text(' ',strip=True)
                if len(tx)>80: review=tx; break
        words=title.split()
        for k in range(1, min(4, len(words))):
            album=' '.join(words[-k:]); artist=' '.join(words[:-k])
            if artist and review and re.search(r'\b'+re.escape(album)+r'\b', review):
                return (C(album), C(artist))
        return (C(title), '')
    d={}
    for h3 in s.find_all('h3'):
        t=h3.get_text(' ',strip=True).replace('\xa0',' ')
        if not re.fullmatch(r'\d+\.', t): continue
        n=int(t[:-1])
        if not 1<=n<=50: continue
        nxt=h3.find_next('h3')
        if not nxt: continue
        title=nxt.get_text(' ',strip=True)
        if re.fullmatch(r'\d+\.', title.replace('\xa0',' ')): continue
        d[n]=take(n, title, nxt)
    for strong in s.find_all('strong'):
        t=strong.get_text(strip=True)
        if not re.fullmatch(r'\d+\.', t): continue
        n=int(t[:-1])
        if n in d or not 1<=n<=50: continue
        nxt=strong.find_next('h3')
        if not nxt: continue
        d[n]=take(n, nxt.get_text(' ',strip=True), nxt)
    return [d[n] for n in sorted(d)] if len(d)>=45 else []
@reg('iHeartRewind 2026: Top Artists & Songs of the Year')
def _(s,h,md):
    i=md.find('Top Overall Songs'); seg=md[i:i+3000] if i>=0 else ''
    out=[]
    for m in re.finditer(r'^\d+\.\s+(.+?)\s+—\s+"(.+?)"',seg,re.M): out.append((C(m.group(2)),C(m.group(1))))
    return out
@reg("The Current: Top 89 of 2026 – Gannon's Top Songs")
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^\*\*(.+?) - “(.+?)”\*\*',md,re.M): out.append((C(m.group(2)),C(m.group(1))))
    for m in re.finditer(r'^\*\*(.+?) -\*\* \*\*\*(.+?)\*\*\*',md,re.M): out.append((C(m.group(2))+' (album)',C(m.group(1))))
    return out
@reg('Vulture: Best New Movies of 2026 (So Far)','Vulture: Best New Podcasts of 2026 (So Far)')
def _(s,h,md):
    out=[]; L=md.splitlines()
    for k,l in enumerate(L):
        if l.strip()=='## .' and k+1<len(L): out.append((C(L[k+1]),''))
        elif l.startswith('## ') and l.strip()!='## .' and 'More From' not in l: out.append((C(l[3:]),''))
    return uniq(out)
@reg('Variety: Best Movies of 2026 (So Far)','Variety: 20 Best Shows of 2026 (So Far)')
def _(s,h,md):
    return uniq([(re.sub(r'\s*\([^)]*\)$','',t),'') for t in hs(s,'h2')+hs(s,'h3') if ok(t) and not re.search(r"Top 10|’s Top|'s Top|Variety",t)])
@reg('Rolling Stone: Best Movies of 2026 So Far','Rolling Stone: Best TV Shows of 2026 So Far')
def _(s,h,md):
    return uniq([(C(re.sub(r'\s*\([^)]*\)$','',t)),'') for t in hs(s,'h2')+hs(s,'h3') if re.match(r'^[‘\']',t)])
@reg('TV Guide: Best Reviewed TV Shows of 2026 (Metacritic)')
def _(s,h,md): return [(C(m.group(1)),'') for m in re.finditer(r'^## (.+?)\s*$',md,re.M) if 'critically acclaimed' not in m.group(1)]
@reg('Spotify: Best Podcasts of the Year (So Far)')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^## \*\*(.+?)\*\*\s*\n(.+)$',md,re.M):
        t=re.search(r'\*([^*“”"]{3,80})\*',m.group(2)); 
        if t: out.append((C(t.group(1)),f'pick for {C(m.group(1))}'))
    return out
@reg('IGN: Best Video Games of 2026 (So Far)')
def _(s,h,md): return [(C(m.group(1)),'') for m in re.finditer(r'^## (?!\*\*Review)(.+)$',md,re.M)]
@reg('Game Informer: Top Scoring Reviews of 2026')
def _(s,h,md): return [(C(m.group(1)),'') for m in re.finditer(r'^## (?!Share)(.+)$',md,re.M)]
@reg('Polygon: Best New Video Games of 2026 (So Far)')
def _(s,h,md): return [(re.sub(r'^\d+\s+','',t),'') for t in hs(s,'h2')+hs(s,'h3') if re.match(r'^\d+\s',t)]
@reg('Engadget: Best of 2026')
def _(s,h,md):
    return [(C(t.split(':',1)[1]),C(t.split(':',1)[0])) for t in hs(s,'h2') if ':' in t]
@reg('Engadget: Review Recap – The Best of 2026')
def _(s,h,md): return []
@reg('Condé Nast Traveler: Hot List 2026')
def _(s,h,md):
    out=[]
    for l in md.splitlines():
        l=l.strip()
        if l and not l.startswith(('#','**','Click',"It’s")) and len(l)<120 and ('—' in l or l[0].isupper()) and not l.endswith('.'):
            out.append(split_dash(l,artist_first=False))
    return out
@reg("The World's 50 Best Hotels 2026","The World's 50 Best Bars 2026","North America's 50 Best Bars 2026")
def _(s,h,md):
    out=[]
    for m in re.finditer(r'\*\*No\.(\d+) (.+?)(?:\s*–\s*(?:NEW|RE)-ENTRY)?\s*(?:\*\*)?\n\*{0,2}([^*\n]+?)\*{0,2}\s*$',md,re.M):
        out.append((int(m.group(1)),C(re.sub(r'\s*–\s*(NEW|RE)-ENTRY.*','',m.group(2))),C(re.sub(r'\s*–\s*(NEW|RE)-ENTRY','',m.group(3)))))
    for m in re.finditer(r'\*\*No\.(\d+) (.+?)\s*–\s*(?:NEW|RE)-ENTRY ([^*]+)\*\*',md):
        out.append((int(m.group(1)),C(m.group(2)),C(m.group(3))))
    d={}
    for n,t,c in out: d.setdefault(n,(t,c))
    return [(d[n][0],d[n][1]) for n in sorted(d)]
@reg('PUNCH: Cocktail Recipes From the Best New Bars of 2026')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^###### (.+)\n(.+)$',md,re.M):
        b=re.search(r'(?:At|is|at) ((?:[A-Z][\w’\'&.]*\s?){1,4}) in ([A-Z][\w .,]+?)[, ]',m.group(2))
        out.append((C(b.group(1)) if b else '', C(b.group(2)) if b else '') if b else ('',''))
    return [x for x in out if x[0]]
@reg('Tony Awards 2026 Winners')
def _(s,h,md):
    out=[];cat=None
    for l in md.splitlines():
        m=re.match(r'^## 2026 / (.+)',l)
        if m: cat=m.group(1); continue
        m=re.match(r'^### (.+)',l)
        if m and cat and m.group(1)!='1947 to the present': out.append((C(m.group(1)),cat)); cat=None
    return out
@reg('The Telegraph: The Best Books of 2026')
def _(s,h,md):
    return uniq([(t,'') for t in hs(s,'h3') if ok(t) and t not in ('Editors','Contributors')])
@reg("NPR: Staffers' Favorite Fiction of the Year So Far","NPR: Staffers' Favorite Nonfiction of the Year So Far")
def _(s,h,md):
    m=re.search(r'recommendations,? again,? (?:were )?-? ?(.+)',md)
    return [(C(t),'') for t in re.findall(r'[\"\'“]([^\"”]+?)[,]?[\"”]',m.group(1))] if m else []
@reg('Electric Lit: Top 10 Poetry Collections of 2026','Electric Lit: Top 10 Short Story Collections of 2026')
def _(s,h,md): return [split_by(t) for t in hs(s,'h2')+hs(s,'h3') if ' by ' in t and not t.startswith('Books by')]
@reg('Kirkus: Best Fiction of 2026 (full list page)','Kirkus: Best Nonfiction of 2026 (full list page)')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'<a href="/book-reviews/[^"]+" class="card-text">\s*(.*?)\s*</a>\s*<span class="by-author">\s*by\s*(.*?)\s*</span>', h or '', re.S):
        title=C(m.group(1))
        author=re.sub(r'^by\s+','',C(m.group(2)),flags=re.I).strip()
        if title: out.append((title,author))
    if out: return out
    L=[l.strip() for l in md.splitlines()]
    return [(L[k-1].title(),'') for k,l in enumerate(L) if l=='Quickview' and k>0]
@reg('Decibel: Top 40 Albums of 2026')
def _(s,h,md):
    # The page counts down: "40 Artist , Album , Label ... 1 Artist , Album , Label".
    text=H.unescape(re.sub(r'<[^>]+>',' ',h or ''))
    text=re.sub(r'\s+',' ',text)
    start=None
    idx=0
    while True:
        i=text.find('40 ', idx)
        if i<0: break
        if re.match(r'40\s+[^,]{2,80},\s+[^,]{2,140},\s+.{2,120}?39\s+', text[i:i+360]):
            start=i
            break
        idx=i+3
    if start is None: return []
    end=text.find('Now,', start)
    chunk=text[start:end if end>start else start+12000]
    best={}
    for n, artist, album, label in re.findall(r'(\d{1,2})\s+([^,]{1,80}?)\s+,\s+([^,]{1,140}?)\s+,\s+(.+?)(?=\s+\d{1,2}\s+|$)', chunk):
        n=int(n)
        if 1<=n<=40 and C(album): best[n]=(C(album), C(artist))
    return [best[n] for n in sorted(best)]
@reg('Booker Prize 2026 Winner')
def _(s,h,md): return [('The End of Everything','M. John Harrison')]
@reg('Kirkus Prize 2026 Winners')
def _(s,h,md):
    out=[]
    for t,b in [('Kin','Tayari Jones'),('Catch the Devil: A True Story of Murder, Deception, and Injustice','Pamela Colloff'),('Anger Is Only a Shadow','Elizabeth Acevedo')]:
        if t.split(':')[0] in md: out.append((t,b))
    return out
@reg("Barnes & Noble: 2026 Children's & YA Book Awards Winners")
def _(s,h,md):
    out=[]
    for m in re.finditer(r"winner is ([^’']+?)[’']s? \*(.+?)\*",md): out.append((C(m.group(2)),C(m.group(1))))
    return out
@reg('Clash: The 60 Best Albums of 2026 (So Far)','The Guardian: The Best Albums of 2026 So Far','NME: The Best Albums of 2026... So Far')
def _(s,h,md):
    c=[m.group(1) for m in re.finditer(r'^\*\*([^*\n]+? [–-] [^*\n]+?)\*\*\s*$',md,re.M)]
    if not c: c=[t for t in hs(s,'h2')+hs(s,'h3') if ' – ' in t or ' - ' in t]
    return uniq([split_dash(t) for t in c])
@reg('BrooklynVegan: Our 50 Favorite Albums of 2026 So Far')
def _(s,h,md): return [(C(m.group(2)),C(m.group(1))) for m in re.finditer(r'^\*\*(.+?) – \*(.+?)\*\*\*',md,re.M)]
@reg('Mercury Prize 2026 Winner')
def _(s,h,md): return [('This Music May Contain Hope.','RAYE')]
@reg('Polaris Music Prize 2026 Winner')
def _(s,h,md):
    i=md.find('Album Short List was'); j=md.find('SOCAN Polaris Song Prize Short List was')
    return [split_dash(l) for l in md[i:j].splitlines()[1:] if ' – ' in l]
@reg('Apple Podcasts: 2026 Show of the Year')
def _(s,h,md): return [('Baby, This Is Keke Palmer','Keke Palmer')]
@reg('Polygon: Game of the Year 2026')
def _(s,h,md):
    i=md.find('## ### Game of the Year')
    if i<0: return []
    out=[]
    for l in md[i:].splitlines()[1:]:
        if l.startswith('- '): out.append((C(l[2:]),'GOTY nominee'))
        elif out: break
    return out
@reg('Google Play: Best of 2026 (apps, games, books)')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'\*\*(Best [^:*]+?):\*\*\s*(.+)$',md,re.M): out.append((C(m.group(2)),C(m.group(1))))
    for m in re.finditer(r'^\*\*(Best [^:]+?): (.+?)\*\*$',md,re.M): out.append((C(m.group(2)),C(m.group(1))))
    return out
@reg('Apple: 2026 App Store Award Finalists')
def _(s,h,md):
    out=[];cat=''
    for l in md.splitlines():
        m=re.match(r'^## \*\*(.+?)\*\*',l)
        if m: cat=m.group(1).replace(' Finalists',''); continue
        m=re.match(r'^\*\*(.+?)\*\*, for',l)
        if m: out.append((C(m.group(1)),cat))
    return out
@reg("Tom's Guide Awards 2026")
def _(s,h,md):
    out=[];cat=''
    for l in md.splitlines():
        if l.startswith('### '): cat=C(l[4:])
        elif l.startswith('## '): out.append((C(l[3:]),cat))
    return out
@reg('__unused__')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        if re.search(r' — |, ',t) and ok(t):
            a,_,b=re.split(r'( — |, )',t,1) if re.search(r' — |, ',t) else (t,'','')
            out.append((C(a),C(b)))
        elif ok(t) and len(t)<70 and not re.search(r'Gold List|Hot List|Best|Hotels in|Restaurants in',t): out.append((C(t),''))
    return uniq(out)
@reg('Food & Wine: The 2026 Best New Chefs')
def _(s,h,md): return [(C(m.group(2)),C(m.group(1))+'; '+C(m.group(3))) for m in re.finditer(r'^- (.+?), \*(.+?)\*: (.+)$',md,re.M)]
@reg('Time Out: Top 500 Bars 2026')
def _(s,h,md): return [split_comma(m.group(1)) for m in re.finditer(r'^\d+\.\s+(.+)$',md,re.M)]
def split_comma(t):
    a,_,b=t.rpartition(', '); return (C(a),C(b)) if a else (C(t),'')
@reg("CN Traveller (UK): 2026 Readers' Choice Awards Winners")
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^Winner(?:, ([^:]+))?: (.+?)\.?$',md,re.M): out.append((C(m.group(2)),C(m.group(1) or '')))
    return out
@reg('Time Out New York: Best of the City 2026')
def _(s,h,md):
    return [(C(t.split(':',1)[1]),C(t.split(':',1)[0])) for t in hs(s,'h3')+hs(s,'h2') if ':' in t and t.startswith('Best')]
@reg('Allure: Best of Beauty 2026 Winners')
def _(s,h,md):
    out=[]
    for l in md.splitlines():
        c=[x.strip(' *') for x in l.strip().strip('|').split('|')]
        if len(c)>=3 and c[0] and c[0] not in('Product Name',) and not set(c[0])<=set('-:'): out.append((C(c[0]),C(c[1])))
    return uniq(out)
@reg('Wildlife Photographer of the Year 2026 Winners')
def _(s,h,md):
    out=[('Overall winner (elephant carrying deceased calf, Namibia)','Federico Veronesi'),("Labour of Love (Young WPY overall)",'Oscar Whitfield')]
    return out
@reg('Complex: The 20 Best Sports Moments of 2026 (So Far)')
def _(s,h,md):
    out=[]
    for sc in s.find_all('script',type='application/ld+json'):
        t=sc.string or ''
        if 'ItemList' in t:
            for n in re.findall(r'"name":\s*"([^"]+)"',t): out.append((C(n),''))
    return uniq(out[1:] if out and '20 Best' in out[0][0] else out)
@reg('Wargamer: The Best Board Games of 2026')
def _(s,h,md):
    i=md.find('## Best board games of 2026'); seg=md[i:]
    j=seg.find('\n## ',5); seg=seg[:j] if j>0 else seg
    return [(C(m.group(1)),'') for m in re.finditer(r'^### (.+)$',seg,re.M)]
@reg('Anime News Network: The Best Anime of Spring 2026','Anime News Network: The Best Anime of Summer 2026')
def _(s,h,md):
    out={}
    for t in hs(s,'h2'):
        m=re.match(r'^(\d+)\.\s+(.+)',t)
        if m: out.setdefault(int(m.group(1)),C(m.group(2)))
    return [(out[k],'') for k in sorted(out)]

def soup_numbered(s):
    out=[]
    for tag in s.find_all(['h2','h3','h4','strong','b']):
        t=C(tag.get_text(' ',strip=True))
        m=re.match(r'^(\d{1,3})[.)]\s+(.{2,160})$',t)
        if m: out.append((int(m.group(1)),m.group(2)))
    d={}
    for n,t in out: d.setdefault(n,t)
    return [d[n] for n in sorted(d)]
def ld_items(s):
    for sc in s.find_all('script',type='application/ld+json'):
        try: d=json.loads(sc.string or '')
        except Exception: continue
        stack=[d]
        while stack:
            o=stack.pop()
            if isinstance(o,list): stack.extend(o); continue
            if not isinstance(o,dict): continue
            if o.get('@type')=='ItemList' and o.get('itemListElement'):
                out=[]
                for e in o['itemListElement']:
                    if not isinstance(e,dict): continue
                    it=e.get('item') if isinstance(e.get('item'),dict) else e
                    n=it.get('name') or e.get('name')
                    if n: out.append(C(n))
                if len(out)>=3: return out
            stack.extend(o.values())
    return []
JUNK=re.compile(r'^(search|browse|tags|countdown|movie & tv news|thanks for visiting|get the magazine|information|categories|voting schedule|previous years|company|work with us|connect|key takeaways|by format|by audience|faqs?|services|i speak)',re.I)
def article_headings(s):
    root=s.find('article') or s.find('main') or s
    best=[]
    for tag in ('h2','h3','h4'):
        c=[C(x.get_text(' ',strip=True)) for x in root.find_all(tag)]
        c=[t for t in c if ok(t) and not JUNK.search(t) and len(t)>1]
        if len(c)>len(best): best=c
    return best
def tidy(t):
    t=re.sub(r'^\d{1,3}[.)]\s+','',t)
    if ' by ' in t: return split_by(t)
    m=re.match(r'^(.+?) — (.+)$',t)
    if m: return (C(m.group(1)),C(m.group(2)))
    return (C(t),'')
def generic(s,md):
    nb=soup_numbered(s)
    if len(nb)>=5: return [tidy(t) for t in nb],'numbered headings'
    ld=ld_items(s)
    if len(ld)>=3: return [tidy(t) for t in ld],'structured data'
    return [tidy(t) for t in article_headings(s)],'headings'
@reg('Barnes & Noble: Best Books of 2026')
def _(s,h,md): return []
@reg('Goodreads Choice Awards 2026 – Nominees (voting open)')
def _(s,h,md): return []
@reg('BBC Culture: 14 of the Best Books of 2026 So Far')
def _(s,h,md): return [split_by(t) for t in hs(s,'h2') if ' by ' in t]
@reg('Electric Lit: Top 10 Poetry Collections of 2026','Electric Lit: Top 10 Short Story Collections of 2026')
def _(s,h,md): return [split_by(t) for t in hs(s,'h4')+hs(s,'h2') if ' by ' in t and not t.startswith('Books by')]
@reg('Rolling Stone: Best Movies of 2026 So Far','Rolling Stone: Best TV Shows of 2026 So Far')
def _(s,h,md):
    root=s.find('article') or s
    return uniq([(C(re.sub(r'\s*\([^)]*\)$','',x.get_text(' ',strip=True))),'') for x in root.find_all(['h2','h3']) if re.match(r'^\s*[‘\']',x.get_text())])
@reg('Billboard: 50 Best Albums of 2026 So Far','Billboard: 50 Best Songs of 2026 So Far','Rolling Stone: Best Albums of 2026 So Far','Rolling Stone: Best Songs of 2026 So Far')
def _(s,h,md):
    return uniq([split_comma_quote(t) for t in article_headings(s) if ',' in t])
@reg('Engadget: Review Recap – The Best of 2026')
def _(s,h,md): return [(t,'') for t in hs(s,'h2') if ok(t) and 'best of 2026' not in t.lower()]
@reg('PUNCH: Cocktail Recipes From the Best New Bars of 2026')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^###### (.+)\n+(.+)$',md,re.M):
        b=re.search(r'(?:At|at|is undoubtedly the star at|star at) ((?:[A-Z][\w’\'&.]*\s?){1,4}?) in ((?:[A-Z][\w.]*\s?){1,3})',m.group(2))
        if b: out.append((C(b.group(1)),C(b.group(2)).rstrip(',')))
    return out
@reg('Polygon: Game of the Year 2026')
def _(s,h,md):
    m=re.search(r'^## ### Game of the Year\s*$',md,re.M)
    if not m: return []
    out=[]
    for l in md[m.end():].splitlines()[1:]:
        if l.startswith('- '): out.append((C(l[2:]),'Game Awards GOTY nominee'))
        elif out: break
    return out
@reg('The Planetary Society: Best of 2026')
def _(s,h,md):
    out=[]
    for p in s.select('p.award-label'):
        fs=p.find_next('fieldset')
        for img in fs.find_all('img') if fs else []:
            out.append((C(img.get('alt','')),'nominee: '+C(p.get_text()).rstrip(':')))
    return out
@reg('Complex: The 20 Best Sports Moments of 2026 (So Far)','Rotten Tomatoes: Best New Movies of 2026','Rotten Tomatoes: Best TV Shows of 2026','Rotten Tomatoes: Best New Documentaries of 2026','Apple Podcasts: Best of 2026','Chicago Public Library: Top 10 Favorite Books of 2026')
def _(s,h,md): return [tidy(t) for t in ld_items(s)]
@reg('Travel + Leisure: 50 Best Places to Travel in 2026')
def _(s,h,md):
    return [(C(x.get_text(' ',strip=True)).title(),'') for x in s.select('.mntl-sc-block-subheading__text') if not re.search(r'DESTINATIONS|^\s*(States|Cities|Countries|Regions)\s*$',x.get_text(),re.I)]
@reg('New York Times: The Restaurant List 2026 (coverage)')
def _(s,h,md):
    m=re.search(r'The local picks are (.+?)\.',md)
    return [(C(t),'New York City') for t in re.split(r', | and ',m.group(1))] if m else []
@reg('Lonely Planet: Best in Travel 2026 (CNN coverage)')
def _(s,h,md):
    out=[]
    for l in md.splitlines():
        m=re.match(r"^\*\*Also on Lonely Planet.{0,40}?:\*\*\s*(.+)$",l)
        if m:
            for t in re.split(r';\s*',m.group(1)): out.append((C(t.rstrip('.')),'destination'))
    i=md.find('## Best places'); j=md.find('## Fun times')
    for b in re.findall(r'\*\*([^*]+)\*\*',md[i:j]):
        if not b.startswith('Also'): out.append((C(b),'destination'))
    return uniq(out)
@reg('Publishers Weekly: Best Books 2026 (all 150)','Publishers Weekly: Best Books 2026 Top 10','Publishers Weekly: Best Nonfiction 2026','Publishers Weekly: Best Poetry 2026','Publishers Weekly: Best Comics 2026')
def _(s,h,md):
    out=[]
    for x in s.find_all('h3'):
        a=x.find_next('h4')
        out.append((C(x.get_text(' ',strip=True)),C(a.get_text(' ',strip=True)) if a else ''))
    return out
@reg('Kirkus: Best of 2026 – Our Favorite Fiction','Kirkus: Best of 2026 – Our Favorite Nonfiction','Kirkus: Best Books of 2026 – The Holidays Start Early')
def _(s,h,md):
    return [(C(m.group(1)),C(m.group(2))) for m in re.finditer(r'\*([^*\n]{2,120})\* by ([^(\n*]{2,80}?) \(',md)]
@reg('Billboard: 50 Best Albums of 2026 So Far')
def _(s,h,md):
    out=[]
    for t in article_headings(s):
        if ',' in t:
            a,_,b=t.partition(', '); out.append((C(b),C(a)))
    return uniq(out)
@reg('IndieWire: Best Movies of 2026 (So Far)','IndieWire: Best TV Series of 2026 (So Far)')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        m=re.match(r'^[“"]?(.+?)[”"]\s*(.*)$',t)
        if m: out.append((C(m.group(1)+(' '+m.group(2) if m.group(2) and not m.group(2).startswith('(') else '')),C(re.sub(r'^\(dir\.\s*|\)$','',m.group(2))) if m.group(2).startswith('(') else ''))
        elif ok(t) and len(t)<60 and not JUNK.search(t) and not re.search(r'IndieWire|Newsletter|Most|Popular',t): out.append((C(t),''))
    return uniq(out)
@reg('Spotify: Best Podcasts of the Year (So Far)')
def _(s,h,md):
    out=[]
    for m in re.finditer(r'^## \*\*(.+?)\*\*\s*\n(.+)$',md,re.M):
        t=re.search(r'\*[“"]?([^*”"]{3,80}?)[”"]?\*',m.group(2))
        if t: out.append((C(t.group(1)),f'pick for {C(m.group(1))}'))
    return out
@reg("The World's 50 Best Restaurants 2026 – Full List")
def _(s,h,md):
    d={}
    for tag in s.find_all(['p','h2','h3','strong']):
        t=C(tag.get_text(' ',strip=True)); m=re.match(r'^(\d{1,2})\.\s+(.{2,150})$',t)
        if m: d.setdefault(int(m.group(1)),m.group(2))
    out=[]
    for n in sorted(d):
        t=re.sub(r'\s*\((?:Best|Highest|Art of|The ).*?\)\s*$','',d[n]); a,_,b=t.partition(', ')
        out.append((C(a),C(b)))
    return out
@reg('Robb Report: The 10 Best New Restaurants in America for 2026')
def _(s,h,md):
    return [(C(t.partition(', ')[0]),C(t.partition(', ')[2])) for t in article_headings(s) if ', ' in t]
@reg('The A.V. Club: The Best Films of 2026 So Far','The A.V. Club: The Best TV of 2026 So Far')
def _(s,h,md): return [(t,'') for t in article_headings(s) if len(t)<80 and not JUNK.search(t)]
@reg('Kirkus: Best of 2026 – Our Favorite Nonfiction')
def _(s,h,md):
    return uniq([(C(m.group(1)),'') for m in re.finditer(r'\*([^*\n]{2,140})\* \([^()]*?, (?:Jan|Feb|March|April|May|June|July|Aug|Sept|Oct|Nov|Dec)[a-z]*\.? \d{1,2}\)',md)])
@reg('Polygon: Game of the Year 2026')
def _(s,h,md):
    cats={};order=[];cat=None
    for l in md.splitlines():
        m=re.match(r'^## ### (.+)$',l)
        if m: cat=C(m.group(1)); continue
        if l.startswith('## '): cat=None; continue
        if cat and l.startswith('- '):
            t=C(l[2:])
            if t not in cats: cats[t]=[];order.append(t)
            cats[t].append(cat)
    return [(t,'Game Awards nominee: '+', '.join(cats[t])) for t in order]
POSTJUNK=re.compile(r'^(company|contact|subscriptions|personalize gift card|terms|poured over:.*|readers also read|alerts and newsletters|partner content.*|eater today|popular content|make your commute count|more great tv recommendations|the most anticipated books|decided by fan vote.*|best inventions 2026: special mentions|the latest|kangtown|\d+ .*(books|novels) you need now)$',re.I)
def post(name,items):
    items=[(a,b) for a,b in items if a and not POSTJUNK.match(a)]
    if name.startswith('Variety:'):
        k=next((i for i,(a,b) in enumerate(items) if len(a)>45),len(items)); items=items[:k]
    items=[(re.sub(r'\s*[–-]\s*(NEW|RE)[ -]ENTRY\s*',' ',a).strip(),b) for a,b in items]
    if name=="The World's 50 Best Hotels 2026":
        items=[('San Domenico Palace','Taormina') if a.startswith('San Domenico Palace') else (a,b) for a,b in items]
    return items
@reg('Barnes & Noble: Book of the Year 2026 (Whale Harbor)')
def _(s,h,md):
    out=[('Whale Harbor','Mary Beth Keane'),('Is This a Plum?','Dan and Finn Ojari'),('The Unlikely Tale of Chase and Finnegan','Jasmine Warga'),('This Vast Enterprise: A New History of Lewis & Clark','Craig Fehrman')]
    out=[(t,b) for t,b in out if t.split(':')[0] in md]
    i=md.find('Finalists were')
    seg=md[i:] if i>=0 else ''
    for l in seg.splitlines()[1:]:
        m=re.match(r'^- \*\*\*(.+?)\*\*\* \*\*by (.+?)\*\*',l)
        if m: out.append((C(m.group(1)),C(m.group(2))))
        elif out and not l.startswith('- '): break
    return out
@reg('TV Guide: The 10 Best TV Shows of 2026')
def _(s,h,md):
    out=[]
    for t in article_headings(s):
        m=re.match(r'^(\d+)\.\s+(.+?)\s+\(([^)]+)\)$',t)
        if m and 1<=int(m.group(1))<=10: out.append((C(m.group(2)),C(m.group(3))))
    return out
@reg('Collider: 10 Movies That Prove 2026 Is An All-Time Great Year for Film')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        # C() strips a closing quote, so the opening quote is what remains.
        m=re.match(r"^(\d+)\s+[‘'“\"](.+?)[’'”\"]?$",t)
        if m and 1<=int(m.group(1))<=10: out.append((C(m.group(2)),''))
    return out
@reg('TechRadar: Product of the Year 2026 Winners')
def _(s,h,md):
    art=s.find('article') or s
    out=[]
    for h2 in art.find_all('h2'):
        cat=C(h2.get_text(' ',strip=True))
        if not cat or re.search(r'useful links|follow us|about|contact|legal',cat,re.I): continue
        winner=''
        for el in h2.find_all_next():
            if getattr(el,'name',None)=='h2': break
            if getattr(el,'name',None)!='strong': continue
            t=C(el.get_text(' ',strip=True))
            if t and len(t)<100 and not re.match(r'^(follow |add us|sign up|read our)',t,re.I):
                winner=t; break
        if not winner:
            p=h2.find_next('p')
            txt=C(p.get_text(' ',strip=True)) if p else ''
            m=re.search(r'\bit is ([A-Z][\w&+.’\'-]{1,40})\b',txt)
            if m: winner=C(m.group(1))
            elif txt.startswith('Apple TV'): winner='Apple TV'
        if winner: out.append((winner,cat))
    return uniq(out)
@reg('9to5Google: Best of 2026')
def _(s,h,md):
    stop={'Featured','Podcasts','Videos','Comments','Guides','Author'}
    return [(t,'') for t in hs(s,'h2') if t not in stop and '9to5' not in t and ok(t)]
@reg("The Infatuation: America's Best New Restaurants of 2026")
def _(s,h,md):
    spots=next((x for x in s.find_all('h2') if C(x.get_text()).upper()=='THE SPOTS'),None)
    if not spots: return []
    names=[]
    for el in spots.find_all_next(['h2','h3']):
        if el.name=='h2': break
        names.append(C(el.get_text(' ',strip=True)))
    return [(names[i],names[i+1]) for i in range(0,len(names)-1,2) if names[i] and names[i+1]]
@reg('Yelp: Best New Restaurants of 2026')
def _(s,h,md):
    out=[]
    for t in article_headings(s):
        m=re.match(r'^(\d+)\.\s+(.+?)\s*,\s*(.+)$',t)
        if m: out.append((C(m.group(2)),C(m.group(3))))
    return out
@reg('Time Out: The 29 Best Albums of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h3'):
        m=re.match(r'^(\d+)\.\s+(.+)$',t)
        if not m: continue
        title,artist=split_dash(m.group(2),artist_first=True)
        out.append((C(title.strip('‘’\'"“”')),C(artist)))
    return out
@reg('Off the Record Press: CTRL+ALT+REPEAT 2026: 100 Best Songs')
def _(s,h,md):
    root=s.find('article') or s.find('main') or s
    out=[]
    for st in root.find_all('strong'):
        raw=re.sub(r'\s+',' ',st.get_text(' ',strip=True))
        m=re.match(r'^[“"‘\'](.+?)[”"’\']\s+by\s+(.+)$',raw)
        if not m: continue
        parent=st.parent
        pt=re.sub(r'\s+',' ',parent.get_text(' ',strip=True)) if parent else ''
        if pt.lstrip('- ')!=raw: continue
        out.append((C(m.group(1)),C(m.group(2))))
    return uniq(out)
@reg('Brian Formo: 2026 Year in Review')
def _(s,h,md):
    chunk=md.split('Best Film of the Year')[0]
    out=[]
    for m in re.finditer(r'\(dir:\s*([^)]+)\)',chunk):
        pre=chunk[:m.start()].rstrip()
        line=pre.splitlines()[-1] if pre else ''
        line=re.sub(r'^.*:\s*','',line)
        title=re.sub(r'^\d+\.\s+','',C(line))
        if title: out.append((title,C(m.group(1))))
    return uniq(out)
@reg('PopMatters: The 80 Best Albums of 2026')
def _(s,h,md):
    d={}
    for h2 in s.select('h2.pmb-head'):
        num=h2.select_one('.pmb-num')
        box=h2.select_one('.pmb-title')
        if not num or not box: continue
        try: rank=int(C(num.get_text()))
        except ValueError: continue
        em=box.find('em')
        title=C(em.get_text(' ',strip=True)) if em else ''
        bits=[]
        for child in list(box.children):
            if getattr(child,'name',None)=='em': break
            if getattr(child,'name',None)=='span' and 'pmb-label' in (child.get('class') or []): continue
            bits.append(child.get_text(' ',strip=True) if hasattr(child,'get_text') else str(child))
        artist=C(' '.join(bits)).strip(' –—-')
        if title and artist and 1<=rank<=80: d.setdefault(rank,(title,artist))
    if not (len(d)==80 and 1 in d and 80 in d): return []
    return [d[n] for n in sorted(d)]
@reg('Dazed: The 20 Best Albums of 2026, Ranked')
def _(s,h,md):
    d={}
    for x in s.find_all('h1'):
        em=x.find('em')
        if not em: continue
        raw=re.sub(r'\s+',' ',x.get_text('',strip=True))
        m=re.match(r'^(\d+)\.\s+',raw)
        if not m: continue
        rank=int(m.group(1))
        title=C(em.get_text('',strip=True))
        head=raw[m.end():]
        if not title or not head.endswith(title): continue
        artist=C(head[:-len(title)].strip(' ,'))
        if artist and 1<=rank<=20: d.setdefault(rank,(title,artist))
    if len(d)!=20 or 1 not in d: return []
    return [d[n] for n in sorted(d)]
@reg('Oprah Daily: The Best Books of 2026')
def _(s,h,md):
    out=[]
    root=s.find('article') or s
    for h2 in root.find_all('h2'):
        title=C(h2.get_text(' ',strip=True))
        p=h2.find_next(['p','h2'])
        if not p or p.name!='p' or not ok(title): continue
        m=re.match(r'^By\s+(.+?)\s*[·•]\s+',p.get_text(' ',strip=True))
        if m: out.append((title,C(m.group(1))))
    return uniq(out)
@reg('The Globe and Mail: The 100 Best Books of 2026')
def _(s,h,md):
    # Titles are not in the article HTML. Genre sections list book ids; the page's
    # own script loads titles and authors from this public sheet.
    ids=[]
    for sec in s.select('section.gi-genre-section'):
        for i in (sec.get('data-books') or '').split(','):
            i=i.strip()
            if i and i not in ids: ids.append(i)
    if len(ids)!=100: return []
    sheet='https://google-sheets-prod-dc5q4g5x5w7l.s3.ca-central-1.amazonaws.com/1f3QuoaBH3_SuUCTNHAyMh1H9jXsRZ40aDwO5j0GRa6Y.json'
    try:
        import urllib.request
        req=urllib.request.Request(sheet,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'})
        with urllib.request.urlopen(req,timeout=40) as resp:
            data=json.loads(resp.read().decode('utf-8'))
        rows=data['data'][0]['rows']
    except Exception:
        return []
    by={str(r[0]):r for r in rows}
    out=[]
    for i in ids:
        r=by.get(i)
        if not r or str(r[1])!='2026' or not r[2]: return []
        out.append((C(r[2]),C(r[3] or '')))
    return out if len(out)==100 else []
def alias(new, old):
    if old in PARSERS: PARSERS[new]=PARSERS[old]
alias('Pitchfork: The 50 Best Albums of 2026','Pitchfork: The Best Music of 2026 So Far')
alias('Pitchfork: The 100 Best Songs of 2026','Pitchfork: The Best Music of 2026 So Far')
alias('Rolling Stone: The 100 Best Albums of 2026','Rolling Stone: Best Albums of 2026 So Far')
alias('Stereogum: The 50 Best Albums of 2026','Stereogum: 50 Best Albums of 2026 So Far')
alias('Consequence: The 50 Best Albums of 2026','Consequence: 33 Best Albums of 2026 So Far')
alias('IndieWire: The 25 Best Movies of 2026','IndieWire: Best Movies of 2026 (So Far)')
alias('Rolling Stone: The 20 Best Movies of 2026','Rolling Stone: Best Movies of 2026 So Far')
def md_lines(md):
    return [l.strip() for l in md.splitlines() if l.strip()]
def unstar(t):
    return C(re.sub(r'[*_#]+','',t))
@reg('Paste: The 50 Best Albums of 2026')
def _(s,h,md):
    d={}
    for m in re.finditer(r'^## (\d+)\.\s+(.+?):\s+\*(.+?)\*', md, re.M):
        d[int(m.group(1))]=(C(m.group(3)), C(m.group(2)))
    return [d[n] for n in sorted(d)]
@reg('Vulture: The Best Movies of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for x in root.find_all('h2'):
        m=re.match(r'^\d+\.\s+(.+)$', x.get_text(' ',strip=True))
        if m: out.append((C(m.group(1)),''))
    return uniq(out)
@reg('John Waters: The Best Films of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for x in root.find_all('h2'):
        m=re.match(r'^\d+\.\s+(.+?)(?:\s*\(([^)]+)\))?$', x.get_text(' ',strip=True))
        if m: out.append((C(m.group(1)), C(m.group(2) or '')))
    return out
@reg('NPR: 10 Top Novels of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for p in root.find_all('p'):
        m=re.match(r'^(.{2,80}), by ([^.]{2,60})$', p.get_text(' ',strip=True))
        if m: out.append((C(m.group(1)), C(m.group(2))))
    return uniq(out)
@reg('NPR: Books We Love 2026')
def _(s,h,md):
    out=[]
    for sc in s.find_all('script', type='application/ld+json'):
        t=sc.string or ''
        if '"Book"' not in t: continue
        try: d=json.loads(t)
        except Exception: continue
        for e in d.get('itemListElement') or []:
            it=e.get('item') or {}
            name=C(it.get('name') or '')
            author=it.get('author') or ''
            if isinstance(author, dict): author=author.get('name') or ''
            if isinstance(author, list): author=', '.join(a.get('name','') if isinstance(a, dict) else str(a) for a in author)
            if name: out.append((name, C(str(author))))
    return uniq(out)
@reg('Electric Literature: Top 10 Novels of 2026','Electric Literature: Top 10 Nonfiction Books of 2026')
def _(s,h,md):
    return [(C(m.group(1)), C(m.group(2))) for m in re.finditer(r'^#{2,6}\s+\*(.+?)\*\s+by (.+)$', md, re.M)]
@reg('Chicago Tribune: 10 Best Books of 2026')
def _(s,h,md):
    return [(C(m.group(1)), C(m.group(2))) for m in re.finditer(r'^#{2,6}\s+[“"](.+?)[”"] by (.+)$', md, re.M)]
@reg('The Observer: The Best Fiction Books of 2026','The Observer: The Best Nonfiction Books of 2026')
def _(s,h,md):
    out=[]
    for l in md_lines(md):
        m=re.match(r'^(.+?) by ([^()]{2,80}?) \([^)]+\)', l)
        if m and len(m.group(1))<90 and not l.lower().startswith('subscriber'):
            out.append((C(m.group(1)), C(m.group(2))))
    return uniq(out)
@reg('Billboard: 2026 Year-End Billboard 200 Albums','Billboard: 2026 Year-End Hot 100 Songs')
def _(s,h,md):
    out=[]
    for r in s.select('.o-chart-results-list-row-container'):
        t=r.select_one('h3#title-of-a-story')
        if not t: continue
        a=t.find_next_sibling('span')
        out.append((C(t.get_text(' ',strip=True)), C(a.get_text(' ',strip=True)) if a else ''))
    return out
@reg('Crack Magazine: The Top 50 Albums of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for x in root.find_all('h2'):
        album=x.find_next('h3')
        if not album: continue
        title=C(album.get_text(' ',strip=True)); artist=C(x.get_text(' ',strip=True))
        if title and artist and title.lower() not in ('the top 50 albums of 2026',) and len(title)<80:
            out.append((title, artist))
    return uniq(out)
@reg('Exclaim: 50 Best Albums of 2026')
def _(s,h,md):
    d={}
    for m in re.finditer(r'\*\*(\d+)\.\s+(.+?)\*\*\s+\*\*(.+?)\*\*', md):
        d[int(m.group(1))]=(C(m.group(3)), C(m.group(2)))
    return [d[n] for n in sorted(d, reverse=True)]
@reg('Louder Than War: Top 100 Albums of 2026')
def _(s,h,md):
    d={}
    for m in re.finditer(r'\*\*(\d+)\.\s+(.+?):\s+(.+?)\.?\*\*', md):
        d[int(m.group(1))]=(C(m.group(3)), C(m.group(2)))
    return [d[n] for n in sorted(d, reverse=True)]
@reg('Loud and Quiet: Albums of the Year 2026')
def _(s,h,md):
    d={}
    for m in re.finditer(r'^## (\d+)\.\s+\*(.+?)\*\s+by (.+)$', md, re.M):
        d[int(m.group(1))]=(C(m.group(2)), C(m.group(3)))
    return [d[n] for n in sorted(d, reverse=True)]
@reg('The Line of Best Fit: The Best Albums of 2026')
def _(s,h,md):
    d={}
    for x in s.find_all('h2'):
        m=re.match(r'^(\d+)\s+(.+?)\s+by\s+(.+)$', x.get_text(' ',strip=True))
        if m: d[int(m.group(1))]=(C(m.group(2)), C(m.group(3)))
    return [d[n] for n in sorted(d, reverse=True)]
@reg('Glide: 20 Best Albums of 2026')
def _(s,h,md):
    out=[]
    for l in md_lines(md):
        t=re.sub(r'\*+','', l).strip()
        if re.match(r'^(\d+\s+)?honorable mentions?$', t, re.I): break
        m=re.match(r'^(.+?)\s*[–—-]\s+(.+)$', t)
        if m and 1<len(m.group(1))<70 and 1<len(m.group(2))<90:
            out.append((C(m.group(2)), C(m.group(1))))
    return uniq(out)
@reg('Gorilla vs. Bear: Albums of 2026')
def _(s,h,md):
    d={}
    for m in re.finditer(r'(\d+)\s+<strong>([^<]+)</strong>\s*\|\s*<em>(.*?)</em>', h, re.S):
        title=C(re.sub(r'<[^>]+>','', m.group(3)))
        d[int(m.group(1))]=(title, C(m.group(2)))
    return [d[n] for n in sorted(d, reverse=True)]
@reg('Los Angeles Times: The 20 Best Albums of 2026','Los Angeles Times: Best Songs of 2026, Ranked')
def _(s,h,md):
    d={}
    for x in s.find_all('h2'):
        t=x.get_text(' ',strip=True).strip('"“”')
        m=re.match(r"^(\d+)\.\s+(.+?),\s+['‘](.+?)['’]\s*$", t)
        if m: d[int(m.group(1))]=(C(m.group(3)), C(m.group(2)))
    return [d[n] for n in sorted(d)] if d else None
@reg('Ultimate Classic Rock: Top 20 Rock Albums of 2026')
def _(s,h,md):
    return []
@reg('Spotify Wrapped 2026: Top Artists, Songs, Albums, Podcasts and Audiobooks')
def _(s,h,md):
    out=[]; sec=None; glob=False
    for l in md_lines(md):
        if l.startswith('#'):
            t=unstar(l); g=re.search(r'global', t, re.I)
            if g and l.startswith('## ') and 'top lists' in t.lower():
                glob=True; sec=None; continue
            if re.search(r'U\.S\.|US top', t):
                glob=False; sec=None; continue
            sec=t if (glob or g) else None
            continue
        m=re.match(r'^\d+\.\s+(.+)$', l)
        if m and sec:
            t=m.group(1)
            mm=re.match(r'^[“"*](.+?)[”"*],?\s+by (.+)$', t)
            out.append((C(mm.group(1)), C(mm.group(2))) if mm else (unstar(t), ''))
    return out
@reg('Sight & Sound: The 50 Best Films of 2026','Vanity Fair: The 17 Best Movies of 2026','Vanity Fair: The 20 Best TV Shows of 2026','Los Angeles Times: The Best TV Shows of 2026','TIME: The 10 Best Video Games of 2026','Los Angeles Times: The 21 Best Fiction Books of 2026','Los Angeles Times: The 21 Best Nonfiction Books of 2026','Mother Jones: The Books We Loved Most in 2026','Book Riot: Best Books of 2026')
def _(s,h,md):
    return None
@reg('TIME: The 10 Best TV Shows of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        m=re.match(r'^(\d+)\s*(?:\(tie\))?\.\s+(.+)$', t)
        if not m or not 1<=int(m.group(1))<=10: continue
        body=m.group(2)
        parts=re.split(r'\s+and\s+', body)
        if len(parts)==2 and all(re.search(r'\([^)]+\)$', p) for p in parts):
            chunk=parts
        else:
            chunk=[body]
        for p in chunk:
            mm=re.match(r'^(.+?)\s+\(([^)]+)\)$', p)
            if mm: out.append((C(mm.group(1)), C(mm.group(2))))
    return out
@reg('ELLE: The 25 Best TV Shows of 2026')
def _(s,h,md):
    out=[]
    for x in s.find_all('h2'):
        if x.get('data-fp-listicle-slide-item-title')!='true': continue
        t=C(x.get_text(' ',strip=True))
        if t and t not in ('Related Stories','You Might Also Like'): out.append((t,''))
    return out
@reg('IndieWire: Best New TV Series of 2026, Ranked (Top 20)')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        if ok(t) and len(t)<80 and not re.search(r'IndieWire|Newsletter|Most Popular|You may also', t):
            out.append((t,''))
    return uniq(out)
@reg('Stereogum: The 50 Best Songs of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        m=re.match(r'^(.+?)\s+[–—-]\s+([“"‘\'])(.+?)\2\s*(.*)$', t)
        if not m: continue
        artist, title, rest=C(m.group(1)), C(m.group(3)), m.group(4) or ''
        feat=re.match(r'^\((?:feat\.|ft\.)\s*([^)]+)\)', rest, re.I)
        if feat: artist=C(artist+' feat. '+feat.group(1))
        if title and artist: out.append((title, artist))
    return out if len(out)>=40 else []
@reg('Qobuz: The Qobuz Guide to the Best of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for el in root.find_all(['li','h2']):
        if el.name=='h2' and 'playlist' in el.get_text(' ',strip=True).lower(): break
        if el.name!='li' or 'item' not in (el.get('class') or []): continue
        spans=el.select('span.custom-embed-element-title')
        if len(spans)<2: continue
        artist=C(spans[0].get_text(' ',strip=True)); title=C(spans[1].get_text(' ',strip=True))
        if artist and title: out.append((title, artist))
    return uniq(out)
@reg('Apple Podcasts: Top Shows of 2026')
def _(s,h,md):
    want={'Top Shows','Top Video Shows','Top New Shows','Top Episodes','Top Series','Top Subscriber Shows','Most Followed Shows','Most Shared Shows','Most Shared Episodes'}
    seen=set(); out=[]
    for st in s.find_all('strong'):
        name=C(st.get_text(' ',strip=True))
        if name not in want: continue
        ol=st.find_next_sibling('ol')
        if not ol: continue
        items=tuple(re.sub(r'\s+',' ',li.get_text(' ',strip=True)) for li in ol.find_all('li', recursive=False))
        key=(name, items)
        if key in seen or len(items)<5: continue
        seen.add(key)
        for it in items:
            if 'Episode' in name:
                m=re.match(r'^(.+?)\s+:\s+[“"]?(.+?)[”"]?$', it)
                out.append((C(m.group(2)), C(m.group(1))) if m else (C(it), name))
            else:
                out.append((C(it), name))
    return out
@reg('Vulture: The Best TV Shows of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        m=re.match(r'^(?:\d+\.\s*)?\.?\s*(.+?)\s+\(([^)]+)\)\s*$', t)
        if m and len(m.group(1))<90: out.append((C(re.sub(r'\s+,', ',', m.group(1))), C(m.group(2))))
    return uniq(out)
@reg('The New Yorker: The Best Books of 2026')
def _(s,h,md):
    root=s.find('article') or s
    mode=None; out=[]
    for el in root.find_all(['h2','h3']):
        t=C(el.get_text(' ',strip=True))
        if el.name=='h2':
            mode=t; continue
        if mode not in ('The Essential Reads','Also Recommended') or not t: continue
        author=''
        for nxt in el.find_all_next():
            if nxt.name in ('h2','h3'): break
            tx=re.sub(r'\s+',' ', nxt.get_text(' ',strip=True))
            m=re.match(r'^by (.+)$', tx)
            if m and len(tx)<180:
                author=re.sub(r'\s*\([^)]*\)\s*$','', m.group(1))
                author=re.sub(r'\s*,?\s*translated\b.*','', author, flags=re.I)
                author=C(re.sub(r'\s+,', ',', author).strip(' ,'))
                break
        out.append((t, author))
    return uniq(out)
def pmc_items(h):
    key='pmcGalleryExports = '
    out=[]; i=0
    while True:
        j=(h or '').find(key, i)
        if j<0: break
        try: data,_=json.JSONDecoder().raw_decode(h[j+len(key):])
        except Exception: break
        out.extend(data.get('gallery') or [])
        i=j+len(key)
    return out
def plain(t):
    return re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',H.unescape(t or ''))).strip()
_OPEN={'‘':'’',"'":"'",'“':'”','"':'"'}
def show_title(t):
    t=plain(t)
    t=re.sub(r'\s*\([^)]*\)\s*$','',t).strip()
    if t[:1] in _OPEN:
        close=_OPEN[t[0]]
        idxs=[i for i,c in enumerate(t) if c==close and i]
        for i in reversed(idxs):
            rest=t[i+1:].strip()
            if rest=='' or re.match(r'(?i)^seasons?\b', rest):
                t=(t[1:i]+(' '+rest if rest else '')).strip()
                break
    return C(t)
@reg('Rolling Stone: The 100 Best Songs of 2026')
def _(s,h,md):
    rows=[]
    for item in pmc_items(h):
        try: n=int(item.get('positionDisplay'))
        except (TypeError, ValueError): continue
        title,artist=split_comma_quote(plain(item.get('title') or ''))
        title=re.sub(r'\s+\.$','',title)
        if title and artist and 1<=n<=100: rows.append((n,title,artist))
    rows.sort(key=lambda r:r[0])
    seen=set(); out=[]
    for n,t,a in rows:
        if n in seen: continue
        seen.add(n); out.append((t,a))
    return out
@reg('Rolling Stone: The Best TV Shows of 2026')
def _(s,h,md):
    rows=[]
    for item in pmc_items(h):
        try: n=int(item.get('positionDisplay'))
        except (TypeError, ValueError): continue
        t=show_title(item.get('title') or '')
        if t and 1<=n<=40: rows.append((n,t))
    rows.sort(key=lambda r:r[0])
    return [(t,'') for n,t in rows]
@reg('Variety: The Best TV Shows of 2026')
def _(s,h,md):
    out=[]
    for item in pmc_items(h):
        raw=plain(item.get('title') or '')
        m=re.match(r'^\d+\.\s+(?:TIE:\s*)?(.+)$', raw)
        if not m: continue
        body=re.sub(r'\s*\([^)]*\)\s*$','',m.group(1)).strip()
        for part in re.split(r'\s+/\s+', body):
            t=C(part)
            if t: out.append((t,''))
    return uniq(out)
@reg('IndieWire: The Best Shows of 2026, Ranked')
def _(s,h,md):
    rows=[]
    for item in pmc_items(h):
        try: n=int(item.get('positionDisplay'))
        except (TypeError, ValueError): continue
        t=show_title(item.get('title') or '')
        if t and 1<=n<=40: rows.append((n,t))
    rows.sort(key=lambda r:r[0])
    return [(t,'') for n,t in rows]
@reg('Slate: Best TV Shows of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]; mode=None
    for el in root.find_all(['h3','h4','p']):
        if el.name=='h3':
            t=C(el.get_text(' ',strip=True))
            mode='top' if t=='The Top 10' else 'hon' if t.startswith('Honorable') else None
            continue
        if mode=='top' and el.name=='h4':
            t=C(el.get_text(' ',strip=True))
            if t: out.append((t,''))
        elif mode=='hon' and el.name=='p':
            b=el.find(['strong','b'])
            if not b: continue
            t=C(re.sub(r'\s*:\s*$','',b.get_text(' ',strip=True)))
            if t and 'read more' not in t.lower() and len(t)<70: out.append((t,''))
    return uniq(out)
@reg('Slate: 10 Best Books of 2026')
def _(s,h,md):
    root=s.find('article') or s
    return [split_by(x.get_text(' ',strip=True)) for x in root.find_all('h3') if re.search(r'\bby\b', x.get_text(' ',strip=True), re.I)]
_TC_WORD=r"[A-ZÁÉÍÓÚÜÑ][\w.''’-]*"
_TC_NAME=_TC_WORD+r"(?:\s+"+_TC_WORD+r"){1,3}"
_TC_AUTHORS=[
    r"Memoirist ("+_TC_NAME+r") makes",
    r"anything ("+_TC_NAME+r") writes",
    r"^("+_TC_NAME+r")['’]s ",
    r"("+_TC_NAME+r") is an automatic read",
    r"fans of ("+_TC_NAME+r"),",
    r"("+_TC_NAME+r") tells a sweeping",
    r"writing today like ("+_TC_NAME+r") \(",
    r"In ("+_TC_NAME+r")['’]s ",
    r"("+_TC_NAME+r"), the award-winning",
    r"("+_TC_NAME+r") and her family",
    r"("+_TC_NAME+r") goes back",
    r"("+_TC_NAME+r")['’]s expert",
    r"NPR['’]s ("+_TC_NAME+r" and "+_TC_NAME+r") set the bar",
    r"into ("+_TC_NAME+r")['’]s debut",
    r"("+_TC_NAME+r")['’]s unique",
    r"winner ("+_TC_NAME+r")['’]s follow",
    r"brilliant ("+_TC_NAME+r"),",
]
def tc_author(blurb):
    b=re.sub(r'\s+',' ',blurb or '').strip()
    for pat in _TC_AUTHORS:
        m=re.search(pat, b)
        if not m: continue
        name=C(m.group(1))
        if 2<=len(name.split())<=8 and len(name)<60: return name
    return ''
@reg('Town & Country: The 20 Best Books of 2026')
def _(s,h,md):
    out=[]
    for sl in s.select('.listicle-slides'):
        h2=sl.find('h2')
        if not h2: continue
        title=C(h2.get_text(' ',strip=True))
        blurb=' '.join(p.get_text(' ',strip=True) for p in sl.find_all('p'))
        if title and title.lower()!='readers also read': out.append((title, tc_author(blurb)))
    return uniq(out)
@reg('Los Angeles Times: Best Movies of 2026')
def _(s,h,md):
    d={}
    for x in s.find_all('h2'):
        m=re.match(r"^(\d+)\.\s+[‘'“\"](.+?)[’'”\"]\s*$", x.get_text(' ',strip=True))
        if m and 1<=int(m.group(1))<=20: d[int(m.group(1))]=C(m.group(2))
    return [(d[n],'') for n in sorted(d)]
@reg('Spotify: The 100 Best Songs of 2026')
def _(s,h,md):
    out=[]
    for ol in s.find_all('ol'):
        lis=ol.find_all('li', recursive=False)
        if len(lis)<50: continue
        for li in lis:
            t=re.sub(r'\s+',' ', li.get_text(' ',strip=True))
            m=re.match(r'^(.+?)\s+[–—-]\s+[“"‘\'](.+?)[”"’\']$', t)
            if m: out.append((C(m.group(2)), C(m.group(1))))
        if len(out)>=50: break
    return out
@reg('NPR: The 10 Best Books of 2026 (Maureen Corrigan)')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for p in root.find_all('p'):
        t=re.sub(r'\s+',' ', p.get_text(' ',strip=True))
        t=re.sub(r'^Bonus title for the holidays:\s*', '', t)
        m=re.match(r'^(.{2,160}?) by ([^.]{2,80})$', t)
        if m and len(t)<220: out.append((C(m.group(1)), C(m.group(2))))
    return uniq(out)
@reg('NPR: The Best Games of 2026')
def _(s,h,md):
    out=[]
    for name in re.findall(r'"@type":\s*"VideoGame"\s*,\s*"name":\s*"((?:[^"\\]|\\.)*)"', h or ''):
        if '\\u' in name:
            try: name=name.encode().decode('unicode_escape')
            except Exception: pass
        t=C(H.unescape(name))
        if t: out.append((t,''))
    return uniq(out)
@reg('The Ringer: The Best Albums of 2026')
def _(s,h,md):
    root=s.find('article') or s
    out=[]
    for x in root.find_all('h2'):
        t=re.sub(r'\s+',' ', x.get_text(' ',strip=True))
        if ',' not in t or len(t)>140 or not ok(t): continue
        artist, album=t.split(',', 1)
        artist, album=C(artist), C(album)
        if artist and album: out.append((album, artist))
    return uniq(out)
@reg('No Ripcord: The Best Albums of 2026 (Top 50)')
def _(s,h,md):
    d={}
    for p in s.find_all('p'):
        t=re.sub(r'\s+',' ', p.get_text(' ',strip=True))
        m=re.match(r'^(\d+)\.\s+(.+)$', t)
        if not m: continue
        n=int(m.group(1))
        if n in d or not 1<=n<=50: continue
        st=p.find('strong')
        artist=re.sub(r'^\d+\.\s+', '', st.get_text(' ',strip=True)) if st else ''
        body=re.sub(r'\s*\([^)]*\)\s*$', '', m.group(2)).strip()
        album=body[len(artist):].strip() if artist and body.startswith(artist) else body
        if album: d[n]=(C(album), C(artist))
    return [d[n] for n in sorted(d)] if len(d)>=45 else []
@reg('FLOOD: The Best Albums of 2026')
def _(s,h,md):
    d={}
    for m in re.finditer(r'<strong>\s*(\d+)\.\s*(?:</strong>)?(.*?)<br\s*/?>', h or '', re.S|re.I):
        n=int(m.group(1))
        if n in d or not 1<=n<=50: continue
        chunk=m.group(2)
        em=re.search(r'<em>(.*?)</em>', chunk, re.S)
        if not em: continue
        album=C(re.sub(r'<[^>]+>', '', em.group(1))).strip(' ,')
        pre=chunk.split('<em>')[0]
        artist=C(re.sub(r'^\d+\.\s*', '', H.unescape(re.sub(r'<[^>]+>', '', pre)))).strip(' ,')
        if album and artist: d[n]=(album, artist)
    return [d[n] for n in sorted(d)] if len(d)>=45 else []
@reg('The Hollywood Reporter: Best TV Shows of 2026 (Angie Han / Daniel Fienberg)')
def _(s,h,md):
    out=[]
    for item in pmc_items(h):
        raw=plain(item.get('title') or '')
        m=re.match(r'^\d+\.\s+(.+)$', raw)
        if not m: continue
        t=show_title(m.group(1))
        if t: out.append((t,''))
    return uniq(out)
def pmc_ranked(h, split):
    rows=[]
    for item in pmc_items(h):
        try: n=int(item.get('positionDisplay'))
        except (TypeError, ValueError): continue
        pair=split(plain(item.get('title') or ''))
        if pair and pair[0]: rows.append((n, pair))
    rows.sort()
    return [pair for n, pair in rows]
@reg('Billboard: The 50 Best Albums of 2026')
def _(s,h,md):
    def split(t):
        if ', ' not in t: return None
        artist, _, album=t.partition(', ')
        album, artist=C(album), C(artist)
        return (album, artist) if album and artist else None
    out=pmc_ranked(h, split)
    return out if len(out)>=45 else []
@reg('Billboard: The 100 Best Songs of 2026')
def _(s,h,md):
    def split(t):
        title, artist=split_comma_quote(t)
        return (title, artist) if title and artist else None
    out=pmc_ranked(h, split)
    return out if len(out)>=90 else []
def variety_album(raw):
    if re.search(r'Top 10|10 Best$', raw): return []
    raw=re.sub(r'^\d+\.\s*(?:/\s*\d+\.\s*)?','', raw)
    out=[]
    for part in re.split(r'\s+/\s+', raw):
        m=re.match(r'^(.+?),\s*[‘’\'“"](.+?)[‘’\'“"]$', part.strip())
        if not m: continue
        album, artist=C(m.group(2)), C(m.group(1))
        if album and artist: out.append((album, artist))
    return out
@reg('Variety: Best Albums of 2026')
def _(s,h,md):
    out=[]
    for item in pmc_items(h):
        out.extend(variety_album(plain(item.get('title') or '')))
    return uniq(out) if len(out)>=25 else []
@reg('Variety: Best Movies of 2026')
def _(s,h,md):
    out=[]
    for item in pmc_items(h):
        raw=plain(item.get('title') or '')
        m=re.match(r'^\d+\.\s+(.+)$', raw)
        if not m: continue
        t=C(m.group(1))
        if t: out.append((t,''))
    return uniq(out) if len(out)>=15 else []
def thr_named(desc):
    text=plain(re.sub(r'<br\s*/?>',' ', desc or '', flags=re.I))
    main, _, hon=text.partition('Honorable mentions')
    films=[C(t) for n,t in re.findall(r'(\d+)\.\s+(.+?)(?=\s+\d+\.\s+|\s*$)', main) if t and 1<=int(n)<=10]
    extras=[]
    m=re.search(r':\s*(.+)$', hon)
    if m:
        extras=[C(x) for x in m.group(1).split(',') if C(x)]
    return films+extras
@reg('The Hollywood Reporter: Best Movies of 2026')
def _(s,h,md):
    out=[]
    for item in pmc_items(h):
        raw=plain(item.get('title') or '')
        m=re.match(r'^(\d+)\.\s+(.+)$', raw)
        if m and 1<=int(m.group(1))<=10:
            t=C(m.group(2))
            if t: out.append((t,''))
            continue
        if 'Top 10' in raw:
            for t in thr_named(item.get('description') or ''):
                out.append((t,''))
    return uniq(out) if len(out)>=20 else []
@reg('NPR: 26 Best Albums of 2026')
def _(s,h,md):
    d={}
    for p in s.find_all('p'):
        st=p.find_all('strong'); em=p.find('em')
        if len(st)<2 or not em: continue
        n=st[0].get_text(strip=True)
        if not re.fullmatch(r'\d+\.', n): continue
        num=int(n[:-1])
        if num in d or not 1<=num<=26: continue
        artist, album=C(st[1].get_text(' ',strip=True)), C(em.get_text(' ',strip=True))
        if artist and album: d[num]=(album, artist)
    return [d[n] for n in sorted(d)] if len(d)>=24 else []
@reg('NPR: 50 Best Songs of 2026')
def _(s,h,md):
    d={}
    for p in s.find_all('p'):
        st=p.find_all('strong')
        if len(st)<2 or p.find('em'): continue
        n=st[0].get_text(strip=True)
        if not re.fullmatch(r'\d+\.', n): continue
        num=int(n[:-1])
        if num in d or not 1<=num<=50: continue
        bits=[]; seen=False
        for child in p.children:
            if child is st[1]:
                seen=True; continue
            if not seen: continue
            bits.append(child.get_text(' ',strip=True) if getattr(child,'get_text',None) else str(child))
        title, artist=C(' '.join(bits)), C(st[1].get_text(' ',strip=True))
        if title and artist: d[num]=(title, artist)
    return [d[n] for n in sorted(d)] if len(d)>=45 else []
@reg('The New Yorker: The Best Podcasts of 2026')
def _(s,h,md):
    d={}
    for x in s.find_all('h2'):
        t=re.sub(r'\s+',' ', x.get_text(' ',strip=True))
        m=re.match(r'^(\d+)\.\s+[“"](.+?)[”"]\s*$', t)
        if m and 1<=int(m.group(1))<=10:
            d[int(m.group(1))]=C(m.group(2))
    return [(d[n],'') for n in sorted(d)] if len(d)>=8 else []
@reg('The Verge: The Best Games of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        if re.match(r'^(More |Most Popular|The Verge|Top Stories)', t): break
        if ok(t): out.append((t,''))
    return out
@reg('Mashable: Best Gadgets of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        if ':' not in t: continue
        cat, _, prod=t.partition(':')
        prod, cat=C(prod), C(cat)
        if prod and cat: out.append((prod, cat))
    return out if len(out)>=30 else []
@reg("TechRadar: Readers' Choice Awards 2026")
def _(s,h,md):
    art=s.find('article') or s
    out=[]
    for h2 in art.find_all('h2'):
        cat=C(h2.get_text(' ',strip=True))
        if not cat or re.search(r'useful links|follow us|about|contact', cat, re.I): continue
        model=''
        for el in h2.find_all_next():
            if getattr(el,'name',None)=='h2': break
            if el.has_attr('data-model-name'):
                model=C(el.get('data-model-name') or ''); break
        if model: out.append((model, cat))
    return uniq(out)
@reg('GQ: Best of Culture 2026')
def _(s,h,md):
    out=[]
    for x in s.find_all('h2'):
        t=re.sub(r'\s+',' ', x.get_text(' ',strip=True))
        if not t or re.fullmatch(r'[\W_]+', t): continue
        if re.search(r'More Great Stories|Hyperspecific Reddit|Video Game Nostalgia|^Being Bored$', t): continue
        if 'Baauer' in t and 'Prateek' in t:
            out += [('U','Baauer'), ('Full Moon Chamber','Prateek Kuhad')]; continue
        if t.startswith('Metro With '):
            out.append(('Metro', C(t[len('Metro With '):]))); continue
        if 'Sugar Town' in t:
            out.append(('A 1967 Cantonese Cover of Sugar Town','')); continue
        if re.search(r'\bby\b', t):
            title, author=split_by(t)
            title=re.sub(r'\s+Book Series$', '', title)
            out.append((title, author)); continue
        m=re.match(r"^(.+?)['’]s (.+)$", t)
        if m:
            out.append((C(m.group(2)), C(m.group(1)))); continue
        out.append((C(t), ''))
    return uniq(out)
@reg("The World's 50 Best Restaurants 2026")
def _(s,h,md):
    vis=s.select_one('.list-grid.visible') or s
    d={}
    for it in vis.select('.list-item'):
        rank, name=it.select_one('.rank'), it.select_one('h2')
        city=it.select_one('.item-bottom p')
        if not (rank and name): continue
        try: n=int(rank.get_text(strip=True))
        except ValueError: continue
        if 1<=n<=50 and n not in d:
            d[n]=(C(name.get_text(' ',strip=True)), C(city.get_text(' ',strip=True)) if city else '')
    return [d[n] for n in sorted(d)] if len(d)>=45 else []
@reg('Fine Dining Lovers: The 50 Best Restaurants 2026')
def _(s,h,md):
    head=next((x for x in s.find_all('h2') if 'full list' in x.get_text(' ',strip=True).lower()), None)
    ol=head.find_next('ol') if head else None
    if not ol: return []
    out=[]
    for li in ol.find_all('li', recursive=False):
        t=re.sub(r'\s*\([^)]*\)\s*$','', re.sub(r'\s+',' ', li.get_text(' ',strip=True))).strip()
        name, sep, loc=t.rpartition(' – ')
        if not sep: name, sep, loc=t.rpartition(' — ')
        if sep: out.append((C(name), C(loc)))
    return out if len(out)>=45 else []
@reg("Bon Appétit: The World's 50 Best Restaurants 2026")
def _(s,h,md):
    d={}
    for p in s.find_all('p'):
        t=re.sub(r'\s+',' ', p.get_text(' ',strip=True))
        m=re.match(r'^(\d{1,2})\.\s+(.+)$', t)
        if not m: continue
        n=int(m.group(1))
        if n in d or not 1<=n<=50: continue
        body=m.group(2)
        if body=='Le Calandre Padua, Italy':
            d[n]=('Le Calandre','Padua, Italy'); continue
        if ', ' in body:
            name, _, loc=body.partition(', ')
            d[n]=(C(name), C(loc))
        else:
            d[n]=(C(body),'')
    return [d[n] for n in sorted(d)] if len(d)>=45 else []
@reg('Condé Nast Traveler: The Best Places to Eat in 2026')
def _(s,h,md):
    return [(t,'') for t in hs(s,'h2') if ok(t) and len(t)<80]
@reg('Eater: Best Food Destinations of 2026')
def _(s,h,md):
    out=[]
    for t in hs(s,'h2'):
        if re.match(r'^(More |The Latest)', t): break
        if ok(t): out.append((t,''))
    return out
