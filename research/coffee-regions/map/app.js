/* Interactive layer for the coffee regions atlas: world map (pan/zoom SVG, no libraries), producer chart, region explorer.
   Data comes from the JSON blocks in the page (world-data, meta-data). */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function data(id) { return JSON.parse(document.getElementById(id).textContent); }
  function S(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function H(tag, attrs, html) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (html !== undefined) e.innerHTML = html;
    return e;
  }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'); }
  function fmt(n, d) { return Number(n).toLocaleString('en-GB', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function chips(container, items, active, onPick) {
    container.innerHTML = '';
    items.forEach(function (it) {
      var b = H('button', { type: 'button', 'class': 'chip', 'aria-pressed': String(it.value === active) }, it.label);
      b.addEventListener('click', function () {
        $$('.chip', container).forEach(function (c) { c.setAttribute('aria-pressed', 'false'); });
        b.setAttribute('aria-pressed', 'true');
        onPick(it.value);
      });
      container.appendChild(b);
    });
  }
  var W = data('world-data'), M = data('meta-data');
  var SP = { A: 'Arabica', R: 'Robusta', AR: 'Arabica and robusta', L: 'Liberica / excelsa' };
  var CONT = { Africa: 'Africa', Arabia: 'Arabian Peninsula', Asia: 'Asia', Pacific: 'Pacific and Oceania', Caribbean: 'Caribbean', 'Central America': 'Mexico and Central America', 'South America': 'South America' };
  function rank(c) { var u = M.usda[c]; return u ? u[1] : (M.fao[c] ? M.fao[c] / 16.667 / 1000 : 0); }   // thousand bags, for label priority
  function cite(ids) { return ids.map(function (id) { var s = M.sources[id]; return s ? '<a href="' + esc(s[1]) + '" target="_blank" rel="noopener">' + esc(s[0]) + '</a>' : ''; }).join('; '); }

  /* ================================================================== MAP (MapLibre GL on satellite imagery) */
  var frame = $('.map-frame'), tipEl = $('#tip'), labelHost = $('#mlabels');
  var R = W.regions, CT = W.countries;
  var COL = { A: '#ff7a2f', R: '#14c9c2', AR: '#ffd23f', L: '#c98cff' };      // species colours chosen to read on imagery
  var BELT = [-162, -34, 155, 66];                                           // lon/lat box shown by the World chip
  var TROP = 23.4365;
  var SAT_ATTR = 'Imagery © <a href="https://www.esri.com" target="_blank" rel="noopener">Esri</a>, Vantor, Earthstar Geographics and the GIS User Community';
  var ready = false;

  function decode(g) {                                                       // compact rings -> GeoJSON MultiPolygon coordinates
    return g.map(function (poly) {
      return poly.map(function (f) {
        var x = f[0], y = f[1], ring = [[x / 1000 - 180, 90 - y / 1000]];
        for (var i = 2; i < f.length; i += 2) { x += f[i]; y += f[i + 1]; ring.push([x / 1000 - 180, 90 - y / 1000]); }
        ring.push(ring[0]); return ring;
      });
    });
  }
  function union(boxes) {
    var b = [1e9, 1e9, -1e9, -1e9];
    boxes.forEach(function (x) { b = [Math.min(b[0], x[0]), Math.min(b[1], x[1]), Math.max(b[2], x[2]), Math.max(b[3], x[3])]; });
    return b;
  }
  var byCountry = {}, byCont = {};
  var regFC = { type: 'FeatureCollection', features: [] }, ptFC = { type: 'FeatureCollection', features: [] };
  R.forEach(function (r, i) {
    r.i = i;
    if (r.g) regFC.features.push({ type: 'Feature', properties: { i: i, sp: r.sp, cty: r.country }, geometry: { type: 'MultiPolygon', coordinates: decode(r.g) } });
    else { r.box = [r.p[0] - 0.5, r.p[1] - 0.5, r.p[0] + 0.5, r.p[1] + 0.5]; ptFC.features.push({ type: 'Feature', properties: { i: i, sp: r.sp, cty: r.country }, geometry: { type: 'Point', coordinates: r.p } }); }
    (byCountry[r.country] = byCountry[r.country] || []).push(r);
    var ct = M.countries[r.country].cont; (byCont[ct] = byCont[ct] || []).push(r);
  });
  // administrative units behind each growing zone (dashed), and named producers (points)
  var admFC = { type: 'FeatureCollection', features: R.filter(function (r) { return r.ga; }).map(function (r) { return { type: 'Feature', properties: { i: r.i, cty: r.country, sp: r.sp }, geometry: { type: 'MultiPolygon', coordinates: decode(r.ga) } }; }) };
  var PRD = (M.prod && M.prod.list) || [], byRegP = {}, byCtyP = {};
  var KIND = { coop: 'Co-operative', estate: 'Estate / farm', station: 'Mill / washing station', exporter: 'Exporter', assoc: 'Association / institute' };
  var KCOL = { coop: '#6ef08f', estate: '#ffffff', station: '#6fcfff', exporter: '#ff9fd9', assoc: '#c8c2b8' };
  PRD.forEach(function (p, i) { p.i = i; if (p.region) (byRegP[p.country + '|' + p.region] = byRegP[p.country + '|' + p.region] || []).push(p); (byCtyP[p.country] = byCtyP[p.country] || []).push(p); });
  var prodFC = { type: 'FeatureCollection', features: PRD.map(function (p) { return { type: 'Feature', properties: { i: p.i, k: p.kind }, geometry: { type: 'Point', coordinates: p.ll } }; }) };
  var kColor = ['match', ['get', 'k'], 'coop', KCOL.coop, 'estate', KCOL.estate, 'station', KCOL.station, 'exporter', KCOL.exporter, KCOL.assoc];
  var cbox = {};
  Object.keys(byCountry).forEach(function (k) { cbox[k] = union(byCountry[k].map(function (r) { return r.box; })); });
  var ctFC = { type: 'FeatureCollection', features: CT.map(function (c) { return { type: 'Feature', properties: { name: c.name }, geometry: { type: 'MultiPolygon', coordinates: decode(c.g) } }; }) };
  var CTX = {}; CT.forEach(function (c) { CTX[c.name] = c; });
  var beltFC = { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[[-180, TROP], [180, TROP], [180, -TROP], [-180, -TROP], [-180, TROP]]] } };
  var tropFC = { type: 'FeatureCollection', features: [TROP, -TROP, 0].map(function (lat, i) { return { type: 'Feature', properties: { k: i < 2 ? 'tropic' : 'equator' }, geometry: { type: 'LineString', coordinates: [[-180, lat], [-90, lat], [0, lat], [90, lat], [180, lat]] } }; }) };

  var spColor = ['match', ['get', 'sp'], 'A', COL.A, 'R', COL.R, 'AR', COL.AR, 'L', COL.L, COL.A];
  var hov = ['boolean', ['feature-state', 'hover'], false];
  var NONE = ['==', ['get', 'i'], -1];
  var STYLE = {
    version: 8, projection: { type: 'mercator' },
    sources: {
      esri: { type: 'raster', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, maxzoom: 17, attribution: SAT_ATTR },
      ref: { type: 'raster', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, maxzoom: 14, attribution: 'Place names and borders © Esri, HERE, Garmin, OpenStreetMap contributors' },
      demT: { type: 'raster-dem', tiles: ['https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'], encoding: 'terrarium', tileSize: 512, maxzoom: 12, attribution: 'Terrain © <a href="https://mapterhorn.com/attribution" target="_blank" rel="noopener">Mapterhorn</a>' },
      dem: { type: 'raster-dem', tiles: ['https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'], encoding: 'terrarium', tileSize: 512, maxzoom: 12, attribution: 'Terrain © <a href="https://mapterhorn.com/attribution" target="_blank" rel="noopener">Mapterhorn</a>' },
      belt: { type: 'geojson', data: beltFC }, trop: { type: 'geojson', data: tropFC },
      countries: { type: 'geojson', data: ctFC },
      regions: { type: 'geojson', data: regFC, promoteId: 'i' }, points: { type: 'geojson', data: ptFC, promoteId: 'i' },
      admin: { type: 'geojson', data: admFC }, prod: { type: 'geojson', data: prodFC, promoteId: 'i' }
    },
    sky: { 'sky-color': '#5d8fc4', 'sky-horizon-blend': 0.6, 'horizon-color': '#cfe0ee', 'horizon-fog-blend': 0.7, 'fog-color': '#dfe6ea', 'fog-ground-blend': 0.25, 'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 1, 5, 1, 7, 0] },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': '#08161d' } },
      { id: 'sat', type: 'raster', source: 'esri', paint: { 'raster-saturation': 0.08, 'raster-contrast': 0.06, 'raster-fade-duration': 150 } },
      { id: 'alt', type: 'color-relief', source: 'dem', layout: { visibility: 'none' }, paint: { 'color-relief-opacity': 0.62, 'color-relief-color': ['interpolate', ['linear'], ['elevation'],
        0, 'rgba(255,214,102,0)', 599, 'rgba(255,214,102,0)', 600, 'rgba(255,224,120,1)', 1000, 'rgba(255,224,120,1)', 1001, 'rgba(255,150,40,1)', 1600, 'rgba(255,150,40,1)', 1601, 'rgba(200,60,25,1)', 2200, 'rgba(200,60,25,1)', 2201, 'rgba(200,60,25,0)'] } },
      { id: 'ref', type: 'raster', source: 'ref', layout: { visibility: 'none' }, paint: { 'raster-opacity': 0.95 } },
      { id: 'belt-fill', type: 'fill', source: 'belt', paint: { 'fill-color': '#ffcf6a', 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.14, 4, 0.1, 6, 0] } },
      { id: 'belt-line', type: 'line', source: 'trop', filter: ['==', ['get', 'k'], 'tropic'], paint: { 'line-color': '#ffd98a', 'line-width': 1.6, 'line-dasharray': [4, 3], 'line-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.95, 6, 0.9, 8, 0] } },
      { id: 'equator', type: 'line', source: 'trop', filter: ['==', ['get', 'k'], 'equator'], paint: { 'line-color': '#ffffff', 'line-width': 1, 'line-dasharray': [1, 3], 'line-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.55, 6, 0.5, 8, 0] } },
      { id: 'cty-hit', type: 'fill', source: 'countries', paint: { 'fill-color': '#000', 'fill-opacity': 0.003 } },
      { id: 'cty-line', type: 'line', source: 'countries', paint: { 'line-color': '#ffffff', 'line-opacity': ['interpolate', ['linear'], ['zoom'], 1, 0.5, 8, 0.7], 'line-width': ['interpolate', ['linear'], ['zoom'], 1, 0.6, 8, 1.4] } },
      { id: 'cty-sel', type: 'line', source: 'countries', filter: ['==', ['get', 'name'], ''], paint: { 'line-color': '#ffffff', 'line-width': 2.4, 'line-blur': 0.4 } },
      { id: 'adm-fill', type: 'fill', source: 'admin', maxzoom: 6, paint: { 'fill-color': spColor, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 0, 0.5, 3.5, 0.38, 5.5, 0] } },
      { id: 'reg-fill', type: 'fill', source: 'regions', filter: ['!=', ['get', 'sp'], 'AR'], paint: { 'fill-color': spColor, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 3, ['case', hov, 0.62, 0.42], 7, ['case', hov, 0.5, 0.3], 10, ['case', hov, 0.34, 0.18], 12, ['case', hov, 0.2, 0.08], 14, ['case', hov, 0.12, 0.03]] } },
      { id: 'reg-fill-ar', type: 'fill', source: 'regions', filter: ['==', ['get', 'sp'], 'AR'], paint: { 'fill-pattern': 'stripe', 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 3, ['case', hov, 0.85, 0.62], 7, ['case', hov, 0.7, 0.45], 10, ['case', hov, 0.5, 0.28], 12, ['case', hov, 0.3, 0.12], 14, ['case', hov, 0.16, 0.05]] } },
      { id: 'reg-casing', type: 'line', source: 'regions', paint: { 'line-color': '#000', 'line-opacity': 0.55, 'line-width': ['interpolate', ['linear'], ['zoom'], 3, 2, 10, 4, 14, 5], 'line-blur': 0.6 } },
      { id: 'reg-line', type: 'line', source: 'regions', paint: { 'line-color': spColor, 'line-width': ['interpolate', ['linear'], ['zoom'], 3, ['case', hov, 2, 1.1], 10, ['case', hov, 3.2, 2], 14, ['case', hov, 3.6, 2.4]] } },
      { id: 'reg-incty', type: 'line', source: 'regions', filter: ['==', ['get', 'cty'], ''], paint: { 'line-color': '#ffffff', 'line-width': 1.6, 'line-opacity': 0.95 } },
      { id: 'reg-sel-fill', type: 'fill', source: 'regions', filter: NONE, paint: { 'fill-color': spColor, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 4, 0.2, 10, 0.1, 13, 0] } },
      { id: 'reg-sel-casing', type: 'line', source: 'regions', filter: NONE, paint: { 'line-color': '#000', 'line-width': 7, 'line-opacity': 0.6, 'line-blur': 1 } },
      { id: 'reg-sel-line', type: 'line', source: 'regions', filter: NONE, paint: { 'line-color': '#ffffff', 'line-width': 3 } },
      { id: 'pt-halo', type: 'circle', source: 'points', paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 2, 10, 10, 16, 15, 26], 'circle-color': '#ffffff', 'circle-opacity': ['case', hov, 0.5, 0.25], 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1.4, 'circle-stroke-opacity': 0.85 } },
      { id: 'pt-dot', type: 'circle', source: 'points', paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 2, 5, 10, 8, 15, 12], 'circle-color': spColor, 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } },
      { id: 'pt-incty', type: 'circle', source: 'points', filter: ['==', ['get', 'cty'], ''], paint: { 'circle-radius': 14, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1.6 } },
      { id: 'pt-sel', type: 'circle', source: 'points', filter: NONE, paint: { 'circle-radius': 20, 'circle-color': 'rgba(255,255,255,0.12)', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 3 } },
      { id: 'adm-all', type: 'line', source: 'admin', layout: { visibility: 'none' }, paint: { 'line-color': '#ffffff', 'line-opacity': 0.5, 'line-width': 1, 'line-dasharray': [3, 3] } },
      { id: 'adm-line', type: 'line', source: 'admin', filter: NONE, paint: { 'line-color': '#ffffff', 'line-opacity': 0.85, 'line-width': 1.3, 'line-dasharray': [3, 2.5] } },
      { id: 'prod-halo', type: 'circle', source: 'prod', minzoom: 3.5, paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 4, 4.5, 9, 7, 14, 10], 'circle-color': '#000', 'circle-opacity': ['case', hov, 0.55, 0.35], 'circle-blur': 0.4 } },
      { id: 'prod-dot', type: 'circle', source: 'prod', minzoom: 3.5, paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 4, ['case', hov, 4.5, 3], 9, ['case', hov, 6.5, 5], 14, ['case', hov, 9, 7]], 'circle-color': kColor, 'circle-stroke-color': '#16110c', 'circle-stroke-width': 1.6 } },
      { id: 'prod-sel', type: 'circle', source: 'prod', filter: NONE, paint: { 'circle-radius': 13, 'circle-color': 'rgba(255,255,255,0.15)', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2.5 } }
    ]
  };
  var GROUPS = {
    regions: ['reg-fill', 'reg-fill-ar', 'reg-casing', 'reg-line', 'reg-incty', 'reg-sel-fill', 'reg-sel-casing', 'reg-sel-line', 'pt-halo', 'pt-dot', 'pt-incty', 'pt-sel', 'adm-line', 'adm-fill'],
    prod: ['prod-halo', 'prod-dot', 'prod-sel'], admin: ['adm-all'],
    belt: ['belt-fill', 'belt-line', 'equator'], countries: ['cty-line', 'cty-sel'], alt: ['alt'], ref: ['ref']
  };
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var map = new maplibregl.Map({
    container: 'map-gl', style: STYLE, bounds: [[BELT[0], BELT[1]], [BELT[2], BELT[3]]], fitBoundsOptions: { padding: 6 },
    minZoom: 0.6, maxZoom: 18.5, maxPitch: 80, attributionControl: false, cooperativeGestures: false, hash: false
  });
  window.__map = map;
  map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
  (function () {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'mz-reset'; b.title = 'Show the whole coffee belt'; b.setAttribute('aria-label', 'Show the whole coffee belt'); b.textContent = '⤢';
    var c = { onAdd: function () { var d = document.createElement('div'); d.className = 'maplibregl-ctrl maplibregl-ctrl-group'; d.appendChild(b); return d; }, onRemove: function () { b.parentNode.parentNode.removeChild(b.parentNode); } };
    map.addControl(c, 'top-right'); b.addEventListener('click', function () { $$('.chip', bar)[0].click(); });
  })();
  map.addControl(new maplibregl.FullscreenControl({ container: frame }), 'top-right');
  map.addControl(new maplibregl.ScaleControl({ unit: 'metric', maxWidth: 110 }), 'bottom-left');
  map.addControl(new maplibregl.AttributionControl({ compact: innerWidth < 640, customAttribution: 'Outlines: Natural Earth, geoBoundaries, IBGE · Map: <a href="https://maplibre.org" target="_blank" rel="noopener">MapLibre</a>' }), 'bottom-right');

  var errs = 0;
  map.on('error', function (e) {
    if (e && e.sourceId === 'esri' && ++errs === 4) { var n = $('#map-note'); n.hidden = false; n.textContent = 'Satellite tiles are not loading. Check your connection; outlines still work.'; }
  });
  function stripe() {
    var s = 16, d = new Uint8Array(s * s * 4), a = [255, 122, 47], t = [20, 201, 194];
    for (var y = 0; y < s; y++) for (var x = 0; x < s; x++) { var c = ((x + y) % s) < s / 2 ? a : t, k = (y * s + x) * 4; d[k] = c[0]; d[k + 1] = c[1]; d[k + 2] = c[2]; d[k + 3] = 255; }
    return { width: s, height: s, data: d };
  }
  map.on('styleimagemissing', function (e) { if (e.id === 'stripe' && !map.hasImage('stripe')) map.addImage('stripe', stripe(), { pixelRatio: 2 }); });
  map.on('load', function () { ready = true; map.resize(); worldView(false); if (!map.hasImage('stripe')) map.addImage('stripe', stripe(), { pixelRatio: 2 }); applyLayers(); applySel(); layoutLabels(); });

  // labels (HTML, collision-checked): country names, region names, point names, the Tropics
  var labels = [];
  function short(n) { return n.replace(/\s*\(.*\)\s*$/, ''); }
  function addLabel(text, ll, cls, prio, kind, dx) {
    var el = document.createElement('div'); el.className = 'ml ' + cls; el.textContent = text; labelHost.appendChild(el);
    labels.push({ el: el, ll: ll, prio: prio, kind: kind, len: text.length, dx: dx || 0, cls: cls, w: 0 });
  }
  CT.forEach(function (c) { if (byCountry[c.name]) addLabel(c.name.toUpperCase(), c.c, 'ml-cty', 1e6 + rank(c.name), 'cty'); });
  R.forEach(function (r) {
    if (r.g) addLabel(short(r.name), r.c, 'ml-reg', rank(r.country) - r.i * 0.001, 'reg');
    else addLabel(short(r.name), r.p, 'ml-pt', rank(r.country) + 500 - r.i * 0.001, 'reg', 17);
  });
  PRD.forEach(function (p) { addLabel(p.name, p.ll, 'ml-prod', -1e4 - p.i, 'prod', 9); });
  addLabel('Tropic of Cancer · 23.4°N', [-128, TROP], 'ml-trop', 9e9, 'trop'); addLabel('Tropic of Capricorn · 23.4°S', [-128, -TROP], 'ml-trop', 9e9, 'trop');
  var showLabels = true, showProd = true, selLabel = null;
  var lpending = false;
  function layoutLabels() {
    if (!ready || !showLabels) return;
    var w = frame.clientWidth, h = frame.clientHeight, z = map.getZoom(), placed = [];
    var globe = isGlobe();
    labels.sort(function (a, b) { return (b === selLabel) - (a === selLabel) || b.prio - a.prio; });
    labels.forEach(function (l) {
      var show = true, p = null;
      if (l.kind === 'reg' && z < 2.4 && l !== selLabel) show = false;
      if (l.kind === 'cty' && z > 5.4) show = false;
      if (l.kind === 'trop' && z > 5) show = false;
      if (l.kind === 'prod' && ((z < 9 && l !== selLabel) || !showProd)) show = false;
      if (globe && z < 4) show = false;
      if (show) { p = map.project(l.ll); if (p.x < -30 || p.y < -10 || p.x > w + 30 || p.y > h + 10) show = false; }
      if (show) {
        if (!l.w) l.w = l.el.offsetWidth || l.len * 6.4;
        var x0 = l.dx ? p.x + l.dx : p.x - l.w / 2, y0 = (l.kind === 'trop' ? p.y - 11 : p.y - 8), bx = [x0, y0, x0 + l.w, y0 + 17];
        if (l !== selLabel) for (var i = 0; i < placed.length; i++) { var q = placed[i]; if (bx[0] < q[2] && bx[2] > q[0] && bx[1] < q[3] && bx[3] > q[1]) { show = false; break; } }
        if (show) { placed.push(bx); l.el.style.transform = 'translate(' + Math.round(x0) + 'px,' + Math.round(y0) + 'px)'; }
      }
      l.el.style.display = show ? '' : 'none';
      l.el.classList.toggle('sel', l === selLabel);
    });
  }
  function schedule() { if (!lpending) { lpending = true; requestAnimationFrame(function () { lpending = false; layoutLabels(); }); } }
  map.on('move', schedule); map.on('resize', schedule);
  if ('ResizeObserver' in window) new ResizeObserver(function () { map.resize(); }).observe(frame);

  // hover tooltip + feature-state highlight, click selection
  var hovered = null;
  function setHover(f) {
    if (hovered) map.setFeatureState({ source: hovered.source, id: hovered.id }, { hover: false });
    hovered = f ? { source: f.source, id: f.id } : null;
    if (f) map.setFeatureState({ source: f.source, id: f.id }, { hover: true });
  }
  function tipFor(r) { return r.name + ' · ' + r.country + ' · ' + SP[r.sp] + (r.alt ? ' · ' + r.alt : '') + (r.g ? '' : ' (point)'); }
  var HITL = ['prod-dot', 'pt-dot', 'pt-halo', 'reg-fill', 'reg-fill-ar'];
  function hit(pt) {
    var fs = map.queryRenderedFeatures([[pt.x - 3, pt.y - 3], [pt.x + 3, pt.y + 3]], { layers: HITL.filter(function (id) { return map.getLayer(id) && map.getLayoutProperty(id, 'visibility') !== 'none'; }) });
    var pr = fs.filter(function (f) { return f.source === 'prod'; })[0];
    return pr || (fs.length ? fs[0] : null);
  }
  function tipForP(p) { return p.name + ' · ' + KIND[p.kind] + ' · ' + p.place; }
  var downAt = null;
  map.on('mousemove', function (e) {
    var f = hit(e.point);
    map.getCanvas().style.cursor = f || map.queryRenderedFeatures(e.point, { layers: ['cty-hit'] }).filter(function (x) { return byCountry[x.properties.name]; }).length ? 'pointer' : '';
    if (f) {
      if (!hovered || hovered.id !== f.id || hovered.source !== f.source) setHover(f);
      tipEl.textContent = f.source === 'prod' ? tipForP(PRD[f.properties.i]) : tipFor(R[f.properties.i]); tipEl.style.opacity = 1;
      tipEl.style.left = Math.min(innerWidth - 270, e.originalEvent.clientX + 14) + 'px'; tipEl.style.top = (e.originalEvent.clientY + 16) + 'px';
    } else { setHover(null); hideTip(); }
  });
  map.on('mouseout', function () { setHover(null); hideTip(); });
  map.on('click', function (e) {
    var f = hit(e.point);
    if (f && f.source === 'prod') return selectProducer(PRD[f.properties.i], false);
    if (f) return selectRegion(R[f.properties.i], false);
    var c = map.queryRenderedFeatures(e.point, { layers: ['cty-hit'] }).filter(function (x) { return byCountry[x.properties.name]; })[0];
    if (c) selectCountry(c.properties.name, true);
  });
  function tipMove(e) {                                                       // used by the producer chart
    var t = e.target.closest && e.target.closest('[data-tip]');
    if (!t) return hideTip();
    tipEl.textContent = t.getAttribute('data-tip'); tipEl.style.opacity = 1;
    tipEl.style.left = Math.min(innerWidth - 270, e.clientX + 14) + 'px'; tipEl.style.top = (e.clientY + 16) + 'px';
  }
  function hideTip() { tipEl.style.opacity = 0; }

  // camera
  var terrainOn = false;
  function isGlobe() { var p = map.getProjection && map.getProjection(); return !!(p && p.type === 'globe'); }
  function dur(ms) { return reduce ? 0 : ms; }
  function fit(box, o) {
    var pad = Math.max(30, Math.min(frame.clientWidth, frame.clientHeight) * 0.08);
    map.fitBounds([[box[0], box[1]], [box[2], box[3]]], Object.assign({ padding: pad, duration: dur(1500), maxZoom: 12, pitch: terrainOn ? 55 : 0, bearing: terrainOn ? map.getBearing() : 0 }, o || {}));
  }
  function worldView(animate) {
    var z = Math.max(0.6, Math.log(frame.clientWidth / 512 * 360 / 312) / Math.LN2);
    var o = { center: [-3.5, 39], zoom: z, pitch: 0, bearing: 0 };
    if (animate) map.easeTo(Object.assign(o, { duration: dur(1500) })); else map.jumpTo(o);
  }
  function flyToRegion(r) {
    if (r.g) fit(r.box, { maxZoom: 12.5 });
    else map.flyTo({ center: r.p, zoom: 11, duration: dur(2200), pitch: terrainOn ? 55 : 0, essential: true });
  }

  // layer toggles
  function setGroup(k, on) { (GROUPS[k] || []).forEach(function (id) { if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none'); }); }
  function applyLayers() { $$('#map-layers input[data-layer]').forEach(function (cb) { var k = cb.getAttribute('data-layer'); if (GROUPS[k]) setGroup(k, cb.checked); }); }
  function setTerrain(on) {
    terrainOn = on;
    if (on) { if (isGlobe()) { map.setProjection({ type: 'mercator' }); var g = $('#map-layers input[data-layer="globe"]'); if (g) g.checked = false; }
      map.setTerrain({ source: 'demT', exaggeration: 1.6 }); map.easeTo({ pitch: 60, duration: dur(1200) }); }
    else { map.setTerrain(null); map.easeTo({ pitch: 0, bearing: 0, duration: dur(900) }); }
  }
  $$('#map-layers input[data-layer]').forEach(function (cb) {
    cb.addEventListener('change', function () {
      var k = cb.getAttribute('data-layer');
      if (!ready) return;
      if (GROUPS[k]) { setGroup(k, cb.checked); if (k === 'prod') { showProd = cb.checked; schedule(); } }
      else if (k === 'labels') { showLabels = cb.checked; labelHost.style.display = cb.checked ? '' : 'none'; if (cb.checked) layoutLabels(); }
      else if (k === 'terrain') setTerrain(cb.checked);
      else if (k === 'globe') {
        if (cb.checked && terrainOn) { var t = $('#map-layers input[data-layer="terrain"]'); t.checked = false; setTerrain(false); }
        map.setProjection({ type: cb.checked ? 'globe' : 'mercator' }); schedule();
        if (cb.checked) map.easeTo({ center: [12, 8], zoom: 1.9, duration: dur(1200) }); else worldView(true);
      }
    });
  });

  // selection and panel
  var panel = $('#map-panel'), sel = null, selC = null, selP = null;
  function applySel() {
    if (!ready) return;
    var r = sel, cn = selC;
    map.setFilter('reg-sel-fill', r && r.g ? ['==', ['get', 'i'], r.i] : NONE);
    map.setFilter('reg-sel-casing', r && r.g ? ['==', ['get', 'i'], r.i] : NONE);
    map.setFilter('reg-sel-line', r && r.g ? ['==', ['get', 'i'], r.i] : NONE);
    map.setFilter('pt-sel', r && !r.g ? ['==', ['get', 'i'], r.i] : NONE);
    map.setFilter('reg-incty', ['==', ['get', 'cty'], cn || '']);
    map.setFilter('pt-incty', ['==', ['get', 'cty'], cn || '']);
    map.setFilter('cty-sel', ['==', ['get', 'name'], (!r && !selP && cn) || '']);
    map.setFilter('adm-line', r ? ['==', ['get', 'i'], r.i] : cn ? ['==', ['get', 'cty'], cn] : NONE);
    map.setFilter('prod-sel', selP ? ['==', ['get', 'i'], selP.i] : NONE);
    selLabel = null;
    if (selP) labels.forEach(function (l) { if (l.kind === 'prod' && l.el.textContent === selP.name) selLabel = l; });
    if (r && !selP) labels.forEach(function (l) { if (l.kind === 'reg' && l.el.textContent === short(r.name) && l.ll[0] === (r.g ? r.c : r.p)[0] && l.ll[1] === (r.g ? r.c : r.p)[1]) selLabel = l; });
    schedule();
  }
  function clearSel() { sel = null; selC = null; selP = null; applySel(); }

  function usdaLine(c) {
    var u = M.usda[c], f = M.fao[c], out = [];
    if (u) out.push('<b>' + fmt(u[1] / 1000, 1) + ' M bags</b> forecast 2026/27 (' + fmt(u[0] / 1000, 1) + ' M in 2025/26), USDA, ' + (M.usda_rank[c] ? '#' + M.usda_rank[c] + ' of ' + M.usda_n + ' listed' : ''));
    var f2 = DP.countries[c] && DP.countries[c].fao;
    if (f2) out.push(fmt(f2.t / 1e6, 2) + ' Mt green coffee in ' + f2.y + ', FAOSTAT'); else if (f) out.push(fmt(f / 1e6, 2) + ' Mt green coffee in 2023, FAOSTAT');
    if (!u && !f) out.push('Small or not separately reported by USDA and FAOSTAT');
    return out.join('<br>');
  }
  function dl(rows) {
    return '<dl class="mp-facts">' + rows.filter(function (r) { return r[1]; }).map(function (r) { return '<div><dt>' + r[0] + '</dt><dd>' + r[1] + '</dd></div>'; }).join('') + '</dl>';
  }
  function regionList(c, cur) {
    return '<div class="mp-sibs">' + byCountry[c].map(function (x) { return '<button type="button" class="chip mini' + (x === cur ? '" aria-pressed="true' : '') + '" data-pick="' + x.i + '">' + esc(short(x.name)) + '</button>'; }).join('') + '</div>';
  }
  function bindPanel() {
    $$('[data-pick]', panel).forEach(function (b) { b.addEventListener('click', function () { selectRegion(R[+b.getAttribute('data-pick')], true); }); });
    $$('[data-country]', panel).forEach(function (b) { b.addEventListener('click', function () { selectCountry(b.getAttribute('data-country'), true); }); });
    $$('[data-fly]', panel).forEach(function (b) { b.addEventListener('click', function () { flyToRegion(R[+b.getAttribute('data-fly')]); }); });
    $$('[data-home]', panel).forEach(function (b) { b.addEventListener('click', function () { home(); }); });
    $$('[data-prod]', panel).forEach(function (b) { b.addEventListener('click', function () { selectProducer(PRD[+b.getAttribute('data-prod')], true); }); });
    $$('[data-pfly]', panel).forEach(function (b) { b.addEventListener('click', function () { var p = PRD[+b.getAttribute('data-pfly')]; map.flyTo({ center: p.ll, zoom: 12.5, duration: dur(2200), pitch: terrainOn ? 55 : 0, essential: true }); }); });
  }
  function checkLine(c) {
    return M.countries[c].chk === 'v'
      ? '<span class="chk ok">Region figures checked against the sources below in this build.</span>'
      : '<span class="chk">Compiled from the general references below; not independently field-checked. Treat altitude and cup notes as typical, not exact.</span>';
  }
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
  function kdot(k) { return '<i class="kd" style="background:' + KCOL[k] + '"></i>'; }
  function prodList(ps, showRegion) {
    return '<ul class="mp-prod">' + ps.map(function (p) {
      return '<li>' + kdot(p.kind) + '<button type="button" class="linkish" data-prod="' + p.i + '">' + esc(p.name) + '</button> <span class="u">' + KIND[p.kind] + ' · ' + esc(p.desc) + (showRegion && p.region ? ' · ' + esc(short(p.region)) : '') + '</span> <a class="ext" href="' + esc(p.url) + '" target="_blank" rel="noopener" aria-label="Website of ' + esc(p.name) + '">site ↗</a></li>';
    }).join('') + '</ul>';
  }
  function histChart(h, name) {
    if (!h || !h.p) return '';
    var ys = h.p.map(function (v, i) { return [h.y0 + i, v]; }).filter(function (x) { return x[1] !== null && x[1] !== undefined; });
    if (ys.length < 5) return '';
    var Wd = 300, Ht = 86, l = 4, r = 4, t = 10, b = 16, max = Math.max.apply(null, ys.map(function (x) { return x[1]; })) || 1;
    var y0 = ys[0][0], y1 = ys[ys.length - 1][0];
    function X(y) { return l + (Wd - l - r) * (y - y0) / Math.max(1, y1 - y0); } function Y(v) { return t + (Ht - t - b) * (1 - v / max); }
    var line = ys.map(function (x, i) { return (i ? 'L' : 'M') + X(x[0]).toFixed(1) + ' ' + Y(x[1]).toFixed(1); }).join(' ');
    var area = line + ' L' + X(y1).toFixed(1) + ' ' + Y(0) + ' L' + X(y0).toFixed(1) + ' ' + Y(0) + ' Z';
    var pk = ys.reduce(function (a, x) { return x[1] > a[1] ? x : a; }), last = ys[ys.length - 1], first = ys[0];
    var dec = Math.round(y0 / 10) * 10, ticks = '';
    for (var y = Math.ceil(y0 / 20) * 20; y <= y1; y += 20) ticks += '<text x="' + X(y).toFixed(1) + '" y="' + (Ht - 3) + '" class="tick" text-anchor="middle">' + y + '</text><line x1="' + X(y).toFixed(1) + '" x2="' + X(y).toFixed(1) + '" y1="' + t + '" y2="' + (Ht - b) + '" class="grid"/>';
    var chg = first[1] ? (100 * (last[1] - first[1]) / first[1]) : null;
    return '<h4>Production since ' + y0 + '</h4><svg class="hist" viewBox="0 0 ' + Wd + ' ' + Ht + '" role="img" aria-label="' + esc(name) + ' green coffee production ' + y0 + ' to ' + y1 + '">' + ticks +
      '<path d="' + area + '" class="ha"/><path d="' + line + '" class="hl"/><circle cx="' + X(pk[0]).toFixed(1) + '" cy="' + Y(pk[1]).toFixed(1) + '" r="2.6" class="hp"/></svg>' +
      '<p class="mp-src" style="margin-top:2px">' + fmt(first[1]) + ' t in ' + first[0] + ' → <b>' + fmt(last[1]) + ' t in ' + last[0] + '</b>' + (chg !== null && first[1] > 0 ? ' (' + (chg >= 0 ? '+' : '') + fmt(chg) + '%)' : '') + '; peak ' + fmt(pk[1]) + ' t in ' + pk[0] + '. Green coffee, FAOSTAT (includes FAO estimates)' + ds('faoh') + '</p>';
  }
  function deepNotes(name) {
    var d = ctry(name), s = '';
    if (d.notes) s += '<ul class="mp-notes">' + d.notes.map(function (n) { return '<li>' + esc(n[0]) + ds(n[1]) + '</li>'; }).join('') + '</ul>';
    if (byCtyP[name]) s += '<h4>Producers on the map (' + byCtyP[name].length + ')</h4>' + prodList(byCtyP[name], true) + '<p class="mp-src">Examples with a working public website, not a ranking. Links checked ' + esc(M.prod.meta.checked_txt) + '.</p>';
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
      (name === 'Mexico' ? '<br>Output is coffee cherry (café cereza), as SIAP publishes it; green coffee is roughly a fifth to a sixth of that weight.' : '') +
      (name === 'Honduras' ? '<br>Tonnes converted from IHCAFE quintales of 46 kg. Region totals are the departments drawn for each region.' : '') +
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
      var cher = d.tu === 'cherry';
      rows.push(['Production', d.t ? '<b>' + fmt(d.t) + ' t' + (cher ? ' of coffee cherry' : '') + '</b>' + (cher ? '' : d.qq ? ' (' + fmt(d.qq) + ' quintales of 46 kg)' : ' (' + fmt(d.t / 0.06) + ' bags)') + ', ' + d.year + src + (d.split && d.split[0] && d.split[1] ? '<br><span class="u">arabica ' + fmt(d.split[0]) + ' t · robusta ' + fmt(d.split[1]) + ' t</span>' : '') : (d.state ? '<span class="u">' + esc(d.note) + '</span>' + ds(d.state[2]) : np())]);
      if (d.share) rows.push(['Share of country', '<b>' + fmt(d.share, 1) + '%</b> ' + esc(d.share_base || 'of national production') + (d.t ? '' : ', ' + d.year + src)]);
      if (d.ha) rows.push(['Planted area', haAc(d.ha) + ', ' + d.year + (d.comb ? ' <span class="inh">combined figure, see note</span>' : '') + src + (d.ha_harv && d.ha_harv !== d.ha ? '<br><span class="u">harvested ' + haAc(d.ha_harv) + '</span>' : '') + (d.ha_bear ? '<br><span class="u">bearing ' + haAc(d.ha_bear) + '</span>' : '')]);
      if (d.t && d.ha_harv && cher) rows.push(['Yield', fmt(d.t * 1000 / d.ha_harv) + ' kg of cherry per harvested ha = ' + fmt(d.t * 1000 / d.ha_harv / HA_AC) + ' kg per acre']);
      else if (d.t && d.ha_harv) rows.push(['Yield', fmt(d.t * 1000 / d.ha_harv) + ' kg/ha harvested = ' + fmt(d.t * 1000 / d.ha_harv / HA_AC) + ' kg (' + fmt(d.t * 1000 / d.ha_harv / HA_AC * 2.20462) + ' lb) per acre']);
      else if (d.t && d.ha_bear) rows.push(['Yield', fmt(d.t * 1000 / d.ha_bear) + ' kg/ha bearing = ' + fmt(d.t * 1000 / d.ha_bear / HA_AC) + ' kg (' + fmt(d.t * 1000 / d.ha_bear / HA_AC * 2.20462) + ' lb) per acre']);
      if (d.farms) rows.push(['Farms', '<b>' + fmt(d.farms) + '</b> ' + (r.country === 'Colombia' ? 'registered producers' : 'holdings') + (d.farms_year ? ', ' + d.farms_year : ', ' + d.year) + ds(d.farms_src || d.src) + (d.farms_note ? '<br><span class="u">' + esc(d.farms_note) + '</span>' : '')]);
      else if (d.farms_detail) { var fd = d.farms_detail; rows.push(['Farms', '<b>' + fmt(fd.arab) + '</b> arabica and <b>' + fmt(fd.rob) + '</b> conilon farms (50+ trees), ' + fd.year + ds(fd.src) + '<br><span class="u">family farms: ' + fmt(fd.fam_arab) + ' arabica, ' + fmt(fd.fam_rob) + ' conilon</span>']); }
      else if (d.farms_note) rows.push(['Farms', np(esc(d.farms_note))]);
      else rows.push(['Farms', np()]);
    }
    var s = dl(rows);
    if (d && d.note && !d.state) s += '<p class="mp-src">' + esc(d.note) + '</p>';
    var ps = byRegP[r.country + '|' + r.name];
    s += '<h4>Producers' + (ps ? ' (' + ps.length + ')' : '') + '</h4>' + (ps ? prodList(ps) + '<p class="mp-src">Examples with a working public website, not a ranking. Click a name to see it on the map. Links checked ' + esc(M.prod.meta.checked_txt) + '.</p>' : '<p class="mp-src">' + np('None listed: no producer with a working public website was found for this region') + '</p>');
    return s;
  }
  function selectRegion(r, zoom) {
    sel = r; selC = r.country; selP = null; applySel();
    var c = M.countries[r.country], inh = r.inh || [];
    function f(k, v) { return v + (inh.indexOf(k) >= 0 ? ' <span class="inh">country-wide</span>' : ''); }
    var z = r.zone, zrow = z && z.ok ? 'Land between ' + fmt(z.lo) + (z.hi ? '–' + fmt(z.hi) : '+') + ' m inside the unit(s): <b>' + fmt(z.km2) + ' km²</b> <span class="u">(' + fmt(z.km2 * 247.105) + ' acres)</span> of ' + fmt(z.km2_admin) + ' km² (' + fmt(100 * z.km2 / Math.max(1, z.km2_admin)) + '%)' +
        ' <span class="inh">' + (z.by === 'region' ? 'derived' : z.by === 'set' ? 'derived, band set for the map' : 'derived from country range') + '</span><br><span class="u">Filled shape = terrain in this altitude band; dashed line = the administrative unit(s). Not a farm map.</span>' : 'Administrative outline' + (r.g ? '' : ' (point)') + ' <span class="u">(no altitude band to clip by)</span>';
    panel.innerHTML = '<span class="mp-rank sp-' + r.sp + '">' + SP[r.sp] + '</span> <span class="mp-geo">' + (z && z.ok ? 'Growing zone' : r.g ? 'Region outline' : 'Point location') + '</span>' +
      '<h3>' + esc(r.name) + '</h3><p class="mp-country"><button type="button" class="linkish" data-country="' + esc(r.country) + '">' + esc(r.country) + '</button> · ' + CONT[c.cont] + '</p>' +
      dl([['Altitude', f('alt', esc(r.alt || c.alt || 'not stated'))], ['Mapped area', zrow], ['Varieties', f('var', esc(r.var))], ['Processing', f('proc', esc(r.proc))], ['Harvest', f('harvest', esc(r.harvest))], ['Typical cup', esc(r.flavor || '')]]) +
      (r.note ? '<p class="mp-note">' + esc(r.note) + '</p>' : '') +
      '<h4>Volume, area and farms</h4>' + deepRegion(r) +
      '<h4>More in ' + esc(r.country) + '</h4>' + regionList(r.country, r) +
      '<p class="mp-src"><b>Country output:</b><br>' + usdaLine(r.country) + '</p><p class="mp-src">' + checkLine(r.country) + '<br>Sources: ' + cite(c.src) + '</p>' +
      '<div class="mp-actions"><button type="button" class="btn" data-fly="' + r.i + '">Fly to this region</button><button type="button" class="btn ghost" data-country="' + esc(r.country) + '">Zoom to ' + esc(r.country) + '</button><button type="button" class="btn ghost" data-home="1">Back to overview</button></div>';
    bindPanel();
    if (zoom !== false) flyToRegion(r);
  }
  var rkKey = {};
  function selectProducer(p, zoom) {
    var r = p.region ? byCountry[p.country].filter(function (x) { return x.name === p.region; })[0] : null;
    sel = r || null; selC = p.country; selP = p; applySel();
    var others = (p.region ? byRegP[p.country + '|' + p.region] : byCtyP[p.country]).filter(function (x) { return x !== p; });
    panel.innerHTML = '<span class="mp-rank r-region">' + kdot(p.kind) + KIND[p.kind] + '</span> <span class="mp-geo">Producer</span>' +
      '<h3>' + esc(p.name) + '</h3><p class="mp-country">' + (r ? '<button type="button" class="linkish" data-pick="' + r.i + '">' + esc(r.name) + '</button> · ' : '') + '<button type="button" class="linkish" data-country="' + esc(p.country) + '">' + esc(p.country) + '</button></p>' +
      '<p>' + esc(p.desc) + '.</p>' +
      dl([['Website', '<a href="' + esc(p.url) + '" target="_blank" rel="noopener">' + esc(p.url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '')) + ' ↗</a>' + (p.check === 'blocked' ? ' <span class="inh">site blocks automated checks</span>' : '')],
          ['Location', esc(p.place) + '<br><span class="u">' + (p.geo === 'set' ? 'Placed by hand near the farm or mill' : 'Point marks the town (OpenStreetMap geocoding), not the farm gate') + ' · ' + p.ll[1].toFixed(3) + ', ' + p.ll[0].toFixed(3) + '</span>'],
          ['Region', r ? esc(r.name) + (r.alt ? ' · ' + esc(r.alt) : '') + (p.fit === 'given-outside' ? '<br><span class="u">The town lies just outside the drawn zone; the producer sources from this region.</span>' : '') : '<span class="u">Not inside a mapped region</span>']]) +
      (others.length ? '<h4>Also in ' + esc(r ? short(r.name) : p.country) + '</h4>' + prodList(others) : '') +
      '<div class="mp-actions"><button type="button" class="btn" data-pfly="' + p.i + '">Zoom in on the imagery</button>' + (r ? '<button type="button" class="btn ghost" data-pick="' + r.i + '">Region details</button>' : '') + '<button type="button" class="btn ghost" data-home="1">Back to overview</button></div>';
    bindPanel();
    if (zoom !== false) map.flyTo({ center: p.ll, zoom: Math.max(map.getZoom(), 10.5), duration: dur(2000), pitch: terrainOn ? 55 : 0, essential: true });
  }
  function selectCountry(name, zoom) {
    sel = null; selC = name; selP = null; applySel();
    var c = M.countries[name], n = byCountry[name].length, pts = byCountry[name].filter(function (x) { return !x.g; }).length;
    panel.innerHTML = '<span class="mp-rank sp-' + c.sp + '">' + SP[c.sp] + '</span> <span class="mp-geo">' + n + ' region' + (n > 1 ? 's' : '') + (pts ? ' (' + pts + ' as points)' : '') + '</span>' +
      '<h3>' + esc(name) + '</h3><p class="mp-country">' + CONT[c.cont] + '</p>' +
      '<h4>Key figures</h4>' + deepCountry(name) + histChart(ctry(name).hist, name) +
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
  function home() {
    clearSel();
    var np = R.filter(function (r) { return !r.g; }).length;
    panel.innerHTML = '<span class="mp-rank r-region">Overview</span><h3>The coffee belt</h3>' +
      '<p>Coffee is grown in a band around the Equator, mostly between the Tropic of Cancer and the Tropic of Capricorn. Click a region, a country or a point to see its altitude, varieties, processing, harvest and typical cup, then zoom in on the satellite imagery down to individual hillsides.</p>' +
      '<h4>Key</h4><ul class="mp-key"><li><i class="lg k-a"></i>Arabica</li><li><i class="lg k-r"></i>Robusta</li><li><i class="lg k-ar"></i>Arabica and robusta</li><li><i class="lg k-l"></i>Liberica / excelsa</li><li><i class="lg k-adm"></i>Administrative unit behind a growing zone</li><li><i class="lg k-alt"></i>Altitude band, 600–2,200 m (layer)</li></ul><h4>Producers</h4><ul class="mp-key">' + Object.keys(KIND).map(function (k) { return '<li>' + kdot(k) + KIND[k] + '</li>'; }).join('') + '</ul>' +
      '<p class="mp-src">' + R.length + ' regions in ' + Object.keys(byCountry).length + ' countries. ' + R.filter(function (r) { return r.zone && r.zone.ok; }).length + ' are drawn as growing zones: the land inside the region\'s administrative units that lies within its typical coffee altitude, taken from elevation data. ' + PRD.length + ' named producers are pinned; zoom in to see their names.</p>';
    bindPanel();
  }
  // region jump chips
  var jumps = [{ value: 'world', label: 'World' }].concat(Object.keys(CONT).map(function (k) { return { value: k, label: CONT[k] }; }));
  var contBox = { world: BELT };
  Object.keys(byCont).forEach(function (k) { contBox[k] = union(byCont[k].map(function (r) { return r.box; })); });
  var bar = $('#map-regions');
  chips(bar, jumps, 'world', function (v) { $('#country-select').value = ''; $('#region-search').value = ''; home(); if (v === 'world') worldView(true); else fit(contBox[v], { maxZoom: 7 }); });
  // country select + search
  var sc = $('#country-select');
  Object.keys(byCountry).sort().forEach(function (k) { sc.appendChild(H('option', { value: k }, esc(k))); });
  function unchip() { $$('.chip', bar).forEach(function (c) { c.setAttribute('aria-pressed', 'false'); }); }
  sc.addEventListener('change', function () { if (sc.value) { unchip(); selectCountry(sc.value, true); } });
  var dlist = $('#region-list');
  R.forEach(function (r) { dlist.appendChild(H('option', { value: r.name + ' — ' + r.country })); });
  Object.keys(byCountry).forEach(function (k) { dlist.appendChild(H('option', { value: k })); });
  PRD.forEach(function (p) { dlist.appendChild(H('option', { value: p.name + ' · producer, ' + p.country })); });
  $('#region-search').addEventListener('change', function (e) {
    var v = e.target.value.trim().toLowerCase(); if (!v) return;
    var pp = PRD.filter(function (p) { return (p.name + ' · producer, ' + p.country).toLowerCase() === v; })[0];
    if (pp) { unchip(); return selectProducer(pp, true); }
    var hit = R.filter(function (r) { return (r.name + ' — ' + r.country).toLowerCase() === v; })[0] ||
      R.filter(function (r) { return r.name.toLowerCase().indexOf(v) >= 0; })[0];
    if (hit) { unchip(); return selectRegion(hit, true); }
    var c = Object.keys(byCountry).filter(function (k) { return k.toLowerCase().indexOf(v) >= 0; })[0];
    if (c) { unchip(); selectCountry(c, true); }
  });
  home();
  window.__atlas = { selectCountry: selectCountry, selectRegion: selectRegion, selectProducer: selectProducer, R: R, P: PRD };

  /* ================================================================== PRODUCER CHART */
  (function producers() {
    var host = $('#prod-chart'); if (!host) return;
    var rows = Object.keys(M.usda).map(function (k) { var u = M.usda[k]; return { name: k, a: u[0], b: u[1], ar: u[2], ro: u[3] }; });
    var mode = 'b';
    function draw() {
      rows.sort(function (x, y) { return y[mode] - x[mode]; });
      var Wd = 760, rowH = 24, l = 150, r = 70, t = 8, h = t + rows.length * rowH + 26, max = Math.max.apply(null, rows.map(function (x) { return x[mode]; }));
      var x = function (v) { return l + (Wd - l - r) * v / (Math.ceil(max / 10000) * 10000); };
      var s = '<svg class="chart" viewBox="0 0 ' + Wd + ' ' + h + '" role="img" aria-label="Coffee production by country, USDA">';
      for (var v = 0; v <= Math.ceil(max / 10000) * 10000; v += 10000) s += '<line x1="' + x(v) + '" x2="' + x(v) + '" y1="' + t + '" y2="' + (h - 22) + '" class="grid"/><text x="' + x(v) + '" y="' + (h - 6) + '" class="tick" text-anchor="middle">' + (v / 1000) + '</text>';
      rows.forEach(function (d, i) {
        var y = t + i * rowH, tot = d[mode], bw = x(tot) - l;
        s += '<g class="prow" data-country="' + esc(d.name) + '" tabindex="0"><rect x="0" y="' + y + '" width="' + Wd + '" height="' + rowH + '" class="hit"/>' +
          '<text x="' + (l - 8) + '" y="' + (y + 16) + '" class="tick strong" text-anchor="end">' + esc(d.name) + '</text>';
        if (mode === 'b' && d.ar !== null && d.ro !== null) {
          var aw = (x(d.ar) - l), rw2 = (x(d.ro) - l);
          s += '<rect x="' + l + '" y="' + (y + 4) + '" width="' + aw + '" height="' + (rowH - 8) + '" class="bar bar-a" data-tip="' + esc(d.name + ': arabica ' + fmt(d.ar / 1000, 1) + ' M bags') + '"/>' +
            '<rect x="' + (l + aw) + '" y="' + (y + 4) + '" width="' + rw2 + '" height="' + (rowH - 8) + '" class="bar bar-r" data-tip="' + esc(d.name + ': robusta ' + fmt(d.ro / 1000, 1) + ' M bags') + '"/>';
        } else {
          s += '<rect x="' + l + '" y="' + (y + 4) + '" width="' + bw + '" height="' + (rowH - 8) + '" class="bar ' + (mode === 'b' ? 'bar-u' : 'bar-a') + '" data-tip="' + esc(d.name + ': ' + fmt(tot / 1000, 1) + ' M bags' + (mode === 'b' ? ' (arabica/robusta split not itemised by USDA)' : '')) + '"/>';
        }
        s += '<text x="' + (x(tot) + 6) + '" y="' + (y + 16) + '" class="val">' + fmt(tot / 1000, 1) + '</text></g>';
      });
      s += '</svg>'; host.innerHTML = s;
      $$('.prow', host).forEach(function (g) {
        function go() { var c = g.getAttribute('data-country'); if (byCountry[c]) { selectCountry(c, true); $('#map').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' }); } }
        g.addEventListener('click', go); g.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(); });
      });
      $$('[data-tip]', host).forEach(function (e) { e.addEventListener('pointermove', tipMove); e.addEventListener('pointerleave', hideTip); });
    }
    chips($('#prod-mode'), [{ value: 'b', label: '2026/27 forecast' }, { value: 'a', label: '2025/26 estimate' }], 'b', function (v) { mode = v; draw(); });
    draw();
  })();

  /* ================================================================== REGION EXPLORER TABLE */
  (function explorer() {
    var tb = $('#reg-table tbody'); if (!tb) return;
    var fs = 'all', fc = 'all', q = '';
    function row(r) {
      var c = M.countries[r.country];
      return '<tr data-i="' + r.i + '"><th>' + esc(r.name) + '<button type="button" class="maplink" data-map="' + r.i + '" aria-label="Show ' + esc(r.name) + ' on the map">Map</button></th><td style="text-align:left">' + esc(r.country) + '</td><td style="text-align:left">' + SP[r.sp] + '</td><td style="text-align:left">' + esc(r.alt || (c.alt + ' (country)')) + '</td><td style="text-align:left">' + esc(r.harvest) + '</td><td style="text-align:left">' + esc(r.flavor || '') + '</td></tr>';
    }
    var order = R.slice().sort(function (a, b) { return a.country < b.country ? -1 : a.country > b.country ? 1 : a.i - b.i; });
    tb.innerHTML = order.map(row).join('');
    function filter() {
      var n = 0;
      $$('tr', tb).forEach(function (tr) {
        var r = R[+tr.getAttribute('data-i')], c = M.countries[r.country];
        var ok = (fs === 'all' || (fs === 'A' ? r.sp === 'A' || r.sp === 'AR' : fs === 'R' ? r.sp === 'R' || r.sp === 'AR' : r.sp === fs)) && (fc === 'all' || c.cont === fc) &&
          (!q || (r.name + ' ' + r.country + ' ' + (r.flavor || '') + ' ' + (r.var || '')).toLowerCase().indexOf(q) >= 0);
        tr.hidden = !ok; if (ok) n++;
      });
      $('#reg-count').textContent = n + ' of ' + R.length + ' regions';
    }
    chips($('#reg-species'), [{ value: 'all', label: 'All species' }, { value: 'A', label: 'Arabica' }, { value: 'R', label: 'Robusta' }, { value: 'L', label: 'Liberica' }], 'all', function (v) { fs = v; filter(); });
    chips($('#reg-cont'), [{ value: 'all', label: 'All continents' }].concat(Object.keys(CONT).map(function (k) { return { value: k, label: CONT[k] }; })), 'all', function (v) { fc = v; filter(); });
    $('#reg-q').addEventListener('input', function (e) { q = e.target.value.trim().toLowerCase(); filter(); });
    tb.addEventListener('click', function (e) {
      var b = e.target.closest('[data-map]'); if (!b) return;
      selectRegion(R[+b.getAttribute('data-map')], true); $('#map').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
    });
    filter();
  })();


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

  /* ================================================================== PRODUCER DIRECTORY */
  (function directory() {
    var tb = $('#prod-table tbody'); if (!tb) return;
    var fk = 'all', q = '';
    var order = PRD.slice().sort(function (a, b) { return a.country < b.country ? -1 : a.country > b.country ? 1 : (a.region || '') < (b.region || '') ? -1 : (a.region || '') > (b.region || '') ? 1 : a.name < b.name ? -1 : 1; });
    tb.innerHTML = order.map(function (p) {
      return '<tr data-p="' + p.i + '"><th>' + kdot(p.kind) + esc(p.name) + '<button type="button" class="maplink" data-pm="' + p.i + '" aria-label="Show ' + esc(p.name) + ' on the map">Map</button></th><td>' + KIND[p.kind] + '</td><td>' + esc(p.region ? short(p.region) : '—') + '</td><td>' + esc(p.country) + '</td><td>' + esc(p.place) + '</td><td><a href="' + esc(p.url) + '" target="_blank" rel="noopener">' + esc(p.url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '')) + '</a></td></tr>';
    }).join('');
    function filter() {
      var n = 0;
      $$('tr', tb).forEach(function (tr) {
        var p = PRD[+tr.getAttribute('data-p')];
        var ok = (fk === 'all' || p.kind === fk) && (!q || (p.name + ' ' + p.country + ' ' + (p.region || '') + ' ' + p.place + ' ' + p.desc).toLowerCase().indexOf(q) >= 0);
        tr.hidden = !ok; if (ok) n++;
      });
      $('#prod-count').textContent = n + ' of ' + PRD.length + ' producers in ' + Object.keys(byCtyP).length + ' countries';
    }
    chips($('#prod-kinds'), [{ value: 'all', label: 'All kinds' }].concat(Object.keys(KIND).map(function (k) { return { value: k, label: KIND[k] }; })), 'all', function (v) { fk = v; filter(); });
    $('#prod-q').addEventListener('input', function (e) { q = e.target.value.trim().toLowerCase(); filter(); });
    tb.addEventListener('click', function (e) {
      var b = e.target.closest('[data-pm]'); if (!b) return;
      unchip(); selectProducer(PRD[+b.getAttribute('data-pm')], true); $('#map').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
    });
    filter();
  })();

  /* ================================================================== THEME */
  (function theme() {
    var b = $('#theme'), root = document.documentElement;
    b.addEventListener('click', function () {
      var dark = root.getAttribute('data-theme') ? root.getAttribute('data-theme') === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
      root.setAttribute('data-theme', dark ? 'light' : 'dark');
    });
  })();
})();
