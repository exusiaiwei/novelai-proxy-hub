<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { NInputNumber, NSelect, NSpace } from 'naive-ui'
import type { ResolutionPreset } from '../../api/generate'

const width = defineModel<number>('width', { default: 832 })
const height = defineModel<number>('height', { default: 1216 })

const props = defineProps<{
  resolutions: ResolutionPreset[]
}>()

const presetValue = ref('832x1216')

function syncPresetFromDims() {
  const key = `${width.value}x${height.value}`
  const exists = props.resolutions.some((r) => `${r.width}x${r.height}` === key)
  presetValue.value = exists ? key : 'custom'
}

watch([width, height, () => props.resolutions], syncPresetFromDims, { immediate: true })

const presetOptions = computed(() => {
  const freeItems = props.resolutions
    .filter((r) => r.free)
    .map((r) => ({ label: `${r.label} (${r.width}×${r.height})`, value: `${r.width}x${r.height}` }))
  const paidItems = props.resolutions
    .filter((r) => !r.free)
    .map((r) => ({ label: `⚡ ${r.label} (${r.width}×${r.height})`, value: `${r.width}x${r.height}` }))
  return [
    { type: 'group', label: 'Normal (Opus Free)', key: 'free', children: freeItems },
    { type: 'group', label: 'Large (Anlas)', key: 'paid', children: paidItems },
    { label: 'Custom Dimensions', value: 'custom' },
  ]
})

const isCustom = computed(() => presetValue.value === 'custom')
const isOpusFreeSize = computed(() => width.value * height.value <= 1024 * 1024)
const megapixels = computed(() => ((width.value * height.value) / 1_000_000).toFixed(2))

const aspectBoxStyle = computed(() => {
  const maxSide = 22
  const ratio = width.value / Math.max(1, height.value)
  const w = ratio >= 1 ? maxSide : Math.max(8, Math.round(maxSide * ratio))
  const h = ratio <= 1 ? maxSide : Math.max(8, Math.round(maxSide / ratio))
  return { width: `${w}px`, height: `${h}px` }
})

function onPresetChange(val: string) {
  presetValue.value = val
  if (val === 'custom') return
  const [w, h] = val.split('x').map(Number)
  if (w && h) {
    width.value = w
    height.value = h
  }
}

function swapDimensions() {
  const w = width.value
  width.value = height.value
  height.value = w
}

function snapTo64(n: number): number {
  return Math.max(64, Math.min(1600, Math.round(n / 64) * 64))
}

function onCustomWidth(val: number | null) {
  if (val) width.value = snapTo64(val)
}

function onCustomHeight(val: number | null) {
  if (val) height.value = snapTo64(val)
}
</script>

<template>
  <div class="res-picker">
    <div class="res-top">
      <span class="section-label">Image Size</span>
      <div class="res-meta">
        <span class="mp-text">{{ megapixels }} MP</span>
        <span class="tier-pill" :class="{ paid: !isOpusFreeSize }">
          {{ isOpusFreeSize ? 'Free' : 'Anlas' }}
        </span>
      </div>
    </div>

    <div class="res-select-row">
      <div class="aspect-preview" :title="`${width} × ${height}`">
        <div class="aspect-box" :style="aspectBoxStyle" />
      </div>
      <NSelect
        :value="presetValue"
        :options="presetOptions"
        size="small"
        style="flex: 1"
        @update:value="onPresetChange"
      />
      <button type="button" class="swap-btn" title="Swap width & height" @click="swapDimensions">
        ⇄
      </button>
    </div>

    <NSpace v-if="isCustom" style="margin-top: 8px" :size="8" align="center">
      <NInputNumber
        :value="width"
        :min="64"
        :max="1600"
        :step="64"
        size="small"
        style="width: 112px"
        @update:value="onCustomWidth"
      >
        <template #prefix>W</template>
      </NInputNumber>
      <span class="x-sep">×</span>
      <NInputNumber
        :value="height"
        :min="64"
        :max="1600"
        :step="64"
        size="small"
        style="width: 112px"
        @update:value="onCustomHeight"
      >
        <template #prefix>H</template>
      </NInputNumber>
    </NSpace>
  </div>
</template>

<style scoped>
.res-picker {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.res-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.section-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  color: var(--accent-gold);
}

.res-meta {
  display: flex;
  align-items: center;
  gap: 6px;
}

.mp-text {
  font-size: 10.5px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--text-3);
}

.tier-pill {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 4px;
  background: rgba(74, 222, 128, 0.14);
  color: #4ade80;
}

.tier-pill.paid {
  background: var(--accent-gold-dim);
  color: var(--accent-gold);
}

.res-select-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.aspect-preview {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.aspect-box {
  border: 1.5px solid var(--accent-gold);
  border-radius: 2px;
  background: var(--accent-gold-dim);
  transition: all 0.18s;
}

.swap-btn {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-2);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  transition: all 0.15s;
}

.swap-btn:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.x-sep {
  color: var(--text-3);
  font-size: 12px;
}
</style>
