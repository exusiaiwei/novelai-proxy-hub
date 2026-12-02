<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { NButton, useMessage } from 'naive-ui'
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
let estimateTimer: ReturnType<typeof setTimeout> | null = null

const activeModel = computed(() => models.value.find((m) => m.id === model.value))
const supportsCharacters = computed(() => activeModel.value?.supports_characters ?? true)
const supportsFreeCoords = computed(() => activeModel.value?.supports_free_coords ?? false)
const supportsVibe = computed(() => activeModel.value?.supports_vibe ?? true)
const supportsCharRef = computed(() => activeModel.value?.supports_char_ref ?? true)

const isBusy = computed(() => gen.status === 'queued' || gen.status === 'generating')
const canGenerate = computed(() => {
  if (prompt.value.trim().length === 0 || isBusy.value) return false
  if (estimate.value && !estimate.value.can_afford) return false
  return true
})

const costBadgeText = computed(() => {
  if (!estimate.value) return 'Opus Free'
  if (estimate.value.requires_vip) return '🔒 VIP Required'
  if (estimate.value.cost_anlas > 0) return `⚡ ${estimate.value.cost_anlas} Anlas`
  if (estimate.value.is_v5) return '✦ V5 Quota'
  return 'Opus Free'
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
    // Default VIP users to V4.5 or keep V4.5 safe for everyone
    await refreshEstimate()
  } catch {
    message.error('Failed to load studio configuration')
  }
})

onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
})

async function handleGenerate() {
  if (!canGenerate.value) {
    if (estimate.value?.reason) message.warning(estimate.value.reason)
    return
  }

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
      message.warning('Parsed image used NAI V5 (VIP required); keeping current model')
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
  message.success('Parameters restored from session item')
}

function handleSendToI2i(dataUrl: string) {
  i2i.value = { image_base64: dataUrl, strength: 0.65, noise: 0.0 }
  refStudio.value?.openTab('i2i')
  message.success('Loaded into Img2Img')
}

function handleSendToVibe(dataUrl: string) {
  if (!supportsVibe.value) {
    message.warning('Vibe Transfer is not supported on the selected model')
    return
  }
  if (vibeTransfers.value.length >= 4) {
    message.warning('Maximum 4 Vibe Transfer images')
    return
  }
  vibeTransfers.value = [...vibeTransfers.value, { image_base64: dataUrl, strength: 0.6, info_extracted: 0.7 }]
  refStudio.value?.openTab('vibe')
  message.success('Added to Vibe Transfer')
}

function handleSendToCharRef(dataUrl: string) {
  if (!supportsCharRef.value) {
    message.warning('Character Reference requires V4.5 or V5')
    return
  }
  if (charRefs.value.length >= 4) {
    message.warning('Maximum 4 Character References')
    return
  }
  charRefs.value = [...charRefs.value, { image_base64: dataUrl, type: 'character&style', strength: 1.0, fidelity: 1.0 }]
  refStudio.value?.openTab('charref')
  message.success('Added to Character Reference')
}

async function onWindowDrop(e: DragEvent) {
  windowDragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (!file || !file.type.startsWith('image/')) return
  try {
    const meta = await parseImage(file)
    onImageParsed(meta)
    message.success('Parameters imported from dropped image')
  } catch (err: unknown) {
    const ex = err as { response?: { data?: { detail?: string } } }
    message.error(ex.response?.data?.detail || 'No NovelAI metadata found in dropped image')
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
    <!-- Global PNG Drop Hint -->
    <div v-if="windowDragging" class="global-drop-overlay" @dragleave="windowDragging = false">
      <div class="drop-frame">Drop NovelAI PNG to import Prompt, Characters & Parameters</div>
    </div>

    <!-- Left Parameter Dock -->
    <aside class="studio-dock">
      <div class="dock-scroll">
        <section class="dock-card">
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

        <section v-if="supportsCharacters" class="dock-card">
          <CharacterPrompts v-model:characters="characters" :free-coords="supportsFreeCoords" />
        </section>

        <section class="dock-card">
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

        <section class="dock-card">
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

        <section class="dock-card">
          <ResolutionPicker
            v-model:width="width"
            v-model:height="height"
            :resolutions="resolutions"
          />
        </section>
      </div>

      <!-- Sticky Generate Footer -->
      <div class="dock-footer">
        <div v-if="estimate && !estimate.can_afford && estimate.reason" class="afford-warning">
          {{ estimate.reason }}
        </div>

        <div class="footer-row">
          <NButton
            type="primary"
            size="large"
            block
            :disabled="!canGenerate"
            :loading="isBusy"
            class="generate-cta"
            @click="handleGenerate"
          >
            <span class="cta-inner">
              <span>{{ isBusy ? 'Generating...' : 'Generate' }}</span>
              <span class="cost-chip" :class="{ vip: estimate?.is_v5, paid: (estimate?.cost_anlas || 0) > 0 }">
                {{ costBadgeText }}
              </span>
            </span>
          </NButton>
        </div>
      </div>
    </aside>

    <!-- Center Darkroom Canvas + Right History Rail -->
    <CanvasStage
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
  background: rgba(11, 13, 20, 0.8);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
}

.drop-frame {
  padding: 28px 42px;
  border-radius: 14px;
  border: 2px dashed var(--accent-gold);
  background: var(--bg-surface);
  color: var(--accent-gold);
  font-size: 16px;
  font-weight: 600;
}

.studio-dock {
  width: 410px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-base);
  border-right: 1px solid var(--border-subtle);
  height: 100%;
  min-height: 0;
}

.dock-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.dock-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  padding: 12px;
}

.dock-footer {
  padding: 10px 12px 12px;
  background: var(--bg-surface);
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.afford-warning {
  font-size: 11.5px;
  color: #fca5a5;
  background: rgba(248, 113, 113, 0.12);
  border: 1px solid rgba(248, 113, 113, 0.28);
  padding: 6px 9px;
  border-radius: 7px;
  line-height: 1.4;
}

.generate-cta {
  height: 44px;
  font-weight: 700;
  letter-spacing: 0.3px;
}

.cta-inner {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.cost-chip {
  font-size: 11px;
  font-weight: 700;
  font-family: var(--n-font-family-mono, monospace);
  padding: 2px 7px;
  border-radius: 999px;
  background: rgba(11, 13, 20, 0.22);
}

.cost-chip.vip {
  background: rgba(88, 28, 135, 0.35);
  color: #f3e8ff;
}

@media (max-width: 960px) {
  .studio-workspace {
    flex-direction: column;
    height: auto;
    overflow: visible;
  }
  .studio-dock {
    width: 100%;
    height: auto;
    border-right: none;
    border-bottom: 1px solid var(--border-subtle);
  }
  .dock-scroll {
    overflow: visible;
  }
}
</style>
