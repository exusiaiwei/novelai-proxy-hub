<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { NButton, useMessage } from 'naive-ui'
import { Lock } from '@lucide/vue'
import { useAuthStore } from '../stores/auth'
import { useGenerationStore, type HistoryItem } from '../stores/generation'
import {
  estimateCost,
  fetchModels,
  fetchNoiseSchedules,
  fetchResolutions,
  fetchSamplers,
  fetchUcPresets,
  parseImage,
  type CharacterPrompt,
  type CharacterReferenceItem,
  type CostEstimate,
  type GenerateParams,
  type I2iInput,
  type ModelInfo,
  type ParsedImageMeta,
  type ResolutionPreset,
  type UCPresetOption,
  type VibeTransferItem,
} from '../api/generate'
import PromptEditor from '../components/generate/PromptEditor.vue'
import CharacterPrompts from '../components/generate/CharacterPrompts.vue'
import ReferenceStudio from '../components/generate/ReferenceStudio.vue'
import ParameterPanel from '../components/generate/ParameterPanel.vue'
import ResolutionPicker from '../components/generate/ResolutionPicker.vue'
import CanvasStage from '../components/generate/CanvasStage.vue'

const auth = useAuthStore()
const gen = useGenerationStore()
const message = useMessage()

const refStudio = ref<InstanceType<typeof ReferenceStudio> | null>(null)

const models = ref<ModelInfo[]>([])
const samplers = ref<string[]>([])
const noiseSchedules = ref<string[]>([])
const ucPresets = ref<UCPresetOption[]>([])
const resolutions = ref<ResolutionPreset[]>([])

const prompt = ref('')
const negativePrompt = ref('')
const model = ref('nai-diffusion-4-5-full')
const sampler = ref('k_euler_ancestral')
const noiseSchedule = ref<'karras' | 'exponential' | 'polyexponential'>('karras')
const steps = ref(28)
const scale = ref(5.5)
const cfgRescale = ref(0.0)
const varietyBoost = ref(false)
const straightAlpha = ref(false)
const width = ref(832)
const height = ref(1216)
const seed = ref<number | null>(null)
const nSamples = ref(1)
const qualityToggle = ref(true)
const ucPreset = ref<'strong' | 'light' | 'furry_focus' | 'human_focus' | 'none'>('light')

const characters = ref<CharacterPrompt[]>([])
const i2i = ref<I2iInput | null>(null)
const vibeTransfers = ref<VibeTransferItem[]>([])
const charRefs = ref<CharacterReferenceItem[]>([])

const estimate = ref<CostEstimate | null>(null)
const windowDragging = ref(false)
const mobileTab = ref<'controls' | 'canvas'>('controls')
let estimateTimer: ReturnType<typeof setTimeout> | null = null

const activeModel = computed(() => models.value.find((m) => m.id === model.value))
const supportsCharacters = computed(() => activeModel.value?.supports_characters ?? true)
const supportsFreeCoords = computed(() => activeModel.value?.supports_free_coords ?? false)
const supportsVibe = computed(() => activeModel.value?.supports_vibe ?? true)
const supportsCharRef = computed(() => activeModel.value?.supports_char_ref ?? true)
const isV5Medium = computed(() => model.value === 'nai-diffusion-5-full-medium')

const isBusy = computed(() => gen.status === 'queued' || gen.status === 'generating')
const isQuotaBlocked = computed(() => !!(estimate.value && !estimate.value.can_afford))

const costSummaryText = computed(() => {
  if (!estimate.value) return 'Opus 免费 · Ctrl+Enter'
  if (estimate.value.requires_vip) return '需 VIP 权限'
  if (estimate.value.cost_anlas > 0) return `预计 ${estimate.value.cost_anlas} Anlas`
  if (estimate.value.is_v5) return '消耗 V5 额度 · Ctrl+Enter'
  return 'Opus 免费 · Ctrl+Enter'
})

