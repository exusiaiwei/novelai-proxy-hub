<script setup lang="ts">
import { computed, h } from 'vue'
import { NInputNumber, NSelect, NSlider, NSwitch } from 'naive-ui'
import type { SelectOption } from 'naive-ui'
import type { ModelInfo } from '../../api/generate'

const model = defineModel<string>('model', { default: 'nai-diffusion-4-5-full' })
const sampler = defineModel<string>('sampler', { default: 'k_euler_ancestral' })
const noiseSchedule = defineModel<'karras' | 'exponential' | 'polyexponential'>('noiseSchedule', {
  default: 'karras',
})
const steps = defineModel<number>('steps', { default: 28 })
const scale = defineModel<number>('scale', { default: 5.5 })
const cfgRescale = defineModel<number>('cfgRescale', { default: 0.0 })
const varietyBoost = defineModel<boolean>('varietyBoost', { default: false })
const straightAlpha = defineModel<boolean>('straightAlpha', { default: false })
const nSamples = defineModel<number>('nSamples', { default: 1 })
const seed = defineModel<number | null>('seed', { default: null })

const props = defineProps<{
  models: ModelInfo[]
  samplers: string[]
  noiseSchedules: string[]
  lastSeed?: number
}>()

const activeModelInfo = computed(() => props.models.find((m) => m.id === model.value))

const modelOptions = computed(() =>
  props.models.map((m) => ({
    label: m.name,
    value: m.id,
    meta: m,
  }))
)

const samplerOptions = computed(() => props.samplers.map((s) => ({ label: s, value: s })))
const noiseOptions = computed(() => props.noiseSchedules.map((n) => ({ label: n, value: n })))

function renderModelLabel(option: SelectOption) {
  const m = option.meta as ModelInfo | undefined
  if (!m) return String(option.label ?? '')
  return h(
    'div',
    { style: 'display:flex;align-items:center;justify-content:space-between;width:100%;gap:8px;' },
    [
      h(
        'span',
        {
          style: m.locked
            ? 'opacity:0.55;display:inline-flex;align-items:center;gap:5px;'
            : 'display:inline-flex;align-items:center;gap:5px;',
        },
        [m.locked ? '🔒 ' : '', m.name]
      ),
      h(
        'span',
        {
          style: m.vip_only
            ? 'font-size:10px;font-weight:700;padding:1px 6px;border-radius:4px;background:linear-gradient(135deg,rgba(167,139,250,0.28),rgba(229,193,101,0.25));color:#c4b5fd;border:1px solid rgba(167,139,250,0.4);'
            : 'font-size:10px;padding:1px 5px;border-radius:4px;background:rgba(148,163,210,0.14);color:#8b95b3;',
        },
        m.badge
      ),
    ]
  )
}

function randomSeed() {
  seed.value = Math.floor(Math.random() * 4294967295)
}
</script>

