<template>
  <div class="risk-pill">
    <span class="pill-label">Riesgo</span>
    <span class="heat-strip" aria-hidden="true"></span>
    <span class="pill-meta">{{ historicalCount }} zonas</span>
    <span class="pill-sep">·</span>
    <span class="pill-meta">{{ activeSlotLabel }}</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { getCurrentTimeSlot, TIME_SLOT_LABELS } from '@/services/geofence'

const props = defineProps({
  historicalCount: { type: Number, default: 0 },
  liveCount: { type: Number, default: 0 },
  selectedTimeSlot: { type: String, default: 'todas' }
})

const activeSlotLabel = computed(() => {
  const slot =
    props.selectedTimeSlot !== 'todas' ? props.selectedTimeSlot : getCurrentTimeSlot()
  return TIME_SLOT_LABELS[slot]?.split(' ')[0] || slot
})
</script>

<style scoped>
.risk-pill {
  position: absolute;
  left: 1rem;
  bottom: calc(1.25rem + env(safe-area-inset-bottom, 0px));
  z-index: 900;
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.4rem 0.75rem;
  border-radius: 999px;
  background: var(--surface-panel, rgba(15, 23, 42, 0.86));
  border: 1px solid rgba(148, 163, 184, 0.22);
  color: var(--text-panel, #e2e8f0);
  font-size: 0.75rem;
  backdrop-filter: blur(10px);
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
}

.pill-label {
  font-weight: 600;
}

.heat-strip {
  width: 3.4rem;
  height: 0.4rem;
  border-radius: 999px;
  background: linear-gradient(90deg, #facc15 0%, #f97316 52%, #ef4444 100%);
}

.pill-meta {
  color: #94a3b8;
}

.pill-sep {
  color: #64748b;
}
</style>
