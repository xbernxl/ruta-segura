import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import { AlertsSocketClient } from '@/services/websocket'

export const useAlertsStore = defineStore('alerts', () => {
  const liveReports = ref([])
  const historicalZones = ref([])
  const loading = ref(false)
  const wsStatus = ref('disconnected')

  // Filtros clave (modo transporte, franja horaria y separación de capas)
  const transportMode = ref('todos')
  const timeSlot = ref('todas')
  const showLiveLayer = ref(true)
  const showHistoricalLayer = ref(true)
  const showHeatmapLayer = ref(true)

  // Modo nocturno OSM + PrimeVue: recuerda preferencia o se activa de noche (18h-6h)
  const savedDark = localStorage.getItem('ruta_segura_dark_map')
  const currentHour = new Date().getHours()
  const darkMap = ref(
    savedDark !== null ? savedDark === 'true' : currentHour >= 18 || currentHour < 6
  )

  function syncThemeClass(isDark) {
    if (typeof document !== 'undefined') {
      document.documentElement.classList.toggle('app-dark', isDark)
    }
  }
  syncThemeClass(darkMap.value)

  function toggleDarkMap() {
    darkMap.value = !darkMap.value
    localStorage.setItem('ruta_segura_dark_map', String(darkMap.value))
    syncThemeClass(darkMap.value)
  }

  let wsClient = null

  async function fetchLayers({ lat, lng }) {
    loading.value = true
    try {
      const [live, historical] = await Promise.all([
        api.getNearbyReports({
          lat,
          lng,
          radiusM: 8000,
          transportMode: transportMode.value
        }),
        api.getHistoricalZones({
          lat,
          lng,
          radiusM: 25000,
          timeSlot: timeSlot.value,
          transportMode: transportMode.value
        })
      ])
      liveReports.value = live
      historicalZones.value = historical
    } finally {
      loading.value = false
    }
  }

  function connectRealtime({ lat, lng }) {
    if (wsClient) {
      wsClient.updateLocation({
        lat,
        lng,
        radiusM: 4000,
        transportMode: transportMode.value
      })
      return
    }

    wsClient = new AlertsSocketClient({
      onStatusChange: (status) => {
        wsStatus.value = status
      },
      onEvent: ({ event, payload }) => {
        if (!payload?.id) return
        if (event === 'new_report') {
          const exists = liveReports.value.some((r) => r.id === payload.id)
          if (!exists) liveReports.value.unshift(payload)
        } else if (event === 'report_updated') {
          const idx = liveReports.value.findIndex((r) => r.id === payload.id)
          if (idx >= 0) liveReports.value[idx] = payload
        } else if (event === 'report_expired') {
          liveReports.value = liveReports.value.filter((r) => r.id !== payload.id)
        }
      }
    })

    wsClient.connect({
      lat,
      lng,
      radiusM: 4000,
      transportMode: transportMode.value
    })
  }

  async function submitReport(payload) {
    const created = await api.createReport(payload)
    const exists = liveReports.value.some((r) => r.id === created.id)
    if (!exists) liveReports.value.unshift(created)
    return created
  }

  async function voteReport(reportId, { stillPresent, voterLat, voterLng }) {
    const updated = await api.confirmReport(reportId, {
      still_present: stillPresent,
      voter_lat: voterLat,
      voter_lng: voterLng
    })
    if (!updated.is_active) {
      liveReports.value = liveReports.value.filter((r) => r.id !== reportId)
    } else {
      const idx = liveReports.value.findIndex((r) => r.id === reportId)
      if (idx >= 0) liveReports.value[idx] = updated
    }
    return updated
  }

  function disconnectRealtime() {
    wsClient?.disconnect()
    wsClient = null
  }

  return {
    liveReports,
    historicalZones,
    loading,
    wsStatus,
    transportMode,
    timeSlot,
    showLiveLayer,
    showHistoricalLayer,
    showHeatmapLayer,
    darkMap,
    toggleDarkMap,
    fetchLayers,
    connectRealtime,
    disconnectRealtime,
    submitReport,
    voteReport
  }
})
