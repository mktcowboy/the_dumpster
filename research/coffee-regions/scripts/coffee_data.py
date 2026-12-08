# -*- coding: utf-8 -*-
"""Coffee regions dataset: sources, countries, regions.  Plain Python so it can be reviewed and diffed.

Geometry specs
  N('Huila', 'Cauca')            Natural Earth 10m admin-1 units of the region's country
  G('ETH_ADM2', ['Gedio'])       geoBoundaries unit(s)
  I(3110, 3111)                  IBGE mesorregiao codes (Brazil)
  P(lon, lat)                    point (no usable public boundary)
  A()                            the whole country
  X(N('Hawaii'), (lon0, lat0, lon1, lat1), ...)   a unit clipped to boxes (for areas with no admin boundary of their own)
Growing zones: every outline is clipped to the region's altitude band (alt, or zalt when alt is unknown or not a range;
the country range when neither is set) using elevation tiles; see zones.py. noclip=True keeps the plain admin outline.
Region fields: alt (typical growing altitude), flavor, var / proc / harvest (override country value), note.
A region without `alt` shows the country-wide range and is labelled so in the panel.
`chk` on a country = 'v' if region figures were checked against the named sources in this build, else 'c' (compiled).
"""

SOURCES = {
 'usda':  ('USDA FAS, Coffee: World Markets and Trade (July 2026)', 'https://apps.fas.usda.gov/psdonline/circulars/coffee.pdf'),
 'fao':   ('FAOSTAT green coffee production 2023 (via Wikipedia list)', 'https://en.wikipedia.org/wiki/List_of_countries_by_coffee_production'),
 'wcr':   ('World Coffee Research, Arabica Coffee Varieties catalog', 'https://varieties.worldcoffeeresearch.org'),
 'ico':   ('International Coffee Organization, country coffee profiles', 'https://ico.org'),
 'ico_ke':('ICO country coffee profile: Kenya', 'https://ico.org/documents/cy2018-19/icc-124-7e-profile-kenya.pdf'),
 'kcd':   ('Kenya Coffee Directorate / AFA, Coffee Year Book', 'https://www.afa.go.ke'),
 'cenicafe': ('Cenicafé (FNC research centre), harvest distribution and agrometeorological bulletin', 'https://publicaciones.cenicafe.org'),
 'fnc':   ('Federación Nacional de Cafeteros de Colombia', 'https://federaciondecafeteros.org'),
 'anacafe':('Anacafé, Guatemalan Coffees regional profiles', 'https://www.anacafe.org'),
 'icafe': ('ICAFE (Costa Rica), regiones cafetaleras', 'http://www.icafe.cr/nuestro-cafe/regiones-cafetaleras/'),
 'conacafe':('CONACAFÉ / IHCAFE, las seis regiones cafetaleras de Honduras', 'https://conacafehn.com/regiones-cafetaleras/'),
 'cib':   ('Jamaica Coffee Industry Board; Jamaican Blue Mountain Coffee (Wikipedia)', 'https://en.wikipedia.org/wiki/Jamaican_Blue_Mountain_Coffee'),
 'mapa':  ('Brazil MAPA, Brazilian coffees with geographical indication', 'https://www.gov.br/agricultura/pt-br/assuntos/sustentabilidade/indicacao-geografica/arquivos-publicacoes-ig/brazilian-coffees-with-geographical-indication'),
 'conab': ('CONAB (Brazil), Acompanhamento da safra brasileira de café', 'https://www.conab.gov.br'),
 'ecta':  ('Ethiopia Coffee and Tea Authority; Ethiopian coffee origin references', 'https://reveries.coffee/grounds/origins/ethiopia'),
 'cbi':   ('Coffee Board of India', 'https://coffeeboard.gov.in'),
 'hoff':  ('J. Hoffmann, The World Atlas of Coffee (2nd ed., 2018)', 'https://www.google.com/search?q=World+Atlas+of+Coffee+Hoffmann'),
 'idn':   ('Indonesia origin guides (World Coffee Guide; Sucafina)', 'https://sucafina.com/apac/origins/indonesia'),
 'wiki':  ('Wikipedia, "Coffee production in …" country articles', 'https://en.wikipedia.org/wiki/Coffee_production'),
 'hdoa':  ('Hawaii Dept. of Agriculture; Hawaii coffee labeling law (HRS 486K-6)', 'https://hdoa.hawaii.gov'),
 'icoan': ('ICO Coffee Development Report; national coffee boards (NCA Uganda, TCB Tanzania, NAEB Rwanda, OCIBU Burundi)', 'https://ico.org'),
}
SRC_GEO = [
 ('Natural Earth, admin-0 and admin-1 boundaries (public domain)', 'https://www.naturalearthdata.com'),
 ('geoBoundaries (Ethiopia, Kenya, Tanzania, Costa Rica, India, Indonesia, Timor-Leste, Nepal): ODbL / CC BY / CC0 per country, attribution to the named national sources', 'https://www.geoboundaries.org'),
 ('IBGE, malhas de mesorregiões (Brazil)', 'https://servicodados.ibge.gov.br/api/docs/malhas'),
 ('Satellite imagery: Esri World Imagery. Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community. Streamed from Esri\'s public tile service; licensed under the Esri Master License Agreement', 'https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9'),
 ('Place names and roads overlay (optional layer): Esri, HERE, Garmin, OpenStreetMap contributors, and the GIS user community', 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer'),
 ('Elevation tiles for the altitude layer and 3D terrain: Mapterhorn (built from Copernicus GLO-30 and other open elevation datasets)', 'https://mapterhorn.com/attribution'),
 ('Map engine: MapLibre GL JS 5 (BSD-3-Clause), embedded in the page', 'https://maplibre.org'),
]

# FAOSTAT 2023 green coffee, tonnes
FAO = {'Brazil':3405267,'Vietnam':1956782,'Indonesia':760192,'Colombia':680858,'Ethiopia':559400,'Honduras':384361,'Uganda':384000,
 'Peru':369551,'India':332848,'Central African Republic':316108,'Guatemala':225327,'Guinea':200000,'Mexico':194916,'Laos':177662,
 'Nicaragua':143337,'China':108000,'Ivory Coast':91327,'Costa Rica':78822,'Tanzania':62917,'DR Congo':62217,'Venezuela':56381,
 'Madagascar':49344,'Kenya':48700,'Papua New Guinea':45371,'El Salvador':32326,'Yemen':30291,'Philippines':30023,'Rwanda':27104,
 'Cambodia':24266,'Bolivia':23579,'Dominican Republic':23446,'Togo':22895,'Angola':20071,'Thailand':16575,'Panama':12760,'Malawi':11000}
# USDA PSD, thousand 60-kg bags: (2025/26 estimate, 2026/27 forecast)
USDA = {'Brazil':(63000,71900),'Vietnam':(31700,32500),'Colombia':(12500,13400),'Ethiopia':(11560,12100),'Indonesia':(12370,11380),
 'Uganda':(7095,7160),'India':(6430,6140),'Honduras':(5530,6030),'Peru':(4764,4780),'Mexico':(4080,4135),'Guatemala':(3155,3260),
 'Nicaragua':(2560,2440),'China':(1900,1900),'Tanzania':(1450,1600),'Malaysia':(1500,1500),'Ivory Coast':(1300,1300),'Costa Rica':(1160,1200),
 'Kenya':(850,950),'Thailand':(900,900),'Papua New Guinea':(800,800),'El Salvador':(586,542),'Laos':(475,500),'Venezuela':(500,500),
 'Philippines':(450,475),'Ecuador':(350,350)}

def N(*names): return ('ne', list(names))
def G(layer, names): return ('gb', layer, list(names))
def I(*codes): return ('ibge', list(codes))
def P(lon, lat): return ('pt', lon, lat)
def A(): return ('a',)                                     # the whole country (Natural Earth admin-0)
def X(base, *boxes): return ('x', base, list(boxes))       # base spec clipped to one or more (lon0, lat0, lon1, lat1) boxes

COUNTRIES = {}
REGIONS = []
def C(name, iso, sp, var, proc, harvest, alt, blurb, src, chk='c', ne=None, cont=''):
    COUNTRIES[name] = dict(name=name, iso=iso, sp=sp, var=var, proc=proc, harvest=harvest, alt=alt, blurb=blurb, src=src, chk=chk, ne=ne or name, cont=cont)
def R(country, name, geom, alt=None, flavor=None, **kw):
    REGIONS.append(dict(country=country, name=name, geom=geom, alt=alt, flavor=flavor, **kw))

# ======================================================================= AFRICA
C('Ethiopia','ETH','A','Ethiopian heirloom landraces (thousands of local types) and JARC selections such as 74110 and 74112',
  'Washed and natural (sun-dried on raised beds); honey and anaerobic lots in specialty','Oct–Jan (to Feb in Harrar)','1,400–2,300 m',
  'The birthplace of Coffea arabica. Most coffee is smallholder garden or semi-forest coffee. Yirgacheffe, Sidamo (Sidama) and Harrar are trademarked origin names.',
  ['usda','fao','ecta','wiki'],'v',cont='Africa')
R('Ethiopia','Yirgacheffe (Gedeo)',G('ETH_ADM2',['Gedio']),'1,750–2,200 m','Floral (jasmine, bergamot), lemon and stone fruit, tea-like body when washed; berry when natural',proc='Washed (the classic profile) and natural',note='Gedeo zone (Yirgacheffe, Kochere, Gedeb and Wenago districts).')
R('Ethiopia','Sidama',G('ETH_ADM2',['Sidama']),'1,500–2,200 m','Citrus and berry fruit with floral top notes; naturals lean blueberry and strawberry',note='Became its own regional state in 2020; the boundary shown is the older Sidama zone.')
R('Ethiopia','Guji',G('ETH_ADM2',['Guji']),'1,800–2,300 m','Peach, apricot, jasmine; clean washed lots, fruit-forward naturals',note='Hambela, Uraga, Shakiso and Odo Shakiso districts; mostly smallholders near the southern forests.')
R('Ethiopia','Harrar',G('ETH_ADM2',['East Harerge','West Harerge']),'1,500–2,100 m','Dry-processed: blueberry, winey, spice; known as Longberry, Shortberry and Mocha grades',proc='Natural (dry-processed), the traditional method',harvest='Oct–Feb',note='East and West Hararghe zones. Among the oldest coffee-growing areas in Ethiopia.')
R('Ethiopia','Jimma & Limu',G('ETH_ADM2',['Jimma']),'1,400–2,100 m','Jimma: heavier body, earthy and spicy. Limu (washed): balanced, sweet spice, mild citrus',note='Jimma zone, including Limu Kosa. Jimma is the largest volume origin by zone.')
R('Ethiopia','Kaffa (Keffa)',X(A(),(35.75,6.95,36.7,7.75)),'1,400–2,100 m','Forest coffee: sweet, fruity, spicy; native arabica in the Bonga montane forest',note='The Kaffa zone has no usable published boundary, so the outline is an area around Bonga clipped to the altitude band. Kaffa is the historical home of wild arabica and the origin of the word coffee in popular accounts.')
R('Ethiopia','Bench Maji & Sheka (Tepi)',G('ETH_ADM2',['Bench Maji','Sheka']),'1,200–2,000 m','Rich, fruity and spicy-floral with medium body',harvest='Dec–Jan',note='Includes Tepi and the Sheka forest (a UNESCO biosphere reserve).')
R('Ethiopia','Nekemte & Wellega',G('ETH_ADM2',['East Wellega','West Wellega','Kelem Wellega']),'1,500–2,400 m','Winey, fruity, spice; mostly sold as Lekempti / Nekemte',note='Western Oromia, Wellega zones.')
R('Ethiopia','Illubabor (Yayu)',G('ETH_ADM2',['Ilubabor']),None,'Wild forest coffee: sweet, floral, winey',note='Includes the Yayu coffee forest biosphere reserve. No widely cited altitude range found.')

C('Kenya','KEN','A','SL28, SL34 (Scott Labs selections); Ruiru 11 and Batian (disease-resistant); K7',
  'Fully washed, double-fermented, soaked, dried on raised beds; graded AA, AB, PB by bean size','Main crop Sep–Dec; fly crop May–Jul','1,400–2,200 m',
  'Arabica only. Coffee is sold through weekly auction in Nairobi. The high-yielding Ruiru 11 and Batian are replacing the older SL28/SL34 on some farms.',
  ['usda','ico_ke','kcd'],'v',cont='Africa')
R('Kenya','Nyeri',G('KEN_ADM1',['Nyeri']),'1,500–2,000 m','Blackcurrant, grapefruit, juicy and savory acidity; red volcanic soils on the Aberdare and Mount Kenya slopes')
R('Kenya','Kirinyaga',G('KEN_ADM1',['Kirinyaga']),'1,400–1,900 m','Blackcurrant, citrus, brown sugar; cooperative factories on the southern Mount Kenya slopes')
R('Kenya','Murang\'a',G('KEN_ADM1',["Murang'a"]),'1,300–1,800 m','Berry and citrus with winey acidity; Aberdare foothills')
R('Kenya','Kiambu (Thika, Ruiru)',G('KEN_ADM1',['Kiambu']),'1,400–1,800 m','Balanced, fruit and caramel; home of the research station at Ruiru and many large estates')
R('Kenya','Embu',G('KEN_ADM1',['Embu']),'1,300–1,800 m','Rich body, berry and citrus; south-eastern Mount Kenya')
R('Kenya','Meru & Tharaka',G('KEN_ADM1',['Meru','Tharaka']),'1,300–1,800 m','Sweet, fruity, medium body; northern and eastern Mount Kenya')
R('Kenya','Kisii & Nyamira',G('KEN_ADM1',['Kisii','Nyamira']),'1,500–1,900 m','Milder, sweet, fruit; Nyanza highlands')
R('Kenya','Mount Elgon (Bungoma, Trans Nzoia)',G('KEN_ADM1',['Bungoma','Trans Nzoia','Kakamega']),'1,500–2,100 m','Softer acidity, floral and fruit; western Kenya')
R('Kenya','Machakos & Taita Hills',G('KEN_ADM1',['Machakos','Taita Taveta']),'1,300–1,800 m','Drier-climate coffees; small producers')

C('Tanzania','TZA','AR','Arabica: Bourbon, Kent, Typica, N39, KP423, Ruiru 11; robusta: Nganda (Kagera)',
  'Washed arabica; natural robusta','Arabica Jul–Dec; Kagera robusta Nov–Feb','1,000–2,000 m',
  'Arabica from the northern and southern highlands, robusta in Kagera on Lake Victoria. Most farms are smallholder, sold via cooperatives and auctions in Moshi.',
  ['usda','fao','icoan','wiki'],cont='Africa',ne='United Republic of Tanzania')
R('Tanzania','Kilimanjaro',G('TZA_ADM1',['Kilimanjaro']),'1,100–1,800 m','Clean, bright, blackcurrant and citrus; Moshi is the coffee auction town')
R('Tanzania','Arusha (Mount Meru)',G('TZA_ADM1',['Arusha']),'1,200–1,800 m','Sweet, balanced, citrus and cocoa; includes Oldeani near Ngorongoro')
R('Tanzania','Mbeya & Songwe (Mbozi)',G('TZA_ADM1',['Mbeya','Songwe']),'1,400–2,000 m','Mbozi: fruity, sweet and well balanced; southern highlands arabica')
R('Tanzania','Ruvuma (Mbinga)',G('TZA_ADM1',['Ruvuma']),'1,200–1,800 m','Sweet, mild and fruity; Mbinga district')
R('Tanzania','Kagera (Bukoba)',G('TZA_ADM1',['Kagera']),'1,100–1,500 m','Robusta (Nganda): earthy, nutty; some Bukoba arabica',sp='R',var='Nganda (local robusta), improved clonal selections',proc='Natural (dry-cherry)',harvest='Nov–Feb')

C('Uganda','UGA','AR','Robusta: Nganda and clonal selections; arabica: Bugisu Local, SL14, SL28, KP423',
  'Robusta natural (dry-cherry, "drugar"); arabica washed (Bugisu) or natural (Drugar)','Robusta main Oct–Feb, fly crop Apr–Jul; Mt Elgon arabica Oct–Mar','1,000–2,300 m',
  'Africa\'s largest robusta producer and, after Ethiopia, its second-largest coffee producer. Robusta is the lowland and Lake Victoria crop; arabica grows on Mount Elgon, the Rwenzori and in the south-west and West Nile.',
  ['usda','fao','icoan'],cont='Africa')
R('Uganda','Mount Elgon (Bugisu)',N('Mbale','Sironko','Bududa','Manafwa','Bulambuli','Kapchorwa','Bukwa'),'1,300–2,300 m','Bugisu AA: winey, sweet, juicy acidity, full body',sp='A',proc='Washed',note='Districts on the Ugandan slope of Mount Elgon.')
R('Uganda','Rwenzori',N('Kasese','Bundibugyo','Kabarole'),'1,200–2,000 m','Sweet, mild; small arabica volumes',sp='A',note='Districts on the Rwenzori Mountains; arabica at altitude and robusta below.')
R('Uganda','Kigezi (Kisoro, Kabale)',N('Kisoro','Kabale','Kanungu','Rukungiri'),'1,500–2,300 m','Mild, sweet, floral; small-scale arabica near the Rwanda border',sp='A')
R('Uganda','West Nile',N('Zombo','Nebbi','Arua','Maracha'),'1,300–1,800 m','Okoro/Zombo highland arabica: sweet and mild; robusta in the lowlands',sp='AR')
R('Uganda','Lake Victoria crescent (Greater Masaka)',N('Rakai','Kalangala','Mayuge','Namayingo','Buvuma'),'1,000–1,300 m','Robusta: earthy, nutty, dark chocolate; the traditional robusta belt',sp='R',note='Only some districts of the belt are shaded here; robusta is also grown across Masaka, Mukono, Mpigi and Mityana.')
R('Uganda','Western robusta (Hoima, Bundibugyo)',N('Hoima','Buliisa','Ntoroko'),'1,000–1,300 m','Robusta, smaller volumes',sp='R')

C('Rwanda','RWA','A','Red Bourbon (the large majority), Mibirizi, Jackson, Typica',
  'Fully washed at washing stations; naturals increasing','Mar–Jun','1,500–2,000 m',
  'A small, high, entirely arabica origin. Washing stations and cooperatives aggregate cherries from several hundred thousand smallholders.',
  ['fao','icoan','wcr'],cont='Africa')
R('Rwanda','Western (Lake Kivu)',N('Western'),'1,500–2,000 m','Sweet, floral, citrus, tea-like; lighter body (Nyamasheke, Rusizi, Karongi)')
R('Rwanda','Southern (Huye, Nyamagabe)',N('Southern'),'1,700–2,000 m','Red fruit, plum, caramel; around Huye and Maraba')
R('Rwanda','Northern (Gakenke, Rulindo)',N('Northern'),'1,500–2,000 m','Bright, floral, red fruit; volcanic soils near Musanze')
R('Rwanda','Eastern (Kayonza, Rwamagana)',N('Eastern'),'1,400–1,800 m','Mild, sweet, round; lower and warmer')

C('Burundi','BDI','A','Red Bourbon (dominant), Jackson, Mibirizi','Fully washed at washing stations','Mar–Jul','1,500–2,000 m',
  'Small arabica origin. Coffee is the main export; washing-station lots vary widely in quality.',['fao','icoan','wcr'],cont='Africa')
R('Burundi','Kayanza & Ngozi',N('Kayanza','Ngozi'),'1,700–2,000 m','Sweet, citrus and red fruit; Burundi\'s main specialty-coffee highlands')
R('Burundi','Kirundo & Muyinga',N('Kirundo','Muyinga'),None,'Sweet and mild; north-east')
R('Burundi','Kibira (Cibitoke, Bubanza)',N('Cibitoke','Bubanza'),None,'Mild, balanced; Kibira forest edge')
R('Burundi','Central plateau (Gitega, Karuzi, Mwaro)',N('Gitega','Karuzi','Mwaro','Muramvya'),None,'Round and sweet; central plateau')

C('DR Congo','COD','AR','Arabica: Bourbon, Typica; robusta: local selections','Washed arabica (Kivu); natural robusta','Kivu Apr–Aug; robusta Jun–Sep','1,400–2,000 m (arabica)',
  'Arabica around Lake Kivu and the Rwenzori; robusta in the central basin.',['fao','icoan'],cont='Africa',ne='Democratic Republic of the Congo')
R('DR Congo','North Kivu',N('Nord-Kivu'),'1,400–2,000 m','Sweet, fruity, mild; Lubero, Rutshuru, Masisi',sp='A')
R('DR Congo','South Kivu',N('Sud-Kivu'),'1,400–2,000 m','Floral, citrus; Kalehe, Idjwi Island, Mwenga',sp='A')
R('DR Congo','Orientale (Ituri, Tshopo)',N('Orientale'),None,'Robusta, earthy and nutty; some arabica on Mount Hoyo',sp='R')

C('Cameroon','CMR','AR','Arabica: Java (Bourbon types), Jamaican Blue Mountain; robusta: Kouilou',
  'Washed arabica; natural robusta','Arabica Nov–Feb; robusta Dec–Mar','1,000–1,800 m (arabica)',
  'Arabica in the western highlands, robusta in the humid south and east.',['usda','icoan'],cont='Africa')
R('Cameroon','Western highlands (Ouest, Nord-Ouest)',N('Ouest','Nord-Ouest'),'1,200–1,800 m','Arabica: sweet, medium body, mild acidity',sp='A')
R('Cameroon','Robusta belt (Littoral, Sud-Ouest, Centre, Est)',N('Littoral','Sud-Ouest','Centre','Est','Sud'),None,'Robusta, earthy and bitter',sp='R')

C('Ivory Coast','CIV','R','Robusta (local Kouillou and selected clones)','Natural (dry-cherry)','Oct–Mar','100–600 m',
  'Robusta from forest-edge smallholders; cocoa and coffee overlap. One of Africa\'s larger robusta producers.',['usda','fao'],cont='Africa',ne='Ivory Coast')
R('Ivory Coast','West and centre-west',N('Dix-Huit Montagnes','Bafing','Haut-Sassandra','Fromager','Cavally','Bas-Sassandra'),None,'Robusta, neutral and bitter')
R('Ivory Coast','East and south-east',N('Lagunes','Agnéby','Sud-Comoé','Comoe','Zanzan','Sud-Bandama'),None,'Robusta, neutral and bitter')

C('Madagascar','MDG','AR','Robusta (Kouillou, Robusta types); small arabica (Bourbon, Typica)','Natural; some washed arabica','May–Aug (robusta); Jun–Sep (arabica)','0–1,500 m',
  'Mostly robusta along the east coast; arabica on the central plateau.',['fao','icoan'],cont='Africa')
R('Madagascar','East coast robusta',N('Atsinanana','Analanjirofo','Vatovavy-Fitovinany','Atsimo-Atsinanana','Alaotra-Mangoro','Sava'),'0–800 m','Robusta, neutral to earthy',sp='R')
R('Madagascar','Central highlands arabica',N('Vakinankaratra','Itasy','Haute Matsiatra'),None,'Small arabica volumes, mild',sp='A')

C('Angola','AGO','AR','Robusta (Kouillou); small arabica (Bourbon, Catimor)','Natural','May–Aug','500–1,200 m',
  'Once among the world\'s largest producers before the civil war; now small, with rebuilding projects.',['fao'],cont='Africa')
R('Angola','Amboim (Cuanza Sul)',N('Cuanza Sul'),'700–1,200 m','Robusta, historic Amboim region',sp='R')
R('Angola','Uíge & Cuanza Norte',N('Uíge','Cuanza Norte'),None,'Robusta, smaller volumes',sp='R')

C('Togo','TGO','R','Robusta','Natural','Oct–Jan','500–1,000 m','Small robusta producer.',['fao'],cont='Africa')
R('Togo','Plateaux',N('Plateaux'),None,'Robusta from the Kloto hills',sp='R')

C('Malawi','MWI','A','Geisha (Mzuzu), Catimor, Nyika (a Catimor selection)','Washed','Apr–Aug','1,000–1,800 m','Small arabica producer in the north and south.',['fao'],cont='Africa')
R('Malawi','Misuku Hills (Chitipa)',N('Chitipa'),'1,500–1,800 m','Sweet, mild, fruity; the Misuku Hills in the north')
R('Malawi','Northern region (Mzuzu)',N('Mzimba','Rumphi','Nkhata Bay'),None,'Mild, clean; Mzuzu cooperative area')

C('Zambia','ZMB','A','Catimor','Washed','Apr–Aug','1,200–1,700 m','Small arabica sector in the northern highlands.',['wiki'],cont='Africa')
R('Zambia','Northern highlands (Kasama, Isoka)',N('Northern','Muchinga'),None,'Mild, clean; Mafinga Hills and Kateshi')

C('Zimbabwe','ZWE','A','Catimor','Washed','Apr–Aug','1,000–1,800 m','Small arabica producer in the eastern highlands.',['wiki'],cont='Africa')
R('Zimbabwe','Eastern Highlands (Chipinge, Chimanimani)',N('Manicaland'),None,'Mild, clean, balanced')

C('Central African Republic','CAF','R','Robusta','Natural','Oct–Mar','',
  'FAOSTAT lists a large figure that other sources do not; treat as low-confidence. Forest-zone robusta.',['fao'],cont='Africa')
R('Central African Republic','Forest zone (Lobaye, Mambéré-Kadéï)',N('Lobaye','Mambéré-Kadéï'),None,'Robusta, no cup data',sp='R',note='Production data are unreliable.')
C('Guinea','GIN','R','Robusta','Natural','Oct–Mar','',
  'FAOSTAT lists a large figure that USDA does not; treat as low-confidence. Forest-region robusta.',['fao'],cont='Africa')
R('Guinea','Forest Guinea',N('Nzérékoré','Macenta','Guéckédou','Yomou','Lola','Beyla'),None,'Robusta, no cup data',sp='R',note='Production data are unreliable.')

# ======================================================================= ARABIA
C('Yemen','YEM','A','Local landraces: Udaini, Dawairi, Tufahi (older Typica-related types, "Yemenia")',
  'Natural, dried in the cherry on rooftops and terraces; stone-hulled','Oct–Jan','1,000–2,500 m',
  'The first place coffee was cultivated as a crop and traded (the port of Mocha). Terraced mountain farms with little irrigation.',['fao','hoff'],cont='Arabia')
R('Yemen','Haraz (Al Mahwit)',N('Al Mahwit'),None,'Spice, dried fruit, chocolate; the classic Haraz/Bani Ismail coffees',note='Governorate shape shown; coffee is grown on the mountain terraces only.')
R('Yemen','Bani Matar (Sana\'a)',N("Sana'a"),None,'Dark fruit, wine-like, chocolate')
R('Yemen','Raymah',N('Raymah'),None,'Dried fruit, spice')
R('Yemen','Ibb',N('Ibb'),None,'Sweet, fruity, mild')
R('Yemen','Taiz (Mocha hinterland)',N('Ta`izz'),None,'Sweet, earthy; Mocha was the export port')
R('Yemen','Hajjah',N('Hajjah'),None,'Spice and dried fruit')
C('Saudi Arabia','SAU','A','Khawlani (local arabica landrace)','Natural','Oct–Jan','1,000–2,000 m','Small-scale terraced coffee in the Jazan highlands; very small output, not tracked by USDA.',['hoff'],cont='Arabia')
R('Saudi Arabia','Jazan highlands (Fifa, Khawlan)',N('Jizan'),'1,000–2,000 m','Spiced, dried fruit; Khawlani coffee',note='A handful of mountain districts of Jazan province; the outline is the province clipped to the altitude band.')

# ======================================================================= ASIA
C('India','IND','AR','Arabica: Kent, S.795, Chandragiri, Cauvery (Catimor), Sln.9; robusta: S.274, CxR',
  'Washed (plantation) and natural (cherry); Monsooned Malabar','Arabica Nov–Jan; robusta Dec–Feb','700–1,800 m',
  'Shade-grown on southern hills, mostly in Karnataka. Robusta is about three-quarters of output. Monsooned Malabar is exposed to monsoon winds to age the bean.',
  ['usda','fao','cbi'],cont='Asia')
R('India','Chikmagalur (Baba Budangiri)',G('IND_ADM2',['Chikmagalur']),'1,000–1,500 m','Mild, sweet, nutty; the cradle of Indian coffee (Baba Budan, 1600s)',sp='AR')
R('India','Kodagu (Coorg)',G('IND_ADM2',['Kodagu']),'700–1,500 m','Mellow, smooth robusta and arabica; the largest producing district',sp='AR')
R('India','Hassan',G('IND_ADM2',['Hassan']),'900–1,100 m','Mostly robusta; fuller body',sp='AR')
R('India','Wayanad',G('IND_ADM2',['Wayanad']),'700–1,200 m','Mostly robusta: earthy, bold',sp='R')
R('India','Nilgiris',G('IND_ADM2',['The Nilgiris']),'1,000–1,800 m','Mild, aromatic arabica',sp='A')
R('India','Shevaroys (Yercaud)',G('IND_ADM2',['Salem']),'1,200–1,500 m','Mild arabica on the Shevaroy Hills',sp='A')
R('India','Pulneys (Kodaikanal)',G('IND_ADM2',['Dindigul','Theni']),'1,000–1,700 m','Arabica; Pulney Hills',sp='A')
R('India','Araku (Andhra Pradesh)',G('IND_ADM2',['Visakhapatnam']),'900–1,100 m','Tribal-grown arabica, sweet and mellow',sp='A')
R('India','Koraput (Odisha)',G('IND_ADM2',['Koraput']),None,'Arabica, small volumes',sp='A')

C('Indonesia','IDN','AR','Arabica: Typica lineage, S795, Ateng/Catimor, USDA 762; robusta: BP 42, SA 203',
  'Wet-hulled (giling basah) in Sumatra, Sulawesi and Flores; washed in Java and Bali; natural for robusta','Arabica Apr–Oct (varies by island); robusta Apr–Aug','900–1,900 m',
  'Fourth-largest producer, with robusta in Sumatra\'s south and arabica on the northern highlands and islands. Wet-hulling gives the earthy, heavy profile of Sumatran coffees.',
  ['usda','fao','idn'],'v',cont='Asia')
R('Indonesia','Gayo (Aceh)',G('IDN_ADM2',['Aceh Tengah','Bener Meriah','Gayo Lues']),'1,200–1,700 m','Full body, herbal, spicy, dark chocolate, low acidity (Gayo has a geographical indication)',sp='A',proc='Wet-hulled',harvest='Oct–Jan; fly crop Mar–May')
R('Indonesia','Mandailing',G('IDN_ADM2',['Mandailing Natal','Tapanuli Selatan']),'1,000–1,600 m','Mandheling: full body, earthy, chocolate, low acidity',sp='A',proc='Wet-hulled',note='"Mandheling" is a trade name from the Mandailing people.')
R('Indonesia','Lintong (Humbang Hasundutan)',G('IDN_ADM2',['Humbang Hasundutan']),'1,000–1,600 m','Rich, syrupy, herbal; Lintong Nihuta',sp='A',proc='Wet-hulled')
R('Indonesia','Sidikalang (Dairi)',G('IDN_ADM2',['Dairi']),'1,000–1,600 m','Earthy and sweet, full body',sp='A',proc='Wet-hulled')
R('Indonesia','Lake Toba (Samosir, Tapanuli)',G('IDN_ADM2',['Samosir','Toba Samosir','Danau Toba','Tapanuli Utara','Tapanuli Tengah','Simalungun']),'1,000–1,600 m','Sumatra Toba, Sipirok: earthy, chocolate',sp='A',proc='Wet-hulled')
R('Indonesia','Karo',G('IDN_ADM2',['Karo']),'1,000–1,400 m','Mild, sweet; around Mount Sinabung',sp='A')
R('Indonesia','Kerinci (Jambi)',G('IDN_ADM2',['Kerinci']),'1,000–1,600 m','Clean, sweet, balanced',sp='AR')
R('Indonesia','Lampung',G('IDN_ADM2',['Lampung Barat','Tanggamus','Way Kanan','Lampung Utara']),'400–900 m','Robusta, the largest robusta area in Indonesia',sp='R',proc='Natural (dry-cherry), some washed',harvest='Apr–Aug')
R('Indonesia','South Sumatra (Semendo, Pagar Alam)',G('IDN_ADM2',['Muara Enim','Kota Pagar Alam','Empat Lawang','Lahat','Ogan Komering Ulu Selatan']),'600–1,200 m','Robusta, the Semendo highlands',sp='R',proc='Natural or semi-washed')
R('Indonesia','Bengkulu',G('IDN_ADM2',['Rejang Lebong','Kepahiang','Bengkulu Utara','Kaur','Lebong']),'500–1,200 m','Robusta and some arabica',sp='AR')
R('Indonesia','Ijen-Raung (East Java)',G('IDN_ADM2',['Bondowoso','Banyuwangi','Jember']),'900–1,600 m','Clean, balanced, citrus and cocoa; Java estates (Kayumas, Jampit)',sp='AR',proc='Washed',harvest='May–Sep')
R('Indonesia','Preanger (West Java)',G('IDN_ADM2',['Bandung','Bandung Barat','Garut','Sukabumi','Cianjur']),'1,000–1,800 m','Sweet, mild; the original Dutch plantation coffees',sp='A',proc='Washed')
R('Indonesia','Central Java (Temanggung)',G('IDN_ADM2',['Temanggung','Wonosobo']),None,'Robusta (Temanggung), some arabica',sp='AR')
R('Indonesia','Kintamani (Bali)',G('IDN_ADM2',['Bangli']),'1,000–1,600 m','Citrus, bright, clean; grown under tangerine trees (Subak Abian)',sp='A',proc='Washed (some natural)',harvest='May–Oct',note='Kintamani Bali Arabica has a geographical indication.')
R('Indonesia','Bajawa (Flores)',G('IDN_ADM2',['Ngada']),'1,200–1,800 m','Sweet, chocolatey, with a gentle fruity edge',sp='A',proc='Washed or wet-hulled',harvest='May–Sep')
R('Indonesia','Manggarai (Flores)',G('IDN_ADM2',['Manggarai','Manggarai Timur','Manggarai Barat']),None,'Mild, earthy',sp='AR')
R('Indonesia','Toraja (Sulawesi)',G('IDN_ADM2',['Tana Toraja','Toraja Utara']),'1,100–1,800 m','Deep, syrupy, spicy, hint of fruit; Kalosi to the south',sp='A',proc='Wet-hulled or washed',harvest='May–Oct')
R('Indonesia','Enrekang (Kalosi)',G('IDN_ADM2',['Enrekang']),None,'Kalosi: sweet, earthy',sp='A')
R('Indonesia','Wamena (Baliem Valley, Papua)',G('IDN_ADM2',['Jayawijaya','Tolikara','Lanny Jaya','Nduga']),'1,400–2,000 m','Clean, sweet, floral; smallholder, often organic',sp='A',harvest='May–Sep')

C('Vietnam','VNM','R','Robusta (local and TR4–TR9 clonal selections); arabica: Catimor, Typica, Bourbon',
  'Natural for most robusta; wet-processed and honey for "fine robusta" and arabica','Robusta Nov–Jan; arabica Dec–Mar','400–1,600 m',
  'Second-largest producer and the world\'s largest robusta grower. Most output comes from the Central Highlands. Boundaries are the pre-2025 provinces.',
  ['usda','fao','wiki'],cont='Asia')
R('Vietnam','Dak Lak (Buon Ma Thuot)',N('Đắk Lắk'),'400–800 m','Robusta: heavy body, earthy, nutty; the leading coffee province',sp='R')
R('Vietnam','Lam Dong (Da Lat, Bao Loc)',N('Lâm Đồng'),'800–1,600 m','Arabica (Cau Dat, 1,400–1,600 m): sweet, mild; robusta around Bao Loc',sp='AR')
R('Vietnam','Gia Lai',N('Gia Lai'),'500–800 m','Robusta',sp='R')
R('Vietnam','Dak Nong',N('Đắk Nông'),'600–800 m','Robusta',sp='R')
R('Vietnam','Kon Tum',N('Kon Tum'),None,'Robusta and some arabica',sp='AR')
R('Vietnam','Son La',N('Son La'),None,'Arabica (Catimor): mild, sweet; north-west',sp='A')
R('Vietnam','Dien Bien',N('Điện Biên'),None,'Arabica (Catimor); small',sp='A')
R('Vietnam','Quang Tri (Khe Sanh)',N('Quảng Trị'),None,'Arabica (Catimor); small',sp='A')

C('Laos','LAO','AR','Robusta; arabica: Typica, Catimor','Washed and natural','Dec–Mar','1,000–1,350 m',
  'Mostly robusta on the Bolaven Plateau; arabica in the north.',['usda','fao'],cont='Asia')
R('Laos','Bolaven Plateau',N('Champasak','Saravan','Xékong','Attapu'),'1,000–1,350 m','Robusta (mainly) and arabica; mild, chocolate',sp='AR')
R('Laos','Northern arabica',N('Xiangkhoang','Houaphan','Louangphrabang'),None,'Arabica, small volumes',sp='A')

C('Thailand','THA','AR','Robusta; arabica: Catimor, Typica, Caturra','Natural and washed','Nov–Mar','900–1,600 m (arabica)',
  'Robusta in the south, arabica in the northern hills.',['usda','fao'],cont='Asia')
R('Thailand','North (Chiang Rai, Chiang Mai)',N('Chiang Rai','Chiang Mai','Mae Hong Son','Nan'),'900–1,600 m','Arabica: mild, sweet, low acidity; Doi Chang, Doi Tung',sp='A')
R('Thailand','South (Chumphon, Ranong)',N('Chumphon','Ranong','Surat Thani'),None,'Robusta, earthy and bold',sp='R')

C('Myanmar','MMR','A','Catimor, Typica, Caturra','Washed and natural','Dec–Mar','1,000–1,400 m','Small but growing specialty arabica in the Shan hills.',['wiki'],cont='Asia')
R('Myanmar','Shan State (Ywangan, Pindaya)',N('Shan'),None,'Mild, fruity, sweet')
R('Myanmar','Pyin Oo Lwin (Mandalay)',X(N('Mandalay'),(96.15,21.8,96.8,22.3)),'1,000–1,300 m','Mild, sweet')

C('Philippines','PHL','AR','Arabica (Typica, Bourbon, Catimor); robusta; Liberica (Barako) and Excelsa','Natural and washed','Nov–Mar','500–1,800 m',
  'All four species are grown: arabica in the Cordillera, robusta in Mindanao, Barako (liberica) in Batangas and Cavite.',['usda','fao'],cont='Asia')
R('Philippines','Benguet & Cordillera',N('Benguet','Mountain Province','Ifugao','Kalinga'),'1,000–1,800 m','Arabica: sweet, mild, nutty (Benguet, Sagada, Kalinga)',sp='A')
R('Philippines','Sultan Kudarat & Mindanao',N('Sultan Kudarat','Bukidnon'),'500–1,000 m','Robusta, the main volume',sp='R')
R('Philippines','Batangas & Cavite (Barako)',N('Batangas','Cavite'),None,'Barako (liberica): bold, woody, fruity',sp='L',note='Lipa, Amadeo and Alfonso; Barako is the best-known Philippine liberica.')

C('Malaysia','MYS','L','Liberica (Johor, Sarawak), robusta, Excelsa','Natural','Jun–Oct','50–1,000 m','USDA lists Malaysia as a producer and large soluble exporter; local growing areas are small.',['usda'],cont='Asia')
R('Malaysia','Johor & Sarawak (Liberica)',N('Johor'),None,'Liberica: smoky, woody, floral',sp='L',note='The outline is Johor (Batu Pahat and the west-coast lowlands); Sarawak\'s liberica smallholdings are not drawn.',zalt='0–300 m')
R('Malaysia','Tenom (Sabah)',X(N('Sabah'),(115.75,4.8,116.2,5.4)),None,'Robusta and Liberica',sp='R',zalt='100–800 m')

C('Timor-Leste','TLS','A','Hybrid of Timor (HdT, a natural arabica × robusta cross) and Catimor derivatives','Washed and semi-washed','May–Sep','800–1,800 m',
  'Coffee is the main export crop. Home of the Hybrid of Timor, a natural arabica–robusta cross used in many breeding programs.',['wcr','wiki'],cont='Asia',ne='East Timor')
R('Timor-Leste','Ermera',G('TLS_ADM1',['Ermera']),None,'Sweet, earthy, mild')
R('Timor-Leste','Ainaro (Maubisse)',G('TLS_ADM1',['Ainaro']),None,'Sweet, mild')
R('Timor-Leste','Aileu',G('TLS_ADM1',['Aileu']),None,'Sweet, mild')

C('China','CHN','A','Catimor (the large majority), Typica, Bourbon','Washed, natural and honey','Nov–Mar','800–1,600 m',
  'Production is almost entirely in Yunnan. Hainan has a small robusta area.',['usda','fao'],cont='Asia')
R('China','Yunnan (Pu\'er, Baoshan, Lincang, Dehong)',N('Yunnan'),'800–1,600 m','Catimor: sweet, mild, nutty; an increasing specialty segment',note='Provincial shape shown; coffee is concentrated in Pu\'er, Baoshan, Lincang and Dehong.')
R('China','Hainan (Xinglong)',X(N('Hainan'),(109.95,18.55,110.4,18.95)),None,'Robusta, historic overseas-Chinese plantations',sp='R',zalt='0–400 m')

C('Nepal','NPL','A','Typica, Bourbon, Catimor','Washed and natural','Nov–Feb','800–1,600 m','A small, new specialty arabica sector in the mid-hills.',['wiki'],cont='Asia')
R('Nepal','Mid-hills (Gulmi, Arghakhanchi, Lalitpur)',G('NPL_ADM2',['Gulmi','Arghakhanchi','Palpa']),'800–1,600 m','Clean, sweet, mild')

C('Sri Lanka','LKA','A','Typica, Catimor','Washed','Nov–Feb','900–1,500 m','Coffee was the island\'s main crop before leaf rust in the 1870s; now a small producer.',['wiki'],cont='Asia')
R('Sri Lanka','Central highlands (Kandy, Matale)',N('Mahanuvara','Mātale'),None,'Small volumes')

C('Taiwan','TWN','A','Typica, Catimor','Washed','Nov–Mar','500–1,400 m','Small specialty producer in the central and southern mountains.',['wiki'],cont='Asia')
R('Taiwan','Alishan & Gukeng',N('Chiayi','Yunlin'),None,'Mild, sweet; small volumes',zalt='200–1,400 m')

C('Papua New Guinea','PNG','AR','Typica (Arusha), Blue Mountain, Bourbon, Mundo Novo','Wet-processed (washed); smallholder gardens','May–Sep','1,300–1,800 m',
  'Highlands arabica from smallholder "gardens" (the large majority of volume), plus a few estates.',['usda','fao'],cont='Asia')
R('Papua New Guinea','Western Highlands (Wahgi Valley)',N('Western Highlands'),'1,300–1,800 m','Fruity, bright, full body; Mount Hagen region')
R('Papua New Guinea','Eastern Highlands (Goroka, Kainantu)',N('Eastern Highlands'),'1,300–1,800 m','Sweet, balanced, medium body')
R('Papua New Guinea','Chimbu (Simbu)',N('Chimbu'),None,'Fruity, complex; smallholder')
R('Papua New Guinea','Enga & Southern Highlands',N('Enga','Southern Highlands'),None,'Mild; smallholder')
R('Papua New Guinea','Morobe (Wau, Menyamya)',N('Morobe'),None,'Mild; smallholder')

# ======================================================================= PACIFIC
C('United States','USA','A','Kona Typica (dominant), Geisha, Caturra, Catuaí','Washed, natural and honey','Aug–Jan','150–900 m',
  'Hawaii is the only major US coffee origin; California has a handful of small farms. Output is small but high priced.',['usda','hdoa'],cont='Pacific',ne='United States of America')
R('United States','Kona (Hawaii Island)',X(N('Hawaii'),(-156.1,19.15,-155.75,19.9)),'240–760 m','Smooth, sweet, medium body, low acidity, nutty and brown sugar',note='The Kona Coffee Belt on Hualalai and Mauna Loa slopes. Under Hawaii law a "Kona blend" needs at least 10% Kona coffee.')
R('United States','Ka\'u (Hawaii Island)',X(N('Hawaii'),(-155.8,18.95,-155.35,19.3)),None,'Sweet, fruity, balanced',zalt='450–750 m')
R('United States','Puna & Hamakua (Hawaii Island)',X(N('Hawaii'),(-155.6,19.85,-155.1,20.15),(-155.15,19.35,-154.8,19.7)),None,'Mild, low acidity',zalt='100–600 m')
R('United States','Maui',X(N('Hawaii'),(-156.75,20.75,-156.25,21.05)),None,'Mild; small farms',zalt='50–1,100 m')
R('United States','Kauai',X(N('Hawaii'),(-159.62,21.86,-159.45,21.96)),None,'Mild; includes a large estate at Kalaheo',zalt='0–250 m')
R('Australia','Atherton Tablelands (Queensland)',X(N('Queensland'),(145.25,-17.65,145.75,-16.9)),'600–1,000 m','Mild, clean; small volumes',note='A few farms also in northern New South Wales (not drawn).')
COUNTRIES['Australia'] = dict(name='Australia',iso='AUS',sp='A',var='Typica, Catuai, Bourbon',proc='Washed and natural',harvest='Mar–Jul',alt='600–1,000 m',blurb='Very small, mostly mechanized arabica in tropical Queensland and northern New South Wales.',src=['wiki'],chk='c',ne='Australia',cont='Pacific')

# ======================================================================= CARIBBEAN
C('Jamaica','JAM','A','Typica (Blue Mountain lineage)','Washed, packed in wooden barrels (Blue Mountain)','Aug–Mar','460–1,700 m',
  'Jamaica Blue Mountain is a legally defined origin; Jamaica High Mountain and Supreme are grown below it. Output is small and priced at a premium.',['usda','cib'],'v',cont='Caribbean')
R('Jamaica','Blue Mountain',N('Saint Andrew','Saint Thomas','Portland','Saint Mary'),'910–1,700 m','Mild, sweet, very clean, low bitterness, bright but gentle acidity',note='Parish shapes are shown; the legal Blue Mountain zone is only the upper slopes within them (about 3,000–5,500 ft).')
R('Jamaica','High Mountain / Prime',X(A(),(-77.9,17.95,-76.6,18.4)),'460–910 m','Mild, balanced',note='Coffee grown outside the legal Blue Mountain zone: High Mountain 1,500–3,000 ft; below that is Supreme or Low Mountain. Shown by a point.')
C('Haiti','HTI','A','Typica','Natural and washed','Oct–Mar','500–1,500 m','Smallholder coffee in the mountain interior, mostly sold as commodity.',['fao'],cont='Caribbean')
R('Haiti','Artibonite & Nord',N("L'Artibonite",'Nord'),None,'Mild, earthy; Marmelade area')
R('Haiti','Sud-Est (Jacmel, Seguin)',N('Sud-Est'),None,'Mild, sweet')
R('Haiti','Grand\'Anse (Massif de la Hotte)',N("Grand'Anse"),None,'Mild, earthy')
C('Cuba','CUB','A','Typica, Caturra','Washed','Nov–Mar','400–1,100 m','Coffee in the eastern Sierra Maestra and the Escambray hills.',['wiki'],cont='Caribbean')
R('Cuba','Sierra Maestra (Turquino)',N('Granma','Santiago de Cuba','Guantánamo'),'400–1,100 m','Mild, sweet; the Turquino brand')
R('Cuba','Escambray',N('Sancti Spíritus','Cienfuegos','Villa Clara'),None,'Mild, balanced')
C('Dominican Republic','DOM','A','Typica, Caturra, Catuaí','Washed','Oct–Mar','600–1,500 m','Coffee in the south-west and Cibao highlands.',['fao'],cont='Caribbean')
R('Dominican Republic','Barahona',N('Barahona','Bahoruco','Independencia'),None,'Mild, balanced, nutty')
R('Dominican Republic','Cibao (Jarabacoa, Constanza)',N('La Vega','Santiago','Monseñor Nouel'),None,'Mild, balanced')
R('Dominican Republic','Ocoa & Bani',N('San José de Ocoa','Peravia','Azua'),None,'Mild, sweet')
C('Puerto Rico','PRI','A','Typica, Bourbon, Caturra','Washed','Aug–Dec','500–1,000 m','Cordillera Central coffee (Yauco, Adjuntas, Jayuya, Maricao); small output.',['wiki'],cont='Caribbean')
R('Puerto Rico','Cordillera Central',X(N('Puerto Rico'),(-67.1,18.05,-66.2,18.32)),'500–1,000 m','Mild, clean')

# ======================================================================= CENTRAL AMERICA & MEXICO
C('Mexico','MEX','AR','Typica, Bourbon, Mundo Novo, Caturra, Garnica, Costa Rica 95, Marsellesa; robusta in Chiapas, Veracruz',
  'Washed; Organic (Chiapas) common','Nov–Mar','600–1,800 m','Tenth-largest producer; smallholder cooperatives, much of it organic. Arabica is above 80% of output.',['usda','fao'],cont='Central America')
R('Mexico','Chiapas',N('Chiapas'),'900–1,700 m','Soft, sweet, nutty, chocolatey; Soconusco, Sierra Madre, Los Altos')
R('Mexico','Oaxaca',N('Oaxaca'),'900–1,700 m','Mild, sweet, chocolate; Pluma Hidalgo is the best known')
R('Mexico','Veracruz',N('Veracruz'),'700–1,400 m','Balanced, clean; Coatepec, Huatusco, Córdoba')
R('Mexico','Puebla',N('Puebla'),'600–1,400 m','Sweet, mild; Sierra Norte (Cuetzalan)')
R('Mexico','Guerrero',N('Guerrero'),None,'Mild; Atoyac')
R('Mexico','Hidalgo',N('Hidalgo'),None,'Sweet, mild; Huehuetla')
R('Mexico','Nayarit',N('Nayarit'),None,'Mild; Compostela')

C('Guatemala','GTM','A','Bourbon, Caturra, Catuaí, Typica, Pache, Maragogype, Anacafé 14','Washed; some natural and honey','Dec–Apr (by altitude)','1,300–2,000 m',
  'Eight Anacafé coffee regions, defined by geography and cup rather than by département. The region shapes below use the nearest département and are approximate.',
  ['usda','fao','anacafe'],'v',cont='Central America')
R('Guatemala','Antigua',N('Sacatepéquez'),'1,500–1,700 m','Elegant, chocolate, sweet; volcanic soils between Agua, Fuego and Acatenango',harvest='Jan–Mar')
R('Guatemala','Atitlán',N('Sololá'),'1,500–1,700 m','Bright citrus acidity, full body, floral; the shore of Lake Atitlán',harvest='Dec–Mar')
R('Guatemala','Acatenango Valley',N('Chimaltenango'),'1,300–2,000 m','Marked acidity, fragrant, balanced body, clean finish',harvest='Dec–Mar')
R('Guatemala','Fraijanes Plateau',N('Guatemala'),'1,400–1,800 m','Bright persistent acidity, aromatic, defined body',harvest='Dec–Feb')
R('Guatemala','Cobán (Rainforest)',N('Alta Verapaz'),'1,300–1,500 m','Fresh fruit, balanced body; wet and cloudy',harvest='Dec–Mar')
R('Guatemala','Huehuetenango',N('Huehuetenango'),'1,500–2,000 m','Fine intense acidity, full body, wine-like; non-volcanic, high and dry',harvest='Jan–Apr')
R('Guatemala','Nuevo Oriente',N('Santa Rosa','Jalapa','Jutiapa'),'1,300–1,700 m','Balanced, chocolate, defined mouthfeel',harvest='Dec–Mar')
R('Guatemala','San Marcos',N('San Marcos'),'1,300–1,800 m','Floral, pronounced acidity, good body; early flowering, heavy rain',harvest='Dec–Mar')

C('Honduras','HND','A','Bourbon, Caturra, Catuaí, Typica, Pacas, Lempira, IHCAFE 90, Parainema','Washed; honey and natural growing','Nov–Apr','1,000–1,700 m',
  'The largest Central American producer. IHCAFE recognises six regions, which cross department lines; each shape below uses the main department(s).',
  ['usda','fao','conacafe'],'v',cont='Central America')
R('Honduras','Copán',N('Copán','Ocotepeque'),'1,000–1,650 m','Sweet, chocolate, round body, delicate acidity',var='Bourbon, Caturra, Catuaí',harvest='Nov–Mar')
R('Honduras','Opalaca',N('Intibucá','Lempira'),'1,100–1,650 m','Tropical fruit (grape, berry), flat body, delicate acidity',var='Bourbon, Catuaí, Typica',harvest='Nov–Mar')
R('Honduras','Montecillos (Marcala)',N('La Paz'),'1,200–1,700 m','Citrus, apricot, caramel, tartaric acidity; Café de Marcala has a Denomination of Origin',var='Bourbon, Catuaí, Caturra, Pacas',harvest='Dec–Apr')
R('Honduras','Comayagua',N('Comayagua'),'1,000–1,600 m','Sweet, bright citrus, creamy body',var='Bourbon, Caturra, Typica',harvest='Nov–Mar')
R('Honduras','El Paraíso',N('El Paraíso'),'1,000–1,500 m','Citrus, soft body, sustained finish',var='Catuaí, Caturra',harvest='Nov–Feb')
R('Honduras','Agalta',N('Olancho'),'1,000–1,500 m','Tropical fruit, caramel and chocolate; pronounced acidity',var='Bourbon, Caturra, Typica',harvest='Nov–Feb')

C('El Salvador','SLV','A','Bourbon (majority), Pacas, Pacamara (developed in El Salvador, 1958), Catuaí, Caturra, Geisha','Washed; honey and natural growing','Nov–Mar','500–1,900 m',
  'Strictly high grown coffee is above about 1,200 m. Volcanic soils; production has fallen since the 2012 leaf-rust epidemic. Region shapes follow the nearest departments (approximate).',
  ['usda','fao'],cont='Central America')
R('El Salvador','Apaneca-Ilamatepec',N('Ahuachapán','Sonsonate','Santa Ana'),None,'Sweet, balanced; the largest area, around the Santa Ana volcano')
R('El Salvador','El Bálsamo-Quezaltepec',N('La Libertad','San Salvador'),None,'Sweet, chocolate; San Salvador volcano')
R('El Salvador','Alotepec-Metapán',N('Chalatenango'),None,'Mild, clean; northern highlands')
R('El Salvador','Cacahuatique',N('Morazán'),None,'Sweet, fruity; eastern region')
R('El Salvador','Tecapa-Chinameca',N('Usulután','San Miguel'),None,'Sweet, balanced; volcanic east')

C('Nicaragua','NIC','A','Caturra, Bourbon, Catuaí, Maragogipe, Pacamara, Catimor derivatives','Washed; honey and natural growing','Nov–Mar','700–1,700 m',
  'Northern highlands, with Jinotega and Matagalpa the largest areas. The elephant-bean Maragogipe was popularised here.',['usda','fao'],cont='Central America')
R('Nicaragua','Jinotega',N('Jinotega'),None,'Sweet, bright citrus, chocolate')
R('Nicaragua','Matagalpa',N('Matagalpa'),None,'Balanced, fruity, chocolate')
R('Nicaragua','Nueva Segovia',N('Nueva Segovia'),None,'Sweet, clean; border with Honduras')
R('Nicaragua','Madriz',N('Madriz'),None,'Mild, sweet')
R('Nicaragua','Estelí',N('Estelí'),None,'Balanced, mild')
R('Nicaragua','Pacific highlands (Carazo, Managua)',N('Carazo','Managua'),None,'Mild, lower altitude')

C('Costa Rica','CRI','A','Caturra, Catuaí, Villa Sarchí (a local mutation), Obatá, Geisha, Villalobos','Washed; honey (white, yellow, red, black) and natural','Nov–Mar (varies by region)','600–1,900 m',
  'Arabica only: planting robusta is banned by law. ICAFE used eight regions (shown); in 2025 the regional map was reorganised to seven, and old names remain in use on bags.',
  ['usda','fao','icafe'],'v',cont='Central America')
R('Costa Rica','Tarrazú (Los Santos)',G('CRI_ADM2',['Tarrazu','Dota','Leon Cortes Castro']),'1,200–1,900 m','High fine acidity, good body, lightly chocolatey; largest share of the national crop',harvest='Nov–Mar')
R('Costa Rica','Central Valley',G('CRI_ADM2',['Heredia','Barva','Santa Barbara','Santo Domingo','San Isidro','San Rafael','San Pablo','Belen','Flores','Alajuela','Poas','Alajuelita','Aserri','Desamparados','Escazu','Santa Ana','Mora','Puriscal','Acosta']),'800–1,600 m','Very fine acidity, a chocolate note; 80% of trees at 1,000–1,400 m',harvest='Nov–mid-Mar')
R('Costa Rica','Tres Ríos',G('CRI_ADM2',['La Union','Curridabat','Montes de Oca','Vazquez de Coronado','Goicoechea','Moravia','Tibas','San Jose','El Guarco']),'1,200–1,650 m','Very high fine acidity, very good body, balanced; the "Bordeaux of Costa Rica"',harvest='Aug–Feb',note='Urban growth has taken much of the coffee land; ICAFE folded it into the Central Valley in 2025.')
R('Costa Rica','West Valley',G('CRI_ADM2',['Naranjo','Palmeras','Sarchi','Grecia','San Ramon','Atenas','Zarcero','Orotina']),'800–1,400 m','Balanced acidity and body, apricot or peach; many Cup of Excellence winners',harvest='Nov–Feb')
R('Costa Rica','Orosi',G('CRI_ADM2',['Paraiso','Oreamuno','Cartago']),'1,000–1,400 m','Medium to light acidity, floral, balanced',harvest='Aug–Feb')
R('Costa Rica','Turrialba',G('CRI_ADM2',['Turrialba','Jimenez']),'600–1,300 m','Normal acidity, light body, large beans',harvest='Jun–Feb')
R('Costa Rica','Brunca',G('CRI_ADM2',['Perez Zeledon','Coto Brus','Buenos Aires','Corredores']),'800–1,700 m','Normal to excellent acidity by canton; thick bean (Pérez Zeledón, Coto Brus)',harvest='Sep–Feb')
R('Costa Rica','Guanacaste',G('CRI_ADM2',['Hojancha','Nicoya','Tilaran','Abangares','Montes de Oro','Nandayure']),'600–1,350 m','Smooth, balanced aroma, body and acidity; small area',harvest='Oct–Feb')

C('Panama','PAN','A','Geisha (Gesha), Typica, Caturra, Catuaí, Pacamara','Washed, natural and honey','Nov–Mar','1,000–1,900 m',
  'Small volume, very high prices for Geisha lots from Boquete and Volcán; the region helped make the Geisha variety famous after 2004.',['fao'],cont='Central America')
R('Panama','Chiriquí highlands (Boquete, Volcán)',N('Chiriquí'),'1,200–1,900 m','Floral, jasmine, bergamot, tea-like (Geisha); sweet and balanced (others)',note='The Boquete, Volcán–Candela and Renacimiento districts are in Chiriquí; the whole province is shaded here.')
R('Panama','Veraguas (Santa Fé)',N('Veraguas'),None,'Sweet, balanced')

# ======================================================================= SOUTH AMERICA
C('Colombia','COL','A','Caturra, Castillo, Colombia (Cenicafé hybrids), Typica, Bourbon, Tabi; Geisha and Pink Bourbon in specialty',
  'Washed (small farm wet mills); some honey, natural and anaerobic','Varies: south Mar–Jun (mitaca Oct–Nov); north and centre Sep–Dec (mitaca Apr–May)','1,200–2,300 m',
  'Third-largest producer and the largest producer of washed arabica. Smallholder (about 500,000 families), and harvest runs nearly year-round across latitudes and altitudes. The Coffee Cultural Landscape of Colombia is a UNESCO site.',
  ['usda','fao','fnc','cenicafe'],'v',cont='South America')
R('Colombia','Huila',N('Huila'),'1,300–2,100 m','Sweet, red fruit, caramel, balanced acidity; many specialty lots',harvest='Mar–Jun; mitaca Oct–Nov')
R('Colombia','Nariño',N('Nariño'),'1,500–2,300 m','Bright, sweet, floral, high-altitude acidity near the equator',harvest='Mar–Jun (single main crop)')
R('Colombia','Cauca',N('Cauca'),'1,500–2,100 m','Bright, sweet, floral, red fruit',harvest='Mar–Jun; mitaca Oct–Nov')
R('Colombia','Tolima',N('Tolima'),'1,200–2,000 m','Balanced, sweet, caramel',harvest='Mar–Jun (south); Sep–Dec (north)')
R('Colombia','Antioquia',N('Antioquia'),'1,300–2,000 m','Chocolate, caramel, balanced body',harvest='Sep–Dec')
R('Colombia','Caldas',N('Caldas'),'1,200–1,800 m','Balanced, sweet; Coffee Cultural Landscape',harvest='Sep–Dec; mitaca Apr–May')
R('Colombia','Risaralda',N('Risaralda'),'1,300–1,800 m','Balanced, sweet; Coffee Cultural Landscape',harvest='Sep–Dec; mitaca Apr–May')
R('Colombia','Quindío',N('Quindío'),'1,200–1,800 m','Balanced, bright; Coffee Cultural Landscape',harvest='Sep–Dec; mitaca Apr–May')
R('Colombia','Valle del Cauca',N('Valle del Cauca'),'1,200–2,000 m','Sweet, balanced',harvest='Sep–Dec; mitaca Apr–May')
R('Colombia','Santander',N('Santander'),'1,200–1,800 m','Sweet, mild, chocolate',harvest='Sep–Dec (single main crop)')
R('Colombia','Norte de Santander',N('Norte de Santander'),'1,000–1,800 m','Sweet, mild',harvest='Sep–Dec')
R('Colombia','Cundinamarca & Boyacá',N('Cundinamarca','Boyacá'),None,'Mild, balanced')
R('Colombia','Sierra Nevada (Magdalena, Cesar, La Guajira)',N('Magdalena','Cesar','La Guajira'),None,'Sweet, mild; indigenous communities and smallholders',harvest='Sep–Dec (single main crop)')
R('Colombia','Putumayo & Caquetá',N('Putumayo','Caquetá'),None,'Mild, sweet; small volumes')

C('Brazil','BRA','AR','Arabica: Mundo Novo, Catuaí, Acaiá, Bourbon (red, yellow), Catucaí, Arara, Topázio; conilon/robusta: Vitória Incaper 8142 and clones',
  'Natural (dry-processed) for most arabica; pulped natural (cereja descascado, invented in Brazil); washed for a small share','Arabica May–Sep; conilon Mar–Jul','0–1,500 m',
  'World\'s largest producer, about 38% of the world crop. Arabica is mostly in Minas Gerais, São Paulo and the Cerrado; conilon is in Espírito Santo and Rondônia. Region shapes below are IBGE mesoregions (larger than the formal IG areas).',
  ['usda','fao','mapa','conab'],'v',cont='South America')
R('Brazil','Sul de Minas',I(3110),'800–1,400 m','Chocolate, nut, caramel, mild acidity; the biggest arabica region',sp='A')
R('Brazil','Cerrado Mineiro',I(3105),'800–1,300 m','Sweet, nutty, chocolate; flat, mechanised. First Brazilian coffee Denomination of Origin (2013) over the original IG (2005)',sp='A',note='The formal Cerrado Mineiro area is a subset of this IBGE mesoregion (Triângulo Mineiro/Alto Paranaíba).')
R('Brazil','Matas de Minas',I(3112),'550–1,200 m','Sweet, fruity, caramel; Zona da Mata',sp='AR')
R('Brazil','Campo das Vertentes',I(3111),None,'Sweet, balanced',sp='A')
R('Brazil','Chapada de Minas (Jequitinhonha)',I(3103),None,'Sweet, fruity; Jequitinhonha valley',sp='A')
R('Brazil','Alta Mogiana (Ribeirão Preto)',I(3502),'900–1,100 m','Chocolate, sweet, full body; Franca, Altinópolis',sp='A')
R('Brazil','Média Mogiana & Campinas',I(3507),None,'Sweet, balanced; São Paulo state',sp='A')
R('Brazil','Garça & Marília (Alta Paulista)',I(3509),None,'Sweet, mild; São Paulo state',sp='A')
R('Brazil','Norte Pioneiro (Paraná)',I(4104,4103),None,'Sweet, clean; Norte Pioneiro do Paraná has an IG (2012)',sp='A')
R('Brazil','Montanhas do Espírito Santo',I(3203,3204),'500–1,400 m','Sweet, balanced arabica',sp='A',note='Arabica part of Espírito Santo (mountain region).')
R('Brazil','Conilon Capixaba (Espírito Santo)',I(3201,3202),'up to about 600 m','Conilon: earthy, nutty, bold; about 70% of Brazilian robusta',sp='R',proc='Natural',harvest='Mar–Jul')
R('Brazil','Rondônia',I(1101,1102),None,'Robusta Amazônico: earthy, nutty',sp='R',harvest='Mar–Jul')
R('Brazil','Planalto da Bahia',I(2906),'800–1,200 m','Sweet, balanced arabica; Vitória da Conquista',sp='A')
R('Brazil','Cerrado Baiano (Oeste)',I(2901),'about 800 m, above 700 m','Irrigated arabica; Luís Eduardo Magalhães',sp='A')
R('Brazil','Atlântico Baiano',I(2907),None,'Conilon and robusta, coastal',sp='R')

C('Peru','PER','A','Typica, Caturra, Bourbon, Catimor, Pache, Catuaí; Geisha in specialty','Washed; cooperatives and organic','Apr–Sep','1,000–2,200 m',
  'Many smallholder cooperatives, often organic and Fair Trade certified. Northern and southern valleys of the Andean eastern slope.',['usda','fao'],cont='South America')
R('Peru','Cajamarca (San Ignacio, Jaén)',N('Cajamarca'),'1,200–2,000 m','Sweet, mild, chocolate, citrus',harvest='May–Sep')
R('Peru','Amazonas',N('Amazonas'),'1,200–1,900 m','Sweet, mild',harvest='May–Sep')
R('Peru','San Martín',N('San Martín'),'1,000–1,800 m','Mild, balanced, chocolate',harvest='May–Sep')
R('Peru','Junín (Chanchamayo, Satipo)',N('Junín'),'1,000–2,000 m','Sweet, balanced, citrus',harvest='Apr–Sep')
R('Peru','Villa Rica (Pasco)',N('Pasco'),'1,300–1,800 m','Mild, sweet',harvest='Apr–Sep')
R('Peru','Cusco (La Convención)',N('Cusco'),'1,200–2,000 m','Sweet, floral, juicy; Quillabamba, Machu Picchu valleys',harvest='Apr–Oct')
R('Peru','Puno (Sandia, Carabaya)',N('Puno'),'1,200–2,100 m','Sweet, clean; San Juan del Oro',harvest='Apr–Oct')
R('Peru','Piura (Huancabamba)',N('Piura'),'1,200–2,000 m','Sweet, mild, chocolate',harvest='May–Sep')

C('Ecuador','ECU','AR','Typica, Bourbon, Caturra, Sidra, Geisha, Catimor','Washed; natural; robusta soluble','Apr–Sep','500–2,000 m',
  'Both species: arabica in the southern highlands and Galápagos, robusta in the Amazon.',['usda'],cont='South America')
R('Ecuador','Loja & Zamora Chinchipe',N('Loja','Zamora Chinchipe'),'1,200–2,000 m','Sweet, floral, juicy; Palanda and Quilanga',sp='A')
R('Ecuador','Manabí (Jipijapa)',N('Manabi'),None,'Mixed arabica and robusta, mild',sp='AR')
R('Ecuador','Pichincha & Imbabura',N('Pichincha','Imbabura'),None,'Sweet, mild; Nanegal, Intag',sp='A')
R('Ecuador','Amazon (Orellana, Sucumbíos)',N('Orellana','Sucumbios'),None,'Robusta, earthy',sp='R')
R('Ecuador','Galápagos (San Cristóbal)',X(N('Galápagos'),(-89.65,-0.98,-89.3,-0.75)),None,'Mild, sweet; small volumes',sp='A',zalt='150–600 m')

C('Venezuela','VEN','A','Typica, Bourbon, Caturra, Catuaí, Catimor','Washed','Oct–Mar','800–1,800 m','Once a leading exporter; production has fallen and mostly serves the domestic market.',['usda','fao'],cont='South America')
R('Venezuela','Andes (Mérida, Táchira, Trujillo)',N('Mérida','Táchira','Trujillo'),None,'Mild, balanced')
R('Venezuela','Lara & Portuguesa',N('Lara','Portuguesa'),None,'Mild, chocolate')
R('Venezuela','Coastal range (Aragua, Carabobo, Miranda)',N('Aragua','Carabobo','Miranda','Yaracuy'),None,'Mild, balanced')

C('Bolivia','BOL','A','Typica, Caturra, Catuaí, Geisha','Washed','Apr–Sep','1,200–2,000 m','Small, mostly cooperative production in the Yungas (La Paz) and Santa Cruz.',['fao'],cont='South America')
R('Bolivia','Yungas (Caranavi, La Paz)',N('La Paz'),'1,200–2,000 m','Sweet, floral, juicy; Caranavi is the main district')
R('Bolivia','Santa Cruz (Samaipata)',N('Santa Cruz'),None,'Mild, balanced')
R('Bolivia','Cochabamba',N('Cochabamba'),None,'Mild')
