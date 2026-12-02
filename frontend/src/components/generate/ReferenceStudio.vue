<script setup lang="ts">
import { computed, ref } from 'vue'
import { NButton, NSelect, NSlider, useMessage } from 'naive-ui'
import {
  parseImage,
  type CharacterReferenceItem,
  type I2iInput,
  type ParsedImageMeta,
  type VibeTransferItem,
} from '../../api/generate'

const i2i = defineModel<I2iInput | null>('i2i', { default: null })
const vibeTransfers = defineModel<VibeTransferItem[]>('vibeTransfers', { default: () => [] })
const charRefs = defineModel<CharacterReferenceItem[]>('charRefs', { default: () => [] })

const props = defineProps<{
  supportsVibe: boolean
  supportsCharRef: boolean
}>()

const emit = defineEmits<{
  parsed: [meta: ParsedImageMeta]
}>()

const message = useMessage()
const expanded = ref(false)
const activeTab = ref<'import' | 'i2i' | 'vibe' | 'charref'>('import')
const parsing = ref(false)

const importInput = ref<HTMLInputElement>()
const i2iInput = ref<HTMLInputElement>()
const vibeInput = ref<HTMLInputElement>()
const charRefInput = ref<HTMLInputElement>()

const activeSummaryCount = computed(() => {
  return (i2i.value ? 1 : 0) + vibeTransfers.value.length + charRefs.value.length
})

const charRefTypeOptions = [
  { label: 'Character & Style', value: 'character&style' },
  { label: 'Character Only', value: 'character' },
  { label: 'Style Only', value: 'style' },
]

function fileToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ''))
    reader.onerror = () => reject(new Error('Failed to read image'))
    reader.readAsDataURL(file)
  })
}

async function handleImportFile(file: File) {
  if (!file.type.startsWith('image/')) {
    message.error('Please select an image file')
    return
  }
  parsing.value = true
  try {
    const meta = await parseImage(file)
    emit('parsed', meta)
    message.success('Parameters imported from image metadata')
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || 'No NovelAI metadata found in this image')
  } finally {
    parsing.value = false
  }
}

async function onImportSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) await handleImportFile(file)
  input.value = ''
}

async function onI2iSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    const b64 = await fileToDataUrl(file)
    i2i.value = {
      image_base64: b64,
      strength: i2i.value?.strength ?? 0.65,
      noise: i2i.value?.noise ?? 0.0,
    }
    expanded.value = true
    activeTab.value = 'i2i'
  } catch {
    message.error('Failed to load image')
  }
  input.value = ''
}

async function onVibeSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (vibeTransfers.value.length >= 4) {
    message.warning('Maximum 4 vibe images')
    input.value = ''
    return
  }
  try {
    const b64 = await fileToDataUrl(file)
    vibeTransfers.value = [
      ...vibeTransfers.value,
      { image_base64: b64, strength: 0.6, info_extracted: 0.7 },
    ]
    expanded.value = true
    activeTab.value = 'vibe'
  } catch {
    message.error('Failed to load vibe image')
  }
  input.value = ''
}

async function onCharRefSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (charRefs.value.length >= 4) {
    message.warning('Maximum 4 character references')
    input.value = ''
    return
  }
  try {
    const b64 = await fileToDataUrl(file)
    charRefs.value = [
      ...charRefs.value,
      { image_base64: b64, type: 'character&style', strength: 1.0, fidelity: 1.0 },
    ]
    expanded.value = true
    activeTab.value = 'charref'
  } catch {
    message.error('Failed to load reference image')
  }
  input.value = ''
}

function openTab(tab: 'import' | 'i2i' | 'vibe' | 'charref') {
  if (activeTab.value === tab && expanded.value) {
    expanded.value = false
  } else {
    activeTab.value = tab
    expanded.value = true
  }
}

defineExpose({
  openTab(tab: 'import' | 'i2i' | 'vibe' | 'charref') {
    activeTab.value = tab
    expanded.value = true
  },
})
</script>

