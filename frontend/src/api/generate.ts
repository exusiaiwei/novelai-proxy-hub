import api from './client'

export interface ModelInfo {
  id: string
  name: string
  family: string
  vip_only: boolean
  locked: boolean
  supports_characters: boolean
  supports_free_coords: boolean
  supports_char_ref: boolean
  supports_vibe: boolean
  supports_straight_alpha: boolean
  fixed_steps?: number | null
  default_scale: number
  badge: string
}

export interface ResolutionPreset {
  label: string
  group: string
  width: number
  height: number
  free: boolean
}

export interface UCPresetOption {
  id: 'strong' | 'light' | 'furry_focus' | 'human_focus' | 'none'
  label: string
}

export interface TagSuggestion {
  tag: string
  display: string
  count: number
  confidence?: number
}

export interface CharacterPrompt {
  prompt: string
  uc?: string
  position: string
  enabled: boolean
}

export interface I2iInput {
  image_base64: string
  strength: number
  noise: number
}

export interface VibeTransferItem {
  image_base64: string
  strength: number
  info_extracted: number
}

export interface CharacterReferenceItem {
  image_base64: string
  type: 'character' | 'style' | 'character&style'
  strength: number
  fidelity: number
}

export interface GenerateParams {
  prompt: string
  negative_prompt?: string
  model: string
  sampler: string
  noise_schedule: 'karras' | 'exponential' | 'polyexponential'
  steps: number
  scale: number
  cfg_rescale: number
  variety_boost: boolean
  width: number
  height: number
  seed?: number | null
  n_samples: number
  quality_toggle: boolean
  uc_preset: 'strong' | 'light' | 'furry_focus' | 'human_focus' | 'none'
  straight_alpha: boolean
  character_prompts?: CharacterPrompt[]
  i2i?: I2iInput | null
  vibe_transfers?: VibeTransferItem[]
  character_references?: CharacterReferenceItem[]
}

export interface EstimateParams {
  model: string
  steps: number
  width: number
  height: number
  n_samples: number
  has_i2i: boolean
  i2i_strength: number
  vibe_count: number
  char_ref_count: number
}

export interface CostEstimate {
  cost_anlas: number
  is_v5: boolean
  requires_vip: boolean
  opus_free: boolean
  can_afford: boolean
  reason?: string | null
}

export interface ParsedImageMeta {
  prompt: string
  negative_prompt: string
  steps?: number
  scale?: number
  cfg_rescale?: number
  noise_schedule?: 'karras' | 'exponential' | 'polyexponential'
  variety_boost?: boolean
  quality_toggle?: boolean
  uc_preset?: 'strong' | 'light' | 'furry_focus' | 'human_focus' | 'none'
  width?: number
  height?: number
  seed?: number
  sampler?: string
  model?: string | null
  software?: string
  source?: string
  characters?: CharacterPrompt[]
}

export async function fetchModels(): Promise<ModelInfo[]> {
  const { data } = await api.get('/info/models')
  return data
}

export async function fetchSamplers(): Promise<string[]> {
  const { data } = await api.get('/info/samplers')
  return data
}

export async function fetchNoiseSchedules(): Promise<string[]> {
  const { data } = await api.get('/info/noise-schedules')
  return data
}

export async function fetchUcPresets(): Promise<UCPresetOption[]> {
  const { data } = await api.get('/info/uc-presets')
  return data
}

export async function fetchResolutions(): Promise<ResolutionPreset[]> {
  const { data } = await api.get('/info/resolutions')
  return data
}

export async function suggestTags(
  q: string,
  model: string,
  lang: 'en' | 'jp' = 'en'
): Promise<TagSuggestion[]> {
  const { data } = await api.get('/info/suggest-tags', { params: { q, model, lang } })
  return data
}

export async function estimateCost(params: EstimateParams): Promise<CostEstimate> {
  const { data } = await api.post('/generate/estimate', params)
  return data
}

export async function submitGeneration(params: GenerateParams) {
  const { data } = await api.post('/generate', params)
  return data as {
    task_id: string
    position: number
    estimated_wait: number
    cost_anlas: number
    is_v5: boolean
  }
}

export async function cancelGeneration(taskId: string) {
  const { data } = await api.delete(`/generate/${taskId}`)
  return data
}

export async function parseImage(file: File): Promise<ParsedImageMeta> {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post('/info/parse-image', form)
  return data
}
