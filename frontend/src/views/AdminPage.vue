<script setup lang="ts">
import { computed, h, onMounted, ref } from 'vue'
import {
  NButton,
  NDataTable,
  NInput,
  NInputNumber,
  NSelect,
  NSpace,
  NSwitch,
  NTabPane,
  NTabs,
  NTag,
  NTooltip,
  useMessage,
} from 'naive-ui'
import { Copy, Link2, RefreshCw, Trash2 } from '@lucide/vue'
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

const newCodeCount = ref(3)
const newCodeVip = ref(false)
const newCodeV5Daily = ref<number | null>(10)
const newCodeV5Weekly = ref<number | null>(50)
const newCodeNote = ref('')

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
    message.error('加载用户列表失败')
  }
}

async function loadCodes() {
  try {
    inviteCodes.value = await fetchInviteCodes()
  } catch {
    message.error('加载邀请码失败')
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
    message.error('加载作画日志失败')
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
    upstream.value = { available: false, error: '无法连接上游账号状态' }
  } finally {
    refreshingUpstream.value = false
  }
}

async function patchUserField(user: UserProfile, patch: Record<string, unknown>) {
  try {
    await updateUser(user.id, patch)
    await Promise.all([loadUsers(), loadStats()])
  } catch {
    message.error('更新用户信息失败')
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
    message.success(`已生成 ${created.length} 个${newCodeVip.value ? ' VIP ' : '普通'}邀请码`)
    newCodeNote.value = ''
    await loadCodes()
  } catch {
    message.error('生成邀请码失败')
  }
}

async function removeUnusedCode(code: InviteCodeItem) {
  try {
    await deleteInviteCode(code.id)
    message.success('已删除该邀请码')
    await loadCodes()
  } catch {
    message.error('删除邀请码失败')
  }
}

function copyCode(code: string) {
  navigator.clipboard.writeText(code)
  message.success('已复制邀请码')
}

function copyInviteLink(code: string) {
  const url = `${window.location.origin}/register?code=${encodeURIComponent(code)}`
  navigator.clipboard.writeText(url)
  message.success('已复制注册链接')
}

const STATUS_ZH: Record<string, string> = {
  completed: '完成',
  failed: '失败',
  queued: '排队中',
  generating: '绘制中',
  cancelled: '已取消',
}

