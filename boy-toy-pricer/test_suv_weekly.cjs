'use strict';
const assert = require('node:assert/strict');
const {test} = require('node:test');
const {collect,normalizeTile,explicitEdition,initialUrls,FAMILIES,sourceKey,readPage} = require('./collect_suv_weekly.cjs');
const tab = {slug:'cadillac-escalade-2025',rows:[]};
const url = 'https://www.cargurus.com/Cars/l-Used-2025-Cadillac-Escalade-c33679';
const stamp = '2026-12-14T12:00:00.000Z';
function tile(overrides = {}) {
  return {id:450575046,vin:'1GYS9ARL1SR185329',ontologyDto:{makeName:'Cadillac',modelName:'Escalade',carYear:2025,trimName:'Luxury 4WD'},
    fuelDto:{type:'Gasoline'},localizedDrivetrain:'Four-Wheel Drive',priceDto:{current:72448,pricePlusFees:72869},mileage:{value:39357,unit:'MILES'},...overrides};
}
function page(rows) {return {url,fetched_at:stamp,tiles:rows.map(data=>({data})),pageCount:100,totalListings:2400};}
test('SUV weekly scopes keep gasoline identities, null mileage and exact editions',()=>{
  const row = normalizeTile(tile(),page([]),FAMILIES[tab.slug]);
  assert.equal(row.trim,'Luxury');assert.equal(row.price,72448);assert.equal(row.sources[0].price_with_fees,72869);
  assert.equal(row.source_observed_at,null);assert.equal(row.verified_at,stamp);
  assert.equal(normalizeTile(tile({mileage:{value:39357,unit:'KILOMETERS'}}),page([]),FAMILIES[tab.slug]).mileage,null);
  assert.equal(normalizeTile(tile({fuelDto:{type:'Electric'}}),page([]),FAMILIES[tab.slug]),null);
  assert.equal(normalizeTile(tile({ontologyDto:{...tile().ontologyDto,modelName:'Escalade IQ'}}),page([]),FAMILIES[tab.slug]),null);
  assert.equal(explicitEdition(['Appearance Package'],'Reserve'),'');
  assert.equal(explicitEdition(['Jet Appearance Package'],'Reserve'),'Jet Appearance Package');
  assert.equal(explicitEdition(['Special Edition Package'],'Black Label'),'Black Label Special Edition');
  assert.equal(explicitEdition(['Black Label Atmospheric Special Edition'],'Black Label'),'Black Label Atmospheric Special Edition');
});
test('all Navigator years have configured live collection; SEO aliases deduplicate',()=>{
  const urls=initialUrls({slug:'lincoln-navigator-2025',rows:[]});
  for(const year of [2025,2026,2027])assert.ok(urls.some(u=>u.includes(`-${year}-`)));
  assert.equal(sourceKey(url),sourceKey(url.replace('Escalade-c','Escalade-Luxury-c')));
  assert.throws(()=>sourceKey('https://example.org/Cars/l-Used-2025-Cadillac-Escalade-c33679'));
});
test('successful sampled collection deduplicates VINs without claiming full inventory',async()=>{
  const result=await collect(tab,{urls:[url],page:async()=>page([tile(),tile()])});
  assert.equal(result.rows.length,1);assert.equal(result.complete,true);
  assert.match(result.coverage,/not exhaustive/);
  assert.equal(result.sources[0].page_count,100);
});
test('failed source and invalid in-scope price cannot produce a complete result',async()=>{
  const second=url.replace('c33679','c33680');
  const result=await collect(tab,{urls:[url,second],page:async u=>{if(u===second)throw Error('HTTP 403');return page([tile()]);}});
  assert.equal(result.rows.length,1);assert.equal(result.complete,false);assert.equal(result.sources.filter(s=>s.error).length,1);
  const bad=await collect(tab,{urls:[url],page:async()=>page([tile(),tile({id:2,priceDto:{current:-100}})])});
  assert.equal(bad.complete,false);assert.equal(bad.sources[0].invalid_records,1);
});
test('bounded discovery and complete outage preserve failure evidence',async()=>{
  const capped=await collect(tab,{urls:[url],maxPages:1,page:async()=>page([tile({ontologyDto:{...tile().ontologyDto,entityId:'t112421'}})])});
  assert.equal(capped.complete,false);assert.ok(capped.sources.some(s=>/safety limit/.test(s.error||'')));
  const outage=await collect(tab,{urls:[url],page:async()=>{throw Error('timeout');}});
  assert.equal(outage.complete,false);assert.equal(outage.rows.length,0);
});
test('one bounded retry recovers server failures but does not retry access denial',async()=>{
  let requests=0;
  const result=await readPage(url,async()=>{
    requests++;
    return requests===1 ? {ok:false,status:503} : {ok:true,status:200,url,text:async()=>'<script>window.__remixContext = {"state":{"loaderData":{"search":{"search":{"tiles":[]}}}}};</script>'};
  });
  assert.equal(result.attempts,2);assert.equal(requests,2);
  requests=0;
  await assert.rejects(readPage(url,async()=>{requests++;return {ok:false,status:403};}),/HTTP 403/);
  assert.equal(requests,1);
});
