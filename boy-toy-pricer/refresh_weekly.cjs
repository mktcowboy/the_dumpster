#!/usr/bin/env node
'use strict';
// Deterministic scheduled refresh: no AI services, prompts, or model credentials.
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { execFile } = require('node:child_process');
const { promisify } = require('node:util');
const exec = promisify(execFile);
const { validVin } = require('./update_suv_pricer.cjs');
const ROOT = __dirname;
const HTML = path.join(ROOT, 'Car-pricer.html');
const STATUS = path.join(ROOT, 'data', 'weekly-status.json');
const WARNING = 'Weekly refresh: ';
const SUPPORTED = new Set(['audi-rs6','mercedes-g63-amg','ford-f250-diesel-2020',
  'lamborghini-huracan-sto','ferrari-sf90-stradale','mercedes-e63-amg-wagon','mclaren-720s',
  'lexus-gx-550','mercedes-glc63-amg','range-rover-sport-p400-p530','land-rover-defender-110-2024',
  'lamborghini-urus','ferrari-812-all-variants','mercedes-amg-gt-2-door','ruf-porsche-all-models',
  'cadillac-escalade-2025','lincoln-navigator-2025']);
function tabsFromHtml(html) {
  const match = html.match(/const TABS = (.*);/);
  if (!match) throw Error('Embedded listings were not found');
  return JSON.parse(match[1]);
}
function counts(rows, key) {
  const result = new Map();
  for (const row of rows) result.set(key(row), (result.get(key(row)) || 0) + 1);
  return result;
}
function validateCandidate(tab, candidate, startedAt) {
  if (!SUPPORTED.has(tab.slug)) throw Error('No collector configured for this category');
  if (candidate.complete !== true) throw Error('Source collection incomplete; previous snapshot retained');
  if (!Array.isArray(candidate.sources) || !candidate.sources.length || candidate.sources.some(s => s.error))
    throw Error('Source evidence is missing or contains failures');
  const rows = candidate.rows;
  if (!Array.isArray(rows) || !rows.length) throw Error('Empty collection; previous snapshot retained');
  if (rows.length < Math.ceil(tab.rows.length * 0.65)) throw Error('Inventory fell by more than 35%; review required');
  const keys = new Set();
  const suv = /^(cadillac-escalade|lincoln-navigator)/.test(tab.slug);
  for (const row of rows) {
    if (!Number.isInteger(row.year) || row.year < 1900 || row.year > new Date(startedAt).getUTCFullYear() + 2)
      throw Error('Invalid model year');
    if (row.price !== null && !(Number.isFinite(row.price) && row.price > 0)) throw Error('Invalid asking price');
    if (row.mileage !== null && !(Number.isInteger(row.mileage) && row.mileage >= 0)) throw Error('Invalid odometer');
    if (!row.title || !/^https:\/\//.test(row.link || '')) throw Error('Missing vehicle title or source link');
    if (/\b(?:battery electric|all-electric|escalade\s+iql?)\b/i.test(row.title) || row.fuel_type === 'electric')
      throw Error('Electric vehicle outside collection scope');
    if (row.vin && (!validVin(row.vin) || row.vin !== row.vin.toUpperCase())) throw Error('Invalid VIN');
    const key = row.vin || row.link.split(/[?#]/)[0];
    if (keys.has(key)) throw Error('Duplicate vehicle');
    keys.add(key);
    const fetched = Date.parse(row.verified_at);
    if (!Number.isFinite(fetched) || fetched < Date.parse(startedAt) - 60000 || fetched > Date.now() + 60000)
      throw Error('Missing or stale retrieval timestamp');
    if (!Array.isArray(row.sources) || !row.sources.length) throw Error('Missing listing provenance');
    const prices = row.sources.map(s => s.price).filter(p => p !== null);
    if (prices.some(p => !Number.isFinite(p) || p <= 0)) throw Error('Invalid source asking price');
    if (prices.length && row.price !== Math.min(...prices)) throw Error('Lowest observed ask convention changed');
    if (suv && (row.fuel_type !== 'gasoline' || row.year < 2025 ||
        tab.slug.startsWith('lincoln') && row.year > 2027 || !row.trim ||
        !['AWD','4WD','RWD','Unknown'].includes(row.drivetrain))) throw Error('SUV scope or normalization failed');
  }
  if (suv) {
    // An aggregate count can hide a lost model year, wheelbase or V-Series query.
    for (const key of [r => String(r.year), r => `${r.year}|${r.model}`, r => r.trim === 'V-Series' ? 'V-Series' : 'other']) {
      const before = counts(tab.rows, key), after = counts(rows, key);
      for (const [group, n] of before) if ((after.get(group) || 0) < Math.max(1, Math.ceil(n * 0.5)))
        throw Error(`Coverage fell by more than 50% for ${group}; review required`);
    }
  }
  return rows;
}
function applyResult(tab, candidate, startedAt) {
  const baseWarnings = (tab.warnings || []).filter(w => !w.startsWith(WARNING));
  const entry = {slug:tab.slug,title:tab.title,attempted_at:startedAt,before:tab.rows.length,
    after:tab.rows.length,status:'retained',sources:candidate.sources || []};
  try {
    const rows = validateCandidate(tab, candidate, startedAt);
    const scrapedAt = rows.map(r => r.verified_at).sort()[0];
    Object.assign(entry, {status:'refreshed',after:rows.length});
    return {entry,tab:{...tab,rows,scraped_at:scrapedAt,
      warnings:[...(candidate.warnings || []), ...(tab.bat?.length ? ['Sold-auction history is retained from its earlier snapshot; this job refreshes active listings.'] : [])],
      weekly_refresh:{status:'refreshed',attempted_at:startedAt,last_success_at:scrapedAt}}};
  } catch (error) {
    entry.reason = error.message;
    return {entry,tab:{...tab,warnings:[...baseWarnings,`${WARNING}${error.message}. Data as of ${tab.scraped_at || 'the prior snapshot'}.`],
      weekly_refresh:{...tab.weekly_refresh,status:'retained',attempted_at:startedAt}}};
  }
}
function render(html, tabs, now) {
  let result = html.replace(/const TABS = (.*);/, () => 'const TABS = ' + JSON.stringify(tabs).replace(/</g,'\\u003c') + ';');
  if (now) {
    result = result.replace(/const NOW_MS = \d+;/, () => `const NOW_MS = ${Date.parse(now)};`);
    const date = new Intl.DateTimeFormat('en-CA',{timeZone:'America/Chicago',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(now));
    result = result.replace(/Report updated \d{4}-\d{2}-\d{2}/, () => 'Report updated ' + date);
  }
  return result;
}
async function collectTab(tab, temporary) {
  if (/^(cadillac-escalade|lincoln-navigator)/.test(tab.slug)) return require('./collect_suv_weekly.cjs').collect(tab);
  const input = path.join(temporary,tab.slug+'.input.json'), output = path.join(temporary,tab.slug+'.result.json');
  fs.writeFileSync(input,JSON.stringify(tab));
  await exec(process.env.CAR_PRICER_PYTHON || 'python3', [path.join(ROOT,'collect_car_search.py'),
    '--input',input,'--output',output,'--timeout','480'],
  {cwd:path.dirname(ROOT),timeout:510000,maxBuffer:2*1024*1024,windowsHide:true});
  return JSON.parse(fs.readFileSync(output,'utf8'));
}
async function main() {
  const args = process.argv.slice(2), only = args.includes('--only') ? args[args.indexOf('--only')+1] : null;
  const dryRun = args.includes('--dry-run');
  const html = fs.readFileSync(HTML,'utf8'), tabs = tabsFromHtml(html), startedAt = new Date().toISOString();
  if (only && !tabs.some(t => t.slug === only)) throw Error('Unknown category: '+only);
  const temporary = fs.mkdtempSync(path.join(os.tmpdir(),'car-pricer-weekly-'));
  const resultTabs = tabs.slice(), entries = [];
  const queue = tabs.map((tab,index) => ({tab,index})).filter(({tab}) => Array.isArray(tab.rows) && !tab.live && (!only || tab.slug === only));
  try {
    async function worker() {
      while (queue.length) {
        const {tab,index} = queue.shift();
        let candidate;
        try { candidate = await collectTab(tab,temporary); }
        catch (error) { candidate = {complete:false,rows:[],sources:[{error:`Collector failed (${error.code || error.name || 'unknown error'}); previous data retained`}]}; }
        const {tab:updated,entry} = applyResult(tab,candidate,startedAt);
        resultTabs[index] = updated; entries.push(entry);
        console.log(`${entry.slug}: ${entry.status} (${entry.before} -> ${entry.after})${entry.reason ? ' — '+entry.reason : ''}`);
      }
    }
    await Promise.all([worker(),worker()]);
    const refreshed = entries.filter(e => e.status === 'refreshed').length;
    const status = {schema_version:1,started_at:startedAt,finished_at:new Date().toISOString(),
      status:refreshed === entries.length ? 'complete' : refreshed ? 'partial' : 'failed',
      refreshed,retained:entries.length-refreshed,tabs:entries.sort((a,b) => a.slug.localeCompare(b.slug))};
    if (!dryRun) {
      fs.writeFileSync(STATUS,JSON.stringify(status,null,2)+'\n');
      // Never replace the published page when every source fails.
      if (refreshed) fs.writeFileSync(HTML,render(html,resultTabs,startedAt));
    }
    console.log(JSON.stringify({status:status.status,refreshed,retained:status.retained,dry_run:dryRun}));
    if (!refreshed) process.exitCode = 1;
  } finally {
    const resolved = path.resolve(temporary);
    if (path.dirname(resolved) !== path.resolve(os.tmpdir()) || !path.basename(resolved).startsWith('car-pricer-weekly-'))
      throw Error('Temporary cleanup path is outside the expected directory');
    fs.rmSync(resolved,{recursive:true,force:true});
  }
}
if (require.main === module) main().catch(error => {console.error(error.message);process.exitCode=1;});
module.exports = {SUPPORTED,tabsFromHtml,validateCandidate,applyResult,render};
