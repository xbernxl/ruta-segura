<template>
  <div class="filter-bar">
    <div class="filter-group">
      <Select
        v-model="transport"
        :options="transportOptions"
        optionLabel="label"
        optionValue="value"
        placeholder="Transporte"
        class="filter-select"
      />
      <Select
        v-model="slot"
        :options="timeSlotOptions"
        optionLabel="label"
        optionValue="value"
        placeholder="Franja horaria"
        class="filter-select"
      />
    </div>

    <div class="filter-toggles">
      <ToggleButton
        v-model="liveVisible"
        onLabel="En vivo"
        offLabel="En vivo"
        onIcon="pi pi-bolt"
        offIcon="pi pi-eye-slash"
        size="small"
      />
      <ToggleButton
        v-model="historicalVisible"
        onLabel="Zonas"
        offLabel="Zonas"
        onIcon="pi pi-map"
        offIcon="pi pi-eye-slash"
        size="small"
      />
      <ToggleButton
        v-model="heatmapVisible"
        onLabel="Calor"
        offLabel="Calor"
        onIcon="pi pi-sun"
        offIcon="pi pi-eye-slash"
        size="small"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Select from 'primevue/select'
import ToggleButton from 'primevue/togglebutton'

const props = defineProps({
  transportMode: { type: String, required: true },
  timeSlot: { type: String, required: true },
  showLive: { type: Boolean, required: true },
  showHistorical: { type: Boolean, required: true },
  showHeatmap: { type: Boolean, default: true }
})

const emit = defineEmits([
  'update:transportMode',
  'update:timeSlot',
  'update:showLive',
  'update:showHistorical',
  'update:showHeatmap',
  'filters-changed'
])

const transportOptions = [
  { label: 'Todos los modos', value: 'todos' },
  { label: 'Peatón', value: 'peaton' },
  { label: 'Bicicleta', value: 'bici' },
  { label: 'Moto', value: 'moto' },
  { label: 'Carro', value: 'carro' }
]

const timeSlotOptions = [
  { label: 'Todas las horas', value: 'todas' },
  { label: 'Madrugada (0-6h)', value: 'madrugada' },
  { label: 'Mañana (6-12h)', value: 'manana' },
  { label: 'Tarde (12-18h)', value: 'tarde' },
  { label: 'Noche (18-24h)', value: 'noche' }
]

const transport = computed({
  get: () => props.transportMode,
  set: (val) => {
    emit('update:transportMode', val)
    emit('filters-changed')
  }
})

const slot = computed({
  get: () => props.timeSlot,
  set: (val) => {
    emit('update:timeSlot', val)
    emit('filters-changed')
  }
})

const liveVisible = computed({
  get: () => props.showLive,
  set: (val) => emit('update:showLive', val)
})

const historicalVisible = computed({
  get: () => props.showHistorical,
  set: (val) => emit('update:showHistorical', val)
})

const heatmapVisible = computed({
  get: () => props.showHeatmap,
  set: (val) => emit('update:showHeatmap', val)
})
</script>

<style scoped>
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  background: rgba(15, 23, 42, 0.92);
  border-bottom: 1px solid rgba(148, 163, 184, 0.2);
}

.filter-group,
.filter-toggles {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.filter-select {
  min-width: 11rem;
}
</style>