async function refreshEstimate() {
  try {
    estimate.value = await estimateCost({
      model: model.value,
      steps: steps.value,
      width: width.value,
      height: height.value,
      n_samples: nSamples.value,
      has_i2i: !!i2i.value,
      i2i_strength: i2i.value?.strength ?? 0.7,
      vibe_count: supportsVibe.value ? vibeTransfers.value.length : 0,
      char_ref_count: supportsCharRef.value ? charRefs.value.length : 0,
    })
  } catch {
    // ignore transient estimate failure
  }
}

watch(
  [
    model,
    steps,
    width,
    height,
    nSamples,
    () => i2i.value?.strength,
    () => !!i2i.value,
    () => vibeTransfers.value.length,
    () => charRefs.value.length,
    () => auth.user?.quota_used_today,
    () => auth.user?.v5_used_today,
    () => auth.user?.anlas_used_month,
  ],
  () => {
    if (estimateTimer) clearTimeout(estimateTimer)
    estimateTimer = setTimeout(refreshEstimate, 180)
  }
)

function onGlobalKeydown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault()
    handleGenerate()
  }
}

onMounted(async () => {
  window.addEventListener('keydown', onGlobalKeydown)
  try {
    const [m, s, ns, uc, r] = await Promise.all([
      fetchModels(),
      fetchSamplers(),
      fetchNoiseSchedules(),
      fetchUcPresets(),
      fetchResolutions(),
    ])
    models.value = m
    samplers.value = s
    noiseSchedules.value = ns
    ucPresets.value = uc
    resolutions.value = r
    await refreshEstimate()
  } catch {
    message.error('加载画室配置失败，请刷新重试')
  }
})

onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
})

async function handleGenerate() {
  if (isBusy.value) return
  if (isQuotaBlocked.value) {
    if (estimate.value?.reason) message.warning(estimate.value.reason)
    return
  }
  if (prompt.value.trim().length === 0) {
    mobileTab.value = 'controls'
    message.info('请先填写画面描述（正向）')
    requestAnimationFrame(() => {
      document.getElementById('pos-prompt')?.focus()
    })
    return
  }

  mobileTab.value = 'canvas'

  const params: GenerateParams = {
    prompt: prompt.value,
    negative_prompt: negativePrompt.value || undefined,
    model: model.value,
    sampler: sampler.value,
    noise_schedule: noiseSchedule.value,
    steps: steps.value,
    scale: scale.value,
    cfg_rescale: cfgRescale.value,
    variety_boost: varietyBoost.value,
    width: width.value,
    height: height.value,
    seed: seed.value,
    n_samples: nSamples.value,
    quality_toggle: qualityToggle.value,
    uc_preset: ucPreset.value,
    straight_alpha: straightAlpha.value,
  }

  if (supportsCharacters.value && characters.value.length > 0) {
    const valid = characters.value
      .filter((c) => c.prompt.trim())
      .map((c) => ({
        prompt: c.prompt,
        uc: c.uc || undefined,
        position: c.position || 'AUTO',
        enabled: c.enabled,
      }))
    if (valid.length > 0) params.character_prompts = valid
  }

  if (i2i.value) params.i2i = { ...i2i.value }
  if (supportsVibe.value && vibeTransfers.value.length > 0) {
    params.vibe_transfers = vibeTransfers.value.map((v) => ({ ...v }))
  }
  if (supportsCharRef.value && charRefs.value.length > 0) {
    params.character_references = charRefs.value.map((c) => ({ ...c }))
  }

  await gen.generate(params, async () => {
    await auth.fetchUser()
    await refreshEstimate()
  })
  await auth.fetchUser()
}

