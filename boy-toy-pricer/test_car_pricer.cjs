// Run with: node boy-toy-pricer/test_car_pricer.cjs
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const vm = require('node:vm');
const { test } = require('node:test');
const { numeric, validVin, normalize, deduplicate } = require('./update_suv_pricer.cjs');

const html = fs.readFileSync(path.join(__dirname, 'Car-pricer.html'), 'utf8');
const script = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
new vm.Script(script); // Include initialization code in the syntax check.
// Exercise production functions without network requests, timers or page initialization.
const noop = () => {};
const element = () => ({ hidden: false, addEventListener: noop, classList: { add: noop, remove: noop } });
const context = vm.createContext({
  console, URLSearchParams, Intl, Date,
  location: { protocol: 'file:', hostname: '' },
  document: { getElementById: element },
  setInterval: noop, clearInterval: noop, setTimeout: noop, clearTimeout: noop,
  fetch: () => new Promise(() => {}),
});
vm.runInContext(script.split('// ---------- init ----------')[0], context);
const read = expression => vm.runInContext(expression, context);
const tabs = read('TABS').filter(t => !t.live);
const added = tabs.filter(t => /escalade|navigator/i.test(t.title));
function localArray(value) { return JSON.parse(JSON.stringify(value)); }
const escaladeFamily = { models: ['Escalade', 'Escalade ESV'], minYear: 2025 };
const navigatorFamily = { models: ['Navigator', 'Navigator L'], minYear: 2025, maxYear: 2027 };
function fixtureVin(year = 2025, sequence = 1, prefix = '1GYS9DRL') {
  const codes = {2025: 'S', 2026: 'T', 2027: 'V'};
  const vin = [...`${prefix}0${codes[year]}R${String(sequence).padStart(6, '0')}`];
  const values = {A:1,B:2,C:3,D:4,E:5,F:6,G:7,H:8,J:1,K:2,L:3,M:4,N:5,P:7,R:9,S:2,T:3,U:4,V:5,W:6,X:7,Y:8,Z:9};
  const weights = [8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2];
  const remainder = vin.reduce((sum, c, i) => sum + (values[c] ?? Number(c)) * weights[i], 0) % 11;
  vin[8] = remainder === 10 ? 'X' : String(remainder);
  return vin.join('');
}
function listingFixture(overrides = {}) {
  return { title: '2025 Cadillac Escalade Sport', model: 'Escalade', year: 2025, fuel_type: 'gasoline',
    trim: 'Sport', drivetrain: '4WD', price: '$100,000', mileage: '1,234', vin: fixtureVin(),
    link: 'https://example.com/listing/1', verified_at: '2026-12-14T12:00:00Z', ...overrides };
}

test('import normalization rejects bad identity and retains unknown odometer values', () => {
  const row = normalize(listingFixture({ vin: fixtureVin().toLowerCase() }), escaladeFamily);
  assert.equal(row.price, 100000);
  assert.equal(row.mileage, 1234);
  assert.equal(row.vin, fixtureVin());
  assert.ok(validVin(row.vin));
  assert.equal(numeric(''), null);
  assert.equal(normalize(listingFixture({ mileage: null }), escaladeFamily).mileage, null);
  for (const change of [
    { year: 2024 }, { year: 2025.5, vin: '' }, { year: 2026 }, { model: 'Escalade IQ' },
    { fuel_type: 'electric' }, { title: '2025 Cadillac Escalade IQ' },
    { vin: fixtureVin().slice(0, 8) + (fixtureVin()[8] === '0' ? '1' : '0') + fixtureVin().slice(9) },
    { mileage: -1 }, { mileage: 1.5 }, { price: 0 }, { price: -100 },
  ]) assert.throws(() => normalize(listingFixture(change), escaladeFamily), JSON.stringify(change));
});

