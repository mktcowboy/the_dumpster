"""Step 2: per country, filter, classify, cluster and rank candidates. Output run/shortlist.json
(about 34 ranked candidates per country, with category, for enrich.py to verify)."""
import json, re, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__)); from config import BLOCKED, BLOCKED_SRC, CORE, HOTSPOTS, SPORTS, story_quota
RUN = os.path.join(os.path.dirname(__file__), '..', 'run')
C = json.load(open(f'{RUN}/candidates.json'))
EXCL = set(l.strip() for l in open(os.path.join(os.path.dirname(__file__), '..', 'data', 'exclude.txt')) if l.strip() and not l.startswith('#')) if os.path.exists(os.path.join(os.path.dirname(__file__), '..', 'data', 'exclude.txt')) else set()
PREF = {"AP News":3,"BBC":3,"BBC News":3,"Al Jazeera":3,"DW":3,"DW.com":3,"The Guardian":2.5,"France 24":2.5,"NPR":2.5,"PBS":2,"CNN":1.5,"CBS News":1.5,"NBC News":1.5,"ABC News":1.5,
        "The Hindu":3,"The Japan Times":3,"The Times of Israel":3,"The Kyiv Independent":3,"Kyiv Independent":3,"South China Morning Post":2,"SCMP":2,"The Moscow Times":3,"Meduza":2.5,
        "Iran International":2.5,"Radio Dabanga":3,"Balkan Insight":3,"Agência Brasil":2.5,"Euronews.com":2,"Euronews":2,"Radio Free Europe/Radio Liberty":2.5,"RFE/RL":2.5,"CNBC":1.5,
        "Politico":1.5,"POLITICO.eu":1.5,"Le Monde.fr":2,"UN News":2,"The Jerusalem Post":1.5,"Japan Today":1.5,"Anadolu Ajansı":1,"Middle East Eye":1.5,"Arab News":2.5,"NHK WORLD-JAPAN":2.5,"NHK World":2.5,
        "Sudan Tribune":2.5,"Eye Radio":1.5,"Firstpost":1,"The Times of India":1.5,"Hindustan Times":1.5,"Indian Express":2,"The Indian Express":2,"Axios":1.5,"Time Magazine":1,"Council on Foreign Relations":1.5}
KW = {
 'sec': r"\b(military|army|attack|attacks|war|strike|strikes|missile|missiles|drone|drones|troops|soldier|soldiers|killed|kill|bomb|bombing|shelling|offensive|ceasefire|truce|frontline|front line|navy|naval|air force|defen[cs]e|terror\w*|militant\w*|insurgen\w*|security|police|arrest\w*|shooting|gunmen|hostage\w*|weapons?|nuclear|sanction\w*|spy|espionage|sabotage|airstrike\w*|intercept\w*|massacre|casualt\w*|raid\w*|riot\w*|crime|stabbing|explosion|blast)\b",
 'eco': r"\b(econom\w*|inflation|gdp|growth|central bank|interest rates?|rate (cut|hike)|currency|yen|yuan|rupee|ruble|rouble|real|euro|pound|sterling|dollar|shekel|hryvnia|rial|dinar|stocks?|shares|market|markets|bond|bonds|yields?|budget|tax\w*|tariff\w*|trade|exports?|imports?|oil|gas|fuel|energy|prices?|jobs|unemployment|wages?|investment|investors?|bank|banks|debt|deficit|imf|world bank|company|companies|firms?|industry|manufactur\w*|factory|output|earnings|profit|revenue|billion|deal|opec|aramco|fed|boj|ecb|rbi|ipo|chip\w*|semiconductor\w*)\b",
 'pol': r"\b(election\w*|vote\w*|voters?|president|prime minister|pm|minister\w*|parliament\w*|government|cabinet|party|parties|opposition|coalition|court|judge|ruling|law|bill|congress|senate|diploma\w*|summit|talks|protest\w*|leader\w*|campaign\w*|referendum|resign\w*|policy|visit\w*|relations|ambassador|treaty|ban|reform\w*|mayor|governor|king|crown prince)\b",
}
def norm(t): return [w for w in re.findall(r"[a-z0-9']+", t.lower()) if len(w) > 2 and w not in {'the','and','for','with','after','over','from','into','says','said','will','its','his','her','new','amid','about','says','could','that','this','what','are','has','have','was'}]
def jacc(a, b):
    a, b = set(a), set(b); return len(a & b) / max(1, len(a | b))
