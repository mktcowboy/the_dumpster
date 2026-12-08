
  /* ================================================================== WORLD COUNTRY TABLE (v3) */
  (function worldTable() {
    var tb = $('#cty-table tbody'); if (!tb) return;
    var rows = Object.keys(M.countries).map(function (k) {
      var d = ctry(k), p = d.psd && d.psd['2026'], f = d.fao || {};
      var a = p && (p.arab || p.rob) ? 100 * (p.arab || 0) / ((p.arab || 0) + (p.rob || 0)) : null;
      return { k: k, bags: p ? p.prod : null, t: f.t || null, tf: f.tf, ha: f.ha || null, haf: f.haf, ac: f.ha ? ac(f.ha) : null, lb: f.kgha ? f.kgha / HA_AC * 2.20462 : null,
        arab: a, exp: p && p.exp ? p.exp : null, dest: d.dest && d.dest.top[0] ? d.dest.top[0] : null, regs: (byCountry[k] || []).length };
    });
    var key = 'bags', dir = -1;
    function v(x, k) { var y = x[k]; if (k === 'bags' && y === null && x.t) return x.t / 60 / 1000; return y; }
    function cell(x, k) {
      if (x[k] === null || x[k] === undefined) return '<td class="num na">—</td>';
      switch (k) {
        case 'bags': case 'exp': return '<td class="num">' + fmt(x[k] / 1000, x[k] < 1000 ? 2 : 1) + '</td>';
        case 't': return '<td class="num">' + fmt(x.t) + (x.tf !== 'A' ? '<sup title="' + esc(FLAG[x.tf] || x.tf) + '">' + esc(x.tf) + '</sup>' : '') + '</td>';
        case 'ha': return '<td class="num">' + fmt(x.ha) + (x.haf !== 'A' ? '<sup title="' + esc(FLAG[x.haf] || x.haf) + '">' + esc(x.haf) + '</sup>' : '') + '</td>';
        case 'ac': return '<td class="num">' + fmt(x.ac) + '</td>';
        case 'lb': return '<td class="num">' + fmt(x.lb) + '</td>';
        case 'arab': return '<td class="num"><span class="split sm"><i class="sa" style="width:' + x.arab.toFixed(0) + '%"></i><i class="sr" style="width:' + (100 - x.arab).toFixed(0) + '%"></i></span>' + fmt(x.arab) + '%</td>';
      }
    }
    function draw() {
      rows.sort(function (a, b) {
        if (key === 'k') return dir * (a.k < b.k ? -1 : 1);
        var x = v(a, key), y = v(b, key);
        if (x === null || x === undefined) return 1; if (y === null || y === undefined) return -1; return dir * (x - y);
      });
      tb.innerHTML = rows.map(function (x, i) {
        return '<tr><td class="num muted">' + (i + 1) + '</td><th>' + esc(x.k) + '<button type="button" class="maplink" data-c="' + esc(x.k) + '" aria-label="Show ' + esc(x.k) + ' on the map">Map</button></th>' +
          cell(x, 'bags') + cell(x, 't') + cell(x, 'ha') + cell(x, 'ac') + cell(x, 'lb') + cell(x, 'arab') + cell(x, 'exp') +
          '<td>' + (x.dest ? esc(x.dest[0]) + ' <span class="muted">' + fmt(x.dest[2]) + '%</span>' : '<span class="muted">—</span>') + '</td><td class="num">' + x.regs + '</td></tr>';
      }).join('');
      $$('#cty-table thead [data-sort]').forEach(function (h) { h.setAttribute('aria-sort', h.getAttribute('data-sort') === key ? (dir < 0 ? 'descending' : 'ascending') : 'none'); });
      var tot = rows.reduce(function (s, x) { return s + (x.ha || 0); }, 0), tt = rows.reduce(function (s, x) { return s + (x.t || 0); }, 0);
      $('#cty-count').textContent = rows.length + ' countries · together they harvest ' + fmt(tot / 1e6, 2) + ' M ha (' + fmt(ac(tot) / 1e6, 1) + ' M acres) and produce ' + fmt(tt / 1e6, 2) + ' Mt of green coffee (FAOSTAT 2024)';
    }
    $$('#cty-table thead [data-sort]').forEach(function (h) {
      (h.querySelector('button') || h).addEventListener('click', function () { var k = h.getAttribute('data-sort'); if (k === key) dir = -dir; else { key = k; dir = k === 'k' ? 1 : -1; } draw(); });
    });
    tb.addEventListener('click', function (e) {
      var b = e.target.closest('[data-c]'); if (!b) return;
      unchip(); selectCountry(b.getAttribute('data-c'), true); $('#map').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
    });
    draw();
  })();
