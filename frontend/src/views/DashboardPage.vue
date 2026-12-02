<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import {
  NCard, NButton, NSpace, NStatistic, NDataTable,
  NGrid, NGi, NInput, useMessage, NAlert
} from 'naive-ui'
import { getDashboard, regenerateToken } from '../api/auth'

const message = useMessage()

const dashboard = ref<any>(null)
const loading = ref(true)
const tokenVisible = ref(false)
const regenerating = ref(false)

const maskedToken = computed(() => {
  if (!dashboard.value?.user?.api_token) return ''
  const token = dashboard.value.user.api_token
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

function copyToken() {
  if (!dashboard.value?.user?.api_token) return
  navigator.clipboard.writeText(dashboard.value.user.api_token)
  message.success('API token copied')
}

async function handleRegenerate() {
  regenerating.value = true
  try {
    const newToken = await regenerateToken()
    dashboard.value.user.api_token = newToken
    message.success('API token regenerated')
  } catch {
    message.error('Failed to regenerate token')
  } finally {
    regenerating.value = false
  }
}

const logColumns = [
  { title: 'Prompt', key: 'prompt', width: 250, ellipsis: { tooltip: true } },
  { title: 'Model', key: 'model', width: 140 },
  { title: 'Size', key: 'size', width: 100, render: (r: any) => `${r.width}x${r.height}` },
  { title: 'Status', key: 'status', width: 90 },
  { title: 'Time', key: 'created_at', width: 160,
    render: (r: any) => new Date(r.created_at).toLocaleString()
  },
]
</script>

<template>
  <div class="dashboard-page" v-if="!loading && dashboard">
    <h2 class="page-title">Dashboard</h2>

    <NGrid :cols="4" :x-gap="12" :y-gap="12" style="margin-bottom: 20px">
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Free Quota Today" :value="`${dashboard.user.quota_used_today} / ${dashboard.user.quota_daily}`" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Anlas This Month" :value="`${dashboard.user.anlas_used_month} / ${dashboard.user.anlas_monthly}`" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Today's Generations" :value="dashboard.generations_today" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Total Generations" :value="dashboard.total_generations" />
        </NCard>
      </NGi>
    </NGrid>

    <NCard title="API Token" size="small" :bordered="false" style="margin-bottom: 16px">
      <NAlert type="info" :bordered="false" style="margin-bottom: 12px">
        Use this token in NAI clients that support custom endpoints. Set the endpoint to this site's URL and use this token for authentication.
      </NAlert>
      <div class="token-row">
        <NInput
          :value="maskedToken"
          readonly
          size="small"
          class="token-input"
        />
        <NSpace :size="6">
          <NButton size="small" @click="tokenVisible = !tokenVisible">
            {{ tokenVisible ? 'Hide' : 'Show' }}
          </NButton>
          <NButton size="small" type="primary" @click="copyToken">Copy</NButton>
          <NButton size="small" type="warning" ghost :loading="regenerating" @click="handleRegenerate">
            Regenerate
          </NButton>
        </NSpace>
      </div>
    </NCard>

    <NCard title="Recent Generations" size="small" :bordered="false">
      <NDataTable
        :columns="logColumns"
        :data="dashboard.recent_logs"
        :bordered="false"
        size="small"
        :max-height="400"
      />
    </NCard>
  </div>
</template>

<style scoped>
.dashboard-page {
  max-width: 900px;
}

.page-title {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 16px;
  background: linear-gradient(90deg, #dfca4f, #b89838);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.token-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.token-input {
  flex: 1;
  font-family: monospace;
}
</style>
