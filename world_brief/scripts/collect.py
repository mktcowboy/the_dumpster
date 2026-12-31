"""Step 1: collect candidate stories from Google News RSS (per country x topic) and publisher RSS feeds.
Output: run/candidates.json, run/feed_status.json"""
import json, re, html, urllib.parse, sys, os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
import requests, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__)); from config import CORE, FEEDS, GN_DATE, HOTSPOTS, TOPICS, WINDOW
RUN = os.path.join(os.path.dirname(__file__), '..', 'run'); os.makedirs(RUN, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'}
CT = ZoneInfo('America/Chicago'); W0, W1 = (date.fromisoformat(d) for d in WINDOW)
COUNTRIES = [c[:5] for c in CORE] + [c[:5] for c in HOTSPOTS]

def clean(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s or '')); return re.sub(r'\s+', ' ', s).strip()
def pdate(s):
    if not s: return None
    try: d = parsedate_to_datetime(s)
    except Exception:
        try: d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        except Exception: return None
    if d.tzinfo is None: d = d.replace(tzinfo=ZoneInfo('UTC'))
    return d.astimezone(CT)
import time, random
def fetch(url):
    for a in range(5):
        r = requests.get(url, headers=UA, timeout=30)
        if r.status_code in (429, 503) and 'news.google' in url: time.sleep(4 + a * 6 + random.random() * 3); continue
        r.raise_for_status(); return r.content
    r.raise_for_status()
def parse_feed(data):
    root = ET.fromstring(data); out = []
    for it in root.iter():
        tag = it.tag.split('}')[-1]
        if tag not in ('item', 'entry'): continue
        g = lambda n: next((c for c in it if c.tag.split('}')[-1] == n), None)
        first = lambda *ns: next((x for x in (g(n) for n in ns) if x is not None), None)
        t = g('title'); l = g('link'); d = first('pubDate', 'date', 'published', 'updated')
        desc = first('description', 'summary', 'encoded')
        src = g('source')
        link = (l.text or l.get('href')) if l is not None else None
        out.append(dict(title=clean(t.text if t is not None else ''), link=(link or '').strip(),
                        date=d.text if d is not None else None, desc=clean(desc.text if desc is not None else ''),
                        src=src.text if src is not None else None, srcurl=src.get('url') if src is not None else None))
    return out

jobs = []
for key, name, flag, aliases, q in COUNTRIES:
    for tk, tq in TOPICS.items():
        qq = (q + ' ' + tq).strip() + GN_DATE
        url = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': qq, 'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'})
        jobs.append(('gn', key, tk, 'Google News', url))
for key, feeds in FEEDS.items():
    for nm, url in feeds: jobs.append(('feed', key, None, nm, url))
seen_urls = {}
def run(j):
    kind, key, tk, nm, url = j
    try: return j, parse_feed(fetch(url)), None
    except Exception as e: return j, [], repr(e)[:200]
status = []; cands = []
gn = [j for j in jobs if j[0] == 'gn']; fd = [j for j in jobs if j[0] != 'gn']
with ThreadPoolExecutor(12) as ex1, ThreadPoolExecutor(2) as ex2:
    results = list(ex1.map(run, fd)) + list(ex2.map(run, gn))
if True:
    for (kind, key, tk, nm, url), items, err in results:
        status.append(dict(kind=kind, key=key, topic=tk, name=nm, url=url, n=len(items), err=err))
        for it in items:
            d = pdate(it['date'])
            if not d or not (W0 <= d.date() <= W1): continue
            src = it['src'] if kind == 'gn' else nm
            title = it['title']
            if kind == 'gn' and src and title.endswith(' - ' + src): title = title[: -len(src) - 3]
            cands.append(dict(kind=kind, key=key, topic=tk, source=src, srcurl=it['srcurl'], title=title,
                              link=it['link'], date=d.isoformat(), desc='' if kind == 'gn' else it['desc']))
json.dump(cands, open(f'{RUN}/candidates.json', 'w'), indent=1, ensure_ascii=False)
json.dump(status, open(f'{RUN}/feed_status.json', 'w'), indent=1)
print(len(cands), 'candidates')
for s in status:
    if s['kind'] == 'feed' or s['err']: print(s['n'], s['err'] or '', s['name'], s['url'])
