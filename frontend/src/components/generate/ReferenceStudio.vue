<script setup lang="ts">
import { ref } from 'vue'
import { NButton, NSelect, NSlider, useMessage } from 'naive-ui'
import { ImagePlus, Layers, Upload, UserSquare2 } from '@lucide/vue'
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

const charRefTypeOptions = [
  { label: '角色与画风', value: 'character&style' },
  { label: '仅保留角色', value: 'character' },
  { label: '仅参考画风', value: 'style' },
]

function fileToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ''))
    reader.onerror = () => reject(new Error('读取图片失败'))
    reader.readAsDataURL(file)
  })
}

async function handleImportFile(file: File) {
  if (!file.type.startsWith('image/')) {
    message.error('请选择图片文件')
    return
  }
  parsing.value = true
  try {
    const meta = await parseImage(file)
    emit('parsed', meta)
    message.success('已从图片元数据导入参数')
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || '未在该图片中检测到 NovelAI 元数据')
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
    message.error('载入图生图底图失败')
  }
  input.value = ''
}

async function onVibeSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (vibeTransfers.value.length >= 4) {
    message.warning('最多添加 4 张风格迁移图')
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
    message.error('载入风格参考图失败')
  }
  input.value = ''
}

async function onCharRefSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (charRefs.value.length >= 4) {
    message.warning('最多添加 4 张角色参考图')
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
    message.error('载入角色参考图失败')
  }
  input.value = ''
}

