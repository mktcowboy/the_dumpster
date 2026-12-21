#!/usr/bin/env python3
"""Build a best-of year's master list from items.json (written by extract_lists.py).

Run from the year folder through its build_master.py wrapper. Writes the
markdown (default best_of_YYYY_master.md; this repo uses MASTER.md)
and master_rank.json. The markdown groups every list by topic and appends titles
that appear on two or more lists. master_rank.json is every extracted title,
merged within its topic, sorted so a title on more lists ranks higher. Titles
that appear on only one list are included. No dates are written.

Usage: python3 bestof_master.py YEAR [MASTER.md]
"""
import json,re,collections,sys,hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from title_match import canon_topic, cluster_topic, is_non_creator, title_penalty
from item_cleanup import clean_items
from display_fix import display_title
from bestof_links import md_title_link
YEAR=int(sys.argv[1])
OUT=sys.argv[2] if len(sys.argv)>2 else f'best_of_{YEAR}_master.md'
RANK='master_rank.json'
MIN_LISTS=2
# Same fingerprints as scripts/check_privacy.py. Drop a whole token only.
BLOCKED={'8802b69f05738c4ed94b86a0fa4cee921db823e62d47a70d9034a1abcaa3bb9b','9fbb8412cdc93b8c5919da05fe115ab04af1b15acc0e14c91d025b249a88f268','614e8e1f4c3876db53f8d40288168711fa77930b5ccbf0b9626c9b01aa42d5f2','e016ef65bf37def457ab09faa9d48effdf0186a7dab671318b6d39de1a4f551c'}
def scrub(s):
    def repl(m):
        return '\0' if hashlib.sha256(m.group(0).lower().encode()).hexdigest() in BLOCKED else m.group(0)
    s=re.sub(r'[A-Za-z0-9]+',repl,s)
    # Drop a removed token and the space on one side. Keep one space only when it sat between words.
    s=re.sub(r'[ \t]*\0[ \t]*',lambda m:' ' if len(m.group(0).strip('\0'))>=2 else '',s)
    return s
d=clean_items(json.load(open('items.json')), YEAR)
def md_esc(t): return re.sub(r'([\\`*_\[\]<>|#])',r'\\\1',t)
def topic_counts(lists, category):
    """Map each work to {list name: (display title, creator)}.

    Variants inside one category collapse: case, punctuation, diacritics,
    a leading The/A/An, subtitles, edition and season suffixes, creator text
    embedded in the title, and small typos. The same title stays split when
    both creators are known and disagree. One list counts once."""
    return cluster_topic(lists, category)
def pick_title(v):
    counts=collections.Counter(a for a,b in v.values())
    best=counts.most_common()
    top=best[0][1]
    cands=[t for t,n in best if n==top]
    cands.sort(key=lambda t: (title_penalty(t), len(t), t.lower()))
    return cands[0]
def pick_creator(v):
    creators=sorted({b for a,b in v.values() if b and len(b)<60 and not b.startswith(('Game Awards','pick for','nominee','destination'))})
    return creators[0] if len(creators)==1 else ''
# Section labels that some lists store in the creator field. Not a person, artist, or place.
LABELS={'fiction','nonfiction','poetry','science','ideas','music','politics','history','biography & memoir','memoir','novel',"sport & children's"}
def tidy_creator(b):
    """Drop a trailing publisher and a leading 'dirs.' note. Keep the name."""
    s=b.strip()
    if len(s)>2 and s.startswith('(') and s.endswith(')') and s.count('(')==1:
        s=s[1:-1].strip()
    else:
        cut=re.sub(r'\s*\([^)]*\)\s*$','',s).strip()
        if cut: s=cut
    s=s.lstrip('(').rstrip(')').strip()
    s=re.sub(r'^(?:dirs?|dir)\.\s*','',s,flags=re.I).strip()
    return s
def display_creator(v):
    """Creator for the ranked table: the name when the lists agree, blank when they don't.
    A trailing publisher in parentheses is dropped. Genre labels are ignored."""
    names=[]
    for a,b in v.values():
        if not b: continue
        b=b.strip()
        if not b or len(b)>=60 or b.startswith(('Game Awards','pick for','nominee','destination')): continue
        if 'section labels' in b.lower(): continue
        stem=tidy_creator(b)
        if not stem or stem.lower() in LABELS or is_non_creator(stem): continue
        names.append(stem)
    if not names: return ''
    groups=collections.defaultdict(list)
    for n in names: groups[n.casefold()].append(n)
    ranked=sorted(groups.values(), key=len, reverse=True)
    if len(ranked)>1 and len(ranked[0])==len(ranked[1]): return ''
    freq=collections.Counter(ranked[0])
    return sorted(freq, key=lambda s: (-freq[s], s.isupper(), len(s)))[0]
def ranked_rows(counts, category, meta, list_size, list_order):
    rows=[]
    for v in counts.values():
        if not v: continue
        v=dedup_outlets(v, meta, list_size, list_order)
        rows.append((len(v), list(v.values())[0][0].lower(), display_title(pick_title(v), category), pick_creator(v), display_creator(v), list(v)))
    rows.sort(key=lambda r:(-r[0], r[1]))
    return rows
