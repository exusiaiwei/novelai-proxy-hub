<script setup lang="ts">
import { computed, ref } from 'vue'
import { NButton, NModal, useMessage } from 'naive-ui'
import {
  AlertCircle,
  Download,
  ImagePlus,
  Layers,
  Lock,
  Maximize2,
  RotateCcw,
  Trash2,
  UserSquare2,
  X,
} from '@lucide/vue'
import { useGenerationStore, type HistoryItem } from '../../stores/generation'

const props = defineProps<{
  targetWidth: number
  targetHeight: number
  modelName?: string
}>()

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

const megapixels = computed(() =>
  ((props.targetWidth * props.targetHeight) / 1_000_000).toFixed(2)
)

// Aspect-ratio-reactive empty viewfinder dimensions (signature move)
const viewfinderStyle = computed(() => {
  const ratio = props.targetWidth / Math.max(1, props.targetHeight)
  const maxW = 420
  const maxH = 500
  let w = maxW
  let h = w / ratio
  if (h > maxH) {
    h = maxH
    w = h * ratio
  }
  return {
    width: `${Math.round(w)}px`,
    height: `${Math.round(h)}px`,
  }
})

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
  message.success(`已锁定并复制种子 ${gen.activeItem.seed}`)
}
</script>

<template>
  <div class="stage-layout">
    <div class="light-table">
      <!-- Active Artwork Plate with 4-corner Optical Crop Marks -->
      <div v-if="gen.activeItem" class="artwork-wrap">
        <div class="plate-frame">
          <span class="crop tl" aria-hidden="true" />
          <span class="crop tr" aria-hidden="true" />
          <span class="crop bl" aria-hidden="true" />
          <span class="crop br" aria-hidden="true" />

          <img
            :src="activeSrc"
            alt="生成的画作"
            class="artwork-img"
            title="点击全屏审图"
            @click="lightboxOpen = true"
          />
        </div>

        <div class="plate-toolbar">
          <div class="bar-group">
            <button type="button" class="tool-act primary" @click="downloadActive">
              <Download :size="13" :stroke-width="1.8" />
              <span>下载原图</span>
            </button>
            <button type="button" class="tool-act tabular" title="点击锁定并复制种子" @click="copySeed">
              <Lock :size="12" :stroke-width="1.6" />
              <span>Seed {{ gen.activeItem.seed }}</span>
            </button>
            <span class="meta-text tabular">
              {{ gen.activeItem.width }}×{{ gen.activeItem.height }}
              <template v-if="gen.activeItem.costAnlas > 0"> · {{ gen.activeItem.costAnlas }} Anlas</template>
            </span>
          </div>

          <span class="bar-sep" aria-hidden="true" />

          <div class="bar-group">
            <button type="button" class="tool-act" @click="emit('sendToI2i', activeSrc)">
              <ImagePlus :size="13" :stroke-width="1.6" />
              <span>图生图</span>
            </button>
            <button type="button" class="tool-act" @click="emit('sendToVibe', activeSrc)">
              <Layers :size="13" :stroke-width="1.6" />
              <span>风格迁移</span>
            </button>
            <button type="button" class="tool-act" @click="emit('sendToCharRef', activeSrc)">
              <UserSquare2 :size="13" :stroke-width="1.6" />
              <span>角色参考</span>
            </button>
            <button type="button" class="tool-act" @click="emit('restoreParams', gen.activeItem)">
              <RotateCcw :size="13" :stroke-width="1.6" />
              <span>恢复参数</span>
            </button>
            <button type="button" class="tool-act icon-only" title="全屏审图" @click="lightboxOpen = true">
              <Maximize2 :size="13" :stroke-width="1.6" />
            </button>
          </div>
        </div>
      </div>

      <!-- Empty State: Live Aspect-Ratio Optical Viewfinder -->
      <div v-else-if="!isBusy" class="empty-viewfinder-wrap">
        <div class="viewfinder-plate" :style="viewfinderStyle">
          <span class="crop tl" aria-hidden="true" />
          <span class="crop tr" aria-hidden="true" />
          <span class="crop bl" aria-hidden="true" />
          <span class="crop br" aria-hidden="true" />

          <!-- Subtle key-animation genga pegbar registration holes & center axis ticks -->
          <div class="vf-pegbar" aria-hidden="true">
            <span class="peg-hole side" />
            <span class="peg-hole center" />
            <span class="peg-hole side" />
          </div>
          <span class="reg-tick top" aria-hidden="true" />
          <span class="reg-tick bottom" aria-hidden="true" />
          <span class="reg-tick left" aria-hidden="true" />
          <span class="reg-tick right" aria-hidden="true" />

          <div class="vf-center">
            <div class="vf-dims tabular">{{ props.targetWidth }} × {{ props.targetHeight }}</div>
            <div class="vf-model">
              {{ props.modelName || 'NAI Diffusion V4.5 Full' }} · {{ megapixels }} MP
            </div>
            <p class="vf-guide">
              在左侧写好提示词后按 <kbd>Ctrl</kbd>+<kbd>Enter</kbd> 开始作画，或直接拖入任意 NovelAI PNG 自动复现参数。
            </p>
          </div>
        </div>
      </div>

      <!-- Generating / Queued Overlay -->
      <div v-if="isBusy" class="busy-overlay">
        <div class="busy-card">
          <div class="busy-bar">
            <div class="busy-bar-fill" />
          </div>
          <div class="busy-title">
            {{ gen.status === 'generating' ? '正在绘制图像…' : `队列等待中 · 第 ${gen.position} 位` }}
          </div>
          <div class="busy-sub tabular" v-if="gen.status === 'queued'">
            预计等待约 {{ Math.max(1, Math.round(gen.estimatedWait)) }} 秒
          </div>
          <div class="busy-sub" v-else>
            正在通过串行通道请求 NovelAI 推理引擎
          </div>
          <NButton
            v-if="gen.status === 'queued'"
            size="small"
            secondary
            type="error"
            style="margin-top: 14px"
            @click="gen.cancel()"
          >
            取消排队并退回额度
          </NButton>
        </div>
      </div>

      <!-- Error Notice -->
      <div v-if="gen.status === 'failed' && gen.error" class="error-banner" role="alert">
        <AlertCircle :size="15" :stroke-width="1.7" class="err-icon" />
        <span class="error-text">{{ gen.error }}</span>
      </div>
    </div>

    <!-- Right Session Proof Rail -->
    <aside class="proof-rail" v-if="gen.history.length > 0" aria-label="本次作画记录">
      <div class="rail-header">
        <span class="rail-title tabular">样张 {{ String(gen.history.length).padStart(2, '0') }}</span>
        <button
          type="button"
          class="clear-btn"
          title="清空本次会话样张"
          aria-label="清空记录"
          @click="gen.clearHistory()"
        >
          <Trash2 :size="12" :stroke-width="1.6" />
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
            title="移除"
            aria-label="移除该样张"
            @click.stop="gen.removeHistory(item.id)"
          >
            <X :size="11" :stroke-width="1.8" />
          </button>
        </div>
      </div>
    </aside>

    <!-- Fullscreen Lightbox -->
    <NModal v-model:show="lightboxOpen" :auto-focus="false">
      <div class="lightbox-wrap" @click="lightboxOpen = false">
        <img :src="activeSrc" class="lightbox-img" alt="全屏原图" @click.stop />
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
  background: var(--bg-stage);
}

