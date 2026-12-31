"""Step 5: render the World Brief HTML.
  render.py OUT.html [--extra run/preview-edition.json] [--week-only]
Editions from data/editions/*.json (WB_EDITIONS_DIR overrides). --extra replaces same end date.
Default: CUMULATIVE file with every stored edition, week selector, cross-week search.
--week-only: THIS-WEEK-ONLY file (newest edition, or the --extra end if given). No week
selector; phone-friendly size. Search covers that week only.
Look matches The Weekly Brief (newspaper mast, Georgia on cream, .story ranks, accent
underline tabs). Navigation stays pure-CSS radio inputs (works with JS off). Search is JS."""
import json, os, sys, re, html, glob
from datetime import date
D = os.path.join(os.path.dirname(__file__), '..')
EDIR = os.environ.get('WB_EDITIONS_DIR', f'{D}/data/editions')
OUT = sys.argv[1]
WEEK_ONLY = '--week-only' in sys.argv
eds = {}
for f in sorted(glob.glob(f'{EDIR}/*.json')):
    x = json.load(open(f)); eds[x['end']] = x
if '--extra' in sys.argv:
    x = json.load(open(sys.argv[sys.argv.index('--extra') + 1])); eds[x['end']] = x
if not eds:
    sys.exit('no editions to render')
order_all = sorted(eds)
if WEEK_ONLY:
    # newest only (preview --extra end wins if that is the newest / only draft)
    keep = order_all[-1]
    eds = {keep: eds[keep]}
order = sorted(eds)
num_all = {k: i + 1 for i, k in enumerate(order_all)}  # stable edition numbers from full archive
num = {k: num_all.get(k, i + 1) for i, k in enumerate(order)}
newest = list(reversed(order))
e = lambda s: html.escape(s or '', quote=True)
def fd(iso, year=False):
    d = date.fromisoformat(iso[:10]); return d.strftime('%a %b ') + str(d.day) + (d.strftime(', %Y') if year else '')
def sd(iso): d = date.fromisoformat(iso[:10]); return d.strftime('%b ') + str(d.day)
def ld(iso):
    d = date.fromisoformat(iso[:10]); return d.strftime('%b ') + str(d.day) + d.strftime(', %Y')
