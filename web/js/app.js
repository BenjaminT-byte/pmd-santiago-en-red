/* ==========================================================================
   Santiago en Red · dashboard
   ========================================================================== */
(() => {
  'use strict';

  // ------------------------------------------------------------------------
  // Configuración y estado
  // ------------------------------------------------------------------------
  const FILES = {
    summary: 'data/summary.json',
    stops: 'data/stops.geojson',
    zones: 'data/zones.geojson',
    routes: 'data/routes.geojson',
    communes: 'data/communes.geojson',
    hospitals: 'data/hospitals.geojson',
    communities: 'data/route_communities.json',
    diff: 'data/feed_diff.json',
    lost: 'data/lost_stops.geojson',
    added: 'data/added_stops.geojson',
  };

  const COLORS = {
    green: '#10b981',
    lime: '#84cc16',
    yellow: '#f59e0b',
    orange: '#f97316',
    red: '#ef4444',
    cyan: '#22d3ee',
    violet: '#a78bfa',
    rose: '#fb7185',
    slate: '#64748b',
  };

  const state = {
    data: {},
    map: null,
    canvas: null,
    hoverTooltip: null,
    layers: {},
    basemaps: {},
    activeBasemap: 'dark',
    activeTab: 'resumen',
    zoneMetric: 'score',
    minScore: 0,
    onlyNo400: true,
    communeFilter: null,
    routeFilter: '',
    communityFilter: null,
    stopQuery: '',
    stopSort: 'criticality',
    lostVisible: false,
  };

  const $ = (id) => document.getElementById(id);
  const nf = new Intl.NumberFormat('es-CL');
  const nf1 = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 1 });
  const nf2 = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 2 });

  function numOrDash(value, formatter = nf1) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return '—';
    return formatter.format(value);
  }

  // ------------------------------------------------------------------------
  // Utilidades
  // ------------------------------------------------------------------------
  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (char) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[char]));
  }

  function fmtDate(iso) {
    if (!iso) return '—';
    const parts = String(iso).slice(0, 10).split('-');
    if (parts.length !== 3) return iso;
    return `${parts[2]}-${parts[1]}-${parts[0]}`;
  }

  function fmtDateTime(iso) {
    if (!iso) return '—';
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return fmtDate(iso);
    return date.toLocaleString('es-CL', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  }

  function scoreClass(value) {
    if (value >= 80) return 'extreme';
    if (value >= 60) return 'high';
    if (value >= 40) return 'warn';
    if (value >= 20) return 'mid';
    return 'low';
  }

  function scoreColor(value) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return COLORS.slate;
    if (value >= 80) return COLORS.red;
    if (value >= 60) return COLORS.orange;
    if (value >= 40) return COLORS.yellow;
    if (value >= 20) return COLORS.lime;
    return COLORS.green;
  }

  function scoreBadge(value) {
    const v = Number(value) || 0;
    return `<span class="score-badge ${scoreClass(v)}">${nf1.format(v)}</span>`;
  }

  function distanceColor(value, max = 1500) {
    const ratio = Math.max(0, Math.min(1, Number(value || 0) / max));
    if (ratio >= 0.8) return COLORS.red;
    if (ratio >= 0.6) return COLORS.orange;
    if (ratio >= 0.4) return COLORS.yellow;
    if (ratio >= 0.2) return COLORS.lime;
    return COLORS.green;
  }

  function routeDiversityColor(value) {
    const v = Number(value) || 0;
    if (v >= 10) return COLORS.green;
    if (v >= 6) return COLORS.lime;
    if (v >= 3) return COLORS.yellow;
    if (v >= 1) return COLORS.orange;
    return COLORS.red;
  }

  function hospitalColor(value) {
    return distanceColor(value, 5000);
  }

  function stopColor(props) {
    const criticality = Number(props.criticality) || 0;
    if (criticality >= 80) return COLORS.red;
    if (criticality >= 60) return COLORS.orange;
    if (criticality >= 40) return COLORS.yellow;
    if ((Number(props.routes) || 0) >= 8) return COLORS.violet;
    return COLORS.cyan;
  }

  function metricColor(props) {
    switch (state.zoneMetric) {
      case 'nearest_stop_m':
        return distanceColor(props.nearest_stop_m, 1500);
      case 'route_count':
        return routeDiversityColor(props.route_count);
      case 'hospital_m':
        return hospitalColor(props.nearest_hospital_m);
      default:
        return scoreColor(props.score);
    }
  }

  function zoneOpacity(props) {
    if (state.zoneMetric === 'score') {
      return 0.06 + 0.5 * Math.min(1, (Number(props.score) || 0) / 100);
    }
    return 0.5;
  }

  function componentRow(label, value) {
    const pct = Math.round(Math.max(0, Math.min(1, Number(value) || 0)) * 100);
    return `
      <div class="component-row">
        <span>${esc(label)}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
        <b>${pct}%</b>
      </div>`;
  }

  function detailKpi(label, value) {
    return `<div class="detail-kpi"><span>${esc(label)}</span><strong>${value}</strong></div>`;
  }

  function chipList(values, max = 20) {
    const list = Array.isArray(values) ? values : [];
    if (!list.length) return '<span class="hint">Sin datos</span>';
    const chips = list.slice(0, max).map((value) => `<span class="chip">${esc(value)}</span>`).join('');
    const rest = list.length > max ? `<span class="chip">+${list.length - max}</span>` : '';
    return `<div class="chip-list">${chips}${rest}</div>`;
  }

  function showToast(message, timeout = 2600) {
    const toast = $('toast');
    toast.textContent = message;
    toast.classList.remove('hidden');
    window.clearTimeout(showToast._timer);
    showToast._timer = window.setTimeout(() => toast.classList.add('hidden'), timeout);
  }

  function debounce(fn, wait = 140) {
    let timer = null;
    return (...args) => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => fn(...args), wait);
    };
  }

  function emptyFeatureCollection() {
    return { type: 'FeatureCollection', features: [] };
  }

  // ------------------------------------------------------------------------
  // Carga de datos
  // ------------------------------------------------------------------------
  async function loadJSON(path) {
    const response = await fetch(path, { cache: 'no-store' });
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return response.json();
  }

  async function loadAll() {
    const entries = await Promise.all(
      Object.entries(FILES).map(async ([key, path]) => {
        try {
          return [key, await loadJSON(path)];
        } catch (error) {
          console.warn(`No se pudo cargar ${path}`, error);
          return [key, null];
        }
      })
    );
    return Object.fromEntries(entries);
  }

  // ------------------------------------------------------------------------
  // Mapa
  // ------------------------------------------------------------------------
  function initMap() {
    const meta = state.data.summary?.meta || {};
    const center = meta.map_center || [-33.4372, -70.6506];
    const zoom = meta.map_zoom || 11;

    state.map = L.map('map', {
      zoomControl: false,
      preferCanvas: true,
      minZoom: 9,
      maxZoom: 18,
      zoomSnap: 0.5,
      attributionControl: true,
    }).setView(center, zoom);

    L.control.zoom({ position: 'bottomright' }).addTo(state.map);
    L.control.scale({ position: 'bottomright', imperial: false }).addTo(state.map);

    state.canvas = L.canvas({ padding: 0.4 });
    state.hoverTooltip = L.tooltip({
      direction: 'top',
      offset: [0, -8],
      opacity: 1,
      className: 'pmd-tooltip',
    });

    // OSM no exige API key. El modo oscuro se obtiene con un filtro CSS sobre
    // las teselas, evitando los proveedores que ahora exigen credenciales.
    state.basemaps.dark = L.tileLayer(
      'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      {
        attribution: '&copy; OpenStreetMap contributors',
        className: 'basemap-dark',
        maxZoom: 19,
      }
    );
    state.basemaps.light = L.tileLayer(
      'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
      {
        attribution: '&copy; OpenStreetMap contributors',
        maxZoom: 19,
      }
    );
    state.basemaps.osm = L.tileLayer(
      'https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png',
      {
        attribution: '&copy; OpenStreetMap contributors · Tiles: HOT',
        subdomains: 'ab',
        maxZoom: 19,
      }
    );
    state.basemaps.dark.addTo(state.map);
  }

  function bindHover(layer, contentFn) {
    layer.on('mouseover', (event) => {
      state.hoverTooltip
        .setLatLng(event.latlng)
        .setContent(contentFn())
        .addTo(state.map);
    });
    layer.on('mouseout', () => {
      state.map.removeLayer(state.hoverTooltip);
    });
  }

  function zoneTooltip(props) {
    return `
      <div style="min-width:170px">
        <b>${esc(props.commune)}</b><br>
        Score <b>${nf1.format(props.score)}</b> · ${esc(props.access_class)}<br>
        Paradero más cercano: <b>${nf.format(props.nearest_stop_m)} m</b><br>
        Rutas: <b>${nf.format(props.route_count)}</b> · Paraderos: <b>${nf.format(props.stop_count)}</b><br>
        <span style="color:#94a3b8">${esc(props.reasons || '')}</span>
      </div>`;
  }

  function stopTooltip(props) {
    return `
      <div style="min-width:160px">
        <b>${esc(props.stop_name)}</b><br>
        ${esc(props.commune)} · ${esc(props.stop_id)}<br>
        Rutas: <b>${nf.format(props.routes)}</b> · Viajes/día: <b>${nf.format(props.trips)}</b><br>
        Hospital: <b>${nf.format(props.nearest_hospital_m)} m</b>
      </div>`;
  }

  function routeTooltip(props) {
    return `
      <div style="min-width:170px">
        <b>${esc(props.short_name)} · ${esc(props.long_name)}</b><br>
        ${nf.format(props.stops)} paraderos · ${nf.format(props.trips)} viajes/día<br>
        Comunidad <b>${esc(props.community)}</b>
      </div>`;
  }

  // ------------------------------------------------------------------------
  // Capas
  // ------------------------------------------------------------------------
  function buildZonesLayer() {
    const data = state.data.zones || emptyFeatureCollection();
    return L.geoJSON(data, {
      filter: (feature) => {
        const props = feature.properties || {};
        if ((Number(props.score) || 0) < state.minScore) return false;
        if (state.onlyNo400 && props.coverage_400) return false;
        if (state.communeFilter && props.commune !== state.communeFilter) return false;
        return true;
      },
      style: (feature) => {
        const props = feature.properties || {};
        return {
          fillColor: metricColor(props),
          fillOpacity: zoneOpacity(props),
          color: '#071018',
          weight: 0.3,
          opacity: 0.35,
        };
      },
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        bindHover(layer, () => zoneTooltip(props));
        layer.on('mouseover', () => {
          layer.setStyle({ weight: 1.3, color: '#e2e8f0', fillOpacity: 0.8 });
          if (layer.bringToFront) layer.bringToFront();
        });
        layer.on('mouseout', () => {
          layer.setStyle({
            weight: 0.3,
            color: '#071018',
            opacity: 0.35,
            fillOpacity: zoneOpacity(props),
          });
        });
        layer.on('click', () => {
          state.map.setView([props.lat, props.lon], 15, { animate: true });
          showZoneDetail(props);
        });
      },
      renderer: state.canvas,
    });
  }

  function buildStopsLayer() {
    const data = state.data.stops || emptyFeatureCollection();
    return L.geoJSON(data, {
      pointToLayer: (feature, latlng) => {
        const props = feature.properties || {};
        const radius = 2 + Math.min(5, (Number(props.routes) || 0) / 3);
        return L.circleMarker(latlng, {
          radius,
          color: '#071018',
          weight: 0.5,
          fillColor: stopColor(props),
          fillOpacity: 0.9,
          renderer: state.canvas,
        });
      },
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        bindHover(layer, () => stopTooltip(props));
        layer.on('mouseover', () => layer.setRadius(layer.getRadius() + 1.5));
        layer.on('mouseout', () => layer.setRadius(layer.getRadius() - 1.5));
        layer.on('click', () => {
          state.map.setView([props.lat, props.lon], 16, { animate: true });
          showStopDetail(props);
        });
      },
    });
  }

  function buildRoutesLayer() {
    const data = state.data.routes || emptyFeatureCollection();
    return L.geoJSON(data, {
      filter: (feature) => {
        const props = feature.properties || {};
        if (state.routeFilter && props.route_id !== state.routeFilter) return false;
        if (state.communityFilter != null && Number(props.community) !== Number(state.communityFilter)) {
          return false;
        }
        return true;
      },
      style: (feature) => {
        const props = feature.properties || {};
        return {
          color: props.color || COLORS.violet,
          weight: state.routeFilter ? 3.2 : 1.5,
          opacity: state.routeFilter ? 0.95 : 0.62,
        };
      },
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        bindHover(layer, () => routeTooltip(props));
        layer.on('mouseover', () => layer.setStyle({ weight: 3.4, opacity: 1 }));
        layer.on('mouseout', () => layer.setStyle({
          weight: state.routeFilter ? 3.2 : 1.5,
          opacity: state.routeFilter ? 0.95 : 0.62,
        }));
        layer.on('click', () => showRouteDetail(props));
      },
      renderer: state.canvas,
    });
  }

  function buildCommunesLayer() {
    const data = state.data.communes || emptyFeatureCollection();
    return L.geoJSON(data, {
      style: {
        fillColor: '#94a3b8',
        fillOpacity: 0.02,
        color: '#94a3b8',
        weight: 1,
        opacity: 0.55,
        dashArray: '4 4',
      },
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        bindHover(layer, () => `
          <div style="min-width:150px">
            <b>${esc(props.commune)}</b><br>
            ${nf.format(props.stops)} paraderos · ${nf.format(props.routes)} rutas<br>
            Desconexión: <b>${numOrDash(props.disconnection)}</b><br>
            Sin cobertura 400 m: <b>${props.has_zones ? `${numOrDash(props.no_400_pct)}%` : 'sin datos'}</b>
          </div>`);
        layer.on('click', () => {
          const bounds = layer.getBounds();
          if (bounds.isValid()) state.map.fitBounds(bounds, { padding: [30, 30] });
          showCommuneDetail(props);
        });
      },
    });
  }

  function buildHospitalsLayer() {
    const data = state.data.hospitals || emptyFeatureCollection();
    const icon = L.divIcon({
      className: '',
      html: '<div class="hospital-marker">✚</div>',
      iconSize: [18, 18],
      iconAnchor: [9, 9],
    });
    return L.geoJSON(data, {
      pointToLayer: (feature, latlng) => L.marker(latlng, { icon, riseOnHover: true }),
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        layer.bindTooltip(
          `<b>${esc(props.name)}</b><br>${esc(props.commune)} · paradero a ${nf.format(props.nearest_stop_m)} m`,
          { direction: 'top', offset: [0, -10] }
        );
        layer.on('click', () => showHospitalDetail(props));
      },
    });
  }

  function buildLostLayer() {
    const data = state.data.lost || emptyFeatureCollection();
    return L.geoJSON(data, {
      pointToLayer: (feature, latlng) => L.circleMarker(latlng, {
        radius: 4.5,
        color: '#450a0a',
        weight: 0.8,
        fillColor: COLORS.rose,
        fillOpacity: 0.95,
        renderer: state.canvas,
      }),
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        bindHover(layer, () => `
          <div style="min-width:180px">
            <b>${esc(props.stop_name)}</b><br>
            ${esc(props.commune)} · ${esc(props.stop_id)}<br>
            Viajes previos: <b>${nf.format(props.trips_prev)}</b><br>
            Rutas perdidas: <b>${esc(props.lost_routes_text || '—')}</b>
          </div>`);
        layer.on('click', () => {
          state.map.setView([props.lat, props.lon], 16, { animate: true });
          showLostStopDetail(props);
        });
      },
    });
  }

  function buildAddedLayer() {
    const data = state.data.added || emptyFeatureCollection();
    return L.geoJSON(data, {
      pointToLayer: (feature, latlng) => L.circleMarker(latlng, {
        radius: 4,
        color: '#052e16',
        weight: 0.8,
        fillColor: COLORS.green,
        fillOpacity: 0.95,
        renderer: state.canvas,
      }),
      onEachFeature: (feature, layer) => {
        const props = feature.properties || {};
        bindHover(layer, () => `
          <div style="min-width:170px">
            <b>${esc(props.stop_name)}</b><br>
            ${esc(props.commune)} · ${esc(props.stop_id)}<br>
            Rutas ahora: <b>${nf.format(props.routes_now)}</b>
          </div>`);
      },
    });
  }

  function initLayers() {
    state.layers.communes = buildCommunesLayer();
    state.layers.zones = buildZonesLayer();
    state.layers.routes = buildRoutesLayer();
    state.layers.hospitals = buildHospitalsLayer();
    state.layers.stops = buildStopsLayer();
    state.layers.lost = buildLostLayer();
    state.layers.added = buildAddedLayer();

    state.map.addLayer(state.layers.zones);
    state.map.addLayer(state.layers.hospitals);
  }

  function setLayerVisible(key, visible) {
    const layer = state.layers[key];
    if (!layer) return;
    if (visible) {
      state.map.addLayer(layer);
      if (key === 'communes') layer.bringToBack();
      if (key === 'routes') {
        layer.bringToBack();
        state.layers.stops?.bringToFront();
      }
    } else {
      state.map.removeLayer(layer);
    }
  }

  function rebuildZonesLayer() {
    const wasVisible = state.map.hasLayer(state.layers.zones);
    if (wasVisible) state.map.removeLayer(state.layers.zones);
    state.layers.zones = buildZonesLayer();
    if (wasVisible || $('toggleZones').checked) {
      state.map.addLayer(state.layers.zones);
      state.layers.zones.bringToBack();
      if (state.map.hasLayer(state.layers.communes)) state.layers.communes.bringToBack();
      state.layers.stops?.bringToFront();
    }
  }

  function rebuildRoutesLayer() {
    const wasVisible = state.map.hasLayer(state.layers.routes);
    if (wasVisible) state.map.removeLayer(state.layers.routes);
    state.layers.routes = buildRoutesLayer();
    if (wasVisible || $('toggleRoutes').checked) {
      state.map.addLayer(state.layers.routes);
      state.layers.routes.bringToBack();
      state.layers.stops?.bringToFront();
    }
  }

  function fitRoutes() {
    if (!state.map.hasLayer(state.layers.routes)) return;
    const bounds = state.layers.routes.getBounds();
    if (bounds.isValid()) state.map.fitBounds(bounds, { padding: [30, 30] });
  }

  // ------------------------------------------------------------------------
  // Render de paneles
  // ------------------------------------------------------------------------
  function renderAll() {
    renderSummary();
    renderZonesPanel();
    renderStopsPanel();
    renderCommunesPanel();
    renderRoutesPanel();
    renderComparison();
    renderHistogram();
    updateMapTitle();
    updateLegend();
  }

  function renderSummary() {
    const summary = state.data.summary;
    const kpis = summary.kpis || {};
    const meta = summary.meta || {};

    $('kpiStops').textContent = nf.format(kpis.stops || 0);
    $('kpiRoutes').textContent = nf.format(kpis.routes || 0);
    $('kpiTrips').textContent = nf.format(kpis.trips || 0);
    $('kpiCoverage').textContent = `${nf1.format(kpis.coverage_400_pct || 0)}%`;

    $('feedBadge').textContent = `Feed ${fmtDate(meta.current_feed)}`;
    $('generatedBadge').textContent = `Generado ${fmtDateTime(meta.generated_at)}`;

    const topZones = (summary.top_zones || []).slice(0, 5);
    $('topZonesMini').innerHTML = topZones.length
      ? topZones.map((zone, index) => `
        <button class="list-item" data-zone="${esc(zone.cell_id)}">
          <span class="rank">${index + 1}</span>
          <span class="list-main">
            <span class="list-title">${esc(zone.commune)}</span>
            <span class="list-sub">${nf.format(zone.nearest_stop_m)} m al paradero · ${nf.format(zone.route_count)} rutas</span>
          </span>
          ${scoreBadge(zone.score)}
        </button>`).join('')
      : '<p class="hint">Sin zonas para mostrar.</p>';

    const topStops = (summary.top_critical_stops || []).slice(0, 5);
    $('topStopsMini').innerHTML = topStops.length
      ? topStops.map((stop, index) => `
        <button class="list-item" data-stop="${esc(stop.stop_id)}">
          <span class="rank">${index + 1}</span>
          <span class="list-main">
            <span class="list-title">${esc(stop.stop_name)}</span>
            <span class="list-sub">${esc(stop.commune)} · ${nf.format(stop.nearest_hospital_m)} m a hospital</span>
          </span>
          ${scoreBadge(stop.criticality)}
        </button>`).join('')
      : '<p class="hint">Sin paraderos para mostrar.</p>';

    const callout = $('summaryCallout');
    callout.innerHTML = `
      <strong>Lectura rápida</strong>
      <p>${nf.format(kpis.zones_high || 0)} celdas superan un índice de 60 y ${nf.format(kpis.critical_stops || 0)} paraderos combinan alta centralidad con lejanía a hospitales. Usa las pestañas para explorar zonas, paraderos y comunas.</p>`;
  }

  function renderZonesPanel() {
    const features = (state.data.zones?.features || [])
      .filter((feature) => (Number(feature.properties.score) || 0) >= state.minScore)
      .filter((feature) => !state.onlyNo400 || !feature.properties.coverage_400)
      .filter((feature) => !state.communeFilter || feature.properties.commune === state.communeFilter)
      .sort((a, b) => (b.properties.score || 0) - (a.properties.score || 0));

    const total = features.length;
    const visible = features.slice(0, 80);
    $('zoneCount').textContent = `${nf.format(total)} zonas${state.communeFilter ? ` · ${state.communeFilter}` : ''}`;

    if (state.communeFilter) {
      $('zoneCount').innerHTML = `${nf.format(total)} zonas · ${esc(state.communeFilter)} <button class="link" data-clear-commune>quitar filtro</button>`;
    }

    $('zoneList').innerHTML = visible.length
      ? visible.map((feature, index) => {
        const props = feature.properties;
        return `
          <button class="list-item" data-zone="${esc(props.cell_id)}">
            <span class="rank">${index + 1}</span>
            <span class="list-main">
              <span class="list-title">${esc(props.commune)} · ${esc(props.access_class)}</span>
              <span class="list-sub">${nf.format(props.nearest_stop_m)} m al paradero · ${nf.format(props.route_count)} rutas · ${nf.format(props.stop_count)} paraderos</span>
            </span>
            ${scoreBadge(props.score)}
          </button>`;
      }).join('')
      : '<p class="hint">No hay zonas con los filtros actuales.</p>';
  }

  function stopSortValue(props) {
    switch (state.stopSort) {
      case 'pagerank': return Number(props.pagerank) || 0;
      case 'hospital': return Number(props.nearest_hospital_m) || 0;
      case 'routes': return Number(props.routes) || 0;
      case 'trips': return Number(props.trips) || 0;
      default: return Number(props.criticality) || 0;
    }
  }

  function renderStopsPanel() {
    const query = state.stopQuery.trim().toLowerCase();
    const features = (state.data.stops?.features || [])
      .filter((feature) => {
        if (!query) return true;
        const props = feature.properties;
        return `${props.stop_name} ${props.stop_id} ${props.commune}`.toLowerCase().includes(query);
      })
      .sort((a, b) => stopSortValue(b.properties) - stopSortValue(a.properties));

    const total = features.length;
    const visible = features.slice(0, 70);
    $('stopCount').textContent = `${nf.format(total)} paraderos`;

    $('stopList').innerHTML = visible.length
      ? visible.map((feature) => {
        const props = feature.properties;
        const value = state.stopSort === 'hospital'
          ? `${nf.format(props.nearest_hospital_m)} m`
          : state.stopSort === 'routes'
            ? `${nf.format(props.routes)} rutas`
            : state.stopSort === 'trips'
              ? `${nf.format(props.trips)} viajes`
              : nf1.format(props.criticality);
        return `
          <button class="list-item" data-stop="${esc(props.stop_id)}">
            <span class="list-main">
              <span class="list-title">${esc(props.stop_name)}</span>
              <span class="list-sub">${esc(props.commune)} · ${esc(props.stop_id)} · ${nf.format(props.routes)} rutas</span>
            </span>
            <span class="list-meta">
              <span class="list-value">${value}</span>
              <span class="list-unit">${state.stopSort === 'hospital' ? 'hospital' : state.stopSort === 'routes' ? 'rutas' : state.stopSort === 'trips' ? 'viajes' : 'criticidad'}</span>
            </span>
          </button>`;
      }).join('')
      : '<p class="hint">Sin resultados para la búsqueda.</p>';
  }

  function renderCommunesPanel() {
    const communes = state.data.summary?.communes || [];
    const rows = communes.map((commune) => {
      const hasData = Boolean(commune.has_zones);
      const width = hasData
        ? Math.max(2, Math.min(100, Number(commune.disconnection) || 0))
        : 0;
      return `
        <tr data-commune="${esc(commune.commune)}">
          <td>${esc(commune.commune)}${hasData ? '' : ' <small class="hint">sin celdas</small>'}</td>
          <td>${nf.format(commune.stops)}</td>
          <td>${nf.format(commune.routes)}</td>
          <td>${numOrDash(commune.stop_density_km2, nf2)}</td>
          <td>${hasData ? `${numOrDash(commune.no_400_pct)}%` : '—'}</td>
          <td class="bar-cell">
            <div class="bar-track"><div class="bar-fill hot" style="width:${width}%"></div></div>
            <small>${hasData ? numOrDash(commune.disconnection) : 'sin datos'}</small>
          </td>
        </tr>`;
    }).join('');
    $('communeTable').querySelector('tbody').innerHTML = rows || '<tr><td colspan="6">Sin datos</td></tr>';
  }

  function renderRoutesPanel() {
    const routes = state.data.routes?.features || [];
    const byId = new Map();
    for (const feature of routes) {
      const props = feature.properties || {};
      if (!byId.has(props.route_id)) byId.set(props.route_id, props);
    }
    const options = [...byId.values()]
      .sort((a, b) => String(a.short_name).localeCompare(String(b.short_name), 'es', { numeric: true }))
      .map((props) => `<option value="${esc(props.route_id)}">${esc(props.short_name)} · ${esc(props.long_name)}</option>`)
      .join('');
    $('routeSelect').innerHTML = `<option value="">Todas las rutas</option>${options}`;

    const communities = state.data.summary?.route_communities || [];
    $('communityCount').textContent = `${communities.length} comunidades`;
    $('communityList').innerHTML = communities.length
      ? communities.map((community) => `
        <div class="community-card" data-community="${community.community_id}">
          <div class="community-top">
            <span class="community-title">Comunidad ${community.community_id}</span>
            <span class="community-count">${nf.format(community.route_count)} rutas · ${nf.format(community.unique_stops)} paraderos</span>
          </div>
          <div class="community-routes">
            ${(community.route_names || []).slice(0, 10).map((name) => `<span class="route-chip">${esc(name)}</span>`).join('')}
            ${(community.route_names || []).length > 10 ? `<span class="route-chip">+${community.route_names.length - 10}</span>` : ''}
          </div>
        </div>`).join('')
      : '<p class="hint">Sin comunidades calculadas.</p>';
  }

  function renderComparison() {
    const diff = state.data.diff;
    if (!diff) return;
    const summary = diff.summary || {};
    $('diffRemoved').textContent = nf.format(summary.stops_removed || 0);
    $('diffAdded').textContent = nf.format(summary.stops_added || 0);
    $('diffLostRoutes').textContent = nf.format(summary.stops_with_lost_routes || 0);
    $('diffChangedRoutes').textContent = nf.format(summary.routes_modified || 0);

    const removed = (diff.removed_stops || []).slice(0, 12);
    $('removedStopsList').innerHTML = removed.length
      ? removed.map((stop) => `
        <div class="diff-item">
          <div class="diff-main">
            <strong>${esc(stop.stop_name)}</strong>
            <small>${esc(stop.commune)} · ${esc(stop.stop_id)} · paradero actual a ${nf.format(stop.nearest_current_stop_m)} m</small>
          </div>
          <span class="diff-tag">${nf.format(stop.trips_prev)} viajes</span>
        </div>`).join('')
      : '<p class="hint">No se eliminaron paraderos entre los feeds comparados.</p>';

    const changed = (diff.changed_stops || []).slice(0, 12);
    $('changedStopsList').innerHTML = changed.length
      ? changed.map((stop) => `
        <div class="diff-item">
          <div class="diff-main">
            <strong>${esc(stop.stop_name)}</strong>
            <small>${esc(stop.commune)} · perdió ${nf.format(stop.lost_routes_count)} rutas · ${nf.format(stop.trips_lost)} viajes/día</small>
          </div>
          <span class="diff-tag">${esc((stop.lost_routes || []).slice(0, 4).join(', '))}</span>
        </div>`).join('')
      : '<p class="hint">Ningún paradero común perdió rutas directas.</p>';

    const removedRoutes = (diff.removed_routes || []).slice(0, 10);
    $('removedRoutesList').innerHTML = removedRoutes.length
      ? removedRoutes.map((route) => `
        <div class="diff-item">
          <div class="diff-main">
            <strong>${esc(route.route_short_name)} · ${esc(route.route_long_name)}</strong>
            <small>${nf.format(route.stops_prev)} paraderos · ${nf.format(route.trips_prev)} viajes/día</small>
          </div>
          <span class="diff-tag">eliminada</span>
        </div>`).join('')
      : '<p class="hint">No se eliminaron rutas entre los feeds comparados.</p>';
  }

  function renderHistogram() {
    const histogram = state.data.summary?.histogram || [];
    const max = Math.max(...histogram.map((bin) => bin.count), 1);
    $('histogram').innerHTML = histogram.map((bin) => {
      const height = Math.max(4, Math.round((bin.count / max) * 100));
      const color = scoreColor((bin.from + bin.to) / 2);
      return `<div class="hist-bar" style="height:${height}%;background:${color}" data-label="${bin.from}–${bin.to}: ${nf.format(bin.count)}"></div>`;
    }).join('');
  }

  // ------------------------------------------------------------------------
  // Detalle
  // ------------------------------------------------------------------------
  function openDetail({ eyebrow, title, subtitle, body }) {
    $('detailEyebrow').textContent = eyebrow;
    $('detailTitle').textContent = title;
    $('detailSubtitle').textContent = subtitle || '';
    $('detailBody').innerHTML = body;
    $('detailPanel').classList.remove('hidden');
  }

  function closeDetail() {
    $('detailPanel').classList.add('hidden');
  }

  function showZoneDetail(props) {
    const reasons = props.reasons ? props.reasons.split(' · ') : [];
    const body = `
      <div class="detail-score">
        <div>
          <strong style="color:${scoreColor(props.score)}">${nf1.format(props.score)}</strong>
          <small>índice / 100</small>
        </div>
        <div class="score-copy">
          ${esc(props.access_class)}.<br>
          ${esc(reasons.slice(0, 2).join(' · ') || 'Zona con buena cobertura relativa.')}
        </div>
      </div>
      <div class="detail-grid">
        ${detailKpi('Paradero más cercano', `${nf.format(props.nearest_stop_m)} m`)}
        ${detailKpi('Hospital más cercano', `${nf.format(props.nearest_hospital_m)} m`)}
        ${detailKpi('Paraderos en la celda', nf.format(props.stop_count))}
        ${detailKpi('Rutas distintas', nf.format(props.route_count))}
        ${detailKpi('Viajes / día', nf.format(props.trips))}
        ${detailKpi('Comuna', esc(props.commune))}
      </div>
      <div class="detail-section">
        <h3>Componentes del índice</h3>
        ${componentRow('Acceso', props.s_access)}
        ${componentRow('Densidad', props.s_density)}
        ${componentRow('Diversidad', props.s_diversity)}
        ${componentRow('Frecuencia', props.s_frequency)}
        ${componentRow('Centralidad', props.s_centrality)}
        ${componentRow('Hospitales', props.s_hospital)}
      </div>
      <div class="detail-section">
        <h3>Paraderos cercanos</h3>
        <p>${esc(props.top_stops || 'Sin paraderos dentro de la celda.')}</p>
      </div>
      <div class="detail-section">
        <h3>Hospital de referencia</h3>
        <p>${esc(props.nearest_hospital_name || '—')}</p>
      </div>`;
    openDetail({
      eyebrow: `Zona · ${props.commune}`,
      title: `Celda ${props.cell_id}`,
      subtitle: `${props.access_class} · ${nf.format(props.nearest_stop_m)} m al paradero más cercano`,
      body,
    });
  }

  function showStopDetail(props) {
    const routes = Array.isArray(props.routes_list) ? props.routes_list : [];
    const body = `
      <div class="detail-score">
        <div>
          <strong style="color:${scoreColor(props.criticality)}">${nf1.format(props.criticality)}</strong>
          <small>criticidad / 100</small>
        </div>
        <div class="score-copy">
          Combina centralidad en el grafo y distancia al hospital más cercano.
        </div>
      </div>
      <div class="detail-grid">
        ${detailKpi('Rutas directas', nf.format(props.routes))}
        ${detailKpi('Viajes / día', nf.format(props.trips))}
        ${detailKpi('PageRank', nf2.format(props.pagerank))}
        ${detailKpi('Betweenness', nf2.format(props.betweenness))}
        ${detailKpi('Grado', nf.format(props.degree))}
        ${detailKpi('Comunidad', nf.format(props.community))}
        ${detailKpi('Hospital más cercano', `${nf.format(props.nearest_hospital_m)} m`)}
        ${detailKpi('Comuna', esc(props.commune))}
      </div>
      <div class="detail-section">
        <h3>Rutas que pasan por este paradero</h3>
        ${chipList(routes, 24)}
      </div>
      <div class="detail-section">
        <h3>Hospital de referencia</h3>
        <p>${esc(props.nearest_hospital_name || '—')}</p>
      </div>`;
    openDetail({
      eyebrow: `Paradero · ${props.commune}`,
      title: props.stop_name,
      subtitle: `${props.stop_id}${props.stop_code ? ` · ${props.stop_code}` : ''}`,
      body,
    });
  }

  function showRouteDetail(props) {
    const body = `
      <div class="detail-grid">
        ${detailKpi('Paraderos', nf.format(props.stops))}
        ${detailKpi('Viajes / día', nf.format(props.trips))}
        ${detailKpi('Longitud', props.length_km ? `${nf1.format(props.length_km)} km` : '—')}
        ${detailKpi('Comunidad', nf.format(props.community))}
        ${detailKpi('Tipo', props.route_type === 1 ? 'Metro' : props.route_type === 0 ? 'Tren' : 'Bus')}
        ${detailKpi('Sentido', props.direction_id)}
      </div>
      <div class="detail-section">
        <h3>Recorrido</h3>
        <p>${esc(props.long_name || '—')}</p>
      </div>
      <div class="detail-section">
        <h3>Acciones</h3>
        <button class="btn wide" data-action="filter-route" data-route="${esc(props.route_id)}">Destacar esta ruta</button>
        <button class="btn ghost wide" data-action="clear-route">Ver todas las rutas</button>
      </div>`;
    openDetail({
      eyebrow: `Ruta · comunidad ${props.community}`,
      title: `${props.short_name} · ${props.long_name}`,
      subtitle: `${props.route_id} · sentido ${props.direction_id}`,
      body,
    });
  }

  function showCommuneDetail(props) {
    const hasData = props.has_zones !== false;
    const body = `
      <div class="detail-score">
        <div>
          <strong style="color:${scoreColor(props.disconnection)}">${hasData ? numOrDash(props.disconnection) : '—'}</strong>
          <small>desconexión media</small>
        </div>
        <div class="score-copy">
          ${hasData
            ? `${numOrDash(props.no_400_pct)}% de las celdas analizadas queda a más de 400 m de un paradero.`
            : 'La comuna no tiene celdas dentro del área analizada (4 km desde un paradero). No se le asigna un índice.'}
        </div>
      </div>
      <div class="detail-grid">
        ${detailKpi('Área total', `${numOrDash(props.area_km2)} km²`)}
        ${detailKpi('Área analizada', `${numOrDash(props.analyzed_area_km2)} km²`)}
        ${detailKpi('Paraderos', nf.format(props.stops))}
        ${detailKpi('Rutas', nf.format(props.routes))}
        ${detailKpi('Densidad', `${numOrDash(props.stop_density_km2, nf2)} /km²`)}
        ${detailKpi('Sin cobertura 400 m', hasData ? `${numOrDash(props.no_400_pct)}%` : '—')}
        ${detailKpi('Sin cobertura 800 m', hasData ? `${numOrDash(props.no_800_pct)}%` : '—')}
      </div>
      <div class="detail-section">
        <h3>Acciones</h3>
        <button class="btn wide" data-action="filter-commune" data-commune="${esc(props.commune)}">Filtrar zonas de esta comuna</button>
        <button class="btn ghost wide" data-action="clear-commune">Quitar filtro de comuna</button>
      </div>`;
    openDetail({
      eyebrow: `Comuna · ${props.province || 'RM'}`,
      title: props.commune,
      subtitle: `${nf1.format(props.area_km2)} km² · ${nf.format(props.stops)} paraderos`,
      body,
    });
  }

  function showHospitalDetail(props) {
    const body = `
      <div class="detail-grid">
        ${detailKpi('Comuna', esc(props.commune))}
        ${detailKpi('Paradero más cercano', `${nf.format(props.nearest_stop_m)} m`)}
        ${detailKpi('Urgencia', esc(props.urgency || '—'))}
        ${detailKpi('Complejidad', esc(props.complexity || '—'))}
      </div>`;
    openDetail({
      eyebrow: 'Hospital · DEIS-MINSAL',
      title: props.name,
      subtitle: `${props.commune} · referencia para el análisis de acceso`,
      body,
    });
  }

  function showLostStopDetail(props) {
    const body = `
      <div class="detail-grid">
        ${detailKpi('Viajes previos', nf.format(props.trips_prev))}
        ${detailKpi('Rutas previas', nf.format(props.routes_prev))}
        ${detailKpi('Paradero actual más cercano', `${nf.format(props.nearest_current_stop_m)} m`)}
        ${detailKpi('Comuna', esc(props.commune))}
      </div>
      <div class="detail-section">
        <h3>Rutas perdidas</h3>
        <p>${esc(props.lost_routes_text || '—')}</p>
      </div>
      <div class="detail-section">
        <h3>Referencia actual</h3>
        <p>${esc(props.nearest_current_stop_name || 'Sin paradero cercano')}</p>
      </div>`;
    openDetail({
      eyebrow: 'Paradero perdido · comparación de feeds',
      title: props.stop_name,
      subtitle: `${props.stop_id} · ${props.commune}`,
      body,
    });
  }

  // ------------------------------------------------------------------------
  // Interacción
  // ------------------------------------------------------------------------
  function setTab(tab) {
    state.activeTab = tab;
    document.querySelectorAll('.tab').forEach((button) => {
      button.classList.toggle('active', button.dataset.tab === tab);
    });
    document.querySelectorAll('.panel').forEach((panel) => {
      panel.classList.toggle('active', panel.id === `panel-${tab}`);
    });

    if (tab === 'paraderos') {
      $('toggleStops').checked = true;
      setLayerVisible('stops', true);
    }
    if (tab === 'rutas') {
      $('toggleRoutes').checked = true;
      setLayerVisible('routes', true);
    }
    if (tab === 'comparacion') {
      $('toggleLost').checked = true;
      setLayerVisible('lost', true);
      state.lostVisible = true;
      $('btnLostLayer').textContent = 'Ocultar paraderos perdidos';
    }
    if (tab === 'comunas') {
      $('toggleCommunes').checked = true;
      setLayerVisible('communes', true);
    }
    updateMapTitle();
  }

  function updateMapTitle() {
    const titles = {
      resumen: ['Zonas de desconexión', 'Score 0–100 · celdas de 500 m'],
      zonas: ['Zonas de desconexión', 'Score 0–100 · celdas de 500 m'],
      paraderos: ['Paraderos y centralidad', 'Tamaño = rutas · color = criticidad'],
      comunas: ['Comunas de la Región Metropolitana', 'Densidad y brecha de cobertura'],
      rutas: ['Recorridos y comunidades', 'Líneas = rutas · chips = comunidades'],
      comparacion: ['Cambios entre feeds', 'Rojos = paraderos perdidos'],
      metodologia: ['Metodología del análisis', 'GTFS + PostGIS + Neo4j'],
    };
    const [title, subtitle] = titles[state.activeTab] || titles.resumen;
    $('mapTitle').querySelector('strong').textContent = title;
    $('mapSubtitle').textContent = subtitle;
  }

  function updateLegend() {
    const scale = $('legend').querySelector('.legend-scale');
    const labels = $('legend').querySelector('.legend-labels');
    let colors = [COLORS.green, COLORS.lime, COLORS.yellow, COLORS.orange, COLORS.red];
    let values = ['0', '20', '40', '60', '80', '100'];
    let title = 'Índice de desconexión';

    if (state.zoneMetric === 'nearest_stop_m') {
      title = 'Distancia al paradero (m)';
      values = ['0', '300', '600', '900', '1200', '1500+'];
    } else if (state.zoneMetric === 'route_count') {
      title = 'Rutas distintas por celda';
      colors = [COLORS.green, COLORS.lime, COLORS.yellow, COLORS.orange, COLORS.red];
      values = ['10+', '8', '6', '4', '2', '0'];
    } else if (state.zoneMetric === 'hospital_m') {
      title = 'Distancia a hospitales (m)';
      values = ['0', '1k', '2k', '3k', '4k', '5k+'];
    }

    $('legend').querySelector('.legend-head').textContent = title;
    scale.innerHTML = colors.map((color) => `<span style="--c:${color}"></span>`).join('');
    labels.innerHTML = values.map((value) => `<span>${value}</span>`).join('');
  }

  function focusZone(cellId) {
    const feature = (state.data.zones?.features || []).find(
      (item) => item.properties.cell_id === cellId
    );
    if (!feature) return;
    const props = feature.properties;
    state.map.setView([props.lat, props.lon], 15, { animate: true });
    showZoneDetail(props);
  }

  function focusStop(stopId) {
    const feature = (state.data.stops?.features || []).find(
      (item) => item.properties.stop_id === stopId
    );
    if (!feature) return;
    const props = feature.properties;
    if (!state.map.hasLayer(state.layers.stops)) {
      $('toggleStops').checked = true;
      setLayerVisible('stops', true);
    }
    state.map.setView([props.lat, props.lon], 16, { animate: true });
    showStopDetail(props);
  }

  function focusCommunity(communityId) {
    state.communityFilter = Number(communityId);
    state.routeFilter = '';
    $('routeSelect').value = '';
    $('toggleRoutes').checked = true;
    rebuildRoutesLayer();
    setLayerVisible('routes', true);
    fitRoutes();
    const community = (state.data.summary?.route_communities || []).find(
      (item) => Number(item.community_id) === Number(communityId)
    );
    if (community) {
      showToast(`Comunidad ${communityId}: ${community.route_count} rutas y ${community.unique_stops} paraderos`);
    }
  }

  function applyCommuneFilter(commune) {
    state.communeFilter = commune;
    rebuildZonesLayer();
    renderZonesPanel();
    setTab('zonas');
    $('toggleZones').checked = true;
    setLayerVisible('zones', true);
    showToast(`Zonas filtradas: ${commune}`);
  }

  function clearCommuneFilter() {
    state.communeFilter = null;
    rebuildZonesLayer();
    renderZonesPanel();
    showToast('Filtro de comuna eliminado');
  }

  function initUI() {
    // Tabs
    document.querySelectorAll('.tab').forEach((button) => {
      button.addEventListener('click', () => setTab(button.dataset.tab));
    });
    document.querySelectorAll('[data-goto]').forEach((button) => {
      button.addEventListener('click', () => setTab(button.dataset.goto));
    });
    $('btnMethod').addEventListener('click', () => setTab('metodologia'));

    // Centrar
    $('btnCenter').addEventListener('click', () => {
      const meta = state.data.summary?.meta || {};
      state.map.setView(meta.map_center || [-33.4372, -70.6506], meta.map_zoom || 11);
    });

    // Capas
    const layerToggles = {
      toggleZones: 'zones',
      toggleStops: 'stops',
      toggleHospitals: 'hospitals',
      toggleCommunes: 'communes',
      toggleRoutes: 'routes',
      toggleLost: 'lost',
    };
    Object.entries(layerToggles).forEach(([id, key]) => {
      $(id).addEventListener('change', (event) => {
        setLayerVisible(key, event.target.checked);
        if (key === 'lost') {
          state.lostVisible = event.target.checked;
          const button = $('btnLostLayer');
          if (button) {
            button.textContent = state.lostVisible
              ? 'Ocultar paraderos perdidos'
              : 'Mostrar paraderos perdidos en el mapa';
          }
        }
      });
    });

    $('toggleControls').addEventListener('click', () => {
      const body = $('controlsBody');
      body.classList.toggle('collapsed');
      $('toggleControls').textContent = body.classList.contains('collapsed') ? '+' : '−';
    });

    // Fondo
    $('basemap').addEventListener('change', (event) => {
      const next = event.target.value;
      if (state.basemaps[state.activeBasemap]) {
        state.map.removeLayer(state.basemaps[state.activeBasemap]);
      }
      state.activeBasemap = next;
      state.basemaps[next].addTo(state.map);
      state.basemaps[next].bringToBack();
    });

    // Filtros de zonas
    const updateScore = debounce(() => {
      state.minScore = Number($('scoreRange').value);
      $('scoreValue').textContent = state.minScore;
      rebuildZonesLayer();
      renderZonesPanel();
    }, 120);
    $('scoreRange').addEventListener('input', () => {
      $('scoreValue').textContent = $('scoreRange').value;
      updateScore();
    });

    $('zoneMetric').addEventListener('change', (event) => {
      state.zoneMetric = event.target.value;
      state.layers.zones.setStyle((feature) => {
        const props = feature.properties || {};
        return {
          fillColor: metricColor(props),
          fillOpacity: zoneOpacity(props),
          color: '#071018',
          weight: 0.45,
          opacity: 0.55,
        };
      });
      updateLegend();
      showToast('Capa de zonas actualizada');
    });

    $('onlyNo400').addEventListener('change', (event) => {
      state.onlyNo400 = event.target.checked;
      rebuildZonesLayer();
      renderZonesPanel();
    });

    // Búsqueda y orden de paraderos
    const search = debounce(() => {
      state.stopQuery = $('stopSearch').value;
      renderStopsPanel();
    }, 150);
    $('stopSearch').addEventListener('input', search);
    $('stopSort').addEventListener('change', (event) => {
      state.stopSort = event.target.value;
      renderStopsPanel();
    });

    // Rutas
    $('routeSelect').addEventListener('change', (event) => {
      state.routeFilter = event.target.value;
      state.communityFilter = null;
      rebuildRoutesLayer();
      if (state.routeFilter) {
        setLayerVisible('routes', true);
        $('toggleRoutes').checked = true;
        fitRoutes();
        const feature = (state.data.routes?.features || []).find(
          (item) => item.properties.route_id === state.routeFilter
        );
        if (feature) showRouteDetail(feature.properties);
      }
    });

    // Comparación
    $('btnLostLayer').addEventListener('click', () => {
      state.lostVisible = !state.lostVisible;
      $('toggleLost').checked = state.lostVisible;
      setLayerVisible('lost', state.lostVisible);
      $('btnLostLayer').textContent = state.lostVisible
        ? 'Ocultar paraderos perdidos'
        : 'Mostrar paraderos perdidos en el mapa';
      if (state.lostVisible) {
        const bounds = state.layers.lost.getBounds();
        if (bounds.isValid()) state.map.fitBounds(bounds, { padding: [30, 30] });
      }
    });

    // Delegación de listas
    $('topZonesMini').addEventListener('click', (event) => {
      const button = event.target.closest('[data-zone]');
      if (button) focusZone(button.dataset.zone);
    });
    $('topStopsMini').addEventListener('click', (event) => {
      const button = event.target.closest('[data-stop]');
      if (button) focusStop(button.dataset.stop);
    });
    $('zoneCount').addEventListener('click', (event) => {
      if (event.target.closest('[data-clear-commune]')) clearCommuneFilter();
    });
    $('zoneList').addEventListener('click', (event) => {
      const button = event.target.closest('[data-zone]');
      if (button) focusZone(button.dataset.zone);
    });
    $('stopList').addEventListener('click', (event) => {
      const button = event.target.closest('[data-stop]');
      if (button) focusStop(button.dataset.stop);
    });
    $('communeTable').addEventListener('click', (event) => {
      const row = event.target.closest('[data-commune]');
      if (!row) return;
      const commune = row.dataset.commune;
      const feature = (state.data.communes?.features || []).find(
        (item) => item.properties.commune === commune
      );
      if (feature) {
        const bounds = L.geoJSON(feature).getBounds();
        if (bounds.isValid()) state.map.fitBounds(bounds, { padding: [30, 30] });
        showCommuneDetail(feature.properties);
      }
    });
    $('communityList').addEventListener('click', (event) => {
      const card = event.target.closest('[data-community]');
      if (card) focusCommunity(card.dataset.community);
    });

    // Acciones del panel de detalle
    $('detailBody').addEventListener('click', (event) => {
      const button = event.target.closest('[data-action]');
      if (!button) return;
      const action = button.dataset.action;
      if (action === 'filter-commune') applyCommuneFilter(button.dataset.commune);
      if (action === 'clear-commune') clearCommuneFilter();
      if (action === 'filter-route') {
        state.routeFilter = button.dataset.route;
        $('routeSelect').value = state.routeFilter;
        state.communityFilter = null;
        rebuildRoutesLayer();
        setLayerVisible('routes', true);
        $('toggleRoutes').checked = true;
        fitRoutes();
      }
      if (action === 'clear-route') {
        state.routeFilter = '';
        state.communityFilter = null;
        $('routeSelect').value = '';
        rebuildRoutesLayer();
      }
    });
    $('closeDetail').addEventListener('click', closeDetail);

    // Atajos de teclado
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') closeDetail();
    });
  }

  // ------------------------------------------------------------------------
  // Arranque
  // ------------------------------------------------------------------------
  async function boot() {
    try {
      state.data = await loadAll();
      if (!state.data.summary) {
        throw new Error('No se encontró data/summary.json. Ejecuta `python -m pmd build` para generar los datos.');
      }
      initMap();
      initLayers();
      initUI();
      renderAll();
      $('loading').classList.add('hidden');
    } catch (error) {
      console.error(error);
      const loading = $('loading');
      loading.innerHTML = `
        <div class="brand-mark" style="width:52px;height:52px;border-color:rgba(239,68,68,.4);color:#fca5a5">
          <svg viewBox="0 0 24 24" fill="none"><path d="M12 8v5m0 3.5v.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="2"/></svg>
        </div>
        <strong>No se pudieron cargar los datos</strong>
        <span style="max-width:520px;text-align:center;line-height:1.5">${esc(error.message)}</span>
        <span style="max-width:520px;text-align:center;line-height:1.5;color:#94a3b8">Genera las capas con <code>python -m pmd build</code> y vuelve a cargar esta página.</span>`;
    }
  }

  document.addEventListener('DOMContentLoaded', boot);
})();