const userColumns = [
  {
    title: '用户',
    key: 'username',
    width: 130,
    render: (row: UserProfile) =>
      h('div', { style: 'display:flex;align-items:center;gap:6px;' }, [
        h('strong', row.username),
        row.role === 'admin'
          ? h(NTag, { size: 'tiny', bordered: false, type: 'warning' }, () => '管理员')
          : row.is_vip
            ? h(
                'span',
                {
                  style:
                    'font-size:10px;font-weight:700;padding:1px 5px;border-radius:3px;border:1px solid var(--accent-primary-text);color:var(--accent-primary-text);line-height:1.3;',
                },
                'VIP'
              )
            : null,
      ]),
  },
  {
    title: 'VIP',
    key: 'is_vip',
    width: 58,
    render: (row: UserProfile) =>
      h(NSwitch, {
        size: 'small',
        value: row.is_vip,
        disabled: row.role === 'admin',
        onUpdateValue: (val: boolean) => patchUserField(row, { is_vip: val }),
      }),
  },
  {
    title: '普通 / 日',
    key: 'quota_daily',
    width: 118,
    render: (row: UserProfile) =>
      h(NSpace, { size: 4, align: 'center', wrap: false }, () => [
        h('span', { class: 'mono-dim tabular' }, `${row.quota_used_today}/`),
        h(NInputNumber, {
          value: row.quota_daily,
          size: 'tiny',
          min: 0,
          showButton: false,
          style: 'width: 56px',
          onUpdateValue: (v: number | null) => v !== null && patchUserField(row, { quota_daily: v }),
        }),
      ]),
  },
  {
    title: 'V5 日 / 周',
    key: 'v5_quota',
    width: 185,
    render: (row: UserProfile) =>
      row.is_vip
        ? h(NSpace, { size: 4, align: 'center', wrap: false }, () => [
            h('span', { class: 'mono-dim tabular' }, `${row.v5_used_today}/`),
            h(NInputNumber, {
              value: row.v5_quota_daily,
              size: 'tiny',
              min: 0,
              showButton: false,
              style: 'width: 48px',
              onUpdateValue: (v: number | null) =>
                v !== null && patchUserField(row, { v5_quota_daily: v }),
            }),
            h('span', { class: 'mono-dim tabular' }, `· ${row.v5_used_week}/`),
            h(NInputNumber, {
              value: row.v5_quota_weekly,
              size: 'tiny',
              min: 0,
              showButton: false,
              style: 'width: 50px',
              onUpdateValue: (v: number | null) =>
                v !== null && patchUserField(row, { v5_quota_weekly: v }),
            }),
          ])
        : h('span', { class: 'mono-dim' }, '—'),
  },
  {
    title: 'Anlas / 月',
    key: 'anlas_monthly',
    width: 122,
    render: (row: UserProfile) =>
      h(NSpace, { size: 4, align: 'center', wrap: false }, () => [
        h('span', { class: 'mono-dim tabular' }, `${row.anlas_used_month}/`),
        h(NInputNumber, {
          value: row.anlas_monthly,
          size: 'tiny',
          min: 0,
          showButton: false,
          style: 'width: 60px',
          onUpdateValue: (v: number | null) =>
            v !== null && patchUserField(row, { anlas_monthly: v }),
        }),
      ]),
  },
  {
    title: '状态',
    key: 'is_active',
    width: 72,
    render: (row: UserProfile) =>
      h(
        NButton,
        {
          size: 'tiny',
          secondary: true,
          type: row.is_active ? 'success' : 'error',
          onClick: () => patchUserField(row, { is_active: !row.is_active }),
        },
        () => (row.is_active ? '正常' : '已停用')
      ),
  },
  {
    title: 'API 令牌',
    key: 'api_token',
    width: 124,
    render: (row: UserProfile) => {
      if (!row.api_token) return '—'
      const short = `${row.api_token.slice(0, 7)}…${row.api_token.slice(-4)}`
      return h(
        'code',
        {
          class: 'code-text',
          style: 'cursor:pointer;font-size:11px;',
          title: '点击复制',
          onClick: () => {
            navigator.clipboard.writeText(row.api_token!)
            message.success('已复制用户令牌')
          },
        },
        short
      )
    },
  },
  {
    title: '邀请人',
    key: 'invited_by_username',
    width: 82,
    render: (row: UserProfile) => row.invited_by_username || '—',
  },
]

const availableCodeColumns = [
  {
    title: '邀请码',
    key: 'code',
    width: 155,
    render: (row: InviteCodeItem) => h('code', { class: 'code-text' }, row.code),
  },
  {
    title: '类型',
    key: 'grants_vip',
    width: 100,
    render: (row: InviteCodeItem) =>
      row.grants_vip
        ? h(
            'span',
            {
              style:
                'font-size:11px;font-weight:600;padding:1px 6px;border-radius:3px;border:1px solid var(--accent-primary-text);color:var(--accent-primary-text);',
            },
            'VIP 邀请码'
          )
        : h('span', { style: 'font-size:12px;color:var(--text-3);' }, '普通'),
  },
  {
    title: 'V5 初始配额',
    key: 'v5_limits',
    width: 120,
    render: (row: InviteCodeItem) =>
      row.grants_vip
        ? h('span', { class: 'mono-vip tabular' }, `${row.vip_v5_daily ?? 10}/日 · ${row.vip_v5_weekly ?? 50}/周`)
        : '—',
  },
  { title: '备注', key: 'note', width: 150, render: (row: InviteCodeItem) => row.note || '—' },
  {
    title: '创建时间',
    key: 'created_at',
    width: 155,
    render: (row: InviteCodeItem) => new Date(row.created_at).toLocaleString('zh-CN'),
  },
  {
    title: '操作',
    key: 'actions',
    width: 210,
    render: (row: InviteCodeItem) =>
      h(NSpace, { size: 6, wrap: false }, () => [
        h(
          NButton,
          { size: 'tiny', secondary: true, onClick: () => copyCode(row.code) },
          { icon: () => h(Copy, { size: 12, strokeWidth: 1.6 }), default: () => '复制码' }
        ),
        h(
          NButton,
          { size: 'tiny', secondary: true, type: 'primary', onClick: () => copyInviteLink(row.code) },
          { icon: () => h(Link2, { size: 12, strokeWidth: 1.6 }), default: () => '复制链接' }
        ),
        h(
          NButton,
          { size: 'tiny', quaternary: true, type: 'error', onClick: () => removeUnusedCode(row) },
          { icon: () => h(Trash2, { size: 12, strokeWidth: 1.6 }) }
        ),
      ]),
  },
]