def domain(u): return re.sub(r'^www\.', '', re.sub(r'^https?://([^/]+).*', r'\1', u or ''))
CATN = {'pol': 'Politics', 'eco': 'Economy', 'sec': 'Security'}
CATK = {'pol': 'Politics and leadership', 'eco': 'Economy and markets', 'sec': 'Security and conflict'}
SHORT = {"United States": "US", "United Kingdom": "UK", "Saudi Arabia": "Saudi"}
css_show, css_tab, sections, ed_labels = [], [], [], []
for ek in newest:
    E = eds[ek]; k = ek.replace('-', ''); n = num[ek]
    tabs = [('glance', '🌍 Glance', None)] + [(c['key'], f"{c['flag']} {SHORT.get(c['name'], c['name'])}", c) for c in E['countries']]
    ids = [t[0] for t in tabs] + ['all']
    css_show.append(f'#e-{k}:checked~#ed-{k}')
    css_tab.append(f'#e-{k}:checked~header .weeks label[for=e-{k}]')
    sh = [f'#t-{k}-{t}:checked~.wrap>#p-{k}-{t}' for t in ids[:-1]] + [f'#t-{k}-all:checked~.wrap>.pane']
    ac = [f'#t-{k}-{t}:checked~nav label[for=t-{k}-{t}]' for t in ids]
    css_show.append(','.join(sh)); css_tab.append(','.join(ac))
    total = sum(len(c['items']) for c in E['countries'])
    lbl = f'#{n} · {sd(E["start"])}–{sd(E["end"])}'
    ed_labels.append((k, lbl, ek))
    h = [f'<section class="ed" id="ed-{k}" data-n="{n}" data-label="{e(lbl)}">']
    h.append(''.join(f'<input type="radio" name="tab-{k}" class="tabr" id="t-{k}-{t}"{" checked" if i == 0 else ""}>' for i, t in enumerate(ids)))
    hot = [c for c in E['countries'] if c.get('hot')]
    # country tabs — accent-underline style (label.tab), pure CSS
    h.append(f'<nav class="tabs" id="nav-{k}">' + ''.join(
        f'<label class="tab{" hs" if c and c.get("hot") else ""}" for="t-{k}-{t}">{e(l)}</label>'
        for t, l, c in tabs) + f'<label class="tab" for="t-{k}-all">All</label></nav>')
    h.append('<div class="wrap">')
    h.append(f'<p class="edmeta">Edition #{n} · {fd(E["start"])} to {fd(E["end"], True)} · {E["days"]} days (Central Time) · {len(E["countries"])} countries · {total} stories · built {e(E["built"])}'
             + (' · <b>PREVIEW, still being built</b>' if E.get('partial') else '') + '</p>')
    if hot: h.append('<p class="legend">Dashed red tabs are this week\'s hot spots: ' + ', '.join(c['name'] for c in hot) + '.</p>')
    back = '<p class="top"><a href="#top">↑ Top</a></p>'
    # glance
    g = [f'<div class="pane" id="p-{k}-glance"><header class="panehead"><h1>🌍 World at a Glance</h1>']
    if E['glance']:
        g.append(f'<p class="dek">The {len(E["glance"])} biggest world stories of {fd(E["start"])} to {fd(E["end"], True)}. Tap a country tab for 20 stories each.</p></header>')
        for i, x in enumerate(E['glance'], 1):
            also = ''.join(f' · <a href="{e(u)}">{e(nm)}</a>' for nm, u in x.get("also", []))
            g.append(f'<article class="story item" id="i-{k}-glance-{i}"><div class="rank">{i}</div>'
                     f'<div class="kicker">World</div><h3><a href="{e(x["url"])}">{e(x["headline"])}</a></h3>'
                     f'<p>{e(x["summary"])}</p><div class="meta"><span>{fd(x["date"])}</span> · <span class="src">{e(x["source"])}</span>{also}</div></article>')
    else:
        g.append('<p class="dek">Front page is being written; country tabs are live.</p></header>')
    g.append(back + '</div>'); h.append(''.join(g))
    for c in E['countries']:
        ck = c['key']
        p = [f'<div class="pane" id="p-{k}-{ck}"><header class="panehead"><h1>{c["flag"]} {e(c["name"])}'
             + (' <span class="hot">Hot spot</span>' if c.get('hot') else '') + '</h1>']
        if c.get('hot'): p.append(f'<p class="whybox"><b>Why it is here this week:</b> {e(c["hot"])}</p>')
        p.append('</header>')
        f = c.get('figure')
        if f: p.append(f'<p class="fig item" id="i-{k}-{ck}-f"><b>Key figure:</b> {e(f["text"])} · <a href="{e(f["url"])}">{e(f["source"])}</a></p>')
        target = int(c.get("target") or (20 if not c.get("hot") else 0) or 20)
        if target and len(c['items']) < target: p.append(f'<p class="note">Only {len(c["items"])} verifiable items made it through checks for this window; nothing was padded.</p>')
        i = 0
        for cat in ('pol', 'eco', 'sec'):
            grp = [x for x in c['items'] if x['cat'] == cat]
            if not grp: continue
            p.append(f'<h2 class="sect">{CATN[cat]} ({len(grp)})</h2>')
            for x in grp:
                i += 1
                p.append(f'<article class="story item" id="i-{k}-{ck}-{i}"><div class="rank">{i}</div>'
                         f'<div class="kicker">{CATN[cat]}</div><h3><a href="{e(x["url"])}">{e(x["title"])}</a></h3>'
                         f'<p>{e(x["summary"])}</p><div class="meta"><span>{fd(x["date"])}</span> · <span class="src">{e(x["source"])}</span></div></article>')
        w = c.get('watch')
        if w:
            links = ' · '.join(f'<a href="{e(u)}">{e(nm)}</a>' for nm, u in w["links"])
            p.append(f'<h2 class="sect">Watch next week</h2><div class="watch item" id="i-{k}-{ck}-w"><b>Watch next week:</b> {e(w["text"])} <span class="meta">({links})</span></div>')
        p.append(back + '</div>'); h.append(''.join(p))
    h.append('</div></section>'); sections.append(''.join(h))
