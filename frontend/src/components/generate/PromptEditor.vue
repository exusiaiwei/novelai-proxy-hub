<script setup lang="ts">
import { computed, ref } from 'vue'
import { NSelect, NSwitch } from 'naive-ui'
import { suggestTags, type TagSuggestion, type UCPresetOption } from '../../api/generate'

const prompt = defineModel<string>('prompt', { default: '' })
const negativePrompt = defineModel<string>('negativePrompt', { default: '' })
const qualityToggle = defineModel<boolean>('qualityToggle', { default: true })
const ucPreset = defineModel<'strong' | 'light' | 'furry_focus' | 'human_focus' | 'none'>('ucPreset', {
  default: 'light',
})

const props = defineProps<{
  model: string
  ucPresets: UCPresetOption[]
}>()

const emit = defineEmits<{
  submit: []
}>()

const promptEl = ref<HTMLTextAreaElement | null>(null)
const negEl = ref<HTMLTextAreaElement | null>(null)
const activeField = ref<'prompt' | 'negative'>('prompt')

const tagLang = ref<'en' | 'jp'>('en')
const suggestions = ref<TagSuggestion[]>([])
const selectedIndex = ref(0)
const showSuggestions = ref(false)
let debounceTimer: ReturnType<typeof setTimeout> | null = null

const isV5Medium = computed(() => props.model === 'nai-diffusion-5-full-medium')

const UC_LABELS: Record<string, string> = {
  strong: '强力',
  light: '轻度',
  human_focus: '人物优先',
  furry_focus: '兽人优先',
  none: '无预设',
}

const ucPresetOptions = computed(() =>
  props.ucPresets.map((p) => ({ label: UC_LABELS[p.id] || p.label, value: p.id }))
)

function getCurrentToken(text: string, cursor: number): { start: number; end: number; token: string } {
  const before = text.slice(0, cursor)
  const lastSep = Math.max(before.lastIndexOf(','), before.lastIndexOf('\n'))
  const start = lastSep + 1
  const raw = text.slice(start, cursor)
  const leadingSpaces = raw.length - raw.trimStart().length
  const tokenStart = start + leadingSpaces
  const token = raw.trim().replace(/^[\{\[\(]+|[\}\]\)]+$/g, '')
  return { start: tokenStart, end: cursor, token }
}

function handleInput(field: 'prompt' | 'negative', e: Event) {
  activeField.value = field
  const target = e.target as HTMLTextAreaElement
  const val = target.value
  const cursor = target.selectionStart ?? val.length

  if (field === 'prompt') prompt.value = val
  else negativePrompt.value = val

  const { token } = getCurrentToken(val, cursor)
  if (debounceTimer) clearTimeout(debounceTimer)

  if (token.length < 2) {
    suggestions.value = []
    showSuggestions.value = false
    return
  }

  debounceTimer = setTimeout(async () => {
    try {
      const list = await suggestTags(token, props.model, tagLang.value)
      suggestions.value = list.slice(0, 8)
      selectedIndex.value = 0
      showSuggestions.value = suggestions.value.length > 0
    } catch {
      showSuggestions.value = false
    }
  }, 180)
}

function applySuggestion(item: TagSuggestion) {
  const isPos = activeField.value === 'prompt'
  const el = isPos ? promptEl.value : negEl.value
  const text = isPos ? prompt.value : negativePrompt.value
  const cursor = el?.selectionStart ?? text.length
  const { start, end } = getCurrentToken(text, cursor)

  const prefix = text.slice(0, start)
  const suffix = text.slice(end)
  const insert = item.tag + (suffix.trimStart().startsWith(',') ? '' : ', ')
  const next = prefix + insert + suffix

  if (isPos) prompt.value = next
  else negativePrompt.value = next

  showSuggestions.value = false
  suggestions.value = []

  requestAnimationFrame(() => {
    if (!el) return
    const nextPos = start + insert.length
    el.focus()
    el.setSelectionRange(nextPos, nextPos)
  })
}