const usedCodeColumns = [
  {
    title: '邀请码',
    key: 'code',
    width: 155,
    render: (row: InviteCodeItem) => h('code', { class: 'code-text used' }, row.code),
  },
  {
    title: '类型',
    key: 'grants_vip',
    width: 90,
    render: (row: InviteCodeItem) => (row.grants_vip ? 'VIP' : '普通'),
  },
  { title: '备注', key: 'note', width: 140, render: (row: InviteCodeItem) => row.note || '—' },
  {
    title: '使用者',
    key: 'used_by_username',
    width: 120,
    render: (row: InviteCodeItem) => row.used_by_username || '—',
  },
  {
    title: '使用时间',
    key: 'used_at',
    width: 165,
    render: (row: InviteCodeItem) => (row.used_at ? new Date(row.used_at).toLocaleString('zh-CN') : '—'),
  },
]

const logColumns = [
  { title: '用户', key: 'username', width: 100 },
  {
    title: '来源',
    key: 'source',
    width: 68,
    render: (r: GenerationLogItem) =>
      h(
        NTag,
        { size: 'tiny', bordered: false, type: r.source === 'proxy' ? 'info' : 'default' },
        () => (r.source === 'proxy' ? 'API' : '网页')
      ),
  },
  { title: '提示词', key: 'prompt', width: 240, ellipsis: { tooltip: true } },
  {
    title: '模型',
    key: 'model',
    width: 170,
    render: (r: GenerationLogItem) =>
      h('span', { style: r.is_v5 ? 'color:var(--accent-primary-text);font-weight:600;' : '' }, r.model),
  },
  { title: '尺寸', key: 'size', width: 92, render: (r: GenerationLogItem) => `${r.width}×${r.height}` },
  {
    title: 'Anlas',
    key: 'cost_anlas',
    width: 64,
    render: (r: GenerationLogItem) => (r.cost_anlas > 0 ? String(r.cost_anlas) : '0'),
  },
  {
    title: '状态',
    key: 'status',
    width: 78,
    render: (r: GenerationLogItem) => {
      const tag = h(
        NTag,
        {
          size: 'small',
          bordered: false,
          type: r.status === 'completed' ? 'success' : r.status === 'failed' ? 'error' : 'warning',
        },
        () => STATUS_ZH[r.status] || r.status
      )
      if (!r.error_message) return tag
      return h(NTooltip, { trigger: 'hover' }, { trigger: () => tag, default: () => r.error_message })
    },
  },
  {
    title: '时间',
    key: 'created_at',
    width: 156,
    render: (r: GenerationLogItem) => new Date(r.created_at).toLocaleString('zh-CN'),
  },
]
</script>