countries_all = {}
for ek in order:
    for c in eds[ek]['countries']:
        countries_all[c['key']] = f"{c['flag']} {c['name']}"
countries_all = dict([('glance', '🌍 World at a Glance')] + list(countries_all.items()))

# --- CSS: Weekly Brief newspaper language + pure-CSS radio tabs ---
CSS = ''':root{--ink:#1b1b1b;--muted:#666;--rule:#d9d4c7;--paper:#fbf9f4;--accent:#8a1c1c;--chip:#efe9dc}
@media (prefers-color-scheme:dark){:root{--ink:#e9e6df;--muted:#a19c92;--rule:#3a372f;--paper:#17160f;--accent:#e07a6a;--chip:#2a2820}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.55 Georgia,"Iowan Old Style","Palatino Linotype",serif}
a{color:inherit;text-decoration-color:var(--accent);text-underline-offset:3px}a:hover{color:var(--accent)}
.tabr{position:absolute;opacity:0;width:1px;height:1px;margin:0;pointer-events:none}
.ed,.pane{display:none}
.mast{text-align:center;padding:28px 16px 10px;border-bottom:3px double var(--ink);max-width:1100px;margin:0 auto}
.mast .ttl{font-size:clamp(34px,7vw,60px);font-weight:700;letter-spacing:-.5px;margin:0;font-family:"Didot","Bodoni 72",Georgia,serif}
.mast .sub{font:600 12px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:2px;text-transform:uppercase;color:var(--muted);margin-top:6px}
.mast .note{font:13px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);margin:10px auto 0;max-width:640px;font-style:italic;letter-spacing:0;text-transform:none}
.weeks{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:center;margin:12px auto 0;max-width:1100px;padding:0 12px}
.weeks b{font:600 11px/1 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:1px;text-transform:uppercase;color:var(--muted);margin-right:4px}
.wk{flex:0 0 auto;border:1px solid var(--rule);background:var(--chip);color:var(--ink);border-radius:999px;padding:6px 14px;font:600 13px/1.2 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;cursor:pointer;-webkit-user-select:none;user-select:none}
.weeks details{display:inline-block}.weeks summary{cursor:pointer;font:13px -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);padding:.3em}
.weeks details[open]{display:flex;flex-wrap:wrap;gap:6px;width:100%;justify-content:center}
nav.tabs{position:sticky;top:0;z-index:5;background:var(--paper);border-bottom:1px solid var(--rule);display:flex;gap:2px;overflow-x:auto;justify-content:center;padding:0 8px;scrollbar-width:none}
nav.tabs::-webkit-scrollbar{display:none}
.tab{flex:0 0 auto;padding:12px 14px 10px;font:600 13px/1.2 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);border-bottom:3px solid transparent;text-align:center;cursor:pointer;white-space:nowrap;-webkit-user-select:none;user-select:none}
.tab.hs{border-bottom-style:dashed;border-bottom-color:var(--accent);color:var(--accent)}
.wrap{max-width:860px;margin:0 auto;padding:8px 18px 40px}
.edmeta{font:13px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);margin:12px 0 4px}
.legend{font:12px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);margin:0 0 8px}
.panehead h1{font-size:28px;margin:22px 0 4px;border-bottom:1px solid var(--rule);padding-bottom:8px;font-family:Georgia,"Iowan Old Style",serif}
.dek{color:var(--muted);font-style:italic;margin:6px 0 16px}
h2.sect{font:700 13px/1 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:2px;text-transform:uppercase;color:var(--accent);border-top:2px solid var(--ink);padding-top:10px;margin:30px 0 6px}
.story{display:grid;grid-template-columns:34px 1fr;column-gap:14px;padding:16px 0;border-bottom:1px solid var(--rule)}
.rank{grid-row:1/5;font:700 26px/1 Georgia,serif;color:var(--accent);text-align:right}
.kicker{font:600 11px/1.3 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:1px;text-transform:uppercase;color:var(--muted)}
.story h3{font-size:21px;line-height:1.25;margin:4px 0 6px}
.story p{margin:6px 0}
.meta{font:13px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);margin-top:6px;overflow-wrap:anywhere}
.src{font-weight:600;color:var(--ink)}
.fig{font-size:15px;background:var(--chip);border-left:3px solid var(--accent);padding:10px 14px;margin:8px 0}
.whybox{font-size:15.5px;background:var(--chip);border-left:3px solid var(--accent);padding:10px 14px;margin:8px 0}
.hot{display:inline-block;background:var(--accent);color:var(--paper);border-radius:3px;padding:2px 8px;font:700 11px/1.2 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;letter-spacing:1px;text-transform:uppercase;vertical-align:middle}
.watch{margin:12px 0;padding:12px 14px;background:var(--chip);border-left:4px solid var(--ink);font-size:15.5px}
.note{font-size:14.5px;color:var(--muted);background:var(--chip);padding:10px 14px;border:1px dashed var(--rule);margin:8px 0}
.top{font-size:13px;text-align:right;font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
.search{display:none;max-width:860px;margin:12px auto;padding:12px 14px;background:var(--chip);border:1px solid var(--rule)}.js .search{display:block}.js .nojs{display:none}
.nojs{font:13px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);text-align:center;margin:10px auto;max-width:860px}
.srow{display:flex;gap:.4em}.srow input{flex:1;min-width:0;font-size:16px;padding:.45em .6em;border:1px solid var(--rule);border-radius:4px;background:var(--paper);color:var(--ink)}
.srow button{font-size:.9em;padding:.4em .7em;border:1px solid var(--rule);border-radius:4px;background:var(--paper);color:var(--ink);cursor:pointer}
.sfil{display:flex;gap:.4em;margin-top:.4em}.sfil select{flex:1;min-width:0;font-size:14px;padding:.3em;background:var(--paper);color:var(--ink);border:1px solid var(--rule)}
.shelp{font:12px/1.4 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);margin:.35em 0 0}
#sres{margin-top:.5em;max-height:70vh;overflow:auto}#sres:empty{display:none}
.rs{font-size:.88em;color:var(--ink);margin:.4em 0}.rg{margin:.5em 0}.rg>b{display:block;font-size:.9em;color:var(--accent);border-bottom:1px solid var(--rule);margin:.4em 0 .2em}
.rc{font-size:.8em;color:var(--muted);margin:.3em 0 .1em;font-weight:600}
a.r{display:block;padding:.35em .5em;margin:.2em 0;background:var(--paper);border:1px solid var(--rule);border-radius:4px;color:var(--ink);text-decoration:none}
a.r .rt{color:var(--accent);font-weight:600}a.r .rx{display:block;font-size:.85em;color:var(--ink)}a.r .rm{display:block;font-size:.78em;color:var(--muted)}
mark{background:#ffe066;color:#1b1b1b;padding:0}.flash{outline:3px solid var(--accent);outline-offset:2px}
footer{max-width:860px;margin:0 auto;padding:20px 18px 40px;font:13px/1.5 -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--muted);border-top:1px solid var(--rule)}
@media (max-width:600px){body{font-size:16px}.story h3{font-size:19px}.rank{font-size:20px}.tab{padding:10px 11px 8px}nav.tabs{justify-content:flex-start}.panehead h1{font-size:24px}.wrap{padding:8px 14px 40px}}
@media print{.ed,.pane{display:block!important}nav.tabs,.weeks,.search,.nojs{display:none}}
'''
CSS += ','.join(css_show) + '{display:block}'
CSS += ','.join(css_tab) + '{color:var(--ink);border-bottom-color:var(--accent);background:transparent}'
# week chip selected state (cumulative)
CSS += ','.join(f'#e-{k}:checked~header .weeks label[for=e-{k}]' for k, _, _ in ed_labels) + '{background:var(--ink);color:var(--paper);border-color:var(--ink)}'
CSS += ','.join(f'#t-{k}-all:checked~.wrap>.pane' for k, _, _ in ed_labels) + '{border-top:3px solid var(--ink);margin-top:1.2em;padding-top:.4em}'
# Drop unused week-selector CSS in week-only builds
if WEEK_ONLY:
    CSS = re.sub(r'\.weeks\{[^}]+\}', '', CSS)
    CSS = re.sub(r'\.weeks [^{]+\{[^}]+\}', '', CSS)
    CSS = re.sub(r'\.wk\{[^}]+\}', '', CSS)
