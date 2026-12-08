import json,re,unicodedata,csv,html
from collections import defaultdict,Counter
CL=json.load(open('cl.json'))
rows=[]
def add(restaurant,city,state,metro,lst,family,edition,dist,rank='',cuisine='',url='',via=''):
    restaurant=html.unescape(restaurant).strip()
    rows.append(dict(restaurant=restaurant,city=city,state=state,metro=metro,list=lst,family=family,edition=str(edition),distinction=dist,rank=str(rank),cuisine=cuisine,source_url=url,via=via))
# ---------- city/metro dictionaries
METRO={
'New York':['New York','Manhattan','Brooklyn','Queens','Bronx','Staten Island','Long Island City','Astoria','Flushing','Jackson Heights','Elmhurst','Williamsburg','NYC','New York City'],
'Los Angeles':['Los Angeles','Santa Monica','Beverly Hills','West Hollywood','Pasadena','Culver City','Glendale','Long Beach','Venice','Burbank','San Gabriel','Alhambra','Monterey Park','Rosemead','Arcadia','Studio City','Hollywood','Koreatown','Inglewood','Torrance','Gardena','El Monte','Malibu','Sherman Oaks','Encino','Van Nuys','North Hollywood','Silver Lake','Echo Park','Highland Park','West Adams','Anaheim','Costa Mesa','Irvine','Newport Beach','Garden Grove','Westminster','Santa Ana','Fullerton','Laguna Beach','Downey','Whittier','Lynwood','Bell Gardens','Hawthorne','Lakewood','Cerritos','Artesia','Huntington Park','South Pasadena','Altadena','Montebello','Temple City','San Pedro','Marina del Rey','Manhattan Beach','Hermosa Beach','Redondo Beach','El Segundo','Playa Vista','Tarzana','Reseda','Northridge','Panorama City','Pacoima','Sun Valley','Sylmar','Tustin','Rowland Heights','San Juan Capistrano','Monrovia','Pomona','Buena Park','Orange','Huntington Beach','Laguna Niguel','Dana Point','Mission Viejo','Lake Forest','Yorba Linda','Placentia','Brea','La Habra','Diamond Bar','Walnut','Hacienda Heights','City of Industry','West Covina','Covina','Claremont','Upland','Ontario','Rancho Cucamonga','Chino','Riverside','Sierra Madre','La Cañada Flintridge','Calabasas','Agoura Hills','Thousand Oaks','Westlake Village','Topanga','Signal Hill','Seal Beach'],
'San Francisco Bay Area':['San Francisco','Oakland','Berkeley','Emeryville','Alameda','Palo Alto','Menlo Park','Atherton','Woodside','San Mateo','Redwood City','Burlingame','Millbrae','San Jose','Los Gatos','Saratoga','Mountain View','Sunnyvale','Cupertino','Santa Clara','Fremont','Mill Valley','Sausalito','San Anselmo','Larkspur','San Rafael','Napa','Yountville','St. Helena','Calistoga','Rutherford','Healdsburg','Geyserville','Sonoma','Santa Rosa','Petaluma','Sebastopol','Glen Ellen','Kenwood','Forestville','Guerneville','Daly City','South San Francisco','Richmond','El Cerrito','Albany','Walnut Creek','Lafayette','Orinda','Danville','Pleasanton','Livermore','Half Moon Bay','Pacifica','Hayward','San Leandro','Milpitas','Campbell','Los Altos','Fairfax','Novato','Tiburon','Point Reyes Station','Healdsburg','Windsor','Cotati','Rohnert Park','Bodega Bay','Occidental','Boonville'],
'Chicago':['Chicago','Evanston','Oak Park','Skokie','Franklin Park','Cicero','Berwyn','Highland Park IL','Glenview','Wilmette','Naperville','Forest Park','Niles'],
'Washington DC':['Washington','Washington, DC','DC','Washington DC','Washington D.C.','Arlington','Alexandria','Falls Church','Bethesda','Silver Spring','Rockville','Hyattsville','Riverdale Park','Takoma Park','Chevy Chase','Annandale','Fairfax','Vienna','McLean','Tysons','Herndon','Reston','Chantilly','Wheaton','Gaithersburg','College Park','Mount Rainier','Leesburg','Great Falls','North Bethesda','Potomac','Annapolis','Washington, D.C.','Columbia','Ashburn','Springfield','Centreville','Merrifield','Kensington','Brentwood','Bladensburg','Laurel','Sterling'],
'Miami':['Miami','Miami Beach','North Miami','North Miami Beach','Coral Gables','Surfside','Bal Harbour','Key Biscayne','Coconut Grove','Little Havana','Doral','Hialeah','Fort Lauderdale','Hollywood FL','Aventura','Sunny Isles Beach','South Miami','Wynwood','Little River','Homestead','Kendall','Bay Harbor Islands','Sweetwater','Westchester FL','Wilton Manors','Pompano Beach'],
'New Orleans':['New Orleans','Metairie','Gretna','Kenner','Algiers','Harahan','Arabi','Chalmette'],
'Houston':['Houston','West University Place','Bellaire','Sugar Land','Katy','Pasadena TX','Spring','The Woodlands','Pearland','Stafford','Humble','Cypress'],
'Dallas–Fort Worth':['Dallas','Fort Worth','Plano','Richardson','Irving','Arlington TX','Garland','Carrollton','Addison','Frisco','Denton','Grapevine','McKinney','Farmers Branch','Lewisville','Mesquite','Southlake','Coppell','Euless','Haltom City','Bedford','Highland Park TX','University Park'],
'Austin':['Austin','Round Rock','Dripping Springs','Pflugerville','Cedar Park','Lockhart','Bastrop','Manor','Buda','Kyle','Leander','Georgetown'],
'Philadelphia':['Philadelphia','Philly','Collingswood','Ardmore','Bala Cynwyd','Conshohocken','Cherry Hill','Media','Haddonfield','Narberth','Jenkintown','Wayne','West Chester','Glenside','Elkins Park','Upper Darby','Havertown','Bryn Mawr','Phoenixville','King of Prussia','Kennett Square'],
'Boston':['Boston','Cambridge','Somerville','Brookline','Newton','Watertown','Quincy','Medford','Malden','Arlington MA','Dorchester','Jamaica Plain','Allston','Brighton','Chelsea','Everett','Charlestown','East Boston','Roxbury','South Boston','Lexington','Belmont','Waltham','Needham','Dedham','Salem','Lynn','Revere','Winchester','Wellesley','Natick'],
'Seattle':['Seattle','Bellevue','Kirkland','Redmond','Tacoma','Renton','Edmonds','Shoreline','Burien','Tukwila','Lynnwood','Issaquah','Bothell','Kent','Federal Way','Mercer Island','Bainbridge Island','Woodinville'],
'Portland, OR':['Portland, OR','Beaverton','Hillsboro','Lake Oswego','Milwaukie','Tigard','Vancouver, WA','Gresham','Oregon City','Tualatin','Happy Valley'],
'Atlanta':['Atlanta','Decatur','Duluth','Doraville','Chamblee','Marietta','Smyrna','Sandy Springs','Avondale Estates','Alpharetta','Roswell','East Point','College Park GA','Tucker','Norcross','Kennesaw','Lawrenceville GA','Buford','Johns Creek','Peachtree Corners','Brookhaven','Dunwoody','Suwanee','Hapeville','Clarkston'],
'Nashville':['Nashville','Franklin','East Nashville','Brentwood TN','Murfreesboro','Hendersonville','Germantown'],
'Denver':['Denver','Boulder','Aurora','Lakewood CO','Englewood','Golden','Littleton','Arvada','Westminster CO','Edgewater','Wheat Ridge','Louisville CO','Lafayette CO','Longmont','Centennial','Greenwood Village','Lone Tree','Broomfield'],
'San Diego':['San Diego','La Jolla','Carlsbad','Encinitas','Del Mar','Escondido','Coronado','Chula Vista','Oceanside','Solana Beach','Rancho Santa Fe','National City','El Cajon','Leucadia','Cardiff','Vista','San Marcos','Poway','La Mesa','Lemon Grove','Imperial Beach','Spring Valley','Santee'],
'Las Vegas':['Las Vegas','Henderson','Paradise','North Las Vegas','Summerlin','Spring Valley NV','Enterprise','Boulder City'],
'Charleston':['Charleston','Mount Pleasant','Folly Beach','North Charleston','Sullivan\'s Island','Johns Island','James Island','Isle of Palms','Summerville','Kiawah Island','West Ashley','Daniel Island'],
'Minneapolis–St. Paul':['Minneapolis','St. Paul','Saint Paul','Edina','Bloomington','Richfield','St. Louis Park','Golden Valley','Minnetonka','Wayzata','Excelsior','Hopkins','Roseville','Stillwater','Burnsville','Eagan','Maplewood MN','Columbia Heights','Northeast','Robbinsdale','West St. Paul','South St. Paul','Mendota Heights','Apple Valley'],
'Phoenix':['Phoenix','Scottsdale','Tempe','Mesa','Chandler','Gilbert','Glendale AZ','Peoria AZ','Paradise Valley','Cave Creek','Queen Creek','Litchfield Park','Goodyear','Fountain Hills','Carefree','Avondale','Surprise','Ahwatukee','Laveen'],
'Detroit':['Detroit','Hamtramck','Ferndale','Royal Oak','Dearborn','Ann Arbor','Birmingham MI','Grosse Pointe','Grosse Pointe Park','Troy','Southfield','Berkley','Madison Heights','Warren','Sterling Heights','Clawson','Pleasant Ridge','Plymouth','Northville','Novi','Farmington Hills','Bloomfield Hills','Wyandotte','Ypsilanti','Pontiac','Rochester','Highland Park MI'],
'Kansas City':['Kansas City','Kansas City, MO','Kansas City, KS','Overland Park','Lenexa','Olathe','Leawood','Mission','North Kansas City','Lee\'s Summit','Shawnee','Prairie Village','Merriam','Westwood','Independence','Liberty','Roeland Park','Fairway'],
'Charlotte':['Charlotte','Matthews','Davidson','Huntersville','Cornelius','Belmont','Fort Mill','Mint Hill','Pineville','Concord','Gastonia','Rock Hill'],
'Salt Lake City':['Salt Lake City','Park City','Sandy','Murray','Millcreek','West Valley City','South Salt Lake','Holladay','Ogden','Provo','Draper','Midvale','Cottonwood Heights'],
'St. Louis':['St. Louis','Saint Louis','Webster Groves','Clayton','Maplewood','Kirkwood','University City','Brentwood MO','Richmond Heights','Chesterfield','Creve Coeur','Ballwin','Florissant','Ladue','Belleville','Edwardsville','Ferguson','Fenton','Affton','Rock Hill MO','Shrewsbury','Valley Park','Manchester','Town and Country'],
}
C2M={}
for m,cs in METRO.items():
    for c in cs: C2M.setdefault(c.lower(),m)