<template>
  <div class="admin-page">
    <div class="admin-head">
      <h1 class="page-title">后台管理</h1>
      <div class="upstream-bar tabular" v-if="upstream">
        <template v-if="upstream.available">
          <span class="up-tier">上游 {{ upstream.tier }}</span>
          <span class="up-sep" />
          <span class="up-anlas">
            剩余 {{ upstream.total_anlas?.toLocaleString() }} Anlas
            <small>（订阅 {{ upstream.fixed_anlas?.toLocaleString() }} + 购入 {{ upstream.purchased_anlas?.toLocaleString() }}）</small>
          </span>
        </template>
        <span v-else class="up-err">上游订阅状态暂不可用</span>
        <button
          type="button"
          class="refresh-btn"
          title="刷新上游余额"
          aria-label="刷新上游余额"
          :disabled="refreshingUpstream"
          @click="loadUpstream(true)"
        >
          <RefreshCw :size="13" :stroke-width="1.6" :class="{ spin: refreshingUpstream }" />
        </button>
      </div>
    </div>

    <!-- Divided Tabular Metrics Bar -->
    <section class="metric-strip tabular" aria-label="全站运行概览">
      <div class="metric-cell">
        <span class="m-label">活跃 / 总用户</span>
        <span class="m-val">{{ stats.active_users }} / {{ stats.total_users }}</span>
      </div>
      <div class="metric-cell accent">
        <span class="m-label">VIP 账户</span>
        <span class="m-val">{{ stats.vip_users }}</span>
      </div>
      <div class="metric-cell">
        <span class="m-label">今日总出图</span>
        <span class="m-val">{{ stats.generations_today }}</span>
      </div>
      <div class="metric-cell">
        <span class="m-label">V5 今日 / 本周</span>
        <span class="m-val">{{ stats.v5_generations_today }} / {{ stats.v5_generations_week }}</span>
      </div>
      <div class="metric-cell">
        <span class="m-label">当前排队</span>
        <span class="m-val">{{ stats.queue_length }}</span>
      </div>
    </section>

    <section class="console-body">
      <NTabs type="line">
        <NTabPane name="users" tab="用户与 VIP 权限">
          <NDataTable
            :columns="userColumns"
            :data="users"
            :bordered="false"
            size="small"
            :scroll-x="890"
          />
        </NTabPane>

        <NTabPane name="codes" tab="邀请码发放">
          <div class="code-generator">
            <NSpace align="center" :size="12" wrap>
              <span class="field-lbl">数量</span>
              <NInputNumber v-model:value="newCodeCount" :min="1" :max="50" size="small" style="width: 76px" />

              <label class="vip-toggle">
                <NSwitch v-model:value="newCodeVip" size="small" />
                <span>生成 VIP 邀请码（开通 V5）</span>
              </label>

              <template v-if="newCodeVip">
                <span class="field-lbl">V5 日额</span>
                <NInputNumber v-model:value="newCodeV5Daily" :min="1" :max="500" size="small" style="width: 72px" />
                <span class="field-lbl">V5 周额</span>
                <NInputNumber v-model:value="newCodeV5Weekly" :min="0" :max="5000" size="small" style="width: 80px" />
              </template>

              <NInput
                v-model:value="newCodeNote"
                size="small"
                placeholder="备注（如受邀人称呼，可选）"
                style="width: 190px"
              />

              <NButton size="small" type="primary" @click="generateCodes">
                {{ newCodeVip ? '生成 VIP 邀请码' : '生成普通邀请码' }}
              </NButton>
            </NSpace>
          </div>

          <h3 class="sub-heading">可用邀请码（{{ availableCodes.length }}）</h3>
          <NDataTable
            :columns="availableCodeColumns"
            :data="availableCodes"
            :bordered="false"
            size="small"
            :scroll-x="860"
            style="margin-bottom: 22px"
          />

          <h3 class="sub-heading muted">已使用邀请码（{{ usedCodes.length }}）</h3>
          <NDataTable
            :columns="usedCodeColumns"
            :data="usedCodes"
            :bordered="false"
            size="small"
            :scroll-x="680"
          />
        </NTabPane>

        <NTabPane name="logs" tab="作画审计日志">
          <NSpace style="margin-bottom: 12px" align="center" wrap>
            <NInput
              v-model:value="logSearch"
              placeholder="按用户名筛选"
              size="small"
              style="width: 180px"
              clearable
              @keyup.enter="logPage = 1; loadLogs()"
            />
            <NSelect
              v-model:value="logSource"
              size="small"
              style="width: 118px"
              :options="[
                { label: '全部来源', value: 'all' },
                { label: '网页画室', value: 'web' },
                { label: 'API 中转', value: 'proxy' },
              ]"
              @update:value="logPage = 1; loadLogs()"
            />
            <label class="vip-toggle">
              <NSwitch v-model:value="logV5Only" size="small" @update:value="logPage = 1; loadLogs()" />
              <span>仅看 V5</span>
            </label>
            <NButton size="small" secondary type="primary" @click="logPage = 1; loadLogs()">查询</NButton>
          </NSpace>

          <NDataTable :columns="logColumns" :data="logs" :bordered="false" size="small" :scroll-x="1000" />

          <NSpace justify="center" style="margin-top: 14px" :size="8">
            <NButton size="small" secondary :disabled="logPage <= 1" @click="logPage--; loadLogs()">上一页</NButton>
            <span class="page-ind tabular">第 {{ logPage }} 页</span>
            <NButton size="small" secondary :disabled="logs.length < 50" @click="logPage++; loadLogs()">下一页</NButton>
          </NSpace>
        </NTabPane>
      </NTabs>
    </section>
  </div>
