function resolveWsBase() {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL
  if (import.meta.env.PROD && typeof window !== 'undefined') {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${protocol}//${window.location.host}/api/v1/ws/alerts`
  }
  return 'ws://localhost:8000/api/v1/ws/alerts'
}

const WS_BASE = resolveWsBase()

export class AlertsSocketClient {
  constructor({ onEvent, onStatusChange } = {}) {
    this.onEvent = onEvent
    this.onStatusChange = onStatusChange
    this.socket = null
    this.reconnectTimer = null
    this.shouldReconnect = true
    this.lastParams = null
  }

  connect({ lat, lng, radiusM = 3000, transportMode = 'todos' } = {}) {
    this.shouldReconnect = true
    this.lastParams = { lat, lng, radiusM, transportMode }

    const params = new URLSearchParams({
      radius_m: String(radiusM),
      transport_mode: transportMode
    })
    if (lat != null && lng != null) {
      params.set('lat', String(lat))
      params.set('lng', String(lng))
    }

    this.socket = new WebSocket(`${WS_BASE}?${params.toString()}`)

    this.socket.onopen = () => {
      this.onStatusChange?.('connected')
    }

    this.socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)
        this.onEvent?.(message)
      } catch {
        // Ignorar payloads inválidos
      }
    }

    this.socket.onclose = () => {
      this.onStatusChange?.('disconnected')
      if (this.shouldReconnect) {
        this.reconnectTimer = setTimeout(() => {
          this.connect(this.lastParams || {})
        }, 4000)
      }
    }

    this.socket.onerror = () => {
      this.socket?.close()
    }
  }

  updateLocation({ lat, lng, radiusM, transportMode }) {
    this.lastParams = { lat, lng, radiusM, transportMode }
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(
        JSON.stringify({
          type: 'update_location',
          lat,
          lng,
          radius_m: radiusM,
          transport_mode: transportMode
        })
      )
    }
  }

  disconnect() {
    this.shouldReconnect = false
    clearTimeout(this.reconnectTimer)
    this.socket?.close()
    this.socket = null
  }
}
