<template>
  <div class="map-shell" :class="alertsStore.darkMap ? 'theme-dark' : 'theme-light'">
    <!-- Alerta flotante de proximidad (solo aparece al acercarse/entrar a riesgo) -->
    <div v-if="locationStore.activeWarning" class="floating-banner">
      <ProximityBanner :warning="locationStore.activeWarning" />
    </div>

    <!-- Aviso temporal si el usuario está eligiendo su ubicación manual en el mapa -->
    <div v-if="mapPickMode === 'my_location'" class="pick-location-banner">
      <i class="pi pi-map-marker"></i>
      <span>Toca el mapa en tu ubicación exacta</span>
      <Button label="Cancelar" text size="small" @click="mapPickMode = null" />
    </div>

    <!-- Aviso en móviles para desbloquear audio en iOS Safari / Chrome -->
    <button
      v-if="showMobileAudioPrompt"
      type="button"
      class="audio-unlock-pill"
      @click="handleActivateMobileAudio"
    >
      <i class="pi pi-volume-up"></i>
      <span>Toca aquí para activar alertas de voz</span>
    </button>

    <!-- Mapa 100% pantalla completa (OpenStreetMap) -->
    <RiskMap
      ref="riskMapRef"
      :centerLat="locationStore.lat"
      :centerLng="locationStore.lng"
      :accuracyM="locationStore.accuracyM"
      :gpsActive="locationStore.gpsActive"
      :liveReports="alertsStore.liveReports"
      :historicalZones="alertsStore.historicalZones"
      :showLive="alertsStore.showLiveLayer"
      :showHistorical="alertsStore.showHistoricalLayer"
      :showHeatmap="alertsStore.showHeatmapLayer"
      :darkMap="alertsStore.darkMap"
      :origin="routeOrigin"
      :destination="routeDestination"
      :routes="suggestedRoutes"
      :selectedRouteIndex="selectedRouteIndex"
      :pickMode="mapPickMode"
      @select-report="openConfirmDialog"
      @map-click="handleMapClick"
      @user-dragged="handleUserDragged"
    />

    <!-- Buscador compacto arriba a la izquierda -->
    <RoutePlanner
      v-model:origin="routeOrigin"
      v-model:destination="routeDestination"
      v-model:pickMode="mapPickMode"
      :userLat="locationStore.lat"
      :userLng="locationStore.lng"
      :routes="suggestedRoutes"
      :selectedRouteIndex="selectedRouteIndex"
      :loading="calculatingRoute"
      :wsStatus="alertsStore.wsStatus"
      @calculate="handleCalculateSafeRoutes"
      @select-route="selectedRouteIndex = $event"
      @clear="clearRoutePlanner"
      @search-error="handleSearchError"
    />

    <!-- Dock minimalista arriba a la derecha: Filtros, Alertas de Voz, Día/Noche -->
    <div class="top-right-dock">
      <button
        type="button"
        class="dock-btn"
        :class="{ active: hasActiveFilters }"
        v-tooltip.bottom="'Filtros, capas y opciones del mapa'"
        @click="toggleFiltersPanel"
      >
        <i class="pi pi-sliders-h"></i>
      </button>

      <button
        type="button"
        class="dock-btn"
        :class="{ active: locationStore.voiceAlertsEnabled }"
        v-tooltip.bottom="
          locationStore.voiceAlertsEnabled
            ? 'Alertas habladas activadas (te avisa por voz al acercarte a riesgo)'
            : 'Alertas habladas silenciadas'
        "
        @click="toggleVoiceAlerts"
      >
        <i :class="locationStore.voiceAlertsEnabled ? 'pi pi-volume-up' : 'pi pi-volume-off'"></i>
      </button>

      <button
        type="button"
        class="dock-btn"
        :class="{ active: wakeLockEnabled }"
        v-tooltip.bottom="
          wakeLockEnabled
            ? 'Modo recorrido activo (pantalla encendida)'
            : 'Mantener pantalla encendida durante el recorrido'
        "
        @click="toggleScreenWakeLock"
      >
        <i :class="wakeLockEnabled ? 'pi pi-bolt' : 'pi pi-eye'"></i>
      </button>

      <button
        type="button"
        class="dock-btn"
        v-tooltip.bottom="alertsStore.darkMap ? 'Cambiar a mapa claro' : 'Cambiar a mapa nocturno'"
        @click="alertsStore.toggleDarkMap()"
      >
        <i :class="alertsStore.darkMap ? 'pi pi-moon' : 'pi pi-sun'"></i>
      </button>
    </div>

    <!-- Panel ordenado de filtros y capas (Popover) -->
    <Popover ref="filtersPopover">
      <div class="filters-popover">
        <div class="popover-header">
          <strong>Filtros y capas</strong>
          <Tag :value="gpsBadge.label" :severity="gpsBadge.severity" />
        </div>

        <div class="pop-field">
          <label>Modo de transporte</label>
          <Select
            v-model="alertsStore.transportMode"
            :options="transportOptions"
            optionLabel="label"
            optionValue="value"
            size="small"
            fluid
            @change="refreshMap"
          />
        </div>

        <div class="pop-field">
          <label>Franja horaria</label>
          <Select
            v-model="alertsStore.timeSlot"
            :options="timeSlotOptions"
            optionLabel="label"
            optionValue="value"
            size="small"
            fluid
            @change="refreshMap"
          />
        </div>

        <div class="pop-field">
          <label>Voz de alertas</label>
          <div class="voice-row">
            <Select
              :modelValue="locationStore.voiceName"
              :options="VOICE_OPTIONS"
              optionLabel="label"
              optionValue="value"
              size="small"
              class="voice-select"
              @update:modelValue="locationStore.setVoiceName"
            />
            <Button
              icon="pi pi-play"
              size="small"
              severity="secondary"
              outlined
              :loading="testingVoice"
              v-tooltip.top="'Escuchar muestra de voz'"
              @click="handleTestVoice"
            />
          </div>
        </div>

        <div class="pop-switches">
          <div class="switch-row">
            <span>Alertas en vivo ({{ alertsStore.liveReports.length }})</span>
            <ToggleSwitch v-model="alertsStore.showLiveLayer" />
          </div>
          <div class="switch-row">
            <span>Zonas históricas ({{ alertsStore.historicalZones.length }})</span>
            <ToggleSwitch v-model="alertsStore.showHistoricalLayer" />
          </div>
          <div class="switch-row">
            <span>Mapa de calor</span>
            <ToggleSwitch v-model="alertsStore.showHeatmapLayer" />
          </div>
        </div>

        <div class="pop-actions">
          <Button
            label="Fijar mi ubicación"
            icon="pi pi-map-marker"
            size="small"
            severity="secondary"
            outlined
            @click="startManualLocationPick"
          />
          <Button
            label="Ver Bogotá"
            icon="pi pi-globe"
            size="small"
            severity="secondary"
            outlined
            @click="handleViewBogota"
          />
        </div>
      </div>
    </Popover>

    <!-- Leyenda discreta abajo a la izquierda -->
    <RiskLegend
      :historicalCount="alertsStore.historicalZones.length"
      :liveCount="alertsStore.liveReports.length"
      :selectedTimeSlot="alertsStore.timeSlot"
    />

    <!-- Acciones rápidas abajo a la derecha: GPS + Reportar -->
    <div class="bottom-right-controls">
      <button
        type="button"
        class="gps-fab"
        :disabled="locationStore.locating"
        v-tooltip.left="'Centrar y calibrar mi GPS'"
        @click="handleLocateMe"
      >
        <i :class="locationStore.locating ? 'pi pi-spin pi-spinner' : 'pi pi-compass'"></i>
      </button>

      <Button
        class="report-fab"
        icon="pi pi-plus"
        label="Reportar"
        severity="danger"
        rounded
        @click="openReportAtUserLocation"
      />
    </div>

    <ReportModal
      v-model:visible="reportModalVisible"
      :targetLat="reportCoords.lat"
      :targetLng="reportCoords.lng"
      :userLat="locationStore.lat"
      :userLng="locationStore.lng"
      @submit="handleCreateReport"
    />

    <ConfirmDialog
      v-model:visible="confirmModalVisible"
      :report="selectedReport"
      @vote="handleVoteReport"
    />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import Popover from 'primevue/popover'
