const API_BASE =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD ? '/api/v1' : 'http://localhost:8000/api/v1')

/**
 * Obtiene o crea un token anónimo por dispositivo (solo local) para calcular
 * reputación y evitar votos duplicados sin exponer datos personales.
 */
function getAnonymousDeviceId() {
  const key = 'ruta_segura_device_token'
  let token = localStorage.getItem(key)
  if (!token) {
    token = crypto.randomUUID ? crypto.randomUUID() : `dev-${Date.now()}-${Math.random()}`
    localStorage.setItem(key, token)
  }
  return token
}

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    'X-Device-Id': getAnonymousDeviceId(),
    ...(options.headers || {})
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers
  })

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}))
    throw new Error(errorBody.detail || `Error HTTP ${response.status}`)
  }

  return response.json()
}

export const api = {
  getNearbyReports({ lat, lng, radiusM = 3000, transportMode = null }) {
    const params = new URLSearchParams({
      lat: String(lat),
      lng: String(lng),
      radius_m: String(radiusM)
    })
    if (transportMode && transportMode !== 'todos') {
      params.append('transport_mode', transportMode)
    }
    return request(`/reports/nearby?${params.toString()}`)
  },

  createReport(payload) {
    return request('/reports', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
  },

  confirmReport(reportId, payload) {
    return request(`/reports/${reportId}/confirm`, {
      method: 'POST',
      body: JSON.stringify(payload)
    })
  },

  getHistoricalZones({ lat, lng, radiusM = 5000, timeSlot = null, transportMode = null }) {
    const params = new URLSearchParams({
      lat: String(lat),
      lng: String(lng),
      radius_m: String(radiusM)
    })
    if (timeSlot && timeSlot !== 'todas') {
      params.append('time_slot', timeSlot)
    }
    if (transportMode && transportMode !== 'todos') {
      params.append('transport_mode', transportMode)
    }
    return request(`/historical/zones?${params.toString()}`)
  },

  suggestSafeRoutes(payload) {
    return request('/routes/safe', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
  }
}