# minify CSS whitespace
CSS = re.sub(r'\n+', '', CSS)
CSS = re.sub(r' {2,}', ' ', CSS)

radios = ''.join(f'<input type="radio" name="ed" class="tabr" id="e-{k}"{" checked" if i == 0 else ""}>' for i, (k, _, _) in enumerate(ed_labels))
SHOW = 8
if WEEK_ONLY:
    weeks = ''
else:
    wk = [f'<label class="wk" for="e-{k}">{e(l)}{" (latest)" if i == 0 else ""}</label>' for i, (k, l, _) in enumerate(ed_labels)]
    weeks = '<div class="weeks"><b>Week</b>' + ''.join(wk[:SHOW]) + (f'<details><summary>Older weeks ({len(wk) - SHOW})</summary>' + ''.join(wk[SHOW:]) + '</details>' if len(wk) > SHOW else '') + '</div>'

E0 = eds[order[-1]]  # newest
total_all = sum(len(c['items']) for E in eds.values() for c in E['countries'])
opt_e = '' if WEEK_ONLY else ''.join(f'<option value="{k}">{e(l)}</option>' for k, l, _ in ed_labels)
opt_c = ''.join(f'<option value="{ck}">{e(nm)}</option>' for ck, nm in countries_all.items())
if WEEK_ONLY:
    search_ph = 'Search this week…'
    search_aria = 'Search this week'
    fil = f'<div class="sfil"><select id="fc" aria-label="Country"><option value="">All countries</option>{opt_c}</select><select id="fe" hidden aria-hidden="true"><option value="" selected></option></select></div>'
    help_t = 'All words must match; use quotes for a phrase. Searches this week\'s headlines, summaries, sources and dates.'
