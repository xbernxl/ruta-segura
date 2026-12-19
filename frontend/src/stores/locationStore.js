import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  getCurrentTimeSlot,
  haversineDistanceMeters,
  triggerProximityAlert
} from '@/services/geofence'

const DEFAULT_LAT = Number(import.meta.env.VITE_DEFAULT_LAT || 4.6486)
const DEFAULT_LNG = Number(import.meta.env.VITE_DEFAULT_LNG || -74.0836)
const ALERT_RADIUS_M = Number(import.meta.env.VITE_ALERT_RADIUS_M || 200)
const STORAGE_KEY = 'ruta_segura_last_location'

function loadSavedLocation() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (typeof parsed.lat === 'number' && typeof parsed.lng === 'number') {
      return parsed
    }
  } catch {
    // Ignorar storage corrupto
  }
  return null
}

function saveLocation(data) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data))
  } catch {
    // Ignorar errores de cuota
  }
}

export const useLocationStore = defineStore('location', () => {
  const saved = loadSavedLocation()

  const lat = ref(saved?.lat ?? DEFAULT_LAT)
  const lng = ref(saved?.lng ?? DEFAULT_LNG)
  const accuracyM = ref(saved?.accuracyM ?? null)
  const gpsActive = ref(Boolean(saved))
  const locating = ref(false)
  const gpsStatus = ref(saved?.manual ? 'manual' : saved ? 'cached' : 'idle')
  const gpsError = ref(null)
  const voiceAlertsEnabled = ref(true)
  const voiceName = ref(localStorage.getItem('ruta_segura_voice') || 'es-CO-SalomeNeural')
  const activeWarning = ref(null)

  function setVoiceName(name) {
    voiceName.value = name
    try {
      localStorage.setItem('ruta_segura_voice', name)
    } catch {
      // Ignorar
    }
  }

  const alertedReportIds = new Set()
  const alertedZoneIds = new Set()

  let watchId = null
  let fallbackWatchActive = false
  let lastGoodTimestamp = 0
  let lastGoodAccuracy = Infinity
  let currentCallback = null

  /**
   * Filtra lecturas ruidosas (ej. saltos por Wi-Fi/IP cuando ya hay GPS bueno)
   * y aplica suavizado ligero para evitar temblor del marcador.
   */
  function acceptPosition(position, { force = false } = {}) {
    if (!force && gpsStatus.value === 'manual') return false

    const newLat = position.coords.latitude
    const newLng = position.coords.longitude
    const newAcc = Math.max(1, Math.round(position.coords.accuracy || 999))
    const now = Date.now()

    // Descartar lecturas mucho menos precisas que una buena lectura reciente (<25s)
    const recentGoodFix = now - lastGoodTimestamp < 25000 && lastGoodAccuracy <= 80
    if (!force && recentGoodFix && newAcc > Math.max(lastGoodAccuracy * 3, 250)) {
      return false
    }

    // Suavizado ligero (EMA) solo si ya hay señal activa y el desplazamiento es pequeño (<40m)
    let finalLat = newLat
    let finalLng = newLng
    if (!force && gpsActive.value && newAcc <= 60) {
      const jumpM = haversineDistanceMeters(lat.value, lng.value, newLat, newLng)
      if (jumpM > 0 && jumpM < 25) {
        const alpha = newAcc <= 15 ? 0.75 : 0.5
        finalLat = lat.value + (newLat - lat.value) * alpha
        finalLng = lng.value + (newLng - lng.value) * alpha
      }
    }

    lat.value = finalLat
    lng.value = finalLng
    accuracyM.value = newAcc
    gpsActive.value = true
    gpsStatus.value = 'active'
    gpsError.value = null

    if (newAcc <= lastGoodAccuracy || now - lastGoodTimestamp > 25000) {
      lastGoodAccuracy = newAcc
      lastGoodTimestamp = now
    }

    saveLocation({ lat: finalLat, lng: finalLng, accuracyM: newAcc, manual: false })
    currentCallback?.({ lat: finalLat, lng: finalLng, accuracyM: newAcc })
    return true
  }

  function handleWatchError(error) {
    if (gpsStatus.value === 'manual') return

    if (error?.code === 1) {
      gpsStatus.value = 'denied'
      gpsError.value = 'Permiso de ubicación denegado en el navegador.'
      return
    }

    // Si falló alta precisión (muy común en interiores o PC), caer a modo estándar automáticamente
    if (!fallbackWatchActive && watchId !== null) {
      fallbackWatchActive = true
      navigator.geolocation.clearWatch(watchId)
      watchId = navigator.geolocation.watchPosition(
        (pos) => acceptPosition(pos),
        (fallbackErr) => {
          if (gpsStatus.value === 'manual') return
          gpsError.value =
            fallbackErr?.code === 1
              ? 'Permiso de ubicación denegado.'
              : 'El navegador no logró obtener señal GPS estable.'
          if (!gpsActive.value) gpsStatus.value = 'unavailable'
        },
        {
          enableHighAccuracy: false,
          maximumAge: 10000,
          timeout: 20000
        }
      )
      return
    }

    gpsError.value = 'Señal GPS intermitente; manteniendo última ubicación conocida.'
    if (!gpsActive.value) gpsStatus.value = 'unavailable'
  }

  function startWatching(onPositionChange) {
    currentCallback = onPositionChange
    if (!('geolocation' in navigator)) {
      gpsStatus.value = 'unavailable'
      gpsError.value = 'Tu navegador no soporta geolocalización.'
      return
    }

    stopWatching()
    fallbackWatchActive = false

    // 1. Lectura inicial rápida (si no está fijado manualmente) para respuesta inmediata
    if (gpsStatus.value !== 'manual') {
      navigator.geolocation.getCurrentPosition(
        (pos) => acceptPosition(pos),
        () => {},
        { enableHighAccuracy: false, maximumAge: 15000, timeout: 5000 }
      )
    }

    // 2. Seguimiento continuo en alta precisión con fallback automático
    watchId = navigator.geolocation.watchPosition(
      (pos) => acceptPosition(pos),
      (err) => handleWatchError(err),
      {
        enableHighAccuracy: true,
        maximumAge: 2000,
        timeout: 15000
      }
    )
  }

  /**
   * Calibración activa al pulsar "Mi ubicación":
   * Recolecta muestras de alta precisión durante hasta 3.5s y se queda con la más exacta
   * (o termina de inmediato si logra <= 25m). Si alta precisión falla, usa modo estándar.
   */
  function recalibrateGps() {
    return new Promise((resolve, reject) => {
      if (!('geolocation' in navigator)) {
        const msg = 'Tu navegador no soporta geolocalización.'
        gpsStatus.value = 'unavailable'
        gpsError.value = msg
        reject(new Error(msg))
        return
      }

      locating.value = true
      gpsError.value = null
      // Salir de modo manual si el usuario pidió expresamente volver al GPS real
      if (gpsStatus.value === 'manual') {
        gpsStatus.value = 'locating'
      }

      let bestPos = null
      let settled = false
      let sampleWatchId = null
      let timerId = null

      const finish = () => {
        if (settled) return
        settled = true
        locating.value = false
        clearTimeout(timerId)
        if (sampleWatchId !== null) {
          navigator.geolocation.clearWatch(sampleWatchId)
        }

        if (bestPos) {
          lastGoodAccuracy = bestPos.coords.accuracy || 999
          lastGoodTimestamp = Date.now()
          acceptPosition(bestPos, { force: true })
          resolve({
            lat: lat.value,
            lng: lng.value,
            accuracyM: accuracyM.value
          })
          return
        }

        // Último intento en modo estándar si alta precisión no entregó nada en 4.5s
        navigator.geolocation.getCurrentPosition(
          (pos) => {
            acceptPosition(pos, { force: true })
            resolve({
              lat: lat.value,
              lng: lng.value,
              accuracyM: accuracyM.value
            })
          },
          (err) => {
            const msg =
              err?.code === 1
                ? 'Permiso de ubicación denegado. Actívalo en el candado del navegador.'
                : 'No se pudo obtener ubicación del dispositivo. Usa "Fijar mi ubicación" para marcarla exacta.'
            gpsStatus.value = err?.code === 1 ? 'denied' : 'unavailable'
            gpsError.value = msg
            reject(new Error(msg))
          },
          { enableHighAccuracy: false, maximumAge: 10000, timeout: 8000 }
        )
      }

      sampleWatchId = navigator.geolocation.watchPosition(
        (pos) => {
          const acc = pos.coords.accuracy || 9999
          if (!bestPos || acc < (bestPos.coords.accuracy || 9999)) {
            bestPos = pos
          }
          // Si ya tenemos precisión satelital buena (<= 25m), terminamos enseguida
          if (acc <= 25) {
            finish()
          }
        },
        (err) => {
          if (err?.code === 1) {
            settled = true
            locating.value = false
            clearTimeout(timerId)
            if (sampleWatchId !== null) navigator.geolocation.clearWatch(sampleWatchId)
            const msg = 'Permiso de ubicación denegado. Actívalo en el navegador.'
            gpsStatus.value = 'denied'
            gpsError.value = msg
            reject(new Error(msg))
          }
        },
        {
          enableHighAccuracy: true,
          maximumAge: 0,
          timeout: 10000
        }
      )

      // Ventana de muestreo de 4 segundos para estabilizar la lectura más exacta
      timerId = setTimeout(finish, 4000)
    })
  }

  function setManualLocation(newLat, newLng) {
    lat.value = newLat
    lng.value = newLng
    accuracyM.value = 10
    gpsActive.value = true
    gpsStatus.value = 'manual'
    gpsError.value = null
    alertedZoneIds.clear()
    alertedReportIds.clear()
    saveLocation({ lat: newLat, lng: newLng, accuracyM: 10, manual: true })
  }

  function stopWatching() {
    if (watchId !== null && 'geolocation' in navigator) {
      navigator.geolocation.clearWatch(watchId)
      watchId = null
    }
  }

  function evaluateGeofence(
    liveReports = [],
    historicalZones = [],
    { transportMode = 'todos', timeSlot = 'todas', minHistoricalRisk = 0.6 } = {}
  ) {
    // 1. Prioridad máxima: alertas comunitarias en vivo (< 200 m)
    let closestLive = null
    const currentlyNearReportIds = new Set()
    for (const report of liveReports) {
      if (!report.is_active || report.trust_score < 0.35) continue
      if (
        transportMode !== 'todos' &&
        report.transport_mode !== 'todos' &&
        report.transport_mode !== transportMode
      ) {
        continue
      }
      const distanceM = haversineDistanceMeters(lat.value, lng.value, report.lat, report.lng)
      if (distanceM <= ALERT_RADIUS_M) {
        currentlyNearReportIds.add(report.id)
        if (!closestLive || distanceM < closestLive.distanceM) {
          closestLive = { type: 'live', report, distanceM }
        }
      }
    }

    for (const prevReportId of [...alertedReportIds]) {
      if (!currentlyNearReportIds.has(prevReportId)) {
        alertedReportIds.delete(prevReportId)
      }
    }

    if (closestLive) {
      activeWarning.value = closestLive
      if (!alertedReportIds.has(closestLive.report.id)) {
        alertedReportIds.add(closestLive.report.id)
        triggerProximityAlert(closestLive, {
          voiceEnabled: voiceAlertsEnabled.value,
          voiceName: voiceName.value
        })
      }
      return
    }

    // 2. Zonas rojas históricas según filtro de franja/transporte
    // Si el usuario tiene el filtro en 'todas', todas las zonas visibles pueden alertar,
    // priorizando las que coinciden con la franja horaria actual si hay solapamiento.
    const currentSlot = getCurrentTimeSlot()
    let closestZoneWarning = null
    const currentlyNearZoneIds = new Set()

    for (const zone of historicalZones) {
      if (zone.risk_weight < minHistoricalRisk) continue

      const matchesSlot = timeSlot === 'todas' || zone.time_slot === timeSlot
      const matchesMode =
        transportMode === 'todos' ||
        zone.transport_mode === 'todos' ||
        zone.transport_mode === transportMode

      if (!matchesSlot || !matchesMode) continue

      const zoneRadius = zone.radius_m || 300
      const alertThreshold = zoneRadius + 150
      const distanceM = haversineDistanceMeters(lat.value, lng.value, zone.lat, zone.lng)

      if (distanceM <= alertThreshold) {
        currentlyNearZoneIds.add(zone.id)
        const edgeDistance = Math.max(0, distanceM - zoneRadius)
        const matchesCurrentHour = zone.time_slot === currentSlot

        const isBetterCandidate =
          !closestZoneWarning ||
          (matchesCurrentHour && !closestZoneWarning.matchesCurrentHour && edgeDistance <= 100) ||
          (matchesCurrentHour === closestZoneWarning.matchesCurrentHour &&
            edgeDistance < closestZoneWarning.edgeDistance)

        if (isBetterCandidate) {
          closestZoneWarning = {
            type: 'historical',
            zone,
            distanceM: edgeDistance,
            insideZone: distanceM <= zoneRadius,
            activeTimeSlot: timeSlot !== 'todas' ? timeSlot : zone.time_slot,
            matchesCurrentHour,
            edgeDistance
          }
        }
      }
    }

    for (const prevId of [...alertedZoneIds]) {
      if (!currentlyNearZoneIds.has(prevId)) {
        alertedZoneIds.delete(prevId)
      }
    }

    activeWarning.value = closestZoneWarning

    if (closestZoneWarning && !alertedZoneIds.has(closestZoneWarning.zone.id)) {
      alertedZoneIds.add(closestZoneWarning.zone.id)
      triggerProximityAlert(closestZoneWarning, {
        voiceEnabled: voiceAlertsEnabled.value,
        voiceName: voiceName.value
      })
    }
  }

  return {
    lat,
    lng,
    accuracyM,
    gpsActive,
    locating,
    gpsStatus,
    gpsError,
    voiceAlertsEnabled,
    voiceName,
    setVoiceName,
    activeWarning,
    recalibrateGps,
    startWatching,
    setManualLocation,
    stopWatching,
    evaluateGeofence
  }
})
