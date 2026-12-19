<template>
  <Dialog
    v-model:visible="dialogVisible"
    modal
    header="¿Sigues viendo riesgo aquí?"
    :style="{ width: '24rem', maxWidth: '92vw' }"
  >
    <div v-if="report" class="confirm-body">
      <div class="badges">
        <Tag :value="modalityLabel" severity="danger" />
        <Tag :value="`Confianza: ${Math.round(report.trust_score * 100)}%`" severity="info" />
      </div>

      <p v-if="report.description" class="desc">{{ report.description }}</p>
      <p class="meta">
        Confirmaciones: <strong>{{ report.confirmations_yes }}</strong> Sí ·
        <strong>{{ report.confirmations_no }}</strong> No
      </p>
      <small class="privacy-note">
        Reporte anónimo. Tu confirmación ayuda a mantener el mapa limpio de falsos positivos.
      </small>
    </div>

    <template #footer>
      <Button
        label="Ya no está"
        icon="pi pi-times"
        severity="secondary"
        @click="$emit('vote', false)"
      />
      <Button
        label="Sí, sigue el riesgo"
        icon="pi pi-check"
        severity="danger"
        @click="$emit('vote', true)"
      />
    </template>
  </Dialog>
</template>

<script setup>
import { computed } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import { MODALITY_LABELS } from '@/services/geofence'

const props = defineProps({
  visible: { type: Boolean, default: false },
  report: { type: Object, default: null }
})

const emit = defineEmits(['update:visible', 'vote'])

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

const modalityLabel = computed(() =>
  props.report ? MODALITY_LABELS[props.report.modality] || props.report.modality : ''
)
</script>

<style scoped>
.confirm-body {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.badges {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.desc {
  margin: 0;
}

.meta {
  margin: 0;
  font-size: 0.9rem;
}

.privacy-note {
  color: #94a3b8;
}
</style>