test('Navigator importer accepts 2025 through 2027 and excludes older or later years', () => {
  for (const model of navigatorFamily.models) for (const year of [2025, 2026, 2027]) {
    const vin = fixtureVin(year, year - 2024, '5LMJJ2LG');
    const row = normalize(listingFixture({ model, year, vin, trim: 'Reserve',
      title: `${year} Lincoln ${model} Reserve` }), navigatorFamily);
    assert.equal(row.year, year);
    assert.equal(row.model, model);
    assert.ok(validVin(row.vin));
  }
  for (const year of [2024, 2028]) assert.throws(() => normalize(listingFixture({
    model: 'Navigator', trim: 'Reserve', year, vin: '', title: `${year} Lincoln Navigator Reserve`,
  }), navigatorFamily), /Out-of-scope/);
});

test('dedup merges source asks, newer odometer and rejects conflicting VIN identities', () => {
  const first = normalize(listingFixture({ price: 100000, site_code: 'Cars.com' }), escaladeFamily);
  const later = normalize(listingFixture({ price: 99000, mileage: 1450, link: 'https://example.org/car/1',
    site_code: 'CarGurus', verified_at: '2026-12-14T13:00:00Z' }), escaladeFamily);
  const merged = deduplicate([first, later]);
  assert.equal(merged.length, 1);
  assert.equal(merged[0].price, 99000);
  assert.equal(merged[0].mileage, 1450);
  assert.equal(merged[0].sources.length, 2);
  assert.equal(merged[0].link, later.link);
  assert.throws(() => deduplicate([first, { ...later, model: 'Escalade ESV' }]), /Conflicting VIN/);
  const alreadyMerged = normalize(listingFixture({ sources: [
    { site: 'Cars.com', price: 100000, link: 'https://example.com/listing/1' },
    { site: 'CarGurus', price: 98000, link: 'https://example.org/car/1' },
  ] }), escaladeFamily);
  assert.equal(deduplicate([alreadyMerged])[0].price, 98000, 'single input with multiple source asks follows the same lowest-ask rule');
});

test('structured trim categories are exact and grouped filters use union then intersection', () => {
  context.categoryRows = ['Luxury', 'Premium Luxury', 'Sport', 'Premium Luxury Platinum', 'Sport Platinum', 'V-Series'].map((trim, i) => ({
    title: `2025 Cadillac Escalade ${trim}`, description: 'Luxury premium warranty package',
    model: i % 2 ? 'Escalade ESV' : 'Escalade', trim, fuel_type: 'gasoline', drivetrain: i % 2 ? 'RWD' : '4WD',
    year: 2025, price: 90000 + i * 1000, mileage: 1000,
  }));
  read('categoryRows.forEach(prepRow)');
  assert.deepEqual(localArray(read('categoryRows.map(r => r._specs.filter(s => SPEC_GROUP[s] === "trim"))')),
    [['Luxury'], ['Premium Luxury'], ['Sport'], ['Premium Luxury Platinum'], ['Sport Platinum'], ['V-Series']]);
  read('globalThis.categoryTab = {rows:categoryRows,_state:newState(false)}; categoryTab._state.filters.specs = ["Sport", "Premium Luxury", "Escalade ESV"]');
  assert.deepEqual(localArray(read('visibleRows(categoryTab).map(r => r.trim)')), ['Premium Luxury']);
  read('categoryTab._state.filters.specs = ["Sport", "Premium Luxury"]');
  assert.equal(read('visibleRows(categoryTab).length'), 2);
});