function onImageParsed(meta: ParsedImageMeta) {
  if (meta.prompt) prompt.value = meta.prompt
  if (meta.negative_prompt !== undefined) negativePrompt.value = meta.negative_prompt
  if (meta.steps) steps.value = Math.max(1, Math.min(50, meta.steps))
  if (meta.scale !== undefined) scale.value = meta.scale
  if (meta.cfg_rescale !== undefined) cfgRescale.value = meta.cfg_rescale
  if (meta.noise_schedule && noiseSchedules.value.includes(meta.noise_schedule)) {
    noiseSchedule.value = meta.noise_schedule
  }
  if (meta.variety_boost !== undefined) varietyBoost.value = meta.variety_boost
  if (meta.quality_toggle !== undefined) qualityToggle.value = meta.quality_toggle
  if (meta.uc_preset) ucPreset.value = meta.uc_preset
  if (meta.width) width.value = meta.width
  if (meta.height) height.value = meta.height
  if (meta.seed !== undefined) seed.value = meta.seed
  if (meta.sampler && samplers.value.includes(meta.sampler)) {
    sampler.value = meta.sampler
  }
  if (meta.model) {
    const found = models.value.find((m) => m.id === meta.model)
    if (found && !found.locked) {
      model.value = found.id
    } else if (found && found.locked) {
      message.warning('该图片使用了 NAI V5（需 VIP 权限），已保留当前模型')
    }
  }
  if (meta.characters && meta.characters.length > 0) {
    characters.value = meta.characters.map((c) => ({
      prompt: c.prompt,
      uc: c.uc || '',
      position: c.position || 'AUTO',
      enabled: c.enabled ?? true,
    }))
  }
}

function handleRestoreParams(item: HistoryItem) {
  const p = item.params
  if (!p) return
  prompt.value = p.prompt
  negativePrompt.value = p.negative_prompt || ''
  model.value = p.model
  sampler.value = p.sampler
  noiseSchedule.value = p.noise_schedule
  steps.value = p.steps
  scale.value = p.scale
  cfgRescale.value = p.cfg_rescale
  varietyBoost.value = p.variety_boost
  width.value = p.width
  height.value = p.height
  seed.value = item.seed
  nSamples.value = p.n_samples
  qualityToggle.value = p.quality_toggle
  ucPreset.value = p.uc_preset
  straightAlpha.value = p.straight_alpha
  characters.value = (p.character_prompts || []).map((c) => ({
    prompt: c.prompt,
    uc: c.uc || '',
    position: c.position || 'AUTO',
    enabled: c.enabled ?? true,
  }))
  message.success('已恢复该样张的全部参数')
}

function handleSendToI2i(dataUrl: string) {
  i2i.value = { image_base64: dataUrl, strength: 0.65, noise: 0.0 }
  refStudio.value?.openTab('i2i')
  message.success('已载入至图生图底图')
}

function handleSendToVibe(dataUrl: string) {
  if (!supportsVibe.value) {
    message.warning('当前所选模型不支持风格迁移')
    return
  }
  if (vibeTransfers.value.length >= 4) {
    message.warning('最多添加 4 张风格迁移图')
    return
  }
  vibeTransfers.value = [...vibeTransfers.value, { image_base64: dataUrl, strength: 0.6, info_extracted: 0.7 }]
  refStudio.value?.openTab('vibe')
  message.success('已添加至风格迁移')
}

function handleSendToCharRef(dataUrl: string) {
  if (!supportsCharRef.value) {
    message.warning('角色参考仅支持 V4.5 或 V5 模型')
    return
  }
  if (charRefs.value.length >= 4) {
    message.warning('最多添加 4 张角色参考图')
    return
  }
  charRefs.value = [...charRefs.value, { image_base64: dataUrl, type: 'character&style', strength: 1.0, fidelity: 1.0 }]
  refStudio.value?.openTab('charref')
  message.success('已添加至角色参考')
}

async function onWindowDrop(e: DragEvent) {
  windowDragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (!file || !file.type.startsWith('image/')) return
  try {
    const meta = await parseImage(file)
    onImageParsed(meta)
    message.success('已从拖入的图片中复现参数')
  } catch (err: unknown) {
    const ex = err as { response?: { data?: { detail?: string } } }
    message.error(ex.response?.data?.detail || '未在该图片中检测到 NovelAI 元数据')
  }
}
</script>

