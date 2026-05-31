<script setup lang="ts">
import { NSelect, NSlider, NInputNumber, NSwitch, NSpace } from 'naive-ui'
import { computed } from 'vue'

const model = defineModel<string>('model', { default: 'nai-diffusion-4-5-full' })
const sampler = defineModel<string>('sampler', { default: 'k_euler_ancestral' })
const steps = defineModel<number>('steps', { default: 28 })
const scale = defineModel<number>('scale', { default: 6.0 })
const seed = defineModel<number | null>('seed', { default: null })
const qualityToggle = defineModel<boolean>('qualityToggle', { default: true })

const props = defineProps<{
  models: { id: string; name: string }[]
  samplers: string[]
}>()

const modelOptions = computed(() =>
  props.models.map((m) => ({ label: m.name, value: m.id }))
)

const samplerOptions = computed(() =>
  props.samplers.map((s) => ({ label: s, value: s }))
)

function randomSeed() {
  seed.value = Math.floor(Math.random() * 4294967295)
}
</script>

<template>
  <div class="param-panel">
    <div class="param-row">
      <label class="label">Model</label>
      <NSelect v-model:value="model" :options="modelOptions" size="small" />
    </div>

    <div class="param-row">
      <label class="label">Sampler</label>
      <NSelect v-model:value="sampler" :options="samplerOptions" size="small" />
    </div>

    <div class="param-row">
      <label class="label">Steps <span class="value-badge">{{ steps }}</span></label>
      <NSlider v-model:value="steps" :min="1" :max="28" :step="1" />
    </div>

    <div class="param-row">
      <label class="label">CFG Scale <span class="value-badge">{{ scale.toFixed(1) }}</span></label>
      <NSlider v-model:value="scale" :min="0" :max="10" :step="0.1" />
    </div>

    <div class="param-row">
      <label class="label">Seed</label>
      <NSpace :size="6">
        <NInputNumber
          v-model:value="seed"
          :min="0"
          :max="4294967295"
          placeholder="Random"
          size="small"
          style="width: 160px"
        />
        <button class="icon-btn" @click="randomSeed" title="Random seed">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="1" y="1" width="8" height="8" rx="1"/><rect x="15" y="1" width="8" height="8" rx="1"/><rect x="1" y="15" width="8" height="8" rx="1"/><rect x="15" y="15" width="8" height="8" rx="1"/></svg>
        </button>
        <button class="icon-btn" @click="seed = null" title="Clear seed">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </NSpace>
    </div>

    <div class="param-row inline">
      <NSwitch v-model:value="qualityToggle" size="small" />
      <span class="switch-label">Quality Tags</span>
    </div>
  </div>
</template>

<style scoped>
.param-panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.param-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.param-row.inline {
  flex-direction: row;
  align-items: center;
  gap: 8px;
}

.label {
  font-size: 12px;
  font-weight: 600;
  color: #b89838;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.value-badge {
  color: #dfca4f;
  font-weight: 400;
}

.switch-label {
  font-size: 13px;
  color: #c4bfa8;
}

.icon-btn {
  background: var(--n-action-color, #143f45);
  border: 1px solid var(--n-border-color, #2a6e6e44);
  color: var(--n-text-color3, #8a8570);
  padding: 4px 6px;
  border-radius: 4px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  transition: all 0.15s;
}

.icon-btn:hover {
  border-color: #b89838;
  color: #dfca4f;
}
</style>
