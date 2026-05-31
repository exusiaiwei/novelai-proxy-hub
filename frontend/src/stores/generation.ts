import { defineStore } from 'pinia'
import { ref } from 'vue'
import { submitGeneration, type GenerateParams } from '../api/generate'

export const useGenerationStore = defineStore('generation', () => {
  const taskId = ref('')
  const status = ref<'idle' | 'queued' | 'generating' | 'completed' | 'failed'>('idle')
  const position = ref(0)
  const estimatedWait = ref(0)
  const imageData = ref('')
  const error = ref('')
  const seed = ref(0)
  const costAnlas = ref(0)

  let ws: WebSocket | null = null

  async function generate(params: GenerateParams) {
    error.value = ''
    imageData.value = ''
    status.value = 'queued'

    try {
      const result = await submitGeneration(params)
      taskId.value = result.task_id
      position.value = result.position
      estimatedWait.value = result.estimated_wait
      connectWebSocket(result.task_id)
    } catch (e: unknown) {
      status.value = 'failed'
      const err = e as { response?: { data?: { detail?: string } } }
      error.value = err.response?.data?.detail || 'Failed to submit'
    }
  }

  function connectWebSocket(tid: string) {
    const token = localStorage.getItem('token')
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${protocol}//${location.host}/api/generate/ws/${tid}?token=${token}`

    ws = new WebSocket(url)

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data)
      if (msg.type === 'queue_update') {
        status.value = 'queued'
        position.value = msg.position
        estimatedWait.value = msg.estimated_wait
      } else if (msg.type === 'status' && msg.status === 'generating') {
        status.value = 'generating'
        position.value = 0
      } else if (msg.type === 'result') {
        status.value = 'completed'
        imageData.value = msg.image
        seed.value = msg.seed || 0
        costAnlas.value = msg.cost_anlas || 0
        cleanup()
      } else if (msg.type === 'error') {
        status.value = 'failed'
        error.value = msg.error || 'Generation failed'
        cleanup()
      }
    }

    ws.onerror = () => {
      status.value = 'failed'
      error.value = 'WebSocket connection error'
      cleanup()
    }

    ws.onclose = () => {
      if (status.value === 'queued' || status.value === 'generating') {
        status.value = 'failed'
        error.value = 'Connection lost'
      }
    }
  }

  function cleanup() {
    if (ws) {
      ws.close()
      ws = null
    }
  }

  function reset() {
    cleanup()
    taskId.value = ''
    status.value = 'idle'
    position.value = 0
    estimatedWait.value = 0
    imageData.value = ''
    error.value = ''
  }

  return {
    taskId, status, position, estimatedWait, imageData, error, seed, costAnlas,
    generate, reset,
  }
})
