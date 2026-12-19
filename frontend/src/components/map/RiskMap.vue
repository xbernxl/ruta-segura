<template>
  <div
    ref="mapContainer"
    class="risk-map"
    :class="{ 'picking-cursor': Boolean(pickMode), 'osm-dark-mode': darkMap }"
  ></div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import { MODALITY_LABELS } from '@/services/geofence'

const props = defineProps({
  centerLat: { type: Number, required: true },
  centerLng: { type: Number, required: true },
  accuracyM: { type: Number, default: null },
  gpsActive: { type: Boolean, default: false },
  liveReports: { type: Array, default: () => [] },
  historicalZones: { type: Array, default: () => [] },
  showLive: { type: Boolean, default: true },
  showHistorical: { type: Boolean, default: true },
  showHeatmap: { type: Boolean, default: true },
  darkMap: { type: Boolean, default: false },
  origin: { type: Object, default: null },
  destination: { type: Object, default: null },
  routes: { type: Array, default: () => [] },
  selectedRouteIndex: { type: Number, default: 0 },
  pickMode: { type: String, default: null }
})

const emit = defineEmits(['select-report', 'map-click', 'user-dragged'])

const mapContainer = ref(null)
let map = null
let userMarker = null
let accuracyCircle = null
let liveLayerGroup = null
let historicalLayerGroup = null
let heatLayer = null
let routeLayerGroup = null
let heatPluginReady = false
let hasCenteredOnGps = false

function getRiskColor(weight) {
  if (weight >= 0.8) return '#ef4444'
  if (weight >= 0.6) return '#f97316'
  return '#eab308'
}

async function ensureHeatPlugin() {
  if (heatPluginReady || typeof window === 'undefined') return
  window.L = L
  await import('leaflet.heat')
  heatPluginReady = typeof L.heatLayer === 'function'
}

function renderHeatmapLayer() {
  if (!map || !heatPluginReady) return

  if (heatLayer) {
    map.removeLayer(heatLayer)
    heatLayer = null
  }

  if (!props.showHeatmap) return

  const heatPoints = []

  if (props.showHistorical) {
    for (const zone of props.historicalZones) {
      const intensity = Math.min(Math.max(Number(zone.risk_weight) || 0.5, 0.25), 1.0)
      heatPoints.push([zone.lat, zone.lng, intensity])
    }
  }

  if (props.showLive) {
    for (const report of props.liveReports) {
      if (!report.is_active) continue
      const intensity = Math.min(Math.max(Number(report.trust_score) || 0.6, 0.4), 1.0)
      heatPoints.push([report.lat, report.lng, intensity])
    }
  }

  if (!heatPoints.length) return

  heatLayer = L.heatLayer(heatPoints, {
    radius: 44,
    blur: 28,
    maxZoom: 15,
    max: 1.0,
    minOpacity: 0.32,
    gradient: {
      0.3: '#facc15',
      0.6: '#f97316',
      0.85: '#ef4444',
      1.0: '#991b1b'
    }
  }).addTo(map)
}

function renderHistoricalLayer() {
  if (!historicalLayerGroup) return
  historicalLayerGroup.clearLayers()
  if (!props.showHistorical) return

  const coreOpacity = props.showHeatmap ? 0.2 : 0.36
  const haloOpacity = props.showHeatmap ? 0.06 : 0.14

  for (const zone of props.historicalZones) {
    const color = getRiskColor(zone.risk_weight)
    const baseRadius = zone.radius_m || 320
    const modalityLabel = MODALITY_LABELS[zone.modality] || zone.modality
    const riskPct = Math.round(zone.risk_weight * 100)

    // Halo exterior suave
    L.circle([zone.lat, zone.lng], {
      radius: Math.round(baseRadius * 1.45),
      color,
      weight: 0,
      fillColor: color,
      fillOpacity: haloOpacity,
      interactive: false
    }).addTo(historicalLayerGroup)

    // Núcleo interactivo clicable
    const core = L.circle([zone.lat, zone.lng], {
      radius: baseRadius,
      color,
      weight: 1.5,
      fillColor: color,
      fillOpacity: coreOpacity
    })

    core.bindPopup(
      `<strong>${zone.neighborhood || zone.locality}</strong> (${zone.locality})<br/>` +
        `Nivel de riesgo: <strong>${riskPct}%</strong><br/>` +
        `Modalidad frecuente: ${modalityLabel}<br/>` +
        `Franja crítica: ${zone.time_slot} · Transporte: ${zone.transport_mode}<br/>` +
        `Casos registrados (muestra): ${zone.incident_count}<br/>` +
        `<small>Fuente: ${zone.source || 'Datos abiertos'}</small>`
    )
    core.addTo(historicalLayerGroup)
  }
}

