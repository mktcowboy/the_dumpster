"""Step 4: choose verified items for THIS run's window and store the edition as JSON.
Core countries get ITEMS_CORE (20) each; that week's hot spots share ITEMS_HOTSPOTS_TOTAL (20).
Writes data/editions/<END>.json (re-running for the same END replaces that edition, never duplicates it).
  edition.py            -> data/editions/<END>.json
  edition.py --partial  -> run/preview-edition.json (preview only; real data untouched)
Reads run/shortlist.json, run/enrich_cache.json, run/figures.json, data/editorial-<END>.json (or data/editorial.json),
data/exclude.txt, data/overrides.json."""
import json, os, sys, re, collections
from datetime import datetime, date
sys.path.insert(0, os.path.dirname(__file__)); from config import CORE, DAYS, HOTSPOTS, ITEMS_CORE, ITEMS_HOTSPOTS_TOTAL, WINDOW, story_quota
D = os.path.join(os.path.dirname(__file__), '..'); RUN = f'{D}/run'
PARTIAL = '--partial' in sys.argv
S = json.load(open(f'{RUN}/shortlist.json')); CACHE = json.load(open(f'{RUN}/enrich_cache.json')) if os.path.exists(f'{RUN}/enrich_cache.json') else {}
FIG = json.load(open(f'{RUN}/figures.json')) if os.path.exists(f'{RUN}/figures.json') else {}
EDF = next((p for p in (f'{D}/data/editorial-{WINDOW[1]}.json', f'{D}/data/editorial.json') if os.path.exists(p)), None)
ED = json.load(open(EDF)) if EDF else {}
EXCL = set(l.strip() for l in open(f'{D}/data/exclude.txt') if l.strip() and not l.startswith('#')) if os.path.exists(f'{D}/data/exclude.txt') else set()
OVR = json.load(open(f'{D}/data/overrides.json')) if os.path.exists(f'{D}/data/overrides.json') else {}
W0, W1 = (date.fromisoformat(x) for x in WINDOW)
N_CORE = int(os.environ.get('WB_ITEMS', str(ITEMS_CORE)))
N_HOT_TOTAL = int(os.environ.get('WB_HOTSPOT_ITEMS', str(ITEMS_HOTSPOTS_TOTAL)))
def summarize(t, maxc=330):
    t = re.sub(r'\s+', ' ', t or '').strip()
    t = re.sub(r'^(Updated|Published)[^.]*\d{4}\s*', '', t)
    sents = re.split(r'(?<=[.!?])\s+(?=[A-Z“"‘\'])', t); out = ''
    for s in sents[:2]:
        if len(out) + len(s) > maxc and out: break
        out = (out + ' ' + s).strip()
    if len(out) > maxc: out = out[:maxc].rsplit(' ', 1)[0] + '…'
    return out
EXP = [x for x in EXCL if x.startswith('http')]
def excluded(u): return u in EXCL or any(u.startswith(x) for x in EXP)
used = set()
def verified_pool(key):
    if key not in S: return []
    pool = []
    desc_count = collections.Counter(CACHE.get(i['link'], {}).get('desc', '') for i in S[key])
    for i in S[key]:
        if i['link'] in EXCL or i['title'] in EXCL: continue
        c = CACHE.get(i['link'])
        if not c: continue
        if i['kind'] == 'feed':
            url = c.get('url') or i['link']; ok = c.get('code') == 200
            summ = i['desc'] if len(i['desc']) >= 60 else (c.get('desc') or '')
        else:
            url = c.get('url'); ok = c.get('code') == 200
            summ = c.get('desc') or ''
            if len(summ) < 60 or desc_count[summ] > 1: summ = c.get('lede', '') if len(c.get('lede', '')) > 80 else ''
        if not ok or not url or len(summ) < 60 or url in used or excluded(url) or excluded(i['link']): continue
        if summ.lower().startswith(i['title'].lower()[:40]) and len(summ) < len(i['title']) + 30: continue
        pd = c.get('pubdate')
        if pd and not (W0 <= date.fromisoformat(pd[:10]) <= W1): continue
        pool.append(dict(i, url=url, summary=summarize(summ), d=i['date'][:10], source=i['source'] if i['source'] not in ('DW.com',) else 'DW'))
    ded = []   # drop near-duplicates of a higher-ranked story (same event, different outlet)
    for p in pool:
        tk = set(re.findall(r"[a-z0-9]{4,}", p['title'].lower()))
        if any(len(tk & t2) / max(1, len(tk | t2)) >= 0.3 for t2 in (set(re.findall(r"[a-z0-9]{4,}", x['title'].lower())) for x in ded)): continue
        ded.append(p)
    for p in ded: p['cat'] = OVR.get(p['url'], OVR.get(p['link'], p['cat']))
    return ded