<template>
  <div class="param-studio">
    <div class="param-block">
      <div class="label-row">
        <span class="section-label">Model</span>
        <span v-if="activeModelInfo?.vip_only" class="vip-tag">
          {{ activeModelInfo.locked ? '🔒 VIP Required' : '✦ VIP Active' }}
        </span>
      </div>
      <NSelect
        v-model:value="model"
        :options="modelOptions"
        :render-label="renderModelLabel"
        size="small"
      />
    </div>

    <div class="two-col">
      <div class="param-block">
        <span class="sub-label">Sampler</span>
        <NSelect v-model:value="sampler" :options="samplerOptions" size="small" />
      </div>
      <div class="param-block">
        <span class="sub-label">Noise Schedule</span>
        <NSelect v-model:value="noiseSchedule" :options="noiseOptions" size="small" />
      </div>
    </div>

    <div class="param-block">
      <div class="label-row">
        <span class="sub-label">Steps</span>
        <span class="val-readout" :class="{ warn: !activeModelInfo?.fixed_steps && steps > 28 }">
          <template v-if="activeModelInfo?.fixed_steps">
            {{ activeModelInfo.fixed_steps }} · Fixed
          </template>
          <template v-else>
            {{ steps }}<span v-if="steps > 28"> · Anlas</span>
          </template>
        </span>
      </div>
      <NSlider
        :value="activeModelInfo?.fixed_steps ?? steps"
        :disabled="!!activeModelInfo?.fixed_steps"
        :min="1"
        :max="50"
        :step="1"
        :marks="{ 28: '' }"
        @update:value="(v: number) => (steps = v)"
      />
    </div>

    <div class="two-col">
      <div class="param-block">
        <div class="label-row">
          <span class="sub-label">Prompt Guidance</span>
          <span class="val-readout">{{ scale.toFixed(1) }}</span>
        </div>
        <NSlider v-model:value="scale" :min="0" :max="10" :step="0.1" />
      </div>
      <div class="param-block">
        <div class="label-row">
          <span class="sub-label">CFG Rescale</span>
          <span class="val-readout">{{ cfgRescale.toFixed(2) }}</span>
        </div>
        <NSlider v-model:value="cfgRescale" :min="0" :max="1" :step="0.05" />
      </div>
    </div>

    <div class="two-col">
      <div class="param-block">
        <div class="label-row">
          <span class="sub-label">Batch Count</span>
          <span class="val-readout" :class="{ warn: nSamples > 1 }">
            {{ nSamples }}<span v-if="nSamples > 1"> · Anlas</span>
          </span>
        </div>
        <div class="batch-pills">
          <button
            v-for="n in [1, 2, 3, 4]"
            :key="n"
            type="button"
            class="batch-btn"
            :class="{ active: nSamples === n }"
            @click="nSamples = n"
          >
            {{ n }}
          </button>
        </div>
      </div>

      <div class="param-block">
        <span class="sub-label">Seed</span>
        <div class="seed-row">
          <NInputNumber
            v-model:value="seed"
            :min="0"
            :max="4294967295"
            placeholder="Random"
            :show-button="false"
            size="small"
            style="flex: 1"
          />
          <button type="button" class="mini-btn" title="Roll random seed" @click="randomSeed">🎲</button>
          <button
            v-if="props.lastSeed"
            type="button"
            class="mini-btn"
            title="Use last generated seed"
            @click="seed = props.lastSeed!"
          >
            ↺
          </button>
          <button
            v-if="seed !== null"
            type="button"
            class="mini-btn"
            title="Unlock seed (Random)"
            @click="seed = null"
          >
            ✕
          </button>
        </div>
      </div>
    </div>

    <div class="toggle-grid">
      <label class="toggle-chip">
        <NSwitch v-model:value="varietyBoost" size="small" />
        <span>Variety+</span>
      </label>
      <label v-if="activeModelInfo?.supports_straight_alpha" class="toggle-chip vip-opt">
        <NSwitch v-model:value="straightAlpha" size="small" />
        <span>Straight Alpha (V5)</span>
      </label>
    </div>
  </div>
</template>

<style scoped>
.param-studio {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.param-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.label-row {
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

.sub-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-2);
}

.val-readout {
  font-size: 11px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--accent-gold);
}

.val-readout.warn {
  color: #f5b942;
}

.vip-tag {
  font-size: 10px;
  font-weight: 700;
  color: var(--accent-vip);
}

.batch-pills {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 4px;
}

.batch-btn {
  height: 28px;
  border-radius: 6px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-2);
  font-size: 12px;
  font-family: var(--n-font-family-mono, monospace);
  cursor: pointer;
  transition: all 0.15s;
}

.batch-btn:hover {
  border-color: var(--accent-gold);
}

.batch-btn.active {
  background: var(--accent-gold-dim);
  border-color: var(--accent-gold);
  color: var(--accent-gold);
  font-weight: 700;
}

.seed-row {
  display: flex;
  align-items: center;
  gap: 4px;
}

.mini-btn {
  width: 26px;
  height: 28px;
  border-radius: 6px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-2);
  font-size: 12px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.mini-btn:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.toggle-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  padding-top: 2px;
}

.toggle-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--text-2);
  cursor: pointer;
}

.toggle-chip.vip-opt {
  color: var(--accent-vip);
}
</style>
