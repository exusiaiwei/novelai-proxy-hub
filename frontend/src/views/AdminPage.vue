<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import {
  NButton,
  NCard,
  NDataTable,
  NGi,
  NGrid,
  NInput,
  NInputNumber,
  NSelect,
  NSpace,
  NStatistic,
  NSwitch,
  NTabPane,
  NTabs,
  NTag,
  NTooltip,
  useMessage,
} from 'naive-ui'
import {
  createInviteCodes,
  deleteInviteCode,
  fetchInviteCodes,
  fetchLogs,
  fetchStats,
  fetchUpstreamStatus,
  fetchUsers,
  updateUser,
  type AdminStats,
  type InviteCodeItem,
  type UpstreamStatus,
} from '../api/admin'
import type { GenerationLogItem, UserProfile } from '../api/auth'

const message = useMessage()

const users = ref<UserProfile[]>([])
const inviteCodes = ref<InviteCodeItem[]>([])
const logs = ref<GenerationLogItem[]>([])
const stats = ref<AdminStats>({
  total_users: 0,
  active_users: 0,
  vip_users: 0,
  generations_today: 0,
  v5_generations_today: 0,
  v5_generations_week: 0,
  queue_length: 0,
})
const upstream = ref<UpstreamStatus | null>(null)
const refreshingUpstream = ref(false)

// Invite code creation form
const newCodeCount = ref(3)
const newCodeVip = ref(false)
const newCodeV5Daily = ref<number | null>(10)
const newCodeV5Weekly = ref<number | null>(50)
const newCodeNote = ref('')

// Log filters
const logSearch = ref('')
const logSource = ref<'all' | 'web' | 'proxy'>('all')
const logV5Only = ref(false)
const logPage = ref(1)

const availableCodes = computed(() => inviteCodes.value.filter((c) => !c.used_by_username))
const usedCodes = computed(() => inviteCodes.value.filter((c) => !!c.used_by_username))

onMounted(async () => {
  await Promise.all([loadUsers(), loadCodes(), loadLogs(), loadStats(), loadUpstream(false)])
})

async function loadUsers() {
  try {
    users.value = await fetchUsers()
  } catch {
    message.error('Failed to load users')
  }
}

async function loadCodes() {
  try {
    inviteCodes.value = await fetchInviteCodes()
  } catch {
    message.error('Failed to load invite codes')
  }
}

async function loadLogs() {
  try {
    logs.value = await fetchLogs(logPage.value, 50, {
      username: logSearch.value || undefined,
      source: logSource.value,
      v5_only: logV5Only.value,
    })
  } catch {
    message.error('Failed to load logs')
  }
}

async function loadStats() {
  try {
    stats.value = await fetchStats()
  } catch {
    // ignore
  }
}

async function loadUpstream(refresh = false) {
  refreshingUpstream.value = true
  try {
    upstream.value = await fetchUpstreamStatus(refresh)
  } catch {
    upstream.value = { available: false, error: 'Unable to fetch upstream status' }
  } finally {
    refreshingUpstream.value = false
  }
}

async function patchUserField(user: UserProfile, patch: Record<string, unknown>) {
  try {
    await updateUser(user.id, patch)
    await Promise.all([loadUsers(), loadStats()])
  } catch {
    message.error('Failed to update user')
  }
}

async function generateCodes() {
  try {
    const created = await createInviteCodes({
      count: newCodeCount.value,
      grants_vip: newCodeVip.value,
      vip_v5_daily: newCodeVip.value ? newCodeV5Daily.value : null,
      vip_v5_weekly: newCodeVip.value ? newCodeV5Weekly.value : null,
      note: newCodeNote.value.trim() || null,
    })
    message.success(
      `Generated ${created.length} ${newCodeVip.value ? 'VIP' : 'standard'} invite code(s)`
    )
    newCodeNote.value = ''
    await loadCodes()
  } catch {
    message.error('Failed to generate codes')
  }
}