def choose_from(pool, n, quota):
    pick = []; q = dict(quota)
    for p in pool:
        if p['url'] in used or p in pick: continue
        if q.get(p['cat'], 0) > 0 and len(pick) < n: q[p['cat']] -= 1; pick.append(p)
    for p in pool:
        if len(pick) >= n: break
        if p not in pick and p['url'] not in used: pick.append(p)
    for p in pick: used.add(p['url'])
    leftover = [p for p in pool if p not in pick and p['url'] not in used]
    return pick, leftover

def items_of(pick):
    return [dict(title=p['title'], url=p['url'], source=p['source'], date=p['d'], cat=p['cat'], summary=p['summary']) for p in pick]

countries = []
# Core: ITEMS_CORE each (7/6/7, filled from other groups when short).
for c in CORE:
    key, name, flag = c[:3]
    if key not in S: continue
    pick, _ = choose_from(verified_pool(key), N_CORE, story_quota(N_CORE))
    if PARTIAL and not pick: continue
    countries.append(dict(key=key, name=name, flag=flag, hot=None, target=N_CORE, figure=FIG.get(key),
        watch=ED.get('watch', {}).get(key), items=items_of(pick)))

# Hot spots: ITEMS_HOTSPOTS_TOTAL shared evenly across this week's hot spots; leftover slots go to the next-strongest unused stories.
hot_defs = [c for c in HOTSPOTS if c[0] in S]
n_hot = len(hot_defs)
base, rem = divmod(N_HOT_TOTAL, n_hot) if n_hot else (0, 0)
hot_targets = {c[0]: base + (1 if i < rem else 0) for i, c in enumerate(hot_defs)}
hot_picks, hot_left, hot_meta = {}, {}, {}
for c in hot_defs:
    key, name, flag = c[:3]; hot = c[5] if len(c) > 5 else ""
    target = hot_targets[key]
    pick, leftover = choose_from(verified_pool(key), target, story_quota(target))
    hot_picks[key], hot_left[key] = pick, leftover
    hot_meta[key] = (name, flag, hot, target)

need = N_HOT_TOTAL - sum(len(v) for v in hot_picks.values())
if need > 0:
    # Round-robin leftover ranked stories so no single country absorbs every extra slot first.
    queues = {k: list(v) for k, v in hot_left.items()}
    progressed = True
    while need > 0 and progressed:
        progressed = False
        for c in hot_defs:
            key = c[0]
            while queues.get(key):
                p = queues[key].pop(0)
                if p['url'] in used: continue
                hot_picks[key].append(p); used.add(p['url']); need -= 1; progressed = True
                break
            if need <= 0: break

for c in hot_defs:
    key, name, flag, hot, target = c[0], *hot_meta[c[0]]
    pick = hot_picks[key]
    if PARTIAL and not pick: continue
    countries.append(dict(key=key, name=name, flag=flag, hot=hot, target=target, figure=FIG.get(key),
        watch=ED.get('watch', {}).get(key), items=items_of(pick)))

ed = dict(end=WINDOW[1], start=WINDOW[0], days=DAYS, built=datetime.now().strftime('%a %b %-d, %Y %-I:%M %p CT'),
          glance=ED.get('glance', []), countries=countries, partial=PARTIAL,
          hotspot_items=N_HOT_TOTAL)
out = f'{RUN}/preview-edition.json' if PARTIAL else f'{D}/data/editions/{WINDOW[1]}.json'
json.dump(ed, open(out, 'w'), indent=1, ensure_ascii=False)
counts = {c['key']: len(c['items']) for c in countries}
core_keys = {c[0] for c in CORE}
hot_counts = {k: v for k, v in counts.items() if k not in core_keys}
fewer = {c['key']: len(c['items']) for c in countries if len(c['items']) < c.get('target', N_CORE)}
stats = dict(counts=counts, fewer=fewer, total=sum(counts.values()),
             hotspot_total=sum(hot_counts.values()), hotspot_targets=hot_targets if n_hot else {})
json.dump(stats, open(f'{RUN}/build_stats.json', 'w'))
print(out, counts, 'hotspot_total', stats['hotspot_total'])
