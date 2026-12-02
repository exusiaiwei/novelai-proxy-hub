<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import { NButton, NDataTable, NInput, NSpace, NTag, useMessage } from 'naive-ui'
import { Copy, Eye, EyeOff, RefreshCw } from '@lucide/vue'
import { getDashboard, regenerateToken, type UserDashboard } from '../api/auth'

const message = useMessage()

const dashboard = ref<UserDashboard | null>(null)
const loading = ref(true)
const tokenVisible = ref(false)
const regenerating = ref(false)

const baseUrl = computed(() => window.location.origin)

const maskedToken = computed(() => {
  const token = dashboard.value?.user?.api_token
  if (!token) return ''
  if (tokenVisible.value) return token
  return token.slice(0, 8) + '•'.repeat(20) + token.slice(-4)
})

onMounted(async () => {
  try {
    dashboard.value = await getDashboard()
  } catch {
    message.error('加载个人数据失败')
  } finally {
    loading.value = false
  }
})

function copyText(val: string, label: string) {
  navigator.clipboard.writeText(val)
  message.success(`已复制${label}`)
}

async function handleRegenerate() {
  regenerating.value = true
  try {
    const newToken = await regenerateToken()
    if (dashboard.value) dashboard.value.user.api_token = newToken
    message.success('API 令牌已重置，旧令牌立即失效')
  } catch {
    message.error('重置令牌失败')
  } finally {
    regenerating.value = false
  }
}

const STATUS_ZH: Record<string, string> = {
  completed: '完成',
  failed: '失败',
  queued: '排队中',
  generating: '绘制中',
  cancelled: '已取消',
}

const logColumns = [
  {
    title: '来源',
    key: 'source',
    width: 72,
    render: (r: any) =>
      h(
        NTag,
        { size: 'tiny', bordered: false, type: r.source === 'proxy' ? 'info' : 'default' },
        () => (r.source === 'proxy' ? 'API' : '网页')
      ),
  },
  { title: '提示词', key: 'prompt', width: 260, ellipsis: { tooltip: true } },
  {
    title: '模型',
    key: 'model',
    width: 175,
    render: (r: any) =>
      h('span', { style: r.is_v5 ? 'color:var(--accent-primary-text);font-weight:600;' : '' }, r.model),
  },
  { title: '尺寸', key: 'size', width: 98, render: (r: any) => `${r.width}×${r.height}` },
  {
    title: 'Anlas',
    key: 'cost_anlas',
    width: 70,
    render: (r: any) => (r.cost_anlas > 0 ? String(r.cost_anlas) : '免费'),
  },
  {
    title: '状态',
    key: 'status',
    width: 78,
    render: (r: any) =>
      h(
        NTag,
        {
          size: 'small',
          bordered: false,
          type: r.status === 'completed' ? 'success' : r.status === 'failed' ? 'error' : 'warning',
        },
        () => STATUS_ZH[r.status] || r.status
      ),
  },
  {
    title: '时间',
    key: 'created_at',
    width: 156,
    render: (r: any) => new Date(r.created_at).toLocaleString('zh-CN'),
  },
]
</script>

