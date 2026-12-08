#!/usr/bin/env python3
"""Build us_best_restaurants.html (self-contained; data inlined as JSON) from the CSV + geocode cache."""
import csv, json, os, collections, math, datetime, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geocode import METROS, hav, norm
import re
H = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(f"{H}/us_best_restaurants.csv", encoding="utf-8")))
cache = {}
if os.path.exists(f"{H}/geocode_cache.jsonl"):
    for l in open(f"{H}/geocode_cache.jsonl", encoding="utf-8"):
        try: j = json.loads(l); cache[j["key"]] = j
        except Exception: pass

# ---- strict re-validation of cached Nominatim hits (tighter than the fetch-time check) ----
FOOD_KINDS = {"restaurant","cafe","bar","fast_food","pub","bakery","deli","ice_cream","food_court","biergarten","pastry","confectionery","seafood","wine","winery","brewery","coffee","butcher","tea","cheese","bbq","food","food_court"}
GENERIC = set("""bar grill kitchen pizza pizzeria sushi noodle noodles house fish seafood cafe bistro ristorante tavern eatery bbq barbecue taproom pastificio
 steakhouse steak oyster brasserie trattoria osteria taqueria cantina diner market deli bakery coffee dining club room table lounge pub kitchen
 pdx phx atx dtla nyc dallas austin houston chicago miami boston seattle denver atlanta nashville portland philly philadelphia vegas angeles san diego orleans
 new york la dc nola""".split())
GENERIC |= set("""co company inc llc corp mexican indian chinese thai japanese italian korean vietnamese french spanish greek american southern soul creole cajun african caribbean saigonese
 yemeni ethiopian persian turkish moroccan filipino cambodian malaysian peruvian cuban israeli mediterranean latin asian fusion contemporary""".split())
def tidy(s):
    s = s.translate(str.maketrans({"ø":"o","Ø":"O","æ":"ae","ł":"l","ß":"ss","+":" ","·":" ","•":" "}))
    s = re.sub(r"['’]s\b", "", s, flags=re.I)
    s = re.sub(r"\bbar-?b-?q\b|\bbarbeque\b|\bbarbecue\b", "bbq", s, flags=re.I)
    s = re.sub(r"\b(company|corp|incorporated)\b", "co", s, flags=re.I)
    s = re.sub(r"\bby\s+\S+(?:\s+\S+){0,3}$", "", s, flags=re.I)
    return norm(s)
def strict_ok(q, g):
    if g.get("kind") not in FOOD_KINDS: return False
    a, b = tidy(q).split(), tidy(g.get("osm_name") or "").split()
    if not a or not b: return False
    if a == b: return True
    sa, sb = set(a), set(b)
    if not (sa <= sb or sb <= sa):
        return SequenceMatcher(None, " ".join(a), " ".join(b)).ratio() >= 0.9
    extra = (sb - sa) | (sa - sb)
    if extra <= GENERIC: return True
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    return long_[:len(short)] == short and len(" ".join(short)) >= 5 and len(long_) - len(short) <= 4
from difflib import SequenceMatcher

# ---- cuisine normalisation (source-list cuisine first, then OSM cuisine tag) ----
CMAP = {"bbq":"Barbecue","barbeque":"Barbecue","barbecue":"Barbecue","steaks":"Steakhouse","steak_house":"Steakhouse","steak":"Steakhouse",
        "burger":"Burgers","coffee_shop":"Cafe","sandwich":"Sandwiches","ice_cream":"Dessert","pizza":"Pizza","regional":"","international":"",
        "seafood":"Seafood","chinese":"Chinese","new_american":"American","asian":"Asian","italian_pizza":"Pizza","fine_dining":""}
def ncu(s):
    s = (s or "").strip()
    if not s: return ""
    first = s.replace(",", ";").split(";")[0].strip()
    key = first.lower().replace(" ", "_")
    if key in CMAP: return CMAP[key]
    return " ".join(w.capitalize() if w.islower() else w for w in first.replace("_", " ").split())

