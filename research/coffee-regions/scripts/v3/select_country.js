  var rkKey = {};
  function selectCountry(name, zoom) {
    sel = null; selC = name; applySel();
    var c = M.countries[name], n = byCountry[name].length, pts = byCountry[name].filter(function (x) { return !x.g; }).length;
    panel.innerHTML = '<span class="mp-rank sp-' + c.sp + '">' + SP[c.sp] + '</span> <span class="mp-geo">' + n + ' region' + (n > 1 ? 's' : '') + (pts ? ' (' + pts + ' as points)' : '') + '</span>' +
      '<h3>' + esc(name) + '</h3><p class="mp-country">' + CONT[c.cont] + '</p>' +
      '<h4>Key figures</h4>' + deepCountry(name) +
      '<div id="rk-host">' + rankBlock(name, rkKey[name] || 't') + '</div>' + breakdownBlock(name) +
      '<h4>Background</h4><p>' + esc(c.blurb) + '</p>' + deepNotes(name) +
      dl([['Altitude', esc(c.alt || '')], ['Varieties', esc(c.var)], ['Processing', esc(c.proc)], ['Harvest', esc(c.harvest)]]) +
      '<h4>Regions on this map</h4>' + regionList(name, null) +
      '<p class="mp-src">' + checkLine(name) + '<br>Sources: ' + cite(c.src) + '</p>' +
      '<div class="mp-actions"><button type="button" class="btn ghost" data-home="1">Back to overview</button></div>';
    bindPanel(); bindRank(name);
    if (zoom) fit(cbox[name]);
  }
  function bindRank(name) {
    $$('[data-rk]', panel).forEach(function (b) { b.addEventListener('click', function () {
      rkKey[name] = b.getAttribute('data-rk'); $('#rk-host', panel).innerHTML = rankBlock(name, rkKey[name]);
      $$('#rk-host [data-pick]', panel).forEach(function (x) { x.addEventListener('click', function () { selectRegion(R[+x.getAttribute('data-pick')], true); }); });
      bindRank(name);
    }); });
  }
