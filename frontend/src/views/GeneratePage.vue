<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { NButton, NCard, NSpace, useMessage } from 'naive-ui'
import { useAuthStore } from '../stores/auth'
import { useGenerationStore } from '../stores/generation'
import { fetchModels, fetchSamplers, fetchResolutions, type GenerateParams, type ParsedImageMeta } from '../api/generate'
import ImageDropZone from '../components/generate/ImageDropZone.vue'
import PromptEditor from '../components/generate/PromptEditor.vue'
import ParameterPanel from '../components/generate/ParameterPanel.vue'
import ResolutionPicker from '../components/generate/ResolutionPicker.vue'
import CharacterPrompts from '../components/generate/CharacterPrompts.vue'
import QueueStatus from '../components/generate/QueueStatus.vue'
import ImagePreview from '../components/generate/ImagePreview.vue'

const auth = useAuthStore()
const gen = useGenerationStore()
const message = useMessage()

const models = ref<{ id: string; name: string }[]>([])
const samplers = ref<string[]>([])
const resolutions = ref<{ label: string; width: number; height: number }[]>([])

const prompt = ref('')
const negativePrompt = ref('')
const model = ref('nai-diffusion-4-5-full')
const sampler = ref('k_euler_ancestral')
const steps = ref(28)
const scale = ref(6.0)
const width = ref(832)
const height = ref(1216)
const seed = ref<number | null>(null)
const qualityToggle = ref(true)

interface CharacterPrompt {
  prompt: string
  uc: string
  position: string
}
const characters = ref<CharacterPrompt[]>([])

const isV4Plus = computed(() => model.value.includes('nai-diffusion-4'))
const isBusy = computed(() => gen.status === 'queued' || gen.status === 'generating')
const canGenerate = computed(() => prompt.value.trim().length > 0 && !isBusy.value && auth.quotaRemaining > 0)

onMounted(async () => {
  try {
    const [m, s, r] = await Promise.all([fetchModels(), fetchSamplers(), fetchResolutions()])
    models.value = m
    samplers.value = s
    resolutions.value = r
  } catch {
    message.error('Failed to load configuration')
  }
})

async function handleGenerate() {
  if (!canGenerate.value) return
  const params: GenerateParams = {
    prompt: prompt.value,
    negative_prompt: negativePrompt.value || undefined,
    model: model.value,
    sampler: sampler.value,
    steps: steps.value,
    scale: scale.value,
    width: width.value,
    height: height.value,
    seed: seed.value,
    quality_toggle: qualityToggle.value,
  }
  if (isV4Plus.value && characters.value.length > 0) {
    params.character_prompts = characters.value
      .filter((c) => c.prompt.trim())
      .map((c) => ({ prompt: c.prompt, uc: c.uc || undefined, position: c.position }))
  }
  await gen.generate(params)
  await auth.fetchUser()
}

function onImageParsed(meta: ParsedImageMeta) {
  if (meta.prompt) prompt.value = meta.prompt
  if (meta.negative_prompt) negativePrompt.value = meta.negative_prompt
  if (meta.scale) scale.value = meta.scale
  if (meta.width) width.value = meta.width
  if (meta.height) height.value = meta.height
  if (meta.seed) seed.value = meta.seed
  if (meta.sampler && samplers.value.includes(meta.sampler)) {
    sampler.value = meta.sampler
  }
  if (meta.model) {
    if (models.value.length === 0 || models.value.some((m) => m.id === meta.model)) {
      model.value = meta.model!
    }
  }
  if (meta.characters && meta.characters.length > 0) {
    characters.value = meta.characters.map((c) => ({
      prompt: c.prompt,
      uc: c.uc || '',
      position: c.position || 'AUTO',
    }))
  }
}
</script>

<template>
  <div class="generate-page">
    <div class="left-panel">
      <ImageDropZone @parsed="onImageParsed" />

      <NCard size="small" :bordered="false" class="panel-card">
        <PromptEditor v-model:prompt="prompt" v-model:negativePrompt="negativePrompt" />
      </NCard>

      <NCard v-if="isV4Plus" size="small" :bordered="false" class="panel-card">
        <CharacterPrompts v-model:characters="characters" />
      </NCard>

      <NCard size="small" :bordered="false" class="panel-card">
        <ParameterPanel
          v-model:model="model"
          v-model:sampler="sampler"
          v-model:steps="steps"
          v-model:scale="scale"
          v-model:seed="seed"
          v-model:qualityToggle="qualityToggle"
          :models="models"
          :samplers="samplers"
        />
      </NCard>

      <NCard size="small" :bordered="false" class="panel-card">
        <ResolutionPicker
          v-model:width="width"
          v-model:height="height"
          :resolutions="resolutions"
        />
      </NCard>

      <div class="generate-actions">
        <NButton
          type="primary"
          size="large"
          block
          :disabled="!canGenerate"
          :loading="isBusy"
          @click="handleGenerate"
          class="gen-btn"
        >
          {{ isBusy ? 'Generating...' : 'Generate' }}
        </NButton>
        <div class="quota-bar">
          <div class="quota-fill" :style="{ width: `${(auth.quotaRemaining / (auth.user?.quota_daily as number || 1)) * 100}%` }"></div>
        </div>
        <NSpace justify="center">
          <span class="quota-text">{{ auth.quotaRemaining }} / {{ auth.user?.quota_daily ?? 0 }} remaining today</span>
        </NSpace>
      </div>
    </div>

    <div class="right-panel">
      <QueueStatus />
      <ImagePreview />
    </div>
  </div>
</template>

<style scoped>
.generate-page {
  display: flex;
  gap: 24px;
  min-height: calc(100vh - 80px);
}

.left-panel {
  width: 380px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  overflow-y: auto;
  max-height: calc(100vh - 80px);
  padding-right: 4px;
}

.right-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.panel-card {
  border-radius: 10px !important;
}

.generate-actions {
  margin-top: 4px;
}

.gen-btn {
  font-weight: 600;
  letter-spacing: 0.5px;
}

.quota-bar {
  height: 3px;
  background: #143f45;
  border-radius: 2px;
  margin: 8px 0 6px;
  overflow: hidden;
}

.quota-fill {
  height: 100%;
  background: linear-gradient(90deg, #b89838, #dfca4f);
  border-radius: 2px;
  transition: width 0.3s;
}

.quota-text {
  font-size: 11px;
  color: #5a6e5a;
}

@media (max-width: 768px) {
  .generate-page {
    flex-direction: column;
  }
  .left-panel {
    width: 100%;
    max-height: none;
  }
}
</style>