STATE_OF_METRO={'New York':'NY','Los Angeles':'CA','San Francisco Bay Area':'CA','Chicago':'IL','Washington DC':'DC','Miami':'FL','New Orleans':'LA','Houston':'TX','Dallas–Fort Worth':'TX','Austin':'TX','Philadelphia':'PA','Boston':'MA','Seattle':'WA','Portland, OR':'OR','Atlanta':'GA','Nashville':'TN','Denver':'CO','San Diego':'CA','Las Vegas':'NV','Charleston':'SC','Minneapolis–St. Paul':'MN','Phoenix':'AZ','Detroit':'MI','Kansas City':'MO','Charlotte':'NC','Salt Lake City':'UT','St. Louis':'MO'}
SUB_STATE={'oklahoma city':'OK','grand junction':'CO','chattanooga':'TN','noank':'CT','san antonio':'TX','knoxville':'TN','staunton':'VA','jackson':'MS','traverse city':'MI','deer isle':'ME','rockland':'ME','cincinnati':'OH','eugene':'OR','santa fe':'NM','montecito':'CA','arlington':'VA','alexandria':'VA','falls church':'VA','annandale':'VA','fairfax':'VA','vienna':'VA','mclean':'VA','tysons':'VA','herndon':'VA','reston':'VA','chantilly':'VA','leesburg':'VA','great falls':'VA','north bethesda':'MD','potomac':'MD','annapolis':'MD','baltimore':'MD','ashburn':'VA','springfield':'VA','centreville':'VA','merrifield':'VA','sterling':'VA','bethesda':'MD','silver spring':'MD','rockville':'MD','hyattsville':'MD','riverdale park':'MD','takoma park':'MD','chevy chase':'MD','wheaton':'MD','gaithersburg':'MD','college park':'MD','mount rainier':'MD','columbia':'MD','kensington':'MD','brentwood':'MD','bladensburg':'MD','laurel':'MD','collingswood':'NJ','cherry hill':'NJ','haddonfield':'NJ','kansas city, ks':'KS','overland park':'KS','lenexa':'KS','olathe':'KS','leawood':'KS','mission':'KS','shawnee':'KS','prairie village':'KS','merriam':'KS','westwood':'KS','roeland park':'KS','fairway':'KS','vancouver, wa':'WA','fort mill':'SC','rock hill':'SC','belleville':'IL','edwardsville':'IL'}
ST_ABBR={'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY','District of Columbia':'DC'}
ABBRS=set(ST_ABBR.values())
def place(city,state='',default_metro='',force=False):
    """return city,state,metro"""
    c=city.strip().rstrip('.')
    if force and default_metro:
        cc=re.sub(r'\s*[\(\[].*?[\)\]]','',c).strip(); key=cc.lower()
        if not state or state not in ABBRS: state=(SUB_STATE.get(key) if C2M.get(key)==default_metro else None) or STATE_OF_METRO[default_metro]
        if cc in('Washington','Washington, DC','DC') and default_metro=='Washington DC': cc='Washington'
        return cc,state,default_metro
    c=re.sub(r'\s*\(.*?\)','',c); c=re.sub(r'\s*\[.*?\]','',c).strip()
    key=c.lower()
    if state and state in ABBRS and key+' '+state.lower() in C2M: m=C2M[key+' '+state.lower()]
    else: m=C2M.get(key)
    if m and state and STATE_OF_METRO[m]!=state and SUB_STATE.get(key)!=state and not (m=='Washington DC' and state in('MD','VA')) and not (m=='Kansas City' and state=='KS') and not (m=='Philadelphia' and state=='NJ'):
        m=None  # same-name city elsewhere (e.g., Portland ME, Columbia SC)
    if c=='Portland' and state=='OR': m='Portland, OR'
    if not m and default_metro: m=default_metro
    if not state:
        state=SUB_STATE.get(key) or (STATE_OF_METRO.get(m,'') if m else '')
    if c in('Washington','Washington, DC','DC','Washington DC','Washington D.C.','Washington, D.C.') and (state in('DC','') ): c='Washington'; state='DC'; m='Washington DC'
    return c,state,(m or c)