async function removeUnusedCode(code: InviteCodeItem) {
  try {
    await deleteInviteCode(code.id)
    message.success('Invite code deleted')
    await loadCodes()
  } catch {
    message.error('Failed to delete code')
  }
}

function copyCode(code: string) {
  navigator.clipboard.writeText(code)
  message.success('Invite code copied')
}

function copyInviteLink(code: string) {
  const url = `${window.location.origin}/register?code=${encodeURIComponent(code)}`
  navigator.clipboard.writeText(url)
  message.success('Registration link copied')
}

const userColumns = [
  {
    title: 'User',
    key: 'username',
    width: 150,
    render: (row: UserProfile) =>
      h('div', { style: 'display:flex;align-items:center;gap:6px;' }, [
        h('strong', row.username),
        row.role === 'admin'
          ? h(NTag, { size: 'tiny', round: true, bordered: false, type: 'warning' }, () => 'admin')
          : row.is_vip
            ? h(
                NTag,
                {
                  size: 'tiny',
                  round: true,
                  bordered: false,
                  style: 'background:rgba(167,139,250,0.22);color:#c4b5fd;',
                },
                () => '✦ VIP'
              )
            : null,
      ]),
  },
  {
    title: 'VIP',
    key: 'is_vip',
    width: 68,
    render: (row: UserProfile) =>
      h(NSwitch, {
        size: 'small',
        value: row.is_vip,
        disabled: row.role === 'admin',
        onUpdateValue: (val: boolean) => patchUserField(row, { is_vip: val }),
      }),
  },
  {
    title: 'Free / Day',
    key: 'quota_daily',
    width: 138,
    render: (row: UserProfile) =>
      h(NSpace, { size: 6, align: 'center', wrap: false }, () => [
        h('span', { class: 'mono-dim' }, `${row.quota_used_today}/`),
        h(NInputNumber, {
          value: row.quota_daily,
          size: 'tiny',
          min: 0,
          showButton: false,
          style: 'width: 64px',
          onUpdateValue: (v: number | null) => v !== null && patchUserField(row, { quota_daily: v }),
        }),
      ]),
  },
  {
    title: 'V5 Day / Week',
    key: 'v5_quota',
    width: 215,
    render: (row: UserProfile) =>
      row.is_vip
        ? h(NSpace, { size: 4, align: 'center', wrap: false }, () => [
            h('span', { class: 'mono-vip' }, `${row.v5_used_today}/`),
            h(NInputNumber, {
              value: row.v5_quota_daily,
              size: 'tiny',
              min: 0,
              showButton: false,
              style: 'width: 54px',
              onUpdateValue: (v: number | null) =>
                v !== null && patchUserField(row, { v5_quota_daily: v }),
            }),
            h('span', { class: 'mono-dim' }, `· ${row.v5_used_week}/`),
            h(NInputNumber, {
              value: row.v5_quota_weekly,
              size: 'tiny',
              min: 0,
              showButton: false,
              style: 'width: 56px',
              onUpdateValue: (v: number | null) =>
                v !== null && patchUserField(row, { v5_quota_weekly: v }),
            }),
          ])
        : h('span', { class: 'mono-dim' }, '—'),
  },
  {
    title: 'Anlas / Mo',
    key: 'anlas_monthly',
    width: 145,
    render: (row: UserProfile) =>
      h(NSpace, { size: 6, align: 'center', wrap: false }, () => [
        h('span', { class: 'mono-dim' }, `${row.anlas_used_month}/`),
        h(NInputNumber, {
          value: row.anlas_monthly,
          size: 'tiny',
          min: 0,
          showButton: false,
          style: 'width: 68px',
          onUpdateValue: (v: number | null) =>
            v !== null && patchUserField(row, { anlas_monthly: v }),
        }),
      ]),
  },
  {
    title: 'Status',
    key: 'is_active',
    width: 90,
    render: (row: UserProfile) =>
      h(
        NButton,
        {
          size: 'tiny',
          ghost: true,
          type: row.is_active ? 'success' : 'error',
          onClick: () => patchUserField(row, { is_active: !row.is_active }),
        },
        () => (row.is_active ? 'Active' : 'Disabled')
      ),
  },
  {
    title: 'API Token',
    key: 'api_token',
    width: 135,
    render: (row: UserProfile) => {
      if (!row.api_token) return '-'
      const short = `${row.api_token.slice(0, 7)}…${row.api_token.slice(-4)}`
      return h(
        'code',
        {
          class: 'code-text',
          style: 'cursor:pointer;font-size:11px;',
          title: 'Click to copy',
          onClick: () => {
            navigator.clipboard.writeText(row.api_token!)
            message.success('API token copied')
          },
        },
        short
      )
    },
  },
  {
    title: 'Invited By',
    key: 'invited_by_username',
    width: 105,
    render: (row: UserProfile) => row.invited_by_username || '-',
  },
]

