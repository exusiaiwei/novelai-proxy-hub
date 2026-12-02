<script setup lang="ts">
import { ref, onMounted, computed, h } from 'vue'
import {
  NTabs, NTabPane, NDataTable, NButton, NInputNumber,
  NSpace, NInput, NTag, NCard, NStatistic, useMessage, NGrid, NGi
} from 'naive-ui'
import {
  fetchUsers, updateUser, createInviteCodes,
  fetchInviteCodes, fetchLogs, fetchStats
} from '../api/admin'

const message = useMessage()

const users = ref<any[]>([])
const inviteCodes = ref<any[]>([])
const logs = ref<any[]>([])
const stats = ref<any>({})
const newCodeCount = ref(5)
const logSearch = ref('')
const logPage = ref(1)

const availableCodes = computed(() => inviteCodes.value.filter(c => !c.used_by_username))
const usedCodes = computed(() => inviteCodes.value.filter(c => c.used_by_username))

onMounted(async () => {
  await Promise.all([loadUsers(), loadCodes(), loadLogs(), loadStats()])
})

async function loadUsers() {
  try { users.value = await fetchUsers() } catch { message.error('Failed to load users') }
}

async function loadCodes() {
  try { inviteCodes.value = await fetchInviteCodes() } catch { message.error('Failed to load codes') }
}

async function loadLogs() {
  try { logs.value = await fetchLogs(logPage.value, 50, logSearch.value || undefined) } catch { message.error('Failed to load logs') }
}

async function loadStats() {
  try { stats.value = await fetchStats() } catch {}
}

async function toggleActive(user: any) {
  await updateUser(user.id, { is_active: !user.is_active })
  await loadUsers()
}

async function setQuota(user: any, quota: number) {
  await updateUser(user.id, { quota_daily: quota })
  await loadUsers()
}

async function setAnlas(user: any, anlas: number) {
  await updateUser(user.id, { anlas_monthly: anlas })
  await loadUsers()
}

async function generateCodes() {
  const codes = await createInviteCodes(newCodeCount.value)
  message.success(`Generated ${codes.length} invite codes`)
  await loadCodes()
}

function copyCode(code: string) {
  navigator.clipboard.writeText(code)
  message.success('Copied to clipboard')
}

const userColumns = [
  { title: 'Username', key: 'username', width: 130 },
  { title: 'Role', key: 'role', width: 70,
    render: (row: any) => h(NTag, {
      size: 'small', round: true, bordered: false,
      type: row.role === 'admin' ? 'warning' : 'default',
    }, () => row.role)
  },
  { title: 'Free Quota', key: 'quota', width: 100,
    render: (row: any) => `${row.quota_used_today} / ${row.quota_daily}`
  },
  { title: 'Anlas', key: 'anlas', width: 100,
    render: (row: any) => `${row.anlas_used_month} / ${row.anlas_monthly}`
  },
  { title: 'Status', key: 'is_active', width: 80,
    render: (row: any) => h(NTag, {
      size: 'small', round: true, bordered: false, type: row.is_active ? 'success' : 'error'
    }, () => row.is_active ? 'Active' : 'Disabled')
  },
  { title: 'API Token', key: 'api_token', width: 150,
    render: (row: any) => {
      if (!row.api_token) return '-'
      const short = row.api_token.slice(0, 8) + '...' + row.api_token.slice(-4)
      return h('code', {
        class: 'code-text',
        style: 'cursor: pointer; font-size: 11px',
        title: 'Click to copy',
        onClick: () => { navigator.clipboard.writeText(row.api_token); message.success('Copied') }
      }, short)
    }
  },
  { title: 'Invited By', key: 'invited_by_username', width: 120,
    render: (row: any) => row.invited_by_username || '-'
  },
  { title: 'Actions', key: 'actions', width: 320,
    render: (row: any) =>
      h(NSpace, { size: 'small', align: 'center', wrap: false }, () => [
        h(NButton, {
          size: 'tiny', type: row.is_active ? 'error' : 'success', ghost: true,
          onClick: () => toggleActive(row)
        }, () => row.is_active ? 'Disable' : 'Enable'),
        h('span', { style: 'font-size:10px;color:#8a8570' }, 'Free:'),
        h(NInputNumber, {
          value: row.quota_daily,
          onUpdateValue: (v: number | null) => v !== null && setQuota(row, v),
          size: 'tiny', min: 0, style: 'width: 70px',
        }),
        h('span', { style: 'font-size:10px;color:#8a8570' }, 'Anlas:'),
        h(NInputNumber, {
          value: row.anlas_monthly,
          onUpdateValue: (v: number | null) => v !== null && setAnlas(row, v),
          size: 'tiny', min: 0, style: 'width: 70px',
        }),
      ]),
  },
]

