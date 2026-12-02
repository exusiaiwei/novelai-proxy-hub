<script setup lang="ts">
import { computed, ref } from 'vue'
import { NButton, NModal, NSpin, NTag, useMessage } from 'naive-ui'
import { useGenerationStore, type HistoryItem } from '../../stores/generation'

const gen = useGenerationStore()
const message = useMessage()
const lightboxOpen = ref(false)

const emit = defineEmits<{
  useSeed: [seed: number]
  sendToI2i: [dataUrl: string]
  sendToVibe: [dataUrl: string]
  sendToCharRef: [dataUrl: string]
  restoreParams: [item: HistoryItem]
}>()

const activeSrc = computed(() =>
  gen.activeItem ? `data:image/png;base64,${gen.activeItem.imageData}` : ''
)

const isBusy = computed(() => gen.status === 'queued' || gen.status === 'generating')

function downloadActive() {
  const item = gen.activeItem
  if (!item) return
  const link = document.createElement('a')
  link.href = `data:image/png;base64,${item.imageData}`
  link.download = `nai_${item.model || 'img'}_${item.seed || Date.now()}.png`
  link.click()
}

function copySeed() {
  if (!gen.activeItem) return
  navigator.clipboard.writeText(String(gen.activeItem.seed))
  emit('useSeed', gen.activeItem.seed)
  message.success(`Seed ${gen.activeItem.seed} locked & copied`)
}
</script>

<template>
  <div class="stage-layout">
    <div class="darkroom-stage">
      <!-- Active Image Viewport -->
      <div v-if="gen.activeItem" class="artwork-wrap">
        <img
          :src="activeSrc"
          alt="Generated artwork"
          class="artwork-img"
          title="Click to inspect fullscreen"
          @click="lightboxOpen = true"
        />

        <div class="floating-bar">
          <div class="bar-group">
            <button type="button" class="pill-action primary" @click="downloadActive">
              ↓ Download PNG
            </button>
            <button type="button" class="pill-action mono" title="Click to lock & copy seed" @click="copySeed">
              Seed {{ gen.activeItem.seed }}
            </button>
            <span class="meta-chip">
              {{ gen.activeItem.width }}×{{ gen.activeItem.height }}
            </span>
            <span v-if="gen.activeItem.costAnlas > 0" class="meta-chip gold">
              ⚡ {{ gen.activeItem.costAnlas }}
            </span>
          </div>

          <div class="bar-group">
            <button type="button" class="pill-action" @click="emit('sendToI2i', activeSrc)">
              → Img2Img
            </button>
            <button type="button" class="pill-action" @click="emit('sendToVibe', activeSrc)">
              → Vibe
            </button>
            <button type="button" class="pill-action" @click="emit('sendToCharRef', activeSrc)">
              → Char Ref
            </button>
            <button type="button" class="pill-action" @click="emit('restoreParams', gen.activeItem)">
              ↺ Restore
            </button>
          </div>
        </div>
      </div>

      <!-- Empty Darkroom Canvas -->
      <div v-else-if="!isBusy && gen.status !== 'failed'" class="empty-stage">
        <div class="empty-icon">
          <svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3">
            <path d="M12 2L14.5 9.5L22 12L14.5 14.5L12 22L9.5 14.5L2 12L9.5 9.5L12 2Z" />
          </svg>
        </div>
        <h3>Ready in the Darkroom</h3>
        <p>Write your prompt or drop any NovelAI PNG anywhere on the canvas to import parameters.</p>
        <div class="shortcut-row">
          <span><kbd>Ctrl</kbd>+<kbd>Enter</kbd> Generate</span>
          <span><kbd>Ctrl</kbd>+<kbd>↑</kbd>/<kbd>↓</kbd> Adjust Weight</span>
        </div>
      </div>

      <!-- Generating / Queued Overlay -->
      <div v-if="isBusy" class="busy-overlay">
        <div class="busy-card">
          <NSpin size="large" :stroke="'#e5c165'" />
          <div class="busy-title">
            {{ gen.status === 'generating' ? 'Developing image...' : `Queued · Position #${gen.position}` }}
          </div>
          <div class="busy-sub" v-if="gen.status === 'queued'">
            Estimated wait ~{{ Math.max(1, Math.round(gen.estimatedWait)) }}s
          </div>
          <div class="busy-sub" v-else>
            Communicating with NovelAI diffusion engine
          </div>
          <NButton
            v-if="gen.status === 'queued'"
            size="small"
            type="error"
            ghost
            style="margin-top: 12px"
            @click="gen.cancel()"
          >
            Cancel & Refund Quota
          </NButton>
        </div>
      </div>

      <!-- Error Banner -->
      <div v-if="gen.status === 'failed' && gen.error" class="error-banner">
        <NTag type="error" :bordered="false" round>Generation Failed</NTag>
        <span class="error-text">{{ gen.error }}</span>
      </div>
    </div>

    <!-- Right Session History Rail -->
    <aside class="history-rail" v-if="gen.history.length > 0">
      <div class="rail-header">
        <span class="rail-title">Session ({{ gen.history.length }})</span>
        <button type="button" class="clear-btn" title="Clear session history" @click="gen.clearHistory()">
          Clear
        </button>
      </div>
      <div class="rail-list">
        <div
          v-for="item in gen.history"
          :key="item.id"
          class="rail-thumb-wrap"
          :class="{ active: gen.activeItem?.id === item.id }"
          @click="gen.selectHistory(item.id)"
        >
          <img
            :src="`data:image/png;base64,${item.imageData}`"
            class="rail-thumb"
            :alt="`Seed ${item.seed}`"
          />
          <span v-if="item.model.includes('-5-')" class="thumb-v5">V5</span>
          <button
            type="button"
            class="thumb-del"
            title="Remove from session"
            @click.stop="gen.removeHistory(item.id)"
          >
            ✕
          </button>
        </div>
      </div>
    </aside>

    <!-- Fullscreen Lightbox -->
    <NModal v-model:show="lightboxOpen" :auto-focus="false">
      <div class="lightbox-wrap" @click="lightboxOpen = false">
        <img :src="activeSrc" class="lightbox-img" alt="Fullscreen artwork" @click.stop />
      </div>
    </NModal>
  </div>