# ---------- 1. Eater + Infatuation
for r in json.load(open('ei_rows.json')):
    metro={'New York':'New York','Washington':'Washington DC','San Francisco':'San Francisco Bay Area','Dallas':'Dallas–Fort Worth','Portland':'Portland, OR','Minneapolis':'Minneapolis–St. Paul'}.get(r['city'],r['city'])
    fam='Eater 38 / Essential map' if 'eater' in r['url'] else 'The Infatuation – Best Restaurants'
    lab={'Washington':'DC','Minneapolis':'Twin Cities'}.get(r['city'],r['city'])
    elab={'Charleston':'Eater Charleston essential map','Las Vegas':'Eater Las Vegas 38 + Off-Strip 18'}.get(lab,'Eater %s 38'%lab)
    lst=elab if 'eater' in r['url'] else 'The Infatuation %s best restaurants'%lab
    # derive actual city from Eater address
    city=r['city']; st=r['state']
    a=r.get('address','')
    m=re.search(r',\s*([^,]+),\s*([A-Za-z .]+?)\s+\d{5}',a)
    if m:
        cc=m.group(1).strip(); ss=ST_ABBR.get(m.group(2).strip(),m.group(2).strip())
        if len(ss)==2: city,st=cc,ss
    city,st,_=place(city,st,metro,True)
    add(r['restaurant'],city,st,metro,lst,fam,r['edition'],r['distinction'],r['rank'],r['cuisine'],r['url'])
