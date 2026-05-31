<script setup lang="ts">
import { ref } from 'vue'
import { useMessage } from 'naive-ui'
import { parseImage, type ParsedImageMeta } from '../../api/generate'

const emit = defineEmits<{
  parsed: [meta: ParsedImageMeta]
}>()

const message = useMessage()
const isDragging = ref(false)
const parsing = ref(false)
const fileInput = ref<HTMLInputElement>()

function onDragOver(e: DragEvent) {
  e.preventDefault()
  isDragging.value = true
}

function onDragLeave() {
  isDragging.value = false
}

async function onDrop(e: DragEvent) {
  e.preventDefault()
  isDragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (!file) return
  if (!file.type.startsWith('image/')) {
    message.error('Please drop an image file')
    return
  }
  await doParse(file)
}

async function onFileSelect(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  await doParse(file)
  input.value = ''
}

async function doParse(file: File) {
  parsing.value = true
  try {
    const meta = await parseImage(file)
    emit('parsed', meta)
    message.success('Parameters loaded from image')
  } catch (e: unknown) {
    const err = e as { response?: { data?: { detail?: string } } }
    message.error(err.response?.data?.detail || 'Failed to parse image')
  } finally {
    parsing.value = false
  }
}
</script>

<template>
  <div
    class="drop-zone"
    :class="{ dragging: isDragging, parsing }"
    @dragover="onDragOver"
    @dragleave="onDragLeave"
    @drop="onDrop"
    @click="fileInput?.click()"
  >
    <input
      ref="fileInput"
      type="file"
      accept="image/*"
      style="display: none"
      @change="onFileSelect"
    />
    <span v-if="parsing" class="drop-label">Parsing...</span>
    <span v-else class="drop-label">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="opacity: 0.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
      Drop image or click to parse params
    </span>
  </div>
</template>

<style scoped>
.drop-zone {
  border: 1px dashed #2a6e6e55;
  border-radius: 8px;
  padding: 10px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  background: #0e202844;
}

.drop-zone:hover,
.drop-zone.dragging {
  border-color: #b89838;
  background: #b8983810;
}

.drop-zone.parsing {
  border-color: #2a6e6e;
  pointer-events: none;
}

.drop-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #5a6e5a;
}
</style>
