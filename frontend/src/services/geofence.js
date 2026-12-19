import { ref } from 'vue'

const API_BASE =
  import.meta.env.VITE_API_URL ||
  (import.meta.env.PROD ? '/api/v1' : 'http://localhost:8000/api/v1')

export const VOICE_OPTIONS = [
  { label: 'Salomé (Colombia · Natural)', value: 'es-CO-SalomeNeural' },
  { label: 'Gonzalo (Colombia · Natural)', value: 'es-CO-GonzaloNeural' },
  { label: 'Dalia (Latam · Natural)', value: 'es-MX-DaliaNeural' },
  { label: 'Elvira (España · Natural)', value: 'es-ES-ElviraNeural' }
]

export const MODALITY_LABELS = {
  raponazo: 'Raponazo',
  atraco_armado: 'Atraco a mano armada',
  cosquilleo: 'Cosquilleo',
  hurto_moto: 'Hurto de moto',
  hurto_bici: 'Hurto de bicicleta',
  zona_sospechosa: 'Actividad sospechosa'
}

export const TIME_SLOT_LABELS = {
  madrugada: 'Madrugada (0–6h)',
  manana: 'Mañana (6–12h)',
  tarde: 'Tarde (12–18h)',
  noche: 'Noche (18–24h)'
}

let sharedAudio = null
let sharedAudioCtx = null
let currentObjectUrl = null
let audioUnlocked = false
export const isMobileAudioUnlocked = ref(false)

const SILENT_WAV_DATA_URI =
  'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA'

function getSharedAudio() {
  if (typeof Audio === 'undefined') return null
  if (!sharedAudio) {
    sharedAudio = new Audio()
    sharedAudio.preload = 'auto'
    sharedAudio.setAttribute('playsinline', 'true')
    sharedAudio.setAttribute('webkit-playsinline', 'true')
  }
  return sharedAudio
}

function getSharedAudioContext() {
  if (typeof window === 'undefined') return null
  const AudioCtx = window.AudioContext || window.webkitAudioContext
  if (!AudioCtx) return null
  if (!sharedAudioCtx || sharedAudioCtx.state === 'closed') {
    sharedAudioCtx = new AudioCtx()
  }
  return sharedAudioCtx
}

/**
 * Desbloquea la reproducción de audio en Safari iOS / móviles durante la primera
 * interacción táctil del usuario, permitiendo luego reproducir alertas tras fetch/GPS.
 */
export function unlockMobileAudio() {
  try {
    const ctx = getSharedAudioContext()
    if (ctx && ctx.state === 'suspended') {
      ctx.resume().catch(() => {})
    }

    const audio = getSharedAudio()
    if (audio && !audioUnlocked) {
      audio.src = SILENT_WAV_DATA_URI
      const p = audio.play()
      if (p && typeof p.then === 'function') {
        p.then(() => {
          audio.pause()
          audio.currentTime = 0
          audioUnlocked = true
          isMobileAudioUnlocked.value = true
        }).catch(() => {})
      }
    }
  } catch {
    // Ignorar si aún no hay gesto válido
  }
}

if (typeof window !== 'undefined') {
  const onFirstGesture = () => {
    unlockMobileAudio()
    if (audioUnlocked) {
      window.removeEventListener('touchstart', onFirstGesture)
      window.removeEventListener('pointerdown', onFirstGesture)
      window.removeEventListener('click', onFirstGesture)
    }
  }
  window.addEventListener('touchstart', onFirstGesture, { passive: true })
  window.addEventListener('pointerdown', onFirstGesture, { passive: true })
  window.addEventListener('click', onFirstGesture, { passive: true })
}

export function getCurrentTimeSlot(date = new Date()) {
  const hour = date.getHours()
  if (hour < 6) return 'madrugada'
  if (hour < 12) return 'manana'
  if (hour < 18) return 'tarde'
  return 'noche'
}

export function haversineDistanceMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000
  const toRad = (deg) => (deg * Math.PI) / 180
  const dLat = toRad(lat2 - lat1)
  const dLng = toRad(lng2 - lng1)
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2
  return Math.round(R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)))
}

/**
 * Timbre suave de 2 notas estilo navegación moderna (Web Audio API) antes de hablar.
 */
