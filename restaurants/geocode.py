#!/usr/bin/env python3
"""Resumable Nominatim geocoder for us_best_restaurants.csv.
Cache: geocode_cache.jsonl (one JSON per line, key = restaurant|metro). Re-run to resume.
1 request/sec, identifying User-Agent. Results validated: inside metro radius, OSM class is a
food/venue type, and result name must resemble the restaurant name. Otherwise status='miss'
(the HTML falls back to the metro/city centroid and flags it approximate)."""
import csv, json, time, sys, os, re, unicodedata, math, urllib.request, urllib.parse
from difflib import SequenceMatcher
UA = "RestaurantsConsolidated/1.0 (personal restaurant-list research)"
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "geocode_cache.jsonl")
METROS = {  # lat, lon, radius_km
 "New York":(40.73,-73.99,60),"Los Angeles":(34.05,-118.3,65),"San Francisco Bay Area":(37.75,-122.3,100),
 "Chicago":(41.88,-87.7,60),"Washington DC":(38.9,-77.1,55),"Miami":(26.0,-80.2,75),"New Orleans":(29.95,-90.07,40),
 "Houston":(29.76,-95.37,65),"Dallas–Fort Worth":(32.85,-97.0,75),"Austin":(30.27,-97.74,55),
 "Philadelphia":(39.95,-75.17,55),"Boston":(42.36,-71.06,55),"Seattle":(47.6,-122.33,65),"Portland, OR":(45.52,-122.67,55),
 "Atlanta":(33.77,-84.39,55),"Nashville":(36.16,-86.78,55),"Denver":(39.74,-104.99,55),"San Diego":(32.9,-117.1,55),
 "Las Vegas":(36.15,-115.17,40),"Charleston":(32.8,-79.95,40),"Minneapolis–St. Paul":(44.96,-93.2,55),
 "Phoenix":(33.5,-112.0,65),"Detroit":(42.35,-83.05,55),"Kansas City":(39.08,-94.58,55),"Charlotte":(35.22,-80.84,50),
 "Salt Lake City":(40.76,-111.89,70),"St. Louis":(38.63,-90.2,50)}
OK_CLASS = {"amenity","shop","tourism","craft","leisure","building","office","historic","man_made"}
BAD_TYPES = {"bus_stop","parking","school","place_of_worship","bank","atm"}
def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii","ignore").decode().lower()
    s = re.sub(r"&"," and ",s); s = re.sub(r"[^a-z0-9 ]"," ",s)
    return " ".join(w for w in s.split() if w not in {"the","restaurant","and","at","of"})
def name_ok(q, cand):
    a, b = norm(q), norm(cand)
    if not a or not b: return 0
    if a == b: return 1.0
    ra = SequenceMatcher(None, a, b).ratio()
    ta, tb = set(a.split()), set(b.split())
    if ta <= tb or tb <= ta:
        if max(len(w) for w in (ta & tb) or {""}) >= 4: ra = max(ra, 0.85)
    return ra
def hav(a,b,c,d):
    R=6371; p=math.pi/180
    x=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return 2*R*math.asin(math.sqrt(x))
_last=[0]
def get(params):
    wait = 1.1-(time.time()-_last[0])
    if wait>0: time.sleep(wait)
    url="https://nominatim.openstreetmap.org/search?"+urllib.parse.urlencode(params)
    for att in range(4):
        try:
            _last[0]=time.time()
            req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept-Language":"en"})
            with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)
        except Exception as e:
            print("retry",att,e,file=sys.stderr); time.sleep(5*(att+1))
    return None
def pick(cands, name, clat, clon, rad):
    best=None
    for c in cands or []:
        lat,lon=float(c["lat"]),float(c["lon"])
        if hav(clat,clon,lat,lon)>rad: continue
        if (c.get("category") or c.get("class")) not in OK_CLASS or c.get("type") in BAD_TYPES: continue
        sc=name_ok(name, c.get("name") or c.get("display_name","").split(",")[0])
        if sc>=0.75 and (not best or sc>best[0]): best=(sc,c,lat,lon)
    return best
def addr(c):
    a=c.get("address",{}); hn=a.get("house_number",""); rd=a.get("road","")
    return (hn+" "+rd).strip()