<template>
  <div
    class="studio-workspace"
    @dragover.prevent="windowDragging = true"
    @dragleave.self="windowDragging = false"
    @drop.prevent="onWindowDrop"
  >
    <div v-if="windowDragging" class="global-drop-overlay" @dragleave="windowDragging = false">
      <div class="drop-frame">松开鼠标导入 NovelAI PNG 元数据</div>
    </div>

    <!-- Mobile View Switcher (<= 960px) -->
    <div class="mobile-view-bar" role="tablist" aria-label="移动端画室切换">
      <button
        type="button"
        role="tab"
        class="mobile-tab-btn"
        :aria-selected="mobileTab === 'controls'"
        :class="{ active: mobileTab === 'controls' }"
        @click="mobileTab = 'controls'"
      >
        参数设置
      </button>
      <button
        type="button"
        role="tab"
        class="mobile-tab-btn"
        :aria-selected="mobileTab === 'canvas'"
        :class="{ active: mobileTab === 'canvas' }"
        @click="mobileTab = 'canvas'"
      >
        <span>画布预览</span>
        <span v-if="isBusy" class="mobile-dot" aria-hidden="true" />
        <span v-else-if="gen.history.length > 0" class="mobile-count tabular">
          {{ gen.history.length }}
        </span>
      </button>
    </div>

    <!-- Unified Hairline-Divided Left Drafting Rail (Zero Nested Cards) -->
    <aside
      class="drafting-rail"
      :class="{ 'mobile-hidden': mobileTab !== 'controls' }"
      aria-label="作画参数面板"
    >
      <div class="rail-scroll">
        <section class="rail-section">
          <PromptEditor
            v-model:prompt="prompt"
            v-model:negativePrompt="negativePrompt"
            v-model:qualityToggle="qualityToggle"
            v-model:ucPreset="ucPreset"
            :model="model"
            :uc-presets="ucPresets"
            @submit="handleGenerate"
          />
        </section>

        <section v-if="supportsCharacters" class="rail-section">
          <CharacterPrompts
            v-model:characters="characters"
            :free-coords="supportsFreeCoords"
            :disable-negative="isV5Medium"
          />
        </section>

        <section class="rail-section compact">
          <ReferenceStudio
            ref="refStudio"
            v-model:i2i="i2i"
            v-model:vibeTransfers="vibeTransfers"
            v-model:charRefs="charRefs"
            :supports-vibe="supportsVibe"
            :supports-char-ref="supportsCharRef"
            @parsed="onImageParsed"
          />
        </section>

        <section class="rail-section">
          <ParameterPanel
            v-model:model="model"
            v-model:sampler="sampler"
            v-model:noiseSchedule="noiseSchedule"
            v-model:steps="steps"
            v-model:scale="scale"
            v-model:cfgRescale="cfgRescale"
            v-model:varietyBoost="varietyBoost"
            v-model:straightAlpha="straightAlpha"
            v-model:nSamples="nSamples"
            v-model:seed="seed"
            :models="models"
            :samplers="samplers"
            :noise-schedules="noiseSchedules"
            :last-seed="gen.activeItem?.seed"
          />
        </section>

        <section class="rail-section last">
          <ResolutionPicker
            v-model:width="width"
            v-model:height="height"
            :resolutions="resolutions"
          />
        </section>
      </div>

      <!-- Pinned Bottom Action Bar -->
      <div class="rail-footer">
        <div v-if="estimate && !estimate.can_afford && estimate.reason" class="afford-warning">
          {{ estimate.reason }}
        </div>

        <NButton
          type="primary"
          size="large"
          block
          :disabled="isBusy || isQuotaBlocked"
          :loading="isBusy"
          class="generate-cta"
          @click="handleGenerate"
        >
          <span class="cta-inner">
            <span class="cta-main">{{ isBusy ? '正在作画…' : '开始作画' }}</span>
            <span class="cta-meta tabular">
              <Lock v-if="estimate?.requires_vip" :size="12" :stroke-width="1.8" />
              <span>{{ costSummaryText }}</span>
            </span>
          </span>
        </NButton>
      </div>
    </aside>

    <!-- Center Light Table Stage + Right Session Proof Rail -->
    <CanvasStage
      :class="{ 'mobile-hidden': mobileTab !== 'canvas' }"
      :target-width="width"
      :target-height="height"
      :model-name="activeModel?.name"
      @use-seed="(s) => (seed = s)"
      @send-to-i2i="handleSendToI2i"
      @send-to-vibe="handleSendToVibe"
      @send-to-char-ref="handleSendToCharRef"
      @restore-params="handleRestoreParams"
    />
  </div>