function adjustWeight(direction: 1 | -1, field?: 'prompt' | 'negative') {
  const targetField = field || activeField.value
  const isPos = targetField === 'prompt'
  const el = isPos ? promptEl.value : negEl.value
  if (!el) return

  const text = isPos ? prompt.value : negativePrompt.value
  let selStart = el.selectionStart
  let selEnd = el.selectionEnd

  if (selStart === selEnd) {
    const prevComma = text.lastIndexOf(',', selStart - 1)
    const nextComma = text.indexOf(',', selStart)
    selStart = prevComma === -1 ? 0 : prevComma + 1
    selEnd = nextComma === -1 ? text.length : nextComma
    while (selStart < selEnd && /\s/.test(text[selStart])) selStart++
    while (selEnd > selStart && /\s/.test(text[selEnd - 1])) selEnd--
  }

  if (selStart >= selEnd) return
  const segment = text.slice(selStart, selEnd)
  let updated = segment

  if (direction === 1) {
    if (segment.startsWith('[') && segment.endsWith(']')) {
      updated = segment.slice(1, -1)
    } else {
      updated = `{${segment}}`
    }
  } else {
    if (segment.startsWith('{') && segment.endsWith('}')) {
      updated = segment.slice(1, -1)
    } else {
      updated = `[${segment}]`
    }
  }

  const next = text.slice(0, selStart) + updated + text.slice(selEnd)
  if (isPos) prompt.value = next
  else negativePrompt.value = next

  requestAnimationFrame(() => {
    el.focus()
    el.setSelectionRange(selStart, selStart + updated.length)
  })
}

function handleKeydown(field: 'prompt' | 'negative', e: KeyboardEvent) {
  activeField.value = field

  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault()
    showSuggestions.value = false
    emit('submit')
    return
  }

  if ((e.ctrlKey || e.metaKey) && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) {
    e.preventDefault()
    adjustWeight(e.key === 'ArrowUp' ? 1 : -1, field)
    return
  }

  if (!showSuggestions.value || suggestions.value.length === 0) return

  if (e.key === 'ArrowDown') {
    e.preventDefault()
    selectedIndex.value = (selectedIndex.value + 1) % suggestions.value.length
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    selectedIndex.value =
      (selectedIndex.value - 1 + suggestions.value.length) % suggestions.value.length
  } else if (e.key === 'Tab' || e.key === 'Enter') {
    e.preventDefault()
    applySuggestion(suggestions.value[selectedIndex.value])
  } else if (e.key === 'Escape') {
    showSuggestions.value = false
  }
}

function handleBlur() {
  setTimeout(() => {
    showSuggestions.value = false
  }, 150)
}

