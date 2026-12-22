"""Check every link in this run's editorial file (data/editorial-<END>.json) (glance + watch) resolves with HTTP 200 (curl, browser UA)."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__)); from config import WINDOW
D = os.path.join(os.path.dirname(__file__), '..')
ed = json.load(open(next(p for p in (f'{D}/data/editorial-{WINDOW[1]}.json', f'{D}/data/editorial.json') if os.path.exists(p))))
urls = [g['url'] for g in ed['glance']] + [u for g in ed['glance'] for _, u in g.get('also', [])] + [u for w in ed['watch'].values() for _, u in w['links']]
def code(u):
    p = subprocess.run(['curl', '-sL', '-o', '/dev/null', '-m', '25', '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36', '-w', '%{http_code}', u], capture_output=True)
    return p.stdout.decode()
bad = 0
with ThreadPoolExecutor(8) as ex:
    for u, c in zip(urls, ex.map(code, urls)):
        if c != '200': bad += 1; print(c, u)
print(len(urls), 'links checked,', bad, 'not 200')