</template>

<style scoped>
.studio-workspace {
  flex: 1;
  display: flex;
  position: relative;
  height: 100%;
  min-height: 0;
  overflow: hidden;
}

.global-drop-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: var(--overlay-scrim);
  display: flex;
  align-items: center;
  justify-content: center;
}

.mobile-view-bar {
  display: none;
}

.drop-frame {
  padding: 24px 36px;
  border-radius: 6px;
  border: 1.5px dashed var(--accent-primary);
  background: var(--bg-surface);
  color: var(--text-1);
  font-size: 15px;
  font-weight: 500;
}

.drafting-rail {
  width: 392px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-surface);
  border-right: 1px solid var(--border-subtle);
  height: 100%;
  min-height: 0;
}

.rail-scroll {
  flex: 1;
  overflow-y: auto;
}

.rail-section {
  padding: 10px 16px;
  border-bottom: 1px solid var(--border-subtle);
}

.rail-section.compact {
  padding: 8px 16px;
}

.rail-section.last {
  border-bottom: none;
}

.rail-footer {
  padding: 10px 16px 12px;
  background: var(--bg-surface);
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex-shrink: 0;
}

.afford-warning {
  font-size: 12px;
  color: var(--state-err);
  background: rgba(227, 93, 91, 0.1);
  border: 1px solid rgba(227, 93, 91, 0.3);
  padding: 6px 10px;
  border-radius: 5px;
  line-height: 1.45;
}

.generate-cta {
  height: 42px;
  font-weight: 600;
}

.generate-cta :deep(.n-button__content) {
  width: 100%;
}

.cta-inner {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.cta-main {
  font-size: 14px;
}

.cta-meta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11.5px;
  font-weight: 500;
  opacity: 0.9;
}

@media (max-width: 960px) {
  .studio-workspace {
    flex-direction: column;
    height: 100%;
    min-height: 0;
    overflow: hidden;
  }
  .mobile-view-bar {
    display: grid;
    grid-template-columns: 1fr 1fr;
    background: var(--bg-surface);
    border-bottom: 1px solid var(--border-subtle);
    flex-shrink: 0;
  }
  .mobile-tab-btn {
    height: 36px;
    border: none;
    border-bottom: 2px solid transparent;
    background: transparent;
    color: var(--text-3);
    font-size: 12.5px;
    font-weight: 500;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    cursor: pointer;
    transition: color 0.15s ease, border-color 0.15s ease;
  }
  .mobile-tab-btn.active {
    color: var(--text-1);
    font-weight: 600;
    border-bottom-color: var(--accent-primary);
  }
  .mobile-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--accent-primary);
  }
  .mobile-count {
    font-size: 10.5px;
    font-family: var(--font-mono);
    padding: 0 5px;
    border-radius: 3px;
    background: var(--bg-elevated);
    color: var(--text-2);
  }
  .drafting-rail {
    width: 100%;
    flex: 1;
    min-height: 0;
    border-right: none;
    border-bottom: none;
  }
  .rail-scroll {
    flex: 1;
    overflow-y: auto;
  }
  .mobile-hidden {
    display: none !important;
  }
}
</style>