else:
    search_ph = 'Search all weeks…'
    search_aria = 'Search all editions'
    fil = f'<div class="sfil"><select id="fe" aria-label="Edition"><option value="">All weeks</option>{opt_e}</select><select id="fc" aria-label="Country"><option value="">All countries</option>{opt_c}</select></div>'
    help_t = 'All words must match; use quotes for a phrase. Searches headlines, summaries, sources and dates.'
search = (f'<div class="search" role="search"><div class="srow"><input id="q" type="search" placeholder="{search_ph}" aria-label="{search_aria}" autocomplete="off">'
          f'<button type="button" id="qc">Clear</button></div>{fil}'
          f'<p class="shelp">{help_t}</p><div id="sres" aria-live="polite"></div></div>'
          '<p class="nojs">Search needs JavaScript; browse by week and country below.</p>' if not WEEK_ONLY else
          f'<div class="search" role="search"><div class="srow"><input id="q" type="search" placeholder="{search_ph}" aria-label="{search_aria}" autocomplete="off">'
          f'<button type="button" id="qc">Clear</button></div>{fil}'
          f'<p class="shelp">{help_t}</p><div id="sres" aria-live="polite"></div></div>'
          '<p class="nojs">Search needs JavaScript; browse by country below.</p>')

if WEEK_ONLY:
    sub = f'This week only · {sd(E0["start"])} to {ld(E0["end"])} · {total_all} stories · Central Time'
    note = f'<p class="note">This week only. Full archive: <code>world-brief-{E0["end"]}.html</code></p>'
    title = f'The World Brief · {sd(E0["start"])}–{sd(E0["end"])}, {E0["end"][:4]}'
