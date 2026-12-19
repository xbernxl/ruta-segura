<template>
  <aside class="search-dock">
    <!-- Barra principal compacta (siempre visible) -->
    <div class="search-bar">
      <span
        class="live-dot"
        :class="wsStatus === 'connected' ? 'online' : 'offline'"
        v-tooltip.bottom="
          wsStatus === 'connected' ? 'Conectado en tiempo real' : 'Reconectando alertas...'
        "
      ></span>

      <input
        v-model="destQuery"
        type="text"
        class="search-input"
        placeholder="¿A dónde vas? (OpenStreetMap)"
        @focus="expanded = true"
        @keyup.enter="searchPlace('dest')"
      />

      <Button
        icon="pi pi-search"
        text
        rounded
        size="small"
        :loading="searchingField === 'dest'"
        v-tooltip.bottom="'Buscar destino'"
        @click="searchPlace('dest')"
      />

      <Button
        :icon="expanded ? 'pi pi-chevron-up' : 'pi pi-directions'"
        text
        rounded
        size="small"
        v-tooltip.bottom="expanded ? 'Ocultar panel de ruta' : 'Planear ruta segura'"
        @click="expanded = !expanded"
      />
    </div>

    <!-- Panel desplegable solo cuando planeas ruta o hay resultados -->
    <div v-if="expanded" class="planner-drawer">
      <!-- Fila de origen discreta -->
      <div class="origin-row">
        <i class="pi pi-circle-fill origin-dot"></i>
        <input
          v-model="originQuery"
          type="text"
          class="sub-input"
          placeholder="Origen: Mi ubicación actual"
          @keyup.enter="searchPlace('origin')"
        />
        <Button
          icon="pi pi-map-marker"
          text
          rounded
          size="small"
          :severity="pickMode === 'origin' ? 'success' : 'secondary'"
          v-tooltip.top="'Marcar origen en el mapa'"
          @click="togglePickMode('origin')"
        />
        <Button
          icon="pi pi-flag"
          text
          rounded
          size="small"
          :severity="pickMode === 'dest' ? 'danger' : 'secondary'"
          v-tooltip.top="'Marcar destino en el mapa'"
          @click="togglePickMode('dest')"
        />
      </div>

      <small v-if="pickMode" class="pick-hint">
        Toca el mapa para elegir el
        <strong>{{ pickMode === 'origin' ? 'origen' : 'destino' }}</strong>.
      </small>

      <!-- Resultados OpenStreetMap Nominatim -->
      <div v-if="searchResults.length" class="search-results">
        <button
          v-for="(item, idx) in searchResults"
          :key="idx"
          type="button"
          class="result-item"
          @click="selectSearchResult(item)"
        >
          <i class="pi pi-map-marker"></i>
          <span>{{ item.label }}</span>
        </button>
      </div>

      <!-- Acciones -->
      <div class="drawer-actions">
        <Button
          label="Ruta segura"
          icon="pi pi-shield"
          severity="success"
          size="small"
          :disabled="!destination"
          :loading="loading"
          @click="triggerCalculate"
        />
        <Button
          v-if="origin || destination || routes.length"
          label="Limpiar"
          severity="secondary"
          size="small"
          text
          @click="handleClear"
        />
      </div>

      <!-- Rutas sugeridas -->
      <div v-if="routes.length" class="routes-list">
        <button
          v-for="(route, idx) in routes"
          :key="idx"
          type="button"
          class="route-card"
          :class="{ selected: idx === selectedRouteIndex }"
          @click="$emit('select-route', idx)"
        >
          <div class="route-card-top">
            <span class="route-name">{{ route.label }}</span>
            <Tag
              :value="route.warnings_count === 0 ? 'Sin alertas' : `${route.warnings_count} alertas`"
              :severity="
                route.warnings_count === 0
                  ? 'success'
                  : route.warnings_count >= 3
                    ? 'danger'
                    : 'warn'
              "
            />
          </div>
          <div class="route-card-meta">
            <span>{{ formatDuration(route.duration_s) }}</span>
            <span>·</span>
            <span>{{ formatDistance(route.distance_m) }}</span>
            <span v-if="route.risk_score > 0">· Riesgo {{ route.risk_score }}</span>
          </div>
        </button>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { ref, watch } from 'vue'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import { searchOpenStreetMap } from '@/services/osmSearch'

const props = defineProps({
  origin: { type: Object, default: null },
  destination: { type: Object, default: null },
  userLat: { type: Number, required: true },
  userLng: { type: Number, required: true },
  pickMode: { type: String, default: null },
  routes: { type: Array, default: () => [] },
  selectedRouteIndex: { type: Number, default: 0 },
  loading: { type: Boolean, default: false },
  wsStatus: { type: String, default: 'disconnected' }
})

const emit = defineEmits([
  'update:origin',
  'update:destination',
  'update:pickMode',
  'calculate',
  'select-route',
  'clear',
  'search-error'
])

const expanded = ref(false)
const originQuery = ref('')
const destQuery = ref('')
const searchingField = ref(null)
const activeSearchTarget = ref(null)
const searchResults = ref([])

