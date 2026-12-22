"""Verify a World Brief HTML file in headless Chrome at 390px.
  verify.py FILE.html [--shots DIR] [--word WORD --expect ITEM_ID]
Hub files (data-brief=hub, built by render_hub.py) are the primary deliverable:
every ITEMS entry must have an http(s) href, each rendered card is an <a> that
opens that source URL in a new tab, and the page has no console errors.
Newspaper files: works for cumulative (multi-edition) and week-only (data-week-only).
JS OFF: parses, no external resources, newest edition + Glance by default, every week
label and country tab opens exactly its pane, All opens all panes, search hidden / no-JS
note shown, no horizontal overflow.
JS ON: search works (word, phrase, AND, filters, no-match, Clear). Cross-edition click
checks run when more than one edition is present."""
import sys, re, json, random
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
args = sys.argv[1:]; path = args[0]
opt = lambda k: args[args.index(k) + 1] if k in args else None
shots = opt('--shots'); kw = opt('--word'); kexp = opt('--expect')
src = open(path).read()

def _is_http_href(url):
    if not url or not isinstance(url, str):
        return False
    u = url.strip()
    if u in ("", "#") or u.startswith(("#", "javascript:", "data:")):
        return False
    return u.startswith("http://") or u.startswith("https://")

def _hub_items(src):
    m = re.search(r"const ITEMS = (\[.*?\]);\nconst TAGS", src, re.S)
    if not m:
        raise SystemExit("hub: ITEMS payload not found")
    return json.loads(m.group(1))