import Select from 'primevue/select'
import ToggleSwitch from 'primevue/toggleswitch'
import { useToast } from 'primevue/usetoast'

import RiskMap from '@/components/map/RiskMap.vue'
import RiskLegend from '@/components/map/RiskLegend.vue'
import RoutePlanner from '@/components/routes/RoutePlanner.vue'
import ReportModal from '@/components/reports/ReportModal.vue'
import ConfirmDialog from '@/components/reports/ConfirmDialog.vue'
import ProximityBanner from '@/components/alerts/ProximityBanner.vue'

import { api } from '@/services/api'
import {
  isMobileAudioUnlocked,
  speakNaturalText,
  testVoiceAlert,
  unlockMobileAudio,
  VOICE_OPTIONS
} from '@/services/geofence'
import { useScreenWakeLock } from '@/services/wakeLock'
import { useAlertsStore } from '@/stores/alertsStore'
import { useLocationStore } from '@/stores/locationStore'

const toast = useToast()
const alertsStore = useAlertsStore()
const locationStore = useLocationStore()
const {
  enabled: wakeLockEnabled,
  toggle: toggleWakeLock,
  disable: disableWakeLock
} = useScreenWakeLock()
const riskMapRef = ref(null)
const filtersPopover = ref(null)

const reportModalVisible = ref(false)
const confirmModalVisible = ref(false)
const selectedReport = ref(null)
const reportCoords = reactive({
  lat: locationStore.lat,
  lng: locationStore.lng
})