const availableCodeColumns = [
  {
    title: 'Code',
    key: 'code',
    width: 150,
    render: (row: InviteCodeItem) => h('code', { class: 'code-text' }, row.code),
  },
  {
    title: 'Tier',
    key: 'grants_vip',
    width: 110,
    render: (row: InviteCodeItem) =>
      row.grants_vip
        ? h(
            NTag,
            {
              size: 'small',
              round: true,
              bordered: false,
              style: 'background:rgba(167,139,250,0.22);color:#c4b5fd;',
            },
            () => '✦ VIP Invite'
          )
        : h(NTag, { size: 'small', round: true, bordered: false }, () => 'Standard'),
  },
  {
    title: 'V5 Quota',
    key: 'v5_limits',
    width: 120,
    render: (row: InviteCodeItem) =>
      row.grants_vip ? `${row.vip_v5_daily ?? 10}/d · ${row.vip_v5_weekly ?? 50}/w` : '—',
  },
  { title: 'Note', key: 'note', width: 150, render: (row: InviteCodeItem) => row.note || '-' },
  {
    title: 'Created',
    key: 'created_at',
    width: 150,
    render: (row: InviteCodeItem) => new Date(row.created_at).toLocaleString(),
  },
  {
    title: 'Actions',
    key: 'actions',
    width: 185,
    render: (row: InviteCodeItem) =>
      h(NSpace, { size: 4, wrap: false }, () => [
        h(NButton, { size: 'tiny', secondary: true, onClick: () => copyCode(row.code) }, () => 'Copy'),
        h(
          NButton,
          { size: 'tiny', secondary: true, type: 'primary', onClick: () => copyInviteLink(row.code) },
          () => 'Link'
        ),
        h(
          NButton,
          { size: 'tiny', quaternary: true, type: 'error', onClick: () => removeUnusedCode(row) },
          () => 'Del'
        ),
      ]),
  },
]

const usedCodeColumns = [
  {
    title: 'Code',
    key: 'code',
    width: 150,
    render: (row: InviteCodeItem) => h('code', { class: 'code-text used' }, row.code),
  },
  {
    title: 'Tier',
    key: 'grants_vip',
    width: 95,
    render: (row: InviteCodeItem) => (row.grants_vip ? '✦ VIP' : 'Standard'),
  },
  { title: 'Note', key: 'note', width: 130, render: (row: InviteCodeItem) => row.note || '-' },
  {
    title: 'Used By',
    key: 'used_by_username',
    width: 120,
    render: (row: InviteCodeItem) =>
      h(NTag, { size: 'small', round: true, bordered: false, type: 'info' }, () => row.used_by_username),
  },
  {
    title: 'Used At',
    key: 'used_at',
    width: 160,
    render: (row: InviteCodeItem) => (row.used_at ? new Date(row.used_at).toLocaleString() : '-'),
  },
]

