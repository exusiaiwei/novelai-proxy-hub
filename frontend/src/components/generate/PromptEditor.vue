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

const ucPresetOptions = computed(() =>
  props.ucPresets.map((p) => ({ label: p.label, value: p.id }))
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

  // If no explicit selection, grab the comma-delimited tag under cursor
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
        <span class="field-label">Prompt</span>
        <div class="field-tools">
          <button
            class="tool-btn"
            type="button"
            title="Boost tag weight (Ctrl + ↑)"
            @mousedown.prevent="adjustWeight(1, 'prompt')"
          >
            {+}
          </button>
          <button
            class="tool-btn"
            type="button"
            title="Lower tag weight (Ctrl + ↓)"
            @mousedown.prevent="adjustWeight(-1, 'prompt')"
          >
            [-]
          </button>
          <button
            class="tool-btn lang-btn"
            type="button"
            title="Toggle tag suggestion language (EN / JP)"
            @click="tagLang = tagLang === 'en' ? 'jp' : 'en'"
          >
            {{ tagLang.toUpperCase() }}
          </button>
          <span class="char-counter">{{ prompt.length }}/4000</span>
        </div>
      </div>

      <div class="textarea-wrap">
        <textarea
          ref="promptEl"
          :value="prompt"
          rows="5"
          maxlength="4000"
          class="studio-textarea"
          placeholder="1girl, solo, sunset rooftop, cinematic lighting... (type tags for autocomplete, Ctrl+↑/↓ to adjust weight)"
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
            <span class="tag-count">{{ formatCount(item.count) }}</span>
          </button>
        </div>
      </div>
    </div>

    <div class="field-block">
      <div class="field-header">
        <span class="field-label muted">Undesired Content</span>
        <div class="field-tools">
          <button
            class="tool-btn"
            type="button"
            title="Boost negative tag (Ctrl + ↑)"
            @mousedown.prevent="adjustWeight(1, 'negative')"
          >
            {+}
          </button>
          <button
            class="tool-btn"
            type="button"
            title="Lower negative tag (Ctrl + ↓)"
            @mousedown.prevent="adjustWeight(-1, 'negative')"
          >
            [-]
          </button>
          <span class="char-counter">{{ negativePrompt.length }}/2000</span>
        </div>
      </div>

      <div class="textarea-wrap">
        <textarea
          ref="negEl"
          :value="negativePrompt"
          rows="2"
          maxlength="2000"
          class="studio-textarea negative"
          placeholder="Additional tags to avoid..."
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
            <span class="tag-count">{{ formatCount(item.count) }}</span>
          </button>
        </div>
      </div>
    </div>

    <div class="preset-bar">
      <div class="preset-item">
        <span class="preset-label">UC Preset</span>
        <NSelect
          v-model:value="ucPreset"
          :options="ucPresetOptions"
          size="tiny"
          style="width: 126px"
        />
      </div>
      <div class="preset-item">
        <span class="preset-label">Quality Tags</span>
        <NSwitch v-model:value="qualityToggle" size="small" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.prompt-studio {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.field-block {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.field-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.field-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  color: var(--accent-gold);
}

.field-label.muted {
  color: var(--text-2);
}

.field-tools {
  display: flex;
  align-items: center;
  gap: 4px;
}

.tool-btn {
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 10px;
  font-family: var(--n-font-family-mono, monospace);
  padding: 1px 6px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s;
}

.tool-btn:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.lang-btn {
  color: var(--accent-vip);
}

.char-counter {
  font-size: 10px;
  color: var(--text-3);
  font-family: var(--n-font-family-mono, monospace);
  margin-left: 4px;
}

.textarea-wrap {
  position: relative;
}

.studio-textarea {
  width: 100%;
  resize: vertical;
  min-height: 92px;
  padding: 9px 11px;
  border-radius: 8px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-1);
  font-size: 13px;
  line-height: 1.5;
  font-family: inherit;
  outline: none;
  transition: border-color 0.15s, box-shadow 0.15s;
}

.studio-textarea.negative {
  min-height: 54px;
  font-size: 12.5px;
}

.studio-textarea:focus {
  border-color: var(--accent-gold);
  box-shadow: 0 0 0 2px var(--accent-gold-dim);
}

.studio-textarea::placeholder {
  color: var(--text-3);
  opacity: 0.7;
}

.tag-dropdown {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 4px);
  z-index: 40;
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  box-shadow: var(--shadow-soft);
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
  border-radius: 5px;
  cursor: pointer;
  font-size: 12.5px;
  text-align: left;
}

.tag-option:hover,
.tag-option.selected {
  background: var(--accent-gold-dim);
  color: var(--accent-gold);
}

.tag-count {
  font-size: 10px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--text-3);
}

.preset-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 4px;
  border-top: 1px solid var(--border-subtle);
  gap: 8px;
}

.preset-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.preset-label {
  font-size: 11px;
  color: var(--text-3);
  font-weight: 500;
}
</style>
