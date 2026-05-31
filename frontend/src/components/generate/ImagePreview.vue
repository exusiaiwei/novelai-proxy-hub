<script setup lang="ts">
import { NButton, NSpace, NTag } from 'naive-ui'
import { computed } from 'vue'
import { useGenerationStore } from '../../stores/generation'

const gen = useGenerationStore()

const imageSrc = computed(() => {
  if (!gen.imageData) return ''
  return `data:image/png;base64,${gen.imageData}`
})

function download() {
  if (!gen.imageData) return
  const link = document.createElement('a')
  link.href = imageSrc.value
  link.download = `nai_${gen.seed || 'image'}.png`
  link.click()
}
</script>

<template>
  <div v-if="gen.status === 'completed' && gen.imageData" class="image-preview">
    <img :src="imageSrc" alt="Generated image" class="preview-img" />
    <NSpace justify="center" style="margin-top: 12px" :size="8">
      <NTag size="small" round :bordered="false" type="warning">Seed: {{ gen.seed }}</NTag>
      <NTag size="small" round :bordered="false" type="default">{{ gen.costAnlas }} Anlas</NTag>
      <NButton size="small" type="primary" @click="download">Download</NButton>
      <NButton size="small" quaternary @click="gen.reset()">New</NButton>
    </NSpace>
  </div>
  <div v-else-if="gen.status === 'idle'" class="placeholder">
    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#2a6e6e44" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>
    </svg>
    <p>Your image will appear here</p>
  </div>
</template>

<style scoped>
.image-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.preview-img {
  max-width: 100%;
  max-height: 70vh;
  border-radius: 8px;
  border: 1px solid #2a6e6e33;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}

.placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  min-height: 300px;
  color: #2a6e6e66;
  font-size: 13px;
  border: 1px dashed #2a6e6e33;
  border-radius: 12px;
  width: 100%;
}
</style>
