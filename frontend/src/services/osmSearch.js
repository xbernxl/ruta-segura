const NOMINATIM_URL = 'https://nominatim.openstreetmap.org/search'

/**
 * Geocodificación 100% open-source usando OpenStreetMap (Nominatim).
 */
export async function searchOpenStreetMap(query, { nearLat, nearLng } = {}) {
  const trimmed = query.trim()
  if (trimmed.length < 3) return []

  const params = new URLSearchParams({
    q: trimmed,
    format: 'jsonv2',
    addressdetails: '1',
    limit: '5'
  })

  // Priorizar resultados cercanos a la ubicación actual sin restringirlos del todo
  if (nearLat != null && nearLng != null) {
    const delta = 0.15
    params.set(
      'viewbox',
      `${nearLng - delta},${nearLat + delta},${nearLng + delta},${nearLat - delta}`
    )
  }

  const response = await fetch(`${NOMINATIM_URL}?${params.toString()}`, {
    headers: {
      Accept: 'application/json'
    }
  })

  if (!response.ok) {
    throw new Error('No se pudo consultar OpenStreetMap Nominatim')
  }

  const items = await response.json()
  return items.map((item) => ({
    label: item.display_name,
    lat: Number(item.lat),
    lng: Number(item.lon)
  }))
}