const availableCodeColumns = [
  { title: 'Code', key: 'code', width: 160,
    render: (row: any) => h('code', { class: 'code-text' }, row.code)
  },
  { title: 'Created By', key: 'created_by_username', width: 120 },
  { title: 'Created', key: 'created_at', width: 160,
    render: (row: any) => new Date(row.created_at).toLocaleString()
  },
  { title: '', key: 'copy', width: 80,
    render: (row: any) => h(NButton, {
      size: 'tiny', quaternary: true, onClick: () => copyCode(row.code)
    }, () => 'Copy')
  },
]

const usedCodeColumns = [
  { title: 'Code', key: 'code', width: 160,
    render: (row: any) => h('code', { class: 'code-text used' }, row.code)
  },
  { title: 'Created By', key: 'created_by_username', width: 120 },
  { title: 'Used By', key: 'used_by_username', width: 120,
    render: (row: any) => h(NTag, { size: 'small', round: true, bordered: false, type: 'info' }, () => row.used_by_username)
  },
  { title: 'Used At', key: 'used_at', width: 160,
    render: (row: any) => row.used_at ? new Date(row.used_at).toLocaleString() : '-'
  },
]

const logColumns = [
  { title: 'User', key: 'username', width: 100 },
  { title: 'Prompt', key: 'prompt', width: 250, ellipsis: { tooltip: true } },
  { title: 'Model', key: 'model', width: 140 },
  { title: 'Size', key: 'size', width: 100, render: (r: any) => `${r.width}x${r.height}` },
  { title: 'Status', key: 'status', width: 90,
    render: (r: any) => h(NTag, {
      size: 'small', round: true, bordered: false,
      type: r.status === 'completed' ? 'success' : r.status === 'failed' ? 'error' : 'warning'
    }, () => r.status)
  },
  { title: 'Time', key: 'created_at', width: 160,
    render: (r: any) => new Date(r.created_at).toLocaleString()
  },
]
</script>

<template>
  <div class="admin-page">
    <h2 class="page-title">Admin Panel</h2>

    <NGrid :cols="4" :x-gap="12" :y-gap="12" style="margin-bottom: 20px">
      <NGi>
        <NCard size="small" :bordered="false" class="stat-card">
          <NStatistic label="Total Users" :value="stats.total_users || 0" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false" class="stat-card">
          <NStatistic label="Active Users" :value="stats.active_users || 0" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false" class="stat-card">
          <NStatistic label="Today" :value="stats.generations_today || 0" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false" class="stat-card">
          <NStatistic label="Queue" :value="stats.queue_length || 0" />
        </NCard>
      </NGi>
    </NGrid>

    <NTabs type="line" animated>
      <NTabPane name="users" tab="Users">
        <NDataTable :columns="userColumns" :data="users" :bordered="false" size="small" />
      </NTabPane>

      <NTabPane name="codes" tab="Invite Codes">
        <NSpace style="margin-bottom: 16px" align="center">
          <NInputNumber v-model:value="newCodeCount" :min="1" :max="50" size="small" style="width: 80px" />
          <NButton size="small" type="primary" @click="generateCodes">Generate Codes</NButton>
          <NTag size="small" round :bordered="false" type="warning">
            {{ availableCodes.length }} available
          </NTag>
          <NTag size="small" round :bordered="false" type="default">
            {{ usedCodes.length }} used
          </NTag>
        </NSpace>

        <h4 class="section-title">Available Codes</h4>
        <NDataTable
          :columns="availableCodeColumns"
          :data="availableCodes"
          :bordered="false"
          size="small"
          style="margin-bottom: 20px"
        />

        <h4 class="section-title used">Used Codes</h4>
        <NDataTable
          :columns="usedCodeColumns"
          :data="usedCodes"
          :bordered="false"
          size="small"
        />
      </NTabPane>

      <NTabPane name="logs" tab="Generation Logs">
        <NSpace style="margin-bottom: 12px" align="center">
          <NInput v-model:value="logSearch" placeholder="Search by username" size="small" style="width: 200px" clearable />
          <NButton size="small" @click="loadLogs">Search</NButton>
        </NSpace>
        <NDataTable :columns="logColumns" :data="logs" :bordered="false" size="small" />
        <NSpace justify="center" style="margin-top: 12px" :size="8">
          <NButton size="small" :disabled="logPage <= 1" @click="logPage--; loadLogs()">Prev</NButton>
          <NTag size="small" round :bordered="false" type="default">Page {{ logPage }}</NTag>
          <NButton size="small" @click="logPage++; loadLogs()">Next</NButton>
        </NSpace>
      </NTabPane>
    </NTabs>
  </div>
</template>

<style scoped>
.admin-page {
  max-width: 1200px;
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

.stat-card {
  border-radius: 10px !important;
}

.section-title {
  font-size: 13px;
  font-weight: 600;
  color: #b89838;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 8px;
}

.section-title.used {
  color: #5a6e5a;
}
</style>

<style>
.code-text {
  font-size: 13px;
  letter-spacing: 1px;
  color: var(--n-text-color1, #b89838);
}
.code-text.used {
  text-decoration: line-through;
  color: var(--n-text-color3, #5a6e5a);
}
</style>
