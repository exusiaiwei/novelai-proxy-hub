<script setup lang="ts">
import { NSpin, NTag } from 'naive-ui'
import { computed } from 'vue'
import { useGenerationStore } from '../../stores/generation'

const gen = useGenerationStore()

const statusText = computed(() => {
  if (gen.status === 'queued') {
    const wait = Math.round(gen.estimatedWait)
    return `Queue position: ${gen.position} | ~${wait}s`
  }
  if (gen.status === 'generating') return 'Generating your image...'
  return ''
})
</script>

<template>
  <div v-if="gen.status === 'queued' || gen.status === 'generating'" class="queue-status">
    <NSpin size="large" :stroke="'#b89838'" />
    <NTag :type="gen.status === 'generating' ? 'success' : 'warning'" size="large" round :bordered="false" style="margin-top: 16px">
      {{ statusText }}
    </NTag>
  </div>
  <div v-if="gen.status === 'failed'" class="queue-error">
    <NTag type="error" size="large" round :bordered="false">{{ gen.error }}</NTag>
  </div>
</template>

<style scoped>
.queue-status {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 0;
}

.queue-error {
  text-align: center;
  padding: 20px;
}
</style>
