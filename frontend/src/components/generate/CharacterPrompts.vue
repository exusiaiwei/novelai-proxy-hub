<script setup lang="ts">
import { ref } from 'vue'
import { NInput, NSwitch } from 'naive-ui'
import { Crosshair, Plus, X } from '@lucide/vue'
import type { CharacterPrompt } from '../../api/generate'

const characters = defineModel<CharacterPrompt[]>('characters', { default: () => [] })

const props = defineProps<{
  freeCoords: boolean
  disableNegative?: boolean
}>()

const activePickerIndex = ref<number | null>(null)

const COLS = ['A', 'B', 'C', 'D', 'E']
const ROWS = ['1', '2', '3', '4', '5']
const CHAR_COLORS = ['#d94e3b', '#4c7ef3', '#dca03a', '#52b788', '#b07ee8', '#e07a5f']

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
        <span class="section-label">色指定 · 多角色</span>
        <span class="count-num tabular">{{ characters.length }}/6</span>
        <span v-if="characters.length === 0" class="inline-hint">支持分角写词与站位</span>
      </div>
      <button
        type="button"
        class="add-btn"
        :disabled="characters.length >= 6"
        @click="addCharacter"
      >
        <Plus :size="13" :stroke-width="1.8" />
        <span>添加角色</span>
      </button>
    </div>

    <div
      v-for="(char, index) in characters"
      :key="index"
      class="char-entry"
      :class="{ disabled: !char.enabled }"
    >
      <div class="char-entry-top">
        <div class="char-identity">
          <span class="char-pin" :style="{ background: CHAR_COLORS[index % CHAR_COLORS.length] }">
            {{ index + 1 }}
          </span>
          <NSwitch v-model:value="char.enabled" size="small" />
          <button
            type="button"
            class="pos-btn tabular"
            :class="{ pinned: char.position !== 'AUTO', active: activePickerIndex === index }"
            @click="activePickerIndex = activePickerIndex === index ? null : index"
          >
            <Crosshair :size="12" :stroke-width="1.6" />
            <span>{{ char.position === 'AUTO' ? '自动站位' : `坐标 ${char.position}` }}</span>
          </button>
        </div>

        <button
          type="button"
          class="del-btn"
          title="移除角色"
          aria-label="移除角色"
          @click="removeCharacter(index)"
        >
          <X :size="13" :stroke-width="1.6" />
        </button>
      </div>

      <div v-if="activePickerIndex === index" class="pos-picker">
        <div class="pos-picker-top">
          <span class="pos-hint">
            {{ props.freeCoords ? 'V5 自由坐标 — 点击画布任意位置定标' : '5×5 坐标网格 — 点击格位定标' }}
          </span>
          <button type="button" class="auto-btn" @click="char.position = 'AUTO'">
            恢复自动
          </button>
        </div>

        <div v-if="props.freeCoords" class="free-canvas" @click="handleFreeClick(index, $event)">
          <div class="crosshair-h" />
          <div class="crosshair-v" />
          <template v-for="(other, oi) in characters" :key="'pin' + oi">
            <span
              v-if="other.enabled && positionToPercent(other.position)"
              class="canvas-pin tabular"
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
              class="grid-cell tabular"
              :class="{ selected: char.position === `${c}${r}` }"
              @click="selectGridCell(index, c, r)"
            >
              <span>{{ c }}{{ r }}</span>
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
        placeholder="角色外观、服装、动作标签（如 girl, silver hair, school uniform）"
        :autosize="{ minRows: 2, maxRows: 4 }"
        size="small"
      />
      <NInput
        v-if="!props.disableNegative"
        v-model:value="char.uc"
        placeholder="角色专属排除词（可选）"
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
  align-items: baseline;
  gap: 7px;
}

.section-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-1);
}

.count-num {
  font-size: 11.5px;
  font-family: var(--font-mono);
  color: var(--text-3);
}

.add-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: transparent;
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 11.5px;
  padding: 3px 8px;
  border-radius: 4px;
  cursor: pointer;
  transition: color 0.15s ease, border-color 0.15s ease, background-color 0.15s ease;
}

.add-btn:hover:not(:disabled) {
  color: var(--text-1);
  border-color: var(--border-strong);
  background: var(--bg-elevated);
}

.add-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.inline-hint {
  font-size: 11px;
  color: var(--text-3);
}

.char-entry {
  padding: 9px 10px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 5px;
  transition: opacity 0.15s ease;
}

.char-entry.disabled {
  opacity: 0.55;
}

.char-entry-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 7px;
}

.char-identity {
  display: flex;
  align-items: center;
  gap: 8px;
}

.char-pin {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  color: #fcfbf8;
  font-size: 10.5px;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.pos-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: transparent;
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 11px;
  padding: 2px 7px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.pos-btn.pinned {
  border-color: var(--accent-primary);
  color: var(--text-1);
}

.pos-btn.active {
  background: var(--accent-primary-tint);
}

.del-btn {
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  color: var(--text-3);
  border-radius: 4px;
  cursor: pointer;
}

.del-btn:hover {
  color: var(--state-err);
  background: var(--bg-elevated);
}

.pos-picker {
  margin-bottom: 8px;
  padding: 8px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 5px;
}

.pos-picker-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.pos-hint {
  font-size: 11px;
  color: var(--text-3);
}

.auto-btn {
  font-size: 11px;
  background: none;
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  padding: 1px 6px;
  border-radius: 4px;
  cursor: pointer;
}

.auto-btn:hover {
  color: var(--text-1);
  border-color: var(--border-strong);
}

.grid-5x5 {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 3px;
}

.grid-cell {
  height: 27px;
  border-radius: 3px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-input);
  color: var(--text-3);
  font-size: 10px;
  font-family: var(--font-mono);
  cursor: pointer;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.grid-cell:hover {
  border-color: var(--border-strong);
  color: var(--text-1);
}

.grid-cell.selected {
  border-color: var(--accent-primary);
  background: var(--accent-primary-tint);
}

.cell-dot {
  position: absolute;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  font-size: 9.5px;
  font-weight: 700;
  color: #fcfbf8;
  display: flex;
  align-items: center;
  justify-content: center;
}

.free-canvas {
  position: relative;
  width: 100%;
  height: 118px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 4px;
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
  color: #fcfbf8;
  display: flex;
  align-items: center;
  justify-content: center;
}

.canvas-pin.current {
  box-shadow: 0 0 0 2px var(--text-1);
}
</style>
