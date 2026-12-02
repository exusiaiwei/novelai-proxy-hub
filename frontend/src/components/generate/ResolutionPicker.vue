<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { NInputNumber, NSelect } from 'naive-ui'
import { ArrowLeftRight } from '@lucide/vue'
import type { ResolutionPreset } from '../../api/generate'

const width = defineModel<number>('width', { default: 832 })
const height = defineModel<number>('height', { default: 1216 })

const props = defineProps<{
  resolutions: ResolutionPreset[]
}>()

const presetValue = ref('832x1216')

const LABEL_ZH: Record<string, string> = {
  'Normal Portrait': '标准竖图',
  'Normal Landscape': '标准横图',
  'Normal Square': '标准方图',
  'Tall Portrait': '修长竖图',
  'Wide Landscape': '宽幅横图',
  'Classic Portrait': '经典竖图',
  'Classic Landscape': '经典横图',
  'Large Portrait': '大画幅竖图',
  'Large Landscape': '大画幅横图',
  'Large Square': '大画幅方图',
}

function syncPresetFromDims() {
  const key = `${width.value}x${height.value}`
  const exists = props.resolutions.some((r) => `${r.width}x${r.height}` === key)
  presetValue.value = exists ? key : 'custom'
}

watch([width, height, () => props.resolutions], syncPresetFromDims, { immediate: true })

const presetOptions = computed(() => {
  const freeItems = props.resolutions
    .filter((r) => r.free)
    .map((r) => ({
      label: `${LABEL_ZH[r.label] || r.label} (${r.width}×${r.height})`,
      value: `${r.width}x${r.height}`,
    }))
  const paidItems = props.resolutions
    .filter((r) => !r.free)
    .map((r) => ({
      label: `${LABEL_ZH[r.label] || r.label} (${r.width}×${r.height}) · Anlas`,
      value: `${r.width}x${r.height}`,
    }))
  return [
    { type: 'group', label: '标准画幅（Opus 免费）', key: 'free', children: freeItems },
    { type: 'group', label: '高分辨率（消耗 Anlas）', key: 'paid', children: paidItems },
    { label: '自定义像素尺寸', value: 'custom' },
  ]
})

const isCustom = computed(() => presetValue.value === 'custom')
const isOpusFreeSize = computed(() => width.value * height.value <= 1024 * 1024)
const megapixels = computed(() => ((width.value * height.value) / 1_000_000).toFixed(2))

const aspectBoxStyle = computed(() => {
  const maxSide = 20
  const ratio = width.value / Math.max(1, height.value)
  const w = ratio >= 1 ? maxSide : Math.max(7, Math.round(maxSide * ratio))
  const h = ratio <= 1 ? maxSide : Math.max(7, Math.round(maxSide / ratio))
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
      <span class="section-label">画幅尺寸</span>
      <div class="res-meta tabular">
        <span class="mp-text">{{ megapixels }} MP</span>
        <span class="tier-text" :class="{ paid: !isOpusFreeSize }">
          {{ isOpusFreeSize ? '免费画幅' : '消耗 Anlas' }}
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
      <button
        type="button"
        class="swap-btn"
        title="互换宽高"
        aria-label="互换宽高"
        @click="swapDimensions"
      >
        <ArrowLeftRight :size="13" :stroke-width="1.6" />
      </button>
    </div>

    <div v-if="isCustom" class="custom-dims">
      <NInputNumber
        :value="width"
        :min="64"
        :max="1600"
        :step="64"
        size="small"
        style="flex: 1"
        @update:value="onCustomWidth"
      >
        <template #prefix>宽</template>
      </NInputNumber>
      <span class="x-sep">×</span>
      <NInputNumber
        :value="height"
        :min="64"
        :max="1600"
        :step="64"
        size="small"
        style="flex: 1"
        @update:value="onCustomHeight"
      >
        <template #prefix>高</template>
      </NInputNumber>
    </div>
  </div>
</template>

<style scoped>
.res-picker {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.res-top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}

.section-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-1);
}

.res-meta {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 11.5px;
}

.mp-text {
  font-family: var(--font-mono);
  color: var(--text-3);
}

.tier-text {
  font-weight: 500;
  color: var(--state-ok);
}

.tier-text.paid {
  color: var(--state-warn);
}

.res-select-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.aspect-preview {
  width: 28px;
  height: 28px;
  border-radius: 5px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.aspect-box {
  border: 1.5px solid var(--text-2);
  border-radius: 1.5px;
  transition: width 0.16s ease, height 0.16s ease;
}

.swap-btn {
  width: 28px;
  height: 28px;
  border-radius: 5px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-2);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: color 0.15s ease, border-color 0.15s ease;
}

.swap-btn:hover {
  border-color: var(--border-strong);
  color: var(--text-1);
}

.custom-dims {
  display: flex;
  align-items: center;
  gap: 8px;
}

.x-sep {
  color: var(--text-3);
  font-size: 12px;
}
</style>
