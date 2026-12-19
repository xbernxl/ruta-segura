const STATIC_CACHE = 'ruta-segura-static-v1'
const DATA_CACHE = 'ruta-segura-data-v1'
const APP_SHELL = ['/', '/manifest.json', '/icon.svg']

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(STATIC_CACHE)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  )
})

self.addEventListener('activate', (event) => {
  const validCaches = new Set([STATIC_CACHE, DATA_CACHE])
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => !validCaches.has(k)).map((k) => caches.delete(k)))
      )
      .then(() => self.clients.claim())
  )
})

async function networkFirst(request, cacheName) {
  const cache = await caches.open(cacheName)
  try {
    const response = await fetch(request)
    if (response && response.ok) {
      cache.put(request, response.clone())
    }
    return response
  } catch (err) {
    const cached = await cache.match(request)
    if (cached) return cached
    throw err
  }
}

async function staleWhileRevalidate(request, cacheName) {
  const cache = await caches.open(cacheName)
  const cached = await cache.match(request)

  const fetchPromise = fetch(request)
    .then((response) => {
      if (response && response.ok) {
        cache.put(request, response.clone())
      }
      return response
    })
    .catch(() => cached)

  return cached || fetchPromise
}

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return

  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return

  // Zonas históricas: Network-First con respaldo offline si se cae la señal móvil
  if (url.pathname.startsWith('/api/v1/historical/zones')) {
    event.respondWith(networkFirst(request, DATA_CACHE))
    return
  }

  // No cachear otros endpoints dinámicos (/api/v1/reports, /api/v1/ws, etc.)
  if (url.pathname.startsWith('/api/')) return

  // Navegación SPA: Network-First para recibir siempre versiones nuevas
  if (request.mode === 'navigate') {
    event.respondWith(networkFirst(request, STATIC_CACHE))
    return
  }

  // Assets estáticos (/assets/*.js, css, fuentes, íconos)
  event.respondWith(staleWhileRevalidate(request, STATIC_CACHE))
})
