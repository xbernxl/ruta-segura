<template>
  <div
    v-if="warning"
    class="proximity-banner"
    :class="warning.type === 'historical' ? 'historical' : 'live'"
  >
    <i
      :class="warning.type === 'historical' ? 'pi pi-shield' : 'pi pi-exclamation-triangle'"
      class="banner-icon"
    ></i>
    <div v-if="warning.type === 'live'" class="banner-text">
      <strong>Alerta en vivo a {{ warning.distanceM }} m: {{ modalityLabel }}</strong>
      <span>Reporte activo de la comunidad. Mantén precaución o toma una vía alterna.</span>
    </div>
    <div v-else class="banner-text">
      <strong>
        {{
          warning.insideZone
            ? `Dentro de zona roja: ${zoneTitle}`
            : `Zona roja a ${warning.distanceM} m: ${zoneTitle}`
        }}
      </strong>
      <span>
        Modalidad frecuente: {{ modalityLabel }} · Franja: {{ slotLabel }} · Riesgo:
        {{ Math.round((warning.zone?.risk_weight || 0) * 100) }}%
      </span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { MODALITY_LABELS, TIME_SLOT_LABELS } from '@/services/geofence'

const props = defineProps({
  warning: { type: Object, default: null }
})

const modalityLabel = computed(() => {
  const modality =
    props.warning?.type === 'live'
      ? props.warning?.report?.modality
      : props.warning?.zone?.modality
  return MODALITY_LABELS[modality] || 'Zona de riesgo'
})

const zoneTitle = computed(() => {
  const z = props.warning?.zone
  if (!z) return ''
  return z.neighborhood ? `${z.neighborhood} (${z.locality})` : z.locality
})

const slotLabel = computed(() => {
  const slot = props.warning?.activeTimeSlot || props.warning?.zone?.time_slot
  return TIME_SLOT_LABELS[slot] || slot
})
</script>

<style scoped>
.proximity-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.7rem 1rem;
  color: #ffffff;
  z-index: 1000;
}

.proximity-banner.live {
  background: #b91c1c;
}

.proximity-banner.historical {
  background: #c2410c;
}

.banner-icon {
  font-size: 1.4rem;
}

.banner-text {
  display: flex;
  flex-direction: column;
  font-size: 0.88rem;
}
</style>