function playSoftChime() {
  try {
    const ctx = getSharedAudioContext()
    if (!ctx) return
    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {})
    }
    const now = ctx.currentTime

    const notes = [587.33, 880.0] // Re5 -> La5 suave
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = 'sine'
      osc.frequency.setValueAtTime(freq, now + idx * 0.11)

      gain.gain.setValueAtTime(0.0001, now + idx * 0.11)
      gain.gain.exponentialRampToValueAtTime(0.09, now + idx * 0.11 + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.11 + 0.18)

      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.start(now + idx * 0.11)
      osc.stop(now + idx * 0.11 + 0.2)
    })
  } catch {
    // Ignorar si AudioContext está bloqueado
  }
}

function pickBestBrowserVoice() {
  if (!('speechSynthesis' in window)) return null
  const voices = window.speechSynthesis.getVoices() || []
  const spanish = voices.filter((v) => v.lang?.toLowerCase().startsWith('es'))
  if (!spanish.length) return null

  const preferredKeywords = ['natural', 'neural', 'google', 'paulina', 'monica', 'salome', 'sabina']
  for (const kw of preferredKeywords) {
    const match = spanish.find((v) => v.name.toLowerCase().includes(kw))
    if (match) return match
  }
  return spanish.find((v) => !v.name.toLowerCase().includes('espeak')) || spanish[0]
}

function speakWithBrowserFallback(text) {
  if (!('speechSynthesis' in window)) return
  const utterance = new SpeechSynthesisUtterance(text)
  const bestVoice = pickBestBrowserVoice()
  if (bestVoice) {
    utterance.voice = bestVoice
    utterance.lang = bestVoice.lang
  } else {
    utterance.lang = 'es-CO'
  }
  utterance.rate = 1.0
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(utterance)
}

/**
 * Reproduce un mensaje usando voz neuronal orgánica del backend (/api/v1/tts/speak),
 * con fallback automático a la mejor voz del navegador si no hay conexión.
 */
export async function speakNaturalText(text, voice = 'es-CO-SalomeNeural') {
  if (!text) return

  const audio = getSharedAudio()
  if (audio) {
    audio.pause()
  }
  if (currentObjectUrl) {
    URL.revokeObjectURL(currentObjectUrl)
    currentObjectUrl = null
  }

  playSoftChime()

  const params = new URLSearchParams({ text, voice })
  const url = `${API_BASE}/tts/speak?${params.toString()}`

  try {
    const response = await fetch(url)
    if (!response.ok) throw new Error(`TTS HTTP ${response.status}`)

    const blob = await response.blob()
    const objectUrl = URL.createObjectURL(blob)
    currentObjectUrl = objectUrl

    if (!audio) {
      speakWithBrowserFallback(text)
      return
    }

    audio.onended = () => {
      if (currentObjectUrl === objectUrl) {
        URL.revokeObjectURL(objectUrl)
        currentObjectUrl = null
      }
    }
    audio.onerror = () => {
      if (currentObjectUrl === objectUrl) {
        URL.revokeObjectURL(objectUrl)
        currentObjectUrl = null
      }
      speakWithBrowserFallback(text)
    }

    audio.src = objectUrl
    audio.load()
    await audio.play()
    audioUnlocked = true
    isMobileAudioUnlocked.value = true
  } catch {
    speakWithBrowserFallback(text)
  }
}

export function testVoiceAlert(voice = 'es-CO-SalomeNeural') {
  return speakNaturalText(
    'Atención. Te acercas a una zona de precaución en Chapinero. Mantén tus pertenencias seguras.',
    voice
  )
}

/**
 * Dispara alerta de voz natural y vibración tanto para reportes en vivo (<200m)
 * como al acercarse o entrar en zonas rojas históricas acordes a hora y transporte.
 */
export function triggerProximityAlert(
  warning,
  { voiceEnabled = true, voiceName = 'es-CO-SalomeNeural' } = {}
) {
  if (!warning) return

  if ('vibrate' in navigator) {
    navigator.vibrate(warning.type === 'live' ? [250, 100, 250] : [180, 120, 180])
  }

  if (!voiceEnabled) return

  let text = ''
  if (warning.type === 'live') {
    const label = MODALITY_LABELS[warning.report?.modality] || 'zona de riesgo'
    text = `Precaución. Reporte en vivo de ${label} a ${warning.distanceM} metros.`
  } else if (warning.type === 'historical') {
    const zone = warning.zone
    const place = (zone.neighborhood || zone.locality).split('/')[0].trim()
    const label = MODALITY_LABELS[zone.modality] || 'hurto'
    text = warning.insideZone
      ? `Atención. Estás en zona de alto riesgo en ${place}. Modalidad frecuente: ${label}.`
      : `Precaución. Te acercas a zona de alto riesgo en ${place}. Modalidad frecuente: ${label}.`
  }

  if (text) {
    speakNaturalText(text, voiceName)
  }
}