# ---------- 2. Michelin stars (Wikipedia mirror of guide)
STATE_PAGE={'California':'CA','New_York_City':'NY','Chicago':'IL','Washington,_D.C.':'DC','Florida':'FL','Texas':'TX','Colorado':'CO'}
for o in json.load(open('mich_rows.json')):
    page=o['src'].split('restaurants_in_')[-1]
    parts=[p.strip() for p in re.split(r'\s+[–-]\s+',o['location'])]
    st=STATE_PAGE.get(page,'')
    if page in('the_American_South','the_American_Southwest'):
        st=ST_ABBR.get(parts[0],''); city=parts[1] if len(parts)>1 else parts[0]
    elif page=='northeastern_cities_of_the_United_States':
        city=parts[0]; st={'Boston':'MA','Philadelphia':'PA'}.get(city,'')
    else:
        city=parts[0]
        if city in('DC',): city='Washington'
        if city in('Manhattan','Brooklyn','Queens','Bronx','Staten Island') : pass
    if city=='Westchester': st='NY'
    if city=='Virginia': city,st='Washington','VA'
    city,st,metro=place(city,st)
    guide={'California':'California','New_York_City':'New York','Chicago':'Chicago','Washington,_D.C.':'Washington DC','Florida':'Florida','Texas':'Texas','Colorado':'Colorado','the_American_South':'American South','the_American_Southwest':'American Southwest','northeastern_cities_of_the_United_States':'Northeast Cities'}[page]
    add(o['restaurant'],city,st,metro,'Michelin Guide %s'%guide,'Michelin Guide',o['edition'],'%d Michelin star%s'%(o['stars'],'s' if o['stars']>1 else ''),'' ,o['cuisine'],o['src'],'Wikipedia (mirrors official MICHELIN Guide selection)')
