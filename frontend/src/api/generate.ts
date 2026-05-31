import api from './client'

export interface GenerateParams {
  prompt: string
  negative_prompt?: string
  model: string
  sampler: string
  steps: number
  scale: number
  width: number
  height: number
  seed?: number | null
  quality_toggle: boolean
  character_prompts?: { prompt: string; uc?: string; position?: string }[]
}

export interface ParsedCharacter {
  prompt: string
  uc: string
  position: string
}

export interface ParsedImageMeta {
  prompt: string
  negative_prompt: string
  steps: number | null
  scale: number | null
  width: number | null
  height: number | null
  seed: number | null
  sampler: string | null
  model: string | null
  software: string | null
  source: string | null
  characters: ParsedCharacter[]
}

export async function submitGeneration(params: GenerateParams) {
  const { data } = await api.post('/generate', params)
  return data as { task_id: string; position: number; estimated_wait: number }
}

export async function getTaskStatus(taskId: string) {
  const { data } = await api.get(`/generate/status/${taskId}`)
  return data
}

export async function cancelTask(taskId: string) {
  await api.delete(`/generate/${taskId}`)
}

export async function fetchModels() {
  const { data } = await api.get('/info/models')
  return data as { id: string; name: string }[]
}

export async function fetchSamplers() {
  const { data } = await api.get('/info/samplers')
  return data as string[]
}

export async function fetchResolutions() {
  const { data } = await api.get('/info/resolutions')
  return data as { label: string; width: number; height: number }[]
}

export async function parseImage(file: File): Promise<ParsedImageMeta> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/info/parse-image', formData)
  return data
}