const logColumns = [
  { title: 'User', key: 'username', width: 100 },
  {
    title: 'Src',
    key: 'source',
    width: 64,
    render: (r: GenerationLogItem) =>
      h(
        NTag,
        { size: 'tiny', round: true, bordered: false, type: r.source === 'proxy' ? 'info' : 'default' },
        () => (r.source === 'proxy' ? 'API' : 'Web')
      ),
  },
  { title: 'Prompt', key: 'prompt', width: 240, ellipsis: { tooltip: true } },
  {
    title: 'Model',
    key: 'model',
    width: 165,
    render: (r: GenerationLogItem) =>
      h('span', { style: r.is_v5 ? 'color:#c4b5fd;font-weight:600;' : '' }, [
        r.is_v5 ? '✦ ' : '',
        r.model,
      ]),
  },
  { title: 'Size', key: 'size', width: 92, render: (r: GenerationLogItem) => `${r.width}×${r.height}` },
  {
    title: 'Anlas',
    key: 'cost_anlas',
    width: 64,
    render: (r: GenerationLogItem) => (r.cost_anlas > 0 ? `⚡${r.cost_anlas}` : '0'),
  },
  {
    title: 'Status',
    key: 'status',
    width: 90,
    render: (r: GenerationLogItem) => {
      const tag = h(
        NTag,
        {
          size: 'small',
          round: true,
          bordered: false,
          type: r.status === 'completed' ? 'success' : r.status === 'failed' ? 'error' : 'warning',
        },
        () => r.status
      )
      if (!r.error_message) return tag
      return h(NTooltip, { trigger: 'hover' }, { trigger: () => tag, default: () => r.error_message })
    },
  },
  {
    title: 'Time',
    key: 'created_at',
    width: 155,
    render: (r: GenerationLogItem) => new Date(r.created_at).toLocaleString(),
  },
]
</script>