else:
    sub = f'{len(order)} edition{"s" if len(order) != 1 else ""} · {sd(eds[order[0]]["start"])} to {ld(eds[order[-1]]["end"])} · {total_all} stories · Central Time'
    note = ''
    title = f'The World Brief, {order[-1]}'

hdr = (f'<header class="mast" id="top"><p class="ttl">The World Brief</p><div class="sub">{e(sub)}</div>{note}{weeks}</header>{search}')
if WEEK_ONLY:
    foot = ('<footer><p>Every story links to a publisher page fetched and checked (HTTP 200) for this edition; summaries are the publisher\'s own description or opening lines, trimmed. '
            'Tabs work without JavaScript. Full archive: world-brief-' + E0["end"] + '.html</p></footer>')
else:
    foot = ('<footer><p>Every story links to the publisher page that was fetched and checked (HTTP 200) when its edition was built; summaries are the publisher\'s own description or opening lines, trimmed. '
            'Sources: Google News RSS (per-country searches), BBC, Al Jazeera, DW, France 24, NPR, The Guardian and local outlets\' RSS feeds; FX from ECB (Frankfurter), Bank of Russia and National Bank of Ukraine. '
            'Weeks and tabs work without JavaScript; each edition\'s All tab shows everything in that week on one page.</p></footer>')