.light-table {
  flex: 1;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px 28px;
  overflow: hidden;
}

.plate-frame {
  position: relative;
  padding: 14px;
}

.crop {
  position: absolute;
  width: 14px;
  height: 14px;
  border-color: var(--border-strong);
  border-style: solid;
  border-width: 0;
  pointer-events: none;
}

.crop.tl { top: 0; left: 0; border-top-width: 1px; border-left-width: 1px; }
.crop.tr { top: 0; right: 0; border-top-width: 1px; border-right-width: 1px; }
.crop.bl { bottom: 0; left: 0; border-bottom-width: 1px; border-left-width: 1px; }
.crop.br { bottom: 0; right: 0; border-bottom-width: 1px; border-right-width: 1px; }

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
  display: block;
  max-width: 100%;
  max-height: calc(100vh - 172px);
  object-fit: contain;
  border-radius: 3px;
  box-shadow: var(--shadow-plate);
  cursor: zoom-in;
  animation: plate-expose 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}

@keyframes plate-expose {
  from {
    opacity: 0.25;
    transform: scale(0.992);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .artwork-img {
    animation: none;
  }
}

.plate-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 6px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
}

.bar-group {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
}

.bar-sep {
  width: 1px;
  height: 16px;
  background: var(--border-subtle);
}

.tool-act {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: transparent;
  border: 1px solid transparent;
  color: var(--text-2);
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 4px;
  cursor: pointer;
  transition: color 0.15s ease, background-color 0.15s ease, border-color 0.15s ease;
}

.tool-act:hover {
  color: var(--text-1);
  background: var(--bg-elevated);
  border-color: var(--border-subtle);
}

.tool-act.primary {
  background: var(--accent-primary-fill);
  color: #ffffff;
  font-weight: 500;
}

.tool-act.primary:hover {
  background: var(--accent-primary-fill-hover);
  color: #ffffff;
  border-color: transparent;
}

.tool-act.icon-only {
  padding: 4px 6px;
}

.meta-text {
  font-size: 11.5px;
  font-family: var(--font-mono);
  color: var(--text-3);
  padding: 0 4px;
}

/* Live aspect-ratio viewfinder empty state */
.empty-viewfinder-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
}