<template>
  <div class="dashboard-page" v-if="!loading && dashboard">
    <div class="page-head">
      <div>
        <h1 class="page-title">额度与接口</h1>
        <p class="page-sub">
          当前账号 <strong>{{ dashboard.user.username }}</strong>
          <span v-if="dashboard.user.is_vip" class="vip-stamp">VIP · V5 已开通</span>
        </p>
      </div>
    </div>

    <!-- Single Divided Metric Strip (Refusing 4 Detached Hero Cards) -->
    <section class="metric-strip tabular" aria-label="额度总览">
      <div class="metric-cell">
        <span class="m-label">今日普通额度</span>
        <span class="m-val">{{ dashboard.user.quota_used_today }} / {{ dashboard.user.quota_daily }}</span>
        <span class="m-sub">V3 / V4 / V4.5 标准画幅免费</span>
      </div>

      <div class="metric-cell" :class="{ accent: dashboard.user.is_vip }">
        <span class="m-label">VIP · V5 额度</span>
        <template v-if="dashboard.user.is_vip">
          <span class="m-val">
            {{
              dashboard.user.role === 'admin'
                ? `${dashboard.user.v5_used_today} / 不限`
                : `${dashboard.user.v5_used_today} / ${dashboard.user.v5_quota_daily}`
            }}
          </span>
          <span class="m-sub" v-if="dashboard.user.v5_quota_weekly > 0 && dashboard.user.role !== 'admin'">
            本周已用 {{ dashboard.user.v5_used_week }} / {{ dashboard.user.v5_quota_weekly }}（{{ dashboard.user.v5_reset_week }}）
          </span>
          <span class="m-sub" v-else>V5 Full / Medium / Curated 可用</span>
        </template>
        <template v-else>
          <span class="m-val muted">未开通</span>
          <span class="m-sub">仅限 VIP 账号调用 NAI V5</span>
        </template>
      </div>

      <div class="metric-cell">
        <span class="m-label">本月 Anlas 额度</span>
        <span class="m-val">{{ dashboard.user.anlas_used_month }} / {{ dashboard.user.anlas_monthly }}</span>
        <span class="m-sub">周期 {{ dashboard.user.anlas_reset_month }} · 用于超分辨率与参考图</span>
      </div>

      <div class="metric-cell">
        <span class="m-label">累计作画</span>
        <span class="m-val">{{ dashboard.total_generations }}</span>
        <span class="m-sub">今日 {{ dashboard.generations_today }} 张 · V5 累计 {{ dashboard.v5_generations_total }} 张</span>
      </div>
    </section>

    <!-- API Proxy Configuration -->
    <section class="panel-section">
      <div class="panel-head">
        <h2 class="panel-title">第三方客户端中转接入</h2>
        <span class="panel-note">兼容官方 /ai/* 接口，与网页画室共享串行队列、VIP 权限与失败退额规则</span>
      </div>

      <div class="api-grid">
        <div class="api-row">
          <span class="api-label">接口地址</span>
          <NInput :value="baseUrl" readonly size="small" class="mono-input" />
          <NButton size="small" secondary @click="copyText(baseUrl, '接口地址')">
            <template #icon><Copy :size="13" :stroke-width="1.6" /></template>
            复制地址
          </NButton>
        </div>

        <div class="api-row">
          <span class="api-label">API 令牌</span>
          <NInput :value="maskedToken" readonly size="small" class="mono-input" />
          <NSpace :size="6" :wrap="false">
            <NButton size="small" secondary @click="tokenVisible = !tokenVisible">
              <template #icon>
                <EyeOff v-if="tokenVisible" :size="13" :stroke-width="1.6" />
                <Eye v-else :size="13" :stroke-width="1.6" />
              </template>
              {{ tokenVisible ? '隐藏' : '显示' }}
            </NButton>
            <NButton
              size="small"
              type="primary"
              @click="dashboard.user.api_token && copyText(dashboard.user.api_token, 'API 令牌')"
            >
              <template #icon><Copy :size="13" :stroke-width="1.6" /></template>
              复制令牌
            </NButton>
            <NButton size="small" secondary type="warning" :loading="regenerating" @click="handleRegenerate">
              <template #icon><RefreshCw :size="13" :stroke-width="1.6" /></template>
              重置
            </NButton>
          </NSpace>
        </div>
      </div>
    </section>

    <!-- Recent Logs -->
    <section class="panel-section">
      <div class="panel-head">
        <h2 class="panel-title">近期作画记录</h2>
        <span class="panel-note">最近 30 条网页与 API 中转调用记录</span>
      </div>

      <NDataTable
        :columns="logColumns"
        :data="dashboard.recent_logs"
        :bordered="false"
        size="small"
        :scroll-x="820"
        :max-height="420"
      />
    </section>
  </div>
</template>

<style scoped>
.dashboard-page {
  max-width: 1100px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-1);
}

.page-sub {
  margin-top: 4px;
  font-size: 13px;
  color: var(--text-3);
  display: flex;
  align-items: center;
  gap: 8px;
}

.page-sub strong {
  color: var(--text-1);
  font-weight: 600;
}

.vip-stamp {
  font-size: 10.5px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 3px;
  border: 1px solid var(--accent-primary-text);
  color: var(--accent-primary-text);
}

.metric-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  overflow: hidden;
}

.metric-cell {
  padding: 16px 18px;
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.metric-cell:last-child {
  border-right: none;
}

.m-label {
  font-size: 12px;
  color: var(--text-3);
}

.m-val {
  font-family: var(--font-mono);
  font-size: 20px;
  font-weight: 600;
  color: var(--text-1);
}

.metric-cell.accent .m-val {
  color: var(--accent-primary-text);
}

.m-val.muted {
  color: var(--text-3);
  font-family: var(--font-sans);
  font-size: 17px;
}

.m-sub {
  font-size: 11.5px;
  color: var(--text-3);
}

.panel-section {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  padding: 18px 20px;
}

.panel-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}

.panel-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-1);
}

.panel-note {
  font-size: 12px;
  color: var(--text-3);
}

.api-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.api-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.api-label {
  width: 68px;
  font-size: 12.5px;
  color: var(--text-2);
  flex-shrink: 0;
}

.mono-input {
  flex: 1;
  font-family: var(--font-mono);
}

@media (max-width: 900px) {
  .metric-strip {
    grid-template-columns: repeat(2, 1fr);
  }
  .metric-cell:nth-child(2) {
    border-right: none;
  }
  .metric-cell:nth-child(1),
  .metric-cell:nth-child(2) {
    border-bottom: 1px solid var(--border-subtle);
  }
}

@media (max-width: 600px) {
  .api-row {
    flex-wrap: wrap;
  }
}
</style>
