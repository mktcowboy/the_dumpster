const factory = 'https://media.mercedes-benz.com/en/article/';
const launch = factory+'c4efd3be-e345-4e19-a886-95391e593c51';
const future = factory+'20b01063-574d-4fd4-bc8a-ba1ff77fccc5';
const ring = 'https://www.nuerburgring.de/info/nuerburgring/records';
const period = 'https://www.supercars.net/blog/';
const cars = [
 {id:'slk',year:2006,code:'R171',name:'SLK 55 AMG',short:'SLK 55',ps:400,nm:520,time:4.5,speed:280,cc:5439,engine:'V8',gear:'7-speed automatic',
 headline:'A roadster loses its roof mechanism',
 story:'The first Black Series began with a decision that changed the shape of the SLK. AMG replaced the folding metal top with a fixed carbon-fibre roof, turning its smallest roadster into a two-seat coupé.',
 detail:'New intake ducts, exhaust headers and revised valve timing lifted the V8 to 400 PS. The forged wheels measured 19 inches across, and drivers could adjust the suspension for the circuit.',
 moment:'The SLK put the Black Series badge on the road for the first time. It reached 100 km/h in 4.5 seconds, four tenths quicker than the standard SLK 55 AMG.',
 source:period+'2006-mercedes-benz-slk-55-amg-black-series/',
 photos:['The first fixed-roof SLK in silver','The black coupé on a country road','Deeply bolstered seats and aluminium shift paddles','The naturally aspirated V8 under the bonnet','A head-on view across the moors']},
 {id:'clk',year:2007,code:'C209',name:'CLK 63 AMG',short:'CLK 63',ps:507,nm:630,time:4.3,speed:300,cc:6208,engine:'V8',gear:'7-speed automatic',
 headline:'From the front of the F1 grid',
 story:'The CLK 63 AMG safety car had to lead a field of Formula 1 cars fast enough to keep heat in their tyres. Its road-going relative wore the same broad stance, with big openings in the front apron to feed the coolers.',
 detail:'AMG opened up the intake and exhaust and shortened the final drive by about six percent. Behind the flared arches sat new axles, adjustable coilovers and larger composite brakes.',
 moment:'The second Black Series brought the first naturally aspirated 6,208 cc V8 to the line. That displacement would return in both the C 63 and the SLS.',
 source:period+'2007-mercedes-benz-clk-63-amg-black-series/',
 photos:['A silver CLK on a mountain road','Widened arches and carbon boot spoiler','The CLK’s sculpted bucket seats','Low view of the front apron and forged wheels']},
 {id:'sl',year:2008,code:'R230',name:'SL 65 AMG',short:'SL 65',ps:670,nm:1000,time:3.8,speed:320,cc:5980,engine:'V12 biturbo',gear:'5-speed automatic',
 headline:'The only twelve-cylinder Black Series',
 story:'The SL 65 delivered its full 1,000 Nm from just 2,200 rpm. That number came from an electronic limit on the twin-turbo V12. Even with the limit, the SL needed only 11 seconds to reach 200 km/h.',
 detail:'AMG returned to the fixed-roof idea, this time integrating a roll bar. Carbon fibre extended from the bonnet to the boot lid. Together, the changes took 250 kg out of the standard SL 65 AMG.',
 moment:'At its debut, the SL was the most powerful production AMG yet. It remains the torque leader among the six cars, with 200 Nm more than the GT.',
 source:period+'2009-mercedes-benz-sl-65-amg-black-series/',
 photos:['The SL’s wide rear track in the afternoon sun','Cooling openings across the nose of the SL','Twin exhaust outlets on each side','The long bonnet in profile']},
 {id:'c',year:2011,code:'C204',name:'C 63 AMG Coupé',short:'C 63',ps:517,nm:620,time:4.2,speed:300,cc:6208,engine:'V8',gear:'7-speed MCT',
 headline:'A C-Class built for long sessions',
 story:'The first C-Class to earn the badge borrowed its look from the SLS AMG GT3. Flared arches covered the wider track. Under the bonnet, the naturally aspirated V8 produced 517 PS, the most of any C-Class at the time.',
 detail:'Buyers could choose how far to take it. The Track Package paired sports tyres with active cooling for the rear differential. A separate aerodynamics package added front winglets and an adjustable carbon rear wing.',
 moment:'Revealed in 2011 ahead of the 2012 sales launch, the C 63 brought Black Series engineering to a compact four-seat platform. The standard Black Series configuration had just two seats.',
 source:period+'2011-mercedes-benz-c-63-amg-coupe-black-series/',
 photos:['A red C 63 clipping a circuit kerb','A close look at the rear wing and diffuser','The red coupé in profile','A dark grey C 63 on the road','The carbon wing seen from behind']},
 {id:'sls',year:2012,code:'C197',name:'SLS AMG',short:'SLS',ps:631,nm:635,time:3.6,speed:315,cc:6208,engine:'V8',gear:'7-speed DCT',
 headline:'The gullwing reaches 8,000 rpm',
 story:'AMG took cues from its SLS GT3 racer and raised the road car’s rev limit from 7,200 to 8,000 rpm. Peak power arrived at 7,400 rpm, just before the last stretch of the dial.',
 detail:'A titanium exhaust shed roughly 13 kg on its own. A carbon-fibre torque tube linked the front-mounted V8 to the rear dual-clutch gearbox, which sat ten millimetres lower in the chassis.',
 moment:'AMG unveiled the Black Series gullwing in 2012, before its 2013 launch. It was the last of these six cars to draw air into its cylinders without turbochargers.',
 source:period+'2013-mercedes-benz-sls-amg-coupe-black-series/',
 photos:['The gullwing on a desert highway','A rear view in the mountains','The long nose in Solar Beam yellow','A low winter sky over the SLS','Rear aerofoil and exposed diffuser']},
 {id:'gt',year:2020,code:'C190',name:'Mercedes-AMG GT',short:'GT',ps:730,nm:800,time:3.2,speed:325,cc:3982,engine:'V8 biturbo',gear:'7-speed DCT',
 headline:'A new firing order',
 story:'Under the GT’s vented bonnet, AMG changed the rhythm of its V8. A flat-plane crankshaft made the cylinders fire alternately on the left and right banks. Two twin-scroll turbochargers helped the smallest engine in the series make the most power.',
 detail:'The upper rear wing carried a movable flap. In Race mode it could flatten at high speed to reduce drag and rise again under braking. On the Nordschleife, Maro Engel used the full package to set a production-car record in 2020.',
 moment:'On 4 November 2020, Maro Engel lapped the full 20.832 km Nürburgring Nordschleife in 6:48.047. The time often quoted for the shorter 20.6 km layout is 6:43.616.',
 source:launch,photos:['A silver GT accelerating out of a bend','The two-level rear wing at speed','The GT in the low evening sun','A close look at the GT’s vented bonnet']}
];
const sources = [
 ['Mercedes-AMG · Model history and reveal years','https://www.mercedes-amg.com/en/black-series-history'],
 ['Mercedes-Benz · Factory specifications and GT press kit',launch],
 ['Mercedes-Benz · The next Black Series and GT3',future],
 ['Nürburgring · Official lap times',ring],
 ['Mercedes-Benz · SLK 55 brochure','https://nsk.mercedes-benz-clubs.com/wp-content/uploads/sites/7/2014/12/2017-08-aug-r171-2007-AMG-black-series-VS.pdf'],
 ...cars.slice(0,5).map(c=>[c.name+' · Period technical notes',c.source])
];
const pictures = [
 ['Mercedes-AMG · Historic fleet and AMG wordmark',sources[0][1]],
 ['Top Gear · Early Black Series photo archive','https://www.topgear.com/car-news/here-are-merc-amgs-black-series-cars'],
 ['Top Gear · SLK road test','https://www.topgear.com/car-reviews/mercedes-benz/slk-amg-roadster-2008/slk-55-2dr-tip-auto/first-drive'],
 ['Top Gear · GT and group photography','https://www.topgear.com/car-news/question-week/question-week-whats-best-black-series-car-mercedes-amg'],
 ...['2012-mercedes-benz-c63-amg-coupe-black','2014-mercedes-benz-sls-amg-black-series','2021-mercedes-amg-gt-black-series'].map((p,i)=>['WSupercars · '+cars[i+3].name+' press gallery','https://www.wsupercars.com/wallpapers/mercedes-benz/'+p+'/'])
];