</template>

<style scoped>
.admin-page {
  max-width: 1260px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.admin-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.page-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--text-1);
}

.upstream-bar {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 5px 10px 5px 12px;
  border-radius: 5px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  font-size: 12px;
}

.up-tier {
  font-weight: 600;
  color: var(--text-1);
}

.up-sep {
  width: 1px;
  height: 12px;
  background: var(--border-subtle);
}

.up-anlas {
  font-family: var(--font-mono);
  color: var(--text-1);
}

.up-anlas small {
  font-family: var(--font-sans);
  color: var(--text-3);
}

.up-err {
  color: var(--text-2);
}

.refresh-btn {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  color: var(--text-2);
  border-radius: 4px;
  cursor: pointer;
}

.refresh-btn:hover {
  color: var(--text-1);
  background: var(--bg-elevated);
}

.spin {
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.metric-strip {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  overflow: hidden;
}

.metric-cell {
  padding: 14px 18px;
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 4px;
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
  font-size: 19px;
  font-weight: 600;
  color: var(--text-1);
}

.metric-cell.accent .m-val {
  color: var(--accent-primary-text);
}

.console-body {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  padding: 14px 18px 20px;
}

.code-generator {
  padding: 12px 14px;
  margin-bottom: 18px;
  background: var(--bg-input);
  border: 1px solid var(--border-subtle);
  border-radius: 5px;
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
  color: var(--text-1);
  cursor: pointer;
}

.sub-heading {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-1);
  margin-bottom: 10px;
}

.sub-heading.muted {
  color: var(--text-3);
}

.page-ind {
  font-size: 12px;
  color: var(--text-2);
  padding: 0 8px;
  line-height: 28px;
}

@media (max-width: 900px) {
  .metric-strip {
    grid-template-columns: repeat(2, 1fr);
  }
  .metric-cell {
    border-bottom: 1px solid var(--border-subtle);
  }
}
</style>

<style>
.mono-dim {
  font-size: 11.5px;
  font-family: var(--font-mono);
  color: var(--text-3);
}
.mono-vip {
  font-size: 11.5px;
  font-family: var(--font-mono);
  color: var(--accent-primary-text);
}
.code-text {
  font-family: var(--font-mono);
  font-size: 12.5px;
  color: var(--text-1);
}
.code-text.used {
  text-decoration: line-through;
  color: var(--text-3);
}
</style>