const routeOrigin = ref(null)
const routeDestination = ref(null)
const mapPickMode = ref(null)
const suggestedRoutes = ref([])
const selectedRouteIndex = ref(0)
const calculatingRoute = ref(false)
const testingVoice = ref(false)

const transportOptions = [
  { label: 'Todos los modos', value: 'todos' },
  { label: 'Peatón', value: 'peaton' },
  { label: 'Bicicleta', value: 'bici' },
  { label: 'Moto', value: 'moto' },
  { label: 'Carro', value: 'carro' }
]

const timeSlotOptions = [
  { label: 'Todas las horas', value: 'todas' },
  { label: 'Madrugada (0–6h)', value: 'madrugada' },
  { label: 'Mañana (6–12h)', value: 'manana' },
  { label: 'Tarde (12–18h)', value: 'tarde' },
  { label: 'Noche (18–24h)', value: 'noche' }
]

const hasActiveFilters = computed(
  () => alertsStore.transportMode !== 'todos' || alertsStore.timeSlot !== 'todas'
)

const gpsBadge = computed(() => {
  if (locationStore.locating) {
    return { label: 'Calibrando...', severity: 'info' }
  }
  if (locationStore.gpsStatus === 'manual') {
    return { label: 'Manual', severity: 'info' }
  }
  if (locationStore.gpsStatus === 'active') {
    const acc = locationStore.accuracyM
    if (acc && acc > 200) return { label: `Aprox. ±${acc}m`, severity: 'warn' }
    return { label: acc ? `GPS ±${acc}m` : 'GPS activo', severity: 'success' }
  }
  if (locationStore.gpsStatus === 'denied') {
    return { label: 'Sin permiso GPS', severity: 'danger' }
  }
  return { label: 'Bogotá', severity: 'secondary' }
})

function toggleFiltersPanel(event) {
  filtersPopover.value?.toggle(event)
}

const isTouchDevice =
  typeof window !== 'undefined' &&
  (window.matchMedia?.('(pointer: coarse)')?.matches || 'ontouchstart' in window)

const showMobileAudioPrompt = computed(
  () => isTouchDevice && locationStore.voiceAlertsEnabled && !isMobileAudioUnlocked.value
)

function handleActivateMobileAudio() {
  unlockMobileAudio()
  speakNaturalText('Alertas de voz activadas.', locationStore.voiceName)
}

async function handleTestVoice() {
  unlockMobileAudio()
  testingVoice.value = true
  try {
    await testVoiceAlert(locationStore.voiceName)
  } finally {
    testingVoice.value = false
  }
}

function toggleVoiceAlerts() {
  unlockMobileAudio()
  locationStore.voiceAlertsEnabled = !locationStore.voiceAlertsEnabled
  toast.add({
    severity: 'info',
    summary: locationStore.voiceAlertsEnabled
      ? 'Alertas habladas activadas'
      : 'Alertas habladas silenciadas',
    detail: locationStore.voiceAlertsEnabled
      ? 'Te avisaremos con voz si te acercas a una zona roja o reporte en vivo.'
      : 'Solo verás alertas visuales en pantalla.',
    life: 2600
  })
}