function renderLiveLayer() {
  if (!liveLayerGroup) return
  liveLayerGroup.clearLayers()
  if (!props.showLive) return

  for (const report of props.liveReports) {
    const color = report.severity === 3 ? '#dc2626' : report.severity === 2 ? '#f97316' : '#facc15'
    const marker = L.circleMarker([report.lat, report.lng], {
      radius: 10,
      color: '#ffffff',
      weight: 2,
      fillColor: color,
      fillOpacity: 0.94
    })

    const label = MODALITY_LABELS[report.modality] || report.modality
    marker.bindTooltip(`${label} (${Math.round(report.trust_score * 100)}% conf.)`)
    marker.on('click', () => emit('select-report', report))
    marker.addTo(liveLayerGroup)
  }
}

function renderRouteLayer() {
  if (!routeLayerGroup || !map) return
  routeLayerGroup.clearLayers()

  props.routes.forEach((route, idx) => {
    if (!route.geometry?.length) return
    const isSelected = idx === props.selectedRouteIndex
    const polyline = L.polyline(route.geometry, {
      color: isSelected ? '#10b981' : '#94a3b8',
      weight: isSelected ? 6 : 4,
      opacity: isSelected ? 0.95 : 0.65,
      dashArray: isSelected ? null : '8 8'
    })
    polyline.bindTooltip(
      `${route.label} · ${route.warnings_count} alertas (riesgo ${route.risk_score})`
    )
    polyline.addTo(routeLayerGroup)
  })

  if (props.origin) {
    L.circleMarker([props.origin.lat, props.origin.lng], {
      radius: 9,
      color: '#ffffff',
      weight: 3,
      fillColor: '#10b981',
      fillOpacity: 1
    })
      .bindTooltip('Origen')
      .addTo(routeLayerGroup)
  }

  if (props.destination) {
    L.circleMarker([props.destination.lat, props.destination.lng], {
      radius: 9,
      color: '#ffffff',
      weight: 3,
      fillColor: '#ef4444',
      fillOpacity: 1
    })
      .bindTooltip('Destino')
      .addTo(routeLayerGroup)
  }

  const selected = props.routes[props.selectedRouteIndex]
  if (selected?.geometry?.length) {
    map.fitBounds(L.latLngBounds(selected.geometry), { padding: [50, 50] })
  }
}

function updateUserIndicator(lat, lng) {
  if (!map || !userMarker) return
  userMarker.setLatLng([lat, lng])

  if (accuracyCircle) {
    map.removeLayer(accuracyCircle)
    accuracyCircle = null
  }

  if (props.gpsActive && props.accuracyM && props.accuracyM > 15) {
    accuracyCircle = L.circle([lat, lng], {
      radius: Math.min(props.accuracyM, 1500),
      color: '#3b82f6',
      weight: 1,
      fillColor: '#3b82f6',
      fillOpacity: 0.14,
      interactive: false
    }).addTo(map)
  }
}

function centerOnUser(zoom = 14) {
  if (!map) return
  map.flyTo([props.centerLat, props.centerLng], zoom, { duration: 0.7 })
}

function fitBogotaOverview() {
  if (!map) return
  map.flyTo([4.6486, -74.095], 12, { duration: 0.7 })
}

defineExpose({ centerOnUser, fitBogotaOverview })