</template>

<style scoped>
.stage-layout {
  flex: 1;
  display: flex;
  min-width: 0;
  height: 100%;
  overflow: hidden;
  background: var(--bg-canvas);
}

.darkroom-stage {
  flex: 1;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 20px 24px;
  overflow: hidden;
  background-image: radial-gradient(rgba(148, 163, 210, 0.1) 1px, transparent 1px);
  background-size: 20px 20px;
}

.artwork-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  max-width: 100%;
  max-height: 100%;
  gap: 12px;
}

.artwork-img {
  max-width: 100%;
  max-height: calc(100vh - 156px);
  object-fit: contain;
  border-radius: 10px;
  border: 1px solid var(--border-subtle);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.55);
  cursor: zoom-in;
  transition: transform 0.2s;
}

.floating-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 10px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-soft);
}

.bar-group {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.pill-action {
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  color: var(--text-2);
  font-size: 11.5px;
  font-weight: 500;
  padding: 4px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
}

.pill-action:hover {
  border-color: var(--accent-gold);
  color: var(--accent-gold);
}

.pill-action.primary {
  background: var(--accent-gold);
  border-color: var(--accent-gold);
  color: #0b0d14;
  font-weight: 700;
}

.pill-action.primary:hover {
  opacity: 0.92;
  color: #0b0d14;
}

.pill-action.mono {
  font-family: var(--n-font-family-mono, monospace);
}

.meta-chip {
  font-size: 11px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--text-3);
  padding: 3px 6px;
}

.meta-chip.gold {
  color: var(--accent-gold);
}

.empty-stage {
  text-align: center;
  max-width: 400px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  color: var(--text-3);
}

.empty-icon {
  width: 72px;
  height: 72px;
  border-radius: 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  color: var(--accent-gold);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.85;
  margin-bottom: 4px;
}

.empty-stage h3 {
  font-size: 17px;
  font-weight: 600;
  color: var(--text-1);
}

.empty-stage p {
  font-size: 13px;
  line-height: 1.55;
}

.shortcut-row {
  display: flex;
  gap: 14px;
  margin-top: 8px;
  font-size: 11.5px;
}

kbd {
  font-family: var(--n-font-family-mono, monospace);
  font-size: 10.5px;
  padding: 1px 5px;
  border-radius: 4px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  color: var(--text-2);
}

.busy-overlay {
  position: absolute;
  inset: 0;
  background: rgba(8, 10, 16, 0.72);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 20;
}

.busy-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  border-radius: 14px;
  padding: 28px 34px;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: var(--shadow-soft);
}

.busy-title {
  margin-top: 14px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-1);
}

.busy-sub {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-3);
}

.error-banner {
  position: absolute;
  bottom: 18px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 14px;
  border-radius: 9px;
  background: var(--bg-surface);
  border: 1px solid rgba(248, 113, 113, 0.45);
  box-shadow: var(--shadow-soft);
  max-width: 90%;
}

.error-text {
  font-size: 12.5px;
  color: #fca5a5;
}

.history-rail {
  width: 112px;
  flex-shrink: 0;
  background: var(--bg-surface);
  border-left: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  padding: 10px 8px;
  gap: 8px;
}

.rail-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2px;
}

.rail-title {
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.4px;
  color: var(--text-3);
}

.clear-btn {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 10.5px;
  cursor: pointer;
}

.clear-btn:hover {
  color: #f87171;
}

.rail-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.rail-thumb-wrap {
  position: relative;
  border-radius: 7px;
  overflow: hidden;
  border: 2px solid transparent;
  cursor: pointer;
  flex-shrink: 0;
  transition: border-color 0.15s;
}

.rail-thumb-wrap.active {
  border-color: var(--accent-gold);
}

.rail-thumb {
  width: 100%;
  aspect-ratio: 3 / 4;
  object-fit: cover;
  display: block;
}

.thumb-v5 {
  position: absolute;
  left: 4px;
  bottom: 4px;
  font-size: 9px;
  font-weight: 800;
  padding: 1px 4px;
  border-radius: 3px;
  background: rgba(167, 139, 250, 0.9);
  color: #0b0d14;
}

.thumb-del {
  position: absolute;
  top: 3px;
  right: 3px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: none;
  background: rgba(0, 0, 0, 0.65);
  color: #fff;
  font-size: 10px;
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.15s;
}

.rail-thumb-wrap:hover .thumb-del {
  opacity: 1;
}

.lightbox-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
}

.lightbox-img {
  max-width: 92vw;
  max-height: 90vh;
  border-radius: 10px;
  box-shadow: 0 24px 80px rgba(0, 0, 0, 0.8);
}

@media (max-width: 960px) {
  .stage-layout {
    flex-direction: column;
    min-height: 460px;
  }
  .artwork-img {
    max-height: 60vh;
  }
  .history-rail {
    width: 100%;
    border-left: none;
    border-top: 1px solid var(--border-subtle);
  }
  .rail-list {
    flex-direction: row;
    overflow-x: auto;
    overflow-y: hidden;
  }
  .rail-thumb-wrap {
    width: 72px;
  }
}
</style>