# ---------- 3. Bib Gourmand
bib=json.load(open('bib_rows.json'))
mx={}
for o in bib:
    s=o['section'].split(' / ')[0]; mx[s]=max(mx.get(s,''),o['edition'])
for o in bib:
    s=o['section'].split(' / ')[0]
    if o['edition']!=mx[s]: continue
    st=ST_ABBR.get(s,'DC' if 'Washington' in s else '')
    loc=re.split(r'\s+[–-]\s+',o['location'])[0]
    city,st2,metro=place(loc,st)
    add(o['restaurant'],city,st2,metro,'Michelin Guide Bib Gourmand (%s)'%s,'Michelin Guide',o['edition'],'Bib Gourmand','',o['cuisine'],'https://en.wikipedia.org/wiki/List_of_Michelin_Bib_Gourmand_restaurants_in_the_United_States','Wikipedia (mirrors official MICHELIN Guide selection)')
# ---------- 4. Critic List aggregated lists (each links to original)
CLCFG={
'nyt-nyc-100':('NYT 100 Best Restaurants in NYC','NYT 100 Best NYC','New York','NY'),
'nyt-best-us':('NYT The Restaurant List (national 50)','NYT Restaurant List (national)','',''),
'nyt-austin':('NYT 25 Best in Austin','NYT 25 Best (city)','Austin','TX'),
'nyt-boston':('NYT 25 Best in Boston','NYT 25 Best (city)','Boston','MA'),
'nyt-chicago':('NYT 25 Best in Chicago','NYT 25 Best (city)','Chicago','IL'),
'nyt-dc':('NYT 25 Best in Washington DC','NYT 25 Best (city)','Washington DC','DC'),
'nyt-la-25':('NYT 25 Best in Los Angeles','NYT 25 Best (city)','Los Angeles','CA'),
'nyt-miami':('NYT 25 Best in Miami','NYT 25 Best (city)','Miami','FL'),
'nyt-nashville':('NYT 25 Best in Nashville','NYT 25 Best (city)','Nashville','TN'),
'nyt-new-orleans':('NYT 25 Best in New Orleans','NYT 25 Best (city)','New Orleans','LA'),
'nyt-philadelphia':('NYT 25 Best in Philadelphia','NYT 25 Best (city)','Philadelphia','PA'),
'nyt-portland':('NYT 25 Best in Portland, OR','NYT 25 Best (city)','Portland, OR','OR'),
'nyt-seattle':('NYT 25 Best in Seattle','NYT 25 Best (city)','Seattle','WA'),
'nyt-sf':('NYT 25 Best in San Francisco','NYT 25 Best (city)','San Francisco Bay Area','CA'),
'lat-101':('LA Times 101 Best Restaurants','City critic/magazine list','Los Angeles','CA'),
'sfc-top-100':('SF Chronicle Top 100','City critic/magazine list','San Francisco Bay Area','CA'),
'dc-best':('Washingtonian 100 Very Best','City critic/magazine list','Washington DC','DC'),
'chicago-best':('Chicago Magazine 50 Best','City critic/magazine list','Chicago','IL'),
'dallas-best':('D Magazine 50 Best','City critic/magazine list','Dallas–Fort Worth','TX'),
'philadelphia-best':('Philadelphia Magazine 50 Best','City critic/magazine list','Philadelphia','PA'),
'boston-best':('Boston Magazine Top 50','City critic/magazine list','Boston','MA'),
'houston-best':('Houston Chronicle Top 100','City critic/magazine list','Houston','TX'),
'seattle-best':('Seattle Met 50 Best','City critic/magazine list','Seattle','WA'),
'portland-best':('Portland Monthly Best Restaurants','City critic/magazine list','Portland, OR','OR'),
'atlanta-best':('Atlanta Magazine Best Restaurants','City critic/magazine list','Atlanta','GA'),
'miami-best':('Miami New Times Top 50','City critic/magazine list','Miami','FL'),
'phoenix-best':('Phoenix New Times Top 50','City critic/magazine list','Phoenix','AZ'),
'minneapolis-best':('Mpls.St.Paul Magazine 50 Best','City critic/magazine list','Minneapolis–St. Paul','MN'),
'kansas-city-best':('Kansas City Magazine 30 Best','City critic/magazine list','Kansas City','MO'),
'san-diego-best':('San Diego Magazine Best Restaurants','City critic/magazine list','San Diego','CA'),
'las-vegas-best':('Las Vegas Review-Journal Top 100','City critic/magazine list','Las Vegas','NV'),
'new-orleans-best':('NOLA.com / Times-Picayune 30 Best','City critic/magazine list','New Orleans','LA'),
'detroit-best':('Detroit Free Press Top 10 New Restaurants','City critic/magazine list','Detroit','MI'),
'salt-lake-city-best':('Salt Lake Magazine Dining Awards','City critic/magazine list','Salt Lake City','UT'),
'st-louis-best':('Sauce Magazine Sauce 75','City critic/magazine list','St. Louis','MO'),
'texas-monthly-best-new':('Texas Monthly Best New Restaurants','Texas Monthly Best New','',''),
'bon-appetit-best-new-2026':('Bon Appétit Best New Restaurants','Bon Appétit Best New','',''),
'eater-charlotte-18':('Eater Charlotte 18','Eater 38 / Essential map','Charlotte','NC'),
}
TXCITIES={'Fort Worth','Houston','Austin','Dallas','San Antonio','El Paso','Paris','Marfa','Waco','Lockhart','Fredericksburg'}
def parse_item(t):
    name,_,loc=t.rpartition(' — ')
    parts=[p.strip() for p in loc.split(',')]
    st=''
    if parts and parts[-1] in ABBRS: st=parts.pop()
    city=parts[-1] if parts else ''
    if city=='Washington' and st=='DC': pass
    return name.strip(),city,st