<template>
  <div class="ref-studio">
    <div class="ref-header">
      <div class="ref-tabs">
        <button
          type="button"
          class="ref-tab"
          :class="{ active: expanded && activeTab === 'import' }"
          @click="openTab('import')"
        >
          Import PNG
        </button>
        <button
          type="button"
          class="ref-tab"
          :class="{ active: expanded && activeTab === 'i2i', hasData: !!i2i }"
          @click="openTab('i2i')"
        >
          Img2Img<span v-if="i2i" class="dot">1</span>
        </button>
        <button
          type="button"
          class="ref-tab"
          :class="{ active: expanded && activeTab === 'vibe', hasData: vibeTransfers.length > 0 }"
          @click="openTab('vibe')"
        >
          Vibe<span v-if="vibeTransfers.length" class="dot">{{ vibeTransfers.length }}</span>
        </button>
        <button
          type="button"
          class="ref-tab"
          :class="{ active: expanded && activeTab === 'charref', hasData: charRefs.length > 0 }"
          @click="openTab('charref')"
        >
          Char Ref<span v-if="charRefs.length" class="dot">{{ charRefs.length }}</span>
        </button>
      </div>
      <span v-if="activeSummaryCount > 0 && !expanded" class="active-badge">
        {{ activeSummaryCount }} active
      </span>
    </div>

    <div v-if="expanded" class="ref-body">
      <!-- Import PNG metadata -->
      <div v-if="activeTab === 'import'" class="tab-pane">
        <input ref="importInput" type="file" accept="image/*" style="display: none" @change="onImportSelect" />
        <div
          class="drop-box"
          @click="importInput?.click()"
          @dragover.prevent
          @drop.prevent="(e) => e.dataTransfer?.files?.[0] && handleImportFile(e.dataTransfer.files[0])"
        >
          <span v-if="parsing">Parsing metadata...</span>
          <span v-else>Drop any NAI PNG here or click to load Prompt, Seed, Characters & Settings</span>
        </div>
      </div>

      <!-- Img2Img -->
      <div v-if="activeTab === 'i2i'" class="tab-pane">
        <input ref="i2iInput" type="file" accept="image/*" style="display: none" @change="onI2iSelect" />
        <div v-if="!i2i" class="drop-box" @click="i2iInput?.click()">
          Click to upload base image for Img2Img (uses Anlas)
        </div>
        <div v-else class="media-card">
          <div class="media-row">
            <img :src="i2i.image_base64" class="thumb" alt="Img2Img source" />
            <div class="media-controls">
              <div class="ctrl-line">
                <span>Strength</span>
                <span class="mono">{{ i2i.strength.toFixed(2) }}</span>
              </div>
              <NSlider v-model:value="i2i.strength" :min="0.01" :max="0.99" :step="0.01" />
              <div class="ctrl-line">
                <span>Noise</span>
                <span class="mono">{{ i2i.noise.toFixed(2) }}</span>
              </div>
              <NSlider v-model:value="i2i.noise" :min="0" :max="0.99" :step="0.01" />
            </div>
          </div>
          <div class="media-actions">
            <NButton size="tiny" quaternary @click="i2iInput?.click()">Replace</NButton>
            <NButton size="tiny" quaternary type="error" @click="i2i = null">Remove</NButton>
          </div>
        </div>
      </div>

      <!-- Vibe Transfer -->
      <div v-if="activeTab === 'vibe'" class="tab-pane">
        <input ref="vibeInput" type="file" accept="image/*" style="display: none" @change="onVibeSelect" />
        <div v-if="!props.supportsVibe" class="unsupported-note">
          Vibe Transfer is currently available for V3, V4, and V4.5 models (not supported on V5).
        </div>
        <template v-else>
          <div v-for="(vb, idx) in vibeTransfers" :key="idx" class="media-card">
            <div class="media-row">
              <img :src="vb.image_base64" class="thumb" alt="Vibe reference" />
              <div class="media-controls">
                <div class="ctrl-line">
                  <span>Strength</span>
                  <span class="mono">{{ vb.strength.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="vb.strength" :min="0.01" :max="1" :step="0.01" />
                <div class="ctrl-line">
                  <span>Info Extracted</span>
                  <span class="mono">{{ vb.info_extracted.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="vb.info_extracted" :min="0.01" :max="1" :step="0.01" />
              </div>
            </div>
            <div class="media-actions">
              <NButton size="tiny" quaternary type="error" @click="vibeTransfers = vibeTransfers.filter((_, i) => i !== idx)">
                Remove
              </NButton>
            </div>
          </div>
          <div v-if="vibeTransfers.length < 4" class="drop-box compact" @click="vibeInput?.click()">
            + Add Vibe Image ({{ vibeTransfers.length }}/4 · 2 Anlas encode)
          </div>
        </template>
      </div>

      <!-- Character Reference -->
      <div v-if="activeTab === 'charref'" class="tab-pane">
        <input ref="charRefInput" type="file" accept="image/*" style="display: none" @change="onCharRefSelect" />
        <div v-if="!props.supportsCharRef" class="unsupported-note">
          Character Reference requires NAI Diffusion V4.5 or V5.
        </div>
        <template v-else>
          <div v-for="(cr, idx) in charRefs" :key="idx" class="media-card">
            <div class="media-row">
              <img :src="cr.image_base64" class="thumb" alt="Character reference" />
              <div class="media-controls">
                <NSelect v-model:value="cr.type" :options="charRefTypeOptions" size="tiny" style="margin-bottom: 5px" />
                <div class="ctrl-line">
                  <span>Fidelity</span>
                  <span class="mono">{{ cr.fidelity.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="cr.fidelity" :min="0" :max="1" :step="0.05" />
                <div class="ctrl-line">
                  <span>Strength</span>
                  <span class="mono">{{ cr.strength.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="cr.strength" :min="0" :max="1" :step="0.05" />
              </div>
            </div>
            <div class="media-actions">
              <NButton size="tiny" quaternary type="error" @click="charRefs = charRefs.filter((_, i) => i !== idx)">
                Remove
              </NButton>
            </div>
          </div>
          <div v-if="charRefs.length < 4" class="drop-box compact" @click="charRefInput?.click()">
            + Add Character Reference ({{ charRefs.length }}/4 · +5 Anlas each)
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ref-studio {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ref-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.ref-tabs {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 4px;
  width: 100%;
}

.ref-tab {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  color: var(--text-3);
  font-size: 11px;
  font-weight: 500;
  padding: 5px 4px;
  border-radius: 6px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  transition: all 0.15s;
}

.ref-tab:hover {
  color: var(--text-1);
  border-color: var(--border-strong);
}

.ref-tab.active {
  background: var(--accent-gold-dim);
  border-color: rgba(229, 193, 101, 0.45);
  color: var(--accent-gold);
}

.ref-tab.hasData:not(.active) {
  border-color: rgba(167, 139, 250, 0.45);
  color: var(--accent-vip);
}

.dot {
  font-size: 9px;
  font-weight: 700;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--accent-vip);
  color: #0b0d14;
}

.active-badge {
  font-size: 10px;
  color: var(--accent-vip);
  white-space: nowrap;
}

.ref-body {
  padding-top: 2px;
}

.tab-pane {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.drop-box {
  border: 1px dashed var(--border-strong);
  border-radius: 8px;
  padding: 12px 10px;
  text-align: center;
  font-size: 11.5px;
  color: var(--text-3);
  background: var(--bg-input);
  cursor: pointer;
  transition: all 0.15s;
}

.drop-box.compact {
  padding: 8px 10px;
}

.drop-box:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
  background: var(--accent-gold-dim);
}

.unsupported-note {
  font-size: 11.5px;
  color: var(--text-3);
  padding: 8px 10px;
  border-radius: 7px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
}

.media-card {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  padding: 8px;
}

.media-row {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.thumb {
  width: 66px;
  height: 66px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid var(--border-subtle);
  flex-shrink: 0;
}

.media-controls {
  flex: 1;
  min-width: 0;
}

.ctrl-line {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-2);
  margin-bottom: 2px;
}

.mono {
  font-family: var(--n-font-family-mono, monospace);
  color: var(--accent-gold);
}

.media-actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  margin-top: 4px;
}
</style>