watch(
  () => props.routes.length,
  (len) => {
    if (len > 0) expanded.value = true
  }
)

function togglePickMode(mode) {
  emit('update:pickMode', props.pickMode === mode ? null : mode)
}

async function searchPlace(target) {
  const query = target === 'origin' ? originQuery.value : destQuery.value
  if (query.trim().length < 3) return

  expanded.value = true
  searchingField.value = target
  activeSearchTarget.value = target
  searchResults.value = []

  try {
    searchResults.value = await searchOpenStreetMap(query, {
      nearLat: props.userLat,
      nearLng: props.userLng
    })
  } catch (err) {
    emit('search-error', err.message)
  } finally {
    searchingField.value = null
  }
}

function selectSearchResult(item) {
  if (activeSearchTarget.value === 'origin') {
    emit('update:origin', item)
    originQuery.value = item.label
  } else {
    // Si no definió origen, usar automáticamente la ubicación actual
    if (!props.origin) {
      emit('update:origin', {
        lat: props.userLat,
        lng: props.userLng,
        label: 'Mi ubicación actual'
      })
    }
    emit('update:destination', item)
    destQuery.value = item.label
  }
  searchResults.value = []
  emit('update:pickMode', null)
}

function triggerCalculate() {
  if (!props.origin) {
    emit('update:origin', {
      lat: props.userLat,
      lng: props.userLng,
      label: 'Mi ubicación actual'
    })
  }
  emit('calculate')
}

function handleClear() {
  originQuery.value = ''
  destQuery.value = ''
  searchResults.value = []
  expanded.value = false
  emit('clear')
}

function formatDistance(meters) {
  if (meters >= 1000) return `${(meters / 1000).toFixed(1)} km`
  return `${Math.round(meters)} m`
}

function formatDuration(seconds) {
  const mins = Math.max(1, Math.round(seconds / 60))
  return `${mins} min`
}
</script>

<style scoped>
.search-dock {
  position: absolute;
  top: 1rem;
  left: 1rem;
  z-index: 1000;
  width: 22rem;
  max-width: calc(100vw - 9.5rem);
  background: var(--surface-panel, rgba(15, 23, 42, 0.9));
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: 0.9rem;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.34);
  backdrop-filter: blur(12px);
  overflow: hidden;
  color: var(--text-panel, #f8fafc);
}

.search-bar {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.4rem 0.5rem 0.4rem 0.85rem;
}

.live-dot {
  width: 0.55rem;
  height: 0.55rem;
  border-radius: 999px;
  flex-shrink: 0;
}

.live-dot.online {
  background: #22c55e;
  box-shadow: 0 0 8px rgba(34, 197, 94, 0.8);
}

.live-dot.offline {
  background: #f59e0b;
}

.search-input,
.sub-input {
  flex: 1;
  min-width: 0;
  background: transparent;
  border: none;
  outline: none;
  color: inherit;
  font-size: 0.9rem;
  font-family: inherit;
}

.search-input::placeholder,
.sub-input::placeholder {
  color: #94a3b8;
}

.planner-drawer {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  padding: 0.55rem 0.75rem 0.75rem;
  border-top: 1px solid rgba(148, 163, 184, 0.16);
  max-height: 60vh;
  overflow-y: auto;
}

.origin-row {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.2rem 0.35rem 0.2rem 0.55rem;
  border-radius: 0.55rem;
  background: rgba(148, 163, 184, 0.1);
}

.origin-dot {
  font-size: 0.55rem;
  color: #3b82f6;
}

.sub-input {
  font-size: 0.82rem;
}

.pick-hint {
  color: #fde047;
  font-size: 0.76rem;
}

.search-results {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  border-radius: 0.55rem;
  background: rgba(148, 163, 184, 0.08);
  padding: 0.25rem;
}

.result-item {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  text-align: left;
  background: transparent;
  color: inherit;
  border: none;
  border-radius: 0.4rem;
  padding: 0.45rem;
  font-size: 0.78rem;
  cursor: pointer;
}

.result-item:hover {
  background: rgba(59, 130, 246, 0.2);
}

.drawer-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.routes-list {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.route-card {
  width: 100%;
  text-align: left;
  padding: 0.55rem 0.65rem;
  border-radius: 0.6rem;
  background: rgba(148, 163, 184, 0.08);
  border: 1px solid rgba(148, 163, 184, 0.18);
  color: inherit;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

.route-card.selected {
  border-color: #10b981;
  background: rgba(16, 185, 129, 0.16);
}

.route-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.4rem;
  font-size: 0.82rem;
}

.route-name {
  font-weight: 600;
}

.route-card-meta {
  display: flex;
  gap: 0.35rem;
  margin-top: 0.2rem;
  font-size: 0.76rem;
  color: #94a3b8;
}

@media (max-width: 640px) {
  .search-dock {
    width: calc(100vw - 2rem);
    max-width: none;
    top: calc(4.25rem + env(safe-area-inset-top, 0px));
  }
}
</style>
