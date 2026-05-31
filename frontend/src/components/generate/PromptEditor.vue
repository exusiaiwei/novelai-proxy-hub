<script setup lang="ts">
import { NInput } from 'naive-ui'

const prompt = defineModel<string>('prompt', { default: '' })
const negativePrompt = defineModel<string>('negativePrompt', { default: '' })
</script>

<template>
  <div class="prompt-editor">
    <div class="prompt-section">
      <label class="label">Prompt</label>
      <NInput
        v-model:value="prompt"
        type="textarea"
        placeholder="Describe what you want to generate..."
        :autosize="{ minRows: 4, maxRows: 10 }"
        :maxlength="2000"
        show-count
      />
    </div>
    <div class="prompt-section">
      <label class="label">Negative Prompt</label>
      <NInput
        v-model:value="negativePrompt"
        type="textarea"
        placeholder="What to avoid..."
        :autosize="{ minRows: 2, maxRows: 5 }"
        :maxlength="1000"
        show-count
      />
    </div>
  </div>
</template>

<style scoped>
.prompt-section {
  margin-bottom: 12px;
}

.label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 4px;
  color: #b89838;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
</style>
