<template>
  <Dialog
    v-model:visible="dialogVisible"
    modal
    header="Reportar alerta en vivo (Anónimo)"
    :style="{ width: '26rem', maxWidth: '94vw' }"
  >
    <div class="form-stack">
      <div class="field">
        <label>Modalidad</label>
        <Select
          v-model="form.modality"
          :options="modalityOptions"
          optionLabel="label"
          optionValue="value"
          fluid
        />
      </div>

      <div class="field">
        <label>Afecta principalmente a</label>
        <Select
          v-model="form.transport_mode"
          :options="transportOptions"
          optionLabel="label"
          optionValue="value"
          fluid
        />
      </div>

      <div class="field">
        <label>Nivel de riesgo</label>
        <SelectButton
          v-model="form.severity"
          :options="severityOptions"
          optionLabel="label"
          optionValue="value"
        />
      </div>

      <div class="field">
        <label>Contexto breve (opcional, sin datos personales)</label>
        <Textarea
          v-model="form.description"
          rows="2"
          maxlength="240"
          placeholder="Ej: Semáforo oscuro con movimiento sospechoso"
          fluid
        />
      </div>

      <small class="coords-hint">
        Punto marcado: {{ targetLat.toFixed(5) }}, {{ targetLng.toFixed(5) }}
      </small>
    </div>

    <template #footer>
      <Button label="Cancelar" severity="secondary" text @click="dialogVisible = false" />
      <Button
        label="Publicar alerta"
        icon="pi pi-exclamation-triangle"
        severity="danger"
        :loading="submitting"
        @click="handleSubmit"
      />
    </template>
  </Dialog>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import Dialog from 'primevue/dialog'
import Select from 'primevue/select'
import SelectButton from 'primevue/selectbutton'
import Textarea from 'primevue/textarea'
import Button from 'primevue/button'

const props = defineProps({
  visible: { type: Boolean, default: false },
  targetLat: { type: Number, required: true },
  targetLng: { type: Number, required: true },
  userLat: { type: Number, required: true },
  userLng: { type: Number, required: true }
})

const emit = defineEmits(['update:visible', 'submit'])

const submitting = ref(false)
const form = reactive({
  modality: 'raponazo',
  transport_mode: 'peaton',
  severity: 2,
  description: ''
})

const modalityOptions = [
  { label: 'Raponazo', value: 'raponazo' },
  { label: 'Atraco a mano armada', value: 'atraco_armado' },
  { label: 'Cosquilleo', value: 'cosquilleo' },
  { label: 'Hurto de moto', value: 'hurto_moto' },
  { label: 'Hurto de bicicleta', value: 'hurto_bici' },
  { label: 'Actividad sospechosa', value: 'zona_sospechosa' }
]

const transportOptions = [
  { label: 'Todos', value: 'todos' },
  { label: 'Peatón', value: 'peaton' },
  { label: 'Bicicleta', value: 'bici' },
  { label: 'Moto', value: 'moto' },
  { label: 'Carro', value: 'carro' }
]

const severityOptions = [
  { label: 'Bajo', value: 1 },
  { label: 'Medio', value: 2 },
  { label: 'Alto', value: 3 }
]

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

async function handleSubmit() {
  submitting.value = true
  try {
    await emit('submit', {
      modality: form.modality,
      transport_mode: form.transport_mode,
      severity: form.severity,
      description: form.description.trim() || null,
      lat: props.targetLat,
      lng: props.targetLng,
      reporter_lat: props.userLat,
      reporter_lng: props.userLng
    })
    form.description = ''
    dialogVisible.value = false
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.form-stack {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.field label {
  font-size: 0.875rem;
  font-weight: 600;
}

.coords-hint {
  color: #94a3b8;
}
</style>
