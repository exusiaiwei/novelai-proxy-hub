<script setup lang="ts">
import { computed, h } from 'vue'
import { NInputNumber, NSelect, NSlider, NSwitch } from 'naive-ui'
import type { SelectOption } from 'naive-ui'
import { Dices, Lock, RotateCcw, X } from '@lucide/vue'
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
const isV5Medium = computed(() => model.value === 'nai-diffusion-5-full-medium')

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
        [
          m.locked ? h(Lock, { size: 12, strokeWidth: 1.7 }) : null,
          m.name,
        ]
      ),
      h(
        'span',
        {
          style: m.vip_only
            ? 'font-size:10px;font-weight:600;padding:1px 5px;border-radius:3px;border:1px solid var(--accent-primary-text);color:var(--accent-primary-text);line-height:1.3;'
            : 'font-size:10px;padding:1px 5px;border-radius:3px;color:var(--text-3);background:var(--bg-elevated);line-height:1.3;',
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
        <span class="section-label">模型与采样</span>
        <span v-if="activeModelInfo?.vip_only" class="vip-status" :class="{ locked: activeModelInfo.locked }">
          <Lock v-if="activeModelInfo.locked" :size="11" :stroke-width="1.8" />
          <span>{{ activeModelInfo.locked ? '需 VIP 权限' : 'VIP · V5 已解锁' }}</span>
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
        <span class="sub-label">采样器</span>
        <NSelect
          :value="isV5Medium ? 'k_euler_ancestral' : sampler"
          :disabled="isV5Medium"
          :options="samplerOptions"
          size="small"
          @update:value="(v) => (sampler = v)"
        />
      </div>
      <div class="param-block">
        <span class="sub-label">噪声调度</span>
        <NSelect v-model:value="noiseSchedule" :options="noiseOptions" size="small" />
      </div>
    </div>

    <div class="param-block">
      <div class="label-row">
        <span class="sub-label">迭代步数</span>
        <span class="val-readout tabular" :class="{ warn: !activeModelInfo?.fixed_steps && steps > 28 }">
          <template v-if="activeModelInfo?.fixed_steps">
            {{ activeModelInfo.fixed_steps }}（Medium 固定）
          </template>
          <template v-else>
            {{ steps }}<span v-if="steps > 28"> · 超过 28 步消耗 Anlas</span>
          </template>
        </span>
      </div>
      <NSlider
        :value="activeModelInfo?.fixed_steps ?? steps"
        :disabled="!!activeModelInfo?.fixed_steps"
        :min="1"
        :max="50"
        :step="1"
        @update:value="(v: number) => (steps = v)"
      />
    </div>

    <div class="two-col">
      <div class="param-block">
        <div class="label-row">
          <span class="sub-label">提示词引导</span>
          <span class="val-readout tabular">{{ scale.toFixed(1) }}</span>
        </div>
        <NSlider v-model:value="scale" :min="0" :max="10" :step="0.1" />
      </div>
      <div class="param-block">
        <div class="label-row">
          <span class="sub-label">CFG 重缩放</span>
          <span class="val-readout tabular">{{ isV5Medium ? '0.00' : cfgRescale.toFixed(2) }}</span>
        </div>
        <NSlider
          :value="isV5Medium ? 0 : cfgRescale"
          :disabled="isV5Medium"
          :min="0"
          :max="1"
          :step="0.05"
          @update:value="(v: number) => (cfgRescale = v)"
        />
      </div>
    </div>

    <div class="two-col">
      <div class="param-block">
        <div class="label-row">
          <span class="sub-label">单批张数</span>
          <span class="val-readout tabular" :class="{ warn: nSamples > 1 }">
            {{ nSamples }}<span v-if="nSamples > 1"> · Anlas</span>
          </span>
        </div>
        <div class="batch-pills">
          <button
            v-for="n in [1, 2, 3, 4]"
            :key="n"
            type="button"
            class="batch-btn tabular"
            :class="{ active: nSamples === n }"
            @click="nSamples = n"
          >
            {{ n }}
          </button>
        </div>
      </div>

      <div class="param-block">
        <span class="sub-label">随机种子 Seed</span>
        <div class="seed-row">
          <NInputNumber
            v-model:value="seed"
            :min="0"
            :max="4294967295"
            placeholder="随机"
            :show-button="false"
            size="small"
            style="flex: 1"
          />
          <button type="button" class="mini-btn" title="随机生成种子" aria-label="随机种子" @click="randomSeed">
            <Dices :size="13" :stroke-width="1.6" />
          </button>
          <button
            v-if="props.lastSeed"
            type="button"
            class="mini-btn"
            title="复用上一张种子"
            aria-label="复用上一张种子"
            @click="seed = props.lastSeed!"
          >
            <RotateCcw :size="13" :stroke-width="1.6" />
          </button>
          <button
            v-if="seed !== null"
            type="button"
            class="mini-btn"
            title="解除种子锁定"
            aria-label="解除种子锁定"
            @click="seed = null"
          >
            <X :size="13" :stroke-width="1.6" />
          </button>
        </div>
      </div>
    </div>

    <div class="toggle-grid">
      <label class="toggle-chip">
        <NSwitch v-model:value="varietyBoost" size="small" />
        <span>多样性增强（Variety+）</span>
      </label>
      <label v-if="activeModelInfo?.supports_straight_alpha" class="toggle-chip">
        <NSwitch v-model:value="straightAlpha" size="small" />
        <span>透明通道（V5）</span>
      </label>
    </div>
  </div>
</template>

<style scoped>
.param-studio {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.param-block {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.label-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.section-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-1);
}

.sub-label {
  font-size: 12px;
  color: var(--text-2);
}

.val-readout {
  font-size: 11.5px;
  font-family: var(--font-mono);
  color: var(--text-1);
}

.val-readout.warn {
  color: var(--state-warn);
}

.vip-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 600;
  color: var(--accent-primary-text);
}

.vip-status.locked {
  color: var(--state-warn);
}

.batch-pills {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 4px;
}

.batch-btn {
  height: 28px;
  border-radius: 5px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-2);
  font-size: 12px;
  font-family: var(--font-mono);
  cursor: pointer;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.batch-btn:hover {
  border-color: var(--border-strong);
  color: var(--text-1);
}

.batch-btn.active {
  background: var(--accent-primary-tint);
  border-color: var(--accent-primary);
  color: var(--text-1);
  font-weight: 600;
}

.seed-row {
  display: flex;
  align-items: center;
  gap: 4px;
}

.mini-btn {
  width: 26px;
  height: 28px;
  border-radius: 5px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-2);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: color 0.15s ease, border-color 0.15s ease;
}

.mini-btn:hover {
  border-color: var(--border-strong);
  color: var(--text-1);
}

.toggle-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  padding-top: 0;
}

.toggle-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  color: var(--text-2);
  cursor: pointer;
}
</style>