fams = [f for f,_ in collections.Counter(r["list_family"] for r in rows).most_common()]
fi = {f:i for i,f in enumerate(fams)}
# metros
metro_names = sorted({r["metro"] for r in rows}, key=lambda m:(-sum(1 for r in rows if r["metro"]==m), m))
mi = {m:i for i,m in enumerate(metro_names)}
mstate = {m: collections.Counter(r["state"] for r in rows if r["metro"]==m).most_common(1)[0][0] for m in metro_names}
metros = []
for m in metro_names:
    p = cache.get("PLACE|"+m); core = m in METROS
    lat = lon = None; src = "none"
    if p and p.get("status")=="ok":
        lat, lon = p["lat"], p["lon"]; src = "OSM Nominatim"
        if core and hav(lat, lon, METROS[m][0], METROS[m][1]) > 30: lat = lon = None   # wrong hit; use fixed centre
    if lat is None and core: lat, lon, src = METROS[m][0], METROS[m][1], "fixed city centre"
    metros.append(dict(n=m, st=mstate[m], lat=lat, lon=lon, core=int(core)))
# lists
lkey = {}; lists = []
for r in rows:
    k = (r["list_name"], r["edition"], r["source_url"])
    if k not in lkey:
        lkey[k] = len(lists)
        lists.append(dict(n=r["list_name"], f=fi[r["list_family"]], ed=r["edition"], u=r["source_url"], via=r["retrieved_via"], ms=collections.Counter(), cnt=0))
    l = lists[lkey[k]]; l["cnt"] += 1; l["ms"][r["metro"]] += 1
for l in lists:
    top, c = l["ms"].most_common(1)[0]
    l["m"] = mi[top] if c / l["cnt"] >= 0.8 else -1
    l["nm"] = len(l["ms"]); del l["ms"]
# restaurants
ents = collections.OrderedDict()
for r in rows:
    k = r["restaurant"] + "|" + r["metro"]
    e = ents.setdefault(k, dict(k=k, n=r["restaurant"], m=mi[r["metro"]], s=r["state"], cities=collections.Counter(), cu=collections.Counter(), lc=int(r["list_count"]), ls=[]))
    e["cities"][r["city"]] += 1
    if ncu(r["cuisine"]): e["cu"][ncu(r["cuisine"])] += 1
    e["ls"].append([lkey[(r["list_name"], r["edition"], r["source_url"])], r["rank_or_distinction"], r["rank"]])
rest = []; ex = ap = nogeo = 0; osmcu = 0; rejected = []
for e in ents.values():
    g = cache.get(e["k"]); mm = metros[e["m"]]
    if g and g.get('status')=='ok' and not strict_ok(e['n'], g): rejected.append(e['n']+' -> '+str(g.get('osm_name'))+' ['+str(g.get('kind'))+']')
    o = dict(n=e["n"], m=e["m"], c=e["cities"].most_common(1)[0][0], s=e["s"], k=e["lc"], ls=e["ls"])
    cu = e["cu"].most_common(1)[0][0] if e["cu"] else ""; cs = "l" if cu else ""
    if g and g.get("status") == "ok" and strict_ok(e["n"], g):
        o.update(la=round(g["lat"],5), lo=round(g["lon"],5), ex=1, osm=g.get("osm",""), ad=g.get("addr","")); ex += 1
        if not cu and ncu(g.get("cuisine","")): cu = ncu(g["cuisine"]); cs = "o"; osmcu += 1
        if g.get("website"): o["w"] = g["website"]
    elif mm["lat"] is not None:
        o.update(la=round(mm["lat"],5), lo=round(mm["lon"],5), ex=0); ap += 1
    else:
        o.update(la=None, lo=None, ex=0); nogeo += 1
    o["cu"] = cu; o["cs"] = cs
    rest.append(o)
rest.sort(key=lambda o:(-o["k"], o["n"]))
today = datetime.date.today()
gstat = dict(total=len(rest), exact=ex, approx=ap, none=nogeo, osm_cuisine=osmcu,
             pending=sum(1 for e in ents.values() if e["k"] not in cache))
data = dict(asof=today.isoformat(), asof_h=today.strftime("%B %-d, %Y"), metros=metros, fams=fams, lists=lists, rest=rest, g=gstat)
js = json.dumps(data, ensure_ascii=False, separators=(",",":")).replace("</", "<\\/")
tpl = open(f"{H}/template.html", encoding="utf-8").read()
out = tpl.replace("/*__DATA__*/null", js)
open(f"{H}/us_best_restaurants.html", "w", encoding="utf-8").write(out)
print('strict-rejected:', len(rejected)); print('\n'.join(rejected[:40])); gstat['rejected']=len(rejected)
print(gstat, "bytes", len(out.encode()))