for slug,(lst,fam,dm,ds) in CLCFG.items():
    L=CL[slug]
    yr=L['year'] or re.search(r'20\d\d',L['title']).group(0) if re.search(r'20\d\d',L['title']) or L['year'] else ''
    for it in L['items']:
        name,city,st=parse_item(it)
        if slug=='texas-monthly-best-new': st=st or 'TX'
        if not st and ds: st=(SUB_STATE.get(city.lower()) if C2M.get(city.lower())==dm else None) or ds
        c,s,m=place(city,st,dm,bool(dm))
        add(name,c,s,m,lst,fam,yr,'Listed' if fam!='NYT Restaurant List (national)' else 'One of 50 (unranked)','', '',L['orig'] or 'https://thecriticlist.com/lists/'+slug,'The Critic List (thecriticlist.com/lists/%s)'%slug)
# ---------- 5. NYT Restaurant List 2026 — partial, from press coverage
NYT26=[('Bar Panisse','Berkeley','CA','https://www.chilichili.net/399953/nyt-declares-berkeleys-bar-panisse-and-sfs-restaurant-naides-among-best-in-us/'),('Restaurant Naides','San Francisco','CA','https://www.chilichili.net/399953/nyt-declares-berkeleys-bar-panisse-and-sfs-restaurant-naides-among-best-in-us/'),('Mesa Agrícola','Escondido','CA','https://www.chilichili.net/399953/nyt-declares-berkeleys-bar-panisse-and-sfs-restaurant-naides-among-best-in-us/'),('Komal','Los Angeles','CA','https://www.chilichili.net/399953/nyt-declares-berkeleys-bar-panisse-and-sfs-restaurant-naides-among-best-in-us/'),('Jacaranda','Los Angeles','CA','https://www.chilichili.net/399953/nyt-declares-berkeleys-bar-panisse-and-sfs-restaurant-naides-among-best-in-us/'),('Yerord Mas','Glendale','CA','https://www.chilichili.net/399953/nyt-declares-berkeleys-bar-panisse-and-sfs-restaurant-naides-among-best-in-us/'),('Paprika','Austin','TX','https://austin.culturemap.com/news/restaurants-bars/nyt-favorite-restaurants-2026-paprika/'),('Elemi Taqueria','El Paso','TX','https://austin.culturemap.com/news/restaurants-bars/nyt-favorite-restaurants-2026-paprika/'),('Little Bird','Fairhope','AL','https://thebamabuzz.com/2-alabama-restaurants-named-to-new-york-times-restaurant-list-2026/'),('Perennial','Montgomery','AL','https://thebamabuzz.com/2-alabama-restaurants-named-to-new-york-times-restaurant-list-2026/'),('Titusz','Pittsburgh','PA','https://triblive.com/lifestyles/food-drink/lawrenceville-restaurant-titusz-selected-to-new-york-times-the-restaurant-list-2026/'),('Passage','Whidbey Island (Langley)','WA','https://pacificnorthwestcrossing.com/two-washington-restaurants-named-among-best-in-america-per-new-york-times/'),('Hama Hama Oyster Saloon','Hood Canal','WA','https://pacificnorthwestcrossing.com/two-washington-restaurants-named-among-best-in-america-per-new-york-times/'),("Durant's",'Phoenix','AZ','https://fnbpedia.gr/en/%f0%9f%87%ba%f0%9f%87%b8-americas-50-must-visit-restaurants-for-2026-the-new-york-times-reveals-where-everyone-wants-to-eat/'),('Creepies','Chicago','IL','https://fnbpedia.gr/en/%f0%9f%87%ba%f0%9f%87%b8-americas-50-must-visit-restaurants-for-2026-the-new-york-times-reveals-where-everyone-wants-to-eat/'),('Bistrot Ha','New York','NY','https://fnbpedia.gr/en/%f0%9f%87%ba%f0%9f%87%b8-americas-50-must-visit-restaurants-for-2026-the-new-york-times-reveals-where-everyone-wants-to-eat/'),('Meju','Queens','NY','https://fnbpedia.gr/en/%f0%9f%87%ba%f0%9f%87%b8-americas-50-must-visit-restaurants-for-2026-the-new-york-times-reveals-where-everyone-wants-to-eat/'),('Yamada','New York','NY','https://fnbpedia.gr/en/%f0%9f%87%ba%f0%9f%87%b8-americas-50-must-visit-restaurants-for-2026-the-new-york-times-reveals-where-everyone-wants-to-eat/'),('Zoli','Brooklyn','NY','https://fnbpedia.gr/en/%f0%9f%87%ba%f0%9f%87%b8-americas-50-must-visit-restaurants-for-2026-the-new-york-times-reveals-where-everyone-wants-to-eat/')]
for n,c,s,u in NYT26:
    c2,s2,m=place(c,s); add(n,c2,s2,m,'NYT The Restaurant List (national 50)','NYT Restaurant List (national)','2026','One of 50 (unranked)','', '',u,'Press coverage (nytimes.com blocks fetches); 19 of 50 confirmed')
