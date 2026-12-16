'use strict';
// Scheduled collection only: no writes, browser profile, API key, or AI service.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {context} = require('./data/collect-escalade.cjs');
const {normalize, deduplicate, validVin} = require('./update_suv_pricer.cjs');

const FAMILIES = {
  'cadillac-escalade-2025': {make:'Cadillac', model:'Escalade', models:['Escalade','Escalade ESV'], minYear:2025,
    files:['escalade-research.json']},
  'lincoln-navigator-2025': {make:'Lincoln', model:'Navigator', models:['Navigator','Navigator L'], minYear:2025, maxYear:2027,
    files:['navigator-research.json','navigator-new-years.json']},
};
const blocked = new Set(fs.readFileSync(path.join(__dirname,'../scripts/check_privacy.py'),'utf8').match(/\b[a-f0-9]{64}\b/g) || []);
function publicDealer(value) {
  return (String(value || '').toLowerCase().match(/[a-z0-9]+/g) || []).some(word => blocked.has(crypto.createHash('sha256').update(word).digest('hex'))) ? 'Dealer (see listing)' : String(value || '');
}
function sourceKey(url) {
  const parsed = new URL(url);
  if (parsed.protocol !== 'https:' || parsed.hostname !== 'www.cargurus.com' || !parsed.pathname.startsWith('/Cars/l-Used-')) throw Error('Unsupported collection URL');
  // Different SEO names with the same year/entity/region request the same page.
  const year = parsed.pathname.match(/l-Used-(\d{4})-/)?.[1] || '';
  const entity = parsed.pathname.match(/-([ctd]\d+)(?:_L(\d+))?$/);
  return entity ? `${year}|${entity[1]}|${entity[2] || ''}` : url;
}
function initialUrls(tab) {
  const family = FAMILIES[tab.slug];
  if (!family) throw Error('Unsupported SUV tab: ' + tab.slug);
  const urls = family.files.flatMap(file => JSON.parse(fs.readFileSync(path.join(__dirname,'data',file),'utf8')).sources || [])
    .map(s => s.url).filter(url => /^https:\/\/www\.cargurus\.com\/Cars\/l-Used-/.test(url || ''));
  // Row sources can carry valid trim searches not listed in the top-level log.
  for (const row of tab.rows || []) for (const source of row.sources || []) {
    const url = source.search_url;
    if (/^https:\/\/www\.cargurus\.com\/Cars\/l-Used-/.test(url || '')) urls.push(url);
  }
  return [...new Map(urls.map(url => [sourceKey(url),url])).values()];
}
function explicitEdition(options, trim) {
  const text = options.filter(x => typeof x === 'string');
  if (trim === 'Black Label') {
    if (text.some(x => /^(?:Lincoln )?Black Label(?:™)? Atmospheric Special Edition(?: Package)?$/i.test(x))) return 'Black Label Atmospheric Special Edition';
    if (text.some(x => /^(?:Black Label )?Special Edition(?: Package)?$/i.test(x))) return 'Black Label Special Edition';
  }
  return text.some(x => /^Jet Appearance(?: Package)?$/i.test(x)) ? 'Jet Appearance Package' : '';
}
function normalizeTile(d, p, family) {
  const ontology = d.ontologyDto || {}, year = Number(ontology.carYear), vin = String(d.vin || '').trim().toUpperCase();
  if (ontology.makeName !== family.make || !Number.isInteger(year) || year < family.minYear || (family.maxYear && year > family.maxYear)) return null;
  if (String(d.fuelDto?.type).toLowerCase() !== 'gasoline' || !validVin(vin)) return null;
  const sourceTrim = String(ontology.trimName || '').trim();
  let model, trim;
  if (family.make === 'Cadillac') {
    if (!/^Escalade(?: ESV|-V)?$/.test(ontology.modelName || '')) return null;
    model = ontology.modelName === 'Escalade ESV' || /\bESV\b/.test(sourceTrim) ? 'Escalade ESV' : 'Escalade';
    trim = ontology.modelName === 'Escalade-V' || /\bV(?:-Series)?\b/.test(sourceTrim) ? 'V-Series' : sourceTrim.replace(/\s+(?:4WD|RWD|AWD)$/,'');
    if (year === 2026 && /^(?:4WD|RWD)$/.test(trim)) trim = 'Base';
  } else {
    if (!/^Navigator(?: L)?$/.test(ontology.modelName || '')) return null;
    model = ontology.modelName === 'Navigator L' || /^L\s/.test(sourceTrim) ? 'Navigator L' : 'Navigator';
    trim = sourceTrim.replace(/^L\s+/,'').replace(/\s+(?:4WD|RWD|AWD)$/,'');
    if (!['Premiere','Reserve','Black Label'].includes(trim)) return null;
  }
  if (!trim) return null;
  const drivetrain = ({'Four-Wheel Drive':'4WD','4X4':'4WD','Rear-Wheel Drive':'RWD','4X2':'RWD','All-Wheel Drive':'AWD'})[d.localizedDrivetrain] || 'Unknown';
  const options = Array.isArray(d.options) ? d.options : [];
  const edition = family.make === 'Lincoln' ? explicitEdition(options,trim) : '';
  const price = d.priceDto?.current ?? null;
  const mileage = d.mileage?.unit === 'MILES' ? d.mileage.value : null;
  const link = `https://www.cargurus.com/details/${d.id}`;
  if (!/^\d+$/.test(String(d.id))) return null;
  const listing_id = `cg-${d.id}`;
  const raw = {listing_id, title:`${year} ${family.make} ${model} ${trim}`, year, model, trim, edition, fuel_type:'gasoline', drivetrain,
    price, mileage, vin, link, dealer:publicDealer(d.sellerDto?.serviceProviderName), city:[d.sellerDto?.city,d.sellerDto?.region].filter(Boolean).join(', '),
    deal_rating:({GREAT_PRICE:'great',GOOD_PRICE:'good',FAIR_PRICE:'fair'})[d.dealRatingDto?.dealRating] || '',
    posted_date:d.daysOnMarket == null ? '' : `${d.daysOnMarket} days on market`, site_code:'cg',
    description:[d.exteriorColor?.name,d.engineName,'Gasoline',edition,d.condition].filter(Boolean).join(' · '),
    msrp:d.priceDto?.msrp ?? null, msrp_source:d.priceDto?.msrp ? 'cargurus' : '',
    verified_at:p.fetched_at, source_observed_at:null, verification_method:'live_http',
    sources:[{site:'cg',price,price_with_fees:d.priceDto?.pricePlusFees ?? null,link,listing_id,vin,source_trim:sourceTrim,
      search_url:p.url,fetched_at:p.fetched_at,observed_at:null,verification_method:'live_http',
      ...(edition ? {package_evidence:options.filter(x => typeof x === 'string' && /Special Edition|Jet Appearance/i.test(x))} : {})}]};
  return normalize(raw, family);
}
async function readPage(url, fetcher = fetch) {
  for (let attempt = 1; attempt <= 2; attempt++) {
    try {
      const response = await fetcher(url,{signal:AbortSignal.timeout(20000),redirect:'follow'});
      if (!response.ok) throw Object.assign(Error(`HTTP ${response.status}`),{retryable:response.status >= 500});
      sourceKey(response.url); // Reject redirects outside the expected public search.
      const search = context(await response.text());
      if (!Array.isArray(search?.tiles)) throw Error('Search payload missing; source may have changed');
      return {...search,url:response.url,fetched_at:new Date().toISOString(),http_status:response.status,attempts:attempt};
    } catch (error) {
      const retryable = error.retryable || error.name === 'TimeoutError' || error.name === 'AbortError' || error.message === 'fetch failed';
      if (attempt === 2 || !retryable) throw error;
      await new Promise(resolve => setTimeout(resolve,500));
    }
  }
}
async function collect(tab, options = {}) {
  const family = FAMILIES[tab.slug];
  if (!family) throw Error('Unsupported SUV tab: ' + tab.slug);
  const page = options.page || readPage;
  const queue = [], keys = new Set(), sources = [], rows = [];
  const maxPages = options.maxPages ?? 250;
  const deadline = Date.now() + (options.maxDurationMs ?? 14 * 60 * 1000);
  let rejected = 0, capped = false;
  function enqueue(url) {
    const key = sourceKey(url);
    if (keys.has(key)) return;
    if (keys.size >= maxPages) { capped = true; return; }
    keys.add(key); queue.push(url);
  }
  for (const url of options.urls || initialUrls(tab)) enqueue(url);
  const started_at = new Date().toISOString();
  async function worker() {
    while (queue.length && Date.now() < deadline) {
      const url = queue.shift();
      try {
        const p = await page(url);
        if (!Array.isArray(p.tiles)) throw Error('Search tiles missing');
        let accepted = 0, invalid = 0;
        for (const tile of p.tiles) {
          const d = tile.data;
          if (!d || !d.vin) continue;
          let row;
          try { row = normalizeTile(d,p,family); } catch { invalid++; rejected++; continue; }
          if (!row) { rejected++; continue; }
          rows.push(row); accepted++;
          if (options.discover !== false && /^t\d+$/.test(d.ontologyDto?.entityId || '')) enqueue(`https://www.cargurus.com/Cars/l-Used-${row.year}-${family.make}-${family.model}-${d.ontologyDto.entityId}`);
        }
        sources.push({url:p.url,fetched_at:p.fetched_at,observed_at:null,http_status:p.http_status ?? 200,attempts:p.attempts ?? 1,
          reported_total:p.totalListings ?? null,page_number:p.pageNumber ?? null,page_count:p.pageCount ?? null,
          returned_tiles:p.tiles.length,retained_records:accepted,invalid_records:invalid,
          criteria:p.appliedFilterCriteria || null,
          ...(invalid ? {error:`${invalid} in-scope records failed normalization`} : {})});
      } catch (error) {
        sources.push({url,fetched_at:new Date().toISOString(),error:error.message});
      }
    }
  }
  await Promise.all(Array.from({length:Math.max(1,Math.min(4,options.concurrency || 4))},worker));
  if (queue.length) sources.push({error:`Collection deadline exceeded; ${queue.length} search pages not attempted`});
  if (capped) sources.push({error:`Discovered search count exceeded ${maxPages}-page safety limit`});
  let unique = [];
  try { unique = deduplicate(rows); } catch (error) { sources.push({error:error.message}); }
  const warnings = [
    'Nationwide sample of first-page model, trim and regional searches; source pagination limits prevent a claim of exhaustive inventory.',
    'Only current-run marketplace observations are included. Asking prices exclude taxes and may depend on dealer conditions; dealer availability is not independently guaranteed.',
    'Special editions require explicit listing options. Unknown mileage and prices remain null. Historical sold-auction records are retained separately and are not refreshed by this collector.',
  ];
  const failed = sources.filter(s => s.error).length;
  if (failed) warnings.push(`${failed} source or validation failures; this result must not replace the last good snapshot.`);
  return {rows:unique,sources,warnings,complete:unique.length > 0 && sources.length > 0 && failed === 0,
    started_at,completed_at:new Date().toISOString(),rejected_records:rejected,
    coverage:'Configured search sample only; complete describes successful execution, not exhaustive inventory.'};
}
module.exports = {collect,initialUrls,normalizeTile,explicitEdition,sourceKey,readPage,FAMILIES};

if (require.main === module) {
  const slug = process.argv[2];
  const tabs = JSON.parse(fs.readFileSync(path.join(__dirname,'Car-pricer.html'),'utf8').match(/const TABS = (.*);/)[1]);
  const tab = tabs.find(t => t.slug === slug);
  if (!tab) throw Error('Pass a supported SUV tab slug');
  const smoke = process.argv.includes('--smoke');
  collect(tab,smoke ? {urls:initialUrls(tab).slice(0,1),maxPages:1,discover:false} : {}).then(result => {
    console.log(JSON.stringify({slug,rows:result.rows.length,complete:result.complete,sources:result.sources,warnings:result.warnings},null,2));
    if (!result.complete && !smoke) process.exitCode = 1;
  }).catch(error => { console.error(error.message); process.exitCode = 1; });
}