test('SUV OLS retains identifiable trim effects when drivetrain repeats a trim category', () => {
  context.suvSynthetic = Array.from({ length: 96 }, (_, i) => {
    const trimIndex = i % 3;
    const model = Math.floor(i / 3) % 2 ? 'Escalade ESV' : 'Escalade';
    const mileage = (i * 1379) % 42000;
    return { title: `2025 Cadillac ${model} ${['Sport', 'Premium Luxury', 'V-Series'][trimIndex]}`,
      model, trim: ['Sport', 'Premium Luxury', 'V-Series'][trimIndex], fuel_type: 'gasoline',
      drivetrain: trimIndex === 2 ? 'AWD' : '4WD', year: 2025, mileage,
      price: Math.exp(11 + [0, 0.05, 0.4][trimIndex] + (model.includes('ESV') ? 0.03 : 0) - mileage / 10000 * 0.04) };
  });
  read('suvSynthetic.forEach(prepRow); globalThis.suvFitted = buildModel(suvSynthetic)');
  assert.ok(read('suvFitted'), 'perfectly repeated trim/drivetrain columns do not disable the market model');
  assert.ok(Math.abs(read('suvFitted.r2') - 1) < 1e-9);
  for (const row of context.suvSynthetic) assert.ok(Math.abs(context.suvFitted.predict(row) / row.price - 1) < 1e-7);
});

test('SUV calculator offers mutually exclusive category choices and a single reference per group', () => {
  assert.ok(context.suvFitted, 'SUV synthetic market fitted');
  const controls = new Map();
  const analysis = {
    innerHTML: '',
    querySelector(selector) {
      if (!controls.has(selector)) controls.set(selector, { value: selector === '[data-calc=year]' ? '2025' : '', dataset: {}, addEventListener: noop });
      return controls.get(selector);
    },
    querySelectorAll: () => [],
  };
  context.radioTab = {
    snapshot: true, slug: 'suv-radio-fixture', rows: context.suvSynthetic,
    _model: context.suvFitted, _state: read('newState(false)'), _panel: { querySelector: () => analysis },
  };
  context.savedUpdateCalc = read('updateCalc');
  context.savedRenderYearSummary = read('renderYearSummary');
  try {
    read('updateCalc = () => {}; renderYearSummary = () => {}; renderAnalysis(radioTab)');
  } finally {
    read('updateCalc = savedUpdateCalc; renderYearSummary = savedRenderYearSummary');
  }
  const radios = [...analysis.innerHTML.matchAll(/<input type="radio" name="([^"]+)" data-calc-spec="([^"]*)"([^>]*)>/g)];
  assert.ok(radios.length >= 4, 'trim and body categories are represented');
  const groups = new Set(radios.map(r => r[1]));
  for (const group of groups) {
    const choices = radios.filter(r => r[1] === group);
    assert.equal(choices.filter(r => /\bchecked\b/.test(r[3])).length, 1, group);
    assert.equal(choices.filter(r => r[2] === '').length, 1, 'exactly one category reference');
  }
  assert.ok(!/<input type="checkbox"[^>]*data-calc-spec="(?:Sport|V-Series|Premium Luxury|Escalade ESV)"/.test(analysis.innerHTML));
});