CN = json.dumps({ck: nm for ck, nm in countries_all.items()}, ensure_ascii=False)
JS = r'''<script>(function(){
var D=document;D.documentElement.className+=' js';
var CN=__CN__;
function fold(s){var o='';for(var i=0;i<s.length;i++){var c=s[i],f=c.normalize?c.normalize('NFD').replace(/[\u0300-\u036f]/g,''):c;f=(f||c).toLowerCase();o+=f.length===1?f:c.toLowerCase().charAt(0)||' ';}return o.replace(/[’‘]/g,"'").replace(/[“”]/g,'"');}
function esc(s){return s.replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]});}
var IDX=[];
D.querySelectorAll('.item,.watch,.fig').forEach(function(el){var m=el.id.match(/^i-(\d+)-([a-z]+)-(\w+)$/);if(!m)return;
 var a=el.querySelector('h3 a,h4 a'),t=a?a.textContent:(el.classList.contains('watch')?'Watch next week':'Key figure'),s=el.querySelector('p:not(.meta):not(.edmeta):not(.dek):not(.note)'),mt=el.querySelector('.meta');
 var body=s?s.textContent:el.textContent.replace(/^(Watch next week|Key figure):\s*/,''),meta=mt?mt.textContent:'';
 IDX.push({el:el,e:m[1],c:m[2],t:t,b:body,m:meta,f:fold(t+' \n '+body+' \n '+meta)});});
var EL={};D.querySelectorAll('section.ed').forEach(function(s){EL[s.id.slice(3)]=s.getAttribute('data-label');});
function parse(q){var r=[],re=/"([^"]+)"|(\S+)/g,m;q=fold(q);while((m=re.exec(q)))r.push((m[1]||m[2]).trim());return r.filter(function(x){return x.length>0;});}
function hl(s,terms){var f=fold(s),rg=[];terms.forEach(function(t){var i=0;while((i=f.indexOf(t,i))>-1){rg.push([i,i+t.length]);i+=t.length;}});
 if(!rg.length)return esc(s);rg.sort(function(a,b){return a[0]-b[0];});var o='',p=0;rg.forEach(function(r){if(r[1]<=p)return;var st=Math.max(r[0],p);o+=esc(s.slice(p,st))+'<mark>'+esc(s.slice(st,r[1]))+'</mark>';p=r[1];});return o+esc(s.slice(p));}
function snip(s,terms){var f=fold(s),i=-1;terms.some(function(t){i=f.indexOf(t);return i>-1;});if(s.length<=220||i<0)return s.length>220?s.slice(0,220)+'…':s;var a=Math.max(0,i-80);return(a?'…':'')+s.slice(a,a+220)+(a+220<s.length?'…':'');}
var q=D.getElementById('q'),R=D.getElementById('sres'),fe=D.getElementById('fe'),fc=D.getElementById('fc'),tm;
function run(){var terms=parse(q.value);if(!terms.length||q.value.trim().length<2){R.innerHTML='';return;}
 var hits=IDX.filter(function(x){return(!fe||!fe.value||x.e===fe.value)&&(!fc.value||x.c===fc.value)&&terms.every(function(t){return x.f.indexOf(t)>-1;});});
 if(!hits.length){R.innerHTML='<p class="rs">No matches for <b>'+esc(q.value)+'</b>.</p>';return;}
 var o='<p class="rs">'+hits.length+' match'+(hits.length==1?'':'es')+(hits.length>300?' (showing first 300)':'')+'</p>',ce='',cc='';
 hits.slice(0,300).forEach(function(x){if(x.e!==ce){if(ce)o+='</div>';o+='<div class="rg"><b>Edition '+esc(EL[x.e]||x.e)+'</b>';ce=x.e;cc='';}
  if(x.c!==cc){o+='<div class="rc">'+esc(CN[x.c]||x.c)+'</div>';cc=x.c;}
  o+='<a class="r" href="#'+x.el.id+'" data-id="'+x.el.id+'"><span class="rt">'+hl(x.t,terms)+'</span><span class="rx">'+hl(snip(x.b,terms),terms)+'</span>'+(x.m?'<span class="rm">'+hl(x.m,terms)+'</span>':'')+'</a>';});
 R.innerHTML=o+'</div>';}
function open(id){var m=id.match(/^i-(\d+)-([a-z]+)-(\w+)$/)||id.match(/^(\d+)-([a-z]+)$/)||id.match(/^(\d+)$/);if(!m)return false;
 var er=D.getElementById('e-'+m[1]);if(!er)return false;er.checked=true;
 if(m[2]){var tr=D.getElementById('t-'+m[1]+'-'+m[2]);if(tr)tr.checked=true;}
 var el=D.getElementById(id)||D.getElementById('nav-'+m[1]);if(el){el.scrollIntoView({block:'start'});window.scrollBy(0,-6);if(el.classList.contains('item')||el.classList.contains('watch')||el.classList.contains('fig')||el.classList.contains('story')){el.classList.add('flash');setTimeout(function(){el.classList.remove('flash');},2500);}}
 try{history.replaceState(null,'','#'+id);}catch(e){}return true;}
R.addEventListener('click',function(ev){var a=ev.target.closest('a.r');if(!a)return;ev.preventDefault();open(a.getAttribute('data-id'));});
q.addEventListener('input',function(){clearTimeout(tm);tm=setTimeout(run,150);});
if(fe)fe.addEventListener('change',run);fc.addEventListener('change',run);
D.getElementById('qc').addEventListener('click',function(){q.value='';if(fe)fe.value='';fc.value='';R.innerHTML='';q.focus();});
if(location.hash.length>1)open(decodeURIComponent(location.hash.slice(1)));
D.querySelectorAll('.tabr').forEach(function(x){x.addEventListener('change',function(){var m=x.id.match(/^t-(\d+)-(\w+)$/),n=x.id.match(/^e-(\d+)$/);try{history.replaceState(null,'','#'+(m?m[1]+'-'+m[2]:n[1]));}catch(e){}});});
})();</script>'''.replace('__CN__', CN)
JS=re.sub(r'\n\s*','',JS)
week_attr = ' data-week-only="1"' if WEEK_ONLY else ''
doc = (f'<!doctype html><html lang="en"{week_attr}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
       f'<title>{e(title)}</title><style>{CSS}</style></head><body>{radios}{hdr}{"".join(sections)}{foot}{JS}</body></html>')
# light minify: collapse runs of spaces between tags
doc = re.sub(r'>\s+<', '><', doc)
open(OUT, 'w').write(doc)
kind = 'week-only' if WEEK_ONLY else 'cumulative'
print(OUT, f'{len(doc.encode())/1024:.0f} KB', kind, len(order), 'edition(s)', total_all, 'stories')