async function toggleScreenWakeLock() {
  unlockMobileAudio()
  const result = await toggleWakeLock()
  if (result.reason === 'unsupported') {
    toast.add({
      severity: 'warn',
      summary: 'No compatible en este navegador',
      detail: 'Tu navegador no soporta mantener la pantalla encendida automáticamente.',
      life: 3500
    })
    return
  }
  if (result.reason === 'rejected') {
    toast.add({
      severity: 'warn',
      summary: 'No se pudo activar pantalla fija',
      detail: 'El sistema operativo restringió el Wake Lock (revisa ahorro de batería).',
      life: 3500
    })
    return
  }
  toast.add({
    severity: 'info',
    summary: result.enabled
      ? 'Modo recorrido activado'
      : 'Modo recorrido desactivado',
    detail: result.enabled
      ? 'La pantalla permanecerá encendida mientras llevas la app abierta.'
      : 'El dispositivo volverá a bloquear la pantalla normalmente.',
    life: 2800
  })
}

function startManualLocationPick() {
  filtersPopover.value?.hide()
  mapPickMode.value = 'my_location'
}

function handleViewBogota() {
  filtersPopover.value?.hide()
  riskMapRef.value?.fitBogotaOverview()
}

function runGeofenceCheck() {
  locationStore.evaluateGeofence(alertsStore.liveReports, alertsStore.historicalZones, {
    transportMode: alertsStore.transportMode,
    timeSlot: alertsStore.timeSlot
  })
}

async function handleLocateMe() {
  try {
    const pos = await locationStore.recalibrateGps()
    riskMapRef.value?.centerOnUser(pos.accuracyM <= 100 ? 16 : 14)
    alertsStore.connectRealtime({ lat: pos.lat, lng: pos.lng })
    await refreshMap()

    if (pos.accuracyM > 200) {
      toast.add({
        severity: 'warn',
        summary: `Ubicación aproximada (±${pos.accuracyM} m)`,
        detail: 'Arrastra el punto azul para ajustarla al metro si estás en PC.',
        life: 4500
      })
    }
  } catch (err) {
    toast.add({
      severity: 'warn',
      summary: 'No se pudo calibrar el GPS',
      detail: err.message,
      life: 4500
    })
  }
}

function handleUserDragged({ lat, lng }) {
  locationStore.setManualLocation(lat, lng)
  runGeofenceCheck()
  refreshMap()
}

async function refreshMap() {
  alertsStore.connectRealtime({
    lat: locationStore.lat,
    lng: locationStore.lng
  })
  try {
    await alertsStore.fetchLayers({
      lat: locationStore.lat,
      lng: locationStore.lng
    })
    runGeofenceCheck()
  } catch (err) {
    toast.add({
      severity: 'warn',
      summary: 'Backend no disponible',
      detail: err.message,
      life: 4000
    })
  }
}

function handleMapClick({ lat, lng }) {
  if (mapPickMode.value === 'my_location') {
    locationStore.setManualLocation(lat, lng)
    mapPickMode.value = null
    riskMapRef.value?.centerOnUser(15)
    runGeofenceCheck()
    refreshMap()
    return
  }
  if (mapPickMode.value === 'origin') {
    routeOrigin.value = { lat, lng }
    mapPickMode.value = null
    return
  }
  if (mapPickMode.value === 'dest') {
    routeDestination.value = { lat, lng }
    mapPickMode.value = null
    return
  }
  reportCoords.lat = lat
  reportCoords.lng = lng
  reportModalVisible.value = true
}

function openReportAtUserLocation() {
  reportCoords.lat = locationStore.lat
  reportCoords.lng = locationStore.lng
  reportModalVisible.value = true
}

function openConfirmDialog(report) {
  selectedReport.value = report
  confirmModalVisible.value = true
}

async function handleCalculateSafeRoutes() {
  if (!routeOrigin.value || !routeDestination.value) return
  calculatingRoute.value = true
  try {
    const mode = alertsStore.transportMode === 'todos' ? 'peaton' : alertsStore.transportMode
    const routes = await api.suggestSafeRoutes({
      origin_lat: routeOrigin.value.lat,
      origin_lng: routeOrigin.value.lng,
      dest_lat: routeDestination.value.lat,
      dest_lng: routeDestination.value.lng,
      transport_mode: mode,
      avoid_risk_zones: true
    })
    suggestedRoutes.value = routes
    selectedRouteIndex.value = 0
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'Error calculando ruta',
      detail: err.message,
      life: 4000
    })
  } finally {
    calculatingRoute.value = false
  }
}

function clearRoutePlanner() {
  routeOrigin.value = null
  routeDestination.value = null
  mapPickMode.value = null
  suggestedRoutes.value = []
  selectedRouteIndex.value = 0
}

function handleSearchError(message) {
  toast.add({
    severity: 'warn',
    summary: 'Búsqueda OpenStreetMap',
    detail: message,
    life: 3500
  })
}

