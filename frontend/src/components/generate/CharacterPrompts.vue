<script setup lang="ts">
import { ref } from 'vue'
import { NButton, NInput, NSwitch } from 'naive-ui'
import type { CharacterPrompt } from '../../api/generate'

const characters = defineModel<CharacterPrompt[]>('characters', { default: () => [] })

const props = defineProps<{
  freeCoords: boolean
}>()

const activePickerIndex = ref<number | null>(null)

const COLS = ['A', 'B', 'C', 'D', 'E']
const ROWS = ['1', '2', '3', '4', '5']
const CHAR_COLORS = ['#e5c165', '#a78bfa', '#38bdf8', '#fb7185', '#4ade80', '#f97316']

function addCharacter() {
  if (characters.value.length >= 6) return
  characters.value = [
    ...characters.value,
    { prompt: '', uc: '', position: 'AUTO', enabled: true },
  ]
}

function removeCharacter(index: number) {
  characters.value = characters.value.filter((_, i) => i !== index)
  if (activePickerIndex.value === index) activePickerIndex.value = null
}

function positionToPercent(pos: string): { x: number; y: number } | null {
  if (!pos || pos === 'AUTO') return null
  const up = pos.toUpperCase()
  if (up.length === 2 && COLS.includes(up[0]) && ROWS.includes(up[1])) {
    const cx = (COLS.indexOf(up[0]) + 0.5) * 20
    const cy = (ROWS.indexOf(up[1]) + 0.5) * 20
    return { x: cx, y: cy }
  }
  if (pos.includes(',')) {
    const [xs, ys] = pos.split(',')
    const x = parseFloat(xs)
    const y = parseFloat(ys)
    if (!isNaN(x) && !isNaN(y)) return { x: x * 100, y: y * 100 }
  }
  return null
}

function selectGridCell(index: number, col: string, row: string) {
  characters.value[index].position = `${col}${row}`
}

function handleFreeClick(index: number, e: MouseEvent) {
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  const x = Math.max(0.05, Math.min(0.95, (e.clientX - rect.left) / rect.width))
  const y = Math.max(0.05, Math.min(0.95, (e.clientY - rect.top) / rect.height))
  characters.value[index].position = `${x.toFixed(2)},${y.toFixed(2)}`
}
</script>

<template>
  <div class="char-studio">
    <div class="char-header">
      <div class="header-title">
        <span class="section-label">Characters</span>
        <span class="count-pill">{{ characters.length }}/6</span>
      </div>
      <NButton size="tiny" secondary type="primary" :disabled="characters.length >= 6" @click="addCharacter">
        + Add Character
      </NButton>
    </div>

    <div v-if="characters.length === 0" class="empty-hint">
      Add up to 6 independent characters with dedicated prompts and canvas positioning.
    </div>

    <div v-for="(char, index) in characters" :key="index" class="char-card" :class="{ disabled: !char.enabled }">
      <div class="char-card-top">
        <div class="char-identity">
          <span class="char-dot" :style="{ background: CHAR_COLORS[index % CHAR_COLORS.length] }">
            {{ index + 1 }}
          </span>
          <NSwitch v-model:value="char.enabled" size="small" />
          <button
            type="button"
            class="pos-btn"
            :class="{ pinned: char.position !== 'AUTO', active: activePickerIndex === index }"
            @click="activePickerIndex = activePickerIndex === index ? null : index"
          >
            {{ char.position === 'AUTO' ? "AI's Choice" : `Pin: ${char.position}` }}
          </button>
        </div>

        <button type="button" class="del-btn" title="Remove character" @click="removeCharacter(index)">
          ✕
        </button>
      </div>

      <div v-if="activePickerIndex === index" class="pos-picker">
        <div class="pos-picker-top">
          <span class="pos-hint">
            {{ props.freeCoords ? 'V5 Free Canvas — click anywhere to pin' : '5×5 Grid — click a cell to pin' }}
          </span>
          <button type="button" class="auto-btn" @click="char.position = 'AUTO'">
            AI's Choice
          </button>
        </div>

        <div
          v-if="props.freeCoords"
          class="free-canvas"
          @click="handleFreeClick(index, $event)"
        >
          <div class="crosshair-h" />
          <div class="crosshair-v" />
          <template v-for="(other, oi) in characters" :key="'pin' + oi">
            <span
              v-if="other.enabled && positionToPercent(other.position)"
              class="canvas-pin"
              :class="{ current: oi === index }"
              :style="{
                left: `${positionToPercent(other.position)!.x}%`,
                top: `${positionToPercent(other.position)!.y}%`,
                background: CHAR_COLORS[oi % CHAR_COLORS.length],
              }"
            >
              {{ oi + 1 }}
            </span>
          </template>
        </div>

        <div v-else class="grid-5x5">
          <template v-for="r in ROWS" :key="r">
            <button
              v-for="c in COLS"
              :key="c + r"
              type="button"
              class="grid-cell"
              :class="{ selected: char.position === `${c}${r}` }"
              @click="selectGridCell(index, c, r)"
            >
              <span class="cell-coord">{{ c }}{{ r }}</span>
              <span
                v-for="(other, oi) in characters"
                v-show="other.enabled && other.position === `${c}${r}`"
                :key="'dot' + oi"
                class="cell-dot"
                :style="{ background: CHAR_COLORS[oi % CHAR_COLORS.length] }"
              >
                {{ oi + 1 }}
              </span>
            </button>
          </template>
        </div>
      </div>

      <NInput
        v-model:value="char.prompt"
        type="textarea"
        placeholder="Character tags (e.g., girl, silver hair, red eyes, school uniform)"
        :autosize="{ minRows: 2, maxRows: 4 }"
        size="small"
      />
      <NInput
        v-model:value="char.uc"
        placeholder="Character undesired content (optional)"
        size="small"
        style="margin-top: 5px"
      />
    </div>
  </div>
