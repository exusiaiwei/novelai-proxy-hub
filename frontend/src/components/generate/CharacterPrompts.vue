<script setup lang="ts">
import { NInput, NButton, NSelect } from 'naive-ui'

interface CharacterPrompt {
  prompt: string
  uc: string
  position: string
}

const characters = defineModel<CharacterPrompt[]>('characters', { default: () => [] })

const positionOptions = [
  { label: 'Auto', value: 'AUTO' },
  { label: 'A1 (Top-Left)', value: 'A1' },
  { label: 'A3 (Top-Center)', value: 'A3' },
  { label: 'A5 (Top-Right)', value: 'A5' },
  { label: 'C1 (Mid-Left)', value: 'C1' },
  { label: 'C3 (Center)', value: 'C3' },
  { label: 'C5 (Mid-Right)', value: 'C5' },
  { label: 'E1 (Bot-Left)', value: 'E1' },
  { label: 'E3 (Bot-Center)', value: 'E3' },
  { label: 'E5 (Bot-Right)', value: 'E5' },
]

function addCharacter() {
  if (characters.value.length >= 6) return
  characters.value = [...characters.value, { prompt: '', uc: '', position: 'AUTO' }]
}

function removeCharacter(index: number) {
  characters.value = characters.value.filter((_, i) => i !== index)
}
</script>

<template>
  <div class="char-prompts">
    <div class="char-header">
      <label class="label">Characters (V4+)</label>
      <NButton size="tiny" @click="addCharacter" :disabled="characters.length >= 6">
        + Add
      </NButton>
    </div>

    <div v-for="(char, index) in characters" :key="index" class="char-entry">
      <div class="char-entry-header">
        <span class="char-num">#{{ index + 1 }}</span>
        <NButton size="tiny" quaternary style="color: #5a6e5a" @click="removeCharacter(index)">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </NButton>
      </div>
      <NInput
        v-model:value="char.prompt"
        type="textarea"
        placeholder="Character description"
        :autosize="{ minRows: 2, maxRows: 4 }"
        size="small"
      />
      <NInput
        v-model:value="char.uc"
        placeholder="Negative (optional)"
        size="small"
        style="margin-top: 4px"
      />
      <NSelect
        v-model:value="char.position"
        :options="positionOptions"
        size="small"
        style="margin-top: 4px"
      />
    </div>
  </div>
</template>

<style scoped>
.char-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.label {
  font-size: 12px;
  font-weight: 600;
  color: #b89838;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.char-entry {
  background: #0e202844;
  border: 1px solid #2a6e6e22;
  border-radius: 8px;
  padding: 8px;
  margin-bottom: 8px;
}

.char-entry-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.char-num {
  font-size: 11px;
  font-weight: 600;
  color: #dfca4f;
}
</style>