function formatCount(n: number): string {
  if (n >= 10000) return '10k+'
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`
  return String(n)
}
</script>

<template>
  <div class="prompt-studio">
    <div class="field-block">
      <div class="field-header">
        <label class="field-label" for="pos-prompt">画面描述（正向）</label>
        <div class="field-tools">
          <button
            class="tool-btn"
            type="button"
            title="提高权重 (Ctrl + ↑)"
            @mousedown.prevent="adjustWeight(1, 'prompt')"
          >
            加权
          </button>
          <button
            class="tool-btn"
            type="button"
            title="降低权重 (Ctrl + ↓)"
            @mousedown.prevent="adjustWeight(-1, 'prompt')"
          >
            减权
          </button>
          <button
            class="tool-btn lang-btn"
            type="button"
            title="切换标签联想语言（英文 / 日文）"
            @click="tagLang = tagLang === 'en' ? 'jp' : 'en'"
          >
            {{ tagLang === 'en' ? 'EN' : '日文' }}
          </button>
          <span class="char-counter tabular">{{ prompt.length }}/4000</span>
        </div>
      </div>

      <div class="textarea-wrap">
        <textarea
          id="pos-prompt"
          ref="promptEl"
          :value="prompt"
          rows="3"
          maxlength="4000"
          class="studio-textarea"
          placeholder="输入英文标签或画面描述（支持输入自动联想，Ctrl+↑/↓ 调节权重，Ctrl+Enter 作画）"
          @input="handleInput('prompt', $event)"
          @keydown="handleKeydown('prompt', $event)"
          @focus="activeField = 'prompt'"
          @blur="handleBlur"
        />

        <div
          v-if="showSuggestions && activeField === 'prompt' && suggestions.length > 0"
          class="tag-dropdown"
        >
          <button
            v-for="(item, idx) in suggestions"
            :key="item.tag + idx"
            type="button"
            class="tag-option"
            :class="{ selected: idx === selectedIndex }"
            @mousedown.prevent="applySuggestion(item)"
          >
            <span class="tag-name">{{ item.display }}</span>
            <span class="tag-count tabular">{{ formatCount(item.count) }}</span>
          </button>
        </div>
      </div>
    </div>

    <div class="field-block">
      <div class="field-header">
        <label class="field-label muted" for="neg-prompt">排除内容（负面）</label>
        <div class="field-tools">
          <template v-if="!isV5Medium">
            <button
              class="tool-btn"
              type="button"
              title="提高负面词权重 (Ctrl + ↑)"
              @mousedown.prevent="adjustWeight(1, 'negative')"
            >
              加权
            </button>
            <button
              class="tool-btn"
              type="button"
              title="降低负面词权重 (Ctrl + ↓)"
              @mousedown.prevent="adjustWeight(-1, 'negative')"
            >
              减权
            </button>
            <span class="char-counter tabular">{{ negativePrompt.length }}/2000</span>
          </template>
          <span v-else class="medium-hint">V5 Medium 已固定预设</span>
        </div>
      </div>

      <div class="textarea-wrap">
        <textarea
          id="neg-prompt"
          ref="negEl"
          :value="negativePrompt"
          :disabled="isV5Medium"
          rows="1"
          maxlength="2000"
          class="studio-textarea negative"
          :placeholder="
            isV5Medium
              ? 'V5 Full Medium 固定使用强力负面预设，不支持追加自定义负面词'
              : '需要避免出现的元素（可选）'
          "
          @input="handleInput('negative', $event)"
          @keydown="handleKeydown('negative', $event)"
          @focus="activeField = 'negative'"
          @blur="handleBlur"
        />

        <div
          v-if="showSuggestions && activeField === 'negative' && suggestions.length > 0"
          class="tag-dropdown"
        >
          <button
            v-for="(item, idx) in suggestions"
            :key="item.tag + idx"
            type="button"
            class="tag-option"
            :class="{ selected: idx === selectedIndex }"
            @mousedown.prevent="applySuggestion(item)"
          >
            <span class="tag-name">{{ item.display }}</span>
            <span class="tag-count tabular">{{ formatCount(item.count) }}</span>
          </button>
        </div>
      </div>
    </div>

    <div class="preset-bar">
      <div class="preset-item">
        <span class="preset-label">负面预设</span>
        <NSelect
          :value="isV5Medium ? 'strong' : ucPreset"
          :disabled="isV5Medium"
          :options="ucPresetOptions"
          size="tiny"
          style="width: 112px"
          @update:value="(v) => (ucPreset = v)"
        />
      </div>
      <label class="preset-item clickable">
        <span class="preset-label">质量词</span>
        <NSwitch v-model:value="qualityToggle" size="small" />
      </label>
    </div>
  </div>
</template>

<style scoped>
.prompt-studio {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.field-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.field-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.field-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-1);
}

.field-label.muted {
  color: var(--text-2);
  font-weight: 500;
}

.field-tools {
  display: flex;
  align-items: center;
  gap: 5px;
}

.tool-btn {
  background: transparent;
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 4px;
  cursor: pointer;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.tool-btn:hover {
  border-color: var(--border-strong);
  color: var(--text-1);
  background: var(--bg-elevated);
}

.lang-btn {
  color: var(--accent-secondary-text);
}

.char-counter {
  font-size: 11px;
  color: var(--text-3);
  font-family: var(--font-mono);
  margin-left: 3px;
}

.medium-hint {
  font-size: 11px;
  color: var(--text-3);
}

.textarea-wrap {
  position: relative;
}

.studio-textarea {
  width: 100%;
  resize: vertical;
  min-height: 66px;
  padding: 7px 10px;
  border-radius: 5px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-1);
  caret-color: var(--accent-primary);
  font-size: 13px;
  line-height: 1.5;
  font-family: inherit;
  outline: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.studio-textarea.negative {
  min-height: 36px;
  font-size: 12.5px;
}

.studio-textarea:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.studio-textarea:focus {
  border-color: var(--accent-primary);
  box-shadow: 0 0 0 2px var(--accent-primary-tint);
}

.studio-textarea::placeholder {
  color: var(--text-3);
}

.tag-dropdown {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 4px);
  z-index: 40;
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  box-shadow: var(--shadow-popover);
  padding: 4px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.tag-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 9px;
  border: none;
  background: transparent;
  color: var(--text-1);
  border-radius: 4px;
  cursor: pointer;
  font-size: 12.5px;
  text-align: left;
}

.tag-option:hover,
.tag-option.selected {
  background: var(--accent-primary-tint);
  color: var(--text-1);
}

.tag-count {
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--text-3);
}

.preset-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 2px;
  gap: 8px;
}

.preset-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.preset-item.clickable {
  cursor: pointer;
}

.preset-label {
  font-size: 12px;
  color: var(--text-2);
}
</style>