.viewfinder-plate {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 36px 28px 28px;
  background-color: var(--plate-bg);
  background-image: var(--plate-glow);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--plate-shadow);
  transition: width 0.24s cubic-bezier(0.22, 1, 0.36, 1), height 0.24s cubic-bezier(0.22, 1, 0.36, 1),
    background-color 0.2s ease, box-shadow 0.2s ease;
  max-width: 90%;
  max-height: calc(100vh - 140px);
}

.vf-pegbar {
  position: absolute;
  top: 13px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 24px;
  pointer-events: none;
}

.peg-hole {
  border: 1px solid var(--border-strong);
  opacity: 0.72;
}

.peg-hole.center {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.peg-hole.side {
  width: 14px;
  height: 4px;
  border-radius: 2px;
}

.reg-tick {
  position: absolute;
  background: var(--border-strong);
  opacity: 0.65;
  pointer-events: none;
}

.reg-tick.top {
  top: 0;
  left: 50%;
  width: 1px;
  height: 7px;
  transform: translateX(-0.5px);
}

.reg-tick.bottom {
  bottom: 0;
  left: 50%;
  width: 1px;
  height: 7px;
  transform: translateX(-0.5px);
}

.reg-tick.left {
  left: 0;
  top: 50%;
  width: 7px;
  height: 1px;
  transform: translateY(-0.5px);
}

.reg-tick.right {
  right: 0;
  top: 50%;
  width: 7px;
  height: 1px;
  transform: translateY(-0.5px);
}

.vf-center {
  text-align: center;
  max-width: 290px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.vf-dims {
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 600;
  color: var(--text-1);
  letter-spacing: 0.02em;
}

.vf-model {
  font-size: 12px;
  color: var(--text-3);
}

.vf-guide {
  margin-top: 6px;
  font-size: 12.5px;
  line-height: 1.65;
  color: var(--text-2);
}

kbd {
  font-family: var(--font-mono);
  font-size: 11px;
  padding: 1px 5px;
  border-radius: 3px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-strong);
  color: var(--text-1);
}

.busy-overlay {
  position: absolute;
  inset: 0;
  background: var(--overlay-scrim);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 20;
}

.busy-card {
  width: 280px;
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  padding: 22px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: var(--shadow-popover);
}

.busy-bar {
  width: 100%;
  height: 2px;
  background: var(--border-subtle);
  overflow: hidden;
  border-radius: 1px;
  margin-bottom: 14px;
}

.busy-bar-fill {
  width: 38%;
  height: 100%;
  background: var(--accent-primary);
  animation: slide-indeterminate 1.2s ease-in-out infinite;
}

@keyframes slide-indeterminate {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(360%); }
}

.busy-title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-1);
}

.busy-sub {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-3);
  text-align: center;
}

.error-banner {
  position: absolute;
  bottom: 18px;
  left: 50%;
  transform: translateX(-50%);
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 6px;
  background: var(--bg-surface);
  border: 1px solid var(--state-err);
  box-shadow: var(--shadow-popover);
  max-width: 90%;
}

.err-icon {
  color: var(--state-err);
  flex-shrink: 0;
}

.error-text {
  font-size: 12.5px;
  color: var(--text-1);
}

.proof-rail {
  width: 98px;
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
  font-size: 11px;
  font-weight: 600;
  color: var(--text-3);
}

.clear-btn {
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  color: var(--text-3);
  border-radius: 4px;
  cursor: pointer;
}

.clear-btn:hover {
  color: var(--state-err);
  background: var(--bg-elevated);
}

.rail-list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.rail-thumb-wrap {
  position: relative;
  border-radius: 3px;
  overflow: hidden;
  border: 1.5px solid transparent;
  cursor: pointer;
  flex-shrink: 0;
  transition: border-color 0.15s ease;
}

.rail-thumb-wrap.active {
  border-color: var(--accent-primary);
}

.rail-thumb {
  width: 100%;
  aspect-ratio: 2 / 3;
  object-fit: cover;
  display: block;
}

.thumb-v5 {
  position: absolute;
  left: 4px;
  bottom: 4px;
  font-size: 9px;
  font-weight: 700;
  font-family: var(--font-mono);
  padding: 1px 4px;
  border-radius: 2px;
  background: var(--accent-primary);
  color: #fcfbf8;
}

.thumb-del {
  position: absolute;
  top: 3px;
  right: 3px;
  width: 18px;
  height: 18px;
  border-radius: 3px;
  border: none;
  background: rgba(17, 16, 15, 0.78);
  color: #f1ede4;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.15s ease;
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
  border-radius: 4px;
  box-shadow: 0 24px 72px rgba(0, 0, 0, 0.78);
}

@media (max-width: 960px) {
  .stage-layout {
    flex-direction: column;
    flex: 1;
    min-height: 0;
    height: 100%;
  }
  .light-table {
    padding: 18px 16px;
  }
  .viewfinder-plate {
    max-height: calc(100dvh - 160px);
  }
  .artwork-img {
    max-height: 58vh;
  }
  .proof-rail {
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
    width: 68px;
  }
}
</style>