onMounted(async () => {
  await ensureHeatPlugin()

  map = L.map(mapContainer.value, {
    center: [props.centerLat, props.centerLng],
    zoom: 12,
    zoomControl: false
  })

  L.control.zoom({ position: 'topright' }).addTo(map)

  // Mapa base 100% OpenStreetMap (open-source)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map)

  historicalLayerGroup = L.layerGroup().addTo(map)
  routeLayerGroup = L.layerGroup().addTo(map)
  liveLayerGroup = L.layerGroup().addTo(map)

  const userDotIcon = L.divIcon({
    className: 'user-location-dot-wrapper',
    html: '<div class="user-location-pulse"></div><div class="user-location-dot"></div>',
    iconSize: [22, 22],
    iconAnchor: [11, 11]
  })

  userMarker = L.marker([props.centerLat, props.centerLng], {
    icon: userDotIcon,
    draggable: true,
    zIndexOffset: 1000
  })
    .bindTooltip('Tu ubicación (puedes arrastrar para ajustar)')
    .addTo(map)

  userMarker.on('dragend', (event) => {
    const pos = event.target.getLatLng()
    emit('user-dragged', {
      lat: Number(pos.lat.toFixed(6)),
      lng: Number(pos.lng.toFixed(6))
    })
  })

  map.on('click', (event) => {
    emit('map-click', {
      lat: Number(event.latlng.lat.toFixed(6)),
      lng: Number(event.latlng.lng.toFixed(6))
    })
  })

  renderHeatmapLayer()
  renderHistoricalLayer()
  renderRouteLayer()
  renderLiveLayer()
})

watch(
  () => [props.centerLat, props.centerLng, props.accuracyM, props.gpsActive],
  ([lat, lng, , active]) => {
    updateUserIndicator(lat, lng)
    if (active && !hasCenteredOnGps) {
      hasCenteredOnGps = true
      centerOnUser(14)
    }
  }
)

watch(
  () => [props.liveReports, props.showLive, props.showHeatmap],
  () => {
    renderLiveLayer()
    renderHeatmapLayer()
  },
  { deep: true }
)

watch(
  () => [props.historicalZones, props.showHistorical, props.showHeatmap],
  () => {
    renderHistoricalLayer()
    renderHeatmapLayer()
  },
  { deep: true }
)

watch(
  () => [props.origin, props.destination, props.routes, props.selectedRouteIndex],
  renderRouteLayer,
  { deep: true }
)

onBeforeUnmount(() => {
  map?.remove()
  map = null
})
</script>

<style scoped>
.risk-map {
  width: 100%;
  height: 100%;
}

.picking-cursor {
  cursor: crosshair;
}

/* Modo nocturno estilo Waze aplicado solo sobre los tiles de OpenStreetMap */
.osm-dark-mode :deep(.leaflet-tile-pane) {
  filter: invert(100%) hue-rotate(180deg) brightness(92%) contrast(95%) saturate(80%);
}

.osm-dark-mode :deep(.leaflet-control-attribution) {
  background: rgba(15, 23, 42, 0.85);
  color: #cbd5e1;
}

.osm-dark-mode :deep(.leaflet-control-attribution a) {
  color: #60a5fa;
}

:deep(.user-location-dot-wrapper) {
  position: relative;
}

:deep(.user-location-dot) {
  position: absolute;
  top: 4px;
  left: 4px;
  width: 14px;
  height: 14px;
  border-radius: 999px;
  background: #3b82f6;
  border: 3px solid #ffffff;
  box-shadow: 0 0 8px rgba(59, 130, 246, 0.85);
}

:deep(.user-location-pulse) {
  position: absolute;
  top: 0;
  left: 0;
  width: 22px;
  height: 22px;
  border-radius: 999px;
  background: rgba(59, 130, 246, 0.35);
  animation: gps-pulse 2s infinite;
}

@keyframes gps-pulse {
  0% {
    transform: scale(0.85);
    opacity: 0.8;
  }
  70% {
    transform: scale(1.7);
    opacity: 0;
  }
  100% {
    transform: scale(0.85);
    opacity: 0;
  }
}
</style>
