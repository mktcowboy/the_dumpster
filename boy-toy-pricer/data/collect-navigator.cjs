// Run from the repository root: node boy-toy-pricer/data/collect-navigator.cjs
// Writes only the new-year evidence file; the importer merges the preserved 2025 snapshot.
const fs = require('node:fs');
const crypto = require('node:crypto');
const { context } = require('./collect-escalade.cjs');
const OUTPUT = 'boy-toy-pricer/data/navigator-new-years.json';
const YEARS = new Set([2026, 2027]);
const blocked = new Set(fs.readFileSync('scripts/check_privacy.py', 'utf8').match(/\b[a-f0-9]{64}\b/g) || []);
function publicDealer(value) {
  return (String(value || '').toLowerCase().match(/[a-z0-9]+/g) || []).some(word => blocked.has(crypto.createHash('sha256').update(word).digest('hex'))) ? 'Dealer (see listing)' : value || '';
}
function validVin(vin) {
  if (!/^[A-HJ-NPR-Z0-9]{17}$/.test(vin)) return false;
  const values = { A:1,B:2,C:3,D:4,E:5,F:6,G:7,H:8,J:1,K:2,L:3,M:4,N:5,P:7,R:9,S:2,T:3,U:4,V:5,W:6,X:7,Y:8,Z:9 };
  const weights = [8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2];
  const sum = [...vin].reduce((n, c, i) => n + (values[c] ?? Number(c)) * weights[i], 0) % 11;
  return vin[8] === (sum === 10 ? 'X' : String(sum));
}
function normalize(d, p) {
  const o = d.ontologyDto || {}, year = Number(o.carYear), vin = String(d.vin || '').trim().toUpperCase();
  if (o.makeName !== 'Lincoln' || !/^Navigator(?: L)?$/.test(o.modelName || '') || !YEARS.has(year) || d.fuelDto?.type !== 'Gasoline' || !validVin(vin) || vin[9] !== ({2026:'T',2027:'V'})[year]) return null;
  const sourceTrim = String(o.trimName || ''), model = o.modelName === 'Navigator L' || /^L\s/.test(sourceTrim) ? 'Navigator L' : 'Navigator';
  const trim = sourceTrim.replace(/^L\s+/, '').replace(/\s+(?:4WD|RWD|AWD)$/, '');
  if (!['Premiere', 'Reserve', 'Black Label'].includes(trim)) return null;
  const drivetrain = ({'Four-Wheel Drive':'4WD','4X4':'4WD','Rear-Wheel Drive':'RWD','4X2':'RWD','All-Wheel Drive':'AWD'})[d.localizedDrivetrain] || 'Unknown';
  const price = Number.isFinite(d.priceDto?.current) && d.priceDto.current > 0 ? d.priceDto.current : null;
  const mileage = d.mileage?.unit === 'MILES' && Number.isFinite(d.mileage.value) && d.mileage.value >= 0 ? d.mileage.value : null;
  const options = d.options || [];
  const edition = trim === 'Black Label' && options.some(x => /^(?:Black Label )?Special Edition Package$/i.test(x)) ? 'Black Label Special Edition' : options.some(x => /^Jet Appearance Package$/i.test(x)) ? 'Jet Appearance' : null;
  const link = `https://www.cargurus.com/details/${d.id}`, listing_id = `cg-${d.id}`;
  return { listing_id, title:`${year} Lincoln ${model} ${trim}${edition ? ' '+edition : ''}`, year, make:'Lincoln', model, trim, edition, drivetrain, fuel_type:'gasoline', price, mileage, vin, deal_rating:'', is_hot:false, posted_date:d.daysOnMarket == null ? '' : `${d.daysOnMarket} days on market`, city:[d.sellerDto?.city,d.sellerDto?.region].filter(Boolean).join(', '), distance:'', dealer:publicDealer(d.sellerDto?.serviceProviderName), site_code:'cg', description:[d.exteriorColor?.name,d.engineName,'Gasoline',drivetrain,edition,d.condition].filter(Boolean).join(' · '), link, msrp:d.priceDto?.msrp ?? null, msrp_source:d.priceDto?.msrp ? 'CarGurus stated MSRP' : '', extra_sites:'', condition:d.condition?.toLowerCase() || 'unknown', verified_at:p.fetched_at, source_observed_at:null, verification_method:'live_http', sources:[{site:'cg',price,price_with_fees:d.priceDto?.pricePlusFees ?? d.priceDto?.totalPrice ?? null,link,listing_id,vin,source_trim:sourceTrim,source_url:p.url,search_url:p.url,observed_at:null,fetched_at:p.fetched_at,verification_method:'live_http',fee_note:d.priceDto?.feeDisclosure || null}], ...(edition ? {package_evidence:{source_url:p.url,observed_at:null,field:'Explicit listing options: '+options.filter(x => /Special Edition|Jet Appearance/i.test(x)).join(', ')}} : {}) };
}
async function page(url) {
  const response = await fetch(url, {signal:AbortSignal.timeout(18000)});
  const html = await response.text();
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const search = context(html);
  if (!search?.tiles) throw new Error('Search tiles missing');
  return {...search,url:response.url,http_status:response.status,fetched_at:new Date().toISOString()};
}
function initialUrls() {
  const urls = [];
  const regions = [['San-Francisco',2793],['Bellevue',37750],['Cary',25097],['Opelika',613],['Missouri',18823],['Missoula',20411],['Tulsa',28336],['Charlottesville',36782],['Salem',22050],['Phoenix',1064]];
  for (const [year,id] of [[2026,34351],[2027,34723]]) {
    urls.push(`https://www.cargurus.com/Cars/l-Used-${year}-Lincoln-Navigator-c${id}`);
    for (const [city,location] of regions) urls.push(`https://www.cargurus.com/Cars/l-Used-${year}-Lincoln-Navigator-${city}-c${id}_L${location}`);
  }
  for (let id=117158;id<=117163;id++) urls.push(`https://www.cargurus.com/Cars/l-Used-2026-Lincoln-Navigator-t${id}`);
  for (let id=119174;id<=119185;id++) urls.push(`https://www.cargurus.com/Cars/l-Used-2027-Lincoln-Navigator-t${id}`);
  return urls;
}
async function collect() {
  const urls=initialUrls(),seen=new Set(),rows=new Map(),sources=[];
  let rejected=0,retained=0;
  async function worker() {
    while (urls.length) {
      const url=urls.shift(); if(seen.has(url)) continue; seen.add(url);
      try {
        const p=await page(url);
        let accepted=0;
        for (const tile of p.tiles) {
          const d=tile.data; if(!d?.vin) continue;
          const row=normalize(d,p); if(!row){rejected++;continue;}
          accepted++;retained++;
          const prior=rows.get(row.vin);
          if (!prior) rows.set(row.vin,row);
          else {
            const allSources=[...prior.sources,...row.sources].filter((s,i,a)=>a.findIndex(x=>x.site===s.site&&x.listing_id===s.listing_id)===i);
            const preferred=row.price!=null&&(prior.price==null||row.price<prior.price)?row:prior;
            rows.set(row.vin,{...preferred,edition:prior.edition||row.edition,sources:allSources});
          }
          const entity=d.ontologyDto?.entityId;
          if (/^t\d+$/.test(entity||'')) {
            const discovered=`https://www.cargurus.com/Cars/l-Used-${row.year}-Lincoln-Navigator-${entity}`;
            if(!seen.has(discovered)&&!urls.includes(discovered))urls.push(discovered);
          }
        }
        sources.push({url:p.url,fetched_at:p.fetched_at,observed_at:null,verification_method:'live_http',http_status:p.http_status,reported_total:p.totalListings,page_number:p.pageNumber,page_count:p.pageCount,returned_tiles:p.tiles.length,retained_records:accepted,criteria:p.appliedFilterCriteria});
      } catch(e) {sources.push({url,fetched_at:new Date().toISOString(),error:e.message});}
    }
  }
  await Promise.all(Array.from({length:4},worker));
  const result={collected_at:new Date().toISOString(),scope:{make:'Lincoln',models:['Navigator','Navigator L'],years:[2026,2027],fuel:'gasoline',trims:['Premiere','Reserve','Black Label'],geography:'United States, nationwide trim searches and ten regional searches per model year',coverage:'Sample of first-page listings across model/year/body/trim/region searches; not exhaustive nationwide inventory.',rejected_observations:rejected,retained_observations:retained},sources,rows:[...rows.values()].sort((a,b)=>a.year-b.year||a.model.localeCompare(b.model)||a.trim.localeCompare(b.trim)||a.vin.localeCompare(b.vin)),warnings:['CarGurus model-year SEO searches broaden years; only explicit 2026/2027 gasoline Navigator records with valid VIN checksum and matching VIN year code are retained.','Source pagination parameters were previously observed to be ignored; first-page searches cover nationwide trims and regions without claiming complete inventory.','Live marketplace observations do not independently guarantee selling-dealer availability. Package assignments require explicit listing options; generic appearance-package text does not establish Jet Appearance.','Missing asking prices or mileage remain null; asking price is separate from source-disclosed fee-inclusive price.']};
  if(!result.rows.some(r=>r.year===2027))result.warnings.push('No qualifying 2027 listings were available from the checked source pages.');
  fs.writeFileSync(OUTPUT,JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify({output:OUTPUT,unique:result.rows.length,observations:retained,failed_sources:sources.filter(s=>s.error).length,byYearBodyTrim:result.rows.reduce((a,r)=>(a[`${r.year} ${r.model} ${r.trim}`]=(a[`${r.year} ${r.model} ${r.trim}`]||0)+1,a),{})},null,2));
  return result;
}
module.exports={validVin,normalize,initialUrls,collect};
if(require.main===module)collect().catch(e=>{console.error(e);process.exitCode=1;});