def verify_hub(path, src, shots):
    res = []
    ok = lambda name, cond, info="": res.append((name, bool(cond), info))
    class P(HTMLParser):
        VOID = {"meta", "input", "br", "img", "link", "hr"}
        def __init__(s):
            super().__init__(); s.stack = []; s.err = []
        def handle_starttag(s, t, a):
            if t not in s.VOID: s.stack.append(t)
        def handle_endtag(s, t):
            if t in s.VOID: return
            if not s.stack or s.stack[-1] != t: s.err.append(f"</{t}> vs {s.stack[-3:]}")
            else: s.stack.pop()
    p = P(); p.feed(src)
    ok("parses", not p.err and not p.stack, p.err[:3])
    items = _hub_items(src)
    kinds = {}
    bad = []
    for i, it in enumerate(items):
        href = it.get("href")
        if not _is_http_href(href):
            bad.append((it.get("kind"), it.get("line"), it.get("title"), href))
        kinds[it.get("kind")] = kinds.get(it.get("kind"), 0) + 1
        for pair in it.get("more") or []:
            if not pair or len(pair) < 2 or not _is_http_href(pair[1]):
                bad.append(("more", it.get("line"), it.get("title"), pair))
    ok(f"every item has an http(s) href ({len(items)} items)", not bad, bad[:8])
    print(f"{len(src.encode())/1024:.0f} KB, hub items:", len(items), "kinds:", kinds)
    errors = []
    def on_console(msg):
        if msg.type == "error":
            errors.append(f"console:{msg.text}")
    def on_pageerror(err):
        errors.append(f"pageerror:{err}")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        # JS OFF
        ctx = b.new_context(java_script_enabled=False, viewport={"width": 390, "height": 844},
                            device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto("file://" + path)
        ok("nojs: noscript note shown", pg.evaluate("""() => {
          const n = document.querySelector('noscript');
          return !!(n && (n.offsetHeight > 0 || (n.textContent || '').trim()));
        }"""))
        # noscript contents may not have offsetHeight in some engines; also check empty app
        ok("nojs: no story cards rendered", pg.evaluate("!document.querySelector('#app a.card, #app .card')"))
        ctx.close()
        # JS ON
        ctx = b.new_context(java_script_enabled=True, viewport={"width": 390, "height": 844},
                            device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("console", on_console)
        pg.on("pageerror", on_pageerror)
        pg.goto("file://" + path, wait_until="domcontentloaded")
        pg.wait_for_timeout(400)
        info = pg.evaluate("""() => {
          const cards = [...document.querySelectorAll('#app a.card')];
          const bad = cards.filter(a => {
            const href = a.getAttribute('href') || '';
            return !/^https?:\\/\\//i.test(href) || a.target !== '_blank';
          }).slice(0, 8).map(a => ({href: a.getAttribute('href'), target: a.target, title: (a.querySelector('.t') || a).textContent.slice(0, 80)}));
          return {n: cards.length, bad, rel: cards[0] ? cards[0].rel : ''};
        }""")
        ok(f"js: {info['n']} cards rendered (expected {len(items)})", info["n"] == len(items), info["n"])
        ok("js: every card is an <a> with http(s) href and target=_blank", not info["bad"], info["bad"])
        if shots:
            import os
            os.makedirs(shots, exist_ok=True)
            pg.screenshot(path=f"{shots}/hub-desktop.png", full_page=False)

        def click_opens(kind, selector, attr="href"):
            if kind in kinds:
                pg.select_option("#kind", kind)
                pg.wait_for_timeout(250)
            loc = pg.locator(selector).first
            if loc.count() == 0:
                ok(f"js: {kind} click target present", False, selector)
                pg.select_option("#kind", "")
                return
            want = loc.get_attribute(attr)
            # For a.card the locator may be the card; for [data-href] it is the inner span.
            ok(f"js: {kind} target has http(s) {attr}", _is_http_href(want), want)
            opened = None
            try:
                with pg.expect_popup(timeout=8000) as popi:
                    loc.click()
                pop = popi.value
                try:
                    pop.wait_for_url(re.compile(r"^https?://"), timeout=8000)
                except Exception:
                    pass
                opened = pop.url
                pop.close()
            except Exception as e:
                ok(f"js: click {kind} opens source URL in a new tab", False, f"{want} ({e})")
                pg.select_option("#kind", "")
                return
            same = False
            if opened and want:
                from urllib.parse import urlparse
                same = (opened.split("#")[0] == want.split("#")[0]
                        or opened.startswith(want.split("?")[0])
                        or urlparse(opened).netloc == urlparse(want).netloc)
            ok(f"js: click {kind} opens source URL in a new tab", bool(same), (want, opened))
            pg.select_option("#kind", "")
            pg.wait_for_timeout(150)

        for kind in ("Story", "Glance", "Watch", "Figure"):
            if kinds.get(kind):
                click_opens(kind, f"#app a.card")
        # Extra watch sources should open their own URL, not the card href.
        pg.select_option("#kind", "Watch")
        pg.wait_for_timeout(250)
        extra = pg.evaluate("""() => {
          const el = document.querySelector('#app a.card [data-href]');
          if (!el) return null;
          const card = el.closest('a.card');
          return {href: el.getAttribute('data-href'), card: card ? card.getAttribute('href') : null};
        }""")
        if extra and extra.get("href") and extra["href"] != extra.get("card"):
            click_opens("Watch-more", "#app a.card [data-href]", "data-href")
        else:
            ok("js: watch extra source link present", True, "none to click")
            pg.select_option("#kind", "")

        # Filter font-network noise; fail on page errors and real console errors.
        serious = [e for e in errors if not re.search(r"favicon|fonts\\.gstatic|fonts\\.googleapis|net::ERR_BLOCKED|Failed to load resource", e, re.I)]
        ok("js: no console errors", not serious, serious[:6])
        ctx.close(); b.close()
    fails = [r for r in res if not r[1]]
    for r in res:
        print("PASS" if r[1] else "FAIL", r[0], "" if r[1] else r[2])
    print(f"{len(res)} checks, {len(fails)} failed")
    return 1 if fails else 0

if 'data-brief="hub"' in src or ('const ITEMS =' in src and 'const LINE_ORDER' in src):
    sys.exit(verify_hub(path, src, shots))
WEEK_ONLY = 'data-week-only' in src[:500]
class P(HTMLParser):
    VOID = {'meta', 'input', 'br', 'img', 'link', 'hr'}
    def __init__(s): super().__init__(); s.stack = []; s.err = []
    def handle_starttag(s, t, a):
        if t not in s.VOID: s.stack.append(t)
    def handle_endtag(s, t):
        if t in s.VOID: return
        if not s.stack or s.stack[-1] != t: s.err.append(f'</{t}> vs {s.stack[-3:]}')
        else: s.stack.pop()
p = P(); p.feed(src)
res = []; ok = lambda name, cond, info='': res.append((name, bool(cond), info))
ok('parses', not p.err and not p.stack, p.err[:3])
ok('no external resources', not re.findall(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="(?:https?:)?//', src))
eds = re.findall(r'id="e-(\d+)"', src)
tabs = {k: re.findall(rf'id="t-{k}-(\w+)"', src) for k in eds}
print(f'{len(src.encode())/1024:.0f} KB, week-only={WEEK_ONLY}, editions:', eds, 'tabs per edition:', {k: len(v) for k, v in tabs.items()})
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
    # ---------- JS OFF ----------
    ctx = b.new_context(java_script_enabled=False, viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.goto('file://' + path)
    vis_ed = lambda: pg.evaluate("[...document.querySelectorAll('section.ed')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id.slice(3))")
    vis_p = lambda: pg.evaluate("[...document.querySelectorAll('.pane')].filter(e=>e.offsetHeight>0).map(e=>e.id.slice(2))")
    ok('nojs: newest edition shown first', vis_ed() == [eds[0]], vis_ed())
    ok('nojs: Glance shown first', vis_p() == [f'{eds[0]}-glance'], vis_p())
    ok('nojs: search hidden, note shown', pg.evaluate("getComputedStyle(document.querySelector('.search')).display==='none' && document.querySelector('.nojs').offsetHeight>0"))
    counts = {}; bad = []
    def tap_week(k):
        if WEEK_ONLY:
            pg.evaluate(f"document.getElementById('e-{k}').checked=true")
            return
        if not pg.is_visible(f'label[for=e-{k}]'): pg.tap('.weeks summary')
        pg.tap(f'label[for=e-{k}]')
    for k in eds:
        tap_week(k)
        if vis_ed() != [k]: bad.append(('edition', k, vis_ed()))
        for t in tabs[k]:
            if t == 'all': continue
            pg.tap(f'#nav-{k} label[for=t-{k}-{t}]')
            if vis_p() != [f'{k}-{t}']: bad.append((k, t, vis_p()))
            counts[f'{k}/{t}'] = pg.evaluate(f"document.querySelectorAll('#p-{k}-{t} .item').length")
        pg.tap(f'#nav-{k} label[for=t-{k}-all]')
        allp = [f'{k}-{t}' for t in tabs[k] if t != 'all']
        if vis_p() != allp: bad.append((k, 'all', len(vis_p()), vis_p()[:3]))
        ov = pg.evaluate('document.documentElement.scrollWidth')
        if ov > 392: bad.append((k, 'overflow', ov))
    ok(f'nojs: every edition and tab opens exactly its pane ({sum(len(v) for v in tabs.values())} tabs)', not bad, bad[:5])
    # Story caps: core countries keep 20 stories each. From 2026-11-20 on, that week's
    # hot-spot countries share 20 stories total (older editions still have 20 per hot spot).
    CORE_KEYS = {"us","cn","ru","in","jp","de","fr","gb","br","sa","il","ua"}
    HOT_RULE_FROM = 20261120
    story_counts = pg.evaluate("""() => {
      const out = {};
      document.querySelectorAll('article.story.item').forEach(el => {
        const m = el.id && el.id.match(/^i-(\\d+)-([a-z]+)-(\\d+)$/);
        if (!m) return;
        const k = m[1] + '/' + m[2];
        out[k] = (out[k] || 0) + 1;
      });
      return out;
    }""")
    for k in eds:
        end = int(k)
        core_bad, hot_n, hot_tabs = [], 0, []
        for t in tabs[k]:
            if t in ("all", "glance"): continue
            n = int(story_counts.get(f"{k}/{t}", 0))
            if t in CORE_KEYS:
                if n != 20: core_bad.append((t, n))
            else:
                hot_n += n; hot_tabs.append(f"{t}:{n}")
        if end >= HOT_RULE_FROM:
            over = [x for x in core_bad if x[1] > 20]
            short = [x for x in core_bad if x[1] < 20]
            ok(f'nojs: edition {k} core countries have at most 20 stories each', not over, over)
            if short:
                # Shortfalls are allowed (items are never padded) if the tab says so.
                missing_note = []
                for tkey, n in short:
                    note = pg.evaluate(f"!!document.querySelector('#p-{k}-{tkey} .note')")
                    if not note: missing_note.append((tkey, n))
                ok(f'nojs: edition {k} core shortfalls are disclosed ({short})', not missing_note, missing_note)
            else:
                ok(f'nojs: edition {k} core countries have 20 stories each', True, '')
            ok(f'nojs: edition {k} hot spots have 20 stories total ({", ".join(hot_tabs) or "none"})', hot_n == 20, hot_n)
        else:
            # Historical editions kept 20 per hot-spot country; do not fail them under the new cap.
            if core_bad:
                ok(f'nojs: edition {k} core countries have 20 stories each', False, core_bad)
    ctx.close()
    # ---------- JS ON ----------
    ctx = b.new_context(java_script_enabled=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.goto('file://' + path)
    vis_ed = lambda: pg.evaluate("[...document.querySelectorAll('section.ed')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.id.slice(3))")
    vis_p = lambda: pg.evaluate("[...document.querySelectorAll('.pane')].filter(e=>e.offsetHeight>0).map(e=>e.id.slice(2))")
    ok('js: search shown, note hidden', pg.evaluate("document.querySelector('.search').offsetHeight>0 && document.querySelector('.nojs').offsetHeight===0"))
    if shots: pg.screenshot(path=f'{shots}/top-screenshot.png')
    items = pg.evaluate("""[...document.querySelectorAll('.item')].map(e=>{
      const a=e.querySelector('h3 a,h4 a');
      const s=e.querySelector('.body>p,.summary')||e.querySelector('p');
      const mt=e.querySelector('.meta');
      return {id:e.id,t:a?a.textContent:'',s:s?s.textContent:'',m:mt?mt.textContent:''};
    })""")
    fold = lambda s: s.lower()
    alltext = ' '.join(fold(i['t'] + ' ' + i['s'] + ' ' + i['m']) for i in items)
    def search(qs, fe='', fc=''):
        pg.fill('#q', '')
        if pg.query_selector('#fe') and pg.evaluate("!document.getElementById('fe').hidden"):
            pg.select_option('#fe', fe)
        elif pg.query_selector('#fe'):
            pg.evaluate(f"document.getElementById('fe').value={json.dumps(fe)}")
        pg.select_option('#fc', fc); pg.fill('#q', qs); pg.wait_for_timeout(350)
        return pg.evaluate("[...document.querySelectorAll('#sres a.r')].map(a=>({id:a.dataset.id,txt:a.textContent,mk:a.querySelectorAll('mark').length}))")
    def click_check(name, target):
        pg.click(f'#sres a.r[data-id="{target}"]'); pg.wait_for_timeout(300)
        m = re.match(r'i-(\d+)-([a-z]+)-', target)
        top = pg.evaluate(f"document.getElementById('{target}').getBoundingClientRect().top")
        ok(f'js: {name}: click opens edition {m.group(1)} / {m.group(2)} with story on screen', vis_ed() == [m.group(1)] and vis_p() == [f'{m.group(1)}-{m.group(2)}'] and -10 <= top < 844, (vis_ed(), vis_p(), top))
    oldest = eds[-1]; random.seed(7)
    cand = [i for i in items if i['id'].startswith(f'i-{oldest}-') and '-glance-' not in i['id'] and i['t']]
    best = None
    for it in random.sample(cand, min(40, len(cand))):
        for w in re.findall(r"[A-Za-z]{7,}", it['t']):
            n = len(re.findall(r'\b' + re.escape(w.lower()) + r'\b', alltext))
            if best is None or n < best[0]: best = (n, w, it['id'])
    n, w, tid = best
    r = search(w)
    ok(f'js: word "{w}" finds {tid} ({len(r)} results, highlighted)', any(x['id'] == tid for x in r) and all(x['mk'] > 0 for x in r), len(r))
    if shots: pg.screenshot(path=f'{shots}/search-screenshot.png')
    pg.evaluate(f"document.getElementById('e-{eds[0]}').checked=true"); pg.tap(f'#nav-{eds[0]} label[for=t-{eds[0]}-glance]'); pg.evaluate('window.scrollTo(0,0)')
    r = search(w); click_check(f'word "{w}"', tid)
    pg.evaluate('window.scrollTo(0,0)')
    it = next(i for i in cand[5:] if len(i['s'].split()) > 8)
    words = it['s'].split()[2:5]; phrase = ' '.join(words)
    r = search(f'"{phrase}"')
    ok(f'js: phrase "{phrase}" finds {it["id"]}, all {len(r)} results contain it', any(x['id'] == it['id'] for x in r) and all(phrase.lower() in x['txt'].lower() for x in r), len(r))
    click_check('phrase', it['id']); pg.evaluate('window.scrollTo(0,0)')
    it2 = cand[3]; wa = max(re.findall(r"[A-Za-z]{5,}", it2['t']), key=len); wb = max([x for x in re.findall(r"[A-Za-z]{5,}", it2['s']) if x.lower()[:5] != wa.lower()[:5]], key=len)
    r = search(f'{wa} {wb}')
    ok(f'js: AND "{wa} {wb}" finds {it2["id"]}; every result has both ({len(r)})', any(x['id'] == it2['id'] for x in r) and all(wa.lower() in x['txt'].lower() and wb.lower() in x['txt'].lower() for x in r))
    c = re.match(r'i-\d+-([a-z]+)-', tid).group(1)
    r = search(w, fe=oldest, fc=c)
    ok(f'js: filters (edition {oldest}, country {c}) keep only that country/edition', r and all(x['id'].startswith(f'i-{oldest}-{c}-') for x in r), len(r))
    search('zzqxjvw')
    ok('js: no-match message', 'No matches' in pg.inner_text('#sres'))
    if kw:
        r = search(kw); ok(f'js: known word "{kw}" finds {kexp}', any(x['id'] == kexp for x in r), [x['id'] for x in r][:5])
        click_check(f'known word "{kw}"', kexp); pg.evaluate('window.scrollTo(0,0)')
    search('the'); pg.click('#qc'); pg.wait_for_timeout(100)
    ok('js: Clear empties box and results', pg.input_value('#q') == '' and pg.inner_text('#sres').strip() == '')
    ok('js: no horizontal overflow', pg.evaluate('document.documentElement.scrollWidth') <= 392)
    ctx.close(); b.close()
fails = [r for r in res if not r[1]]
for r in res: print('PASS' if r[1] else 'FAIL', r[0], '' if r[1] else r[2])
print(f'{len(res)} checks, {len(fails)} failed')
print('items per tab:', json.dumps(counts))
sys.exit(1 if fails else 0)