def geocode_restaurant(name, metro, state, clat, clon, rad):
    d=rad/111.0; dl=d/max(math.cos(math.radians(clat)),0.3)
    vb=f"{clon-dl},{clat+d},{clon+dl},{clat-d}"
    base=dict(format="jsonv2",limit=10,addressdetails=1,extratags=1,countrycodes="us")
    r1=get(dict(base,q=name,viewbox=vb,bounded=1))
    b=pick(r1,name,clat,clon,rad)
    if not b:
        r2=get(dict(base,q=f"{name}, {metro.split('–')[0].split(',')[0]}, {state}"))
        b=pick(r2,name,clat,clon,rad)
    if r1 is None: return None
    if b:
        sc,c,lat,lon=b
        return dict(status="ok",lat=lat,lon=lon,osm=f'{c["osm_type"]}/{c["osm_id"]}',osm_name=c.get("name"),
                    kind=c.get("type"),cuisine=(c.get("extratags") or {}).get("cuisine",""),website=(c.get("extratags") or {}).get("website") or (c.get("extratags") or {}).get("contact:website",""),addr=addr(c),score=round(sc,2))
    return dict(status="miss")
def geocode_place(city, state):
    r=get(dict(format="jsonv2",limit=1,countrycodes="us",q=f"{city}, {state}"))
    if r: return dict(status="ok",lat=float(r[0]["lat"]),lon=float(r[0]["lon"]),osm=f'{r[0]["osm_type"]}/{r[0]["osm_id"]}')
    return dict(status="miss")
CORE_PLACES={"New York":"New York, NY","Los Angeles":"Los Angeles, CA","San Francisco Bay Area":"San Francisco, CA",
 "Chicago":"Chicago, IL","Washington DC":"Washington, DC","Miami":"Miami, FL","New Orleans":"New Orleans, LA","Houston":"Houston, TX",
 "Dallas–Fort Worth":"Dallas, TX","Austin":"Austin, TX","Philadelphia":"Philadelphia, PA","Boston":"Boston, MA","Seattle":"Seattle, WA",
 "Portland, OR":"Portland, OR","Atlanta":"Atlanta, GA","Nashville":"Nashville, TN","Denver":"Denver, CO","San Diego":"San Diego, CA",
 "Las Vegas":"Las Vegas, NV","Charleston":"Charleston, SC","Minneapolis–St. Paul":"Minneapolis, MN","Phoenix":"Phoenix, AZ",
 "Detroit":"Detroit, MI","Kansas City":"Kansas City, MO","Charlotte":"Charlotte, NC","Salt Lake City":"Salt Lake City, UT","St. Louis":"St. Louis, MO"}
def load():
    c={}
    if os.path.exists(CACHE):
        for l in open(CACHE):
            try: j=json.loads(l); c[j["key"]]=j
            except: pass
    return c
def main():
    rows=list(csv.DictReader(open(os.path.join(HERE,"us_best_restaurants.csv"))))
    ents={}
    for r in rows:
        k=r["restaurant"]+"|"+r["metro"]
        e=ents.setdefault(k,dict(key=k,name=r["restaurant"],metro=r["metro"],state=r["state"],city=r["city"],n=int(r["list_count"])))
    cache=load(); out=open(CACHE,"a")
    def save(j): cache[j["key"]]=j; out.write(json.dumps(j,ensure_ascii=False)+"\n"); out.flush()
    # 1) centroid places for non-core metros
    for m in sorted({e["metro"] for e in ents.values()}-set(METROS)):
        k="PLACE|"+m
        if k in cache: continue
        e=next(x for x in ents.values() if x["metro"]==m)
        res=geocode_place(m,e["state"])
        if res is None: continue
        save(dict(key=k,**res)); print("place",m,res["status"],flush=True)
    for m,q in CORE_PLACES.items():   # city-centre points used as the approximate-location fallback
        k="PLACE|"+m
        if k in cache: continue
        city,st=q.rsplit(", ",1); res=geocode_place(city,st)
        if res is None: continue
        save(dict(key=k,**res)); print("core place",m,res["status"],flush=True)
    # 2) restaurants: 2+ lists first, then the rest, core metros first
    todo=sorted((e for e in ents.values() if e["key"] not in cache and e["metro"] in METROS),key=lambda e:(-(e["n"]>=2),-e["n"],e["key"]))
    todo+= [e for e in ents.values() if e["key"] not in cache and e["metro"] not in METROS]
    print("todo",len(todo),flush=True); t0=time.time(); ok=0
    for i,e in enumerate(todo):
        if e["metro"] in METROS: clat,clon,rad=METROS[e["metro"]]
        else:
            p=cache.get("PLACE|"+e["metro"])
            if not p or p["status"]!="ok": save(dict(key=e["key"],status="miss",why="no city centroid")); continue
            clat,clon,rad=p["lat"],p["lon"],35
        res=geocode_restaurant(e["name"],e["metro"],e["state"],clat,clon,rad)
        if res is None: continue
        save(dict(key=e["key"],**res)); ok+= res["status"]=="ok"
        if i%25==0: print(i,len(todo),"ok",ok,f"{time.time()-t0:.0f}s",flush=True)
if __name__=="__main__": main()
