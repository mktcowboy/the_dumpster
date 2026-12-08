  /* ------------------------------------------------------------ DEEP DATA (v3) */
  var DP = M.deep || { countries: {}, regions: {}, src: {} }, HA_AC = DP.ha_ac || 2.47105;
  var FLAG = { A: 'official', E: 'FAO estimate', I: 'FAO imputed', X: 'from an international body', T: 'unofficial' };
  function srcShort(id, t) {
    if (/^g_/.test(id)) return /VM2025/.test(t) ? 'USDA GAIN 2025' : 'USDA GAIN 2026';
    return { psd: 'USDA PSD', fao: 'FAOSTAT', ctd: 'UN Comtrade', pam: 'IBGE PAM 2024', censo: 'IBGE Censo 2017', eva: 'EVA 2024', upra: 'FNC SICA 2023', cbi: 'Coffee Board 2023-24', vn_dl: 'Đắk Lắk DOST', vn_ld: 'Báo Lâm Đồng', vn_dn: 'Công Thương', bps: 'BPS 2023' }[id] || 'source';
  }
  function ds(id) { var s = DP.src[id] || M.sources[id]; return s ? ' <a class="dsrc" href="' + esc(s[1]) + '" target="_blank" rel="noopener" title="' + esc(s[0]) + '">' + esc(srcShort(id, s[0])) + '</a>' : ''; }
  function ac(ha) { return ha * HA_AC; }
  function haAc(ha) { return fmt(ha) + ' ha <span class="u">(' + fmt(ac(ha)) + ' acres)</span>'; }
  function flagTxt(f) { return f && f !== 'A' ? ' <span class="inh">' + (FLAG[f] || f) + '</span>' : ''; }
  function bagsT(kb) { return fmt(kb / 1000, kb < 1000 ? 2 : 1) + ' M bags <span class="u">(' + fmt(kb * 60) + ' t)</span>'; }
  function ctry(name) { return DP.countries[name] || {}; }
  function regD(r) { return DP.regions[r.country + '|' + r.name]; }
  function fact(arr) { return arr ? esc(arr[0]) + ds(arr[1]) : ''; }
  function np(what) { return '<span class="np">' + (what || 'Not published in the sources used') + '</span>'; }
  function deepCountry(name) {
    var d = ctry(name), p = d.psd && d.psd['2026'], p0 = d.psd && d.psd['2025'], f = d.fao, rows = [], prod = [], area = [], ex = [];
    if (p) prod.push('<b>' + bagsT(p.prod) + '</b> 2026/27 forecast' + (p0 ? '; ' + fmt(p0.prod / 1000, p0.prod < 1000 ? 2 : 1) + ' M in 2025/26' : '') + ds('psd') + (M.usda_rank[name] ? ' <span class="u">#' + M.usda_rank[name] + ' of ' + M.usda_n + '</span>' : ''));
    if (f) prod.push(fmt(f.t) + ' t green coffee in ' + f.y + flagTxt(f.tf) + ds('fao'));
    rows.push(['Production', prod.join('<br>') || np('Not reported by USDA or FAOSTAT')]);
    if (f && f.ha) area.push(haAc(f.ha) + ' harvested, ' + f.y + flagTxt(f.haf) + ds('fao'));
    if (d.area) area.push(fact(d.area));
    rows.push(['Area', area.join('<br>') || np()]);
    if (f && f.kgha) rows.push(['Yield', fmt(f.kgha) + ' kg/ha = <b>' + fmt(f.kgha / HA_AC) + ' kg (' + fmt(f.kgha / HA_AC * 2.20462) + ' lb) per acre</b>, ' + f.y + flagTxt(f.yf) + ds('fao')]);
    rows.push(['Farms / farmers', d.farms ? fact(d.farms) : np('No national count in the sources used')]);
    rows.push(['Smallholders', d.small ? fact(d.small) : np()]);
    if (p && (p.arab || p.rob)) {
      var a = p.arab || 0, r = p.rob || 0, t = a + r || 1;
      rows.push(['Arabica / robusta', '<span class="split"><i class="sa" style="width:' + (100 * a / t).toFixed(1) + '%"></i><i class="sr" style="width:' + (100 * r / t).toFixed(1) + '%"></i></span>' + fmt(100 * a / t) + '% arabica (' + fmt(a / 1000, 2) + ' M bags), ' + fmt(100 * r / t) + '% robusta (' + fmt(r / 1000, 2) + ' M), 2026/27' + ds('psd')]);
    } else rows.push(['Arabica / robusta', '<span class="u">' + SP[M.countries[name].sp] + ' (from the regions mapped); volume split not itemised by USDA</span>']);
    if (p && p.exp) ex.push('<b>' + fmt(p.exp / 1000, p.exp < 1000 ? 2 : 1) + ' M bags</b> total exports 2026/27 (' + fmt(Math.min(100, 100 * p.exp / p.prod)) + '% of output; includes roasted and soluble in bean equivalent)' + ds('psd'));
    if (d.dest && d.dest.top.length) {
      var u = d.dest.by === 'kg' ? ' kt' : ' US$ M';
      ex.push('<span class="u">Top destinations ' + d.dest.y + (d.dest.mirror ? ', as reported by importing countries' : '') + (d.dest.by === 'usd' ? ', by value (weights not reported)' : ', by weight') + ':</span>' +
        '<ol class="dest">' + d.dest.top.map(function (x) { return '<li>' + esc(x[0]) + ' <span class="u">' + fmt(x[1], 1) + u + ' · ' + fmt(x[2], 1) + '%</span></li>'; }).join('') + '</ol>' + ds('ctd'));
    }
    rows.push(['Exports', ex.join('') || np()]);
    rows.push(['Main ports', d.ports ? fact(d.ports) : np('Not stated in the sources used')]);
    rows.push(['National coffee body', d.body ? (d.body[1] ? '<a href="' + esc(d.body[1]) + '" target="_blank" rel="noopener">' + esc(d.body[0]) + '</a>' : esc(d.body[0])) + (d.body[2] && d.body[2] !== 'ok' ? ' <span class="inh">' + esc(d.body[2] === 'blocked' ? 'site blocks automated checks' : d.body[2]) + '</span>' : '') : np('Not compiled for this country')]);
    return dl(rows);
  }
  function prodList(ps) {
    return '<ul class="mp-prod">' + ps.map(function (p) { return '<li><a href="' + esc(p[2]) + '" target="_blank" rel="noopener">' + esc(p[0]) + '</a> <span class="u">' + esc(p[1]) + (p[3] === 'blocked' ? ' · site blocks automated checks' : '') + '</span></li>'; }).join('') + '</ul>';
  }
  function deepNotes(name) {
    var d = ctry(name), s = '';
    if (d.notes) s += '<ul class="mp-notes">' + d.notes.map(function (n) { return '<li>' + esc(n[0]) + ds(n[1]) + '</li>'; }).join('') + '</ul>';
    if (d.producers) s += '<h4>Notable producers</h4>' + prodList(d.producers);
    return s;
  }
  var RK = { t: ['Output', 't'], share: ['Share', '%'], ha: ['Planted area', 'ha'], ac: ['Acres', 'ac'], farms: ['Farms', ''] };
  function rankRows(name) {
    return (byCountry[name] || []).map(function (r) {
      var d = regD(r) || {}, fm = d.farms || (d.farms_detail ? d.farms_detail.arab + d.farms_detail.rob : 0);
      return { r: r, t: d.t || 0, share: d.share || 0, ha: d.comb ? 0 : (d.ha || 0), ac: d.comb ? 0 : (d.ha ? ac(d.ha) : 0), farms: fm || 0, comb: d.comb, d: d };
    }).filter(function (x) { return x.t || x.share || x.ha || x.farms; });
  }
  function rankBlock(name, key) {
    var rows = rankRows(name); if (!rows.length) return '';
    var keys = Object.keys(RK).filter(function (k) { return rows.some(function (x) { return x[k]; }); });
    if (keys.indexOf(key) < 0) key = keys[0];
    rows.sort(function (a, b) { return b[key] - a[key]; });
    var max = Math.max.apply(null, rows.map(function (x) { return x[key]; })) || 1, srcs = {};
    rows.forEach(function (x) { if (x.d.src) srcs[x.d.src] = 1; if (x.d.farms_src) srcs[x.d.farms_src] = 1; if (x.d.farms_detail) srcs[x.d.farms_detail.src] = 1; });
    return '<h4>Regions ranked</h4><div class="chips rk-keys" role="group" aria-label="Rank regions by">' + keys.map(function (k) { return '<button type="button" class="chip mini" data-rk="' + k + '" aria-pressed="' + (k === key) + '">' + RK[k][0] + '</button>'; }).join('') + '</div>' +
      '<div class="rk">' + rows.map(function (x, i) {
        var v = x[key], lbl = !v ? '—' : key === 'share' ? fmt(v, 1) + '%' : fmt(v) + (RK[key][1] ? ' ' + RK[key][1] : '');
        var sub = [x.t ? fmt(x.t) + ' t' : '', x.share ? fmt(x.share, 1) + '%' : '', x.d.ha ? fmt(x.d.ha) + ' ha / ' + fmt(ac(x.d.ha)) + ' ac' + (x.comb ? ' (shared)' : '') : '', x.farms ? fmt(x.farms) + ' farms' : ''].filter(Boolean).join(' · ');
        return '<button type="button" class="rk-row" data-pick="' + x.r.i + '"><span class="rk-n">' + (i + 1) + '</span><span class="rk-name">' + esc(short(x.r.name)) + '<small>' + sub + '</small></span><span class="rk-bar"><i style="width:' + (100 * v / max).toFixed(1) + '%"></i></span><span class="rk-v">' + lbl + '</span></button>';
      }).join('') + '</div>' +
      '<p class="mp-src">Sources:' + Object.keys(srcs).map(ds).join(',') + (name === 'Colombia' ? '<br>' + esc(DP.notes.eva_unit) : '') +
      (name === 'Brazil' ? '<br>Farms = establishments with 50+ coffee trees, arabica plus conilon (Censo 2017); a farm growing both is counted twice.' : '') +
      (name === 'Vietnam' ? '<br>Provincial figures come from different provincial sources and years.' : '') +
      (rows.length < byCountry[name].length ? '<br>' + (byCountry[name].length - rows.length) + ' mapped region(s) have no published figure and are left out.' : '') + '</p>';
  }
  function breakdownBlock(name) {
    var b = ctry(name).breakdown; if (!b) return '';
    var max = Math.max.apply(null, b.rows.map(function (x) { return x[1]; }));
    return '<h4>Official breakdown</h4><p class="mp-src" style="margin-top:-4px">' + esc(b.label) + ds(b.src) + '</p><div class="rk">' + b.rows.map(function (x, i) {
      return '<div class="rk-row static"><span class="rk-n">' + (i + 1) + '</span><span class="rk-name">' + esc(x[0]) + (b.unit === 'ha' ? '<small>' + fmt(ac(x[1])) + ' acres</small>' : '') + '</span><span class="rk-bar"><i style="width:' + (100 * x[1] / max).toFixed(1) + '%"></i></span><span class="rk-v">' + fmt(x[1], b.unit === '%' ? 1 : 0) + (b.unit === '%' ? '%' : ' ' + b.unit) + '</span></div>';
    }).join('') + '</div>';
  }
  function deepRegion(r) {
    var d = regD(r), rows = [];
    if (!d || (!d.t && !d.ha && !d.share && !d.state && !d.farms)) {
      rows.push(['Volume and area', np('No region-level production or area figure is published in the sources used for this build')]);
    } else {
      var src = d.src ? ds(d.src) : '';
      rows.push(['Production', d.t ? '<b>' + fmt(d.t) + ' t</b> (' + fmt(d.t / 0.06) + ' bags), ' + d.year + src + (d.split && d.split[0] && d.split[1] ? '<br><span class="u">arabica ' + fmt(d.split[0]) + ' t · robusta ' + fmt(d.split[1]) + ' t</span>' : '') : (d.state ? '<span class="u">' + esc(d.note) + '</span>' + ds(d.state[2]) : np())]);
      if (d.share) rows.push(['Share of country', '<b>' + fmt(d.share, 1) + '%</b> ' + esc(d.share_base || 'of national production') + (d.t ? '' : ', ' + d.year + src)]);
      if (d.ha) rows.push(['Planted area', haAc(d.ha) + ', ' + d.year + (d.comb ? ' <span class="inh">combined figure, see note</span>' : '') + src + (d.ha_harv && d.ha_harv !== d.ha ? '<br><span class="u">harvested ' + haAc(d.ha_harv) + '</span>' : '') + (d.ha_bear ? '<br><span class="u">bearing ' + haAc(d.ha_bear) + '</span>' : '')]);
      if (d.t && d.ha_harv) rows.push(['Yield', fmt(d.t * 1000 / d.ha_harv) + ' kg/ha harvested = ' + fmt(d.t * 1000 / d.ha_harv / HA_AC) + ' kg (' + fmt(d.t * 1000 / d.ha_harv / HA_AC * 2.20462) + ' lb) per acre']);
      else if (d.t && d.ha_bear) rows.push(['Yield', fmt(d.t * 1000 / d.ha_bear) + ' kg/ha bearing = ' + fmt(d.t * 1000 / d.ha_bear / HA_AC) + ' kg (' + fmt(d.t * 1000 / d.ha_bear / HA_AC * 2.20462) + ' lb) per acre']);
      if (d.farms) rows.push(['Farms', '<b>' + fmt(d.farms) + '</b> ' + (r.country === 'Colombia' ? 'registered producers' : 'holdings') + (d.farms_year ? ', ' + d.farms_year : ', ' + d.year) + ds(d.farms_src || d.src) + (d.farms_note ? '<br><span class="u">' + esc(d.farms_note) + '</span>' : '')]);
      else if (d.farms_detail) { var fd = d.farms_detail; rows.push(['Farms', '<b>' + fmt(fd.arab) + '</b> arabica and <b>' + fmt(fd.rob) + '</b> conilon farms (50+ trees), ' + fd.year + ds(fd.src) + '<br><span class="u">family farms: ' + fmt(fd.fam_arab) + ' arabica, ' + fmt(fd.fam_rob) + ' conilon</span>']); }
      else if (d.farms_note) rows.push(['Farms', np(esc(d.farms_note))]);
      else rows.push(['Farms', np()]);
    }
    var s = dl(rows);
    if (d && d.note && !d.state) s += '<p class="mp-src">' + esc(d.note) + '</p>';
    s += '<h4>Notable producers</h4>' + (d && d.producers ? prodList(d.producers) + '<p class="mp-src">Named as examples, not a ranking. Links checked 7 Dec 2026.</p>' : '<p class="mp-src">' + np('None listed: no producer with a verifiable public page was added for this region yet') + '</p>');
    return s;
  }