SO_FAR=re.compile(r'\bso far\b',re.I)
def dedup_outlets(v, meta, list_size, list_order):
    """Count each outlet at most once per work.

    When an outlet names the same work on several lists in a category (such as
    a full list and a Top 10 or genre subset), keep the main list (full-year
    over 'So Far', larger list first, then directory order) while preserving a
    creator name if the chosen list left it blank.
    """
    by_outlet=collections.OrderedDict()
    for name,pair in v.items():
        outlet=(meta.get(name,('',''))[0] or '').strip()
        key=outlet.casefold() if outlet else f'\0{name}'
        by_outlet.setdefault(key,[]).append((name,pair))
    out=collections.OrderedDict()
    for entries in by_outlet.values():
        if len(entries)==1:
            name,pair=entries[0]
            out[name]=pair
            continue
        best_name,(best_title,best_creator)=min(
            entries,
            key=lambda e:(bool(SO_FAR.search(e[0])), -list_size.get(e[0],0), list_order.get(e[0],0)))
        if not best_creator:
            for _,(_,cr) in entries:
                if cr:
                    best_creator=cr
                    break
        out[best_name]=(best_title,best_creator)
    return out
topics=collections.OrderedDict()
for x in d: topics.setdefault(canon_topic(x['topic']),[]).append(x)
L=[f'# Best of {YEAR}: Master List of Items','',
f'Every list in the Best of {YEAR} directory, grouped by topic, with the items each list names. Ranked lists keep their order (numbered); unranked lists are bulleted. Where a list could not be read, its heading stays with the reason. An overlap section at the end shows items that appear on two or more lists within the same topic. Each title links to a public info page for that work.','']
n_ok=sum(1 for x in d if x['items']); n_bad=len(d)-n_ok
L+=[f'Lists: {len(d)} total, {n_ok} with items extracted, {n_bad} not retrievable.','','## Contents','']
for t in topics: L.append(f'- [{t}](#{re.sub(r"[^a-z0-9 -]","",t.lower()).replace(" ","-")}) ({len(topics[t])} list{"s" if len(topics[t])!=1 else ""})')
L.append('- [Overlap across lists](#overlap-across-lists)'); L.append('')
RANKED=re.compile(r'(top \d+|\d+ best|best .*\(top|ranked|aggregate|rough trade|uncut|mojo: the 75|world.s 50|north america.s 50|50 best cities|top 500|paste|metacritic|time out: best movies|time out: 39|empire|anime news|amazon editors|rolling stone: best albums|iheart)',re.I)
for t,lists in topics.items():
    L+=[f'## {t}','']
    for x in lists:
        L+=[f'### {md_esc(x["list"])}',f'{md_esc(x["outlet"])} · [link]({x["url"]})','']
        if not x['items']:
            L+=[f'*{x["note"] or "items not retrievable"}*','']; continue
        if x['note']: L+=[f'*Note: {x["note"]}*','']
        ranked=bool(RANKED.search(x['list'])) and not x['list'].startswith(('Kirkus','Goodreads'))
        for i,(a,b) in enumerate(x['items'],1):
            s=md_title_link(a, b, t)+(f' — {md_esc(b)}' if b else '')
            L.append(f'{i}. {s}' if ranked else f'- {s}')
        L.append('')
L+=['## Overlap across lists','','Items on two or more lists within the same topic, most lists first. Each outlet counts at most once per title. Titles are matched within a category, ignoring case, punctuation, diacritics, a leading The/A/An, edition notes, and season labels. A bare title is merged with a subtitled or lightly misspelled variant when the creators do not conflict. The same title stays split when both creators are known and name different people.','']
summary=[]
ranked=[]
meta={x['list']:(x.get('outlet') or '', x.get('url') or '') for x in d}
list_size={x['list']:len(x['items']) for x in d}
list_order={x['list']:i for i,x in enumerate(d)}
catalog=[]
index={}
def ref(name):
    if name not in index:
        outlet,url=meta.get(name,('',''))
        index[name]=len(catalog)
        catalog.append({'name':name,'outlet':outlet,'url':url})
    return index[name]
for t,lists in topics.items():
    counts=topic_counts(lists, t)
    rows=ranked_rows(counts, t, meta, list_size, list_order)
    # A category needs two lists with items before a ranking means anything.
    if rows and sum(1 for x in lists if x['items'])>=MIN_LISTS:
        ranked.append({'topic':t,'lists':len(lists),'items':[
            {'title':title,'creator':shown,'count':n,'sources':[ref(name) for name in sources]}
            for n,_sort,title,_md_creator,shown,sources in rows]})
    ov=[(title,creator,n,sources) for n,_sort,title,creator,_shown,sources in rows if n>=2]
    if not ov: continue
    L+=[f'### {t}','']
    for title,creator,n,sources in ov:
        cr=f' ({md_esc(creator)})' if creator else ''
        L.append(f'- **{md_title_link(title, creator, t)}**{cr} — {n} lists: '+'; '.join(md_esc(name) for name in sources))
        summary.append((n,t,title,cr))
    L.append('')
open(OUT,'w').write(scrub('\n'.join(L)+'\n'))
open('overlap_top.json','w').write(scrub(json.dumps(sorted(summary,reverse=True)[:40],ensure_ascii=False,indent=0)))
open(RANK,'w').write(scrub(json.dumps({'lists':catalog,'topics':ranked},ensure_ascii=False,indent=1))+'\n')
n_titles=sum(len(t['items']) for t in ranked)
print(OUT,len(L),'lines;',n_ok,'extracted',n_bad,'not retrievable;',RANK,n_titles,'titles')