test('all searches remain present and untouched snapshots retain their original facts', () => {
  const original = {
    'Audi RS6': 144, 'Mercedes G63 AMG': 846, 'Ford F250 Diesel 2020+': 3909,
    'Lamborghini Huracan STO': 63, 'Ferrari SF90 Stradale': 66,
    'Mercedes E63 AMG Wagon': 70, 'McLaren 720S': 141, 'Lexus GX 550': 1574,
    'Mercedes GLC63 AMG': 172, 'Range Rover Sport P400/P530': 1955,
    'Land Rover Defender 110 2024+': 187, 'Lamborghini Urus': 769,
    'Ferrari 812 (all variants)': 281, 'Mercedes AMG GT (2-door)': 537,
    'RUF Porsche (all models)': 4,
  };
  for (const [title, count] of Object.entries(original)) {
    const tab = tabs.find(t => t.title === title);
    assert.ok(tab, title);
    if (!tab.weekly_refresh?.last_success_at) assert.equal(tab.rows.length, count, title);
    else {
      assert.ok(tab.rows.length > 0, title);
      assert.ok(Number.isFinite(Date.parse(tab.weekly_refresh.last_success_at)), 'real collection timestamp');
      assert.equal(new Set(tab.rows.map(r => r.vin || r.link.split(/[?#]/)[0])).size, tab.rows.length, 'refreshed inventory is unique');
    }
  }
  assert.equal(new Set(tabs.map(t => t.slug)).size, tabs.length);
  const preserved = tabs.filter(t => Object.hasOwn(original, t.title));
  if (preserved.every(t => !t.weekly_refresh?.last_success_at)) {
    const originalFacts = preserved.map(t => {
      const copy = {...t}; delete copy.weekly_refresh;
      copy.warnings = copy.warnings.filter(w => !w.startsWith('Weekly refresh: '));
      return copy;
    });
    assert.equal(crypto.createHash('sha256').update(JSON.stringify(originalFacts)).digest('hex'),
      '6a128e894826226de158c9eae32811922aa6921ab38a163dcc6a8ddb86e74268', 'original snapshot facts and source metadata are unchanged');
  }
  assert.ok(read('TABS.some(t => t.live)'), 'live search is preserved');
  const escalade = tabs.find(t => /escalade/i.test(t.title));
  if (!escalade.weekly_refresh?.last_success_at) {
    assert.equal(escalade.rows.length, 1028, 'untouched Cadillac inventory is preserved');
    assert.equal(crypto.createHash('sha256').update(JSON.stringify(escalade.rows)).digest('hex'),
      '20fda52f7ff95d4c75219290ba1b2f0a500737a3c6b23b2ca839c4e278fc677e', 'Cadillac listing facts and sources are unchanged');
  }
});

test('requested SUV searches contain normalized gasoline listings in the required years', () => {
  for (const family of ['escalade', 'navigator']) {
    const familyTabs = added.filter(t => t.title.toLowerCase().includes(family));
    assert.ok(familyTabs.length, `${family} search exists`);
    const rows = familyTabs.flatMap(t => t.rows);
    assert.ok(rows.length, `${family} has listings`);
    for (const row of rows) {
      assert.ok(Number.isInteger(row.year), row.title);
      assert.ok(family === 'escalade' ? row.year >= 2025 : row.year >= 2025 && row.year <= 2027, row.title);
      assert.ok(!/\b(iq|iql|electric|ev)\b/i.test(row.title), row.title);
      assert.ok(row.price === null || Number.isFinite(row.price) && row.price > 0, row.title);
      assert.ok(row.mileage === null || Number.isInteger(row.mileage) && row.mileage >= 0, row.title);
      assert.ok(row.trim && typeof row.trim === 'string', `trim: ${row.title}`);
      assert.ok(['AWD', '4WD', 'RWD', 'Unknown'].includes(row.drivetrain), `drivetrain: ${row.title}`);
      assert.ok(/^https:\/\//.test(row.link), row.title);
      assert.ok(Array.isArray(row.sources) && row.sources.length, `provenance: ${row.title}`);
      assert.ok(Number.isFinite(Date.parse(row.verified_at)), `verification timestamp: ${row.title}`);
      if (row.vin) {
        assert.match(row.vin, /^[A-HJ-NPR-Z0-9]{17}$/);
        assert.ok(validVin(row.vin), `VIN checksum: ${row.vin}`);
        assert.equal({S:2025,T:2026,V:2027,W:2028}[row.vin[9]], row.year, `VIN year: ${row.vin}`);
      }
      assert.match(row.fuel_type, /^gas(oline)?$/i);
    }
    assert.ok(rows.some(r => new RegExp(family === 'escalade' ? '\\bESV\\b' : '\\bNavigator L\\b', 'i').test(r.title + ' ' + (r.model || ''))), `${family} long wheelbase covered`);
    assert.ok(rows.some(r => !new RegExp(family === 'escalade' ? '\\bESV\\b' : '\\bNavigator L\\b', 'i').test(r.title + ' ' + (r.model || ''))), `${family} standard wheelbase covered`);
  }
});

test('Navigator snapshot preserves sourced years without inventing unavailable 2027 inventory', () => {
  const tab = added.find(t => /navigator/i.test(t.title));
  assert.ok(tab);
  assert.match(tab.title, /2025.*2027/, 'title exposes expanded year scope');
  assert.equal(tab.slug, 'lincoln-navigator-2025', 'existing tab identity remains stable');
  const raw = ['navigator-research.json', 'navigator-new-years.json', 'navigator-2027-dealer.json'].flatMap(file => {
    const source = JSON.parse(fs.readFileSync(path.join(__dirname, 'data', file), 'utf8'));
    return Array.isArray(source) ? source : source.listings || source.rows;
  });
  const expected = deduplicate(raw.map(r => normalize(r, navigatorFamily)));
  const expectedYears = [...new Set(expected.map(r => r.year))].sort();
  const actualYears = [...new Set(tab.rows.map(r => r.year))].sort();
  assert.deepEqual(actualYears, expectedYears, 'all and only sourced model years are imported');
  assert.ok(actualYears.includes(2025), '2025 inventory retained');
  assert.ok(actualYears.includes(2026), '2026 inventory collected and included');
  for (const year of tab.weekly_refresh?.last_success_at ? [] : expectedYears) {
    assert.equal(tab.rows.filter(r => r.year === year).length, expected.filter(r => r.year === year).length, `complete sourced ${year} inventory`);
  }
  const tempest = new URL(tab.url), trader = new URL(tab.autotrader_url);
  assert.equal(tempest.searchParams.get('maxyear'), '2027');
  assert.equal(trader.searchParams.get('endYear'), '2027');
});

test('new inventory is deduplicated by VIN and source listing', () => {
  assert.ok(added.length >= 2, 'both SUV families are present');
  const vins = new Set(), ids = new Set();
  for (const tab of added) for (const row of tab.rows) {
    if (row.vin) {
      assert.ok(!vins.has(row.vin), `duplicate VIN ${row.vin}`);
      vins.add(row.vin);
    }
    const id = row.listing_id || row.link;
    assert.ok(!ids.has(id), `duplicate listing ${id}`);
    ids.add(id);
    const sourcePrices = row.sources.map(s => s.price).filter(p => Number.isFinite(p) && p > 0);
    if (sourcePrices.length) assert.equal(row.price, Math.min(...sourcePrices), `lowest ask retained: ${row.vin}`);
  }
});

test('same-year log-price methodology recovers known mileage and year effects', () => {
  context.synthetic = Array.from({ length: 48 }, (_, i) => ({
    year: 2025 + i % 2, mileage: (i * 1379) % 42000,
    price: Math.exp(11 + (i % 2) * 0.12 - ((i * 1379) % 42000) / 10000 * 0.04),
    title: 'Test vehicle', description: '',
  }));
  read('synthetic.forEach(prepRow); globalThis.fitted = buildModel(synthetic)');
  assert.equal(read('fitted.n'), 48);
  assert.ok(Math.abs(read('fitted.r2') - 1) < 1e-9);
  const p25 = read('fitted.predict({year:2025,mileage:10000,_specs:[]})');
  const p26 = read('fitted.predict({year:2026,mileage:10000,_specs:[]})');
  assert.ok(Math.abs(p25 - Math.exp(10.96)) < 0.01);
  assert.ok(Math.abs(p26 / p25 - Math.exp(0.12)) < 1e-9);
  assert.equal(read('buildModel(synthetic.slice(0, 14))'), null, 'thin market has no invented valuation');
});

test('year summaries and calculator retain missing-value and sample boundaries', () => {
  context.summaryRows = [{ year: 2025, price: 100000, mileage: 0 }, { year: 2025, price: 120000, mileage: 10000 }, { year: 2026, price: null, mileage: null }];
  const summaries = localArray(read('yearSummaries(summaryRows)'));
  assert.equal(summaries[0].medPrice, 110000);
  assert.equal(summaries[0].medMiles, 5000);
  assert.equal(summaries[1].medPrice, null);
  assert.equal(read('numOrNull("$100,000")'), 100000);
  assert.equal(read('numOrNull("")'), null);
  assert.equal(read('numOrNull("0")'), 0);
  const output = { innerHTML: '' };
  const fields = {
    '[data-calc=year]': { value: '2025' },
    '[data-calc=miles]': { value: '10000' },
    '[data-calc=perYear]': { value: '3000' },
    '[data-role=calcOut]': output,
  };
  context.calcTab = {
    _model: read('fitted'),
    _panel: { querySelector: () => ({ querySelector: s => fields[s], querySelectorAll: () => [] }) },
  };
  read('updateCalc(calcTab)');
  assert.match(output.innerHTML, /Expected asking price/);
  assert.match(output.innerHTML, /No 2024 listings/);
  assert.ok(!/NaN|Infinity/.test(output.innerHTML));
  fields['[data-calc=year]'].value = '2026';
  read('updateCalc(calcTab)');
  assert.match(output.innerHTML, /today's gap between 2026 and 2025/);
});

test('new searches share production filter, chart, listing and comparison pipelines', () => {
  assert.ok(added.length >= 2, 'both SUV families are present');
  for (const tab of added) {
    context.testTab = { ...tab, rows: tab.rows.map(r => ({ ...r })) };
    read('testTab._state = newState(false); testTab.rows.forEach(prepRow); applyModel(testTab); testTab._years = [...new Set(testTab.rows.map(r => r.year))]');
    assert.ok(context.testTab._model, `${tab.title}: enough real listings produce a market model`);
    assert.ok(context.testTab._model.n >= 15 && context.testTab._model.n <= tab.rows.length);
    assert.ok(Number.isFinite(context.testTab._model.r2));
    const sourceAsks = tab.rows.map(r => r.price).filter(p => p != null);
    for (const row of context.testTab.rows) {
      if (row.mileage == null || !context.testTab._model.covers(row)) continue;
      assert.ok(Number.isFinite(row.expected) && row.expected > 0, `finite market ask: ${row.vin}`);
      assert.ok(row.expected >= Math.min(...sourceAsks) / 4 && row.expected <= Math.max(...sourceAsks) * 4,
        `prediction remains on the observed market scale: ${row.vin}`);
      if (row.price != null) assert.equal(row.vs_market, Math.round((row.price / row.expected - 1) * 1000) / 10);
    }
    assert.equal(read('visibleRows(testTab).length'), tab.rows.length);
    const first = read('testTab.rows[0]');
    read('testTab._state.filters.yearMin = testTab.rows[0].year; testTab._state.filters.yearMax = testTab.rows[0].year');
    assert.ok(read('visibleRows(testTab).every(r => r.year === testTab.rows[0].year)'));
    read('testTab._state.filters = newState(false).filters; testTab._state.filters.priceMax = testTab.rows[0].price');
    assert.ok(read('visibleRows(testTab).every(r => r.price != null && r.price <= testTab.rows[0].price)'));
    read('testTab._state.filters = newState(false).filters; testTab._state.area = {milesMin:0,milesMax:0,priceMin:0,priceMax:0}');
    assert.equal(read('visibleRows(testTab).length'), 0, 'chart brush filters listings');
    read('testTab._state.area = null');
    const nodes = new Map();
    const panel = {
      querySelector(selector) {
        if (!nodes.has(selector)) nodes.set(selector, { innerHTML: '', hidden: false, textContent: '', getContext: () => ({}), querySelectorAll: () => [], addEventListener: noop });
        return nodes.get(selector);
      },
      querySelectorAll: () => [],
    };
    context.testTab._panel = panel;
    context.Chart = class { constructor(_, config) { this.config = config; } destroy() {} };
    read('renderTable(testTab, visibleRows(testTab)); renderChart(testTab, visibleRows(testTab)); renderKpis(testTab); renderCount(testTab, visibleRows(testTab)); renderSpecChips(testTab)');
    assert.match(nodes.get('[data-role=tbody]').innerHTML, /title-cell/);
    assert.match(nodes.get('[data-role=kpis]').innerHTML, /For sale/);
    const plotted = context.testTab._chart.config.data.datasets.flatMap(d => d.data);
    assert.equal(plotted.length, tab.rows.filter(r => r.price != null && r.mileage != null).length);
    const tooltip = context.testTab._chart.config.options.plugins.tooltip.callbacks.label({ raw: plotted[0] });
    assert.ok(tooltip.some(s => s.includes('$')));
    assert.ok(first._specs.length, 'normalized SUV specs produce filter chips');
    for (const year of [...new Set(tab.rows.map(r => r.year))]) {
      context.filteredYear = year;
      read('testTab._state.filters = newState(false).filters; testTab._state.filters.yearMin = filteredYear; testTab._state.filters.yearMax = filteredYear');
      const expectedRows = tab.rows.filter(r => r.year === year);
      assert.equal(read('visibleRows(testTab).length'), expectedRows.length, `year filter includes every ${year} listing`);
      const summary = localArray(read('yearSummaries(visibleRows(testTab))'));
      assert.equal(summary.length, 1);
      assert.equal(summary[0].year, year);
      assert.equal(summary[0].n, expectedRows.length);
      read('renderTable(testTab, visibleRows(testTab)); renderChart(testTab, visibleRows(testTab)); renderCount(testTab, visibleRows(testTab))');
      const datasets = context.testTab._chart.config.data.datasets;
      assert.deepEqual(localArray(datasets.map(d => d.label)), [String(year)], 'filtered chart uses its actual model year');
      assert.equal(datasets[0].data.length, expectedRows.filter(r => r.price != null && r.mileage != null).length);
      const usable = expectedRows.filter(r => r.price != null && r.mileage != null);
      if (usable.length >= 3) assert.ok(context.testTab._model.years.includes(year), `${year} comparisons use a fitted same-year group`);
      assert.match(nodes.get('[data-role=tbody]').innerHTML, new RegExp(String(year)));
    }
  }
});

test('source links, refresh behavior and HTML escaping remain safe', () => {
  assert.equal(read('safeUrl("javascript:alert(1)")'), '');
  context.unsafeText = '<script>"&';
  assert.equal(read('escapeHtml(unsafeText)'), '&lt;script&gt;&quot;&amp;');
  assert.match(html, /id="refreshTabBtn"/);
  assert.match(html, /id="updateBtn"/);
  assert.match(html, /function applySnapshot\(tab, data\)/);
  assert.match(html, /function visibleBatRows\(tab(?:,[^)]*)?\)/);
});

test('chart legend years filter tables, summaries and KPIs and remain recoverable after other filters', () => {
  const rows = [
    {year:2025,model:'Escalade ESV',trim:'Sport',drivetrain:'4WD',price:100000},
    {year:2025,model:'Escalade',trim:'Luxury',drivetrain:'RWD',price:101000},
    {year:2026,model:'Escalade ESV',trim:'Sport',drivetrain:'4WD',price:120000},
    {year:2026,model:'Escalade ESV',trim:'Premium Luxury',drivetrain:'4WD',price:130000},
    {year:2027,model:'Escalade ESV',trim:'Sport',drivetrain:'4WD',price:150000},
    {year:null,model:'Escalade ESV',trim:'Sport',drivetrain:'4WD',price:160000},
  ].map((r,i)=>({...r,title:`${r.year ?? 'Unknown year'} Cadillac ${r.model} ${r.trim}`,fuel_type:'gasoline',mileage:1000+i*100,
    link:`https://example.com/legend/${i}`,sources:[],vin:''}));
  const nodes = new Map();
  const node = selector => {
    if (!nodes.has(selector)) nodes.set(selector, {innerHTML:'',textContent:'',hidden:false,
      querySelector:node,querySelectorAll:()=>[],addEventListener:noop,getContext:()=>({})});
    return nodes.get(selector);
  };
  const panel = {querySelector:node,classList:{contains:()=>true},querySelectorAll:selector=>
    selector === '[data-role=count], [data-role=listcount]' ? [node('[data-role=count]'),node('[data-role=listcount]')] : []};
  context.legendTab = {rows,_panel:panel,_years:[2025,2026,2027],_model:null};
  context.Chart = class {constructor(_,config){this.config=config;this.data=config.data;}destroy(){}};
  read('legendTab._state = newState(false); legendTab.rows.forEach(prepRow); legendTab.bat = legendTab.rows.filter(r => r.year != null).map(r => prepBatRow({...r,posted_date:"2026-12-14",city:"US"})); legendTab._state.bat.days = null; legendTab._state.bat.matchSearch = false; globalThis.legendRenders = 0');
  const originalRender = read('renderTab');
  context.savedLegendRender = originalRender;
  try {
    read('renderTab = () => {legendRenders++}; renderChart(legendTab, visibleRows(legendTab))');
    assert.equal(typeof context.legendTab._chart.config.options.plugins.legend.onClick,'function', 'legend uses the shared filter handler');
    // Dispatch through Chart.js configuration exactly as a clicked legend item would.
    const clickYear = year => {
      const chart = context.legendTab._chart;
      const index = chart.config.data.datasets.findIndex(d => d.label === String(year));
      assert.ok(index >= 0, `legend entry ${year} is present`);
      chart.config.options.plugins.legend.onClick({}, {datasetIndex:index,text:String(year)}, {chart});
    };
    clickYear(2025);
    assert.equal(read('legendRenders'),1);
    assert.deepEqual(localArray(read('legendTab._state.filters.hiddenYears')),[2025]);
    assert.equal(read('visibleRows(legendTab).length'),4);
    assert.equal(read('visibleBatRows(legendTab).length'),3);
    assert.equal(read('visibleRows(legendTab,true).length'),6);
    assert.equal(read('visibleBatRows(legendTab,true).length'),5);
    read('renderTable(legendTab, visibleRows(legendTab)); renderYearSummary(legendTab, visibleRows(legendTab)); renderKpis(legendTab); renderCount(legendTab, visibleRows(legendTab)); renderChart(legendTab, visibleRows(legendTab))');
    assert.equal((node('[data-role=tbody]').innerHTML.match(/<tr>/g)||[]).length,4);
    assert.ok(!node('[data-role=tbody]').innerHTML.includes('2025 Cadillac'));
    assert.match(node('[data-role=kpis]').innerHTML, /For sale<\/span><b>4<\/b>/);
    assert.match(node('[data-role=count]').textContent,/4 of 6/);
    assert.match(node('[data-role=analysiscount]').textContent,/4 of 6/);
    assert.ok(!node('[data-role=yearrows]').innerHTML.includes('<td>2025</td>'));
    assert.equal(context.legendTab._chart.config.data.datasets.find(d=>d.label==='2025').hidden,true,'hidden year stays in legend');
    read('legendTab._state.filters.specs = ["4WD", "Escalade ESV"]; renderChart(legendTab,visibleRows(legendTab))');
    assert.equal(read('visibleRows(legendTab).length'),4);
    assert.equal(context.legendTab._chart.config.data.datasets.find(d=>d.label==='2025').hidden,true,'spec redraw preserves year exclusion');
    read('legendTab._state.filters.yearMin = 2025; legendTab._state.filters.yearMax = 2026');
    assert.equal(read('visibleRows(legendTab).length'),2);
    read('legendTab._state.filters.yearMin = null; legendTab._state.filters.yearMax = null; renderChart(legendTab, visibleRows(legendTab))');
    clickYear(2025);
    assert.equal(read('visibleRows(legendTab).length'),5,'re-including year respects remaining spec filters');
    read('toggleChartYear(legendTab, null)');
    assert.equal(read('visibleRows(legendTab).length'),4,'unknown model year can be hidden');
    read('legendTab._state.filters = newState(false).filters');
    assert.deepEqual(localArray(read('legendTab._state.filters.hiddenYears')),[]);
    assert.equal(read('visibleRows(legendTab).length'),6,'Reset filters restores hidden years and specs');
    assert.equal(read('visibleBatRows(legendTab).length'),5);
  } finally {
    read('renderTab = savedLegendRender');
  }
});
