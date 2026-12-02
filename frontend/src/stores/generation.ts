import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { cancelGeneration, submitGeneration, type GenerateParams } from '../api/generate'

export interface HistoryItem {
  id: string
  imageData: string
  seed: number
  costAnlas: number
  model: string
  prompt: string
  negativePrompt: string
  width: number
  height: number
  steps: number
  scale: number
  sampler: string
  params: GenerateParams
  createdAt: number
}

const MAX_HISTORY = 40

export const useGenerationStore = defineStore('generation', () => {
  const taskId = ref('')
  const status = ref<'idle' | 'queued' | 'generating' | 'completed' | 'failed'>('idle')
  const position = ref(0)
  const estimatedWait = ref(0)
  const error = ref('')

  const history = ref<HistoryItem[]>([])
  const activeHistoryId = ref<string | null>(null)

  const activeItem = computed<HistoryItem | null>(() => {
    if (activeHistoryId.value) {
      const found = history.value.find((h) => h.id === activeHistoryId.value)
      if (found) return found
    }
    return history.value[0] || null
  })

  const imageData = computed(() => activeItem.value?.imageData || '')
  const seed = computed(() => activeItem.value?.seed || 0)
  const costAnlas = computed(() => activeItem.value?.costAnlas || 0)

  let ws: WebSocket | null = null
  let pendingParams: GenerateParams | null = null
  let onFinishedCallback: (() => void) | null = null

  async function generate(params: GenerateParams, onFinished?: () => void) {
    error.value = ''
    status.value = 'queued'
    pendingParams = JSON.parse(JSON.stringify(params))
    onFinishedCallback = onFinished || null

    try {
      const result = await submitGeneration(params)
      taskId.value = result.task_id
      position.value = result.position
      estimatedWait.value = result.estimated_wait
      connectWebSocket(result.task_id)
    } catch (e: unknown) {
      status.value = 'failed'
      const err = e as { response?: { data?: { detail?: string } } }
      error.value = err.response?.data?.detail || 'Failed to submit generation'
      onFinishedCallback?.()
    }
  }

  async function cancel() {
    if (!taskId.value || status.value !== 'queued') return
    const tid = taskId.value
    try {
      await cancelGeneration(tid)
      cleanup()
      taskId.value = ''
      status.value = history.value.length > 0 ? 'completed' : 'idle'
      position.value = 0
      estimatedWait.value = 0
      onFinishedCallback?.()
    } catch {
      // Task may have already started generating
    }
  }

  function connectWebSocket(tid: string) {
    cleanup()
    const token = localStorage.getItem('token') || ''
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${protocol}//${location.host}/api/generate/ws/${tid}`

    ws = new WebSocket(url)

    ws.onopen = () => {
      ws?.send(JSON.stringify({ type: 'auth', token }))
    }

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
        const imgs: string[] =
          Array.isArray(msg.images) && msg.images.length > 0
            ? msg.images
            : msg.image
              ? [msg.image]
              : []
        const snap = pendingParams
        const now = Date.now()
        const newItems: HistoryItem[] = imgs.map((b64, idx) => ({
          id: `${tid}_${idx}_${now}`,
          imageData: b64,
          seed: msg.seed || 0,
          costAnlas: idx === 0 ? msg.cost_anlas || 0 : 0,
          model: snap?.model || '',
          prompt: snap?.prompt || '',
          negativePrompt: snap?.negative_prompt || '',
          width: snap?.width || 832,
          height: snap?.height || 1216,
          steps: snap?.steps || 28,
          scale: snap?.scale || 5.5,
          sampler: snap?.sampler || '',
          params: snap!,
          createdAt: now,
        }))
        if (newItems.length > 0) {
          history.value = [...newItems, ...history.value].slice(0, MAX_HISTORY)
          activeHistoryId.value = newItems[0].id
        }
        taskId.value = ''
        cleanup()
        onFinishedCallback?.()
      } else if (msg.type === 'cancelled') {
        status.value = history.value.length > 0 ? 'completed' : 'idle'
        taskId.value = ''
        cleanup()
        onFinishedCallback?.()
      } else if (msg.type === 'error') {
        status.value = 'failed'
        error.value = msg.error || 'Generation failed'
        taskId.value = ''
        cleanup()
        onFinishedCallback?.()
      }
    }

    ws.onerror = () => {
      if (status.value === 'queued' || status.value === 'generating') {
        status.value = 'failed'
        error.value = 'WebSocket connection error'
        cleanup()
        onFinishedCallback?.()
      }
    }

    ws.onclose = () => {
      if (status.value === 'queued' || status.value === 'generating') {
        status.value = 'failed'
        error.value = 'Connection lost'
        onFinishedCallback?.()
      }
    }
  }

  function selectHistory(id: string) {
    activeHistoryId.value = id
    if (status.value === 'idle' || status.value === 'failed') {
      status.value = 'completed'
    }
  }

  function removeHistory(id: string) {
    history.value = history.value.filter((h) => h.id !== id)
    if (activeHistoryId.value === id) {
      activeHistoryId.value = history.value[0]?.id || null
    }
    if (history.value.length === 0 && status.value === 'completed') {
      status.value = 'idle'
    }
  }

  function clearHistory() {
    history.value = []
    activeHistoryId.value = null
    if (status.value === 'completed') {
      status.value = 'idle'
    }
  }

  function cleanup() {
    if (ws) {
      ws.onclose = null
      ws.onerror = null
      ws.onmessage = null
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
    error.value = ''
    history.value = []
    activeHistoryId.value = null
  }

  return {
    taskId,
    status,
    position,
    estimatedWait,
    error,
    history,
    activeHistoryId,
    activeItem,
    imageData,
    seed,
    costAnlas,
    generate,
    cancel,
    selectHistory,
    removeHistory,
    clearHistory,
    reset,
  }
})