</template>

<style scoped>
.char-studio {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.char-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 6px;
}

.section-label {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  color: var(--accent-gold);
}

.count-pill {
  font-size: 10px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--text-3);
  background: var(--bg-elevated);
  padding: 1px 6px;
  border-radius: 999px;
}

.empty-hint {
  font-size: 12px;
  color: var(--text-3);
  line-height: 1.4;
}

.char-card {
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  padding: 9px;
  transition: opacity 0.15s;
}

.char-card.disabled {
  opacity: 0.55;
}

.char-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 7px;
}

.char-identity {
  display: flex;
  align-items: center;
  gap: 7px;
}

.char-dot {
  width: 19px;
  height: 19px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 700;
  color: #0b0d14;
}

.pos-btn {
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 5px;
  cursor: pointer;
  font-family: var(--n-font-family-mono, monospace);
  transition: all 0.15s;
}

.pos-btn.pinned {
  border-color: rgba(229, 193, 101, 0.45);
  color: var(--accent-gold);
}

.pos-btn.active {
  background: var(--accent-gold-dim);
}

.del-btn {
  background: none;
  border: none;
  color: var(--text-3);
  cursor: pointer;
  font-size: 12px;
  padding: 2px 5px;
  border-radius: 4px;
}

.del-btn:hover {
  color: #f87171;
  background: rgba(248, 113, 113, 0.12);
}

.pos-picker {
  margin-bottom: 8px;
  padding: 8px;
  background: var(--bg-elevated);
  border-radius: 7px;
  border: 1px solid var(--border-subtle);
}

.pos-picker-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.pos-hint {
  font-size: 10.5px;
  color: var(--text-3);
}

.auto-btn {
  font-size: 10.5px;
  background: transparent;
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  padding: 1px 6px;
  border-radius: 4px;
  cursor: pointer;
}

.auto-btn:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.grid-5x5 {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 3px;
}

.grid-cell {
  height: 28px;
  border-radius: 4px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-3);
  font-size: 9.5px;
  font-family: var(--n-font-family-mono, monospace);
  cursor: pointer;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.12s;
}

.grid-cell:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.grid-cell.selected {
  border-color: var(--accent-gold);
  background: var(--accent-gold-dim);
}

.cell-dot {
  position: absolute;
  width: 15px;
  height: 15px;
  border-radius: 50%;
  font-size: 9px;
  font-weight: 700;
  color: #0b0d14;
  display: flex;
  align-items: center;
  justify-content: center;
}

.free-canvas {
  position: relative;
  width: 100%;
  height: 120px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  cursor: crosshair;
  overflow: hidden;
}

.crosshair-h {
  position: absolute;
  left: 0;
  right: 0;
  top: 50%;
  height: 1px;
  background: var(--border-subtle);
}

.crosshair-v {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 1px;
  background: var(--border-subtle);
}

.canvas-pin {
  position: absolute;
  transform: translate(-50%, -50%);
  width: 20px;
  height: 20px;
  border-radius: 50%;
  font-size: 10px;
  font-weight: 700;
  color: #0b0d14;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.5);
}

.canvas-pin.current {
  outline: 2px solid #ffffff;
}
</style>