async function handleCreateReport(payload) {
  try {
    await alertsStore.submitReport(payload)
    toast.add({
      severity: 'success',
      summary: 'Alerta publicada',
      detail: 'Visible para usuarios cercanos.',
      life: 3000
    })
  } catch (err) {
    toast.add({
      severity: 'error',
      summary: 'No se pudo publicar',
      detail: err.message,
      life: 4000
    })
  }
}

async function handleVoteReport(stillPresent) {
  if (!selectedReport.value) return
  try {
    await alertsStore.voteReport(selectedReport.value.id, {
      stillPresent,
      voterLat: locationStore.lat,
      voterLng: locationStore.lng
    })
    confirmModalVisible.value = false
    toast.add({
      severity: 'info',
      summary: 'Validación registrada',
      detail: stillPresent ? 'Confirmaste el riesgo.' : 'Marcaste la zona despejada.',
      life: 2500
    })
  } catch (err) {
    toast.add({
      severity: 'warn',
      summary: 'No se registró el voto',
      detail: err.message,
      life: 3500
    })
  }
}

watch(
  () => [
    alertsStore.liveReports,
    alertsStore.historicalZones,
    alertsStore.transportMode,
    alertsStore.timeSlot
  ],
  runGeofenceCheck,
  { deep: true }
)

onMounted(() => {
  locationStore.startWatching(({ lat, lng }) => {
    alertsStore.connectRealtime({ lat, lng })
    runGeofenceCheck()
  })
  refreshMap()
})

onBeforeUnmount(() => {
  locationStore.stopWatching()
  alertsStore.disconnectRealtime()
  disableWakeLock()
})
</script>

<style scoped>
.map-shell {
  position: relative;
  height: 100vh;
  height: 100dvh;
  width: 100vw;
  overflow: hidden;
}

.theme-dark {
  --surface-panel: rgba(15, 23, 42, 0.9);
  --text-panel: #f8fafc;
}

.theme-light {
  --surface-panel: rgba(255, 255, 255, 0.94);
  --text-panel: #0f172a;
}

.floating-banner {
  position: absolute;
  top: 1rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1050;
  width: min(30rem, calc(100vw - 2rem));
  border-radius: 0.75rem;
  overflow: hidden;
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.4);
}

.pick-location-banner {
  position: absolute;
  top: 1rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1060;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem 0.85rem;
  border-radius: 999px;
  background: #1d4ed8;
  color: #ffffff;
  font-size: 0.84rem;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
}

.audio-unlock-pill {
  position: absolute;
  bottom: 5.25rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 1060;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.6rem 1.05rem;
  border: 0;
  border-radius: 999px;
  background: #0f766e;
  color: #ffffff;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
}

.top-right-dock {
  position: absolute;
  top: 1rem;
  right: 1rem;
  z-index: 1000;
  display: flex;
  gap: 0.45rem;
}

.dock-btn,
.gps-fab {
  width: 2.6rem;
  height: 2.6rem;
  border-radius: 999px;
  border: 1px solid rgba(148, 163, 184, 0.25);
  background: var(--surface-panel);
  color: var(--text-panel);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  backdrop-filter: blur(10px);
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.26);
  transition: transform 0.12s ease, border-color 0.15s ease;
}

.dock-btn:hover,
.gps-fab:hover {
  transform: translateY(-1px);
  border-color: rgba(148, 163, 184, 0.5);
}

.dock-btn.active {
  border-color: #3b82f6;
  color: #60a5fa;
}

.bottom-right-controls {
  position: absolute;
  right: 1rem;
  bottom: calc(1.25rem + env(safe-area-inset-bottom, 0px));
  z-index: 1000;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.65rem;
}

.report-fab {
  box-shadow: 0 10px 26px rgba(220, 38, 38, 0.42);
}

.filters-popover {
  width: 17.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  padding: 0.25rem;
}

.popover-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.92rem;
}

.pop-field {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.pop-field label {
  font-size: 0.78rem;
  opacity: 0.8;
}

.voice-row {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}

.voice-select {
  flex: 1;
  min-width: 0;
}

.pop-switches {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  padding-top: 0.35rem;
  border-top: 1px solid rgba(148, 163, 184, 0.18);
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.84rem;
}

.pop-actions {
  display: flex;
  gap: 0.45rem;
  padding-top: 0.35rem;
  border-top: 1px solid rgba(148, 163, 184, 0.18);
}
</style>
