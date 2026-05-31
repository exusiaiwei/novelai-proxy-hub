<script setup lang="ts">
import { NSelect, NInputNumber, NSpace } from 'naive-ui'
import { ref, computed, watch } from 'vue'

const width = defineModel<number>('width', { default: 832 })
const height = defineModel<number>('height', { default: 1216 })

const props = defineProps<{
  resolutions: { label: string; width: number; height: number }[]
}>()

const presetValue = ref('832x1216')

const presetOptions = computed(() => [
  ...props.resolutions.map((r) => ({
    label: r.label,
    value: `${r.width}x${r.height}`,
  })),
  { label: 'Custom', value: 'custom' },
])

const isCustom = computed(() => presetValue.value === 'custom')

watch(presetValue, (val) => {
  if (val === 'custom') return
  const [w, h] = val.split('x').map(Number)
  width.value = w
  height.value = h
})

function snapTo64(n: number): number {
  return Math.round(n / 64) * 64
}

function onCustomWidth(val: number | null) {
  if (val) width.value = snapTo64(val)
}

function onCustomHeight(val: number | null) {
  if (val) height.value = snapTo64(val)
}
</script>

<template>
  <div class="resolution-picker">
    <label class="label">Resolution <span class="value-badge">{{ width }}x{{ height }}</span></label>
    <NSelect v-model:value="presetValue" :options="presetOptions" size="small" />
    <NSpace v-if="isCustom" style="margin-top: 6px" :size="8">
      <NInputNumber
        :value="width"
        @update:value="onCustomWidth"
        :min="512" :max="1536" :step="64"
        size="small" style="width: 100px"
      >
        <template #prefix>W</template>
      </NInputNumber>
      <NInputNumber
        :value="height"
        @update:value="onCustomHeight"
        :min="512" :max="1536" :step="64"
        size="small" style="width: 100px"
      >
        <template #prefix>H</template>
      </NInputNumber>
    </NSpace>
  </div>
</template>

<style scoped>
.label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 4px;
  color: #b89838;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.value-badge {
  color: #dfca4f;
  font-weight: 400;
}
</style>
