'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {SUPPORTED,tabsFromHtml,validateCandidate,applyResult,render} = require('./refresh_weekly.cjs');
const html = fs.readFileSync(path.join(__dirname,'Car-pricer.html'),'utf8');
const tabs = tabsFromHtml(html);
const now = new Date().toISOString();
function row(i=1,overrides={}) {
  return {year:2025,title:'2025 Audi RS6',vin:'',price:100000,mileage:1000,link:`https://example.test/${i}`,
    verified_at:now,sources:[{price:100000,link:`https://example.test/${i}`,fetched_at:now}],...overrides};
}
function fixture(rows=[row()]) {
  return {slug:'audi-rs6',title:'Audi RS6',scraped_at:'2026-01-01T00:00:00Z',rows,
    warnings:['Earlier source limit'],bat:[{price:80000,year:2024}]};
}
function candidate(rows=[row()]) { return {complete:true,rows,sources:[{url:'https://example.test/search',fetched_at:now}],warnings:['Nationwide sample']}; }
test('every current car category has a weekly collector',()=>{
  assert.equal(tabs.length,17);
  assert.deepEqual(new Set(tabs.map(t=>t.slug)),SUPPORTED);
});
test('failed and partial collection preserves every old row, timestamp, and sold record',()=>{
  for(const value of [{complete:false,rows:[]}, {...candidate(),sources:[{error:'HTTP 403'}]},candidate([])]) {
    const old=fixture(); const result=applyResult(old,value,now);
    assert.equal(result.entry.status,'retained');
    assert.strictEqual(result.tab.rows,old.rows); assert.strictEqual(result.tab.bat,old.bat);
    assert.equal(result.tab.scraped_at,old.scraped_at);
    assert.match(result.tab.warnings.at(-1),/Weekly refresh:/);
    assert.equal(old.warnings.length,1,'does not mutate prior input');
    const retry=applyResult(result.tab,value,now);
    assert.equal(retry.tab.warnings.length,2,'does not accumulate duplicate failure warnings');
  }
});
test('successful collection updates active records and preserves auction history and tab settings',()=>{
  const old={...fixture(),saved_slug:'rs6',url:'https://example.test/search'};
  const next=applyResult(old,candidate([row(2)]),now);
  assert.equal(next.entry.status,'refreshed');assert.equal(next.tab.scraped_at,now);
  assert.strictEqual(next.tab.bat,old.bat);assert.equal(next.tab.saved_slug,old.saved_slug);
  assert.equal(next.tab.url,old.url);assert.match(next.tab.warnings.at(-1),/Sold-auction history/);
  assert.equal(next.tab.weekly_refresh.last_success_at,now);
});
test('severe inventory loss does not silently erase the prior collection',()=>{
  const old=fixture(Array.from({length:10},(_,i)=>row(i)));
  assert.throws(()=>validateCandidate(old,candidate([row()]),now),/35%/);
});
test('bad normalized facts, duplicate cars, fake freshness and changed price convention are rejected',()=>{
  for(const change of [{year:2025.5},{price:0},{mileage:-1},{mileage:1.5},{vin:'INVALID'},
    {fuel_type:'electric'},{link:'javascript:alert(1)'},{verified_at:'2025-01-01'},
    {sources:[]},{sources:[{price:99000}]},{sources:[{price:'100000'}]}])
    assert.throws(()=>validateCandidate(fixture(),candidate([row(1,change)]),now),JSON.stringify(change));
  assert.throws(()=>validateCandidate(fixture(),candidate([row(),row()]),now),/Duplicate/);
  assert.doesNotThrow(()=>validateCandidate(fixture(),candidate([row(1,{price:null,mileage:null,sources:[{price:null}]})]),now));
});
test('SUV collection cannot lose a year or wheelbase behind a healthy aggregate count',()=>{
  const old=tabs.find(t=>t.slug==='lincoln-navigator-2025');
  const fresh=old.rows.map(r=>({...r,verified_at:now}));
  assert.doesNotThrow(()=>validateCandidate(old,candidate(fresh),now));
  assert.throws(()=>validateCandidate(old,candidate(fresh.filter(r=>r.year!==2025)),now),/Coverage/);
});
test('safe HTML embedding preserves dollar sequences and cannot introduce a script closing tag',()=>{
  const old='const TABS = [];\nconst NOW_MS = 123;\nReport updated 2026-01-01';
  const tab=fixture([row(1,{description:"Literal $& $` $\u0027 </script>"})]);
  const out=render(old,[tab],now);
  assert.deepEqual(tabsFromHtml(out),[tab]);assert.ok(!out.includes('</script>'));
  assert.ok(out.includes('const NOW_MS = '+Date.parse(now)));
  assert.equal(render(out,[tab],now),out);
});
