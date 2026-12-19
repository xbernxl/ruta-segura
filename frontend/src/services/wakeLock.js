import { ref } from 'vue'

/**
 * Composable para mantener la pantalla encendida durante un recorrido
 * usando la Screen Wake Lock API (iOS Safari 16.4+, Chrome/Edge Android).
 */
export function useScreenWakeLock() {
  const supported = typeof navigator !== 'undefined' && 'wakeLock' in navigator
  const enabled = ref(false)
  const active = ref(false)

  let sentinel = null
  let visibilityListenerAttached = false

  async function acquire() {
    if (!supported || document.visibilityState !== 'visible') return false
    try {
      sentinel = await navigator.wakeLock.request('screen')
      active.value = true
      sentinel.addEventListener('release', () => {
        active.value = false
        sentinel = null
      })
      return true
    } catch {
      active.value = false
      sentinel = null
      return false
    }
  }

  function handleVisibilityChange() {
    if (enabled.value && document.visibilityState === 'visible' && !sentinel) {
      acquire()
    }
  }

  async function enable() {
    if (!supported) {
      return { ok: false, reason: 'unsupported' }
    }
    enabled.value = true
    if (!visibilityListenerAttached && typeof document !== 'undefined') {
      document.addEventListener('visibilitychange', handleVisibilityChange)
      visibilityListenerAttached = true
    }
    const acquired = await acquire()
    return { ok: acquired, reason: acquired ? null : 'rejected' }
  }

  async function disable() {
    enabled.value = false
    if (visibilityListenerAttached && typeof document !== 'undefined') {
      document.removeEventListener('visibilitychange', handleVisibilityChange)
      visibilityListenerAttached = false
    }
    if (sentinel) {
      try {
        await sentinel.release()
      } catch {
        // Ignorar si ya fue liberado por el sistema
      }
      sentinel = null
    }
    active.value = false
  }

  async function toggle() {
    if (enabled.value) {
      await disable()
      return { enabled: false, active: false }
    }
    const result = await enable()
    if (!result.ok) {
      enabled.value = false
    }
    return { enabled: enabled.value, active: active.value, ...result }
  }

  return {
    supported,
    enabled,
    active,
    enable,
    disable,
    toggle
  }
}