function toggleTab(tab: 'import' | 'i2i' | 'vibe' | 'charref') {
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
    <div class="ref-tabs">
      <button
        type="button"
        class="ref-tab"
        :class="{ active: expanded && activeTab === 'import' }"
        @click="toggleTab('import')"
      >
        <Upload :size="12" :stroke-width="1.6" />
        <span>导入 PNG</span>
      </button>
      <button
        type="button"
        class="ref-tab"
        :class="{ active: expanded && activeTab === 'i2i', hasData: !!i2i }"
        @click="toggleTab('i2i')"
      >
        <ImagePlus :size="12" :stroke-width="1.6" />
        <span>图生图</span>
        <span v-if="i2i" class="dot tabular">1</span>
      </button>
      <button
        type="button"
        class="ref-tab"
        :class="{ active: expanded && activeTab === 'vibe', hasData: vibeTransfers.length > 0 }"
        @click="toggleTab('vibe')"
      >
        <Layers :size="12" :stroke-width="1.6" />
        <span>风格迁移</span>
        <span v-if="vibeTransfers.length" class="dot tabular">{{ vibeTransfers.length }}</span>
      </button>
      <button
        type="button"
        class="ref-tab"
        :class="{ active: expanded && activeTab === 'charref', hasData: charRefs.length > 0 }"
        @click="toggleTab('charref')"
      >
        <UserSquare2 :size="12" :stroke-width="1.6" />
        <span>角色参考</span>
        <span v-if="charRefs.length" class="dot tabular">{{ charRefs.length }}</span>
      </button>
    </div>

    <div v-if="expanded" class="ref-body">
      <div v-if="activeTab === 'import'" class="tab-pane">
        <input ref="importInput" type="file" accept="image/*" style="display: none" @change="onImportSelect" />
        <div
          class="drop-box"
          @click="importInput?.click()"
          @dragover.prevent
          @drop.prevent="(e) => e.dataTransfer?.files?.[0] && handleImportFile(e.dataTransfer.files[0])"
        >
          <span v-if="parsing">正在解析图片元数据…</span>
          <span v-else>拖入或点击选择 NovelAI PNG，自动复现提示词、多角色与全部采样参数</span>
        </div>
      </div>

      <div v-if="activeTab === 'i2i'" class="tab-pane">
        <input ref="i2iInput" type="file" accept="image/*" style="display: none" @change="onI2iSelect" />
        <div v-if="!i2i" class="drop-box" @click="i2iInput?.click()">
          点击上传图生图底图（Img2Img 将按比例消耗 Anlas）
        </div>
        <div v-else class="media-card">
          <div class="media-row">
            <img :src="i2i.image_base64" class="thumb" alt="图生图底图" />
            <div class="media-controls">
              <div class="ctrl-line tabular">
                <span>重绘强度</span>
                <span class="val">{{ i2i.strength.toFixed(2) }}</span>
              </div>
              <NSlider v-model:value="i2i.strength" :min="0.01" :max="0.99" :step="0.01" />
              <div class="ctrl-line tabular">
                <span>附加噪声</span>
                <span class="val">{{ i2i.noise.toFixed(2) }}</span>
              </div>
              <NSlider v-model:value="i2i.noise" :min="0" :max="0.99" :step="0.01" />
            </div>
          </div>
          <div class="media-actions">
            <NButton size="tiny" quaternary @click="i2iInput?.click()">更换底图</NButton>
            <NButton size="tiny" quaternary type="error" @click="i2i = null">移除</NButton>
          </div>
        </div>
      </div>

      <div v-if="activeTab === 'vibe'" class="tab-pane">
        <input ref="vibeInput" type="file" accept="image/*" style="display: none" @change="onVibeSelect" />
        <div v-if="!props.supportsVibe" class="unsupported-note">
          风格迁移（Vibe Transfer）当前仅支持 V3 / V4 / V4.5 模型，V5 暂不支持。
        </div>
        <template v-else>
          <div v-for="(vb, idx) in vibeTransfers" :key="idx" class="media-card">
            <div class="media-row">
              <img :src="vb.image_base64" class="thumb" alt="风格参考图" />
              <div class="media-controls">
                <div class="ctrl-line tabular">
                  <span>参考强度</span>
                  <span class="val">{{ vb.strength.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="vb.strength" :min="0.01" :max="1" :step="0.01" />
                <div class="ctrl-line tabular">
                  <span>信息提取度</span>
                  <span class="val">{{ vb.info_extracted.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="vb.info_extracted" :min="0.01" :max="1" :step="0.01" />
              </div>
            </div>
            <div class="media-actions">
              <NButton size="tiny" quaternary type="error" @click="vibeTransfers = vibeTransfers.filter((_, i) => i !== idx)">
                移除
              </NButton>
            </div>
          </div>
          <div v-if="vibeTransfers.length < 4" class="drop-box compact" @click="vibeInput?.click()">
            + 添加风格参考图（{{ vibeTransfers.length }}/4 · 编码每张约 2 Anlas）
          </div>
        </template>
      </div>

      <div v-if="activeTab === 'charref'" class="tab-pane">
        <input ref="charRefInput" type="file" accept="image/*" style="display: none" @change="onCharRefSelect" />
        <div v-if="!props.supportsCharRef" class="unsupported-note">
          角色参考（Character Reference）仅支持 V4.5 与 V5 模型。
        </div>
        <template v-else>
          <div v-for="(cr, idx) in charRefs" :key="idx" class="media-card">
            <div class="media-row">
              <img :src="cr.image_base64" class="thumb" alt="角色参考图" />
              <div class="media-controls">
                <NSelect v-model:value="cr.type" :options="charRefTypeOptions" size="tiny" style="margin-bottom: 5px" />
                <div class="ctrl-line tabular">
                  <span>保真度</span>
                  <span class="val">{{ cr.fidelity.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="cr.fidelity" :min="0" :max="1" :step="0.05" />
                <div class="ctrl-line tabular">
                  <span>参考强度</span>
                  <span class="val">{{ cr.strength.toFixed(2) }}</span>
                </div>
                <NSlider v-model:value="cr.strength" :min="0" :max="1" :step="0.05" />
              </div>
            </div>
            <div class="media-actions">
              <NButton size="tiny" quaternary type="error" @click="charRefs = charRefs.filter((_, i) => i !== idx)">
                移除
              </NButton>
            </div>
          </div>
          <div v-if="charRefs.length < 4" class="drop-box compact" @click="charRefInput?.click()">
            + 添加角色参考图（{{ charRefs.length }}/4 · 每张 +5 Anlas）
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
  gap: 9px;
}

.ref-tabs {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 5px;
}

.ref-tab {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 11.5px;
  padding: 6px 4px;
  border-radius: 5px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.ref-tab:hover {
  color: var(--text-1);
  border-color: var(--border-strong);
}

.ref-tab.active {
  background: var(--accent-primary-tint);
  border-color: var(--accent-primary);
  color: var(--text-1);
  font-weight: 500;
}

.ref-tab.hasData:not(.active) {
  border-color: var(--accent-secondary);
  color: var(--text-1);
}

.dot {
  font-size: 10px;
  font-weight: 700;
  font-family: var(--font-mono);
  padding: 0 4px;
  border-radius: 3px;
  background: var(--accent-secondary);
  color: #ffffff;
}

.tab-pane {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.drop-box {
  border: 1px dashed var(--border-strong);
  border-radius: 5px;
  padding: 12px 10px;
  text-align: center;
  font-size: 12px;
  color: var(--text-3);
  background: var(--bg-input);
  cursor: pointer;
  line-height: 1.5;
  transition: border-color 0.15s ease, color 0.15s ease;
}

.drop-box.compact {
  padding: 8px 10px;
}

.drop-box:hover {
  border-color: var(--accent-primary);
  color: var(--text-1);
}

.unsupported-note {
  font-size: 12px;
  color: var(--text-3);
  padding: 8px 10px;
  border-radius: 5px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
}

.media-card {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 5px;
  padding: 8px;
}

.media-row {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.thumb {
  width: 64px;
  height: 64px;
  object-fit: cover;
  border-radius: 4px;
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
  font-size: 11.5px;
  color: var(--text-2);
  margin-bottom: 2px;
}

.val {
  font-family: var(--font-mono);
  color: var(--text-1);
}

.media-actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  margin-top: 4px;
}
</style>
