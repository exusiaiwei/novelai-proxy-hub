<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import {
  NAlert,
  NButton,
  NCard,
  NDataTable,
  NGi,
  NGrid,
  NInput,
  NSpace,
  NStatistic,
  NTag,
  useMessage,
} from 'naive-ui'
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
    message.error('Failed to load dashboard')
  } finally {
    loading.value = false
  }
})

function copyText(val: string, label: string) {
  navigator.clipboard.writeText(val)
  message.success(`${label} copied`)
}

async function handleRegenerate() {
  regenerating.value = true
  try {
    const newToken = await regenerateToken()
    if (dashboard.value) dashboard.value.user.api_token = newToken
    message.success('API token regenerated')
  } catch {
    message.error('Failed to regenerate token')
  } finally {
    regenerating.value = false
  }
}

const logColumns = [
  {
    title: 'Source',
    key: 'source',
    width: 72,
    render: (r: any) =>
      h(
        NTag,
        { size: 'tiny', round: true, bordered: false, type: r.source === 'proxy' ? 'info' : 'default' },
        () => (r.source === 'proxy' ? 'API' : 'Web')
      ),
  },
  { title: 'Prompt', key: 'prompt', width: 250, ellipsis: { tooltip: true } },
  {
    title: 'Model',
    key: 'model',
    width: 170,
    render: (r: any) =>
      h('span', { style: r.is_v5 ? 'color:#c4b5fd;font-weight:600;' : '' }, [
        r.is_v5 ? '✦ ' : '',
        r.model,
      ]),
  },
  { title: 'Size', key: 'size', width: 96, render: (r: any) => `${r.width}×${r.height}` },
  {
    title: 'Anlas',
    key: 'cost_anlas',
    width: 68,
    render: (r: any) => (r.cost_anlas > 0 ? `⚡${r.cost_anlas}` : 'Free'),
  },
  {
    title: 'Status',
    key: 'status',
    width: 90,
    render: (r: any) =>
      h(
        NTag,
        {
          size: 'small',
          round: true,
          bordered: false,
          type: r.status === 'completed' ? 'success' : r.status === 'failed' ? 'error' : 'warning',
        },
        () => r.status
      ),
  },
  {
    title: 'Time',
    key: 'created_at',
    width: 155,
    render: (r: any) => new Date(r.created_at).toLocaleString(),
  },
]
</script>

<template>
  <div class="dashboard-page" v-if="!loading && dashboard">
    <div class="page-head">
      <div>
        <h2 class="page-title">Dashboard</h2>
        <p class="page-sub">
          Signed in as <strong>{{ dashboard.user.username }}</strong>
          <NTag
            v-if="dashboard.user.is_vip"
            size="small"
            round
            :bordered="false"
            style="margin-left: 8px; background: rgba(167,139,250,0.2); color: #c4b5fd;"
          >
            ✦ VIP · V5 Enabled
          </NTag>
        </p>
      </div>
    </div>

    <NGrid cols="1 s:2 m:4" responsive="screen" :x-gap="12" :y-gap="12" style="margin-bottom: 18px">
      <NGi>
        <NCard size="small" :bordered="false" class="metric-card">
          <NStatistic
            label="Free Quota Today"
            :value="`${dashboard.user.quota_used_today} / ${dashboard.user.quota_daily}`"
          />
          <div class="metric-hint">V3 / V4 / V4.5 standard images</div>
        </NCard>
      </NGi>

      <NGi>
        <NCard size="small" :bordered="false" class="metric-card" :class="{ 'vip-card': dashboard.user.is_vip }">
          <template v-if="dashboard.user.is_vip">
            <NStatistic
              label="✦ VIP V5 Today"
              :value="
                dashboard.user.role === 'admin'
                  ? `${dashboard.user.v5_used_today} / ∞`
                  : `${dashboard.user.v5_used_today} / ${dashboard.user.v5_quota_daily}`
              "
            />
            <div class="metric-hint" v-if="dashboard.user.v5_quota_weekly > 0 && dashboard.user.role !== 'admin'">
              Weekly: {{ dashboard.user.v5_used_week }} / {{ dashboard.user.v5_quota_weekly }} ({{ dashboard.user.v5_reset_week }})
            </div>
            <div class="metric-hint" v-else>NAI Diffusion V5 Full & Curated unlocked</div>
          </template>
          <template v-else>
            <NStatistic label="NAI V5 Access" value="Locked" />
            <div class="metric-hint">Available to VIP accounts only</div>
          </template>
        </NCard>
      </NGi>

      <NGi>
        <NCard size="small" :bordered="false" class="metric-card">
          <NStatistic
            label="Anlas This Month"
            :value="`${dashboard.user.anlas_used_month} / ${dashboard.user.anlas_monthly}`"
          />
          <div class="metric-hint">Resets monthly ({{ dashboard.user.anlas_reset_month }})</div>
        </NCard>
      </NGi>

      <NGi>
        <NCard size="small" :bordered="false" class="metric-card">
          <NStatistic label="Total Generations" :value="dashboard.total_generations" />
          <div class="metric-hint">
            Today: {{ dashboard.generations_today }} · V5 Total: {{ dashboard.v5_generations_total }}
          </div>
        </NCard>
      </NGi>
    </NGrid>

    <NCard title="NAI-Compatible API Proxy" size="small" :bordered="false" style="margin-bottom: 16px">
      <NAlert type="info" :bordered="false" style="margin-bottom: 12px">
        Point any NovelAI client with custom endpoint support to the Base URL below and authenticate with your
        <code>nsk-</code> token. Proxy calls share the same serial queue, VIP V5 rules, and Anlas limits.
      </NAlert>

      <div class="api-grid">
        <div class="api-row">
          <span class="api-label">Base URL</span>
          <NInput :value="baseUrl" readonly size="small" class="mono-input" />
          <NButton size="small" @click="copyText(baseUrl, 'Base URL')">Copy URL</NButton>
        </div>

        <div class="api-row">
          <span class="api-label">API Token</span>
          <NInput :value="maskedToken" readonly size="small" class="mono-input" />
          <NSpace :size="6" :wrap="false">
            <NButton size="small" @click="tokenVisible = !tokenVisible">
              {{ tokenVisible ? 'Hide' : 'Show' }}
            </NButton>
            <NButton
              size="small"
              type="primary"
              @click="dashboard.user.api_token && copyText(dashboard.user.api_token, 'API token')"
            >
              Copy
            </NButton>
            <NButton size="small" type="warning" ghost :loading="regenerating" @click="handleRegenerate">
              Rotate
            </NButton>
          </NSpace>
        </div>
      </div>
    </NCard>

    <NCard title="Recent Generations" size="small" :bordered="false">
      <NDataTable
        :columns="logColumns"
        :data="dashboard.recent_logs"
        :bordered="false"
        size="small"
        :scroll-x="820"
        :max-height="420"
      />
    </NCard>
  </div>
</template>

<style scoped>
.dashboard-page {
  max-width: 1080px;
  margin: 0 auto;
}

.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 18px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-1);
}

.page-sub {
  margin-top: 4px;
  font-size: 13px;
  color: var(--text-3);
}

.metric-card {
  height: 100%;
}

.vip-card {
  border: 1px solid rgba(167, 139, 250, 0.35) !important;
}

.metric-hint {
  margin-top: 6px;
  font-size: 11px;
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
  width: 78px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-2);
  flex-shrink: 0;
}

.mono-input {
  flex: 1;
  font-family: var(--n-font-family-mono, monospace);
}
</style>