# ---------- 6. Esquire 2026 (direct)
from bs4 import BeautifulSoup
hs=[h.get_text(' ',strip=True) for h in BeautifulSoup(open('raw/esq26.html').read(),'html.parser').find_all('h2')]
hs=hs[:hs.index('The All-Stars Behind the Restaurants')]
for i in range(0,len(hs),2):
    n,loc=hs[i],hs[i+1]
    p=[x.strip() for x in loc.split(',')]
    city=p[0]; st=ST_ABBR.get(p[1],'') if len(p)>1 else ''
    if city=='Washington' and len(p)>1 and 'D.C' in p[1]: st='DC'
    if not st: st={'New York':'NY','Los Angeles':'CA','Las Vegas':'NV','Austin':'TX','Chicago':'IL','Philadelphia':'PA','Brooklyn':'NY','Nashville':'TN','Denver':'CO','San Francisco':'CA','Raleigh':'NC','New Orleans':'LA'}.get(city,'')
    c,s,m=place(city,st)
    add(n,c,s,m,'Esquire Best New Restaurants in America','Esquire Best New','2026','One of 43','', '','https://www.esquire.com/food-drink/restaurants/a74442704/best-new-restaurants-america-2026/')
# ---------- 7. James Beard 2026 winners (direct, jamesbeard.org)
JB=[('Outstanding Chef (Michael Tusk)','Quince','San Francisco','CA'),('Outstanding Restaurant','Kalaya','Philadelphia','PA'),('Emerging Chef (Adrian Torres)','Maximo','West University Place','TX'),('Best New Restaurant','Lei','New York','NY'),('Outstanding Pastry Chef or Baker (Susan Bae)','Moon Rabbit','Washington','DC'),('Outstanding Hospitality','Providence','Los Angeles','CA'),('Outstanding Wine and Other Beverages Program','Kato','Los Angeles','CA'),('Best Chef: California (Dave Beran)','Seline','Santa Monica','CA'),('Best Chef: Great Lakes (Jacob Potashnick)','Feld','Chicago','IL'),('Best Chef: Mid-Atlantic (Jesse Ito)','Royal Sushi & Izakaya','Philadelphia','PA'),('Best Chef: Midwest (Loryn Nalic)','Balkan Treat Box','Webster Groves','MO'),('Best Chef: Mountain (Penelope Wong)','Yuan Wonton','Denver','CO'),('Best Chef: New York State (Hooni Kim)','Meju','Queens','NY'),('Best Chef: Northeast (Evan Hennessey)','Stages','Dover','NH'),('Best Chef: Northwest and Pacific (Ryan Roadhouse)','Nodoguro','Portland, OR','OR'),('Best Chef: South (Serigne Mbaye)','Dakar NOLA','New Orleans','LA'),('Best Chef: Southeast (Taylor Montgomery)','Montgomery Sky Farm','Leicester','NC'),('Best Chef: Southwest (Sarah Thompson)','Casa Playa','Las Vegas','NV'),('Best Chef: Texas (Evelyn Garcia & Henry Lu)','JŪN','Houston','TX')]
for d,n,c,s in JB:
    c2,s2,m=place(c,s); 
    if c=='Portland, OR': c2='Portland'
    add(n,c2,s2,m,'James Beard Awards – Restaurant & Chef winners','James Beard Awards','2026','JBF winner: '+d,'','','https://www.jamesbeard.org/stories/james-beard-award-winners-2026')
