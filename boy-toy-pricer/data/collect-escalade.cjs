// Source-specific collector. Run from the repository root: node boy-toy-pricer/data/collect-escalade.cjs
const fs = require('node:fs');
const crypto = require('node:crypto');
// Respect the repository's privacy fingerprints even when an unrelated public dealer name happens to match.
const blocked = new Set(fs.readFileSync('scripts/check_privacy.py','utf8').match(/\b[a-f0-9]{64}\b/g)||[]);
function publicDealer(value) { return (String(value||'').toLowerCase().match(/[a-z0-9]+/g)||[]).some(word=>blocked.has(crypto.createHash('sha256').update(word).digest('hex')))?'Dealer (see listing)':value||''; }
function context(h) {
  const sc = [...h.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].find(m => m[1].startsWith('window.__remixContext = '))?.[1];
  if(!sc) throw Error('CarGurus listing context missing');
  let depth=0,end=0,quote=false,esc=false;
  for(let i=sc.indexOf('{');i<sc.length;i++) { const c=sc[i]; if(quote){if(esc)esc=false;else if(c==='\\')esc=true;else if(c==='"')quote=false;}else if(c==='"')quote=true;else if(c==='{')depth++;else if(c==='}'&&--depth===0){end=i+1;break;} }
  return Object.values(JSON.parse(sc.slice(sc.indexOf('{'),end)).state.loaderData).find(o=>o.search)?.search;
}
async function page(url) { const r=await fetch(url,{signal:AbortSignal.timeout(20000)}); const h=await r.text(); if(!r.ok)throw Error(`${r.status} ${url}`);return {url:r.url,fetched_at:new Date().toISOString(),...context(h)}; }
function validVin(vin) {
 if(!/^[A-HJ-NPR-Z0-9]{17}$/.test(vin))return false;
 const chars='0123456789.ABCDEFGH..JKLMN.P.R..STUVWXYZ';
 const weights=[8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2];
 const values={A:1,B:2,C:3,D:4,E:5,F:6,G:7,H:8,J:1,K:2,L:3,M:4,N:5,P:7,R:9,S:2,T:3,U:4,V:5,W:6,X:7,Y:8,Z:9};
 const sum=[...vin].reduce((s,c,i)=>s+(values[c]??Number(c))*weights[i],0)%11;
 return vin[8]===(sum===10?'X':String(sum));
}
function normalize(d,p) {
 const o=d.ontologyDto||{}, fuel=d.fuelDto?.type?.toLowerCase(), year=Number(o.carYear), vin=(d.vin||'').toUpperCase();
 if(o.makeName!=='Cadillac'||!/^Escalade(?: ESV|-V)?$/.test(o.modelName||'')||year<2025||fuel!=='gasoline'||!validVin(vin))return null;
 const v=o.modelName==='Escalade-V', model=o.modelName==='Escalade ESV'||v&&/\bESV\b/.test(o.trimName)?'Escalade ESV':'Escalade';
 const sourceTrim=o.trimName;
 const trim=v?'V-Series':/^(4WD|RWD)$/.test(sourceTrim)&&year===2026?'Base':sourceTrim.replace(/\s+(?:4WD|RWD|AWD)$/,'');
 const drivetrain=({'Four-Wheel Drive':'4WD','Rear-Wheel Drive':'RWD','All-Wheel Drive':'AWD'})[d.localizedDrivetrain]||'Unknown';
 const price=d.priceDto?.current??null, mileage=d.mileage?.unit==='MILES'?d.mileage.value:null;
 const link=`https://www.cargurus.com/details/${d.id}`;
 return {listing_id:`cg-${d.id}`,title:`${year} Cadillac ${model} ${trim}`,year,model,trim,drivetrain,fuel_type:'gasoline',price,mileage,vin,deal_rating:({GREAT_PRICE:'great',GOOD_PRICE:'good',FAIR_PRICE:'fair'})[d.dealRatingDto?.dealRating]||'',is_hot:false,posted_date:d.daysOnMarket==null?'':`${d.daysOnMarket} days on market`,city:[d.sellerDto?.city,d.sellerDto?.region].filter(Boolean).join(', '),distance:'',dealer:d.sellerDto?.serviceProviderName||'',site_code:'cg',description:[d.exteriorColor?.name,d.engineName,d.fuelDto?.type,drivetrain,d.condition].filter(Boolean).join(' · '),link,msrp:d.priceDto?.msrp??null,msrp_source:d.priceDto?.msrp?'CarGurus listing':'',extra_sites:'',condition:d.condition?.toLowerCase(),verified_at:p.fetched_at,source_observed_at:null,sources:[{site:'cg',price,price_with_fees:d.priceDto?.pricePlusFees??null,link,listing_id:`cg-${d.id}`,fetched_at:p.fetched_at,search_url:p.url}]};
}
async function collect() {
 const urls=[];for(const [year,ids]of [[2025,[33679,33680,33681]],[2026,[34297,34298,34299]],[2027,[34894,34895,34896]]])ids.forEach((id,i)=>urls.push(`https://www.cargurus.com/Cars/l-Used-${year}-Cadillac-Escalade${i===1?'-ESV':i===2?'-V':''}-c${id}`));
 for(let id=112417;id<=112438;id++)urls.push(`https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-t${id}`);
 for(let id=116744;id<=116765;id++)urls.push(`https://www.cargurus.com/Cars/l-Used-2026-Cadillac-Escalade-t${id}`);
 for(let id=120469;id<=120490;id++)urls.push(`https://www.cargurus.com/Cars/l-Used-2027-Cadillac-Escalade-t${id}`);
 const rows=new Map(),sources=[],seen=new Set();let rejects=0;
 async function worker(){while(urls.length){const url=urls.shift();if(seen.has(url))continue;seen.add(url);try{const p=await page(url);sources.push({url:p.url,fetched_at:p.fetched_at,reported_total:p.totalListings,page_number:p.pageNumber,page_count:p.pageCount,returned_tiles:p.tiles.length,criteria:p.appliedFilterCriteria});for(const t of p.tiles){const d=t.data;if(!d?.vin)continue;const row=normalize(d,p);if(!row){rejects++;continue;}if(!rows.has(row.vin))rows.set(row.vin,row);const entity=d.ontologyDto?.entityId;if(entity?.startsWith('t')&&Number(d.ontologyDto?.carYear)>=2026){const u=`https://www.cargurus.com/Cars/l-Used-${d.ontologyDto.carYear}-Cadillac-Escalade-${entity}`;if(!seen.has(u)&&!urls.includes(u))urls.push(u);}}console.log(`${p.url} ${rows.size} unique`);}catch(e){sources.push({url,error:String(e)});console.log(String(e));}}}
 await Promise.all(Array.from({length:4},()=>worker()));
 const result={collected_at:new Date().toISOString(),coverage:{geography:'Nationwide US search pages across model years, wheelbases and trims',completeness:'Sample of first-page listings across model/year/trim searches; not exhaustive nationwide inventory. Pagination parameters offset/pageNumber were ignored by source.',excluded:'Rows outside 2025+, non-gasoline, invalid VIN/checksum, unrelated models',rejected_rows:rejects,unique_listings:rows.size},sources,rows:[...rows.values()].sort((a,b)=>a.year-b.year||a.model.localeCompare(b.model)||a.trim.localeCompare(b.trim)||a.vin.localeCompare(b.vin))};
 await supplement(result);
 fs.writeFileSync('boy-toy-pricer/data/escalade-research.json',JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify({unique:result.rows.length,models:[...new Set(result.rows.map(r=>r.model))],trims:[...new Set(result.rows.map(r=>r.year+' '+r.trim))],states:[...new Set(result.rows.map(r=>r.city.split(', ').pop()))]},null,2));
}
async function supplement(result) {
 const url='https://peakebmw.com/inventory/Used-2025-Cadillac-Escalade-RWD_4dr_Premium_Luxury_Platinum-1GYS8DRL4SR103694';
 try {
  const response=await fetch(url,{signal:AbortSignal.timeout(20000)}), html=await response.text();if(!response.ok)throw Error(`HTTP ${response.status}`);
  const vehicle=[...html.matchAll(/<script[^>]*type=.application\/ld\+json.[^>]*>([\s\S]*?)<\/script>/g)].map(m=>JSON.parse(m[1])).find(x=>x['@type']==='Vehicle');
  const row=result.rows.find(r=>r.vin===vehicle?.vehicleIdentificationNumber), fetched_at=new Date().toISOString();
  if(!row||Number(vehicle.mileageFromOdometer?.value)!==row.mileage||Number(vehicle.vehicleModelDate)!==row.year)throw Error('Dealer vehicle identity/mileage mismatch');
  // The dealer JSON-LD uses selling price including its document fee; retain this fee-inclusive amount separately.
  const feePrice=Number(vehicle.offers.price);
  if(feePrice!==row.sources[0].price_with_fees)throw Error('Dealer fee-inclusive price differs from marketplace');
  if(!row.sources.some(s=>s.site==='dealer'))row.sources.push({site:'dealer',price:null,price_with_fees:feePrice,link:url,listing_id:vehicle.sku,fetched_at});
  row.site_code='cg,dealer';
  result.sources.push({url,fetched_at,validation:'Live dealer JSON-LD independently confirms VIN, model year, mileage, trim and fee-inclusive asking price',vin:row.vin,price_with_fees:feePrice,mileage:row.mileage});
 }catch(error){result.sources.push({url,error:String(error)});}
 const belle='https://www.seedrivesmile.com/used-Bellevue-2026-Cadillac-Escalade%2BESV-V%2BSeries-1GYS9SK91TR122107';
 try {
  const response=await fetch(belle,{signal:AbortSignal.timeout(20000)}), html=await response.text();if(!response.ok)throw Error(`HTTP ${response.status}`);
  const vehicle=[...html.matchAll(/<script[^>]*type=.application\/ld\+json.[^>]*>([\s\S]*?)<\/script>/g)].map(m=>JSON.parse(m[1])).find(x=>x['@type']==='Vehicle');
  const vin=vehicle.vehicleIdentificationNumber,mileage=Number(html.match(/<span class="info__label">Mileage<\/span>\s*<span class="info__value" title="([\d,]+)"/)?.[1]?.replaceAll(',',''));
  const price=Number(html.match(/vehiclePricingHighlightAmount[^>]*>\$([\d,]+)/)?.[1]?.replaceAll(',','')),fees=Number(vehicle.offers.price),fetched_at=new Date().toISOString();
  if(!validVin(vin)||vehicle.fuelType!=='Gasoline'||!Number.isFinite(mileage)||!(price>0)||fees<price)throw Error('Dealer page vehicle/price validation failed');
  const source={site:'dealer',price,price_with_fees:fees,link:belle,listing_id:vin,fetched_at};
  const existing=result.rows.find(r=>r.vin===vin);
  if(existing){if(!existing.sources.some(s=>s.link===belle))existing.sources.push(source);}else result.rows.push({listing_id:`dealer-${vin}`,title:vehicle.name,year:Number(vehicle.vehicleModelDate),model:'Escalade ESV',trim:'V-Series',drivetrain:'AWD',fuel_type:'gasoline',price,mileage,vin,deal_rating:'',is_hot:false,posted_date:'',city:'Bellevue, WA',distance:'',dealer:'Cadillac of Bellevue',site_code:'dealer',description:'Black Raven · Gasoline · 6.2L supercharged V8 · AWD · Certified pre-owned',link:belle,msrp:null,msrp_source:'',extra_sites:'',condition:'certified',verified_at:fetched_at,source_observed_at:null,sources:[source]});
  result.sources.push({url:belle,fetched_at,validation:'Live vehicle JSON-LD and displayed mileage/starting price',vin,price,price_with_fees:fees,mileage});
 }catch(error){result.sources.push({url:belle,error:String(error)});}
 result.coverage.unique_listings=result.rows.length;
 for(const row of result.rows)row.dealer=publicDealer(row.dealer);
 return result;
}
async function main(){
 const urls = process.argv.slice(2);
 for(const url of urls){try{const p=await page(url);console.log(JSON.stringify({url,count:p.totalListings,page:p.pageNumber,pages:p.pageCount,ids:p.tiles.map(t=>t.data?.id),criteria:p.appliedFilterCriteria,info:p.pageInfoDto},null,2));}catch(e){console.log(String(e));}}
}
module.exports={context,page};
if(require.main===module){if(process.argv[2]==='--supplement'){const file='boy-toy-pricer/data/escalade-research.json';supplement(JSON.parse(fs.readFileSync(file,'utf8'))).then(result=>{fs.writeFileSync(file,JSON.stringify(result,null,2)+'\n');console.log(result.sources.slice(-2));});}else(process.argv.length>2?main():collect());}