<template>
  <div class="admin-page">
    <div class="admin-head">
      <h2 class="page-title">Admin Console</h2>
      <div class="upstream-pill" v-if="upstream">
        <template v-if="upstream.available">
          <span class="up-tier">{{ upstream.tier }}</span>
          <span class="up-anlas">
            ⚡ {{ upstream.total_anlas?.toLocaleString() }} Anlas
            <small>({{ upstream.fixed_anlas?.toLocaleString() }} sub + {{ upstream.purchased_anlas?.toLocaleString() }} paid)</small>
          </span>
        </template>
        <span v-else class="up-err">Upstream status unavailable</span>
        <NButton size="tiny" quaternary :loading="refreshingUpstream" @click="loadUpstream(true)">
          ↻
        </NButton>
      </div>
    </div>

    <NGrid cols="2 s:3 m:5" responsive="screen" :x-gap="12" :y-gap="12" style="margin-bottom: 18px">
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Users (Active)" :value="`${stats.active_users} / ${stats.total_users}`" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false" class="vip-stat">
          <NStatistic label="✦ VIP Accounts" :value="stats.vip_users" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Today Total" :value="stats.generations_today" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="V5 Today / Week" :value="`${stats.v5_generations_today} / ${stats.v5_generations_week}`" />
        </NCard>
      </NGi>
      <NGi>
        <NCard size="small" :bordered="false">
          <NStatistic label="Active Queue" :value="stats.queue_length" />
        </NCard>
      </NGi>
    </NGrid>

    <NTabs type="line" animated>
      <NTabPane name="users" tab="Users & VIP">
        <NDataTable
          :columns="userColumns"
          :data="users"
          :bordered="false"
          size="small"
          :scroll-x="1050"
        />
      </NTabPane>

      <NTabPane name="codes" tab="Invite Codes">
        <NCard size="small" :bordered="false" style="margin-bottom: 16px">
          <NSpace align="center" :size="12" wrap>
            <span class="field-lbl">Count</span>
            <NInputNumber v-model:value="newCodeCount" :min="1" :max="50" size="small" style="width: 78px" />

            <label class="vip-toggle">
              <NSwitch v-model:value="newCodeVip" size="small" />
              <span>✦ Grant VIP (V5)</span>
            </label>

            <template v-if="newCodeVip">
              <span class="field-lbl">V5/Day</span>
              <NInputNumber v-model:value="newCodeV5Daily" :min="1" :max="500" size="small" style="width: 74px" />
              <span class="field-lbl">V5/Week</span>
              <NInputNumber v-model:value="newCodeV5Weekly" :min="0" :max="5000" size="small" style="width: 82px" />
            </template>

            <NInput
              v-model:value="newCodeNote"
              size="small"
              placeholder="Optional note (e.g. friend's name)"
              style="width: 190px"
            />

            <NButton size="small" type="primary" @click="generateCodes">
              {{ newCodeVip ? 'Generate VIP Codes' : 'Generate Codes' }}
            </NButton>
          </NSpace>
        </NCard>

        <h4 class="section-title">Available Codes ({{ availableCodes.length }})</h4>
        <NDataTable
          :columns="availableCodeColumns"
          :data="availableCodes"
          :bordered="false"
          size="small"
          :scroll-x="820"
          style="margin-bottom: 20px"
        />

        <h4 class="section-title used">Used Codes ({{ usedCodes.length }})</h4>
        <NDataTable
          :columns="usedCodeColumns"
          :data="usedCodes"
          :bordered="false"
          size="small"
          :scroll-x="680"
        />
      </NTabPane>

      <NTabPane name="logs" tab="Generation Logs">
        <NSpace style="margin-bottom: 12px" align="center" wrap>
          <NInput
            v-model:value="logSearch"
            placeholder="Filter by username"
            size="small"
            style="width: 180px"
            clearable
            @keyup.enter="logPage = 1; loadLogs()"
          />
          <NSelect
            v-model:value="logSource"
            size="small"
            style="width: 120px"
            :options="[
              { label: 'All Sources', value: 'all' },
              { label: 'Web UI', value: 'web' },
              { label: 'API Proxy', value: 'proxy' },
            ]"
            @update:value="logPage = 1; loadLogs()"
          />
          <label class="vip-toggle">
            <NSwitch v-model:value="logV5Only" size="small" @update:value="logPage = 1; loadLogs()" />
            <span>V5 Only</span>
          </label>
          <NButton size="small" type="primary" secondary @click="logPage = 1; loadLogs()">Apply</NButton>
        </NSpace>

        <NDataTable :columns="logColumns" :data="logs" :bordered="false" size="small" :scroll-x="1020" />

        <NSpace justify="center" style="margin-top: 12px" :size="8">
          <NButton size="small" :disabled="logPage <= 1" @click="logPage--; loadLogs()">Prev</NButton>
          <NTag size="small" round :bordered="false">Page {{ logPage }}</NTag>
          <NButton size="small" :disabled="logs.length < 50" @click="logPage++; loadLogs()">Next</NButton>
        </NSpace>
      </NTabPane>
    </NTabs>
  </div>
</template>

<style scoped>
.admin-page {
  max-width: 1280px;
  margin: 0 auto;
}

.admin-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-1);
}

.upstream-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px 5px 12px;
  border-radius: 999px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  font-size: 12px;
}

.up-tier {
  font-weight: 700;
  color: var(--accent-gold);
}

.up-anlas {
  font-family: var(--n-font-family-mono, monospace);
  color: var(--text-1);
}

.up-anlas small {
  color: var(--text-3);
}

.up-err {
  color: var(--text-3);
}

.vip-stat {
  border: 1px solid rgba(167, 139, 250, 0.3) !important;
}

.field-lbl {
  font-size: 12px;
  color: var(--text-2);
}

.vip-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  color: var(--accent-vip);
  font-weight: 600;
  cursor: pointer;
}

.section-title {
  font-size: 12px;
  font-weight: 700;
  color: var(--accent-gold);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 8px;
}

.section-title.used {
  color: var(--text-3);
}
</style>

<style>
.mono-dim {
  font-size: 11px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--text-3);
}
.mono-vip {
  font-size: 11px;
  font-family: var(--n-font-family-mono, monospace);
  color: var(--accent-vip);
}
.code-text {
  font-family: var(--n-font-family-mono, monospace);
  font-size: 12.5px;
  color: var(--accent-gold);
}
.code-text.used {
  text-decoration: line-through;
  color: var(--text-3);
}
</style>