def alias_hit(text, aliases):
    return any((a in text) if a.endswith(' ') or not a[0].isalpha() else re.search(r'\b' + re.escape(a) + r'\b', text) for a in aliases)
def classify(t, d, hint):
    s = (t + ' ' + d).lower(); tl = t.lower()
    sc = {k: 2 * len(re.findall(p, tl)) + len(re.findall(p, s)) for k, p in KW.items()}
    if hint in sc: sc[hint] += 1.5
    return max(sc, key=lambda k: (sc[k], k == 'pol'))
def blocked(x):
    if x['source'] in BLOCKED_SRC: return True
    u = (x.get('srcurl') or x['link'] or '').lower()
    return any(b in u for b in BLOCKED)
out = {}
used_links = set()
for key, name, flag, aliases, q, *rest in CORE + HOTSPOTS:
    pool = []
    for x in C:
        if x['key'] not in (key, '*') and not (x['kind'] == 'feed' and x['key'] != key and alias_hit(x['title'], aliases)): continue
        if blocked(x) or x['link'] in EXCL or x['title'] in EXCL: continue
        text = x['title'] + ' ' + x['desc']
        if not alias_hit(x['title'], aliases) and not (x['kind'] == 'feed' and x['key'] == key and alias_hit(text, aliases)): continue
        tl = x['title'].lower()
        if any(re.search(r'\b' + re.escape(s.strip()) + r'\b', tl) for s in SPORTS): continue
        if re.search(r'\b(live|watch|video|podcast|quiz|opinion|letters?|crossword|photos?|in pictures)\b', tl) and not x['desc']: continue
        if len(x['title']) < 25: continue
        pool.append(x)
    # cluster
    clusters = []
    for x in pool:
        tok = norm(x['title'])
        for c in clusters:
            if jacc(tok, c['tok']) >= 0.45: c['items'].append(x); break
        else: clusters.append(dict(tok=tok, items=[x]))
    ranked = []
    for c in clusters:
        srcs = {i['source'] for i in c['items']}
        rep = max(c['items'], key=lambda i: (PREF.get(i['source'], 0.5) + (1.5 if i['desc'] else 0) + (0.5 if i['kind'] == 'feed' and i['key'] == key else 0), i['date']))
        score = len(srcs) * 1.0 + PREF.get(rep['source'], 0.5) + 0.5 * len([i for i in c['items'] if i['kind'] == 'gn'])
        cat = classify(rep['title'], rep['desc'], collections.Counter(i['topic'] for i in c['items'] if i['topic'] in ('pol', 'eco', 'sec')).most_common(1)[0][0] if any(i['topic'] in ('pol','eco','sec') for i in c['items']) else None)
        alts = [dict(title=i['title'], link=i['link'], source=i['source'], desc=i['desc'], date=i['date'], kind=i['kind']) for i in sorted(c['items'], key=lambda i: -PREF.get(i['source'], 0.5)) if i is not rep][:6]
        ranked.append(dict(score=round(score, 2), cat=cat, nsrc=len(srcs), title=rep['title'], link=rep['link'], source=rep['source'], desc=rep['desc'], date=rep['date'], kind=rep['kind'], alts=alts))
    ranked.sort(key=lambda r: -r['score'])
    is_hot = any(h[0] == key for h in HOTSPOTS)
    # Core keeps a large shortlist for the 20-story tab; hot spots only need enough
    # extras for editor replacements, since they share ITEMS_HOTSPOTS_TOTAL.
    cap = int(os.environ.get('WB_SHORTLIST_HOT' if is_hot else 'WB_SHORTLIST', '30' if is_hot else '60'))
    quota = story_quota(max(cap * 2 // 3, 8 if is_hot else 20))
    pick = []
    for r in ranked:
        if r['link'] in used_links: continue
        if quota.get(r['cat'], 0) > 0: quota[r['cat']] -= 1; pick.append(r)
    for r in ranked:
        if len(pick) >= cap: break
        if r not in pick and r['link'] not in used_links: pick.append(r)
    out[key] = pick
    print(key, len(pool), 'cands', len(clusters), 'clusters', collections.Counter(p['cat'] for p in pick))
json.dump(out, open(f'{RUN}/shortlist.json', 'w'), indent=1, ensure_ascii=False)