# ---------- 8. World's 50 Best 2026 / North America's 50 Best 2026
for n,r,c,s in [('Atomix',11,'New York','NY'),('SingleThread',93,'Healdsburg','CA')]:
    c2,s2,m=place(c,s); add(n,c2,s2,m,"World's 50 Best Restaurants (1–100)","World's 50 Best",'2026','#%d in the world'%r,r,'','https://www.theworlds50best.com/list/1-50')
NAC={'Chicago':'IL','New Orleans':'LA','Washington DC':'DC','New York':'NY','Philadelphia':'PA','Healdsburg':'CA','Charleston':'SC','San Francisco':'CA','Los Angeles':'CA','Atlanta':'GA','San Diego':'CA','Minneapolis':'MN'}
for r,n,c in json.load(open('na50.json')):
    if c not in NAC: continue
    c2,s2,m=place(c,NAC[c])
    add(n,c2,s2,m,"North America's 50 Best Restaurants","North America's 50 Best",'2026','#%d in North America'%r,r,'','https://www.theworlds50best.com/stories/News/north-americas-50-best-restaurants-2026-1-50-list.html')
c2,s2,m=place('Brooklyn','NY'); add('Aska',c2,s2,m,"North America's 50 Best Restaurants","North America's 50 Best",'2026','Listed (rank not captured)','','','https://thecriticlist.com/lists/na-50-best','The Critic List')
json.dump(rows,open('all_rows.json','w'),ensure_ascii=False)
print(len(rows))
print(Counter(r['family'] for r in rows))
