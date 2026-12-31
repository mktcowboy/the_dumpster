"""Step 3: resolve Google News links to publisher URLs, fetch each page, confirm it resolves (HTTP 200),
read its publisher summary (og/meta description, else article lede) and publish date. Cached in run/enrich_cache.json.
Output run/enriched.json"""
import json, os, sys, re, html, threading, time, subprocess
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); from config import BLOCKED
from googlenewsdecoder import gnewsdecoder
import trafilatura
from lxml import html as LH
RUN = os.path.join(os.path.dirname(__file__), '..', 'run')
S = json.load(open(f'{RUN}/shortlist.json'))
CP = f'{RUN}/enrich_cache.json'; cache = json.load(open(CP)) if os.path.exists(CP) else {}
lock = threading.Lock()
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
def get(url):
    p = subprocess.run(['curl', '-sL', '-m', '25', '-A', UA, '-H', 'Accept-Language: en-US,en', '-w', '\n%{http_code} %{url_effective}', url], capture_output=True, timeout=35)
    body = p.stdout.decode('utf8', 'ignore'); body, _, tail = body.rpartition('\n')
    code, _, eff = tail.partition(' '); return int(code or 0), eff, body
def meta(doc, *names):
    for n in names:
        for at in ('property', 'name'):
            v = doc.xpath(f'//meta[@{at}="{n}"]/@content')
            if v and v[0].strip(): return re.sub(r'\s+', ' ', html.unescape(v[0])).strip()
    return ''
def enrich(item):
    k = item['link']
    with lock:
        if k in cache and cache[k].get('code'): return cache[k]
    r = dict(url=None, code=0, desc='', pubdate=None, err=None)
    try:
        url = k
        if 'news.google.com' in k:
            for a in range(3):
                d = gnewsdecoder(k, interval=1)
                if d.get('success') or d.get('status'): url = d['decoded_url']; break
                time.sleep(3 + 4 * a)
            else: r['err'] = 'decode failed'; url = None
        if url:
            if any(b in url for b in BLOCKED): r['err'] = 'blocked domain'; r['url'] = url
            else:
                code, eff, body = get(url); r.update(url=eff or url, code=code)
                if code == 200 and body:
                    doc = LH.fromstring(body)
                    r['desc'] = meta(doc, 'og:description', 'twitter:description', 'description')
                    md = trafilatura.extract_metadata(body); r['pubdate'] = md.date if md else None
                    if len(r['desc']) < 60:
                        txt = trafilatura.extract(body) or ''
                        r['lede'] = txt[:600]
    except Exception as e: r['err'] = repr(e)[:150]
    with lock: cache[k] = r
    return r
items = [i for v in S.values() for i in v]
print(len(items), 'items;', sum(1 for i in items if i['link'] in cache), 'cached')
done = [0]
def work(i):
    enrich(i); done[0] += 1
    if done[0] % 50 == 0:
        with lock: json.dump(cache, open(CP, 'w'))
        print(done[0], flush=True)
with ThreadPoolExecutor(int(os.environ.get('WB_THREADS', '6'))) as ex: list(ex.map(work, items))
json.dump(cache, open(CP, 'w'))
print('ok', sum(1 for i in items if cache.get(i['link'], {}).get('code') == 200))
