#!/usr/bin/env node
'use strict';
// Rebuild only the SUV snapshots; all existing vehicle snapshots are retained verbatim.
const fs = require('node:fs');
const path = require('node:path');
const root = __dirname;
const target = path.join(root, 'Car-pricer.html');
const families = [
  { file: 'escalade-research.json', title: 'Cadillac Escalade / ESV 2025+', slug: 'cadillac-escalade-2025', models: ['Escalade', 'Escalade ESV'], minYear: 2025,
    url: 'https://www.autotempest.com/results?make=cadillac&model=escalade&zip=73102&radius=0&minyear=2025',
    autotrader_url: 'https://www.autotrader.com/cars-for-sale/all-cars/cadillac/escalade?startYear=2025&searchRadius=0&zip=73102' },
  { file: 'navigator-research.json', title: 'Lincoln Navigator / L 2025–2027', slug: 'lincoln-navigator-2025', models: ['Navigator', 'Navigator L'], minYear: 2025, maxYear: 2027,
    supplements: ['navigator-new-years.json', 'navigator-2027-dealer.json'],
    warningSummary: 'Some 2025 offers are indexed; 2026/2027 offers were fetched live. Fees, incentives and dealer availability vary. Source dates and price differences are documented with this pricer.',
    url: 'https://www.autotempest.com/results?make=lincoln&model=navigator&zip=73102&radius=0&minyear=2025&maxyear=2027',
    autotrader_url: 'https://www.autotrader.com/cars-for-sale/all-cars/lincoln/navigator?startYear=2025&endYear=2027&searchRadius=0&zip=73102' },
];
function numeric(value) {
  if (value == null || value === '') return null;
  const n = Number(String(value).replace(/[$,\s]/g, ''));
  return Number.isFinite(n) ? n : null;
}
function validVin(vin) {
  if (!/^[A-HJ-NPR-Z0-9]{17}$/.test(vin)) return false;
  const values = {A:1,B:2,C:3,D:4,E:5,F:6,G:7,H:8,J:1,K:2,L:3,M:4,N:5,P:7,R:9,S:2,T:3,U:4,V:5,W:6,X:7,Y:8,Z:9};
  const weights = [8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2];
  const sum = [...vin].reduce((s,c,i) => s + (values[c] ?? Number(c)) * weights[i], 0);
  return vin[8] === (sum % 11 === 10 ? 'X' : String(sum % 11));
}
function normalize(row, family) {
  const year = numeric(row.year), price = numeric(row.price), mileage = numeric(row.mileage);
  const vin = String(row.vin || '').trim().toUpperCase();
  if (!family.models.includes(row.model) || !Number.isInteger(year) || year < family.minYear || (family.maxYear && year > family.maxYear)) throw Error('Out-of-scope model/year');
  if (row.fuel_type !== 'gasoline' || /\b(?:escalade\s+iql?|battery electric|all-electric)\b/i.test(row.title || '')) throw Error('Non-gasoline listing');
  if (vin && !validVin(vin)) throw Error('Invalid VIN: ' + vin);
  if (vin && ({S:2025,T:2026,V:2027,W:2028}[vin[9]] !== year)) throw Error('VIN year mismatch: ' + vin);
  if (price != null && price <= 0) throw Error('Invalid price');
  if (row.price != null && price == null) throw Error('Invalid price');
  if (mileage != null && (!Number.isInteger(mileage) || mileage < 0)) throw Error('Invalid mileage');
  if (row.mileage != null && mileage == null) throw Error('Invalid mileage');
  if (!['RWD','4WD','AWD','Unknown'].includes(row.drivetrain)) throw Error('Invalid drivetrain');
  if (!row.trim || !/^https:\/\//.test(row.link || '')) throw Error('Missing trim or source URL');
  const sources = (row.sources?.length ? row.sources : [{site:row.site_code || 'CarGurus',price,link:row.link,listing_id:row.listing_id || vin}]).map(s => {
    const sourcePrice = numeric(s.price);
    if (s.price != null && (sourcePrice == null || sourcePrice <= 0)) throw Error('Invalid source price');
    return {...s, price:sourcePrice};
  });
  const best = sources.filter(s => s.price != null).sort((a,b) => a.price-b.price)[0];
  const edition = ({'Jet Appearance':'Jet Appearance Package','Special Edition':'Black Label Special Edition','Atmospheric Special Edition':'Black Label Atmospheric Special Edition'})[row.edition] || row.edition || '';
  return { listing_id: row.listing_id || vin || row.link, title: `${year} ${family.models[0].startsWith('Escalade') ? 'Cadillac' : 'Lincoln'} ${row.model} ${row.trim}${edition ? ' · ' + edition : ''}`,
    year, model: row.model, trim: row.trim, edition, fuel_type: 'gasoline', drivetrain: row.drivetrain,
    price:best?.price ?? price, mileage, vin, deal_rating: row.deal_rating || '', is_hot: false, posted_date: row.posted_date || '',
    city: row.city || '', distance: '', dealer: row.dealer || '', site_code: row.site_code || 'CarGurus',
    description: [row.description || '', row.drivetrain === 'Unknown' ? '' : row.drivetrain].filter(Boolean).join(' · '),
    link: best?.link || row.link, msrp: row.msrp || null, msrp_source: /cargurus/i.test(row.msrp_source || '') ? 'cargurus' : row.msrp_source || '', extra_sites: '',
    verified_at: row.verified_at || row.fetched_at, source_observed_at: row.source_observed_at || null,
    verification_method:row.verification_method || 'live_http', dealer_verified_at:row.dealer_verified_at || null, sources };
}
function deduplicate(rows) {
  const map = new Map();
  for (const row of rows) {
    const key = row.vin || row.link.split(/[?#]/)[0];
    const prev = map.get(key);
    if (!prev) { map.set(key, row); continue; }
    if (prev.year !== row.year || prev.model !== row.model || prev.trim !== row.trim) throw Error('Conflicting VIN identity: ' + key);
    if (!prev.edition && row.edition) { prev.edition = row.edition; prev.title = row.title; }
    const sources = new Map([...prev.sources,...row.sources].map(s => [s.site + '|' + s.link,s]));
    prev.sources = [...sources.values()];
    // The latest observed odometer is retained; asking prices follow the existing lowest-ask rule.
    if (row.verified_at > prev.verified_at) { prev.mileage = row.mileage; prev.verified_at = row.verified_at; }
    const priced = prev.sources.filter(s => s.price != null).sort((a,b) => a.price-b.price);
    if (priced.length) { prev.price = priced[0].price; prev.link = priced[0].link; }
    prev.site_code = [...new Set(prev.sources.map(s => s.site))].join(',');
  }
  return [...map.values()].sort((a,b) => a.year-b.year || (a.price??Infinity)-(b.price??Infinity) || a.vin.localeCompare(b.vin));
}
function main() {
  let html = fs.readFileSync(target,'utf8');
  const match = html.match(/const TABS = (.*);/);
  const tabs = JSON.parse(match[1]).filter(t => !families.some(f => f.slug === t.slug));
  let updatedAt = 0;
  for (const family of families) {
    const datasets = [family.file, ...(family.supplements || [])].map(file => JSON.parse(fs.readFileSync(path.join(root,'data',file),'utf8')));
    const raw = datasets.flatMap(data => Array.isArray(data) ? data : data.listings || data.rows);
    const rows = deduplicate(raw.map(r => normalize(r,family)));
    if (!rows.length) throw Error('No validated listings for ' + family.slug);
    const fetched = rows.map(r => r.verified_at).filter(Boolean).sort();
    updatedAt = Math.max(updatedAt, ...fetched.map(Date.parse));
    const warnings = ['Nationwide search snapshot; source pagination and availability limits mean this is not an exhaustive inventory. Asking prices exclude taxes and may depend on dealer conditions. No sold-auction data has been imported for this search.', ...(family.warningSummary ? [family.warningSummary] : datasets.flatMap(data => data.warnings || []))];
    tabs.push({...family, file:undefined, models:undefined, minYear:undefined, maxYear:undefined, supplements:undefined, warningSummary:undefined, saved_slug:null,
      scraped_at:fetched[0], warnings, rows, bat:[], snapshot:true});
    console.log(family.title + ': ' + rows.length + ' unique listings');
  }
  html = html.replace(match[0], () => 'const TABS = ' + JSON.stringify(tabs).replace(/</g,'\\u003c') + ';');
  html = html.replace(/const NOW_MS = \d+;/, () => `const NOW_MS = ${updatedAt};`);
  const date = new Intl.DateTimeFormat('en-CA', {timeZone:'America/Chicago',year:'numeric',month:'2-digit',day:'2-digit'}).format(updatedAt);
  html = html.replace(/Report updated \d{4}-\d{2}-\d{2}/, () => 'Report updated ' + date);
  fs.writeFileSync(target,html);
}
if (require.main === module) main();
module.exports = {numeric,validVin,normalize,deduplicate};
